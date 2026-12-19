# -*- coding: utf-8 -*-
from odoo import api, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model_create_multi
    def create(self, vals_list):
        """Put a company created with its DIČ onto ``0245`` + that DIČ.

        Core creates the company's partner from a fixed list of values —
        ``name``, ``vat``, ``country_id`` and a few more, never the DIČ — and
        flushes it, so ``peppol_eas`` is computed before the related
        ``income_tax_id`` writes the DIČ through to it. With an IČ DPH that
        yields ``9950:<IČ DPH>`` — unless ``l10n_sk_peppol``'s compute has
        derived the DIČ from it first, in which case the partner is already on
        ``0245`` and this does nothing. When a DIČ that differs from that
        derivation arrives a moment later, ``9950`` is a valid SK code and the
        compute treats it as chosen, so one save on the company form would
        leave the partner on a scheme nobody picked.

        Only partners core created here are moved. A ``partner_id`` passed in
        is an existing contact, and its scheme may well be a decision.
        """
        # EXTENDS 'base'
        # core's own test for creating the partner, verbatim
        created_partner = [
            bool(vals.get('name') and not vals.get('partner_id'))
            for vals in vals_list
        ]
        companies = super().create(vals_list)
        partners = self.env['res.partner'].concat(*(
            company.partner_id
            for company, created in zip(companies, created_partner)
            if created
        ))
        partners.action_l10n_sk_adopt_dic_participant()
        return companies
