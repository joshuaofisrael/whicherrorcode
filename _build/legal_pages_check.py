#!/usr/bin/env python3
"""Inventory legal pages and spot-check operator naming / contact / ads claims."""
import os, re, json, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = [
    "privacy/index.html",
    "terms/index.html",
    "disclaimer/index.html",
    "copyright/index.html",
    "ad-disclosure/index.html",
    "contact/index.html",
    "about/index.html",
    "image-policy/index.html",
    "methodology/index.html",
]
LLC = "Joshua Israel Ventures LLC"
OUT = os.path.join(ROOT, "_legal_hold", "legal-pages-check.json")
rows = []
for rel in PAGES:
    path = os.path.join(ROOT, rel)
    raw = open(path, encoding="utf-8").read()
    text = re.sub(r"<script.*?</script>", " ", raw, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    rows.append({
        "path": "/" + rel.replace("index.html", ""),
        "exists": True,
        "has_llc_line": LLC in raw,
        "mentions_adsense": "AdSense" in raw or "adsense" in raw.lower(),
        "mentions_ga4": "Google Analytics" in raw or "GA4" in raw,
        "contact_email": "joshuaofisrael@gmail.com" in raw,
        "title": (re.search(r"<title>(.*?)</title>", raw) or [None, ""])[1],
    })

# ads.txt present
ads = open(os.path.join(ROOT, "ads.txt"), encoding="utf-8").read()
summary = {
    "operator": LLC,
    "ads_txt_bytes": len(ads),
    "ads_txt_empty": ads.strip() == "",
    "pages": rows,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
