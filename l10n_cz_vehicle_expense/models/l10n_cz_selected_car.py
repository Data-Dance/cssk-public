# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

from .account_tax import PAR72_VAT_LIMIT


class L10nCzSelectedCar(models.Model):
    """One vybraný osobní automobil (§ 72 odst. 10 ZDPH) and where its
    limit of input VAT stands."""

    _name = "l10n.cz.selected.car"
    _description = "Vybraný osobní automobil (§ 72 odst. 3 ZDPH)"
    _order = "name"
    _check_company_auto = True

    name = fields.Char(
        string="Vozidlo", required=True,
        help="How you tell the car apart: registration plate, VIN, model.")
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    active = fields.Boolean(default=True)
    note = fields.Text(string="Poznámka")
    move_ids = fields.One2many(
        "account.move", "l10n_cz_selected_car_id", string="Doklady")
    vat_charged = fields.Monetary(
        string="Daň na vstupu podle dokladů", compute="_compute_vat",
        help="The input VAT charged on the posted bills of the car, less "
             "its credit notes: what § 72 odst. 4 adds up.")
    vat_deducted = fields.Monetary(
        string="Uplatněný odpočet", compute="_compute_vat")
    vat_room = fields.Monetary(
        string="Zbývá do limitu 420 000 Kč", compute="_compute_vat",
        help="What a further technical improvement may still deduct.")

    def _l10n_cz_posted_moves(self):
        return self.env["account.move"].search([
            ("l10n_cz_selected_car_id", "in", self.ids),
            ("state", "=", "posted"),
            # A § 74b document corrects the deduction of a bill; it is no
            # acquisition of the car and uses none of its limit.
            ("l10n_cz_par74b_origin_id", "=", False),
        ])

    @api.depends("move_ids.state", "move_ids.line_ids.balance")
    def _compute_vat(self):
        for car in self:
            lines = car._l10n_cz_posted_moves()._l10n_cz_par72_tax_lines()
            car.vat_charged = sum(lines.mapped("balance"))
            car.vat_deducted = sum(lines.filtered(
                lambda l: l.tax_repartition_line_id.factor > 0
            ).mapped("balance"))
            car.vat_room = max(PAR72_VAT_LIMIT - car.vat_charged, 0.0)
