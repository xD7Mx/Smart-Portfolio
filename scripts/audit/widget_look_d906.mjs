// ─────────────────────────────────────────────────────────────────────────
// D906 (الويدجت) — المالك 2026-12-04 بصورتين: «ويدجت تريدنق فيو بأيقوناتٍ وترتيبٍ جميلٍ وحالةِ السوق، ومرتّب، والخلفيةُ سوداءُ تماماً
// والألوانُ مشبعةٌ جميلة — أمّا حقّنا فدون المستوى، ولم أجد صقر في الويدجت». سكربتُ Scriptable نفسُه (من ‏widgetScript.ts) في محاكيه:
//   ١ الداكنُ أسودُ تامّ (#000000) في القائمة والملخّص، والربحُ والخسارةُ بألوان النظام المشبعة (#30d158 · #ff453a)، والفاتحُ كما كان
//   ٢ الشعارُ يُطلب صورةً (‏?fmt=png) — لا SVG لا يقرؤه Scriptable
//   ٣ الرأس (‏D962: بلا زرّ صقر): حالةُ السوق بنقطةٍ بلونها وكلمتِها (مفتوح · قبل الافتتاح · مزاد الإغلاق · مغلق · عطلة)، والوقت، واسمُ القائمة —
//      وبلا حالةٍ من الخادم لا نقطة، والصغيرُ بلا زرٍّ ولا حالة
//   ٤ الصفّ كتريدنق فيو: شعارٌ ‏30 دائريّ، ورمزٌ عريض 14، وسعرٌ وتغيّرٌ بلونه — بلا اسمٍ مبتور؛ وفاصلٌ تحت النصّ إلّا في الصفّ الأخير
//   ٥ كلُّ خطٍّ ≥ 9.5، وكلُّ نصٍّ ≥ 4.5:1 على الأسود
//    node scripts/audit/widget_look_d906.mjs
// ─────────────────────────────────────────────────────────────────────────
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const ts = readFileSync(join(ROOT, "frontend/src/lib/widgetScript.ts"), "utf8");
const m = /const SCRIPT = String\.raw`([\s\S]*?)`;\n/.exec(ts);
if (!m) { say(false, "٠ السكربتُ لم يُستخرج من widgetScript.ts"); process.exit(1); }
const ORIGIN = "https://app.example";
const script = m[1].replace("__ORIGIN__", JSON.stringify(ORIGIN)).replace("__API__", JSON.stringify(ORIGIN + "/api/v1"))
  .replace("__ROOM__", JSON.stringify("/watchlist?tab=lab")).replace("__VERSION__", JSON.stringify("test")).replace("__LABEL__", JSON.stringify("test"));   // ‏D942 · D950 · D951: كما يملؤها widgetScript
const TOKEN = "spw_" + "z".repeat(43), KEY = "smart_portfolio_widget_token";
const lum = hex => {
  const n = parseInt(String(hex).replace("#", ""), 16);
  const c = [n >> 16 & 255, n >> 8 & 255, n & 255].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
};
const cr = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

class WText { constructor(t) { this.text = String(t); } rightAlignText() {} leftAlignText() {} centerAlignText() {} }
class WImage { constructor(img) { this.image = img; } }
class WStack {
  constructor() { this.items = []; }
  addText(t) { const x = new WText(t); this.items.push(x); return x; }
  addStack() { const s = new WStack(); this.items.push(s); return s; }
  addSpacer(n) { this.items.push({ spacer: n ?? null }); }
  addImage(img) { const i = new WImage(img); this.items.push(i); return i; }
  layoutHorizontally() { this.dir = "h"; } layoutVertically() { this.dir = "v"; } centerAlignContent() {} setPadding() {}
}
const walk = (s, out = { t: [], i: [], s: [] }) => {
  for (const it of s?.items || []) { if (it instanceof WText) out.t.push(it); else if (it instanceof WImage) out.i.push(it); else if (it.items) { out.s.push(it); walk(it, out); } }
  return out;
};

