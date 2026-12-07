/* ‏D791 — سكربتُ ويدجت الآيفون (تطبيقُ «Scriptable» المجانيّ).

   ويدجت الآيفون الأصيلُ لا يصنعه إلا تطبيقٌ أصيلٌ يُبنى بـXcode على ماك — و«Scriptable» يرسم ويدجت الشاشة الرئيسية من سكربتٍ
   يقرأ نقطةَ الملخّص في خادمنا (‏/widget/summary) برمز الويدجت. يُبنى السكربتُ هنا بعنوان التطبيق الذي فُتح منه؛ والرمزُ **لا** يُكتب
   فيه أبداً: يُطلب عند أوّل تشغيلٍ ويُحفظ في سلسلة مفاتيح الآيفون (‏Keychain).

   الألوانُ قيمُ رموز التطبيق في ‏globals.css (المظهران بـ‏Color.dynamic):
     --bg · --ink · --ink-muted · --brand-ink · --hairline؛ والربحُ والخسارة: في الداكن ‏--pos-ink · --neg-ink، وفي الفاتح ‏--st-open · --st-closed
     (‏#15803d · #b91c1c — 5.02:1 و6.47:1 على الأبيض؛ ‏--pos-ink الفاتح #16a34a دون 4.5:1 لنصٍّ صغير). وأصغرُ خطٍّ 10 (≥ 9.5).
   والأرقامُ لاتينية، والنصُّ عربيّ، والمحاذاةُ يمين.

   ‏D900 (المالك 2026-12-03: «ضع زرّاً في الويدجت لصقر أيضاً — … ظهر لي بالنصّ عندما استخدمته»):
     · في المتوسّط والكبير زرُّ «صقر» يفتح مكتبَه (‏/watchlist?tab=lab): في سطر الثروة بالملخّص فلا يزيد الويدجتَ طولاً، وفي رأس القائمة.
       والصغيرُ وشاشةُ القفل هدفٌ واحدٌ في iOS (رابطُ الويدجت كلِّه) فلا زرَّ فيهما. وأرضيّتُه ‏--field وإطارُه ‏--hairline وكلمتُه ‏--brand-ink.
     · كلُّ رسالةٍ تذكر الخادمَ الذي يقرؤه السكربت: السكربتُ يحمل عنوانَ التطبيق الذي نُسخ منه، فإن نُسخ قبل نقل التطبيق بقي يطلب
       الخادمَ السابق ورسم «تعذّر التحديث» نصّاً — فيُعرف السببُ من الويدجت نفسه، والرسالةُ تدلّ على نسخه من جديد.
     · وخطأٌ غيرُ متوقَّع يرسمه Scriptable نصّاً أحمرَ بالإنجليزية — فيُعرض رسالةً عربيةً «تعذّر العرض» بسببه وبالخادم.

   ‏D906 (المالك 2026-12-04 بصورتين: «ويدجت تريدنق فيو بأيقوناتٍ وترتيبٍ جميلٍ وحالةِ السوق، ومرتّب، والخلفيةُ سوداءُ تماماً والألوانُ
   مشبعةٌ جميلة — أمّا حقّنا فدون المستوى»):
     · الخلفيةُ في الداكن سوداءُ تماماً (#000000)، والربحُ والخسارةُ بألوان النظام المشبعة (#30d158 · #ff453a) — والفاتحُ كما كان.
     · الشعارُ صورةٌ من الخادم (‏?fmt=png): شعاراتُنا رسومُ SVG لا يقرؤها Scriptable فكان يرسم دائرةً برقم الرمز.
     · الصفُّ كتريدنق فيو: الشعارُ ثمّ الرمزُ، وتحته السعرُ وتغيّرُه بلونه — بلا اسمٍ مبتورٍ بنقاط؛ وفاصلٌ رفيعٌ يبدأ بعد الشعار.
     · رأسُ القائمة: زرُّ صقر، وحالةُ السوق بنقطةٍ ملوّنة (مفتوح · قبل الافتتاح · مزاد الإغلاق · مغلق · عطلة)، ووقتُ التحديث، واسمُ القائمة. */

