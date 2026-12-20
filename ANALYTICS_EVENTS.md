# Website Analytics Events

This document describes website events emitted by `site.js`.

## Implementation notes

- Property `557071279`, web stream `16591358756`, measurement ID `G-MS5SGEERM6`.
  The tag loads only on canonical HTTPS pages after opt-in. The local preference
  expires after 180 days. Analytics settings at the bottom of every page lets a
  visitor withdraw consent, clear the two GA cookies and stop collection.
  Cloudflare Web Analytics remains independent. Blank the opt-in ID to disable the Google tag.
- Keep Enhanced Measurement off. There is one GA `page_view` for standard page reports
  and one `web_page_view` for the custom funnel. Never add those counts together.
- The table below describes the site hooks. GA receives `page_name`, the static path
  without query or fragment, a known referral origin or an empty string, and
  allowlisted parameters. The hook fields `location` and `label` map to `web_location`
  and `web_target`. No form values, link URLs or editable checklist text are forwarded.
- Filter by `app_platform=web` and `analytics_environment=production`. Test with
  `?debug_analytics=1` in a fresh tab. The tab keeps `qa` for navigation and reloads.
  Unknown referrers and arbitrary campaign query strings are discarded.

## Event catalog

| Event | Trigger | Key parameters |
|---|---|---|
| `web_page_view` | On page load | `page_title` |
| `web_nav_clicked` | Header/footer navigation clicks | `location`, `label` |
| `web_app_store_cta_clicked` | App Store CTA clicks | `location`, `label` |
| `web_support_cta_clicked` | Support CTA link clicks | `location`, `label` |
| `web_support_email_clicked` | Support email (`mailto`) clicks | `location`, `label` |
| `web_faq_toggled` | FAQ detail open/close | `location`, `label`, `is_open` |
| `web_outbound_link_clicked` | `mailto` and external HTTP links | `outbound_type`, `location`, `label` |
| `web_scroll_depth_reached` | First hit of 25/50/75/90% scroll depth | `depth_percent`, `location`, `label` |

## App Store conversion

Cloudflare account HTTP analytics records requests to the two first-party App Store routes.
Filter to the canonical hostname, `GET`, and the two exact paths. Group by path and response status.
A `200` is an arrival at the pre-launch notice. A configured listing produces `302`, meaning the
site sent a visitor to Apple. A redirect does not establish an App Store page view, download or install.
Requests can also come from QA, previews, reloads or bots. The browser CTA event above adds the
placement (`header`, `hero`, `bottom`, `store_picker`, or `prelaunch`) for configured event providers.

## QA checklist

1. Open a page with `?debug_analytics=1` query parameter.
2. Verify there are no Google requests before consent or after refusal. Use Analytics settings to opt in and click nav and CTA links.
3. Expand/collapse FAQ entries.
4. Scroll down to at least 90%.
5. Check the network payload and GA4 Realtime. Withdraw consent and check the cookies and subsequent page loads. Close the QA tab.

## Aggregate traffic report

Run `node scripts/traffic.mjs 72` from the web repository with Node 20 or later.
The optional argument is the trailing number of hours (1–168, default 24).
Use a Cloudflare token with account analytics read access in
`CLOUDFLARE_API_TOKEN` and set `CLOUDFLARE_ACCOUNT_ID`, or use an existing
Wrangler login for a single account. Set `WRANGLER_BIN` to the Wrangler
executable if it is outside PATH. Keep credentials out of Git and shell history.

* `pageLoads`, `visits` and `loadsByReferrer` come from Cloudflare RUM.
  The source describes the referrer of a page load. Internal navigation changes it.
  Missing referrers stay unknown. A named referrer does not establish a citation.
* `storeNoticeLoads` counts browser loads of prelaunch routes, including localized
  paths. A redirect normally produces no RUM page load on that route.
* `storeRequests200` and `storeRedirects302` count HTTP GET requests separately
  across default and localized iOS and Mac routes. They include tests, repeat visits
  and bots. Check `otherStoreResponses` after releases. Use App Store Connect
  campaign links and first-time downloads for downstream results.
* Cloudflare can sample or delay data. A short interval helps avoid grouped row limits.
  Never divide HTTP requests by RUM visits to calculate conversion.

Cloudflare Web Analytics does not ingest custom browser events. When no other
sink is configured, CTA placement and FAQ actions can be inspected with debug
logging only. The FAQ uses the native toggle event to capture its final state once.

## Guide discovery

The aggregate report also groups guide page loads and referrer channels in
`guideLoads` and `guideLoadsByReferrer`. Repeated views count separately.
The packing editor has no network or persistent storage API. Labels, checked
states and copied text must never be event parameters. The copy button uses
the clipboard only in response to a click. Static list items remain readable
without JavaScript.
