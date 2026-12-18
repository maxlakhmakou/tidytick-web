const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const code = fs.readFileSync(require.resolve("../site.js"),"utf8");

function visit({languages=["en"],query="",saved,blocked=false}={}) {
  const handlers={};
  const links=["en","pt","pt-BR","zh-Hans","ru","fr"].map(hreflang=>({
    hreflang, textContent:hreflang, href:"https://tidytick.app/"+(hreflang==="en"?"":hreflang.toLowerCase()+"/")+"support/",
    addEventListener(type,fn){handlers[hreflang]=fn;}
  }));
  const suggestion={addEventListener(type,fn){handlers.accept=fn;}};
  const prompt={hidden:true,querySelector(selector){
    return selector==="a"?suggestion:{addEventListener(type,fn){handlers.dismiss=fn;}};
  }};
  const menu={querySelectorAll:()=>links};
  const document={
    documentElement:{lang:"en"},
    querySelector:s=>s===".locale-menu"?menu:s===".locale-suggestion"?prompt:null,
    querySelectorAll:()=>[],getElementById:()=>null,addEventListener(){}
  };
  const window={location:{pathname:"/support/",search:query,href:"https://tidytick.app/support/"+query+"#sync",
    replace(url){handlers.url=url;}},
    localStorage:{getItem(){if(blocked) throw Error(); return saved;},setItem(k,v){handlers.saved=v;}},
    addEventListener(){}};
  vm.runInNewContext(code,{document,window,navigator:{languages},URL,URLSearchParams,HTMLElement:class{}});
  return {suggestion,prompt,handlers};
}
test("manual choice takes precedence over suggestions and can be dismissed",()=>{
  const {prompt,suggestion,handlers}=visit({languages:["fr"],saved:"ru"});
  assert.equal(prompt.hidden,false);
  assert.equal(suggestion.lang,"ru");
  handlers.dismiss();
  assert.equal(handlers.saved,"en");
  assert.ok(prompt.hidden);
  handlers["pt-BR"]();
  assert.equal(handlers.saved,"pt-BR");
});
test("app preference navigates within same page and preserves anchor",()=>{
  assert.equal(visit({query:"?lang=pt-BR&src=app",saved:"ru"}).handlers.url,"https://tidytick.app/pt-br/support/?src=app#sync");
  assert.equal(visit({query:"?lang=https://example.com"}).handlers.url,undefined);
});
test("browser hints honor region, script, unsupported languages and private browsing",()=>{
  assert.equal(visit({languages:["pt-PT"],blocked:true}).suggestion.lang,"pt");
  assert.equal(visit({languages:["zh-CN"]}).suggestion.lang,"zh-Hans");
  assert.equal(visit({languages:["zh-TW","fr-CA"]}).suggestion.lang,"fr");
  assert.equal(visit({languages:["xx"]}).prompt.hidden,true);
});
