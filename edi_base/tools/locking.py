# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""17.0 stand-in for the ORM's row locking (``BaseModel.lock_for_update`` and
``odoo.exceptions.LockError``, both 18.0+).

Same statement as the ORM's: ``SELECT ... FOR [NO KEY] UPDATE SKIP LOCKED``.
SKIP LOCKED rather than NOWAIT because NOWAIT aborts the transaction on
contention, and the callers want to carry on (refuse politely, or skip one
message of a batch) without a savepoint of their own. Fewer rows back than ids
asked for means someone else holds one, which is the ``LockError``.

Callers write ``lock_for_update(records, allow_referencing=True)`` where the
19.0 code says ``records.lock_for_update(allow_referencing=True)``.
"""

from odoo import _
from odoo.exceptions import UserError


class LockError(UserError):
    """Record(s) could not be locked."""


def lock_for_update(records, allow_referencing=False):
    ids = tuple({id_ for id_ in records._ids if id_})
    if not ids:
        return
    lock = "FOR NO KEY UPDATE SKIP LOCKED" if allow_referencing else "FOR UPDATE SKIP LOCKED"
    # ``_table`` is the model's own table name, never user input.
    records.env.cr.execute(
        f'SELECT id FROM "{records._table}" WHERE id IN %s {lock}', (ids,))
    if len(records.env.cr.fetchall()) != len(ids):
        raise LockError(_("Cannot grab a lock on records"))
