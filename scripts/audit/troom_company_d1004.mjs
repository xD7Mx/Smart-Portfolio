// ─────────────────────────────────────────────────────────────────────────
// D1004 — المالك 2026-12-11 (بصورة الجوال): «اجعل الضغطَ على الشركة يفتح صفحتها، وضع علامةَ البحث للبحث المباشر بعد السعر بدون شرط
//  الإضافة للقائمة».
//  ١ الشركةُ (الشعارُ والرمزُ والاسم) زرٌّ ≥32px يفتح نافذتها فوق الغرفة، وتُغلق فيبقى الرسمُ كما كان
//  ٢ علامةُ البحث بعد السعر مباشرةً (الرمزُ ← السعرُ ← البحث)، وما يُختار منها يُفتح في الرسم ولا يُرسل طلبَ إضافةٍ لأيّ قائمة
//  ٣ الجوال: الصفُّ سطرٌ واحدٌ بلا فيض، والبحثُ يطفو فوقه حين يُفتح فلا يدفع ما بعده — في المظهرين
//    node scripts/audit/troom_company_d1004.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5418;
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
const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["الحاسوب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"], ["الجوال · فاتح", { width: 390, height: 844 }, "light"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme, hasTouch: vp.width < 500 });
  const page = await ctx.newPage();
  const errs = [], adds = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  page.on("request", r => { const u = r.url(); if (r.method() !== "GET" && /watch|holdings|lists?\//.test(u)) adds.push(r.method() + " " + new URL(u).pathname); });
  await page.addInitScript(th => { try { if (!sessionStorage.getItem("d1004")) { sessionStorage.setItem("d1004", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "1120.SR"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } } catch { /* */ } }, theme);
  await ROUTE(page);
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] :is([data-role="troom-company"], [data-role="troom-dock-sym"])').waitFor({ timeout: 15000 }).catch(() => {}); await sleep(1500);
  const R = s => page.evaluate(s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height), w: Math.round(r.width) }; }, s);
  const co = await R('[data-role="troom-mhead"] :is([data-role="troom-company"], [data-role="troom-dock-sym"])'), px = await R('[data-role="troom-mhead"] [data-role="lq-price"]'),
    qs = await R('[data-role="troom-mhead"] [data-role="troom-qsearch"] .inline-search-btn'), mh = await R('[data-role="troom-mhead"]');
  const over = await page.evaluate(() => { const m = document.querySelector('[data-role="troom-mhead"]'); return m ? m.scrollWidth - m.clientWidth : -1; });
  // ٠ ‏D1008 (المالك 2026-12-11 بصورة الجوال: «علامةُ البحث متلاصقةٌ بعلامة الزائد — حرّك البحثَ لليمين»): الأيقونةُ نفسُها (لا صندوقُها) داخل صندوقها،
  // تلي السعرَ بمسافةٍ قصيرة، وبينها وبين «+» فسحة — كانت تبدأ من وسط صندوقها وتسيل نحو «+» فيبقى فراغٌ بعد السعر
  const box = await R('[data-role="troom-mhead"] [data-role="troom-qsearch"]'), plus = await R('[data-role="troom-mhead"] [data-role="troom-add"]'),
    lqb = await R('[data-role="troom-mhead"] .lq');   /* كتلةُ السعر كلُّها (والتغيّرُ بجانبه في الحاسوب) */
  const sep = plus && qs ? (qs.l >= plus.r ? qs.l - plus.r : plus.l - qs.r) : null;
  say(qs && box && lqb && qs.l >= box.l - 1 && qs.r <= box.r + 1 && lqb.l - qs.r >= 0 && lqb.l - qs.r <= 12 && (sep == null || sep >= 4),
    `${label}: ٠ ‏D1008 أيقونةُ البحث داخل صندوقها تلي السعرَ مباشرةً (≤12px)، وبينها وبين «+» فسحةٌ (≥4px) — لا تلتصق به`,
    JSON.stringify({ btn: qs && [qs.l, qs.r], box: box && [box.l, box.r], toPrice: lqb && qs && lqb.l - qs.r, toPlus: sep }));
  if (SHOTS) await page.locator('[data-role="troom-mhead"]').screenshot({ path: `${SHOTS}/d1008-row-${vp.width}-${theme}.png` }).catch(() => {});
  // ٤ ‏D1012 (المالك 2026-12-11: «الأيقوناتُ بجانب مربّع البحث — وحِّد تنسيقَ التصميم على الصفّ»): في الجوال كلُّ أيقونةٍ في الصفّ رقاقةٌ واحدة —
  // الارتفاعُ والانحناءُ والسطحُ والحدُّ وحبرُ الأيقونة سواء (والبحثُ و«+» منها)
  if (vp.width < 768) {
    const chips = await page.evaluate(() => [...document.querySelectorAll('[data-role="troom-mhead"] :is(.troom-plus, .ee-btn, .troom-wide-btn, .troom-lay-btn, .troom-oc), [data-role="troom-mhead"] .troom-qsearch .inline-search')]
      .filter(e => e.getBoundingClientRect().width > 0).map(e => { const c = getComputedStyle(e), r = e.getBoundingClientRect();
        return { k: e.className.split(" ").find(x => /troom-plus|ee-btn|wide-btn|lay-btn|troom-oc|inline-search/.test(x)), h: Math.round(r.height), w: Math.round(r.width), rad: c.borderTopLeftRadius,
          bg: c.backgroundColor, bd: c.borderTopColor, ink: c.color }; }));
    const same = f => new Set(chips.map(f)).size === 1;
    say(chips.length >= 5 && chips.some(c => /inline-search/.test(c.k)) && chips.some(c => /troom-plus/.test(c.k)) && same(c => c.h) && same(c => c.rad) && same(c => c.bg) && same(c => c.bd) && same(c => c.ink)
        && chips.every(c => c.h >= 36 && c.w >= 32),
      `${label}: ٤ ‏D1012 أيقوناتُ الصفّ رقاقةٌ واحدة (البحثُ و«+» وأزرارُ الأدوات): ارتفاعٌ ‎36px‎ وعرضٌ ‎≥32px‎ وانحناءٌ وسطحٌ وحدٌّ وحبرٌ واحد`,
      JSON.stringify(chips.map(c => [c.k, c.h, c.w, c.rad, c.bg, c.ink])));
    /* ٤ج ‏D1028 (المالك 2026-12-15 بصورة: «الحالةُ تغطّي الرمز · الأيقوناتُ غيرُ مرتّبة ومساحةٌ غيرُ مستغلّة · بدون مربّعات»):
       شارةُ الحالة لا تمسّ الشعارَ ولا الرمز، والأيقوناتُ بلا سطح، والفسحاتُ بينها — ومن البحث إلى أوّلها — متساويةٌ بلا فراغٍ متروك */
    const g = await page.evaluate(() => {
      const R = e => { const r = e?.getBoundingClientRect(); return r && r.width ? { l: r.left, r: r.right, t: r.top, b: r.bottom } : null; };
      const m = document.querySelector('[data-role="troom-mhead"]');
      const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
      const badge = R(m.querySelector(".swh-badge")), logo = R(m.querySelector(".swh-pill-logo")), code = R(m.querySelector(".swh-pill-code"));
      const icons = [...m.querySelectorAll(':scope > .troom-ident > :is(.troom-addw, .troom-inlist, .ee-btn, .troom-layctl, .troom-wide-btn, .troom-oc), :scope > :is(.troom-addw, .troom-inlist, .ee-btn, .troom-layctl, .troom-wide-btn, .troom-oc)')]
        .map(R).filter(Boolean).sort((a, b) => b.r - a.r);
      const qs = R(m.querySelector(".troom-qsearch"));
      const gaps = [qs && icons[0] ? qs.l - icons[0].r : null, ...icons.slice(1).map((x, i) => icons[i].l - x.r)].map(v => v == null ? null : Math.round(v));
      return { badge: !!badge, onLogo: hit(badge, logo), onCode: hit(badge, code), gaps };
    });
    const gs = g.gaps.filter(v => v != null);
    say(g.badge && !g.onCode && gs.length >= 4 && Math.max(...gs) - Math.min(...gs) <= 2 && chips.every(c => c.bg === "rgba(0, 0, 0, 0)"),
      `${label}: ٤ج ‏D1028 الحالةُ لا تمسّ الرمز، والأيقوناتُ بلا مربّعات، والفسحاتُ متساويةٌ من البحث إلى آخر أيقونة`, JSON.stringify(g));
    /* ٤د ‏D1040 (المالك 2026-12-15: «ألغِ أيقونةَ الحالة بجانب الرمز أو أعطني تصميماً أفضل — الشكلُ الحاليُّ ليس احترافياً»): الحالةُ حلقةٌ
       رفيعةٌ تحيط بالشعار بلون حالتها (لا نقطةً بجانب الرمز)، والكبسولةُ بحشوةٍ واسعة (‏≥8px) في الصفّ السعوديّ */
    const b2 = await page.evaluate(() => {
      const m = document.querySelector('[data-role="troom-mhead"]');
      const R = e => e?.getBoundingClientRect();
      const ring = m.querySelector(".swh-badge .lq-sdot"), lg = R(m.querySelector(".swh-pill-logo > :not(.swh-badge)")), rr = R(ring), pill = m.querySelector(".swh-pill");
      const cs = ring && getComputedStyle(ring);
      return { encloses: !!(rr && lg && rr.left <= lg.left && rr.right >= lg.right && rr.top <= lg.top && rr.bottom >= lg.bottom),
        border: cs ? cs.borderTopWidth : null, radius: cs ? cs.borderTopLeftRadius : null, inner: ring ? [...ring.children].filter(c => getComputedStyle(c).display !== "none").length : null,
        pad: pill ? parseFloat(getComputedStyle(pill).paddingRight) : null, us: !!m.querySelector(".troom-oc") };
    });
    /* ٤و ‏D1046 (المالك 2026-12-15: «أضف مساحةً بين الرمز والسعر الذي أسفله نسبةُ التغيّر — ملاصقةٌ للرمز»): فسحةٌ ‎≥6px‎ بين الكبسولة وكتلة السعر */
    const sp = await page.evaluate(() => { const m = document.querySelector('[data-role="troom-mhead"]');
      const a = m.querySelector(".swh-pill, .troom-colink")?.getBoundingClientRect(), b = m.querySelector(".lq")?.getBoundingClientRect();
      return a && b ? Math.round((a.left >= b.right ? a.left - b.right : b.left - a.right) * 10) / 10 : null; });
    say(sp != null && sp >= 6 && sp <= 14, `${label}: ٤و ‏D1046 فسحةٌ بين الرمز والسعر (ونسبتُه تحته) — لا التصاق`, String(sp));
    say(b2.encloses && parseFloat(b2.border) >= 1 && b2.radius === "50%" && b2.inner === 0 && (b2.us || b2.pad >= 8),
      `${label}: ٤د ‏D1040 الحالةُ حلقةٌ رفيعةٌ تحيط بالشعار (لا نقطةً بجانب الرمز)، والكبسولةُ أوسع في الصفّ السعوديّ`, JSON.stringify(b2));
  }
  /* ٤ه ‏D1045 (المالك 2026-12-15: «أنت تعدّل على واجهة الجوال وتنسى الكمبيوتر»): في الكمبيوتر كالجوال — الحالةُ حلقةٌ تحيط بالشعار
     (لا نقطةَ بجانب الاسم)، والأيقوناتُ بلا صندوق بحبرٍ واحد */
  if (vp.width >= 768) {
    const dk = await page.evaluate(() => {
      const m = document.querySelector('[data-role="troom-mhead"]'), R = e => e?.getBoundingClientRect();
      const ring = m.querySelector(".troom-logo .swh-badge .lq-sdot"), lg = R(m.querySelector(".troom-logo > :not(.swh-badge)")), rr = R(ring), cs = ring && getComputedStyle(ring);
      const icons = [...m.querySelectorAll(":is(.troom-plus, .ee-btn, .troom-wide-btn, .troom-lay-btn, .troom-oc)")].filter(e => e.getBoundingClientRect().width > 0)
        .map(e => { const c = getComputedStyle(e); return [c.backgroundColor, c.borderTopColor === "rgba(0, 0, 0, 0)" || c.borderTopWidth === "0px" ? "-" : c.borderTopColor, c.color].join(" "); });
      return { encloses: !!(rr && lg && rr.left <= lg.left && rr.right >= lg.right && rr.top <= lg.top && rr.bottom >= lg.bottom), radius: cs?.borderTopLeftRadius,
        inner: ring ? [...ring.children].filter(c => getComputedStyle(c).display !== "none").length : null,
        loose: m.querySelectorAll(':scope .troom-ident > .troom-sdot').length, icons };
    });
    say(dk.encloses && dk.radius === "50%" && dk.inner === 0 && dk.loose === 0 && dk.icons.length >= 3 && new Set(dk.icons).size === 1 && /^rgba\(0, 0, 0, 0\) - /.test(dk.icons[0]),
      `${label}: ٤ه ‏D1045 الكمبيوترُ كالجوال: الحالةُ حلقةٌ تحيط بالشعار لا نقطةٌ بجانب الاسم، والأيقوناتُ بلا صندوق بحبرٍ واحد`, JSON.stringify(dk));
  }
  /* ٤ز ‏D1059 (المالك 2026-12-16: «أضف مسافةً منطقيةً بين أيقونة الرمز واسم الرمز»): بين حلقة الشعار والرمز فسحةٌ مرئيّة ‎≥6px‎ */
  const lg = await page.evaluate(() => {
    const m = document.querySelector('[data-role="troom-mhead"]');
    const ring = m.querySelector(".swh-pill-logo .swh-badge, .troom-logo .swh-badge")?.getBoundingClientRect();
    const code = m.querySelector(".swh-pill-code, .troom-code")?.getBoundingClientRect();
    return ring && code ? Math.round((ring.left >= code.right ? ring.left - code.right : code.left - ring.right) * 10) / 10 : null; });
  say(lg != null && lg >= 6 && lg <= 12, `${label}: ٤ز ‏D1059 بين حلقة الشعار واسم الرمز فسحةٌ مرئيّة`, String(lg));
  // ٤ب لا تراكبَ في الصفّ: الشعارُ والرمزُ والسعرُ والبحثُ و«+» والأيقوناتُ كلٌّ في مكانه (كان السعرُ يركب الرمزَ حين ضاق الصفّ)
  const ov = await page.evaluate(() => { const m = document.querySelector('[data-role="troom-mhead"]');
    const els = [...m.querySelectorAll('.troom-logo, .troom-code, .troom-sdot, .swh-pill, [data-role="lq-price"], .troom-qsearch .inline-search, .troom-plus, :scope > button, :scope > * > button.ee-btn, .troom-lay-btn, .troom-wide-btn')]
      .filter(e => e.getBoundingClientRect().width > 0).map(e => [e.className.toString().slice(0, 24) || e.dataset.role, e.getBoundingClientRect()]);
    const hits = []; for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) { const a = els[i][1], b = els[j][1];
      const pair = els[i][0] + " × " + els[j][0];
      if (/troom-logo/.test(pair) && /troom-sdot|swh-badge/.test(pair)) continue;   /* ‏D1045: الحلقةُ حول الشعار قصداً في الشاشتين */
      if (/swh-pill/.test(pair) && /troom-sdot|swh-badge/.test(pair)) continue;   /* ‏D1015: الشارةُ داخل الكبسولة قصداً */   /* ‏D1012: شارةُ الحالة على زاوية الشعار في الجوال قصداً */
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) hits.push(pair); }
    return hits; });
  say(ov.length === 0, `${label}: ٤ب لا تراكبَ في الصفّ — الرمزُ والسعرُ والبحثُ و«+» والأيقوناتُ كلٌّ في مكانه`, JSON.stringify(ov.slice(0, 4)));
  // ١ الشركةُ تفتح نافذتها
  await page.locator('[data-role="troom-mhead"] :is([data-role="troom-company"], [data-role="troom-dock-sym"])').click().catch(() => {}); await sleep(500);
  /* ‏D1015 (المالك 2026-12-11: «حركةُ الضغط على الشركة والتمرير حتى في وضع عدم التكبير»): في الجوال الكبسولةُ تفتح الأسطوانة، وصفحةُ الشركة سطرٌ فيها */
  const pill = await page.locator('[data-role="troom-mhead"] [data-role="troom-dock-sym"]').count();
  const pop = await page.locator('[data-role="troom-mhead"] [data-role="troom-wheel-pop"] .swh-item').count();
  if (pill) await page.locator('[data-role="troom-wheel-info"]').click().catch(() => {});
  await sleep(700);
  if (vp.width < 768) say(pill === 1 && pop >= 2, `${label}: ١أ ‏D1015 في الجوال غيرِ المكبَّر كبسولةُ الأسطوانة مكانَ الشعار والرمز — النقرُ يفتح الأسطوانة`, JSON.stringify({ pill, pop }));
  const opened = await page.locator(".stock-sheet").count();
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/d1004-sheet-${vp.width}-${theme}.png` }).catch(() => {});
  await page.keyboard.press("Escape").catch(() => {}); await sleep(600);
  const closed = await page.locator(".stock-sheet").count();
  const symAfter = await page.evaluate(() => localStorage.getItem("sp_room_symbol"));
  say(co && co.h >= 32 && opened === 1 && closed === 0 && symAfter === "1120.SR",
    `${label}: ١ الضغطُ على الشركة (≥32px) يفتح نافذتها فوق الغرفة، وتُغلق فيبقى الرسمُ على الشركة نفسِها`, JSON.stringify({ co, opened, closed, symAfter }));
  // ٢ البحثُ بعد السعر — ويُفتح المختارُ في الرسم بلا إضافة
  await page.locator('[data-role="troom-mhead"] [data-role="troom-qsearch"] .inline-search-btn').click().catch(() => {}); await sleep(400);
  const openW = await R('[data-role="troom-mhead"] [data-role="troom-qsearch"] .inline-search'), mh2 = await R('[data-role="troom-mhead"]'), px2 = await R('[data-role="troom-mhead"] [data-role="lq-price"]');
  // ٢ج ‏D1011 (المالك 2026-12-11: «عند فتح مربّع البحث مرّتين تتكبّر الشاشة… واجعل خلفيتَه ضبابيةً مكتومة»): سفاري يقرّب الصفحة عند التركيز على حقلٍ
  // خطُّه دون ‎16px‎ — فحقلُ البحث وكلُّ حقلٍ نصّيٍّ ظاهرٍ في الجوال ‎≥16px‎؛ والحقلُ المفتوحُ زجاجٌ مُعتِم (شفيفٌ مموَّهٌ مكتوم)
  const zoom = await page.evaluate(() => {
    const f = document.querySelector('[data-role="troom-mhead"] .inline-search[data-open="1"]'), i = f && f.querySelector("input"), cs = f && getComputedStyle(f);
    const bg = cs ? cs.backgroundColor : "", a = /rgba?\(([^)]+)\)/.exec(bg), alpha = a ? (a[1].split(",")[3] === undefined ? 1 : +a[1].split(",")[3]) : (/ \/ ([\d.]+)\)/.exec(bg) ? +/ \/ ([\d.]+)\)/.exec(bg)[1] : 1);
    const texts = [...document.querySelectorAll("input")].filter(e => !/^(checkbox|radio|range|color|file|hidden|button|submit)$/.test(e.type) && e.getBoundingClientRect().width > 0);
    return { fs: i ? parseFloat(getComputedStyle(i).fontSize) : 0, minAll: Math.min(...texts.map(e => parseFloat(getComputedStyle(e).fontSize))), n: texts.length,
      alpha, blur: cs ? (cs.backdropFilter || cs.webkitBackdropFilter || "") : "" };
  });
  if (vp.width < 768) say(zoom.fs >= 16 && zoom.minAll >= 16 && zoom.alpha < 1 && /blur\(/.test(zoom.blur),
    `${label}: ٢ج ‏D1011 لا تكبيرَ عند التركيز — حقلُ البحث وكلُّ حقلٍ نصّيٍّ ظاهرٍ ‎≥16px‎، والحقلُ المفتوحُ زجاجٌ مُعتِمٌ مموَّه`, JSON.stringify(zoom));
  else say(/blur\(/.test(zoom.blur) && zoom.alpha < 1, `${label}: ٢ج ‏D1011 الحقلُ المفتوحُ زجاجٌ مُعتِمٌ مموَّه`, JSON.stringify(zoom));
  const fadeOpen = await page.evaluate(() => { const FADE = () => { const m = document.querySelector('[data-role="troom-mhead"]'); if (!m) return null;
    const els = [...m.querySelectorAll(':scope > :not(.troom-ident), .troom-ident > :not(.troom-logo, .troom-colink, .swh-dock, .troom-code, .troom-nm, .troom-osub, .troom-qsearch)')];
    const code = m.querySelector('.troom-ident .troom-code, .troom-ident .swh-pill-code'), cs = e => getComputedStyle(e);
    return { n: els.length, hidden: els.every(e => cs(e).visibility === "hidden" && +cs(e).opacity === 0),
      shown: els.every(e => cs(e).visibility === "visible" && +cs(e).opacity === 1), ident: !!code && cs(code).visibility === "visible" && +cs(code).opacity === 1 }; }; return FADE(); });
  if (process.env.SHOTS) { await sleep(500); await page.locator('[data-role="troom-mhead"]').screenshot({ path: `${process.env.SHOTS}/d1004-search-${vp.width}-${theme}.png` }).catch(() => {}); }
  await page.locator('[data-role="troom-mhead"] .inline-search-input').fill("سابك").catch(() => {}); await sleep(700);
  await page.locator('[data-role="search-sa"][data-symbol="2010"], [data-role="search-sa"]').first().click().catch(() => {}); await sleep(900);
  const sym2 = await page.evaluate(() => localStorage.getItem("sp_room_symbol"));
  await sleep(300); const fadeBack = await page.evaluate(() => { const FADE = () => { const m = document.querySelector('[data-role="troom-mhead"]'); if (!m) return null;
    const els = [...m.querySelectorAll(':scope > :not(.troom-ident), .troom-ident > :not(.troom-logo, .troom-colink, .swh-dock, .troom-code, .troom-nm, .troom-osub, .troom-qsearch)')];
    const code = m.querySelector('.troom-ident .troom-code, .troom-ident .swh-pill-code'), cs = e => getComputedStyle(e);
    return { n: els.length, hidden: els.every(e => cs(e).visibility === "hidden" && +cs(e).opacity === 0),
      shown: els.every(e => cs(e).visibility === "visible" && +cs(e).opacity === 1), ident: !!code && cs(code).visibility === "visible" && +cs(code).opacity === 1 }; }; return FADE(); });
  // ٢ب ‏D1010 (المالك 2026-12-11: «عند تكبير البحث لا تضع خلفية — تتلاشى الخلفيةُ لحين إلغاء مربّع البحث»): ما خلف الحقل المفتوح يتلاشى كلُّه
  // إلا هويّةَ الشركة، ويعود حين يُغلق
  say(fadeOpen && fadeOpen.n >= 3 && fadeOpen.hidden && fadeOpen.ident && fadeBack && fadeBack.shown && fadeBack.ident,
    `${label}: ٢ب ‏D1010 البحثُ مفتوحاً: أزرارُ الصفّ والسعرُ يتلاشى (وتبقى هويّةُ الشركة)، ويعود كلُّه حين يُغلق`, JSON.stringify({ fadeOpen, fadeBack }));
  say(co && px && qs && co.l >= px.r - 2 && px.l >= qs.r - 2 && /^2010/.test(sym2 || "") && !adds.length
      && openW && openW.w >= 200 && openW.l >= 0 && openW.r <= vp.width && mh2 && mh && Math.abs(mh2.h - mh.h) <= 1 && px2 && Math.abs(px2.l - px.l) <= 1,
    `${label}: ٢ البحثُ بعد السعر مباشرةً، ويتّسع فوق الصفّ دون أن يدفعه، والمختارُ يُفتح في الرسم بلا طلبِ إضافةٍ لأيّ قائمة`,
    JSON.stringify({ co, px, qs, openW, sym2, adds, mh: [mh && mh.h, mh2 && mh2.h], pxMoved: px && px2 && px2.l - px.l }));
  /* ٥ ‏D1015: السحبُ العموديُّ على الكبسولة يبدّل الشركةَ في الجوال غيرِ المكبَّر كالتكبير */
  if (vp.width < 768) {
    const pb = await R('[data-role="troom-mhead"] [data-role="troom-dock-sym"]'), before = await page.evaluate(() => localStorage.getItem("sp_room_symbol"));
    if (pb) { const x = pb.l + pb.w / 2, y = pb.t + pb.h / 2, cdp = await ctx.newCDPSession(page);   /* لمسٌ حقيقيّ — سابك آخرُ القائمة فالسحبُ للأسفل يعيد ما قبلها */
      await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
      for (let k = 1; k <= 8; k++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: y + 32 * k / 8 }] }); await sleep(45); }
      await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); await sleep(1500); }
    const after = await page.evaluate(() => localStorage.getItem("sp_room_symbol"));
    say(!!pb && !!after && after !== before, `${label}: ٥ ‏D1015 السحبُ على الكبسولة يبدّل الشركة دون تكبير`, JSON.stringify({ before, after }));
  }
  say(over <= 1 && !errs.length, `${label}: ٣ الصفُّ بلا فيضٍ — بلا خطأ`, JSON.stringify({ over, errs }));
  await ctx.close();
}
await browser.close();
stop();
process.exit(fail);
