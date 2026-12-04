// ‏D925 (التدقيق F-55): «اليوم» بتقويم الرياض — كما يحكم الخادم (‏transactions.py و‏cash.py: ‏UTC+3 ثابتة، بلا توقيتٍ صيفيّ).
// كانت الحقولُ تأخذ ‏`new Date().toISOString().slice(0, 10)` — تاريخَ التوقيت العالميّ: فبين منتصف الليل والثالثة فجراً
// بتوقيت المالك يقترح نموذجُ العملية والإيداع **أمسِ** تاريخاً، ويمنع حدُّه الأعلى اختيارَ اليوم — فتُسجَّل عمليةُ الواحدة ليلاً
// في اليوم السابق (وهو الانزياحُ الذي عالجه الخادمُ من جهته وأعادته الواجهة).
const RIYADH_MS = 3 * 3600 * 1000;

/** تاريخُ اليوم بتقويم الرياض ‎YYYY-MM-DD‎. */
export const riyadhToday = (now: number = Date.now()): string => new Date(now + RIYADH_MS).toISOString().slice(0, 10);

/** تاريخُ يومٍ قبل ‏days يوماً بتقويم الرياض. */
export const riyadhDaysAgo = (days: number, now: number = Date.now()): string =>
  new Date(now + RIYADH_MS - days * 864e5).toISOString().slice(0, 10);
