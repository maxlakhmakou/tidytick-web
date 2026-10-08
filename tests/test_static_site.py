import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
WEBSITE_ROOT = REPO_ROOT
IMG_SRC_PATTERN = re.compile(r'<img[^>]+src="([^"]+)"')
ICON_HREF_PATTERN = re.compile(r'<link[^>]+rel="(?:icon|apple-touch-icon)"[^>]+href="([^"]+)"')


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
            "og-image.svg",
            "images/hero-checklist.svg",
            "images/highlight-ai.svg",
            "images/highlight-templates.svg",
            "images/highlight-manual.svg",
            "images/highlight-reminders.svg",
            "images/highlight-widgets.svg",
            "images/highlight-local.svg",
            "images/step-describe.svg",
            "images/step-refine.svg",
            "images/step-execute.svg",
            "images/usecase-moving.svg",
            "images/usecase-travel.svg",
            "images/usecase-events.svg",
            "images/usecase-home.svg",
            "images/usecase-school.svg",
            "images/usecase-projects.svg",
            "images/cta-download.svg",
            "images/app-icon-128.png",
            "images/app-icon-256.png",
            "pricing/index.html",
            "support/index.html",
            "privacy/index.html",
            "terms/index.html",
            "llms.txt",
            "llms-full.txt",
            "agent-facts.json",
            "_redirects",
            "_headers",
            "robots.txt",
            "sitemap.xml",
        ]
        for relative_path in required:
            with self.subTest(path=relative_path):
                self.assertTrue((WEBSITE_ROOT / relative_path).exists())

    def test_deploy_assets_include_redirects_and_security_headers(self) -> None:
        redirects = self.read_text("_redirects")
        headers = self.read_text("_headers")
        self.assertIn("https://tidytick.app/:splat", redirects)
        self.assertIn("www.tidytick.app", redirects)
        self.assertIn("X-Content-Type-Options: nosniff", headers)
        self.assertIn("Content-Type: image/svg+xml", headers)

    def test_legal_pages_have_required_disclosures(self) -> None:
        privacy = self.read_text("privacy/index.html")
        terms = self.read_text("terms/index.html")
        pricing = self.read_text("pricing/index.html")
        self.assertIn("August 20, 2026", privacy)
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
                self.assertIn("https://tidytick.app/og-image.svg", content)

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

    def test_index_referenced_images_exist(self) -> None:
        content = self.read_text("index.html")
        image_paths = IMG_SRC_PATTERN.findall(content)
        self.assertGreaterEqual(len(image_paths), 16)
        for href in image_paths:
            with self.subTest(href=href):
                path = self.resolve_site_path(href)
                self.assertTrue(path.exists())
                if path.suffix.lower() == ".svg":
                    ET.parse(path)

    def test_all_svg_assets_are_valid_xml(self) -> None:
        images_dir = WEBSITE_ROOT / "images"
        svg_files = sorted(images_dir.glob("*.svg"))
        self.assertGreaterEqual(len(svg_files), 16)
        for path in svg_files:
            with self.subTest(path=path.name):
                ET.parse(path)
                text = path.read_text(encoding="utf-8")
                self.assertTrue(text.lstrip().startswith("<svg") or text.lstrip().startswith("<?xml"))

    def test_netlify_publish_config_matches_site_root(self) -> None:
        netlify_toml = (REPO_ROOT / "netlify.toml").read_text(encoding="utf-8")
        self.assertIn('publish = "."', netlify_toml)
        self.assertNotIn('base = "website"', netlify_toml)
        self.assertNotIn('publish = "website"', netlify_toml)

    def test_index_has_visual_highlights_and_trackable_elements(self) -> None:
        content = self.read_text("index.html")
        self.assertIn("\"@type\": [\"SoftwareApplication\", \"MobileApplication\"]", content)
        self.assertIn("\"@type\": \"FAQPage\"", content)
        self.assertIn("/images/hero-checklist.svg", content)
        self.assertIn("/images/highlight-ai.svg", content)
        self.assertIn("/images/highlight-manual.svg", content)
        self.assertIn("/images/usecase-moving.svg", content)
        self.assertIn("/images/app-icon-128.png", content)
        self.assertIn("/images/cta-download.svg", content)
        self.assertIn("highlight-row", content)
        self.assertIn("card-visual", content)
        self.assertGreaterEqual(content.count("data-analytics-event="), 8)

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
            WEBSITE_ROOT / "og-image.svg",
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
        self.assertIn("TIDYTICK_APP_STORE_SEARCH_URL", config)

    def test_site_js_exposes_platform_aware_resolver(self) -> None:
        site_js = self.read_text("site.js")
        self.assertIn("tidytickResolveAppStoreURL", site_js)
        self.assertIn("TIDYTICK_APP_STORE_MAC_URL", site_js)
        self.assertIn("appStorePlatform", site_js)

    def test_pricing_page_states_free_ai_quota(self) -> None:
        pricing = self.read_text("pricing/index.html")
        self.assertIn("3 per month", pricing)

    def test_homepage_faq_mentions_premium(self) -> None:
        index = self.read_text("index.html")
        self.assertIn("premium_pricing", index)
        self.assertIn("/pricing/", index)


if __name__ == "__main__":
    unittest.main()
