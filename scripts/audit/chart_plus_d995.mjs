// ─────────────────────────────────────────────────────────────────────────
// D995 — المالك 2026-12-09: «المؤشّرُ أريد في نهايته مثل تريدنق فيو أن يكون زائداً… أضع تنبيهاً أو مربّعاً نصّياً على الشارت أكتب فيه
//  ملاحظاتي… وأمّا الزائدُ الذي في الجانب فتنبيهُ السعر — السعرُ المستهدف، الوقف… يظهر الإشعارُ في نفس التطبيق كنافذةٍ منبثقةٍ بعلامة إكس،
//  وبنفس الوقت يصل للجوال كإشعارٍ منسدلٍ من الأعلى على الآيفون». فالفحصُ في المتصفّح الحقيقيّ (‏الخادمُ مُحاكى، والخادمُ الحقيقيُّ في
//  ‏price_alerts_d995.py):
//  ١ الحاسوب: الزائدُ يظهر عند طرف خطّ المؤشّر على محور السعر ويتبعه صعوداً ونزولاً، ويختفي بعد خروج المؤشّر — ولا تُبطل إخفاءَه قاعدةُ الأيقونة العامّة
//  ٢ الزائدُ يفتح قائمته بسعر موضعه، و«تنبيهُ سعر» يضع هدفاً بسعرٍ مكتوب → يصل الخادمَ بالرمز والسعر والنوع، ويُرسم خطّه على الرسم
//  ٣ التنبيهاتُ القائمة في القائمة تُحذف من مكانها فيزول خطُّها
//  ٤ «ملاحظةٌ هنا»: تُكتب وتُحفظ بطاقةً في طبقة الرسم (ومع رسوم الرمز على الخادم)، والضغطُ عليها يفتحها فتُحذف؛ والملاحظةُ الفارغةُ تزول بالإغلاق
//  ٥ النافذةُ المنبثقة: تظهر أعلى الشاشة، وX يجعلها مقروءةً فتزول، ولمسُ نصّها يفتح رسمَ الرمز
//  ٦ إشعارُ الجوال: زرُّ «فعِّل إشعاراتِ هذا الجهاز» حيث يُدعم، وفي آيفون خارج التطبيق المثبَّت يُقال الطريقُ صراحةً بدل زرٍّ لا يعمل
//  ٧ الجوال باللمس الحقيقيّ: الزائدُ ≥32px يظهر بالضغط المطوَّل (كخطّ المؤشّر) ويفتح قائمته؛ والمظهران وتقليلُ الحركة، والخطُّ ≥9.5px وأهدافُ اللمس ≥32px
//    node scripts/audit/chart_plus_d995.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5411;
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
const FLOOR = sel => { let minF = 99; document.querySelectorAll(sel).forEach(r => r.querySelectorAll("*").forEach(e => {
  if (e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); }));
  const small = []; document.querySelectorAll(sel).forEach(r => r.querySelectorAll("button, input, textarea").forEach(e => {
    if (!e.offsetParent || e.type === "checkbox") return; const b = e.getBoundingClientRect(); if (b.height < 32 || b.width < 32) small.push(`${e.className || e.tagName}:${Math.round(b.width)}x${Math.round(b.height)}`); }));
  return { minF, small }; };

