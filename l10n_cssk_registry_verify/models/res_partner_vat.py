# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The partner's VAT number, from what the register said.

Whether a supplier is a VAT payer decides his bills: VAT deducted from a
payer, none from a non-payer. Odoo reads that from the VAT number on the
contact (a ``vat_required`` fiscal position, and with ``l10n_cssk_core`` a
non-payer position that applies only without one), and a number nobody typed
in reads exactly like a supplier who has none. The register knows.
"""
import logging

from odoo import models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = "res.partner"

    def _cssk_store_verification(self, result):
        res = super()._cssk_store_verification(result)
        self._cssk_set_vat_from(result)
        return res

    def _cssk_set_vat_from(self, result):
        """Fill an EMPTY VAT number with the register's live one.

        Only a ``verified`` answer that carries a VAT number, and only onto a
        partner without one: a number somebody typed is never replaced,
        because a mismatch is a question for a person, and a register that no
        longer shows one does not clear it either (the guardrails report a
        non-payer position on a contact that has one). The value is the
        register's own, already prefixed (``_prefixed_vat``). A number the
        VAT check refuses leaves the contact as it was: this runs inside
        signup and the bill extraction, which must not fail over it.
        """
        self.ensure_one()
        vat = result.get("vat") or ""
        if result.get("outcome") != "verified" or not vat:
            return
        partner = self.commercial_partner_id
        if partner.vat and partner.vat != "/":
            return
        try:
            with self.env.cr.savepoint():
                partner.sudo().vat = vat
        except ValidationError:
            _logger.warning(
                "VAT number %s from the register refused for partner %s",
                vat, partner.id, exc_info=True)
