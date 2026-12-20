/** Read-only, aggregate tidytick.app report. Run with Node 20+ and a Cloudflare analytics token. */
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const site = "tidytick.app";
const route = /^\/(?:[a-z]{2}(?:-[a-z]+)?\/)?r\/app-store\/(ios|mac)\/$/;
const query = `query Traffic($id: String!, $start: Time!, $end: Time!) {
  viewer { accounts(filter: {accountTag: $id}) {
    views: rumPageloadEventsAdaptiveGroups(limit: 1000, filter: {
      datetime_geq: $start, datetime_lt: $end, requestHost: "tidytick.app"
    }) { count sum { visits } dimensions { requestPath refererHost } }
    links: httpRequestsAdaptiveGroups(limit: 1000, filter: {
      datetime_geq: $start, datetime_lt: $end, clientRequestHTTPHost: "tidytick.app",
      clientRequestHTTPMethodName: "GET", clientRequestPath_like: "%/r/app-store/%"
    }) { count dimensions { clientRequestPath edgeResponseStatus } }
  } }
}`;

export function source(host) {
  if (!host) return "direct_or_unknown";
  for (const [channel, names] of Object.entries({
    internal: [site], chatgpt: ["chatgpt.com", "chat.openai.com"],
    perplexity: ["perplexity.ai"], gemini: ["gemini.google.com"],
    claude: ["claude.ai"], copilot: ["copilot.microsoft.com"],
    search: ["google.com", "google.pl", "google.de", "bing.com", "duckduckgo.com"]
  })) {
    if (names.some(name => host === name || host.endsWith("." + name))) return channel;
  }
  return "other";
}

export function summarize({views, links}) {
  if (views.length >= 1000 || links.length >= 1000) throw Error("Row limit reached. Use a shorter interval.");
  const platforms = () => ({ios: 0, mac: 0});
  const result = {pageLoads: 0, visits: 0, loadsByReferrer: {}, storeNoticeLoads: platforms(),
    guideLoads: {packing: 0, reuse: 0}, guideLoadsByReferrer: {packing: {}, reuse: {}},
    storeRequests200: platforms(), storeRedirects302: platforms(), otherStoreResponses: platforms()};
  for (const {count, sum, dimensions} of views) {
    result.pageLoads += count;
    result.visits += sum.visits;
    const channel = source(dimensions.refererHost);
    result.loadsByReferrer[channel] = (result.loadsByReferrer[channel] || 0) + count;
    const guide = /^\/(?:[a-z]{2}(?:-[a-z]+)?\/)?guides\/(weekend-packing-list|reusable-checklist-iphone)\/$/.exec(dimensions.requestPath);
    if (guide) {
      const key = guide[1] === "weekend-packing-list" ? "packing" : "reuse";
      result.guideLoads[key] += count;
      const channels = result.guideLoadsByReferrer[key];
      channels[channel] = (channels[channel] || 0) + count;
    }
    const match = route.exec(dimensions.requestPath);
    if (match) result.storeNoticeLoads[match[1]] += count;
  }
  for (const {count, dimensions} of links) {
    const match = route.exec(dimensions.clientRequestPath);
    if (!match) continue;
    const status = dimensions.edgeResponseStatus;
    const group = status === 302 ? "storeRedirects302" : status === 200 ? "storeRequests200" : "otherStoreResponses";
    result[group][match[1]] += count;
  }
  return result;
}

async function main() {
  const hours = Number(process.argv[2] ?? 24);
  if (!Number.isInteger(hours) || hours < 1 || hours > 168) throw Error("Pass an integer from 1 to 168 hours.");
  const env = process.env;
  const token = env.CLOUDFLARE_API_TOKEN || JSON.parse(execFileSync(
    env.WRANGLER_BIN || "wrangler", ["auth", "token", "--json"], {encoding:"utf8", stdio:["ignore","pipe","ignore"]}
  )).token;
  if (!token) throw Error("Missing Cloudflare token.");
  async function request(path, body) {
    const res = await fetch("https://api.cloudflare.com/client/v4/" + path, {
      method: body ? "POST" : "GET", redirect: "error", signal: AbortSignal.timeout(25000),
      headers: {"Authorization": "Bearer " + token, "Content-Type":"application/json"},
      body: body && JSON.stringify(body)
    });
    const data = await res.json();
    if (!res.ok || data.errors?.length) throw Error("API query failed. Check account analytics access and interval.");
    return data;
  }
  let id = env.CLOUDFLARE_ACCOUNT_ID;
  if (!id) {
    const {result, result_info} = await request("accounts");
    if (result?.length !== 1 || result_info?.total_count > 1) throw Error("Specify CLOUDFLARE_ACCOUNT_ID.");
    id = result[0].id;
  }
  const now = Date.now();
  const interval = {start: new Date(now - hours * 3600000).toISOString(), end: new Date(now).toISOString()};
  const {data} = await request("graphql", {query, variables:{id, ...interval}});
  const account = data.viewer.accounts[0];
  if (!account) throw Error("No matching account.");
  console.log(JSON.stringify({site, ...interval, ...summarize(account)}, null, 2));
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(error => {
    console.error(error.constructor === Error && !error.cmd ? error.message : "Cloudflare access failed. Check Wrangler sign-in or API token.");
    process.exitCode = 1;
  });
}
