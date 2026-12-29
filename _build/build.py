#!/usr/bin/env python3
"""Which Error Code static site builder. Run from the repo root.

  python3 _build/build.py            # pre launch: noindex on every page, root paths, CNAME
  python3 _build/build.py --launch   # domain live: indexable, Cloudflare beacon, GA4 after consent

NOINDEX is the single pre launch flag. Paths are always root relative.
Canonicals always use https://whicherrorcode.com/.
GA4_ID stays an empty string until the owner pastes a G-XXXXXXXXXX measurement id.
check.py --launch fails while that constant is empty.
"""
import os, sys, json, html, re, zlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from codes import BRANDS, APPLS, GROUPS
from filters import FILTERS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = "--launch" in sys.argv
NOINDEX = not LAUNCH
BASE = "https://whicherrorcode.com/"
BRAND = "Which Error Code"
TODAY = "2026-11-16"
TODAY_H = "16 Nov 2026"
# TODAY2 is the date of the 18 Nov 2026 update (new GE oven coverage). Only pages whose
# content changed that day use it; everything else keeps the original TODAY/TODAY_H so an
# unrelated rebuild does not manufacture freshness on pages nothing happened to.
TODAY2 = "2026-11-18"
TODAY2_H = "18 Nov 2026"
# TODAY3 is the date of the 19 Nov 2026 update (AdSense readiness + safety refresh + LG oven).
# Only pages whose content changed that day use it; unrelated rebuilds must not manufacture freshness.
TODAY3 = "2026-11-19"
TODAY3_H = "19 Nov 2026"
# TODAY4 is the 20 Nov 2026 washer-hub refresh. Only that page uses it.
TODAY4 = "2026-11-20"
TODAY4_H = "20 Nov 2026"
TODAY5 = "2026-11-21"
TODAY5_H = "21 Nov 2026"
# TODAY6 is the 29 Dec 2026 quality pass: reread sources, deepen thin hubs, add drain guides.
TODAY6 = "2026-12-29"
TODAY6_H = "29 Dec 2026"
INDEXNOW_KEY = "e5e7fc4f0a0e96a11d330aa8cf3cba1c"
CF_BEACON_TOKEN = "eac63f2b5dbc4539a2d95249baab6472"
FORM_ENDPOINT = "https://formsubmit.co/joshuaofisrael@gmail.com"
CONTACT_EMAIL = "joshuaofisrael@gmail.com"
# Public GA4 measurement id. Empty until the owner pastes G-XXXXXXXXXX. Not a secret.
GA4_ID = "G-MNR4EL37WN"
# AdSense publisher id. Head script + meta only; no ad units until approval.
ADSENSE_CLIENT = "ca-pub-5681559774142917"
LEGAL_LINE = "Which Error Code is a trade name of Joshua Israel Ventures LLC, a Florida limited liability company."
E = html.escape
PAGES = []

BNAME = dict(BRANDS)
ANAME = {a: n for a, n, _ in APPLS}
APLUR = {a: p for a, _, p in APPLS}

LOGO = '<svg width="34" height="34" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect width="64" height="64" rx="14" fill="#0b3954"/><rect x="14" y="14" width="36" height="28" rx="4" fill="#e6f4f1"/><path d="M18 38 V26 h6 l4 8 4-8 h6 v12 h-4 V30 l-4 8 h-4 l-4-8 v8z" fill="#087e8b"/><rect x="14" y="46" width="36" height="6" rx="3" fill="#ffb347"/></svg>'
NAV = [("/", "Home"), ("/codes/", "Error codes"), ("/filters/", "Water filters"), ("/guides/safety/", "Safety"), ("/contact/", "Contact")]

def url(path):
    return BASE + path.lstrip("/")

def clip(d, n=155):
    d = " ".join(d.split())
    if len(d) <= n:
        return d
    c = d[: n - 1]
    i = c.rfind(". ")
    if i > 80:
        return c[: i + 1]
    sp = c.rfind(" ")
    return (c[:sp] if sp > 80 else c).rstrip(",;:") + "."

def write(path, content):
    fp = os.path.join(ROOT, path.lstrip("/"))
    if path.endswith("/"):
        fp = os.path.join(fp, "index.html")
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8") as f:
        f.write(content)

def link(pair):
    return f'<a href="{pair[1]}" rel="nofollow noopener" target="_blank">{E(pair[0])}</a>'

def crumbs_for(items):
    return items

# AdSense low-value-content fix (20 Nov 2026): paths listed in _build/thin-noindex.txt
# get noindex,follow and stay out of the sitemap until they have real unique substance.
_THIN_NOINDEX = set()
try:
    import os as _os
    with open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "thin-noindex.txt"), encoding="utf-8") as _fh:
        _THIN_NOINDEX = {l.strip().strip("/") for l in _fh if l.strip() and not l.startswith("#")}
except FileNotFoundError:
    pass


def _is_thin(path):
    return str(path).strip("/") in _THIN_NOINDEX


