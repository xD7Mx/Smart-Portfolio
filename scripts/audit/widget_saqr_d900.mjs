// ─────────────────────────────────────────────────────────────────────────
// D900 — المالك (2026-12-03): «ضع زرّاً في الويدجت لصقر أيضاً — الويدجت سكريبتبل لا يدعم الآيفون: ظهر لي بالنصّ عندما استخدمته».
// سكربتُ Scriptable نفسُه (من ‏widgetScript.ts كما يُنسخ) في محاكيه، ثمّ بطاقةُ الويدجت في المتصفّح:
//   ١ الملخّصُ المتوسّطُ والكبير: زرُّ «صقر» واحدٌ يفتح مكتبَه (‏/watchlist?tab=lab) في سطر الثروة — فلا يزيد الويدجتَ طولاً —
//      وبقيّةُ الويدجت تفتح المحفظةَ كما كانت.
//   ٢ القائمةُ المتوسّطةُ والكبيرة: الزرُّ في رأسها، وصفوفُها كما كانت (ثلاثةٌ وثمانية) وتفتح القائمة.
//   ٣ الصغيرُ وشاشةُ القفل هدفٌ واحدٌ في iOS: لا زرّ.
//   ٤ الزرُّ من رموز التطبيق (‏--field · --hairline · --brand-ink)، وكلمتُه على أرضيّته ≥ 4.5:1 في المظهرين، وخطُّه ≥ 11.
//   ٥ كلُّ رسالةٍ تذكر الخادمَ الذي يقرؤه السكربت، و«تعذّر التحديث» تدلّ على نسخه من جديد.
//   ٦ خطأٌ غيرُ متوقَّع رسالةٌ عربيةٌ بالخادم — لا نصُّ Scriptable الأحمرُ بالإنجليزية — في الشاشة الرئيسية وشاشة القفل وداخل التطبيق.
//   ٧ البطاقة: «تعديل الويدجت ← Script» صريحة، والنسخُ الجديد يحلّ محلَّ القديم، والوصفُ يذكر الزرّ؛ و«لم يتّصل الويدجت بهذا الخادم
//      منذ …» حين يسكت الويدجت نصفَ يوم — لا قبله ولا لرمزٍ لم يُستعمل — يميناً بخطٍّ ≥ 9.5 وتباينٍ ≥ 4.5:1 في المظهرين، بحركةٍ لا قفزة.
//    node scripts/audit/widget_saqr_d900.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import vm from "node:vm";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const ts = readFileSync(join(FRONT, "src/lib/widgetScript.ts"), "utf8");
const m = /const SCRIPT = String\.raw`([\s\S]*?)`;\n/.exec(ts);
if (!m) { say(false, "٠ السكربتُ لم يُستخرج من widgetScript.ts"); process.exit(1); }
const ORIGIN = "https://app.example", HOST = "app.example";
const script = m[1].replace("__ORIGIN__", JSON.stringify(ORIGIN)).replace("__API__", JSON.stringify(ORIGIN + "/api/v1"))
  .replace("__ROOM__", JSON.stringify("/watchlist?tab=lab")).replace("__VERSION__", JSON.stringify("test")).replace("__LABEL__", JSON.stringify("test"));   // ‏D942 · D950 · D951: كما يملؤها widgetScript
const SAQR = ORIGIN + "/watchlist?tab=lab";
const TOKEN = "spw_" + "y".repeat(43), KEY = "smart_portfolio_widget_token";

