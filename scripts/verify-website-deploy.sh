#!/usr/bin/env bash
# Smoke-test a deployed TidyTick website (default: production).
# Usage: ./scripts/verify-website-deploy.sh [base_url]
set -euo pipefail

BASE="${1:-https://tidytick.app}"
BASE="${BASE%/}"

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
  "/images/hero-checklist.svg"
  "/r/app-store/"
)

echo "Verifying TidyTick website at ${BASE}"
echo

failures=0
for path in "${paths[@]}"; do
  url="${BASE}${path}"
  status="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 20 "$url" || echo "000")"
  if [[ "$status" =~ ^2 ]]; then
    printf '  OK  %s (%s)\n' "$status" "$path"
  else
    printf '  FAIL %s (%s)\n' "$status" "$path"
    failures=$((failures + 1))
  fi
done

echo
if [[ "$failures" -gt 0 ]]; then
  echo "${failures} check(s) failed."
  exit 1
fi

echo "All checks passed."
