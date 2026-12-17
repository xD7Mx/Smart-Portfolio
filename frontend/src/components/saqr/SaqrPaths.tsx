/* ══ صقر — المسارات ══ (‏D1036 بأمر المالك 2026-12-15: «أعِد تصميمَ تبويبات صقر كاملةً بواجهةٍ بسيطة»)
   ‏D1079 (المالك 2026-12-17: «اجعل المساراتِ بقائمةٍ قابلةٍ للطيّ ومطويّةٍ تلقائيّاً… وضع أفضلَ سعرٍ ابتدائيٍّ لكلّ مسار»):
   سطرٌ لكلّ مسار — اسمُه وحالُه وحالُ رأس ماله وزرُّ تفعيله — ويُفتح بنقرةٍ على قاعدته وخروجه وقياسه بسطرٍ واحدٍ لكلٍّ.
   والأرقامُ من القياس نفسِه (‏scripts/research/saqr_paths · ‏uoa_rule_probe) — لا تُخمَّن. */
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Play, Pause, ChevronDown } from "lucide-react";
import { marketApi } from "../../services/api";
import { money, type SaqrState } from "./saqr";

const Num = ({ v }: { v: string }) => <bdi dir="ltr" className="tabular-nums">{v}</bdi>;

type P = { k: "trend" | "fwd" | "gap" | "vol" | "hi52"; name: string; rule: string; exit: string; proof: string; limit: (s: SaqrState) => number | null; limLab?: string };
/* ‏D1089 (المالك: «اعتمد 3 بالمئة»): الحدُّ 200$ أو ربعُ المحفظة الصغيرة، ومتى زاد 3٪ منها على 200$ فهو الحدّ — وللتدفّق لليوم كلِّه */
const dayLimit = (s: SaqrState) => Math.round(Math.max(Math.min(200, (s.equity || 0) * 0.25), (s.equity || 0) * 0.03)) || null;
const PATHS: P[] = [
  { k: "fwd", name: "مسار التدفّق", rule: "عقود البيع لأجل يومٍ أو أقل من الصفقات غير الاعتيادية والسوق هابط، وعقدٌ لكل 2,000$ من المحفظة حتى ستة.",
    exit: "عند +300%، وإلا قبل إغلاق يوم الانتهاء، بلا وقف.",
    proof: "22 سنة: +25.5% للصفقة مقابل +0.6% للدخول العشوائي في النصفين، و+105% على أسعار الراصد (331 صفقة).", limit: dayLimit, limLab: "حدّ اليوم" },   /* ‏D1056 · ‏D1089 */
  /* ‏D1077 (المالك 2026-12-17: «الماضي هو دليلُ وإثباتُ المستقبل»): من صفقة المنافس الثاني، مقيسٌ بمعاييرنا */
  { k: "gap", name: "مسار الفجوة", rule: "يفتح SPY أو QQQ أو IWM هابطاً 1% أو أكثر: عقد شراءٍ لأجل اليوم فوق الافتتاح بـ1%، صفقةٌ واحدة في اليوم.",
    exit: "عند ×4، وإلا قبل إغلاق اليوم، بلا وقف.",
    proof: "22 سنة: +48.7% للصفقة في النصفين مقابل −18.5% لكل الأيام، وسنتان بالساعة +31.7% مقابل −34.8%.",
    limit: dayLimit },
  { k: "vol", name: "زخم الحجم", rule: "سهمٌ بحجمٍ فوق 150% من متوسطه في يومٍ صاعد، والسوق صاعدٌ أو الخوف منخفض.",
    exit: "عند +50% أو −50%، وإلا قبل الانتهاء بيومين.",
    proof: "22 سنة: 61 مساراً يتفوّق على الدخول العشوائي في النصفين، ولا شيء عشوائياً.", limit: () => 250 },
  { k: "trend", name: "قاعدة الاتّجاه", rule: "شراءٌ عند السعر لصناديق المؤشرات والقطاعات والسوق صاعد، بأجلٍ أقربه إلى 45 يوماً.",
    exit: "قبل الانتهاء بيومين، بلا هدفٍ ولا وقف.",
    proof: "22 سنة: الفوز 42% ومتوسط الصفقة نحو +11% للصناديق.", limit: s => (s.settings?.per_trade as number) || null },
];

