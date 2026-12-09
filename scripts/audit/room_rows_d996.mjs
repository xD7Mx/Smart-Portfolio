// ─────────────────────────────────────────────────────────────────────────
// D996 — المالك 2026-12-09: «ضع سهماً أو قائمةً منسدلةً لأحداث الشركة، إذا ضغطتُها تظهر لي الأحداث — مرنةً وسهلةً في القراءة. والصورةُ الأخرى
//  اعكسها: تفاصيلُ الأيقونة والرمز والبقيّة بأعلى الشارت، والرسمُ بالأسفل في وضع التكبير؛ وفي الوضع العاديّ صفّان: صفُّ الشركة بالأعلى بنفس الترتيب
//  ثمّ صفُّ الرسم — على الجوال، وفي الكمبيوتر نفسُ الكلام».
//  ١ الحاسوب العاديّ: صفُّ الشركة أوّلاً، ثمّ شريطُ أدوات الرسم، ثمّ الرسم
//  ٢ الحاسوب المكبَّر: صفُّ الشركة أعلى الشاشة، والرسمُ تحته، وشريطُ أدوات الرسم سطراً أسفلَ الشاشة — وقائمةُ المؤشّرات تنفتح إلى أعلى داخل الشاشة
//  ٣ لوحةُ «الأحداث»: أحداثُ الشركة مطويّةٌ تحت زرٍّ بعددها وسهمٍ (‏aria-expanded)، فتلي أحداثُ السوق الزرَّ مباشرةً؛ والضغطُ يفتحها بانسيابٍ
//    (المرشّحات ≥32px قابلةٌ للضغط) والضغطُ الثاني يطويها — في المظهرين، وتقليلُ الحركة يُسكّن الانتقال، والجوالُ بلا فيضٍ أفقيّ
//  ٤ ‏D997 (المالك 2026-12-09: «أريد ساعتين بجانب بعضهما أغيّرهما على السوق الذي أريده — افتراضاً الأولى الرياض والثانية البورصةُ الأمريكية»):
//    الأولى ساعةُ الرسم وافتراضُها الرياض (للأمريكيّ أيضاً)، والثانيةُ نيويورك افتراضاً بتوقيتها الحقيقيّ (فرقُ ٧–٨ ساعات)، وتبديلُها يُحفظ ولا يمسّ الشموع
//  (الجوالُ العاديُّ والمكبَّر باللمس الحقيقيّ في ‏dock_d986 بترتيب ‏D996)
//    node scripts/audit/room_rows_d996.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5412;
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
const SES = { market: "sa", state: "open", label: "السوق مفتوح", detail: "", next: null };
const bars = (n = 160, base = 90) => Array.from({ length: n }, (_, i) => {
  const day = new Date(Date.UTC(2026, 3, 1) + i * 864e5).toISOString().slice(0, 10);
  const c = base + i * 0.08 + Math.sin(i / 2) * 1.2, o = base + (i - 1) * 0.08 + Math.sin((i - 1) / 2) * 1.2;
  return { date: day, open: o, high: Math.max(o, c) + 0.6, low: Math.min(o, c) - 0.6, close: c, volume: 1e6 };
});
const HOLD = [["2222", "أرامكو السعودية"], ["1120", "مصرف الراجحي"], ["2010", "سابك"]]
  .map(([symbol, name_ar], i) => ({ company: { symbol, name_ar }, last_price: 25 + i, change_pct: 0.4 }));
const EV_SA = { read_ok: true, market: "sa", company: [{ date: "2026-12-14", title: "أحقّيةُ توزيعٍ نقديّ للربع الرابع", kind: "توزيع" }], events: [
  { id: "s1", title: "Crude Oil Inventories", ar: "مخزوناتُ النفط الخام الأمريكية", impact: "Medium", impact_ar: "متوسّط", at: "2026-12-09T15:30:00+00:00",
    riyadh: "2026-12-09 18:30", day: "اليوم", past: false, forecast: "-1.2M", previous: "2.1M", what: "يقيس فائضَ النفط الأمريكيّ.",
    above: "فائضٌ أكبر يضغط النفط.", below: "سحبٌ أكبر يدعم النفط.", above_lean: "neg", below_lean: "pos" }] };
