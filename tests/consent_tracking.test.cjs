"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const test = require("node:test");
const source = fs.readFileSync(path.join(__dirname,"../frappe_cookie_consent/public/js/consent_tracking.js"),"utf8");
const cfg = {enabled:true,gtm_enabled:true,gtm_container_id:"GTM-ABC123",
    analytics_enabled:true,marketing_enabled:true,revision:7};
const choice = (...cats) => ({revision:7,categories:["necessary",...cats]});
const clone = obj => JSON.parse(JSON.stringify(obj));
function setup(config=cfg, extras={}, existing=false, loadResult=true) {
    const requests=[], messages=[];
    const window={CookieConsent:{loadScript: async url => {requests.push({url, queue:window.dataLayer.map(x =>
        Object.prototype.toString.call(x)==="[object Arguments]"?clone(Array.from(x)):clone(x))});return loadResult;}},...extras};
    vm.runInNewContext(source,{window,document:{querySelector:()=>existing?{}:null},console:{warn:(...x)=>messages.push(x)}});
    const bridge=window.FrappeCookieConsentTracking.setup(config);
    const queue=()=>Array.from(window.dataLayer||[],x=>Object.prototype.toString.call(x)==="[object Arguments]"?clone(Array.from(x)):clone(x));
    return {window,bridge,requests,queue,messages};
}
test("disabled, invalid and conflicting configurations never load GTM",()=>{
    for(const s of [
        setup({...cfg,enabled:false}),setup({...cfg,gtm_enabled:false}),setup({...cfg,gtm_container_id:"G-123"}),
        setup(cfg,{gtag:()=>{}}),setup(cfg,{google_tag_manager:{}}),setup(cfg,{},true),
        setup(cfg,{dataLayer:[{event:"pre-consent"}]}),setup(cfg,{dataLayer:{}})
    ]) {
        s.bridge.apply(choice("analytics"));assert.equal(s.requests.length,0);
    }
});
test("default denied, no requests for no choice, rejection, invalid or stale cookie",()=>{
    const s=setup();
    assert.equal(s.queue().length,1);
    assert.deepEqual(s.queue()[0],["consent","default",{analytics_storage:"denied",ad_storage:"denied",
        ad_user_data:"denied",ad_personalization:"denied",wait_for_update:500}]);
    s.bridge.apply(null);s.bridge.apply(choice());
    s.bridge.apply({...choice("analytics"),revision:6});s.bridge.apply({revision:7,categories:["analytics"]});
    assert.equal(s.requests.length,0);assert.equal(s.queue().length,1);
});
test("analytics only: default then update then startup and custom event before one script load",()=>{
    const s=setup();s.bridge.apply(choice("analytics"));s.bridge.apply(choice("analytics"));
    assert.equal(s.requests.length,1);
    assert.equal(s.requests[0].url,"https://www.googletagmanager.com/gtm.js?id=GTM-ABC123");
    const q=s.requests[0].queue;
    assert.deepEqual(q[1],["consent","update",{analytics_storage:"granted",ad_storage:"denied",
        ad_user_data:"denied",ad_personalization:"denied"}]);
    assert.equal(q[2].event,"gtm.js");
    assert.deepEqual(q[3],{event:"consent_update",fcc_analytics_consent:true,fcc_marketing_consent:false});
    assert.equal(s.queue().length,4);
});
test("marketing only maps all ad keys without analytics grant",()=>{
    const s=setup();s.bridge.apply(choice("marketing"));
    assert.deepEqual(s.queue()[1],["consent","update",{analytics_storage:"denied",ad_storage:"granted",
        ad_user_data:"granted",ad_personalization:"granted"}]);
});
test("offered categories are the only categories considered",()=>{
    const s=setup({...cfg,marketing_enabled:false});s.bridge.apply(choice("marketing"));assert.equal(s.requests.length,0);
    s.bridge.apply(choice("analytics","marketing"));assert.equal(s.requests.length,1);
    assert.equal(s.queue()[1][2].ad_storage,"denied");
});
test("additional grant updates once, without new script load",()=>{
    const s=setup();s.bridge.apply(choice("analytics"));s.bridge.apply(choice("analytics","marketing"));
    s.bridge.apply(choice("analytics","marketing"));assert.equal(s.requests.length,1);
    assert.equal(s.queue().filter(x=>x.event==="consent_update").length,2);
});
test("withdrawal updates denied, suppresses custom trigger; fresh denied page does not load",()=>{
    const s=setup();s.bridge.apply(choice("analytics","marketing"));
    s.bridge.apply(choice("analytics"));s.bridge.apply(choice());
    assert.equal(s.requests.length,1);
    const q=s.queue();assert.equal(q.filter(x=>x.event==="consent_update").length,1);
    assert.equal(q.at(-2)[2].ad_storage,"denied");assert.equal(q.at(-2)[2].analytics_storage,"granted");
    assert.equal(q.at(-1)[2].analytics_storage,"denied");
    const fresh=setup();fresh.bridge.apply(choice());assert.equal(fresh.requests.length,0);
});
test("load failure is not polled or retried within the same document",async()=>{
    const s=setup(cfg,{},false,false);s.bridge.apply(choice("analytics"));await new Promise(r=>setImmediate(r));
    s.bridge.apply(choice("analytics"));s.bridge.apply(choice("analytics","marketing"));
    assert.equal(s.requests.length,1);assert.ok(s.messages.length);
});
