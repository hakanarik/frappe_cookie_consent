# Governance, Policy Snapshots, Retention & Export (v0.4)

Frappe Cookie Consent provides native Desk management and operational governance tools to support GDPR and KVKK consent management workflows. These controls are technical building blocks, **not** legal advice, statutory certification, or a guarantee of compliance; have qualified privacy counsel review your disclosures, retention periods, and legal bases before production use.

## Desk App & Workspace

In Frappe v16, the app registers itself natively via `add_to_apps_screen` (`hooks.py`), a standard **Desktop Icon**, and the **Frappe Cookie Consent** Desk **Workspace**:

- Visible **only to System Managers** (via `frappe_cookie_consent.permissions.has_app_permission` and Workspace/DocType roles). Guests and non-System-Manager portal users do not see the app tile or Desk views.
- Provides unified Desk access to:
  1. **Frappe Cookie Consent Settings** — banner, language profiles, logging, optional GTM/script/cleanup configuration, retention controls, and Governance action buttons.
  2. **Frappe Cookie Consent Log** — read-only anonymous consent event history with native Desk list filtering and reporting.
  3. **Frappe Cookie Consent Policy Snapshot** — immutable archive of published policy/disclosure states.

Desk registration does not inject any global Desk or website JavaScript/CSS (`app_include_js`, `web_include_js`, and `web_include_css` remain unset).

## Immutable Policy / Disclosure Revision Snapshots

Whenever **Frappe Cookie Consent Settings** is saved with **Enabled** checked, the app automatically computes a canonical SHA-256 hash of the active public policy state (`revision`, `default_language`, `expiry_days`, offered categories, logging/tracking flags, `translations`, and `cookie_cleanup_rules`) and inserts an immutable **Frappe Cookie Consent Policy Snapshot** (`rev-<revision>-<sha256[:12]>`):

- Existing snapshots cannot be modified through Frappe ORM (`PermissionError`); System Managers have read/report permission and Guests have no access.
- Saving unchanged enabled settings does not create duplicate snapshots.
- If settings change under an already-snapshotted `Consent Revision`, a new immutable snapshot is still preserved and Desk displays an orange reminder advising you to increment **Consent Revision** for material purpose or disclosure changes so returning visitors are re-prompted.
- Snapshots allow you to pair any recorded `Frappe Cookie Consent Log` row's `revision` with the exact notice text, policy URLs, and offered categories in force when that receipt was recorded.

## Log Retention & Pruning

Under **Governance & Log Retention** in **Frappe Cookie Consent Settings**:

- **Consent Log Retention (Days)** (`log_retention_days`): defaults to `0` (no automatic retention cutoff). Configurable range is `0` or `1–3650` days.
- **Automatically Prune Expired Consent Logs Daily** (`auto_prune_expired_logs`): **off by default**. Requires `log_retention_days >= 1` and Frappe's daily scheduler.
- Retention settings are administrative only and are **never** exposed by the guest `get_public_config` endpoint.
- **Manual pruning (System Manager only):** From **Frappe Cookie Consent Settings → Governance → Prune Expired Logs**, the Desk UI first runs a dry-run count (`frappe_cookie_consent.api.prune_expired_logs(dry_run=1)`) showing the exact cutoff UTC timestamp and matching row count, and only deletes rows after explicit confirmation.

## Subject / Audit Export & Erasure by Consent ID

Because consent logs store a pseudonymous UUIDv4 `consent_id` (and intentionally omit accounts, IPs, User-Agents, and page URLs), subject access, portability, and erasure workflows operate on the visitor's `consent_id` (stored in the `fcc_consent` cookie) or on a UTC date range:

- **Export (`frappe_cookie_consent.api.export_consent_records`):**
  - System Manager-only (Guests and non-System-Managers are denied).
  - Accessible from **Frappe Cookie Consent Settings → Governance → Export Consent Records (JSON)**.
  - Filters by optional UUIDv4 `consent_id`, optional `from_date` / `to_date` (`YYYY-MM-DD`, UTC), and bounded `limit` (`1–5000`).
  - Downloads a structured JSON bundle (`schema_version: "1.0"`) containing matching consent log entries paired with the corresponding **Policy Revision Snapshots** and an explicit operational-evidence note.
- **Erasure (`frappe_cookie_consent.api.delete_consent_records`):**
  - System Manager-only, requiring a strict UUIDv4 `consent_id` and explicit confirmation in Desk (**Governance → Delete by Consent ID**).
  - Permanently removes matching rows from `Frappe Cookie Consent Log` while leaving immutable `Policy Snapshot` records intact.

## GDPR / KVKK Operational Checklist (Non-Legal Guidance)

1. **Disclosures & policy links:** Replace the generic seed translations with accurate, plain-language notices and live HTTPS or site-relative Privacy / Cookie Policy URLs in every site language (including RTL where applicable).
2. **Purpose alignment:** Offer only categories (`Analytics`, `Marketing`) that correspond to real active processing; keep GTM and category-marked scripts off until verified.
3. **Revision discipline:** Increment **Consent Revision** whenever purposes, third-party categories, or material disclosure text change; verify the new immutable snapshot in **Frappe Cookie Consent Policy Snapshot**.
4. **Retention schedule:** Document your legal retention period for consent receipts, set **Consent Log Retention (Days)** accordingly, test **Prune Expired Logs** dry-run, and enable daily scheduled pruning only when authorized.
5. **Known limits:** Public consent logging is unauthenticated and pseudonymous (clients can forge requests; server time proves receipt only, not human interaction); database/backup copies follow your infrastructure backup retention policy; third-party vendor retention and GTM container tag governance remain separate responsibilities.
