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
//   ‏D951 («احترافيةٌ عالية»): الشارةُ «تحديث متاح» في الرأس محلَّ الوقت، ونافذةُ «تحديث الويدجت» بالإصدار وما الجديد و«تحديث الآن» · «لاحقاً»،
//   والويدجتُ يرسل إصدارَه مع كلّ طلبٍ فتعرض الإعداداتُ «محدَّث» أو «يتوفّر» أو «انسخ مرّةً أخيرة»
//   ٥ الخادمُ يحفظ إصدارَ ما على الجوّال ويعيده في حال الرمز، والإعداداتُ تعرض حالاتِه الثلاث
//
//   ‏D952 (المالك: «تمنّيتُ لو أنّ التحديثَ حقيقيٌّ يظهر على آيفوني بلا هذا التعب، مباشرةً وتلقائياً مثل التطبيقات الأصلية»):
//   ٦ تحديثُ الويدجت نفسُه يكتب الإصدارَ الأحدث فوق السكربت صامتاً — بلا نافذةٍ ولا شارة — ويطلب تحديثاً بعد دقيقة؛ وإن تعذّرت الكتابةُ
//     فالشارةُ وحدها والسكربتُ كما هو؛ وأوّلُ ظهورٍ للجديد يقول «حُدِّث إلى الإصدار …» ثمّ يعود الوقت
//
//   node scripts/audit/widget_update_d950.mjs
import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { spawnSync } from "node:child_process";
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
const { WIDGET_TEMPLATE, WIDGET_VERSION, WIDGET_RELEASE, widgetScript } = mod.exports;
const REL = { v: WIDGET_VERSION, ...WIDGET_RELEASE };

// ١
const vc = readFileSync(join(FRONT, "vite.config.ts"), "utf8");
const built = join(FRONT, "build", "widget");
const builtOk = !existsSync(built) || (readFileSync(join(built, "template.txt"), "utf8") === WIDGET_TEMPLATE
  && JSON.parse(readFileSync(join(built, "version.json"), "utf8")).v === WIDGET_VERSION
  && JSON.parse(readFileSync(join(built, "version.json"), "utf8")).label === WIDGET_RELEASE.label);