/* خادمٌ مُحاكًى بحالة: التنبيهاتُ وتفضيلاتُها، والنوافذُ المنبثقة، ورسومُ الرمز — ويسجّل ما وصله */
const mkState = () => ({ alerts: [], prefs: { push: true, email: false }, popups: [], read: [], posts: [], dels: [], draws: [], n: 0 });
const ROUTE = async (page, S) => {
  await page.route("**/api/v1/**", async r => {
    const req = r.request(), m = req.method(), u = new URL(req.url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "تداول", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ sa: SES, us: { ...SES, market: "us", state: "closed", label: "السوق مغلق" } }));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    if (p.startsWith("/market/drawings/")) { if (m === "PUT") { S.draws = JSON.parse(req.postData() || "{}").items || []; return r.fulfill(body({ count: S.draws.length })); } return r.fulfill(body(S.draws)); }
    if (p === "/alerts" && m === "GET") { const sym = u.searchParams.get("symbol"); return r.fulfill(body({ items: S.alerts.filter(a => !sym || a.symbol === sym), prefs: S.prefs, push: { key: "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM", devices: 0 } })); }
    if (p === "/alerts" && m === "POST") { const b = JSON.parse(req.postData() || "{}"); S.posts.push(b);
      const a = { id: "a" + (++S.n), symbol: b.symbol, price: Number(b.price), label: b.label || "alert", note: b.note || "", dir: Number(b.price) >= 100 ? "up" : "down", status: "active" };
      S.alerts.push(a); return r.fulfill(body(a)); }
    if (p === "/alerts/prefs") { Object.assign(S.prefs, JSON.parse(req.postData() || "{}")); return r.fulfill(body(S.prefs)); }
    if (p === "/alerts/popups") return r.fulfill(body(S.popups.filter(x => !S.read.includes(x.id))));
    if (/^\/alerts\/[^/]+$/.test(p) && m === "DELETE") { const id = p.split("/").pop(); S.dels.push(id); S.alerts = S.alerts.filter(a => a.id !== id); return r.fulfill(body({ ok: true })); }
    if (/^\/notifications\/\d+\/read$/.test(p)) { S.read.push(Number(p.split("/")[2])); return r.fulfill(body({ ok: true })); }
    return r.fulfill(body([]));
  });
};
const R = '[data-role="troom-one"] [data-role="pro-chart"]';
const plusSt = page => page.evaluate(R => { const c = document.querySelector(R), el = c?.querySelector('[data-role="pc-plus"]'), st = c?.querySelector('[data-role="pc-stage"]');
  if (!el || !st) return null; const b = el.getBoundingClientRect(), s = st.getBoundingClientRect(), cs = getComputedStyle(el);
  return { on: el.dataset.on, vis: cs.visibility, op: +cs.opacity, cy: Math.round(b.top + b.height / 2), w: Math.round(b.width), h: Math.round(b.height), l: Math.round(b.left), r: Math.round(b.right),
    sl: Math.round(s.left), sr: Math.round(s.right), p: Number(el.dataset.p || NaN), alerts: Number(c.dataset.alerts || 0), cards: JSON.parse(c.dataset.cards || "[]"),
    pr: (c.dataset.pr || "").split(",").map(Number) }; }, R);