def page(path, title, desc, body, jsonld=None, crumbs=None, noindex=False, robots_extra=False, lastmod=None):
    if _is_thin(path):
        noindex = True
    desc = clip(desc)
    canon = url(path if path != "/404.html" else "/")
    if path == "/404.html":
        canon = url("/404.html")
    force_no = noindex or NOINDEX
    # Real pages stay in the sitemap. The noindex flag is separate and flips at launch.
    # 404 and other utility pages pass noindex=True and stay out.
    if path != "/404.html" and not noindex:
        PAGES.append((path, lastmod or TODAY))
    blocks = jsonld if isinstance(jsonld, list) else ([jsonld] if jsonld else [])
    og_type = "article" if any(isinstance(x, dict) and x.get("@type") == "Article" for x in blocks) else "website"
    ld = []
    if path == "/":
        ld.append({"@context": "https://schema.org", "@type": "WebSite", "name": BRAND, "url": BASE,
                   "description": "Home appliance error codes and refrigerator water filter numbers, cited to the manufacturer.",
                   "publisher": {"@type": "Organization", "name": BRAND, "url": BASE, "logo": url("/logo.png")}})
        ld.append({"@context": "https://schema.org", "@type": "Organization", "name": BRAND, "url": BASE,
                   "logo": url("/logo.png")})
    if crumbs:
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": url(p)} for i, (p, n) in enumerate(crumbs)]})
    ld += blocks
    ldh = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    nav = "".join(f'<a href="{p}"' + (' aria-current="page"' if p == path else "") + f'>{n}</a>' for p, n in NAV)
    bc = ""
    if crumbs:
        bc = '<nav class="crumbs" aria-label="Breadcrumb"><ol>' + "".join(
            (f'<li><a href="{p}">{E(n)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{E(n)}</li>')
            for i, (p, n) in enumerate(crumbs)) + "</ol></nav>"
    robots = "noindex, follow" if force_no else "index, follow, max-image-preview:large"
    if LAUNCH:
        beacon = (f"<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{\"token\": \"{CF_BEACON_TOKEN}\"}}'></script><!-- End Cloudflare Web Analytics -->")
        # Consent Mode v2 defaults are denied. consent.js requests gtag only after Accept.
        ga4 = (
            "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
            "gtag('consent','default',{'ad_storage':'denied','ad_user_data':'denied','ad_personalization':'denied','analytics_storage':'denied','wait_for_update':500});</script>"
            f'<script src="/assets/consent.js?v=1" defer data-ga4-loader="1" data-ga4-id="{E(GA4_ID)}" data-ga4-src="https://www.googletagmanager.com/gtag/js"></script>'
        )
        # Publisher verification only: client script + account meta, no ad units on the page.
        adsense = ""  # AdSense detached 21 Nov 2026 until the account is approved (see seo-central/site-seo-rules.md). Do not re-add.
        banner = (
            '<div id="cookie-banner" class="cookie-banner" role="region" aria-label="Cookie choices" hidden>'
            '<p>Google Analytics 4 stays off until you accept. Cloudflare Web Analytics does not use cookies.</p>'
            '<button type="button" class="btn" id="cookie-accept">Accept</button>'
            '<button type="button" class="btn alt" id="cookie-reject">Reject</button></div>'
        )
    else:
        beacon = "<!-- cf-beacon: added by launch build -->"
        ga4 = ""
        adsense = ""
        banner = ""
    flag = "on" if NOINDEX else "off"
    legal = ""
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">
<meta name="robots" content="{robots}">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{BRAND}"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta property="og:image" content="{url('/og.png')}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/style.css?v=3">{adsense}{ga4}{ldh}
</head><body><a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap"><a class="brand" href="/">{LOGO}<span>{BRAND}</span></a><nav class="main" aria-label="Main">{nav}</nav></div></header>
<main id="main" class="wrap">{bc}{body}<!-- ad-slot: below-content (reserved; no ad code) --></main>
<footer class="site"><div class="wrap"><p class="fbrand"><strong>{BRAND}</strong> explains home appliance error codes and refrigerator water filter numbers from the manufacturer pages we cite. We are independent. Names are used only to identify the appliance. Codes and part numbers change by model, so check the manual for yours.</p>
<p class="flinks"><a href="/about/">About</a> | <a href="/methodology/">Sources and methods</a> | <a href="/image-policy/">Image policy</a> | <a href="/terms/">Terms of use</a> | <a href="/privacy/">Privacy</a> | <a href="/privacy/#analytics" id="cookie-settings">Cookie settings</a> | <a href="/disclaimer/">Disclaimer</a> | <a href="/ad-disclosure/">Advertising disclosure</a> | <a href="/copyright/">Copyright and DMCA</a> | <a href="/contact/">Contact</a></p>
{legal}</div></footer>
{banner}
<script src="/assets/site.js?v=1" defer></script>{beacon}
<!-- noindex-flag: {flag} -->
</body></html>'''

def article_ld(headline, path, about=None, published=None, modified=None):
    data = {"@context": "https://schema.org", "@type": "Article", "headline": headline,
            "datePublished": published or TODAY, "dateModified": modified or TODAY,
            "author": {"@type": "Organization", "name": BRAND, "url": BASE},
            "publisher": {"@type": "Organization", "name": BRAND, "url": BASE, "logo": {"@type": "ImageObject", "url": url("/logo.png")}},
            "image": url("/og.png"), "mainEntityOfPage": url(path)}
    if about:
        data["about"] = {"@type": "Thing", "name": about}
    return data

def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}

def faq_html(faqs):
    return '<section class="faq" aria-labelledby="faq-h"><h2 id="faq-h">Frequently asked questions</h2>' + "".join(
        f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in faqs) + "</section>"

def sources_html(sources, note):
    return '<section class="sources" aria-labelledby="src-h"><h2 id="src-h">Sources</h2><ul>' + "".join(
        f"<li>{link(s)}</li>" for s in sources) + f'</ul><p class="note">{note}</p></section>'

SAFETY = '''<aside class="safety"><h2>Safety before any check</h2>
<p>Unplug the appliance or switch off its breaker before you move it, open a panel, or clean a filter. If it uses gas, shut the gas supply off before you go past the checks the manufacturer published. Do not open a gas valve, an igniter, or a gas line.</p>
<p>If you smell gas, leave the area and contact your gas utility or emergency services. If water is reaching the floor, shut the supply valve off. Stop and call a technician when the code returns, when the manufacturer says service is required, or when the check is not on the cited page.</p></aside>'''

def byline(date_h=None):
    return f'<p class="byline">By {BRAND}. Last verified {date_h or TODAY_H}.</p>'

def article_thumb(src, alt, caption="AI-generated image"):
    """One news-photo style thumbnail; caption links to the image policy. Skip if src is empty."""
    if not src:
        return ""
    return (
        f'<figure class="article-thumb"><a href="/image-policy/">'
        f'<img src="{E(src)}" alt="{E(alt)}" width="960" height="540" loading="lazy">'
        f'</a><figcaption><a href="/image-policy/">{E(caption)}</a></figcaption></figure>'
    )

def compare_box(title, links, lead=None):
    """Lookup/compare box for code and filter pages. links = [(href, label), ...]."""
    lead_html = f"<p>{E(lead)}</p>" if lead else ""
    items = "".join(f'<li><a href="{E(href)}">{E(label)}</a></li>' for href, label in links)
    return (
        f'<aside class="compare" aria-label="{E(title)}"><h2>{E(title)}</h2>'
        f"{lead_html}<ul>{items}</ul></aside>"
    )

def next_reads(items, heading="Keep reading", hid="nr-h"):
    """Related next-read cards. items = [(href, title, blurb, img_or_None), ...]."""
    if not items:
        return ""
    cards = []
    last = len(items) - 1
    for i, (href, title, blurb, img) in enumerate(items):
        thumb = ""
        policy = ""
        if img:
            thumb = (
                f'<a class="nr-thumb" href="/image-policy/" tabindex="-1" aria-hidden="true">'
                f'<img src="{E(img)}" alt="" width="320" height="180" loading="lazy"></a>'
            )
            if i == last and hid == "nr-mid":
                policy = ' <a href="/image-policy/" class="image-policy-link">Image policy</a>'
        cards.append(
            f'<li>{thumb}{policy}<div><a href="{E(href)}"><strong>{E(title)}</strong></a>'
            f"<p>{E(blurb)}</p></div></li>"
        )
    return (
        f'<section class="next-reads" aria-labelledby="{E(hid)}"><h2 id="{E(hid)}">{E(heading)}</h2>'
        f'<ul>{"".join(cards)}</ul></section>'
    )

def slug_code(code):
    s = code.lower().replace(" ", "-").replace("/", "-").replace(":", "")
    s = "".join(ch if ch.isalnum() or ch == "-" else "-" for ch in s)
    while "--" in s:
        s = s.replace("--", "-")
    return s.strip("-")

def all_rows():
    out = []
    used = set()
    for brand, appl, rows in GROUPS:
        for r in rows:
            item = dict(r)
            item["brand"] = brand
            item["appl"] = appl
            # Case matters: GE uses DE for demo mode and dE for defrost.
            if r["code"] == "DE":
                slug = "demo"
            else:
                slug = slug_code(r["code"])
            base = slug
            n = 2
            while (brand, appl, slug) in used:
                slug = f"{base}-{n}"
                n += 1
            used.add((brand, appl, slug))
            item["slug"] = slug
            out.append(item)
    return out

ROWS = all_rows()

def listing_path(brand, appl):
    return f"/codes/{brand}/{appl}/"

def code_path(r):
    return f"/codes/{r['brand']}/{r['appl']}/{r['slug']}/"

def safety_for(r):
    extra = ""
    if r["brand"] == "samsung" and r["appl"] == "refrigerator":
        extra = "<p>Samsung's refrigerator code page says not to unplug the refrigerator, and not to press buttons to hide a code, unless the steps for that code tell you to. Unplugging can make the fault harder to diagnose. The unplug step in the box above is for checks that require you to move the cabinet or open a panel.</p>"
    return SAFETY + extra

def page_dates(new=False, day3=False):
    if day3:
        return TODAY3, TODAY3_H
    if new:
        return TODAY2, TODAY2_H
    return TODAY, TODAY_H

def oven_compare(brand):
    links = []
    for slug, name in BRANDS:
        if slug == brand:
            continue
        if any(r["brand"] == slug and r["appl"] == "oven" for r in ROWS):
            links.append((listing_path(slug, "oven"), f"{name} oven codes"))
    links.append(("/appliances/ovens/", "All oven brands"))
    links.append(("/guides/safety/", "Safety notes (unplug, gas, tip-over)"))
    return compare_box(
        "Check another oven brand",
        links[:5],
        "The same letters can mean different things on another brand. Start with the name printed on the range.",
    )

def oven_next_reads(brand, slug_skip=None, mid=False):
    items = []
    for r in ROWS:
        if r["brand"] != brand or r["appl"] != "oven" or not r["individual"]:
            continue
        if slug_skip and r["slug"] == slug_skip:
            continue
        items.append((code_path(r), f"{BNAME[brand]} oven {r['code']}", r["meaning"][:110], None))
        if len(items) >= 3:
            break
    for slug, name in (("ge", "GE Appliances"), ("samsung", "Samsung"), ("whirlpool", "Whirlpool")):
        if slug == brand:
            continue
        if any(r["brand"] == slug and r["appl"] == "oven" for r in ROWS):
            items.append((listing_path(slug, "oven"), f"{name} oven codes", f"Verified {name} range and wall oven codes on this site.", None))
        if len(items) >= 4:
            break
    items.append(("/guides/safety/", "Appliance error code safety", "Unplug, shut off gas, and check the range anti-tip bracket.", None))
    return next_reads(items[:4], "Related oven reads" if mid else "Keep reading", hid=("nr-mid" if mid else "nr-end"))

# Hero photo for new oven articles. Coordinator image not in repo yet; leave empty so pages still build.
OVEN_THUMB = "/assets/photos/oven-control-panel.webp"

DW_THUMB = "/assets/photos/dishwasher-control-panel.webp"

DW_PAGES = {
    "f8e4": (
        "Whirlpool F8E4: Water in the Drip Tray",
        "Whirlpool dishwasher F8E4 means water in the drip tray. Empty the tray, check the float, and leave power on after a professional install.",
        """<p>F8E4 is water in the drip tray, not a failure to fill. <a href="/codes/whirlpool/dishwasher/h2o/">H2O</a> means the dishwasher is not detecting water. <a href="/codes/whirlpool/dishwasher/f8e2/">F8E2</a> is a leak check at the inlet connection. Start here when the display says F8E4.</p>
<p>Whirlpool splits the steps by how the dishwasher was installed. If you can see water, or the unit was just installed, seat the fittings, reconnect the float, empty the tray, and press Cancel twice. If a professional installed it, Whirlpool says the opposite of a power cut: leave the power on, keep the door closed, turn the water off, and press Cancel once. The unplug line in the safety box does not apply to that second case.</p>"""),
    "f9e1": (
        "Whirlpool F9E1: Dishwasher Will Not Drain",
        "Whirlpool dishwasher F9E1 is a long drain. Clean the filter, clear the hose, and remove a new disposer's knockout plug.",
        """<p>F9E1 is the long drain. <a href="/codes/whirlpool/dishwasher/f9e2/">F9E2</a> is the page Whirlpool titles as a drain motor error, and that page does not tell you to wash the filter. Use this page when the display says F9E1 or the tub is still full.</p>
<p>The knockout plug matters on a new install that drains into a garbage disposer. A disposer that has already been draining is not waiting on a plug. If the sink has an air gap, clear it with that air gap maker's own instructions. Whirlpool does not print those steps.</p>"""),
    "f9e2": (
        "Whirlpool F9E2: Drain Motor Error",
        "Whirlpool dishwasher F9E2 is a drain motor error. Check the knockout plug and the hose, then call service. Do not replace the motor.",
        """<p>Whirlpool's label is drain motor. The owner steps are still the hose and the disposer. There is no winding check and no instruction to replace the motor. If the code on the display is F9E1, use the <a href="/codes/whirlpool/dishwasher/f9e1/">F9E1 page</a>, which is the one that tells you to wash the filter. F9E2 starts with the knockout plug and the hose route.</p>"""),
    "h2o": (
        "Whirlpool H2O: Dishwasher Not Detecting Water",
        "Whirlpool dishwasher H2O, also shown as H20 or F8E1, means water is not detected. Turn the supply on and unkink the hose.",
        """<p>Three labels, one check. The dedicated page says H2O. The reading chart says H20. The flashing Clean light page says F8E1 or H20. Turn the water on, take the kink out of the supply hose, and press Start. Whirlpool does not say to unplug the dishwasher for this code.</p>
<p>Water in the wrong place is a different code. <a href="/codes/whirlpool/dishwasher/f8e4/">F8E4</a> is the drip tray. <a href="/codes/whirlpool/dishwasher/f8e2/">F8E2</a> is a leak at the inlet valve connection. Do not empty the drip tray for H2O unless you also see water down there.</p>"""),
    "f8e2": (
        "Whirlpool F8E2: Fill Valve Connection Leak",
        "Whirlpool dishwasher F8E2 is a fill valve electric error. Look for a leak at the inlet connection, then power cycle. Do not open the valve.",
        """<p>Whirlpool calls F8E2 a fill valve electric error, then gives one look before the power cut: take the drip tray off and inspect the inlet valve connection for leaks. That leak look is what separates this code from <a href="/codes/whirlpool/dishwasher/f1e1/">F1E1</a>, which is only a power cut. Do not open the valve.</p>
<p>If the tray has standing water and the code is F8E4, use the <a href="/codes/whirlpool/dishwasher/f8e4/">F8E4 page</a>. If the dishwasher is not detecting water at all, use <a href="/codes/whirlpool/dishwasher/h2o/">H2O</a>.</p>"""),
    "f1e1": (
        "Whirlpool F1E1: Control Module Reset",
        "Whirlpool dishwasher F1E1 points at the control module. The only published check is a 30 second power cut. Service if it returns.",
        """<p>Whirlpool's F1E1 page names the control module and stops. There is no filter to wash and no hose to straighten. A 30 second power cut is the published check. If the code comes back, schedule service and leave the control closed.</p>
<p>Count a flashing Clean light before you decide this is the code. The first burst is F and the second burst is E, with about 1 to 2 seconds between them and about 5 seconds before the pattern repeats. One flash and one flash is F1E1. Whirlpool's reading guide uses seven flashes then one flash only as a counting example. It never says what F7E1 means, so that code is not on this site. Seven flashes then two flashes is <a href="/codes/whirlpool/dishwasher/#f7e2">F7E2</a>, the wash motor code on the hub.</p>
<p>If the display is a code with an owner check, open that page instead: <a href="/codes/whirlpool/dishwasher/f9e1/">F9E1</a> for a long drain, <a href="/codes/whirlpool/dishwasher/f9e2/">F9E2</a> for the drain motor code, <a href="/codes/whirlpool/dishwasher/h2o/">H2O</a> when water is not detected, <a href="/codes/whirlpool/dishwasher/f8e4/">F8E4</a> for the drip tray, and <a href="/codes/whirlpool/dishwasher/f8e2/">F8E2</a> for the inlet connection.</p>"""),
}

DW_BLURBS = {
    "f8e4": "Water in the drip tray. A professional install uses different steps that leave the power on.",
    "f9e1": "Long drain. Wash the filter, clear the hose, and check a new disposer's knockout plug.",
    "f9e2": "Drain motor code. Hose route and disposer first. Whirlpool does not say to replace the motor.",
    "h2o": "Not detecting water. Same check as H20 and F8E1: supply on, hose straight, press Start.",
    "f8e2": "Fill valve electric error. Inspect the inlet connection for a leak, then power cycle.",
    "f1e1": "Control module. A 30 second power cut is the only check Whirlpool publishes.",
}

def _dw_cards(pairs, heading, hid):
    img = DW_THUMB or None
    return next_reads([(href, title, blurb, img) for href, title, blurb in pairs], heading, hid)

def _dw_related(skip_slug, mid=True):
    order = ["f8e4", "f9e1", "f9e2", "h2o", "f8e2", "f1e1"]
    items = []
    for slug in order:
        if slug == skip_slug:
            continue
        title, _desc, _html = DW_PAGES[slug]
        items.append((f"/codes/whirlpool/dishwasher/{slug}/", title, DW_BLURBS[slug]))
    if mid:
        return items[:3]
    rest = items[3:]
    rest.append(("/codes/whirlpool/washer/", "Whirlpool washer codes", "F9 E1 and F21 are washer drain codes. They are not the dishwasher F9E1 steps."))
    rest.append(("/guides/safety/", "Safety notes", "Unplug before you pull the dishwasher out. Shut the water off if it is reaching the floor."))
    return rest[:4]

def _dw_compare():
    return compare_box(
        "Check another code",
        [
            ("/codes/samsung/dishwasher/", "Samsung dishwasher codes"),
            ("/codes/lg/dishwasher/", "LG dishwasher codes"),
            ("/codes/ge/dishwasher/", "GE Appliances dishwasher codes"),
            ("/codes/kitchenaid/dishwasher/", "KitchenAid dishwasher codes"),
            ("/codes/bosch/dishwasher/", "Bosch dishwasher codes"),
            ("/codes/whirlpool/washer/", "Whirlpool washer codes"),
            ("/appliances/ovens/", "Oven and range codes"),
            ("/codes/ge/oven/", "GE Appliances oven codes"),
            ("/codes/samsung/oven/", "Samsung oven codes"),
            ("/codes/whirlpool/oven/", "Whirlpool oven F1 E1"),
            ("/brands/lg/", "LG brand hub"),
        ],
        "A Whirlpool dishwasher code does not apply to another brand, or to a Whirlpool washer or oven.",
    )

def whirlpool_dw_code(r):
    path = code_path(r)
    title, desc, angle = DW_PAGES[r["slug"]]
    published = TODAY if r["slug"] == "f1e1" else TODAY4
    aliases = ""
    if r["aliases"]:
        aliases = "<p>Whirlpool also writes this as " + E(", ".join(r["aliases"])) + ".</p>"
    extra = f"<p>{E(r['extra'])}</p>" if r["extra"] else ""
    checks = "".join(f"<li>{E(c)}</li>" for c in r["checks"])
    thumb = article_thumb(DW_THUMB, "Close view of an unbranded dishwasher control panel in daylight", "AI-generated image")
    faqs = [
        (f"What does Whirlpool dishwasher {r['code']} mean?", r["meaning"] + (" " + r["extra"] if r["extra"] else "")),
        (f"What does Whirlpool say to check for {r['code']}?", " ".join(r["checks"]) + " If water is reaching the floor, shut the supply off. Do not open the control."),
        (f"When should I call a technician for {r['code']}?", r["service"]),
    ]
    body = f'''<article class="prose wide"><h1>{E(title)}</h1>
{byline(TODAY4_H)}
{thumb}
<div class="answer"><p><strong>Meaning:</strong> {E(r["meaning"])}</p></div>
{aliases}{extra}
{safety_for(r)}
{angle}
<h2>Checks Whirlpool publishes</h2><ul class="checks">{checks}</ul>
{_dw_cards(_dw_related(r["slug"], True), "Related Whirlpool dishwasher codes", "nr-mid")}
<h2>When to call a technician</h2><p>{E(r["service"])}</p>
{faq_html(faqs)}
{sources_html(r["sources"], f"Retrieved {TODAY4_H}. Models differ. If your manual defines {E(r['code'])} differently, the manual wins. {BRAND} is not affiliated with Whirlpool.")}
{_dw_compare()}
{_dw_cards(_dw_related(r["slug"], False), "Keep reading", "nr-end")}
<p><a href="/codes/whirlpool/dishwasher/">All Whirlpool dishwasher codes</a> · <a href="/brands/whirlpool/">Whirlpool</a> · <a href="/appliances/dishwashers/">Dishwasher brands</a> · <a href="/guides/safety/">Safety notes</a> · <a href="/codes/">All error codes</a></p>
</article>'''
    write(path, page(path, title, desc, body,
                    [article_ld(title, path, f"Whirlpool {r['code']}", published=published, modified=TODAY4), faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), ("/codes/whirlpool/dishwasher/", "Whirlpool Dishwasher"), (path, r["code"])],
                    lastmod=TODAY4))

def whirlpool_dw_listing(rows):
    path = "/codes/whirlpool/dishwasher/"
    own = [r for r in rows if r["individual"]]
    shared = [r for r in rows if not r["individual"]]
    own_bits = []
    for r in own:
        own_bits.append(
            f'<h3 id="{r["slug"]}">{E(r["code"])}</h3><p>{E(r["meaning"])} '
            f'<a href="{code_path(r)}">Full page for {E(r["code"])}</a>.</p>')
    shared_bits = []
    for r in shared:
        alias = f" Also written as {', '.join(r['aliases'])}." if r["aliases"] else ""
        shared_bits.append(f'<li id="{r["slug"]}"><strong>{E(r["code"])}</strong>: {E(r["meaning"])}{E(alias)} {E(r["service"])}</li>')
    faqs = [
        ("How do I read a flashing Clean light on a Whirlpool dishwasher?",
         "Whirlpool says to count the first set of flashes as the F number, pause about 1 to 2 seconds, then count the second set as the E number. A longer pause of about 5 seconds comes before the pattern repeats. Seven flashes, a pause, and one flash is the example they give for an F7E1 reading. They do not define what F7E1 means."),
        ("Why is there no F7E1 page?",
         "Whirlpool's reading guide uses F7E1 only as a counting example. The code it actually defines in that family is F7E2, a wash motor error. We do not publish a page for a code the maker does not explain."),
        ("Which Whirlpool dishwasher code means it will not drain?",
         "F9E1 is the long drain, with a filter wash and a hose check. F9E2 is the drain motor code, and its owner steps start with the disposer knockout plug and the hose route. Whirlpool does not tell you to replace the motor."),
    ]
    thumb = article_thumb(DW_THUMB, "Close view of an unbranded dishwasher control panel in daylight", "AI-generated image")
    title = "Whirlpool Dishwasher Codes and What They Mean"
    desc = "Whirlpool dishwasher codes from Whirlpool's pages. F8E4 is the drip tray, F9E1 will not drain, and H2O is not detecting water."
    body = f'''<article class="prose wide"><h1>Whirlpool dishwasher error codes</h1>
{byline(TODAY4_H)}
{thumb}
<div class="answer"><p>These are the Whirlpool dishwasher codes we could read on Whirlpool's own pages on {TODAY4_H}. A code is here only when that page states a cause. F8E4 is water in the drip tray, F9E1 is a long drain, and H2O means the dishwasher is not detecting water.</p></div>
{SAFETY}
<h2>How to read the display</h2>
<p>On a digital model, Whirlpool says the code appears as an F number and an E number. If the screen is idle, press a button to wake it. On a model with no digits, a flashing Clean light is the code. Count the first burst of flashes. That is F. After a short pause of about 1 to 2 seconds, count the second burst. That is E. A longer pause of about 5 seconds comes before the whole pattern repeats.</p>
<p>Whirlpool's example is seven flashes, a pause, then one flash, which they call an F7E1 reading. The same reading page does not say what F7E1 means. The wash motor code it does define is <a href="#f7e2">F7E2</a>. Write the flashes down and use the manual for your model before you treat an undefined pattern as a known code. We do not add F7E1.</p>
<h2>Codes with their own checks</h2>
{"".join(own_bits)}
{_dw_cards(_dw_related("", True), "Open a code with its own checks", "nr-mid")}
<h2>Codes whose owner page is only a power cut</h2>
<p>Whirlpool publishes the same 30 second power cut for the codes in this list, and a different cause line for each one. Unplug a corded dishwasher, or switch off its breaker, wait 30 seconds, and restore power. If the code returns, schedule service. Do not open the control, the wash motor, or the diverter. These codes do not get separate pages, because a second page would repeat that power cut with the name swapped.</p>
<ul>{"".join(shared_bits)}</ul>
<p>F1E2 and F2E2 use the same cause line, a main control communication error. Whirlpool does not say which models use which code. <a href="/codes/whirlpool/dishwasher/f1e1/">F1E1</a> is the control module code. It has a page of its own because a flashing Clean light is easy to miscount, and because Whirlpool's page for it stops at the power cut. The check is still only that power cut.</p>
{_dw_compare()}
{faq_html(faqs)}
{sources_html(unique_sources(rows), f"Retrieved {TODAY4_H}. {BRAND} is not affiliated with Whirlpool. Names identify the appliance only.")}
{_dw_cards(_dw_related("", False), "Keep reading", "nr-end")}
<p><a href="/brands/whirlpool/">All Whirlpool pages</a> · <a href="/appliances/dishwashers/">All dishwasher brands</a> · <a href="/codes/whirlpool/washer/">Whirlpool washer codes</a> · <a href="/guides/safety/">Safety notes</a></p>
</article>'''
    write(path, page(path, title, desc, body,
                    [article_ld("Whirlpool dishwasher error codes", path, "Whirlpool Dishwasher", published=TODAY, modified=TODAY4), faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), (path, "Whirlpool Dishwasher")], lastmod=TODAY4))

CODE_PLUS = {
    ("samsung", "washer", "4c"): {
        "title": "Samsung Washer 4C: Water Not Filling",
        "desc": "Samsung washer 4C means water is not entering. Match the hoses, open both valves, and check the 6 to 8 inch drain hose depth.",
        "html": """<h2>What Samsung adds on the 4C page</h2>
<p>Samsung's washer code page treats 4C as a fill fault, also written 4E, nF, and 1 4C. Two details on that page are easy to miss. The supply hoses must not be bent or kinked, and a missing hot water connection can still trigger 4C on a cycle labeled Cold, because the washer may try to use hot water. Flood Safe hoses are not allowed.</p>
<p>4C2 is a different code. Samsung says 4C2 means the cold supply is extremely hot, usually because the hoses are swapped. Do not treat a swapped hose as a 4C fill fault, and do not treat a closed valve as 4C2. <a href="/codes/samsung/washer/4c2/">4C2</a> is the hose swap. <a href="/codes/samsung/washer/5e/">5E</a> is the drain code, with a different hose measurement.</p>
<p>If the same letters are on a dishwasher, open <a href="/codes/samsung/dishwasher/4c/">Samsung dishwasher 4C</a>. That page is a water pressure or temperature fault, not this washer fill list. For drain codes across brands, see the <a href="/guides/washer-drain-codes/">washer drain code guide</a>.</p>""",
    },
    ("ge", "washer", "ie"): {
        "title": "GE Washer IE: Check the Water Valves",
        "desc": "GE washer IE or H2O SUPPLY means water is not entering. Open the valves and wait out the 4 minute lock. Unplugging restarts that timer.",
        "html": """<h2>The 4 minute lock is the part other brands skip</h2>
<p>GE's Consumer Help Indicator page lists H2O SUPPLY, IE, or blinking Wash and Rinse lights when water is not entering. The owner check is the house supply: GE asks whether one or both valves were left off after installation or a vacation. Messages can vary by model, so the manual for that washer still wins.</p>
<p>When the message starts, GE says the washer locks the controls for 4 minutes. Unplugging the washer to skip that wait starts the 4 minute timer over. After 4 minutes, start the cycle again. If the valves are open and the message returns, contact service.</p>
<p>LG also uses IE for a washer that will not fill, but LG's page does not publish this 4 minute lock. Samsung's fill code is <a href="/codes/samsung/washer/4c/">4C</a>, not IE. Open the brand on the washer. The <a href="/appliances/washers/">washer hub</a> puts fill, drain, and door codes in one table.</p>""",
    },
    ("ge", "dryer", "353"): {
        "title": "GE Combo 353: Clean the Lint Filter",
        "desc": "GE Profile UltraFast Combo 353 usually means the lint filter is clogged with fabric softener residue. Clean the mesh and foam, then rerun.",
        "html": """<h2>This code belongs to the UltraFast Combo</h2>
<p>GE's combo fault page says 353 most often means the lint filter is clogged with fabric softener residue. The filter cleaning page adds that the same fault can show as F353, and that the SmartHQ app can send a Lint Filter Clogged notice. GE publishes these steps for the Profile UltraFast Combo, not as a code for every GE dryer.</p>
<p>The filter sits between the display and the dispenser drawers. GE says to clean the mesh after every 5th dry cycle, and to wash out waxy softener buildup about every 50 cycles. A wet foam filter can go back in. The mesh should be dry. Never run the combo without the filters in place.</p>
<p>Code <a href="/codes/ge/dryer/18/">18</a> on the same combo is the drain pump filter, not the lint filter. A standard GE dryer that shows a different code needs that model's manual. Do not copy 353 onto another GE machine.</p>""",
    },
    ("lg", "washer", "oe"): {
        "title": "LG Washer OE: Washer Cannot Drain",
        "desc": "LG washer OE means the washer cannot drain. Straighten the hose, run spin only, listen for the pump, then clean the drain filter.",
        "html": """<h2>Listen for the pump before you open the filter</h2>
<p>LG's front load washer list says OE, also E03 or E21, means the washer cannot drain. A kinked drain hose or a clogged drain pump filter can cause it. LG's order is specific: straighten the hose and run a spin cycle first. If the hose is straight, run spin only and listen for a hum from the drain pump. Power on, Spin Speed to High, then Start.</p>
<p>If you hear the pump, clean the drain pump filter and keep the drain tube cap tight. If suds caused the fault, LG says to run Tub Clean and use less detergent. If OE returns, LG says the washer may need repair. LG does not publish a standpipe depth on this page. Do not borrow Samsung's 6 to 8 inch rule or Whirlpool's 4.5 inch rule for an LG washer.</p>
<p>LG also uses OE on dryers, where it is another name for <a href="/codes/lg/dryer/drn/">drn</a>: a full water container or a kinked dryer drain hose. That is a different machine. Washer drain codes by brand are compared on the <a href="/guides/washer-drain-codes/">washer drain guide</a>.</p>""",
    },
}

def code_page(r, new=False, day3=False):
    if r["brand"] == "whirlpool" and r["appl"] == "dishwasher":
        whirlpool_dw_code(r)
        return
    d, dh = page_dates(new=new, day3=day3)
    path = code_path(r)
    b, a = BNAME[r["brand"]], ANAME[r["appl"]]
    plus = CODE_PLUS.get((r["brand"], r["appl"], r["slug"]))
    if plus:
        d, dh = TODAY6, TODAY6_H
    title = plus["title"] if plus else f"{b} {a} {r['code']} Error Code"
    if not plus and len(title) > 58:
        title = f"{b} {r['code']} {a} Code"
    desc = plus["desc"] if plus else f"{b} {a.lower()} code {r['code']}: {r['meaning']} Safe checks from the manufacturer, and when to call a technician."
    aliases = ""
    if r["aliases"]:
        aliases = "<p>The same manufacturer page also lists " + E(", ".join(r["aliases"])) + ".</p>"
    checks = "".join(f"<li>{E(c)}</li>" for c in r["checks"])
    extra = f"<p>{E(r['extra'])}</p>" if r["extra"] else ""
    plus_html = plus["html"] if plus else ""
    sibs = [x for x in ROWS if x["brand"] == r["brand"] and x["appl"] == r["appl"] and x["slug"] != r["slug"] and x["individual"]][:6]
    sib = "".join(f'<li><a href="{code_path(x)}">{E(x["code"])}</a>: {E(x["meaning"])}</li>' for x in sibs)
    more = f'<h2>More {E(b)} {E(a.lower())} codes</h2><ul>{sib}</ul>' if sib else ""
    water = ""
    if r["water"]:
        water = '<p>Related: <a href="/filters/">refrigerator water filter finder</a>. A sensor code is not a filter part number. Match the cartridge in the refrigerator to the manual.</p>'
    engage = day3 and r["appl"] == "oven"
    thumb = article_thumb(OVEN_THUMB, f"Unbranded oven control panel for {b} {r['code']}") if engage else ""
    compare = oven_compare(r["brand"]) if engage else ""
    mid = oven_next_reads(r["brand"], r["slug"], mid=True) if engage else ""
    end = oven_next_reads(r["brand"], r["slug"], mid=False) if engage else ""
    faqs = [
        (f"What does {b} {a.lower()} code {r['code']} mean?", r["meaning"] + (" " + r["extra"] if r["extra"] else "")),
        (f"What can I check on a {b} {a.lower()} showing {r['code']}?", " ".join(r["checks"]) + " Unplug the appliance or switch off its breaker before you move it or open a panel. If it uses gas, shut the gas off before any step the manufacturer did not publish."),
        (f"When should I call a technician for {r['code']}?", r["service"]),
    ]
    body = f'''<article class="prose wide"><h1>{E(b)} {E(a.lower())} code {E(r["code"])}</h1>
{byline(dh)}
{thumb}
<div class="answer"><p><strong>Meaning:</strong> {E(r["meaning"])}</p></div>
{aliases}{extra}
{safety_for(r)}
<h2>Checks the manufacturer publishes</h2><ul class="checks">{checks}</ul>
{plus_html}<h2>When to call a technician</h2><p>{E(r["service"])}</p>
{compare}
{water}
{mid}
{faq_html(faqs)}
{sources_html(r["sources"], f"Retrieved {dh}. Models differ. If your manual defines this code differently, the manual wins. {BRAND} is not affiliated with {E(b)}.")}
{more}
{end}
<p><a href="{listing_path(r["brand"], r["appl"])}">All {E(b)} {E(a.lower())} codes</a> · <a href="/brands/{r["brand"]}/">{E(b)}</a> · <a href="/appliances/{APLUR[r["appl"]]}/">{E(a)} brands</a> · <a href="/guides/safety/">Safety notes</a> · <a href="/codes/">All error codes</a></p>
</article>'''
    write(path, page(path, title, desc, body, [article_ld(f"{b} {a.lower()} code {r['code']}", path, f"{b} {r['code']}", published=d, modified=d), faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), (listing_path(r["brand"], r["appl"]), f"{b} {a}"), (path, r["code"])], lastmod=d))

def listing_page(brand, appl, rows, new=False, day3=False):
    if brand == "whirlpool" and appl == "dishwasher":
        whirlpool_dw_listing(rows)
        return
    d, dh = page_dates(new=new, day3=day3)
    if (brand, appl) in (("samsung", "washer"), ("lg", "washer"), ("ge", "washer"), ("ge", "dryer")):
        d, dh = TODAY6, TODAY6_H
    path = listing_path(brand, appl)
    b, a = BNAME[brand], ANAME[appl]
    bits = []
    for r in rows:
        alias = f" Also listed as {', '.join(r['aliases'])}." if r["aliases"] else ""
        more = f' <a href="{code_path(r)}">Full page for {E(r["code"])}</a>.' if r["individual"] else ""
        checks = " ".join(r["checks"])
        bits.append(f'<h3 id="{r["slug"]}">{E(r["code"])}</h3><p>{E(r["meaning"])}{E(alias)} {E(checks)} {E(r["service"])}{more}</p>')
    faqs = [
        (f"Where do these {b} {a.lower()} codes come from?", f"Each code on this page is taken from the {b} support page linked in Sources. We do not add codes from repair blogs or from another brand."),
        (f"Does {rcode(rows)} mean the same thing on every {b} {a.lower()}?", "No. The manufacturer often says a code applies to some models only, or that the same letters mean something else on another model. Check the manual for your model number."),
        (f"What should I do before I open a panel on a {b} {a.lower()}?", "Unplug it or switch off the breaker. If it burns gas, shut the gas supply off before any step the manufacturer did not publish. If you smell gas, leave and call your gas utility."),
    ]
    gas = " This appliance may burn gas. Shut the gas off before any inspection past the published checks." if appl in ("dryer", "oven") else ""
    fridge_note = ""
    if brand == "samsung" and appl == "refrigerator":
        fridge_note = "<p>Samsung's refrigerator code page says not to unplug the refrigerator, and not to clear a code from the panel, unless the steps for that code say to. The unplug line above is for when you have to move the cabinet.</p>"
    engage = day3 and appl == "oven"
    thumb = article_thumb(OVEN_THUMB, f"Unbranded oven control panel for {b} oven codes") if engage else ""
    compare = oven_compare(brand) if engage else ""
    mid = oven_next_reads(brand, mid=True) if engage else ""
    end = oven_next_reads(brand, mid=False) if engage else ""
    # Split hub codes so mid next-reads sit after the first handful of entries.
    mid_at = min(6, max(3, len(bits) // 3)) if bits else 0
    codes_html = "".join(bits[:mid_at]) + mid + "".join(bits[mid_at:]) if mid else "".join(bits)
    body = f'''<article class="prose wide"><h1>{E(b)} {E(a.lower())} error codes</h1>
{byline(dh)}
{thumb}
<div class="answer"><p>These are the {E(b)} {E(a.lower())} codes we could verify on the manufacturer's own page. Each block says what the code means, the checks that page allows, and when it says to call a technician.</p></div>
{SAFETY}<p>{E(gas).strip()}</p>{fridge_note}
{compare}
{codes_html}
{faq_html(faqs)}
{sources_html(unique_sources(rows), f"Retrieved {dh}. {BRAND} is not affiliated with {E(b)}. Names identify the appliance only.")}
{end}
<p><a href="/brands/{brand}/">All {E(b)} pages</a> · <a href="/appliances/{APLUR[appl]}/">All {E(a.lower())} brands</a> · <a href="/guides/safety/">Safety notes</a> · <a href="/filters/">Water filters</a></p>
</article>'''
    # fix empty gas paragraph
    body = body.replace("<p></p>", "")
    desc = f"{b} {a.lower()} error codes: what each code means, the safe checks the manufacturer publishes, and when to call a technician."
    write(path, page(path, f"{b} {a} Error Codes", desc, body,
                    [article_ld(f"{b} {a.lower()} error codes", path, f"{b} {a}", published=d, modified=d), faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), (path, f"{b} {a}")], lastmod=d))

def rcode(rows):
    return rows[0]["code"]

def unique_sources(rows):
    seen = []
    for r in rows:
        for s in r["sources"]:
            if s not in seen:
                seen.append(s)
    return seen

BRAND_NOTES = {
    "samsung": """<p>Samsung washer 4C means water is not entering. Samsung says a missing hot water line can still trigger 4C on a cycle labeled Cold, and Flood Safe hoses are not allowed. 4C2 is the swapped hose code. 5E is the drain code, with a 6 to 8 inch drain hose depth. On a Samsung dishwasher, 4C is a water pressure or temperature fault, not the washer fill list. Samsung's refrigerator code page says not to unplug the refrigerator unless the steps for that code say to.</p>
<p>Open <a href="/codes/samsung/washer/">Samsung washer codes</a>, <a href="/codes/samsung/dishwasher/">dishwasher codes</a>, or <a href="/codes/samsung/refrigerator/">refrigerator codes</a>. Drain codes across brands are on the <a href="/guides/washer-drain-codes/">washer drain guide</a>.</p>""",
    "lg": """<p>LG washer OE means the washer cannot drain. LG says to straighten the hose, run spin only, and listen for the pump before cleaning the drain filter. LG dishwasher OE is a different page: clean the filter, keep the drain hose at least 30 cm above the floor, and treat water below the filter as normal. LG dryer OE is another name for drn, a full water container or a kinked dryer drain hose.</p>
<p>Open <a href="/codes/lg/washer/oe/">LG washer OE</a>, <a href="/codes/lg/dishwasher/oe/">LG dishwasher OE</a>, or <a href="/codes/lg/dryer/drn/">LG dryer drn</a>. LG oven F10 is a door lock fault, not the Frigidaire heat warning that uses the same characters.</p>""",
    "ge": """<p>GE washer IE, also H2O SUPPLY, means water is not entering. GE says the controls lock for 4 minutes, and unplugging restarts that timer. GE publishes 353 and 18 only for the Profile UltraFast Combo: 353 is the lint filter, 18 is the pump filter. Those are not universal GE dryer codes. GE oven Loc Door is a false lock message with its own reset, separate from Unlock Door after self clean.</p>
<p>Open <a href="/codes/ge/washer/ie/">GE washer IE</a>, <a href="/codes/ge/dryer/353/">combo code 353</a>, or <a href="/codes/ge/oven/loc-door/">Loc Door</a>.</p>""",
    "whirlpool": """<p>Whirlpool washer F9 E1 is a long drain. The front load page says the hose must not extend more than 4.5 inches into the standpipe, which is not Samsung's 6 to 8 inch rule. Whirlpool dishwasher F9E1 is a different article: wash the filter, clear the hose, and remove a new disposer's knockout plug. F8E4 is water in the drip tray. A professional install leaves the power on for that code.</p>
<p>Open <a href="/codes/whirlpool/washer/f9-e1/">washer F9 E1</a>, <a href="/codes/whirlpool/dishwasher/f9e1/">dishwasher F9E1</a>, or <a href="/codes/whirlpool/oven/">Whirlpool oven F codes</a>.</p>""",
    "maytag": """<p>Maytag washer LF means the washer is taking too long to fill. Maytag says both the hot and the cold faucets have to be open. drn means the washer is not draining properly, and Maytag says that can be an installation problem. Sud is excessive suds. Ofb is an unbalanced load. Dryer AF is restricted airflow, and L2 is low or no line voltage at installation.</p>
<p>Open <a href="/codes/maytag/washer/">Maytag washer codes</a> or <a href="/codes/maytag/dryer/">Maytag dryer codes</a>. Maytag is not a substitute for a Whirlpool page, even when the machines look related.</p>""",
    "kitchenaid": """<p>This site covers KitchenAid dishwashers only. F9E1 is a long drain: clean the filter, check the hose, confirm a new disposer's knockout plug is out, and clear the air gap with that air gap maker's instructions. F8E4 is water in the drip tray. H2O, written H20 on KitchenAid's reading chart, means the dishwasher is not detecting water. Other KitchenAid appliance types are not on this site yet.</p>
<p>Open <a href="/codes/kitchenaid/dishwasher/">KitchenAid dishwasher codes</a> or the <a href="/guides/dishwasher-not-draining-codes/">dishwasher drain guide</a>.</p>""",
    "bosch": """<p>Bosch washer E18 means the drainage hose is blocked or kinked, and Bosch warns the water may be very hot. E17 is a blocked inlet filter or low pressure. Dishwasher E15 means the safety switch detected water in the base. Bosch says to turn off the water inflow and contact support. E22 is a blocked filter or drain path. Bosch ranges, refrigerators, and dryers are not on this site yet.</p>
<p>Open <a href="/codes/bosch/washer/">Bosch washer codes</a> or <a href="/codes/bosch/dishwasher/">Bosch dishwasher codes</a>.</p>""",
}

def brand_pages():
    cards = []
    for slug, name in BRANDS:
        items = []
        for appl, an, _ in APPLS:
            rows = [r for r in ROWS if r["brand"] == slug and r["appl"] == appl]
            if not rows:
                continue
            items.append(f'<li><a href="{listing_path(slug, appl)}">{E(an)} codes</a> ({len(rows)} verified)</li>')
        if not items:
            continue
        faqs = [
            (f"Which {name} appliance should I open?",
             f"Open the type printed on the machine. This page links only the {name} appliances whose codes we read on a {name} support page."),
            (f"Why is a {name} code missing?",
             "A code is missing when it was not on the manufacturer page we checked. We do not add codes from repair blogs or from another brand."),
        ]
        # ge gained oven on 18 Nov; lg gained oven on 19 Nov; other brand pages keep original dates.
        if slug == "lg":
            dh, lm = TODAY3_H, TODAY3
        elif slug == "ge":
            dh, lm = TODAY2_H, TODAY2
        else:
            dh, lm = None, None
        notes = BRAND_NOTES[slug]
        dh, lm = TODAY6_H, TODAY6
        body = f'''<article class="prose"><h1>{E(name)} error codes</h1>
{byline(dh)}
<p class="answer">Pick the appliance. Every code is cited to a {E(name)} manual or support page. We leave out codes we have not checked on that page.</p>
{notes}
<ul class="cols">{"".join(items)}</ul>
{faq_html(faqs)}
<p><a href="/brands/">All brands</a> · <a href="/codes/">All error codes</a> · <a href="/guides/safety/">Safety notes</a></p></article>'''
        path = f"/brands/{slug}/"
        covered = [ANAME[appl].lower() for appl, _, _ in APPLS if any(r["brand"] == slug and r["appl"] == appl for r in ROWS)]
        write(path, page(path, f"{name} Appliance Error Codes", f"{name} error codes we verified: {', '.join(covered)}. Each code is cited to a {name} support page.",
                        body, [article_ld(f"{name} error codes", path, name, published=TODAY, modified=lm), faq_ld(faqs)],
                        [("/", "Home"), ("/brands/", "Brands"), (path, name)], lastmod=lm))
    cards = []
    for slug, name in BRANDS:
        labels = []
        for appl, an, _ in APPLS:
            if any(r["brand"] == slug and r["appl"] == appl for r in ROWS):
                labels.append(f'<a href="{listing_path(slug, appl)}">{E(an)}</a>')
        if labels:
            cards.append(f'<li class="card"><h2><a href="/brands/{slug}/">{E(name)}</a></h2><p>{", ".join(labels)}</p></li>')
    faqs = [
        ("Which brand should I pick?",
         "Pick the name printed on the appliance. A code is published here only after we read it on that manufacturer's support page or manual."),
        ("Which brands or machines are missing?",
         "Frigidaire pages are not in this version. We did not find a Frigidaire.com code list we could cite code by code. Bosch ranges, refrigerators, and dryers, and KitchenAid washers and dryers are in the same gap."),
    ]
    # Content changed 19 Nov 2026: LG oven codes added to the brand hub cards.
    body = f'''<article class="prose"><h1>Error codes by brand</h1>
{byline(TODAY3_H)}
<p class="answer">Choose a brand. We publish a code only after reading it on that manufacturer's support page or manual.</p>
<ul class="cards">{"".join(cards)}</ul>
<p>Frigidaire pages are not in this version. We did not find a Frigidaire.com code list we could cite code by code. Bosch ranges, refrigerators, and dryers, and KitchenAid washers and dryers are in the same gap.</p>
{faq_html(faqs)}
<p><a href="/codes/">All error codes</a> · <a href="/appliances/">By appliance</a> · <a href="/guides/safety/">Safety notes</a></p></article>'''
    write("/brands/", page("/brands/", f"Appliance Error Codes by Brand | {BRAND}", "Samsung, LG, GE Appliances, Whirlpool, Maytag, KitchenAid, and Bosch error codes, each cited to the manufacturer.",
                          body, [article_ld("Error codes by brand", "/brands/", modified=TODAY3), faq_ld(faqs)],
                          [("/", "Home"), ("/brands/", "Brands")], lastmod=TODAY3))

def washer_appliance_page():
    """20 Nov 2026 refresh of /appliances/washers/. Other appliance hubs stay on their old dates."""
    path = "/appliances/washers/"
    an = "Washer"
    items = []
    for slug, name in BRANDS:
        rows = [r for r in ROWS if r["brand"] == slug and r["appl"] == "washer"]
        if not rows:
            continue
        preview = ", ".join(r["code"] for r in rows[:6])
        items.append(f'<li class="card"><h2><a href="{listing_path(slug, "washer")}">{E(name)} washer codes</a></h2><p>{E(preview)}</p></li>')
    faqs = [
        ("Which brand should I pick for a washer code?",
         "Use the brand name on the washer. Samsung 4C is a fill code, LG OE is a drain code, and Whirlpool F9 E1 is a long drain. The same letters on another brand are a different page."),
        ("Are Whirlpool F9 E1 and F21 the same drain problem?",
         "They are related, and Whirlpool publishes them on two pages. F9 E1 is a long drain, with the hose no more than 4.5 inches into the standpipe and a 96 inch maximum height on the front load page. F21, also shown as F02, is drain time longer than expected. That page adds HE detergent and a Pause/Cancel or 5 minute unplug. It does not repeat the 4.5 inch measurement."),
        ("Which checks are safe on a washer?",
         "Only the checks written on that brand's page. Unplug the washer or switch off the breaker before you move it or open a panel. Let hot drain water cool before you open a pump filter."),
    ]
    mid = next_reads([
        ("/codes/whirlpool/washer/f9-e1/", "Whirlpool washer F9 E1", "Long drain: 4.5 inch hose limit, air gap, and the 96 inch height on Whirlpool's front load page.", None),
        ("/codes/whirlpool/washer/f21/", "Whirlpool washer F21", "Drain time longer than expected. Pause/Cancel, then a 5 minute unplug, and HE detergent only.", None),
        ("/codes/samsung/washer/4c/", "Samsung washer 4C", "Water is not entering. Hose match, open valves, and the 6 to 8 inch drain-hose depth Samsung states.", None),
        ("/codes/lg/washer/oe/", "LG washer OE", "The washer cannot drain. LG's spin-only listening check comes before the pump filter.", None),
    ], "Washer codes to open next", hid="nr-mid")
    end = next_reads([
        ("/codes/ge/washer/ie/", "GE washer IE", "No water entering, plus the 4 minute control lock that unplugging restarts.", None),
        ("/codes/bosch/washer/e18/", "Bosch washer E18", "Blocked or kinked drain hose. Bosch warns the water can still be very hot.", None),
        ("/codes/maytag/washer/lf/", "Maytag washer LF", "Slow fill. Maytag says both the hot and the cold faucets have to be open.", None),
        ("/guides/safety/", "Safety notes", "Unplug before you move the washer or open a panel. Shut the gas off on a gas dryer or range.", None),
    ], "Keep reading", hid="nr-end")
    compare = compare_box(
        "Check another appliance",
        [
            ("/appliances/ovens/", "Oven and range codes"),
            ("/codes/ge/oven/", "GE Appliances oven codes"),
            ("/codes/samsung/oven/", "Samsung oven codes"),
            ("/codes/whirlpool/oven/", "Whirlpool oven F1 E1"),
            ("/brands/lg/", "LG brand hub"),
            ("/appliances/dishwashers/", "Dishwasher codes"),
        ],
        "A washer code does not transfer to an oven or a dishwasher. Open the machine you actually have.",
    )
    sources = [
        ("Whirlpool Product Help: washer F9 E1", "https://producthelp.whirlpool.com/Laundry/Washers/Front_Load_Washers/Error_Codes/%22F%22_Error_Codes/F9_E1_-_Front_Load_Washer"),
        ("Whirlpool Product Help: washer F21 and F02", "https://producthelp.whirlpool.com/Laundry/Washers/Product_Info/Washer_Product_Assistance/What_is_an_F21_or_F02_Error_Code_on_a_Front_Load_Washer"),
        ("Samsung US support: washing machine error codes", "https://www.samsung.com/us/support/troubleshoot/TSG10000997/"),
        ("LG US support: front load washer error code list", "https://www.lg.com/us/support/help-library/lg-front-load-washer-error-code-list--20155069413456"),
        ("GE Appliances: washer Consumer Help Indicator", "https://products.geappliances.com/appliance/gea-support-search-content?contentId=35949"),
        ("Maytag Product Help: top load HE washer error codes", "https://producthelp.maytag.com/Laundry/Washers/Product_Info/Washer_Product_Assistance/Error_Codes_in_Top_Load_HE_Washers"),
        ("Bosch US support: washer error codes", "https://www.bosch-home.com/us/en/c/spotlight/blt341dacb48f00c362/owner-support/error-codes/washers"),
    ]
    body = f'''<article class="prose"><h1>Washer error codes</h1>
{byline(TODAY4_H)}
<p class="answer">Pick the brand printed on the washer. The letters are not a shared code. On the pages we have checked, <a href="/codes/samsung/washer/4c/">Samsung 4C</a> means water is not entering, <a href="/codes/lg/washer/oe/">LG OE</a> means the washer cannot drain, and <a href="/codes/whirlpool/washer/f9-e1/">Whirlpool F9 E1</a> means the drain is taking too long.</p>
<h2>Rechecked 20 Nov 2026: Whirlpool drain codes</h2>
<p>Whirlpool's front load <a href="https://producthelp.whirlpool.com/Laundry/Washers/Front_Load_Washers/Error_Codes/%22F%22_Error_Codes/F9_E1_-_Front_Load_Washer" rel="nofollow noopener" target="_blank">F9 E1 page</a> still calls that code a long drain. The hose must not extend more than 4.5 inches (113 mm) into the standpipe or laundry tub, because drained water can siphon back. The maximum height on that page is 96 inches from the bottom of the washer. Do not tape the hose into the pipe. There has to be an air gap. On models that have one, the drain pump filter is behind the bottom dispenser drawer, and the door seal has small drain holes that clog. Some top load displays show the same alert as drn. The full checks are on the <a href="/codes/whirlpool/washer/f9-e1/">F9 E1 page</a>.</p>
<p>Whirlpool's <a href="https://producthelp.whirlpool.com/Laundry/Washers/Product_Info/Washer_Product_Assistance/What_is_an_F21_or_F02_Error_Code_on_a_Front_Load_Washer" rel="nofollow noopener" target="_blank">F21 and F02 page</a> is a second article in the same family: drain time longer than expected. Straighten a kinked or clogged hose, use only HE detergent, and press Pause/Cancel. If that does not clear it, unplug the washer for 5 minutes, plug it back in, reselect the cycle, and press Start. That page does not repeat the 4.5 inch measurement. If the code stays, Whirlpool says to call for service. Details are on the <a href="/codes/whirlpool/washer/f21/">F21 page</a>.</p>
{mid}
<h2>Fill, drain, and door codes are not interchangeable</h2>
<p>This table is only the codes already on this site. It is not a full list of every code each maker publishes. A blank cell means we have not put that kind of code up for that brand, not that the maker has none.</p>
<div class="tablewrap"><table class="list"><thead><tr><th>Brand</th><th>Fill or supply</th><th>Drain</th><th>Door or lid</th></tr></thead><tbody>
<tr><td>Samsung</td><td><a href="/codes/samsung/washer/4c/">4C</a></td><td><a href="/codes/samsung/washer/5e/">5E</a></td><td><a href="/codes/samsung/washer/de/">dE</a></td></tr>
<tr><td>LG</td><td><a href="/codes/lg/washer/ie/">IE</a></td><td><a href="/codes/lg/washer/oe/">OE</a></td><td><a href="/codes/lg/washer/de/">dE</a></td></tr>
<tr><td>GE Appliances</td><td><a href="/codes/ge/washer/ie/">IE</a></td><td>Not on this hub</td><td><a href="/codes/ge/washer/de/">dE</a></td></tr>
<tr><td>Whirlpool</td><td>Not on the two pages cited here</td><td><a href="/codes/whirlpool/washer/f9-e1/">F9 E1</a>, <a href="/codes/whirlpool/washer/f21/">F21</a></td><td>Not on those pages</td></tr>
<tr><td>Maytag</td><td><a href="/codes/maytag/washer/lf/">LF</a></td><td><a href="/codes/maytag/washer/#drn">drn</a></td><td><a href="/codes/maytag/washer/lid/">lid</a></td></tr>
<tr><td>Bosch</td><td><a href="/codes/bosch/washer/e17/">E17</a></td><td><a href="/codes/bosch/washer/e18/">E18</a></td><td><a href="/codes/bosch/washer/#e16">E16</a></td></tr>
</tbody></table></div>
<p><a href="/codes/lg/washer/oe/">LG OE</a> is the page that tells you to run a spin-only cycle and listen for the pump before you open the filter. <a href="/codes/ge/washer/ie/">GE IE</a> adds a timer the others do not: when the message starts, the washer locks the controls for 4 minutes, and unplugging starts that timer over. <a href="/codes/bosch/washer/e17/">Bosch E17</a> is a blocked inlet filter or low pressure, and Bosch says the AquaStop hose contains an electric valve, so do not immerse it. <a href="/codes/maytag/washer/lf/">Maytag LF</a> is a slow fill, and Maytag says both the hot and the cold faucets have to be open. <a href="/brands/lg/">LG's other appliances</a> use a different list again. An oven code, including the ones on the <a href="/appliances/ovens/">oven hub</a>, is not a washer code.</p>
{compare}
<h2>Brand pages</h2>
<ul class="cards">{"".join(items)}</ul>
<p>If the code on your display is not in that brand's list, it is missing because we have not read it on the maker's page. Do not borrow a meaning from the column above. Unplug the washer before you pull it out or open a panel. The <a href="/guides/safety/">safety notes</a> cover that, and they cover the gas shutoff for a dryer or a range.</p>
{faq_html(faqs)}
{sources_html(sources, f"Whirlpool F9 E1 and F21 pages reread {TODAY4_H}. Samsung, LG, GE Appliances, Maytag, and Bosch washer pages were last read {TODAY_H} and were not rewritten in this refresh. Which Error Code is not affiliated with these makers.")}
{end}
<p><a href="/appliances/">All appliance types</a> · <a href="/codes/">All error codes</a> · <a href="/codes/ge/oven/">GE oven codes</a> · <a href="/codes/samsung/oven/">Samsung oven codes</a> · <a href="/codes/whirlpool/oven/">Whirlpool oven F1 E1</a></p></article>'''
    desc = "Washer error codes by brand. Samsung 4C fills, LG OE drains, Whirlpool F9 E1 is a long drain. Whirlpool pages rechecked 20 Nov 2026."
    write(path, page(path, "Washer Error Codes by Brand", desc, body,
                    [article_ld("Washer error codes", path, an, published=TODAY, modified=TODAY4), faq_ld(faqs)],
                    [("/", "Home"), ("/appliances/", "Appliances"), (path, "Washers")], lastmod=TODAY4))

APPL_NOTES = {
    "dryer": """<p>Dryer codes are not washer codes. LG OE on a dryer is another name for drn: the water container is full or the drain hose is kinked. Samsung dryer HC means the dryer is getting too hot. LG gAS means the dryer is not receiving gas. Confirm the valve is on. Do not open the burner. GE 353 and 18 apply only to the Profile UltraFast Combo.</p>
<p>If you smell gas, leave and call the gas utility. The <a href="/guides/safety/">safety notes</a> cover the gas shutoff.</p>""",
    "dishwasher": """<p>A dishwasher that will not drain uses a different code on each brand: Samsung 5E, LG OE, Bosch E22, Whirlpool and KitchenAid F9E1, GE C1 or FTD. LG says water below the filter is normal. Bosch E15 is water in the base, and Bosch says to turn off the water and call support. Samsung says not to reset a code before the matching guide.</p>
<p>The comparison is on the <a href="/guides/dishwasher-not-draining-codes/">dishwasher drain guide</a>.</p>""",
    "refrigerator": """<p>Refrigerator codes are not washer codes. Samsung 5E on a fridge is a defrost sensor error, not the washer drain code. GE FF means check frozen food because the temperature is rising. GE DE is demo mode. GE dE, with a lowercase d, is a defrost fault. Samsung says not to unplug the refrigerator unless that code's steps say to. A filter part number is a separate lookup.</p>""",
    "oven": """<p>Oven F codes are not a shared dictionary. LG F10 is a door lock failure on the upper oven. GE F2 means the oven temperature exceeded a preset threshold. Whirlpool F1 E1 names the oven control. Samsung C-24 is a fast temperature rise, usually a blocked vent. Read the brand on the range before the letters.</p>""",
}

def appliance_pages():
    for appl, an, plural in APPLS:
        if appl == "washer":
            washer_appliance_page()
            continue
        items = []
        for slug, name in BRANDS:
            rows = [r for r in ROWS if r["brand"] == slug and r["appl"] == appl]
            if not rows:
                continue
            preview = ", ".join(r["code"] for r in rows[:6])
            items.append(f'<li class="card"><h2><a href="{listing_path(slug, appl)}">{E(name)} {E(an.lower())} codes</a></h2><p>{E(preview)}</p></li>')
        faqs = [
            (f"Which brand should I pick for a {an.lower()} code?",
             f"Use the brand name on the appliance. The same letters can mean different things on another brand. This page links only brands whose {an.lower()} codes we have checked."),
            (f"Which checks are safe on a {an.lower()}?",
             "Only the checks written on that brand's page, taken from the manufacturer. Unplug the appliance or switch off the breaker before you move it or open a panel. If it uses gas, shut the gas supply off before any step the manufacturer did not publish."),
        ]
        related = '<p>A filter part number is not an error code. <a href="/filters/">Which water filter fits</a> is a separate page.</p>' if appl == "refrigerator" else ""
        extra = APPL_NOTES.get(appl, "")
        dh, lm = TODAY6_H, TODAY6
        body = f'''<article class="prose"><h1>{E(an)} error codes</h1>
{byline(dh)}
<p class="answer">Brand pages for {E(an.lower())} codes we verified. The same letters can mean different things on another brand, so start with the name on the appliance.</p>
{extra}
<ul class="cards">{"".join(items)}</ul>
{related}
{faq_html(faqs)}
<p><a href="/appliances/">All appliance types</a> · <a href="/codes/">All error codes</a> · <a href="/guides/safety/">Unplug and gas shutoff</a></p></article>'''
        path = f"/appliances/{plural}/"
        write(path, page(path, f"{an} Error Codes by Brand", f"{an} error codes for the brands we have checked, with the manufacturer's meaning and the safe checks.",
                        body, [article_ld(f"{an} error codes", path, an, modified=lm), faq_ld(faqs)],
                        [("/", "Home"), ("/appliances/", "Appliances"), (path, plural.capitalize())], lastmod=lm))
    cards = "".join(f'<li class="card"><h2><a href="/appliances/{p}/">{E(n)}s</a></h2><p>Codes for {E(n.lower())}s, brand by brand.</p></li>' for _, n, p in APPLS)
    # Wait, ANAME already includes the noun "Washer" and plural path is washers. Card title "Washers" from path. Fix: use plural from path capitalized properly.
    cards = []
    for _, n, p in APPLS:
        cards.append(f'<li class="card"><h2><a href="/appliances/{p}/">{E(p.capitalize())}</a></h2><p>Verified {E(n.lower())} codes by brand.</p></li>')
    faqs = [
        ("Which appliance type should I open?",
         "Open the type that matches the machine: washer, dryer, dishwasher, refrigerator, or oven. Then pick the brand printed on it."),
        ("Do the same letters mean the same thing on every brand?",
         "No. Start with the brand name on the appliance. A code page for one brand does not apply to another."),
    ]
    body = f'''<article class="prose"><h1>Error codes by appliance</h1>
{byline()}
<p class="answer">Washers, dryers, dishwashers, refrigerators, and ovens. Open a type, then the brand printed on the appliance.</p>
<ul class="cards">{"".join(cards)}</ul>
{faq_html(faqs)}
<p><a href="/brands/">By brand</a> · <a href="/codes/">All error codes</a> · <a href="/filters/">Water filters</a></p></article>'''
    write("/appliances/", page("/appliances/", f"Error Codes by Appliance | {BRAND}", "Washer, dryer, dishwasher, refrigerator, and oven error codes, sorted by appliance type.",
                              body, [article_ld("Error codes by appliance", "/appliances/"), faq_ld(faqs)],
                              [("/", "Home"), ("/appliances/", "Appliances")]))

def codes_index(search_json):
    rows = []
    for r in ROWS:
        if not r["individual"]:
            continue
        rows.append(f'<li><a href="{code_path(r)}">{E(BNAME[r["brand"]])} {E(ANAME[r["appl"]].lower())} {E(r["code"])}</a></li>')
    faqs = [
        ("Which error code page should I open?",
         "Open the brand, then the appliance. Single code pages are the codes people look up most often. Other verified codes are on the brand and appliance listing."),
        ("Which source is a code based on?",
         "Each code page links the manufacturer page it was read from. If the code is not on that page, it is not on this site."),
    ]
    # LG oven single-code links added 19 Nov 2026, so this hub's retrieved/modified date moves.
    body = f'''<article class="prose wide"><h1>Appliance error code pages</h1>
{byline(TODAY3_H)}
<p class="answer">One page for each brand and appliance we have checked, plus a page for the codes people look up most often. Search from the <a href="/">home page</a>.</p>
<h2>By brand</h2><ul class="cols">{"".join(f'<li><a href="/brands/{s}/">{E(n)}</a></li>' for s, n in BRANDS)}</ul>
<h2>By appliance</h2><ul class="cols">{"".join(f'<li><a href="/appliances/{p}/">{E(p.capitalize())}</a></li>' for _, _, p in APPLS)}</ul>
<h2>Single codes</h2><ul class="cols">{"".join(rows)}</ul>
<p class="note">Each code page links the manufacturer page it was read from. Retrieved {TODAY3_H}.</p>
<section class="sources"><h2>Sources</h2><ul><li><a href="https://www.samsung.com/us/support/troubleshoot/TSG10000997/" rel="nofollow noopener" target="_blank">Samsung washer error codes</a></li><li><a href="https://www.lg.com/us/support/help-library/lg-front-load-washer-error-code-list--20155069413456" rel="nofollow noopener" target="_blank">LG washer error codes</a></li><li><a href="https://www.lg.com/us/support/help-library/lg-range-error-codes-list--20150154166283" rel="nofollow noopener" target="_blank">LG range error codes</a></li><li><a href="https://products.geappliances.com/appliance/gea-support-search-content?contentId=16912" rel="nofollow noopener" target="_blank">GE Appliances refrigerator fault codes</a></li></ul><p class="note">The full citation list is on each code page.</p></section>
{faq_html(faqs)}</article>'''
    write("/codes/", page("/codes/", f"Appliance Error Code List | {BRAND}", "Browse verified washer, dryer, dishwasher, refrigerator, and oven error codes by brand.",
                         body, [article_ld("Appliance error code pages", "/codes/", modified=TODAY3), faq_ld(faqs)],
                         [("/", "Home"), ("/codes/", "Error codes")], lastmod=TODAY3))

def home(search_json):
    faqs = [
        ("Which error code should I look up?",
         "Use the code on the appliance display. Search on this page, or open the brand and then the appliance type. Every code page comes from the manufacturer's support page or manual."),
        ("Which water filter should I pick?",
         "Read the part number on the cartridge you take out and the model number in the manual, then open the filter finder. A model is listed only when the manufacturer lists it."),
        ("When should I stop and call a technician?",
         "Stop when the code returns, when the manufacturer says service is required, or when the check is not on the cited page. Unplug the appliance before you move it or open a panel."),
    ]
    brand_cards = []
    for slug, name in BRANDS:
        links = [f'<a href="{listing_path(slug, appl)}">{E(ANAME[appl])}</a>' for appl, _, _ in APPLS if any(r["brand"] == slug and r["appl"] == appl for r in ROWS)]
        brand_cards.append(f'<li class="card"><h3><a href="/brands/{slug}/">{E(name)}</a></h3><p>{", ".join(links)}</p></li>')
    body = f'''<section class="hero"><h1>Which error code is on your appliance?</h1>
