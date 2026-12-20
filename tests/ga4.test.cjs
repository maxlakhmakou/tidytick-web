const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const code = fs.readFileSync(require.resolve("../site.js"), "utf8");

function open({origin="https://tidytick.app",path="/ru/",search="",storage=new Map(),session=new Map()}={}) {
  function element(dataset={}) {
    return {dataset,hidden:true,addEventListener(key,fn){this[key]=fn},setAttribute(){},focus(){}};
  }
  const deny=element({choice:"deny"}), allow=element({choice:"allow"});
  const prompt=element({path:"/ru/"}), settings=element();
  prompt.querySelectorAll=()=>[deny,allow];
  const scripts=[], cookies=[];
  const document={
    referrer:"https://chatgpt.com/c/private?email=private", title:"Tidy Tick",
    body:{dataset:{pageName:"home"}}, createElement:()=>({}),
    set cookie(v){cookies.push(v)}, head:{appendChild:el=>scripts.push(el)},
    querySelector:()=>null, querySelectorAll:()=>[], addEventListener(){},
    getElementById:id=>({"analytics-choice":prompt,"analytics-settings":settings})[id]
  };
  const store=map=>({setItem:(k,v)=>map.set(k,v),getItem:k=>map.get(k)});
  const window={TIDYTICK_OPT_IN_GA4_ID:"G-TEST123",location:{origin,pathname:path,search},
    localStorage:store(storage),sessionStorage:store(session),addEventListener(k,fn){this[k]=fn}};
  vm.runInNewContext(code,{document,window,URL,HTMLElement:class{},console:{log(){}}});
  const events=()=>Array.from(window.dataLayer||[]).filter(r=>r[0]==="event");
  return {window,deny,allow,settings,prompt,scripts,cookies,events,track:window.tidytickAnalytics.track};
}

test("no tag, queued clicks or tracking on refusal, expired consent and non-production URLs",()=>{
  const storage=new Map();
  const p=open({storage});
  assert.equal(p.prompt.hidden,false);
  p.track("web_nav_clicked",{location:"header"});
  p.deny.click();
  assert.equal(p.scripts.length,0);
  assert.equal(p.window.dataLayer,undefined);
  assert.equal(open({storage}).prompt.hidden,true);
  p.settings.click();p.allow.click();
  assert.deepEqual(p.events().map(r=>r[1]),["page_view","web_page_view"]);
  assert.equal(open({origin:"https://preview.example.org",storage}).scripts.length,0);
  assert.equal(open({path:"/private/",storage}).scripts.length,0);
  storage.set("tidytick.analytics.v1",JSON.stringify({choice:"allow",until:1}));
  assert.equal(open({storage}).scripts.length,0);
  assert.equal(open({storage:null}).scripts.length,0);
});

test("exactly one view, safe click fields, query and referrer redaction, QA persistence",()=>{
  const storage=new Map(),session=new Map();
  const p=open({storage,session,search:"?debug_analytics=1&token=private"});
  p.allow.click();
  assert.equal(p.scripts.length,1);
  const config=p.window.dataLayer.find(r=>r[0]==="config")[2];
  assert.equal(p.window.dataLayer[2][0],"set");
  assert.equal(p.window.dataLayer[2][1],config);
  assert.equal(p.events()[0][2].analytics_environment,"qa");
  assert.equal(config.send_page_view,false);
  assert.equal(config.page_location,"https://tidytick.app/ru/");
  assert.equal(config.page_referrer,"https://chatgpt.com/");
  assert.equal(config.analytics_environment,"qa");
  assert.equal(config.allow_google_signals,false);
  p.track("web_app_store_cta_clicked",{location:"hero",label:"ios",secret:"private"});
  p.track("web_faq_toggled",{is_open:true,label:"private"});
  p.track("private",{});
  assert.equal(p.events()[2][2].web_target,"ios");
  assert.equal(p.events()[2][2].web_location,"hero");
  assert.equal(p.events()[3][2].is_open,true);
  assert(!JSON.stringify(p.window.dataLayer).includes("private"));
  const next=open({storage,session});
  assert.equal(next.window.dataLayer.find(r=>r[0]==="config")[2].analytics_environment,"qa");
  assert.equal(open({storage}).window.dataLayer.find(r=>r[0]==="config")[2].analytics_environment,"production");
});

test("withdrawal removes analytics cookies, stops both tabs, never replays missed events",()=>{
  const storage=new Map();
  const a=open({storage});a.allow.click();
  const b=open({storage});
  a.settings.click();a.deny.click();
  b.window.storage({key:"tidytick.analytics.v1"});
  for(const p of [a,b]) {
    assert.equal(p.window["ga-disable-G-TEST123"],true);
    p.track("web_nav_clicked",{});
    assert.equal(p.events().length,2);
    assert(p.cookies.at(-1).startsWith("_ga_TEST123=; Max-Age=0"));
  }
  assert.equal(open({storage}).scripts.length,0);
  a.settings.click();a.allow.click();
  assert.equal(a.scripts.length,1);
  assert.equal(a.events().length,2);
});
