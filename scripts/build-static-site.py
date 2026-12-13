#!/usr/bin/env python3
"""Stage only the files served by the TidyTick website."""

import argparse
import hashlib
import re
from pathlib import Path
from shutil import copy2, rmtree
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
PUBLISH = ROOT / "dist"
PAGES = ("index.html", "pricing/index.html", "privacy/index.html",
         "support/index.html", "terms/index.html", "r/app-store/index.html",
         "r/app-store/ios/index.html", "r/app-store/mac/index.html")
PUBLIC_FILES = (
    *PAGES,
    "_headers", "styles.css", "site.js", "analytics-config.js",
    "favicon-32.png", "apple-touch-icon.png", "og-image.png",
    "sitemap.xml", "robots.txt", "llms.txt", "llms-full.txt", "agent-facts.json",
    "images/app-icon-128.png", "images/app-icon-256.png", "images/app-icon-512.png",
    "favicon.svg", "apple-touch-icon.svg", "og-image.svg",
)


STORE_CONFIG_KEYS = {
    "ios": "TIDYTICK_APP_STORE_PRODUCT_URL",
    "mac": "TIDYTICK_APP_STORE_MAC_URL",
}


def store_redirects(config):
    for platform, key in STORE_CONFIG_KEYS.items():
        match = re.search(rf'^window\.{key} = "([^"\n]*)";$', config, re.MULTILINE)
        if not match:
            raise ValueError(f"Missing App Store URL setting: {key}")
        url = match[1]
        if not url:
            continue
        parts = urlsplit(url)
        if (
            re.search(r"[\s\\]", url)
            or parts.scheme != "https"
            or parts.netloc != "apps.apple.com"
            or not re.fullmatch(r"/(?:[a-z]{2}/)?app/(?:[^/]+/)?id[0-9]+/?", parts.path)
        ):
            raise ValueError(f"{key} must point to an Apple App Store product")
        yield f"/r/app-store/{platform}/ {url} 302"


def build(destination):
    versions = {
        file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest()[:12]
        for file in ("styles.css", "site.js", "favicon.svg", "favicon-32.png",
                     "apple-touch-icon.png", "images/app-icon-128.png")
    }
    files = [ROOT / path for path in PUBLIC_FILES]
    files.extend(sorted((ROOT / "images").glob("*.webp")))
    for path in files:
        target = destination / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".html":
            html = path.read_text(encoding="utf-8")
            for file, version in versions.items():
                html = html.replace(f'"/{file}"', f'"/{file}?v={version}"')
            target.write_text(html, encoding="utf-8")
        else:
            copy2(path, target)
    rules = list(store_redirects((ROOT / "app-store-config.js").read_text()))
    (destination / "_redirects").write_text(
        "\n".join(rules) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    if output := parser.parse_args().output:
        build(output)
    else:
        if PUBLISH.exists():
            rmtree(PUBLISH)
        build(PUBLISH)