const CORP = { missing: [], events: [
  { d: "2026-11-16", k: "dividend", label: "توزيعٌ نقديّ", title: "", amount: 0.3393, done: true, letter: "D" },
  { d: "2026-11-03", k: "earnings", label: "إعلانُ النتائج", title: "صافي ربح 137,390.0 مليون · +36.0% عن الربع المماثل", done: true, letter: "E", tone: "up" },
  { d: "2026-08-19", k: "dividend", label: "توزيعٌ نقديّ", title: "", amount: 0.3393, done: true, letter: "D" },
  { d: "2026-08-04", k: "earnings", label: "إعلانُ النتائج", title: "صافي ربح 121,510.0 مليون · +42.9% عن الربع المماثل", done: true, letter: "E", tone: "up" }] };
const FLOOR = sel => { let minF = 99; document.querySelectorAll(sel).forEach(r => r.querySelectorAll("*").forEach(e => {
  if (e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); }));
  return { minF, over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; };
const ROUTE = async page => {
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "تداول", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ sa: SES, us: { ...SES, market: "us", state: "closed", label: "السوق مغلق" } }));
    if (p === "/market/econ-events") return r.fulfill(body(EV_SA));
    if (p.startsWith("/market/corp-events/")) return r.fulfill(body(CORP));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
};
const geo = page => page.evaluate(() => { const R = e => { if (!e) return null; const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), h: Math.round(r.height) }; };
  const q = s => document.querySelector(s);
  return { mh: R(q('[data-role="troom-mhead"]')), top: R(q('[data-role="troom-one"] [data-role="pc-top"]')), stage: R(q('[data-role="troom-one"] [data-role="pc-stage"]')),
    one: R(q('[data-role="troom-one"]')), foot: R(q('[data-role="troom-one"] [data-role="pc-foot"]')), wide: q('[data-role="troom-chart"]')?.dataset.wide, ih: innerHeight,
    wheel: R(q('[data-role="troom-wheel"]')) }; });
const sheet = page => page.evaluate(() => { const R = e => { if (!e) return null; const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height) }; };
  const q = s => document.querySelector(s), tg = q('[data-role="ee-co-toggle"]'), bd = q('#ee-co-body'), f = q('[data-role="corp-events-filters"] button');
  return { exp: tg?.getAttribute("aria-expanded"), tg: R(tg), tgH: tg ? Math.round(tg.getBoundingClientRect().height) : 0, n: q('[data-role="ee-co-n"]')?.textContent || "",
    body: R(bd), vis: bd ? getComputedStyle(bd).visibility : "", trans: bd ? getComputedStyle(bd).transitionDuration : "", mkt: R(q('[data-role="ee-market-h"]')),
    f: f ? { h: Math.round(f.getBoundingClientRect().height), vis: getComputedStyle(f).visibility } : null, rows: document.querySelectorAll('[data-role="corp-events-list"] li').length,
    chev: tg ? getComputedStyle(tg.querySelector(".ee-co-chev")).transform : "" }; });

