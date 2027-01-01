#!/usr/bin/env python3
"""Write license-manifest.csv for outside-sourced assets and cited manufacturer pages."""
import csv, os, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "license-manifest.csv"
TODAY = "2027-01-01"

rows = [
    # Site graphics (original)
    ["logo.png", "original (Which Error Code)", "n/a — original work", TODAY, "Which Error Code / Joshua Israel Ventures LLC", "Joshua Israel Ventures LLC", "original work claimed by operator", "repo image-policy + copyright pages; no third-party license file"],
    ["favicon.svg", "original (Which Error Code)", "n/a — original work", TODAY, "Which Error Code / Joshua Israel Ventures LLC", "Joshua Israel Ventures LLC", "original work claimed by operator", "repo image-policy"],
    ["og.png", "original (Which Error Code)", "n/a — original work", TODAY, "Which Error Code / Joshua Israel Ventures LLC", "Joshua Israel Ventures LLC", "original work claimed by operator", "repo image-policy"],
    ["assets/photos/oven-control-panel.webp", "AI-generated (operator)", "n/a — operator-generated; labeled AI-generated image", TODAY, "AI-generated image (see /image-policy/)", "Joshua Israel Ventures LLC (generator/operator)", "operator-hosted AI illustration; not a brand photo; rights to third-party model output not independently verified here", "visible AI caption + image-policy; no brand logo observed in filename/policy"],
    ["assets/photos/dishwasher-control-panel.webp", "AI-generated (operator)", "n/a — operator-generated; labeled AI-generated image", TODAY, "AI-generated image (see /image-policy/)", "Joshua Israel Ventures LLC (generator/operator)", "operator-hosted AI illustration; not a brand photo; rights to third-party model output not independently verified here", "visible AI caption + image-policy"],
]

# Manufacturer support pages are citation targets, not republished as datasets.
# Record the fact corpus as paraphrased citations without a commercial license on file.
mfr = [
    ("Samsung US support pages (code meanings)", "https://www.samsung.com/us/support/", "https://www.samsung.com/us/support/ (and linked troubleshoot URLs in _build/codes.py)", "paraphrased facts/meanings only; no commercial republish license found"),
    ("LG US support help-library", "https://www.lg.com/us/support/", "https://www.lg.com/us/support/ (help-library URLs in _build/codes.py)", "paraphrased facts/meanings only; no commercial republish license found"),
    ("GE Appliances product support", "https://products.geappliances.com/", "https://products.geappliances.com/ (contentId URLs in _build/codes.py)", "paraphrased facts/meanings only; no commercial republish license found"),
    ("Whirlpool Product Help", "https://producthelp.whirlpool.com/", "https://producthelp.whirlpool.com/ (URLs in _build/codes.py)", "paraphrased facts/meanings only; no commercial republish license found"),
    ("Maytag Product Help", "https://producthelp.maytag.com/", "https://producthelp.maytag.com/", "paraphrased facts/meanings only; no commercial republish license found"),
    ("KitchenAid Product Help", "https://producthelp.kitchenaid.com/", "https://producthelp.kitchenaid.com/", "paraphrased facts/meanings only; no commercial republish license found"),
    ("Bosch Home US error codes", "https://www.bosch-home.com/us/", "https://www.bosch-home.com/us/ (owner-support error-codes URLs)", "paraphrased facts/meanings only; no commercial republish license found"),
    ("U.S. CPSC Publication 5007 (range tip-over)", "https://www.cpsc.gov/s3fs-public/5007.pdf", "https://www.cpsc.gov/", "U.S. government publication; linked/cited, not republished as a file in repo"),
]

for name, src, terms, claim in mfr:
    rows.append([
        name,
        src,
        terms,
        TODAY,
        "cited on code/filter/safety pages",
        "respective manufacturer or CPSC",
        claim,
        "none found for commercial republication of manuals/logos; site policy says paraphrase + no brand logos",
    ])

# Brand logos: none present
rows.append([
    "appliance brand logos",
    "not present in repo",
    "n/a",
    TODAY,
    "n/a",
    "n/a",
    "no brand logos shipped; names used in plain text only",
    "image-policy and visual inventory 2027-01-01: no finding of brand logo assets",
])

# Held DIY text
rows.append([
    "_legal_hold/hazard-diy-checks.json",
    "archived paraphrases previously shown on site (from manufacturer pages)",
    "see manufacturer URLs in archive entries / _build/codes.py",
    TODAY,
    "withheld from public pages",
    "paraphrase of manufacturer support (various)",
    "held; not a license grant. Do not republish without counsel/qualified review",
    "LEGAL_HOLD_HAZARD_DIY archive created 2027-01-01",
])

with OUT.open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["asset", "original source", "terms URL", "terms date checked", "attribution", "author", "use rights claimed", "proof found (or none found)"])
    w.writerows(rows)
print("wrote", OUT, "rows", len(rows))
