# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Remove the views 18.0.3.0.0 stopped shipping, before anything loads.

Odoo deletes a module's obsolete records only at the end of the whole
upgrade. Until then the old company view, which still names the removed
``res.company.l10n_sk_dic``, is part of ``base.view_company_form``, and the
first later module that validates a view on that form fails with "Field
l10n_sk_dic does not exist in model res.company". The partner views go too:
they would show Odoo's own DIČ field a second time until the end of the run.
"""

from odoo import SUPERUSER_ID, api

OBSOLETE_VIEWS = (
    "res_company_view_form_l10n_sk_base",
    "res_company_view_form_l10n_sk_base_hide_income_tax_id",
    "res_partner_view_form_l10n_sk_base",
)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    views = env["ir.model.data"].search([
        ("module", "=", "l10n_sk_base"),
        ("model", "=", "ir.ui.view"),
        ("name", "in", OBSOLETE_VIEWS),
    ])
    # A view someone built on top of ours would block the delete (inherit_id
    # is ondelete=restrict); take it along, as uninstalling would.
    env["ir.ui.view"].browse(views.mapped("res_id")).exists().with_context(
        _force_unlink=True
    ).unlink()
