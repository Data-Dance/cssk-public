# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
#
# Ročné zúčtovanie preddavkov na daň z príjmov zo závislej činnosti (§38 zákona
# č. 595/2003 Z. z. o dani z príjmov). The employer performs the annual tax
# reconciliation on the employee's written request (Žiadosť o vykonanie RZ,
# submitted by 15 February of the following year) for employees who had only
# Slovak dependent-activity (employment) income in the tax year.
#
# The record is keyed per (employee, tax year). It gathers the year's monthly
# tax bases (Σ TAXBASE), advance income tax withheld (Σ preddavky) and child
# bonus already paid from the employee's monthly payslips, then recomputes the
# annual tax liability using the ANNUAL statutory figures — the annual NČZD with
# its high-income taper, the annual progressive tax bands, and the annual child
# bonus entitlement — and compares it to what was withheld to produce a
# preplatok (refund) or nedoplatok (underpayment).
#
# Confirmed 2025/2026 annual figures (cited in data/hr_rule_parameter_data.xml):
#   * NČZD na daňovníka 2025 = 5 753,79 € (21× ŽM 273,99); full up to a tax base
#     of 25 426,27 €, then 12 110,36 − ¼ × base, reaching 0 at 48 441,43 €.
#     Finančná správa "Nezdaniteľná časť základu dane na daňovníka za rok 2025"
#     <https://podpora.financnasprava.sk/844317>, podnikajte.sk
#     "Nezdaniteľné časti základu dane 2025".
#   * 2026 = 5 966,73 € (21× ŽM 284,13); full up to 26 083,13 € (91,8× ŽM),
#     then 14 661,11 − ⅓ × base (51,6× ŽM), reaching 0 at 43 983,33 €.
#   * 19 %/25 % annual band boundary 2025 = 48 441,43 € (176,8× ŽM 273,99).
#     2026 reform bands 154,8×/212,4×/264,0× ŽM (19/25/30/35 %).
#   * DDS / III. pilier annual cap = 180 € (§11 ods. 8 ZDP); NČZD na manželku up
#     to 5 260,61 € (19,2× ŽM 273,99) — both are annual inputs on the record.
#     podnikajte.sk "Ročné zúčtovanie dane 2026 (za rok 2025)".
#
# NOTE: ročné zúčtovanie zdravotného poistenia (the annual health-insurance
# reconciliation) is a SEPARATE, insurer-side procedure (§19 zákona
# č. 580/2004 Z. z.) performed by the health insurer, not the employer — it is
# out of scope for this payroll model.

from datetime import date

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_round

from odoo.addons.l10n_sk_hr_payroll_base.models.hr_version import birth_number_key

# Salary-rule codes read from the monthly payslips.
L10N_SK_TAXBASE_CODE = "TAXBASE"
L10N_SK_INCOMETAX_CODES = ("INCOMETAX", "INCOMETAX19", "INCOMETAX25")
L10N_SK_CHILD_BONUS_CODE = "CHILD_BONUS"
# Input code the settlement salary rule is driven by.
L10N_SK_SETTLEMENT_INPUT_CODE = "ANNUAL_TAX_SETTLEMENT"


