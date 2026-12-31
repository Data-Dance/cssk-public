# l10n_cz_eet2: developer notes

Not user documentation: this file is not rendered into a page.

## Signature profile (spec §5.2, all mandatory)
Sign **only** `<soapenv:Body>` · digest **SHA-256** · signature **RSA-SHA256** ·
canonicalization **Exclusive C14N** · X.509 cert inline in a WS-Security
`BinarySecurityToken` · no Timestamp / WS-Addressing · message ≤ 12 kB.

## Configuration
Settings ▸ Accounting ▸ *Czech EET 2.0*: enable, pick environment
(playground/production), set the taxpayer **EIC** and default **unit id**
(`id_jednotky`), and select an uploaded **certificate**.

Certificates: *EET 2.0 ▸ Configuration ▸ Certificates* — upload the `.p12` and its
password, then **Test certificate**: it sends a verification-mode message
(`overeni=true`) that the gateway validates without recording a sale. It needs
the company's default unit id and is sent once: a transport failure or a
temporary gateway error ends it in `error` (no `next_attempt`), the cron never
picks a verification message up, and *Requeue* skips it. A daily
job warns 30/14/7 days before expiry (certificates live 366 days). (Python
`cryptography` loads the legacy RC2-40/3DES `.p12` directly; the system
`openssl` CLI would need `-legacy`.) Works with the `cryptography` Odoo pins
for Python < 3.12 (3.4.8, Odoo.sh among others): `not_valid_*_utc` only exist
from 42, so validity is read through a fallback to the naive-UTC attributes.

### Automatic renewal (CA EET 2.0 API)
An hourly job renews the certificate each company has selected, **N days before
it expires** (*Renew Certificate (days before expiry)* in the settings, default
30, 0 = off), through the CA EET 2.0 API (`caeetapi_jwt.yml`,
`lib/caeet_client.py`). The cycle, visible as the *Renewal* status on the
certificate and pushed along by **Renew with CA EET**:

1. `POST /request/renew`, authorised by a JWT (RS256, `x5t#S256` thumbprint)
   signed with the certificate being renewed, which must still be valid. The
   payload carries `iat` and `exp` (4 minutes): `caeetapi_jwt.yml` calls `{}`
   the minimum, but the CA procedure (`CAEET_postupy_zadost_certifikat_v2.pdf`)
   requires both, at most 5 minutes apart, and the live CA answers `{}` with
   401 "JWT expiration is required";
2. `GET /request/{reqId}/status` until the CA has issued the follow-up
   (`pollAfterSeconds` / `Retry-After` are honoured; 429 and 5xx defer, they
   never fail the cycle);
3. `claim-download`: the new PKCS#12 and its password are stored as a **new
   certificate record** ("… · renewed <date>", linked both ways);
4. a **verification-mode message** signed with the new certificate goes to the
   gateway; only `kod 0` continues;
5. the company is switched to the new certificate, `ack-download` tells the CA
   to discard its copy, and the old certificate is archived.

If the verification fails, or the CA rejects the request, the old certificate
stays in use, the download stays unacknowledged (the CA keeps it re-claimable
for 30 days) and one activity goes to an EET 2.0 manager; the button retries
the verification with the download already in hand.

Hosts are system parameters: `l10n_cz_eet2.caeet_url_production` (default
`https://ca.caeet.gov.cz/api`) and `l10n_cz_eet2.caeet_url_playground`
(default `https://ca.zkus.caeet.gov.cz/api`). **The playground mapping is our
reading of the spec's "zkušební prostředí"**: the published spec lists three
hosts (testovací, zkušební, produkční) without saying which non-production one
serves playground certificates. Confirm it against the playground kit before
relying on it, and change the parameter if it turns out to be `ca.test`.
Validation happens before the gateway does it: the EIC must be `CZ` + 8–10
digits, every unit id must have the DIS+ shape (2–9 digits ending in 1–4).

## Accounting (counter payments)
Contact payments registered outside POS are recorded on **`account.payment`
posting**: flag a journal *EET 2.0 Contact Payments* (Advanced Settings) to set
the default, and each payment carries its own *EET 2.0 Contact Payment* flag the
cashier can flip — the same bank account receives a QR scanned at the counter
(contact, § 6 ZoET) and the same QR paid from home (not). Flagged payments are
registered on posting (non-blocking; customer refunds paid out are sent as
negative `celk_trzba`; money paid to a supplier is not a sale and is never
registered). The payment form shows the POK/status, a *Send to EET* button for
retries and an *EET 2.0* stat button listing every message the payment produced.