<p class="answer">Look up a washer, dryer, dishwasher, refrigerator, or oven code. Every code on this site comes from the manufacturer's support page or manual, with the safe checks that page allows and a clear point to stop and call a technician.</p>
<form class="search" role="search" action="/" method="get"><label for="code-search">Search a code</label>
<input id="code-search" name="code" type="search" inputmode="text" autocomplete="off" placeholder="Try 4C, OE, F9 E1, E15" enterkeyhint="search">
<ul id="code-results"></ul></form>
<script type="application/json" id="code-index">{search_json}</script>
<p class="btnrow"><a class="btn" href="/codes/">Browse all codes</a> <a class="btn alt" href="/filters/">Find a fridge water filter</a></p></section>
{SAFETY}
<h2>Brands</h2><ul class="cards">{"".join(brand_cards)}</ul>
<h2>Appliance types</h2><ul class="cols">{"".join(f'<li><a href="/appliances/{p}/">{E(p.capitalize())}</a></li>' for _, _, p in APPLS)}</ul>
<h2>Refrigerator water filters</h2><p>The filter pages list the official part number, the substitute the manufacturer names, and the brands or notes on that official page. We do not copy compatibility charts from other sites. <a href="/filters/">Open the filter finder</a>.</p>
<h2>Drain codes by brand</h2><p>A washer that will not drain is Samsung 5E, LG OE, Bosch E18, Whirlpool F9 E1, or Maytag drn. A dishwasher uses another list. The hose numbers do not match across brands. <a href="/guides/washer-drain-codes/">Washer drain codes</a> · <a href="/guides/dishwasher-not-draining-codes/">Dishwasher drain codes</a>.</p>
<h2>How a page is built</h2><p>We open the manufacturer page, record the code and the checks written there, and link that page. If a code is not on the page, it is not here. Names are plain text. There are no logos and no claim that a brand sponsors this site. <a href="/methodology/">Sources and methods</a>.</p>
{faq_html(faqs)}'''
    desc = "Look up washer, dryer, dishwasher, refrigerator, and oven error codes, plus the official fridge water filter number. Cited to the manufacturer."
    # The LG brand card gained an Oven link on 19 Nov 2026 once LG oven codes were added.
    write("/", page("/", f"{BRAND}: Appliance Error Codes and Water Filters", desc, body, faq_ld(faqs), lastmod=TODAY3))

def filter_pages():
    by = {f["slug"]: f for f in FILTERS}
    for f in FILTERS:
        path = f"/filters/{f['slug']}/"
        sib = "".join(f'<li><a href="/filters/{s}/">{E(by[s]["sku"])}</a></li>' for s in f["siblings"] if s in by)
        err = f'<p><a href="{listing_path(f["error_brand"], "refrigerator")}">{E(BNAME[f["error_brand"]])} refrigerator error codes</a></p>' if any(r["brand"] == f["error_brand"] and r["appl"] == "refrigerator" for r in ROWS) else ""
        faqs = [
            (f"Which filter is {f['sku']}?", f["lead"]),
            (f"Which refrigerators take {f['sku']}?", f["models"]),
            (f"How do I reset the filter light after installing {f['sku']}?", f["reset"]),
        ]
        body = f'''<article class="prose wide"><h1>{E(f["name"])}</h1>
{byline()}
<div class="answer"><p>{E(f["lead"])}</p><p>{E(f["substitute"])}</p></div>
{SAFETY}
<h2>Official details</h2>
<div class="tablewrap"><table class="stats"><tbody>
<tr><th scope="row">Official part number</th><td>{E(f["sku"])}</td></tr>
<tr><th scope="row">Official substitute</th><td>{E(f["substitute"])}</td></tr>
<tr><th scope="row">Refrigerators the manufacturer lists</th><td>{E(f["models"])}</td></tr>
<tr><th scope="row">Replace</th><td>{E(f["interval"])}</td></tr>
<tr><th scope="row">Last verified</th><td>{TODAY_H}</td></tr>
</tbody></table></div>
<h2>How to find the model number</h2>
<p>Use the model number the manufacturer asks for on its filter finder, and the part number printed on the cartridge you take out. The pages we checked do not share one sentence that locates the label on every refrigerator. If the manual says the label is inside the fridge or on the door frame, follow that wording for your model. Confirm the part on the old filter and in the manual before you buy. This is a guide, not a repair service. Filters sold as compatible are not listed here unless the manufacturer itself says they are approved.</p>
<h2>Filter light</h2><p>{E(f["reset"])}</p>
<p>{E(f["extra"])}</p>
{err}
{faq_html(faqs)}
{sources_html(f["sources"], f"Retrieved {TODAY_H}. {BRAND} is not affiliated with {E(f['brand'])}.")}
<h2>Other filters on this site</h2><ul>{sib}</ul>
<p><a href="/filters/">All filters</a> · <a href="/filters/reset-filter-light/">Filter light reset</a></p>
</article>'''
        desc = clip(f"{f['sku']} water filter: the official part, the substitute the manufacturer names, and how to confirm it fits.")
        write(path, page(path, f"{f['sku']} Water Filter: Which Fridges", desc, body,
                        [article_ld(f"{f['sku']} refrigerator water filter", path, f["sku"]), faq_ld(faqs)],
                        [("/", "Home"), ("/filters/", "Water filters"), (path, f["sku"])]))
    # hub
    cards = "".join(f'<li class="card"><h2><a href="/filters/{f["slug"]}/">{E(f["sku"])}</a></h2><p>{E(f["name"])}</p></li>' for f in FILTERS)
    faqs = [
        ("How do I find the right refrigerator water filter?", "Read the part number on the cartridge you remove, and the model number the manufacturer asks for. Then open that manufacturer's filter page. A chart on another website is not a source we use."),
        ("Where is the model number?", "The official filter pages ask you to enter the model. They do not all describe the same label location. Use the wording in your manual, which is often on a label inside the refrigerator or on the door frame."),
        ("Do you list compatible aftermarket filters?", "No. A third party filter is listed only if the manufacturer itself says it is approved. None of the pages in this version do that."),
    ]
    body = f'''<article class="prose wide"><h1>Which water filter fits this refrigerator?</h1>
{byline()}
<p class="answer">Start with the part number on the filter you take out, and the refrigerator model number. The cards below are official cartridges we verified. A model page is published only when the manufacturer lists that model.</p>
{SAFETY}
<h2>Verified cartridges</h2><ul class="cards">{cards}</ul>
<h2>Find the model number and the part number</h2>
<p>Take the old cartridge out and read the number printed on it. Then find the refrigerator model. Whirlpool, KitchenAid, and GE Appliances each ask for that model on their filter pages. We do not invent a location. If your manual says the label is inside the fresh food compartment or on the door frame, use that spot for your model and ignore a guess from a different brand.</p>
<p>These model pages are not in this version, because the official page we opened did not list that exact model: Whirlpool WRF535SWHZ, GE GSS25GSHSS, Samsung RF28R7351SR, LG LFXS26973S, Frigidaire FG4H2272UF, and KitchenAid KRFC302ESS. The same gap covers EDR2RXD1, EDR3RXD1, EDR4RXD1, HAF-CIN, HAF-QIN, LT1000P, LT800P, and EPTWFU01 until their current official pages are checked line by line.</p>
<p><a href="/filters/reset-filter-light/">Filter light reset, official steps only</a> · <a href="/appliances/refrigerators/">Refrigerator error codes</a></p>
{faq_html(faqs)}
{sources_html([
    ("Whirlpool water filters", "https://www.whirlpool.com/kitchen/refrigeration/water-filters.html"),
    ("KitchenAid refrigerator water filters", "https://www.kitchenaid.com/major-appliances/water-filters.html"),
    ("GE Appliances SmartWater filters", "https://products.geappliances.com/appliance/gea-support-search-content?contentId=16933"),
], f"Retrieved {TODAY_H}. Confirm the part on the old filter and in the manual. This is a guide, not a repair service.")}
</article>'''
    write("/filters/", page("/filters/", f"Refrigerator Water Filter Finder | {BRAND}", "Find the official refrigerator water filter by the part number on the cartridge and the model in the manual.",
                           body, [article_ld("Refrigerator water filter finder", "/filters/"), faq_ld(faqs)],
                           [("/", "Home"), ("/filters/", "Water filters")]))
    # reset
    faqs = [
        ("How do I reset a GE XWFE filter light?", "GE says a new XWFE filter makes the Filter Status LED flash 3 times and then turn off. That page does not add a button sequence."),
        ("How do I reset an MWFP or EDR1RXD1 filter light?", "The GE SmartWater article and the Whirlpool EDR1RXD1 page we checked do not publish one button sequence for every model. Use the owner's manual."),
        ("What if the light stays on?", "Confirm the cartridge is the one the manual names, and that it is seated. On XWFE models, GE says a wrong or non GE filter can show ERR and shut the water valve. Then use the manual or the manufacturer."),
    ]
    body = f'''<article class="prose"><h1>Refrigerator filter light reset</h1>
{byline()}
<p class="answer">Only the reset behavior published by the manufacturer is on this page. A button sequence from a video or another brand is not included.</p>
<h2>GE Appliances XWFE</h2>
<p>After you install a new XWFE filter, GE says the Filter Status LED flashes 3 times and the Filter Status indicator turns off. If the filter is dry, fill it with water first. A wet filter can shut the water valve. The bypass plug with RFID is WR17X33825, and GE says that plug does not detect leaks.</p>
<p><a href="/filters/xwfe/">XWFE details</a></p>
<h2>GE Appliances MWFP and MWF</h2>
<p>GE's SmartWater article explains which cartridge to buy. It does not print a filter light reset. Use the owner's manual for your model. <a href="/filters/mwfp/">MWFP</a> · <a href="/filters/mwf/">MWF</a></p>
<h2>Whirlpool EDR1RXD1</h2>
<p>The everydrop product page tells you to replace the filter every 6 months or 200 gallons. It does not print a light reset that covers every Whirlpool, Maytag, Amana, KitchenAid, and JennAir refrigerator. Use the manual. <a href="/filters/edr1rxd1/">EDR1RXD1</a></p>
<h2>Samsung, LG, and Frigidaire</h2>
<p>Reset steps for HAF-CIN, HAF-QIN, LT1000P, LT800P, and EPTWFU01 are not on this page yet. We will add them only after the official support page for that cartridge is checked.</p>
{faq_html(faqs)}
{sources_html(FILTERS[1]["sources"] + FILTERS[0]["sources"][:1], f"Retrieved {TODAY_H}.")}
<p><a href="/filters/">Back to the filter finder</a></p>
</article>'''
    write("/filters/reset-filter-light/", page("/filters/reset-filter-light/", f"Reset the Refrigerator Filter Light | {BRAND}", "Official refrigerator filter light reset steps only, starting with the GE XWFE indicator.",
                                             body, [article_ld("Reset the refrigerator filter light", "/filters/reset-filter-light/"), faq_ld(faqs)],
                                             [("/", "Home"), ("/filters/", "Water filters"), ("/filters/reset-filter-light/", "Filter light")]))

def guide_washer_drain():
    path = "/guides/washer-drain-codes/"
    faqs = [
        ("Which washer code means the washer will not drain?",
         "On the pages checked for this guide, Samsung uses 5E, LG uses OE, Bosch uses E18, Whirlpool uses F9 E1 or F21, and Maytag uses drn. GE Appliances does not have a drain code on this site."),
        ("Can I use Samsung's drain hose depth on a Whirlpool washer?",
         "No. Samsung says 6 to 8 inches into the standpipe. Whirlpool's front load F9 E1 page says the hose must not extend more than 4.5 inches. Use the brand on the washer."),
        ("Is LG OE always a washer drain code?",
         "No. On an LG washer, OE means the washer cannot drain. On an LG dryer, LG lists OE as another name for drn, a full water container or a kinked dryer drain hose."),
    ]
    sources = [
        ("Samsung US support: washing machine will not drain", "https://www.samsung.com/us/support/troubleshoot/TSG10007110/"),
        ("Samsung US support: washing machine error codes", "https://www.samsung.com/us/support/troubleshoot/TSG10000997/"),
        ("LG US support: front load washer error code list", "https://www.lg.com/us/support/help-library/lg-front-load-washer-error-code-list--20155069413456"),
        ("Whirlpool Product Help: washer F9 E1", "https://producthelp.whirlpool.com/Laundry/Washers/Front_Load_Washers/Error_Codes/%22F%22_Error_Codes/F9_E1_-_Front_Load_Washer"),
        ("Whirlpool Product Help: washer F21 and F02", "https://producthelp.whirlpool.com/Laundry/Washers/Product_Info/Washer_Product_Assistance/What_is_an_F21_or_F02_Error_Code_on_a_Front_Load_Washer"),
        ("Bosch US support: washer error codes", "https://www.bosch-home.com/us/en/c/spotlight/blt341dacb48f00c362/owner-support/error-codes/washers"),
        ("Maytag Product Help: top load HE washer error codes", "https://producthelp.maytag.com/Laundry/Washers/Product_Info/Washer_Product_Assistance/Error_Codes_in_Top_Load_HE_Washers"),
        ("LG US support: dryer error code list", "https://www.lg.com/us/support/help-library/lg-dryer-error-code-list--20154710772482"),
    ]
    body = f'''<article class="prose wide"><h1>Washer drain codes by brand</h1>
{byline(TODAY6_H)}
<p class="answer">A washer that will not drain shows a different code on each brand. Samsung uses 5E, LG uses OE, Bosch uses E18, Whirlpool uses F9 E1 or F21, and Maytag uses drn. The hose numbers do not match across brands.</p>
{SAFETY}
<h2>Match the brand before the letters</h2>
<p>LG uses OE when a washer cannot drain. LG also lists OE as another name for drn on its dryers, where the water container is full or the dryer drain hose is kinked. Write down the brand and whether the machine is a washer or a dryer before you open a code page.</p>
<div class="tablewrap"><table class="list"><thead><tr><th>Brand</th><th>Drain code</th><th>What the maker says</th></tr></thead><tbody>
<tr><td>Samsung</td><td><a href="/codes/samsung/washer/5e/">5E</a>, also 5C, nd, SE, SC</td><td>Water is not draining at the correct speed, or not at all.</td></tr>
<tr><td>LG</td><td><a href="/codes/lg/washer/oe/">OE</a>, also E03, E21</td><td>The washer cannot drain. A kinked hose or a clogged pump filter can cause it.</td></tr>
<tr><td>Bosch</td><td><a href="/codes/bosch/washer/e18/">E18</a>, also F18</td><td>The drainage hose is blocked or kinked. Bosch warns the water may be very hot.</td></tr>
<tr><td>Whirlpool</td><td><a href="/codes/whirlpool/washer/f9-e1/">F9 E1</a></td><td>Long drain. Some top load displays show drn.</td></tr>
<tr><td>Whirlpool</td><td><a href="/codes/whirlpool/washer/f21/">F21</a>, also F02</td><td>Drain time is longer than expected. That page adds HE detergent.</td></tr>
<tr><td>Maytag</td><td><a href="/codes/maytag/washer/#drn">drn</a></td><td>The washer is not draining properly. Maytag says this can be an installation problem.</td></tr>
</tbody></table></div>
<p>GE Appliances has no washer drain code on this site. Its washer page lists IE, UE, dE, and FE. If a GE washer will not drain and shows none of those, use the manual for that model.</p>
<h2>The drain hose numbers disagree</h2>
<p>Samsung's will not drain guide says the hose should sit 6 to 8 inches into the standpipe or sink, stay secured, not form an airtight seal, and not be kinked. The drain should be at least 18 inches high, or 24 inches for a wash basin, and not higher than 96 inches, or 35 inches for a wash basin. Samsung says not to use a drain hose extension kit, and not to remove the screw that holds the hose to the back of the washer.</p>
<p>Whirlpool's front load F9 E1 page goes the other way on insertion. The hose must not extend more than 4.5 inches (113 mm) into the standpipe or laundry tub, because water can siphon back. Whirlpool asks for the U shaped hose form, says not to tape the hose into the pipe, and says there must be an air gap. The maximum height on that page is 96 inches from the bottom of the washer.</p>
<p>A hose pushed 7 inches into the standpipe is inside Samsung's range and past Whirlpool's limit. LG's washer OE page does not give a measurement. It says to straighten or clear the hose. Bosch E18 says to check the hose for kinks. Maytag's drn entry says to check the drain installation against the manual.</p>
<h2>Pump filter, suds, and level</h2>
<p>Samsung says to clean the pump filter on a front load washer, and that top load washers do not have a removable pump filter. Let hot water cool for about an hour first. LG says to run spin only and listen for the pump before cleaning the filter, and to run Tub Clean if suds caused OE. Whirlpool says to clean the drain pump filter on models that have one, behind the bottom dispenser drawer, and to clear the small drain holes in the door seal. Whirlpool's F21 page says to use only HE detergent.</p>
<p>Samsung lists levelling as a 5E check. A washer that is not level may not drain correctly. Other brands more often tie levelling to an unbalanced load, such as Samsung UE or Maytag Ofb. Water still in the drum is a drain problem. Water gone and a drum that will not spin is more often a balance problem.</p>
<h2>When the maker says to stop</h2>
<p>If the hose is clear, the filter is clean, and the code returns, each of these makers says to contact service. None of these pages tell an owner to replace the drain pump.</p>
{faq_html(faqs)}
{sources_html(sources, f"Samsung drain guide, LG washer list, Whirlpool F9 E1, Bosch washer codes, and Maytag washer codes reread {TODAY6_H}. Which Error Code is not affiliated with these makers.")}
<p><a href="/appliances/washers/">Washer codes by brand</a> · <a href="/guides/dishwasher-not-draining-codes/">Dishwasher drain codes</a> · <a href="/guides/safety/">Safety notes</a></p>
</article>'''
    write(path, page(path, "Washer Drain Codes: 5E, OE, E18, F9 E1",
                    "Washer drain codes by brand. Samsung 5E, LG OE, Bosch E18, and Whirlpool F9 E1 do not share one hose measurement.",
                    body, [article_ld("Washer drain codes by brand", path, "washer drain codes", published=TODAY6, modified=TODAY6), faq_ld(faqs)],
                    [("/", "Home"), ("/guides/washer-drain-codes/", "Washer drain codes")], lastmod=TODAY6))

def guide_dishwasher_drain():
    path = "/guides/dishwasher-not-draining-codes/"
    faqs = [
        ("Which dishwasher code means it will not drain?",
         "On the pages checked here, Samsung uses 5E, LG uses OE, Bosch uses E22, Whirlpool and KitchenAid use F9E1, and GE Appliances uses C1, C3, or FTD."),
        ("Is standing water under the filter always a fault?",
         "LG says standing water below the filter is normal because it traps sewer smells. If water stays above the filter, LG says to request service."),
        ("Should I clear the code before I check the drain?",
         "Samsung says to follow the not draining guide before any reset, because clearing the code first leaves the cause in place."),
    ]
    sources = [
        ("Samsung US support: dishwasher error codes", "https://www.samsung.com/us/support/troubleshoot/TSG10004499/"),
        ("LG US support: dishwasher error codes", "https://www.lg.com/us/support/help-library/lg-dishwasher-guide-to-error-codes--20154823515108"),
        ("Bosch US support: dishwasher error codes", "https://www.bosch-home.com/us/en/c/spotlight/blta5a02e4f244618c3/owner-support/error-codes/dishwashers"),
        ("GE Appliances: dishwasher fault codes", "https://products.geappliances.com/appliance/gea-support-search-content?contentId=16673"),
        ("Whirlpool Product Help: dishwasher F9E1", "https://producthelp.whirlpool.com/Dishwashers/Dishwasher/Error_Code_or_Flashing_Lights/Error_Codes/F9E1_-_Dishwasher"),
        ("KitchenAid Product Help: dishwasher error codes", "https://producthelp.kitchenaid.com/Dishwashers/Product_Info/Dishwasher_Product_Assistance/Dishwasher_Error_Codes_-_Reading"),
    ]
    body = f'''<article class="prose wide"><h1>Dishwasher drain codes by brand</h1>
{byline(TODAY6_H)}
<p class="answer">Standing water after a cycle usually means the drain path is blocked. Samsung shows 5E, LG shows OE, Bosch shows E22, Whirlpool and KitchenAid show F9E1, and GE Appliances shows C1, C3, or FTD. The filter, hose, air gap, and disposer checks are similar. The details are not.</p>
{SAFETY}
<h2>Which code means the dishwasher is not draining</h2>
<div class="tablewrap"><table class="list"><thead><tr><th>Brand</th><th>Code</th><th>What the maker says</th></tr></thead><tbody>
<tr><td>Samsung</td><td><a href="/codes/samsung/dishwasher/5e/">5E</a>, also 5C, SE, SC</td><td>The dishwasher cannot drain. Follow Samsung's not draining guide before a reset.</td></tr>
<tr><td>LG</td><td><a href="/codes/lg/dishwasher/oe/">OE</a></td><td>The tub is not fully drained.</td></tr>
<tr><td>Bosch</td><td><a href="/codes/bosch/dishwasher/e22/">E22</a></td><td>Blocked filter, or a blocked pump cover, kinked pump hose, or clogged air gap or drain hose.</td></tr>
<tr><td>Whirlpool</td><td><a href="/codes/whirlpool/dishwasher/f9e1/">F9E1</a></td><td>Long drain. The dishwasher is not draining.</td></tr>
<tr><td>KitchenAid</td><td><a href="/codes/kitchenaid/dishwasher/f9e1/">F9E1</a></td><td>Long drain. Clean the filter, hose, disposer, and air gap.</td></tr>
<tr><td>GE Appliances</td><td><a href="/codes/ge/dishwasher/c1/">C1</a></td><td>Pump out during drain exceeded 2 minutes. Clean the air gap, hose, and disposer.</td></tr>
<tr><td>GE Appliances</td><td><a href="/codes/ge/dishwasher/ftd/">FTD</a>, also F56</td><td>Failure to drain. Check the drain hose, air gap, and disposer.</td></tr>
<tr><td>GE Appliances</td><td><a href="/codes/ge/dishwasher/#c3">C3</a></td><td>The dishwasher will not drain. GE lists a 30 second breaker reset.</td></tr>
</tbody></table></div>
<p>Lookalikes matter. Whirlpool's washer drain code is F9 E1 with a space. The dishwasher code is F9E1. GE C4 is not a simple drain failure: GE says the machine filled twice after a power failure, and lists a stuck float or a clogged drain or sump. Bosch E15 is water in the base, not a drain code. Bosch says to turn off the water inflow and contact support.</p>
<h2>Some water at the bottom is normal on LG</h2>
<p>LG says standing water below the filter is normal because it traps sewer smells. If water stays above the filter, request service. LG also says to clean the filter about once every one or two weeks, and to wait 30 minutes after a cycle so the tub is not hot. The hose end should sit at least 30 cm above the floor.</p>
<h2>Filter, hose, air gap, disposer</h2>
<p>Bosch E22 says to wash the filter under running water with mild soap and a soft brush. If the drain pump is blocked or the cover is loose, clear standing water and debris and click the cover shut. Then check the pump hose, the air gap, and the drain hose. KitchenAid F9E1 starts with the filter, then the hose from the dishwasher to the sink. On a new disposer install, the knockout plug has to be removed. If there is an air gap, KitchenAid says to use that air gap maker's instructions.</p>
<p>GE C1 says to clean the air gap, replace or reposition the hose, and run the disposer. GE C3 lists only a 30 second breaker disconnect. Whirlpool F9E1 covers the filter, hose, disposer knockout plug, and air gap. Samsung's 5E entry points to Samsung's not draining guide and says not to reset the code first.</p>
<h2>When to stop</h2>
<p>If the filter is clean, the hose is straight, the air gap and disposer are clear, and the code returns, contact the manufacturer or a technician. Do not replace a drain pump from a video. If water is reaching the floor, shut the supply under the sink.</p>
{faq_html(faqs)}
{sources_html(sources, f"Samsung, LG, Bosch, GE Appliances, Whirlpool, and KitchenAid dishwasher pages reread {TODAY6_H}. Which Error Code is not affiliated with these makers.")}
<p><a href="/appliances/dishwashers/">Dishwasher codes by brand</a> · <a href="/guides/washer-drain-codes/">Washer drain codes</a> · <a href="/guides/safety/">Safety notes</a></p>
</article>'''
    write(path, page(path, "Dishwasher Drain Codes: 5E, OE, E22, F9E1",
                    "Dishwasher drain codes by brand. Samsung 5E, LG OE, Bosch E22, Whirlpool F9E1, and GE C1 or FTD.",
                    body, [article_ld("Dishwasher drain codes by brand", path, "dishwasher drain codes", published=TODAY6, modified=TODAY6), faq_ld(faqs)],
                    [("/", "Home"), ("/guides/dishwasher-not-draining-codes/", "Dishwasher drain codes")], lastmod=TODAY6))

def guide_safety():
    faqs = [
        ("Should I unplug the appliance before I look up a code?", "You can read the code with the appliance on. Unplug it, or switch off the breaker, before you pull it out, remove a panel, or clean a filter."),
        ("When do I shut the gas off?", "Shut the gas supply off before any inspection past the checks the manufacturer published for that code. Do not open a gas valve, igniter, or gas line. If you smell gas, leave and call your gas utility."),
        ("Does a range need an anti-tip bracket?", "Yes for freestanding and slide-in ranges that ship with one. The U.S. Consumer Product Safety Commission (CPSC) says to confirm the bracket is fixed to the wall or floor and that the range stays engaged in it, and not to stand on an open oven door or put heavy items on it."),
        ("The code is not on this site. What now?", "Use the manual for your model or the manufacturer's support page. We would rather omit a code than guess. You can send us the model and the official page from the contact form."),
    ]
    mid_reads = next_reads([
        ("/appliances/ovens/", "Oven error codes by brand", "Samsung, GE Appliances, Whirlpool, and other oven hubs on this site.", None),
        ("/codes/ge/oven/", "GE Appliances oven codes", "F0, Loc Door, Bad Line, and the other GE oven codes we verified.", None),
        ("/codes/samsung/oven/", "Samsung oven codes", "C-24, C-F0, door, and the other Samsung range codes we verified.", None),
    ], "Related oven pages", hid="nr-mid")
    end_reads = next_reads([
        ("/codes/whirlpool/oven/", "Whirlpool oven F1 E1", "Whirlpool's published reset for range F1 E1, and when it says to call service.", None),
        ("/brands/lg/", "LG error codes", "LG washer, dryer, dishwasher, and refrigerator codes already on this site.", None),
        ("/codes/", "All error code pages", "Browse every brand and appliance listing we have checked.", None),
        ("/filters/", "Refrigerator water filter finder", "Official cartridge numbers only, cited to the manufacturer.", None),
    ], "Keep reading", hid="nr-end")
    compare = compare_box(
        "Check another appliance type",
        [
            ("/appliances/ovens/", "Oven and range codes"),
            ("/appliances/dryers/", "Dryer codes (gas shutoff notes)"),
            ("/appliances/washers/", "Washer codes"),
            ("/codes/", "All brands and codes"),
        ],
        "Safety steps differ by machine. Open the type that matches yours, then the brand printed on it.",
    )
    body = f'''<article class="prose"><h1>Safety notes for error codes</h1>
{byline(TODAY3_H)}
<p class="answer">Read the code, then do only the checks the manufacturer published. Unplug the appliance before you move it. Shut the gas off before you go further on a gas dryer or range. On a freestanding range, confirm the anti-tip bracket before you pull the unit out.</p>
{SAFETY}
<h2>Electricity</h2>
<p>Many resets on the cited pages are a short power cut at the plug or the breaker. That is a control reset, not a repair. Do not bypass a breaker or a lid lock. A washer or dishwasher that is full of water can still be dangerous after you unplug it. Let hot water cool before you open a drain filter. Samsung and Bosch both warn that drain water can still be hot.</p>
<h2>Gas</h2>
<p>Gas dryers and gas ranges need the supply valve shut off before any inspection past the published check. <a href="/brands/lg/">LG</a>'s gAS dryer code, for example, only tells you to confirm the valve is on and the line is not kinked. It does not tell you to open the burner. If you smell gas, do not look for the leak with a flame or a spark. Leave and call the gas utility.</p>
{compare}
<h2>Range tip-over (CPSC)</h2>
<p>Before you slide a freestanding or slide-in range out to read a label or clear a vent, check the anti-tip bracket. The <a href="https://www.cpsc.gov/s3fs-public/5007.pdf" rel="nofollow noopener" target="_blank">U.S. Consumer Product Safety Commission range tip-over alert (Publication 5007)</a> says the bracket should be fixed to the wall or floor and the range should stay held in it. CPSC also says not to leave children unsupervised in the kitchen, not to put heavy items on an open oven door, and not to use the open door as a step or to stand. If the bracket is missing, ask the range maker whether your model should have one. Some makers will send a replacement. This site does not publish gas line, sealed system, or electrical repair steps past the manufacturer checks on each code page.</p>
{mid_reads}
<h2>Water</h2>
<p>If a code means a leak or an overfill, shut the supply valve. Do not keep the cycle running. A filter part number is a separate question from a sensor code. Use the <a href="/filters/">filter finder</a> only for cartridges the manufacturer names.</p>
<h2>Refrigerators</h2>
<p>Samsung's refrigerator code page says not to unplug the refrigerator, and not to clear the code from the panel, unless the steps for that code say to. Food safety matters if the freezer is warm. Move food when a code such as GE FF says the temperature is rising.</p>
{faq_html(faqs)}
{sources_html([
    ("U.S. CPSC: Range Tipover Safety Alert (Publication 5007)", "https://www.cpsc.gov/s3fs-public/5007.pdf"),
    ("Samsung refrigerator error codes", "https://www.samsung.com/us/support/troubleshoot/TSG10007315/"),
    ("LG dryer error codes, including gAS", "https://www.lg.com/us/support/help-library/lg-dryer-error-code-list--20154710772482"),
    ("Samsung washer will not drain", "https://www.samsung.com/us/support/troubleshoot/TSG10007110/"),
], f"Retrieved {TODAY3_H}. CPSC Publication 5007 checked {TODAY3_H}.")}
{end_reads}
<p><a href="/codes/">Browse error codes</a> · <a href="/appliances/ovens/">Oven brands</a> · <a href="/methodology/">Sources and methods</a></p>
</article>'''
    write("/guides/safety/", page("/guides/safety/", f"Appliance Error Code Safety | {BRAND}", "Unplug, shut off gas, and check the range anti-tip bracket before you go past the manufacturer's published checks.",
                                 body, [article_ld("Appliance error code safety", "/guides/safety/", published=TODAY, modified=TODAY3), faq_ld(faqs)],
                                 [("/", "Home"), ("/guides/safety/", "Safety")], lastmod=TODAY3))

def simple(path, title, desc, h1, inner, crumb, faqs=None):
    ld = [article_ld(h1, path)]
    extra = ""
    if faqs:
        extra = faq_html(faqs)
        ld.append(faq_ld(faqs))
    body = f'<article class="prose"><h1>{E(h1)}</h1>{inner}{extra}</article>'
    write(path, page(path, title, desc, body, ld, [("/", "Home"), (path, crumb)]))

def about_legal():
    about_body = f'''<article class="prose"><h1>About Which Error Code</h1>
{byline(TODAY6_H)}
<p>{BRAND} is an independent guide to home appliance error codes and to the official refrigerator water filter number. Each code page answers three things: what the manufacturer says the code means, which checks that manufacturer publishes for an owner, and when the maker says to stop and call a technician.</p>
<h2>What we cover</h2>
<p>Washers, dryers, dishwashers, refrigerators, and ovens from Samsung, LG, GE Appliances, Whirlpool, Maytag, KitchenAid, and Bosch, where we have read an official page. Filter pages cover cartridges whose official product page we have read. Two guides compare drain codes across brands, because the same letters do not mean the same check on every machine.</p>
<h2>Why the brand comes first</h2>
<p>Appliance codes are not a shared standard. Samsung washer 4C is a fill fault. LG washer OE is a drain fault. GE washer IE is a fill fault with a 4 minute control lock. Whirlpool washer F9 E1 limits drain hose insertion to 4.5 inches. Samsung's washer drain guide says 6 to 8 inches. A page that ignores the brand can send you to the wrong hose rule.</p>
<h2>How a code gets onto the site</h2>
<p>A code is added only after the manufacturer's support page or manual has been read. The page names that source and the date it was read. Repair blogs, parts shops, forums, and videos are not sources. If the maker gives no owner procedure, the page says that and stops.</p>
<h2>Independence</h2>
<p>{BRAND} is not affiliated with, endorsed by, or sponsored by any appliance maker. Brand names are plain text. We do not show logos, sell parts, or book repairs.</p>
<p>See <a href="/methodology/">sources and methods</a>. Send a correction from the <a href="/contact/">contact page</a>.</p></article>'''
    write("/about/", page("/about/", f"About {BRAND}", "Who runs Which Error Code, how codes are checked against manufacturer pages, and how to send a correction.",
                         about_body, article_ld("About Which Error Code", "/about/", published=TODAY, modified=TODAY6),
                         [("/", "Home"), ("/about/", "About")], lastmod=TODAY6))
    simple("/methodology/", f"Sources and Methods | {BRAND}", "How Which Error Code checks error codes and water filter numbers.", "Sources and methods", f'''
{byline()}
<h2>Error codes</h2>
<p>A code is added only when it appears on the manufacturer's support page or in the manufacturer's manual. The page on this site names that source. We paraphrase the steps. We do not copy the manual. If the official page says the code means different things on different models, we say that and stop.</p>
<h2>What we leave out</h2>
<p>Repair blogs, parts sellers, and videos are not sources for a code or a part number. A code that is missing here is missing on purpose. Frigidaire, several Bosch and KitchenAid appliance types, and several filter model numbers are in that gap for this version.</p>
<h2>Filters</h2>
<p>A filter page uses the manufacturer's product page or performance sheet. We do not copy a compatibility chart from another site. A refrigerator model is listed only when the official page lists it. Third party compatible filters are omitted unless the manufacturer says they are approved.</p>
<h2>Safety</h2>
<p>The unplug and gas notes are our safety framing. They are separate from the manufacturer's steps, and the page says so when the manufacturer gives a different instruction, as Samsung does for many refrigerator codes.</p>
<h2>Dates</h2>
<p>Last verified is the date we read the source. Pages reread on {TODAY6_H} carry that date. We change the date when the content changes, not on every rebuild.</p>
<p><a href="/contact/">Report an error</a>.</p>''', "Sources and methods")
    simple("/image-policy/", f"Image Policy | {BRAND}", "How Which Error Code handles images and trademarks.", "Image policy", f'''
