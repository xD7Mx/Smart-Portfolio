// ─────────────────────────────────────────────────────────────────────────
// D1036 · D1038 (المالك 2026-12-15): «تبويبٌ للمحفظة، وتبويبُ الصفقات داخله بطاقاتُ الترشيح، وتبويبُ الإعدادات» — و«رجِّع الفينيكس».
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
  rules: { fee: 0.65, fee_pct: 0.155, tasi_panic: -2, growth: 10, min_turnover: 10e6, /* ‏D1060: ما تقرؤه «الإعدادات» في السعوديّ */ stop: 0.6, take: 2, dte: [150, 430], max_spread: 10, delta: [0.3, 0.85], burn: 3, exit_dte: 14, day_loss: 15, max_new_day: 3, mode: "balanced", scan_min: 20,
    trail: [1.5, 1.8, 0.75], tiers: [[500, 0.5, 2], [2000, 0.3, 3], [10000, 0.2, 5], [null, 0.1, 8]] } });

const FLOW = { ...OPEN, id: "f1", symbol: "AAPL", type: "put", strike: 327.5, expiry: day(now + 2 * 864e5), qty: 2, entry_px: 0.52, cost: 105.3, trend: false, fwd: true, take_x: 3,
  bid: 1.10, value: 220, pl: 114.7, pl_pct: 109.0 };   // ‏D1030: مسارُ التدفّق
const VOLP = { ...OPEN, id: "v1", symbol: "NVDA", strike: 194.62, expiry: day(now + 12 * 864e5), qty: 2, entry_px: 1.2, cost: 241.3, trend: false, vol: true,
  bid: 1.5, value: 300, pl: 58.7, pl_pct: 24.3 };   // ‏D1032: زخمُ الحجم
const HIP = { id: "h1", kind: "stock", contract: "2222", symbol: "2222", name: "أرامكو السعودية", type: "stock", qty: 10, entry_px: 25.0, cost: 250.39, opened: iso(now - 17 * 864e5),
  stop: 0, peak: 25, bid: 27.0, S: 27.05, hi52: true, hi52_pk: 27.5, hi52_hi: 24.9, held_n: 12, src: "hi52", auto: true, managed: true, value: 270, pl: 19.61, pl_pct: 7.8 };   // ‏D1060
