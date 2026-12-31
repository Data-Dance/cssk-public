=========
Changelog
=========

All notable changes to **l10n_cz_eet2** are documented here.
Versioning follows the Odoo manifest (``19.0.x.y.z``); format follows Keep a Changelog.

[Unreleased]
------------

[19.0.1.4.2] — 2026-12-31
-------------------------

From an outside review of the published 18.0 modules; the same code is here.

Security
~~~~~~~~

- **The certificate file and its password are readable by EET 2.0 managers
  only.** Every invoicing user holds the *EET 2.0 User* group, which reads the
  certificate model, and neither field was restricted: the menu was hidden,
  but an RPC ``read`` returned the ``.p12`` and its password. Both fields now
  carry the manager group, and signing reads them as superuser, so a sale
  posted by a user without that group is sent as before.

[19.0.1.4.1] — 2026-12-17
-------------------------

From a customer's test of the 17.0 port on Odoo.sh.

Fixed
~~~~~

- **A certificate can be uploaded with the** ``cryptography`` **Odoo pins for
  Python < 3.12** (3.4.8, Odoo.sh among others). Reading its validity used
  ``not_valid_before_utc`` / ``not_valid_after_utc``, which exist only from
  ``cryptography`` 42, so the upload failed with an ``AttributeError``.
- **Certificate renewal through CA EET 2.0 is authorised again.** The JWT
  carried an empty payload, which ``caeetapi_jwt.yml`` calls the minimum; the
  CA procedure (``CAEET_postupy_zadost_certifikat_v2.pdf``) requires ``iat``
  and ``exp`` at most five minutes apart, and the CA answered every call with
  401 "JWT expiration is required". The token now lives four minutes.
- **A verification-mode message is sent once.** A test that could not reach
  the gateway, or got a temporary error, was retried by the scheduled job like
  a sale, indefinitely (44 attempts in the reported case). It records no sale,
  so it now ends in *Error* with the reason; *Requeue* leaves it alone. The
  upgrade stops the ones still being retried.
- **Testing a certificate needs the company's unit id.** It was replaced by
  11 when empty, which made a configuration without one look ready.
- **A back-office payment keeps the end of its name** in ``porad_cis`` when the
  name is longer than 25 characters: the sequence is there.

Changed
~~~~~~~

- The production certificate-policy arc used by the certificate warning is now
  the one the CA's certificate policy states (``1.2.203.19122063.10.1.102``),
  no longer an inference. The user page says which certificates to use on the
  playground and that the shared test certificates cannot be renewed.

[19.0.1.4.0] — 2026-12-03
-------------------------

Fixed
~~~~~

- **An attempt is on record before the request leaves, and one sender holds a
  message at a time.** ``_send`` takes the row ``FOR UPDATE NOWAIT``, sends
  only from ``draft`` / ``to_send`` / ``retry`` / ``error``, and commits the
  counted attempt (its UUID, its XML, the new state ``sending`` with
  ``next_attempt`` past the timeout) before the HTTP request; until that
  moment nobody else sends it. A worker that dies or a
  transaction that is lost after the gateway answered now leaves a message the
  scheduled job resends with ``prvni_zaslani=false``; before, the lost attempt
  was not counted and the sale went out a second time as a first sending. A
  second press of *Send to EET* on an accepted message, or the job and a
  button reaching the same message together, no longer sends twice. *Send to
  EET* is hidden on a rejected message, which goes through *Requeue*.
  Verification-mode messages are not committed mid-way (they are sent inside
  the certificate-renewal cycle).
- **The answer is checked against the request.** An answer whose header echoes
  another ``uuid_zpravy``, a confirmation that echoes none (mandatory there,
  interface description 3.4.2), or a production message answered with the
  non-production flag, is stored but not taken as an acceptance: no POK, the
  message is retried. The response signature is still not verified.
- **Retry cadence follows § 20 ("bezodkladně po pominutí příčiny").** 30 s, 1,
  2, 4 and then every 5 minutes, before and after the 48 hours; it was 2 → 60
  minutes, then hourly. So that a long outage does not turn into a queue of
  timeouts, the scheduled job stops at the first message of an environment
  whose gateway cannot be reached and leaves the rest due: one probe per run,
  and the whole queue the moment it gets through.
- **Message timestamps are written in the company's time zone**
  (``partner_id.tz``, else Europe/Prague) instead of the current user's. The
  cashier sent ``dat_trzby`` as ``…+01:00`` and the scheduled job repeated the
  same instant as ``…+00:00``, so the Data block of a repeat was not the text
  of the first sending, which the methodology (ch. 6) requires it to be.
- Queued messages (back-office payments, stornos) **wake the scheduled job**
  for the moment they fall due instead of waiting for its next two-minute run.

Added
~~~~~

