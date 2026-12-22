/* ══ ‏D883: ذاكرةُ الواجهة وما في الجهاز لصاحب الجلسة وحده ══
   المالك 2026-12-03: «سجّلتُ حساباً جديداً وجعلتُه بلا اسمٍ ظاهريّ، فوجدتُ اسمي داخل الحساب الجديد مع أنّي لم أضعه».
   الخادمُ يفصل الحسابات (‏accounts_d879 يقيسه)، والعطبُ في الواجهة: ذاكرتُها (‏react-query: ‏staleTime خمسُ دقائق ولا جلبَ عند
   الظهور) لا تُفرَّغ عند الخروج ولا عند الدخول من الواجهة نفسِها بلا إعادة تحميل — فيقرأ الحسابُ الجديدُ ما جُلب لصاحب الجلسة
   السابقة: اسمَه وصورته وكلَّ رقمٍ جُلب في دقائقه الخمس. وما يحفظه الجهازُ لصاحبه (المحفظةُ النشطة، وقائمةُ المتابعة، وآخرُ صفحة،
   ومحادثةُ المساعد، وتخطيطُ القائمة ولوحةُ التحكّم ورموزُ الغرفة) كان يرثه الداخلُ الجديد — بل يحفظه الحسابُ الجديدُ على الخادم
   تخطيطاً له ويُضيف رموزَ الغرفة إلى قائمته.
   فالذاكرةُ تُفرَّغ عند كلّ دخولٍ وخروج، وما يخصّ الحسابَ في الجهاز يُعاد إلى أصله حين يدخل غيرُ من كان. وتفضيلاتُ الجهاز نفسِه
   (المظهرُ واللغةُ والساعة) تبقى — هي للجهاز لا للحساب.
   ‏D1021 (المالك 2026-12-11: «الشارتُ موحّدٌ لجميع الحسابات — ما أضعه يظهر عند بقية الحسابات، والأجدرُ أن يكون كلُّ حسابٍ مستقلاً»):
   وإعداداتُ الرسم (المؤشّراتُ وألوانُها والإطارُ ونوعُ الشموع والمنطقةُ الزمنية ودحم وRSI والسيولة وتقسيمُ الشاشات ومقاساتُها ومحفوظاتُها
   وميزانياتُ العقود وتبويباتُ صقر) صارت للحساب: عند تبدّله تُحفظ إعداداتُ الخارج باسمه (‏key@هويّته) وتُعاد إعداداتُ الداخل إن كانت
   له، وإلا فالافتراضيّ — فلا يرى حسابٌ إعداداتِ غيره، ولا يفقد أحدٌ إعداداته بالتبديل. */
import { queryClient } from "./queryClient";
import { useAppStore, cancelLayoutPush } from "../store/appStore";
import { usePortfolioStore } from "../store/portfolioStore";

/** وسمُ صاحب ما في الجهاز — من يملك المحفوظاتِ أدناه */
export const SCOPE_KEY = "sp_scope_user";

/** ما يحفظه الجهازُ للحساب لا للجهاز — يُمسح حين يدخل غيرُ صاحبه */
export const USER_SCOPED_KEYS = [
  "sp_active_portfolio", "sp_wealth_unified",              // المحفظةُ النشطة وتوحيدُ الثروة (أرقامُ محافظ قاعدته)
  "sp_active_watchlist",                                   // قائمةُ المتابعة المفتوحة
  "sp_room_list", "sp_room_list2", "sp_room_symbol", "sp_room_panes", "sp_room_hidden",   // غرفةُ التداول: قوائمُه ورمزُه وشاشاتُه
  "sp_report_pf",                                          // محفظةُ التقرير اليوميّ
  "sp:last-place",                                         // آخرُ صفحةٍ زارها
  "sp:chat",                                               // محادثتُه مع المساعد
  "sp_goal_years",                                         // أفقُ أهدافه
];

/** ‏D1021: إعداداتُ الرسم والغرفة للحساب — تُخبّأ باسم صاحبها عند التبديل وتُعاد له */
export const ACCOUNT_PREF_KEYS = ["sp_d7m_cfg_v2", "sp_cvd_cfg", "sp_rsi_cfg", "sp_stochrsi_cfg", "sp_room_sizes", "sp_room_presets", "sp_room_layout",
  "sp_room_bare", "sp_room_mine_order", "sp_room_screens_ts", "sp_oc_budget", "sp_optpicks_budget", "sp_saqr_tab", "sp_saqr_market", "sp_saqr_book", "sp_lab_view",
  "sp_ap_tab", "sp_stock_view"];
export const ACCOUNT_PREF_PREFIXES = ["sp_chart_", "sp_stock_"];
const isPref = (k: string) => !k.includes("@") && (ACCOUNT_PREF_KEYS.includes(k) || ACCOUNT_PREF_PREFIXES.some(p => k.startsWith(p)));

