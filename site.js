(function () {
  if (/^\/(?:[a-z-]+\/)?r\/app-store\/$/.test(window.location.pathname)) {
    const platform = new URLSearchParams(window.location.search).get("platform");
    if (platform === "ios" || platform === "mac") {
      window.location.replace(window.location.pathname + platform + "/");
      return;
    }
  }

  function initMobileNav() {
    const header = document.querySelector(".site-header");
    const toggle = document.querySelector(".nav-toggle");
    const nav = document.getElementById("primary-nav");
    if (!(header instanceof HTMLElement) || !(toggle instanceof HTMLButtonElement) || !(nav instanceof HTMLElement)) {
      return;
    }

    const openLabel = toggle.getAttribute("aria-label");
    header.classList.add("has-nav-toggle");

    function setNavOpen(open) {
      header.classList.toggle("is-nav-open", open);
      document.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? toggle.getAttribute("data-close") : openLabel);
    }

    toggle.addEventListener("click", function () {
      setNavOpen(!header.classList.contains("is-nav-open"));
    });

    nav.querySelectorAll("a[href]").forEach(function (node) {
      node.addEventListener("click", function () {
        setNavOpen(false);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && header.classList.contains("is-nav-open")) {
        setNavOpen(false);
        toggle.focus();
      }
    });

    window.matchMedia("(min-width: 981px)").addEventListener("change", function (event) {
      if (event.matches) {
        setNavOpen(false);
      }
    });
  }

  initMobileNav();

  const yearNode = document.getElementById("current-year");
  if (yearNode) {
    yearNode.textContent = String(new Date().getFullYear());
  }

  function markCurrentNavLink() {
    const path = window.location.pathname.replace(/\/$/, "") || "/";
    document.querySelectorAll(".top-nav a[href]").forEach(function (node) {
      if (!(node instanceof HTMLAnchorElement)) {
        return;
      }

      const href = node.getAttribute("href") || "";
      if (!href.startsWith("/") || href.includes("#")) {
        return;
      }

      const linkPath = href.replace(/\/$/, "") || "/";
      if (linkPath === path) {
        node.setAttribute("aria-current", "page");
      }
    });
  }

  markCurrentNavLink();

  const pageName = document.body?.dataset?.pageName || "unknown";
  const debugAnalytics = /(?:^|[?&])debug_analytics=1(?:&|$)/.test(window.location.search);
  const measurementId = window.TIDYTICK_OPT_IN_GA4_ID;
  const prompt = document.getElementById("analytics-choice");
  const settings = document.getElementById("analytics-settings");
  const choiceKey = "tidytick.analytics.v1";
  const lifetime = 180 * 86400;
  let allowed = false;
  let loaded = false;
  let expires = 0;
  let hasView = false;
  let qa = debugAnalytics;

  function readChoice() {
    try {
      const saved = JSON.parse(window.localStorage.getItem(choiceKey));
      if (saved && Number.isFinite(saved.until) && saved.until > Date.now() &&
          ["allow","deny"].includes(saved.choice)) return saved;
    } catch { /* Missing or blocked storage defaults to no collection. */ }
    return null;
  }

  function referral() {
    try {
      const host = new URL(document.referrer).hostname;
      const known = ["chatgpt.com","chat.openai.com","gemini.google.com","perplexity.ai",
        "claude.ai","copilot.microsoft.com","bing.com","duckduckgo.com","tidytick.app",
        "google.com","google.pl","google.de","google.co.uk","google.fr","google.es"];
      const source = known.find(s => host === s || host.endsWith("." + s));
      return source ? "https://" + source + "/" : "";
    } catch { return ""; }
  }

  function stopGoogle() {
    allowed = false;
    window["ga-disable-" + measurementId] = true;
    if (loaded) window.gtag("consent", "update", {analytics_storage:"denied"});
    try {
      for (const name of ["_ga", "_ga_" + measurementId.slice(2)]) {
        const remove = name + "=; Max-Age=0; Path=/; Secure; SameSite=Lax";
        document.cookie = remove;
        document.cookie = remove + "; Domain=tidytick.app";
      }
    } catch { /* Cookies unavailable. */ }
  }

  function startGoogle() {
    if (allowed) return;
    allowed = true;
    window["ga-disable-" + measurementId] = false;
    if (!loaded) {
      window.dataLayer = [];
      window.gtag = function gtag() { window.dataLayer.push(arguments); };
      window.gtag("consent", "default", {analytics_storage:"denied", ad_storage:"denied",
        ad_user_data:"denied", ad_personalization:"denied"});
      window.gtag("consent", "update", {analytics_storage:"granted"});
      // The linked Google tag can configure its destination during initialization.
      // Supply the sanitized defaults before it can emit an automatic view.
      const defaults = {
        send_page_view:false, allow_google_signals:false, allow_ad_personalization_signals:false,
        cookie_domain:"none", cookie_expires:lifetime, cookie_update:false,
        page_location:window.location.origin + prompt.dataset.path, page_referrer:referral(),
        page_title:document.title, app_platform:"web", analytics_environment:qa ? "qa" : "production",
        ...(qa ? {debug_mode:true} : {})
      };
      window.gtag("set", defaults);
      window.gtag("js", new Date());
      window.gtag("config", measurementId, defaults);
      const script = document.createElement("script");
      script.async = true;
      script.referrerPolicy = "no-referrer";
      script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(measurementId);
      document.head.appendChild(script);
      loaded = true;
    } else {
      window.gtag("consent", "update", {analytics_storage:"granted"});
    }
    if (!hasView) {
      hasView = true;
      window.gtag("event", "page_view", eventDefaults());
      trackPageView();
    }
  }

  function initChoice() {
    if (!prompt || !settings || !/^G-[A-Z0-9]+$/.test(measurementId) ||
        window.location.origin !== "https://tidytick.app" || prompt.dataset.path !== window.location.pathname) return;
    try {
      if (debugAnalytics) window.sessionStorage.setItem("tidytick.analytics.qa","1");
      qa = qa || window.sessionStorage.getItem("tidytick.analytics.qa") === "1";
    } catch { /* Keep this page's QA flag. */ }
    const buttons = prompt.querySelectorAll("button[data-choice]");
    function show(open) {
      prompt.hidden = !open;
      settings.setAttribute("aria-expanded", String(open));
    }
    function apply(saved) {
      expires = saved?.until || 0;
      for (const button of buttons) {
        button.setAttribute("aria-pressed", String(button.dataset.choice === saved?.choice));
      }
      show(!saved);
      if (saved?.choice === "allow") startGoogle();
      else stopGoogle();
    }
    settings.hidden = false;
    settings.addEventListener("click", () => {
      show(prompt.hidden);
      if (!prompt.hidden) buttons[0].focus({preventScroll:true});
    });
    for (const button of buttons) {
      button.addEventListener("click", () => {
        const saved = {choice:button.dataset.choice, until:Date.now() + lifetime*1000};
        try { window.localStorage.setItem(choiceKey, JSON.stringify(saved)); }
        catch { /* Choice applies only to this document. */ }
        apply(saved);
        settings.focus({preventScroll:true});
      });
    }
    window.addEventListener("storage", e => {
      if (e.key === choiceKey || e.key === null) apply(readChoice());
    });
    window.addEventListener("pageshow", e => { if (e.persisted) apply(readChoice()); });
    apply(readChoice());
  }

  const events = new Set(["web_page_view","web_nav_clicked","web_app_store_cta_clicked",
    "web_support_cta_clicked","web_support_email_clicked","web_faq_toggled",
    "web_outbound_link_clicked","web_scroll_depth_reached"]);
  const targets = new Set(["ios","mac","can_i_use_without_ai","faq","features","how_it_works",
    "how_to_contact_support","premium_pricing","pricing","privacy","support","support_email",
    "support_page_link","supported_devices","terms","use_cases","where_lists_stored","who_is_tidytick_for","scroll_depth"]);
  const places = new Set(["header","footer","hero","bottom","prelaunch","store_picker","faq","page"]);

  function eventDefaults() {
    return {send_to:measurementId, page_name:pageName, app_platform:"web",
      analytics_environment:qa ? "qa" : "production", ...(qa ? {debug_mode:true} : {})};
  }

  function sendGoogle(eventName, params) {
    if (!allowed || !events.has(eventName)) return;
    if (Date.now() >= expires) { stopGoogle(); return; }
    const fields = eventDefaults();
    if (places.has(params.location)) fields.web_location = params.location;
    if (targets.has(params.label)) fields.web_target = params.label;
    if (typeof params.is_open === "boolean") fields.is_open = params.is_open;
    if ([25,50,75,90].includes(params.depth_percent)) fields.depth_percent = params.depth_percent;
    if (["mailto","external"].includes(params.outbound_type)) fields.outbound_type = params.outbound_type;
    window.gtag("event", eventName, fields);
  }

  function safePushToDataLayer(eventName, params) {
    if (!Array.isArray(window.dataLayer)) {
      return;
    }

    window.dataLayer.push({
      event: eventName,
      ...params
    });
  }

  function safePushToGtag(eventName, params) {
    if (typeof window.gtag !== "function") {
      return;
    }

    window.gtag("event", eventName, params);
  }

  function safePushToPlausible(eventName, params) {
    if (typeof window.plausible !== "function") {
      return;
    }

    window.plausible(eventName, { props: params });
  }

  function track(eventName, customParams) {
    const params = {
      page_name: pageName,
      page_path: window.location.pathname,
      ...customParams
    };

    if (measurementId) {
      sendGoogle(eventName, params);
    } else {
      safePushToDataLayer(eventName, params);
      safePushToGtag(eventName, params);
      safePushToPlausible(eventName, params);
    }

    if (debugAnalytics && events.has(eventName)) {
      // Useful for local QA without a connected analytics vendor.
      console.log("[tidytick-analytics]", eventName);
    }
  }

  function trackPageView() {
    track("web_page_view", {
      page_title: document.title
    });
  }

  function trackDataEvent(element) {
    const eventName = element.dataset.analyticsEvent;
    if (!eventName) {
      return;
    }

    track(eventName, {
      location: element.dataset.analyticsLocation || "unknown",
      label: element.dataset.analyticsLabel || "unknown"
    });
  }

  function attachClickTracking() {
    document.addEventListener("click", function (event) {
      const target = event.target;
      if (!(target instanceof Element)) {
        return;
      }

      const trackedNode = target.closest("[data-analytics-event]");
      const hasExplicitTracking = trackedNode instanceof HTMLElement;
      // A details disclosure reports its final state in the toggle handler.
      if (hasExplicitTracking && trackedNode.tagName !== "DETAILS") {
        trackDataEvent(trackedNode);
      }

      const linkNode = target.closest("a[href]");
      if (!(linkNode instanceof HTMLAnchorElement)) {
        return;
      }

      const href = linkNode.getAttribute("href") || "";
      const isMailto = href.startsWith("mailto:");
      const isExternalHttp = /^https?:\/\//.test(href) && !href.includes(window.location.hostname);

      if ((isMailto || isExternalHttp) && !hasExplicitTracking) {
        track("web_outbound_link_clicked", {
          location: linkNode.dataset.analyticsLocation || "unknown",
          label: linkNode.dataset.analyticsLabel || "unknown",
          outbound_type: isMailto ? "mailto" : "external_http"
        });
      }
    });
  }

  function attachFaqTracking() {
    const detailsNodes = document.querySelectorAll("details[data-analytics-event]");
    detailsNodes.forEach(function (node) {
      node.addEventListener("toggle", function () {
        const eventName = node.dataset.analyticsEvent;
        if (!eventName) {
          return;
        }

        track(eventName, {
          location: "faq",
          label: node.dataset.analyticsLabel || "unknown",
          is_open: node.open
        });
      });
    });
  }

  function attachScrollDepthTracking() {
    const milestones = [25, 50, 75, 90];
    const reached = new Set();

    function evaluateScrollDepth() {
      if (measurementId && !allowed) return;
      const maxScrollable = document.documentElement.scrollHeight - window.innerHeight;
      if (maxScrollable <= 0) {
        return;
      }

      const depth = Math.round((window.scrollY / maxScrollable) * 100);
      milestones.forEach(function (milestone) {
        if (depth >= milestone && !reached.has(milestone)) {
          reached.add(milestone);
          track("web_scroll_depth_reached", {
            location: "page",
            label: "scroll_depth",
            depth_percent: milestone
          });
        }
      });
    }

    window.addEventListener("scroll", evaluateScrollDepth, { passive: true });
  }

  window.tidytickAnalytics = {
    track: track
  };
  window.listiqAnalytics = window.tidytickAnalytics;

  if (measurementId) initChoice();
  else trackPageView();
  attachClickTracking();
  attachFaqTracking();
  attachScrollDepthTracking();
})();