// ═══ المحاكي ═══
const lum = hex => {
  const n = parseInt(String(hex).replace("#", ""), 16);
  const c = [n >> 16 & 255, n >> 8 & 255, n & 255].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
};
const cr = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
class WText { constructor(t) { this.text = String(t); this.align = "natural"; } rightAlignText() { this.align = "right"; } leftAlignText() { this.align = "left"; } centerAlignText() { this.align = "center"; } }
class WImage { constructor(img) { this.image = img; } }
class WStack {
  constructor() { this.items = []; this.dir = "v"; }
  addText(t) { const x = new WText(t); this.items.push(x); return x; }
  addStack() { const s = new WStack(); s.parent = this; this.items.push(s); return s; }
  addSpacer(n) { this.items.push({ spacer: n ?? null }); }
  addImage(img) { const i = new WImage(img); this.items.push(i); return i; }
  layoutHorizontally() { this.dir = "h"; } layoutVertically() { this.dir = "v"; }
  centerAlignContent() {} topAlignContent() {} bottomAlignContent() {} setPadding(...p) { this.padding = p; }
}
const texts = (s, out = []) => { for (const it of s?.items || []) { if (it instanceof WText) out.push(it); else if (it.items) texts(it, out); } return out; };
const stacks = (s, out = []) => { for (const it of s?.items || []) if (it instanceof WStack) { out.push(it); stacks(it, out); } return out; };
const links = w => stacks(w).filter(s => s.url);
const words = s => texts(s).map(t => t.text);

async function run(o) {
  const env = { req: [], files: o.files || {}, kc: o.noToken ? {} : { [KEY]: TOKEN }, widget: null, done: false, err: null };
  class Color { constructor(h) { this.light = h; this.dark = h; } static dynamic(l, d) { const c = new Color(l.light); c.dark = d.light; return c; } }
  const mk = w => s => ({ size: s, w });
  class ListWidget extends WStack {
    async presentSmall() { env.widget = this; } async presentMedium() { env.widget = this; } async presentLarge() { env.widget = this; }
  }
  class Request {
    constructor(url) { this.url = url; this.headers = {}; }
    async loadJSON() { env.req.push(this); const r = o.server(this); this.response = { statusCode: r.status }; if (r.throw) throw new Error(r.throw); return r.body; }
    async loadImage() { return { img: this.url }; }
  }
  const FileManager = { local: () => ({
    documentsDirectory: () => "/docs", joinPath: (a, b) => a + "/" + b, fileExists: p => p in env.files, createDirectory: () => {},
    readString: p => env.files[p], writeString: (p, s) => { env.files[p] = s; }, writeImage: (p, i) => { env.files[p] = i; }, readImage: p => env.files[p],
    modificationDate: () => new Date() }) };
  const ctx = vm.createContext({
    Color, Font: { systemFont: mk("r"), boldSystemFont: mk("b"), semiboldSystemFont: mk("sb"), mediumSystemFont: mk("m") }, ListWidget,
    Size: class { constructor(w, h) { this.w = w; this.h = h; } },
    DateFormatter: class { string(d) { return new Date(d).toISOString().slice(11, 16); } }, Request, FileManager,
    Keychain: { contains: k => k in env.kc, get: k => env.kc[k], set: (k, v) => { env.kc[k] = v; } },
    Alert: class { addSecureTextField() {} addAction() {} addCancelAction() {} async present() { return -1; } textFieldValue() { return ""; } },
    config: { runsInWidget: o.inWidget !== false, widgetFamily: o.family }, args: { widgetParameter: o.param ?? null },
    Script: { setWidget: w => { env.widget = w; }, complete: () => { env.done = true; } }, console: { log: () => {}, error: () => {} }, Promise,
  });
  try { await vm.runInContext("(async () => {\n" + script + "\n})()", ctx, { timeout: 5000 }); } catch (e) { env.err = String(e).split("\n")[0]; }
  return env;
}

const HOLD = [["1120", "الراجحي", -2, 3000], ["2222", "أرامكو", 1, 2750], ["7010", "اس تي سي", 0.4, 900], ["2010", "سابك", -0.8, 800],
              ["1180", "الأهلي", 0.2, 700], ["2280", "المراعي", -0.1, 600], ["4190", "جرير", 1.5, 500]]
  .map(([symbol, name, change_pct, value]) => ({ symbol, name, change_pct, value }));
const SUM = { at: "2026-12-03T10:05:00+00:00", portfolio: "المحفظة الرئيسية", currency: "SAR", wealth: 10500, net_profit: 500, return_pct: 9.52,
              day_change: -34, day_change_pct: -0.59, holdings: HOLD, tasi: { price: 11500, change_pct: 0.5 } };
const ITEMS = Array.from({ length: 17 }, (_, i) => ({ symbol: String(1100 + i), name: "شركة " + (i + 1), price: 10 + i, change: i % 2 ? 0.1 : -0.1,
                                                     logo: "/market/logo/" + (1100 + i) + ".SR" }));
