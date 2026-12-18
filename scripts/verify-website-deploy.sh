#!/usr/bin/env bash
# Smoke-test a deployed TidyTick website (default: production).
# Usage: ./scripts/verify-website-deploy.sh [base_url]
#        ./scripts/verify-website-deploy.sh --release <build_dir>
set -euo pipefail

BASE="https://tidytick.app"
BUILD_DIR=""
if [[ "${1:-}" == "--release" ]]; then
  if [[ "$#" -ne 2 || ! -f "$2/index.html" ]]; then
    echo "Usage: $0 --release <build_dir containing index.html>" >&2
    exit 2
  fi
  BUILD_DIR="${2%/}"
elif [[ "$#" -gt 1 || "${1:-}" == --* ]]; then
  echo "Usage: $0 [base_url] or $0 --release <build_dir>" >&2
  exit 2
elif [[ "$#" -eq 1 ]]; then
  BASE="${1%/}"
fi

paths=(
  "/"
  "/pricing/"
  "/support/"
  "/privacy/"
  "/terms/"
  "/sitemap.xml"
  "/robots.txt"
  "/llms.txt"
  "/agent-facts.json"
  "/og-image.png"
  "/images/hero-checklist.webp"
  "/r/app-store/"
)

echo "Verifying TidyTick website at ${BASE}"
echo

failures=0
for path in "${paths[@]}"; do
  url="${BASE}${path}"
  response="$(curl -sS -o /dev/null -w '%{http_code} %{content_type}' --max-time 10 "$url")" || response="000"
  status="${response%% *}"
  if [[ "$path" == *.webp && "$response" != *" image/webp"* ]]; then
    status="$response (expected image/webp)"
    failures=$((failures + 1))
    printf '  FAIL %s (%s)\n' "$path" "$status"
    continue
  fi
  if [[ "$status" =~ ^2 ]]; then
    printf '  OK  %s (%s)\n' "$status" "$path"
  else
    printf '  FAIL %s (%s)\n' "$status" "$path"
    failures=$((failures + 1))
  fi
done

echo
for platform in ios mac; do
  path="/r/app-store/$platform/"
  expected=""
  if [[ -n "$BUILD_DIR" ]]; then
    expected="$(awk -v path="$path" '$1 == path { print $2 }' "$BUILD_DIR/_redirects")"
  fi
  response="$(curl -sS -o /dev/null -w '%{http_code} %{redirect_url}' --max-time 10 "$BASE$path")" || response="000"
  if [[ -n "$expected" && "$response" == "302 $expected" ]] ||
     [[ -z "$expected" && "$response" == "200 " ]] ||
     [[ -z "$BUILD_DIR" && "$response" == '302 https://apps.apple.com/'* ]]; then
    printf '  OK  %s (%s)\n' "$path" "${response%% *}"
  else
    printf '  FAIL %s (unexpected App Store route response: %s)\n' "$path" "$response"
    failures=$((failures + 1))
  fi
done

