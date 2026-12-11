// ─────────────────────────────────────────────────────────────────────────
// D986 · D989 · D991 — الجوالُ في غرفة التداول (المالك 2026-12-09):
//  «الأسطوانةُ وجدتُها ثابتة، ووضعُ التكبير لا يعطي مساحةً للجوال… ترتيبُ تريدنق فيو بالأسفل أجمل، ويكتفي بالرمز بجانب الشعار» (‏D986)،
//  «الأحداثُ والتحليلُ والشاشاتُ والبقيّة نكتفي بالأيقونة بدون الاسم» (‏D989)، و«اجعل الشركةَ وأيقوناتِها من أحداثٍ وتحليلٍ كلَّها بسطرٍ واحد
//   ويكون بالأسفل، فلا يكون بالأعلى إلّا سطرُ الشارت — الإطارُ والمؤشّراتُ والبقيّة في سطر» (‏D991).
//  السببُ الجذريّ لجمود الأسطوانة: تمريرٌ أصليّ مقنَّع لا يحرّكه سفاري بالإصبع، وفحصُ ‏D981 حرّكه بـ‏scrollBy — فهنا لمسٌ حقيقيّ (‏CDP) على 390×844:
//  ‏D996 (المالك 2026-12-09) يعكس موضعَي ‏D991: «تفاصيلُ الأيقونة والرمز والبقيّة بأعلى الشارت، والرسمُ بالأسفل في التكبير؛ وفي العاديّ صفّان: الشركةُ
//   بالأعلى ثمّ صفُّ الرسم» — فالبنودُ ١–٥ هنا بترتيبه الجديد:
//  ١ الوضعُ العاديّ: الصفُّ الخارجيُّ (الشعار · الرمزُ بلا اسم · السعر · الأيقونات) سطرٌ واحدٌ أوّلَ الغرفة، ثمّ شريطُ أدوات الرسم، ثمّ الرسم —دٌ
//    أيقوناتٌ بلا اسمٍ ظاهر ≥32px والاسمُ في التلميح — للسعوديّ وللأمريكيّ (ومعه «عقود الخيارات») بلا فيضٍ أفقيّ
//  ٢ التكبير: الصفُّ الخارجيُّ كبسولةٌ أعلى الشاشة: [الشعارُ والرمز] ثمّ السعرُ والأيقوناتُ في سطرٍ
//    بلا تكرارٍ للشعار، وشريطُ أدوات الرسم سطراً أسفلَ الشاشة؛ ولا أسطوانةَ عائمة ولا «إخفاء الشريط»، ولا شريطَ سفليّاً للمدى، ولوحتا القوّة مضغوطتان
//  ٣ المساحة: الرسمُ يملأ ما تحت الكبسولة حتى قاع الشاشة بلا فراغٍ ولا تداخل؛ وقائمةُ المؤشّرات تنفتح إلى أعلى كاملةً بين الكبسولة والشريط
//  ٤ الأسطوانةُ باللمس الحقيقيّ: سحبُ كبسولة الشعار سطراً للأعلى يفتح التاليَ (والأسطوانةُ ظاهرةٌ أثناء السحب ثمّ تُطوى) وللأسفل يعيده؛
//    والنقرُ يفتحها خمسةَ أسطر، والنقرُ على سطرٍ يختاره ويطويها، ولمسةٌ خارجها تطويها
//  ٥ التصغيرُ من الكبسولة يخرج من التكبير ويعيد الصفَّ أعلى الرسم؛ والمظهران وتقليلُ الحركة بلا خطأ ولا تمريرٍ أفقيّ وأصغرُ خطٍّ ≥9.5px
//  ٦ الحاسوب: الصفُّ الخارجيُّ أعلى الرسم بأسمائه، والتكبيرُ بلا كبسولة (أسطوانتُه العائمة في ‏tab_wheel_d980)
//  ٧ ‏D993 (المالك 2026-12-09: «عند الضغط على شركةٍ في الويدجت يفتح شارتَ الرمز مباشرة»): لكلّ خليّةٍ في الويدجت رابطُ رسمها، والرابطُ
//    ‏/watchlist?s=2010&z=1 يفتح سابك مكبَّراً في الغرفة ثمّ يُزال من العنوان (التحديثُ لا يعيده)
//    node scripts/audit/dock_d986.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5407;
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
const R = e => { if (!e) return null; const r = e.getBoundingClientRect(); return { l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) }; };
const ROUTE = async (page, sym) => {
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "ياهو", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ us: SES, sa: { ...SES, market: "sa", state: "closed", label: "السوق مغلق" } }));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
};
// قياسُ الغرفة: الصفُّ الخارجيّ وعناصرُه، وشريطُ الأدوات، والرسم، والكبسولة
const S = page => page.evaluate(R0 => { const R = new Function("return " + R0)(); const q = s => document.querySelector(s);
  const mh = q('[data-role="troom-mhead"]');
  const vis = e => !!e && !!e.offsetParent && getComputedStyle(e).display !== "none" && e.getBoundingClientRect().width > 0;
  const kids = mh ? [...mh.querySelectorAll('[data-role="troom-wide"], [data-role="ee-btn"], [data-role="chart-read-btn"], [data-role="troom-layout"], [data-role="troom-options"], [data-role="troom-bare"], [data-role="lq-price"], .troom-code, .troom-logo, .swh-pill-code')]
    .filter(vis).map(e => ({ k: e.getAttribute("data-role") || e.className.split(" ")[0], lbl: e.querySelector(".tb-lbl") ? getComputedStyle(e.querySelector(".tb-lbl")).display : "", name: e.getAttribute("aria-label") || e.getAttribute("title") || "", ...R(e) })) : [];
  const pill = q('[data-role="troom-dock-sym"]'), top = q('[data-role="troom-one"] [data-role="pc-top"]');
  return { mh: R(mh), mhIn: mh ? (mh.closest('[data-role="troom-dock"]') ? "dock" : "section") : null, mhOver: mh ? mh.scrollWidth - mh.clientWidth : 0, kids,
    nm: [...document.querySelectorAll('[data-role="troom-mhead"] .troom-nm')].some(vis),
    dock: R(q('[data-role="troom-dock"]')), pill: R(pill), pillTxt: pill?.textContent.replace(/\s+/g, " ").trim() || "", pillImg: !!pill?.querySelector("img, svg"),
    top: R(top), topBtns: top ? [...top.querySelectorAll("button")].filter(vis).map(R) : [], one: R(q('[data-role="troom-one"]')),
    force: [...document.querySelectorAll('[data-role="troom-one"] .fp-chip, [data-role="troom-one"] [data-role^="fp-"]')].filter(vis).map(R),
    foot: !!q('[data-role="troom-one"] [data-role="pc-foot"]'),
    float: !!q(".swh") || !!q('[data-role="troom-float"]') || !!(q('[data-role="troom-bare"]') && vis(q('[data-role="troom-bare"]'))),
    wide: q('[data-role="troom-chart"]')?.dataset.wide, sym: localStorage.getItem("sp_room_symbol"), open: q('[data-role="troom-wheel"]')?.dataset.open,
    pop: R(q('[data-role="troom-wheel-pop"]')), lens: q('[data-role="troom-wheel"] .swh-item.on')?.getAttribute("data-s") || null,
    ih: innerHeight, iw: document.documentElement.clientWidth, over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }, R.toString());
const oneRow = s => s.kids.length >= 4 && Math.max(...s.kids.map(x => x.t + x.h / 2)) - Math.min(...s.kids.map(x => x.t + x.h / 2)) <= 6;
const iconsOk = s => s.kids.filter(x => x.lbl).every(x => x.lbl === "none" && x.w >= 32 && x.h >= 32 && x.name.length > 2);
const K = s => s.kids.map(x => `${x.k}@${x.t}:${x.w}`).join(" ");

for (const [label, theme, reduce] of [["الجوال · داكن", "dark", false], ["الجوال · فاتح · تقليلُ الحركة", "light", true]]) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: reduce ? "reduce" : "no-preference", hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(th => { try { if (!sessionStorage.getItem("d986")) { sessionStorage.setItem("d986", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } }, theme);
  await ROUTE(page);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="troom-wide"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1800);
  // ١ الوضعُ العاديّ
  const n0 = await S(page);
  if (SHOTS) await page.locator('[data-role="troom-chart"]').screenshot({ path: `${SHOTS}/d991-normal-${theme}.png` }).catch(() => {});
  await page.evaluate(() => localStorage.setItem("sp_room_symbol", "AAPL")); await page.reload({ waitUntil: "load" }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="troom-options"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  const nu = await S(page);
  if (SHOTS) await page.locator('[data-role="troom-mhead"]').screenshot({ path: `${SHOTS}/d991-us-${theme}.png` }).catch(() => {});
  await page.evaluate(() => localStorage.setItem("sp_room_symbol", "1120.SR")); await page.reload({ waitUntil: "load" }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="troom-wide"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  say(n0.mhIn === "section" && n0.top && n0.one && n0.mh && n0.mh.b <= n0.top.t + 2 && n0.top.t <= n0.one.t + 2 && n0.top.h <= 52 && n0.mh.b <= n0.one.t + 2 && oneRow(n0) && iconsOk(n0) && !n0.nm && n0.mhOver <= 1
      && n0.kids.some(x => x.k === "lq-price") && n0.kids.some(x => x.k === "troom-code" || x.k === "swh-pill-code") /* ‏D1015: الرمزُ في كبسولة الأسطوانة */
      && nu.kids.some(x => x.k === "troom-options") && oneRow(nu) && iconsOk(nu) && nu.mhOver <= 1 && nu.kids.every(x => x.l >= 0 && x.r <= nu.iw),
    `${label}: ١ ‏(D996) الصفُّ الخارجيّ سطرٌ واحدٌ أوّلَ الغرفة ثمّ شريطُ أدوات الرسم ثمّ الرسم (الشعار · الرمزُ بلا اسم · السعر · أيقوناتٌ ≥32px بلا اسمٍ ظاهر) — للسعوديّ وللأمريكيّ مع «عقود الخيارات» بلا فيض`,
    JSON.stringify({ top: n0.top, one: n0.one && [n0.one.t, n0.one.b], mh: n0.mh, sa: K(n0), us: K(nu), over: [n0.mhOver, nu.mhOver], nm: n0.nm }));
  // ٢ · ٣ التكبير
  await page.locator('[data-role="troom-wide"]').click(); await sleep(1400);
  const s0 = await S(page);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d991-dock-${theme}.png` }).catch(() => {});
  say(s0.mhIn === "dock" && s0.dock && s0.pill && s0.pill.h >= 32 && /^1120$/.test(s0.pillTxt) && s0.pillImg && oneRow(s0) && iconsOk(s0)
      && !s0.kids.some(x => x.k === "troom-code" || x.k === "troom-logo") && s0.kids.some(x => x.k === "troom-wide") && s0.kids.some(x => x.k === "lq-price")
      && s0.kids.every(x => x.t >= s0.dock.t && x.b <= s0.dock.b && x.l >= 0 && x.r <= s0.iw) && s0.mhOver <= 1 && s0.pill.r > Math.max(...s0.kids.map(x => x.r))
      && !s0.float && !s0.foot && s0.top && s0.dock.t <= 2 && s0.top.b >= s0.ih - 2 && s0.top.t >= s0.dock.b && s0.top.h <= 52 && s0.topBtns.every(b => b.h >= 32 && b.l >= 0 && b.r <= s0.iw),
    `${label}: ٢ ‏(D996) التكبيرُ: الكبسولةُ أعلى الشاشة [الشعارُ والرمز] ثمّ السعرُ والأيقوناتُ في سطرٍ بلا تكرار، وشريطُ أدوات الرسم سطراً أسفلَ الشاشة، ولا أسطوانةَ عائمة ولا شريطَ مدى`,
    JSON.stringify({ pill: s0.pill, txt: s0.pillTxt, kids: K(s0), top: s0.top, float: s0.float, foot: s0.foot, over: s0.mhOver }));
  await page.locator('[data-role="pc-ind"]').click(); await sleep(reduce ? 300 : 600);
  const menu = await page.evaluate(() => { const m = [...document.querySelectorAll('[data-role="troom-one"] .pc-menu')].find(e => e.offsetParent); if (!m) return null;
    const r = m.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), n: m.querySelectorAll("button").length }; });
  await page.locator('[data-role="pc-ind"]').click().catch(() => {}); await sleep(400);    // لا ‏Esc: يخرج من التكبير كلِّه
  say(s0.one && Math.abs(s0.one.t - s0.dock.b) <= 4 && s0.one.b >= s0.ih - 2 && s0.one.b <= s0.ih + 1 && (s0.one.b - s0.one.t) >= s0.ih * 0.84
      && menu && menu.t >= s0.dock.b - 1 && menu.b <= s0.top.t + 1 && menu.l >= 0 && menu.r <= s0.iw && menu.n > 0,
    `${label}: ٣ ‏(D996) الرسمُ يملأ ما تحت الكبسولة حتى قاع الشاشة (${s0.one && s0.one.h}px من ${s0.ih}) بلا فراغٍ ولا تداخل، وقائمةُ المؤشّرات تنفتح إلى أعلى كاملةً بين الكبسولة والشريط`,
    JSON.stringify({ one: s0.one, dock: s0.dock, menu }));
  // ٤ لمسٌ حقيقيّ
  const cdp = await ctx.newCDPSession(page);
  const swipe = async dy => { const b = await page.locator('[data-role="troom-dock-sym"]').boundingBox(); const x = b.x + b.width / 2, y = b.y + b.height / 2;
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
    for (let k = 1; k <= 8; k++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: y - dy * k / 8 }] }); await sleep(45); }
    const mid = await S(page);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); return mid; };
  const tap = async (x, y) => { await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] }); await sleep(60);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); };
  const m1 = await swipe(32); await sleep(reduce ? 900 : 1500);
  const a1 = await S(page);
  const m2 = await swipe(-32); await sleep(reduce ? 900 : 1500);
  const a2 = await S(page);
  say(m1.open === "1" && m1.pop && m1.pop.t >= m1.dock.b - 1 && m1.pop.b <= m1.ih && a1.sym === "2010" && a1.open === "0" && /^2010$/.test(a1.pillTxt) && a1.wide === "1"
      && m2.open === "1" && a2.sym === "1120" && a2.open === "0" && a2.wide === "1",
    `${label}: ٤ سحبُ كبسولة الشعار بالإصبع سطراً للأعلى يفتح التاليَ (سابك) والأسطوانةُ ظاهرةٌ تحتها أثناء السحب ثمّ تُطوى، وللأسفل يعيد الراجحي — دون الخروج من التكبير`,
    JSON.stringify({ m1: [m1.open, m1.lens, m1.pop], a1: [a1.sym, a1.open, a1.pillTxt], m2: [m2.open, m2.lens], a2: [a2.sym, a2.open] }));
  const pb = await page.locator('[data-role="troom-dock-sym"]').boundingBox();
  await tap(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(reduce ? 400 : 800);
  const t1 = await S(page);
  const ib = await page.locator('[data-role="troom-wheel"] .swh-item[data-s="2222"]').boundingBox().catch(() => null);
  if (ib) await tap(ib.x + ib.width / 2, ib.y + ib.height / 2);
  await sleep(reduce ? 900 : 1500);
  const t2 = await S(page);
  await tap(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(500);
  await tap(60, 640); await sleep(500);      // ‏D996: الأسطوانةُ تحت الكبسولة الآن — اللمسةُ الخارجيّةُ في الرسم بعيداً عنها
  const t3 = await S(page);
  say(t1.open === "1" && t1.pop && t1.pop.h >= 5 * 32 && !!ib && t2.sym === "2222" && t2.open === "0" && /^2222$/.test(t2.pillTxt) && t3.open === "0" && t3.sym === "2222",
    `${label}: ٤ب النقرُ على كبسولة الشعار يفتح الأسطوانةَ (خمسةُ أسطر)، والنقرُ على سطرٍ يختاره ويطويها، ولمسةٌ خارجها تطويها`,
    JSON.stringify({ t1: [t1.open, t1.pop], ib: !!ib, t2: [t2.sym, t2.open, t2.pillTxt], t3: [t3.open, t3.sym] }));
  // ٥
  const f5 = await page.evaluate(FLOOR, '[data-role="troom-dock"], [data-role="troom-one"] [data-role="pc-top"]');
  await page.locator('[data-role="troom-dock"] [data-role="troom-wide"]').click(); await sleep(reduce ? 500 : 900);
  const x1 = await S(page);
  say(x1.wide === "0" && !x1.dock && x1.mhIn === "section" && x1.mh && x1.one && x1.mh.b <= x1.one.t + 2 && f5.minF >= 9.5 && f5.over <= 1 && s0.over <= 1 && n0.over <= 1 && !errs.length,
    `${label}: ٥ التصغيرُ من الكبسولة يخرج ويعيد الصفَّ أعلى الرسم — بلا تمريرٍ أفقيّ ولا خطأ، وأصغرُ خطٍّ ≥9.5px`,
    JSON.stringify({ x1: [x1.wide, !!x1.dock, x1.mhIn], f5, over: [n0.over, s0.over], errs }));
  await ctx.close();
}
// ٧ رابطُ الويدجت
{
  const wsrc = readFileSync(join(FRONT, "src/lib/widgetScript.ts"), "utf-8");
  const cellLink = /function cell\(row, it, img, sep, link\) \{\s*const c = row\.addStack\(\);\s*if \(link && it && it\.symbol\) c\.url = chartLink\(it\.symbol\);/.test(wsrc)
    && /const chartLink = s => ORIGIN \+ "\/watchlist\?s=" \+ encodeURIComponent\(s\) \+ "&z=1";/.test(wsrc);
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { if (!sessionStorage.getItem("d993")) { sessionStorage.setItem("d993", "1");    // مرّةً — فالتحديثُ يقرأ ما حفظه الرابط
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1"); } } catch { /* */ } });
  await ROUTE(page);
  await page.goto(`http://localhost:${PORT}/watchlist?s=2010&z=1`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-dock"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  const a = await S(page);
  const url1 = await page.evaluate(() => location.pathname + location.search);
  await page.reload({ waitUntil: "load" }).catch(() => {}); await sleep(2200);
  const b = await S(page);
  say(cellLink && a.wide === "1" && a.sym === "2010.SR" && /^2010$/.test(a.pillTxt) && url1 === "/watchlist" && b.wide === "0" && b.sym === "2010.SR" && !errs.length,
    "٧ رابطُ الويدجت لكلّ خليّة، و‏/watchlist?s=2010&z=1 يفتح سابك مكبَّراً ثمّ يُزال من العنوان (التحديثُ يبقي الرمزَ بلا تكبير)",
    JSON.stringify({ cellLink, a: [a.wide, a.sym, a.pillTxt], url1, b: [b.wide, b.sym], errs }));
  await ctx.close();
}
// ٦ الحاسوب
{
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1"); } catch { /* */ } });
  await ROUTE(page);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="troom-wide"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  const d0 = await S(page);
  const lbl = await page.evaluate(() => [...document.querySelectorAll('[data-role="troom-mhead"] .tb-lbl')].filter(l => l.closest("button")?.offsetParent).map(l => getComputedStyle(l).display + ":" + l.textContent));
  await page.locator('[data-role="troom-wide"]').click(); await sleep(900);
  const d1 = await S(page);
  say(d0.mh && d0.top && d0.mh.b <= d0.top.t + 1 && lbl.length >= 3 && lbl.every(x => !x.startsWith("none")) && !d1.dock && d1.mhIn === "section" && d1.foot && d1.float !== undefined,
    "الحاسوب: ٦ الصفُّ الخارجيُّ أعلى الرسم بأسمائه، والتكبيرُ بلا كبسولة والشريطُ السفليُّ في مكانه", JSON.stringify({ mh: d0.mh, top: d0.top, lbl, dock: !!d1.dock, foot: d1.foot }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