/** إعداداتُ الخارج تُخبّأ باسمه، وإعداداتُ الداخل تُعاد (أو تُمسح إن لم تكن له) */
export function swapAccountPrefs(from: string | null, to: string) {
  try {
    const keys: string[] = [];
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k) keys.push(k); }
    for (const k of keys.filter(isPref)) {
      const v = localStorage.getItem(k);
      if (from && v != null) localStorage.setItem(`${k}@${from}`, v);
      localStorage.removeItem(k);
    }
    const tag = `@${to}`;
    for (const k of keys.concat(Object.keys(localStorage)).filter((x, i, a) => a.indexOf(x) === i && x.endsWith(tag))) {
      const v = localStorage.getItem(k);
      if (v != null) localStorage.setItem(k.slice(0, -tag.length), v);
    }
  } catch { /* وضعُ التصفّح الخاصّ */ }
}

function lsGet(k: string): string | null { try { return localStorage.getItem(k); } catch { return null; } }
function lsSet(k: string, v: string) { try { localStorage.setItem(k, v); } catch { /* وضعُ التصفّح الخاصّ */ } }
function lsDel(k: string) { try { localStorage.removeItem(k); } catch { /* وضعُ التصفّح الخاصّ */ } }

/** هويّةُ الجلسة من توكنها (بلا تحقّق — التحقّقُ للخادم): المالكُ واحدٌ أيّاً كان توكنُه (القديمُ ‏sub=owner والجديدُ برقمه)،
 *  وغيرُه برقمه. توكنٌ لا يُقرأ ⇒ لا هويّة. */
export function tokenIdentity(token: string | null | undefined): string | null {
  if (!token) return null;
  try {
    const part = token.split(".")[1];
    if (!part) return null;
    const bin = atob(part.replace(/-/g, "+").replace(/_/g, "/"));
    const p = JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, c => c.charCodeAt(0))));
    const sub = String(p?.sub ?? "");
    const role = String(p?.role ?? (sub === "owner" ? "owner" : "member"));
    if (role === "owner" || sub === "owner") return "owner";
    return sub ? `m${sub}` : null;
  } catch {
    return null;
  }
}

/** ما يخصّ الحسابَ في الجهاز إلى أصله — بلا إرسالٍ إلى الخادم (التخطيطُ يُجلب لصاحب الجلسة الجديدة بعدها) */
export function resetUserScope() {
  USER_SCOPED_KEYS.forEach(lsDel);
  try {
    usePortfolioStore.getState().setActive(null);
    usePortfolioStore.getState().setUnified(false);
  } catch { /* */ }
  try { useAppStore.getState().resetUserLayout(); } catch { /* */ }
}

/** صاحبُ ما في الذاكرة الآن — تجديدُ توكنِ الحساب نفسِه (تغييرُ كلمة المرور) لا يُفرّغها */
let cacheOf: string | null = null;

/** عند الدخول والخروج من الواجهة نفسِها (‏authStore): الخروجُ يُفرّغ الذاكرةَ ويُلغي حفظَ تخطيطٍ معلَّقاً للخارج، والدخولُ بغير
 *  صاحب الذاكرة يُفرّغها؛ ويُعاد ما في الجهاز إلى أصله إن لم يكن للداخل — وجهازٌ بلا وسمٍ لا يُعرف صاحبُ ما فيه، فيُعاد أيضاً
 *  (الخصوصيةُ قبل الراحة). */
export function switchIdentity(token: string | null) {
  const who = token ? tokenIdentity(token) : null;
  if (!token || !who || who !== cacheOf) {                 // توكنٌ لا تُقرأ هويّتُه ⇒ داخلٌ مجهول: لا يرث شيئاً
    cancelLayoutPush();
    queryClient.clear();
  }
  cacheOf = who;
  if (!token) return;
  const prev = lsGet(SCOPE_KEY);
  if (!who || prev !== who) resetUserScope();
  if (who && prev && prev !== who) swapAccountPrefs(prev, who);   // ‏D1021: إعداداتُ الرسم لصاحبها
  if (who) lsSet(SCOPE_KEY, who); else lsDel(SCOPE_KEY);
}

/** عند الإقلاع بجلسةٍ قائمة: ما في الجهاز صنعتْه هذه الجلسةُ نفسُها إن لم يكن له وسم (قبل هذا الإصلاح) فيُوسَم لها،
 *  ووسمٌ لغيرها يُعاد معه ما في الجهاز إلى أصله. وتوكنُ العرض (‏sessionStorage — المالكُ يعرض حساباً) لا يُحتسب هنا. */
export function bootIdentity(token: string | null) {
  const who = tokenIdentity(token);
  cacheOf = who;
  if (!who) return;
  const prev = lsGet(SCOPE_KEY);
  if (prev && prev !== who) { resetUserScope(); swapAccountPrefs(prev, who); }   // ‏D1021
  lsSet(SCOPE_KEY, who);
}