const browser = await chromium.launch({ executablePath: CHROME });
/* ══ الحاسوب ══ */
for (const theme of ["dark", "light"]) {
  const S = mkState();
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: theme === "light" ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { window.__vib = []; try { Object.defineProperty(navigator, "vibrate", { configurable: true, value: p => { window.__vib.push(p); return true; } }); } catch { /* */ } });
  await page.addInitScript(th => { try { if (!sessionStorage.getItem("d995")) { sessionStorage.setItem("d995", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } }, theme);
  await ROUTE(page, S);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator(R).waitFor({ timeout: 15000 }).catch(() => {}); await sleep(2600);
  const L = theme === "dark" ? "الحاسوب · داكن" : "الحاسوب · فاتح · تقليلُ الحركة";
  const box = await page.locator(`${R} canvas`).first().boundingBox();
  // ١ يتبع المؤشّر ويختفي بعد خروجه
  const h0 = await plusSt(page);
  const x = box.x + box.width * 0.5, y1 = box.y + box.height * 0.3, y2 = box.y + box.height * 0.55;
  await page.mouse.move(x, y1, { steps: 4 }); await sleep(250); const a1 = await plusSt(page);
  await page.mouse.move(x, y2, { steps: 4 }); await sleep(250); const a2 = await plusSt(page);
  await page.mouse.move(box.x + box.width * 0.5, box.y - 60, { steps: 3 }); await sleep(1400); const a3 = await plusSt(page);
  say(h0 && h0.vis === "hidden" && a1?.on === "1" && a1.vis === "visible" && Math.abs(a1.cy - y1) <= 3 && a2?.on === "1" && Math.abs(a2.cy - y2) <= 3 && a2.p < a1.p
      && a1.r > a1.sr - 120 && a1.w >= 32 && a1.h >= 32 && a3?.vis === "hidden",
    `${L}: ١ الزائدُ عند طرف خطّ المؤشّر على محور السعر يتبعه صعوداً ونزولاً (سعرُه يتبع موضعه)، ويختفي بعد خروج المؤشّر`,
    JSON.stringify({ h0: h0 && h0.vis, a1: a1 && [a1.on, a1.vis, a1.cy, Math.round(y1), +a1.p.toFixed(2), a1.r, a1.sr, a1.w], a2: a2 && [a2.cy, Math.round(y2), +a2.p.toFixed(2)], a3: a3 && a3.vis }));
  // ٢ القائمةُ وتنبيهُ الهدف
  await page.mouse.move(x, y1, { steps: 3 }); await sleep(250);
  const pb = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox();
  await page.mouse.move(pb.x + pb.width / 2, pb.y + pb.height / 2, { steps: 6 }); await sleep(200);
  await page.mouse.click(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(500);
  const pop = await page.evaluate(() => { const e = document.querySelector('[data-role="pc-plus-pop"]'); return e ? { head: e.querySelector(".pc-plus-h b")?.textContent, items: e.querySelectorAll(".pc-plus-item").length,
    bg: getComputedStyle(e).backgroundColor, ink: getComputedStyle(e.querySelector(".pc-plus-item")).color, anim: getComputedStyle(e).animationName } : null; });
  const f2a = await page.evaluate(FLOOR, '[data-role="pc-plus-pop"]');
  await page.locator('[data-role="pc-plus-alert"]').click().catch(() => {}); await sleep(300);
  const pre = await page.locator('[data-role="pc-plus-price"]').inputValue().catch(() => "");
  await page.locator(".pc-plus-chip.lab-target").click().catch(() => {});
  await page.locator('[data-role="pc-plus-price"]').fill("101.5").catch(() => {});
  const f2b = await page.evaluate(FLOOR, '[data-role="pc-plus-pop"]');
  const enable = await page.evaluate(() => { const e = document.querySelector('[data-role="pc-plus-enable"]'); return e ? { t: e.textContent, h: Math.round(e.getBoundingClientRect().height) } : null; });
  if (SHOTS) await page.locator('[data-role="pc-plus-pop"]').screenshot({ path: `${SHOTS}/d995-form-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="pc-plus-save"]').click().catch(() => {}); await sleep(1500);
  const a4 = await plusSt(page), popGone = !(await page.locator('[data-role="pc-plus-pop"]').count());
  const post = S.posts[0] || {};
  say(pop && Math.abs(Number(pop.head) - a1.p) < Math.max(0.05, a1.p * 0.002) && pop.items === 3 && Math.abs(Number(pre) - a1.p) < Math.max(0.05, a1.p * 0.002)
      && post.symbol === "1120.SR" && post.price === 101.5 && post.label === "target" && popGone && a4.alerts === 1 && pop.bg !== pop.ink
      && (theme === "light" ? pop.anim === "none" : pop.anim !== "none"),
    `${L}: ٢ الزائدُ يفتح قائمتَه بسعر موضعه، و«تنبيهُ سعر» يضع هدفاً بسعرٍ مكتوب → يصل الخادمَ بالرمز والسعر والنوع ويُرسم خطُّه`,
    JSON.stringify({ head: pop?.head, at: +a1.p.toFixed(2), pre, post, popGone, alerts: a4.alerts, anim: pop?.anim }));
  say(f2a.minF >= 9.5 && f2b.minF >= 9.5 && !f2a.small.length && !f2b.small.filter(s => !/input/i.test(s)).length && enable && enable.h >= 32,
    `${L}: ٢ب نافذةُ الزائد: الخطُّ ≥9.5px وأهدافُ اللمس ≥32px، و«فعِّل إشعاراتِ هذا الجهاز» حاضرٌ حيث يُدعم الإشعار`,
    JSON.stringify({ a: f2a, b: f2b, enable }));
  // ٣ الحذفُ من القائمة
  await page.mouse.move(x, y2, { steps: 3 }); await sleep(250);
  const pb2 = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox();
  await page.mouse.move(pb2.x + pb2.width / 2, pb2.y + pb2.height / 2, { steps: 6 }); await page.mouse.click(pb2.x + pb2.width / 2, pb2.y + pb2.height / 2); await sleep(500);
  const rows = await page.locator('[data-role="pc-plus-row"]').count();
  await page.locator('[data-role="pc-plus-row"] .pc-plus-del').first().click().catch(() => {}); await sleep(1300);
  const a5 = await plusSt(page);
  say(rows === 1 && S.dels.length === 1 && a5.alerts === 0, `${L}: ٣ التنبيهاتُ القائمة في القائمة تُحذف من مكانها فيزول خطُّها`, JSON.stringify({ rows, dels: S.dels, alerts: a5.alerts }));
  // ٤ الملاحظة
  await page.locator('[data-role="pc-plus-note"]').click().catch(() => {}); await sleep(500);
  const ed = await page.locator('[data-role="pc-note-ed"]').count();
  await page.locator('[data-role="pc-note-text"]').fill("اختراقُ المقاومة ثمّ إعادةُ اختبارها").catch(() => {});
  await page.locator('[data-role="pc-note-save"]').click().catch(() => {}); await sleep(900);
  const a6 = await plusSt(page), saved = S.draws.find(d => d.n && d.text);
  const card = a6.cards[0];
  if (SHOTS) await page.locator(R).screenshot({ path: `${SHOTS}/d995-card-${theme}.png` }).catch(() => {});
  const sb = await page.locator(`${R} canvas`).first().boundingBox();
  if (card) { await page.mouse.click(sb.x + card.x + card.w / 2, sb.y + card.y + card.h / 2); await sleep(500); }
  const reopen = await page.locator('[data-role="pc-note-text"]').inputValue().catch(() => "");
  if (SHOTS) await page.locator(R).screenshot({ path: `${SHOTS}/d995-note-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="pc-note-del"]').click().catch(() => {}); await sleep(900);
  const a7 = await plusSt(page);
  // ملاحظةٌ فارغةٌ تُغلق فتزول
  await page.mouse.move(x, y1, { steps: 3 }); await sleep(250);
  const pb3 = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox();
  await page.mouse.move(pb3.x + pb3.width / 2, pb3.y + pb3.height / 2, { steps: 6 }); await page.mouse.click(pb3.x + pb3.width / 2, pb3.y + pb3.height / 2); await sleep(400);
  await page.locator('[data-role="pc-plus-note"]').click().catch(() => {}); await sleep(400);
  await page.locator('[data-role="pc-note-ed"] .pc-plus-x').click().catch(() => {}); await sleep(800);
  const a8 = await plusSt(page);
  say(ed === 1 && saved && saved.text === "اختراقُ المقاومة ثمّ إعادةُ اختبارها" && a6.cards.length === 1 && card && card.w > 20 && reopen === saved.text
      && a7.cards.length === 0 && !S.draws.some(d => d.n) && a8.cards.length === 0 && !S.draws.some(d => d.n),
    `${L}: ٤ «ملاحظةٌ هنا» تُكتب وتُحفظ بطاقةً في طبقة الرسم ومع رسوم الرمز، والضغطُ عليها يفتحها فتُحذف؛ والفارغةُ تزول بالإغلاق`,
    JSON.stringify({ ed, saved: saved && saved.text, cards: a6.cards, reopen, after: a7.cards.length, empty: a8.cards.length, draws: S.draws.length }));
  // ٥ النافذةُ المنبثقة
  S.popups = [{ id: 77, title: "🔔 هدف · 1120 بلغ 101.50", message: "مصرف الراجحي بلغ هدفك 101.50 — السعرُ الآن 101.62", extra: { url: "/watchlist?s=2222&z=1", label: "target" } },
    { id: 78, title: "🔔 وقف · 2010 بلغ 70.00", message: "سابك بلغ وقفك 70.00", extra: { url: "/watchlist?s=2222&z=1", label: "stop" } }];
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); await sleep(1200);
  const pp = await page.evaluate(() => [...document.querySelectorAll('[data-role="alert-pop"]')].map(e => { const b = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return { t: Math.round(b.top), w: Math.round(b.width), cls: e.className, anim: cs.animationName, x: Math.round(e.querySelector('[data-role="alert-pop-x"]').getBoundingClientRect().height) }; }));
  const f5 = await page.evaluate(FLOOR, '[data-role="alert-pops"]');
  const vib = await page.evaluate(() => (window.__vib || []).length);
  if (SHOTS) await page.locator('[data-role="alert-pops"]').screenshot({ path: `${SHOTS}/d995-pop-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="alert-pop-x"]').first().click().catch(() => {}); await sleep(600);
  const left = await page.locator('[data-role="alert-pop"]').count();
  await page.locator('[data-role="alert-pop"] .al-pop-txt').first().click().catch(() => {}); await sleep(900);
  const url = page.url(), left2 = await page.locator('[data-role="alert-pop"]').count();
  say(pp.length === 2 && pp[0].t <= 40 && pp[0].cls.includes("lab-target") && pp[1].cls.includes("lab-stop") && pp.every(q => q.x >= 32) && f5.minF >= 9.5
      && (theme === "light" ? pp[0].anim === "none" : pp[0].anim === "alPopIn")
      && vib === 1 && left === 1 && S.read.includes(77) && S.read.includes(78) && left2 === 0 && /[?&]s=2222/.test(url) && !errs.length,
    `${L}: ٥ النافذةُ المنبثقة أعلى الشاشة بلون نوعها (واهتزازةٌ واحدةٌ لظهورها)، وX يجعلها مقروءةً فتزول، ولمسُ نصّها يفتح رسمَ الرمز — بلا خطأ`,
    JSON.stringify({ pp, minF: f5.minF, vib, left, read: S.read, left2, url: url.replace(/^.*\/\/[^/]+/, ""), errs }));
  await ctx.close();
}
/* ══ الجوال باللمس الحقيقيّ — وآيفون خارج التطبيق المثبَّت ══ */
{
  const S = mkState();
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, hasTouch: true, isMobile: true,
    userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1" });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { delete window.PushManager; } catch { /* */ }   // ‏Safari خارج التطبيق المثبَّت لا يعرض PushManager
    try { if (!sessionStorage.getItem("d995m")) { sessionStorage.setItem("d995m", "1");
      localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
      localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } });
  await ROUTE(page, S);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator(R).waitFor({ timeout: 15000 }).catch(() => {}); await sleep(2600);
  const cdp = await ctx.newCDPSession(page);
  const box = await page.locator(`${R} canvas`).first().boundingBox();
  const tx = Math.round(box.x + box.width * 0.45), ty = Math.round(box.y + box.height * 0.4);
  // الضغطُ المطوَّلُ يُظهر خطَّ المؤشّر في المكتبة (كتريدنق فيو في الجوال) ويبقى بعد رفع الإصبع حتى اللمسة التالية — ومعه الزائد
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: tx, y: ty }] }); await sleep(700);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: tx, y: ty + 2 }] }); await sleep(80);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); await sleep(1200);
  const m1 = await plusSt(page);
  let opened = false, hint = null;
  if (m1 && m1.on === "1") {
    const pb = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox();
    await page.touchscreen.tap(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(500);
    opened = !!(await page.locator('[data-role="pc-plus-pop"]').count());
    await page.locator('[data-role="pc-plus-alert"]').tap().catch(() => {}); await sleep(400);
    hint = await page.evaluate(() => { const f = document.querySelector('[data-role="pc-plus-deliver"]'); return f ? { txt: f.querySelector(".pc-plus-hint")?.textContent || "", btn: !!f.querySelector('[data-role="pc-plus-enable"]') } : null; });
  }
  const fm = await page.evaluate(FLOOR, '[data-role="pc-plus-pop"]');
  const fits = await page.evaluate(() => { const e = document.querySelector('[data-role="pc-plus-pop"]'); if (!e) return null; const b = e.getBoundingClientRect();
    return { l: Math.round(b.left), r: Math.round(b.right), W: document.documentElement.clientWidth, over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; });
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d995-phone.png` }).catch(() => {});
  say(m1 && m1.on === "1" && m1.w >= 32 && m1.h >= 32 && Math.abs(m1.cy - ty - 2) <= 4 && m1.r <= m1.sr && opened && hint && /الشاشة الرئيسية/.test(hint.txt) && !hint.btn
      && fm.minF >= 9.5 && !fm.small.filter(s => !/input/i.test(s)).length && fits && fits.l >= 0 && fits.r <= fits.W && fits.over <= 0 && !errs.length,
    "الجوال: ٦·٧ الضغطُ المطوَّلُ يُظهر الزائدَ ≥32px عند موضع الإصبع ويبقى بعد رفعه، ويفتح قائمتَه داخل الشاشة؛ وفي آيفون خارج التطبيق المثبَّت يُقال «افتحه من الشاشة الرئيسية» بدل زرٍّ لا يعمل",
    JSON.stringify({ m1: m1 && [m1.on, m1.w, m1.h, m1.cy, ty], opened, hint, fm, fits, errs }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