const LIST = { at: "2026-12-03T10:05:00+00:00", list: "محفظتي", items: ITEMS };
const ok = d => () => ({ status: 200, body: { success: true, data: d } });

// ١ الملخّص
for (const fam of ["medium", "large"]) {
  const e = await run({ family: fam, server: ok(SUM) });
  const L = links(e.widget), b = L[0], row = b?.parent;
  const rowWords = row ? words(row) : [];
  say(!e.err && L.length === 1 && b.url === SAQR && words(b).join() === "صقر" && row?.dir === "h" && rowWords.includes("10,500")
      && (e.widget?.items || []).includes(row) && b.size?.h === 28 && e.widget?.url === `${ORIGIN}/portfolio`,
      `١ الملخّصُ ${fam === "medium" ? "المتوسّط" : "الكبير"}: زرُّ «صقر» واحدٌ يفتح مكتبَه في سطر الثروة (ارتفاعُه 28 دون سطر رقمٍ بخطّ 26)، وبقيّةُ الويدجت تفتح المحفظة`,
      e.err || JSON.stringify({ n: L.length, url: b?.url, h: b?.size?.h, row: rowWords, w: e.widget?.url }));
}

// ٢ القائمة
for (const [fam, nrows] of [["medium", 3], ["large", 8]]) {
  const e = await run({ family: fam, param: "list", server: ok(LIST) });
  const L = links(e.widget), b = L[0], head = (e.widget?.items || []).find(x => x instanceof WStack);
  const rows = (e.widget?.items || []).filter(x => x instanceof WStack && x.dir === "h" && x.items.filter(y => y instanceof WStack).length === 2);
  say(!e.err && L.length === 1 && b.url === SAQR && b.parent === head && words(head).includes("محفظتي") && rows.length === nrows
      && b.size?.h === 20 && e.widget?.url === `${ORIGIN}/watchlist`,
      `٢ القائمةُ ${fam === "medium" ? "المتوسّطة" : "الكبيرة"}: الزرُّ في رأسها، وصفوفُها ${nrows} كما كانت وتفتح القائمة`,
      e.err || JSON.stringify({ n: L.length, h: b?.size?.h, rows: rows.length, head: head ? words(head) : null }));
}

// ٣ هدفٌ واحد: الصغيرُ وشاشةُ القفل
const single = [];
for (const [fam, param] of [["small", null], ["small", "list"], ["accessoryRectangular", null], ["accessoryInline", null], ["accessoryCircular", null],
                            ["accessoryRectangular", "list"]]) {
  const e = await run({ family: fam, param, server: param ? ok(LIST) : ok(SUM) });
  single.push(`${fam}${param ? "·list" : ""}:${e.err ? "خطأ" : links(e.widget).length}`);
}
say(single.every(s => s.endsWith(":0")), "٣ الصغيرُ وشاشةُ القفل هدفٌ واحدٌ في iOS: لا زرّ", single.join(" · "));

