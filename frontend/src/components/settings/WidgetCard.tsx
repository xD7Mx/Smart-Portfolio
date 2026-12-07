/* ‏D791 — ويدجت الآيفون (المالك 2026-11-24: «أريد على الآيفون ويدجت كبقية التطبيقات»).

   ويدجت الآيفون الأصيلُ لا يصنعه إلا تطبيقٌ أصيلٌ يُبنى بـXcode على ماك؛ فالطريقُ الذي يعمل اليوم بلا ماكٍ ولا اشتراك تطبيقُ «Scriptable»
   المجانيّ: سكربتٌ يُنسخ من هنا (بعنوان هذا التطبيق، بلا رمز) ورمزٌ يُنشأ هنا ويُلصق مرّةً هناك فيُحفظ في سلسلة مفاتيح الآيفون.
   الرمزُ يُعرض مرّةً واحدة ويُخزَّن في الخادم مُجزَّأً، ويُلغى من هنا فيتوقّف الويدجت فوراً.

   ‏D900 (المالك 2026-12-03: «… ظهر لي بالنصّ عندما استخدمته»): الويدجت يعرض نصّاً لا أرقاماً في ثلاث حالات — سكربتٌ لم يُختر بعد في
   «تعديل الويدجت» (نصُّ Scriptable بالإنجليزية)، أو سكربتٌ قديمٌ يحمل عنوانَ خادمٍ سابق، أو رمزٌ لم يُلصق. فالخطوةُ الرابعة تسمّي خانةَ
   Script، والثانيةُ تقول إنّ الجديدَ يحلّ محلَّ القديم، و«لم يتّصل الويدجت بهذا الخادم منذ …» تظهر حين يسكت نصفَ يوم. */
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Copy, Check, KeyRound, Trash2, CandlestickChart, ExternalLink } from "lucide-react";
import { marketApi, widgetApi } from "../../services/api";
import { widgetScript, WIDGET_RELEASE, WIDGET_VERSION } from "../../lib/widgetScript";
import { copyText } from "../../lib/symbols";
import { useIsMember } from "../../hooks/useMe";

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

const ago = (iso?: string | null) => {
  if (!iso) return null;
  const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (!Number.isFinite(m)) return null;
  if (m < 1) return "الآن";
  if (m < 60) return m === 1 ? "منذ دقيقة" : m === 2 ? "منذ دقيقتين" : `منذ ${m} ${m <= 10 ? "دقائق" : "دقيقة"}`;
  const h = Math.round(m / 60);
  if (h < 24) return h === 1 ? "منذ ساعة" : h === 2 ? "منذ ساعتين" : `منذ ${h} ${h <= 10 ? "ساعات" : "ساعة"}`;
  const d = Math.round(h / 24);
  return d === 1 ? "منذ يوم" : d === 2 ? "منذ يومين" : `منذ ${d} ${d <= 10 ? "أيام" : "يوماً"}`;
};

