# Launching tidytick.app

The public site can launch ahead of the app. It presents TidyTick, example checklists, pricing and subscription terms, support, and privacy. The availability section displays a download link when the matching App Store listing is configured.

## Preview and build

From the repository root:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/site.test.cjs
./serve.sh
```

Open http://127.0.0.1:8080/. The preview serves the same `dist/` directory Cloudflare Workers publishes. Build that directory with `python3 scripts/build-static-site.py` for a manual deploy. Upload only `dist/` if using a manual deploy.

## Production

1. Follow the [deployment steps](../README.md#deploy-cloudflare-workers) to publish only the generated `dist/` assets to the `tidytick` Worker.
2. Keep the Cloudflare custom domain `tidytick.app` on that Worker. The separate `tidytick-www-redirect` Worker handles `www.tidytick.app`. Verify HTTPS and both redirects after deployment.
3. Enable Cloudflare Email Routing and verify the inbox that receives `support@tidytick.app` and `privacy@tidytick.app`. Confirm actual receipt for both addresses before relying on them for support. [Cloudflare Email Routing](https://developers.cloudflare.com/email-routing/)
4. Check the production URL with the commands below. Inspect the mobile navigation and confirm the support, pricing, privacy and terms links also open from the app. App Store Connect uses `https://tidytick.app/support/` and `https://tidytick.app/privacy/`.

```bash
./scripts/verify-website-deploy.sh https://tidytick.app
curl -sSI https://www.tidytick.app/privacy/
dig +short tidytick.app MX
```

## Website release smoke test

Run this against Cloudflare production after uploading the candidate build and before releasing the app. Use the same build directory as the upload so that the comparison checks the release candidate.

```bash
python3 scripts/build-static-site.py
./scripts/verify-website-deploy.sh --release dist
```

The check requires successful HTTPS responses for the public URLs, the canonical HTTP and www redirects with the path and query preserved, and an exact match for each public file in the build. Upload configuration files `_headers` and `_redirects` are excluded from the file comparison. Use `./scripts/verify-website-deploy.sh <base_url>` for a lightweight preview check.

## After the app listing is public

Set the official iPhone/iPad product URL in `app-store-config.js`. Add a separate Mac URL only when there is a public Mac listing. Update the public product URL in `agent-facts.json` in the same change. The website enables the appropriate download link and the `/r/app-store/` redirect when a valid product URL is configured.

Linear: [site deployment](https://linear.app/tidytick/issue/TID-30), [Worker deployment](https://linear.app/tidytick/issue/TID-55), [DNS](https://linear.app/tidytick/issue/TID-56), [email routing](https://linear.app/tidytick/issue/TID-57), [public legal check](https://linear.app/tidytick/issue/TID-44), [App Store link](https://linear.app/tidytick/issue/TID-49).
