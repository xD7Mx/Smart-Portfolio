// ─────────────────────────────────────────────────────────────────────────
// D1198 — المالك 2026-12-27: «كتبتُ ميدغيلف فلم يظهر في البحث». البحثُ يُشغَّل بدالّته نفسِها:
//  ١ كلُّ كتابةٍ شائعةٍ لاسم الشركة تجدها أوّلَ النتائج  ٢ ويبقى اسمُها القديمُ يُبحث به بعد الاسم الرسميّ من «تداول»
//  ٣ والمطابقُ لا يزاحمه المقارِب، وما ليس شركةً لا يأتي بشيء  ٤ والبحثُ خفيفٌ على الجوال
//    node scripts/audit/search_names_d1198.mjs
// ─────────────────────────────────────────────────────────────────────────
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../.."), F = join(ROOT, "frontend");
const out = join(mkdtempSync(join(tmpdir(), "sp_d1198_")), "sc.mjs");
const es = await import(pathToFileURL(join(F, "node_modules/esbuild/lib/main.js")).href);
(es.default || es).buildSync({ entryPoints: [join(F, "src/data/saudiCompanies.ts")], bundle: true, format: "esm", outfile: out, logLevel: "error" });
const { searchCompanies, applyOfficialNames } = await import(pathToFileURL(out).href);
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const miss = (m, top = 1) => Object.entries(m).flatMap(([s, qs]) => qs.filter(q => !searchCompanies(q).slice(0, top).some(c => c.symbol === s)).map(q => `${q}≠${s}`));
const M = { 8030: ["ميدغيلف", "ميدغلف", "مدغلف", "ميدجلف", "ميد غلف", "Medgulf", "medgolf"], 2222: ["ارامكو", "أرامكو", "ارمكو", "أرامكوا"], 1120: ["الراجحى", "الراجي", "راجحي"],
  2010: ["سابك", "سابيك"], 2280: ["المراعى", "مراعي"], 7020: ["موبايلي", "موبيلي", "Mobily"], 4190: ["جرير", "جريير"], 2380: ["بترو رابغ", "بترورابغ"], 2082: ["اكوا", "أكوا باور"], 8010: ["تعاونيه", "التعاونية"],
  4004: ["دله", "دلة"], 4240: ["الحكير"], 7010: ["اس تي سي", "stc"] };
let bad = miss(M);
say(!bad.length, "١ الاسمُ كما يُسمع يجد شركتَه أوّلَ النتائج", bad.join(" · ") || `${Object.values(M).flat().length} كتابةً`);
applyOfficialNames({ 8030: "شركة المتوسط والخليج للتأمين وإعادة التأمين التعاوني", 1120: "مصرف الراجحي", 4190: "شركة جرير للتسويق" });
applyOfficialNames({ 8030: "شركة المتوسط والخليج للتأمين وإعادة التأمين التعاوني" });
bad = miss({ 8030: [...M[8030], "المتوسط والخليج"], 4190: ["جرير للتسويق"] });
say(!bad.length, "٢ وبعد الاسم الرسميّ من «تداول» يبقى الاسمُ المعروفُ يُبحث به", bad.join(" · "));
const flood = ["تفاحة", "بيتزا", "xyzabc", "برشلونة", "زيت"].filter(q => searchCompanies(q).length), wide = ["ميدغيلف", "ارمكو", "جريير"].filter(q => searchCompanies(q).length > 3);
say(!flood.length && !wide.length && searchCompanies("سابك").every(c => /سابك/.test(c.name_ar)) && searchCompanies("9999")[0]?.sector === "خارج الدليل" && !searchCompanies("").length,
  "٣ المطابقُ وحدَه متى وُجد، وما ليس شركةً لا يأتي بشيء، والرمزُ خارج الدليل كما كان", [...flood, ...wide].join(" · "));
const t = performance.now(); for (let i = 0; i < 40; i++) searchCompanies("ميدغيلف");
const ms = (performance.now() - t) / 40;
say(ms < 40, "٤ والبحثُ خفيف", `${ms.toFixed(1)} مل.ث`);
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
