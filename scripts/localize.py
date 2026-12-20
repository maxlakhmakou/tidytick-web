"""Shared catalog for TidyTick's static pages."""
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Comment, Doctype

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://tidytick.app"
LOCALES = {"en":"English","ru":"Русский","de":"Deutsch","es":"Español","fr":"Français",
           "it":"Italiano","pl":"Polski","pt":"Português (Portugal)","pt-BR":"Português (Brasil)",
           "uk":"Українська","zh-Hans":"简体中文","ja":"日本語","ko":"한국어","ar":"العربية",
           "tr":"Türkçe","hi":"हिन्दी"}
ROUTES = ("", "pricing", "support", "ai-languages", "privacy", "terms",
          "guides/weekend-packing-list", "guides/reusable-checklist-iphone",
          "r/app-store", "r/app-store/ios", "r/app-store/mac")
COPY = ["Language","Close navigation menu","View in English","Dismiss",
        "This translation is for reference. Read the English original.",
        "On-device AI languages",
        "Analytics settings",
        "Allow Google Analytics cookies to measure page views, clicks and scrolling? You can change your choice at any time.",
        "Decline", "Allow"]
KEEP = {"TidyTick", "Tidy Tick", "iPhone & iPad", "Mac App Store", "iCloud Drive",
        "Apple Intelligence", "Premium", "Apple", "OpenAI", "Adapty", "Cloudflare",
        "REGON:", "AI", "iOS", "macOS", "Markdown", "TidyTick Premium", "App Store"}

def translate_page(soup, tr):
    # Localize prose as full sentences. Numbered slots preserve links and inline controls.
    def translate(s):
        text = " ".join(s.split())
        if not re.search("[a-zA-Z]", text) or text in KEEP or re.fullmatch(r"[^ ]+(?:\.com|\.app|\.pl)(?:/\S*)?", text):
            return text
        return tr(text)

    for el in soup.select("[aria-label], [alt], [title], [placeholder], meta[content]"):
        for attr in ("aria-label", "alt", "title", "content", "placeholder"):
            if not el.has_attr(attr):
                continue
            if attr == "content" and el.get("name", el.get("property")) not in (
                "description", "og:title", "og:description", "og:image:alt", "twitter:title", "twitter:description", "twitter:image:alt"
            ):
                continue
            el[attr] = translate(el[attr])
    for script in soup.select('script[type="application/ld+json"]'):
        data = json.loads(script.string)
        data["description"] = translate(data["description"])
        data["featureList"] = [translate(text) for text in data["featureList"]]
        script.string = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    # Negation must travel with the verb in a complete sentence.
    for el in soup.select("li > strong"):
        if el.get_text()=="not":
            el.unwrap()
    for el in reversed(soup.find_all(True)):
        if el.name == "span" and el.parent.name == "h1":
            continue
        if el.name in ("script","style","code","html","head","body","svg") or not el.contents:
            continue
        if el.name == "h1" and el.span:
            el.span.unwrap()
            el.smooth()
        parts = el.contents[:]
        if any(isinstance(c,Comment) or (not isinstance(c,NavigableString) and
                c.name not in ("a","strong","em","code","span","br","b")) for c in parts):
            continue
        if not any(isinstance(c,NavigableString) and re.search("[a-zA-Z]",c) for c in parts):
            continue
        slots = []
        text = ""
        for part in parts:
            if isinstance(part,NavigableString):
                text += str(part)
            else:
                text += "{%s}" % len(slots)
                slots.append(part)
        value = translate(text)
        el.clear()
        for chunk in re.split(r"(\{\d+\})", value):
            if chunk:
                el.append(slots[int(chunk[1:-1])] if re.fullmatch(r"\{\d+\}",chunk) else chunk)

def template(route):
    return BeautifulSoup((ROOT/route/"index.html").read_text(encoding="utf-8"),"html.parser")

def inventory():
    keys = {s:s for s in COPY}
    for route in ROUTES:
        translate_page(template(route),lambda text: keys.setdefault(text,text))
    return list(keys)

def path(lang, route):
    return "/" + "".join(segment + "/" for segment in
                         ("" if lang == "en" else lang.lower(), route) if segment)


def placeholders(text):
    return sorted(re.findall(r"\{\d+\}", text))


