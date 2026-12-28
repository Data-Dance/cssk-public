# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
#
# Annual tax reconciliation (roční zúčtování záloh na daň z příjmů ze závislé
# činnosti, §38ch / §38ča ZDP). The employer performs it, on the employee's
# written request (Žádost) filed by 15 Feb of the following year, for employees
# who had income only from this employer (or bring a Potvrzení from others).
#
# Procedure (§38ch odst. 1-5, computed per §16 / §35ba / §35c):
#   1. Annual tax base = Σ the year's monthly tax bases (gross). Payslips
#      taxed by the withholding tax stay out, income and tax alike: that
#      income is a separate tax base (§ 6 odst. 4) and row 1 of the form
#      "Výpočet daně a daňového zvýhodnění" (25 5460/1) leaves it out, unless
#      the employee made the declaration after the year (§ 38k odst. 7).
#   2. minus nezdanitelné části základu daně (§15): state-supported old-age
#      products (penzijní/DPS/DIP + životní pojištění, joint cap 48 000),
#      mortgage interest (cap 150 000), gifts/dary (cap 30 % of the base).
#      NB: union dues and further-education exams were §15 items until 2023 but
#      were REPEALED by the 2024 consolidation package, so they are recorded for
#      documentation only and NOT deducted for tax years >= 2024.
#   3. Base rounded DOWN to whole 100 Kč (§16 odst. 1); annual tax 15 % up to
#      36x průměrná mzda, 23 % above it.
#   4. minus roční slevy na dani (§35ba): sleva na poplatníka 30 840 (always in
#      full), na manžela/manželku, ZTP/P, invalidita -> daň po slevě (>= 0).
#   5. minus roční daňové zvýhodnění na děti (§35c): the part up to the tax is a
#      sleva; the surplus is the roční daňový bonus (if annual income reaches
#      6x minimum wage).
#   6. Compared with Σ advances actually withheld after the monthly slevy and
#      child sleva -> rozdíl na dani; the annual bonus compared with the
#      monthly bonuses already paid -> rozdíl na daňovém bonusu. The two are
#      set off against each other (§ 35d odst. 7; rows 28, 30 and 31 of the
#      form): bonuses paid in excess reduce the tax overpayment. The positive
#      sum is the doplatek ze zúčtování; a negative one is NOT collected
#      (§ 35d odst. 8).
#   7. Previous employers in the year (§ 38ch odst. 4): their income,
#      advances and bonuses come from the employee's Potvrzení o zdanitelných
#      příjmech and are entered here; they count as if paid by this employer.
#   8. Statutory minimums: the annual bonus is claimable only from 100 Kč
#      (§ 35c odst. 3), and the přeplatek + doplatek na bonusu is paid only
#      when together MORE than 50 Kč (§ 35d odst. 8, § 38ch odst. 5).
#
# Sources (2025 & 2026 figures / procedure, confirmed):
#   https://financnisprava.gov.cz/cs/dane/dane/dan-z-prijmu/zamestnanci-zamestnavatele/obecne-informace
#   https://www.pruvodcepodnikanim.cz/clanek/slevy-na-dani-a-nezdanitelne-polozky-2025/
#   https://www.pruvodcepodnikanim.cz/clanek/slevy-na-dani-a-nezdanitelne-polozky-2026/
#   https://www.podnikatel.cz/clanky/od-jake-vyse-mzdy-a-prijmu-se-bude-v-roce-2026-platit-23-sazba-dane-z-prijmu/
#   https://www.praceamzda.cz/clanky/19249/rocni-zuctovani-dane-za-rok-2025

from datetime import date

from odoo import api, fields, models
from odoo.exceptions import UserError