const ST = (m, on, fl, vo = true) => ({ ...ST0(m), positions: m === "us" ? [OPEN, FLOW, VOLP, { ...OPEN, id: "p2", symbol: "MSFT", trend: false }] : [HIP], closed: m === "us" ? [SHUT] : [],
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
    if (p === "/market/saqr/unusual") return r.fulfill(body(null));
    if (p === "/market/saqr/presession") return r.fulfill(body(null));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  /* ‏D1097 (كـD1081): تُنتظر التبويباتُ نفسُها حتى عشرين ثانية — أوّلُ صفحةٍ وسط اللجنة المزدحمة تتأخّر عن المهلة الثابتة */
  await page.waitForSelector('[data-role="sq-nav-main"] [data-view]', { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(2200); await paint(); await page.waitForTimeout(400);
  const st = () => page.evaluate(() => ({
    main: [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(b => b.getAttribute("data-view") + (b.getAttribute("aria-selected") === "true" ? "*" : "")),
    sub: [...document.querySelectorAll('[data-role="sq-nav-sub"] [data-view]')].map(b => b.getAttribute("data-view") + (b.getAttribute("aria-selected") === "true" ? "*" : "")),
    labels: [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(b => b.textContent.trim()),
    hub: document.querySelectorAll(".sq-top").length, jr: !!document.querySelector('[data-role="sj"]'), perf: !!document.querySelector('[data-role="sqp"]'),
    paths: document.querySelectorAll('[data-role="sqx-path"]').length, uoa: !!document.querySelector('[data-role="uoa"]'),
    state: document.querySelector('[data-role="sq-state"]')?.textContent || "", auto: document.querySelectorAll('[data-role="sq-auto"]').length,
    /* ‏D1043: ما في «المحفظة» */
    newrun: (() => { const b = document.querySelector('.sq-pane [data-role="sq-newrun"]'); return b ? (b.disabled ? "off" : "on") : "none"; })(),   /* ‏D1055 */
    /* ‏D1044: ما في «الإعدادات» */
    set: ["sq-settings", "sq-budget", "sq-per-trade", "sq-max-pos", "sq-day-target", "sq-rules", "sq-rules-exit", "sq-rules-size"].map(r => r + ":" + document.querySelectorAll(`.sq-pane [data-role="${r}"]`).length).join()
      + "|" + (document.querySelector('.sq-pane [data-role="sq-settings"]')?.getAttribute("data-lean") || "") + "|" + (document.querySelector('.sq-pane [data-role="sq-settings"] h4')?.textContent || ""),
    pf: ["sqp", "sp-sum", "sp-reset", "sq-budget", "sq-status-h", "sq-health", "sq-equity", "sp-open", "sp-closed"].map(r => r + ":" + document.querySelectorAll(`.sq-pane [data-role="${r}"]`).length).join() }));
  const a = await st();
  say(a.main.join() === "dash,trade*,rules" && a.labels.join() === "المحفظة,الصفقات,الإعدادات" && a.sub.length === 0 /* ‏D1042: «الصفقات» بطاقاتُ الترشيح وحدها */
      && a.hub === 1 && a.jr && a.auto === 0 && /مساران يعملان/.test(a.state),
    `${label}: ١ ‏D1038 · ‏D1042 ثلاثةُ تبويباتٍ (المحفظة · الصفقات · الإعدادات) و«الصفقات» افتراضاً ببطاقات الترشيح وحدها، والفينيكسُ فوقها`, JSON.stringify(a));
  await page.locator('[data-role="sq-nav-main"] [data-view="dash"]').click(); await page.waitForTimeout(600);
  const b = await st();
  say(b.main.join() === "dash*,trade,rules" && b.sub.join() === "pf*,log" && b.perf && b.hub === 1
      && b.pf === "sqp:1,sp-sum:0,sp-reset:0,sq-budget:0,sq-status-h:0,sq-health:0,sq-equity:0,sp-open:1,sp-closed:1",
    `${label}: ٢ ‏D1043 «المحفظة» خلاصةٌ واحدة (صافي الربح وسطرُ كلّ مسار) ثمّ المراكزُ والمغلقة — لا لوحةَ أرقامٍ ثانية ولا «تجربةٌ جديدة» ولا «حالُ صقر» ولا «الميزانية»، والفينيكسُ باقٍ`, JSON.stringify(b));
  if (SHOTS) await page.locator('[data-role="sq"]').screenshot({ path: `${SHOTS}/d1038-pf-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sq-nav-main"] [data-view="rules"]').click(); await page.waitForTimeout(600);
  const c = await st();
  await page.locator('[data-role="sqx-path"][data-path="vol"] [data-role="sqx-toggle"]').click().catch(() => {}); await page.waitForTimeout(500);
  say(c.main.join() === "dash,trade,rules*" && c.sub.length === 0 && c.paths === 5 /* ‏D1098: والارتداد */ && c.hub === 1 && posts.some(x => x.vol === true && x.market === "us")
      && c.set === "sq-settings:1,sq-budget:1,sq-per-trade:0,sq-max-pos:0,sq-day-target:0,sq-rules:0,sq-rules-exit:0,sq-rules-size:0|1|قيمةُ المحفظة"
      && c.newrun === "off" /* ‏D1055: «محفظةٌ جديدة» موقوفةٌ ومراكزُها قائمة */,
    `${label}: ٣ ‏D1044 «الإعدادات»: بطاقةٌ لكلّ مسارٍ بزرّه (زخمُ الحجم يرسل ‏{vol: true}) ثمّ قيمةُ المحفظة وحدها — لا «أوامرُك لصقر» ولا قواعدُ الصيد المعتاد`, JSON.stringify(c));
  if (SHOTS) await page.locator('[data-role="sq"]').screenshot({ path: `${SHOTS}/d1038-rules-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sq-nav-main"] [data-view="trade"]').click(); await page.waitForTimeout(500);
  if (SHOTS) await page.locator('[data-role="sq"]').screenshot({ path: `${SHOTS}/d1038-trade-${vp.width}-${theme}.png` }).catch(() => {});
  /* ٤ ‏D1042 (المالك 2026-12-15: «التبويباتُ القديمة… تشوّش عليّ»): لا «غير الاعتيادية» ولا «الفرص» ولا «عقود الخيارات» في صقر الأمريكيّ،
     ومن حُفظ على إحداها يُفتح على بطاقات الترشيح */
  await page.evaluate(() => localStorage.setItem("sp_saqr_tab", "unusual")); await page.reload({ waitUntil: "load" }).catch(() => {});
  await page.waitForSelector('[data-role="sq-nav-main"] [data-view]', { timeout: 20000 }).catch(() => {});   /* ‏D1097 */
  await page.waitForTimeout(2200); await paint(); await page.waitForTimeout(300);
  const d = await st();
  const allViews = await page.evaluate(() => [...document.querySelectorAll('[data-role="sq-nav"] [data-view]')].map(b => b.getAttribute("data-view")));
  say(d.main.join() === "dash,trade*,rules" && d.sub.length === 0 && d.jr && !d.uoa && !allViews.some(v => ["unusual", "opps", "options"].includes(v)),
    `${label}: ٤ ‏D1042 لا تبويباتٍ قديمة في صقر الأمريكيّ — والمحفوظُ على «غير الاعتيادية» يُفتح على بطاقات الترشيح`, JSON.stringify({ d, allViews }));
  const m = await page.evaluate(() => {
    const root = document.querySelector('[data-role="sq-nav"]'); const W = document.documentElement.clientWidth;
    let minT = 99, minF = 99, over = 0;
    root.querySelectorAll("button").forEach(b => { const r = b.getBoundingClientRect(); if (r.width && r.height) minT = Math.min(minT, r.height, r.width); });
    root.querySelectorAll("*").forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return; over = Math.max(over, r.right - W, -r.left);
      if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); });
    return { minT: Math.round(minT), minF, over: Math.round(over), docOver: document.documentElement.scrollWidth - W };
  });
  say(m.minT >= 32 && m.minF >= 9.5 && m.over <= 1 && m.docOver <= 1, `${label}: ٥ لمسٌ ≥32 وخطٌّ ≥9.5 بلا فيض`, JSON.stringify(m));
  await page.locator('[data-role="sq-market"] [data-market="sa"]').click().catch(() => {}); await page.waitForTimeout(700);
  const e = await st();
  const saPeak = await page.evaluate(() => document.querySelectorAll('.sq-pane [data-role="sj-hi52"]').length);   /* ‏D1060 */
  const saOld = await page.evaluate(() => document.querySelectorAll('.sq-pane [data-role="so"], .sq-pane [data-role="sq-signals"]').length);   /* ‏D1062 */
  const saCard = await page.evaluate(() => [...document.querySelectorAll('[data-role="sj-sa"] [data-role="sj-trade"]')].map(c => c.textContent.replace(/\s+/g, " ")));
  say(saCard.length === 1 && /24\.20/.test(saCard[0]) && /28/.test(saCard[0]) && /أرامكو/.test(saCard[0]) && /25\.00/.test(saCard[0]),
    `${label}: ٥د ‏D1060 بطاقةُ القمّة السنوية: الترشيحُ ثمّ الدخولُ (10 بسعر 25.00) ثمّ الخروجُ بوقفٍ عند 24.20 (12٪ دون 27.50) أو بعد 28 جلسة`, saCard[0] || "");
  if (SHOTS) await page.locator('[data-role="sj-sa"]').screenshot({ path: `${SHOTS}/d1060-sa-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sq-nav-main"] [data-view="rules"]').click().catch(() => {}); await page.waitForTimeout(600);
  const saRules = await page.evaluate(() => [...document.querySelectorAll('[data-role="sqx-path"]')].map(x => x.getAttribute("data-path")).join());
  const saSet = await page.evaluate(() => [document.querySelector('.sq-pane [data-role="sq-settings"]')?.getAttribute("data-lean") || "", document.querySelectorAll('.sq-pane [data-role="sq-rules"]').length].join("|"));
  say(saPeak === 1 && saRules === "hi52" && saOld === 0 && saSet === "1|0",
    `${label}: ٥ج ‏D1060 · ‏D1062 السعوديّ: «الصفقات» مسارُ القمّة السنوية وحده (لا الفرصُ القديمة)، و«الإعدادات» بطاقتُه ثمّ قيمةُ المحفظة وحدها`, JSON.stringify({ saPeak, saOld, saRules, saSet }));
  await page.locator('[data-role="sq-nav-main"] [data-view="dash"]').click().catch(() => {}); await page.waitForTimeout(600);
  const e2 = await st();
  say(e.main.map(x => x.replace("*", "")).join() === "dash,opps,rules" && e.labels.join() === "المحفظة,الصفقات,الإعدادات" && e.hub === 1
      && /sp-sum:0/.test(e2.pf) && /sq-status-h:0/.test(e2.pf) && /sqp:1/.test(e2.pf) /* ‏D1062: السعوديُّ بالتصميم الموحّد */,
    `${label}: ٥ب ‏D1062 السعوديّ بالتبويبات الثلاثة نفسِها وبالتصميم الموحّد — «المحفظة» خلاصةُ المسارات ثمّ المراكزُ والمغلقة`, JSON.stringify({ e, pf: e2.pf }));
  say(errs.length === 0, `${label}: ٦ لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