<p>Last updated {TODAY_H}.</p>
<h2>Images</h2>
<p>The mark in the header, the favicon, and the social image are original graphics we made. They are not brand logos. Article thumbnails are original AI-generated news-photo style images hosted on this site under <code>/assets/photos/</code>, including <code>/assets/photos/oven-control-panel.webp</code> and <code>/assets/photos/dishwasher-control-panel.webp</code>.</p>
<h2>AI generated images</h2>
<p>Each article thumbnail carries a visible "AI-generated image" credit and a link to this page. The images do not depict real identifiable people and are never presented as a photograph of a named appliance or a real household.</p>
<h2>Logos and trademarks</h2>
<p>We do not display appliance brand logos. Names are used only to identify the product.</p>
<p>See <a href="/copyright/">copyright</a> or <a href="/contact/">contact</a> if you believe an image uses your work.</p>''', "Image policy")
    contact = f'''{byline()}
<p>Questions and corrections go to <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>. Include the page address, the code or part number, and a link to the manufacturer page if you have one.</p>
<h2>Send a message</h2>
<p class="form-status" id="contact-status" role="status" hidden></p>
<form class="contact" id="contact-form" action="{FORM_ENDPOINT}" method="POST">
<input type="hidden" name="_subject" value="Which Error Code contact">
<input type="hidden" name="_template" value="table">
<input type="hidden" name="_next" value="{BASE}contact/?sent=1">
<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<input type="hidden" name="_captcha" value="false">
<label for="name">Name</label><input id="name" type="text" name="name" required autocomplete="name">
<label for="email">Email</label><input id="email" type="email" name="email" required autocomplete="email">
<label for="message">Message</label><textarea id="message" name="message" rows="6" required></textarea>
<button class="btn" type="submit">Send message</button></form>
<p class="note">The form is delivered by FormSubmit to {CONTACT_EMAIL}. You can also use the email link above. See the <a href="/privacy/">privacy policy</a>.</p>'''
    simple("/contact/", f"Contact {BRAND}", "Contact Which Error Code at joshuaofisrael@gmail.com with a correction or a question.", "Contact us", contact, "Contact")
    D = TODAY_H
    legal = {
        "/terms/": ("Terms of Use", f'''<p>Last updated {D}. These terms govern your use of whicherrorcode.com, operated under the name Which Error Code. {LEGAL_LINE} By using the site you agree to these terms.</p>
