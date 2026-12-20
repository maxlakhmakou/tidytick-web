const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
test("one FAQ event per toggle and one store event per click", () => {
  class Element {}
  class HTMLElement extends Element {
    constructor(tagName, dataset) { super(); Object.assign(this,{tagName,dataset}); }
    closest(selector) { return selector === "[data-analytics-event]" ? this : null; }
    addEventListener(type, cb) { this[type] = cb; }
  }
  class HTMLAnchorElement extends HTMLElement {}
  const faq = new HTMLElement("DETAILS", {analyticsEvent:"web_faq_toggled",analyticsLabel:"pricing"});
  const link = new HTMLAnchorElement("A",{analyticsEvent:"web_app_store_cta_clicked",analyticsLabel:"ios",analyticsLocation:"hero"});
  const document = { body: { dataset: { pageName: "home" } }, addEventListener(type, cb) { this[type] = cb; },
    querySelectorAll: selector => selector.startsWith("details") ? [faq] : [], querySelector:()=>null, getElementById:()=>null };
  const window = { dataLayer:[], location:{ pathname:"/pl/", search:"" }, addEventListener(){} };
  vm.runInNewContext(fs.readFileSync(require.resolve("../site.js"),"utf8"), {document,window,HTMLElement,Element,HTMLAnchorElement});
  const summary = new Element();
  summary.closest = selector => faq.closest(selector);
  for (const open of [true,false]) {
    document.click({target:summary});
    faq.open = open;
    faq.toggle();
  }
  document.click({target:link});
  assert.deepEqual(window.dataLayer.map(e=>e.event),["web_page_view","web_faq_toggled","web_faq_toggled","web_app_store_cta_clicked"]);
  assert.deepEqual(window.dataLayer.slice(1,3).map(e=>e.is_open),[true,false]);
  assert.equal(window.dataLayer.at(-1).location,"hero");
  assert.equal(window.dataLayer.at(-1).page_path,"/pl/");
});
test("report counts localized route responses separately from browser views and omits referrer detail",async()=>{
  const {source,summarize} = await import("../scripts/traffic.mjs");
  assert.equal(source("evilchatgpt.com"),"other");
  assert.equal(source("gemini.google.com"),"gemini");
  assert.equal(source("www.perplexity.ai"),"perplexity");
  assert.equal(source(""),"direct_or_unknown");
  const view = (requestPath,refererHost,visits) => ({count:1,sum:{visits},dimensions:{requestPath,refererHost}});
  const hit = (clientRequestPath,edgeResponseStatus) => ({count:3,dimensions:{clientRequestPath,edgeResponseStatus}});
  const s = summarize({views:[view("/","chatgpt.com",1),view("/de/r/app-store/ios/","tidytick.app",0)],
    links:[hit("/r/app-store/ios/",200),hit("/pt-br/r/app-store/mac/",302),hit("/r/app-store/mac/",404),hit("/r/app-store/ios/extra",200)]});
  assert.equal(s.visits,1);
  assert.equal(s.pageLoads,2);
  assert.deepEqual(s.loadsByReferrer,{chatgpt:1,internal:1});
  assert.deepEqual(s.storeRequests200,{ios:3,mac:0});
  assert.deepEqual(s.storeRedirects302,{ios:0,mac:3});
  assert.deepEqual(s.otherStoreResponses,{ios:0,mac:3});
  assert.equal(s.storeNoticeLoads.ios,1);
  assert.throws(()=>summarize({views:Array(1000),links:[]}),/Row limit/);
});

test("guide traffic is grouped by route and source, without private paths", async () => {
  const {summarize} = await import("../scripts/traffic.mjs");
  const views = [
    ["/pt-br/guides/weekend-packing-list/", "chatgpt.com"],
    ["/guides/reusable-checklist-iphone/", "google.pl"],
    ["/x/guides/weekend-packing-list/", "private.example"],
  ].map(([requestPath,refererHost])=>({count:2, sum:{visits:1}, dimensions:{requestPath,refererHost}}));
  const result=summarize({views, links:[]});
  assert.deepEqual(result.guideLoads,{packing:2,reuse:2});
  assert.deepEqual(result.guideLoadsByReferrer,{packing:{chatgpt:2},reuse:{search:2}});
  assert(!JSON.stringify(result).includes("private.example"));
});
