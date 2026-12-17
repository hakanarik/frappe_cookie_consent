# Frappe Cookie Consent

An open-source, self-hosted cookie consent application for Frappe Framework v16.

**Powered by [Orestbida CookieConsent v3](https://github.com/orestbida/cookieconsent).** This project uses the upstream consent UI and preference lifecycle rather than implementing a second consent engine. The upstream MIT-licensed v3.3.1 browser assets are self-hosted and unmodified; see [third-party notices](docs/THIRD_PARTY.md).

## Status: v0.4.0 governance, Desk app & retention candidate

- Native Frappe v16 Desk app (`add_to_apps_screen`, Desktop Icon, and System Manager-only **Frappe Cookie Consent** Workspace).
- Native single DocType: **Frappe Cookie Consent Settings**, read-only **Frappe Cookie Consent Log**, and immutable **Frappe Cookie Consent Policy Snapshot**.
- Explicit public-page integration; no global website or Desk hooks.
- Opt-in preferences, necessary/analytics/marketing categories, revision and expiry.
- Equal accept/reject controls and reopening preferences.
- Configurable language profiles, with English and Turkish examples. Add any language in settings without changing JavaScript. Document locale drives selection; the site-configured fallback applies if unavailable.
- Optional anonymous server-side consent events, idempotent retries and native read-only log access.
- Optional Basic Consent Mode v2 and GTM integration; native Orestbida category scripts and scoped cookie cleanup.
- Immutable policy/disclosure revision snapshots, opt-in retention/pruning, and System Manager JSON export & `consent_id` erasure controls.
- No external SaaS, CDN, or ERPNext requirement for the consent UI and logging. GTM is an optional external service.

**Optional tracking, logging, and automatic log pruning are disabled by default.** This candidate controls only its own GTM loader and explicitly marked scripts; it cannot control unrelated tags or automatically configure a GTM container. Read [Tracking integration](docs/TRACKING_INTEGRATION.md) and [Governance & retention](docs/GOVERNANCE_AND_RETENTION.md) before production adoption. GDPR/KVKK-oriented controls are technical building blocks, not legal advice, certification or a compliance guarantee.

## Installation

See [Installation](docs/INSTALLATION.md), [Configuration](docs/CONFIGURATION.md), [Consent logging](docs/CONSENT_LOGGING.md), [Tracking integration](docs/TRACKING_INTEGRATION.md), and [Governance & retention](docs/GOVERNANCE_AND_RETENTION.md). The banner, server-side logging, optional tracking integrations, and automatic pruning are disabled by default.

## Roadmap

- v0.1: native settings, opt-in preference UI, locale profiles.
- v0.2: event-based consent recording, validation, idempotency, data minimization and native authorized log access.
- v0.3: Basic Consent Mode v2, GTM gating, withdrawal and category-scoped cleanup.
- v0.4: Desk app & workspace, immutable policy/disclosure revision snapshots, retention/pruning and export/erasure controls; GDPR/KVKK-oriented documentation.
- v0.9: end-to-end verification including Ratbe corporate site.
- v1.0: human-accepted stable release.

v0.1, v0.2 and v0.3 are merged. v0.4 is a candidate awaiting runtime verification and maintainer acceptance; later milestones are planned.

## Source tests

`python -m unittest discover -s tests -v` and `node --test tests/*.test.cjs`. These do not replace runtime acceptance.

## License

MIT, see [LICENSE](LICENSE). CookieConsent is separately MIT-licensed by Orest Bida.
