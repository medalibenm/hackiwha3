/* Screenshot driver: captures each screen of the app for visual review.
   Usage: node scripts/screenshot.mjs [page ...]
   Pages: login signup feed detail brand insights (default: all) */
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const BASE = "http://localhost:3000";
const API = "http://localhost:8000";
const OUT = "screenshots";
const EMAIL = "demo@trendsync.dev";
const PASSWORD = "password123";

const wanted = process.argv.slice(2);
const want = (name) => wanted.length === 0 || wanted.includes(name);

mkdirSync(OUT, { recursive: true });

const login = await fetch(`${API}/auth/login`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email: EMAIL, password: PASSWORD }),
});
const { access_token } = await login.json();

const opps = await fetch(`${API}/opportunities?limit=1`, {
  headers: { Authorization: `Bearer ${access_token}` },
}).then((r) => r.json());
const oppId = opps.items[0]?.id;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

const errors = [];
page.on("console", (msg) => {
  if (msg.type() === "error") errors.push(msg.text());
});

async function shot(name, path, { auth = true, waitFor } = {}) {
  if (!want(name)) return;
  if (auth) {
    await page.addInitScript(
      ([t, e]) => {
        localStorage.setItem("trendsync_token", t);
        localStorage.setItem("trendsync_email", e);
      },
      [access_token, EMAIL],
    );
  }
  await page.goto(`${BASE}${path}`, { waitUntil: "networkidle" });
  if (waitFor) await page.waitForSelector(waitFor, { timeout: 15000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
  console.log(`captured ${name}`);
}

await shot("login", "/login", { auth: false, waitFor: "text=Welcome back" });
await shot("signup", "/signup", { auth: false, waitFor: "text=Create your workspace" });
await shot("feed", "/opportunities", { waitFor: ".opp-card, .empty-state" });
if (oppId) await shot("detail", `/opportunities/${oppId}`, { waitFor: ".detail-grid" });
await shot("brand", "/brand", { waitFor: ".axis-card" });

if (errors.length) {
  console.log("console errors:");
  for (const e of errors.slice(0, 5)) console.log("  " + e.slice(0, 200));
} else {
  console.log("no console errors");
}
await browser.close();