// ٤ الألوان من رموز التطبيق
const g = readFileSync(join(FRONT, "src/styles/globals.css"), "utf8");
const tok = name => [...g.matchAll(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})`, "g"))].map(x => x[1].toLowerCase());
{
  const e = await run({ family: "medium", server: ok(SUM) });
  const b = links(e.widget)[0], t = b ? texts(b)[0] : null;
  const lo = c => String(c || "").toLowerCase();
  const fromTok = b && t && tok("field").includes(lo(b.backgroundColor?.light)) && tok("field").includes(lo(b.backgroundColor?.dark))
    && tok("hairline").includes(lo(b.borderColor?.light)) && tok("hairline").includes(lo(b.borderColor?.dark)) && b.borderWidth === 1
    && tok("brand-ink").includes(lo(t.textColor?.light)) && tok("brand-ink").includes(lo(t.textColor?.dark))
    && b.backgroundColor.light !== b.backgroundColor.dark;
  const cl = t ? cr(t.textColor.light, b.backgroundColor.light) : 0, cd = t ? cr(t.textColor.dark, b.backgroundColor.dark) : 0;
  say(fromTok && cl >= 4.5 && cd >= 4.5 && (t.font?.size ?? 0) >= 11 && b.cornerRadius === 14,
      "٤ الزرُّ من رموز التطبيق (‏--field · --hairline · --brand-ink)، وكلمتُه على أرضيّته ≥ 4.5:1 في المظهرين، وخطُّه ≥ 11، وحوافُّه مستديرة",
      `فاتح ${cl.toFixed(2)} · داكن ${cd.toFixed(2)} · خطّ ${t?.font?.size}`);
}

// ٥ الرسائلُ تذكر الخادم
const hostLine = e => words(e.widget).includes("الخادم: " + HOST);
const noTok = await run({ family: "medium", noToken: true, server: ok(SUM) });
const bad = await run({ family: "medium", server: () => ({ status: 401, body: {} }) });
const off = await run({ family: "small", server: () => ({ status: 0, throw: "offline" }) });
const offW = words(off.widget).join(" | ");
say(hostLine(noTok) && hostLine(bad) && hostLine(off) && words(noTok.widget).includes("رمزُ الويدجت غيرُ مُدخَل") && words(bad.widget).includes("الرمزُ غيرُ صالح")
    && offW.includes("تعذّر التحديث") && offW.includes("فانسخ السكربت") && !offW.includes("سيُعاد المحاولة") && off.widget?.url === `${ORIGIN}/settings`,
    "٥ كلُّ رسالةٍ تذكر الخادمَ الذي يقرؤه السكربت، و«تعذّر التحديث» تدلّ على نسخه من جديد — وتفتح الإعدادات", offW);

// ٦ خطأٌ غيرُ متوقَّع: رسالةٌ عربيةٌ بالخادم
const boom = () => ({ status: 200, body: { success: true, data: new Proxy({}, { get() { throw new Error("boom"); } }) } });
const b1 = await run({ family: "medium", server: boom }), b2 = await run({ family: "accessoryRectangular", server: boom });
const b3 = await run({ family: "large", param: "list", server: boom }), b4 = await run({ family: "medium", inWidget: false, server: boom });
const shown = e => !e.err && e.done && words(e.widget).includes("تعذّر العرض");
say(shown(b1) && shown(b2) && shown(b3) && shown(b4) && hostLine(b1) && hostLine(b3) && words(b1.widget).some(x => x.includes("boom")),
    "٦ خطأٌ غيرُ متوقَّع رسالةٌ عربيةٌ «تعذّر العرض» بالخادم وسببِه — لا نصُّ Scriptable الأحمر — في الشاشة الرئيسية والقفل والقائمة وداخل التطبيق",
    [b1, b2, b3, b4].map(e => e.err || words(e.widget).slice(0, 3).join("/")).join(" ‖ "));

// ٧ البطاقة
const card = readFileSync(join(FRONT, "src/components/settings/WidgetCard.tsx"), "utf8");
const stepsSrc = card.slice(card.indexOf('data-role="widget-steps"'), card.indexOf("</ol>", card.indexOf('data-role="widget-steps"')));
const li = [...stepsSrc.matchAll(/<li>([\s\S]*?)<\/li>/g)].map(x => x[1].replace(/<[^>]+>/g, ""));
say(li.length === 5 && /تعديل الويدجت/.test(li[3]) && /Script/.test(li[3]) && /المحفظة الذكية/.test(li[3]) && /بالإنجليزية/.test(li[3])
    && /مكان/.test(li[1]) && /صقر/.test(card.slice(card.indexOf("<h2"), card.indexOf("</p>", card.indexOf("<h2")))),
    "٧ الخطواتُ خمسٌ كما كانت: «تعديل الويدجت ← Script ← المحفظة الذكية» صريحة (قبلها نصٌّ بالإنجليزية)، والنسخُ الجديد مكانَ القديم، والوصفُ يذكر زرَّ صقر",
    li.map(s => s.slice(0, 40)).join(" ‖ "));

const PORT = 5394;
const URL0 = `http://localhost:${PORT}`;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر فحصُ المتصفّح: المتصفّحُ أو playwright غيرُ متاح."); console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔"); process.exit(fail); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`${URL0}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(fail); }