say(typeof WIDGET_TEMPLATE === "string" && /^[0-9a-f]{8}$/.test(WIDGET_VERSION || "") && /^\d{4}\.\d{2}\.\d{2}$/.test(WIDGET_RELEASE?.label || "")
    && (WIDGET_RELEASE?.notes || []).length > 0 && vc.includes("...WIDGET_RELEASE") && vc.includes('fileName: "widget/template.txt"')
    && vc.includes('fileName: "widget/version.json"') && vc.includes("widgetUpdate") && builtOk,
    "١ كلُّ بناءٍ ينشر القالبَ ونسختَه، والنسخةُ بصمةُ القالب", `النسخة ${WIDGET_VERSION} · البناء ${!existsSync(built) ? "لم يُبنَ — يُكتفى بالإعداد" : builtOk ? "مطابق" : "أقدمُ من المصدر — أعد البناء"}`);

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
  const env = { alerts: [], files: { ...(o.files || {}) }, keychain: { [KEY]: "spw_tok" }, widget: null, reqs: [], heads: [], opened: [] };
  class Color { constructor(h) { this.h = h; } static dynamic(l) { return l; } }
  const mk = () => s => ({ s });
  const Font = { systemFont: mk(), boldSystemFont: mk(), semiboldSystemFont: mk(), mediumSystemFont: mk() };
  class ListWidget extends WStack { async presentSmall() { env.widget = this; } async presentMedium() { env.widget = this; } async presentLarge() { env.widget = this; } }
  class Size { constructor(w, h) { this.w = w; this.h = h; } }
  class DateFormatter { string(d) { return new Date(d).toISOString().slice(11, 16); } }
  class Alert {
    constructor() { this.actions = []; env.alerts.push(this); }
    addAction(a) { this.actions.push(a); } addCancelAction(a) { this.cancel = a; } addSecureTextField() {}
    async present() { return o.cancel && this.cancel ? -1 : 0; } textFieldValue() { return ""; }
  }
  class Request {
    constructor(url) { this.url = url; this.headers = {}; env.reqs.push(url); }
    _r() { env.heads.push(this.headers); const r = o.server(this.url); this.response = { statusCode: r.status || 200 }; if (r.throw) throw new Error(r.throw); return r.body; }
    async loadJSON() { return this._r(); }
    async loadString() { return this._r(); }
    async loadImage() { throw new Error("no image"); }
  }
  const fm = { documentsDirectory: () => "/docs", joinPath: (a, b) => a + "/" + b, fileExists: p => p in env.files, readString: p => env.files[p],
               writeString: (p, s) => { if (o.readonly && p === PATH) throw new Error("read-only"); env.files[p] = s; }, isDirectory: () => false, createDirectory: () => {}, writeImage: () => {}, readImage: () => null };
  const ctx = vm.createContext({
    Color, Font, ListWidget, Size, DateFormatter, Alert, Request, Image: { fromData: () => null }, Data: {},
    Safari: { open: u => env.opened.push(u) }, SFSymbol: { named: () => ({ image: {} }) },
    Keychain: { contains: k => k in env.keychain, get: k => env.keychain[k], set: (k, v) => { env.keychain[k] = v; } },
    FileManager: { local: () => fm, iCloud: () => fm }, module: { filename: PATH },
    config: { runsInWidget: !!o.inWidget, widgetFamily: o.family || "medium" }, args: { widgetParameter: null, queryParameters: o.query || {} },
    Script: { setWidget: w => { env.widget = w; }, complete: () => {}, name: () => NAME }, console: { log() {}, error() {}, warn() {} },
  });
  try { await vm.runInContext("(async () => {\n" + script + "\n})()", ctx, { timeout: 5000 }); } catch (e) { env.error = String(e).split("\n")[0]; }
  return env;
}
const server = (ver, tpl) => url => url.includes("/widget/version.json") ? (ver === "throw" ? { throw: "offline" } : { body: { ...REL, v: ver } })
  : url.includes("/widget/template.txt") ? { body: tpl ?? WIDGET_TEMPLATE } : { body: { success: true, data: DATA } };
const current = widgetScript(ORIGIN, "/api/v1", { room: "/watchlist?tab=saqr" });
const old = current.replace(JSON.stringify(WIDGET_VERSION), JSON.stringify("00000000"));
const link = "scriptable:///run/" + encodeURIComponent(NAME) + "?update=1";
// ‏D951: الشارةُ في الرأس — أوّلُ صفٍّ أفقيٍّ في الويدجت، ومعها لا وقت
const bar = env => all(env.widget).find(x => x.url === link && x.items?.some(t => t.text === "تحديث متاح"));

// ٢
// ‏D952: الشارةُ حين تتعذّر الكتابةُ الصامتة وحدها
const m1 = await run(old, { inWidget: true, family: "medium", readonly: true, server: server(WIDGET_VERSION), files: { [PATH]: old } });
const s1 = await run(old, { inWidget: true, family: "small", readonly: true, server: server(WIDGET_VERSION), files: { [PATH]: old } });
const m2 = await run(current, { inWidget: true, family: "medium", server: server(WIDGET_VERSION) });
const m3 = await run(old, { inWidget: true, family: "medium", server: server("throw") });
const drew = e => !e.error && all(e.widget).some(x => x.text && x.text.includes("10,500"));
const noClock = e => !all(e.widget).some(x => typeof x.text === "string" && /^\d{2}:\d{2}$/.test(x.text));
say(!!bar(m1) && drew(m1) && noClock(m1) && !noClock(m2) && !!bar(s1) && s1.widget?.url === link && !bar(m2) && drew(m2) && !bar(m3) && drew(m3),
    "٢ نسخةٌ أقدم ⇒ شارةُ «تحديث متاح» محلَّ الوقت برابط التحديث (والصغيرُ رابطُه كلُّه)؛ ونسخةٌ حاضرةٌ أو خادمٌ لا يردّ ⇒ الوقتُ والرسمُ كما كانا",
    JSON.stringify({ old: !!bar(m1), small: s1.widget?.url === link, same: !!bar(m2), offline: !!bar(m3), err: m1.error || m3.error || null }));

