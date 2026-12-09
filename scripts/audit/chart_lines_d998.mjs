// ─────────────────────────────────────────────────────────────────────────
// D998 — المالك 2026-12-09: «التنبيهُ مثل تريدنق فيو: الزائدُ بالرماديّ على مؤشّر الأسعار، والخطُّ لا يختفي عند الضغط على الزائد، وبالزائد أضع خطّاً
//  أو تنبيهاً، والخطُّ بعد وضعه قابلٌ للتحريك بعد الضغط عليه، وبالإمكان التسمية — يمين · وسط · يسار، أعلى الخطّ أو أسفله — ولونُ التنبيه من إعدادات
//  الشارت، وما أضعه في الكمبيوتر يظهر في الجوال».
//  ١ الزائدُ مربّعٌ رماديٌّ ملاصقٌ لمحور الأسعار، والمرورُ عليه لا يُخفيه، والضغطُ يُبقي خطَّ السعر (معاينةٌ عند سعره حتى تُغلق القائمة)
//  ٢ «خطٌّ أفقيّ» يُحفظ مع رسوم الرمز على الخادم، وسحبُه بالفأرة يحرّكه (ولا يحرّك الرسم)، والنقرُ عليه يفتح إعداداته: الاسمُ وموضعُه ويُحفظ
//  ٣ التنبيهُ يُسحب فيُرسل سعرُه الجديد إلى الخادم، ولونُ التنبيهات من إعدادات الرسم يُحفظ في تفضيلات الخادم (فيتّفق الجوالُ والكمبيوتر)
//  ٣ب بنودُ قائمة الزائد كلُّها تُصاب بالنقر أينما فُتحت — ولا يغطّيها مقبضُ فاصل الأجزاء في المكتبة (‏z 50)
//  ٤ الجوال: سحبُ الخطّ بالإصبع (لمسٌ حقيقيّ) يحرّكه ويُحفظ على الخادم
//    node scripts/audit/chart_lines_d998.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5413;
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
const mkState = () => ({ alerts: [], prefs: { push: true, email: false }, popups: [], read: [], posts: [], dels: [], draws: [], patches: [], puts: 0, n: 0 });
const ROUTE = async (page, S) => {
  await page.route("**/api/v1/**", async r => {
    const req = r.request(), m = req.method(), u = new URL(req.url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "تداول", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ sa: SES, us: { ...SES, market: "us", state: "closed", label: "السوق مغلق" } }));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    if (p.startsWith("/market/drawings/")) { if (m === "PUT") { S.draws = JSON.parse(req.postData() || "{}").items || []; S.puts++; return r.fulfill(body({ count: S.draws.length })); } return r.fulfill(body(S.draws)); }
    if (p === "/alerts" && m === "GET") { const sym = u.searchParams.get("symbol"); return r.fulfill(body({ items: S.alerts.filter(a => !sym || a.symbol === sym), prefs: S.prefs, push: { key: "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM", devices: 0 } })); }
    if (p === "/alerts" && m === "POST") { const b = JSON.parse(req.postData() || "{}"); S.posts.push(b);
      const a = { id: "a" + (++S.n), symbol: b.symbol, price: Number(b.price), label: b.label || "alert", note: b.note || "", dir: Number(b.price) >= 100 ? "up" : "down", status: "active" };
      S.alerts.push(a); return r.fulfill(body(a)); }
    if (p === "/alerts/prefs") { Object.assign(S.prefs, JSON.parse(req.postData() || "{}")); return r.fulfill(body(S.prefs)); }
    if (p === "/alerts/popups") return r.fulfill(body(S.popups.filter(x => !S.read.includes(x.id))));
    if (/^\/alerts\/[^/]+$/.test(p) && m === "PATCH") { const id = p.split("/").pop(), b = JSON.parse(req.postData() || "{}"); S.patches.push({ id, ...b });
      S.alerts = S.alerts.map(a => (a.id === id ? { ...a, ...b, note: b.note ?? a.note } : a)); return r.fulfill(body(S.alerts.find(a => a.id === id) || {})); }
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


const UL = page => page.evaluate(R => { const e = document.querySelector(R); return e && e.__ul ? e.__ul() : JSON.parse(e?.dataset.ul || "[]"); }, R);
const CB = page => page.locator(`${R} canvas`).first().boundingBox();     // يُقاس قبل كلّ فعل — الصفحةُ قد تتحرّك
const browser = await chromium.launch({ executablePath: CHROME });
for (const theme of ["dark", "light"]) {
  const S = mkState();
  const L = theme === "dark" ? "الحاسوب · داكن" : "الحاسوب · فاتح · تقليلُ الحركة";
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: theme === "light" ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(th => { try { if (!sessionStorage.getItem("d998")) { sessionStorage.setItem("d998", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } }, theme);
  await ROUTE(page, S);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator(R).waitFor({ timeout: 15000 }).catch(() => {}); await sleep(2600);
  const box = await page.locator(`${R} canvas`).first().boundingBox();
  const x = box.x + box.width * 0.45, y1 = box.y + box.height * 0.35;
  // ١ الزائد
  await page.mouse.move(x, y1, { steps: 4 }); await sleep(250);
  const g = await page.evaluate(R => { const c = document.querySelector(R), el = c.querySelector('[data-role="pc-plus"]'), st = c.querySelector('[data-role="pc-stage"]'), i = el?.querySelector(".pc-plus-i");
    const b = el.getBoundingClientRect(), s = st.getBoundingClientRect(), ib = i?.getBoundingClientRect();
    return { on: el.dataset.on, r: Math.round(b.right), ir: ib ? Math.round(ib.right) : 0, iw: ib ? Math.round(ib.width) : 0, sr: Math.round(s.right), w: Math.round(b.width), h: Math.round(b.height),
      bg: i ? getComputedStyle(i).backgroundColor : "", c0: c.dataset.cards }; }, R);
  const axis = await page.evaluate(R => { const c = document.querySelector(R); const cv = [...c.querySelectorAll('[data-role="pc-stage"] canvas')]; const st = c.querySelector('[data-role="pc-stage"]').getBoundingClientRect();
    const w = Math.max(...cv.map(e => { const b = e.getBoundingClientRect(); return b.right >= st.right - 2 && b.width < 160 ? b.width : 0; })); return Math.round(w); }, R);
  const pb = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox();
  await page.mouse.move(pb.x + pb.width / 2, pb.y + pb.height / 2, { steps: 6 }); await sleep(1300);
  const held = await page.evaluate(R => document.querySelector(R).querySelector('[data-role="pc-plus"]').dataset.on, R);
  await page.mouse.click(pb.x + pb.width / 2, pb.y + pb.height / 2); await sleep(500);
  const prev = await page.evaluate(R => document.querySelector(R).dataset.prev, R);
  const items = await page.locator('[data-role="pc-plus-pop"] .pc-plus-item').count();
  if (SHOTS) await page.locator(R).screenshot({ path: `${SHOTS}/d998-menu-${theme}.png` }).catch(() => {});
  say(g.on === "1" && g.w >= 32 && g.h >= 32 && Math.abs(g.ir - (g.sr - axis)) <= 2 && g.iw >= 18 && g.iw <= 26 && !/rgba\(0, 0, 0, 0\)|transparent/.test(g.bg) && held === "1"
      && Number(prev) > 0 && items === 3,
    `${L}: ١ الزائدُ مربّعٌ رماديٌّ ملاصقٌ لمحور الأسعار، والمرورُ عليه لا يُخفيه، والضغطُ يُبقي خطَّ السعر عند سعره وقائمتُه: تنبيهٌ · خطٌّ أفقيّ · ملاحظة`,
    JSON.stringify({ g, axis, held, prev, items }));
  // ٢ الخطُّ الأفقيّ
  await page.locator('[data-role="pc-plus-line"]').click(); await sleep(900);
  const h0 = S.draws.find(d => typeof d.h === "number");
  const prevGone = await page.evaluate(R => document.querySelector(R).dataset.prev, R);
  let ul = await UL(page);
  const hl = ul.find(l => l.k.startsWith("h:"));
  const yAbs = (await CB(page)).y + hl.y;
  await page.mouse.move(x, yAbs, { steps: 3 }); await sleep(150);
  const cur = await page.evaluate(R => getComputedStyle(document.querySelector(R).querySelector(".pc-box canvas")).cursor, R);
  const pr0 = await page.evaluate(R => document.querySelector(R).dataset.pr, R);
  await page.mouse.down(); for (let k = 1; k <= 8; k++) { await page.mouse.move(x, yAbs + 70 * k / 8); await sleep(25); } await page.mouse.up(); await sleep(900);
  const h1 = S.draws.find(d => typeof d.h === "number");
  const pr1 = await page.evaluate(R => document.querySelector(R).dataset.pr, R);
  ul = await UL(page);
  const hl2 = ul.find(l => l.k.startsWith("h:"));
  await page.mouse.click(x, (await CB(page)).y + hl2.y); await sleep(600);
  const ed = await page.locator('[data-role="pc-line-ed"]').count();
  await page.locator('[data-role="pc-line-name"]').fill("مقاومة");
  await page.locator('[data-role="pc-line-ha"] [data-v="left"]').click(); await page.locator('[data-role="pc-line-va"] [data-v="below"]').click();
  if (SHOTS) await page.locator('[data-role="pc-line-ed"]').screenshot({ path: `${SHOTS}/d998-lineed-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="pc-line-save"]').click(); await sleep(900);
  const h2 = S.draws.find(d => typeof d.h === "number");
  if (SHOTS) await page.locator(R).screenshot({ path: `${SHOTS}/d998-line-${theme}.png` }).catch(() => {});
  say(h0 && !prevGone && cur === "ns-resize" && h1 && h1.h < h0.h - 0.3 && pr1 === pr0 && ed === 1 && h2 && h2.name === "مقاومة" && h2.ha === "left" && h2.va === "below" && Math.abs(h2.h - h1.h) < 1e-6,
    `${L}: ٢ «خطٌّ أفقيّ» يُحفظ مع رسوم الرمز على الخادم، وسحبُه بالفأرة يحرّكه دون أن يتحرّك الرسم، والنقرُ عليه يفتح إعداداته فيُحفظ اسمُه وموضعُه (يسار · أسفل)`,
    JSON.stringify({ h0: h0 && h0.h, h1: h1 && h1.h, h2, cur, pr: [pr0, pr1], ed, prevGone }));
  // ٣ التنبيه: وضعُه وسحبُه ولونُ التنبيهات
  const y3 = box.y + box.height * 0.2;
  await page.mouse.move(x, y3, { steps: 4 }); await sleep(250);
  const pb3 = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox();
  await page.mouse.move(pb3.x + pb3.width / 2, pb3.y + pb3.height / 2, { steps: 5 }); await page.mouse.click(pb3.x + pb3.width / 2, pb3.y + pb3.height / 2); await sleep(400);
  await page.locator('[data-role="pc-plus-alert"]').click(); await sleep(300);
  await page.locator('[data-role="pc-plus-save"]').click(); await sleep(1500);
  ul = await UL(page);
  const al = ul.find(l => l.k.startsWith("a:"));
  const ya = al ? (await CB(page)).y + al.y : 0;
  if (al) { await page.mouse.move(x, ya, { steps: 3 }); await page.mouse.down(); for (let k = 1; k <= 8; k++) { await page.mouse.move(x, ya + 50 * k / 8); await sleep(25); } await page.mouse.up(); await sleep(1200); }
  const patch = S.patches.find(q => q.price != null);
  await page.locator(`${R} [data-role="pc-cfg"]`).click(); await sleep(400);
  await page.locator('[data-role="pc-alert-color"] [data-c="#f23645"]').click(); await sleep(900);
  const col = S.prefs.color;
  await page.locator(`${R} [data-role="pc-cfg"]`).click().catch(() => {}); await sleep(300);
  say(!!al && patch && patch.price < S.posts[0].price && col === "#f23645" && !errs.length,
    `${L}: ٣ التنبيهُ يُسحب فيُرسل سعرُه الجديد إلى الخادم، ولونُ التنبيهات من إعدادات الرسم يُحفظ في تفضيلات الخادم — بلا خطأ`,
    JSON.stringify({ al, patch, posted: S.posts[0] && S.posts[0].price, col, errs }));
  // ٣ب القائمةُ تُفتح على ارتفاعاتٍ متدرّجة حتى قاع جزء السعر، وكلُّ بندٍ يُصاب بالنقر في وسطه
  const blocked = [];
  for (const fy of [0.15, 0.4, 0.6, 0.7, 0.8, 0.9, 0.97]) {
    const cb = await page.locator(`${R} canvas`).first().boundingBox();
    const ph = await page.evaluate(R => { const c = document.querySelector(R).querySelector('[data-role="pc-stage"] canvas'); return c ? c.getBoundingClientRect().height : 0; }, R);
    await page.mouse.move(cb.x + cb.width * 0.45, cb.y + Math.min(ph || cb.height, cb.height) * fy, { steps: 3 }); await sleep(220);
    const pp = await page.locator(`${R} [data-role="pc-plus"]`).boundingBox().catch(() => null);
    if (!pp) continue;
    await page.mouse.move(pp.x + pp.width / 2, pp.y + pp.height / 2, { steps: 4 }); await page.mouse.click(pp.x + pp.width / 2, pp.y + pp.height / 2); await sleep(350);
    const bad = await page.evaluate(R => {
      const out = [...document.querySelectorAll('[data-role="pc-plus-pop"] .pc-plus-item')].filter(b => {
        const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !e || !b.contains(e); }).map(b => b.dataset.role);
      const pop = document.querySelector('[data-role="pc-plus-pop"]')?.getBoundingClientRect();
      const st = document.querySelector(R).querySelector('[data-role="pc-stage"]').getBoundingClientRect().top;
      const sy = Math.min(...[...document.querySelector(R).querySelectorAll('[data-role="pc-stage"] div')].filter(d => d.style.cursor === "row-resize")
        .map(d => d.getBoundingClientRect().top + 4).filter(t => t > st + 40));   // فاصلُ جزء السعر عن أوّل مؤشّرٍ تحته
      if (pop && pop.bottom > sy + 1) out.push(`تحت الفاصل ${Math.round(pop.bottom - sy)}px`);
      return out; }, R);
    if (bad.length) blocked.push({ fy, bad });
    await page.keyboard.press("Escape").catch(() => {}); await sleep(200);
    if (await page.locator('[data-role="pc-plus-pop"]').count()) { await page.locator('[data-role="pc-plus-pop"] .pc-plus-x').first().click().catch(() => {}); await sleep(250); }
  }
  say(!blocked.length, `${L}: ٣ب بنودُ قائمة الزائد كلُّها تُصاب بالنقر أينما فُتحت حتى قاع جزء السعر — لا يغطّيها مقبضُ فاصل الأجزاء`, JSON.stringify({ blocked }));
  await ctx.close();
}
/* ══ ٤ الجوال: سحبُ الخطّ بالإصبع ══ */
{
  const S = mkState();
  S.draws = [{ id: "z1", h: 98, v: 3 }];
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { if (!sessionStorage.getItem("d998m")) { sessionStorage.setItem("d998m", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } });
  await ROUTE(page, S);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator(R).waitFor({ timeout: 15000 }).catch(() => {}); await sleep(2800);
  // الخطُّ في منتصف المدى الظاهر (لا سعرٌ ثابتٌ قد يقع خارج اللوحة بحسب الملاءمة) — يُحفظ على الخادم ثمّ تُعاد الصفحة
  const pr = await page.evaluate(R => (document.querySelector(R)?.dataset.pr || "").split(",").map(Number), R);
  const mid = pr.length === 2 && pr.every(isFinite) ? +((pr[0] + pr[1]) / 2).toFixed(2) : 98;
  S.draws = [{ id: "z1", h: mid, v: 3 }];
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.locator(R).waitFor({ timeout: 15000 }).catch(() => {}); await sleep(2800);
  await page.locator(R).scrollIntoViewIfNeeded().catch(() => {}); await sleep(500); const box = await CB(page);
  const ul = await UL(page), hl = ul.find(l => l.k.startsWith("h:"));
  const cdp = await ctx.newCDPSession(page);
  const tx = Math.round(box.x + box.width * 0.4), ty = hl ? Math.round(box.y + hl.y) : 0;
  const at = await page.evaluate(([X, Y]) => { const e = document.elementFromPoint(X, Y); return e ? e.tagName + "." + String(e.className).slice(0, 40) : null; }, [tx, ty]);
  if (hl) {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: tx, y: ty }] });
    for (let k = 1; k <= 8; k++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: tx, y: ty - 6 * k }] }); await sleep(40); }
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); await sleep(1000);
  }
  const h = S.draws.find(d => typeof d.h === "number");
  say(hl && hl.y > 0 && S.puts >= 1 && h && h.h > mid + 0.2 && !errs.length,
    "الجوال: ٤ سحبُ الخطّ بالإصبع (لمسٌ حقيقيّ) يحرّكه ويُحفظ على الخادم — فيظهر على الكمبيوتر",
    JSON.stringify({ hl, puts: S.puts, h, at, box, tx, ty, errs }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
