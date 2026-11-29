# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The period of a monthly or quarterly statutory filing, and what follows
from it.

The VAT return, the control statement (KV DPH / KH) and the EC sales list
(súhrnný výkaz / souhrnné hlášení) are all filed for a calendar month or a
calendar quarter, under a form version (vzor) valid for that period, as one
kind of filing (regular, corrective, additional). This mixin is what the
three share:

* the two dates are the whole month or quarter ``date_from`` lies in — the
  form picks the period in one control (field widget ``cssk_period``) bound
  to ``date_from``;
* a new record opens on the last closed period, monthly or quarterly as the
  company's previous filing of the same kind was
  (``_cssk_default_period_type``);
* the version valid for the period, and allowed for its period type, is
  selected, and with it the regular kind of filing; moving to a period under
  another vintage keeps the kind. ``create()`` does the same for a caller that
  gives only the company and the period;
* a version whose vzor cannot be filed for the period type is refused;
* the XML is not exported for a period that is not a whole calendar month
  or quarter, or under a version not valid for it
  (``_cssk_check_period_for_export``). Saving stays permissive: a draft, or
  a historical filing imported as it was filed, may hold anything.

The concrete model must define ``company_id``, ``country_id``, ``state``
(with a ``legacy`` value or none), ``date_from``, ``date_to``, ``period_type``
(``month`` / ``quarter``), ``version_id`` (a version model with
``country_id``, ``valid_from``, ``valid_to``, ``active``, ``allow_monthly``,
``allow_quarterly``) and ``statement_type_id`` (a type model with ``code``
and ``fa_xml_value``). Where the kinds of filing hang on something other than
the version, override ``_cssk_period_statement_types``.
"""
import calendar
from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class CsskStatutoryPeriodMixin(models.AbstractModel):
    _name = "cssk.statutory.period.mixin"
    _description = "Statutory filing period (month or quarter)"

    # ------------------------------------------------------------------
    # The period
    # ------------------------------------------------------------------
    @api.model
    def _cssk_period_dates(self, period_type, day):
        """``(first day, last day)`` of the month or the quarter *day* lies
        in."""
        if period_type == "quarter":
            first = 3 * ((day.month - 1) // 3) + 1
            last = first + 2
        else:
            first = last = day.month
        return (date(day.year, first, 1),
                date(day.year, last, calendar.monthrange(day.year, last)[1]))

    def _cssk_snap_period(self):
        """Make the two dates the whole month or quarter ``date_from`` lies
        in."""
        for rec in self:
            if not (rec.period_type and rec.date_from):
                continue
            dates = rec._cssk_period_dates(rec.period_type, rec.date_from)
            if dates != (rec.date_from, rec.date_to):
                rec.date_from, rec.date_to = dates

    @api.model
    def _cssk_default_period_type(self, company):
        """Monthly or quarterly for a new filing of *company*: as its
        previous one of this kind, else monthly — the rule for every form
        that uses this mixin, quarterly being the exception a filer qualifies
        for. Country modules may know better (a Czech legal person files its
        kontrolní hlášení monthly whatever its VAT period)."""
        last = self.search(self._cssk_period_history_domain(company),
                           order="date_from desc, id desc", limit=1)
        return last.period_type or "month"

    @api.model
    def _cssk_period_history_domain(self, company):
        """The filings of *company* whose period type says how it files: not
        a cancelled one, which may have been cancelled for exactly that, and
        not a historical one."""
        states = self._fields["state"].get_values(self.env)
        return [("company_id", "=", company.id),
                ("state", "not in", [state for state in ("cancelled", "legacy")
                                     if state in states])]

    # ------------------------------------------------------------------
    # The version and the kind of filing that follow from it
    # ------------------------------------------------------------------
    def _cssk_period_version_model(self):
        return self.env[self._fields["version_id"].comodel_name]

    def _cssk_find_version(self):
        """The form version for this record's country, period and period
        type: a live one before an archived one, the newest first."""
        self.ensure_one()
        Version = self._cssk_period_version_model()
        if not (self.country_id and self.date_from and self.date_to):
            return Version
        domain = [
            ("country_id", "=", self.country_id.id),
            ("valid_from", "<=", self.date_to),
            "|", ("valid_to", "=", False), ("valid_to", ">=", self.date_from),
        ]
        if self.period_type == "month":
            domain.append(("allow_monthly", "=", True))
        elif self.period_type == "quarter":
            domain.append(("allow_quarterly", "=", True))
        return Version.with_context(active_test=False).search(
            domain, order="active desc, valid_from desc, id desc", limit=1)

    def _cssk_version_fits(self):
        self.ensure_one()
        version = self.version_id
        return bool(
            version and self.date_from and self.date_to
            and version.country_id == self.country_id
            and version.valid_from <= self.date_to
            and (not version.valid_to or version.valid_to >= self.date_from)
            and (self.period_type != "month" or version.allow_monthly)
            and (self.period_type != "quarter" or version.allow_quarterly))

    def _cssk_period_statement_types(self):
        """The kinds of filing this record can be, the regular one first.
        Here they belong to the version; the control statement's belong to
        the country."""
        self.ensure_one()
        return self.version_id.statement_type_ids

    def _cssk_same_statement_type(self, types):
        """Of *types*, the one of the same kind as the current type: the same
        code, else the same XML value. The code goes first because the XML
        value need not tell two kinds apart — the Czech souhrnné hlášení files
        an opravné and a následné one both as ``N``."""
        self.ensure_one()
        current = self.statement_type_id
        if not current:
            return types[:0]
        return (types.filtered(lambda t: t.code == current.code)
                or types.filtered(
                    lambda t: t.fa_xml_value == current.fa_xml_value))[:1]

    def _cssk_sync_version(self):
        """Keep the version on the period, and the kind of filing on the
        version. A version that still fits is left alone, so a deliberate
        choice between two overlapping vintages survives; the kind of filing
        moves to the same kind (regular, corrective, additional) of the new
        version, or to the regular one."""
        for rec in self:
            if not rec._cssk_version_fits():
                rec.version_id = rec._cssk_find_version()
            types = rec._cssk_period_statement_types()
            if rec.statement_type_id not in types:
                rec.statement_type_id = (
                    rec._cssk_same_statement_type(types) or types)[:1]

    @api.onchange("period_type", "date_from")
    def _onchange_period(self):
        self._cssk_snap_period()
        self._cssk_sync_version()

    @api.onchange("company_id", "date_to", "version_id")
    def _onchange_period_version(self):
        self._cssk_sync_version()

    @api.model
    def default_get(self, fields_list):
        """A new filing opens on the period that is due: the last closed
        month, or quarter where the company files quarterly."""
        vals = super().default_get(fields_list)
        if "period_type" in fields_list and not vals.get("period_type"):
            company = self.env["res.company"].browse(
                vals.get("company_id") or self.env.company.id)
            vals["period_type"] = self._cssk_default_period_type(company)
        if ("date_from" in fields_list and not vals.get("date_from")
                and not vals.get("date_to") and vals.get("period_type")):
            today = fields.Date.context_today(self)
            months = 3 if vals["period_type"] == "quarter" else 1
            dates = self._cssk_period_dates(
                vals["period_type"], today - relativedelta(months=months))
            vals["date_from"], vals["date_to"] = dates
        elif (vals.get("date_from") and vals.get("period_type")
                and "date_to" in fields_list and not vals.get("date_to")):
            # A start preset by the caller (``default_date_from``): the end
            # follows from it, as it does when the start is picked.
            vals["date_to"] = self._cssk_period_dates(
                vals["period_type"],
                fields.Date.to_date(vals["date_from"]))[1]
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        """A filing created without a version or a kind gets the ones its
        period calls for, as the form does: a caller that knows the company
        and the period knows enough."""
        for vals in vals_list:
            if vals.get("version_id") and vals.get("statement_type_id"):
                continue
            if not (vals.get("date_from") and vals.get("date_to")):
                continue
            probe = self.new({
                "company_id": vals.get("company_id") or self.env.company.id,
                **{key: vals[key]
                   for key in ("date_from", "date_to", "period_type",
                               "version_id")
                   if vals.get(key)}})
            if not vals.get("version_id"):
                probe.version_id = probe._cssk_find_version()
                vals["version_id"] = probe.version_id.id
            if not vals.get("statement_type_id"):
                vals["statement_type_id"] = (
                    probe._cssk_period_statement_types()[:1].id)
        return super().create(vals_list)

    @api.constrains("period_type", "version_id")
    def _check_period_type_allowed(self):
        """The version's ``allow_monthly`` / ``allow_quarterly`` say which
        periods its vzor can be filed for; a period it does not allow is
        refused rather than exported."""
        for rec in self:
            version = rec.version_id
            if not version or not rec.period_type:
                continue
            if ((rec.period_type == "month" and not version.allow_monthly)
                    or (rec.period_type == "quarter"
                        and not version.allow_quarterly)):
                raise ValidationError(_(
                    "The form version %(version)s cannot be filed for a "
                    "%(period)s period.",
                    version=version.display_name,
                    period=dict(rec._fields["period_type"]._description_selection(
                        rec.env))[rec.period_type].lower()))

    # ------------------------------------------------------------------
    # At export: the period must be one the form can be filed for
    # ------------------------------------------------------------------
    def _cssk_check_period_for_export(self):
        """Refuse to export the XML of a filing whose period is not a whole
        calendar month or quarter, or whose version is not valid for it.

        At export and not on save: a draft may be half-entered, and a
        historical filing records what was filed, odd dates and all. Called
        by ``cssk.statutory.submission.mixin.action_export_xml``.
        """
        for rec in self:
            if not (rec.date_from and rec.date_to and rec.period_type):
                continue
            label = dict(rec._fields["period_type"]._description_selection(
                rec.env))[rec.period_type].lower()
            if rec.date_from.day != 1:
                raise UserError(_(
                    "%(filing)s cannot be exported: its period must start on "
                    "the first day of a month, not on %(date)s.",
                    filing=rec.display_name, date=rec.date_from))
            first, last = rec._cssk_period_dates(rec.period_type, rec.date_from)
            if (rec.date_from, rec.date_to) != (first, last):
                raise UserError(_(
                    "%(filing)s cannot be exported: a %(period)s period "
                    "starting on %(start)s runs from %(first)s to %(last)s, "
                    "not to %(end)s. Pick the period again.",
                    filing=rec.display_name, period=label,
                    start=rec.date_from, first=first, last=last,
                    end=rec.date_to))
            if not rec._cssk_version_fits():
                raise UserError(_(
                    "%(filing)s cannot be exported: the form version "
                    "%(version)s is not valid for a %(period)s period from "
                    "%(first)s to %(last)s in %(country)s. Pick the period "
                    "again, and the version valid for it is selected.",
                    filing=rec.display_name,
                    version=rec.version_id.display_name or "—",
                    period=label, first=rec.date_from, last=rec.date_to,
                    country=rec.country_id.display_name or "—"))
        return True
