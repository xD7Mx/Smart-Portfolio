// ─────────────────────────────────────────────────────────────────────────
// D1036 (المالك 2026-12-15): «أعِد تصميمَ تبويبات صقر كاملةً بواجهةٍ بسيطة» — ومثالُه تبويبُ «الصفقات».
// ثلاثةُ تبويباتٍ رئيسةٍ للأمريكيّ (الصفقات · الأداء · المسارات) وصفُّ أدواتٍ صغيرٌ تحتها بكلّ ما كان (لا يُحذف شيء)؛ «الأداء» خلاصةٌ
// وسطرٌ لكلّ مسار، و«المسارات» بطاقةٌ لكلّ مسارٍ بقاعدته وقياسه وحدّه وزرّه؛ وقرصُ الأنظمة في «المحفظة والمتابعة» وحدها — في المظهرين.
//    SHOTS=dir node scripts/audit/saqr_tabs_d1036.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5338;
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
const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const SHOTS = process.env.SHOTS;
const now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00", day = ms => new Date(ms).toISOString().slice(0, 10);
const SES = { us: { market: "us", state: "open", label: "مفتوح", detail: "", next: iso(now + 3 * 3600e3) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * 3600e3) } };
const OPEN = { id: "p1", kind: "option", contract: "XLFC", symbol: "XLF", type: "call", strike: 50, expiry: day(now + 30 * 864e5), qty: 3, entry_px: 1.5, cost: 451.95,
  opened: iso(now - 14 * 864e5), stop: 0, peak: 1.9, bid: 1.9, ask: 1.95, S: 52, S0: 50, target: null, why: [], src: "saqr", auto: true, trend: true,
  value: 570, pl: 118.05, pl_pct: 26.1 };
const SHUT = { ...OPEN, id: "c1", symbol: "XLE", strike: 90, expiry: day(now - 5 * 864e5), opened: iso(now - 50 * 864e5), exit_px: 2.4, proceeds: 718, closed: iso(now - 7 * 864e5),
  reason: "time", reason_ar: "الأجل", pl: 266.1, pl_pct: 58.9 };
const ST0 = (m) => ({ market: m, ccy: m === "sa" ? "SAR" : "USD", on: true, capital: 200, goal: 10000, cash: 200, equity: 200, pl: 0, pl_pct: 0, progress: 2, started: iso(now - 9e8),
  positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: null, realized: 0, fees: 0, today: { wins: 0, losses: 0, realized: 0, new: 0 },
  exposure: { contracts: 0, cost: 0, value: 0, ret: 0 }, equity_curve: [], signals: [], log: [], gates: [], settings: { per_trade: 200, auto: true, mode: "balanced" },
  orders: [], day: { pl: 0, target: 100, progress: 0 }, session: SES[m], health: { news: true, events: true }, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null },
  tier: { frac: 0.5, seats: 2 }, scan: { at: iso(now - 600e3), universe: 131, movers: 41, pool: 24, deep: 8, budget: 100, tier: { frac: 0.5, seats: 2 } },
  rules: { fee: 0.65, stop: 0.6, take: 2, dte: [150, 430], max_spread: 10, delta: [0.3, 0.85], burn: 3, exit_dte: 14, day_loss: 15, max_new_day: 3, mode: "balanced", scan_min: 20,
    trail: [1.5, 1.8, 0.75], tiers: [[500, 0.5, 2], [2000, 0.3, 3], [10000, 0.2, 5], [null, 0.1, 8]] } });

const FLOW = { ...OPEN, id: "f1", symbol: "AAPL", type: "put", strike: 327.5, expiry: day(now + 2 * 864e5), qty: 2, entry_px: 0.52, cost: 105.3, trend: false, fwd: true, take_x: 3,
  bid: 1.10, value: 220, pl: 114.7, pl_pct: 109.0 };   // ‏D1030: مسارُ التدفّق
