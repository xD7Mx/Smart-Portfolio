#!/usr/bin/env node
// حارسُ D950 — الويدجت يحدّث نفسَه بضغطة حين تصدر نسخةٌ جديدة.
// المالك (2026-12-05): «هل نستطيع جعل الويدجت بشكله الجديد بعد ضغط زرّ التحديث عندما يكون هناك تحديثٌ جديد؟».
// قِيس قبلها: السكربتُ في Scriptable نسخةٌ ثابتة — تغييرُ التصميم لا يصل الشاشة إلا بنسخه يدويّاً من الإعدادات.
//
//   ١ كلُّ بناءٍ ينشر القالبَ ونسختَه (‏/widget/template.txt · /widget/version.json) — والنسخةُ بصمةُ القالب لا رقمٌ يُكتب باليد
//   ٢ ويدجتٌ بنسخةٍ أقدم: سطرُ «تحديثٌ جديد للويدجت — اضغط للتحديث» برابط تشغيله في Scriptable، والصغيرُ رابطُه كلُّه؛ والنسخةُ نفسُها
//     أو خادمٌ لا يردّ ⇒ لا سطر، والويدجتُ يُرسم كما كان
//   ٣ الضغطة: السكربتُ يكتب فوق نفسه **ما ينسخه المستخدمُ من الإعدادات حرفاً بحرف** — بعنوانه وقسمه (العضو: ‎tab=saqr‎) — والرمزُ لا يُمسّ،
//     ورسالةٌ «تم تحديث الويدجت»؛ وقالبٌ تالفٌ لا يُكتب («تعذّر التحديث»)، ونسخةٌ حاضرةٌ «الويدجت محدَّث» بلا كتابة
//   ٤ السكربتُ المحدَّث يعمل: يرسم الملخّصَ بلا خطأ
//
//   node scripts/audit/widget_update_d950.mjs
import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { createRequire } from "node:module";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const FRONT = join(ROOT, "frontend");
const require = createRequire(join(FRONT, "package.json"));
const esbuild = require("esbuild");
let bad = 0;
const say = (ok, label, det = "") => { if (!ok) bad = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${det ? " — " + det : ""}`); };

const src = readFileSync(join(FRONT, "src", "lib", "widgetScript.ts"), "utf8");
const js = esbuild.transformSync(src, { loader: "ts", format: "cjs" }).code;
const mod = { exports: {} };
new Function("module", "exports", js)(mod, mod.exports);
const { WIDGET_TEMPLATE, WIDGET_VERSION, widgetScript } = mod.exports;

// ١
const vc = readFileSync(join(FRONT, "vite.config.ts"), "utf8");
const built = join(FRONT, "build", "widget");
const builtOk = !existsSync(built) || (readFileSync(join(built, "template.txt"), "utf8") === WIDGET_TEMPLATE
  && JSON.parse(readFileSync(join(built, "version.json"), "utf8")).v === WIDGET_VERSION);
say(typeof WIDGET_TEMPLATE === "string" && /^[0-9a-f]{8}$/.test(WIDGET_VERSION || "") && vc.includes('fileName: "widget/template.txt"')
    && vc.includes('fileName: "widget/version.json"') && vc.includes("widgetUpdate") && builtOk,
    "١ كلُّ بناءٍ ينشر القالبَ ونسختَه، والنسخةُ بصمةُ القالب", `النسخة ${WIDGET_VERSION} · البناء ${existsSync(built) ? "مطابق" : "لم يُبنَ — يُكتفى بالإعداد"}`);

// المحاكي
class WText { constructor(t) { this.text = t; } rightAlignText() {} leftAlignText() {} centerAlignText() {} }
class WStack {
  constructor() { this.items = []; }
  addText(t) { const x = new WText(t); this.items.push(x); return x; }
  addStack() { const s = new WStack(); this.items.push(s); return s; }
  addSpacer() {} addImage() { return {}; } layoutHorizontally() {} layoutVertically() {}
  centerAlignContent() {} topAlignContent() {} bottomAlignContent() {} setPadding() {}
}
const all = (s, out = []) => { for (const it of s?.items || []) { out.push(it); if (it.items) all(it, out); } return out; };
const ORIGIN = "https://example.test", API = ORIGIN + "/api/v1", NAME = "المحفظة الذكية", PATH = "/docs/" + NAME + ".js", KEY = "smart_portfolio_widget_token";
const DATA = { at: "2026-12-05T10:00:00+00:00", portfolio: "الرئيسية", currency: "SAR", wealth: 10500, market_value: 5750, cash: 4750, net_profit: 500,
               return_pct: 9.5, day_change: -34, day_change_pct: -0.59, holdings: [], movers: [], count: 0, tasi: { price: 11500, change_pct: 0.5 } };

async function run(script, o) {
  const env = { alerts: [], files: { ...(o.files || {}) }, keychain: { [KEY]: "spw_tok" }, widget: null, reqs: [] };
  class Color { constructor(h) { this.h = h; } static dynamic(l) { return l; } }
  const mk = () => s => ({ s });
  const Font = { systemFont: mk(), boldSystemFont: mk(), semiboldSystemFont: mk(), mediumSystemFont: mk() };
  class ListWidget extends WStack { async presentSmall() { env.widget = this; } async presentMedium() { env.widget = this; } async presentLarge() { env.widget = this; } }
  class Size { constructor(w, h) { this.w = w; this.h = h; } }
  class DateFormatter { string(d) { return new Date(d).toISOString().slice(11, 16); } }
  class Alert { constructor() { env.alerts.push(this); } addAction() {} addCancelAction() {} addSecureTextField() {} async present() { return 0; } textFieldValue() { return ""; } }
  class Request {
    constructor(url) { this.url = url; this.headers = {}; env.reqs.push(url); }
    _r() { const r = o.server(this.url); this.response = { statusCode: r.status || 200 }; if (r.throw) throw new Error(r.throw); return r.body; }
    async loadJSON() { return this._r(); }
    async loadString() { return this._r(); }
    async loadImage() { throw new Error("no image"); }
  }
  const fm = { documentsDirectory: () => "/docs", joinPath: (a, b) => a + "/" + b, fileExists: p => p in env.files, readString: p => env.files[p],
               writeString: (p, s) => { env.files[p] = s; }, isDirectory: () => false, createDirectory: () => {}, writeImage: () => {}, readImage: () => null };
  const ctx = vm.createContext({
    Color, Font, ListWidget, Size, DateFormatter, Alert, Request, Image: { fromData: () => null }, Data: {},
    Keychain: { contains: k => k in env.keychain, get: k => env.keychain[k], set: (k, v) => { env.keychain[k] = v; } },
    FileManager: { local: () => fm, iCloud: () => fm }, module: { filename: PATH },
    config: { runsInWidget: !!o.inWidget, widgetFamily: o.family || "medium" }, args: { widgetParameter: null, queryParameters: o.query || {} },
    Script: { setWidget: w => { env.widget = w; }, complete: () => {}, name: () => NAME }, console: { log() {}, error() {}, warn() {} },
  });
  try { await vm.runInContext("(async () => {\n" + script + "\n})()", ctx, { timeout: 5000 }); } catch (e) { env.error = String(e).split("\n")[0]; }
  return env;
}
const server = (ver, tpl) => url => url.includes("/widget/version.json") ? (ver === "throw" ? { throw: "offline" } : { body: { v: ver } })
  : url.includes("/widget/template.txt") ? { body: tpl ?? WIDGET_TEMPLATE } : { body: { success: true, data: DATA } };
const current = widgetScript(ORIGIN, "/api/v1", { room: "/watchlist?tab=saqr" });
const old = current.replace(JSON.stringify(WIDGET_VERSION), JSON.stringify("00000000"));
const link = "scriptable:///run/" + encodeURIComponent(NAME) + "?update=1";
const bar = env => all(env.widget).find(x => x.url === link && x.items?.some(t => t.text?.includes("تحديثٌ جديد للويدجت")));

// ٢
const m1 = await run(old, { inWidget: true, family: "medium", server: server(WIDGET_VERSION) });
const s1 = await run(old, { inWidget: true, family: "small", server: server(WIDGET_VERSION) });
const m2 = await run(current, { inWidget: true, family: "medium", server: server(WIDGET_VERSION) });
const m3 = await run(old, { inWidget: true, family: "medium", server: server("throw") });
const drew = e => !e.error && all(e.widget).some(x => x.text && x.text.includes("10,500"));
say(!!bar(m1) && drew(m1) && !!bar(s1) && s1.widget?.url === link && !bar(m2) && drew(m2) && !bar(m3) && drew(m3),
    "٢ نسخةٌ أقدم ⇒ سطرُ التحديث برابط تشغيله (والصغيرُ رابطُه كلُّه)؛ ونسخةٌ حاضرةٌ أو خادمٌ لا يردّ ⇒ لا سطر والرسمُ كما كان",
    JSON.stringify({ old: !!bar(m1), small: s1.widget?.url === link, same: !!bar(m2), offline: !!bar(m3), err: m1.error || m3.error || null }));

// ٣
const u1 = await run(old, { query: { update: "1" }, server: server(WIDGET_VERSION), files: { [PATH]: old } });
const u2 = await run(old, { query: { update: "1" }, server: server(WIDGET_VERSION, "<html>not found</html>"), files: { [PATH]: old } });
const u3 = await run(current, { query: { update: "1" }, server: server(WIDGET_VERSION), files: { [PATH]: current } });
say(u1.files[PATH] === current && u1.keychain[KEY] === "spw_tok" && u1.alerts[0]?.title === "تم تحديث الويدجت"
    && u2.files[PATH] === old && u2.alerts[0]?.title === "تعذّر التحديث" && u3.files[PATH] === current && u3.alerts[0]?.title === "الويدجت محدَّث",
    "٣ الضغطةُ تكتب فوق السكربت ما يُنسخ من الإعدادات حرفاً بحرف (بعنوانه وقسمه) والرمزُ باقٍ؛ والتالفُ لا يُكتب، والحاضرُ لا يُعاد",
    JSON.stringify({ same: u1.files[PATH] === current, alert: u1.alerts[0]?.title, broken: u2.alerts[0]?.title, fresh: u3.alerts[0]?.title, err: u1.error || null }));

// ٤
const r4 = await run(u1.files[PATH], { inWidget: true, family: "large", server: server(WIDGET_VERSION) });
say(drew(r4) && !bar(r4) && u1.files[PATH].includes('"/watchlist?tab=saqr"'), "٤ السكربتُ المحدَّث يعمل ويرسم الملخّص، وقسمُ العضو باقٍ", r4.error || "");
console.log("\nالنتيجة: " + (bad ? "عطب ✖" : "نظيف ✔"));
process.exit(bad);
