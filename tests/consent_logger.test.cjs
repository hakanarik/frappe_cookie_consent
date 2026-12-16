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
function setup(local = storage(), session = storage(), config = {enabled:true, logging_enabled:true, expiry_days:182}) {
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
const pendingCount = storage => Array.from({length:storage.length}, (_,i)=>storage.key(i)).filter(k=>k.startsWith("fcc_pending_event:")).length;
const receiptKey = "fcc_last_receipt";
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
    assert.equal(s.requests.length,2); assert.equal(pendingCount(s.local),0);
});
test("retry after offline/temporary failure and receipt on reload", async()=>{
    const s=setup(); s.status(503); s.logger.record(cookie); await tick();
    assert.equal(pendingCount(s.local),1);
    s.status(200); s.listeners.online(); await tick(); assert.equal(pendingCount(s.local),0);
    const reload=setup(s.local,s.session); reload.logger.record(cookie); await tick();
    assert.equal(reload.requests.length,0);
});
test("retry persisted queue across navigation",async()=>{
    const s=setup(); s.status(503); s.logger.record(cookie); await tick();
    const reload=setup(s.local,s.session); await tick(); assert.equal(reload.requests.length,1);
    assert.equal(pendingCount(s.local),0);
});
test("disabled clears pending and makes no request",async()=>{
    const s=setup();s.status(503);s.logger.record(cookie);await tick();
    const disabled=setup(s.local,s.session,{enabled:true,logging_enabled:false});
    disabled.logger.record(cookie);await tick();assert.equal(disabled.requests.length,0);assert.equal(pendingCount(s.local),0);
});
test("invalid browser data rejected and stale server response dropped",async()=>{
    const s=setup();s.logger.record({...cookie,consentId:"bad"});await tick();
    assert.equal(s.requests.length,0);s.status(417);s.logger.record(cookie);await tick();
    assert.equal(pendingCount(s.local),0);assert.equal(s.session.length,0);assert.equal(s.local.getItem(receiptKey),null);
});

test("acknowledged event is retained across new tabs and browser sessions",async()=>{
    const first=setup();
    first.logger.record(cookie);await tick();
    assert.equal(first.requests.length,1);
    assert.ok(first.local.getItem(receiptKey));
    assert.equal(first.session.getItem(receiptKey),null);
    const second=setup(first.local,storage());
    second.logger.record({...cookie,languageCode:"tr"});await tick();
    assert.equal(second.requests.length,0);
    const reopened=setup(first.local,storage());
    reopened.logger.record(cookie);reopened.listeners.online();await tick();
    assert.equal(reopened.requests.length,0);
});

test("existing tab sees another tab's acknowledgement before sending",async()=>{
    const first=setup(), second=setup(first.local,storage());
    first.logger.record(cookie);await tick();
    second.logger.record(cookie);await tick();
    assert.equal(second.requests.length,0);
});

test("new revision and new choice are not suppressed",async()=>{
    const first=setup();first.logger.record(cookie);await tick();
    const second=setup(first.local,storage());
    second.logger.record({...cookie,revision:2});await tick();
    assert.equal(second.requests.length,1);
    second.logger.record({...cookie,revision:2,categories:["necessary","marketing"],
        lastConsentTimestamp:"2026-12-17T00:00:02.123Z"});await tick();
    assert.equal(second.requests.length,2);
});

test("expired receipt is pruned; new acknowledgement respects preference expiry",async()=>{
    const first=setup(storage(),storage(),{enabled:true,logging_enabled:true,expiry_days:1});
    first.logger.record(cookie);await tick();
    const receipt=JSON.parse(first.local.getItem(receiptKey));
    assert.equal(receipt.expiresAt-receipt.chosenAt,86400000);
    first.local.setItem(receiptKey,JSON.stringify({...receipt,expiresAt:Date.now()-1}));
    const next=setup(first.local,storage());
    assert.equal(next.local.getItem(receiptKey),null);
    next.logger.record(cookie);await tick();
    assert.equal(next.requests.length,1);
});

test("disabled logging clears the persisted receipt as well as queue",async()=>{
    const first=setup();first.logger.record(cookie);await tick();
    assert.ok(first.local.getItem(receiptKey));
    const disabled=setup(first.local,storage(),{enabled:true,logging_enabled:false});
    disabled.logger.record(cookie);await tick();
    assert.equal(disabled.requests.length,0);assert.equal(first.local.getItem(receiptKey),null);
});

test("blocked persistent storage falls back to session receipt",async()=>{
    const unavailable={get length(){throw Error("blocked");},getItem(){throw Error("blocked");},
        setItem(){throw Error("blocked");},removeItem(){throw Error("blocked");}};
    const first=setup(unavailable);first.logger.record(cookie);await tick();
    assert.equal(first.requests.length,1);assert.ok(first.session.getItem(receiptKey));
    const reload=setup(unavailable,first.session);reload.logger.record(cookie);await tick();
    assert.equal(reload.requests.length,0);
});

test("retry queue drops event already acknowledged in another tab",async()=>{
    const first=setup();first.status(503);first.logger.record(cookie);await tick();
    assert.equal(pendingCount(first.local),1);
    const second=setup(first.local,storage());await tick();
    assert.equal(second.requests.length,1);
    first.status(200);first.listeners.online();await tick();
    assert.equal(first.requests.length,1);
    assert.equal(pendingCount(first.local),0);
});

test("late acknowledgement does not overwrite the newer choice receipt",async()=>{
    const now=Date.now();
    const old={...cookie,lastConsentTimestamp:new Date(now-2000).toISOString()};
    const current={...cookie,categories:["necessary","analytics"],
        lastConsentTimestamp:new Date(now-1000).toISOString()};
    const first=setup();first.logger.record(current);await tick();
    const currentReceipt=first.local.getItem(receiptKey);
    const other=setup(first.local,storage());other.logger.record(old);await tick();
    assert.equal(other.requests.length,1);
    assert.equal(first.local.getItem(receiptKey),currentReceipt);
    const reload=setup(first.local,storage());reload.logger.record(current);await tick();
    assert.equal(reload.requests.length,0);
});