// ٣
const u1 = await run(old, { query: { update: "1" }, server: server(WIDGET_VERSION), files: { [PATH]: old } });
const u2 = await run(old, { query: { update: "1" }, server: server(WIDGET_VERSION, "<html>not found</html>"), files: { [PATH]: old } });
const u3 = await run(current, { query: { update: "1" }, server: server(WIDGET_VERSION), files: { [PATH]: current } });
const u4 = await run(old, { query: { update: "1" }, cancel: true, server: server(WIDGET_VERSION), files: { [PATH]: old } });
const ask = u1.alerts[0] || {};
say(u1.files[PATH] === current && u1.keychain[KEY] === "spw_tok" && ask.title === "تحديث الويدجت" && ask.actions?.[0] === "تحديث الآن" && ask.cancel === "لاحقاً"
    && ask.message?.includes(WIDGET_RELEASE.label) && WIDGET_RELEASE.notes.every(n => ask.message.includes(n))
    && u1.alerts[1]?.title === "تم تحديث الويدجت" && u1.opened[0] === "scriptable:///run/" + encodeURIComponent(NAME)
    && u2.files[PATH] === old && u2.alerts[1]?.title === "تعذّر التحديث" && u3.files[PATH] === current && u3.alerts[0]?.title === "الويدجت محدَّث"
    && u4.files[PATH] === old && u4.alerts.length === 1,
    "٣ الضغطة: نافذةُ «تحديث الويدجت» بالإصدار وما الجديد — «تحديث الآن» يكتب ما يُنسخ من الإعدادات حرفاً بحرف والرمزُ باقٍ ثمّ يعرض الجديد، و«لاحقاً» لا يكتب؛ والتالفُ لا يُكتب، والحاضرُ لا يُعاد",
    JSON.stringify({ same: u1.files[PATH] === current, ask: ask.title, done: u1.alerts[1]?.title, show: u1.opened[0] || null, broken: u2.alerts[1]?.title,
                     fresh: u3.alerts[0]?.title, later: u4.files[PATH] === old, err: u1.error || null }));

// ٤
const r4 = await run(u1.files[PATH], { inWidget: true, family: "large", server: server(WIDGET_VERSION) });
const sent = r4.heads.find(h => h && h["X-Widget-Token"]);
say(drew(r4) && !bar(r4) && u1.files[PATH].includes('"/watchlist?tab=saqr"') && u1.files[PATH].includes(JSON.stringify(WIDGET_RELEASE.label))
    && sent?.["X-Widget-Version"] === WIDGET_VERSION,
    "٤ السكربتُ المحدَّث يعمل ويرسم الملخّص، وقسمُ العضو وإصدارُه باقيان، ويرسل إصدارَه مع طلبه", r4.error || JSON.stringify(sent || {}));

// ٥ الخادمُ والإعدادات
const py = spawnSync("python3", ["-c", `
import inspect, json
from app.api.v1.endpoints import widget as W
print(json.dumps({"ok": W.ver_of("${WIDGET_VERSION}"), "up": W.ver_of("ABCDEF12"), "none": W.ver_of(None), "bad": W.ver_of("x;drop"),
                  "status": '"ver"' in inspect.getsource(W.token_status),
                  "stamped": inspect.getsource(W.widget_summary).count("_stamp(db, x_widget_version)") == 1
                             and inspect.getsource(W.widget_watchlist).count("_stamp(db, x_widget_version)") == 1}))
`], { cwd: join(ROOT, "backend"), env: { ...process.env, PYTHONPATH: join(ROOT, "backend"), JWT_SECRET: "d951", APP_PASSWORD: "pw-d951",
       SCHEDULER_ENABLED: "false", TELEGRAM_ENABLED: "false" }, encoding: "utf8" });
