# Changelog

All notable changes to **Frappe Cookie Consent** are documented in this file.

## v1.0.0 — Stable Open-Source Release

- Stable Frappe Framework v16 release (`frappe >=16.0.0,<17.0.0`, Python `>=3.14`, no ERPNext dependency).
- Native Frappe `IntegrationTestCase` test modules alongside all three DocTypes for standard `bench --site <site> run-tests --app frappe_cookie_consent` discovery, in addition to standalone zero-Frappe Python (`unittest`) and JavaScript (`node --test`) source suites.
- Release documentation, upgrade/uninstall guidance, PEP 621 package metadata, and verified Frappe v16.65.0 compatibility matrix.

## v0.4.0 — Governance, Desk App, Policy Snapshots & Retention

- Registered as a native Frappe v16 Desk app via `add_to_apps_screen`, standard **Desktop Icon**, and System Manager-only **Frappe Cookie Consent** Workspace (no global Desk or website JS/CSS hooks).
- Added immutable **Frappe Cookie Consent Policy Snapshot** DocType capturing canonical SHA-256 policy/disclosure snapshots whenever enabled settings are saved.
- Added opt-in **Governance & Log Retention** controls (`log_retention_days`, daily `auto_prune_expired_logs` scheduler hook, dry-run/manual prune) and System Manager-only Desk actions/endpoints for JSON export (pairing logs with policy snapshots) and UUIDv4 `consent_id` erasure.
- Added GDPR/KVKK-oriented operational documentation (`docs/GOVERNANCE_AND_RETENTION.md`).

## v0.3.0 — Basic Consent Mode v2, GTM Gating & Scoped Cleanup

- Added opt-in Google Tag Manager integration using Basic Consent Mode v2 (default denied, independent analytics/marketing signal mapping, single gated GTM loader, conflict fail-closed detection).
- Added opt-in native Orestbida `type="text/plain" data-category="..."` script management and explicit scoped cookie cleanup rules (exact names and literal prefixes, protected session/essential/consent cookies, cross-category overlap rejection, native reload on optional-category withdrawal).
- Added tracking integration documentation (`docs/TRACKING_INTEGRATION.md`).

## v0.2.0 — Optional Anonymous Consent Logging

- Added read-only **Frappe Cookie Consent Log** DocType and anonymous, rate-limited `save_consent` endpoint with deterministic SHA-256 event deduplication (locale navigation does not create duplicate events).
- Added credential-free, referrer-suppressed browser delivery (`consent_logger.js`) with bounded offline retry queue and persistent expiring acknowledgement receipt (no polling).

## v0.1.0 — Foundation

- Self-hosted, unmodified Orestbida CookieConsent v3.3.1 (MIT) frontend adapter.
- Native **Frappe Cookie Consent Settings** single DocType with explicit opt-in templates (`consent_assets.html`, `consent_preferences.html`), equal accept/reject controls, preference reopening, revision/expiry support, arbitrary language profiles, regional locale fallback, and RTL support.