class L10nSkTaxReconciliation(models.Model):
    _name = "l10n.sk.tax.reconciliation"
    _description = "Slovak Annual Tax Reconciliation"
    _order = "year desc, employee_id"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
    )
    year = fields.Integer(
        string="Tax Year",
        required=True,
        default=lambda self: fields.Date.context_today(self).year - 1,
    )
    state = fields.Selection(
        [("draft", "Draft"), ("computed", "Computed"), ("posted", "Posted")],
        default="draft",
        required=True,
    )
    gather_from_payslips = fields.Boolean(
        string="Gather from Payslips",
        default=True,
        help="When set, computing the reconciliation reads the annual tax base, "
        "advance tax and child bonus already paid from the employee's monthly "
        "payslips of the tax year. Untick to enter those totals manually.",
    )

    # --- Gathered / entered annual totals ----------------------------------
    annual_tax_base = fields.Monetary(
        string="Annual Tax Base",
        help="Sum of the monthly income tax bases (Σ (gross − employee "
        "insurance)) for the tax year.",
    )
    annual_advance_tax = fields.Monetary(
        string="Advance Tax Withheld",
        help="Sum of the monthly income tax advances withheld during the year.",
    )
    annual_child_bonus_paid = fields.Monetary(
        string="Child Tax Bonus Paid",
        help="Sum of the child tax bonus already paid out monthly.",
    )

    # --- Annual reconciliation inputs (per §38 / §11 ZDP) ------------------
    pension_annual = fields.Monetary(
        string="Pension at 1 January (yearly)",
        compute="_compute_pension_annual",
        store=True,
        readonly=False,
        help="Yearly old-age, early old-age or service pension, 13th included, "
        "that the employee drew at the start of the year (§ 11 ods. 6 ZDP). "
        "Taken from the contract version in force on 1 January; correct it "
        "here to what the employee declared. The taxpayer's NČZD is reduced "
        "by it, to nothing when the pension is higher.",
    )
    nczd_spouse = fields.Monetary(
        string="Spouse Non-taxable Part (NČZD)",
        help="Annual non-taxable part for a spouse (§11 ods. 3 ZDP), up to "
        "5 260,61 € for 2025 (19.2× subsistence minimum), reduced by the spouse's "
        "own income and tapered for high earners. Enter the eligible amount.",
    )
    dds_contributions = fields.Monetary(
        string="Supplementary Pension Contributions (DDS, 3rd pillar)",
        help="Supplementary pension savings (3rd pillar) contributions paid in "
        "the year; deductible from the tax base up to the annual cap of 180 € "
        "(§11 ods. 8 ZDP). Amounts above the cap are ignored.",
    )
    employee_premium = fields.Monetary(
        string="Employee Premium",
        help="Employee premium (§32a ZDP), if the employee qualifies. Added to "
        "the settlement as a credit. Usually 0.",
    )
    assigns_tax_share = fields.Boolean(
        string="Assigns a Share of Tax (§ 50, § 50aa)",
        help="The employee asked for the confirmation of tax paid in order to "
        "assign a share of it (§ 50, § 50aa ZDP). The tax then has to be paid "
        "in full, so an underpayment of 5 € or less is withheld as well "
        "(§ 38 ods. 7 ZDP).",
    )
    asignacia_note = fields.Char(
        string="Tax Assignation Note (2%/3%)",
        help="Informational note for the 2 %/3 % tax assignation (§50 ZDP) — "
        "the share of paid tax the employee may assign to an NGO. Not computed "
        "here; recorded for the employer's annual tax payment certificate.",
    )

    # --- Computed annual results -------------------------------------------
    nczd_taxpayer = fields.Monetary(
        string="Taxpayer Non-taxable Part (NČZD)",
        compute="_compute_reconciliation",
        store=True,
    )
    nczd_total = fields.Monetary(
        string="Total Non-taxable Part (NČZD)",
        compute="_compute_reconciliation",
        store=True,
    )
    taxable_base = fields.Monetary(
        string="Taxable Base",
        compute="_compute_reconciliation",
        store=True,
    )
    annual_tax = fields.Monetary(
        string="Annual Tax",
        compute="_compute_reconciliation",
        store=True,
    )
    child_bonus_entitlement = fields.Monetary(
        string="Child Tax Bonus Entitlement",
        compute="_compute_reconciliation",
        store=True,
    )
    tax_underpayment_waived = fields.Monetary(
        string="Tax Underpayment Not Withheld",
        compute="_compute_reconciliation",
        store=True,
        help="An underpayment of tax of 5 € or less is not withheld (§ 38 "
        "ods. 7 ZDP). It is first set off against the child tax bonus still "
        "to be paid; what is left is withheld only when the employee assigns "
        "a share of tax.",
    )
    result_amount = fields.Monetary(
        string="Overpayment (+) / Underpayment (−)",
        compute="_compute_reconciliation",
        store=True,
        help="Positive = overpayment (refund credited to the employee); "
        "negative = underpayment (withheld).",
    )
    result_type = fields.Selection(
        [("none", "Settled"), ("preplatok", "Overpayment"), ("nedoplatok", "Underpayment")],
        compute="_compute_reconciliation",
        store=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
    )

    # --- Settlement posting -------------------------------------------------
    settlement_payslip_id = fields.Many2one(
        "hr.payslip",
        string="Settlement Payslip",
        help="Payslip of the annual-reconciliation month onto which the "
        "overpayment/underpayment is posted (via the ANNUAL_TAX_SETTLEMENT input).",
    )
    settlement_line_posted = fields.Boolean(readonly=True)

    # Odoo 19 ignores ``_sql_constraints``; the declaration has to be a
    # models.Constraint or the table silently has no unique index at all.
    _employee_year_uniq = models.Constraint(
        "unique (employee_id, year, company_id)",
        "An annual tax reconciliation already exists for this employee and "
        "year.",
    )

    # ------------------------------------------------------------------
    # one reconciliation for one taxpayer
    # ------------------------------------------------------------------
    def _l10n_sk_person_records(self):
        """The employee records this reconciliation covers.

        Its own, and the records taxed together with it
        (``hr.employee.l10n_sk_tax_principal_id``): the annual reconciliation
        is the taxpayer's (§ 38 zákona č. 595/2003 Z. z.), so it takes the
        income of all the person's relationships with the employer.
        """
        self.ensure_one()
        employee = self.employee_id.sudo()
        return employee | employee.l10n_sk_tax_linked_ids

    @api.constrains("employee_id", "year", "company_id")
    def _check_l10n_sk_one_reconciliation_per_person(self):
        for rec in self:
            employee = rec.employee_id.sudo()
            principal = employee.l10n_sk_tax_principal_id
            if principal:
                raise ValidationError(_(
                    "%(employee)s is taxed together with %(principal)s. Make "
                    "the annual tax reconciliation for %(principal)s: it "
                    "gathers the payslips of both records.",
                    employee=employee.display_name,
                    principal=principal.display_name,
                ))
            key = birth_number_key(employee.identification_id)
            if not key:
                continue
            others = self.sudo().search([
                ("id", "!=", rec.id),
                ("year", "=", rec.year),
                ("company_id", "=", rec.company_id.id),
            ])
            for other in others:
                if birth_number_key(other.employee_id.sudo().identification_id) == key:
                    raise ValidationError(_(
                        "%(employee)s and %(other)s have the same birth "
                        "number, and %(other)s already has an annual tax "
                        "reconciliation for %(year)s. A taxpayer has one "
                        "reconciliation a year (§ 38 zákona č. 595/2003 "
                        "Z. z.). To gather the payslips of both records in "
                        "it, choose Taxed Together With on one of them.",
                        employee=employee.display_name,
                        other=other.employee_id.display_name,
                        year=rec.year,
                    ))

    @api.depends("employee_id", "year")
    def _compute_name(self):
        for rec in self:
            rec.name = _("Annual tax reconciliation %(name)s / %(year)s") % {
                "name": rec.employee_id.name or "?",
                "year": rec.year,
            }

    # ------------------------------------------------------------------
    # Statutory parameter accessor (dated, at year end)
    # ------------------------------------------------------------------
    @api.depends("employee_id", "year")
    def _compute_pension_annual(self):
        """The yearly pension from the contract version in force on 1 January.

        Recomputed only when the employee or the year changes, so an amount
        corrected here is kept, and a later edit of the version does not move
        a reconciliation already made.
        """
        for rec in self:
            employee = rec.employee_id
            if not employee or not rec.year:
                rec.pension_annual = 0.0
                continue
            try:
                version = rec._l10n_sk_annual_january_tax_version()
            except UserError:
                # action_compute raises the same message with its context.
                version = employee._get_version(date(rec.year, 1, 1))
            rec.pension_annual = version.l10n_sk_nczd_pension_annual or 0.0

    @api.constrains("pension_annual")
    def _check_pension_annual(self):
        for rec in self:
            if rec.pension_annual < 0:
                raise UserError(_("The pension at 1 January cannot be negative."))

    def _l10n_sk_rule_parameter(self, code):
        """Return the dated statutory parameter ``code`` at the tax-year end."""
        self.ensure_one()
        return self.env["hr.rule.parameter"]._get_parameter_value(
            code, date(self.year, 12, 31)
        )

    # ------------------------------------------------------------------
    # Core computation (pure, shared across both SK payroll builds)
    # ------------------------------------------------------------------
    @api.depends(
        "annual_tax_base",
        "annual_advance_tax",
        "annual_child_bonus_paid",
        "nczd_spouse",
        "dds_contributions",
        "pension_annual",
        "employee_premium",
        "assigns_tax_share",
        "year",
        "employee_id",
    )
    def _compute_reconciliation(self):
        for rec in self:
            if not rec.employee_id or not rec.year:
                rec.nczd_taxpayer = rec.nczd_total = rec.taxable_base = 0.0
                rec.annual_tax = rec.child_bonus_entitlement = 0.0
                rec.tax_underpayment_waived = rec.result_amount = 0.0
                rec.result_type = "none"
                continue
            base = max(0.0, rec.annual_tax_base)

            # --- NČZD na daňovníka (annual) with the high-income taper -----
            full = rec._l10n_sk_rule_parameter("l10n_sk_nczd_annual")
            threshold = rec._l10n_sk_rule_parameter("l10n_sk_nczd_taper_threshold")
            if base <= threshold:
                nczd_tp = full
            else:
                # § 11 ods. 2 písm. b): const minus a quarter of the base
                # until 2025, minus a THIRD from 2026 — the divisor is dated.
                const = rec._l10n_sk_rule_parameter("l10n_sk_nczd_taper_const")
                divisor = rec._l10n_sk_rule_parameter("l10n_sk_nczd_taper_divisor")
                nczd_tp = max(0.0, const - base / divisor)
            # § 11 ods. 6: a pension drawn at the start of the year (13th
            # included) reduces the amount above; one higher than it removes
            # it altogether.
            nczd_tp = max(0.0, nczd_tp - (rec.pension_annual or 0.0))
            nczd_tp = round(nczd_tp, 2)

            # --- Other NČZD: na manželku + DDS (capped) --------------------
            dds_cap = rec._l10n_sk_rule_parameter("l10n_sk_dds_annual_cap")
            dds = min(max(0.0, rec.dds_contributions), dds_cap)
            spouse = max(0.0, rec.nczd_spouse)
            nczd_total = round(nczd_tp + spouse + dds, 2)

            taxable = max(0.0, round(base - nczd_total, 2))

            # --- Annual progressive tax bands ------------------------------
            bands = rec._l10n_sk_rule_parameter("l10n_sk_income_tax_bands_annual")
            tax = 0.0
            prev = 0.0
            for band_rate, ceiling in bands:
                if taxable > prev:
                    tax += (min(taxable, ceiling) - prev) * band_rate
                prev = ceiling
            # § 47 zákona 595/2003 Z. z.: a following five rounds upward.
            annual_tax = float_round(tax, precision_digits=2)

            # --- Annual child bonus entitlement (cap + taper) --------------
            entitlement = rec._l10n_sk_annual_child_bonus(base)
            # § 33 ods. 11 as in force to 31. 12. 2024: a bonus the employer
            # granted during the year is kept when the recomputation gives
            # less. From January 2025 (§ 52zzzb ods. 6) the difference is
            # taken back; the switch is the dated parameter.
            if rec._l10n_sk_rule_parameter("l10n_sk_child_bonus_keep_granted"):
                entitlement = max(entitlement, round(rec.annual_child_bonus_paid, 2))

            # --- Settlement ------------------------------------------------
            tax_settlement = round(rec.annual_advance_tax - annual_tax, 2)
            bonus_settlement = round(entitlement - rec.annual_child_bonus_paid, 2)
            waived = rec._l10n_sk_underpayment_not_withheld(
                -tax_settlement, bonus_settlement)
            result = round(
                tax_settlement + waived + bonus_settlement
                + max(0.0, rec.employee_premium), 2
            )

            rec.nczd_taxpayer = nczd_tp
            rec.nczd_total = nczd_total
            rec.taxable_base = taxable
            rec.annual_tax = annual_tax
            rec.child_bonus_entitlement = entitlement
            rec.tax_underpayment_waived = waived
            rec.result_amount = result
            if result > 0.005:
                rec.result_type = "preplatok"
            elif result < -0.005:
                rec.result_type = "nedoplatok"
            else:
                rec.result_type = "none"

    def _l10n_sk_underpayment_not_withheld(self, underpayment, bonus_due):
        """The part of a tax underpayment that § 38 ods. 7 ZDP leaves unpaid.

        Only an underpayment over the limit (5 €) is withheld from the wage.
        A smaller one is set off against the child bonus still to be paid in
        the settlement; what the bonus does not cover is withheld only from
        an employee who assigns a share of tax (§ 50, § 50aa). A bonus taken
        back is not an underpayment of tax and is not touched. The bonus on
        paid interest (§ 33a), which the statute sets off as well, is not
        part of this settlement.
        """
        self.ensure_one()
        limit = self._l10n_sk_rule_parameter("l10n_sk_tax_underpayment_not_withheld")
        if underpayment <= 0.0 or underpayment > limit or self.assigns_tax_share:
            return 0.0
        return round(underpayment - min(underpayment, max(0.0, bonus_due)), 2)

    def _l10n_sk_annual_child_bonus(self, base):
        """Annual daňový bonus entitlement, with the per-child taper and cap.

        § 33 ods. 11 ZDP reduces the bonus "na každé jedno vyživované dieťa"
        by 1/10 of the excess over the threshold, so the reduction is taken
        from EACH child's annual bonus (floored at 0 per child) before the
        § 33 ods. 6 %-of-base cap is applied.
        """
        self.ensure_one()
        n_young, n_teen, n_adult = self._l10n_sk_children_counts()
        # A dependent child of 18 or over: 2023 and 2024 only (§ 52zzp ods. 4
        # and 5); it counts for the percentage limit while it has a bonus.
        adult = self._l10n_sk_rule_parameter("l10n_sk_child_bonus_over_18") * 12
        if not adult:
            n_adult = 0
        n = n_young + n_teen + n_adult
        if n <= 0:
            return 0.0
        young = self._l10n_sk_rule_parameter("l10n_sk_child_bonus_under_15") * 12
        teen = self._l10n_sk_rule_parameter("l10n_sk_child_bonus_15_18") * 12
        reduction = 0.0
        cb_threshold = self._l10n_sk_rule_parameter(
            "l10n_sk_child_bonus_taper_threshold"
        )
        if base > cb_threshold:
            coeff = self._l10n_sk_rule_parameter("l10n_sk_child_bonus_taper_coeff")
            reduction = coeff * (base - cb_threshold)
        amount = (
            n_young * max(0.0, young - reduction)
            + n_teen * max(0.0, teen - reduction)
            + n_adult * max(0.0, adult - reduction)
        )
        caps = self._l10n_sk_rule_parameter("l10n_sk_child_bonus_pct_caps")
        cap_pct = caps[min(n, len(caps)) - 1]
        amount = min(amount, base * cap_pct / 100.0)
        return round(max(0.0, amount), 2)

    def _l10n_sk_children_counts(self):
        """Children counts (< 15 / 15–17 / 18 and over) from the employee's latest contract."""
        self.ensure_one()
        contract = self._l10n_sk_reference_contract()
        if not contract:
            return 0, 0, 0
        return (
            contract.l10n_sk_children_under_15 or 0,
            contract.l10n_sk_children_15_18 or 0,
            contract.l10n_sk_children_over_18 or 0,
        )

    def _l10n_sk_reference_contract(self):
        """The record carrying the l10n_sk_children_* fields (contract/version).

        On the 18.0 build this is an ``hr.contract`` (``employee.contract_id`` /
        ``payslip.contract_id``); on the 19.0 port it is an ``hr.version``. The
        ``getattr`` fallbacks keep this model identical across both builds.
        """
        self.ensure_one()
        # The record's own payslips: the children are entered on it, not on
        # the records taxed together with it.
        slips = self._l10n_sk_year_payslips().filtered(
            lambda slip: slip.employee_id == self.employee_id)
        if slips:
            return slips.sorted("date_from")[-1].contract_id
        return getattr(self.employee_id, "version_id", False) or getattr(
            self.employee_id, "contract_id", False
        )

    # ------------------------------------------------------------------
    # Gathering from the monthly payslips
    # ------------------------------------------------------------------
    def _l10n_sk_annual_january_tax_version(self):
        """Return the native January tax fact for this annual reconciliation.

        Extensions with separately reviewed annual facts can override this
        reader without changing employment dates or monthly payroll. They
        remain responsible for the fact's employee, company and tax year.
        The default preserves the employee's dated declaration reader.
        """
        self.ensure_one()
        return self.employee_id._l10n_sk_january_tax_version(
            self.year, self.company_id or self.employee_id.company_id,
            date(self.year, 12, 31))

    def _l10n_sk_year_payslips(self):
        self.ensure_one()
        return self.env["hr.payslip"].search(
            [
                ("company_id", "=", self.company_id.id),
                # The person's records: this one and those taxed with it.
                ("employee_id", "in", self._l10n_sk_person_records().ids),
                ("date_to", ">=", date(self.year, 1, 1)),
                ("date_to", "<=", date(self.year, 12, 31)),
                ("state", "=", "done"),
                ("id", "!=", self.settlement_payslip_id.id),
            ]
        )

    def action_compute(self):
        for rec in self:
            version = rec._l10n_sk_annual_january_tax_version()
            if version:
                if version.company_id != rec.company_id:
                    raise UserError(_("Review the employee's 1 January pension version in the payroll company."))
                flag = version.l10n_sk_tax_pensioner
                if ((flag and rec.pension_annual <= 0) or (not flag and rec.pension_annual > 0)
                        or (not flag and version.l10n_sk_pension_type in ("old_age", "early_old_age", "service_at_age"))):
                    raise UserError(_("Reconcile the 1 January tax pension flag and the reviewed yearly pension amount before annual reconciliation."))
            if rec.gather_from_payslips:
                base = advance = bonus = 0.0
                for slip in rec._l10n_sk_year_payslips():
                    # A refund repeats the refunded payslip's positive lines
                    # as a credit note: it takes them back.
                    sign = -1 if slip.credit_note else 1
                    for line in slip.line_ids:
                        if line.code == L10N_SK_TAXBASE_CODE:
                            base += sign * line.total
                        elif line.code in L10N_SK_INCOMETAX_CODES:
                            advance += -sign * line.total  # withheld tax stored negative
                        elif line.code == L10N_SK_CHILD_BONUS_CODE:
                            bonus += sign * line.total
                rec.annual_tax_base = round(base, 2)
                rec.annual_advance_tax = round(advance, 2)
                rec.annual_child_bonus_paid = round(bonus, 2)
            rec.state = "computed"
        return True

    # ------------------------------------------------------------------
    # Posting the settlement onto a payslip
    # ------------------------------------------------------------------
    def action_post_settlement(self):
        for rec in self:
            if not rec.settlement_payslip_id:
                raise UserError(
                    _("Set the settlement payslip before posting the result.")
                )
            payslip = rec.settlement_payslip_id
            existing = payslip.input_line_ids.filtered(
                lambda i: i.code == L10N_SK_SETTLEMENT_INPUT_CODE
            )
            existing.unlink()
            rec._l10n_sk_create_settlement_input(payslip)
            payslip.compute_sheet()
            rec.settlement_line_posted = True
            rec.state = "posted"
        return True

    def _l10n_sk_create_settlement_input(self, payslip):
        """Create the ANNUAL_TAX_SETTLEMENT input (OCA free-code input model)."""
        self.ensure_one()
        self.env["hr.payslip.input"].create(
            {
                "payslip_id": payslip.id,
                "contract_id": payslip.contract_id.id,
                "name": _("Annual tax reconciliation %s") % self.year,
                "code": L10N_SK_SETTLEMENT_INPUT_CODE,
                "amount": self.result_amount,
                "sequence": 10,
            }
        )
