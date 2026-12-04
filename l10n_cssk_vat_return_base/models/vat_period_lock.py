# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""A submitted VAT return locks its period.

Once a return is filed, a document changed in its period makes the filed
return wrong after the fact, and the way forward is an additional return
(SK dodatočné, CZ dodatečné), not an edit. Odoo has the mechanism for that
already: the company's **tax return lock date**, and for a deliberate change
afterwards a **lock date exception** (``account.lock_exception``: for one user
or everyone, time-limited, with a reason, logged on the company). So this adds
no constraint of its own. It only sets the lock date when the return reaches
``submitted``, which is the step everyone forgets.

Rules:

* The lock moves to the end of the return's period, **never backwards**: an
  amendment of an old period leaves a later lock where it is.
* Every kind of return locks: regular, corrective and additional alike.
* Only the return's own company is locked. A branch follows its parent's lock
  date by Odoo's own rule; that is core behaviour, not ours.
* Cancelling the return or resetting it to draft does **not** unlock anything.
  A reset is how a filing is corrected, and the period is still filed.
* A per-company switch, on by default
  (``res.company.cssk_vat_submit_locks_tax``).

Community has no screen for lock dates or their exceptions (the wizard is
Enterprise's ``account_accountant``), so a submitted return offers one action
that creates the core exception for its period.
"""
from datetime import date, timedelta

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date

from odoo.addons.l10n_cssk_core.public_holidays import (
    COUNTRIES as HOLIDAY_COUNTRIES,
    next_working_day,
)


class ResCompany(models.Model):
    _inherit = "res.company"

    cssk_vat_submit_locks_tax = fields.Boolean(
        string="A submitted VAT return locks its period",
        default=True,
        help="When a VAT return is marked submitted (by hand or by a filing "
             "channel), the tax return lock date is set to the end of its "
             "period, never moved backwards. A change in the period afterwards "
             "needs a lock date exception: time-limited, with a reason, "
             "logged. This is the default of each return's own 'Lock period "
             "on submission'.")
    cssk_tax_lock_return_id = fields.Many2one(
        "cssk.vat.return", string="Tax lock set by", readonly=True,
        copy=False, ondelete="set null",
        help="The VAT return whose submission set the current tax return "
             "lock date. Empty when the lock was set some other way. Only "
             "that return can undo its lock ('Unlock period').")


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    cssk_vat_submit_locks_tax = fields.Boolean(
        related="company_id.cssk_vat_submit_locks_tax", readonly=False)


class CSSKVatReturn(models.Model):
    _inherit = "cssk.vat.return"

    #: ``fa_xml_value`` of a corrective return (SK opravné, CZ opravné): it
    #: REPLACES the return filed for the period and may be filed only until
    #: the filing deadline. After it, the way forward is an additional one.
    _cssk_corrective_type_values = ("O",)

    cssk_filing_deadline = fields.Date(
        compute="_compute_cssk_period_lock_state",
        string="Filing deadline",
        help="The last day to file the return of this period: 25 days after "
             "its end (SK § 78 ods. 1 zákona o DPH, CZ § 101 odst. 1 ZDPH). "
             "When that day is a Saturday, a Sunday or a public holiday, the "
             "next working day (SK § 27 ods. 4 daňového poriadku, CZ § 33 "
             "odst. 4 daňového řádu).")
    cssk_corrective_needs_exception = fields.Boolean(
        compute="_compute_cssk_period_lock_state",
        help="Technical: a corrective return for a period whose taxes are "
             "locked, still within the filing deadline. Correcting the books "
             "for it is legitimate and needs a lock date exception.")

    cssk_lock_on_submit = fields.Boolean(
        string="Lock period on submission",
        compute="_compute_cssk_lock_on_submit", store=True, readonly=False,
        precompute=True, tracking=True,
        help="Submitting this return sets the company's tax return lock date "
             "to the end of its period. Defaults to the company setting; "
             "kept on the return so the choice is on record, and it can be "
             "changed only until the return is submitted.")
    cssk_can_unlock = fields.Boolean(
        compute="_compute_cssk_can_unlock",
        help="Technical: this return's submission set the tax lock date that "
             "is in force now, so it may undo it.")

    @api.depends("company_id")
    def _compute_cssk_lock_on_submit(self):
        for ret in self:
            if ret.state in ("submitted", "legacy") and ret.id:
                # A filed return keeps the choice it was filed with.
                continue
            ret.cssk_lock_on_submit = bool(
                ret.company_id.cssk_vat_submit_locks_tax)

    def write(self, vals):
        if "cssk_lock_on_submit" in vals:
            filed = self.filtered(lambda r: r.state == "submitted"
                                  and r.cssk_lock_on_submit
                                  != bool(vals["cssk_lock_on_submit"]))
            if filed:
                raise UserError(_(
                    "'Lock period on submission' can be changed only before "
                    "the return is submitted: %s.",
                    ", ".join(filed.mapped("display_name"))))
        return super().write(vals)

    def _cssk_lock_holder(self):
        """The company whose tax lock date this return set, or an empty
        recordset. Looked up in the return's company and its parents, the
        chain core reads the lock from, by the record of who set it, never by
        the date alone: the same date set by hand is not this return's."""
        self.ensure_one()
        if not self.company_id or not self.date_to:
            return self.env["res.company"]
        return self.company_id.sudo().parent_ids.filtered(
            lambda c: c.cssk_tax_lock_return_id.id == self.id
            and c.tax_lock_date == self.date_to)[:1]

    @api.depends("state", "date_to", "company_id.tax_lock_date",
                 "company_id.cssk_tax_lock_return_id")
    def _compute_cssk_can_unlock(self):
        for ret in self:
            ret.cssk_can_unlock = bool(
                ret.id and ret.state == "submitted" and ret._cssk_lock_holder())

    def _cssk_effective_tax_lock(self):
        """The tax lock date that binds this company's documents: its own or
        a parent's, whichever is later (core's rule for branches), exceptions
        ignored. ``False`` when nothing locks."""
        self.ensure_one()
        lock = self.company_id.sudo().with_context(
            ignore_exceptions=True).user_tax_lock_date
        return lock if lock and lock != date.min else False

    def _cssk_filing_deadline(self):
        """25 days after the end of the period (SK § 78 ods. 1 zák.
        222/2004 Z. z., CZ § 101 odst. 1 zák. 235/2004 Sb.), moved to the
        next working day of the return's country when it falls on a
        Saturday, a Sunday or a day of rest: SK § 27 ods. 4 zák. 563/2009
        Z. z. ("Ak koniec lehoty pripadne na sobotu, nedeľu alebo deň
        pracovného pokoja, posledným dňom lehoty je najbližší nasledujúci
        pracovný deň"), CZ § 33 odst. 4 zák. 280/2009 Sb. ("Připadne-li
        poslední den lhůty na sobotu, neděli nebo svátek, je posledním dnem
        lhůty nejblíže následující pracovní den"). ``False`` for a country
        whose days of rest are not known here."""
        self.ensure_one()
        if not self.date_to or self.country_code not in HOLIDAY_COUNTRIES:
            return False
        return next_working_day(
            self.date_to + timedelta(days=25), self.country_code)

    @api.depends("date_from", "date_to", "state", "country_id.code",
                 "statement_type_id.fa_xml_value", "company_id.tax_lock_date")
    @api.depends_context("date")
    def _compute_cssk_period_lock_state(self):
        today = fields.Date.context_today(self)
        for ret in self:
            ret.cssk_filing_deadline = ret._cssk_filing_deadline()
            lock = ret._cssk_effective_tax_lock() if ret.company_id else False
            ret.cssk_corrective_needs_exception = bool(
                ret.date_from and lock and lock >= ret.date_from
                and ret.state in ("draft", "preview", "exported")
                and ret.statement_type_id.fa_xml_value
                in self._cssk_corrective_type_values
                and ret.cssk_filing_deadline
                and today <= ret.cssk_filing_deadline)

    def _cssk_after_submit(self):
        res = super()._cssk_after_submit()
        self._cssk_lock_tax_period()
        return res

    def _cssk_lock_tax_period(self):
        """Set the company's tax lock date to the end of this period.

        Returns the date the lock now stands at, or ``False`` when the
        company's switch is off. Written with ``sudo``: whoever may mark the
        return submitted may cause its consequence, and an accountant has no
        write access to the company record itself.
        """
        self.ensure_one()
        company = self.company_id
        if not self.date_to:
            return False
        if not self.cssk_lock_on_submit:
            self.message_post(body=_(
                "The period was deliberately not locked: 'Lock period on "
                "submission' is unticked on this return. Submitted by "
                "%(user)s; who unticked it is in the field's history above.",
                user=self.env.user.display_name))
            return False
        # Two returns of one company submitted at once (a person and a
        # filing channel) would both read the old date, and the later commit
        # could write the EARLIER period over the later one. Lock the
        # company's row first, then read the date fresh.
        self.env.cr.execute(
            "SELECT tax_lock_date FROM res_company WHERE id = %s FOR UPDATE",
            [company.id])
        company.invalidate_recordset(["tax_lock_date"])
        previous = company.tax_lock_date
        if (previous == self.date_to and company.cssk_tax_lock_return_id
                and company.cssk_tax_lock_return_id != self):
            # Another return of the same period (a corrective or additional
            # one after the original) set this lock. The latest submission
            # holds it, so "Unlock period" steps back one submission at a time.
            company.sudo().cssk_tax_lock_return_id = self
        if previous and previous >= self.date_to:
            self.message_post(body=_(
                "The tax return lock date of %(company)s is already "
                "%(lock)s, on or after the end of this period, so it was "
                "left as it is.",
                company=company.display_name,
                lock=format_date(self.env, previous)))
            return previous
        company.sudo().write({"tax_lock_date": self.date_to,
                              "cssk_tax_lock_return_id": self.id})
        self.message_post(body=Markup("<p>%s</p><p>%s</p>") % (
            _("Tax return lock date of %(company)s set to %(lock)s "
              "(it was %(previous)s): documents with taxes dated in this "
              "period can no longer be posted, changed or reset.",
              company=company.display_name,
              lock=format_date(self.env, self.date_to),
              previous=(format_date(self.env, previous) if previous
                        else _("not set"))),
            _("Cancelling or resetting this return does not unlock the "
              "period. To change a document in it, grant a lock date "
              "exception (\"Allow changes in this period\" on this return): "
              "it is time-limited, needs a reason and is logged. A change "
              "to a filed period is then reported on an additional return."),
        ))
        return self.date_to

    def action_cssk_open_unlock_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Unlock period"),
            "res_model": "cssk.vat.unlock.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_return_id": self.id},
        }

    def _cssk_unlock_tax_period(self, reason):
        """Undo the lock this return's submission set.

        The lock goes back to the end of the period of the latest OTHER
        submitted return of the company that locks on submission (and that
        return becomes the one holding it), or is cleared when there is none.
        Never forward: that return's period ends no later than this one's,
        which is the current lock. Another submitted return of the same
        period keeps the date and takes the lock over. The company row is locked first, as on submission,
        and the conditions are checked again under it.
        """
        self.ensure_one()
        holder = self._cssk_lock_holder()
        if not holder:
            raise UserError(_(
                "%(ret)s did not set the tax lock date in force now, so it "
                "cannot unlock it.", ret=self.display_name))
        self.env.cr.execute(
            "SELECT tax_lock_date, cssk_tax_lock_return_id FROM res_company "
            "WHERE id = %s FOR UPDATE", [holder.id])
        holder.invalidate_recordset(["tax_lock_date", "cssk_tax_lock_return_id"])
        if (holder.tax_lock_date != self.date_to
                or holder.cssk_tax_lock_return_id.id != self.id):
            raise UserError(_(
                "The tax lock date of %(company)s changed meanwhile; this "
                "return no longer holds it.", company=holder.display_name))
        old = holder.tax_lock_date
        previous = self.sudo().search([
            ("company_id", "=", holder.id),
            ("state", "=", "submitted"),
            ("cssk_lock_on_submit", "=", True),
            ("id", "!=", self.id),
            ("date_to", "<=", old),
        ], order="date_to desc, submitted_date desc, id desc")
        # Another submitted return of the SAME period that was submitted
        # BEFORE this one (the original of a corrective one) keeps the period
        # locked and takes the lock over; the date does not move. One
        # submitted after it is excluded, or two returns of one period would
        # hand the lock back and forth.
        mine = (self.submitted_date, self.id)
        previous = previous.filtered(
            lambda r: r.date_to < old or (r.submitted_date, r.id) < mine)[:1]
        holder.sudo().write({
            "tax_lock_date": previous.date_to or False,
            "cssk_tax_lock_return_id": previous.id or False,
        })
        self.message_post(body=_(
            "Period unlocked by %(user)s: tax return lock date of "
            "%(company)s moved from %(old)s to %(new)s. Reason: %(reason)s",
            user=self.env.user.display_name, company=holder.display_name,
            old=format_date(self.env, old),
            new=(format_date(self.env, previous.date_to) if previous
                 else _("not set")),
            reason=reason))
        return previous

    def action_cssk_open_lock_exception_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Allow changes in this period"),
            "res_model": "cssk.vat.lock.exception.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_return_id": self.id},
        }


