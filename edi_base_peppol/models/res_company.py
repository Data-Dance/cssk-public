"""Which company sends through Peppol, to whom, and books what it receives where.

One database can hold a company that must send e-invoices (a Slovak VAT
payer under the 2027 mandate) and one that must not (a Czech sister company).
Everything that used to be a database-wide parameter is therefore the
company's; the migration to 19.0.1.4.0 carried the former values over.
"""

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    peppol_send_enabled = fields.Boolean(
        string="Allow e-invoicing via Peppol",
        help="A permission for this company, not a routing decision: it says "
        "e-invoicing MAY be used, never that a given invoice will be. Which "
        "documents actually leave through Peppol is decided per contact, by "
        "'Invoice sending' on the contact, and for contacts that state no "
        "preference by the setting 'Peppol for contacts with no invoice "
        "sending'.\n\n"
        "Off: no customer invoice or credit note of this company ever goes out "
        "through Peppol, whatever a contact is set to — the invoice says so on "
        "its Peppol badge. Receiving vendor bills is unaffected; that is the "
        "provider's inbound poll, not this.")
    peppol_scope = fields.Selection(
        [("sk_mandate", "Only domestic businesses and public bodies (Slovak mandate from 2027)"),
         ("addressable", "Anyone with a Peppol address")],
        string="Peppol for contacts with no invoice sending",
        default="addressable",
        help="Applies only to contacts whose 'Invoice sending' is empty; a "
        "choice made on the contact always comes first.\n\n"
        "Only domestic businesses and public bodies: a document goes through "
        "Peppol only when both parties are Slovak and the customer is a "
        "business or a public body; consumers, Czech and other foreign "
        "customers get the PDF.\n\n"
        "Anyone with a Peppol address: every customer that has one gets an "
        "e-invoice, the others the PDF.")
    peppol_auto_send = fields.Boolean(
        string="Auto-send Peppol on Invoice Post",
        help="Every posted customer document routed to Peppol is generated "
        "and queued at once. Off: send it with the Send button.")
    peppol_purchase_journal_id = fields.Many2one(
        "account.journal",
        string="Journal for received Peppol invoices",
        domain="[('type', '=', 'purchase'), ('company_id', '=', id)]",
        help="Received Peppol vendor bills and credit notes are created in "
        "this journal as drafts for review. Empty: the company's first "
        "purchase journal.")