const SCRIPT = String.raw`// المحفظة الذكية — ويدجت الشاشة الرئيسية (Scriptable)
// يقرأ ملخّصَ محفظتك من خادم التطبيق برمز الويدجت (من الإعدادات ← ويدجت الآيفون).
// الرمزُ يُحفظ في سلسلة مفاتيح الآيفون — لا في هذا السكربت.
// معامل الويدجت (Parameter): فارغ = المحفظة الافتراضية · all = كل المحافظ · رقم = محفظة بعينها.
//   list = قائمة «محفظتي» بأسعارها في عمودين · list:اسم القائمة = قائمةٌ من قوائم التطبيق.
// يعمل على الشاشة الرئيسية (صغير · متوسط · كبير) وعلى شاشة القفل.

const ORIGIN = __ORIGIN__;
const API = __API__;
const ROOM = __ROOM__;                                     // ‏D942: قسمُ التداول الآلي لصاحب الرمز
const VERSION = __VERSION__;                               // ‏D950: نسخةُ هذا السكربت — يُقارَن بنسخة الخادم
const LABEL = __LABEL__;                                   // ‏D951: إصدارُه كما يُعرض (تاريخُ صدوره)
const SAQR = ORIGIN + ROOM;                                // ‏D900: مكتبُ صقر في التطبيق
const HOST = ORIGIN.replace(/^https?:\/\//, "");          // ‏D900: الخادمُ الذي يقرؤه هذا السكربت — يُذكر في كلّ رسالة
const KEY = "smart_portfolio_widget_token";
const CACHE = "smart_portfolio_widget.json";
const LOGOS = "smart_portfolio_logos_png";                  // ‏D906: مجلّدٌ جديد — ما خُبّئ قبله رسمٌ لم يُقرأ

const C = (light, dark) => Color.dynamic(new Color(light), new Color(dark));
const COL = {
  bg: C("#ffffff", "#000000"), ink: C("#111111", "#ffffff"), muted: C("#4a4a4a", "#b3b3b3"),   // ‏D906: أسودُ تامٌّ في الداكن
  brand: C("#4f46e5", "#a5b4fc"), line: C("#e6e6e6", "#242424"),
  pos: C("#15803d", "#30d158"), neg: C("#b91c1c", "#ff453a"),                                  // ‏D906: ألوانُ النظام المشبعة
  field: C("#f7f3ec", "#1a1a1a"),                          // ‏--field: الحقولُ والأزرارُ الشبحية (‏D900: زرُّ صقر)
  warn: C("#b45309", "#ffd60a"),
};
// ‏D906: حالةُ السوق من الخادم (‏market_state) ← كلمتُها ولونُ نقطتها
const MKT = { open: ["السوق مفتوح", "pos"], pre: ["قبل الافتتاح", "warn"], preclose: ["مزاد الإغلاق", "warn"],
              closed: ["السوق مغلق", "muted"], holiday: ["عطلة", "muted"] };

const NA = "غير متوفّر";
const n0 = v => v == null ? NA : Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 });
const sg = v => v == null ? "" : (v > 0 ? "+" : v < 0 ? "−" : "");
const abs0 = v => v == null ? NA : Math.abs(Number(v)).toLocaleString("en-US", { maximumFractionDigits: 0 });
const pct = v => v == null ? NA : sg(v) + Math.abs(Number(v)).toFixed(2) + "%";
const tone = v => v == null ? COL.muted : v > 0 ? COL.pos : v < 0 ? COL.neg : COL.muted;
const hhmm = iso => { try { const d = new DateFormatter(); d.locale = "en"; d.dateFormat = "HH:mm"; return d.string(new Date(iso)); } catch (e) { return ""; } };

async function token(ask) {
  if (!ask && Keychain.contains(KEY)) return Keychain.get(KEY);
  if (config.runsInWidget) return null;
  const a = new Alert();
  a.title = "رمز الويدجت";
  a.message = "من التطبيق: الإعدادات ← ويدجت الآيفون ← «إنشاء رمز»، ثمّ الصقه هنا.";
  a.addSecureTextField("spw_…", "");
  a.addAction("حفظ");
  a.addCancelAction("إلغاء");
  if ((await a.present()) === -1) return null;
  const t = (a.textFieldValue(0) || "").trim();
  if (t) Keychain.set(KEY, t);
  return t || null;
}

function cachePath(k) { const fm = FileManager.local(); return fm.joinPath(fm.documentsDirectory(), k ? "smart_portfolio_list_" + k.replace(/[^\w\u0600-\u06FF]/g, "_") + ".json" : CACHE); }
function saveCache(d, k) { try { FileManager.local().writeString(cachePath(k), JSON.stringify(d)); } catch (e) {} }
function readCache(k) { try { const fm = FileManager.local(); return fm.fileExists(cachePath(k)) ? JSON.parse(fm.readString(cachePath(k))) : null; } catch (e) { return null; } }

// ‏D950 (المالك 2026-12-05: «نجعل الويدجت بشكله الجديد بعد ضغط زرّ التحديث عندما يكون هناك تحديثٌ جديد») · ‏D951 («احترافيةٌ عالية»):
// الخادمُ ينشر مع كلّ بناءٍ آخرَ قالبٍ للسكربت ونسختَه وإصدارَه وما الجديدُ فيه؛ فإن كانت أحدث حلّت في رأس الويدجت شارةُ «تحديث متاح»
// محلَّ الوقت، والضغطةُ تفتح نافذةَ «تحديث الويدجت» بالإصدار وما الجديد — «تحديث الآن» يُنزل القالبَ ويكتبه فوق السكربت بعنوانه وقسمه
// ونسخته، والرمزُ في سلسلة المفاتيح لا يُمسّ؛ ثمّ يُعرض الويدجتُ الجديدُ فوراً.
const PH = n => "__" + n + "__";
let NEW = null;                                            // ‏D951: إصدارٌ أحدثُ تعذّرت كتابتُه صامتاً — يُرسم شارةً في الرأس
let UPDATED = null;                                        // ‏D952: كُتب الإصدارُ الأحدثُ صامتاً — يعمل من التحديث التالي (بعد دقيقة)
let JUST = false;                                          // ‏D952: أوّلُ ظهورٍ لإصدارٍ جديد — «حُدِّث إلى الإصدار …» محلَّ الوقت
const MARK = "smart_portfolio_widget_ver.json";
function justUpdated() {
  try {
    const fm = FileManager.local(), p = fm.joinPath(fm.documentsDirectory(), MARK);
    const prev = fm.fileExists(p) ? (JSON.parse(fm.readString(p)) || {}).v : null;
    if (prev !== VERSION) fm.writeString(p, JSON.stringify({ v: VERSION, at: Date.now() }));
    return !!prev && prev !== VERSION;
  } catch (e) { return false; }
}
async function latest() {
  try {
    const r = new Request(ORIGIN + "/widget/version.json?t=" + Date.now());
    r.timeoutInterval = 8;
    const j = await r.loadJSON();
    return j && j.v ? { v: String(j.v), label: String(j.label || ""), notes: Array.isArray(j.notes) ? j.notes.map(String) : [] } : null;
  } catch (e) { return null; }
}
function runLink(upd) { return "scriptable:///run/" + encodeURIComponent(Script.name()) + (upd ? "?update=1" : ""); }
function updateLink() { return runLink(true); }
async function selfUpdate(rel) {
  const r = new Request(ORIGIN + "/widget/template.txt?v=" + encodeURIComponent(rel.v));
  r.timeoutInterval = 20;
  const t = await r.loadString();
  if (!t || t.indexOf(PH("ORIGIN")) < 0 || t.indexOf("Script.setWidget") < 0) throw new Error("النسخةُ المنزَّلة غيرُ صالحة");
  const code = t.replace(PH("ORIGIN"), JSON.stringify(ORIGIN)).replace(PH("API"), JSON.stringify(API))
                .replace(PH("ROOM"), JSON.stringify(ROOM)).replace(PH("VERSION"), JSON.stringify(rel.v))
                .replace(PH("LABEL"), JSON.stringify(rel.label || ""));
  try { FileManager.local().writeString(module.filename, code); }
  catch (e) { FileManager.iCloud().writeString(module.filename, code); }
}
async function say(title, body, actions) {
  const a = new Alert();
  a.title = title; a.message = body;
  for (const x of actions || ["حسناً"]) a.addAction(x);
  return await a.present();
}
async function doUpdate() {
  const rel = await latest();
  if (!rel) { await say("تعذّر التحقّق من التحديث", "لا اتصال بالخادم " + HOST + " الآن، يُرجى المحاولة مرة أخرى."); return; }
  if (rel.v === VERSION) { await say("الويدجت محدَّث", "تعمل أحدثُ نسخة" + (LABEL ? " — الإصدار " + LABEL : "") + "."); return; }
  const what = rel.notes.length ? "\n\nالجديد:\n" + rel.notes.map(x => "• " + x).join("\n") : "";
  const a = new Alert();
  a.title = "تحديث الويدجت";
  a.message = "يتوفّر الإصدار " + (rel.label || rel.v) + (LABEL ? "، والمثبَّت " + LABEL : "") + "." + what;
  a.addAction("تحديث الآن");
  a.addCancelAction("لاحقاً");
  if ((await a.present()) === -1) return;
  try { await selfUpdate(rel); }
  catch (e) { await say("تعذّر التحديث", String((e && e.message) || e).slice(0, 140) + "، يُرجى المحاولة مرة أخرى."); return; }
  const go = await say("تم تحديث الويدجت", "يعمل الآن الإصدار " + (rel.label || rel.v) + "، ويظهر على الشاشة الرئيسية في تحديثها التالي.",
                       ["عرض الويدجت", "تمّ"]);
  if (go === 0) { try { Safari.open(runLink(false)); } catch (e) {} }
}
// ‏D951: شارةُ «تحديث متاح» — محلَّ الوقت في الرأس، بأرضيّة الحقول وإطارها وكلمةٍ بلون العلامة (كزرّ صقر)
function updatePill(parent) {
  const b = parent.addStack();
  b.url = updateLink();
  b.layoutHorizontally();
  b.centerAlignContent();
  b.setPadding(2, 7, 2, 7);
  b.backgroundColor = COL.field;
  b.borderColor = COL.line;
  b.borderWidth = 1;
  b.cornerRadius = 9;
  try { const ic = b.addImage(SFSymbol.named("arrow.down.circle.fill").image); ic.imageSize = new Size(11, 11); ic.tintColor = COL.brand; b.addSpacer(3); }
  catch (e) {}
  const t = b.addText("تحديث متاح"); t.font = Font.semiboldSystemFont(10); t.textColor = COL.brand; t.lineLimit = 1;
  return b;
}
function stamp(parent, d, stale) {
  if (NEW) return updatePill(parent);
  if (JUST) { const j = parent.addText("حُدِّث إلى الإصدار " + (LABEL || VERSION)); j.font = Font.semiboldSystemFont(10); j.textColor = COL.brand; j.lineLimit = 1; return j; }
  const tm = parent.addText((stale ? "آخر تحديث " : "") + hhmm(d.at)); tm.font = Font.systemFont(10); tm.textColor = COL.muted;
  return tm;
}

async function load(t, pf, list) {
  const r = new Request(API + (list != null ? "/widget/watchlist" + (list ? "?list=" + encodeURIComponent(list) : "") : "/widget/summary" + (pf ? "?pf=" + encodeURIComponent(pf) : "")));
  r.headers = { "X-Widget-Token": t, "X-Widget-Version": VERSION };   // ‏D951: فتعرف الإعداداتُ إصدارَ ما على الجوّال
  r.timeoutInterval = 20;
  let j = null;
  try { j = await r.loadJSON(); } catch (e) { j = null; }
  const code = r.response ? r.response.statusCode : 0;   // ‏401 يُعرف من الحالة وإن لم يكن الجسمُ JSON
  if (code === 401) return { error: "auth" };
  if (code === 404 && list != null) return { error: "nolist", detail: j && (j.detail || j.message) };
  if (!j || !j.success || !j.data) return { error: "net" };
  return { data: j.data };
}

function txt(parent, s, size, color, bold) {
  const t = parent.addText(String(s));
  t.font = bold ? Font.boldSystemFont(size) : Font.systemFont(size);
  t.textColor = color;
  t.rightAlignText();
  t.lineLimit = 1;
  t.minimumScaleFactor = 0.6;
  return t;
}

function row(parent, label, value, color, size) {
  const s = parent.addStack();
  s.layoutHorizontally();
  s.centerAlignContent();
  const v = s.addText(String(value)); v.font = Font.semiboldSystemFont(size || 12); v.textColor = color || COL.ink; v.lineLimit = 1; v.minimumScaleFactor = 0.6;
  s.addSpacer();
  const l = s.addText(String(label)); l.font = Font.systemFont((size || 12) - 1); l.textColor = COL.muted; l.lineLimit = 1;
  return s;
}

// ‏D900: زرُّ صقر — رابطُ جزءٍ من الويدجت لا يعمل في iOS إلا في المتوسّط والكبير؛ ارتفاعُه ثابتٌ وعرضُه بقدر كلمته
function saqr(parent, h) {
  const b = parent.addStack();
  b.url = SAQR;
  b.size = new Size(0, h);
  b.setPadding(0, 12, 0, 12);
  b.layoutHorizontally();
  b.centerAlignContent();
  b.backgroundColor = COL.field;
  b.borderColor = COL.line;
  b.borderWidth = 1;
  b.cornerRadius = h / 2;
  const t = b.addText("صقر"); t.font = Font.boldSystemFont(h >= 24 ? 13 : 11); t.textColor = COL.brand; t.lineLimit = 1;
  return b;
}

function header(w, d, stale) {
  const s = w.addStack();
  s.layoutHorizontally();
  stamp(s, d, stale);
  s.addSpacer();
  const t = s.addText(d.portfolio || "المحفظة الذكية"); t.font = Font.boldSystemFont(11); t.textColor = COL.brand; t.lineLimit = 1;
}

function build(d, stale, family) {
  const w = new ListWidget();
  w.backgroundColor = COL.bg;
  w.setPadding(12, 14, 12, 14);
  w.url = ORIGIN + "/portfolio";
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  header(w, d, stale);
  w.addSpacer(6);
  txt(w, "إجمالي الثروة", 10, COL.muted, false);
  if (family === "small") txt(w, n0(d.wealth), 22, COL.ink, true);
  else {                                                     // ‏D900: الزرُّ في سطر الثروة — أقصرُ من رقمها فلا يزيد الطول
    const r = w.addStack(); r.layoutHorizontally(); r.centerAlignContent();
    saqr(r, 28);
    r.addSpacer();
    txt(r, n0(d.wealth), 26, COL.ink, true);
  }
  const day = d.day_change == null ? NA : sg(d.day_change) + abs0(d.day_change) + "  (" + pct(d.day_change_pct) + ") اليوم";
  txt(w, day, 11, tone(d.day_change), true);
  w.addSpacer(family === "small" ? 6 : 8);
  if (family === "small") {
    row(w, "صافي الربح", d.net_profit == null ? NA : sg(d.net_profit) + abs0(d.net_profit), tone(d.net_profit), 11);
    row(w, "عائد المحفظة", pct(d.return_pct), tone(d.return_pct), 11);
    w.addSpacer();
    return w;
  }
  row(w, "صافي الربح", d.net_profit == null ? NA : sg(d.net_profit) + abs0(d.net_profit), tone(d.net_profit));
  row(w, "عائد المحفظة", pct(d.return_pct), tone(d.return_pct));
  row(w, "تاسي", d.tasi ? Number(d.tasi.price).toLocaleString("en-US", { maximumFractionDigits: 2 }) + "  " + pct(d.tasi.change_pct) : NA, d.tasi ? tone(d.tasi.change_pct) : COL.muted);
  if (family === "large" || family === "extraLarge") {
    w.addSpacer(10);
    const sep = w.addStack(); sep.size = new Size(0, 1); sep.backgroundColor = COL.line;
    w.addSpacer(8);
    txt(w, "الحيازات", 10, COL.muted, false);
    w.addSpacer(4);
    for (const h of (d.holdings || []).slice(0, 6)) {
      row(w, (h.name || h.symbol || "") + "  " + (h.symbol || ""), pct(h.change_pct) + "   " + n0(h.value), tone(h.change_pct), 12);
      w.addSpacer(3);
    }
  }
  w.addSpacer();
  return w;
}

// ── قائمةُ المراقبة في عمودين كويدجت تريدنق فيو (يمينٌ ثمّ يسار) ──
const disp = s => String(s || "").replace(/\.SR$/, "").replace(/^\^/, "");
const n2 = v => v == null ? NA : Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: Math.abs(Number(v)) >= 1000 ? 2 : 3 });
const chg = v => v == null ? "" : sg(v) + Math.abs(Number(v)).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });

async function logo(path) {
  const fm = FileManager.local();
  const dir = fm.joinPath(fm.documentsDirectory(), LOGOS);
  try { if (!fm.fileExists(dir)) fm.createDirectory(dir, true); } catch (e) {}
  const sym = String(path || "").split("/").pop();
  if (!sym) return null;
  const f = fm.joinPath(dir, sym.replace(/[^\w.=-]/g, "_") + ".png");
  try { if (fm.fileExists(f) && Date.now() - fm.modificationDate(f).getTime() < 7 * 864e5) return fm.readImage(f); } catch (e) {}
  try {
    const r = new Request(API + "/market/logo/" + encodeURIComponent(sym) + "?fmt=png");   // ‏D906: صورةٌ يقرؤها Scriptable لا SVG
    r.timeoutInterval = 6;
    const img = await r.loadImage();
    if (img) { try { fm.writeImage(f, img); } catch (e) {} return img; }
  } catch (e) {}
  try { if (fm.fileExists(f)) return fm.readImage(f); } catch (e) {}
  return null;
}

// ‏D906: خليّةٌ كتريدنق فيو — الشعارُ (يميناً) ثمّ الرمزُ وتحته السعرُ وتغيّرُه بلونه، وفاصلٌ رفيعٌ تحت النصّ وحده يبدأ بعد الشعار
function cell(row, it, img, sep) {
  const c = row.addStack();
  c.layoutHorizontally();
  c.centerAlignContent();
  const tx = c.addStack();
  tx.layoutVertically();
  const l1 = tx.addStack(); l1.layoutHorizontally(); l1.centerAlignContent();
  l1.addSpacer();
  const sy = l1.addText(disp(it.symbol)); sy.font = Font.boldSystemFont(14); sy.textColor = COL.ink; sy.lineLimit = 1; sy.minimumScaleFactor = 0.7;
  tx.addSpacer(2);
  const l2 = tx.addStack(); l2.layoutHorizontally(); l2.centerAlignContent();
  l2.addSpacer();
  const ch = l2.addText(chg(it.change)); ch.font = Font.semiboldSystemFont(12); ch.textColor = tone(it.change); ch.lineLimit = 1; ch.minimumScaleFactor = 0.7;
  l2.addSpacer(6);
  const px = l2.addText(n2(it.price)); px.font = Font.semiboldSystemFont(12.5); px.textColor = it.price == null ? COL.muted : COL.ink; px.lineLimit = 1; px.minimumScaleFactor = 0.7;
  if (sep) { tx.addSpacer(6); const ln = tx.addStack(); ln.size = new Size(0, 1); ln.backgroundColor = COL.line; }
  c.addSpacer(8);
  if (img) { const im = c.addImage(img); im.imageSize = new Size(30, 30); im.cornerRadius = 15; }
  else {
    const b = c.addStack(); b.size = new Size(30, 30); b.cornerRadius = 15; b.backgroundColor = COL.field; b.centerAlignContent();
    const i = b.addText(disp(it.symbol).slice(0, 1)); i.font = Font.boldSystemFont(12); i.textColor = COL.brand;
  }
  return c;
}

async function buildList(d, stale, family) {
  const w = new ListWidget();
  w.backgroundColor = COL.bg;
  w.setPadding(12, 14, 10, 14);
  w.url = ORIGIN + "/watchlist";
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  const items = d.items || [];
  const one = family === "small";
  const rows = family === "large" || family === "extraLarge" ? 8 : 3;
  const cap = one ? rows : rows * 2;
  const shown = items.slice(0, cap);
  const imgs = await Promise.all(shown.map(it => logo(it.logo)));
  // الرأس: صقر · حالةُ السوق · الوقت ……… اسمُ القائمة
  const h = w.addStack(); h.layoutHorizontally(); h.centerAlignContent();
  if (!one) { saqr(h, 20); h.addSpacer(8); }                 // ‏D900
  const mk = d.market && MKT[d.market.status];
  if (mk && !one) {
    const dot = h.addText("●"); dot.font = Font.systemFont(10); dot.textColor = COL[mk[1]];
    h.addSpacer(3);
    const ms = h.addText(mk[0]); ms.font = Font.mediumSystemFont(10.5); ms.textColor = COL.muted; ms.lineLimit = 1;
    h.addSpacer(6);
  }
  stamp(h, d, stale);
  if (items.length > cap) { h.addSpacer(6); const more = h.addText("+" + (items.length - cap)); more.font = Font.systemFont(10); more.textColor = COL.muted; }
  h.addSpacer();
  const ln = h.addText(d.list || "القائمة"); ln.font = Font.boldSystemFont(12); ln.textColor = COL.ink; ln.lineLimit = 1; ln.minimumScaleFactor = 0.8;
  w.addSpacer(8);
  if (!shown.length) { txt(w, "القائمةُ فارغة.", 12, COL.muted, false); w.addSpacer(); return w; }
  const n = Math.ceil(shown.length / (one ? 1 : 2));
  for (let r = 0; r < n; r++) {
    const last = r === n - 1;
    const row = w.addStack(); row.layoutHorizontally(); row.centerAlignContent();
    if (one) cell(row, shown[r], imgs[r], !last);
    else {
      const i = 2 * r;                                     // من اليمين: الأوّلُ يمينٌ والثاني يساره
      if (shown[i + 1]) cell(row, shown[i + 1], imgs[i + 1], !last); else row.addSpacer();
      row.addSpacer(14);
      cell(row, shown[i], imgs[i], !last);
    }
    if (!last) w.addSpacer(6);
  }
  w.addSpacer();
  return w;
}

function accessoryList(d, family) {
  const w = new ListWidget();
  w.url = ORIGIN + "/watchlist";
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  const items = (d.items || []).slice(0, family === "accessoryRectangular" ? 3 : 1);
  for (const it of items) txt(w, disp(it.symbol) + "  " + n2(it.price) + "  " + chg(it.change), family === "accessoryInline" ? 12 : 11, tone(it.change), false);
  if (!items.length) txt(w, "القائمةُ فارغة", 11, COL.muted, false);
  return w;
}

function message(title, body) {
  const w = new ListWidget();
  w.backgroundColor = COL.bg;
  w.setPadding(14, 14, 14, 14);
  w.url = ORIGIN + "/settings";
  txt(w, "المحفظة الذكية", 11, COL.brand, true);
  w.addSpacer(6);
  txt(w, title, 13, COL.ink, true);
  const b = w.addText(body); b.font = Font.systemFont(11); b.textColor = COL.muted; b.rightAlignText();
  w.addSpacer(6);
  txt(w, "الخادم: " + HOST, 10, COL.muted, false);        // ‏D900: أيُّ خادمٍ يقرؤه السكربت — فيُعرف السكربتُ القديم من الويدجت نفسه
  return w;
}

// شاشةُ القفل (‏accessory*): مساحةٌ صغيرة يلوّنها النظام — الثروةُ وتغيّرُ اليوم وحدهما
function accessory(d, stale, family) {
  const w = new ListWidget();
  w.url = ORIGIN + "/portfolio";
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  const dp = pct(d.day_change_pct);
  if (family === "accessoryInline") {
    txt(w, stale ? "آخر تحديث " + hhmm(d.at) + " · " + n0(d.wealth) : "الثروة " + n0(d.wealth) + " · " + dp + " اليوم", 12, COL.ink, false);
    return w;
  }
  if (family === "accessoryCircular") {
    txt(w, "اليوم", 10, COL.muted, false);
    txt(w, dp, 12, tone(d.day_change_pct), true);
    return w;
  }
  txt(w, stale ? "آخر تحديث " + hhmm(d.at) : (d.portfolio || "المحفظة الذكية"), 10, COL.muted, true);
  txt(w, n0(d.wealth), 17, COL.ink, true);
  txt(w, d.day_change == null ? NA : sg(d.day_change) + abs0(d.day_change) + " (" + dp + ") اليوم", 11, tone(d.day_change), false);
  return w;
}

function accessoryMsg(s) {
  const w = new ListWidget();
  w.url = ORIGIN + "/settings";
  txt(w, "المحفظة الذكية", 10, COL.muted, true);
  txt(w, s, 11, COL.ink, false);
  return w;
}

async function main() {
  if (!config.runsInWidget && (args.queryParameters || {}).update) { await doUpdate(); Script.complete(); return; }   // ‏D950
  const family = config.widgetFamily || "medium";
  const acc = String(family).indexOf("accessory") === 0;     // شاشةُ القفل
  const P = (args.widgetParameter || "").trim();
  const lm = /^(list|قائمة)\s*(?:[:：]\s*([\s\S]*))?$/i.exec(P);
  const list = lm ? (lm[2] || "").trim() : null;                // ‏null ⇐ ملخّصُ المحفظة · نصٌّ ⇐ قائمةُ مراقبة
  const key = list != null ? (list || "mine") : null;
  let t = await token(false);
  if (!t) { Script.setWidget(acc ? accessoryMsg("أدخل الرمز في Scriptable") : message("رمزُ الويدجت غيرُ مُدخَل", "افتح Scriptable وشغّل السكربت مرّةً والصق الرمز.")); Script.complete(); return; }
  let r = await load(t, P, list);
  if (r.error === "auth" && !config.runsInWidget) { t = await token(true); if (t) r = await load(t, P, list); }
  if (config.runsInWidget) {
    // ‏D952 (المالك: «تمنّيتُ لو أنّ التحديثَ حقيقيٌّ يظهر على آيفوني بلا هذا التعب، مباشرةً وتلقائياً مثل التطبيقات الأصلية»):
    // الإصدارُ الأحدثُ يُكتب فوق السكربت **صامتاً** في تحديث الويدجت نفسِه، ويُطلب تحديثٌ بعد دقيقة فيظهر الجديد بلا ضغطة؛
    // والشارةُ وحدها إن تعذّرت الكتابة. وأوّلُ ظهورٍ للجديد يقول «حُدِّث إلى الإصدار …».
    JUST = justUpdated();
    const rel = await latest();
    if (rel && rel.v !== VERSION) {
      try { await selfUpdate(rel); UPDATED = rel; } catch (e) { NEW = rel; }
    }
  }
  const view = async (d, stale) => list != null ? (acc ? accessoryList(d, family) : await buildList(d, stale, family))
    : (acc ? accessory(d, stale, family) : build(d, stale, family));
  let w;
  if (r.data) { saveCache(r.data, key); w = await view(r.data, false); }
  else if (r.error === "auth") w = acc ? accessoryMsg("الرمزُ غيرُ صالح") : message("الرمزُ غيرُ صالح", "أنشئ رمزاً جديداً من الإعدادات في التطبيق ثمّ شغّل السكربت مرّةً والصقه.");
  else if (r.error === "nolist") w = acc ? accessoryMsg("القائمةُ غيرُ موجودة") : message("القائمةُ غيرُ موجودة", r.detail || "اكتب list وحدها لمحفظتي، أو list:اسم القائمة كما في التطبيق.");
  else {
    const c = readCache(key);
    w = c ? await view(c, true)
          : (acc ? accessoryMsg("تعذّر التحديث") : message("تعذّر التحديث", "لا اتصال بالخادم الآن، وستُعاد المحاولةُ تلقائياً — وإن دام فانسخ السكربتَ من جديد من إعدادات التطبيق."));
  }
  if (config.runsInWidget) {                                 // ‏D951: الصغيرُ وشاشةُ القفل هدفٌ واحد — فرابطُهما كلُّه التحديثُ ما دام متاحاً
    if (NEW && (acc || family === "small")) w.url = updateLink();
    if (UPDATED) w.refreshAfterDate = new Date(Date.now() + 60 * 1000);   // ‏D952: الإصدارُ الجديدُ يُرسم في التحديث التالي — بعد دقيقة
    Script.setWidget(w);
  }
  else if (family === "small") await w.presentSmall();
  else if (family === "large") await w.presentLarge();
  else await w.presentMedium();
  Script.complete();
}

// ‏D900: خطأٌ غيرُ متوقَّع يرسمه Scriptable نصّاً أحمرَ بالإنجليزية — فيُعرض رسالةً عربيةً بسببه وبالخادم
try { await main(); }
catch (e) {
  const fam = String(config.widgetFamily || "medium");
  const w = fam.indexOf("accessory") === 0 ? accessoryMsg("تعذّر العرض") : message("تعذّر العرض", String((e && e.message) || e).slice(0, 140));
  if (config.runsInWidget) Script.setWidget(w); else await w.presentMedium();
  Script.complete();
}
`;