<h2>Information only</h2><p>The site gives general information from cited manufacturer pages. It is not a repair service, and it is not engineering or professional advice. Appliance makers change codes and part numbers. Follow the manual for your model, and hire a qualified technician for repairs.</p>
<h2>Accuracy</h2><p>We cite our sources and we omit what we cannot verify. We do not warrant that a page is complete or current.</p>
<h2>Acceptable use</h2><p>You may link to pages for personal, non commercial use. You may not scrape the site in bulk, republish our original text, misuse the contact form, or try to disrupt the site.</p>
<h2>Intellectual property</h2><p>Original text, design, and compilations belong to Joshua Israel Ventures LLC. Appliance names and trademarks belong to their owners and are used only to identify products. That use does not imply affiliation or endorsement.</p>
<h2>Third party services</h2><p>We link to manufacturer sites and we use GitHub Pages, Cloudflare, and FormSubmit. If you accept analytics on the launch site, Google Analytics 4 loads as well. We are not responsible for their content or practices.</p>
<h2>Disclaimer of warranties and limitation of liability</h2><p>The site is provided as is and as available. To the fullest extent permitted by law, Joshua Israel Ventures LLC disclaims all warranties and will not be liable for indirect, incidental, special, consequential, or punitive damages, or for a loss from your use of the site or from a repair you attempt. Our total liability for any claim relating to the site is limited to 100 US dollars.</p>
<h2>Indemnity</h2><p>You agree to indemnify Joshua Israel Ventures LLC against claims arising from your misuse of the site or your breach of these terms.</p>
<h2>Governing law</h2><p>These terms are governed by the laws of the State of Florida, United States, without regard to conflict of law rules. Courts in Florida have jurisdiction, and you consent to it.</p>
<h2>Changes</h2><p>We may update these terms. The date above is the latest version. Questions: <a href="/contact/">contact</a>.</p>'''),
        "/privacy/": ("Privacy Policy", f'''<p>Last updated {TODAY6_H}. This policy explains how Which Error Code, whicherrorcode.com, handles information. {LEGAL_LINE}</p>
