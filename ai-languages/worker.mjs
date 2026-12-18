// Dedicated exact routes so the static marketing site is independent.
import { renderNames } from "./page.mjs";

export const source = "https://support.apple.com/en-us/121115";
const day = 86400;
const fallback = ["English", "Danish", "Dutch", "French", "German", "Italian", "Norwegian",
  "Portuguese", "Spanish", "Swedish", "Turkish", "Vietnamese", "Chinese (simplified)",
  "Chinese (traditional)", "Japanese", "Korean"];

export function parseApple(html) {
  const section = html.split(/id=["']supportedlanguages["']/i)[1]?.split(/<h2\b/i)[0] ?? "";
  const paragraphs = section.match(/<p\b[^>]*>[\s\S]*?<\/p>/gi) ?? [];
  for (const paragraph of paragraphs) {
    const text = paragraph.replace(/<[^>]+>/g, " ").replace(/&nbsp;|\s+/g, " ").trim();
    if (!/\biOS\b/.test(text) || !/\bmacOS\b/.test(text)) continue;
    const match = text.match(/support for these languages:\s*([^.]+)\./i);
    if (!match) continue;
    const names = match[1].split(/,\s*(?:and\s+)?|\s+and\s+/).map(s => s.trim());
    if (names.length >= 10 && names.length <= 90 && names.includes("English") &&
        new Set(names).size === names.length && names.every(s => /^[A-Z][A-Za-z ()'-]{1,48}$/.test(s))) return names;
  }
  throw new Error("Unrecognized language section");
}

// Only a fixed server-side URL is fetched. No browser headers or prompts are forwarded.
export async function languages(cache, fetchApple = fetch, now = Date.now()) {
  const key = "https://tidytick.app/ai-languages/?snapshot=v2";
  let previous;
  try { previous = await (await cache.match(key))?.json(); } catch { /* cold cache */ }
  if (previous?.next > now) return previous;
  let snapshot, reason = "network";
  try {
    const response = await fetchApple(source, { redirect: "manual", signal: AbortSignal.timeout(7000), headers: { Accept: "text/html", "Accept-Language": "en-US", "User-Agent": "TidyTick-Language-Guide/1.0 (+https://tidytick.app/ai-languages/)" } });
    reason = "http-" + response.status;
    if (!response.ok) throw new Error("Apple unavailable");
    const html = await response.text();
    reason = html.includes("supportedlanguages") ? "format" : "section";
    snapshot = { names: parseApple(html), verified: now, next: now + day * 1000 };
  } catch {
    snapshot = { names: previous?.names ?? fallback, verified: previous?.verified ?? null,
      stale: true, reason, next: now + 3600000 };
  }
  try {
    await cache.put(key, Response.json(snapshot, { headers: { "Cache-Control": "public, max-age=" + 60 * day } }));
  } catch { /* The page can still render the verified response. */ }
  return snapshot;
}

const locales = ["en","ru","de","es","fr","it","pl","pt","pt-br","uk","zh-hans","ja","ko","ar","tr","hi"];

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const match = url.pathname.match(/^\/(?:([a-z-]+)\/)?ai-languages\/?$/);
    if (!match || (match[1] && !locales.slice(1).includes(match[1]))) return env.ASSETS.fetch(request);
    if (!["GET", "HEAD"].includes(request.method)) return new Response(null, {status:405});
    const lang = match[1] || "en";
    const requested = url.searchParams.get("lang")?.toLowerCase();
    if (locales.includes(requested) && requested !== lang) {
      url.pathname = (requested === "en" ? "" : "/" + requested) + "/ai-languages/";
      url.searchParams.delete("lang");
      return Response.redirect(url, 302);
    }
    if (!url.pathname.endsWith("/")) {
      url.pathname += "/";
      return Response.redirect(url, 301);
    }
    // Do not return an asset-only 304 for a page with a dynamic snapshot.
    const headers = new Headers(request.headers);
    for (const name of ["If-None-Match", "If-Modified-Since", "Range"]) headers.delete(name);
    const asset = await env.ASSETS.fetch(new Request(request, {headers}));
    if (!asset.ok || request.method === "HEAD") return asset;
    const snapshot = await languages(caches.default);
    const response = new HTMLRewriter()
      .on(".language-grid", {element(el) {
        el.setInnerContent(renderNames(snapshot.names,lang), {html:true});
      }})
      .on(".source-status", {element(el) {
        if (snapshot.verified) el.removeAttribute("hidden");
      }})
      .on(".source-status time", {element(el) {
        if (snapshot.verified) {
          el.setAttribute("datetime", new Date(snapshot.verified).toISOString());
          el.setInnerContent(new Intl.DateTimeFormat(lang,{dateStyle:"long",timeZone:"UTC"}).format(snapshot.verified));
        }
      }})
      .on(".source-stale", {element(el) { if (!snapshot.stale) el.remove(); }})
      .transform(asset);
    response.headers.delete("ETag");
    response.headers.delete("Last-Modified");
    response.headers.set("Content-Language", lang);
    response.headers.set("X-Language-Source", snapshot.reason ?? "apple");
    response.headers.set("Cache-Control", "private, max-age=300");
    return response;
  }
};