class CSSKVatLockExceptionWizard(models.TransientModel):
    """Grant Odoo's own lock date exception for a filed period.

    The exception lowers the tax lock date to the day before the period for
    the chosen user (or everyone) until it expires. Everything about it —
    the record, its expiry, the audit trail, the message on the company — is
    core's ``account.lock_exception``; this only fills it in.
    """

    _name = "cssk.vat.lock.exception.wizard"
    _description = "Lock date exception for a filed VAT period"

    return_id = fields.Many2one("cssk.vat.return", required=True,
                                ondelete="cascade")
    company_id = fields.Many2one(related="return_id.company_id")
    applies_to = fields.Selection(
        [("me", "Only me"), ("everyone", "Everyone")],
        default="me", required=True, string="Applies to")
    duration = fields.Selection(
        [("5min", "5 minutes"), ("15min", "15 minutes"), ("1h", "1 hour"),
         ("24h", "24 hours")],
        default="1h", required=True)
    reason = fields.Char(required=True)

    _DURATIONS = {
        "5min": timedelta(minutes=5), "15min": timedelta(minutes=15),
        "1h": timedelta(hours=1), "24h": timedelta(hours=24),
    }

    def action_confirm(self):
        self.ensure_one()
        if not (self.env.su or self.env.user.has_group(
                "account.group_account_manager")):
            raise UserError(_(
                "Only Accounting administrators may allow changes in a "
                "filed period."))
        ret = self.return_id
        company = ret.company_id
        lock = ret._cssk_effective_tax_lock()
        if not lock or lock < ret.date_from:
            raise UserError(_(
                "The period %(start)s – %(end)s is not locked for taxes, so "
                "there is nothing to make an exception for.",
                start=format_date(self.env, ret.date_from),
                end=format_date(self.env, ret.date_to)))
        # Core reads the lock of the company AND of each parent, and an
        # exception counts only on the company whose lock it lowers; so one
        # is made on every company of the chain that locks this period.
        end = self.env.cr.now() + self._DURATIONS[self.duration]
        locking = company.sudo().parent_ids.filtered(
            lambda c: c.tax_lock_date and c.tax_lock_date >= ret.date_from)
        self.env["account.lock_exception"].create([{
            "company_id": locker.id,
            "user_id": self.env.user.id if self.applies_to == "me" else False,
            "tax_lock_date": ret.date_from - timedelta(days=1),
            "end_datetime": end,
            "reason": self.reason,
        } for locker in locking])
        # An exception lowers ONE date, so it opens every period from this
        # one up to the lock, not this period alone. Say so.
        ret.message_post(body=_(
            "Lock date exception granted for %(who)s until %(until)s: "
            "%(reason)s. It opens documents with taxes dated from %(start)s "
            "up to the lock date %(lock)s.",
            who=(self.env.user.display_name if self.applies_to == "me"
                 else _("everyone")),
            until=fields.Datetime.to_string(
                fields.Datetime.context_timestamp(self, end)),
            reason=self.reason,
            start=format_date(self.env, ret.date_from),
            lock=format_date(self.env, lock)))
        return {"type": "ir.actions.act_window_close"}


class CSSKVatUnlockWizard(models.TransientModel):
    """Undo the tax lock a submitted return set, with a reason."""

    _name = "cssk.vat.unlock.wizard"
    _description = "Unlock a period locked by a VAT return"

    return_id = fields.Many2one("cssk.vat.return", required=True,
                                ondelete="cascade")
    reason = fields.Char(required=True)

    def action_confirm(self):
        self.ensure_one()
        if not (self.env.su or self.env.user.has_group(
                "account.group_account_manager")):
            raise UserError(_(
                "Only Accounting administrators may unlock a filed period."))
        self.return_id._cssk_unlock_tax_period(self.reason)
        return {"type": "ir.actions.act_window_close"}