<h2 id="analytics">Analytics</h2><p>When the site is on its own domain, launch pages can load two analytics tools.</p>
<p>Cloudflare Web Analytics counts page views. It does not use cookies and it does not track you across other sites. The beacon loads with each launch page.</p>
<p>Google Analytics 4 (GA4) stays off until you accept the banner. Consent Mode v2 starts with analytics storage, ad storage, ad user data, and ad personalization denied. The GA4 script is requested only after you accept. Reject leaves that script unloaded. Cookie settings in the footer opens the same choice. Accept allows analytics storage on this site only. Ad storage, ad user data, and ad personalization stay denied until we show ad units that need them. The preview build does not include the Cloudflare beacon or the GA4 script. The site owner pastes the measurement id into the launch build before those hits are sent.</p>
<h2>Contact</h2><p>If you email {CONTACT_EMAIL} or use the contact form, we receive your name, email address, and message so we can reply. The form is handled by FormSubmit. We keep messages only as long as we need them to respond.</p>
<h2 id="advertising">Advertising</h2><p>Which Error Code does not show ads and does not load an advertising script on this version. The ads.txt file is kept in place and is empty while advertising is off. See the <a href="/ad-disclosure/">advertising disclosure</a> and <a href="/ads.txt">ads.txt</a>.</p>
<h2>Google advertising cookies and your choices</h2><p>This version does not use advertising cookies. If ads are added later, this policy will say so before those ads appear. You can still review Google's advertising controls at <a href="https://adssettings.google.com/" rel="nofollow noopener">Google Ads Settings</a> and <a href="https://www.aboutads.info/choices/" rel="nofollow noopener">aboutads.info/choices</a>.</p>
<h2>Cookies</h2><p>These pages do not set their own cookies. Cloudflare Web Analytics does not use cookies. Your banner choice is stored in this browser's local storage, not in a cookie. If you accept Google Analytics 4, Google may set analytics cookies for this site. Choose Reject, or open Cookie settings and reject later, and the GA4 script is not requested.</p>
<h2>Hosting</h2><p>The site is hosted on GitHub Pages, which may log IP addresses for security.</p>
<h2>Your rights</h2><p>You can ask us to access, correct, or delete personal information we hold. Use the <a href="/contact/">contact page</a>. Residents of some states and countries have additional rights, which we will honor.</p>
<h2>Children</h2><p>The site is a general audience site and is not directed at children under 13. We do not knowingly collect personal information from children.</p>
<h2>Changes</h2><p>We will post changes on this page with a new date.</p>'''),
        "/disclaimer/": ("Disclaimer", f'''<p>Last updated {D}. {LEGAL_LINE}</p>
