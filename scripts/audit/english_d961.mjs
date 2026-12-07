#!/usr/bin/env node
// حارسُ D961 (المرحلة 11 — العربية والإنجليزية): رأسُ كلّ صفحةٍ وأقسامُ الإعدادات والقطاعاتُ الرسمية بالإنجليزية في وضعها،
// والتاريخان (الميلاديّ والهجريّ) والوقتُ بأسمائها الإنجليزية — ولا جملةَ نصفُها عربيّ (نمطٌ يترجم أوّلها ويترك بقيّتها).
//   node scripts/audit/english_d961.mjs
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
const cases = {
  "السوق مغلق": "Market closed", "يفتح بعد": "Opens in", "تسجيل الدخول": "Sign in", "12:21 ص": "12:21 AM", "3:05 م": "3:05 PM",
  "الثلاثاء، 8 ديسمبر 2026": "Tuesday, 8 December 2026", "28 جمادى الآخرة 1448 هـ": "28 Jumada al-Akhirah 1448 AH",
  "الطاقة": "Energy", "المواد الأساسية": "Materials", "لغةُ الواجهة": "Interface language", "المدفوع: 41,640": "Paid: 41,640",
};
const got = Object.fromEntries(Object.keys(cases).map(k => [k, typeof tr === "function" ? tr(k) : null]));
say(Object.entries(cases).every(([k, v]) => got[k] === v), "١ الرأسُ والتاريخان والوقتُ والقطاعاتُ والإعداداتُ بالإنجليزية في وضعها", JSON.stringify(got));
const mixed = ["لا توجد بيانات سعرية تاريخية حالياً — تُجلب مرة يومياً", "لم تصل بيانات المؤشر بعد — تُحدَّث تلقائياً خلال الجلسة",
  "السوق مغلق — آخرُ إغلاقٍ مسجَّل: بيانات المؤشر غير متاحة", "منه يُحسب «العائد المركّب» سنوياً. لا يغيّر أي رقم"].map(t => tr(t));
say(mixed.every(t => t && !/[؀-ۿ]/.test(t)), "٢ ولا جملةَ نصفُها عربيّ — النمطُ يترجم الجملةَ كلَّها", JSON.stringify(mixed));
console.log("\nالنتيجة: " + (bad ? "عطب ✖" : "نظيف ✔"));
process.exit(bad);
