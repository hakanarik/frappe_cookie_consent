(function () {
    "use strict";

    const PREFIX = "fcc_pending_event:";
    const RECEIPT = "fcc_last_receipt";
    const TTL = 7 * 24 * 60 * 60 * 1000;
    const MAX_PENDING = 64;
    const endpoint = "/api/method/frappe_cookie_consent.api.save_consent";
    const warn = () => console.warn("Frappe Cookie Consent could not persist a consent event.");

    function sanitize(event) {
        if (!event || typeof event !== "object" ||
            typeof event.consent_id !== "string" ||
            !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(event.consent_id) ||
            !Number.isInteger(event.revision) || event.revision < 1 || event.revision > 2147483647 ||
            typeof event.client_timestamp !== "string" ||
            !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(event.client_timestamp) ||
            typeof event.language !== "string" ||
            !/^[a-z]{2,8}(?:-[a-z0-9]{1,8})*$/.test(event.language) ||
            event.language.length > 100 ||
            !event.categories || event.categories.necessary !== true ||
            typeof event.categories.analytics !== "boolean" ||
            typeof event.categories.marketing !== "boolean") return null;
        return {
            consent_id: event.consent_id, revision: event.revision,
            categories: {necessary: true, analytics: event.categories.analytics, marketing: event.categories.marketing},
            language: event.language, client_timestamp: event.client_timestamp
        };
    }

    function key(event) {
        return PREFIX + [event.consent_id, event.client_timestamp, event.revision,
            Number(event.categories.analytics), Number(event.categories.marketing)].join(":");
    }

    function keys(storage) {
        try {
            const result = [];
            for (let i = 0; i < storage.length; i++) {
                const name = storage.key(i);
                if (name && name.startsWith(PREFIX)) result.push(name);
            }
            return result;
        } catch (_) { return []; }
    }

    function remove(storage, name) {
        try { storage.removeItem(name); } catch (_) {}
    }

    function setup(config) {
        let local, session;
        try { local = window.localStorage; } catch (_) {}
        try { session = window.sessionStorage; } catch (_) {}
        const memory = new Map();
        let lastReceipt = "";
        try { lastReceipt = session.getItem(RECEIPT) || ""; } catch (_) {}
        let enabled = config.enabled === true && config.logging_enabled === true;
        let flushing = false;
        let rerun = false;

        function clear() {
            for (const name of keys(local)) remove(local, name);
            remove(session, RECEIPT);
            memory.clear();
            lastReceipt = "";
        }

        if (!enabled) {
            clear();
            return {record() {}};
        }

        function pending() {
            for (const name of keys(local)) {
                try {
                    const item = JSON.parse(local.getItem(name));
                    const event = sanitize(item.event);
                    if (!event || key(event) !== name || !Number.isFinite(item.queued) ||
                        item.queued > Date.now() || Date.now() - item.queued > TTL) {
                        remove(local, name);
                        warn();
                    } else if (!memory.has(name)) {
                        memory.set(name, {event, queued: item.queued});
                    }
                } catch (_) { remove(local, name); warn(); }
            }
            return [...memory.entries()].sort((a, b) => a[1].queued - b[1].queued);
        }

        async function flush() {
            if (!enabled) return;
            if (flushing) { rerun = true; return; }
            flushing = true;
            try {
                for (const [name, item] of pending()) {
                    if (!enabled) break;
                    if (Date.now() - item.queued > TTL) {
                        memory.delete(name);
                        remove(local, name);
                        warn();
                        continue;
                    }
                    try {
                        const response = await fetch(endpoint, {
                            method: "POST", credentials: "omit", referrerPolicy: "no-referrer",
                            keepalive: true, cache: "no-store",
                            headers: {"Content-Type": "application/json", "Accept": "application/json"},
                            body: JSON.stringify(item.event)
                        });
                        if (!response.ok) {
                            // Validation failures are terminal for this event (e.g. stale revision).
                            if ([400, 417, 422].includes(response.status)) {
                                memory.delete(name);
                                remove(local, name);
                                warn();
                                continue;
                            }
                            warn();
                            break;
                        }
                        const {message} = await response.json();
                        if (message && message.reason === "logging_disabled") {
                            enabled = false;
                            clear();
                            break;
                        }
                        if (!message || message.saved !== true || typeof message.event_id !== "string") {
                            warn();
                            break;
                        }
                        // Only a successful server acknowledgement is a receipt.
                        lastReceipt = name;
                        try { session.setItem(RECEIPT, name); } catch (_) {}
                        memory.delete(name);
                        remove(local, name);
                    } catch (_) {
                        warn();
                        break;
                    }
                }
            } finally {
                flushing = false;
                if (rerun) {
                    rerun = false;
                    void flush();
                }
            }
        }

        function record(cookie, fallbackLanguage) {
            if (!enabled || !cookie || !Array.isArray(cookie.categories)) return;
            const event = sanitize({
                consent_id: cookie.consentId,
                revision: cookie.revision,
                categories: {
                    necessary: cookie.categories.includes("necessary"),
                    analytics: cookie.categories.includes("analytics"),
                    marketing: cookie.categories.includes("marketing")
                },
                language: (cookie.languageCode || fallbackLanguage || "").toLowerCase(),
                client_timestamp: cookie.lastConsentTimestamp || cookie.consentTimestamp
            });
            if (!event) { warn(); return; }
            const name = key(event);
            if (name === lastReceipt) return;
            const queued = pending();
            if (memory.has(name)) { void flush(); return; }
            if (queued.length >= MAX_PENDING) { warn(); void flush(); return; }
            const item = {event, queued: Date.now()};
            memory.set(name, item);
            try { local.setItem(name, JSON.stringify(item)); } catch (_) {}
            void flush();
        }

        // Recover outstanding events on page load and network recovery.
        window.addEventListener("online", () => void flush());
        void flush();
        return {record};
    }

    window.FrappeCookieConsentLogger = {setup};
})();
