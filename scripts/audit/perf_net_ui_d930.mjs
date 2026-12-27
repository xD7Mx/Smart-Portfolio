// ─────────────────────────────────────────────────────────────────────────
// ‏D930 (المالك 2026-12-05): «في بطاقة أداء المحفظة آخرُ ثلاثة أشهرٍ أحمر مع أنّ الإجماليّ — صافي الربح — لا يزال موجباً؛
// اجعل الأداءَ على صافي الربح لا فارق القيمة». كانت البطاقةُ تكتب «السوقية − التكلفة» فوق كلّ شهر وتلوّن به.
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى: ثلاثةُ أشهرٍ سوقيتُها دون تكلفتها وصافي ربحها موجب، وشهرٌ صافي ربحه سالب.
//   ١ رقمُ كلّ شهرٍ صافي ربحه بإشارته — لا فارقُ السوقية والتكلفة
//   ٢ ولونُه منه: الموجبُ بلون الربح والسالبُ بلون الخسارة
//   ٣ ولقطاتٌ بلا سجلّ ضخٍّ (‏net_profit = null) تبقى على فارق القيمة كما كانت — لا صفرَ مختلَق
//    node scripts/audit/perf_net_ui_d930.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5330;
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href);
const chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const body = (data, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(status === 200 ? { success: true, data } : { detail: data }) });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

const pt = (date, mv, inv, cash, contributed, net) => ({ date, market_value: mv, invested_amount: inv, cash_balance: cash,
  contributed, net_profit: net, unrealized_profit: mv - inv, governance_score: null, evaluation_score: null });
// سبتمبر–نوفمبر: السوقيةُ دون التكلفة (فارقٌ سالب) وصافي الربح موجب — وديسمبر صافي ربحه سالب
const NET = [pt("2026-09-30", 90000, 95000, 12000, 100000, 2000), pt("2026-10-31", 99000, 104000, 12500, 110000, 1500),
             pt("2026-11-30", 97500, 104000, 11000, 108000, 500), pt("2026-12-04", 96000, 104000, 11000, 108000, -1000)];
const WANT = ["+", "+", "+", "−"];
// بلا سجلّ ضخّ: يبقى الفارقُ القديم (سالباً هنا)
const LEGACY = [pt("2026-10-31", 99000, 104000, 12500, null, null), pt("2026-11-30", 97500, 104000, 11000, null, null)];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function read(vp, hist) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/portfolio/history") return r.fulfill(body(hist));
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  const lab = page.locator('[data-role="perf-net"]');
  await lab.first().waitFor({ state: "attached", timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(600);
  const cells = await lab.evaluateAll(els => els.map(e => ({ t: (e.textContent || "").trim(), s: e.getAttribute("style") || "" }))).catch(() => []);
  await ctx.close();
  return { cells, errs };
}

for (const [label, vp] of [["الحاسوب", { width: 1366, height: 900 }], ["الجوال", { width: 390, height: 844 }]]) {
  const { cells, errs } = await read(vp, NET);
  const signs = cells.map(c => c.t.charAt(0));
  // ‏D1188: الرقمُ بحبر النصّ من اللون نفسِه (‏--pos-fill · ‏--neg-fill) لأنّ ‏--pos-ink على الأبيض ‎3.3:1‎ لا يكفي نصّاً صغيراً
  const inks = cells.map(c => /--pos-(ink|fill)/.test(c.s) ? "+" : /--neg-(ink|fill)/.test(c.s) ? "−" : "?");
  say(cells.length === 4 && signs.join("") === WANT.join(""),
      `${label}: ١ رقمُ كلّ شهرٍ صافي ربحه بإشارته (ثلاثةُ أشهرٍ موجبة وإن كانت السوقيةُ دون التكلفة)`, cells.map(c => c.t).join(" · ") || "—");
  say(cells.length === 4 && inks.join("") === WANT.join(""), `${label}: ٢ اللونُ من صافي الربح — الموجبُ أخضر والسالبُ أحمر`, inks.join(" "));
  say(errs.length === 0, `${label}: لا خطأ في الصفحة`, errs[0] || "");
}
{
  const { cells, errs } = await read({ width: 1366, height: 900 }, LEGACY);
  say(cells.length === 2 && cells.every(c => c.t.startsWith("−") && /--neg-(ink|fill)/.test(c.s)),
      "٣ لقطاتٌ بلا سجلّ ضخٍّ تبقى على فارق القيمة — لا صفرَ مختلَق", cells.map(c => c.t).join(" · ") || "—");
  say(errs.length === 0, "٣ لا خطأ في الصفحة", errs[0] || "");
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