(function () {
  const menu = document.querySelector(".locale-menu");
  if (!menu) return;
  const links = Array.from(menu.querySelectorAll("a[hreflang]"));
  const prompt = document.querySelector(".locale-suggestion");
  const key = "tidytick.language";
  function remember(value) {
    try { window.localStorage.setItem(key, value); } catch { /* Private browsing */ }
  }
  function lookup(tag) {
    const code = tag.toLowerCase();
    const exact = links.find(a => a.hreflang.toLowerCase() === code);
    if (exact) return exact;
    if (/^zh-(tw|hk|mo|hant)\b/.test(code)) return;
    if (/^zh\b/.test(code)) return links.find(a => a.hreflang === "zh-Hans");
    return links.find(a => a.hreflang === code.split("-")[0]);
  }
  links.forEach(a => a.addEventListener("click", () => remember(a.hreflang)));
  document.addEventListener("click", e => {
    if (!menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
  const current = document.documentElement.lang;
  const requested = new URLSearchParams(window.location.search).get("lang");
  const target = requested && lookup(requested);
  if (target && target.hreflang !== current) {
    const url = new URL(window.location.href);
    url.pathname = new URL(target.href).pathname;
    url.searchParams.delete("lang");
    window.location.replace(url.href);
    return;
  }
  if (target || !prompt || current !== "en") return;
  let saved;
  try { saved = window.localStorage.getItem(key); } catch { /* No preference */ }
  const link = saved ? lookup(saved) : (navigator.languages || [navigator.language]).map(lookup).find(Boolean);
  if (!link || link.hreflang === "en") return;
  const suggestion = prompt.querySelector("a");
  suggestion.href = link.href;
  suggestion.lang = link.hreflang;
  suggestion.textContent = link.textContent + " →";
  suggestion.addEventListener("click", () => remember(link.hreflang));
  prompt.querySelector("button").addEventListener("click", () => {
    prompt.hidden = true;
    remember("en");
  });
  prompt.hidden = false;
})();
