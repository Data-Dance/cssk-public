# -*- coding: utf-8 -*-
"""Slovak Peppol party identification: EAS 0245, carrying the DIČ.

Core 19.0 gets Slovakia wrong twice, in one line
(``account_edi_ubl_cii/models/account_edi_common.py:100``)::

    'SK': {'9950': 'vat', '0245': 'company_registry'},

``_compute_peppol_eas`` iterates that mapping in **dict order** and takes the
first entry whose field holds a usable value, so a Slovak partner with an
IČ DPH is identified as ``9950:SK2020317068``. And the fallback, ``0245``, is
filled from ``company_registry`` — the **IČO** — even though core's own
selection label for that code reads "SK Tax identification number (DIČ)".

The Slovak participant identifier is ``0245:<DIČ>``, a ten-digit number, and it
is not the eight-digit IČO. An access point answers an unknown participant with
a *validation* error rather than a "not found", so the wrong scheme reads as a
malformed request and costs an hour before anyone suspects the identifier.

Odoo agrees: `PR #275798 <https://github.com/odoo/odoo/pull/275798>`_ reorders
the same mapping to put ``0245`` first, with a ``TODO`` to point it at the DIČ
field once `PR #280178 <https://github.com/odoo/odoo/pull/280178>`_ lands. Both
are still open, and the mandate is January 2027, so this module does it now —
and points ``0245`` at the recorded DIČ — not at upstream's interim of
``company_registry`` filled from ``vat`` minus its prefix, which is the same
guess this module tried and withdrew (see ``_l10n_sk_get_dic``).

Done by overriding the two computes rather than by re-ordering
``EAS_MAPPING['SK']`` in place. That dict is a module-global, and Python imports
it once per PROCESS: mutating it would reach every database the worker serves,
including ones where this module is not installed and whose registries
therefore carry none of these overrides. A localisation must not change how
another database identifies its partners.
"""

import logging

from odoo import api, fields, models


_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # 17.0: the format field is ``ubl_cii_format`` and the builder is chosen
    # by ``_get_edi_builder()`` with no argument; there is no
    # ``invoice_edi_format`` / ``_get_ubl_cii_formats_info`` (both 18.0+).
    ubl_cii_format = fields.Selection(
        selection_add=[('ubl_bis3_sk', "Slovakia (Peppol BIS 3.0)")],
        ondelete={'ubl_bis3_sk': 'set null'},
    )
    # 17.0 core knows only 9950 (IČ DPH) for Slovakia; the Slovak
    # participant scheme arrives in core with 18.0's l10n_sk_peppol.
    peppol_eas = fields.Selection(
        selection_add=[('0245', "0245 - Slovakia DIČ (tax identification number)")],
        ondelete={'0245': 'set null'},
    )

    def _get_edi_builder(self):
        # EXTENDS 'account_edi_ubl_cii'
        self.ensure_one()
        if self.ubl_cii_format == 'ubl_bis3_sk':
            return self.env['account.edi.xml.ubl_sk']
        return super()._get_edi_builder()

    @api.model
    def _get_ubl_cii_formats(self):
        # EXTENDS 'account_edi_ubl_cii': the format suggested for a Slovak
        # partner, the way core maps DE to XRechnung.
        return {**super()._get_ubl_cii_formats(), 'SK': 'ubl_bis3_sk'}

    # -------------------------------------------------------------------------
    # Slovak participant identifier: 0245 + DIČ
    # -------------------------------------------------------------------------

    def _l10n_sk_get_dic(self):
        """The stored DIČ, or ''. Never derived from the VAT number.

        An earlier version of this derived the DIČ from ``vat`` minus its ``SK``
        prefix, on the premise that an IČ DPH simply *is* ``SK`` + the DIČ, so
        no existing database would need data entered. That premise is not safe
        to rely on, and the cost of it being wrong is not a blank field but a
        participant identifier belonging to somebody else.

        It is already demonstrably wrong somewhere: the ePošťák sandbox firms
        carry a synthetic IČ DPH, because their real DIČ fails ``base_vat``'s SK
        checksum and the nearest valid number was substituted. Deriving there
        yields ``4536197523`` where the correct participant is ``4536197514``,
        and it would have overwritten a hand-set, working identifier with a
        wrong one. Whether real subjects diverge too — VAT groups under § 4b,
        § 5 non-resident registrations, legacy numbering — is **an open
        question, not a settled no**, so this assumes they can.

        So the DIČ must be recorded. Where it is missing this returns '', the
        partner keeps whatever scheme core computes rather than being given a
        fabricated ``0245``, and ``_l10n_sk_peppol_constraints`` refuses the
        export with a message naming the partner.
        """
        self.ensure_one()
        if 'l10n_sk_dic' not in self._fields:
            return ''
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

    def _peppol_eas_endpoint_depends(self):
        # EXTENDS 'account_edi_ubl_cii' - the endpoint now moves with the DIČ.
        return super()._peppol_eas_endpoint_depends() + ['l10n_sk_dic']

    #: The Slovak codes 17.0 must treat as valid. Core's EAS_MAPPING['SK'] has
    #: only 9950, so core alone would "correct" a partner on 0245 back to it.
    SK_EAS_CODES = ('0245', '9950')

    @api.depends(lambda self: self._peppol_eas_endpoint_depends() + ['peppol_eas'])
    def _compute_peppol_endpoint(self):
        # EXTENDS 'account_edi_ubl_cii' - 0245 publishes the DIČ.
        # 17.0 core looks the field up in EAS_MAPPING, which has no 0245 for
        # SK, and then keeps the old endpoint (the IČ DPH under a scheme that
        # says DIČ). The recorded DIČ replaces it; with none recorded the
        # endpoint is left alone and the export constraint names the partner.
        super()._compute_peppol_endpoint()
        for partner in self:
            if partner.peppol_eas == '0245' and partner._deduce_country_code() == 'SK':
                dic = partner._l10n_sk_get_dic()
                if dic:
                    partner.peppol_endpoint = dic

    @api.depends(lambda self: self._peppol_eas_endpoint_depends())
    def _compute_peppol_eas(self):
        # EXTENDS 'account_edi_ubl_cii' - prefer 0245 for Slovakia.
        #
        # Core walks EAS_MAPPING['SK'] in dict order, so 9950 (the IČ DPH) wins
        # for any VAT payer. It also recomputes ONLY when the stored value is
        # not already a valid code for the country -- which is how a scheme
        # somebody chose deliberately survives. Both halves are preserved here:
        # the set of partners eligible to change is taken BEFORE super() using
        # exactly core's test, so this moves defaults and never a choice.
        sk = self.filtered(lambda p: p._deduce_country_code() == 'SK')
        # 17.0: core's EAS_MAPPING['SK'] lacks 0245, so super() would move a
        # partner already on 0245 to 9950. Keep those, and offer the change
        # only to a partner on no valid Slovak code at all.
        on_0245 = sk.filtered(lambda p: p.peppol_eas == '0245')
        eligible = sk.filtered(lambda p: p.peppol_eas not in self.SK_EAS_CODES)
        super()._compute_peppol_eas()
        for partner in on_0245:
            partner.peppol_eas = '0245'
        for partner in eligible:
            # Only with a number to publish: flipping the scheme while leaving
            # the endpoint behind would label an IČ DPH as a DIČ, since
            # _compute_peppol_endpoint keeps the previous value when the new
            # one is empty.
            if partner._l10n_sk_get_dic():
                partner.peppol_eas = '0245'
        return
