# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, models

from odoo.addons.account.models.chart_template import template

# The Slovak závierkové účty, as shipped by l10n_sk with account_type
# 'off_balance'. Odoo forbids mixing an off-balance account with any other in a
# single journal entry (account_move_line._check_off_balance, a hard constrains),
# which makes the classic Czechoslovak closing — trieda 5/6 against 710, súvahové
# účty against 702 — impossible to post as shipped.
#
# They are retyped to 'equity': they are technical accounts that carry
# balance-sheet and result totals, and a matched closing/opening pair nets them
# to zero. This does NOT disturb the statutory outputs, because l10n_sk_fs maps
# rows by account CODE, not by account type. It does make them visible to Odoo's
# own generic balance sheet, which is the price of being able to post the
# závierka at all.
SK_ZAVIERKOVE_UCTY = {
    "chart_sk_701000": "equity",  # Začiatočný účet súvahový
    "chart_sk_702000": "equity",  # Konečný účet súvahový
    "chart_sk_710000": "equity",  # Účet ziskov a strát
}

SK_CLOSING_JOURNAL_XMLID = "sk_closing_journal"
SK_CLOSING_JOURNAL_CODE = "UZAV"
#: The journal's Slovak name. The English one goes through _() at creation,
#: where the language is the installing user's, so a Slovak user would see
#: the English name.
SK_CLOSING_JOURNAL_NAME_SK = "Ročná uzávierka"


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    @template("sk", "account.account")
    def _get_sk_zavierka_account(self):
        return {
            xmlid: {"account_type": account_type}
            for xmlid, account_type in SK_ZAVIERKOVE_UCTY.items()
        }

    @template("sk", "account.journal")
    def _get_sk_zavierka_account_journal(self):
        """A journal of its own for the year-end closing and reopening.

        The statutory statements leave the closing out by journal
        (``l10n_cssk_closing_journal_ids``): the closing entry dated the last
        day of the year carries every balance to 702, and counted in, it would
        empty the year's own Súvaha. The engine's default is the MISC journal,
        which holds ordinary entries as well, so it cannot be left out.
        """
        return {
            SK_CLOSING_JOURNAL_XMLID: {
                "name": _("Year-end closing"),
                "name@sk": SK_CLOSING_JOURNAL_NAME_SK,
                "code": SK_CLOSING_JOURNAL_CODE,
                "type": "general",
                "show_on_dashboard": False,
            },
        }

    def _post_load_data(self, template_code, company, template_data):
        super()._post_load_data(template_code, company, template_data)
        if template_code == "sk":
            self.env["account.fiscalyear.closing"]._l10n_sk_closing_journal(
                company, create=True)