/** ‏D950: بصمةُ القالب (‏FNV-1a) — نسخةُ السكربت؛ تتبدّل بتبدّل أيّ حرفٍ فيه ولا تُكتب باليد */
function fnv(s: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(16).padStart(8, "0");
}
/** القالبُ كما يُنشر للتحديث الذاتيّ (‏/widget/template.txt) ونسختُه (‏/widget/version.json) */
export const WIDGET_TEMPLATE = SCRIPT;
export const WIDGET_VERSION = fnv(SCRIPT);
/** ‏D951: إصدارُ القالب كما يُعرض وما الجديدُ فيه — يُحدَّث مع كلّ تغييرٍ في القالب (والحارسُ يربط البصمةَ بالإصدار) */
export const WIDGET_RELEASE = {
  label: "2026.12.06",
  notes: [
    "تحديثٌ تلقائيّ: يحدّث الويدجتُ نفسَه في الخلفية حين يصدر إصدارٌ جديد، بلا نسخٍ ولا ضغطة.",
    "خلفيةٌ سوداءُ تامّة في الوضع الداكن، وألوانٌ مشبعةٌ للربح والخسارة.",
    "شعاراتُ الشركات وحالةُ السوق، وزرُّ «صقر» في الحجمين المتوسط والكبير.",
  ],
};

/** السكربتُ بعنوان التطبيق الذي فُتح منه — بلا رمزٍ فيه. */
/** ‏D942: ‏room — قسمُ التداول الآلي لصاحب الرمز (العضو: ‎/watchlist?tab=saqr‎)؛ الافتراضيُّ قسمُ المالك */
export function widgetScript(origin: string, apiBase: string, opts?: { room?: string }): string {
  const api = /^https?:/i.test(apiBase) ? apiBase : origin.replace(/\/$/, "") + (apiBase.startsWith("/") ? apiBase : "/" + apiBase);
  return SCRIPT.replace("__ORIGIN__", JSON.stringify(origin.replace(/\/$/, ""))).replace("__API__", JSON.stringify(api.replace(/\/$/, "")))
    .replace("__ROOM__", JSON.stringify(opts?.room || "/watchlist?tab=lab")).replace("__VERSION__", JSON.stringify(WIDGET_VERSION))
    .replace("__LABEL__", JSON.stringify(WIDGET_RELEASE.label));
}
