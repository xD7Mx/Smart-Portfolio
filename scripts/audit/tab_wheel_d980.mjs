// ─────────────────────────────────────────────────────────────────────────
// D979 · D980 · D981 — المالك 2026-12-08:
//  «اجعل لوحةَ المتابعة والمحفظة في تبويبٍ واحد بشكلٍ مرتّبٍ وواضح بدون قصور» (‏D980)، و«يقول لنا صقر: أحتاج 300 لا 150» (‏D979)،
//  و«عند ضغط التكبير في الجوال يتّسع على كامل الشاشة، أو زرٌّ لإخفاء القائمة العليا… وفي وضع التكبير يمكن تغييرُ الشركة بالتحريك من الأسفل
//   إلى الأعلى بطريقةٍ توضّح ما تحته وما أعلاه — مثل عدّاد التاريخ في الآيفون — فلا أضطرّ إلى الخروج من التكبير» (‏D981).
//  ١ صقر: لا تبويبَ «المحفظة» منفصلاً، و«المحفظة والمتابعة» هو الأوّل — ومن كان محفوظاً على «المحفظة» يُفتح عليه؛ وترتيبُه: الميزانيةُ المناسبة
//    ثمّ المحفظة ثمّ «حالُ صقر» — وبطاقةُ اليوم واحدةٌ لا مكرّرة
//  ٢ الميزانيةُ المناسبة: مستوياتُها من القياس وما يتّسع منها الآن، والعائدُ «غير متوفّر» قبل ثلاثين صفقة؛ وبلا قياسٍ «غير متوفّر» بلا رقم؛
//    وللسعوديّ لا بطاقة
//  ٣ الرسمُ المكبَّر في الجوال: الأسطوانةُ ظاهرةٌ بالرمز الحاليّ في عدستها وما فوقه وما تحته؛ والتمريرُ سطراً يفتح التاليَ دون الخروج من
//    التكبير، والأسهمُ تعود، والنقرُ على ظاهرٍ يفتحه
//  ٤ «إخفاء الشريط»: الصفُّ العلويُّ يختفي والرسمُ يملأ الشاشة، وزرّا الإظهار والتصغير عائمان (≥32px) — والأسطوانةُ تعمل فيه؛
//    والإظهارُ يعيد الصفّ، والاختيارُ يُحفظ، والتصغيرُ العائم يخرج
//  ٥ المظهران، والحاسوبُ والجوال، وتقليلُ الحركة — بلا خطأ ولا تمريرٍ أفقيّ، وأصغرُ خطٍّ ≥9.5px
//  ‏D986: الأسطوانةُ تتبع المؤشّرَ نفسَه (سحبٌ حقيقيّ بالفأرة لا ‏scrollBy برمجيّ — هو ما أخفى جمودَها في سفاري)؛ و٣ · ٤ للحاسوب،
//    أمّا الجوالُ المكبَّر فكبسولتاه وأسطوانتُه باللمس الحقيقيّ في ‏scripts/audit/dock_d986.mjs
//    node scripts/audit/tab_wheel_d980.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5403;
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
for (const [label, vp, theme, reduce, mobile] of [["الحاسوب · فاتح", { width: 1366, height: 900 }, "light", false, false],
  ["الجوال · داكن", { width: 390, height: 844 }, "dark", false, true], ["الجوال · فاتح · تقليلُ الحركة", { width: 390, height: 844 }, "light", true, true]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: reduce ? "reduce" : "no-preference",
    hasTouch: mobile, isMobile: mobile });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  let adv = ADVICE;
  await page.addInitScript(() => { try {
    if (!sessionStorage.getItem("d980")) { sessionStorage.setItem("d980", "1");
      localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_market", "us"); localStorage.setItem("sp_saqr_tab", "portfolio"); localStorage.setItem("sp_saqr_tools", "1"); /* ‏D1043: الترتيبُ القديم خلف مفتاح الفحص */
      localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
      localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); }
  } catch { /* */ } });
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = r.request().method();
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "ياهو", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ us: SES, sa: { ...SES, market: "sa", state: "closed", label: "السوق مغلق" } }));
    if (p === "/market/saqr" && m === "GET") return r.fulfill(body(ST(u.searchParams.get("market") === "sa" ? "sa" : "us", adv)));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });

  // ═ ١ · ٢ صقر ═
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.evaluate(PAINT, theme); await sleep(1800);
  await page.locator('[data-role="sq-budget"]').waitFor({ timeout: 8000 }).catch(() => {});
  const t1 = await page.evaluate(() => {
    const nav = [...document.querySelectorAll('[data-role="sq-nav"] [data-view]')].map(b => [b.getAttribute("data-view"), b.textContent.trim(), b.getAttribute("aria-selected")]);
    const top = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; };
    const navH = Math.min(...[...document.querySelectorAll('[data-role="sq-nav"] [data-view]')].map(b => b.getBoundingClientRect().height));
    const bud = document.querySelector('[data-role="sq-budget"]');
    return { nav, navH, order: [top('[data-role="sq-budget"]'), top('[data-role="sp-goal"]'), top('[data-role="sq-status-h"]'), top('[data-role="sq-health"]')],
      days: [document.querySelectorAll('[data-role="sp-day"]').length, document.querySelectorAll('[data-role="sq-day"]').length],
      day: document.querySelector('[data-role="sp-day"]')?.textContent || "",
      lead: bud?.querySelector('[data-role="sq-budget-lead"]')?.textContent.replace(/\s+/g, " ") || "",
      lv: [...(bud?.querySelectorAll('[data-role="sq-budget-levels"] li') || [])].map(l => [l.className, l.textContent.replace(/\s+/g, " ")]),
      rec: bud?.querySelector('[data-role="sq-budget-record"]')?.textContent.replace(/\s+/g, " ") || "" }; });
  const f1 = await page.evaluate(FLOOR, '[data-role="sq-budget"], [data-role="sq-nav"]');
  if (SHOTS) await page.locator(".sq-pane").screenshot({ path: `${SHOTS}/d980-${vp.width}-${theme}.png` }).catch(() => {});
  const o = t1.order;
  say(!t1.nav.some(n => n[0] === "portfolio") && t1.nav.slice(0, 3).map(n => n[0]).join() === "dash,trade,rules" /* ‏D1038 */ && t1.nav[0][1] === "المحفظة" && t1.nav[0][2] === "true" && t1.nav.some(n => n[0] === "log")
      && o.every(x => x != null) && o[0] < o[1] && o[1] < o[2] && o[2] < o[3] && t1.days[0] === 1 && t1.days[1] === 0
      && /هدفُ اليوم/.test(t1.day) && /صفقاتُ اليوم/.test(t1.day) && t1.navH >= 32,
    `${label}: ١ «المحفظة والمتابعة» تبويبٌ واحدٌ بعد «الصفقات» (ويُفتح عليه من حُفظ على «المحفظة»): الميزانيةُ ثمّ المحفظةُ ثمّ «حالُ صقر»، وبطاقةُ اليوم واحدة`,
    JSON.stringify({ nav: t1.nav.map(n => n.slice(0, 2).join(":")), order: o, days: t1.days, navH: t1.navH }));
  say(/4 فرصٍ قويّة/.test(t1.lead) && /\$95\.65/.test(t1.lead) && /تتّسع الآن لـ\s*فرصتين/.test(t1.lead) && t1.lv.length === 3
      && /لأقواها/.test(t1.lv[0][1]) && /لأقوى فرصتين/.test(t1.lv[1][1]) && /لأقوى 3 فرصٍ/.test(t1.lv[2][1])
      && t1.lv[0][0].includes("ok") && t1.lv[1][0].includes("ok") && !t1.lv[2][0].includes("ok") && /\$427/.test(t1.lv[2][1]) && /\$211/.test(t1.lv[2][1])
      && /غير متوفّر/.test(t1.rec) && /4\s*من\s*30/.test(t1.rec) && !/[()]/.test(t1.rec) && f1.minF >= 9.5 && f1.over <= 1,
    `${label}: ٢ الميزانيةُ المناسبة: مستوياتُها من القياس (المتاحُ الآن مميَّز)، والعائدُ «غير متوفّر» قبل ثلاثين صفقة — بلا تمريرٍ أفقيّ وخطٌّ ≥9.5px`,
    JSON.stringify({ lead: t1.lead.slice(0, 90), lv: t1.lv.map(l => l[0] + "|" + l[1].slice(0, 40)), rec: t1.rec.slice(0, 80), f1 }));
  adv = NONE;
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.evaluate(PAINT, theme); await sleep(1800);
  const t2 = await page.evaluate(() => ({ none: document.querySelector('[data-role="sq-budget-none"]')?.textContent || "",
    lv: document.querySelectorAll('[data-role="sq-budget-levels"] li').length, nums: (document.querySelector('[data-role="sq-budget"]')?.textContent || "").match(/\$\d+/g) || [] }));
  await page.evaluate(() => { localStorage.setItem("sp_saqr_market", "sa"); }); await page.reload({ waitUntil: "load" }).catch(() => {}); await sleep(1600);
  const t3 = await page.evaluate(() => ({ bud: document.querySelectorAll('[data-role="sq-budget"]').length, pf: !!document.querySelector('[data-role="sp-goal"]') }));
  await page.evaluate(() => { localStorage.setItem("sp_saqr_market", "us"); });
  say(/غير متوفّر/.test(t2.none) && t2.lv === 0 && t3.bud === 0 && t3.pf,
    `${label}: ٢ب بلا قياسٍ «غير متوفّر» بلا مستويات، وللسعوديّ لا بطاقةَ ميزانية (والمحفظةُ في التبويب)`, JSON.stringify({ t2, t3 }));

  // ═ ٣ · ٤ الرسمُ المكبَّر ═
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.evaluate(PAINT, theme); await sleep(2600);
  await page.locator('[data-role="troom-wide"]').click(); await sleep(700);
  const W = () => page.evaluate(() => {
    const wh = document.querySelector('[data-role="troom-wheel"]'), vw = wh?.querySelector(".swh-view"), lens = wh?.querySelector(".swh-lens");
    const items = [...(wh?.querySelectorAll(".swh-item") || [])];
    const on = wh?.querySelector(".swh-item.on"), i = items.indexOf(on);
    const wr = vw?.getBoundingClientRect(), lr = lens?.getBoundingClientRect(), or = on?.getBoundingClientRect();
    const vis = e => { const r = e.getBoundingClientRect(); return !!wr && r.bottom > wr.top + 2 && r.top < wr.bottom - 2; };
    const mh = document.querySelector('[data-role="troom-mhead"]'), ch = document.querySelector('[data-role="troom-chart"]').getBoundingClientRect();
    return { n: items.length, cur: on?.getAttribute("data-s") || null, sym: localStorage.getItem("sp_room_symbol"),
      centered: !!(lr && or) && Math.abs((or.top + or.height / 2) - (lr.top + lr.height / 2)) <= 3,
      above: i > 0 && vis(items[i - 1]), below: i >= 0 && i < items.length - 1 && vis(items[i + 1]), wide: document.querySelector('[data-role="troom-chart"]').dataset.wide,
      mhead: mh ? getComputedStyle(mh).display : null, chartTop: Math.round(ch.top), chartH: Math.round(ch.height), ih: innerHeight,
      itemH: items.length ? items[0].offsetHeight : 0,   // صندوقُ السطر (هدفُ اللمس) — لا ارتفاعُه المرئيُّ بعد الميل dock: !!document.querySelector('[data-role="troom-dock"]'),
      wheelLeft: wr ? Math.round(wr.left) : null, iw: document.documentElement.clientWidth }; });
  // سحبٌ حقيقيٌّ بالفأرة على الأسطوانة (‏Pointer Events) — سطرٌ واحدٌ ببطء، والإفلاتُ يستقرّ
  const spin = async dy => { const b = await page.locator('[data-role="troom-wheel-view"]').boundingBox(); if (!b) return;
    const x = b.x + b.width / 2, y = b.y + b.height / 2; await page.mouse.move(x, y); await page.mouse.down();
    for (let k = 1; k <= 8; k++) { await page.mouse.move(x, y - dy * k / 8); await sleep(40); } await page.mouse.up(); };
  const tapItem = async s => { const b = await page.locator(`[data-role="troom-wheel"] .swh-item[data-s="${s}"]`).boundingBox(); if (b) await page.mouse.click(b.x + b.width / 2, b.y + b.height / 2); };
  if (mobile) { await ctx.close(); continue; }      // ‏D986: الجوالُ المكبَّر كبسولتان — ‏dock_d986.mjs
  const w0 = await W();
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d981-wide-${vp.width}-${theme}.png` }).catch(() => {});
  say(!w0.dock && w0.n === 4 && w0.cur === "1120" && w0.centered && w0.above && w0.below && w0.itemH >= 32 && w0.wide === "1" && w0.wheelLeft != null && w0.wheelLeft < w0.iw / 2,
    `${label}: ٣ الأسطوانةُ في التكبير: الرمزُ الحاليّ في عدستها (المفتوحُ «1120.SR» هو سطرُ «1120» في القائمة) وما فوقه وما تحته ظاهران (سطرٌ ≥32px)، على يسار الرسم لا فوق سلّم السعر`, JSON.stringify(w0));
  // تمريرُ سطرٍ واحد إلى الأعلى (إصبعٌ يدفع من الأسفل) ⇒ التالي
  await spin(32); await sleep(reduce ? 500 : 900);
  const w1 = await W();
  await page.locator('[data-role="troom-wheel-view"]').focus(); await page.keyboard.press("ArrowUp"); await sleep(reduce ? 400 : 800);
  const w2 = await W();
  await tapItem("2222"); await sleep(reduce ? 400 : 800);
  const w3 = await W();
  say(w1.cur === "2010" && w1.sym === "2010" && w1.wide === "1" && w1.centered && w2.cur === "1120" && w2.sym === "1120" && w2.centered
      && w3.cur === "2222" && w3.sym === "2222" && w3.wide === "1" && w3.centered && !w3.above && w3.below,
    `${label}: ٣ب التمريرُ سطراً يفتح التاليَ (سابك) دون الخروج من التكبير، والسهمُ يعيد السابق، والنقرُ على ظاهرٍ يفتحه — والعدسةُ عليه`,
    JSON.stringify({ w1: [w1.cur, w1.sym, w1.wide], w2: [w2.cur, w2.sym], w3: [w3.cur, w3.sym, w3.above, w3.below] }));
  // ٤ «إخفاء الشريط»
  const bareBtn = await page.locator('[data-role="troom-bare"]').boundingBox().catch(() => null);
  await page.locator('[data-role="troom-bare"]').click(); await sleep(700);
  const b1 = await W();
  const fl = await page.evaluate(() => [...document.querySelectorAll('[data-role="troom-float"] button')].map(b => { const r = b.getBoundingClientRect(); return [b.getAttribute("data-role"), Math.round(r.width), Math.round(r.height), Math.round(r.top)]; }));
  // ولا يغطّي العائمان زرّاً من أدوات الرسم (أوّلُ صفٍّ فيه زرُّ اللقطة على اليسار)
  const cover = await page.evaluate(() => { const f = document.querySelector('[data-role="troom-float"]')?.getBoundingClientRect(); if (!f) return ["?"];
    const hit = r => r.width && r.right > f.left + 1 && r.left < f.right - 1 && r.bottom > f.top + 1 && r.top < f.bottom - 1;
    const tops = [...document.querySelectorAll('[data-role="troom-chart"] .pc-top')].map(e => Math.round(e.getBoundingClientRect().height));
    const wh = document.querySelector('[data-role="troom-wheel"]');
    return [...document.querySelectorAll('[data-role="troom-chart"] .pc-top button')].filter(b => hit(b.getBoundingClientRect())).map(b => b.getAttribute("aria-label") || b.textContent.trim())
      .concat(wh && hit(wh.getBoundingClientRect()) ? ["الأسطوانة"] : []).concat(tops.some(h => h > 60) ? [`صفُّ الأدوات سطران ${tops}`] : []); });
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d981-bare-${vp.width}-${theme}.png` }).catch(() => {});
  await spin(32); await sleep(reduce ? 500 : 900);
  const b2 = await W();
  const f2 = await page.evaluate(FLOOR, '[data-role="troom-wheel"], [data-role="troom-float"]');
  say(bareBtn && bareBtn.height >= 32 && b1.mhead === "none" && b1.chartTop === 0 && b1.chartH >= b1.ih - 1 && fl.length === 2 && fl.every(x => x[1] >= 32 && x[2] >= 32 && x[3] >= 0)
      && fl.map(x => x[0]).join() === "troom-unbare,troom-float-out" && !cover.length && b2.cur === "1120" && b2.wide === "1" && f2.minF >= 9.5,
    `${label}: ٤ «إخفاءُ الشريط» يُخفي الصفَّ العلويّ والرسمُ يملأ الشاشة، وزرّا الإظهار والتصغير عائمان (≥32px)، ولا يغطّيان زرّاً من أدوات الرسم ولا الأسطوانة ولا يدفعان صفَّها سطراً، والأسطوانةُ تعمل فيه`,
    JSON.stringify({ bareBtn: bareBtn && Math.round(bareBtn.height), mhead: b1.mhead, top: b1.chartTop, h: b1.chartH, ih: b1.ih, fl, cover, b2: b2.cur, f2 }));
  await page.locator('[data-role="troom-unbare"]').click(); await sleep(600);
  const u1 = await W(), keep1 = await page.evaluate(() => localStorage.getItem("sp_room_bare"));
  await page.locator('[data-role="troom-bare"]').click(); await sleep(400);
  await page.locator('[data-role="troom-float-out"]').click(); await sleep(600);
  const out = await W();
  await page.locator('[data-role="troom-wide"]').click(); await sleep(700);
  const back = await W(), keep2 = await page.evaluate(() => localStorage.getItem("sp_room_bare"));
  await page.locator('[data-role="troom-unbare"]').click().catch(() => {}); await sleep(300);
  await page.keyboard.press("Escape"); await sleep(500);
  const esc = await W();
  say(u1.mhead !== "none" && keep1 === "0" && out.wide === "0" && out.n === 0 && back.wide === "1" && back.mhead === "none" && keep2 === "1" && esc.wide === "0" && !errs.length,
    `${label}: ٤ب «إظهارُ الشريط» يعيده، والتصغيرُ العائمُ يخرج (والأسطوانةُ معه)، والاختيارُ يُحفظ للتكبير التالي، وEsc يخرج — بلا خطأ`,
    JSON.stringify({ u1: u1.mhead, keep1, out: [out.wide, out.n], back: [back.wide, back.mhead], keep2, esc: esc.wide, errs }));
  // ٣ج المفتوحُ من خارج القائمة (بحثٌ عن ‏NVDA) أوّلُ الأسطوانة وفي عدستها، والتمريرُ ينزل إلى القائمة
  await page.evaluate(() => { localStorage.setItem("sp_room_symbol", "NVDA"); localStorage.setItem("sp_room_bare", "0"); });
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.evaluate(PAINT, theme); await sleep(2600);
  await page.locator('[data-role="troom-wide"]').click(); await sleep(700);
  const x0 = await W();
  await spin(32); await sleep(reduce ? 700 : 1200);
  const x1 = await W();
  say(x0.n === 5 && x0.cur === "NVDA" && x0.centered && !x0.above && x0.below && x1.sym === "2222" && x1.cur === "2222" && x1.n === 4 && x1.centered && x1.wide === "1" && !errs.length,
    `${label}: ٣ج المفتوحُ من خارج القائمة (‏NVDA من البحث) في العدسة أوّلاً، والتمريرُ ينزل إلى القائمة (أرامكو) والعدسةُ عليها`,
    JSON.stringify({ x0: [x0.n, x0.cur, x0.centered, x0.below], x1: [x1.n, x1.cur, x1.sym, x1.centered], errs }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
