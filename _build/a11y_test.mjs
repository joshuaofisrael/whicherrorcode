#!/usr/bin/env node
import { chromium } from "playwright";
import AxeBuilder from "@axe-core/playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(__dirname);
const BASE = process.env.LOCAL_BASE || "http://127.0.0.1:8765";
const pages = ["/", "/codes/samsung/dryer/hc/", "/guides/safety/", "/privacy/"];
const OUT = path.join(ROOT, "_legal_hold", "a11y-results.json");

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ locale: "en-US" });
const results = [];
for (const p of pages) {
  const page = await context.newPage();
  const url = BASE.replace(/\/$/, "") + p;
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45000 });
  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag22aa"]).analyze();
  results.push({
    url,
    violations: axe.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.length,
    })),
    passes: axe.passes.length,
    incomplete: axe.incomplete.length,
  });
  console.log(p, "violations", axe.violations.length);
  await page.close();
}
await browser.close();
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify({ generated: new Date().toISOString(), results }, null, 2));
console.log("wrote", OUT);
