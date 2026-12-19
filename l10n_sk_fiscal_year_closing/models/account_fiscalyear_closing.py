# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import logging

from odoo import Command, _, api, fields, models

from .account_chart_template import (
    SK_CLOSING_JOURNAL_CODE,
    SK_CLOSING_JOURNAL_NAME_SK,
    SK_CLOSING_JOURNAL_XMLID,
)

_logger = logging.getLogger(__name__)

SK_CLOSING_ACCOUNT_CODE = "702000"  # Konečný účet súvahový
SK_OPENING_ACCOUNT_CODE = "701000"  # Začiatočný účet súvahový
SK_PL_ACCOUNT_CODE = "710000"  # Účet ziskov a strát
SK_RESULT_APPROVAL_ACCOUNT_CODE = "431000"  # Výsledok hospodárenia v schvaľovaní


class AccountFiscalyearClosingConfig(models.Model):
    _inherit = "account.fiscalyear.closing.config"

    def _l10n_sk_is_sk(self):
        self.ensure_one()
        return self.fyc_id.company_id.chart_template == "sk"

    def _mapping_move_lines_get(self):
        """Mirror every closed account on the závierkový účet, not just the net.

        The generic engine posts ONE destination line carrying the *net* of all
        source accounts. On a complete balance sheet that net is zero, so 702
        would not appear in the entry at all — the assets would simply be
        contra-posed against the liabilities. Mechanically balanced, but it is
        not the Slovak závierka: 702 *Konečný účet súvahový* is precisely the
        account every súvahový účet is closed against, and it must carry the
        counter-entry for each of them (its own total then being zero by the
        bilančná rovnosť, not by omission).

        So for SK we pair each source line with its mirror on the destination.
        """
        move_lines = super()._mapping_move_lines_get()
        if not self._l10n_sk_is_sk():
            return move_lines

        dest_ids = {m.dest_account_id.id for m in self.mapping_ids if m.dest_account_id}
        if not dest_ids:
            return move_lines

        # Each mapping has its own destination, so resolve source account ->
        # destination per mapping rather than assuming a single one. Our SK
        # template does use one destination per config, but a hand-edited
        # closing may not, and mirroring everything onto the first mapping's
        # destination would post a plausible-but-wrong allocation.
        dest_by_source = {}
        for mapping in self.mapping_ids.filtered("dest_account_id"):
            src_accounts = self.env["account.account"].search(
                [
                    ("company_ids", "in", self.fyc_id.company_id.ids),
                    ("code", "=ilike", mapping.src_accounts),
                ]
            )
            for account in src_accounts:
                dest_by_source.setdefault(account.id, mapping.dest_account_id)

        # Drop the engine's netted destination line(s); we re-emit per account.
        source_lines = [line for line in move_lines if line.get("account_id") not in dest_ids]

        mirrored = []
        for line in source_lines:
            mirrored.append(line)
            dest_account = dest_by_source.get(line.get("account_id"))
            if not dest_account:
                # No mapping claims this account: leave the engine's own
                # balancing behaviour alone rather than inventing a counterpart.
                continue
            counter = dict(
                line,
                account_id=dest_account.id,
                debit=line.get("credit") or 0.0,
                credit=line.get("debit") or 0.0,
            )
            # Only carry amount_currency when the source line actually had one.
            # Passing amount_currency=0 on a line with no foreign currency makes
            # Odoo derive the balance FROM it and zero the line, silently
            # unbalancing the entry.
            if line.get("amount_currency"):
                counter["amount_currency"] = -line["amount_currency"]
            else:
                counter.pop("amount_currency", None)
            mirrored.append(counter)
        return mirrored

    def inverse_move_prepare(self):
        """Reopen through 701, and reopen the result on 431, not on 710.

        The engine builds the opening move by plainly reversing the closing one,
        which would leave **702** as the counterpart on both sides and put the
        year's result back on **710**. Slovak practice uses a matching pair —
        the year closes on *Konečný účet súvahový* (702) and reopens on
        *Začiatočný účet súvahový* (701) — so that counterpart is swapped.

        The result is the other half. The closing carries it from 710 to 702
        (§ 8 ods. 2 písm. f) opatrenia MF SR č. 23054/2002-92), and a plain
        reversal would reopen it on 710, a závierkový účet with no place in
        the new year. § 7 ods. 3 says where it goes instead: "Pri otvorení
        účtov sa výsledok hospodárenia bezprostredne predchádzajúceho účtovného
        obdobia zaúčtuje na účte 431 - Výsledok hospodárenia v schvaľovaní" —
        zisk 701 / 431, strata 431 / 701. Reversing the 710 ↔ 702 pair and
        swapping both accounts gives exactly that, with the sign carried over.
        """
        move_ids = super().inverse_move_prepare()
        if not move_ids or self.move_type != "opening":
            return move_ids
        company = self.fyc_id.company_id
        if company.chart_template != "sk":
            return move_ids

        Account = self.env["account.account"]

        def account(code):
            return Account.search(
                [("company_ids", "in", company.ids), ("code", "=", code)],
                limit=1,
            )

        closing_account = account(SK_CLOSING_ACCOUNT_CODE)
        opening_account = account(SK_OPENING_ACCOUNT_CODE)
        moves = self.env["account.move"].browse(move_ids)
        if not (closing_account and opening_account):
            _logger.warning(
                "SK závierka: účet %s alebo %s chýba, otvorenie zostáva na 702.",
                SK_CLOSING_ACCOUNT_CODE,
                SK_OPENING_ACCOUNT_CODE,
            )
            # Leave the reversal whole rather than half-converted: a 702 /
            # 431 opening is neither the engine's entry nor the Slovak one.
            return move_ids
        lines = moves.line_ids.filtered(
            lambda line: line.account_id == closing_account
        )
        if lines:
            lines.account_id = opening_account

        pl_account = account(SK_PL_ACCOUNT_CODE)
        result_lines = moves.line_ids.filtered(
            lambda line: pl_account and line.account_id == pl_account
        )
        if result_lines:
            approval_account = account(SK_RESULT_APPROVAL_ACCOUNT_CODE)
            if approval_account:
                result_lines.account_id = approval_account
            else:
                _logger.warning(
                    "SK závierka: účet %s chýba, výsledok hospodárenia sa "
                    "otvára na %s.",
                    SK_RESULT_APPROVAL_ACCOUNT_CODE,
                    SK_PL_ACCOUNT_CODE,
                )
        return move_ids


