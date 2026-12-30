// ─────────────────────────────────────────────────────────────────────────
// D1026 (المالك 2026-12-14): «بكلّ بساطة — التعقيدُ يكون بالخلفية، أنا كمستخدمٍ أريد بطاقةَ ترشيح عقدٍ ثمّ الدخولَ ثمّ الخروجَ بربح».
// تبويبُ «الصفقات» أوّلاً وافتراضاً في صقر الأمريكيّ: سطرُ حالٍ واحد، وبطاقةٌ لكلّ صفقةٍ بمراحلها الثلاث (الترشيح · الدخول · الخروج)
// وربحِها، وما فاق حدَّ الصفقة بطاقةٌ «لم يُدخل» — بلا قرص الأنظمة فوقها، في المظهرين على الحاسوب والجوال، ولا تبويبَ له في السعوديّ.
//    SHOTS=dir node scripts/audit/journey_ui_d1026.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5326;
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
const DIP = { ...OPEN, id: "d1", kind: "stock", contract: "TQQQ", symbol: "TQQQ", type: "stock", strike: null, expiry: null, qty: 3, entry_px: 54.2, cost: 163.6, trend: false, dip: true,
  mode: "calm", idx: "QQQ", n: 2, bid: 55.5, value: 166.5, pl: 1.9, pl_pct: 1.2 };   // ‏D1098: مسارُ الارتداد
