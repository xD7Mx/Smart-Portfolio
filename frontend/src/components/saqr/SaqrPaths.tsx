/* ══ صقر — المسارات ══ (‏D1036 بأمر المالك 2026-12-15: «أعِد تصميمَ تبويبات صقر كاملةً بواجهةٍ بسيطة»)
   بطاقةٌ لكلّ مسار: قاعدتُه وخروجُه بسطرٍ واحد، وما ثبت به من القياس، وحدُّ صفقته، وزرُّ تفعيله للمالك.
   والأرقامُ من القياس نفسِه (‏scripts/research/saqr_paths · ‏uoa_rule_probe) — لا تُخمَّن. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Play, Pause } from "lucide-react";
import { marketApi } from "../../services/api";
import { money, type SaqrState } from "./saqr";

const Num = ({ v }: { v: string }) => <bdi dir="ltr" className="tabular-nums">{v}</bdi>;

type P = { k: "trend" | "fwd" | "gap" | "vol" | "hi52"; name: string; rule: string; exit: string; proof: string; limit: (s: SaqrState) => number | null };
const PATHS: P[] = [
  { k: "fwd", name: "مسار التدفّق", rule: "عقود البيع لأجل يومٍ أو أقل من الصفقات غير الاعتيادية والسوق هابط، ولا دخول في الصاعد. وعقدٌ في اليوم لكل 2,000$ من قيمة المحفظة حتى ستة، لا يتجاوز ربعها.",
    exit: "عند +300%، وإلا قبل إغلاق يوم الانتهاء، بلا وقف.",
    proof: "قِيس على 22 سنة: عقد البيع لأجل اليوم والسوق هابط +25.5% للصفقة مقابل +0.6% للدخول العشوائي في النصفين، وعقود الشراء في الصاعد دونه. وعلى أسعار الراصد +105% للصفقة (331 صفقة).", limit: s => Math.min(200, Math.round((s.equity || 0) * 0.25)) },   /* ‏D1056 */
  /* ‏D1077 (المالك 2026-12-17: «الماضي هو دليلُ وإثباتُ المستقبل»): من صفقة المنافس الثاني، مقيسٌ بمعاييرنا */
  { k: "gap", name: "مسار الفجوة", rule: "يومٌ يفتح فيه SPY أو QQQ أو IWM هابطاً 1% أو أكثر عن إغلاق أمسه: عقد شراءٍ لأجل اليوم فوق سعر الافتتاح بـ1%، صفقةٌ واحدة في اليوم لا تتجاوز ربع المحفظة.",
    exit: "عند ×4، وإلا قبل إغلاق اليوم، بلا وقف.",
    proof: "قِيس على 22 سنة: +48.7% للصفقة في النصفين مقابل −18.5% لكل الأيام، وعلى سنتين بالساعة +31.7% مقابل −34.8%، ويتفوّق على الدخول العشوائي بكل معايرةٍ للتسعير.",
    limit: s => Math.min(200, Math.floor((s.equity || 0) / 4)) || null },
  { k: "vol", name: "زخم الحجم", rule: "سهمٌ بحجمٍ فوق 150% من متوسطه في يومٍ صاعد، والسوق صاعدٌ أو الخوف منخفض. ويبدأ عند 1,000$ ليبقى عقده ربع المحفظة.",
    exit: "عند +50% أو −50%، وإلا قبل الانتهاء بيومين.",
    proof: "قِيس على 22 سنة: 61 مساراً يتفوّق على الدخول العشوائي في النصفين، مقابل لا شيء عشوائياً.", limit: () => 250 },
  { k: "trend", name: "قاعدة الاتّجاه", rule: "شراءٌ عند السعر لصناديق المؤشرات والقطاعات والسوق صاعد، بأجلٍ أقربه إلى 45 يوماً. ويبدأ حين يكون حدّ صفقته ربع المحفظة.",
    exit: "قبل الانتهاء بيومين، بلا هدفٍ ولا وقف.",
    proof: "قِيست على 22 سنة: الفوز 42% ومتوسط الصفقة نحو +11% للصناديق.", limit: s => (s.settings?.per_trade as number) || null },
];

/* ‏D1060: مسارُ صقر السعوديّ — القمّةُ السنوية */
const PATHS_SA: P[] = [
  { k: "hi52", name: "مسار القمّة السنوية", rule: "سهمٌ سائلٌ يغلق فوق أعلى إغلاقٍ في سنة، يُشترى قرب إغلاق الجلسة.",
    exit: "وقفٌ متحرّك 12% من أعلى سعرٍ بعد الدخول، أو بعد 40 جلسة.",
    proof: "قِيس على عشر سنين (380 سهماً): متوسط الصفقة +4.8% و+1.5% في النصفين مقابل +1.7% و−1.7% للدخول العشوائي، ونجح في التركيبات الأربع والعشرين كلها. وشراء التراجع في الشركات القوية دون العشوائي.",
    limit: s => (s.hi52?.budget as number) || null },
];

export default function SaqrPaths({ s, owner, market = "us" }: { s: SaqrState; owner: boolean; market?: "us" | "sa" }) {
  const qc = useQueryClient();
  const usd = money(s.ccy);
  const set = useMutation({ mutationFn: (u: Record<string, boolean>) => marketApi.saqrSettings(u, market), onSuccess: r => qc.setQueryData(["saqr", market], r.data.data) });
  return (
    <section className="sqx" data-role="sqx">
      {(market === "sa" ? PATHS_SA : PATHS).map(p => {
        const on = !!(s.settings as any)?.[p.k];
        const lim = p.limit(s);
        return (
          <article key={p.k} className="sqx-card card" data-role="sqx-path" data-path={p.k} data-on={on ? "1" : "0"}>
            <header className="sqx-head">
              <b className="sqx-name">{p.name}</b>
              <span className={"sq-pill " + (on ? "s-open" : "s-closed")}>{on ? "مفعَّل" : "موقوف"}</span>
              {owner && (
                <button type="button" className={(on ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => set.mutate({ [p.k]: !on })} disabled={set.isPending}
                  data-role="sqx-toggle" aria-pressed={on}>
                  {on ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}
                </button>
              )}
            </header>
            <dl className="sqx-rows">
              <div><dt>القاعدة</dt><dd>{p.rule}</dd></div>
              <div><dt>الخروج</dt><dd>{p.exit}</dd></div>
              <div><dt>القياس</dt><dd>{p.proof}</dd></div>
              <div><dt>حدّ الصفقة</dt><dd>{lim ? <Num v={usd(lim, 0)} /> : "غير متوفّر"}</dd></div>
            </dl>
          </article>
        );
      })}
    </section>
  );
}
