from odoo import api, fields, models


class EdiInboundType(models.Model):
    """A kind of document a provider mailbox can hold, so that a company can
    name the ones Odoo is to take from it.

    ``code`` is what ``edi.message._inbound_describe`` reports for a payload
    of ``doc_family``. A module that brings a document family ships the
    records for it.
    """

    _name = "edi.inbound.type"
    _description = "Inbound EDI Document Type"
    _order = "doc_family desc, sequence, code"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    doc_family = fields.Selection(
        selection=lambda self: self.env["edi.message"]._selection_doc_family(),
        string="Document Family",
        required=True,
    )
    sequence = fields.Integer(default=10)

    _code_uniq = models.Constraint(
        "UNIQUE (doc_family, code)",
        "This document type already exists.",
    )


class EdiInboundLeft(models.Model):
    """A document seen in a provider's mailbox and left there.

    The type of a document is known only once it is downloaded. Remembering
    what was left keeps the next poll from downloading it again, and from
    spending its per-run limit on it while documents we do want wait behind.
    The payload is deliberately not kept: the document was not received.
    """

    _name = "edi.inbound.left"
    _description = "EDI Document Left at the Provider"
    _order = "create_date desc, id desc"
    _rec_name = "name"

    provider = fields.Selection(
        selection=lambda self: self.env["edi.message"]._selection_provider(),
        required=True,
    )
    account_key = fields.Char(
        index=True,
        help="Which mailbox of the provider, for a provider with several.",
    )
    raw_id = fields.Char(string="Provider Interchange ID", required=True)
    name = fields.Char(string="Document Name")
    doc_family = fields.Char(string="Document Family")
    message_type = fields.Char(
        help="Empty when the document could not be recognised.")
    sender = fields.Char()
    receiver = fields.Char()
    company_id = fields.Many2one("res.company", index=True)
    create_date = fields.Datetime(string="First Seen", readonly=True)

    _raw_id_uniq = models.Constraint(
        "UNIQUE (provider, account_key, raw_id)",
        "This document is already recorded as left at the provider.",
    )

    @api.model
    def _account_domain(self, provider, account_key):
        # Never NULL in account_key: NULLs are distinct to the constraint.
        return [("provider", "=", provider), ("account_key", "=", account_key)]