class AccountFiscalyearClosing(models.Model):
    _inherit = "account.fiscalyear.closing"

    @api.model
    def _l10n_sk_closing_journal(self, company, create=False):
        """The SK chart's journal for the closing and reopening entries.

        Found by its chart xmlid, else by code (a company that loaded the
        chart before this module did not get it from the template). With
        ``create``, one is made and handed to the statements for exclusion.
        """
        journal = self.env.ref(
            f"account.{company.id}_{SK_CLOSING_JOURNAL_XMLID}",
            raise_if_not_found=False,
        )
        if not journal:
            journal = self.env["account.journal"].search(
                [("company_id", "=", company.id),
                 ("code", "=", SK_CLOSING_JOURNAL_CODE)],
                limit=1,
            )
            if journal and not self._l10n_sk_holds_closings_only(journal):
                # The company's own UZAV, with ordinary entries in it: leaving
                # it out of the statements would drop those entries too. The
                # closing falls back to the engine default, and the pre-close
                # check says why.
                return self.env["account.journal"]
        if not journal and create:
            journal = self.env["account.journal"].create({
                "name": _("Year-end closing"),
                "code": SK_CLOSING_JOURNAL_CODE,
                "type": "general",
                "show_on_dashboard": False,
                "company_id": company.id,
            })
            if self.env["res.lang"]._lang_get("sk_SK"):
                journal.update_field_translations(
                    "name", {"sk_SK": SK_CLOSING_JOURNAL_NAME_SK})
            self.env["ir.model.data"]._update_xmlids([{
                "xml_id": f"account.{company.id}_{SK_CLOSING_JOURNAL_XMLID}",
                "record": journal,
                "noupdate": True,
            }])
        if journal and create and self._l10n_sk_holds_closings_only(journal):
            self._l10n_sk_exclude_from_statements(journal)
        return journal

    @api.model
    def _l10n_sk_holds_closings_only(self, journal):
        """Whether every entry in ``journal`` belongs to a closing — the only
        kind of journal the statements can leave out whole."""
        return not self.env["account.move"].sudo().search_count([
            ("journal_id", "=", journal.id),
            ("fyc_id", "=", False),
        ], limit=1)

    @api.model
    def _l10n_sk_exclude_from_statements(self, journals):
        """Add ``journals`` to the company's year-end closing journals, which
        the statutory statements and the income-tax return leave out.

        That field belongs to ``l10n_cssk_core``, which this module does not
        depend on; without it there is nothing to register with.
        """
        for company in journals.company_id:
            if "l10n_cssk_closing_journal_ids" not in company._fields:
                continue
            missing = journals.filtered(
                lambda j, c=company: j.company_id == c
            ) - company.l10n_cssk_closing_journal_ids
            if missing:
                company.sudo().l10n_cssk_closing_journal_ids = [
                    Command.link(journal.id) for journal in missing
                ]

    def _get_default_journal(self, company):
        """The SK closing journal rather than MISC.

        Only looked up, never created: this runs from the template onchange.
        """
        if company.chart_template == "sk":
            journal = self._l10n_sk_closing_journal(company)
            if journal:
                return journal
        return super()._get_default_journal(company)

    def _l10n_sk_shared_closing_journals(self):
        """Journals of this closing that also hold ordinary entries.

        The statements leave the closing out by journal, so a closing posted
        into such a journal is counted in, and the year's Súvaha comes out
        empty — or the ordinary entries are left out with it.
        """
        self.ensure_one()
        journals = self.move_config_ids.filtered("enabled").journal_id
        if not journals:
            return journals
        return journals.filtered(
            lambda journal: not self._l10n_sk_holds_closings_only(journal))

    def button_post(self):
        """Hand the closing's journal to the statements for exclusion."""
        res = super().button_post()
        for closing in self.filtered(
            lambda c: c.company_id.chart_template == "sk"
        ):
            journals = closing.move_config_ids.filtered("enabled").journal_id
            self._l10n_sk_exclude_from_statements(
                journals - closing._l10n_sk_shared_closing_journals()
            )
        return res

    l10n_sk_pre_close_warning = fields.Text(
        string="Before closing the year",
        compute="_compute_l10n_sk_pre_close_warning",
    )

    @api.depends("company_id", "date_start", "date_end", "state")
    def _compute_l10n_sk_pre_close_warning(self):
        for closing in self:
            issues = (
                closing._l10n_sk_pre_close_issues()
                if closing.state in ("draft", "calculated")
                and closing.date_start
                and closing.date_end
                and closing.company_id.account_fiscal_country_id.code == "SK"
                else []
            )
            closing.l10n_sk_pre_close_warning = "\n".join(issues) or False

    def _l10n_sk_pre_close_issues(self):
        """What an accountant has to look at before the year is closed.

        Advisory only: each item can have a legitimate explanation. Modules
        that may be absent are looked up by name, so the check runs on every
        combination of Community, OCA and Enterprise.
        """
        self.ensure_one()
        env = self.env
        company = self.company_id
        period = [
            ("company_id", "=", company.id),
            ("date", ">=", self.date_start),
            ("date", "<=", self.date_end),
        ]
        issues = []
        Move = env["account.move"].sudo()
        draft = Move.search_count(period + [("state", "=", "draft")])
        if draft:
            issues.append(_("%(count)s draft journal entries.", count=draft))
        gaps = Move.search_count(
            period + [("state", "=", "posted"), ("made_sequence_gap", "=", True)]
        )
        if gaps:
            issues.append(_("%(count)s gaps in document numbering.", count=gaps))
        for prefix, label in (
            ("431", _("profit or loss awaiting approval")),
            ("395", _("internal settlement")),
            ("261", _("cash in transit")),
        ):
            accounts = env["account.account"].sudo().with_company(company).search(
                [("company_ids", "in", company.id), ("code", "=like", prefix + "%")]
            )
            balance = sum(
                env["account.move.line"].sudo().search([
                    ("account_id", "in", accounts.ids),
                    ("company_id", "=", company.id),
                    ("parent_state", "=", "posted"),
                    ("date", "<=", self.date_end),
                ]).mapped("balance")
            )
            if not company.currency_id.is_zero(balance):
                issues.append(_(
                    "Account %(prefix)s (%(label)s) has a balance of %(balance).2f.",
                    prefix=prefix, label=label, balance=balance,
                ))
        shared = self._l10n_sk_shared_closing_journals()
        if shared and "l10n_cssk_closing_journal_ids" in company._fields:
            issues.append(_(
                "The closing is set to post into %(journals)s, which also holds "
                "ordinary entries. The financial statements leave the closing out "
                "by journal, so they cannot leave it out there: use the "
                "\"Year-end closing\" journal.",
                journals=", ".join(shared.mapped("display_name")),
            ))
        if "hr.payslip" in env:
            payslips = env["hr.payslip"].sudo().search_count([
                ("company_id", "=", company.id),
                ("state", "=", "draft"),
                ("date_to", ">=", self.date_start),
                ("date_to", "<=", self.date_end),
            ])
            if payslips:
                issues.append(_("%(count)s draft payslips.", count=payslips))
        if "account.asset.line" in env:
            depreciation = env["account.asset.line"].sudo().search_count([
                ("company_id", "=", company.id),
                ("type", "=", "depreciate"),
                ("init_entry", "=", False),
                ("move_id", "=", False),
                ("line_date", ">=", self.date_start),
                ("line_date", "<=", self.date_end),
                ("asset_id.state", "=", "open"),
            ])
            if depreciation:
                issues.append(
                    _("%(count)s depreciation lines not posted.", count=depreciation)
                )
        if "cssk.vat.return" in env:
            Return = env["cssk.vat.return"].sudo()
            year_returns = Return.search([
                ("company_id", "=", company.id),
                ("date_to", ">=", self.date_start),
                ("date_to", "<=", self.date_end),
            ])
            if year_returns and not year_returns.filtered(
                lambda r: r.date_to == self.date_end
                and r.state in ("exported", "submitted")
            ):
                issues.append(_("The VAT return for the last period is not filed."))
        return issues