const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const browser = await chromium.launch({ executablePath: CHROME });
const ago = h => (h == null ? null : new Date(Date.now() - h * 3600e3).toISOString());
const res = {};
for (const [k, usedH] of [["stale", 49], ["fresh", 0.1], ["never", null], ["edge", 11]]) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 160)));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { /* */ } });
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/widget/token") return r.fulfill(body({ active: true, hint: "x9Qz", created: ago(240), used: ago(usedH) }));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    if (p.includes("project-start")) return r.fulfill(body({ start: "2024-03-15" }));
    return r.fulfill(body([]));
  });
  await page.goto(`${URL0}/settings`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(1500);
  await page.locator("nav button[aria-pressed]", { hasText: "ويدجت الآيفون" }).first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(900);
  const out = { n: await page.locator('[data-role="widget-quiet"]').count(), errs };
  if (out.n) {
    out.text = (await page.locator('[data-role="widget-quiet"]').innerText()).trim();
    for (const theme of ["light", "dark"]) {
      await page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
      await page.waitForTimeout(250);
      out[theme] = await page.evaluate(() => {
        const el = document.querySelector('[data-role="widget-quiet"]');
        const parse = s => { const v = s.match(/rgba?\(([^)]+)\)/); if (v) { const a = v[1].split(/[,\s/]+/).filter(Boolean).map(Number); return [a[0], a[1], a[2], a.length > 3 ? a[3] : 1]; }
                             const w = s.match(/color\(srgb ([^)]+)\)/); if (w) { const a = w[1].split(/[\s/]+/).filter(Boolean).map(Number); return [a[0] * 255, a[1] * 255, a[2] * 255, a.length > 3 ? a[3] : 1]; }
                             return [0, 0, 0, 0]; };
        const L = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
        const layers = []; let base = null;
        for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c[3] > 0) { if (c[3] >= 0.999) { base = c.slice(0, 3); break; } layers.push(c); } }
        if (!base) { const b = parse(getComputedStyle(document.body).backgroundColor); base = b[3] > 0 ? b.slice(0, 3) : [255, 255, 255]; }
        for (let i = layers.length - 1; i >= 0; i--) { const [r, g, b, a] = layers[i]; base = [r * a + base[0] * (1 - a), g * a + base[1] * (1 - a), b * a + base[2] * (1 - a)]; }
        const cs = getComputedStyle(el), fg = parse(cs.color);
        const mix = [0, 1, 2].map(i => fg[i] * fg[3] + base[i] * (1 - fg[3]));
        const [x, y] = [L(mix), L(base)].sort((p, q) => q - p);
        return { cr: +((x + 0.05) / (y + 0.05)).toFixed(2), fs: parseFloat(cs.fontSize), dir: cs.direction, ta: cs.textAlign, anim: cs.animationName };
      });
    }
  }
  res[k] = out;
  await ctx.close();
}
await browser.close();
stop();
const s = res.stale || {};
say(s.n === 1 && /لم يتّصل الويدجت بهذا الخادم منذ يومين/.test(s.text || "") && /انسخ السكربت من جديد/.test(s.text || "")
    && [s.light, s.dark].every(x => x && x.cr >= 4.5 && x.fs >= 9.5 && x.dir === "rtl" && (x.ta === "start" || x.ta === "right"))
    && s.light?.anim && s.light.anim !== "none",
    "٧ب ويدجتٌ سكت نصفَ يوم: «لم يتّصل الويدجت بهذا الخادم منذ …» ودليلُ النسخ — يميناً بخطٍّ ≥ 9.5 وتباينٍ ≥ 4.5:1 في المظهرين، بحركة",
    JSON.stringify({ t: (s.text || "").slice(0, 60), light: s.light, dark: s.dark }));
say(res.fresh?.n === 0 && res.never?.n === 0 && res.edge?.n === 0,
    "٧ج ولا تنبيهَ لويدجتٍ يتحدّث (قبل نصف يوم) ولا لرمزٍ لم يُستعمل بعد", JSON.stringify({ fresh: res.fresh?.n, never: res.never?.n, edge: res.edge?.n }));
const allErrs = Object.values(res).flatMap(r => r.errs || []);
say(allErrs.length === 0, "٧د لا خطأ في الصفحة", allErrs[0] || "");

console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
