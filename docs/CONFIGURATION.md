# Configuration

Open **Frappe Cookie Consent Settings** in Desk as System Manager.

- Enabled: off by default. A public template must explicitly include the assets.
- Consent Revision: integer, starts at 1. Increase when material purposes, categories or disclosure text change; old revisions must be requested again.
- Preference Expiry (Days): defaults to 182. The configurable range is 1–365 days; this is a technical setting, not a statutory retention rule.
- Offer Analytics / Marketing Category: off by default. Necessary is read-only. Offer categories only for actual disclosed purposes; optional tracking is disabled unless explicitly configured.
- Enable Server-side Consent Logging: off by default. Enable only after configuring disclosures and retention responsibilities. See [Consent logging](CONSENT_LOGGING.md).
- Enable Google Tag Manager (Basic Consent Mode): off by default. Set GTM Container ID only for your own configured container.
- Manage Category-marked Scripts: off by default. Enables native upstream management of explicitly marked template scripts.
- Category Cookie Cleanup Rules (JSON): defaults to an empty object. Explicit scoped name or prefix rules; no arbitrary scripts or regex. See [Tracking integration](TRACKING_INTEGRATION.md).
- Consent Log Retention (Days): defaults to `0` (no automatic cutoff; valid range `0` or `1–3650` days). Administrative setting only; never returned by the public API.
- Automatically Prune Expired Consent Logs Daily: off by default. Requires `Consent Log Retention (Days) >= 1` and Frappe's daily scheduler. See [Governance & retention](GOVERNANCE_AND_RETENTION.md).
- Default Language: a key in Translations.
- Translations: native JSON Code field, keyed by lowercase locale (e.g. en, tr, de, pt-br, zh-hant). English and Turkish are seed examples, not a language allowlist.

The browser uses the current document HTML language, matching the configured locale exactly or successively removing trailing subtags. It falls back to Default Language. Browser language does not override document language. To add another language, copy one full profile in the JSON field, add the new locale key, provide translated text and policy URLs, and save. For RTL languages, set rtl to true. No source code changes are required.

Each language profile contains these required plain-text fields:

| Field | Purpose |
|---|---|
| consent_title, consent_description | First-layer notice |
| accept_all, reject_all, manage_preferences | First-layer actions |
| preferences_title, save_preferences, close_preferences | Preference modal |
| necessary_title, necessary_description | Essential purpose |
| analytics_title, analytics_description | Optional measurement purpose |
| marketing_title, marketing_description | Optional advertising purpose |
| privacy_label, cookie_label | Link captions |
| privacy_url, cookie_url | Optional site-relative or HTTPS links |
| rtl | Optional boolean (default false) |

The initial translation JSON is shown in the Desk field. Each profile must have all required text fields even if optional categories are not yet offered. Plain text is escaped before being passed to the upstream HTML-rendering interface; arbitrary HTML, scripts and unsafe URL schemes are not accepted as executable content. Review actual policy URLs and purposes; the generic seed text is illustrative.

The cookie fcc_consent uses the upstream preference lifecycle (host-only via an empty domain, path=/, SameSite=Lax, Secure on HTTPS, no localStorage). CookieConsent provides the consent ID in the cookie. With event logging enabled, the random ID is sent to the site endpoint without account credentials. The preference itself remains in the cookie; localStorage is used only for a bounded pending-delivery queue and the expiring last acknowledged event receipt.

The public API is GET /api/method/frappe_cookie_consent.api.get_public_config and exposes only validated non-secret presentation settings. Its disabled or invalid response is {"enabled": false}. The JSON translations are public by design; do not enter private data or credentials.

Do not connect production analytics or marketing until the real container and cookie behavior have been verified. The app controls only its own loader and the marked scripts on included pages.