def catalog(lang, keys):
    if lang == "en":
        return {key:key for key in keys}
    file = ROOT/"locales"/(lang+".json")
    values = json.loads(file.read_text(encoding="utf-8"))
    if set(keys) != set(values):
        raise ValueError(f"{lang}: changed or missing keys {set(keys)^set(values)}")
    for key,value in values.items():
        if (not isinstance(value,str) or not value.strip() or "\ufffd" in value or placeholders(key) != placeholders(value)
                or re.search(r"[{}]", re.sub(r"\{\d+\}", "", value))):
            raise ValueError(f"{lang}: invalid translation for {key}")
    return values


def render(route, lang, texts, published, preview):
    soup = template(route)
    tr = texts.__getitem__
    if lang != "en":
        translate_page(soup,tr)
    soup.html["lang"] = lang
    soup.html["dir"] = "rtl" if lang == "ar" else "ltr"
    url = ORIGIN + path(lang,route)
    def tag(element, **attrs):
        return soup.new_tag(element, attrs=attrs)
    def meta(prop,value):
        if not soup.find("meta",property=prop):
            soup.head.append(tag("meta", property=prop,content=value))
    if not route.startswith("r/"):
        soup.find("link",rel="canonical")["href"] = url
        soup.find("meta",property="og:url")["content"] = url
        og = {"en":"en_US","de":"de_DE","ru":"ru_RU","fr":"fr_FR","es":"es_ES","pt":"pt_PT",
              "pt-BR":"pt_BR","pl":"pl_PL","it":"it_IT","zh-Hans":"zh_CN","ja":"ja_JP",
              "ko":"ko_KR","uk":"uk_UA","ar":"ar_SA","hi":"hi_IN","tr":"tr_TR"}
        meta("og:locale",og[lang])
        for alt in [*published, "x-default"]:
            target = "en" if alt=="x-default" else alt
            soup.head.append(tag("link",rel="alternate",hreflang=alt,href=ORIGIN+path(target,route)))
        script = soup.select_one('script[type="application/ld+json"]')
        if not script:
            script=tag("script",type="application/ld+json")
            soup.head.append(script)
            data={"@context":"https://schema.org","@type":"WebPage","name":soup.title.get_text(),
                  "description":soup.find("meta",attrs={"name":"description"})["content"]}
        else:
            data=json.loads(script.string)
        if route.startswith("guides/"):
            data.update({"@type": "Article", "headline": soup.h1.get_text(),
                         "author": {"@type": "Organization", "name": "Tidy Tick", "url": ORIGIN + "/"},
                         "dateModified": soup.time["datetime"]})
        if route not in ("privacy", "terms"):
            for field in ("description", "name"):
                data[field] = data[field].replace("TidyTick", "Tidy Tick")
        data.update(url=url,inLanguage=lang)
        script.string=json.dumps(data,ensure_ascii=False).replace("<",r"\u003c")
    for anchor in soup.select("a[href]"):
        raw=anchor["href"]
        parts=raw.split("#",1)
        if parts[0].startswith("/") and parts[0].strip("/") in ROUTES:
            dest=parts[0].strip("/")
            target=lang if lang in published_for(dest, preview) else "en"
            anchor["href"]=path(target,dest)+("#"+parts[1] if len(parts)>1 else "")
    toggle=soup.select_one(".nav-toggle")
    if toggle:
        toggle["data-close"]=tr("Close navigation menu")
    picker=tag("details", **{"class":"locale-menu"})
    button=tag("summary", **{"aria-label":tr("Language")+" · "+LOCALES[lang]})
    button.string="◎ "+lang.split("-")[0].upper()
    picker.append(button)
    panel=tag("div", **{"class":"locale-panel"})
    for alt in published:
        a=tag("a",href=path(alt,route),hreflang=alt,lang=alt,dir="auto")
        a.string=LOCALES[alt]
        if alt==lang:
            a["aria-current"]="page"
        panel.append(a)
    picker.append(panel)
    if len(published)>1:
        if soup.header:
            soup.select_one(".site-header .container").append(picker)
        else:
            soup.main.div.insert(0,picker)
    if lang=="en" and len(published)>1:
        prompt=tag("aside",hidden="",**{"class":"locale-suggestion"})
        link=tag("a",href="#")
        prompt.append(link)
        dismiss=tag("button",type="button",**{"aria-label":tr("Dismiss")})
        dismiss.string="×"
        prompt.append(dismiss)
        (soup.header or soup.main).insert_before(prompt)
    if preview:
        soup.head.append(tag("meta",name="robots",content="noindex"))
    if route in ("privacy","terms") and lang!="en":
        original=tag("a",href=path("en",route),hreflang="en",**{"class":"original"})
        original.string=tr(COPY[4])
        soup.h1.insert_after(original)
    if route.startswith("guides/") and not str(soup.time.previous_sibling).endswith(" "):
        soup.time.insert_before(" ")
    if route=="support":
        assert soup.select_one('a[href$="/ai-languages/"]')
    if route=="ai-languages":
        soup.blockquote.string="Make a packing list for a weekend in London."
        soup.select_one(".source-status")["hidden"]=""
        for name in json.loads((ROOT/"ai-languages/fallback.json").read_text()):
            li=tag("li",lang="en")
            li.string=name
            soup.select_one(".language-grid").append(li)
    if soup.footer and route!="ai-languages":
        nav=soup.footer.find("nav")
        if nav:
            link=tag("a",href=path(lang,"ai-languages"))
            link.string=tr(COPY[5])
            nav.append(link)
    settings=tag("button", type="button", id="analytics-settings", hidden="",
                 **{"aria-controls":"analytics-choice","aria-expanded":"false"})
    settings.string=tr("Analytics settings")
    (soup.select_one("footer nav") or soup.footer or soup.main).append(settings)
    prompt=tag("aside", id="analytics-choice", hidden="", **{"aria-label":tr("Analytics settings"),
               "data-path":path(lang,route)})
    message=tag("p")
    message.string=tr("Allow Google Analytics cookies to measure page views, clicks and scrolling? You can change your choice at any time.")
    privacy=tag("a", href=path(lang,"privacy"))
    privacy.string=tr("Privacy")
    message.extend([" ",privacy])
    actions=tag("div")
    for action, label in [("deny","Decline"), ("allow","Allow")]:
        button=tag("button", type="button", **{"data-choice":action})
        button.string=tr(label)
        actions.append(button)
    prompt.extend([message,actions])
    soup.body.append(prompt)
    # Match the app display name in marketing copy, keeping URLs, protocol
    # values, legal documents and the machine-readable alias intact.
    if route not in ("privacy", "terms"):
        for node in list(soup.find_all(string=lambda value: value and "TidyTick" in value)):
            if node.parent.name not in ("script", "code", "style"):
                node.replace_with(node.replace("TidyTick", "Tidy Tick"))
        for node in soup.select("[aria-label], [alt], meta[content]"):
            for attr in ("aria-label", "alt", "content"):
                if node.has_attr(attr):
                    node[attr] = node[attr].replace("TidyTick", "Tidy Tick")
    return str(soup)


