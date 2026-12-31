# -*- coding: utf-8 -*-
"""The Slovak Peppol participant identifier is 0245 + DIČ, not 9950 + IČ DPH."""

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSlovakPeppolEas(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sk = cls.env.ref('base.sk')

    def _partner(self, **vals):
        return self.env['res.partner'].create(
            {'name': "SK Subjekt s.r.o.", 'country_id': self.sk.id, **vals})

    def _stuck_on_9950(self):
        """A partner as databases hold them from before odoo/odoo#275798:
        core's old mapping put 9950 first, so a VAT payer was stored on
        9950 + IČ DPH, and no DIČ was recorded. Core's compute never revisits
        a valid code, so it stays there after the upgrade."""
        partner = self._partner(vat="SK2020317068")
        self.env.flush_all()
        self.env.cr.execute(
            """UPDATE res_partner
                  SET l10n_sk_dic = NULL, peppol_eas = '9950',
                      peppol_endpoint = 'SK2020317068'
                WHERE id = %s""", (partner.id,))
        partner.invalidate_recordset()
        return partner

    def test_the_default_scheme_is_0245_not_9950(self):
        """Core lists 9950 first for SK, so a VAT payer was identified by its
        IČ DPH. An access point rejects that as an unknown participant."""
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        self.assertEqual(partner.peppol_eas, '0245')
        self.assertEqual(partner.peppol_endpoint, "2020317068")

    def test_the_endpoint_is_the_dic_not_the_ico(self):
        """Core mapped 0245 to company_registry — the 8-digit IČO — under a
        code whose own label says DIČ."""
        partner = self._partner(
            company_registry="31333532", l10n_sk_dic="2020317068")
        self.assertEqual(partner.peppol_eas, '0245')
        self.assertEqual(partner.peppol_endpoint, "2020317068")
        self.assertNotEqual(partner.peppol_endpoint, "31333532")

    def test_a_non_vat_payer_still_gets_an_endpoint(self):
        """Registered for income tax, not for VAT: no IČ DPH exists, and the
        DIČ field is the only source. This is the case the field exists for."""
        partner = self._partner(l10n_sk_dic="2020317068")
        self.assertFalse(partner.vat)
        self.assertEqual(partner.peppol_eas, '0245')
        self.assertEqual(partner.peppol_endpoint, "2020317068")

    def test_odoo_fills_an_empty_dic_from_the_vat_number(self):
        """Upstream's call since odoo/odoo#275798, not ours: l10n_sk_peppol's
        compute fills an EMPTY DIČ from the IČ DPH minus its SK. Pinned so a
        change upstream shows up here."""
        partner = self._partner(vat="SK2020317068")
        self.assertEqual(partner.l10n_sk_dic, "2020317068")
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "2020317068"))

    def test_the_sandbox_case_that_withdrew_the_derivation(self):
        """The concrete number that made this a defect rather than a theory:
        a synthetic IČ DPH whose digits are not the firm's DIČ."""
        partner = self._partner(l10n_sk_dic="4536197514")
        partner.with_context(no_vat_validation=True).vat = "SK4536197523"
        self.assertEqual(partner.peppol_eas, '0245')
        self.assertEqual(
            partner.peppol_endpoint, "4536197514",
            "the recorded DIČ wins; the VAT digits are not the DIČ")

    def test_the_endpoint_follows_the_dic(self):
        """_peppol_eas_endpoint_depends must name l10n_sk_dic, or correcting a
        DIČ leaves a stale participant id behind."""
        partner = self._partner(l10n_sk_dic="2020317068")
        partner.l10n_sk_dic = "1111111111"
        self.assertEqual(partner.peppol_endpoint, "1111111111")

    def test_an_explicit_scheme_is_not_overridden(self):
        """Reordering the mapping changes the DEFAULT. A partner deliberately
        published under 9950 must stay there."""
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        partner.peppol_eas = '9950'
        partner.l10n_sk_dic = "1111111111"
        self.assertEqual(partner.peppol_eas, '9950')

    def test_core_maps_0245_to_the_dic(self):
        """What this module used to override, and core has done itself since
        odoo/odoo#275798: 0245 first, read from the DIČ. 9950 must still map
        to 'vat' for the import side that scans for that entry to recover a
        supplier's VAT from an inbound PartyIdentification. If this changes
        upstream, the removed overrides may be needed again."""
        from odoo.addons.account_edi_ubl_cii.models.account_edi_common import (
            EAS_MAPPING,
        )
        self.assertEqual(EAS_MAPPING['SK'], {'0245': 'l10n_sk_dic', '9950': 'vat'})

    def test_a_malformed_vat_is_refused_at_export(self):
        """'SK123' must not go out as the participant id '123'. A wrong
        identifier names somebody who is not the party.

        Odoo's compute now turns that VAT into the DIČ '123' itself, so the
        guard is the export: a Slovak DIČ is ten digits.

        ``no_vat_validation`` because base_vat refuses to store a malformed VAT,
        and the case worth covering is precisely a database that already holds
        one -- imported, or entered before the constraint existed.
        """
        partner = self.env['res.partner'].with_context(
            no_vat_validation=True,
        ).create({
            'name': "Zlý VAT s.r.o.", 'country_id': self.sk.id, 'vat': "SK123",
        })
        self.assertEqual(partner.vat, "SK123")
        constraints = self._constraints_for(partner)
        self.assertIn('l10n_sk_ubl_bis3_customer_dic_invalid', constraints)
        self.assertNotIn('l10n_sk_ubl_bis3_customer_dic_required', constraints)

    def test_the_scheme_does_not_flip_without_a_number(self):
        """_compute_peppol_endpoint keeps the previous endpoint when the new
        one is empty, so flipping to 0245 with no DIČ would leave an IČ DPH
        sitting there labelled as a DIČ."""
        partner = self._partner(company_registry="31333532")
        self.assertFalse(partner._l10n_sk_get_dic())
        self.assertNotEqual(partner.peppol_endpoint, "31333532")

    def test_the_sk_builder_outranks_the_generic_one(self):
        """Since SK joined PEPPOL_DEFAULT_COUNTRIES (odoo/odoo#275798) both
        formats offer SK, and min() by sequence decides. Equal sequences would fall
        back to dict order and drop the VS -> BT-83 mapping."""
        info = self.env['res.partner']._get_ubl_cii_formats_info()
        self.assertLess(
            info['ubl_bis3_sk']['sequence'], info['ubl_bis3']['sequence'])

    def test_export_refuses_a_dic_less_party_still_on_9950(self):
        """The case the first version of this constraint missed entirely.

        With no DIČ recorded, _compute_peppol_eas never promotes the partner to
        0245, so it keeps core's 9950 default — and a constraint gated on
        `peppol_eas == '0245'` sailed right past it. On one real agenda that was
        1076 of 1204 DIČ-less Slovak partners: they would have exported under
        the IČ DPH, wrong but well-formed, with nothing complaining.
        """
        partner = self._stuck_on_9950()
        self.assertEqual(partner.peppol_eas, '9950')
        self.assertFalse(partner._l10n_sk_get_dic())
        builder = self.env['account.edi.xml.ubl_sk']
        invoice = self.env['account.move'].new({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'company_id': self.env.company.id,
        })
        constraints = builder._l10n_sk_peppol_constraints(invoice, {})
        self.assertIn('l10n_sk_ubl_bis3_customer_dic_required', constraints)

    def test_export_accepts_another_scheme_when_the_dic_is_recorded(self):
        """The constraint asks for the NUMBER, not for a particular scheme, so
        a partner deliberately published under 9950 with its DIČ on file is
        not blocked — that is somebody's live registration."""
        partner = self._partner(l10n_sk_dic="2020317068")
        partner.peppol_eas = '9950'
        builder = self.env['account.edi.xml.ubl_sk']
        invoice = self.env['account.move'].new({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'company_id': self.env.company.id,
        })
        self.assertNotIn(
            'l10n_sk_ubl_bis3_customer_dic_required',
            builder._l10n_sk_peppol_constraints(invoice, {}))

    def test_export_refuses_a_slovak_party_without_a_dic(self):
        """With no derivation, a missing DIČ must fail at export with a message
        naming the partner -- not at the access point, where an unknown
        participant reads as a malformed request."""
        partner = self._partner(l10n_sk_dic="2020317068")
        self.assertEqual(partner.peppol_eas, '0245')
        partner.l10n_sk_dic = False
        builder = self.env['account.edi.xml.ubl_sk']
        invoice = self.env['account.move'].new({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'company_id': self.env.company.id,
        })
        constraints = builder._l10n_sk_peppol_constraints(invoice, {})
        self.assertIn('l10n_sk_ubl_bis3_customer_dic_required', constraints)
        self.assertIn(
            "DIČ", constraints['l10n_sk_ubl_bis3_customer_dic_required'])

    def test_adopting_the_dic_participant_is_re_runnable(self):
        """The gap the i6 run exposed: a partner given its DIČ *after* the
        upgrade keeps 9950, because that is a valid SK code and the compute
        treats it as chosen. 1003 of 1105 backfilled partners sat like that."""
        partner = self._stuck_on_9950()
        # As a migration or an SQL backfill would: past write(), which now
        # moves the partner itself.
        self.env.cr.execute(
            "UPDATE res_partner SET l10n_sk_dic = %s WHERE id = %s",
            ("2020317068", partner.id))
        partner.invalidate_recordset(['l10n_sk_dic'])
        self.assertEqual(partner.peppol_eas, '9950', "nothing moved it yet")
        partner.action_l10n_sk_adopt_dic_participant()
        self.assertEqual(partner.peppol_eas, '0245')
        self.assertEqual(partner.peppol_endpoint, "2020317068")

    def test_a_dic_filled_in_later_moves_the_partner_onto_0245(self):
        """Recording the DIČ is enough: nobody has to remember the action."""
        partner = self._stuck_on_9950()
        partner.l10n_sk_dic = "2020317068"
        self.assertEqual(partner.peppol_eas, '0245')
        self.assertEqual(partner.peppol_endpoint, "2020317068")

    def test_a_vat_filled_in_later_moves_the_partner_onto_0245(self):
        """Odoo derives the DIČ from the VAT inside the same write, so a write
        that names only 'vat' must move the partner too."""
        partner = self._stuck_on_9950()
        self.env.cr.execute(
            "UPDATE res_partner SET vat = NULL, peppol_endpoint = NULL WHERE id = %s",
            (partner.id,))
        partner.invalidate_recordset()
        self.assertEqual(partner.peppol_eas, '9950')
        partner.vat = "SK2020317068"
        self.assertEqual(partner.l10n_sk_dic, "2020317068")
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "2020317068"))

    def test_a_dic_filled_in_later_leaves_a_hand_set_endpoint_alone(self):
        partner = self._partner(vat="SK2020317068")
        partner.write({'peppol_eas': '9950', 'peppol_endpoint': "0123456789"})
        partner.l10n_sk_dic = "2020317068"
        self.assertEqual(partner.peppol_eas, '9950')

    def test_an_endpoint_typed_with_the_first_dic_is_kept(self):
        """One write that records the DIČ and types an endpoint: the move
        afterwards must not overwrite what was typed in that very write."""
        partner = self._stuck_on_9950()
        partner.write({'l10n_sk_dic': "2020317068", 'peppol_endpoint': "0123456789"})
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('9950', "0123456789"))

    def test_a_changed_dic_does_not_move_a_deliberate_9950(self):
        """9950 set while the DIČ was already known is a decision."""
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        partner.peppol_eas = '9950'
        partner.l10n_sk_dic = "2020317077"
        self.assertEqual(partner.peppol_eas, '9950')

    def test_installing_moves_partners_whose_dic_odoo_filled_in(self):
        """The module auto-installs with account_peppol into databases that
        already hold partners; l10n_sk_peppol has filled their DIČ in SQL and
        left them on 9950. The install hook moves them, as the migration does
        on upgrade; a hand-set endpoint stays."""
        from odoo.addons.l10n_sk_ubl_bis3 import post_init_hook
        stuck = self._stuck_on_9950()
        hand_set = self._partner(vat="SK2022749619")
        self.env.flush_all()
        self.env.cr.execute(
            """UPDATE res_partner SET l10n_sk_dic = %s, peppol_eas = '9950',
                      peppol_endpoint = '0123456789' WHERE id = %s""",
            ("2022749619", hand_set.id))
        self.env.cr.execute(
            "UPDATE res_partner SET l10n_sk_dic = %s WHERE id = %s",
            ("2020317068", stuck.id))
        self.env.invalidate_all()
        post_init_hook(self.env)
        self.assertEqual(
            (stuck.peppol_eas, stuck.peppol_endpoint), ('0245', "2020317068"))
        self.assertEqual(
            (hand_set.peppol_eas, hand_set.peppol_endpoint), ('9950', "0123456789"))

    def test_adopting_leaves_a_hand_set_endpoint_alone(self):
        """A typed endpoint is a deliberate registration. Only an empty one, or
        one matching what core derived from the VAT number, may be replaced."""
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        partner.write({'peppol_eas': '9950', 'peppol_endpoint': "0123456789"})
        partner.action_l10n_sk_adopt_dic_participant()
        self.assertEqual(partner.peppol_eas, '9950')
        self.assertEqual(partner.peppol_endpoint, "0123456789")

    def test_adopting_skips_a_partner_with_no_dic(self):
        partner = self._stuck_on_9950()
        partner.action_l10n_sk_adopt_dic_participant()
        self.assertEqual(partner.peppol_eas, '9950')
        self.assertNotEqual(partner.peppol_endpoint, "2020317068")

    def test_adopting_skips_a_dic_that_is_not_ten_digits(self):
        """Odoo derives the DIČ from whatever the IČ DPH holds. A trailing
        comma made the endpoint invalid and the write raised, which in the
        install hook aborted the install; a short DIČ would pass core's check
        and be published wrong. Both stay on 9950, and a good one beside them
        still moves."""
        bad = {}
        for dic in ("2022799724,", "202367886", "20222499402"):
            partner = self._stuck_on_9950()
            self.env.cr.execute(
                "UPDATE res_partner SET l10n_sk_dic = %s WHERE id = %s",
                (dic, partner.id))
            bad[dic] = partner
        good = self._stuck_on_9950()
        self.env.cr.execute(
            "UPDATE res_partner SET l10n_sk_dic = %s WHERE id = %s",
            ("2020317068", good.id))
        self.env.invalidate_all()
        moved = (good | self.env['res.partner'].concat(*bad.values())
                 ).action_l10n_sk_adopt_dic_participant()
        self.assertEqual(moved, good)
        self.assertEqual(
            (good.peppol_eas, good.peppol_endpoint), ('0245', "2020317068"))
        for dic, partner in bad.items():
            self.assertEqual(partner.peppol_eas, '9950', dic)
            self.assertEqual(partner.peppol_endpoint, "SK2020317068", dic)

    def test_installing_survives_a_malformed_vat_number(self):
        """The case that rolled an install back on a customer database: an
        IČ DPH stored as 'SK2022799724,' and the DIČ Odoo derived from it."""
        from odoo.addons.l10n_sk_ubl_bis3 import post_init_hook
        partner = self._stuck_on_9950()
        self.env.cr.execute(
            """UPDATE res_partner SET vat = 'SK2022799724,',
                      peppol_endpoint = 'SK2022799724,',
                      l10n_sk_dic = '2022799724,' WHERE id = %s""",
            (partner.id,))
        self.env.invalidate_all()
        post_init_hook(self.env)
        self.assertEqual(partner.peppol_eas, '9950')

    def test_adopting_replaces_odoo_18s_ico_endpoint(self):
        """Odoo 18.0 mapped 0245 to the IČO, so partners sit on 0245 + IČO.
        That is core's derivation, not a registration: the install moves them
        onto their DIČ. A different typed endpoint on 0245 stays."""
        from odoo.addons.l10n_sk_ubl_bis3 import post_init_hook
        old = self._partner(vat="SK2020317068", company_registry="36180564")
        typed = self._partner(vat="SK2022749619", company_registry="44405006")
        self.env.flush_all()
        self.env.cr.execute(
            """UPDATE res_partner SET peppol_eas = '0245',
                      peppol_endpoint = company_registry,
                      l10n_sk_dic = SUBSTRING(vat FROM 3)
                WHERE id IN %s""", ((old.id, typed.id),))
        self.env.cr.execute(
            "UPDATE res_partner SET peppol_endpoint = '0123456789' WHERE id = %s",
            (typed.id,))
        self.env.invalidate_all()
        post_init_hook(self.env)
        self.assertEqual(
            (old.peppol_eas, old.peppol_endpoint), ('0245', "2020317068"))
        self.assertEqual(typed.peppol_endpoint, "0123456789")

    def test_adopting_replaces_leftover_endpoints_core_derived(self):
        """'/' (derived from a VAT number of '/'), the IČ DPH written with a
        space, and the DIČ already under 9950 are core's leftovers, not
        registrations: each moves onto 0245 + DIČ."""
        for endpoint, vat in (("/", "SK2020317068"),
                              ("SK 2020317068", "SK2020317068"),
                              ("2020317068", "SK2020317068"),
                              # a former VAT payer: VAT number since removed
                              ("SK2020317068", None)):
            partner = self._stuck_on_9950()
            self.env.cr.execute(
                """UPDATE res_partner SET l10n_sk_dic = '2020317068', vat = %s,
                          peppol_endpoint = %s WHERE id = %s""",
                (vat, endpoint, partner.id))
            partner.invalidate_recordset()
            partner.action_l10n_sk_adopt_dic_participant()
            self.assertEqual(
                (partner.peppol_eas, partner.peppol_endpoint),
                ('0245', "2020317068"), endpoint)

    # -- a company is created through its partner, in two steps -------------
    # Core creates the partner without the DIČ and computes the scheme before
    # the related field writes it through (cssk-public#5).

    def test_control_contact_with_vat_and_dic(self):
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "2020317068"))

    def test_company_created_with_a_dic_unlike_its_vat(self):
        """The sandbox case on a company: the partner gets the DIČ derived
        from the IČ DPH first, then the real one written through."""
        company = self.env['res.company'].with_context(no_vat_validation=True).create({
            'name': "SK Firma s.r.o.", 'country_id': self.sk.id,
            'vat': "SK4536197523", 'income_tax_id': "4536197514"})
        partner = company.partner_id
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "4536197514"))

    def test_company_without_vat_gets_an_endpoint(self):
        company = self.env['res.company'].create({
            'name': "SK Neplatitel s.r.o.", 'country_id': self.sk.id,
            'income_tax_id': "2120000016"})
        partner = company.partner_id
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "2120000016"))

    def test_company_created_through_income_tax_id(self):
        """l10n_sk's own name for the same number takes the same path."""
        company = self.env['res.company'].create({
            'name': "SK Firma s.r.o.", 'country_id': self.sk.id,
            'vat': "SK2020317068", 'income_tax_id': "2020317068"})
        partner = company.partner_id
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "2020317068"))

    def test_company_on_an_existing_partner_keeps_its_scheme(self):
        """An existing contact's 9950 may be a decision; only partners core
        creates for the company are moved."""
        # 9950 chosen with the DIČ already on file: a DIČ filled in later now
        # moves a partner itself (test_a_dic_filled_in_later_moves_...).
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        partner.peppol_eas = '9950'
        self.assertEqual(partner.peppol_eas, '9950')
        self.env['res.company'].create({
            'name': "SK Firma s.r.o.", 'partner_id': partner.id})
        self.assertEqual(partner.peppol_eas, '9950')

    def test_adopting_is_reachable_from_the_contacts(self):
        action = self.env.ref('l10n_sk_ubl_bis3.action_server_adopt_dic_participant')
        self.assertEqual(action.binding_model_id.model, 'res.partner')
        partner = self._stuck_on_9950()
        self.env.cr.execute(
            "UPDATE res_partner SET l10n_sk_dic = %s WHERE id = %s",
            ("2020317068", partner.id))
        partner.invalidate_recordset(['l10n_sk_dic'])
        self.assertEqual(partner.peppol_eas, '9950')
        action.with_context(
            active_model='res.partner', active_ids=partner.ids).run()
        self.assertEqual(
            (partner.peppol_eas, partner.peppol_endpoint), ('0245', "2020317068"))

    def test_a_derived_endpoint_is_shown_not_typed(self):
        """0245 and 9950 take the endpoint from the DIČ and the IČ DPH already
        on the contact; typed a second time it could disagree with them."""
        partner = self._partner(vat="SK2020317068", l10n_sk_dic="2020317068")
        self.assertTrue(partner.l10n_sk_peppol_endpoint_derived)
        partner.peppol_eas = '9950'
        self.assertTrue(partner.l10n_sk_peppol_endpoint_derived)
        foreign = self.env['res.partner'].create({
            'name': "Cizí s.r.o.", 'country_id': self.env.ref('base.cz').id,
            'vat': "CZ12345679"})
        self.assertFalse(foreign.l10n_sk_peppol_endpoint_derived,
                         "another country's scheme stays editable")
        partner.peppol_eas = '0088'
        self.assertFalse(partner.l10n_sk_peppol_endpoint_derived,
                         "a scheme with no source field on the contact stays editable")

    def test_the_form_labels_the_address_and_locks_a_derived_endpoint(self):
        arch = self.env['res.partner'].get_view(
            self.env.ref('account.view_partner_property_form').id)['arch']
        self.assertIn('name="l10n_sk_peppol_address"', arch)
        self.assertRegex(arch, r'name="peppol_endpoint"[^>]*readonly="l10n_sk_peppol_endpoint_derived"')

    # -------------------------------------------------------------------------
    # § 74 address and a Company ID that is not an IČO
    # -------------------------------------------------------------------------

    def _constraints_for(self, partner):
        invoice = self.env['account.move'].new({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'company_id': self.env.company.id,
        })
        return self.env['account.edi.xml.ubl_sk']._l10n_sk_peppol_constraints(invoice, {})

    def test_export_refuses_a_slovak_party_with_an_incomplete_address(self):
        partner = self._partner(l10n_sk_dic="2020317068")
        partner.write({'street': "Hlavná 1", 'city': "Bratislava", 'zip': "81101"})
        self.assertNotIn(
            'l10n_sk_ubl_bis3_customer_address_required', self._constraints_for(partner))

        partner.write({'street': False, 'zip': "  "})
        constraints = self._constraints_for(partner)
        message = constraints['l10n_sk_ubl_bis3_customer_address_required']
        self.assertIn(partner.display_name, message)
        # A foreign party is core's business (BR-09 / BR-11 ask for the country).
        self.assertNotIn(
            'l10n_sk_ubl_bis3_customer_address_required',
            self._constraints_for(self._foreign_partner_without_address()))

    def _foreign_partner_without_address(self):
        return self.env['res.partner'].create({
            'name': "CZ Odberatel s.r.o.", 'is_company': True,
            'country_id': self.env.ref('base.cz').id,
        })

    def test_export_refuses_a_company_id_that_is_not_an_ico(self):
        partner = self._partner(l10n_sk_dic="2020317068")
        partner.write({'street': "Hlavná 1", 'city': "Bratislava", 'zip': "81101"})
        for value, refused in (
            ("36421928", False), ("36 421 928", False), ("123456", False), (False, False),
            ("HRB 12345", True), ("123456789", True),
        ):
            partner.company_registry = value
            self.assertEqual(
                'l10n_sk_ubl_bis3_customer_ico_invalid' in self._constraints_for(partner),
                refused, value)