- **Certificate warnings.** The certificate shows the environment it was
  *issued for*, read from its certificate policy, and a warning on the
  certificate and in the settings when it was issued for the other environment
  than recorded, when the company sends to another environment than its
  selected certificate, or when the EIČ in the certificate is not the
  company's. Warnings only, nothing is refused. The playground policy arc is
  confirmed on the official test certificates; the production arc is its
  sibling and still has to be confirmed on a real certificate. A migration
  fills *Issued for* on the certificates already stored.

Carry-over to 18.0 and 17.0
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Everything in 19.0.1.4.0 is owed to both. Not checked on those branches when
this was written: read their ``_send`` and scheduled job first.

Added
~~~~~

- **Automatic certificate renewal** through the CA EET 2.0 API
  (``caeetapi_jwt.yml``; ``lib/caeet_client.py``, no Odoo import). An hourly
  job renews the certificate a company has selected N days before it expires
  (setting *Renew Certificate (days before expiry)*, default 30, 0 = off):
  ``renew`` authorised by a JWT (RS256, ``x5t#S256``) signed with the
  certificate itself, ``status`` polled with the CA's ``pollAfterSeconds`` /
  ``Retry-After``, ``claim-download`` stored as a new certificate record
  linked both ways, a **verification-mode message** sent with the new
  certificate, and only on ``kod 0`` the company switched, ``ack-download``
  sent and the old certificate archived. A failed verification or a CA
  rejection keeps the old certificate in use, leaves the download
  unacknowledged (re-claimable for 30 days) and raises one activity; 429 and
  5xx defer and never fail the cycle. *Renew with CA EET* on the certificate
  starts or pushes the cycle. Hosts are system parameters
  ``l10n_cz_eet2.caeet_url_production`` / ``_playground``; the playground
  default (``ca.zkus``) is a reading of the spec that still has to be confirmed
  against the playground kit.

Fixed
~~~~~

- Nobody could open the EET 2.0 menus after a fresh install: the two EET groups
  were not implied by any accounting group, so even the administrator got an
  Access Error on every EET view (found in a browser check). *Accounting
  Manager* now implies *EET 2.0 Manager* and *Invoicing* implies *EET 2.0 User*.

Added
~~~~~

- **Storno on a reversed payment (§ 8 ZoET).** Resetting a posted payment to
  draft or cancelling it undoes a registered sale; a negative message with the
  same unit, till and sequence number, dated at the reversal, is queued
  (methodology ch. 4: a correction is evidenced when its reason is found). It
  is sent for an accepted sale and for one still queued, which will be sent
  (§ 20); not for a rejected one, which was never evidenced. The sale message
  stays as it is and the gateway keeps both. Re-posting the payment registers
  a new sale. Every message a payment produced is listed behind a stat button;
  the storno and its sale point at each other.
- A fresh ``uuid_zpravy`` and the real ``dat_odesl`` on **every attempt**, the
  Data block unchanged (methodology ch. 6: the repeated sending changes UUID,
  dat_odesl and prvni_zaslani). Earlier UUIDs are kept on the message for
  support.
- ``data/neutralize.sql``: Odoo's database neutralization (``odoo-bin
  neutralize``, Odoo.sh staging copies) switches EET 2.0 off on every company,
  so a copy of production never registers sales with the Financial
  Administration. Settings and queued messages are kept.

Fixed
~~~~~

- Only **customer** money is a tržba: a payment to a supplier from a journal
  flagged *Contact Payments* is no longer registered as a negative sale. A
  customer refund paid out still is (§ 8).
- *Send to EET* on a payment reuses its message instead of creating a second
  one: the old record would have stayed in the queue and both could be
  accepted, evidencing the sale twice (second-opinion review finding).
- A storno goes to the **environment the sale went to**, never to the
  company's current one, and keeps the sale's certificate when the company
  has since moved to the other environment.
- Two partial unique indexes back the Python guards: one storno per sale, one
  live sale per payment. A double click on *Reset to draft* or two posts of
  one payment by two workers now fail the second insert, which is logged,
  instead of evidencing twice.

Carry-over to 18.0
~~~~~~~~~~~~~~~~~~

- The automatic certificate renewal above is owed to 18.0 as well.
  DISCHARGED 2026-10-31 by 7f51d0d1 on branch 18.0 (origin/18.0 ea53193a) — do not port this again.
- **Everything under 19.0.1.1.0 below and the [Unreleased] entries above.** 18.0 carries the same two modules with
  the same retry, timezone, currency and validation gaps; port the lot together
  with ``l10n_cz_eet2_pos`` 19.0.1.1.0 and the new ``l10n_cz_eet2_pos_loyalty``.
  DISCHARGED 2026-10-31 by 7f51d0d1 on branch 18.0 (origin/18.0 ea53193a) — do not port this again.

[19.0.1.3.1] — 2026-11-05
-------------------------