let B = {};
try { B = JSON.parse((py.stdout || "").trim().split("\n").pop()); } catch { B = { err: (py.stderr || "").split("\n").filter(Boolean).pop() }; }
const card = readFileSync(join(FRONT, "src", "components", "settings", "WidgetCard.tsx"), "utf8");
say(B.ok === WIDGET_VERSION && B.up === "abcdef12" && B.none === "legacy" && B.bad === "legacy" && B.status && B.stamped
    && card.includes('data-role="widget-ver"') && card.includes("{WIDGET_RELEASE.label}</span>")
    && !card.includes("warn-ink") && !card.includes("WIDGET_RELEASE.notes.map") && !card.includes("verState"),
    "٥ الخادمُ يحفظ إصدارَ ما على الجوّال (وما ليس بصمةً «قديم») وحالُ الرمز تحمله؛ والإعداداتُ تعرض رقمَ الإصدار وحده بلا حالٍ ولا ملاحظاتٍ صفراء (‏D965)",
    JSON.stringify(B));

// ٦ ‏D952: التحديثُ الصامت
const MK = "/docs/smart_portfolio_widget_ver.json";
const t0 = Date.now();
const a1 = await run(old, { inWidget: true, family: "medium", server: server(WIDGET_VERSION), files: { [PATH]: old, [MK]: JSON.stringify({ v: "00000000" }) } });
const ra = a1.widget?.refreshAfterDate ? new Date(a1.widget.refreshAfterDate).getTime() - t0 : null;
const a2 = await run(a1.files[PATH], { inWidget: true, family: "medium", server: server(WIDGET_VERSION), files: { ...a1.files } });
const a3 = await run(a1.files[PATH], { inWidget: true, family: "medium", server: server(WIDGET_VERSION), files: { ...a2.files } });
const a4 = await run(old, { inWidget: true, family: "medium", readonly: true, server: server(WIDGET_VERSION), files: { [PATH]: old } });
const a5 = await run(old, { inWidget: true, family: "medium", server: server(WIDGET_VERSION, "<html>not found</html>"), files: { [PATH]: old } });
// الجدولُ المعتاد يضع موعدَه هو — والدقيقةُ للتحديث الصامت وحده
const soon = e => !!e.widget?.refreshAfterDate && new Date(e.widget.refreshAfterDate).getTime() - Date.now() <= 120000;
const justTxt = e => all(e.widget).some(x => typeof x.text === "string" && x.text === "حُدِّث إلى الإصدار " + WIDGET_RELEASE.label);
say(a1.files[PATH] === current && a1.alerts.length === 0 && !bar(a1) && drew(a1) && ra !== null && ra > 0 && ra <= 120000 && a1.keychain[KEY] === "spw_tok"
    && justTxt(a2) && drew(a2) && !bar(a2) && !soon(a2) && !justTxt(a3) && !noClock(a3)
    && a4.files[PATH] === old && !!bar(a4) && !soon(a4) && a5.files[PATH] === old && !!bar(a5),
    "٦ الويدجتُ يحدّث نفسَه صامتاً في تحديثه (بلا نافذةٍ ولا شارة، وتحديثٌ بعد دقيقة) ثمّ «حُدِّث إلى الإصدار …» مرّةً ثمّ الوقت؛ والكتابةُ المتعذّرة أو القالبُ التالف ⇒ الشارةُ والسكربتُ كما هو",
    JSON.stringify({ wrote: a1.files[PATH] === current, alerts: a1.alerts.length, refreshMs: ra, just: justTxt(a2), clockAfter: !noClock(a3),
                     ro: a4.files[PATH] === old && !!bar(a4), broken: a5.files[PATH] === old && !!bar(a5), err: a1.error || a2.error || null }));
console.log("\nالنتيجة: " + (bad ? "عطب ✖" : "نظيف ✔"));
process.exit(bad);
