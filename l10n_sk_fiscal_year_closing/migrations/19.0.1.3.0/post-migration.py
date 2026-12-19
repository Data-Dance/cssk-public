# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
"""Give the UZAV journal made by 19.0.1.2.0 its Slovak name.

It was created with only the English name, so a Slovak user saw "Year-end
closing". Only a journal this module created (its chart xmlid) and whose
Slovak name is missing or still the English one is touched: a name someone
typed is kept."""

from odoo import SUPERUSER_ID, api

from odoo.addons.l10n_sk_fiscal_year_closing.models.account_chart_template import (
    SK_CLOSING_JOURNAL_NAME_SK,
    SK_CLOSING_JOURNAL_XMLID,
)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    if not env["res.lang"]._lang_get("sk_SK"):
        return
    for company in env["res.company"].search([("chart_template", "=", "sk")]):
        journal = env.ref(
            f"account.{company.id}_{SK_CLOSING_JOURNAL_XMLID}",
            raise_if_not_found=False,
        )
        if not journal:
            continue
        cr.execute("SELECT name FROM account_journal WHERE id = %s", (journal.id,))
        names = cr.fetchone()[0] or {}
        if names.get("sk_SK") in (None, "", names.get("en_US")):
            journal.update_field_translations(
                "name", {"sk_SK": SK_CLOSING_JOURNAL_NAME_SK})