Fixed
~~~~~

- Slovak catalogue: translated the strings that were still English.

[19.0.1.1.0] — 2026-10-29
-------------------------

Review against Act No. 180/2026 Sb. (published October 2026), the data-interface
description v1.2a (2026-10-02), the item-by-item methodology "Popis položek
datové zprávy" (2026-10-15) and the Financial Administration's EET 2.0 Q&A.

Fixed
~~~~~

- **A message is never abandoned.** The scheduled sender used to give up after
  *Max Send Attempts* (about seven hours of backoff) and park the message in
  ``error``, which no later run touched. § 20 ZoET requires sending as soon as
  the cause passes, at the latest within 48 hours of the sale, and the duty
  survives that deadline (FS answer 5570). Retries now keep the exponential
  backoff until 48 hours after ``dat_trzby`` and continue hourly afterwards;
  a message crossing the line is flagged *Past 48 h* and raises one warning
  activity for an EET 2.0 manager. *Max Send Attempts* is now *Warn After
  Attempts*: it logs, it does not stop. A message that could not even be built
  (no, expired or wrong-password certificate) stays in ``error`` for
  visibility but is retried hourly as well, and an unexpected crash inside the
  sender is rolled back to a savepoint and scheduled like any other failure
  instead of re-running every two minutes.
- **Response timestamps were stored in the server's local zone.** ``dat_prij`` /
  ``dat_odmit`` were converted with a bare ``astimezone()`` before the offset
  was dropped, so a host running in Europe/Prague stored them one to two hours
  off. They are converted to UTC now.
- **Foreign-currency sales were sent unconverted.** A till or payment in EUR
  reported the EUR figure as if it were CZK. ``create_from_values`` converts
  ``celk_trzba``, ``urceno_cerp_zuct`` and ``cerp_zuct`` to CZK at the company
  rate of the sale date (FS answer 5012: the total is always in CZK) and keeps
  the original amount and currency on the message for audit.
- Messages that could not be built or were rejected for a bad signature are put
  back in the queue automatically when a certificate is re-uploaded or a new
  one is selected for the company, and a *Requeue* button does the same by hand.
- The *POK* wording of the 19.0.1.0.0 entry below was corrected: EET 2.0 has no
  FIK / BKP / PKP, the gateway returns a POK and nothing else.
- The EET 2.0 *certificate* picker in Settings listed every company's
  certificates: Odoo drops a string domain when it copies a field into a
  related one.

Added
~~~~~

- **Validation before the gateway does it.** The taxpayer EIC must be ``CZ`` +
  8–10 digits (error 6 on every message otherwise) and every evidence-unit
  number (company, journal, point of sale) must have the DIS+ shape, two to
  nine digits ending in 1–4 (warning 6 otherwise). The EIC is pre-filled from
  the company VAT number when that already has the right shape (§ 18 ZoET:
  EIČ = DIČ).
- **Response time limit (mezní doba odezvy, § 19 ZoET)** as a company setting,
  default 5 s, at least 2 s. The synchronous point-of-sale send waits that long
  for the POK; the scheduled sender keeps a longer transport timeout.
- **Test certificate** button: sends a verification-mode message
  (``overeni=true``) signed with the certificate to its environment. The
  gateway validates schema, signature and EIC and answers with code 0 without
  recording a sale, which proves the certificate, its password and the network
  path. The production endpoint accepts such messages from 2026-11-01.
- **Per-payment contact flag** on ``account.payment``: the journal only gives
  the default. The same bank account receives a QR scanned at the counter (a
  contact payment, § 6 ZoET) and the same QR paid from home (not one); the
  cashier decides per payment (FS answers 574, 586, 2532).
- **Certificate expiry warnings**: a daily job raises one activity 30, 14 and
  7 days before a certificate expires (a pokladní certifikát lives 366 days).
  Automated renewal through the CA EET API is noted as a TODO in
  ``models/eet2_certificate.py`` with the endpoint facts.
- Chatter on messages and certificates, so the warnings have somewhere to live.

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

- Sends registered-sale data messages to the Czech EET 2.0 system
  (Elektronická evidence tržeb) over the v4.1 SOAP data interface with WS-Security
  (``lib/eet2_client.py``), returning the POK acknowledgement code. (Corrected
  2026-10-29: this entry originally claimed "FIK / BKP / PKP codes", which EET 2.0
  does not have.)
- ``eet2.certificate`` model storing and using the taxpayer's signing certificate
  (WS-Security signature; requires ``cryptography``, ``lxml``, ``requests``).
- ``eet2.transaction`` ledger of sent registrations with retry handling and a
  scheduled cron for pending/failed messages (``data/ir_cron.xml``).
- Company / journal / payment configuration for EET registration
  (``res.company``, ``account.journal``, ``account.payment``, config settings) plus
  dedicated menus and security groups/access rules.
