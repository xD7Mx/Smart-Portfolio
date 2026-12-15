// ─────────────────────────────────────────────────────────────────────────
// D994 — المالك 2026-12-09: «مشكلةُ تحريك الشارت والرسم انحلّت في الجوال، لكن على الكمبيوتر لم تنحلّ — لازم أحرّك الأسهم علشان يطفي تلقائي،
//  أريد تلقائي مطفيّاً افتراضياً».
//  السببُ الجذريّ: ‏D929 أطفأ التلقائيّ للإصبع العموديّ وحده (‏touchmove)، والفأرةُ بلا نظير — والمكتبةُ لا تحرّك الأسعارَ بالسحب ما دام
//  المقياسُ تلقائياً. فالغرفةُ تلائم الأسعارَ مرّةً عند كلّ مشهدٍ جديد ثمّ تطفئ التلقائيّ:
//  ١ الحاسوب: بعد التحميل التلقائيُّ مطفأ وزرُّه غيرُ مضغوط، والمدى السعريُّ يحوي آخرَ شمعة (لوئم)، ولا زرَّ عودةٍ ظاهر
//  ٢ سحبُ الفأرة عمودياً في اللوحة يحرّك الأسعار (المدى يتغيّر) ويُظهر زرَّ العودة؛ والعودةُ تلائم من جديد ويختفي زرُّها والتلقائيُّ مطفأ
//  ٣ «تلقائي» يشغّله (والسحبُ العموديُّ لا يحرّك الأسعار حينها كما في المكتبة) ثمّ يطفئه — ويبقى مشغَّلاً بإرادة المالك عند تبديل الإطار
//  ٤ تبديلُ الإطار وهو مطفأ: يلائم المشهدَ الجديد والتلقائيُّ مطفأ
//  ٥ ‏D1028: صفحةُ الشركة كالغرفة — التلقائيُّ مطفأٌ افتراضاً
//    node scripts/audit/chart_auto_d994.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5409;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const SHOTS = process.env.SHOTS;
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّحُ أو playwright غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(0); }

let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00";
const SES = { market: "us", state: "open", label: "السوق مفتوح", detail: "", next: null };
const ADVICE = { per_trade: 150, seats: 3, equity: 450, day_loss_cap: 67.5, measured: iso(now - 1800e3), fits_now: 2, strong: 4, cheapest: 95.65,
  levels: [{ k: 1, symbol: "AAA", side: "call", grade: "اكتمال", cost: 120.65, budget: 120.65, per_trade: 120.65 },
    { k: 2, symbol: "CCC", side: "put", grade: "اكتمال", cost: 95.65, budget: 216.3, per_trade: 120.65 },
    { k: 3, symbol: "BBB", side: "call", grade: "قويّة", cost: 210.65, budget: 426.95, per_trade: 210.65 }],
  record: null, record_need: 30, record_have: 4 };
