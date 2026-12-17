# Installation, Upgrade & Uninstall (v1.0.0)

**Requirements:** Frappe Framework v16 (`>=16.0.0,<17.0.0`), Python `>=3.14`. ERPNext is not required. No external CDN or npm runtime dependency is needed for the consent UI and logging.

## Fresh Installation

Standard Frappe Bench commands (or the equivalent operations in your supported deployment workflow):

```sh
bench get-app https://github.com/hakanarik/frappe_cookie_consent --branch main
bench --site YOUR_SITE install-app frappe_cookie_consent
bench --site YOUR_SITE migrate
bench build --app frappe_cookie_consent
bench --site YOUR_SITE clear-cache
```

After installation:
1. Sign in as a **System Manager**.
2. Open **Cookie Consent** from the Frappe Apps screen (`/apps`) or navigate to `/desk/frappe-cookie-consent`.
3. Confirm **Frappe Cookie Consent Settings** opens and starts **disabled** (`enabled = 0`, logging off, tracking off, automatic pruning off).
4. Confirm guest `GET /api/method/frappe_cookie_consent.api.get_public_config` returns strictly `{"enabled": false}`.

## Upgrading from v0.2 / v0.3 / v0.4 to v1.0.0

Back up your site database first, then pull the new release and migrate:

```sh
bench --site YOUR_SITE backup
cd apps/frappe_cookie_consent && git fetch --tags && git checkout v1.0.0
cd ../..
bench --site YOUR_SITE migrate
bench build --app frappe_cookie_consent
bench --site YOUR_SITE clear-cache
```

Upgrading preserves existing **Frappe Cookie Consent Settings** (including custom language profiles) and **Frappe Cookie Consent Log** rows. Newly introduced tracking, cleanup, and automatic retention options remain disabled/empty until explicitly configured.

## Public Template Integration

Insert the following **only** in the shared `<head>` of the intended public website templates, before optional scripts. Remove independently loaded Google tags, GTM snippets, measurement preconnects, and GTM noscript iframes first:

```jinja
{% include "templates/frappe_cookie_consent/consent_assets.html" ignore missing %}
```

In the footer of those same public pages:

```jinja
{% include "templates/frappe_cookie_consent/consent_preferences.html" ignore missing %}
```

Using Jinja `ignore missing` keeps public pages functional if the app is later uninstalled. Do **not** put these includes in global Website Settings Head HTML if that would reach excluded routes; never add them to Desk, login, or customer portals. No Frappe core edits are needed. Ensure `<html lang="...">` reflects the active page language.

## Rollback & Uninstall

1. Disable **Enabled** in **Frappe Cookie Consent Settings** (or remove the two template includes) to stop rendering the banner and optional loaders immediately.
2. Export any required consent logs and policy snapshots via **Frappe Cookie Consent Settings → Governance → Export Consent Records (JSON)** before uninstalling.
3. Uninstall using standard Bench commands on the target site:

```sh
bench --site YOUR_SITE uninstall-app frappe_cookie_consent
bench --site YOUR_SITE clear-cache
```

Existing visitor `fcc_consent` cookies expire naturally. Remove any category-marked scripts if decommissioning the integration and review existing vendor cookies separately.

## Verification & Pre-Production Checklist

Before enabling on a production site, verify on a staging/test site:
- Fresh install or upgrade, `bench migrate`, `bench build`, Desk Workspace visibility (System Manager only), and Guest denial on Settings, Log, Policy Snapshot, and admin endpoints.
- Disabled state returns only `{"enabled": false}`; excluded routes (Desk, login, portal) load zero consent assets or requests.
- Real language profiles (including regional/RTL fallbacks), policy links, equal accept/reject controls, persistence across reload/locale navigation, preference reopening, and revision reset.
- Policy Snapshot capture on enabled save, retention dry-run/pruning, and JSON export / `consent_id` erasure.
- With a dedicated test GTM container and Tag Assistant: verify Additional Consent Checks on every optional tag (including partial grants where only one optional category is accepted), single GTM loader, scoped cookie cleanup, and preservation of essential session cookies. See [Tracking integration](TRACKING_INTEGRATION.md) and [Governance & retention](GOVERNANCE_AND_RETENTION.md).
