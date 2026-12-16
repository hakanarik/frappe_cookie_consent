(function () {
    "use strict";

    const denied = {analytics_storage: "denied", ad_storage: "denied",
        ad_user_data: "denied", ad_personalization: "denied"};
    const noop = {apply() {}};
    const GTM_ID = /^GTM-[A-Z0-9]{4,32}$/;
    const warn = () => console.warn("Frappe Cookie Consent: GTM integration not started or could not load.");

    function setup(config) {
        if (config.enabled !== true || config.gtm_enabled !== true ||
            typeof config.gtm_container_id !== "string" || !GTM_ID.test(config.gtm_container_id)) return noop;
        if (!window.CookieConsent || typeof window.CookieConsent.loadScript !== "function") return noop;

        // This integration must be the sole Google tag loader. Do not try to
        // repair or reload an independently installed container.
        if (window.google_tag_manager || typeof window.gtag === "function" ||
            (document.querySelector && document.querySelector(
                'script[src*="googletagmanager.com/"], iframe[src*="googletagmanager.com/"]'))) {
            warn();
            return noop;
        }
        if (window.dataLayer === undefined) window.dataLayer = [];
        if (!Array.isArray(window.dataLayer)) { warn(); return noop; }
        const dataLayer = window.dataLayer;
        // Existing measurement events could be replayed from before consent.
        if (dataLayer.length !== 0) { warn(); return noop; }
        function gtag() { dataLayer.push(arguments); }
        window.gtag = gtag;
        gtag("consent", "default", {...denied, wait_for_update: 500});

        let attempted = false;
        let analytics = false;
        let marketing = false;

        function apply(cookie) {
            if (!cookie || cookie.revision !== config.revision ||
                !Array.isArray(cookie.categories) || !cookie.categories.includes("necessary")) return;
            const nextAnalytics = config.analytics_enabled === true && cookie.categories.includes("analytics");
            const nextMarketing = config.marketing_enabled === true && cookie.categories.includes("marketing");
            if (analytics === nextAnalytics && marketing === nextMarketing) return;
            const withdrawal = (analytics && !nextAnalytics) || (marketing && !nextMarketing);
            analytics = nextAnalytics;
            marketing = nextMarketing;
            const values = {
                analytics_storage: analytics ? "granted" : "denied",
                ad_storage: marketing ? "granted" : "denied",
                ad_user_data: marketing ? "granted" : "denied",
                ad_personalization: marketing ? "granted" : "denied"
            };
            gtag("consent", "update", values);

            // Native Orestbida reloadPage runs after onChange on withdrawal.
            // Avoid emitting a custom trigger on a document about to reload.
            if (withdrawal) return;
            if (!analytics && !marketing) return;

            if (!attempted) {
                attempted = true;
                dataLayer.push({"gtm.start": Date.now(), event: "gtm.js"});
                dataLayer.push({event: "consent_update",
                    fcc_analytics_consent: analytics, fcc_marketing_consent: marketing});
                const url = "https://www.googletagmanager.com/gtm.js?id=" + config.gtm_container_id;
                // Native upstream loader, no preconnect, timer or noscript iframe.
                try {
                    Promise.resolve(window.CookieConsent.loadScript(url)).then(ok => {
                        if (!ok) warn();
                    }).catch(warn);
                } catch (_) { warn(); }
                return;
            }
            dataLayer.push({event: "consent_update",
                fcc_analytics_consent: analytics, fcc_marketing_consent: marketing});
        }
        return {apply};
    }

    window.FrappeCookieConsentTracking = {setup};
})();
