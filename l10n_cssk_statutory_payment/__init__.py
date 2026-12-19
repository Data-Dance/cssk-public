# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from . import models


def post_init_hook(env):
    """Classify the statement lines already in the database.

    Only type and period are written; nothing is booked. A country module
    installed later classifies again from its own hook, since its rules did
    not exist when this ran.
    """
    env["account.bank.statement.line"].search([])._cssk_classify()
