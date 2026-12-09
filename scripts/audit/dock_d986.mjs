// ─────────────────────────────────────────────────────────────────────────
// D986 — المالك 2026-12-09: «بالنسبة للأسطوانة وجدتُها ثابتة، ووضعُ التكبير لا يعطي مساحةً للجوال — هذه صورةٌ أصليةٌ من تريدنق فيو،
//  ترتيبُه بالأسفل أجمل، ويكتفي بالرمز بجانب الشعار بدون الاسم لضيق المساحة».
//  السببُ الجذريّ للجمود: الأسطوانةُ كانت تمريراً أصليّاً (‏overflow + scroll-snap + قناع) وسفاري الآيفون لا يحرّكه بالإصبع، وفحصُ ‏D981
//  كان يحرّكها بـ‏scrollBy برمجيّاً فلم يرَ ذلك. فهنا لمسٌ حقيقيّ (‏CDP ‏Input.dispatchTouchEvent) على جوالٍ 390×844:
//  ١ التكبيرُ في الجوال كبسولتان أسفلَ الشاشة: [الشعار والرمز وحدَه بلا اسم] و[أدوات الرسم]، والصفُّ العلويُّ مطويّ، ولا أسطوانةَ عائمة ولا
//    «إخفاء الشريط»، وزرُّ التصغير مستديرٌ في الزاوية العليا اليسرى لا يغطّي لوحتي القوّة ولا مفتاحَ الرسم (≥32px)
//  ٢ المساحة: الرسمُ يملأ من أعلى الشاشة حتى الكبسولتين (لا فراغ ولا تداخل)، ولا شريطَ سفليّاً للمدى
//  ٣ كبسولةُ الأدوات صفٌّ واحد: الإطارُ · المؤشّرات · الرسم · «⋯» — و«⋯» يفتح البقيّة (العين · اللقطة · النوع · الألوان · الإعدادات ·
//    المقاييس · الصفّ العلويّ) صفّاً فوقه داخل الشاشة؛ وقائمةُ المؤشّرات تنفتح للأعلى كاملةً فوق الكبسولة
//  ٤ الأسطوانةُ باللمس الحقيقيّ: سحبُ كبسولة الرمز سطراً للأعلى يفتح التاليَ (والأسطوانةُ ظاهرةٌ أثناء السحب ثمّ تُطوى)، وللأسفل يعيده؛
//    والنقرُ يفتحها والنقرُ على سطرٍ يختاره ويطويها
//  ٥ «الصفُّ العلويّ» من «⋯» يُظهره ويُخفي زرَّ التصغير العائم (فيه التصغيرُ نفسُه) ويطويه ثانيةً؛ والتصغيرُ العائمُ يخرج من التكبير
//  ٦ المظهران وتقليلُ الحركة — بلا خطأ ولا تمريرٍ أفقيّ، وأصغرُ خطٍّ ≥9.5px؛ والحاسوبُ المكبَّر بلا كبسولة (أسطوانتُه العائمة في ‏tab_wheel_d980)
//  ٧ ‏D989 (المالك 2026-12-09: «الأحداثُ والتحليلُ والشاشاتُ والبقيّة نكتفي بالأيقونة بدون الاسم — مساحةٌ نظيفةٌ وترتيبٌ جميل»): أزرارُ الصفّ
//    الخارجيّ في الجوال أيقوناتٌ بلا اسمٍ ظاهر (والاسمُ في التلميح وقارئ الشاشة)، كلٌّ ≥32px، وكلُّها في سطرٍ واحد — قبل التكبير وفي صفّه
//    المستدعى؛ والحاسوبُ يُبقي الأسماء
//    node scripts/audit/dock_d986.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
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
for (const [label, theme, reduce] of [["الجوال · داكن", "dark", false], ["الجوال · فاتح · تقليلُ الحركة", "light", true]]) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: reduce ? "reduce" : "no-preference", hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(th => { try { if (!sessionStorage.getItem("d986")) { sessionStorage.setItem("d986", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } }, theme);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "ياهو", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ us: SES, sa: { ...SES, market: "sa", state: "closed", label: "السوق مغلق" } }));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {}); await sleep(2600);
  // ٧ قبل التكبير
  const M = () => page.evaluate(() => ["ee-btn", "chart-read-btn", "troom-layout", "troom-bare", "troom-wide"].map(k => {
    const b = document.querySelector(`[data-role="troom-mhead"] [data-role="${k}"]`); if (!b || !b.offsetParent) return null;
    const r = b.getBoundingClientRect(), l = b.querySelector(".tb-lbl");
    return { k, w: Math.round(r.width), h: Math.round(r.height), t: Math.round(r.top), lbl: l ? getComputedStyle(l).display : "?", name: b.getAttribute("aria-label") || b.getAttribute("title") || "" }; }).filter(Boolean));
  const iconRow = m => m.length >= 4 && m.every(x => x.lbl === "none" && x.w >= 32 && x.h >= 32 && x.name.length > 2) && Math.max(...m.map(x => x.t)) - Math.min(...m.map(x => x.t)) <= 4;
  const m0 = await M();
  if (SHOTS) await page.locator('[data-role="troom-chart"]').screenshot({ path: `${SHOTS}/d989-head-${theme}.png`, clip: undefined }).catch(() => {});
  await page.locator('[data-role="troom-wide"]').click(); await sleep(1400);
  const S = () => page.evaluate(R0 => { const R = new Function("return " + R0)(); const q = s => document.querySelector(s);
    const tools = q('[data-role="troom-dock-tools"] .pc-top');
    const vis = [...(tools?.querySelectorAll("button") || [])].filter(b => b.offsetParent && getComputedStyle(b).visibility !== "hidden").map(b => ({ k: b.getAttribute("data-role") || b.getAttribute("aria-label") || b.textContent.trim(), ...R(b) }));
    const pill = q('[data-role="troom-dock-sym"]'), mh = q('[data-role="troom-mhead"]');
    return { dock: R(q('[data-role="troom-dock"]')), pill: R(pill), pillTxt: pill?.textContent.replace(/\s+/g, " ").trim() || "", pillImg: !!pill?.querySelector("img, svg"),
      tools: R(tools), vis, one: R(q('[data-role="troom-one"]')), out: R(q('[data-role="troom-dock-out"]')), mhead: mh ? getComputedStyle(mh).display : null,
      force: [...document.querySelectorAll('[data-role="troom-one"] .fp-chip, [data-role="troom-one"] [data-role^="fp-"]')].filter(e => e.offsetParent).map(R),
      legend: R(q('[data-role="troom-one"] [data-role="pc-legend"]')), foot: !!q('[data-role="troom-one"] [data-role="pc-foot"]'),
      float: !!q(".swh") || !!q('[data-role="troom-float"]') || !!q('[data-role="troom-bare"]'), wide: q('[data-role="troom-chart"]')?.dataset.wide,
      sym: localStorage.getItem("sp_room_symbol"), open: q('[data-role="troom-wheel"]')?.dataset.open, pop: R(q('[data-role="troom-wheel-pop"]')),
      lens: q('[data-role="troom-wheel"] .swh-item.on')?.getAttribute("data-s") || null, ih: innerHeight, iw: document.documentElement.clientWidth,
      over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }, R.toString());
  const hit = (a, b) => !!a && !!b && a.r > b.l + 1 && a.l < b.r - 1 && a.b > b.t + 1 && a.t < b.b - 1;
  const s0 = await S();
  // ١
  say(!!s0.dock && s0.pill && s0.pill.h >= 32 && /^1120$/.test(s0.pillTxt) && s0.pillImg && s0.mhead === "none" && !s0.float && s0.out && s0.out.w >= 32 && s0.out.h >= 32
      && s0.out.l < s0.iw / 2 && s0.out.t >= 0 && !s0.force.some(f => hit(f, s0.out)) && !(s0.legend && hit({ ...s0.out, b: s0.out.b - 2 }, { ...s0.legend, t: s0.legend.t + 4, b: s0.legend.t + 30 }))
      && s0.pill.r > s0.tools.r,
    `${label}: ١ التكبيرُ كبسولتان أسفلَ الشاشة: الشعارُ والرمزُ وحدَه («1120» بلا اسم) يمينَ أدوات الرسم، والصفُّ العلويُّ مطويّ، ولا أسطوانةَ عائمة ولا «إخفاء الشريط»، والتصغيرُ مستديرٌ أعلى اليسار لا يغطّي لوحتي القوّة ولا مفتاحَ الرسم`,
    JSON.stringify({ pill: s0.pill, txt: s0.pillTxt, img: s0.pillImg, mhead: s0.mhead, float: s0.float, out: s0.out, force: s0.force.length }));
  // ٢
  say(s0.one && s0.one.t <= 2 && Math.abs(s0.one.b - s0.dock.t) <= 4 && s0.dock.b >= s0.ih - 1 && !s0.foot && (s0.dock.t - s0.one.t) >= s0.ih * 0.88,
    `${label}: ٢ الرسمُ يملأ من أعلى الشاشة حتى الكبسولتين (${s0.one && s0.one.h}px من ${s0.ih}) بلا فراغٍ ولا تداخل، ولا شريطَ سفليّاً للمدى`,
    JSON.stringify({ one: s0.one, dock: s0.dock, foot: s0.foot }));
  // ٣
  const prim = s0.vis.map(v => v.k);
  const row1 = s0.tools && s0.tools.h <= 50 && s0.vis.every(v => v.h >= 32 && v.w >= 32 && v.l >= 0 && v.r <= s0.iw);
  await page.locator('[data-role="pc-more"]').click(); await sleep(reduce ? 300 : 700);
  const s1 = await S();
  const tray = s1.vis.map(v => v.k);
  await page.locator('[data-role="pc-more"]').click(); await sleep(reduce ? 300 : 600);
  await page.locator('[data-role="pc-ind"]').click(); await sleep(reduce ? 300 : 600);
  const menu = await page.evaluate(() => { const m = [...document.querySelectorAll('[data-role="troom-dock"] .pc-menu')].find(e => e.offsetParent); if (!m) return null;
    const r = m.getBoundingClientRect(), d = document.querySelector('[data-role="troom-dock"]').getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), dockT: Math.round(d.top), n: m.querySelectorAll("button").length }; });
  await page.locator('[data-role="pc-ind"]').click().catch(() => {}); await sleep(400);   // لا ‏Esc: يخرج من التكبير كلِّه
  const s1b = await S();
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d986-dock-${theme}.png` }).catch(() => {});
  say(row1 && prim.includes("pc-ind") && prim.includes("pc-draw") && prim.includes("pc-more") && !prim.includes("pc-eye-all") && !prim.includes("pc-cfg") && prim.length <= 6
      && ["pc-eye-all", "troom-head-tog", "pc-log", "pc-auto", "pc-pct"].every(k => tray.includes(k)) && tray.includes("لقطةٌ للرسم")
      && s1.vis.every(v => v.l >= 0 && v.r <= s1.iw && v.t >= 0 && v.h >= 32) && menu && menu.t >= 0 && menu.b <= menu.dockT + 1 && menu.l >= 0 && menu.r <= s0.iw && menu.n > 0
      && s1b.open !== "1",
    `${label}: ٣ كبسولةُ الأدوات صفٌّ واحد (الإطارُ · المؤشّرات · الرسم · «⋯») و«⋯» يفتح البقيّةَ صفّاً فوقه داخل الشاشة، وقائمةُ المؤشّرات تنفتح للأعلى كاملةً فوق الكبسولة`,
    JSON.stringify({ prim, tray, toolsH: s0.tools && s0.tools.h, menu }));
  // ٤ لمسٌ حقيقيّ
  const cdp = await ctx.newCDPSession(page);
  const swipe = async dy => { const b = await page.locator('[data-role="troom-dock-sym"]').boundingBox(); const x = b.x + b.width / 2, y = b.y + b.height / 2;
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
    for (let k = 1; k <= 8; k++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: y - dy * k / 8 }] }); await sleep(45); }
    const mid = await S();
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); return mid; };
  const tap = async (x, y) => { await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] }); await sleep(60);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); };
  const m1 = await swipe(32); await sleep(reduce ? 900 : 1500);
  const a1 = await S();
  const m2 = await swipe(-32); await sleep(reduce ? 900 : 1500);
  const a2 = await S();
  say(m1.open === "1" && m1.pop && m1.pop.b <= m1.dock.t && m1.pop.t >= 0 && a1.sym === "2010" && a1.open === "0" && /^2010$/.test(a1.pillTxt) && a1.wide === "1"
      && m2.open === "1" && a2.sym === "1120" && a2.open === "0" && a2.wide === "1",
    `${label}: ٤ سحبُ كبسولة الرمز بالإصبع سطراً للأعلى يفتح التاليَ (سابك) والأسطوانةُ ظاهرةٌ فوقها أثناء السحب ثمّ تُطوى، وللأسفل يعيد الراجحي — دون الخروج من التكبير`,
    JSON.stringify({ m1: [m1.open, m1.lens, m1.pop], a1: [a1.sym, a1.open, a1.pillTxt], m2: [m2.open, m2.lens], a2: [a2.sym, a2.open] }));
  const pb = await page.locator('[data-role="troom-dock-sym"]').boundingBox();
  await tap(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(reduce ? 400 : 800);
  const t1 = await S();
  const ib = await page.locator('[data-role="troom-wheel"] .swh-item[data-s="2222"]').boundingBox().catch(() => null);
  if (ib) await tap(ib.x + ib.width / 2, ib.y + ib.height / 2);
  await sleep(reduce ? 900 : 1500);
  const t2 = await S();
  await tap(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(500);
  await tap(200, 300); await sleep(500);
  const t3 = await S();
  say(t1.open === "1" && t1.pop && t1.pop.h >= 5 * 32 && !!ib && t2.sym === "2222" && t2.open === "0" && /^2222$/.test(t2.pillTxt) && t3.open === "0" && t3.sym === "2222",
    `${label}: ٤ب النقرُ على كبسولة الرمز يفتح الأسطوانةَ (خمسةُ أسطر)، والنقرُ على سطرٍ يختاره ويطويها، ولمسةٌ خارجها تطويها`,
    JSON.stringify({ t1: [t1.open, t1.pop], ib: !!ib, t2: [t2.sym, t2.open, t2.pillTxt], t3: [t3.open, t3.sym] }));
  // ٥
  await page.locator('[data-role="pc-more"]').click(); await sleep(400);
  await page.locator('[data-role="troom-head-tog"]').click(); await sleep(reduce ? 400 : 900);
  const h1 = await S();
  const mh1 = await M();
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d989-headopen-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="troom-head-tog"]').click(); await sleep(reduce ? 300 : 500);
  await page.locator('[data-role="pc-more"]').click(); await sleep(reduce ? 500 : 900);   // طيُّ «⋯» — فالكبسولةُ بارتفاعها المطويّ
  const h2 = await S();
  const f6 = await page.evaluate(FLOOR, '[data-role="troom-dock"], [data-role="troom-dock-out"]');
  await page.locator('[data-role="troom-dock-out"]').click(); await sleep(reduce ? 500 : 900);
  const x1 = await S();
  say(h1.mhead !== "none" && !h1.out && h2.mhead === "none" && !!h2.out && Math.abs(h2.one.b - h2.dock.t) <= 4 && x1.wide === "0" && !x1.dock,
    `${label}: ٥ «الصفُّ العلويّ» من «⋯» يُظهره (وفيه التصغير، فيغيب العائم) ويطويه فيعود الرسمُ حتى الكبسولة، والتصغيرُ العائمُ يخرج من التكبير`,
    JSON.stringify({ h1: [h1.mhead, !!h1.out], h2: [h2.mhead, !!h2.out, h2.one && h2.one.b, h2.dock && h2.dock.t], x1: [x1.wide, !!x1.dock] }));
  say(iconRow(m0) && iconRow(mh1) && m0.some(x => x.k === "troom-wide") && mh1.some(x => x.k === "troom-wide"),
    `${label}: ٧ أزرارُ الصفّ الخارجيّ أيقوناتٌ بلا اسمٍ ظاهر (الأحداث · التحليل · الشاشات · التكبير) ≥32px في سطرٍ واحد — قبل التكبير وفي صفّه المستدعى، والاسمُ في التلميح`,
    JSON.stringify({ m0: m0.map(x => `${x.k}:${x.w}x${x.h}@${x.t}:${x.lbl}`), mh1: mh1.map(x => `${x.k}:${x.w}x${x.h}@${x.t}:${x.lbl}`) }));
  say(f6.minF >= 9.5 && f6.over <= 1 && s0.over <= 1 && !errs.length,
    `${label}: ٦ بلا تمريرٍ أفقيّ ولا خطأ، وأصغرُ خطٍّ في الكبسولتين ≥9.5px`, JSON.stringify({ f6, over: s0.over, errs }));
  await ctx.close();
}
// ٦ب الحاسوبُ المكبَّر بلا كبسولة
{
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1"); } catch { /* */ } });
  await page.route("**/api/v1/**", async r => { const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars())); if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" })); return r.fulfill(body([])); });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {}); await sleep(2400);
  await page.locator('[data-role="troom-wide"]').click(); await sleep(900);
  const d = await page.evaluate(() => ({ dock: !!document.querySelector('[data-role="troom-dock"]'), wheel: !!document.querySelector(".swh"), top: !!document.querySelector('[data-role="troom-one"] [data-role="pc-top"]'),
    foot: !!document.querySelector('[data-role="troom-one"] [data-role="pc-foot"]'), mh: getComputedStyle(document.querySelector('[data-role="troom-mhead"]')).display,
    lbl: [...document.querySelectorAll('[data-role="troom-mhead"] .tb-lbl')].filter(l => l.closest("button")?.offsetParent).map(l => getComputedStyle(l).display + ":" + l.textContent) }));
  say(!d.dock && d.wheel && d.top && d.foot && d.mh !== "none" && d.lbl.length >= 3 && d.lbl.every(x => !x.startsWith("none")),
    "الحاسوب: ٦ب التكبيرُ بلا كبسولة — شريطُ الأدوات في مكانه والشريطُ السفليّ والأسطوانةُ العائمة، وأزرارُ الصفّ بأسمائها", JSON.stringify(d));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
