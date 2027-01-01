#!/usr/bin/env python3
"""Legal hold: strip hazardous DIY repair steps from error-code rows.

When LEGAL_HOLD_HAZARD_DIY is true (default), overheating, electrical (panels,
mains voltage, capacitors), and gas (burners, igniters, valves, venting, CO)
procedures are replaced with stop-use / power-off / emergency / manufacturer
referral language. Meanings are kept. Original checks are archived under
_legal_hold/ for reversible review.
"""
from __future__ import annotations

import json
import os
import re
from copy import deepcopy

# Feature flag: set LEGAL_HOLD_HAZARD_DIY=false to rebuild with archived DIY restored.
LEGAL_HOLD_HAZARD_DIY = os.environ.get("LEGAL_HOLD_HAZARD_DIY", "true").lower() not in (
    "0",
    "false",
    "no",
    "off",
)

HAZARD_CHECK = re.compile(
    r"("
    r"open (a |the )?(panel|control|heater|burner|igniter|gas|valve|drip|module|"
    r"keypad|door or the gasket|electronic|wash motor|diverter|bake|broil)|"
    r"capacitor|terminal block|rewire|"
    r"exhaust vent|vent run|duct cleaner|duct length|flapper|"
    r"lint (screen|filter|tray)|straighten the vent|vent is clogged|blocked vent|"
    r"gas (supply )?valve|gas line|gas fitting|burner|igniter|carbon monoxide|"
    r"disassemble|"
    r"remove the drip|float switch wire|pull the tray|snap on each side|"
    r"power cord is installed|white and red wires|3 wire|4 wire|"
    r"(supplied )?voltage|electrician check the|"
    r"seat the rubber washer|inlet valve connection for leaks|"
    r"do not open the (burner|heater|control|gas|valve|igniter|electronic|bake|broil|module|keypad|diverter|wash motor)"
    r")",
    re.I,
)

HAZARD_MEANING = re.compile(
    r"("
    r"too hot|over-?temp|overheat|getting too hot|temperature rising faster|"
    r"heater (error|not)|heating error|not heating|ignition|"
    r"gas (ignition|supply|receiving)|not receiving gas|"
    r"voltage|wired incorrectly|line voltage|"
    r"vent blockage|vent is clogged|restricted airflow|"
    r"burner temperature|carbon monoxide|\bCO\b"
    r")",
    re.I,
)

# Safe, no-tool actions that may remain when the code is not a hazard category.
SAFE_CHECK = re.compile(
    r"("
    r"close(d)? (the )?(door|lid|faucet)|latch|caught in the (door|gasket)|"
    r"redistribut|rebalance|level|"
    r"power( the)? (off|on)|unplug|breaker|cancel|restart the cycle|"
    r"touch and (hold|release)|button|"
    r"demo|sabbath|lock|child lock|"
    r"too much (detergent|soap)|dish soap|suds|"
    r"food is not packed|door cannot close|"
    r"do not unplug the refrigerator|do not press buttons|"
    r"photograph the display|request service|schedule service|contact "
    r")",
    re.I,
)


def support_url(row: dict) -> str:
    sources = row.get("sources") or []
    for _label, url in sources:
        if isinstance(url, str) and url.startswith("http"):
            return url
    return ""


def safe_checks(row: dict) -> list[str]:
    url = support_url(row)
    link_bit = (
        f"Use the manufacturer support page cited in Sources ({url})"
        if url
        else "Use the manufacturer support page cited in Sources"
    )
    return [
        "Stop using the appliance until the manufacturer or a licensed technician says it is safe to continue.",
        "Turn it off. Unplug it, or switch it off at the breaker. Do not open panels, do not work on mains voltage or capacitors, and do not open gas burners, igniters, valves, or venting.",
        "If you smell gas, leave immediately and call your gas utility or 911 from a safe place. Do not operate switches or phones inside.",
        f"{link_bit}, or schedule a licensed technician. This site does not publish DIY repair steps for overheating, electrical, or gas faults.",
    ]