class HrPayrollCzAnnualTaxRecon(models.Model):
    _name = "hr.payroll.cz.annual.tax.recon"
    _description = "CZ Annual Tax Reconciliation"
    _order = "year desc, employee_id"

    name = fields.Char(compute="_compute_name", store=True)
    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="cascade")
    company_id = fields.Many2one(
        "res.company", required=True,
        default=lambda self: self.env.company)
    currency_id = fields.Many2one(
        related="company_id.currency_id", readonly=True)
    year = fields.Integer(
        required=True, default=lambda self: date.today().year - 1,
        help="Tax year that is being reconciled.")
    state = fields.Selection(
        [("draft", "Draft"), ("computed", "Computed"), ("done", "Settled")],
        default="draft", required=True)

    # --- §15 nezdanitelné části základu daně (annual inputs) ---------------
    l10n_cz_pension_contrib = fields.Monetary(
        "Pension / DPS / DIP Contributions",
        help="Contributions to state-supported old-age products (supplementary "
             "pension insurance / supplementary pension savings / DIP). Jointly with "
             "life insurance capped at 48 000 CZK/year (§15(5)).")
    l10n_cz_life_insurance = fields.Monetary(
        "Life insurance",
        help="Private life-insurance premiums. Jointly with pension "
             "contributions capped at 48 000 CZK/year (§15(6)).")
    l10n_cz_mortgage_interest = fields.Monetary(
        "Mortgage interest",
        help="Interest on a housing loan, capped at 150 000 CZK/year "
             "(300 000 for loans taken before 2021 - simplification: 150 000). "
             "§15(3)-(4).")
    l10n_cz_gifts = fields.Monetary(
        "Gifts (§15(1))",
        help="Value of donations; deductible from 1 000 CZK / 2 % of the base "
             "up to 30 % of the base.")
    l10n_cz_union_dues = fields.Monetary(
        "Union dues",
        help="Repealed by the 2024 consolidation package - recorded for "
             "documentation only, NOT deducted for years >= 2024.")
    l10n_cz_education = fields.Monetary(
        "Further-education exams",
        help="Repealed by the 2024 consolidation package - recorded for "
             "documentation only, NOT deducted for years >= 2024.")
    # --- § 38ch odst. 4: previous employers' Potvrzení -------------------
    l10n_cz_prev_income = fields.Monetary(
        "Previous employers: taxable income",
        help="Income from dependent activity paid by previous employers in "
             "the year, from their Potvrzení o zdanitelných příjmech "
             "(§ 38j odst. 3). Added to the annual tax base (§ 38ch odst. 4).")
    l10n_cz_prev_advances = fields.Monetary(
        "Previous employers: advances withheld",
        help="Advances withheld by previous employers after the monthly "
             "credits, from their Potvrzení. Counted with this employer's "
             "own advances when the overpayment is worked out.")
    l10n_cz_prev_bonus_paid = fields.Monetary(
        "Previous employers: child bonuses paid",
        help="Monthly child tax bonuses paid by previous employers, from "
             "their Potvrzení.")
    # The spouse the credit is claimed for. The monthly employer report
    # (JMHZ, attributes 10420-10430 and 10539-10542) identifies them and the
    # child under 3 that made the claim possible, so the amount alone is not
    # enough to report it.
    l10n_cz_spouse_first_name = fields.Char("Spouse: first name")
    l10n_cz_spouse_surname = fields.Char("Spouse: surname")
    l10n_cz_spouse_birthday = fields.Date("Spouse: date of birth")
    l10n_cz_spouse_birth_number = fields.Char(
        "Spouse: birth number",
        help="Leave empty for a spouse with no Czech birth number; the date "
             "of birth then identifies them.")
    l10n_cz_spouse_ztpp = fields.Boolean(
        "Spouse holds ZTP/P",
        help="The spouse was granted a ZTP/P card; the credit is doubled for "
             "the months at whose start this was so.")
    l10n_cz_spouse_months = fields.Integer(
        "Spouse credit: months",
        help="Months at whose start the employee lived in one household with "
             "the spouse and a maintained child under 3 (§ 35ba odst. 1 "
             "písm. b) ZDP).")
    l10n_cz_spouse_ztpp_months = fields.Integer(
        "Spouse credit: of which ZTP/P months")
    l10n_cz_performed_date = fields.Date(
        "Performed on",
        help="When the reconciliation was done. Set when it is first "
             "computed. A reconciliation paid out on a payslip is reported "
             "in the monthly employer report of that payslip's month; one "
             "with nothing to pay out, in the month of this date.")
    l10n_cz_retro_declaration = fields.Boolean(
        "Declaration made after the year (§ 38k odst. 7)",
        help="The employee made the taxpayer declaration for the year only "
             "afterwards, by 15 February (§ 38k odst. 7 ZDP). The income "
             "taxed by the withholding tax then enters the reconciliation "
             "and the tax withheld counts with the advances. Otherwise "
             "that income is a separate tax base and stays out "
             "(§ 6 odst. 4).")
    l10n_cz_spouse_credit = fields.Monetary(
        "Spouse credit",
        help="Annual spouse tax credit (24 840; 49 680 for a ZTP/P "
             "spouse). Enter the eligible amount: the spouse's own income must "
             "be below 68 000 CZK/year and (since 2024) the couple must care for "
             "a child under 3. §35ba(1)(b).")

    # --- Computed results (stored) ----------------------------------------
    l10n_cz_annual_gross_base = fields.Monetary(
        "Annual Gross Tax Base", readonly=True)
    l10n_cz_nontaxable_total = fields.Monetary(
        "Non-taxable Deductions (§15)", readonly=True)
    l10n_cz_annual_tax_base = fields.Monetary(
        "Annual Tax Base (rounded)", readonly=True)
    l10n_cz_annual_tax = fields.Monetary("Annual Tax (§16)", readonly=True)
    l10n_cz_annual_slevy = fields.Monetary(
        "Annual Credits (§35ba)", readonly=True)
    l10n_cz_annual_tax_after_slevy = fields.Monetary(
        "Tax after Credits", readonly=True)
    l10n_cz_annual_child_benefit = fields.Monetary(
        "Child Tax Credit (§35c)", readonly=True)
    l10n_cz_annual_final_tax = fields.Monetary(
        "Final Annual Tax", readonly=True)
    l10n_cz_annual_bonus = fields.Monetary(
        "Annual Child Bonus Entitlement", readonly=True)
    l10n_cz_advances_withheld = fields.Monetary(
        "Advances Withheld (net of monthly credits)", readonly=True)
    l10n_cz_bonus_paid = fields.Monetary(
        "Monthly Bonus Already Paid", readonly=True)
    l10n_cz_overpayment = fields.Monetary(
        "Overpayment", readonly=True,
        help="Tax overpayment left after monthly child bonuses paid in "
             "excess were set off against it (§ 35d odst. 7 ZDP), paid to "
             "the employee in the March payslip. An underpayment is not "
             "collected through the annual reconciliation.")
    l10n_cz_bonus_doplatek = fields.Monetary(
        "Bonus top-up", readonly=True,
        help="Annual child bonus not yet paid monthly, less a tax "
             "underpayment (§ 35d odst. 7 ZDP).")
    l10n_cz_settlement_total = fields.Monetary(
        "Settlement Total", readonly=True,
        help="Overpayment + bonus top-up actually paid; posted onto a "
             "payslip via the ANNUAL_TAX_SETTLEMENT salary rule (increases "
             "net pay). Zero when the two together are 50 Kč or less: "
             "§ 35d odst. 8 / § 38ch odst. 5 ZDP pay them out only above "
             "50 Kč.")
    l10n_cz_settlement_payslip_id = fields.Many2one(
        "hr.payslip", "Settlement Payslip",
        domain="[('employee_id', '=', employee_id), ('state', '=', 'draft')]",
        help="Draft payslip the settlement is paid with — at the latest the "
             "March payslip after the tax year (§ 35d odst. 8 ZDP).")

    # 19.0 dropped _sql_constraints silently: the list was never created.
    _employee_year_uniq = models.Constraint(
        "unique(employee_id, year, company_id)",
        "An annual reconciliation already exists for this employee and year.")

    @api.depends("employee_id", "year")
    def _compute_name(self):
        for rec in self:
            rec.name = "%s / %s (%s)" % (
                self.env._("Annual tax reconciliation"),
                rec.year,
                rec.employee_id.name or "?",
            )

    # -- Engine-specific accessors -----------------------------------------

    def _l10n_cz_recon_version(self):
        """Return the record carrying the CZ payroll flags.

        The 19.0 port keeps the OCA payroll engine but stores the CZ fields on
        the employee version (hr.version, the 19.0 successor of hr.contract).
        """
        self.ensure_one()
        return self.employee_id.version_id

    def _l10n_cz_rule_parameter(self, code):
        self.ensure_one()
        return self.env["hr.rule.parameter"]._get_parameter_value(
            code, date(self.year, 12, 31))

    def _l10n_cz_child_entitlement(self):
        """The year's child tax benefit, month by month (§ 35c ZDP): each
        month's children (the child records, else the counts of the version
        in force on the month's first day) at that month's rate. A child
        born in September is four months, not twelve."""
        self.ensure_one()
        Parameter = self.env["hr.rule.parameter"]
        total = 0.0
        for month in range(1, 13):
            first = date(self.year, month, 1)
            version = self.employee_id._get_version(first)
            total += version._l10n_cz_child_benefit(
                first, lambda code, day=first: Parameter._get_parameter_value(code, day))
        return total

    def _l10n_cz_year_payslips(self):
        """The employee's done payslips for the tax year."""
        self.ensure_one()
        return self.env["hr.payslip"].search([
            ("employee_id", "=", self.employee_id.id),
            ("state", "=", "done"),
            ("date_from", ">=", date(self.year, 1, 1)),
            ("date_to", "<=", date(self.year, 12, 31)),
        ])

    def _l10n_cz_sum_lines(self, payslips, codes):
        """Return {code: Σ line total} across the payslip recordset.

        A refund keeps the positive lines of the payslip it refunds, so it
        counts negative: the two cancel out."""
        return {c: sum(p._l10n_cz_refund_sign() * p.get_salary_line_total(c)
                       for p in payslips)
                for c in codes}

    # -- Reconciliation ----------------------------------------------------
    # § 35c odst. 3 ZDP: the annual child bonus is claimable from 100 Kč.
    _L10N_CZ_ANNUAL_BONUS_MIN = 100.0
    # § 35d odst. 8 / § 38ch odst. 5 ZDP: refund + bonus top-up paid out only
    # when together more than 50 Kč.
    _L10N_CZ_SETTLEMENT_MIN = 50.0

    @staticmethod
    def _l10n_cz_set_off(tax_diff, bonus_diff):
        """§ 35d odst. 7 ZDP, rows 28 and 30-32 of the form 25 5460/1: the
        difference on tax (advances less the tax) and the difference on the
        bonus (annual bonus less the monthly bonuses paid) are set off
        against each other. Returns the tax overpayment and the bonus
        top-up that remain; nothing when the sum is negative, because an
        underpayment is not collected (§ 35d odst. 8)."""
        total = tax_diff + bonus_diff
        if total <= 0:
            return 0.0, 0.0
        overpayment = min(max(tax_diff, 0.0), total)
        return overpayment, total - overpayment

    def action_compute(self):
        for rec in self:
            rec._l10n_cz_compute_one()
            if not rec.l10n_cz_performed_date:
                rec.l10n_cz_performed_date = fields.Date.context_today(rec)
        return True

    def _l10n_cz_compute_one(self):
        self.ensure_one()
        version = self._l10n_cz_recon_version()
        payslips = self._l10n_cz_year_payslips()
        # § 6 odst. 4 ZDP: income taxed by the withholding tax is a separate
        # tax base, settled by that tax. It enters only when the employee
        # made the declaration afterwards (§ 38k odst. 7), and then the tax
        # withheld counts with the advances.
        if not self.l10n_cz_retro_declaration:
            payslips = payslips.filtered(lambda slip: not any(
                line.code == "WHTAX" for line in slip.line_ids))
        sums = self._l10n_cz_sum_lines(
            payslips,
            ["TAXBASE", "INCOMETAX", "TAXCREDIT", "CHILDBEN", "CHILDBONUS",
             "WHTAX"])

        # § 38ch odst. 4: income, advances and bonuses from previous
        # employers (their Potvrzení) count as if paid here.
        gross_base = sums["TAXBASE"] + self.l10n_cz_prev_income
        # INCOMETAX and WHTAX line totals are stored negative (a deduction);
        # TAXCREDIT and CHILDBEN are positive lines that offset the advance.
        advances_gross = -sums["INCOMETAX"] - sums["WHTAX"]
        advances_net = (advances_gross - sums["TAXCREDIT"] - sums["CHILDBEN"]
                        + self.l10n_cz_prev_advances)
        bonus_paid = sums["CHILDBONUS"] + self.l10n_cz_prev_bonus_paid

        # -- §15 non-taxable parts (union dues / education repealed from 2024) --
        pension_cap = self._l10n_cz_rule_parameter("l10n_cz_pension_max_year")
        if self.year < 2024:
            # § 15 odst. 5 and 6 ZDP as worded to 2023: penzijní spoření and
            # životní pojištění each had their own cap, which the 2023 value
            # of the parameter holds
            pension_life = (min(self.l10n_cz_pension_contrib, pension_cap)
                            + min(self.l10n_cz_life_insurance, pension_cap))
        else:
            # § 15a ZDP from 2024: one cap for the products together
            pension_life = min(
                self.l10n_cz_pension_contrib + self.l10n_cz_life_insurance,
                pension_cap)
        mortgage = min(
            self.l10n_cz_mortgage_interest,
            self._l10n_cz_rule_parameter("l10n_cz_mortgage_max_year"))
        gift_pct = self._l10n_cz_rule_parameter("l10n_cz_gift_max_pct")
        gifts = min(self.l10n_cz_gifts, gift_pct / 100.0 * gross_base)
        nontaxable = pension_life + mortgage + max(gifts, 0.0)
        if self.year < 2024:
            nontaxable += self.l10n_cz_union_dues + self.l10n_cz_education

        # -- Annual tax base rounded DOWN to whole 100 Kč (§16 odst. 1) --
        base_raw = max(gross_base - nontaxable, 0.0)
        tax_base = int(base_raw // 100) * 100

        thr = self._l10n_cz_rule_parameter("l10n_cz_tax_threshold_year")
        r1 = self._l10n_cz_rule_parameter("l10n_cz_tax_rate_1")
        r2 = self._l10n_cz_rule_parameter("l10n_cz_tax_rate_2")
        annual_tax = (r1 / 100.0 * min(tax_base, thr)
                      + r2 / 100.0 * max(tax_base - thr, 0))
        # § 146 odst. 1 daňového řádu: the tax is rounded up to whole crowns.
        annual_tax = -(-round(annual_tax, 2) // 1)

        # -- §35ba personal credits (poplatník always in full) --
        slevy = self._l10n_cz_rule_parameter("l10n_cz_credit_taxpayer_year")
        slevy += self.l10n_cz_spouse_credit
        if version.l10n_cz_claim_ztpp:
            slevy += self._l10n_cz_rule_parameter("l10n_cz_credit_ztpp_year")
        if version.l10n_cz_disability == "1_2":
            slevy += self._l10n_cz_rule_parameter("l10n_cz_credit_disab_12_year")
        elif version.l10n_cz_disability == "3":
            slevy += self._l10n_cz_rule_parameter("l10n_cz_credit_disab_3_year")
        tax_after_slevy = max(annual_tax - slevy, 0.0)

        # -- §35c child tax benefit + annual daňový bonus --
        entitlement = self._l10n_cz_child_entitlement()
        child_benefit = min(entitlement, tax_after_slevy)
        final_tax = tax_after_slevy - child_benefit
        bonus_min = self._l10n_cz_rule_parameter("l10n_cz_bonus_min_income_year")
        bonus_claimable = gross_base >= bonus_min
        if bonus_claimable:
            annual_bonus = max(entitlement - tax_after_slevy, 0.0)
        else:
            annual_bonus = 0.0
        # § 35c odst. 3: "Poplatník může daňový bonus uplatnit, pokud jeho
        # výše činí alespoň 100 Kč."
        if annual_bonus < self._L10N_CZ_ANNUAL_BONUS_MIN:
            annual_bonus = 0.0

        # -- Settlement (přeplatek + doplatek na bonusu; nedoplatek not taken) --
        # § 35d odst. 7: the difference on tax and the difference on the
        # bonus are set off against each other, so monthly bonuses paid above
        # the annual bonus reduce the tax overpayment. Below six times the
        # minimum wage there is no annual bonus, but the monthly bonuses paid
        # are kept (§ 35d odst. 6): the difference on the bonus is 0 (row 30
        # of the form).
        tax_diff = advances_net - final_tax
        bonus_diff = annual_bonus - bonus_paid if bonus_claimable else 0.0
        overpayment, bonus_doplatek = self._l10n_cz_set_off(
            tax_diff, bonus_diff)
        # § 35d odst. 8 / § 38ch odst. 5: paid only when "více než 50 Kč".
        settlement = overpayment + bonus_doplatek
        if settlement <= self._L10N_CZ_SETTLEMENT_MIN:
            settlement = 0.0

        self.write({
            "l10n_cz_annual_gross_base": gross_base,
            "l10n_cz_nontaxable_total": nontaxable,
            "l10n_cz_annual_tax_base": tax_base,
            "l10n_cz_annual_tax": annual_tax,
            "l10n_cz_annual_slevy": slevy,
            "l10n_cz_annual_tax_after_slevy": tax_after_slevy,
            "l10n_cz_annual_child_benefit": child_benefit,
            "l10n_cz_annual_final_tax": final_tax,
            "l10n_cz_annual_bonus": annual_bonus,
            "l10n_cz_advances_withheld": advances_net,
            "l10n_cz_bonus_paid": bonus_paid,
            "l10n_cz_overpayment": overpayment,
            "l10n_cz_bonus_doplatek": bonus_doplatek,
            "l10n_cz_settlement_total": settlement,
            "state": "computed",
        })

    # -- Posting the settlement onto a payslip -----------------------------

    def _l10n_cz_settlement_input_vals(self, payslip):
        """Input-line vals for the ANNUAL_TAX_SETTLEMENT rule (OCA idiom:
        free-form input keyed by ``code``)."""
        self.ensure_one()
        return {
            "name": self.name,
            "code": "ANNUAL_TAX_SETTLEMENT",
            "amount": self.l10n_cz_settlement_total,
            "contract_id": payslip.contract_id.id,
        }

    def action_post_settlement(self):
        """Form button: post onto the payslip chosen on the record."""
        self.ensure_one()
        if self.state != "computed":
            raise UserError(self.env._(
                "Compute the reconciliation before posting it."))
        if not self.l10n_cz_settlement_total:
            raise UserError(self.env._(
                "There is nothing to pay: the overpayment and the bonus "
                "top-up together are 50 Kč or less, which the Income Tax "
                "Act does not pay out (§ 35d odst. 8, § 38ch odst. 5)."))
        if not self.l10n_cz_settlement_payslip_id:
            raise UserError(self.env._(
                "Choose the draft payslip the settlement is paid with."))
        self.action_post_to_payslip(self.l10n_cz_settlement_payslip_id)
        return True

    def action_post_to_payslip(self, payslip):
        """Post the settlement onto ``payslip`` (usually the March slip) and
        recompute it, so the ANNUAL_TAX_SETTLEMENT line increases net pay."""
        self.ensure_one()
        payslip.ensure_one()
        vals = self._l10n_cz_settlement_input_vals(payslip)
        existing = payslip.input_line_ids.filtered(
            lambda l: l.code == "ANNUAL_TAX_SETTLEMENT")
        if existing:
            existing.write({"amount": vals["amount"], "name": vals["name"]})
        else:
            payslip.write({"input_line_ids": [(0, 0, vals)]})
        payslip.compute_sheet()
        # The monthly employer report (JMHZ) reports the reconciliation in
        # the month of the payslip that paid it out.
        self.write({"state": "done", "l10n_cz_settlement_payslip_id": payslip.id})
        return payslip
