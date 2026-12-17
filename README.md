# Frappe Cookie Consent

An open-source, self-hosted cookie consent management application for **Frappe Framework v16** (Python 3.14+, no ERPNext dependency).

**Powered by [Orestbida CookieConsent v3](https://github.com/orestbida/cookieconsent).** This application uses the upstream consent UI and preference lifecycle rather than implementing a second consent engine. The upstream MIT-licensed v3.3.1 browser assets are self-hosted and unmodified; see [third-party notices](docs/THIRD_PARTY.md).

## Features (v1.0.0)

- **Native Frappe v16 Desk App & Workspace:** Appears as **Cookie Consent** in Frappe's Apps screen (`add_to_apps_screen`), Desktop Icon grid, and Desk Workspace for **System Managers only**. No Frappe core edits.
- **Explicit Public-Page Opt-In:** Included only on intended public templates (`consent_assets.html` and `consent_preferences.html`). Never injects global `app_include_js`, `web_include_js`, or `web_include_css` into Desk, login, or customer portals.
- **Fail-Closed Defaults:** Banner, server-side logging, GTM integration, category-marked script management, and automatic log pruning all start disabled. When disabled, `get_public_config` returns strictly `{"enabled": false}`.
- **Opt-In Preference Lifecycle:** Necessary, analytics, and marketing categories; equal-weight accept/reject controls; preference reopening; policy revision reset and configurable preference expiry (1–365 days).
- **Extensible Localization & RTL:** Configurable JSON language profiles (English and Turkish seed examples; add any language or regional locale without changing JavaScript), document-driven locale matching with explicit fallback, and RTL support. Escapes plain text before rendering.
- **Optional Anonymous Consent Logging:** Read-only **Frappe Cookie Consent Log** DocType, credential-free/referrer-free POST with native IP rate limiting, deterministic SHA-256 deduplication, bounded offline retry queue, and expiring persistent acknowledgement (no polling). No IP, account ID, User-Agent, or page URL stored in consent rows.
- **Optional Basic Consent Mode v2 & Scoped Cleanup:** Default-denied Google Consent Mode v2 signals, single gated GTM container load only after an offered optional category is granted, conflict fail-closed detection, native Orestbida category-marked script activation, explicit name/prefix cookie cleanup rules protecting essential/session cookies, and native reload on withdrawal.
- **Governance, Policy Snapshots & Retention:** Immutable **Frappe Cookie Consent Policy Snapshot** records per published policy state, opt-in retention days with dry-run/manual/daily scheduled pruning, and System Manager-only JSON export (pairing logs with policy snapshots) and `consent_id` erasure.

## Important Scope & Legal Notice

This application controls only its own GTM loader and explicitly marked scripts on included public pages; it cannot control unrelated tags or automatically configure an external GTM container. Public consent logging is unauthenticated and pseudonymous (server timestamps establish receipt time only). GDPR/KVKK-oriented controls are technical building blocks, **not** legal advice, statutory certification, or a compliance guarantee. Review disclosures, GTM additional consent checks, and retention periods with qualified privacy counsel before enabling production tracking.

## Documentation

- [Installation, Upgrade & Uninstall](docs/INSTALLATION.md)
- [Configuration & Localization](docs/CONFIGURATION.md)
- [Consent Event Logging](docs/CONSENT_LOGGING.md)
- [Consent-Controlled Tracking & GTM](docs/TRACKING_INTEGRATION.md)
- [Governance, Policy Snapshots, Retention & Export](docs/GOVERNANCE_AND_RETENTION.md)
- [Third-Party Notices](docs/THIRD_PARTY.md)
- [Changelog](CHANGELOG.md)

## Testing

- **Standalone source tests (no Frappe runtime required):**
  - `python3 -m unittest discover -s tests -v`
  - `node --test tests/*.test.cjs`
- **Native Frappe integration tests (on a Frappe v16 bench site):**
  - `bench --site YOUR_SITE run-tests --app frappe_cookie_consent`

## Compatibility

Verified against **Frappe Framework v16.65.0** (Python 3.14, MariaDB, Redis) with standalone unit suites, isolated native install/upgrade/Desk/WSGI checks, and real headless Chrome end-to-end tests. See [Installation](docs/INSTALLATION.md) for operator pre-production checks (including full `bench migrate` on your target bench and real GTM + Tag Assistant container verification).

## License

MIT, see [LICENSE](LICENSE). Orestbida CookieConsent v3.3.1 is separately MIT-licensed by Orest Bida.