const NONE = { ...ADVICE, measured: null, fits_now: 0, levels: [], strong: undefined, cheapest: undefined };
const ST = (m, adv) => ({ market: m, ccy: m === "sa" ? "SAR" : "USD", on: true, capital: 450, goal: 100000, cash: 300, equity: 450, pl: 0, pl_pct: 0, progress: 0,
  started: iso(now - 86400e3 * 7), tier: { frac: 0.25, seats: 3 }, positions: [], closed: [], n_closed: 4, wins: 2, losses: 2, win_rate: 50, realized: 12, fees: 3,
  today: { wins: 0, losses: 0, realized: 0, new: 1 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [[iso(now - 3600e3), 440], [iso(now), 450]],
  signals: [], log: [], gates: [], scan: null, session: SES, last_cycle: null, last_check: null, health: {}, broker: { linked: false, name: "IBKR" }, runs: [],
  running: { on: false, msg: "", at: null }, settings: { per_trade: 150, opt_stop: 40, stock_stop: 7, take_x: 2, mode: "balanced", auto: true, sides: "both", instruments: "both", day_target: 100 },
  day: { date: "2026-12-08", pl: 37.2, target: 100, hit: null, new: 1, progress: 37 }, orders: [], pulse: null, geo: null, rules: { stop: 0.6, take: 2, growth: 15 },
  regime: null, opps: null, budget_advice: m === "us" ? adv : null });
const bars = (n = 160, base = 90) => Array.from({ length: n }, (_, i) => {
  const day = new Date(Date.UTC(2026, 3, 1) + i * 864e5).toISOString().slice(0, 10);
  const c = base + i * 0.08 + Math.sin(i / 2) * 1.2, o = base + (i - 1) * 0.08 + Math.sin((i - 1) / 2) * 1.2;
  return { date: day, open: o, high: Math.max(o, c) + 0.6, low: Math.min(o, c) - 0.6, close: c, volume: 1e6 };
});
const HOLD = [["2222", "أرامكو السعودية"], ["1120", "مصرف الراجحي"], ["2010", "سابك"], ["7010", "إس تي سي"]]
  .map(([symbol, name_ar], i) => ({ company: { symbol, name_ar }, last_price: 25 + i, change_pct: 0.4 }));
const PAINT = th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); };
const FLOOR = sel => { let minF = 99; const W = document.documentElement.clientWidth;
  document.querySelectorAll(sel).forEach(r => r.querySelectorAll("*").forEach(e => { if (e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
    minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); }));
  return { minF, over: document.documentElement.scrollWidth - W }; };




const browser = await chromium.launch({ executablePath: CHROME });
const ROUTE = async page => {
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "ياهو", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ us: SES, sa: { ...SES, market: "sa", state: "closed", label: "السوق مغلق" } }));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
};
const st = (page, sel) => page.evaluate(sel => { const c = document.querySelector(sel); const pr = (c?.dataset.pr || "").split(",").map(Number);
  const btn = c?.querySelector('[data-role="pc-auto"]'); const live = c?.querySelector('[data-role="pc-live"]');
  return { auto: c?.dataset.auto ?? null, pr: pr.length === 2 && pr.every(isFinite) ? pr : null, pressed: btn?.getAttribute("aria-pressed") ?? null, live: !!live && !!live.offsetParent,
    bars: Number(c?.dataset.bars || 0) }; }, sel);