const ST = (m, on, fl, vo = true, di = true, bare = false) => ({ ...ST0(m), positions: m === "us" && !bare ? [DIP, OPEN, FLOW, VOLP, { ...OPEN, id: "p2", symbol: "MSFT", trend: false }] : [], closed: m === "us" && !bare ? [SHUT] : [],
  settings: { per_trade: 1500, auto: false, dip: di, trend: on, fwd: fl, vol: vo, mode: "balanced" },
  dip: { date: day(now), at: iso(now - 600e3), next_at: "23:50", why: "المؤشران فوق سعر الشراء: QQQ عند 677.21 ويُشترى عند 614.62." },
  vol: { at: iso(now - 600e3), date: day(now), regime: "up", vix: 15.2, bought: 1, signals: [{ symbol: "NVDA", ratio: 3.0, chg: 2.0 }], skipped: {} }, fwd: { at: iso(now - 600e3), regime: "down", want: "put", open: 1, today: 1, bought: 1, skipped: {} },
  trend: { at: iso(now - 600e3), regime: "up", bought: 0, skipped: {}, per_trade: 1500,
    picks: [{ symbol: "SPY", strike: 680, expiry: day(now + 44 * 864e5), dte: 44, ask: 21.4, price: 680, qty: 0, cost: 2140, state: "over" }] } });

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"], ["الجوال · فاتح", { width: 360, height: 780 }, "light"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  const errs = [], posts = [];
  let on = true, fl = true, vo = true, di = true, bare = false;
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_tools", "1"); /* ‏D1104: بطاقاتُ الرحلة في لوحة الفحص — ولوحةُ الأمريكيّ يحرسها ‏saqr_us_d1104.mjs */ localStorage.removeItem("sp_saqr_tab"); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } });
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr/settings") { const b = JSON.parse(r.request().postData() || "{}"); posts.push(b); if (b.trend !== undefined) on = !!b.trend; if (b.fwd !== undefined) fl = !!b.fwd; if (b.vol !== undefined) vo = !!b.vol; if (b.dip !== undefined) di = !!b.dip; return r.fulfill(body(ST("us", on, fl, vo, di, bare))); }
    if (p === "/market/saqr") return r.fulfill(body(ST(u.searchParams.get("market") === "sa" ? "sa" : "us", on, fl, vo, di, bare)));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForSelector('[data-role="sq-nav"] [data-view]', { timeout: 20000 }).catch(() => {});   /* ‏D1097 */
  await page.waitForTimeout(2200); await paint(); await page.waitForTimeout(400);
  const nav = await page.locator('[data-role="sq-nav"] [data-view]').evaluateAll(bs => bs.map(b => b.getAttribute("data-view")));
  const sel = await page.locator('[data-role="sq-nav"] [aria-selected="true"]').last().getAttribute("data-view").catch(() => "");
  const hub = await page.locator(".sq-top").count();
  say(nav.slice(0, 3).join() === "dash,trade,rules" && sel === "cards" /* ‏D1104: في لوحة الفحص صفٌّ ثانٍ أوّلُه البطاقات */ && hub === 1, `${label}: ١ ‏D1038 «الصفقات» بين «المحفظة» و«الإعدادات» وافتراضُها على الترشيحات، والفينيكسُ فوقها`, JSON.stringify({ nav, sel, hub, e: errs[0] }));
  const cards = await page.evaluate(() => [...document.querySelectorAll('[data-role="sj-trade"], [data-role="sj-pick"]')].map(c => ({
    role: c.getAttribute("data-role"), state: c.getAttribute("data-state"), sym: c.querySelector(".sj-sym")?.textContent || "", pl: c.querySelector('[data-role="sj-pl"]')?.textContent || "",
    steps: [...c.querySelectorAll(".sj-step")].map(s => s.getAttribute("data-step") + ":" + s.getAttribute("data-state")), txt: c.textContent.replace(/\s+/g, " ") })));
  const o = cards.find(c => c.state === "open" && /XLF/.test(c.sym)), c = cards.find(c => c.state === "closed"), k = cards.find(c => c.role === "sj-pick");
  const fc = cards.find(c => /AAPL 327\.5/.test(c.sym));
  say(fc && /المضاربة اليومية/.test(fc.txt) && /عند 1\.56/.test(fc.txt) && /\+109\.0%/.test(fc.pl) && !cards.some(c => /MSFT/.test(c.sym)),
    `${label}: ٨ ‏D1030 · ‏D1232 بطاقةُ المضاربة اليومية (‏AAPL 327.5 بيع) باسم مسارها وخروجِها عند ثلاثة أضعاف (1.56 — ‏D1034) — والمركزُ خارج المسارين لا بطاقةَ له`, JSON.stringify(fc || {}).slice(0, 300));
  /* ‏D1098: مسارُ الارتداد أوّلاً — سطرُه بما ينتظره ووقتِ قراره وزرُّه، وبطاقتُه بمؤشّره وأسهمه ودفعته وخروجه بلا شريطِ أجل */
  const dc = cards.find(c => /TQQQ/.test(c.sym));
  const bars = () => page.locator('[data-role="sj"] .sj-bar').evaluateAll(bs => bs.map(b => b.getAttribute("data-role")));
  const b0 = await bars();
  const d1 = (await page.locator('[data-role="sj-dip-status"]').textContent().catch(() => "")) || "";
  const hold = await page.locator('[data-role="sj-trade"]').filter({ hasText: "TQQQ" }).locator(".sj-hold").count();
  await page.locator('[data-role="sj-dip-toggle"]').click().catch(() => {}); await page.waitForTimeout(500);
  const d2 = (await page.locator('[data-role="sj-dip-state"]').textContent().catch(() => "")) || "";
  say(b0[0] === "sj-dip" && dc && /مسار الارتداد/.test(dc.txt) && /هبوط QQQ/.test(dc.txt) && /3 أسهم بسعر 54\.20/.test(dc.txt) && /الدفعة 2 من 4/.test(dc.txt) && /عند الارتداد/.test(dc.txt) && !hold
      && /614\.62/.test(d1) && /23:50/.test(d1) && posts.some(b => b.dip === false && b.market === "us") && /موقوف/.test(d2),
    `${label}: ١١ ‏D1098 مسارُ الارتداد أوّلُ السطور بما ينتظره ووقتِ قراره، وزرُّه يرسل ‏{dip: false}، وبطاقتُه بأسهمها ودفعتها وخروجها`, JSON.stringify({ b0, dc: (dc || {}).txt, d1, d2, hold }).slice(0, 420));
  const f1 = (await page.locator('[data-role="sj-flow-status"]').textContent().catch(() => "")) || "";
  await page.locator('[data-role="sj-flow-toggle"]').click().catch(() => {}); await page.waitForTimeout(500);
  const f2 = (await page.locator('[data-role="sj-flow-state"]').textContent().catch(() => "")) || "";
  say(/السوق هابط/.test(f1) && /عقود البيع/.test(f1) && posts.some(b => b.fwd === false && b.market === "us") && /موقوف/.test(f2),
    `${label}: ٩ ‏D1030 سطرُ مسار التدفّق (السوقُ هابط ⇐ عقودُ البيع) وزرُّه يرسل ‏{fwd: false}`, JSON.stringify({ f1, f2 }));
  const vc = cards.find(c => /NVDA 194\.62/.test(c.sym));
  const v1 = (await page.locator('[data-role="sj-vol-status"]').textContent().catch(() => "")) || "";
  await page.locator('[data-role="sj-vol-toggle"]').click().catch(() => {}); await page.waitForTimeout(500);
  const v2 = (await page.locator('[data-role="sj-vol-state"]').textContent().catch(() => "")) || "";
  say(vc && /زخم الحجم/.test(vc.txt) && /عند 1\.80/.test(vc.txt) && /وقف 0\.60/.test(vc.txt) && /إشاراتُ اليوم 1/.test(v1) && posts.some(b => b.vol === false && b.market === "us") && /موقوف/.test(v2),
    `${label}: ١٠ ‏D1032 بطاقةُ زخم الحجم (‏NVDA) باسمها وجنيِها (1.80) ووقفِها (0.60)، وسطرُه (إشاراتُ اليوم 1) وزرُّه يرسل ‏{vol: false}`, JSON.stringify({ vc: (vc || {}).txt, v1, v2 }).slice(0, 300));
  say(cards.filter(c => c.role === "sj-trade").length === 5 && o && /XLF 50/.test(o.sym) && /\+26\.1%/.test(o.pl) && /\+\$118\.05/.test(o.pl)
      && o.steps.join() === "pick:done,entry:done,exit:now" && /3 بسعر 1\.50/.test(o.txt) && /بلا هدفٍ ولا وقف/.test(o.txt)
      && c && /XLE 90/.test(c.sym) && c.steps.join() === "pick:done,entry:done,exit:done" && /بيع بسعر 2\.40/.test(c.txt) && /\+58\.9%/.test(c.pl),
    `${label}: ٢ بطاقةٌ لكلّ صفقةٍ من القاعدة وحدها بمراحلها: ‏XLF مفتوحةٌ (دخولٌ 3 بسعر 1.50 · ربحٌ ‏+26.1٪) و‏XLE مغلقةٌ بخروجها (بيعٌ بسعر 2.40 · ‏+58.9٪)`,
    JSON.stringify(cards).slice(0, 500));
  say(k && /SPY 680/.test(k.sym) && /لم يُدخل/.test(k.txt) && /\$2,140/.test(k.txt) && /\$1,500/.test(k.txt) && k.steps.join() === "pick:done,entry:next,exit:next",
    `${label}: ٣ ترشيحٌ فوق حدّ الصفقة بطاقةٌ «لم يُدخل» بكلفته (2,140$) والحدّ (1,500$)`, JSON.stringify(k || {}).slice(0, 300));
  const s1 = (await page.locator('[data-role="sj-trend-status"]').textContent().catch(() => "")) || "";
  await page.locator('[data-role="sj-trend-toggle"]').click().catch(() => {}); await page.waitForTimeout(500);
  const s2 = (await page.locator('[data-role="sj-trend-state"]').textContent().catch(() => "")) || "";
  say(/السوق صاعد/.test(s1) && posts.some(b => b.trend === false && b.market === "us") && /موقوف/.test(s2),
    `${label}: ٤ سطرُ الحال (السوق صاعد) وزرُّ الإيقاف يرسل ‏{trend: false}`, JSON.stringify({ s1, s2, posts }));
  if (SHOTS) await page.locator('[data-role="sj"]').screenshot({ path: `${SHOTS}/sj-${vp.width}-${theme}.png` });
  const m = await page.evaluate(() => {
    const root = document.querySelector('[data-role="sj"]'); const W = document.documentElement.clientWidth;
    let minT = 99, minF = 99, over = 0;
    root.querySelectorAll("button").forEach(b => { const r = b.getBoundingClientRect(); if (r.width && r.height) minT = Math.min(minT, r.height, r.width); });
    root.querySelectorAll("*").forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return; over = Math.max(over, r.right - W, -r.left);
      if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); });
    return { minT: Math.round(minT), minF, over: Math.round(over), rtl: getComputedStyle(root).direction, docOver: document.documentElement.scrollWidth - W };
  });
  say(m.minT >= 32 && m.minF >= 9.5 && m.over <= 1 && m.docOver <= 1 && m.rtl === "rtl", `${label}: ٥ لمسٌ ≥32 وخطٌّ ≥9.5 بلا فيضٍ واتّجاهٌ من اليمين`, JSON.stringify(m));
  /* ‏D1098: مسارٌ موقوفٌ بلا مركزٍ لا سطرَ له — والارتدادُ وحده باقٍ */
  on = fl = vo = false; di = true; bare = true;
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.waitForSelector('[data-role="sj-dip"]', { timeout: 20000 }).catch(() => {}); await paint(); await page.waitForTimeout(400);
  const b1 = await bars();
  if (SHOTS) await page.locator('[data-role="sj"]').screenshot({ path: `${SHOTS}/sj-bare-${vp.width}-${theme}.png` }).catch(() => {});
  say(b1.join() === "sj-dip", `${label}: ١٢ ‏D1098 المساراتُ الموقوفةُ بلا مراكز لا سطورَ لها — سطرُ الارتداد وحده`, b1.join());
  await page.locator('[data-role="sq-market"] [data-market="sa"]').click().catch(() => {}); await page.waitForTimeout(700);
  const navSa = await page.locator('[data-role="sq-nav"] [data-view]').evaluateAll(bs => bs.map(b => b.getAttribute("data-view")));
  const selSa = await page.locator('[data-role="sq-nav"] [aria-selected="true"]').last().getAttribute("data-view").catch(() => "");
  say(!navSa.includes("trade") && selSa === "opps" && await page.locator('[data-role="sj"]').count() === 0, `${label}: ٦ ‏D1038 «الصفقات» في السعوديّ هي الفرص — لا بطاقاتِ المسارات فيه`, navSa.join(",") + " · " + selSa);
  say(errs.length === 0, `${label}: ٧ لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
