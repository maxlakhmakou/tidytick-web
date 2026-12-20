import re
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import localize as loc


class LocaleTests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as output:
            subprocess.run([sys.executable, str(ROOT/"scripts/build-static-site.py"),"--output",output],check=True)
            folder=Path(output)
            self.assertEqual(len(list(folder.rglob("index.html"))),176)
            self.assertEqual((folder/"sitemap.xml").read_text().count("<loc>"),128)
            for file in folder.rglob("index.html"):
                html=BeautifulSoup(file.read_text(),"html.parser")
                lang=html.html["lang"]
                prompt = html.select_one("#analytics-choice[hidden]")
                self.assertEqual(prompt["data-path"], "/"+str(file.relative_to(folder))[:-len("index.html")])
                self.assertEqual(prompt.a["href"], loc.path(lang,"privacy"))
                self.assertEqual(len(prompt.select("button[data-choice]")), 2)
                self.assertIsNotNone(html.select_one("#analytics-settings[hidden]"))
                self.assertIsNotNone(html.select_one('script[src^="/analytics-config.js?v="]'))
                self.assertIsNone(html.select_one('script[src*="googletagmanager"]'))
                self.assertEqual(html.html["dir"],"rtl" if lang=="ar" else "ltr")
                for a in html.select("a[href^='/']"):
                    dest=urlsplit(a["href"]).path
                    target=folder/dest.strip("/")
                    if not target.suffix:
                        target=target/"index.html"
                    self.assertTrue(target.is_file(),(file,dest))
                if html.select_one('meta[name=robots][content*=noindex]'):
                    continue
                route=str(file.relative_to(folder))[:-len("index.html")]
                url=loc.ORIGIN+"/"+route
                self.assertEqual(html.select_one("link[rel=canonical]")["href"],url)
                self.assertEqual(html.select_one('meta[property="og:url"]')["content"],url)
                schema=json.loads(html.select_one('script[type="application/ld+json"]').string)
                self.assertEqual(schema["inLanguage"],lang)
                alternates={a["hreflang"]:a["href"] for a in html.select("link[hreflang]")}
                self.assertEqual(alternates[lang],url)
                self.assertEqual(alternates["x-default"],alternates["en"])
                if route not in ("privacy/","terms/"):
                    self.assertEqual(set(alternates),set(loc.LOCALES)|{"x-default"})
                    self.assertEqual(len(html.select(".locale-menu a")),16)
                if route.endswith("ai-languages/"):
                    self.assertGreaterEqual(len(html.select(".language-grid li")),10)
                    self.assertIn("Wi-Fi",html.get_text(),lang)

    def test_guide_content_and_product_facts(self):
        facts = json.loads((ROOT / "agent-facts.json").read_text())
        keys = loc.inventory()
        for lang in loc.LOCALES:
            texts = loc.catalog(lang,keys)
            def page(route):
                return BeautifulSoup(loc.render(route,lang,texts,list(loc.LOCALES),False),"html.parser")
            home = page("")
            data = json.loads(home.select_one('script[type="application/ld+json"]').string)
            self.assertEqual(data["name"],facts["name"])
            self.assertEqual(data["alternateName"],facts["alternateName"])
            self.assertEqual(data["applicationCategory"],facts["category"])
            self.assertEqual(data["operatingSystem"],facts["platforms"])
            self.assertEqual(data["publisher"]["name"],facts["legal_entity"]["name"])
            for url in facts["guides"]:
                route = urlsplit(url).path.strip("/")
                self.assertIsNotNone(home.find("a",href=loc.path(lang,route)))
                guide = page(route)
                schema = json.loads(guide.select_one('script[type="application/ld+json"]').string)
                self.assertEqual(schema["headline"],guide.h1.get_text())
                self.assertEqual(schema["@type"],"Article")
                if route.endswith("packing-list"):
                    self.assertEqual(len(guide.select(".packing li label")),8)
                    self.assertEqual(guide.select_one("[data-reset]").get_text(),texts["Reset List"])
                    self.assertFalse(guide.find("form"))

    def test_legal_review(self):
        for route in ("privacy","terms"):
            self.assertEqual(loc.published_for(route,False),list(loc.LOCALES))
            for lang in list(loc.LOCALES)[1:]:
                html=loc.render(route,lang,loc.catalog(lang,loc.inventory()),loc.published_for(route,True),True)
                self.assertIn('class="original"',html)

    def test_legal_facts_and_links(self):
        months = {
            "ru": ("декабря","августа"), "de": ("Dezember","August"),
            "es": ("diciembre","agosto"), "fr": ("décembre","août"),
            "it": ("dicembre","agosto"), "pl": ("grudnia","sierpnia"),
            "pt": ("dezembro","agosto"), "pt-BR": ("dezembro","agosto"),
            "uk": ("грудня","серпня"), "zh-Hans": ("12月","8月"),
            "ja": ("12月","8月"), "ko": ("12월","8월"),
            "ar": ("ديسمبر","أغسطس"), "tr": ("Aralık","Ağustos"), "hi": ("दिसंबर","अगस्त")
        }
        keys = loc.inventory()
        self.assertEqual(set(months),set(loc.LOCALES)-{"en"})
        for lang,(dec,aug) in months.items():
            texts=loc.catalog(lang,keys)
            for original,part in [("{0} December 20, 2026",dec),("{0} August 20, 2026",aug)]:
                self.assertIn(part,texts[original],lang)
            for route in ["privacy","terms"]:
                original=loc.template(route)
                page=BeautifulSoup(loc.render(route,lang,texts,list(loc.LOCALES),True),"html.parser")
                def external(doc):
                    return sorted(a["href"] for a in doc.select("main a[href]") if a["href"].startswith(("https:","mailto:")))
                self.assertEqual(external(original),external(page),lang)
                self.assertEqual(page.select_one(".original")["href"],"/"+route+"/")
                for name in ["Maksim Lakhmakou","NIP","REGON","7011097538","522601103"]:
                    self.assertIn(name,page.main.get_text(),(lang,route,name))
                for tag in ["h1","h2","li","p","strong"]:
                    self.assertEqual(len(original.main.select(tag)),len(page.main.select(tag))+
                        (3 if tag=="strong" and route=="privacy" else 0),(lang,route,tag))
                for item in original.main.select("li, p"):
                    phrase=" ".join(item.get_text().split())
                    if len(phrase)>110:
                        self.assertNotIn(phrase,page.main.get_text(),(lang,phrase[:30]))
                self.assertNotRegex(page.main.get_text(),r"\{\d+\}")
                for key,val in texts.items():
                    if not key.startswith(("TO THE MAXIMUM","TidyTick is not directed","{0} — Subscriptions automatically","{0} — in-memory","{0} — typically up to","{0} — according to Firebase","You must be able")):
                        continue
                    numbers=lambda s:sorted(re.findall(r"\d+",s))
                    self.assertEqual(numbers(key),numbers(val),(lang,key[:40]))
