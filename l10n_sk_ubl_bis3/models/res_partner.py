# -*- coding: utf-8 -*-
"""Slovak Peppol party identification: EAS 0245, carrying the DIČ.

Since odoo/odoo#275798 (18.0, 2026-12-04) core gets this right itself:
``EAS_MAPPING['SK']`` reads ``{'0245': 'l10n_sk_dic', '9950': 'vat'}``, so a
Slovak partner with a DIČ is computed onto ``0245:<DIČ>`` and one without falls
back to ``9950:<IČ DPH>``. The field is ``l10n_sk_peppol``'s, which also fills
an empty DIČ from the IČ DPH minus its ``SK``. This module used to override
``_compute_peppol_eas`` and ``_get_peppol_endpoint_value`` to do the same; both
overrides are gone.

What core still does not do is move a partner that already sits on ``9950``.
``9950`` is a valid Slovak code, and ``_compute_peppol_eas`` recomputes only an
EAS that is not valid for the country, so it reads a stored ``9950`` as a
choice. Most of them are not: they are what core's earlier mapping, which put
``9950`` first, computed before any DIČ was recorded. That move is what remains
here (``action_l10n_sk_adopt_dic_participant``, also run by the 18.0.3.3.0
migration), together with
the ``ubl_bis3_sk`` format and the export checks.
"""

import logging

from odoo import api, fields, models


_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    invoice_edi_format = fields.Selection(
        selection_add=[('ubl_bis3_sk', "Slovakia (Peppol BIS 3.0)")],
    )

    def _get_edi_builder(self, invoice_edi_format):
        # EXTENDS 'account_edi_ubl_cii'
        if invoice_edi_format == 'ubl_bis3_sk':
            return self.env['account.edi.xml.ubl_sk']
        return super()._get_edi_builder(invoice_edi_format)

    def _get_ubl_cii_formats_info(self):
        # EXTENDS 'account_edi_ubl_cii'
        # Core offers its generic 'ubl_bis3' for SK as well since odoo/odoo
        # #275798 put SK in PEPPOL_DEFAULT_COUNTRIES; our entry has to win the
        # suggestion, see 'sequence' below.
        formats_info = super()._get_ubl_cii_formats_info()
        formats_info['ubl_bis3_sk'] = {
            'countries': ['SK'],
            'on_peppol': True,
            # Below core's ubl_bis3 (200). _get_suggested_ubl_cii_edi_format
            # picks min() by sequence over ['ubl_bis3', 'ubl_bis3_sk'];
            # equal sequences would break the tie on dict order and silently
            # drop the VS -> BT-83 mapping on the _get_suggested_peppol_edi_format
            # path that edi_base_peppol uses.
            'sequence': 150,
            'embed_attachments': True,
        }
        return formats_info

    def _get_suggested_invoice_edi_format(self):
        # EXTENDS 'account' - auto-default the stored field for Slovak partners.
        if self.country_code == 'SK':
            return 'ubl_bis3_sk'
        return super()._get_suggested_invoice_edi_format()

    # -------------------------------------------------------------------------
    # Slovak participant identifier: 0245 + DIČ
    # -------------------------------------------------------------------------

    def _l10n_sk_get_dic(self):
        """The stored DIČ, or ''.

        This module once derived the DIČ from ``vat`` minus its ``SK`` itself
        and withdrew it: the ePošťák sandbox firms carry a synthetic IČ DPH,
        because their real DIČ fails ``base_vat``'s SK checksum, and deriving
        there yields ``4536197523`` where the participant is ``4536197514``.
        ``l10n_sk_peppol`` now derives an *empty* DIČ the same way in its
        compute, which is upstream's call; this reads only what is stored and
        adds no guess of its own. A hand-set DIČ is never replaced by that
        compute, which only fills an empty field.
        """
        self.ensure_one()
        return (self.l10n_sk_dic or '').strip()

    def action_l10n_sk_adopt_dic_participant(self):
        """Move Slovak partners that have a DIČ onto ``0245`` + that DIČ.

        ``_compute_peppol_eas`` will not do this, deliberately: ``9950`` is a
        valid Slovak code, so core's rule — recompute only when the stored
        value is not already valid for the country — treats it as a scheme
        somebody chose, and this module preserves that. Correct in general, and
        wrong for the population that got ``9950`` from core's old default
        rather than from a decision.

        Which is most of them, and the ordering makes it worse. The
        19.0.2.0.0 migration moves exactly these partners, but it runs at
        upgrade — before anyone has had a chance to record the DIČs it requires
        — so it skips the lot. Record the DIČs afterwards (see
        ``partner_autocomplete_orsf_sk``'s ``action_orsf_fill_missing_dic``) and
        nothing re-runs: measured on one real agenda, 1003 partners ended up
        holding a DIČ while still published as ``9950:<IČ DPH>``, which the
        export constraint cannot catch because the DIČ is present.

        So the move has to be re-runnable, and this is it. The migration calls
        the same method, so there is one implementation rather than two that
        drift.

        Conservative about what it will overwrite: it takes a partner only if
        its endpoint is empty or is exactly what core derived from the VAT
        number. A hand-typed endpoint is somebody's deliberate registration and
        is left alone and logged.
        """
        moved = self.browse()
        skipped = []
        for partner in self:
            if partner._deduce_country_code() != 'SK':
                continue
            dic = partner._l10n_sk_get_dic()
            if not dic:
                skipped.append((partner.id, "no DIČ recorded"))
                continue
            if partner.peppol_eas == '0245' and partner.peppol_endpoint == dic:
                continue
            derived = (partner.vat or '').strip().upper().replace(' ', '')
            current = (partner.peppol_endpoint or '').strip().upper()
            if current and current != derived:
                skipped.append(
                    (partner.id, f"hand-set endpoint {partner.peppol_endpoint!r}")
                )
                continue
            partner.write({'peppol_eas': '0245', 'peppol_endpoint': dic})
            moved |= partner
        _logger.info(
            "l10n_sk_ubl_bis3: moved %s partner(s) onto 0245 + DIČ; "
            "%s left alone.", len(moved), len(skipped),
        )
        for partner_id, why in skipped:
            _logger.info(
                "l10n_sk_ubl_bis3: res.partner(%s) not moved — %s.",
                partner_id, why,
            )
        return moved
