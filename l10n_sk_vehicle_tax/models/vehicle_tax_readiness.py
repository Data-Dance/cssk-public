# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Readiness of the motor vehicle tax return (DMVv25).

Blocking, as calculation and export refuse them (``_preflight``): a company
this edition does not file for (not a Slovak legal entity keeping its books in
euro), a DIČ that is not ten digits, a registered office without its name,
street, ZIP or town, and a form edition that does not cover the year. They are
the same predicates, now also shown on the form before anyone presses
"Calculate", and the export raises them from here first.

Advisory: fleet vehicles of the company that the fleet import would leave out
for want of data (``_l10n_sk_dmv_vehicle_problem``, the import's own check,
asked with ``allow_empty_year`` so that a vehicle merely not taxable in the year
is not named). A vehicle missing from the return is a
return that comes out too low and validates all the same. Vehicles recorded as
exempt or outside the scope, with their evidence, are left out on purpose and
are not named.
"""
from odoo import _, models
from odoo.exceptions import AccessError

#: More fleet vehicles than this are named in one item, not one item each.
_VEHICLES_LISTED = 10


class VehicleTaxReturn(models.Model):
    _inherit = 'l10n.sk.vehicle.tax.return'
    _cssk_readiness_enabled = True

    def _cssk_filer_needs_company_vat(self):
        # DzMV identifies the filer by DIČ; VAT registration is not required.
        return False

    def _cssk_readiness_issues(self):
        issues = super()._cssk_readiness_issues()
        company = self.company_id
        where = _('Settings → Users & Companies → Companies → %s', company.display_name)
        if not self._l10n_sk_dmv_company_in_scope():
            issues.append(self._cssk_readiness_item(
                'sk_dmv_scope', _(
                    "Company '%(company)s' is not a Slovak legal entity keeping its books in euro "
                    "(country: %(country)s, currency: %(currency)s), and this edition of the motor "
                    "vehicle tax return is filed for such a company only. Check the company's "
                    "country, currency and that its contact is a company (%(where)s).",
                    company=company.display_name,
                    country=company.country_id.display_name or _('not set'),
                    currency=company.currency_id.name or _('not set'), where=where),
                company, blocking=True))
        if not self._l10n_sk_dmv_dic_ok():
            issues.append(self._cssk_readiness_item(
                'sk_dmv_dic', _(
                    "Company '%(company)s' has no valid DIČ ('%(dic)s'). The return identifies the "
                    "filer by its ten-digit DIČ, also when it has no IČ DPH. Fill in the DIČ on the "
                    "company (%(where)s).",
                    company=company.display_name, dic=company.income_tax_id or '', where=where),
                company, blocking=True))
        missing = self._l10n_sk_dmv_missing_address()
        if missing:
            labels = {'name': _('name'), 'street': _('street'), 'zip': _('ZIP'), 'city': _('city')}
            issues.append(self._cssk_readiness_item(
                'sk_dmv_address', _(
                    "The registered office of company '%(company)s' lacks: %(fields)s. The return "
                    "prints the filer's name and address. Complete them on the company (%(where)s).",
                    company=company.display_name,
                    fields=', '.join(labels[name] for name in missing), where=where),
                company, blocking=True))
        if self.version_id and self.date_from and not self._l10n_sk_dmv_version_ok():
            issues.append(self._cssk_readiness_item(
                'sk_dmv_version', _(
                    "The form edition '%(edition)s' does not cover %(year)s, or its XML schema is "
                    "not the original official one. Choose the edition for this year on the "
                    "return.",
                    edition=self.version_id.display_name, year=self.year),
                self.version_id, blocking=True))
        issues += self._l10n_sk_dmv_fleet_issues()
        return issues

    def _l10n_sk_dmv_fleet_vehicles(self):
        """The fleet vehicles the import would consider for this return and
        that are not on it yet: the company's (or nobody's), in use during
        the period, and not recorded as exempt or outside the scope."""
        self.ensure_one()
        date_from, _date_to = (self.date_from, self.date_to) if self.date_from \
            else self._cssk_readiness_window()
        return self.env['fleet.vehicle'].with_context(active_test=False).search([
            ('company_id', 'in', [False, self.company_id.id]),
            ('id', 'not in', self.line_ids.vehicle_id.ids),
            ('l10n_sk_tax_exempt', '=', False),
            ('l10n_sk_not_taxable_reason', 'in', [False, '']),
            '|', ('active', '=', True), ('write_off_date', '>=', date_from),
        ], order='license_plate, id')

    def _l10n_sk_dmv_fleet_issues(self):
        self.ensure_one()
        if self.state not in (False, 'draft'):
            # The vehicles of a calculated return are fixed; the import works
            # on a draft only.
            return []
        year = self.year or self._cssk_readiness_window()[1].year
        version = self.version_id or self.env['l10n.sk.vehicle.tax.version'].search(
            [], order='date_from desc, id desc', limit=1)
        if not version:
            return []
        problems = []
        for vehicle in self._l10n_sk_dmv_fleet_vehicles():
            try:
                reason = self._l10n_sk_dmv_vehicle_problem(
                    vehicle, year=year, schedule=version.schedule, allow_empty_year=True)
            except AccessError:
                # The import re-raises it; the panel runs on every read of the
                # form and must not make the return unreadable for it.
                continue
            if reason:
                problems.append((vehicle, reason))
        if not problems:
            return []
        if len(problems) > _VEHICLES_LISTED:
            names = ', '.join(v.license_plate or v.display_name
                              for v, _reason in problems[:_VEHICLES_LISTED])
            return [self._cssk_readiness_item(
                'sk_dmv_vehicle_data', _(
                    "%(count)d fleet vehicles (%(names)s, …) would be left out of this return by "
                    "the fleet import: the data the motor vehicle tax is computed from is missing "
                    "on them, or they are outside what this return supports. Complete them in "
                    "Fleet → Vehicles, or record them as exempt or outside the scope with the "
                    "evidence.",
                    count=len(problems), names=names),
                problems[0][0])]
        return [self._cssk_readiness_item(
            'sk_dmv_vehicle_data', _(
                "Fleet vehicle '%(vehicle)s' would be left out of this return by the fleet import: "
                "%(reason)s Complete it on the fleet vehicle, or record it as exempt or outside the "
                "scope with the evidence.",
                vehicle=vehicle.license_plate or vehicle.display_name, reason=reason),
            vehicle) for vehicle, reason in problems]