def safe_service(row: dict) -> str:
    url = support_url(row)
    if url:
        return (
            f"Stop using the appliance. Contact the manufacturer through the support page "
            f"({url}) or schedule a licensed technician. Do not attempt overheating, electrical, "
            f"or gas repairs yourself."
        )
    return (
        "Stop using the appliance. Contact the manufacturer or schedule a licensed technician. "
        "Do not attempt overheating, electrical, or gas repairs yourself."
    )


def is_hazard_row(row: dict) -> bool:
    if row.get("gas"):
        return True
    if HAZARD_MEANING.search(row.get("meaning") or ""):
        return True
    if any(HAZARD_CHECK.search(c or "") for c in row.get("checks") or []):
        return True
    if HAZARD_CHECK.search(row.get("service") or ""):
        return True
    if HAZARD_CHECK.search(row.get("extra") or ""):
        return True
    return False


def filter_safe_only(checks: list[str]) -> list[str]:
    kept = []
    for c in checks:
        if HAZARD_CHECK.search(c):
            continue
        if SAFE_CHECK.search(c) or len(c) < 160:
            # Keep short non-hazard paraphrases that do not trip HAZARD_CHECK.
            if not HAZARD_CHECK.search(c):
                kept.append(c)
    return kept


def sanitize_row(row: dict) -> tuple[dict, dict | None]:
    """Return (possibly sanitized row, archive record or None)."""
    if not LEGAL_HOLD_HAZARD_DIY:
        return row, None
    if not is_hazard_row(row):
        return row, None

    original = {
        "brand": row.get("brand"),
        "appl": row.get("appl"),
        "code": row["code"],
        "checks": list(row.get("checks") or []),
        "service": row.get("service"),
        "extra": row.get("extra"),
        "gas": bool(row.get("gas")),
        "meaning": row.get("meaning"),
    }
    out = deepcopy(row)
    # Keep meanings. Replace hazardous DIY with stop / power-off / referral.
    out["checks"] = safe_checks(out)
    out["service"] = safe_service(out)
    if out.get("extra") and HAZARD_CHECK.search(out["extra"]):
        out["extra"] = (
            "Hazardous DIY steps that previously appeared here are on legal hold. "
            "Use the manufacturer support link in Sources or a licensed technician."
        )
    out["_legal_hold_hazard"] = True
    return out, original


def sanitize_groups(groups):
    """Sanitize GROUPS in place-compatible copy; return (new_groups, archive_list)."""
    archive = []
    new_groups = []
    for brand, appl, rows in groups:
        new_rows = []
        for r in rows:
            item = dict(r)
            item["brand"] = brand
            item["appl"] = appl
            sanitized, rec = sanitize_row(item)
            # Drop transient brand/appl keys used only for archive context if not on original
            for k in ("brand", "appl"):
                if k not in r:
                    sanitized.pop(k, None)
            if rec:
                archive.append(rec)
            new_rows.append(sanitized)
        new_groups.append((brand, appl, new_rows))
    return new_groups, archive


def write_archive(root: str, archive: list[dict]) -> str:
    hold = os.path.join(root, "_legal_hold")
    os.makedirs(hold, exist_ok=True)
    path = os.path.join(hold, "hazard-diy-checks.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "flag": "LEGAL_HOLD_HAZARD_DIY",
                "enabled": LEGAL_HOLD_HAZARD_DIY,
                "note": (
                    "Archived manufacturer-paraphrase DIY checks stripped from public pages "
                    "because they involve overheating, electrical panels/mains/capacitors, "
                    "or gas burners/igniters/valves/venting/CO. Meanings remain on the site. "
                    "Rebuild with LEGAL_HOLD_HAZARD_DIY=false to restore (not recommended)."
                ),
                "count": len(archive),
                "entries": archive,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    readme = os.path.join(hold, "README.md")
    with open(readme, "w", encoding="utf-8") as f:
        f.write(
            "# Legal hold (Which Error Code)\n\n"
            "Content here is preserved for review, not deleted.\n\n"
            "- `hazard-diy-checks.json` — original checks/service text held because of "
            "overheating, electrical, or gas DIY risk (LEGAL_HOLD_HAZARD_DIY).\n"
            "- Public pages keep error-code meanings and link to manufacturer support.\n"
            "- Do not republish held DIY procedures without qualified review.\n"
        )
    return path