export default function WidgetCard() {
  const qc = useQueryClient();
  const member = useIsMember();
  const { data: st } = useQuery({ queryKey: ["widget-token"], queryFn: () => widgetApi.status().then(r => r.data?.data) });
  const [fresh, setFresh] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  /* ‏D800 (المالك 2026-11-24): «أريد في الويدجت الشركاتِ اللي حاطّها في القائمة — مثل ويدجت تريدنق فيو — تتوزّع يميناً ويساراً»: قوائمُ التطبيق
     وقيمةُ خانة Parameter لكلٍّ تُنسخ بضغطة */
  const { data: groups = [] } = useQuery<any[]>({
    queryKey: ["watchlist-groups"],
    queryFn: () => marketApi.watchGroups().then(r => (Array.isArray(r.data?.data) ? r.data.data : [])),
  });
  const [err, setErr] = useState<string | null>(null);
  const create = useMutation({
    mutationFn: () => widgetApi.create().then(r => r.data?.data),
    onSuccess: (d: any) => { setFresh(d?.token || null); setErr(null); qc.invalidateQueries({ queryKey: ["widget-token"] }); },
    onError: (e: any) => setErr(e?.response?.data?.detail || "تعذّر إنشاء الرمز، يُرجى المحاولة مرة أخرى."),
  });
  const revoke = useMutation({
    mutationFn: () => widgetApi.revoke(),
    onSuccess: () => { setFresh(null); qc.invalidateQueries({ queryKey: ["widget-token"] }); },
  });
  const copy = async (what: string, text: string) => {
    if (await copyText(text)) { setCopied(what); window.setTimeout(() => setCopied(null), 1600); }
  };
  const active = !!st?.active;
  const used = ago(st?.used);
  /* ‏D900: الويدجت على الشاشة يطلب كلَّ ربع ساعةٍ تقريباً — فسكوتُه نصفَ يومٍ يعني أنّه لا يصل إلى هذا الخادم (سكربتٌ قديم) */
  const quiet = active && !!st?.used && Date.now() - new Date(st.used).getTime() > 12 * 3600e3;
  /* ‏D951: «current» الإصدارُ المنشور · «behind» إصدارٌ يتحدّث بضغطة لكنّه أقدم · «legacy» سكربتٌ قبل التحديث الذاتيّ */
  const verState = st?.ver === WIDGET_VERSION ? "current" : st?.ver && st.ver !== "legacy" ? "behind" : "legacy";

  /* ‏D942 (المالك 2026-12-05: «ضع للحسابات الأخرى قسمَ ويدجت الآيفون بعد إعادة تصميمه وترتيبه»): لكلّ حسابٍ رمزُه وويدجتُه
     بأرقام محفظته هو؛ والبطاقةُ أقسامٌ مرتّبة — الحال، ثمّ خطواتُ الإعداد وكلُّ خطوةٍ بزرّها في موضعها، ثمّ القوائم، ثمّ تطبيقُ الرسم. */
  const scriptFor = () => widgetScript(window.location.origin, API_BASE, member ? { room: "/watchlist?tab=saqr" } : undefined);
  return (
    <div className="card widget-card" data-role="widget-card">
      <h2 className="card-title mb-1">ويدجت الآيفون</h2>
      <p className="text-xs text-[var(--ink-muted)] mb-4">
        يعرض على الشاشة الرئيسية وشاشة القفل الثروةَ وتغيّرَ اليوم وصافي الربح وعائدَ المحفظة ومؤشرَ تاسي، بالأرقام ذاتها المعتمدة في التطبيق؛
        وفي الحجمين المتوسط والكبير زرُّ «صقر» يفتح قسمَ التداول الآلي.
      </p>

      <section className="widget-sec" aria-label="حالة الرمز">
        <div className="flex justify-between items-center py-2 border-b border-[var(--hairline)] text-sm">
          <span className="text-[var(--ink-muted)]">رمز الويدجت</span>
          <span className={active ? "tag-g widget-on" : "tag-n"} data-role="widget-status">
            {active ? <>نافذ · ينتهي بـ <span dir="ltr" className="tabular-nums">{st?.hint}</span></> : "لا رمز"}
          </span>
        </div>
        {active && (
          <div className="flex justify-between items-center py-2 border-b border-[var(--hairline)] text-sm">
            <span className="text-[var(--ink-muted)]">آخر تحديث للويدجت</span>
            <span className={quiet ? "text-[var(--warn-ink)]" : "text-[var(--ink)]"}>{used || "لم يُستخدم بعد"}</span>
          </div>
        )}
        {active && !!st?.used && (
          /* ‏D951: إصدارُ السكربت الذي على الجوّال (يرسله الويدجت مع كلّ طلب) مقابلَ آخر إصدارٍ منشور */
          <div className="flex justify-between items-center py-2 border-b border-[var(--hairline)] text-sm gap-3">
            <span className="text-[var(--ink-muted)] shrink-0">إصدار الويدجت على جوّالك</span>
            <span data-role="widget-ver" data-state={verState}
                  className={verState === "current" ? "tag-g" : "text-[var(--warn-ink)] text-left"}>
              {verState === "current" ? <>محدَّث · <span dir="ltr" className="tabular-nums">{WIDGET_RELEASE.label}</span></>
                : verState === "behind" ? <>يتوفّر الإصدار <span dir="ltr" className="tabular-nums">{WIDGET_RELEASE.label}</span> — يُحدَّث تلقائياً خلال دقائق</>
                : "إصدارٌ لا يتحدّث بضغطة — انسخ السكربت مرّةً أخيرة (الخطوة 2)"}
            </span>
          </div>
        )}
        {active && !!st?.used && verState !== "current" && (
          <div className="widget-quiet fade-in" data-role="widget-notes">
            <b>الجديد في الإصدار <span dir="ltr" className="tabular-nums">{WIDGET_RELEASE.label}</span></b>
            <ul className="list-disc pr-5 mt-1 space-y-0.5">{WIDGET_RELEASE.notes.map(n => <li key={n}>{n}</li>)}</ul>
          </div>
        )}
        {quiet && (
          <p className="widget-quiet fade-in" data-role="widget-quiet">
            لم يتّصل الويدجت بهذا الخادم {used}. إن كان مضافاً إلى شاشتك فانسخ السكربت من جديد والصقه مكان السابق في Scriptable.
          </p>
        )}
      </section>

      <section className="widget-sec mt-4" aria-label="خطوات الإعداد">
        <h3 className="widget-h">خطوات الإعداد</h3>
        <ol className="widget-steps text-[13px] text-[var(--ink)] space-y-2.5" data-role="widget-steps">
        <li>ثبّت تطبيق <b>Scriptable</b> من متجر التطبيقات (مجاني).</li>
        <li>انسخ سكربت الويدجت، ثمّ في Scriptable اضغط <b>+</b> والصق السكربت وسمّه «المحفظة الذكية»؛ وإن وُجد سكربتٌ سابق فاحذف نصّه والصق الجديد مكانه. وبعدها يحدّث الويدجتُ نفسَه تلقائياً في الخلفية كلّما صدر إصدارٌ جديد — بلا نسخٍ ولا ضغطة.
          <span className="widget-act">
            <button type="button" className="btn-ghost widget-btn" data-role="widget-copy-script" onClick={() => copy("script", scriptFor())}>
              {copied === "script" ? <Check size={15} /> : <Copy size={15} />}
              <span>{copied === "script" ? "نُسخ السكربت" : "نسخ سكربت الويدجت"}</span>
            </button>
          </span>
        </li>
        <li>أنشئ رمزاً وانسخه، ثمّ شغّل السكربت مرّةً واحدة في Scriptable والصق الرمز عند طلبه.
          <span className="widget-act">
            <button type="button" className="btn-primary widget-btn" data-role="widget-create" disabled={create.isPending}
              onClick={() => {
                if (active && !window.confirm("إنشاء رمز جديد يُلغي الرمز الحالي، ويتوقّف الويدجت حتى يُلصق الجديد في Scriptable. هل تريد المتابعة؟")) return;
                create.mutate();
              }}>
              <KeyRound size={15} /><span>{active ? "رمزٌ جديد" : "إنشاء رمز"}</span>
            </button>
            {active && (
              <button type="button" className="btn-ghost widget-btn widget-revoke" data-role="widget-revoke" disabled={revoke.isPending}
                onClick={() => { if (window.confirm("إلغاء الرمز يوقف الويدجت فوراً. هل تريد المتابعة؟")) revoke.mutate(); }}>
                <Trash2 size={15} /><span>إلغاء الرمز</span>
              </button>
            )}
          </span>
        </li>
        <li>اضغط مطوّلاً على الشاشة الرئيسية ← <b>+</b> ← Scriptable ← اختر الحجم وأضفه؛ ثمّ اضغط مطوّلاً على الويدجت ← «تعديل الويدجت» ← <b dir="ltr">Script</b> ← «المحفظة الذكية». وقبل ذلك يعرض الويدجت نصّاً بالإنجليزية.</li>
        <li>اختياري: في خانة <b>Parameter</b> اكتب <span dir="ltr">all</span> لعرض المحافظ مجتمعة، أو قيمة إحدى قوائم المراقبة أدناه لعرض شركاتها بأسعارها في عمودين.</li>
        </ol>
        {err && <p className="text-xs text-[var(--neg-ink)] mt-2" role="alert">{err}</p>}
        {fresh && (
          <div className="widget-token fade-in mt-3" data-role="widget-token">
            <p className="text-[12px] text-[var(--ink-muted)] mb-2">انسخ الرمز الآن والصقه في Scriptable؛ لن يُعرض مرّة أخرى.</p>
            <div className="flex items-center gap-2">
              <code className="widget-token-val flex-1 min-w-0 truncate" dir="ltr" data-role="widget-token-val">{fresh}</code>
              <button type="button" className="btn-ghost widget-btn shrink-0" data-role="widget-copy-token" onClick={() => copy("token", fresh)}>
                {copied === "token" ? <Check size={15} /> : <Copy size={15} />}<span>{copied === "token" ? "نُسخ" : "نسخ الرمز"}</span>
              </button>
            </div>
          </div>
        )}
      </section>

      <div className="widget-lists mt-4" data-role="widget-lists">
        <h3 className="widget-h">قوائم المراقبة في الويدجت</h3>
        <span className="widget-lcap">انسخ القيمة والصقها في خانة <b>Parameter</b></span>
        {([["list", "محفظتي"], ...groups.map((g: any) => [`list:${g.name}`, g.name])] as [string, string][]).map(([v, name]) => (
          <button key={v} type="button" className="widget-param" onClick={() => copy(v, v)} data-role="widget-param" data-param={v}>
            <span className="widget-pname">{name}</span>
            <code dir="ltr" className="widget-pval">{v}</code>
            {copied === v ? <Check size={14} /> : <Copy size={14} />}
          </button>
        ))}
      </div>

      {/* ‏D860 (المالك 2026-12-01: «أضغط إضافة إلى الشاشة فتظهر المحفظةُ نفسُها — كيف أحدّد تطبيقَ الرسم؟»): تطبيقُ الرسم صفحتُه «/chart-app» ببيانه
          وأيقونته واسمه «الرسم» — والإضافةُ إلى الشاشة الرئيسية من سفاري وحده (لا من داخل تطبيق المحفظة المثبَّت: لا زرَّ مشاركةٍ فيه) */}
      <div className="widget-chartapp mt-5" data-role="widget-chartapp">
        <h4 className="widget-ch"><CandlestickChart size={15} />تطبيقُ الرسم على الشاشة الرئيسية</h4>
        <ol className="widget-steps text-[13px] text-[var(--ink)] space-y-1.5 mb-3">
          <li>اضغط «نسخ رابط تطبيق الرسم» هنا.</li>
          <li>افتح <b>سفاري</b> (لا تطبيقَ المحفظة المثبَّت) والصق الرابط وافتحه — ستظهر صفحةُ الرسم وحدها.</li>
          <li>اضغط زرّ <b>المشاركة</b> ← «إضافة إلى الشاشة الرئيسية» — الاسمُ «الرسم» والأيقونةُ شموع؛ اضغط «إضافة».</li>
        </ol>
        <div className="flex items-center gap-2 flex-wrap">
          <button type="button" className="btn-primary widget-btn" data-role="widget-chartapp-copy"
            onClick={() => copy("chartapp", `${window.location.origin}/chart-app`)}>
            {copied === "chartapp" ? <Check size={15} /> : <Copy size={15} />}<span>{copied === "chartapp" ? "نُسخ الرابط" : "نسخ رابط تطبيق الرسم"}</span>
          </button>
          <a className="btn-ghost widget-btn" href="/chart-app" data-role="widget-chartapp-open"><ExternalLink size={15} /><span>افتح تطبيقَ الرسم</span></a>
          <code dir="ltr" className="widget-pval" data-role="widget-chartapp-url">{`${window.location.origin}/chart-app`}</code>
        </div>
      </div>

    </div>
  );
}
