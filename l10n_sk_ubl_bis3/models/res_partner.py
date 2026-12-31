# -*- coding: utf-8 -*-
"""Slovak Peppol party identification: EAS 0245, carrying the DIČ.

Since odoo/odoo#275798 (19.0, 2026-12-04) core gets this right itself:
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
here (``action_l10n_sk_adopt_dic_participant`` and ``write``), together with
the ``ubl_bis3_sk`` format and the export checks.
"""

import logging
import re

from odoo import api, fields, models


_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    invoice_edi_format = fields.Selection(
        selection_add=[('ubl_bis3_sk', "Slovakia (Peppol BIS 3.0)")],
    )
    l10n_sk_peppol_endpoint_derived = fields.Boolean(
        string="Peppol endpoint from the contact",
        compute='_compute_l10n_sk_peppol_endpoint_derived',
        help="A Slovak contact on 0245 or 9950: its Peppol endpoint is the DIČ "
             "or the IČ DPH it already carries, so it is not typed again.",
    )

    @api.depends('peppol_eas', 'country_id', 'vat')
    def _compute_l10n_sk_peppol_endpoint_derived(self):
        for partner in self:
            partner.l10n_sk_peppol_endpoint_derived = (
                partner._deduce_country_code() == 'SK'
                and partner.peppol_eas in ('0245', '9950')
            )

    l10n_sk_einvoice_incomplete = fields.Boolean(
        string="E-invoice would be refused",
        compute='_compute_l10n_sk_einvoice_incomplete',
        search='_search_l10n_sk_einvoice_incomplete',
        help="A Slovak company whose e-invoice the export would refuse: no "
             "DIČ, an incomplete address, or a Company ID that is not an IČO.",
    )

    def _l10n_sk_einvoice_is_incomplete(self):
        self.ensure_one()
        if not self.is_company or self.parent_id or self.country_code != 'SK':
            return False
        builder = self.env['account.edi.xml.ubl_sk']
        return bool(
            not self._l10n_sk_get_dic()
            or builder._l10n_sk_party_constraints('customer', self)
        )

    @api.depends('is_company', 'parent_id', 'country_id', 'street', 'city', 'zip', 'company_registry', 'l10n_sk_dic')
    def _compute_l10n_sk_einvoice_incomplete(self):
        for partner in self:
            partner.l10n_sk_einvoice_incomplete = partner._l10n_sk_einvoice_is_incomplete()

    def _search_l10n_sk_einvoice_incomplete(self, operator, value):
        # The IČO rule is not a domain, so the Slovak companies are read and
        # tested with the very check the export runs.
        if operator != 'in':
            return NotImplemented
        candidates = self.with_context(active_test=False).search([
            ('is_company', '=', True),
            ('parent_id', '=', False),
            ('country_id.code', '=', 'SK'),
        ])
        incomplete = candidates.filtered(lambda p: p._l10n_sk_einvoice_is_incomplete())
        wanted = {bool(v) for v in value}
        if wanted == {True}:
            return [('id', 'in', incomplete.ids)]
        if wanted == {False}:
            return [('id', 'not in', incomplete.ids)]
        return []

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

    def _l10n_sk_endpoint_is_old_ico(self):
        """Whether the partner is on 0245 + its IČO, as Odoo 18.0 put it.

        Core's mapping was ``'SK': {'9950': 'vat', '0245': 'company_registry'}``
        until odoo/odoo#275798 made 0245 the DIČ, so a partner on 0245 then got
        its IČO as the endpoint — an identifier nobody is registered under.
        Like ``9950`` + IČ DPH, that is core's derivation, not a decision, and
        may be replaced by the DIČ.
        """
        self.ensure_one()
        ico = re.sub(r'\s', '', self.company_registry or '')
        return bool(
            self.peppol_eas == '0245' and ico
            and re.sub(r'\s', '', self.peppol_endpoint or '') == ico
        )

    def _l10n_sk_endpoint_is_derived(self):
        """Whether the Peppol endpoint is one core filled in, not a typed one.

        Compared with spaces removed: empty or holding no letter or digit
        (``/``, derived from a VAT number of ``/``), the IČ DPH (``9950``'s
        value, ``SK 2022912122`` as well as ``SK2022912122``), the DIČ itself
        (already the right number under the wrong scheme) or ``SK`` + DIČ (the
        IČ DPH of a partner since removed from the VAT register), or Odoo 18.0's
        ``0245`` + IČO. Anything else was entered on purpose.
        """
        self.ensure_one()

        def norm(value):
            return re.sub(r'\s', '', value or '').upper()

        current = norm(self.peppol_endpoint)
        if not re.search(r'[0-9A-Z]', current):
            return True
        if current == norm(self.vat):
            return True
        dic = norm(self._l10n_sk_get_dic())
        if dic and current in (dic, 'SK' + dic):
            return True
        return self._l10n_sk_endpoint_is_old_ico()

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
            if not re.fullmatch(r'[0-9]{10}', dic):
                # A Slovak DIČ is ten digits. Odoo's l10n_sk_peppol derives
                # one from whatever the IČ DPH holds ('SK2022799724,' gives
                # '2022799724,'), and core's endpoint check refuses that
                # with a ValidationError, which in the install hook rolled
                # the whole install back. A nine- or eleven-digit one passes
                # that check and would be published as a wrong participant.
                # Leave the partner where it is; the export refuses it
                # until the DIČ is corrected.
                skipped.append((partner.id, f"DIČ {dic!r} is not ten digits"))
                continue
            if partner.peppol_eas == '0245' and partner.peppol_endpoint == dic:
                continue
            if not partner._l10n_sk_endpoint_is_derived():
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

    def write(self, vals):
        """A DIČ filled in later moves a partner from core's ``9950`` onto
        ``0245`` + that DIČ, through the same conservative rule as the action.

        While a partner had no DIČ, ``0245`` was impossible, so its ``9950``
        was what core fell back to rather than a decision; once the DIČ is
        known it is the routable identifier. The compute cannot do the move
        (``9950`` is a valid Slovak code, so it reads as a choice) and the
        action only runs when somebody remembers it, so a DIČ typed in or
        fetched from a register left the partner published under its IČ DPH.

        Only on the first DIČ: a partner whose DIČ merely changes may have
        been put on ``9950`` deliberately after it was known. And only where
        the endpoint was, before this write, empty or what core derives from
        the VAT number — the action's own test, applied to the endpoint the
        user saw, since the endpoint compute reruns on this very write.
        """
        first_dic = self.browse()
        # 'vat' as well: Odoo's l10n_sk_peppol fills an empty DIČ from the VAT
        # number in its compute, so writing only the VAT can give a partner
        # its first DIČ without 'l10n_sk_dic' ever appearing in vals.
        # Not when the same write sets the scheme or the endpoint itself: that
        # is the user's choice, and moving afterwards would overwrite it.
        if (vals.get('l10n_sk_dic') or vals.get('vat')) and not (
            {'peppol_eas', 'peppol_endpoint'} & vals.keys()
        ):
            first_dic = self.filtered(
                lambda p: p.peppol_eas == '9950'
                and not p._l10n_sk_get_dic()
                and p._l10n_sk_endpoint_is_derived()
            )
        res = super().write(vals)
        if first_dic:
            first_dic.filtered(
                lambda p: p.peppol_eas == '9950' and p._l10n_sk_get_dic()
            ).action_l10n_sk_adopt_dic_participant()
        return res
