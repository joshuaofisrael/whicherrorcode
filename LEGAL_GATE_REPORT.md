# Legal gate report — whicherrorcode.com (2027-01-01)

Branch: `legal-gate-2027-01`  
Operator: Joshua Israel Ventures LLC (Florida LLC)  
Scope: P0 harm hold for overheating / electrical / gas DIY; fail closed on unknown codes; brand logos & copied manual text; consent / privacy alignment; inventory.  
**Not a claim of zero risk or legal compliance.**

## Overlapping open PRs (do not merge this gate into them blindly)

| PR | Branch | Note |
|----|--------|------|
| [#13](https://github.com/joshuaofisrael/whicherrorcode/pull/13) | `cursor/merge-thin-code-pages-1224` | Content merge; may reintroduce thin pages |
| [#14](https://github.com/joshuaofisrael/whicherrorcode/pull/14) | `cursor/ga4-consent-mode-v2-df38` | **Conflicts with conservative consent** (loads GA4 before Accept) |
| [#15](https://github.com/joshuaofisrael/whicherrorcode/pull/15) | `cursor/deepen-error-code-pages-424a` | Deepens checks; may reintroduce hazard DIY |

## Live vs repo

Live `https://whicherrorcode.com/` (fetched 2027-01-01) loads `gtag/js` and Cloudflare beacon **before** consent (and still after Reject in Playwright). Live also differs in banner copy and footer (`editorial-policy`). **live-only content / consent behavior; fix must be ported on deploy.** Repo branch gates GA4 + CF beacon until Accept and treats GPC as Reject.

## Issue table

| domain | exact URL | observed issue | priority | current evidence | fix made | test results | unresolved / owner |
|--------|-----------|----------------|----------|------------------|----------|--------------|-------------------|
| whicherrorcode.com | `/codes/*` hazardous DIY (overheat / electrical / gas) | DIY repair steps: vent/lint cleaning for overheat, panel/drip-tray/wiring, gas valve/burner/igniter/venting language | P0 | e.g. live+repo `/codes/lg/dryer/gas/` “gas supply valve… Do not open the burner”; `/codes/samsung/dryer/hc/` “Clean the lint screen and the exhaust vent”; Whirlpool F8E4 drip-tray float wire steps in `_build/build.py` DW_PAGES | `LEGAL_HOLD_HAZARD_DIY` via `_build/harm_hold.py`; meanings kept; checks → stop / unplug-or-breaker / gas emergency / manufacturer+technician referral with official support URLs; originals in `_legal_hold/hazard-diy-checks.json` (150 entries); SAFETY + safety guide + disclaimer updated | `python3 _build/check.py --launch` → 0 issues; spot pages show “What you can do without tools”; link-check 0 bad on changed URLs | Qualified engineer / counsel review before restoring any held DIY — **Joshua** + qualified technician |
| whicherrorcode.com | `/` search unknown codes | Need fail-closed (no invented meaning) | P0 | Prior copy: “No matching code in the pages we have checked…” | `assets/site.js` + home/methodology: unknown codes not invented; manual/manufacturer referral | Manual: empty search message updated; build OK | no finding beyond ongoing content gaps — **Joshua** if new codes added without source |
| whicherrorcode.com | brand logos | Risk of unlicensed logos | P0 | `/image-policy/`: “We do not display appliance brand logos”; assets are original SVG mark + AI thumbnails | Confirmed no brand logo files; policy retained | Visual/file inventory: logo.png / favicon / og / AI control-panel webps only | no finding (adequate for logos). Trademark clearance still **counsel** |
| whicherrorcode.com | copied manual text | Large extracts / unlicensed republish | P0 | `_build/codes.py` states paraphrases; held DIY archive is prior paraphrase | Hazardous DIY paraphrases held; copyright page notes paraphrase; no manuals stored as files | Archive + manifesto | Counsel review whether remaining paraphrased meanings need further reduction — **counsel** |
| whicherrorcode.com | consent / GA4 / CF beacon | Nonessential tracking before consent | P1 | Live: gtag+beacon before Accept. Repo prior: beacon always on launch pages | Repo: Consent Mode denied defaults; `consent.js?v=3` loads gtag+beacon only after Accept; GPC→reject; `page_location` without query; privacy/ad-disclosure text matched; AdSense remains detached | Playwright: **local** US/EEA before+reject+GPC = zero tracking reqs; after Accept = gtag+beacon+collect. **Live** before/reject/GPC still fire gtag/beacon (live-only) | Port branch to live on Joshua approval. Certified CMP for personalized AdSense EEA/UK/CH — **Joshua** (unresolved) |
| whicherrorcode.com | `/privacy/` `/ad-disclosure/` accuracy | Policy said AdSense script loads; AdSense actually detached; CF claimed always-on | P1 | Prior privacy: “Launch pages include the AdSense… script”; “beacon loads with each launch page” | Privacy/ad-disclosure updated 1 Jan 2027 to match gated analytics + detached AdSense | Legal-pages check: privacy/terms/disclaimer/copyright/ad-disclosure have LLC line | no finding for wording vs branch behavior; live privacy still stale until deploy — **Joshua** |
| whicherrorcode.com | legal pages inventory | Need operator naming, contact, ads | P1 | Pages present under privacy/terms/disclaimer/copyright/ad-disclosure/contact/about/image-policy/methodology | Left low-risk pages; LLC on required legal set; contact email present | `legal_pages_check.py` JSON in `_legal_hold/` | no finding (adequate). Responsive monitoring of contact inbox — **Joshua** |
| whicherrorcode.com | WCAG 2.2 AA target | Accessibility | P1 | Automated only | axe-core on `/`, `/codes/samsung/dryer/hc/`, `/guides/safety/`, `/privacy/` | **0 violations** (axe wcag2a/2aa/22aa). Not a conformance guarantee | Manual AT / screen reader — **Joshua** |
| whicherrorcode.com | license manifest | Outside assets / citations | P1 | AI photos + manufacturer citations | `license-manifest.csv` at repo root | Manifest written; “none found” for commercial republish rights to manufacturer manuals | Proof of AI-model output rights + any needed licenses — **counsel** / **Joshua** |
| whicherrorcode.com | filters / non-hazard washer checks | Lower-risk owner checks (door, suds, filter wash) | monitor | Not in P0 overheat/electrical/gas set | Left in place | Spot check only | Revisit if injury reports — **Joshua** |
| whicherrorcode.com | paid checkout / affiliates | N/A for this domain | monitor | No checkout found; ad-disclosure: no affiliate links; ads.txt empty (AdSense detached) | No change | Inventory | no finding |
| whicherrorcode.com | COPPA / child-directed | General appliance codes site | monitor | Privacy: general audience, not directed at children under 13 | No child features found | Policy read | no finding (adequate for this sprint); not a formal COPPA determination — **counsel** if audience changes |

## Tests actually run

| Test | Result |
|------|--------|
| `python3 _build/build.py --launch` | OK (137 sitemap URLs) |
| `python3 _build/check.py --launch` | 0 issues (166 HTML files) |
| `python3 _build/legal_gate.py check --no-queue` | 0 HOLD_REVIEW |
| Consent Playwright (local + live; US en-US/America/New_York; EEA-like de-DE/Europe/Berlin; + Sec-GPC). Real geo-IP **not** simulated | Local: pass (no track before/reject/GPC). Live: **fail** before/reject/GPC (gtag+beacon). Details: `_legal_hold/consent-test-results.json` |
| axe-core on home + HC code + safety (+ privacy) | 0 violations — `_legal_hold/a11y-results.json` |
| Legal pages check | `_legal_hold/legal-pages-check.json` |
| Link check on changed key pages (local) | 0 broken internal links |
| License manifest | `license-manifest.csv` |

## Feature flags / holds

- `LEGAL_HOLD_HAZARD_DIY` (default **true**): strip hazard DIY at build. Restore only with `LEGAL_HOLD_HAZARD_DIY=false` (not recommended without review).
- AdSense remains detached (`ADSENSE_CLIENT` retained; ads.txt empty).
- GA4 id and CF beacon token retained but gated behind Accept on this branch.

## Unverified (stated plainly)

- Whether paraphrased code **meanings** alone require additional rights or further shortening — **counsel**.
- Whether AI thumbnail generation/tooling grants redistribute rights as used — **Joshua** / **counsel**.
- Live production consent still non-conservative until this branch is approved and deployed — **Joshua**.
- No qualified engineer signed off that every residual non-tool check is safe — **qualified technician**.
- Google-certified CMP not implemented — required before personalized AdSense in EEA/UK/CH — **Joshua**.
