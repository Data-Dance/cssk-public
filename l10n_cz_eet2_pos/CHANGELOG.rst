=========
Changelog
=========

All notable changes to **l10n_cz_eet2_pos** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.4.2] — 2026-12-31
-------------------------

From an outside review of the published 18.0 modules; the same code is here.

Fixed
~~~~~

- **A payment method with a terminal stays a contact payment without a
  journal.** The 19.0.1.4.0 upgrade switched the flag off on every method
  without a journal; a card charged on a terminal is received at the till
  whatever the method books to. Such a method is now left alone by the
  upgrade and starts flagged when created.
  A database already upgraded to 19.0.1.4.0 keeps what that upgrade
  wrote: tick *EET 2.0 Contact Payment* again on such a method.
- **The POK reaches the first print of the receipt again.** Since 19.0.1.4.0
  the message is sent by the request the till makes after the order sync, in
  ``beforePostPushOrderResolve``; core runs that hook only for an order whose
  ``waitForPushOrder()`` answers true, and core answers false, so the sale
  was left to the scheduled job and the receipt printed
  "Tržba bude odeslána dodatečně". The order now asks to wait wherever
  EET 2.0 is enabled on the till. Found by running the till in a browser
  while porting the same fix to 18.0.
- **The receipt gets its own order's POK when one sync carries several
  orders.** After an offline period the till syncs every waiting order with
  the one just paid, and the answer read for the receipt was that of the
  first order of the batch, whichever it was. The order on screen is now
  asked for first; the others are still sent in the same request.

[19.0.1.4.1] — 2026-12-17
-------------------------

Fixed
~~~~~

- ``porad_cis`` **is the receipt's session-till-sequence number alone**
  (``00504-004-0001``). Where ``pos_reference`` carries the translated "Order"
  in front (17.0, 18.0), its diacritics became ``-`` and the word filled the
  25 characters ("Objedn-vka 00504-004-0001"), so a longer number would have
  lost its unique end. A reference of any other shape keeps its last 25
  characters. Messages already sent keep their number, and so do their stornos.

[19.0.1.4.0] — 2026-12-03
-------------------------

Fixed
~~~~~

- **The message is sent after the order is committed, not inside its sync.**
  ``_process_order`` now only creates and queues the message; the till sends
  it with its next request (``get_l10n_cz_eet2_pos_data``), still within the
  response time limit and still in time for the receipt. Sent from inside the
  sync, a message could be accepted by the gateway for an order whose
  transaction was then rolled back, or go out twice when Odoo replayed the
  request after a concurrency error. If the till does not come back for it,
  the scheduled job sends it once the response time limit plus 10 seconds has
  passed, and a message the job has already tried is left to the job.
- **The change line no longer dates the sale.** ``dat_trzby`` was the latest
  ``payment_date`` of all payment lines, and Odoo creates the change line on
  the server at sync time: a cash sale with change, paid while the till was
  offline, was dated at its synchronisation, which also moved its 48-hour
  line. The latest contact payment line now decides, change lines excluded.
- **A customer-account (pay later) method is not a contact payment by
  default.** The flag was on for every method, so an order put on account was
  registered as a received sale and its later settlement in cash netted to
  zero. New methods without a journal start with the flag off; a migration
  switches it off on the existing ones and names them in the log. Tick it
  again on a method where it really is wanted.

Carry-over to 18.0 and 17.0
~~~~~~~~~~~~~~~~~~~~~~~~~~~

All three fixes are owed to both. Check on each how the change line is created
and marked there before porting the second one.

Fixed
~~~~~

- **One live sale message per POS order**, enforced by the database. The
  message now carries ``pos_order_id`` and a partial unique index mirrors the
  payment one: a sync and a resend racing each other, or two syncs of one
  order from two workers, fail the second insert instead of evidencing the
  sale twice. *Resend to EET* reuses the order's message (requeue + send)
  instead of creating a second one; a storno of a POS message keeps the order
  link. 18.0 owes this fix. DISCHARGED 2026-10-31 by 7f51d0d1 on branch 18.0 (origin/18.0 ea53193a) — do not port this again.
- **Only the contact money is registered.** ``celk_trzba`` is the sum of the
  payment lines made through a method flagged *EET 2.0 Contact Payment*, not
  ``amount_total`` (§ 5–6 ZoET, § 17 odst. 1 písm. f)). An order paid half in
  cash and half through a method flagged remote registers the cash half; an
  order with no contact money, or whose contact lines net to zero, registers
  nothing and says so in its chatter. Change given back is a negative cash
  line and nets out. A refund registers the negative sum of its contact lines.
- **Session-closing payments are never registered.** Closing a POS session
  books the takings as ``account.payment`` records; those sales were already
  registered one by one at the till, so a cash journal flagged *Contact
  Payments* no longer evidences them a second time.

Added
~~~~~

- The receipt prints **"Tržba bude odeslána dodatečně"** when the order is in
  scope (its contact lines do not net to zero, the same test the backend
  applies) but has no POK yet (queued, retrying, or the gateway did not answer
  within the response-time limit); a rejected message prints nothing. The
  contact flag of payment methods is loaded into the point of sale for that.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- **Everything under 19.0.1.1.0 below and the [Unreleased] entries above**, together with ``l10n_cz_eet2``
  19.0.1.1.0 and the new ``l10n_cz_eet2_pos_loyalty``.
  DISCHARGED 2026-10-31 by 7f51d0d1 on branch 18.0 (origin/18.0 ea53193a) — do not port this again.

[19.0.1.3.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak catalogue: translated the strings that were still English.

[19.0.1.1.0] — 2026-10-29
-------------------------

Fixed
~~~~~

- ``dat_trzby`` is the time of the payment (latest ``payment_date`` on the
  order), not the time the order was opened: § 16 odst. 2 ZoET places the sale
  at the moment the payment is received or ordered, and a restaurant table can
  sit open for hours.
- The synchronous send at the till now waits at most the company's *Response
  Time Limit* (mezní doba odezvy, § 19 ZoET) instead of a hard-coded 10 s; on a
  timeout the sale goes through and the scheduled job resends.
- A point of sale in another currency sent its totals unconverted; the base
  module now converts to CZK.
- README no longer claims the receipt fields are exposed through
  ``_load_pos_data_fields`` two paragraphs above the note that forbids overriding
  it.

Added
~~~~~

- ``_l10n_cz_eet2_amounts()`` hook so bridges can fill ``urceno_cerp_zuct`` /
  ``cerp_zuct`` (used by ``l10n_cz_eet2_pos_loyalty`` for gift cards and
  eWallets).
- The point-of-sale unit id is validated against the DIS+ shape.

Changed
~~~~~~~

- Relicensed to **AGPL-3**. Part of a repository-wide move to a single licence:
  everything Data Dance authors is AGPL-3 except the modules that depend on Odoo
  Enterprise, which OEEL forbids from carrying it. What differs between modules
  is now whether they are published, not how they are licensed.

[19.0.1.0.0] — 2026-07-04
-------------------------

Added
~~~~~

- Registers Point-of-Sale payments with the Czech EET 2.0 system, extending
  ``l10n_cz_eet2`` into POS.
- Per-payment-method EET flag on ``pos.payment.method`` and EET settings on
  ``pos.config``; ``pos.order`` carries the registration and its returned codes.
- Prints the POK (potvrzení o evidenci — proof of registration) on the receipt via
  a POS receipt template override.
