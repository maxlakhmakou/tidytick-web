import importlib.util
import json
import subprocess
import tempfile
from html.parser import HTMLParser
from urllib.parse import urlsplit
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
WEBSITE_ROOT = REPO_ROOT
class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.elements = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def values(self, tag, attribute):
        return [attrs[attribute] for name, attrs in self.elements
                if name == tag and attribute in attrs]


class StaticSiteTests(unittest.TestCase):
    def read_text(self, relative_path: str) -> str:
        return (WEBSITE_ROOT / relative_path).read_text(encoding="utf-8")

    def resolve_site_path(self, href: str) -> Path:
        self.assertTrue(href.startswith("/"), f"Expected root-relative path, got {href!r}")
        return WEBSITE_ROOT / href.lstrip("/")

    def test_required_files_exist(self) -> None:
        required = [
            "index.html",
            "styles.css",
            "site.js",
            "analytics-config.js",
            "app-store-config.js",
            "r/app-store/index.html",
            "favicon.svg",
            "favicon-32.png",
            "apple-touch-icon.svg",
            "apple-touch-icon.png",
            "og-image.png",
            "images/hero-checklist.webp",
            "images/hero-checklist-small.webp",
            "images/app-icon-128.png",
            "pricing/index.html",
            "support/index.html",
            "privacy/index.html",
            "terms/index.html",
            "llms.txt",
            "llms-full.txt",
            "agent-facts.json",
            "_headers",
            "robots.txt",
            "sitemap.xml",
        ]
        for relative_path in required:
            with self.subTest(path=relative_path):
                self.assertTrue((WEBSITE_ROOT / relative_path).exists())

    def test_deploy_assets_include_security_headers(self) -> None:
        headers = self.read_text("_headers")
        self.assertIn("X-Content-Type-Options: nosniff", headers)
        self.assertIn("Content-Type: image/svg+xml", headers)
        self.assertNotIn("/images/*", headers, "Image paths must use their own MIME types")

    def test_legal_pages_have_required_disclosures(self) -> None:
        privacy = self.read_text("privacy/index.html")
        terms = self.read_text("terms/index.html")
        pricing = self.read_text("pricing/index.html")
        self.assertRegex(privacy, r"Last updated.*?[A-Z][a-z]+ \d{1,2}, \d{4}")
        self.assertIn("Cloudflare Web Analytics", privacy)
        self.assertIn("August 20, 2026", terms)
        self.assertIn("7011097538", privacy)
        self.assertIn("Maksim Lakhmakou", privacy)
        self.assertIn("7011097538", terms)
        self.assertIn("Your privacy rights", privacy)
        self.assertIn("California privacy rights", privacy)
        self.assertIn("OpenAI", privacy)
        self.assertIn("24 hours before", terms)
        self.assertIn("https://www.apple.com/legal/internet-services/itunes/dev/stdeula/", terms)
        self.assertIn("Subscription information", pricing)
        self.assertIn("24 hours before", pricing)

    def test_all_html_pages_have_social_meta(self) -> None:
        pages = ["index.html", "pricing/index.html", "support/index.html", "privacy/index.html", "terms/index.html"]
        for page in pages:
            content = self.read_text(page)
            with self.subTest(page=page):
                self.assertIn('property="og:image"', content)
                self.assertIn('name="twitter:card"', content)
                self.assertIn("https://tidytick.app/og-image.png", content)

    def test_all_html_pages_have_core_seo_and_analytics_hooks(self) -> None:
        pages = ["index.html", "pricing/index.html", "support/index.html", "privacy/index.html", "terms/index.html"]
        for page in pages:
            content = self.read_text(page)
            with self.subTest(page=page):
                self.assertIn("<link rel=\"canonical\"", content)
                self.assertIn("<script defer src=\"/site.js\"></script>", content)
                self.assertIn("data-page-name=", content)
                self.assertEqual(content.count("<h1"), 1)

    def test_all_html_pages_reference_favicon(self) -> None:
        pages = ["index.html", "pricing/index.html", "support/index.html", "privacy/index.html", "terms/index.html"]
        for page in pages:
            content = self.read_text(page)
            with self.subTest(page=page):
                self.assertIn('href="/favicon-32.png"', content)
                self.assertIn('href="/apple-touch-icon.png"', content)
                self.assertIn('src="/images/app-icon-128.png"', content)

    def test_brand_exports(self):
        for size in (128, 256, 512, 32, 180):
            name = {32: "favicon-32.png", 180: "apple-touch-icon.png"}.get(size, f"images/app-icon-{size}.png")
            data = (REPO_ROOT / name).read_bytes()
            self.assertEqual(data[:8], bytes.fromhex("89504e470d0a1a0a"))
            self.assertEqual([int.from_bytes(data[i:i+4], "big") for i in (16, 20)], [size, size], name)
        for file in ("favicon.svg", "apple-touch-icon.svg", "og-image.svg"):
            svg = ET.parse(REPO_ROOT / file)
            self.assertGreaterEqual(len(svg.findall(".//{http://www.w3.org/2000/svg}path")), 2, file)
            self.assertNotIn("#50b8c6", self.read_text(file).lower())

    def test_worker_publishes_only_the_staged_site(self) -> None:
        import json
        config = json.loads(self.read_text("wrangler.json"))
        self.assertEqual(config["assets"]["directory"], "./dist")
        self.assertEqual(config["name"], "tidytick")
        with tempfile.TemporaryDirectory() as temp:
            dist = Path(temp)
            subprocess.run(
                ["python3", "scripts/build-static-site.py", "--output", str(dist)],
                cwd=REPO_ROOT, check=True,
            )
            self.assertNotIn("tidytick.app", (dist / "_redirects").read_text())
            for forbidden in ("tests", "docs", "scripts", "images/hero-checklist.png", ".git"):
                self.assertFalse((dist / forbidden).exists(), forbidden)

            for page_path in dist.rglob("*.html"):
                page = Page(page_path)
                self.assertTrue(any(tag == "link" and urlsplit(a.get("href", "")).path == "/favicon.svg"
                                    for tag, a in page.elements), page_path)
                for tag, attrs in page.elements:
                    if tag == "img":
                        self.assertTrue(attrs.get("width"), f"{page_path}: image missing width")
                        self.assertTrue(attrs.get("height"), f"{page_path}: image missing height")
                        self.assertIn("alt", attrs)
                    urls = [attrs[key] for key in ("src", "href") if key in attrs]
                    urls.extend(item.strip().split()[0] for item in attrs.get("srcset", "").split(",") if item.strip())
                    for url in urls:
                        parts = urlsplit(url)
                        if parts.scheme or parts.netloc:
                            continue
                        target = dist / parts.path.lstrip("/") if parts.path else page_path
                        if target.is_dir():
                            target = target / "index.html"
                        self.assertTrue(target.is_file(), f"{page_path}: missing {url!r}")
                        if target.suffix == ".html" and parts.fragment:
                            ids = [a["id"] for _, a in Page(target).elements if "id" in a]
                            self.assertIn(parts.fragment, ids, f"{page_path}: invalid fragment {url!r}")

    def test_hero_is_responsive_and_within_transfer_budget(self) -> None:
        page = Page(REPO_ROOT / "index.html")
        hero = next(attrs for tag, attrs in page.elements
                    if tag == "img" and attrs["src"] == "/images/hero-checklist.webp")
        self.assertEqual(hero["fetchpriority"], "high")
        self.assertEqual(hero["loading"], "eager")
        self.assertIn("hero-checklist-small.webp", hero["srcset"])
        for src, budget in (("hero-checklist.webp", 140_000), ("hero-checklist-small.webp", 40_000)):
            data = (REPO_ROOT / "images" / src).read_bytes()
            self.assertEqual(data[8:12], b"WEBP")
            self.assertLess(len(data), budget, src)

    def test_every_marketing_header_links_to_both_stores(self) -> None:
        for name in ("", "pricing", "privacy", "support", "terms"):
            page = Page(REPO_ROOT / name / "index.html")
            links = {attrs["data-analytics-label"]: attrs["href"] for tag, attrs in page.elements
                     if tag == "a" and "data-app-store-link" in attrs
                     and attrs.get("data-analytics-location") == "header"}
            self.assertEqual(links, {"ios": "/r/app-store/ios/", "mac": "/r/app-store/mac/"}, name)
            self.assertNotIn(">Availability<", self.read_text(f"{name}/index.html".lstrip("/")))

    def test_store_redirects_accept_only_official_listings_and_preserve_platform(self) -> None:
        spec = importlib.util.spec_from_file_location("static_build", REPO_ROOT / "scripts/build-static-site.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        def config(ios="", mac=""):
            return f'window.TIDYTICK_APP_STORE_PRODUCT_URL = "{ios}";\nwindow.TIDYTICK_APP_STORE_MAC_URL = "{mac}";'

        ios = "https://apps.apple.com/app/id1234567890"
        mac = "https://apps.apple.com/pl/app/tidytick/id2345678901"
        self.assertEqual(list(builder.store_redirects(config())), [])
        self.assertEqual(list(builder.store_redirects(config(mac=mac))), [f"/r/app-store/mac/ {mac} 302"])
        self.assertEqual(list(builder.store_redirects(config(ios, mac))), [
            f"/r/app-store/ios/ {ios} 302", f"/r/app-store/mac/ {mac} 302",
        ])
        for invalid in ("https://apps.apple.com/us/search?term=TidyTick", "https://example.com/app/id123",
                        "http://apps.apple.com/app/id123"):
            with self.assertRaises(ValueError):
                list(builder.store_redirects(config(ios=invalid)))

    def test_agent_facts_is_valid_json_with_expected_keys(self) -> None:
        payload = json.loads(self.read_text("agent-facts.json"))
        for key in ("name", "website", "platforms", "key_features", "support"):
            with self.subTest(key=key):
                self.assertIn(key, payload)

    def test_all_html_pages_have_accessible_mobile_nav(self) -> None:
        pages = ["index.html", "pricing/index.html", "support/index.html", "privacy/index.html", "terms/index.html"]
        for page in pages:
            content = self.read_text(page)
            with self.subTest(page=page):
                self.assertIn('id="primary-nav"', content)
                self.assertIn('class="nav-toggle"', content)
                self.assertIn('meta name="theme-color"', content)

    def test_sitemap_has_expected_urls(self) -> None:
        content = self.read_text("sitemap.xml")
        expected_urls = [
            "https://tidytick.app/",
            "https://tidytick.app/support/",
            "https://tidytick.app/privacy/",
            "https://tidytick.app/terms/",
            "https://tidytick.app/pricing/",
        ]
        tree = ET.fromstring(content)
        self.assertCountEqual([node.text for node in tree.findall(".//{*}loc")], expected_urls)
        for expected in expected_urls:
            with self.subTest(url=expected):
                self.assertIn(f"<loc>{expected}</loc>", content)

    def test_llms_files_reference_canonical_site(self) -> None:
        llms_text = self.read_text("llms.txt")
        llms_full_text = self.read_text("llms-full.txt")
        self.assertIn("https://tidytick.app/", llms_text)
        self.assertIn("https://tidytick.app/", llms_full_text)

    def test_no_legacy_brand_names_in_site_content(self) -> None:
        forbidden = ["QUICKTICK", "QuickTick", "SmartList", "ListIQ"]
        paths = list((WEBSITE_ROOT / "images").glob("*.svg"))
        paths += [
            WEBSITE_ROOT / "index.html",
            WEBSITE_ROOT / "pricing/index.html",
            WEBSITE_ROOT / "support/index.html",
            WEBSITE_ROOT / "privacy/index.html",
            WEBSITE_ROOT / "terms/index.html",
        ]
        for path in paths:
            content = path.read_text(encoding="utf-8")
            with self.subTest(path=str(path.relative_to(WEBSITE_ROOT))):
                for token in forbidden:
                    self.assertNotIn(token, content)

    def test_no_legacy_app_store_placeholder_remains(self) -> None:
        files = [
            "index.html",
            "pricing/index.html",
            "support/index.html",
            "privacy/index.html",
            "terms/index.html",
            "agent-facts.json",
        ]
        for relative_path in files:
            content = self.read_text(relative_path)
            with self.subTest(path=relative_path):
                self.assertNotIn("id0000000000", content)

    def test_app_store_config_supports_ios_and_mac_urls(self) -> None:
        config = self.read_text("app-store-config.js")
        self.assertIn("TIDYTICK_APP_STORE_PRODUCT_URL", config)
        self.assertIn("TIDYTICK_APP_STORE_MAC_URL", config)
        self.assertNotIn("TIDYTICK_APP_STORE_SEARCH_URL", config)

    def test_pricing_page_states_free_ai_quota(self) -> None:
        pricing = self.read_text("pricing/index.html")
        self.assertIn("A one-time free allowance for AI checklist generation", pricing)
        self.assertNotIn("3 per month", pricing)

    def test_homepage_faq_mentions_premium(self) -> None:
        index = self.read_text("index.html")
        self.assertIn("premium_pricing", index)
        self.assertIn("/pricing/", index)


if __name__ == "__main__":
    unittest.main()