async function run(o) {
  const env = { req: [], img: [], files: {}, kc: { [KEY]: TOKEN }, widget: null };
  class Color { constructor(h) { this.light = h; this.dark = h; } static dynamic(l, d) { const c = new Color(l.light); c.dark = d.light; return c; } }
  const mk = w => s => ({ size: s, w });
  class ListWidget extends WStack { async presentSmall() { env.widget = this; } async presentMedium() { env.widget = this; } async presentLarge() { env.widget = this; } }
  class Request {
    constructor(url) { this.url = url; this.headers = {}; }
    async loadJSON() { env.req.push(this); const r = o.server(this); this.response = { statusCode: r.status }; return r.body; }
    async loadImage() { env.img.push(this.url); return { img: this.url }; }
  }
  const FileManager = { local: () => ({
    documentsDirectory: () => "/docs", joinPath: (a, b) => a + "/" + b, fileExists: p => p in env.files, createDirectory: () => {},
    readString: p => env.files[p], writeString: (p, s) => { env.files[p] = s; }, writeImage: (p, i) => { env.files[p] = i; }, readImage: p => env.files[p],
    modificationDate: () => new Date() }) };
  const ctx = vm.createContext({
    Color, Font: { systemFont: mk("r"), boldSystemFont: mk("b"), semiboldSystemFont: mk("sb"), mediumSystemFont: mk("m") }, ListWidget,
    Size: class { constructor(w, h) { this.w = w; this.h = h; } },
    DateFormatter: class { string(d) { return new Date(d).toISOString().slice(11, 16); } }, Request, FileManager,
    Keychain: { contains: k => k in env.kc, get: k => env.kc[k], set: (k, v) => { env.kc[k] = v; } }, Alert: class {},
    config: { runsInWidget: true, widgetFamily: o.family }, args: { widgetParameter: o.param ?? null },
    Script: { setWidget: w => { env.widget = w; }, complete: () => {} }, console: { log: () => {} }, Promise,
  });
  try { await vm.runInContext("(async () => {\n" + script + "\n})()", ctx, { timeout: 5000 }); } catch (e) { env.err = String(e).split("\n")[0]; }
  return env;
}
const ITEMS = [["^TASI.SR", "تاسي", 10223.76, 15.22], ["1120", "مصرف الراجحي", 61.75, 0.1], ["2222", "أرامكو السعودية", 26.98, 0], ["1150", "مصرف الإنماء", 21.3, -0.13],
  ["7010", "الاتصالات السعودية", 41.22, -0.12], ["4190", "جرير للتسويق", 16.01, -0.13], ["4030", "الشركة الوطنية السعودية للنقل البحري", 35.88, -0.02],
  ["2286", "المطاحن الرابعة", 3.89, 0.01], ["7202", "الشركة العربية لخدمات الإنترنت", 92, 1.65], ["2280", "المراعي", 43.52, 0.82],
  ["4340", "صندوق الراجحي ريت", 7.05, -0.04], ["4013", "د. سليمان الحبيب", 209.4, 1.2], ["2020", "سابك للمغذيات الزراعية", 114.8, -0.8],
  ["4164", "النهدي الطبية", 87.75, -0.45], ["8010", "التعاونية للتأمين", 92.05, -3.9], ["2270", "الشركة السعودية لمنتجات الألبان", 198.8, 1]]
  .map(([symbol, name, price, change]) => ({ symbol, name, price, change, change_pct: null, logo: "/market/logo/" + (/^\d{4}$/.test(symbol) ? symbol + ".SR" : symbol) }));
const DATA = st => ({ at: "2026-12-03T21:55:00+00:00", list: "السوق السعودي", lists: [], items: ITEMS, market: st ? { status: st } : null });
const ok = d => () => ({ status: 200, body: { success: true, data: d } });
const SUM = { portfolio: "المحفظة الرئيسية", wealth: 10500, day_change: -34, day_change_pct: -0.59, net_profit: 500, return_pct: 5, tasi: { price: 10223.76, change_pct: 0.15 }, at: "2026-12-03T21:55:00+00:00", holdings: [] };

// ١ الأسود والألوان المشبعة
const L = await run({ family: "large", param: "list", server: ok(DATA("open")) });
const S = await run({ family: "medium", server: ok(SUM) });
const all = walk(L.widget);
const up = all.t.find(t => t.text === "+15.22"), dn = all.t.find(t => t.text === "−0.13");
say(!L.err && !S.err && L.widget?.backgroundColor?.dark === "#000000" && S.widget?.backgroundColor?.dark === "#000000"
    && L.widget?.backgroundColor?.light === "#ffffff" && up?.textColor?.dark === "#30d158" && dn?.textColor?.dark === "#ff453a"
    && up?.textColor?.light === "#15803d" && dn?.textColor?.light === "#b91c1c",
    "١ الداكنُ أسودُ تامّ في القائمة والملخّص، والربحُ والخسارةُ بألوان النظام المشبعة — والفاتحُ كما كان",
    `${L.err || ""} ${L.widget?.backgroundColor?.dark} · ${up?.textColor?.dark} · ${dn?.textColor?.dark}`);

