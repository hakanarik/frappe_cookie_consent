# Consent event logging (v0.2)

Enable **Enable Server-side Consent Logging** in Frappe Cookie Consent Settings only after choosing the purposes and applicable notice. Logging is opt-in for the site operator and independent of the visitor's category choices: both refusal and acceptance can be recorded. The existing preference UI works with logging disabled.

## Native data model

**Frappe Cookie Consent Log** is an event history, not a mutable visitor profile.

| Field | Meaning |
|---|---|
| name | SHA-256 idempotency key derived from event content |
| consent_id | Random upstream UUIDv4; not a Frappe account ID |
| revision | Current configured consent revision |
| categories_json | Explicit necessary, analytics, marketing booleans |
| language | Configured locale reported by the browser |
| client_timestamp | Browser-reported UTC time (unverified) |
| recorded_at_utc | UTC server receipt time |

System Managers have native read/report permission. Guests do not have DocType read, list, create, edit, rename or delete permission. The POST service validates an event and inserts it internally. Ordinary updates are rejected. This is not a cryptographic tamper-proof ledger: database administrators and privileged server code can alter records.

No raw IP, IP hash, account ID, User-Agent or page URL is stored by the app. The native rate limiter uses IP-based transient counters; framework, proxy and infrastructure logs have their own policies. UUIDs are pseudonymous, not a guarantee of anonymity under privacy law.

## Delivery

The same-origin POST endpoint is `/api/method/frappe_cookie_consent.api.save_consent`. It accepts a strict JSON object:

    {
      "consent_id": "70c75b8b-6a3e-4a65-9e66-dcdfbb71e32a",
      "revision": 1,
      "categories": {"necessary": true, "analytics": false, "marketing": false},
      "language": "en",
      "client_timestamp": "2026-12-17T00:00:00.123Z"
    }

The browser sends no account credentials and suppresses referrers. The endpoint requires Guest, a current enabled policy, configured language, valid UUID and category values; previously accepted IDs may be acknowledged after a revision changes. It uses native IP-based limiting (60 requests per minute). A successful response has `message.saved=true` and `message.event_id`. The deterministic key excludes locale so changing page language without changing consent is not another event.

Callbacks record initial and changed choices and recover an existing cookie if necessary. Pending delivery is retried on page load and network recovery using localStorage (up to 64 queued events, expiry checked after 7 days); memory fallback is used when storage is unavailable. The last server-acknowledged event key is stored in localStorage, with an expiry based on the browser choice time and configured preference lifetime. It is read before sending, including across tabs and reopened browser sessions; session storage and memory are fallbacks if persistent storage is blocked. The receipt expires on next use, is cleared when logging is disabled and is replaced by a subsequent acknowledged choice. The client does not poll. Each included page still fetches public configuration once so policy revisions and settings can take effect. Concurrent in-flight requests, cleared or blocked storage, or lost acknowledgements may still cause an idempotent retry; server-side deduplication remains authoritative. Temporary failures retain pending events, validation failures discard them. Preferences still work on logging failure. No guarantee of delivery exists if storage is cleared, the queue fills, policy changes before retry or the browser never reconnects.

An unauthenticated endpoint cannot prove that a human saw or clicked a notice; clients can forge payloads. Server receipt time establishes receipt only. Immutable policy/disclosure revision snapshots, retention/pruning controls, and System Manager JSON export and `consent_id` erasure are documented in [Governance & retention](GOVERNANCE_AND_RETENTION.md). Establish a real retention policy and consult qualified privacy counsel before production adoption. This app is not a compliance certification.

## Runtime acceptance

On an isolated Frappe v16 site, verify:
- Native install/upgrade, logging default off, Settings and Log permissions.
- With logging off, preferences function and no events are written.
- Reject all, accept all, and change categories; exactly one row for each distinct choice.
- Reload, new tab, browser restart and locale navigation with a valid persistent receipt cause no new consent POST. A repeated identical POST still produces no duplicate rows.
- Logged-in public pages send events as Guest (no account association).
- Guest direct resource GET/POST and unauthorized log access fail; invalid payload/stale revision/cross-site POST fail.
- Server timestamp and revision/category values are correct; disabled logging prevents writes.
- Offline/reconnect retry works; no logger/assets on excluded routes.
- Uninstall or migration rollback on disposable data; no production deploy.
