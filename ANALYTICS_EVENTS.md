# Website Analytics Events

This document describes website events emitted by `site.js`.

## Implementation notes

- The tracker emits events to:
  - `window.dataLayer` (if present)
  - `window.gtag` (if present)
  - `window.plausible` (if present)
- No PII is sent.
- Common parameters:
  - `page_name`
  - `page_path`
  - `location`
  - `label`

## Event catalog

| Event | Trigger | Key parameters |
|---|---|---|
| `web_page_view` | On page load | `page_title` |
| `web_nav_clicked` | Header/footer navigation clicks | `location`, `label` |
| `web_app_store_cta_clicked` | App Store CTA clicks | `location`, `label` |
| `web_support_cta_clicked` | Support CTA link clicks | `location`, `label` |
| `web_support_email_clicked` | Support email (`mailto`) clicks | `location`, `label` |
| `web_privacy_email_clicked` | Privacy email (`mailto`) clicks | `location`, `label` |
| `web_faq_toggled` | FAQ detail open/close | `location`, `label`, `is_open` |
| `web_outbound_link_clicked` | `mailto` and external HTTP links | `outbound_type`, `location`, `label` |
| `web_scroll_depth_reached` | First hit of 25/50/75/90% scroll depth | `depth_percent`, `location`, `label` |

## QA checklist

1. Open a page with `?debug_analytics=1` query parameter.
2. Click nav and CTA links.
3. Expand/collapse FAQ entries.
4. Scroll down to at least 90%.
5. Verify console contains `[tidytick-analytics]` logs for each event.