// ٢ الشعارُ صورة
say(L.img.length === 16 && L.img.every(u => u.endsWith("?fmt=png")) && L.img[1] === `${ORIGIN}/api/v1/market/logo/1120.SR?fmt=png`
    && Object.keys(L.files).some(k => k.includes("smart_portfolio_logos_png/")),
    "٢ الشعارُ يُطلب صورةً (‏?fmt=png) ويُحفظ في مجلّده الجديد", L.img[1]);

// ٣ الرأس
const LBL = { open: ["السوق مفتوح", "#30d158"], pre: ["قبل الافتتاح", "#ffd60a"], preclose: ["مزاد الإغلاق", "#ffd60a"], closed: ["السوق مغلق", "#b3b3b3"], holiday: ["عطلة", "#b3b3b3"] };
const heads = [];
for (const [st, [word, dot]] of Object.entries(LBL)) {
  const e = await run({ family: "medium", param: "list", server: ok(DATA(st)) });
  const h = e.widget?.items?.[0];
  const ht = walk(h).t, hs = walk(h).s;
  const d = ht.find(t => t.text === "●");
  heads.push(st + ":" + (ht.some(t => t.text === word) && d?.textColor?.dark === dot && !hs.some(s => s.url) && !ht.some(t => t.text === "صقر")
    && ht.some(t => t.text === "21:55") && ht.some(t => t.text === "السوق السعودي" && t.font?.w === "b")));
}
const none = await run({ family: "medium", param: "list", server: ok(DATA(null)) });
const small = await run({ family: "small", param: "list", server: ok(DATA("open")) });
say(heads.every(x => x.endsWith("true")) && !walk(none.widget?.items?.[0]).t.some(t => t.text === "●")
    && !walk(small.widget).t.some(t => t.text === "●" || t.text === "صقر"),
    "٣ الرأس: حالةُ السوق بنقطةٍ بلونها وكلمتِها والوقتُ واسمُ القائمة، بلا زرّ صقر (‏D962) — وبلا حالةٍ لا نقطة، والصغيرُ بلا حالة", heads.join(" · "));

// ٤ الصفّ
const rows = (L.widget?.items || []).filter(x => x instanceof WStack && x.dir === "h" && x.items.filter(y => y instanceof WStack).length === 2);
const cells = rows.flatMap(r => r.items.filter(y => y instanceof WStack));
const syms = cells.map(c => walk(c).t.find(t => t.font?.w === "b" && t.font?.size === 14)?.text);
const names = all.t.filter(t => ITEMS.some(it => it.name === t.text));
const imgs = cells.map(c => walk(c).i[0]);
const sepOf = c => walk(c).s.some(s => s.size?.h === 1);
say(rows.length === 8 && syms[0] === "1120" && syms[1] === "TASI" && names.length === 0
    && imgs.every(i => i && i.imageSize?.w === 30 && i.cornerRadius === 15) && cells.slice(0, 14).every(sepOf) && !cells.slice(14).some(sepOf),
    "٤ الصفُّ كتريدنق فيو: شعارٌ دائريّ ‏30 ورمزٌ عريض 14 وسعرٌ وتغيّرٌ بلونه — بلا اسمٍ مبتور، وفاصلٌ إلّا في الصفّ الأخير",
    `صفوف ${rows.length} · ${syms.slice(0, 2)} · أسماء ${names.length}`);

// ٥ الخطّ والتباين على الأسود
const minF = Math.min(...all.t.map(t => t.font?.size ?? 99));
const worst = Math.min(...all.t.map(t => cr(t.textColor.dark, "#000000")));
const worstL = Math.min(...all.t.filter(t => t.text !== "●").map(t => cr(t.textColor.light, "#ffffff")));
say(minF >= 9.5 && worst >= 4.5 && worstL >= 4.5,
    "٥ كلُّ نصٍّ ≥ 9.5 وكلُّه ≥ 4.5:1 على الأسود وعلى الأبيض", `خطّ ${minF} · داكن ${worst.toFixed(2)} · فاتح ${worstL.toFixed(2)}`);

process.exit(fail);
