#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
python3 scripts/build-static-site.py
echo "Serving TidyTick site at http://127.0.0.1:8080/"
exec python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
