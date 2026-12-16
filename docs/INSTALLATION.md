# Installation (v0.3.0 consent-controlled tracking candidate)

Frappe v16, Python 3.14+; ERPNext is not required. Standard Frappe Bench commands (or the equivalent operations in your supported Pilot setup). Use a disposable development site until real runtime smoke tests have passed. The PR must be reviewed/merged before treating the default branch as installable.

```sh
bench get-app https://github.com/hakanarik/frappe_cookie_consent
bench --site YOUR_DEV_SITE install-app frappe_cookie_consent
bench --site YOUR_DEV_SITE migrate
bench build --app frappe_cookie_consent
bench --site YOUR_DEV_SITE clear-cache
```

For candidate validation, use the explicitly reviewed development branch with the bench get-app branch option, not an unverified release. Check that the site's installed applications include the app and that **Frappe Cookie Consent Settings** opens as System Manager. Install starts disabled. The vendored browser assets are served from the normal Frappe app asset path; no external CDN or npm runtime dependency is needed.

## Public template integration

Insert the following only in the shared head of the intended public website templates, before optional scripts. Remove independently loaded Google tags, GTM snippets, measurement preconnects and GTM noscript iframes:

```jinja
{% include "templates/frappe_cookie_consent/consent_assets.html" %}
```

In the footer of those same pages:

```jinja
{% include "templates/frappe_cookie_consent/consent_preferences.html" %}
```

For a custom HTML template using different include resolution, copy those two small HTML snippets from the application and use the same Frappe asset URLs. Do not put them in global Website Settings Head HTML if that would reach excluded routes; never add them to Desk. No core edits. In a custom SSR site, ensure the HTML lang attribute reflects the selected page language.

Disable and remove the two includes to roll back the integration. A stored preference may remain until expiry. Remove marked scripts if decommissioning the integration and review existing vendor cookies separately. Do not clear unrelated session or security cookies.

## Acceptance on a real site (not executed by source-only tests)

- Install, migrate and build; verify the Settings singleton and permissions.
- Confirm enabled is false by default. Guest GET returns only enabled=false.
- Set the real language profiles in Settings, offer at least one optional category for test purposes and enable. Confirm guest and signed-in public page behavior.
- Check EN, TR, a newly added language (including regional and RTL examples), and fallback; no browser language override.
- Verify accept/reject, independent category selection, persistence across reload/language, preference reopening, revision reset, expiry, accessibility and mobile/desktop.
- Check excluded Desk, login, portal and other public pages without includes; no assets, banner or optional network activity.
- Confirm no external tracking or script activation with the default settings. Verify the v0.2 logging behavior remains intact. On an existing v0.2 test installation, migrate and verify the previous preferences/settings/log rows are retained and tracking options remain disabled. See [Tracking integration](TRACKING_INTEGRATION.md) for required browser and real GTM acceptance.