<h2>Not affiliated with any appliance maker</h2><p>Which Error Code is independent. It is not affiliated with, endorsed by, or sponsored by Samsung, LG, GE Appliances, Whirlpool, Maytag, KitchenAid, Bosch, Frigidaire, or any other maker. Names are used only to identify products.</p>
<h2>Not a repair manual</h2><p>Pages repeat the checks a manufacturer has published and tell you when that page says to stop. They are not instructions to disassemble an appliance. Unplug power and shut off the gas before any inspection past those checks. If you smell gas, leave and call your gas utility.</p>
<h2>Models differ</h2><p>A code can mean two things on two models. The manual for your model number wins over this site. Filter fit must be confirmed on the cartridge you remove and in the manual.</p>
<h2>Corrections</h2><p>Report a mistake on the <a href="/contact/">contact page</a>. We correct a verified mistake and we update the verified date.</p>
<h2>Limitation of liability</h2><p>To the extent permitted by law, Joshua Israel Ventures LLC is not liable for a loss that comes from relying on this site. See the <a href="/terms/">terms of use</a>.</p>'''),
        "/copyright/": ("Copyright and DMCA Policy", f'''<p>Last updated {D}. Original text, design, and compilations on Which Error Code are owned by Joshua Israel Ventures LLC. Facts are cited to their sources. {LEGAL_LINE} See the <a href="/image-policy/">image policy</a>.</p>
<h2>Reporting infringement</h2><p>If you believe material on this site infringes your copyright, use the <a href="/contact/">contact form</a> and include your name and contact details, a description of the work, the URL on our site, a statement that you have a good faith belief the use is not authorized, a statement under penalty of perjury that the notice is accurate and that you are the owner or authorized to act, and your physical or electronic signature. We will review notices and remove or disable material when that is the right step.</p>
<h2>Counter notice</h2><p>If your material was removed and you believe that was a mistake, you may send a counter notice through the contact form with the details required by 17 U.S.C. section 512(g).</p>
<h2>Repeat infringement</h2><p>We will act against repeat infringement when that is appropriate.</p>'''),
        "/ad-disclosure/": ("Advertising and Affiliate Disclosure", f'''<p>Last updated {TODAY6_H}. {LEGAL_LINE} Which Error Code is free to use. The site has no affiliate links.</p>