if [[ -n "$BUILD_DIR" ]]; then
  echo
  echo "Checking canonical redirects (including path and query)"
  check_redirect() {
    local source="$1" target="$2" response
    response="$(curl -sS -o /dev/null -w '%{http_code} %{redirect_url}' --max-time 10 "$source")" || response="000"
    if [[ "$response" == "301 $target" ]]; then
      printf '  OK  301 %s → %s\n' "$source" "$target"
    else
      failures=$((failures + 1))
      printf '  FAIL %s (got %s, expected 301 %s)\n' "$source" "$response" "$target"
    fi
  }

  route="/pricing/?source=release-smoke"
  check_redirect "http://tidytick.app$route" "$BASE$route"
  check_redirect "http://www.tidytick.app$route" "https://www.tidytick.app$route"
  check_redirect "https://www.tidytick.app$route" "$BASE$route"

  echo
  echo "Checking HTTPS security headers"
  for path in "/" "/pricing/" "/r/app-store/"; do
    headers="$(curl -fsSI --max-time 10 "$BASE$path" | tr -d '\r')" || headers=""
    for header in 'content-security-policy:.*frame-ancestors' 'strict-transport-security:.*max-age=[1-9]'; do
      if printf '%s\n' "$headers" | grep -qiE "^$header"; then
        printf '  OK  %s (%s)\n' "$path" "${header%%:*}"
      else
        failures=$((failures + 1))
        printf '  FAIL %s (missing or invalid %s)\n' "$path" "${header%%:*}"
      fi
    done
  done

  browser_ua='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
  homepage="$(curl -fsS --max-time 10 -A "$browser_ua" -H 'Accept: text/html' "$BASE/")" || homepage=""
  if [[ "$homepage" == *'data-cf-beacon='* && "$homepage" == *'https://static.cloudflareinsights.com/beacon.min.js'* ]]; then
    printf '  OK  / (Cloudflare Web Analytics)\n'
  else
    printf '  FAIL / (missing Cloudflare Web Analytics beacon)\n'
    failures=$((failures + 1))
  fi

  echo "Comparing production files with $BUILD_DIR"
  while IFS= read -r -d '' file; do
    path="/${file#"$BUILD_DIR"/}"
    case "$path" in
      /_headers|/_redirects) continue ;;
      */index.html) path="${path%index.html}" ;;
    esac
    if [[ "$path" == */r/app-store/ios/ || "$path" == */r/app-store/mac/ ]]; then
      if awk -v path="$path" '$1 == path { found=1 } END { exit !found }' "$BUILD_DIR/_redirects"; then
        continue
      fi
    fi
    if [[ "$path" == */ai-languages/ ]]; then
      # Cloudflare updates the language grid and verification date independently.
      if curl -fsS --max-time 12 "$BASE$path" | python3 -c '
from bs4 import BeautifulSoup
import sys
a, b = [BeautifulSoup(src, "html.parser") for src in (sys.stdin.read(), open(sys.argv[1]).read())]
if len(a.select(".language-grid li")) < 10:
    sys.exit(1)
for page in (a, b):
    for el in page.select(".language-grid, .source-status, .source-stale"):
        el.decompose()
sys.exit(a.main.get_text(strip=True) != b.main.get_text(strip=True) or a.title != b.title or a.html["lang"] != b.html["lang"])' "$file"; then
        printf '  OK  %s\n' "$path"
      else
        failures=$((failures + 1))
        printf '  FAIL %s (language guide mismatch)\n' "$path"
      fi
      continue
    fi
    if [[ "$file" == *.html ]]; then
      # Automatic Analytics injection adds a beacon tag to the published HTML.
      if curl -fsS --max-time 10 -A "$browser_ua" -H 'Accept: text/html' "$BASE$path" |
        python3 -c 'import re, sys; data = sys.stdin.buffer.read(); pattern = rb"<script\b(?=[^>]*\bsrc=\"https://static\.cloudflareinsights\.com/beacon\.min\.js(?:/[^\"]*)?\")(?=[^>]*\bdata-cf-beacon=)[^>]*></script>\r?\n"; sys.stdout.buffer.write(re.sub(pattern, b"", data, count=1))' |
        cmp -s "$file" -; then
        printf '  OK  %s\n' "$path"
      else
        failures=$((failures + 1))
        printf '  FAIL %s (production HTML differs from the build)\n' "$path"
      fi
      continue
    fi
    if curl -fsS --max-time 10 "$BASE$path" | cmp -s "$file" -; then
      printf '  OK  %s\n' "$path"
    else
      failures=$((failures + 1))
      printf '  FAIL %s (production bytes differ from the build or the request failed)\n' "$path"
    fi
  done < <(find "$BUILD_DIR" -type f -print0)
fi

if [[ "$failures" -gt 0 ]]; then
  echo "${failures} check(s) failed."
  exit 1
fi

echo "All checks passed."