**Storno (§ 8 ZoET).** Resetting a posted payment to draft or cancelling it
reverses a registered sale: a negative message with the same unit, till and
sequence number, dated at the reversal, is queued automatically. Re-posting the
payment registers a new sale. Payments created by closing a POS session are
never registered through the journal flag (the till already did it).

**Staging copies.** `data/neutralize.sql` is picked up by Odoo's database
neutralization (`odoo-bin neutralize`, Odoo.sh staging builds, "duplicate" with
neutralize): it switches EET 2.0 off on every company so a copy of production
never registers sales. Certificates and settings stay, so the copy can be
re-enabled against the playground with a playground certificate.

## Reliability: scheduled retry (no queue_job needed)
Because EET 2.0 has **no offline PKP/BKP code**, an unsent message is an obligation
to send later. This is handled by a lightweight **`ir.cron`** ("EET 2.0: Send
pending messages", every 2 min) — no extra worker process or OCA `queue_job`
dependency:

- Transactions carry `state` (`to_send` / `sending` / `retry` → `accepted` / `verified` /
  `rejected` / `error`), `attempt_count`, `next_attempt`.
- The cron sends everything due (`state in (to_send, retry)` and `next_attempt`
  passed), committing per message so one failure never rolls back the batch.
- **Error-aware, never gives up (§ 20 ZoET):** network/transport errors and
  temporary codes (`kod<0`, `8`) are retried with **exponential backoff**
  (30 s → 1 → 2 → 4 → 5 min, then every 5 min, before and after the 48 hours:
  § 20 says "bezodkladně po pominutí příčiny"). When an environment's gateway
  cannot be reached (`requests.ConnectionError` / `Timeout`), the cron stops
  after the first message of that environment and leaves the rest due, so one
  message probes per run and the queue drains as soon as it gets through. A
  message crossing the 48 h line is flagged *Past 48 h* and raises an activity
  for an EET 2.0 manager. *Warn After Attempts* (default 12) only logs.
  Permanent errors (`kod` 2/3/4/6/7) go to `rejected`; build/cert errors go to
  `error` and are still retried hourly; both are re-queued automatically when a
  certificate is re-uploaded or newly selected, or by hand with *Requeue*. Every
  attempt carries a fresh `uuid_zpravy` and the real `dat_odesl`; on a resend
  `prvni_zaslani` flips to `false` and the Data block never changes (methodology
  ch. 6). Earlier UUIDs are kept on the message.
- **One sender, and the attempt on record first.** `_send` takes the row
  `FOR UPDATE NOWAIT` (cron and till, two workers, a double click: the second
  one returns `busy`), sends only from `draft` / `to_send` / `retry` / `error`,
  and before the HTTP request writes `attempt_count + 1`, the new UUID, the
  XML and `state = sending` with `next_attempt` past the timeout, then
  **commits** and re-takes the lock. A `sending` message is nobody else's
  until that `next_attempt`; after it the attempt counts as lost. A worker that dies, or a transaction that
  is lost after the gateway answered, therefore leaves a message the cron
  resends with `prvni_zaslani=false`. The commit is skipped for
  verification-mode messages (they are sent inside the certificate-renewal
  cycle, whose row lock a commit would drop) and inside tests. Do not call
  `_send` from a business transaction that must stay atomic: queue with
  `_enqueue()`, which also triggers the cron for the moment the message is due.
- **The answer is checked against the request.** An answer whose header
  echoes another `uuid_zpravy`, a confirmation that echoes none (it is
  mandatory there, interface description 3.4.2), or a production message
  answered with `test="true"`, is stored but not taken: no POK, state `retry`. The response
  signature is not verified.
- **Certificate warnings, no refusals.** `policy_environment` is read from
  `certificatePolicies` (playground arc `1.2.203.19122063.10.2.` confirmed on
  the official test certificates; production `1.2.203.19122063.10.1.102.x.y`
  stated by the CA's certificate policy, `CAEET_certifikacni_politika_v1.pdf`). `config_warning` compares it with the recorded
  environment and, for the certificate the company has selected, the company's
  environment and EIČ against the certificate's CN.
- **Timestamps are written in the company's zone** (`partner_id.tz`, else
  Europe/Prague), not the current user's: the cashier sends first and the cron
  repeats, and the Data block of a repeat must be the same text.
- **Amounts are CZK** (§ 17 odst. 1 písm. f) ZoET): callers pass their own
  currency, the message converts at the company rate of the sale date and keeps
  the original amount for audit.
- **Two-tier by caller:** POS sends synchronously at the till (for the receipt
  POK), waiting at most the company's *Response Time Limit* (mezní doba odezvy,
  § 19 ZoET, default 5 s, at least 2 s) and falls back to the cron on failure;
  `account.payment` enqueues and lets the cron send (posting stays fast).