def published_for(route, preview):
    return list(LOCALES)


def generate(destination, versions, rules, preview=False):
    keys=inventory()
    catalogs={lang:catalog(lang,keys) for lang in LOCALES}
    urls=[]
    for route in ROUTES:
        published=published_for(route, preview)
        for lang in published:
            page=render(route,lang,catalogs[lang],published,preview)
            if 'data-release-pending' in page and rules:
                soup = BeautifulSoup(page, "html.parser")
                if route.startswith("guides/") and any(rule.startswith("/r/app-store/ios/ ") for rule in rules):
                    cta = soup.select_one("[data-release-pending]")
                    cta.string = catalogs[lang]["App Store for iPhone and iPad"]
                    del cta["data-release-pending"]
                elif route == "":
                    soup.select_one("[data-release-pending]").decompose()
                page = str(soup)
            for file, version in versions.items():
                page=page.replace(f'"/{file}"', f'"/{file}?v={version}"')
            target=destination/path(lang,route).strip("/")/"index.html"
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(page,encoding="utf-8")
            if not route.startswith("r/"):
                urls.append(ORIGIN+path(lang,route))
    for rule in rules:
        for lang in list(LOCALES)[1:]:
            yield f"/{lang.lower()}{rule}"
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap.extend(f"  <url><loc>{url}</loc></url>" for url in urls)
    (destination/"sitemap.xml").write_text("\n".join(sitemap+["</urlset>",""]),encoding="utf-8")
