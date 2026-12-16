(function () {
    "use strict";
    // This script runs only on pages which explicitly include consent_assets.html.
    if (window.__fccFoundationStarted) return;
    window.__fccFoundationStarted = true;

    const api = "/api/method/frappe_cookie_consent.api.get_public_config";
    const escapeHtml = (text) => String(text).replace(/[&<>"']/g, (char) =>
        ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[char]);
    const owns = (object, key) => Object.prototype.hasOwnProperty.call(object, key);

    function policyLinks(profile) {
        // The server validates URL schemes; re-check against the current origin here.
        const links = [];
        for (const [url, label] of [[profile.privacy_url, profile.privacy_label],
                                    [profile.cookie_url, profile.cookie_label]]) {
            if (!url) continue;
            if (/[\\\s\u0000-\u001f]/.test(url) || url.startsWith("//")) continue;
            if (!url.startsWith("/") && !url.startsWith("https://")) continue;
            links.push('<a href="' + escapeHtml(url) + '">' + escapeHtml(label) + "</a>");
        }
        return links.join(" · ");
    }

    function translation(profile, config) {
        const links = policyLinks(profile);
        const sections = [
            {title: escapeHtml(profile.necessary_title),
                description: escapeHtml(profile.necessary_description), linkedCategory: "necessary"}
        ];
        if (config.analytics_enabled) sections.push({title: escapeHtml(profile.analytics_title),
            description: escapeHtml(profile.analytics_description), linkedCategory: "analytics"});
        if (config.marketing_enabled) sections.push({title: escapeHtml(profile.marketing_title),
            description: escapeHtml(profile.marketing_description), linkedCategory: "marketing"});
        if (links) sections.push({title: escapeHtml(profile.privacy_label), description: links});
        return {
            consentModal: {
                title: escapeHtml(profile.consent_title),
                description: escapeHtml(profile.consent_description) + (links ? " " + links : ""),
                acceptAllBtn: escapeHtml(profile.accept_all),
                acceptNecessaryBtn: escapeHtml(profile.reject_all),
                showPreferencesBtn: escapeHtml(profile.manage_preferences)
            },
            preferencesModal: {
                title: escapeHtml(profile.preferences_title),
                acceptAllBtn: escapeHtml(profile.accept_all),
                acceptNecessaryBtn: escapeHtml(profile.reject_all),
                savePreferencesBtn: escapeHtml(profile.save_preferences),
                closeIconLabel: profile.close_preferences,
                sections
            }
        };
    }

    function selectLanguage(profiles, fallback) {
        let candidate = (document.documentElement.lang || "").toLowerCase();
        while (candidate) {
            if (owns(profiles, candidate)) return candidate;
            const split = candidate.lastIndexOf("-");
            candidate = split < 0 ? "" : candidate.slice(0, split);
        }
        return fallback;
    }

    async function start() {
        if (!window.CookieConsent || typeof window.CookieConsent.run !== "function") return;
        const response = await fetch(api, {method: "GET", credentials: "same-origin",
            cache: "no-store", headers: {"Accept": "application/json"}});
        if (!response.ok) return;
        const {message: config} = await response.json();
        if (!config) return;
        const logger = window.FrappeCookieConsentLogger
            ? window.FrappeCookieConsentLogger.setup(config) : {record() {}};
        if (config.enabled !== true || !config.translations) return;
        if (!owns(config.translations, config.default_language)) return;
        if (!config.analytics_enabled && !config.marketing_enabled) return;

        const language = selectLanguage(config.translations, config.default_language);
        const translations = Object.create(null);
        const rtl = [];
        for (const [code, profile] of Object.entries(config.translations)) {
            translations[code] = translation(profile, config);
            if (profile.rtl === true) rtl.push(code);
        }
        const categories = {necessary: {enabled: true, readOnly: true}};
        if (config.analytics_enabled === true) categories.analytics = {enabled: false};
        if (config.marketing_enabled === true) categories.marketing = {enabled: false};

        await window.CookieConsent.run({
            mode: "opt-in",
            revision: config.revision,
            disablePageInteraction: false,
            hideFromBots: true,
            // Foundation is a preferences UI only; script and tracking integration is deferred.
            manageScriptTags: false,
            autoClearCookies: false,
            cookie: {name: "fcc_consent", domain: "", path: "/", sameSite: "Lax",
                secure: window.location.protocol === "https:", expiresAfterDays: config.expiry_days,
                useLocalStorage: false},
            guiOptions: {
                consentModal: {layout: "cloud inline", position: "bottom center", equalWeightButtons: true},
                preferencesModal: {layout: "box", equalWeightButtons: true}
            },
            categories,
            onConsent: ({cookie}) => logger.record(cookie, language),
            onChange: ({cookie}) => logger.record(cookie, language),
            language: {default: language, translations, rtl}
        });
        for (const button of document.querySelectorAll("[data-fcc-preferences]")) {
            button.textContent = config.translations[language].manage_preferences;
            button.addEventListener("click", () => window.CookieConsent.showPreferences());
            button.hidden = false;
        }
    }

    // A configuration/network failure must not break website navigation.
    const initialize = () => start().catch(() => console.warn("Frappe Cookie Consent initialization failed."));
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialize, {once: true});
    } else {
        initialize();
    }
})();
