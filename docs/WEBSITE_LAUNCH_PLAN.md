# TidyTick Website Launch Plan

**Goal:** Publish `tidytick.app` with legal pages live before App Store review.  
**Stack:** Static site in this repo (root) → **Netlify** (free tier). Domain registrar separate. App code: [tidytick](https://github.com/maxlakhmakou/tidytick).  
**Status (repo):** Site content, legal pages, tests, and deploy config are ready. **Human steps:** domain + DNS + Netlify + email.

---

## What you need to buy

| Item | Provider | Cost | Notes |
|------|----------|------|-------|
| Domain `tidytick.app` | Cloudflare Registrar, Namecheap, Porkbun | ~$14–20/year | `.app` requires HTTPS (Netlify provides) |
| Hosting | Netlify Free | $0 | Sufficient for marketing site |
| Email forwarding | Cloudflare Email Routing (if domain on CF) | $0 | Forwards `support@` / `privacy@` to your inbox |
| GA4 (optional) | Google Analytics | $0 | Set `TIDYTICK_GA4_ID` in `analytics-config.js` |

**Not needed:** VPS, WordPress, shared cPanel hosting.

---

## Repo readiness (already done)

- [x] Marketing pages: `/`, `/pricing/`, `/support/`, `/privacy/`, `/terms/`
- [x] Legal copy with seller ID (Maksim Lakhmakou, NIP 7011097538, REGON 522601103)
- [x] App Store redirect hook: `app-store-config.js`
- [x] Netlify config: `netlify.toml` (`publish = "."`, tests on deploy)
- [x] Redirects: `_redirects` (www → apex, HTTPS)
- [x] Security/cache headers: `_headers`
- [x] Static tests: `tests/test_static_site.py`
- [x] Post-deploy verifier: `scripts/verify-website-deploy.sh`

---

## Human checklist (order matters)

### Phase A — Domain (≈15 min)

**Recommended (cheapest + easiest): [Cloudflare Registrar](https://dash.cloudflare.com/)** — at-cost `.app` (~$14–16/y), free WHOIS privacy, same account for DNS (Phase C) and email routing (Phase D).

1. Sign up at Cloudflare → enable 2FA.
2. **Domain registration** → **Register domains** → search `tidytick.app` → purchase with **auto-renew ON**.
3. Registrant: real name/email (Maksim Lakhmakou / business if you register to JDG — stay consistent with `/privacy/` and ASC).
4. Leave default Cloudflare nameservers; configure DNS in Phase C after Netlify (TID-55).

**Alternative:** Porkbun (~$14–20/y) if you do not want Cloudflare; email forwarding is simpler if DNS stays on Cloudflare later.

**Linear:** TID-54 (full step-by-step in ticket)

**Registrar used:** **Cloudflare** (registered 2026-10-08, TID-54 Done)

### Phase B — Netlify (≈20 min)

1. Create account at [netlify.com](https://www.netlify.com).
2. **Add new site → Import from Git** → connect GitHub repo **`tidytick-web`**.
3. Do **not** override build settings — `netlify.toml` sets:
   - Publish: `.` (repository root)
   - Build command: runs Python static tests
4. First deploy should succeed on default Netlify URL (`*.netlify.app`).
5. Browse deploy preview; confirm `/images/hero-checklist.svg` returns 200.

**Linear:** TID-55

### Phase C — DNS + HTTPS (≈15 min + propagation)

**Option 1 — Netlify DNS (simplest)**  
In Netlify → Domain settings → Add `tidytick.app` → follow nameserver instructions at registrar.

**Option 2 — Cloudflare DNS (keep email routing on CF)**  
In Netlify → Domain → add custom domain → copy DNS records.  
In Cloudflare DNS:

| Type | Name | Value |
|------|------|-------|
| A | `@` | Netlify load balancer IP (from Netlify UI) |
| CNAME | `www` | `<your-site>.netlify.app` |

Set SSL/TLS to **Full** in Cloudflare if proxied.

6. Wait for Netlify **HTTPS certificate** (usually &lt; 1 hour).
7. Set **primary domain** to `tidytick.app` (not www).

**Linear:** TID-56

### Phase D — Email (≈10 min)

Forward to your personal inbox:

| Address | Purpose |
|---------|---------|
| `support@tidytick.app` | Support, billing questions |
| `privacy@tidytick.app` | GDPR / data requests |

**Cloudflare:** Email → Routing → Create addresses → verify destination inbox.

**Linear:** TID-57

### Phase E — Verify live site (≈10 min)

From repo root:

```bash
./scripts/verify-website-deploy.sh https://tidytick.app
```

Manual checks:

- [ ] Homepage loads, mobile nav works
- [ ] Legal pages match App Store Connect URLs
- [ ] `https://tidytick.app/sitemap.xml` lists all pages
- [ ] App Store CTAs work (search fallback until TID-49)

**Linear:** [TID-44](https://linear.app/tidytick/issue/TID-44)

### Phase F — After App Store app exists

Set real product URL in `app-store-config.js`:

```js
window.TIDYTICK_APP_STORE_PRODUCT_URL = "https://apps.apple.com/app/idXXXXXXXXX";
```

Redeploy (push to main → Netlify auto-build).

**Linear:** TID-49 (existing)

### Phase G — Optional analytics

1. Create GA4 property for `tidytick.app`.
2. Copy measurement ID to `analytics-config.js` (`TIDYTICK_GA4_ID`).
3. Redeploy.

**Linear:** TID-58

---

## Local development

```bash
# Run static tests
python3 -m unittest discover -s tests -p 'test_*.py'

# Preview locally
./serve.sh
# → http://127.0.0.1:8080/
```

---

## Dependencies on other launch blockers

| Website task | Blocks |
|--------------|--------|
| TID-54–56 (domain + deploy) | TID-44 legal URLs live, ASC Support URL |
| TID-57 (email) | Users can reply to support@ / privacy@ |
| TID-49 (App Store URL) | Marketing CTAs point to product page, not search |

Parent epic: [TID-38 — v1.0 Human launch blockers](https://linear.app/tidytick/issue/TID-38/v10-human-launch-blockers)

---

## Estimated total cost

**~$15–20/year** (domain only) to start.
