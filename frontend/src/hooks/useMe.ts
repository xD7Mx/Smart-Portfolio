import { useQuery } from "@tanstack/react-query";
import { authApi } from "../services/api";
import { useAuthStore, getToken } from "../store/authStore";

/* ‏D879: صاحبُ الجلسة — المالكُ أم حسابٌ آخر، وهل المالكُ يعرضه (قراءةٌ فقط).
   ما للمالك وحده (صقر والمكتبة والذكاء والتقارير والإعداداتُ الحسّاسة) يُخفى عن الحساب الآخر في الواجهة،
   والخادمُ يردّه على كلّ حال (القائمةُ البيضاء) — فالإخفاءُ هنا راحةٌ لا حماية. */
export interface Me { username: string; role: "owner" | "member"; display_name?: string | null; view?: boolean }

export function useMe() {
  const signedIn = useAuthStore(s => s.isOwner);
  // المفتاحُ يحمل طرفَ التوكن: دخولُ حسابٍ آخر في المتصفّح نفسِه (بلا إعادة تحميل) لا يرث دورَ الحساب السابق من الذاكرة
  const tk = (getToken() || "").slice(-16);
  return useQuery<Me>({
    queryKey: ["auth-me", tk],
    queryFn: () => authApi.me().then(r => r.data.data),
    enabled: signedIn,
    staleTime: 10 * 60 * 1000,
    retry: false,
  });
}

/** حسابٌ آخر (عضو) — أو المالكُ يعرض حسابَ عضو. وقبل أن يُعرف الدورُ يُعامل كالمالك (لا وميضَ إخفاء).
 *  ‏D879 (قِيس في اللجنة): «كلُّ ما ليس مالكاً عضو» كان يعدّ الردَّ الفارغَ أو التالف عضواً — فتعطُّلٌ لحظيٌّ في ‏/auth/me
 *  يُخفي عن المالك صقرَ والمختبرَ والذكاءَ والتقارير. فالعضوُ من قال الخادمُ صراحةً إنه عضو، وعند الشكّ مالك:
 *  الإخفاءُ هنا راحة، والحمايةُ في الخادم (القائمةُ البيضاء) لا تتغيّر بخطأٍ في الواجهة. */
export function useIsMember(): boolean {
  const { data } = useMe();
  return !!data && typeof data === "object" && (data as Me).role === "member";
}

/** صفحاتٌ للمالك وحده — لا تظهر لحسابٍ آخر في القائمة، وفتحُها برابطٍ يعيده إلى المحفظة. */
/* ‏D887: «التقارير» لكلّ حساب (من قاعدته وحده) — والمكتبةُ للمالك.
   ‏D934 (المالك 2026-12-05: «الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء»): تحليلُ الذكاء للعضو بما يُحسب
   مرّةً للسوق — «الفرص» — وتقييمُ المحفظة للمالك حتى يُفصل مخزنُه لكلّ حساب */
export const OWNER_ONLY_PAGES = new Set(["library"]);
