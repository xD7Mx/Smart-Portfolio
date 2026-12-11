// ─────────────────────────────────────────────────────────────────────────
// D1003 — آخرُ ظهورٍ في لوحة الحسابات (المالك 2026-12-11: «متّصل، غيرُ متّصل، آخرُ ظهورٍ قبل خمس دقائق مثلاً»).
//  ١ «متّصلٌ الآن» لمن نشط خلال دقيقتين، و«آخرُ ظهورٍ قبل 5 دقائق / ساعتين» بالعدد ومعدوده، و«لم يظهر بعد» — والوقتُ الدقيقُ في التلميح
//  ٢ المتّصلُ بلونٍ ونقطةٍ نابضة (ساكنةٍ مع تقليل الحركة)، والنصُّ ≥9.5px وتباينُه ≥4.5 — في المظهرين والجوال
//  ٣ الحضورُ يتجدّد من الخادم واللوحةُ مفتوحة
//    SHOT_DIR=/path node scripts/audit/last_seen_ui_d1003.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5417;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّحُ أو playwright غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
let up = false;
for (let i = 0; i < 60 && !up; i++) { await new Promise(r => setTimeout(r, 500)); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(0); }
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const SHOT = process.env.SHOT_DIR || "";
const browser = await chromium.launch({ executablePath: CHROME });
const lum = c => {
  const m = c.match(/[\d.]+/g).map(Number);
  const scale = /^color\(srgb/.test(c) ? 1 : 255;
  const [r, g, b] = m.slice(0, 3).map(v => { v /= scale; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const now = () => Math.floor(Date.now() / 1000);
const accounts = () => ({
  accounts: [
    { id: 1, username: "d7m", role: "owner", is_active: true, last_seen: now() - 10 },
    { id: 5, username: "live1", role: "member", is_active: true, last_seen: now() - 10, stats: { portfolios: 1 } },
    { id: 2, username: "guest1", role: "member", is_active: true, last_seen: now() - 5 * 60 - 20, stats: { portfolios: 1 } },
    { id: 3, username: "guest2", role: "member", is_active: true, last_seen: now() - 2 * 3600 - 60, stats: { portfolios: 1 } },
    { id: 4, username: "old2", role: "member", is_active: false, last_seen: null, stats: { portfolios: 0 } },
  ],
  config: { signup_open: true, max_members: 5 }, used: 4, hard_max: 10, signup_open_now: true,
});
for (const [label, vp, theme, reduce] of [["الحاسوب · فاتح", { width: 1280, height: 900 }, "light", false],
  ["الحاسوب · داكن", { width: 1280, height: 900 }, "dark", false], ["الجوال · داكن · تقليلُ الحركة", { width: 390, height: 844 }, "dark", true]]) {
  const ctx = await browser.newContext({ viewport: vp, reducedMotion: reduce ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = []; let calls = 0;
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.route("**/api/v1/**", r => {
    const u = r.request().url();
    const ok = d => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: d }) });
    if (u.includes("/auth/me")) return ok({ username: "d7m", role: "owner" });
    if (u.endsWith("/auth/accounts")) { calls++; return ok(accounts()); }
    return ok([]);
  });
  await page.addInitScript(t => { try { if (!sessionStorage.getItem("d1003")) { sessionStorage.setItem("d1003", "1");
    localStorage.setItem("sp_token", "owner"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: t }, version: 99 })); } } catch { /* */ } }, theme);
  await page.goto(`http://localhost:${PORT}/settings?section=accounts`, { waitUntil: "load" });
  await page.locator('[data-role="accounts-panel"] [data-role="acc-seen"]').first().waitFor({ timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(700);
  const rows = await page.evaluate(() => [...document.querySelectorAll('[data-role="accounts-panel"] .acc-item')].map(li => {
    const s = li.querySelector('[data-role="acc-seen"]'), dot = s?.querySelector(".acc-seen-dot");
    let bg = null; for (let e = s; e && !bg; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; if (c && !/rgba\(0, 0, 0, 0\)|transparent/.test(c)) bg = c; }
    return s ? { name: li.querySelector(".acc-name b")?.textContent, text: s.textContent.trim(), on: s.dataset.on, color: getComputedStyle(s).color, bg,
      fs: parseFloat(getComputedStyle(s).fontSize), dot: getComputedStyle(dot).backgroundColor, anim: getComputedStyle(dot, "::after").animationName,
      title: s.getAttribute("title") || "" } : null;
  }));
  if (SHOT) await page.locator('[data-role="accounts-panel"] .acc-list').screenshot({ path: `${SHOT}/d1003-${vp.width}-${theme}.png` }).catch(() => {});
  const by = n => rows.find(r => r && r.name === n) || {};
  const o = by("live1"), g1 = by("guest1"), g2 = by("guest2"), x = by("old2");
  say(o.on === "1" && o.text === "متّصلٌ الآن" && g1.on === "0" && g1.text === "آخرُ ظهورٍ قبل 5 دقائق" && g2.text === "آخرُ ظهورٍ قبل ساعتين" && x.text === "لم يظهر بعد"
      && !!g1.title && !x.title,
    `${label}: ١ كلُّ حسابٍ بحضوره: «متّصلٌ الآن» لمن نشط خلال دقيقتين، و«آخرُ ظهورٍ قبل 5 دقائق» و«قبل ساعتين» بالعدد ومعدوده، و«لم يظهر بعد» — والوقتُ الدقيقُ في التلميح`,
    JSON.stringify(rows.map(r => r && [r.name, r.text, r.on])));
  const greenOn = o.dot !== g1.dot && o.color !== g1.color;
  say(greenOn && rows.every(r => r && r.fs >= 9.5 && r.bg && ratio(r.color, r.bg) >= 4.5) && (reduce ? o.anim === "none" : o.anim !== "none") && g1.anim === "none",
    `${label}: ٢ المتّصلُ بلونٍ ونقطةٍ نابضةٍ تميّزه (ساكنةٍ مع تقليل الحركة)، والنصُّ ≥9.5px وتباينُه ≥4.5 في المظهر`,
    JSON.stringify(rows.map(r => r && [r.name, r.fs, r.bg && +ratio(r.color, r.bg).toFixed(1), r.anim])));
  // ٣ — الحضورُ يتجدّد واللوحةُ مفتوحة: طلبٌ ثانٍ للقائمة خلال ٣٠ ثانية بلا إعادة تحميل
  const c0 = calls;
  await page.waitForTimeout(31_000);
  say(calls > c0 && !errs.length, `${label}: ٣ الحضورُ يتجدّد من الخادم كلَّ نصف دقيقة واللوحةُ مفتوحة — بلا خطأ`, JSON.stringify({ before: c0, after: calls, errs }));
  await ctx.close();
}
await browser.close();
stop();
process.exit(fail);
