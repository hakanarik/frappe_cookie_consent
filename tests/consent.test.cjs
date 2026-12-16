"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const test = require("node:test");
const source = fs.readFileSync(path.join(__dirname, "../frappe_cookie_consent/public/js/consent.js"), "utf8");
const metadata = JSON.parse(fs.readFileSync(path.join(__dirname,
    "../frappe_cookie_consent/frappe_cookie_consent/doctype/frappe_cookie_consent_settings/frappe_cookie_consent_settings.json"), "utf8"));
const translations = JSON.parse(metadata.fields.find((field) => field.fieldname === "translations").default);
function config() {
    return {enabled: true, revision: 3, expiry_days: 182, default_language: "en",
        analytics_enabled: true, marketing_enabled: true, translations: structuredClone(translations)};
}

async function simulate(settings, lang="en", {fail=false, noLibrary=false, protocol="https:"}={}) {
    let calls = [], fetches = 0, opened = 0;
    const button = {hidden: true, textContent: "", addEventListener(event, handler) { this[event] = handler; }};
    const window = {location: {protocol}};
    if (!noLibrary) window.CookieConsent = {run: async (value) => calls.push(value), showPreferences: () => opened++};
    const context = vm.createContext({
        window, document: {documentElement: {lang}, readyState: "complete", querySelectorAll: () => [button]},
        fetch: async (url, options) => {
            fetches++;
            assert.equal(url, "/api/method/frappe_cookie_consent.api.get_public_config");
            assert.equal(options.method, "GET");
            assert.equal(options.credentials, "same-origin");
            if (fail) throw Error("network failure");
            return {ok: true, json: async () => ({message: settings})};
        },
        console: {warn() {}}
    });
    vm.runInContext(source, context);
    await new Promise((resolve) => setImmediate(resolve));
    return {calls, button, context, opened: () => opened, fetches: () => fetches};
}

test("disabled and failed config keep the UI inactive", async () => {
    for (const [settings, options] of [[{enabled: false}, {}], [config(), {fail:true}], [config(), {noLibrary:true}]]) {
        const result = await simulate(settings, "en", options);
        assert.equal(result.calls.length, 0);
        assert.equal(result.button.hidden, true);
    }
});

test("opt-in with permission-independent optional categories and self-hosted cookie options", async () => {
    const result = await simulate(config());
    const c = result.calls[0];
    assert.equal(c.mode, "opt-in");
    assert.equal(c.manageScriptTags, false);
    assert.equal(c.autoClearCookies, false);
    assert.equal(c.categories.necessary.readOnly, true);
    assert.equal(c.categories.analytics.enabled, false);
    assert.equal(c.categories.marketing.enabled, false);
    assert.equal(c.cookie.domain, "");
    assert.equal(c.cookie.sameSite, "Lax");
    assert.equal(c.cookie.secure, true);
    assert.equal(c.cookie.useLocalStorage, false);
    assert.equal(c.cookie.expiresAfterDays, 182);
    assert.equal(c.revision, 3);
    assert.equal(c.guiOptions.consentModal.equalWeightButtons, true);
    assert.equal(c.disablePageInteraction, false);
    assert.equal(result.button.hidden, false);
    result.button.click();
    assert.equal(result.opened(), 1);
});

test("optional category can be omitted", async () => {
    const input = config();
    input.marketing_enabled = false;
    const result = await simulate(input);
    const c = result.calls[0];
    assert.equal(c.categories.marketing, undefined);
    assert.equal(c.language.translations.en.preferencesModal.sections.some(s => s.linkedCategory === "marketing"), false);
});

test("arbitrary language profile, regional lookup, explicit fallback, RTL", async () => {
    const input = config();
    input.translations.de = {...input.translations.en, manage_preferences: "Einstellungen"};
    input.translations["ar-eg"] = {...input.translations.en, rtl: true, manage_preferences: "التفضيلات"};
    for (const [lang, expected] of [["TR", "tr"], ["de-AT", "de"], ["ar-EG", "ar-eg"], ["sw", "en"]]) {
        const r = await simulate(input, lang);
        assert.equal(r.calls[0].language.default, expected);
        assert.equal(r.button.textContent, input.translations[expected].manage_preferences);
        assert.ok(r.calls[0].language.rtl.includes("ar-eg"));
    }
});

test("plain text and policy link attributes are escaped; unsafe link excluded", async () => {
    const input = config();
    input.translations.en.consent_title = "<img src=x onerror=alert(1)>";
    input.translations.en.cookie_url = "/cookie?x=1&y=2";
    input.translations.en.privacy_url = "javascript:alert(1)";
    const r = await simulate(input);
    const translation = r.calls[0].language.translations.en;
    assert.equal(translation.consentModal.title, "&lt;img src=x onerror=alert(1)&gt;");
    assert.ok(translation.consentModal.description.includes("/cookie?x=1&amp;y=2"));
    assert.ok(!translation.consentModal.description.includes("javascript:"));
});

test("double inclusion starts only one request; local HTTP can store preferences", async () => {
    const r = await simulate(config(), "en", {protocol:"http:"});
    vm.runInContext(source, r.context);
    await new Promise((resolve) => setImmediate(resolve));
    assert.equal(r.fetches(), 1);
    assert.equal(r.calls[0].cookie.secure, false);
});
