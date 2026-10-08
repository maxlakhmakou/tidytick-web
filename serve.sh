#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
echo "Serving TidyTick site at http://127.0.0.1:8080/"
echo "Press Ctrl+C to stop."
python3 -m http.server 8080
