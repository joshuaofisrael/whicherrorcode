/* Cookie banner for Google Analytics 4.
   gtag.js is loaded from the page head (Consent Mode v2, advanced).
   This file stores the visitor choice and updates analytics_storage.
   Ad storage, ad user data, and ad personalization stay denied. */
(function () {
  if (typeof window.gtag !== "function") return;
  var key = "wec-consent";
  var banner = document.getElementById("cookie-banner");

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
  function update(analytics) {
    window.gtag("consent", "update", { analytics_storage: analytics });
  }
  var saved = read();
  if (saved === "accepted" || saved === "rejected") {
    hide();
  } else {
    show(false);
  }
  var acceptBtn = document.getElementById("cookie-accept");
  var rejectBtn = document.getElementById("cookie-reject");
  if (acceptBtn) acceptBtn.addEventListener("click", function () {
    write("accepted");
    hide();
    update("granted");
  });
  if (rejectBtn) rejectBtn.addEventListener("click", function () {
    write("rejected");
    hide();
    update("denied");
  });
  var settings = document.getElementById("cookie-settings");
  if (settings) settings.addEventListener("click", function (event) {
    event.preventDefault();
    show(true);
  });
})();
