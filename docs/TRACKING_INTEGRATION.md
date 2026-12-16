# Consent-controlled tracking (v0.3)

This application uses upstream Orestbida CookieConsent v3 and Google's Basic Consent Mode. Optional GTM and marked scripts are disabled by default. Only include the integration on intended public pages; never include it on Desk, login, portal or other excluded routes unless deliberately authorized for that site.

## GTM configuration

1. Remove existing GTM snippets, Google tags, GTM noscript iframes, external measurement preconnects and independently executed tracking scripts (including Website Settings Head HTML if used). Do not queue measurement events or create another gtag before the app. The runtime refuses to start its GTM loader if it detects another Google loader, an existing gtag, or a nonempty/invalid dataLayer. It cannot undo existing tags. Use an independent, dedicated container during testing.
2. In Frappe Cookie Consent Settings, offer the actual analytics/marketing purposes, keep their disclosures and policy links accurate, and increment Consent Revision when purposes, providers or disclosures change. Enable the banner, Enable Google Tag Manager (Basic Consent Mode), and enter your public GTM container ID (GTM-...). No Google credential is needed.
3. In GTM enable consent overview and configure **additional consent checks for every optional tag**, including Google tags where denied-state cookieless measurement must not occur under a partial grant. Analytics tags require analytics_storage; advertising tags require ad_storage, ad_user_data and ad_personalization as appropriate. Other vendors need their own category-appropriate checks. Remove tags that fire independent of consent, including consent-initialization tracking tags. Do not treat built-in checks alone as a guarantee of zero network traffic.
4. Use the consent_update custom event, with fcc_analytics_consent/fcc_marketing_consent boolean data-layer variables and relevant consent checks, for tags that need to respond to first/later grants. Configure triggers and tag firing options to avoid duplicate page views/conversions; for example an initial analytics page view must not fire on every marketing change. This app does not publish or alter your container. If designing an in-container CMP template, use Google's Tag Manager-specific consent APIs; do not add a competing consent template to this integration.
5. Verify the real published test container with Tag Assistant and browser Network/Storage before connecting any production container. All current source tests mock the upstream loader; they do not verify behavior of a real external Google container.

| Category | Consent Mode v2 signal |
|---|---|
| Analytics | analytics_storage |
| Marketing | ad_storage, ad_user_data, ad_personalization |

Defaults are denied before the upstream consent UI starts. A valid existing consent is applied on page load, or the first explicit choice when the visitor responds. Only a granted offered optional category permits loading the GTM script. All-denied, invalid configuration, initial unknown choice, and rejected-all page load produce no GTM load by this app. Partial grants map independently. The update is queued before the first GTM startup/custom event and script load. Later newly granted categories update signals without loading another container. No UUID, preference receipt, customer account, or consent-log payload is copied into dataLayer.

There is no periodic polling, no preconnect and no noscript iframe. A failed GTM load is not retried within that document; a subsequent page can load again if consent still permits it. The public config is fetched once per included page. Logging remains separate and optional.

## Native category scripts

Enable **Manage Category-marked Scripts** and use native Orestbida script attributes in your own templates, for example:

```html
<script type="text/plain" data-category="analytics" src="/assets/my_app/js/measurement.js"></script>
<script type="text/plain" data-category="marketing" src="/assets/my_app/js/marketing.js"></script>
```

Do not use marked scripts as a second GTM loader. Do not execute optional code via an unmarked script, image, iframe, CSS, preload, fetch or external embeds. The app does not intercept arbitrary requests. Category-marked scripts are activated by upstream CookieConsent only when the category is accepted; opt-in is required. Code loaded from trusted templates remains the site owner's responsibility.

## Scoped cookie cleanup and withdrawal

The optional **Category Cookie Cleanup Rules (JSON)** setting contains arrays of explicit names or literal prefixes. Example (illustrative; configure only cookies actually used by your site):

```json
{
  "analytics": [
    {"name": "_gid"},
    {"name": "_ga"},
    {"prefix": "_ga_", "path": "/", "domain": ".example.org"}
  ],
  "marketing": [
    {"name": "_gcl_au", "path": "/"}
  ]
}
```

Replace the example domain or omit it for locally scoped cookies. Native upstream handles erasure. No defaults delete any cookies. Only the offered category's configured rules are applied; arbitrary regex, broad prefixes, known Frappe/session/consent cookie names and cross-category overlapping names are rejected. The browser ignores non-matching domains. The site operator must not target additional essential/custom session cookies. Cookies with HttpOnly, a different origin, inaccessible path or different domain cannot necessarily be removed by page JavaScript. Provider storage besides cookies is not cleared by this feature; review it separately.

When GTM or marked script management is enabled, native Orestbida autoClear reloadPage reloads the current document on an actual optional-category withdrawal, even if its cleanup list is empty. The choice is stored by Orestbida first, the consent logger receives the new choice, and the GTM bridge queues reduced consent before reload. A withdrawal does not emit the custom trigger on the old page. On reload, a fully rejected choice does not load GTM; partial grants only permit the remaining category. This does not reverse already executed code, requests in flight, or vendor processing. Another open tab must refresh to apply a withdrawal; cross-tab tracking termination is not covered. An already loaded tag may process a denied update before the reload; zero traffic after withdrawal cannot be guaranteed for arbitrary GTM tags. Other category grants made during the same change may activate native marked scripts before the reload.

If a category is decommissioned or tracking disabled administratively, remove its external code and separately review stale cookies; native cleanup rules apply to offered categories. Do not delete necessary or unrelated storage. Choose actual disclosures and a retention policy before production adoption; this feature is not legal certification.

## Runtime acceptance

- Fresh install and v0.2→v0.3 native migration: prior settings and logs preserved, new fields off/empty, disabled public response only enabled=false.
- No optional scripts/Google network before a choice, after rejection or on excluded routes, including stored rejection reload.
- Accept analytics alone, marketing alone, both and stored grants; inspect all four signals, exactly one GTM loader and corresponding custom events. No reactivation on unchanged choice or idle polling.
- Verify with a real test GTM container and Tag Assistant: every Google and third-party tag's actual requests are blocked by relevant denial, including partial grants. Check duplicate page views, conversion triggers and real cookie behavior; no production IDs or traffic in test.
- Revoke each category and both, verify scoped erasure and native reload, preserved essential cookies, remaining allowed categories only on the new page, and saved consent-log withdrawal.
- Validate invalid ID, conflicting unmanaged Google snippet, cross-domain cleanup rule, old revision, and network error fail closed. Confirm existing languages, RTL, logging and deduplication remain compatible.
- Test native template marker activation, disabled marker management, and reload on withdrawal with no vendor scripts.
- Remove disposable installation or restore verification baseline.

## References

- Google Basic Consent Mode: https://developers.google.com/tag-platform/security/guides/consent?consentmode=basic
- Google consent mode overview: https://developers.google.com/tag-platform/security/concepts/consent-mode
- Google Tag Manager consent APIs: https://developers.google.com/tag-platform/tag-manager/templates/consent-apis
- Orestbida native script management: https://cookieconsent.orestbida.com/advanced/manage-scripts.html
- Orestbida configuration/autoClear: https://cookieconsent.orestbida.com/reference/configuration-reference.html