const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1 });
const page = await ctx.newPage();
const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
await page.addInitScript(() => { try { if (!sessionStorage.getItem("d994")) { sessionStorage.setItem("d994", "1");
  localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1"); } } catch { /* */ } });
await ROUTE(page);
await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
const R = '[data-role="troom-one"] [data-role="pro-chart"]';
await page.locator(R).waitFor({ timeout: 15000 }).catch(() => {}); await sleep(2600);
const lastClose = bars().at(-1).close;
const a = await st(page, R);
say(a.auto === "0" && a.pressed === "false" && a.pr && a.pr[0] < lastClose && lastClose < a.pr[1] && !a.live && a.bars > 0,
  "١ الحاسوب: بعد التحميل «تلقائي» مطفأ وزرُّه غيرُ مضغوط، والمدى السعريُّ لوئم فيحوي آخرَ شمعة، ولا زرَّ عودة", JSON.stringify({ a, lastClose: +lastClose.toFixed(2) }));
// ٢ سحبٌ عموديٌّ بالفأرة في منتصف اللوحة الرئيسة
const box = await page.locator(`${R} canvas`).first().boundingBox();
const drag = async dy => { const x = box.x + box.width * 0.45, y = box.y + box.height * 0.35; await page.mouse.move(x, y); await page.mouse.down();
  for (let k = 1; k <= 8; k++) { await page.mouse.move(x, y + dy * k / 8); await sleep(25); } await page.mouse.up(); await sleep(900); };
await drag(90);
const b = await st(page, R);
const shift = b.pr && a.pr ? Math.abs(b.pr[0] - a.pr[0]) + Math.abs(b.pr[1] - a.pr[1]) : 0;
await page.locator(`${R} [data-role="pc-live"]`).click().catch(() => {}); await sleep(1200);
const c2 = await st(page, R);
const back = c2.pr && a.pr ? Math.abs(c2.pr[0] - a.pr[0]) + Math.abs(c2.pr[1] - a.pr[1]) : 99;
say(b.auto === "0" && shift > (a.pr[1] - a.pr[0]) * 0.05 && b.live && c2.auto === "0" && !c2.live && back < (a.pr[1] - a.pr[0]) * 0.05,
  "٢ سحبُ الفأرة عمودياً يحرّك الأسعار ويُظهر زرَّ العودة، والعودةُ تلائم من جديد ويختفي زرُّها والتلقائيُّ مطفأ",
  JSON.stringify({ a: a.pr, b: b.pr, live: b.live, c: c2.pr, cLive: c2.live, shift: +shift.toFixed(3), back: +back.toFixed(3) }));
// ٣ «تلقائي» يشغّله ثمّ يطفئه
await page.locator(`${R} [data-role="pc-auto"]`).click(); await sleep(900);
const d = await st(page, R);
await drag(90);
const d2 = await st(page, R);
const dshift = d.pr && d2.pr ? Math.abs(d2.pr[0] - d.pr[0]) + Math.abs(d2.pr[1] - d.pr[1]) : 99;
// ٣ب يبقى مشغَّلاً بإرادة المالك عند تبديل الإطار
const tfBtn = page.locator(`${R} [data-role="pc-tfs"] button`).filter({ hasNotText: "" }).first();
await page.locator(`${R} [data-role="pc-tf-more"]`).click().catch(() => {}); await sleep(400);
await page.locator(`${R} [data-tfopt="1d"]`).first().click().catch(() => {}); await sleep(1600);
const d3 = await st(page, R);
await page.locator(`${R} [data-role="pc-auto"]`).click(); await sleep(1100);
const e = await st(page, R);
say(d.auto === "1" && d.pressed === "true" && dshift < (d.pr[1] - d.pr[0]) * 0.05 && d3.auto === "1" && e.auto === "0" && e.pressed === "false" && !e.live,
  "٣ «تلقائي» يشغّله (والسحبُ العموديُّ لا يحرّك الأسعارَ حينها) ويبقى مشغَّلاً عند تبديل الإطار، ثمّ يطفئه فيلائم مرّةً ويتحرّك حرّاً",
  JSON.stringify({ d: [d.auto, d.pressed], dshift: +dshift.toFixed(3), d3: d3.auto, e: [e.auto, e.pressed, e.live] }));
// ٤ تبديلُ الإطار وهو مطفأ
await page.locator(`${R} [data-role="pc-tf-more"]`).click().catch(() => {}); await sleep(400);
await page.locator(`${R} [data-tfopt="1w"]`).first().click().catch(() => {}); await sleep(1800);
const f = await st(page, R);
say(f.auto === "0" && f.pr && f.pr[0] < lastClose && lastClose < f.pr[1] && !f.live && !errs.length,
  "٤ تبديلُ الإطار وهو مطفأ: يلائم المشهدَ الجديد والتلقائيُّ مطفأ — بلا خطأ", JSON.stringify({ f, errs }));
await ctx.close();
// ٥ صفحةُ السهم كما كانت — رسمُها بـ‏preset، والإطفاءُ الافتراضيُّ للغرفة وحدها (بلا ‏preset)
{
  const pc = readFileSync(join(FRONT, "src/components/chart/ProChart.tsx"), "utf-8");
  const poc = readFileSync(join(FRONT, "src/components/analysis/PriceOrChart.tsx"), "utf-8");
  /* ‏D1028 (المالك 2026-12-15: «ألغِ التلقائيَّ للرسم البيانيّ في صفحة الشركة»): الإطفاءُ الافتراضيُّ للغرفة وصفحة الشركة معاً */
  say(/const freeDefault = true;/.test(pc) && /if \(!freeDefault \|\| stickyAuto\.current\) return;/.test(pc) && /<ProChart [^>]*preset="stock"/.test(poc),
    "٥ ‏D1028 صفحةُ الشركة كالغرفة: التلقائيُّ مطفأٌ افتراضاً (تلائم مرّةً ثمّ تتحرّك حرّة)، وزرُّ «تلقائي» يشغّله بإرادة المالك");
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