const browser = await chromium.launch({ executablePath: CHROME });
/* ══ ١ · ٢ الحاسوب ══ */
{
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { if (!sessionStorage.getItem("d996")) { sessionStorage.setItem("d996", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } });
  await ROUTE(page);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="troom-wide"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1800);
  const n = await geo(page);
  say(n.mh && n.top && n.stage && n.mh.b <= n.top.t + 2 && n.top.b <= n.stage.t + 2,
    "الحاسوب: ١ الوضعُ العاديّ صفّان — صفُّ الشركة أوّلاً ثمّ شريطُ أدوات الرسم ثمّ الرسم", JSON.stringify(n));
  const clk = () => page.evaluate(() => { const q = s => document.querySelector(`[data-role="troom-one"] ${s}`);
    const want = new Intl.DateTimeFormat("en-GB", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).format(new Date());
    const c2 = q('[data-role="pc-clock2"]');
    return { c1: q('[data-role="pc-clock"]')?.textContent || "", b1: q('.pc-btn[data-role="pc-tz"]')?.textContent || "", c2: c2?.textContent || "",
      b2: q('.pc-btn[data-role="pc-tz2"]')?.textContent || "", want, fs: c2 ? parseFloat(getComputedStyle(c2).fontSize) : 0,
      lastT: q('[data-role="pro-chart"]')?.dataset.lastT || document.querySelector('[data-role="pro-chart"]')?.dataset.lastT || "", k2: localStorage.getItem("sp_chart_tz2") }; });
  const sec = t => { const [h, m, x] = String(t).split(":").map(Number); return h * 3600 + m * 60 + x; };
  const k1 = await clk();
  const diff = (Number(k1.c1.slice(0, 2)) - Number(k1.c2.slice(0, 2)) + 24) % 24;
  await page.locator('[data-role="troom-one"] .pc-btn[data-role="pc-tz2"]').click(); await sleep(300);
  await page.locator('[data-role="pc-tz2-menu"] [data-tz="Europe/London"]').click(); await sleep(1200);
  const k2 = await clk();
  const lon = await page.evaluate(() => new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/London", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).format(new Date()));
  await page.evaluate(() => { localStorage.removeItem("sp_chart_tz2"); localStorage.removeItem("sp_chart_tz"); localStorage.setItem("sp_room_symbol", "AAPL"); });
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.locator('[data-role="troom-one"] [data-role="pc-clock2"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  const k3 = await clk();
  await page.evaluate(() => localStorage.setItem("sp_room_symbol", "1120.SR"));
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.locator('[data-role="troom-mhead"] [data-role="troom-wide"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  say(/^\d{2}:\d{2}:\d{2}$/.test(k1.c1) && /\(UTC\+3\)/.test(k1.b1) && /نيويورك/.test(k1.b2) && Math.abs(sec(k1.c2) - sec(k1.want)) <= 2 && (diff === 7 || diff === 8) && k1.fs >= 9.5
      && /لندن/.test(k2.b2) && Math.abs(sec(k2.c2) - sec(lon)) <= 2 && k2.k2 === "Europe/London" && k2.lastT === k1.lastT && /\(UTC\+3\)/.test(k2.b1)
      && /\(UTC\+3\)/.test(k3.b1) && /نيويورك/.test(k3.b2),
    "الحاسوب: ٤ ‏(D997) ساعتان متجاورتان — الأولى الرياض افتراضاً (للأمريكيّ أيضاً) وتضبط الرسمَ، والثانيةُ نيويورك افتراضاً بتوقيتها الحقيقيّ؛ وتبديلُ الثانية (لندن) يُحفظ ولا يمسّ أوقاتَ الشموع",
    JSON.stringify({ k1, diff, k2: [k2.b2, k2.c2, lon, k2.k2, k2.lastT], k3: [k3.b1, k3.b2] }));
  await page.locator('[data-role="troom-wide"]').click(); await sleep(1500);
  const w = await geo(page);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d996-desk-zoom.png` }).catch(() => {});
  await page.locator('[data-role="troom-one"] [data-role="pc-ind"]').click().catch(() => {}); await sleep(600);
  const menu = await page.evaluate(() => { const m = [...document.querySelectorAll('[data-role="troom-one"] .pc-menu')].find(e => e.offsetParent); if (!m) return null;
    const r = m.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), n: m.querySelectorAll("button").length }; });
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d996-desk-menu.png` }).catch(() => {});
  await page.locator('[data-role="troom-one"] [data-role="pc-ind"]').click().catch(() => {}); await sleep(300);
  say(w.wide === "1" && w.mh && w.top && w.stage && w.mh.t <= 2 && w.mh.b <= w.stage.t + 2 && w.top.t >= w.stage.b - 1 && w.top.b >= w.ih - 3 && (!w.foot || w.foot.b <= w.top.t + 1)
      && menu && menu.n > 0 && menu.t >= w.mh.b - 1 && menu.b <= w.top.t + 1 && (!w.wheel || !w.foot || w.wheel.b <= w.foot.t + 1) && !errs.length,
    "الحاسوب: ٢ المكبَّر — صفُّ الشركة أعلى الشاشة، والرسمُ تحته، وشريطُ أدوات الرسم أسفلَ الشاشة؛ وقائمةُ المؤشّرات تنفتح إلى أعلى داخلها، والأسطوانةُ العائمة فوق شريط المدى لا تغطّيه",
    JSON.stringify({ w, menu, errs }));
  await ctx.close();
}
/* ══ ٣ لوحةُ الأحداث — الحاسوب والجوال في المظهرين ══ */
for (const [label, vp, theme, reduce] of [["الحاسوب · داكن", { width: 1366, height: 900 }, "dark", false], ["الجوال · فاتح · تقليلُ الحركة", { width: 390, height: 844 }, "light", true]]) {
  const mobile = vp.width < 500;
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: reduce ? "reduce" : "no-preference", hasTouch: mobile, isMobile: mobile });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(th => { try { if (!sessionStorage.getItem("d996e")) { sessionStorage.setItem("d996e", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } }, theme);
  await ROUTE(page);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="ee-btn"]').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  await page.locator('[data-role="troom-mhead"] [data-role="ee-btn"]').first().click(); await sleep(900);
  const c0 = await sheet(page);
  if (SHOTS) await page.locator('[data-role="ee"] .ee-sheet').screenshot({ path: `${SHOTS}/d996-ev-closed-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="ee-co-toggle"]').click(); await sleep(reduce ? 200 : 700);
  const c1 = await sheet(page);
  if (SHOTS) await page.locator('[data-role="ee"] .ee-sheet').screenshot({ path: `${SHOTS}/d996-ev-open-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="corp-events-filters"] button', { hasText: "النتائج" }).click().catch(() => {}); await sleep(300);
  const c1f = await sheet(page);
  const fl = await page.evaluate(FLOOR, '[data-role="ee"]');
  await page.locator('[data-role="ee-co-toggle"]').click(); await sleep(reduce ? 200 : 700);
  const c2 = await sheet(page);
  say(c0.exp === "false" && c0.body && c0.body.h <= 1 && c0.vis === "hidden" && c0.n === "5" && c0.tgH >= 32 && c0.mkt && c0.mkt.t - c0.tg.b <= 40
      && c1.exp === "true" && c1.body.h > 120 && c1.vis === "visible" && c1.f && c1.f.h >= 32 && c1.rows === 4 && c1f.rows === 2 && c1.chev !== c0.chev
      && c2.exp === "false" && c2.body.h <= 1 && c2.vis === "hidden" && (reduce ? /^0s/.test(c0.trans) : !/^0s$/.test(c0.trans.split(",")[0].trim()))
      && fl.minF >= 9.5 && fl.over <= 1 && !errs.length,
    `${label}: ٣ أحداثُ الشركة مطويّةٌ تحت زرٍّ بعددها (5) وسهمٍ فتلي أحداثُ السوق الزرَّ مباشرةً؛ والضغطُ يفتحها بانسيابٍ والمرشّحاتُ تعمل، والضغطُ الثاني يطويها${reduce ? " — وتقليلُ الحركة يُسكّن الانتقال" : ""}`,
    JSON.stringify({ c0: [c0.exp, c0.body?.h, c0.vis, c0.n, c0.tgH, c0.mkt && c0.mkt.t - c0.tg.b, c0.trans], c1: [c1.exp, c1.body?.h, c1.vis, c1.f, c1.rows, c1f.rows], c2: [c2.exp, c2.body?.h], fl, errs }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
