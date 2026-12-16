# Frappe Cookie Consent

An open-source, self-hosted cookie consent application for Frappe Framework v16.

**Powered by [Orestbida CookieConsent v3](https://github.com/orestbida/cookieconsent).** This project uses the upstream consent UI and preference lifecycle rather than implementing a second consent engine. The upstream MIT-licensed v3.3.1 browser assets are self-hosted and unmodified; see [third-party notices](docs/THIRD_PARTY.md).

## Status: v0.2.0 consent logging candidate

- Native single DocType: **Frappe Cookie Consent Settings**.
- Explicit public-page integration; no global website or Desk hooks.
- Opt-in preferences, necessary/analytics/marketing categories, revision and expiry.
- Equal accept/reject controls and reopening preferences.
- Configurable language profiles, with English and Turkish examples. Add any language in settings without changing JavaScript. Document locale drives selection; the site-configured fallback applies if unavailable.
- Optional anonymous server-side consent events, idempotent retries and native read-only log access.
- No external SaaS, CDN, or ERPNext requirement.

**This candidate does not load, block or stop existing tracking tags, clear vendor cookies or integrate GTM.** Do not treat it as a production CMP or deploy it as the only control on a tracked website. Policy history, retention automation, Google Consent Mode v2 and production verification are subsequent work. GDPR/KVKK-oriented controls are a project goal, not legal advice, certification or a compliance guarantee.

## Installation

See [Installation](docs/INSTALLATION.md) and [Configuration](docs/CONFIGURATION.md). Installation and server-side logging are disabled by default. See [Consent logging](docs/CONSENT_LOGGING.md).

## Roadmap

- v0.1: native settings, opt-in preference UI, locale profiles.
- v0.2: event-based consent recording, validation, idempotency, data minimization and native authorized log access.
- v0.3: Basic Consent Mode v2, GTM gating, withdrawal and category-scoped cleanup.
- v0.4: policy/disclosure version history, retention and export controls; GDPR/KVKK-oriented configuration/documentation.
- v0.9: end-to-end verification including Ratbe corporate site.
- v1.0: human-accepted stable release.

v0.1 is merged; v0.2 is a candidate awaiting real Frappe runtime and browser acceptance. Later milestones are planned.

## Source tests

`python -m unittest discover -s tests -v` and `node --test tests/*.test.cjs`. These do not replace runtime acceptance.

## License

MIT, see [LICENSE](LICENSE). CookieConsent is separately MIT-licensed by Orest Bida.
