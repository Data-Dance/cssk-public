# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from . import models


def post_init_hook(env):
    """Classify the statement lines already in the database with the Slovak rules.

    Type and period only; nothing is booked.
    """
    env["account.bank.statement.line"].search([])._cssk_classify()
