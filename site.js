(function () {
  if (/^\/(?:[a-z-]+\/)?r\/app-store\/$/.test(window.location.pathname)) {
    const platform = new URLSearchParams(window.location.search).get("platform");
    if (platform === "ios" || platform === "mac") {
      window.location.replace(window.location.pathname + platform + "/");
      return;
    }
  }

  (function initGA4() {
    const measurementId = window.TIDYTICK_GA4_ID;
    if (!measurementId) {
      return;
    }

    const script = document.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(measurementId);
    document.head.appendChild(script);

    window.dataLayer = window.dataLayer || [];
    window.gtag = function gtag() {
      window.dataLayer.push(arguments);
    };
    window.gtag("js", new Date());
    window.gtag("config", measurementId, { send_page_view: false });
  })();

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
  const debugAnalytics = window.location.search.includes("debug_analytics=1");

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

    safePushToDataLayer(eventName, params);
    safePushToGtag(eventName, params);
    safePushToPlausible(eventName, params);

    if (debugAnalytics) {
      // Useful for local QA without a connected analytics vendor.
      console.log("[tidytick-analytics]", eventName, params);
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
  window.tidytickAnalytics = window.tidytickAnalytics;
  window.listiqAnalytics = window.tidytickAnalytics;

  trackPageView();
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