<h2>Advertising</h2><p>This version does not show ads and does not load an advertising script. The <a href="/ads.txt">ads.txt</a> file stays published and is empty while advertising is off. If ads are added later, they will be labeled, and this page and the <a href="/privacy/#advertising">privacy policy</a> will say so first.</p>
<h2>Editorial independence</h2><p>No appliance maker pays for a code to be added or removed. Questions: <a href="/contact/">contact</a>.</p>'''),
    }
    for p, (t, inner) in legal.items():
        body = f'<article class="prose"><h1>{E(t)}</h1>{inner}<p class="legal-line">{LEGAL_LINE}</p></article>'
        lm = TODAY6 if p in ("/privacy/", "/ad-disclosure/") else None
        write(p, page(p, f"{t} | {BRAND}", clip(f"{t} for Which Error Code, an independent guide to appliance error codes and water filters."), body,
                      article_ld(t, p, published=TODAY, modified=lm or TODAY), [("/", "Home"), (p, t)], lastmod=lm))

def not_found():
    body = '<h1>Page not found</h1><p>That page is not on this site. Try the <a href="/codes/">error code list</a> or the <a href="/filters/">water filter finder</a>.</p>'
    html_page = page("/404.html", f"Page not found | {BRAND}", "That page is not on Which Error Code.", body, noindex=True)
    with open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8") as f:
        f.write(html_page)

def png(path, w, h, rgb):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw.extend(rgb(x, y))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    blob = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(blob)

def images():
    def logo_px(x, y):
        # 64 view scaled to 256
        nx, ny = x / 256, y / 256
        if 0.08 < nx < 0.92 and 0.08 < ny < 0.92:
            if 0.22 < nx < 0.78 and 0.22 < ny < 0.62:
                return (230, 244, 241)
            if 0.22 < nx < 0.78 and 0.70 < ny < 0.80:
                return (255, 179, 71)
            return (11, 57, 84)
        return (11, 57, 84)
    png(os.path.join(ROOT, "logo.png"), 256, 256, logo_px)
    def og_px(x, y):
        if y < 80 or y > 550:
            return (11, 57, 84)
        if 180 < x < 1020 and 160 < y < 470:
            return (230, 244, 241)
        return (247, 251, 251)
    png(os.path.join(ROOT, "og.png"), 1200, 630, og_px)
    svg = LOGO.replace('width="34" height="34" ', 'xmlns="http://www.w3.org/2000/svg" ').replace(' aria-hidden="true" focusable="false"', "")
    with open(os.path.join(ROOT, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(svg)

def extras():
    with open(os.path.join(ROOT, "CNAME"), "w", encoding="utf-8") as f:
        f.write("whicherrorcode.com\n")
    with open(os.path.join(ROOT, f"{INDEXNOW_KEY}.txt"), "w", encoding="utf-8") as f:
        f.write(INDEXNOW_KEY)
    # AdSense ads.txt (publisher verification). Not a sitemap URL.
    with open(os.path.join(ROOT, "ads.txt"), "w", encoding="utf-8") as f:
        f.write("")  # AdSense detached 21 Nov 2026 until the account is approved (see seo-central/site-seo-rules.md). Do not re-add.
    bots = ["*", "Googlebot", "Bingbot", "Mediapartners-Google", "OAI-SearchBot", "ChatGPT-User", "GPTBot",
            "PerplexityBot", "Perplexity-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
            "Google-Extended", "Applebot", "Applebot-Extended", "DuckAssistBot", "Amazonbot", "CCBot", "Bytespider"]
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + f"Sitemap: {BASE}sitemap.xml\n")
    # stable order
    pages = sorted(set(PAGES), key=lambda p: p[0])
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for p, m in pages:
            f.write(f"<url><loc>{url(p)}</loc><lastmod>{m}</lastmod></url>\n")
        f.write("</urlset>\n")
    lines = [f"# {BRAND}", "",
             f"> Which Error Code (whicherrorcode.com) explains home appliance error codes and official refrigerator water filter numbers. Every code is cited to the manufacturer. Last verified {TODAY3_H}.",
             "",
             "Independent. Not affiliated with any appliance maker. Unplug the appliance and shut off the gas before any inspection past the published checks.",
             "",
             "## Start here",
             f"- [Home]({url('/')})",
             f"- [All error codes]({url('/codes/')})",
             f"- [Water filters]({url('/filters/')})",
             f"- [Safety]({url('/guides/safety/')})",
             f"- [Washer drain codes]({url('/guides/washer-drain-codes/')})",
             f"- [Dishwasher drain codes]({url('/guides/dishwasher-not-draining-codes/')})",
             f"- [Sources and methods]({url('/methodology/')})",
             "",
             "## Brand and appliance pages"]
    for brand, appl, rows in GROUPS:
        lines.append(f"- [{BNAME[brand]} {ANAME[appl].lower()} codes]({url(listing_path(brand, appl))})")
    lines.append("")
    lines.append("## Single codes")
    for r in ROWS:
        if r["individual"]:
            lines.append(f"- [{BNAME[r['brand']]} {ANAME[r['appl']].lower()} {r['code']}]({url(code_path(r))})")
    lines.append("")
    lines.append("## Filters")
    lines.append(f"- [Filter finder]({url('/filters/')})")
    for f in FILTERS:
        lines.append(f"- [{f['sku']}]({url('/filters/' + f['slug'] + '/')})")
    lines.append(f"- [Filter light reset]({url('/filters/reset-filter-light/')})")
    with open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(ROOT, "_config.yml"), "w", encoding="utf-8") as f:
        f.write("include: [CNAME]\nexclude: [README.md, LAUNCH-NOTES.md, _build, deploy.sh, indexnow.sh, legal, .gitignore]\n")

def search_index():
    data = []
    for r in ROWS:
        data.append({
            "code": r["code"],
            "aliases": " ".join(r["aliases"]),
            "brand": BNAME[r["brand"]],
            "appliance": ANAME[r["appl"]],
            "meaning": r["meaning"],
            "path": code_path(r) if r["individual"] else listing_path(r["brand"], r["appl"]) + "#" + r["slug"],
        })
    return json.dumps(data, ensure_ascii=False)

def _oven_reads(items, heading, hid):
    """Next-read cards. Oven articles pass OVEN_THUMB; an empty path draws no image."""
    packed = []
    for href, title, blurb in items:
        img = OVEN_THUMB if OVEN_THUMB and "/oven" in href else None
        packed.append((href, title, blurb, img))
    return next_reads(packed, heading, hid)

def whirlpool_oven_table(rows):
    body = []
    for r in rows:
        code_cell = f'<a href="{code_path(r)}">{E(r["code"])}</a>' if r["individual"] else E(r["code"])
        step = E(r["extra"]) if r["extra"] else "Breaker reset only."
        body.append(f'<tr id="{E(r["slug"])}"><td>{code_cell}</td><td>{E(r["meaning"])}</td><td>{step}</td></tr>')
    return ('<div class="tablewrap"><table class="list"><thead><tr>'
            "<th>Code</th><th>What that Whirlpool page says</th><th>Anything besides the reset</th>"
            "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>")

def whirlpool_oven_pages():
    """21 Nov 2026: range F codes opened on Whirlpool Product Help. Hub plus two full pages."""
    rows = [r for r in ROWS if r["brand"] == "whirlpool" and r["appl"] == "oven"]
    path = "/codes/whirlpool/oven/"
    index_src = ("Whirlpool Product Help: range codes that start with F",
                 "https://producthelp.whirlpool.com/Cooking/Wall_Ovens_and_Ranges/Ranges/Error_Codes/Starts_with_F")
    faqs = [
        ("What does a Whirlpool oven F code mean?",
         "It depends on the rest of the code. On the range pages opened 21 Nov 2026, Whirlpool gives almost every code the same owner step, a 1 minute breaker reset, and then names a different part. F1 E1 names the oven control. F2 E1 starts by asking whether the grates sit level. F3 E1 names the oven temperature sensor."),
        ("Should I replace the part Whirlpool names?",
         "No. Those pages tell you to reset power and to schedule service if the code comes back. They do not publish a procedure for replacing a control, a sensor, a latch, a fan, or an element. Unplug the appliance or switch off the breaker before you move the range. Shut the gas off before any inspection past the published reset."),
        ("Does this table cover a Whirlpool wall oven?",
         "No. This is the freestanding and slide-in range list. Whirlpool publishes wall oven codes separately, and that list was not opened on 21 Nov 2026. Use the manual for a wall oven."),
    ]
    mid = _oven_reads([
        ("/codes/whirlpool/oven/f2-e1/", "Whirlpool F2 E1", "The one F code that starts with the cooktop grates, while the range is cool."),
        ("/codes/whirlpool/oven/f1-e1/", "Whirlpool F1 E1", "Oven control or wiring. The same sentence as several other F1 codes, and not the sensor."),
        ("/codes/ge/oven/", "GE oven codes", "GE's F2 is an over-temperature code. GE's F0 and F1 name the keypanel."),
        ("/codes/samsung/oven/c-24/", "Samsung C-24", "Samsung's fast temperature rise is usually a blocked vent, not an F code."),
    ], "Open one of these next", "nr-mid")
    end = _oven_reads([
        ("/appliances/ovens/", "Oven codes by brand", "How Whirlpool, GE, and Samsung name different faults with similar letters."),
        ("/codes/ge/oven/loc-door/", "GE Loc Door", "A self-clean latch display with its own reset. Whirlpool's latch codes do not use those steps."),
        ("/guides/safety/", "Safety notes", "Unplug before you move a range. Shut the gas off before you go past the published check."),
        ("/brands/whirlpool/", "Whirlpool hub", "Washer, dryer, dishwasher, and refrigerator codes, separate from this range list."),
    ], "Keep reading", "nr-end")
    compare = compare_box(
        "Check another oven",
        [
            ("/codes/whirlpool/oven/f2-e1/", "Whirlpool F2 E1, the grate check"),
            ("/codes/whirlpool/oven/f1-e1/", "Whirlpool F1 E1, the oven control"),
            ("/codes/ge/oven/", "GE Appliances oven codes"),
            ("/codes/samsung/oven/", "Samsung oven codes"),
            ("/appliances/ovens/", "All oven brands"),
            ("/brands/lg/", "LG brand hub"),
        ],
        "A Whirlpool range code does not transfer to a GE oven, a Samsung oven, or an LG appliance.",
    )
    body = f'''<article class="prose wide"><h1>Whirlpool oven F codes</h1>
{byline(TODAY5_H)}
{article_thumb(OVEN_THUMB, "Unbranded oven control panel in ordinary indoor light")}
<div class="answer"><p>On the range pages Whirlpool publishes, an F code is not one fault. The owner step on nearly every page is the same: turn the breaker off for 1 minute, turn it back on, and watch for 1 minute. What changes is the part the page names. <a href="/codes/whirlpool/oven/f1-e1/">F1 E1</a> names the oven control. <a href="/codes/whirlpool/oven/f2-e1/">F2 E1</a> first asks whether the cooktop grates sit level. <a href="#f3-e1">F3 E1</a> names the oven temperature sensor. If the code returns, Whirlpool says to schedule service.</p></div>
{SAFETY}
<h2>The reset, written once</h2>
<p>Whirlpool's wording on these pages is: power the unit down by turning off the circuit breaker for one minute, power it back up, monitor the oven for one minute so the code does not display again, and verify that the oven operates. That is a control reset, not a repair. Do not open the control, the keypad, a temperature sensor, a door latch, a fan, a bake or broil element, or any wiring. If the range burns gas, shut the gas supply off before any inspection past that reset. If you smell gas, leave and call the gas utility. The <a href="/guides/safety/">safety notes</a> cover the same stop point, including the anti-tip bracket before you pull a range out.</p>
{mid}
<h2>The letter does not tell you the part</h2>
<p>F1 is a family, not a meaning. F1 E1, F1 E0, F1 E2, F1 E5, F1-7, F1-9, F1-E, F3, and F6 all say there may be a problem with the oven control or the associated wiring. F1 E7 and F1 E9 name the appliance control board instead. F03 and F04 say electronic oven control. F06 says electronic control. F0 E0 says a component of the oven control system. Treat those as different sentences, because Whirlpool wrote them that way.</p>
<p>The sensor sentence is a different group, and it includes codes that do not start with F3. F01, F02, F1, F1-1, F1-2, F1-3, F1-H, F1-L, F2, F3-1, F3 E0, and F3 E1 all name the oven temperature sensor, the control, or the wiring. F3 E2 adds the warming drawer sensor on a range that has one. F3 E3 names the sensor or the wiring and does not mention the control. A reader who only remembers "F3 means the sensor" will misread F3, which is the control sentence, and will miss F1 and F2, which are the sensor sentence.</p>
<p><a href="/codes/ge/oven/">GE's oven page</a> does not match this map. GE's F0, F1, F6, and F7 share one meaning, a keypanel problem, and GE says the keypanel often needs to be replaced. GE's F3 and F4 name the oven sensor. GE's F2 means the oven temperature exceeded a preset threshold. <a href="/codes/samsung/oven/">Samsung</a> does not use this F list at all. Samsung's <a href="/codes/samsung/oven/c-24/">C-24</a> is a temperature that rises faster than normal, and Samsung says that is generally a blocked vent. Use the brand printed on the appliance. The <a href="/appliances/ovens/">oven hub</a> puts those three side by side. <a href="/codes/lg/oven/">LG oven codes</a> are a separate list, cited to LG's range error page.</p>
<h2>Two checks that are not only the breaker</h2>
<p><a href="/codes/whirlpool/oven/f2-e1/">F2 E1</a> is the grate page. When the range is cool, rock each grate corner to corner and side to side. If it wobbles, it may be installed backwards, so switch the grates, then cycle power. The same page still names the user interface or keypad, the control, or the wiring. F2 E0 and F2 E2 through F2 E6 name that keypad sentence and skip the grates. Do not rock a hot grate.</p>
<p><a href="#f3-e4">F3 E4</a> and <a href="#f8">F8</a> are the meat probe. Both pages say to verify the probe is securely inserted in the receptacle, and both say the location may vary. Then do the breaker reset. F8 is not the cooling fan. The fan codes are F7 E5, F7 E6, F8 E0, and F8 E2. F8 E0 says the cooling fan speed is too low and mentions an airflow restriction. F8 E2 says the speed is too high and does not mention a restriction. Neither page tells you to open the fan.</p>
<h2>Door, heat, and Wi-Fi</h2>
<p>Latch wording is not identical, so the table keeps it. F5 names the oven door latch assembly and the door latch switches. F5 E1, F5 E2, and F5 E3 say main oven door latch assembly and the door switch. F7 E1 names only the door switch. F7 E0 names the latch assembly and does not name the switch. F9-1, F9-2, F9-3, F1-A, and F1-C name the oven door latch and the door lock switch. None of those pages publish the button sequence on the <a href="/codes/ge/oven/loc-door/">GE Loc Door</a> page. Do not force a locked door.</p>
<p><a href="#f5-e5">F5 E5</a> says the oven has not reached self-clean temperature after 30 minutes, and that there may be a problem with the door hinges or the door gasket. The only owner step is still the breaker reset. Do not take the door off. <a href="#fee6">FEE6</a> names the main cavity bake element. <a href="#fee7">FEE7</a> names the broil element. <a href="#fee8">FEE8</a> publishes the reset and names no part, so do not borrow the bake or broil meaning.</p>
<p><a href="#fc-e1">FC E1</a> says the range could not connect to the router, and that there is no link between the Wi-Fi module and the router. The page adds a router reset: if another Wi-Fi device works at the range, disconnect router power for 2 minutes, reconnect it, then disconnect the range for 2 minutes and reconnect. If the signal there is weak, Whirlpool says you can move the router, use a compatible extender, or contact the internet provider. <a href="#fc-e7">FC E7</a> says the missing link is between the Wi-Fi module and the internet, and it tells you to start a cycle after the breaker reset. <a href="#fc-e8">FC E8</a> is a registration error: enter the SAID number again, and select the right appliance type and model. The other FC codes on Whirlpool's index were not opened on 21 Nov 2026 and are not in the table.</p>
{compare}
<h2>Every range page opened on 21 Nov 2026</h2>
<p>Full pages exist only for <a href="/codes/whirlpool/oven/f1-e1/">F1 E1</a> and <a href="/codes/whirlpool/oven/f2-e1/">F2 E1</a>. F1 E1 already had a URL here. F2 E1 is the code with a check the others do not share. The rest stay in this table. Publishing a separate page for each breaker reset would be the same article with the code swapped. Whirlpool's index also lists FBE1 and FBE2. Those two pages were not opened, so they are not given a meaning here.</p>
{whirlpool_oven_table(rows)}
{faq_html(faqs)}
{sources_html([index_src] + unique_sources(rows), f"Each linked page was opened {TODAY5_H}. Wall oven codes, FBE1, FBE2, and the FC codes missing from the table were not opened. {BRAND} is not affiliated with Whirlpool.")}
{end}
<p><a href="/brands/whirlpool/">All Whirlpool pages</a> · <a href="/appliances/ovens/">All oven brands</a> · <a href="/codes/ge/oven/">GE oven codes</a> · <a href="/codes/samsung/oven/">Samsung oven codes</a> · <a href="/guides/safety/">Safety notes</a></p>
</article>'''
    desc = "Whirlpool range F codes opened 21 Nov 2026. F1 E1 is the oven control. F2 E1 checks the grates. F3 E1 is the sensor."
    write(path, page(path, "Whirlpool Oven F Codes: What Each One Names", desc, body,
                    [article_ld("Whirlpool oven F codes", path, "Whirlpool oven", published=TODAY, modified=TODAY5), faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), (path, "Whirlpool oven")], lastmod=TODAY5))
    _wp_f1e1_page()
    _wp_f2e1_page()

def _wp_f1e1_page():
    path = "/codes/whirlpool/oven/f1-e1/"
    r = next(x for x in ROWS if x["brand"] == "whirlpool" and x["appl"] == "oven" and x["code"] == "F1 E1")
    faqs = [
        ("What does Whirlpool oven F1 E1 mean?",
         "Whirlpool's range page says there may be a problem with the oven control, or the associated wiring. The same sentence is on F1 E0, F1 E2, F1 E5, F1-7, F1-9, F1-E, F3, and F6."),
        ("What should I do for F1 E1?",
         "Turn the breaker off for 1 minute, turn it back on, watch for 1 minute, and confirm the oven operates. Unplug the appliance before you move it. If the code returns, schedule service. Do not open the control."),
        ("Is F1 E1 the temperature sensor?",
         "No. The sensor sentence is on F3 E1 and on several codes that do not look like F3, including F1 and F2. F1 E1 is the control sentence. F2 E1 is the grate check."),
    ]
    mid = _oven_reads([
        ("/codes/whirlpool/oven/f2-e1/", "Whirlpool F2 E1", "Check the grates while the range is cool, then reset power."),
        ("/codes/whirlpool/oven/#f3-e1", "Whirlpool F3 E1", "The sensor sentence, in the range table. It is not this page."),
        ("/codes/ge/oven/", "GE F0 and F1", "GE groups F0 and F1 as a keypanel fault and often a keypanel replacement."),
        ("/codes/samsung/oven/c-f0/", "Samsung C-F0", "A communication error, with a firmware note on three induction model families."),
    ], "Codes people mix up with F1 E1", "nr-mid")
    end = _oven_reads([
        ("/codes/whirlpool/oven/", "All Whirlpool range F codes", "The table of every range page opened 21 Nov 2026, including the ones that share this sentence."),
        ("/appliances/ovens/", "Oven codes by brand", "Whirlpool, GE, and Samsung do not share an F-code dictionary."),
        ("/guides/safety/", "Safety notes", "Shut the gas off before you go past a published reset on a gas range."),
        ("/brands/whirlpool/", "Whirlpool hub", "The washer drain codes are a different article."),
    ], "Keep reading", "nr-end")
    compare = compare_box(
        "Check a different code",
        [
            ("/codes/whirlpool/oven/f2-e1/", "F2 E1, grates then keypad"),
            ("/codes/whirlpool/oven/#f3-e1", "F3 E1, temperature sensor"),
            ("/codes/whirlpool/oven/#f1-e7", "F1 E7, appliance control board"),
            ("/codes/ge/oven/", "GE oven codes"),
            ("/codes/samsung/oven/", "Samsung oven codes"),
        ],
        "Same brand, different part. Then a different brand entirely, if the name on the oven is not Whirlpool.",
    )
    body = f'''<article class="prose wide"><h1>Whirlpool oven code F1 E1</h1>
{byline(TODAY5_H)}
{article_thumb(OVEN_THUMB, "Unbranded oven control panel in ordinary indoor light")}
<div class="answer"><p><strong>Meaning:</strong> Whirlpool's range page says there may be a problem with the oven control, or the associated wiring. Reset the breaker for 1 minute. If F1 E1 returns, schedule service. This is not the temperature sensor, and it is not the grate check.</p></div>
{SAFETY}
<h2>The check Whirlpool publishes</h2>
<ul class="checks"><li>Turn the circuit breaker off for 1 minute, then turn it back on.</li>
<li>Watch for 1 minute. Confirm F1 E1 stays off, then confirm the oven operates.</li></ul>
<p>That is the whole owner procedure on the F1 E1 page. Whirlpool then says to schedule service. Do not open the control or the wiring to see which one it is. On a gas range, shut the gas supply off before any inspection past this reset. The same control sentence, checked the same day, is on F1 E0, F1 E2, F1 E5, F1-7, F1-9, F1-E, bare F3, and bare F6. Those stay on the <a href="/codes/whirlpool/oven/">range table</a> rather than as copies of this page. F1 E7 and F1 E9 are close but not the same: they name the appliance control board.</p>
{mid}
<h2>Codes that look related and are not</h2>
<p><a href="/codes/whirlpool/oven/f2-e1/">F2 E1</a> starts with the cooktop grates, and only then names the keypad, the control, or the wiring. <a href="/codes/whirlpool/oven/#f3-e1">F3 E1</a> names the oven temperature sensor, the control, or the wiring. So does bare F1, which is easy to confuse with F1 E1 if the display is hard to read. Write down the full code before you pick a row. <a href="/codes/ge/oven/">GE</a> uses F1 for the keypanel, often as a replacement, after a 1 to 2 minute breaker reset. <a href="/codes/samsung/oven/c-f0/">Samsung C-F0</a> is a communication error, and on three induction model families Samsung publishes a SmartThings firmware update. None of those steps are on Whirlpool's F1 E1 page.</p>
{compare}
<h2>When to call a technician</h2>
<p>{E(r["service"])}</p>
{faq_html(faqs)}
{sources_html(r["sources"] + [("Whirlpool Product Help: range codes that start with F", "https://producthelp.whirlpool.com/Cooking/Wall_Ovens_and_Ranges/Ranges/Error_Codes/Starts_with_F")], f"F1 E1 and the sibling control pages were opened {TODAY5_H}. GE oven pages were last read {TODAY2_H}. Samsung C-F0 was last read {TODAY_H}. {BRAND} is not affiliated with Whirlpool.")}
{end}
<p><a href="/codes/whirlpool/oven/">All Whirlpool oven F codes</a> · <a href="/appliances/ovens/">Oven brands</a> · <a href="/brands/whirlpool/">Whirlpool</a> · <a href="/guides/safety/">Safety notes</a></p>
</article>'''
    desc = "Whirlpool range F1 E1 is the oven control or its wiring. Breaker off for 1 minute. Not the sensor and not the grates."
    ld = article_ld("Whirlpool oven code F1 E1", path, "Whirlpool F1 E1", published=TODAY, modified=TODAY5)
    if OVEN_THUMB:
        ld["image"] = url(OVEN_THUMB)
    write(path, page(path, "Whirlpool F1 E1: Oven Control, Not the Sensor", desc, body, [ld, faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), ("/codes/whirlpool/oven/", "Whirlpool oven"), (path, "F1 E1")], lastmod=TODAY5))

def _wp_f2e1_page():
    path = "/codes/whirlpool/oven/f2-e1/"
    r = next(x for x in ROWS if x["brand"] == "whirlpool" and x["appl"] == "oven" and x["code"] == "F2 E1")
    faqs = [
        ("What does Whirlpool oven F2 E1 mean?",
         "Whirlpool asks first whether the cooktop grates are installed properly and level. If a cool grate wobbles, it may be in backwards. The same page then says there may be a problem with the user interface or keypad, the control, or the wiring."),
        ("What should I check before I call for F2 E1?",
         "With the range cool, rock each grate corner to corner and side to side. Switch any grate that wobbles, then turn the breaker off for 1 minute and back on. Watch for 1 minute. Unplug the appliance before you move the range."),
        ("Is Whirlpool F2 E1 the same as GE F2?",
         "No. GE's F2 page says the oven temperature exceeded a preset threshold, and the owner step there is a breaker reset. GE does not mention the grates."),
    ]
    mid = _oven_reads([
        ("/codes/whirlpool/oven/f1-e1/", "Whirlpool F1 E1", "Oven control or wiring, with no grate check."),
        ("/codes/whirlpool/oven/#f2-e0", "Whirlpool F2 E0", "The keypad sentence without the grate step. It lives in the range table."),
        ("/codes/ge/oven/", "GE oven F2", "GE's F2 is an over-temperature code, not a grate code."),
        ("/codes/samsung/oven/door/", "Samsung door code", "A different oven, and a plunger check rather than cooktop grates."),
    ], "What to open if F2 E1 is not your code", "nr-mid")
    end = _oven_reads([
        ("/codes/whirlpool/oven/", "Whirlpool range F-code table", "Every range page opened 21 Nov 2026, with the part each one names."),
        ("/appliances/ovens/", "Oven codes by brand", "Start here if the brand on the oven is not Whirlpool."),
        ("/guides/safety/", "Safety notes", "Do not work over a hot grate. Shut the gas off past the published checks."),
        ("/codes/samsung/oven/", "Samsung oven codes", "C-24, the door plunger, and the other Samsung range codes on this site."),
    ], "Keep reading", "nr-end")
    compare = compare_box(
        "Check another code",
        [
            ("/codes/whirlpool/oven/f1-e1/", "Whirlpool F1 E1, oven control"),
            ("/codes/whirlpool/oven/#f2-e0", "Whirlpool F2 E0, keypad only"),
            ("/codes/whirlpool/oven/#f8", "Whirlpool F8, meat probe"),
            ("/codes/ge/oven/", "GE oven codes"),
            ("/appliances/ovens/", "All oven brands"),
        ],
        "F2 E1 is the grate page. The keypad-only F2 codes and the other brands are separate.",
    )
    body = f'''<article class="prose wide"><h1>Whirlpool oven code F2 E1</h1>
{byline(TODAY5_H)}
{article_thumb(OVEN_THUMB, "Unbranded oven control panel in ordinary indoor light")}
<div class="answer"><p><strong>Meaning:</strong> Whirlpool's first question is whether the cooktop grates are installed properly and sit level. A grate that wobbles, checked only when the range is cool, may be in backwards. If the code remains after you switch the grates and reset power, the same page names the user interface or keypad, the control, or the wiring, and says to schedule service.</p></div>
{SAFETY}
<h2>The grate check, then the reset</h2>
<ul class="checks">
<li>Wait until the range is cool. Do not rock a hot grate.</li>
<li>Rock each grate corner to corner and side to side. If it wobbles, Whirlpool says it may be installed backwards. Switch the grates so they sit level.</li>
<li>Cycle power: breaker off for 1 minute, then on. Watch for 1 minute and confirm the oven operates.</li>
</ul>
<p>F2 E0, F2 E2, F2 E3, F2 E4, F2 E5, and F2 E6 use the keypad sentence and do not ask about the grates. Those rows are on the <a href="/codes/whirlpool/oven/">range table</a>. Bare F2 is a different page again: it names the oven temperature sensor, the control, or the wiring. Read the full display. F2 and F2 E1 are not the same code.</p>
{mid}
<h2>What this is not</h2>
<p><a href="/codes/whirlpool/oven/f1-e1/">F1 E1</a> skips the grates and names the oven control. <a href="/codes/ge/oven/">GE's F2</a> says the oven temperature exceeded a preset threshold. The GE page's owner step is a 1 to 2 minute breaker reset, with service if it returns. It does not mention grates. <a href="/codes/samsung/oven/door/">Samsung's door code</a> is a plunger at the door, about three quarters of an inch when the door is open. Cooktop grates do not clear a Samsung door code, and a Samsung plunger check does not clear Whirlpool F2 E1.</p>
{compare}
<h2>When to call a technician</h2>
<p>{E(r["service"])}</p>
{faq_html(faqs)}
{sources_html(r["sources"] + [("Whirlpool Product Help: range codes that start with F", "https://producthelp.whirlpool.com/Cooking/Wall_Ovens_and_Ranges/Ranges/Error_Codes/Starts_with_F"), ("GE Appliances: range and wall oven error codes", "https://products.geappliances.com/appliance/gea-support-search-content?contentId=16238")], f"Whirlpool F2 E1 was opened {TODAY5_H}. The GE oven page was last read {TODAY2_H}. {BRAND} is not affiliated with Whirlpool.")}
{end}
<p><a href="/codes/whirlpool/oven/">All Whirlpool oven F codes</a> · <a href="/appliances/ovens/">Oven brands</a> · <a href="/codes/ge/oven/">GE oven codes</a> · <a href="/guides/safety/">Safety notes</a></p>
</article>'''
    desc = "Whirlpool range F2 E1: level the cool grates, then reset the breaker for 1 minute. The keypad is the next line on Whirlpool's page."
    ld = article_ld("Whirlpool oven code F2 E1", path, "Whirlpool F2 E1", published=TODAY5, modified=TODAY5)
    if OVEN_THUMB:
        ld["image"] = url(OVEN_THUMB)
    write(path, page(path, "Whirlpool F2 E1: Check the Grates First", desc, body, [ld, faq_ld(faqs)],
                    [("/", "Home"), ("/codes/", "Error codes"), ("/codes/whirlpool/oven/", "Whirlpool oven"), (path, "F2 E1")], lastmod=TODAY5))

def main():
    # ge/oven (18 Nov) uses TODAY2. lg/oven (19 Nov) uses TODAY3. Other pages keep their
    # original published dates so a rebuild does not manufacture freshness.
    for r in ROWS:
        if r["individual"]:
            if r["brand"] == "whirlpool" and r["appl"] == "oven":
                continue
            code_page(
                r,
                new=(r["brand"] == "ge" and r["appl"] == "oven"),
                day3=(r["brand"] == "lg" and r["appl"] == "oven"),
            )
    seen = []
    for brand, appl, rows in GROUPS:
        enriched = []
        for row in rows:
            match = next(r for r in ROWS if r["brand"] == brand and r["appl"] == appl and r["code"] == row["code"])
            enriched.append(match)
        if brand == "whirlpool" and appl == "oven":
            whirlpool_oven_pages()
        else:
            listing_page(
                brand,
                appl,
                enriched,
                new=(brand == "ge" and appl == "oven"),
                day3=(brand == "lg" and appl == "oven"),
            )
        seen.append((brand, appl))
    brand_pages()
    appliance_pages()
    idx = search_index()
    codes_index(idx)
    home(idx)
    filter_pages()
    guide_safety()
    guide_washer_drain()
    guide_dishwasher_drain()
    about_legal()
    not_found()
    images()
    extras()
    n = len(set(p for p, _ in PAGES))
    print(n, "sitemap urls", "LAUNCH" if LAUNCH else "PREVIEW noindex")
    if LAUNCH and not re.fullmatch(r"G-[A-Z0-9]+", GA4_ID or ""):
        print("GA4_ID is empty. check.py --launch fails until it is a G- measurement id.")

if __name__ == "__main__":
    main()