/* ‏D1060: مسارُ صقر السعوديّ — القمّةُ السنوية */
const PATHS_SA: P[] = [
  { k: "hi52", name: "مسار القمّة السنوية", rule: "سهمٌ سائلٌ يغلق فوق أعلى إغلاقٍ في سنة، يُشترى قرب إغلاق الجلسة.",
    exit: "وقفٌ متحرّك 12% من أعلى سعرٍ بعد الدخول، أو بعد 40 جلسة.",
    proof: "عشر سنين (380 سهماً): +4.8% للصفقة و+1.5% في النصفين مقابل +1.7% و−1.7% للعشوائي، وناجحٌ في التركيبات الأربع والعشرين.",
    limit: s => (s.hi52?.budget as number) || null },
];

/* ‏D1079: حالُ رأس المال — بقوّته الكاملة، أو يتدرّج حتى رأس ماله الأمثل (يعمل مخفَّفاً بقاعدة الربع)، أو ينتظره (عقدٌ بكلفةٍ ثابتة) */
function capOf(s: SaqrState, k: string, usd: (v: number, d?: number) => string) {
  const c = s.path_caps?.[k];
  if (!c) return null;
  const full = (s.equity || 0) >= c.full;
  return { full, at: usd(c.full, 0), pill: full ? "بقوّته الكاملة" : (c.mode === "scale" ? "يكتمل عند" : "يبدأ عند"),
    note: c.mode === "scale" ? "ودونه يعمل بحجمٍ مخفَّف" : "ولا يدخل دونه" };
}

export default function SaqrPaths({ s, owner, market = "us" }: { s: SaqrState; owner: boolean; market?: "us" | "sa" }) {
  const qc = useQueryClient();
  const usd = money(s.ccy);
  const [open, setOpen] = useState<string | null>(null);   /* مطويّةٌ كلُّها افتراضاً، ويُفتح واحدٌ في كلّ مرّة */
  const set = useMutation({ mutationFn: (u: Record<string, boolean>) => marketApi.saqrSettings(u, market), onSuccess: r => qc.setQueryData(["saqr", market], r.data.data) });
  return (
    <section className="sqx" data-role="sqx">
      {(market === "sa" ? PATHS_SA : PATHS).map(p => {
        const on = !!(s.settings as any)?.[p.k];
        const lim = p.limit(s);
        const cap = capOf(s, p.k, usd);
        const isOpen = open === p.k;
        const bid = `sqx-b-${market}-${p.k}`;
        return (
          <article key={p.k} className="sqx-card card" data-role="sqx-path" data-path={p.k} data-on={on ? "1" : "0"} data-open={isOpen ? "1" : "0"}>
            <header className="sqx-head">
              <button type="button" className="sqx-sum" onClick={() => setOpen(isOpen ? null : p.k)} aria-expanded={isOpen} aria-controls={bid} data-role="sqx-open">
                <ChevronDown size={16} className="sqx-ic" aria-hidden />
                <b className="sqx-name">{p.name}</b>
                <span className={"sq-pill " + (on ? "s-open" : "s-closed")}>{on ? "مفعَّل" : "موقوف"}</span>
                {cap && <span className={"sq-pill " + (cap.full ? "s-open" : "s-pre")} data-role="sqx-cap" data-full={cap.full ? "1" : "0"}>{cap.pill}{!cap.full && <> <Num v={cap.at} /></>}</span>}
              </button>
              {owner && (
                <button type="button" className={(on ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => set.mutate({ [p.k]: !on })} disabled={set.isPending}
                  data-role="sqx-toggle" aria-pressed={on}>
                  {on ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}
                </button>
              )}
            </header>
            <div className="sqx-body" id={bid} data-role="sqx-body">
              <div>
                <dl className="sqx-rows">
                  <div><dt>القاعدة</dt><dd>{p.rule}</dd></div>
                  <div><dt>الخروج</dt><dd>{p.exit}</dd></div>
                  <div><dt>القياس</dt><dd>{p.proof}</dd></div>
                  <div><dt>{p.limLab || "حدّ الصفقة"}</dt><dd>{lim ? <Num v={usd(lim, 0)} /> : "غير متوفّر"}</dd></div>
                  {cap && <div data-role="sqx-cap-row"><dt>رأس ماله</dt><dd><Num v={cap.at} /> {cap.note}</dd></div>}
                </dl>
              </div>
            </div>
          </article>
        );
      })}
    </section>
  );
}
