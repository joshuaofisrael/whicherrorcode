/* Cookie banner, GA4 loader, and Cloudflare beacon gate.
   Consent Mode v2 defaults are set in the page head (all denied).
   This file requests gtag and the CF beacon only after the visitor accepts.
   GPC / Sec-GPC is treated as Reject. page_location is stripped of query strings. */
(function () {
  var tag = document.querySelector("script[data-ga4-loader]");
  if (!tag || typeof window.gtag !== "function") return;
  var id = tag.getAttribute("data-ga4-id") || "";
  var srcBase = tag.getAttribute("data-ga4-src") || "https://www.googletagmanager.com/gtag/js";
  var cfToken = tag.getAttribute("data-cf-beacon-token") || "";
  var key = "wec-consent";
  var banner = document.getElementById("cookie-banner");
  var loaded = false;
  var cfLoaded = false;

  function gpcOn() {
    try {
      if (navigator.globalPrivacyControl === true) return true;
    } catch (e) {}
    return false;
  }

  function read() {
    try { return localStorage.getItem(key) || ""; } catch (e) { return ""; }
  }
  function write(value) {
    try { localStorage.setItem(key, value); } catch (e) {}
  }
  function show(moveFocus) {
    if (!banner) return;
    banner.hidden = false;
    if (!moveFocus) return;
    var accept = document.getElementById("cookie-accept");
    if (accept) accept.focus();
  }
  function hide() {
    if (banner) banner.hidden = true;
  }
  function consent(analytics) {
    window.gtag("consent", "update", {
      analytics_storage: analytics,
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied"
    });
  }
  function cleanLocation() {
    try {
      return location.origin + location.pathname;
    } catch (e) {
      return undefined;
    }
  }
  function loadCf() {
    if (!cfToken || cfLoaded) return;
    cfLoaded = true;
    var script = document.createElement("script");
    script.defer = true;
    script.src = "https://static.cloudflareinsights.com/beacon.min.js";
    script.setAttribute("data-cf-beacon", JSON.stringify({ token: cfToken }));
    document.body.appendChild(script);
  }
  function load() {
    if (!id || loaded) return;
    loaded = true;
    consent("granted");
    var script = document.createElement("script");
    script.async = true;
    script.src = srcBase + "?id=" + encodeURIComponent(id);
    document.head.appendChild(script);
    window.gtag("js", new Date());
    var cfg = { anonymize_ip: true };
    var loc = cleanLocation();
    if (loc) cfg.page_location = loc;
    window.gtag("config", id, cfg);
    loadCf();
  }
  function reject() {
    write("rejected");
    hide();
    consent("denied");
  }
  function accept() {
    write("accepted");
    hide();
    load();
  }

  if (gpcOn()) {
    reject();
  } else {
    var saved = read();
    if (saved === "accepted") {
      hide();
      load();
    } else if (saved === "rejected") {
      hide();
      consent("denied");
    } else {
      show(false);
    }
  }

  var acceptBtn = document.getElementById("cookie-accept");
  var rejectBtn = document.getElementById("cookie-reject");
  if (acceptBtn) acceptBtn.addEventListener("click", function () {
    if (gpcOn()) { reject(); return; }
    accept();
  });
  if (rejectBtn) rejectBtn.addEventListener("click", reject);
  var settings = document.getElementById("cookie-settings");
  if (settings) settings.addEventListener("click", function (event) {
    event.preventDefault();
    show(true);
  });
})();
