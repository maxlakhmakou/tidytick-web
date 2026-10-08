# tidytick-web

Static marketing site for [TidyTick](https://tidytick.app) — product pages, legal, support, and SEO/AI discoverability.

The iOS/macOS app lives in the [tidytick](https://github.com/maxlakhmakou/tidytick) repository.

## Local preview

```bash
./serve.sh
```

Open `http://127.0.0.1:8080/`. Do not open `index.html` directly; root-relative paths like `/images/...` need a local server.

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## Deploy (Netlify)

See [docs/WEBSITE_LAUNCH_PLAN.md](docs/WEBSITE_LAUNCH_PLAN.md) for domain, DNS, and go-live checklist.

1. Connect this repository to Netlify.
2. Let `netlify.toml` control build settings (`publish = "."`).
3. Clear conflicting **Base directory** / **Publish directory** overrides in the Netlify UI.
4. After deploy:

   ```bash
   ./scripts/verify-website-deploy.sh https://tidytick.app
   ```

## Key files

| Path | Purpose |
|------|---------|
| `index.html` | Main marketing page |
| `pricing/`, `support/`, `privacy/`, `terms/` | Product and legal pages |
| `site.js`, `analytics-config.js`, `app-store-config.js` | Runtime and launch config |
| `agent-facts.json`, `llms.txt` | AI crawler context |
| `ANALYTICS_EVENTS.md` | Website event catalog |
| `tests/test_static_site.py` | Static validation tests |

Example config: `analytics-config.example.js`, `app-store-config.example.js`.
