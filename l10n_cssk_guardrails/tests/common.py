# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A Slovak and a Czech company, each with its own taxes, partners and
products, built on the GENERIC chart on purpose: the module must work without
any localization, so the fixtures cannot lean on one."""

from datetime import date

from odoo import Command

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

D1, D2 = date(2026, 10, 1), date(2026, 10, 31)
DAY = date(2026, 10, 15)


class GuardrailsCase(AccountTestInvoicingCommon):
    chart_template = "generic_coa"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.engine = cls.env["cssk.guardrail.engine"]
        cls.Rule = cls.env["cssk.guardrail.rule"]
        cls.eu = cls.env.ref("base.europe")
        cls.partners = cls._make_partners()
        cls.ctx = {code: cls._setup_country(code, rate, home_vat)
                   for code, rate, home_vat in (
                       ("SK", 23.0, "SK2020273893"),
                       ("CZ", 21.0, "CZ25596641"))}

    # ------------------------------------------------------------------
    @classmethod
    def _country(cls, code):
        return cls.env.ref("base.%s" % code.lower())

    @classmethod
    def _partner(cls, name, country=None, vat=None, **vals):
        partner = cls.env["res.partner"].with_context(no_vat_validation=True).create(
            dict({"name": name, "is_company": True,
                  "country_id": cls._country(country).id if country else False},
                 **vals))
        if vat:
            cls._set_vat(partner, vat)
        return partner

    @classmethod
    def _set_vat(cls, partner, vat):
        """Raw, so base_vat (when installed) neither rejects nor rewrites a
        deliberately wrong number — GR stays GR."""
        partner.flush_recordset()
        cls.env.cr.execute("UPDATE res_partner SET vat = %s WHERE id = %s",
                           (vat, partner.id))
        partner.invalidate_recordset(["vat"])

    @classmethod
    def _make_partners(cls):
        p = {}
        p["de_business"] = cls._partner("DE Business GmbH", "DE", "DE123456788")
        p["de_consumer"] = cls._partner("DE Consumer", "DE", is_company=False)
        p["at_supplier"] = cls._partner("AT Lieferant GmbH", "AT", "ATU12345675")
        p["at_novat"] = cls._partner("AT Kleinunternehmer", "AT")
        p["pl_nocountry"] = cls._partner("PL bez kraju", None, "PL5260001246")
        p["gr_badprefix"] = cls._partner("GR Etaireia", "GR", "GR094259216")
        p["at_hu_vat"] = cls._partner("AT mit HU-Nummer", "AT", "HU12892312")
        p["it_unprefixed"] = cls._partner("IT Senza prefisso", "IT", "00743110157")
        p["us_customer"] = cls._partner("US Inc", "US")
        return p

    @classmethod
    def _tag(cls, country, name):
        return cls.env["account.account.tag"].create({
            "name": name, "applicability": "taxes", "country_id": country.id})

    @classmethod
    def _tax(cls, ctx, name, amount, use, scope=False, invoice_tags=True,
             refund_tags=True, self_assessed=False, **vals):
        country = ctx["country"]

        def reps(tagged, prefix):
            tags = (cls._tag(country, "%s %s b" % (prefix, name)),
                    cls._tag(country, "%s %s t" % (prefix, name))) if tagged else (None, None)
            lines = [
                Command.create({"repartition_type": "base",
                                "tag_ids": [Command.set(tags[0].ids)] if tags[0] else []}),
                Command.create({"repartition_type": "tax", "factor_percent": 100,
                                "tag_ids": [Command.set(tags[1].ids)] if tags[1] else []}),
            ]
            if self_assessed:
                lines.append(Command.create(
                    {"repartition_type": "tax", "factor_percent": -100}))
            return lines

        return cls.env["account.tax"].create(dict({
            "name": "%s %s" % (ctx["code"], name),
            "amount": amount, "amount_type": "percent",
            "type_tax_use": use, "tax_scope": scope,
            "company_id": ctx["company"].id, "country_id": country.id,
            "tax_group_id": ctx["tax_group"].id,
            "invoice_repartition_line_ids": reps(invoice_tags, "inv"),
            "refund_repartition_line_ids": reps(refund_tags, "ref"),
        }, **vals))

    @classmethod
    def _setup_country(cls, code, rate, home_vat):
        country = cls._country(code)
        company = cls._create_company(
            name="Guardrails %s" % code, country_id=country.id,
            currency_id=cls.env.ref("base.EUR").id)
        company.account_fiscal_country_id = country
        company.partner_id.vat = home_vat
        data = cls.collect_company_accounting_data(company)
        ctx = {"code": code, "country": country, "company": company,
               "income": data["default_account_revenue"],
               "expense": data["default_account_expense"]}
        ctx["tax_group"] = cls.env["account.tax.group"].create({
            "name": "VAT %s" % code, "company_id": company.id,
            "country_id": country.id})
        ctx["vat"] = cls._tax(ctx, "%s%%" % rate, rate, "sale")
        ctx["eu_goods"] = cls._tax(ctx, "0% EU G", 0.0, "sale", "consu")
        ctx["eu_services"] = cls._tax(ctx, "0% EU S", 0.0, "sale", "service")
        ctx["vat_purchase"] = cls._tax(ctx, "%s%% P" % rate, rate, "purchase")
        ctx["rc_purchase"] = cls._tax(ctx, "%s%% EU RC" % rate, rate, "purchase",
                                      self_assessed=True)
        ctx["untagged_sale"] = cls._tax(ctx, "untagged", rate, "sale",
                                        invoice_tags=False, refund_tags=False)
        ctx["refund_untagged"] = cls._tax(ctx, "refund untagged", rate, "sale",
                                          refund_tags=False)
        ctx["not_subject"] = cls._tax(ctx, "0% NA", 0.0, "purchase",
                                      invoice_tags=False, refund_tags=False)
        ctx["home_business"] = cls._partner("%s domestic" % code, code, home_vat[:2] + "1" * (len(home_vat) - 2))
        ctx["foreign_registered_here"] = cls._partner(
            "DE company registered in %s" % code, "DE", home_vat)
        ctx["home_address"] = cls._partner("Domestic warehouse", code, is_company=False)
        ctx["goods"] = cls.env["product.product"].create(
            {"name": "Goods %s" % code, "type": "consu", "taxes_id": False,
             "supplier_taxes_id": False})
        ctx["service"] = cls.env["product.product"].create(
            {"name": "Service %s" % code, "type": "service", "taxes_id": False,
             "supplier_taxes_id": False})
        return ctx

    # ------------------------------------------------------------------
    @classmethod
    def _move(cls, ctx, partner, lines, move_type="out_invoice", day=DAY,
              post=True, **vals):
        sale = move_type.startswith("out_")
        account = ctx["income"] if sale else ctx["expense"]
        move = cls.env["account.move"].with_company(ctx["company"]).create(dict({
            "move_type": move_type,
            "partner_id": partner.id,
            "invoice_date": day,
            "date": day,
            # Explicit: with l10n_cz installed a Czech document's DUZP
            # defaults to TODAY, which moves it out of the tested period.
            "taxable_supply_date": day,
            "invoice_line_ids": [Command.create({
                "product_id": product.id,
                "name": product.name,
                "price_unit": 100.0,
                "account_id": account.id,
                "tax_ids": [Command.set(taxes.ids if taxes else [])],
            }) for product, taxes in lines],
        }, **vals))
        if post:
            move.action_post()
        return move

    def _rule(self, code):
        return self.Rule.search([("code", "=", code)])

    def _results(self, code, ctx, date_from=D1, date_to=D2, records=None):
        company = ctx["company"]
        return [res for _rule, res in self.engine.with_company(company).evaluate(
            self._rule(code), company, date_from, date_to, records=records)]

    def _fired_on(self, code, ctx, record, **kw):
        return [res for res in self._results(code, ctx, **kw)
                if res["record"] == record]

    def assertFires(self, code, ctx, record, **kw):
        self.assertTrue(self._fired_on(code, ctx, record, **kw),
                        "%s should fire on %s (%s)" % (code, record.display_name,
                                                       ctx["code"]))

    def assertSilent(self, code, ctx, record, **kw):
        self.assertFalse(self._fired_on(code, ctx, record, **kw),
                         "%s should not fire on %s (%s)" % (
                             code, record.display_name, ctx["code"]))

    def countries(self):
        """Both companies; every assertion message names the country."""
        return (self.ctx["SK"], self.ctx["CZ"])
