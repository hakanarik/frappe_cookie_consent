"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");
const path = require("node:path");
const source = fs.readFileSync(path.join(__dirname, "../frappe_cookie_consent/public/js/consent_logger.js"), "utf8");
const tick = () => new Promise(resolve => setImmediate(resolve));
function storage() {
    const data = new Map();
    return {get length() {return data.size;}, key: i => [...data.keys()][i], getItem: k => data.get(k) ?? null,
        setItem: (k,v) => data.set(k,v), removeItem: k => data.delete(k)};
}
function setup(local = storage(), session = storage(), config = {enabled:true, logging_enabled:true}) {
    const requests = [], listeners = {};
    let status = 200;
    const window = {localStorage:local, sessionStorage:session, addEventListener:(k,v) => listeners[k]=v};
    vm.runInNewContext(source, {window, console:{warn(){}}, fetch: async (url,options) => {
        requests.push({url, ...options});
        return {ok:status===200, status, json:async()=>({message:{saved:true,event_id:"key"}})};
    }});
    return {logger:window.FrappeCookieConsentLogger.setup(config), local, session, requests, listeners,
        status:s=>status=s};
}
const cookie = {consentId:"70c75b8b-6a3e-4a65-9e66-dcdfbb71e32a", revision:1,
    categories:["necessary"], languageCode:"en", lastConsentTimestamp:"2026-12-17T00:00:00.123Z"};
test("anonymous payload, idempotent callback and locale, new choice", async()=>{
    const s = setup();
    s.logger.record(cookie); s.logger.record(cookie); await tick();
    s.logger.record({...cookie,languageCode:"tr"}); await tick();
    assert.equal(s.requests.length,1);
    const r=s.requests[0];
    assert.equal(r.credentials,"omit"); assert.equal(r.method,"POST"); assert.equal(r.referrerPolicy,"no-referrer");
    assert.deepEqual(JSON.parse(r.body),{consent_id:cookie.consentId,revision:1,
        categories:{necessary:true,analytics:false,marketing:false}, language:"en",client_timestamp:cookie.lastConsentTimestamp});
    s.logger.record({...cookie,categories:["necessary","analytics"],lastConsentTimestamp:"2026-12-17T00:00:01.123Z"}); await tick();
    assert.equal(s.requests.length,2); assert.equal(s.local.length,0);
});
test("retry after offline/temporary failure and receipt on reload", async()=>{
    const s=setup(); s.status(503); s.logger.record(cookie); await tick();
    assert.equal(s.local.length,1);
    s.status(200); s.listeners.online(); await tick(); assert.equal(s.local.length,0);
    const reload=setup(s.local,s.session); reload.logger.record(cookie); await tick();
    assert.equal(reload.requests.length,0);
});
test("retry persisted queue across navigation",async()=>{
    const s=setup(); s.status(503); s.logger.record(cookie); await tick();
    const reload=setup(s.local,s.session); await tick(); assert.equal(reload.requests.length,1);
    assert.equal(s.local.length,0);
});
test("disabled clears pending and makes no request",async()=>{
    const s=setup();s.status(503);s.logger.record(cookie);await tick();
    const disabled=setup(s.local,s.session,{enabled:true,logging_enabled:false});
    disabled.logger.record(cookie);await tick();assert.equal(disabled.requests.length,0);assert.equal(s.local.length,0);
});
test("invalid browser data rejected and stale server response dropped",async()=>{
    const s=setup();s.logger.record({...cookie,consentId:"bad"});await tick();
    assert.equal(s.requests.length,0);s.status(417);s.logger.record(cookie);await tick();
    assert.equal(s.local.length,0);assert.equal(s.session.length,0);
});
