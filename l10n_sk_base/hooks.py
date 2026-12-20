# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Carry a DIČ kept in an older column over to Odoo's own field.

``res.partner.l10n_sk_dic`` belongs to Odoo's ``l10n_sk_peppol`` (odoo/odoo
#275798), with ``res.company.income_tax_id`` as a stored related on it. That
module carries ``l10n_sk``'s old company column over itself, and fills every
empty DIČ from the IČ DPH minus its ``SK`` prefix, both in its post-init hook
and in the field's compute.

Two older columns are ours, and upstream cannot know them:

``res_partner.l10n_cssk_dic``
    The field's first home, in the shared CZ/SK base, on the premise that both
    countries needed it. Czech usage does not — there *DIČ* is the VAT number.

``res_company.l10n_sk_dic``
    A **plain stored Char** that older ``l10n_sk_hr_payroll_monthly_tax_overview``
    and ``l10n_sk_hr_payroll_annual_tax_report`` declared themselves, each to be
    self-contained. Nothing reads that column any more, so a value left in it is
    invisible.

Which value wins
----------------

``l10n_sk_peppol`` is a dependency, so it is installed — and has run its
post-init hook — before these hooks run. By then a partner whose legacy DIČ
was typed by hand may already hold upstream's guess from its IČ DPH. A
carry-over that only fills *empty* values would lose the hand-typed number to
the guess. So a legacy value also replaces a DIČ that is **exactly** what
upstream derives from the VAT number; that replaces nothing anyone entered.
Any other value is left alone: it was entered after the old column was
abandoned, and the newer value wins.

The company column is stashed in ``pre_init_hook``, before the registry
carries this module, and applied in ``post_init_hook``. Removing a field never
drops its column, so the old values are still there when we arrive.
"""

import logging

_logger = logging.getLogger(__name__)

BACKUP_TABLE = "l10n_sk_base_dic_migration"

# A DIČ that upstream derived from the VAT number, and that a legacy value may
# therefore replace. `p` is the res_partner row being written. Upstream derives
# it two ways: the post-init hook takes ``SUBSTRING(vat FROM 3)`` as stored, the
# compute ``vat.upper().removeprefix('SK')``; both are matched, and the
# space-free form too, so neither spelling of a VAT shields its guess.
_REPLACEABLE = """(
    COALESCE(p.l10n_sk_dic, '') = ''
    OR (p.vat ILIKE 'SK%'
        AND p.l10n_sk_dic IN (
            SUBSTRING(p.vat FROM 3),
            UPPER(SUBSTRING(p.vat FROM 3)),
            UPPER(SUBSTRING(REPLACE(p.vat, ' ', '') FROM 3))))
)"""


def _column_exists(cr, table, column):
    cr.execute(
        """
        SELECT 1 FROM information_schema.columns
         WHERE table_name = %s AND column_name = %s
        """,
        (table, column),
    )
    return bool(cr.fetchone())


def pre_init_hook(env):
    """Stash the company-side legacy DIČ, resolved to the company's partner.

    Takes ``env``, not ``cr``: Odoo 19 calls this as
    ``getattr(py_module, pre_init)(env)``.
    """
    cr = env.cr
    # DROP first, never IF NOT EXISTS: an install that aborted between the two
    # hooks can leave this table behind, and reusing its rows would restore a
    # DIČ that has since been corrected.
    cr.execute(f"DROP TABLE IF EXISTS {BACKUP_TABLE}")
    if not _column_exists(cr, "res_company", "l10n_sk_dic"):
        return
    cr.execute(
        f"""
        CREATE TABLE {BACKUP_TABLE} AS
             SELECT c.partner_id, MIN(c.l10n_sk_dic) AS dic
               FROM res_company c
              WHERE COALESCE(c.l10n_sk_dic, '') != ''
                AND c.partner_id IS NOT NULL
           GROUP BY c.partner_id
        """
    )
    _logger.info(
        "l10n_sk_base: stashed %s DIČ value(s) from res_company.l10n_sk_dic.",
        cr.rowcount,
    )


def post_init_hook(env):
    """Apply the stashed company values, then the partner-side legacy column."""
    cr = env.cr

    cr.execute("SELECT to_regclass(%s)", (BACKUP_TABLE,))
    if cr.fetchone()[0]:
        cr.execute(
            f"""
            UPDATE res_partner p
               SET l10n_sk_dic = b.dic
              FROM {BACKUP_TABLE} b
             WHERE p.id = b.partner_id
               AND p.l10n_sk_dic IS DISTINCT FROM b.dic
               AND {_REPLACEABLE}
            """
        )
        _logger.info(
            "l10n_sk_base: restored %s DIČ value(s) onto company partners.",
            cr.rowcount,
        )
        cr.execute(f"DROP TABLE {BACKUP_TABLE}")

    if _column_exists(cr, "res_partner", "l10n_cssk_dic"):
        cr.execute(
            f"""
            UPDATE res_partner p
               SET l10n_sk_dic = p.l10n_cssk_dic
             WHERE COALESCE(p.l10n_cssk_dic, '') != ''
               AND p.l10n_sk_dic IS DISTINCT FROM p.l10n_cssk_dic
               AND {_REPLACEABLE}
            """
        )
        _logger.info(
            "l10n_sk_base: carried %s DIČ value(s) over from l10n_cssk_dic.",
            cr.rowcount,
        )

    # Raw SQL bypasses both the cache and the dependency graph, so neither
    # knows res_partner.l10n_sk_dic moved. invalidate_all() drops the stale
    # cache; add_to_compute() forces the stored related income_tax_id to be
    # recomputed for every company, which is what refills its column.
    # Not `companies.modified(["income_tax_id"])`: that schedules the fields
    # that depend ON income_tax_id and leaves income_tax_id itself untouched.
    env.invalidate_all()
    companies = env["res.company"].sudo().search([])
    if companies:
        env.add_to_compute(companies._fields["income_tax_id"], companies)
    env.flush_all()