const VOLP = { ...OPEN, id: "v1", symbol: "NVDA", strike: 194.62, expiry: day(now + 12 * 864e5), qty: 2, entry_px: 1.2, cost: 241.3, trend: false, vol: true,
  bid: 1.5, value: 300, pl: 58.7, pl_pct: 24.3 };   // ‏D1032: زخمُ الحجم
const ST = (m, on, fl, vo = true) => ({ ...ST0(m), positions: m === "us" ? [OPEN, FLOW, VOLP, { ...OPEN, id: "p2", symbol: "MSFT", trend: false }] : [], closed: m === "us" ? [SHUT] : [],
  settings: { per_trade: 1500, auto: false, trend: on, fwd: fl, vol: vo, mode: "balanced" },
  vol: { at: iso(now - 600e3), date: day(now), regime: "up", vix: 15.2, bought: 1, signals: [{ symbol: "NVDA", ratio: 3.0, chg: 2.0 }], skipped: {} }, fwd: { at: iso(now - 600e3), regime: "down", want: "put", open: 1, today: 1, bought: 1, skipped: {} },
  trend: { at: iso(now - 600e3), regime: "up", bought: 0, skipped: {}, per_trade: 1500,
    picks: [{ symbol: "SPY", strike: 680, expiry: day(now + 44 * 864e5), dte: 44, ask: 21.4, price: 680, qty: 0, cost: 2140, state: "over" }] } });

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"], ["الجوال · فاتح", { width: 360, height: 780 }, "light"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  const errs = [], posts = [];
  let on = true, fl = true, vo = false;
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.removeItem("sp_saqr_tab"); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } });
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr/settings") { const b = JSON.parse(r.request().postData() || "{}"); posts.push(b); if (b.trend !== undefined) on = !!b.trend; if (b.fwd !== undefined) fl = !!b.fwd; if (b.vol !== undefined) vo = !!b.vol; return r.fulfill(body(ST("us", on, fl, vo))); }
    if (p === "/market/saqr") return r.fulfill(body(ST(u.searchParams.get("market") === "sa" ? "sa" : "us", on, fl, vo)));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2200); await paint(); await page.waitForTimeout(400);
  const nav = await page.evaluate(() => ({
    main: [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(b => b.getAttribute("data-view")),
    tools: [...document.querySelectorAll('[data-role="sq-nav-tools"] [data-view]')].map(b => b.getAttribute("data-view")),
    sel: document.querySelector('[data-role="sq-nav"] [aria-selected="true"]')?.getAttribute("data-view"), hub: document.querySelectorAll(".sq-top").length,
    auto: document.querySelectorAll('[data-role="sq-auto"]').length, state: document.querySelector('[data-role="sq-state"]')?.textContent || "" }));
  say(nav.main.join() === "trade,perf,paths" && nav.tools.join() === "dash,opps,options,unusual,log,rules" && nav.sel === "trade" && nav.hub === 0
      && nav.auto === 0 && /2 مسارات تعمل/.test(nav.state),
    `${label}: ١ ثلاثةُ تبويباتٍ رئيسة (الصفقات · الأداء · المسارات) وصفُّ الأدوات كاملاً تحتها، و«الصفقات» افتراضاً بلا قرص، والرأسُ «2 مسارات تعمل» بلا زرّ التداول الآليّ المعتاد`, JSON.stringify(nav));
  await page.locator('[data-role="sq-nav-main"] [data-view="perf"]').click(); await page.waitForTimeout(500);
  const pf = await page.evaluate(() => ({ net: document.querySelector('[data-role="sqp-net"]')?.textContent.replace(/\s+/g, " ") || "",
    paths: [...document.querySelectorAll('[data-role="sqp-path"]')].map(e => [e.getAttribute("data-path"), e.textContent.replace(/\s+/g, " ")]),
    curve: !!document.querySelector('[data-role="sqp-curve"]'), hub: document.querySelectorAll(".sq-top").length }));
  const fwdRow = (pf.paths.find(x => x[0] === "fwd") || [])[1] || "", trRow = (pf.paths.find(x => x[0] === "trend") || [])[1] || "";
  say(/صافي الربح/.test(pf.net) && pf.paths.map(x => x[0]).slice(0, 3).join() === "trend,fwd,vol" && /مفعَّل/.test(fwdRow) && /\+\$114\.70/.test(fwdRow)
      && /مغلقة\s*1/.test(trRow) && /100%/.test(trRow) && pf.hub === 0,
    `${label}: ٢ «الأداء»: صافي الربح، وسطرٌ لكلّ مسار (التدفّق مفعَّلٌ بربح ‏+114.70، والقاعدةُ صفقةٌ مغلقةٌ رابحة 100%) بلا قرص`, JSON.stringify(pf).slice(0, 400));
  if (SHOTS) await page.locator('[data-role="sq"]').screenshot({ path: `${SHOTS}/d1036-perf-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sq-nav-main"] [data-view="paths"]').click(); await page.waitForTimeout(500);
  const px = await page.evaluate(() => [...document.querySelectorAll('[data-role="sqx-path"]')].map(e => [e.getAttribute("data-path"), e.getAttribute("data-on"), e.textContent.replace(/\s+/g, " ")]));
  await page.locator('[data-role="sqx-path"][data-path="vol"] [data-role="sqx-toggle"]').click().catch(() => {}); await page.waitForTimeout(500);
  const volOn = await page.locator('[data-role="sqx-path"][data-path="vol"]').getAttribute("data-on").catch(() => "");
  say(px.map(x => x[0]).join() === "fwd,vol,trend" && px[0][1] === "1" && /\+200%/.test(px[0][2]) && /\$200/.test(px[0][2]) && /\$250/.test(px[1][2]) && /\$1,500/.test(px[2][2])
      && posts.some(b => b.vol === true && b.market === "us") && volOn === "1",
    `${label}: ٣ «المسارات»: بطاقةٌ لكلّ مسارٍ بقاعدته وخروجه وقياسه وحدّه (200$ · 250$ · 1,500$)، وزرُّ زخم الحجم يرسل ‏{vol: true}`, JSON.stringify(px.map(x => [x[0], x[1]])));
  if (SHOTS) await page.locator('[data-role="sq"]').screenshot({ path: `${SHOTS}/d1036-paths-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sq-nav-tools"] [data-view="dash"]').click(); await page.waitForTimeout(600);
  const dashHub = await page.locator(".sq-top").count();
  const m = await page.evaluate(() => {
    const root = document.querySelector('[data-role="sq-nav"]'); const W = document.documentElement.clientWidth;
    let minT = 99, minF = 99, over = 0;
    root.querySelectorAll("button").forEach(b => { const r = b.getBoundingClientRect(); if (r.width && r.height) minT = Math.min(minT, r.height, r.width); });
    root.querySelectorAll("*").forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return; over = Math.max(over, r.right - W, -r.left);
      if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); });
    return { minT: Math.round(minT), minF, over: Math.round(over), docOver: document.documentElement.scrollWidth - W };
  });
  say(dashHub === 1 && m.minT >= 32 && m.minF >= 9.5 && m.over <= 1 && m.docOver <= 1,
    `${label}: ٤ القرصُ في «المحفظة والمتابعة» وحدها، والتبويباتُ لمسٌ ≥32 وخطٌّ ≥9.5 بلا فيض`, JSON.stringify({ dashHub, ...m }));
  await page.locator('[data-role="sq-market"] [data-market="sa"]').click().catch(() => {}); await page.waitForTimeout(700);
  const sa = await page.evaluate(() => ({ main: document.querySelectorAll('[data-role="sq-nav-main"]').length,
    views: [...document.querySelectorAll('[data-role="sq-nav"] [data-view]')].map(b => b.getAttribute("data-view")) }));
  say(sa.main === 0 && sa.views.join() === "dash,opps,log,rules", `${label}: ٥ السعوديُّ بلا تبويباتِ المسارات — المحفظة والفرص والسجل والإعدادات`, JSON.stringify(sa));
  say(errs.length === 0, `${label}: ٦ لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
