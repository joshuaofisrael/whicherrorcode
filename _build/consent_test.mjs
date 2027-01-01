#!/usr/bin/env node
/**
 * Consent test per legal-gate brief.
 * Fresh contexts; US and EEA-like locales; before / reject / withdraw / accept / GPC.
 * Real geo-IP cannot be simulated.
 */
import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(__dirname);
const OUT = path.join(ROOT, "_legal_hold", "consent-test-results.json");

const TRACK = /googletagmanager|google-analytics|pagead2|adsbygoogle|doubleclick|fundingchoices|googleads|gtag\/js|beacon\.min\.js|cloudflareinsights/i;

const targets = [
  { name: "local", base: process.env.LOCAL_BASE || "http://127.0.0.1:8765" },
  { name: "live", base: "https://whicherrorcode.com" },
];

const locales = [
  { name: "US", locale: "en-US", timezoneId: "America/New_York", headers: {} },
  { name: "EEA-like", locale: "de-DE", timezoneId: "Europe/Berlin", headers: {} },
];

async function snap(page, label) {
  await page.waitForTimeout(800);
  const reqs = page.__tracked || [];
  const cookies = await page.context().cookies();
  const storage = await page.evaluate(() => {
    const o = {};
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        o[k] = localStorage.getItem(k);
      }
    } catch (e) {}
    return o;
  });
  return {
    label,
    trackingRequests: [...new Set(reqs)],
    cookies: cookies.map((c) => ({ name: c.name, domain: c.domain })),
    localStorage: storage,
  };
}

async function runScenario(browser, target, loc, gpc) {
  const context = await browser.newContext({
    locale: loc.locale,
    timezoneId: loc.timezoneId,
    extraHTTPHeaders: gpc ? { "Sec-GPC": "1", ...loc.headers } : { ...loc.headers },
  });
  await context.addInitScript((on) => {
    if (on) Object.defineProperty(navigator, "globalPrivacyControl", { get: () => true });
  }, !!gpc);

  const page = await context.newPage();
  page.__tracked = [];
  page.on("request", (req) => {
    const u = req.url();
    if (TRACK.test(u)) page.__tracked.push(u.split("?")[0]);
  });

  const url = target.base.replace(/\/$/, "") + "/";
  const result = {
    target: target.name,
    base: target.base,
    locale: loc.name,
    gpc: !!gpc,
    note: "Real geo-IP cannot be simulated; locale/timezone only.",
    steps: {},
  };

  try {
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45000 });
    result.steps.before = await snap(page, "before");

    if (gpc) {
      result.steps.afterGpc = await snap(page, "gpc");
      await context.close();
      return result;
    }

    const reject = page.locator("#cookie-reject");
    const accept = page.locator("#cookie-accept");
    const banner = page.locator("#cookie-banner");
    const settings = page.locator("#cookie-settings");

    result.ui = {
      hasAccept: await accept.count(),
      hasReject: await reject.count(),
      hasSettings: await settings.count(),
      bannerVisible: await banner.isVisible().catch(() => false),
    };

    if (await reject.count()) {
      await reject.click();
      result.steps.afterReject = await snap(page, "reject");
    }

    if (await settings.count()) {
      await settings.click();
      result.steps.afterWithdrawOpen = await snap(page, "withdraw-open");
      if (await reject.count()) {
        await reject.click();
        result.steps.afterWithdrawReject = await snap(page, "withdraw-reject");
      }
    }

    // Fresh accept path
    await context.clearCookies();
    await page.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    page.__tracked = [];
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45000 });
    if (await accept.count()) {
      await accept.click();
      await page.waitForTimeout(1200);
      result.steps.afterAccept = await snap(page, "accept");
    }
  } catch (e) {
    result.error = String(e);
  }

  await context.close();
  return result;
}

const browser = await chromium.launch({ headless: true });
const all = [];
for (const t of targets) {
  for (const loc of locales) {
    all.push(await runScenario(browser, t, loc, false));
    all.push(await runScenario(browser, t, loc, true));
  }
}
await browser.close();

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify({ generated: new Date().toISOString(), results: all }, null, 2));
console.log("wrote", OUT);

function summarize(r) {
  const before = (r.steps.before && r.steps.before.trackingRequests) || [];
  const reject = (r.steps.afterReject && r.steps.afterReject.trackingRequests) || [];
  const gpc = (r.steps.afterGpc && r.steps.afterGpc.trackingRequests) || [];
  const accept = (r.steps.afterAccept && r.steps.afterAccept.trackingRequests) || [];
  return {
    id: `${r.target}/${r.locale}${r.gpc ? "/GPC" : ""}`,
    beforeTrack: before,
    rejectTrack: reject,
    gpcTrack: gpc,
    acceptTrack: accept,
    error: r.error || null,
    ui: r.ui || null,
  };
}
for (const r of all) {
  console.log(JSON.stringify(summarize(r)));
}
