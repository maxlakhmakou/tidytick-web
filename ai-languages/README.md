# On-device language guide

The main website Worker handles /ai-languages/ and redirects /ai-languages to it. Exact language guide paths in wrangler.json run before static assets. The Worker reads the localized HTML from ASSETS, then replaces only the language grid and its freshness details. The legacy ?lang=ru parameter redirects to /ru/ai-languages/. Run `node --test ai-languages/worker.test.mjs` before deployment from the site root.

On the first visit per Cloudflare cache location, the worker checks the English Apple Support page. Successful results are fresh for 24 hours. If a refresh fails, the worker marks the last cached list as stale, retries after an hour and falls back to the bundled snapshot if the cache is empty. Cache entries can be evicted early. Apple Intelligence language coverage is guidance only. The app checks Foundation Models on the device.
