import test from "node:test";
import assert from "node:assert/strict";
import {parseApple, languages, source} from "./worker.mjs";
import {renderNames} from "./page.mjs";
const html = '<h2 id="supportedlanguages">Languages</h2><p>iOS and macOS support for these languages: English, French, Korean, Japanese, Portuguese, Italian, German, Turkish, Dutch, Finnish, and Chinese (traditional). More.</p><h2>Other</h2>';
test("read only the iOS section and reject unsafe or incomplete content", () => {
  assert.equal(parseApple(html).at(-1), "Chinese (traditional)");
  assert.throws(() => parseApple(html.replace("iOS", "visionOS")));
  assert.throws(() => parseApple(html.replace("French", "French &amp; other")));
  assert.throws(() => parseApple(html.replace("supportedlanguages", "other")));
});
test("daily revalidation retains last good result and recovers after failure", async () => {
  let stored, calls = 0;
  const cache = { match:async () => stored?.clone(), put:async (_,value) => { stored=value; } };
  const load = async url => { assert.equal(url, source); calls++; return new Response(html); };
  const first = await languages(cache,load,1000);
  assert.ok(first.names.includes("Finnish"));
  await languages(cache,load,2000);
  assert.equal(calls,1);
  const stale = await languages(cache,async () => new Response("Bad format"),first.next);
  assert.equal(stale.verified,1000);
  assert.deepEqual(stale.names,first.names);
  assert.ok(stale.stale);
  assert.equal((await languages(cache,load,stale.next)).verified,stale.next);
});
test("cold start offline shows an explicit fallback and source in both languages", async () => {
  const snapshot = await languages({},async () => {throw new Error("offline");});
  assert.equal(snapshot.verified,null);
  assert.match(renderNames(snapshot.names,"ru"),/английский/i);
  assert.match(renderNames(snapshot.names,"en"),/English/);
  assert.match(renderNames(snapshot.names,"ja"),/英語/);
});
test("other paths stay on the static site", async () => {
  const {default: worker} = await import("./worker.mjs");
  const env = {ASSETS:{fetch:async r=>new Response(r.url)}};
  for (const path of ["/", "/pricing/", "/terms/", "/privacy/", "/ai-languages/other"]) {
    const req = new Request("https://tidytick.app"+path);
    assert.equal(await (await worker.fetch(req,env)).text(),req.url);
  }
  const redirect = await worker.fetch(new Request("https://tidytick.app/ai-languages"),env);
  assert.equal(redirect.headers.get("location"),"https://tidytick.app/ai-languages/");
});

test("explicit app language wins over browser locale and preserves attribution", async () => {
  const {default:worker} = await import("./worker.mjs");
  const response = await worker.fetch(new Request("https://tidytick.app/ai-languages/?lang=pt-BR&ref=app", {
    headers:{"Accept-Language":"ru"}
  }),{});
  assert.equal(response.status,302);
  assert.equal(response.headers.get("location"),"https://tidytick.app/pt-br/ai-languages/?ref=app");
});
