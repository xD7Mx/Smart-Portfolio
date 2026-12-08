#!/usr/bin/env node
// حارسُ D968 (‏F-67 · المرحلة 11): الجملُ المولَّدة في الوضع الإنجليزيّ — تنبيهاتُ الحوكمة، وقراءةُ المخاطر، وعناوينُ «صقر» والمحفظة —
// بالإنجليزية كاملةً؛ والملتقَطُ (قطاعٌ · مستوى · إطار) بالقاموس، واسمُ الشركة وحده يبقى كما هو (بيانٌ لا واجهة).
//   node scripts/audit/english_d968.mjs
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const require = createRequire(join(ROOT, "frontend", "package.json"));
const esbuild = require("esbuild");
const src = readFileSync(join(ROOT, "frontend", "src", "i18n-auto.ts"), "utf8");
const js = esbuild.transformSync(src, { loader: "ts", format: "cjs" }).code;
const mod = { exports: {} };
new Function("module", "exports", "document", "MutationObserver", js)(mod, mod.exports, undefined, function () {});
const { translateString: tr } = mod.exports;
let bad = 0;
const say = (ok, l, d = "") => { if (!ok) bad = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const AR = /[؀-ۿ]/;
// ١ الجملُ المولَّدة: إنجليزيةٌ كلُّها (لا اسمَ شركةٍ فيها)
const full = {
  "محفظتك تحتاج مراجعة بدرجة 0/100.": "Your portfolio: Needs review — score 0/100.",
  "درجة سلامة مالية منخفضة (0/100)": "Low financial health score (0/100)",
  "تركّز مرتفع في قطاع الطاقة (36.4% من المحفظة)": "High concentration in the Energy sector (36.4% of portfolio)",
  "مستوى المخاطر العام: متوسط. أبرز عامل هو التركّز.": "Overall risk level: Medium. The main factor is concentration.",
  "تركّز قطاعي: 40% من المحفظة في قطاع المواد الأساسية — مخاطرة قطاعية.": "Sector concentration: 40% of the portfolio in Materials — sector risk.",
  "لا شموعَ لهذا الرمز على إطار أسبوع.": "No candles for this symbol on the week timeframe.",
  "يفتح بعد 8 س 56 د": "Opens in 8h 56m", "68.7 سنة": "68.7 years", "تحليل السوق": "Analysis — Market",
  "أضف شركات إلى محفظتك لتظهر رؤية الذكاء عنها تلقائياً.": "Add companies to your portfolio to see the AI view on them.",
  "لا توجد سيولة نقدية — يقيّد اقتناص الفرص أو الشراء عند التصحيح.": "No cash available — limits seizing opportunities or buying on a correction.",
};
const got = Object.fromEntries(Object.keys(full).map(k => [k, tr(k)]));
say(Object.entries(full).every(([k, v]) => got[k] === v), "١ الجملُ المولَّدة (الحوكمة · المخاطر · الإطار · الجلسة) بالإنجليزية كاملةً",
  JSON.stringify(Object.fromEntries(Object.entries(got).filter(([k, v]) => v !== full[k])), null, 0));
// ٢ اسمُ الشركة يبقى، وما حوله إنجليزيّ
const named = ["تركّز ملحوظ في أرامكو السعودية (36%) — فكّر في توزيع أوسع.", "سابك متراجع 12% — راجع أطروحتك الاستثمارية فيه.",
  "سابك: درجة سلامة مالية ضعيفة — يتطلب مراقبة أوثق.", "محفظتك مستقرة وآمنة بدرجة 82/100، بقيادة سابك والراجحي.",
  "سابك: تنبيه حوكمة", "سابك: تراجع ملحوظ", "مركزك في سابك (2010) متراجع بنسبة -11.4% — راجع أطروحتك الاستثمارية.",
  "مركزك في الراجحي (1120) رابح بنسبة 13.3% — قد يستحق مراجعة.",
  "تضم المحفظة 5 شركة عبر 4 قطاع. أكبر مركز هو أرامكو السعودية بوزن 36% من المحفظة — تركيز مرتفع يستدعي الانتباه. لا توجد مراكز متراجعة بشكل حاد. العائد الحقيقي الكلي للمحفظة +12.4% (متضمناً التوزيعات والمنح)."].map(t => tr(t));
const strip = t => (t || "").replace(/أرامكو السعودية|سابك|الراجحي/g, "");
// ولا فقرةَ نصفُها عربيّ: جملةٌ واحدةٌ مجهولة ⇒ تبقى الفقرةُ كما هي
const halfPara = tr("تضم المحفظة 5 شركة عبر 4 قطاع. جملةٌ لا يعرفها القاموس.");
say(named.every(t => t && !AR.test(strip(t))), "٢ اسمُ الشركة وحده يبقى كما هو، وبقيّةُ الجملة إنجليزية — والتنبيهاتُ وفقرةُ الوصف جملةً جملة", JSON.stringify(named));
say(halfPara === null, "٢ب فقرةٌ فيها جملةٌ مجهولة لا تُترجم نصفَ ترجمة", String(halfPara));
// ٣ عناوينُ ما قيس عربيّاً في الوضع الإنجليزيّ (قياسُ 2026-12-08)
const labels = ["المؤشرات المالية للمحفظة", "عائد التوزيعات", "الحالة العامة للمحفظة", "التركّز القطاعي", "الأحداث الجوهرية", "قائمتي",
  "حالة الأنظمة", "منحنى رأس المال", "بوّاباتُ الدخول الآن", "صفقاتُ اليوم", "المساحة المتبقّية", "حسابي", "المحفظة الرئيسية",
  "حولَ صقر أنظمتُه — كلُّ أيقونةٍ نظامٌ باسمه، وسلكُها إليه حالُه:", "لا توجد فرصٌ من زخم السوق الآن."];
const miss = labels.filter(l => { const t = tr(l); return !t || AR.test(t); });
say(!miss.length, `٣ عناوينُ المحفظة والحوكمة و«صقر» والمكتبة والإعدادات (${labels.length}) بالإنجليزية`, miss.join(" | ") || "كلُّها");
console.log("\nالنتيجة: " + (bad ? "عطب ✖" : "نظيف ✔"));
process.exit(bad);
