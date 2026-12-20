# tidytick-web

Static marketing site for [TidyTick](https://tidytick.app) — product pages, legal, support, and SEO/AI discoverability.

The iOS/macOS app lives in the [tidytick](https://github.com/maxlakhmakou/tidytick) repository.

## Brand assets

The app repository owns `AppIcon.icon`. From that checkout run
`scripts/export-brand-icons.sh ../tidytick-web`. Preview the social card with
`scripts/og-preview.html` at 1200 × 630 and export it as `og-image.png`.
The site build includes the PNG and SVG icons and versions their URLs by content.

## Local preview

```bash
./serve.sh
```

Open `http://127.0.0.1:8080/`. Do not open `index.html` directly; root-relative paths like `/images/...` need a local server.

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/*.cjs ai-languages/worker.test.mjs
```

## Deploy (Cloudflare Workers)

Run the Python and Node tests, then publish the static assets.

```bash
python3 -m unittest discover -s tests
node --test tests/*.cjs ai-languages/worker.test.mjs
python3 scripts/build-static-site.py
npx wrangler deploy
./scripts/verify-website-deploy.sh --release dist
```

See [the launch plan](docs/WEBSITE_LAUNCH_PLAN.md) for DNS and release checks.

## Key files

| Path | Purpose |
|------|---------|
| `index.html` | Main marketing page |
| `pricing/`, `support/`, `privacy/`, `terms/` | Product and legal pages |
| `site.js`, `analytics-config.js` | Site behavior and consent-gated GA4 on tidytick.app |
| `app-store-config.js` | App Store release URLs read by the static build |
| `agent-facts.json`, `llms.txt` | AI crawler context |
| `ANALYTICS_EVENTS.md` | Website event catalog |
| `tests/test_static_site.py` | Static validation tests |

Example config: `analytics-config.example.js`, `app-store-config.example.js`.

## App Store links

The iPhone and iPad CTA uses `/r/app-store/ios/`. The Mac CTA uses `/r/app-store/mac/`.
Set each official Apple product URL in `app-store-config.js` when its listing is live, then rebuild and deploy.
An empty value serves that platform’s release notice. A configured value generates a server-side `302` rule.
The build generates `dist/_redirects` from the configured product URLs. The www redirect runs on a separate Worker.
