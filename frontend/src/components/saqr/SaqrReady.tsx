/* ══ ‏D1216 مسارُ الجاهزية للحساب الأساسيّ ══ (المالك 2026-12-29: «لنضع له مسار نسبة حتى 100% الجاهزية الكاملة / لنحدد كل مشكلة ولنجعل المسار على ثلاث مراحل»)
   سطرٌ واحدٌ بنسبته وشريطه، يُفتح على المراحل الثلاث: الاتّجاه ثمّ العقد ثمّ الخروج — ولكلّ شرطٍ ما أُنجز منه. والنسبةُ من الخادم (‏saqr_ready). */
import type { ReactNode } from "react";
import { Check } from "lucide-react";
import type { ReadyItem, ReadyView } from "./saqr";
import Fold from "./SaqrFold";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const NAMES = { way: "الاتجاه", deal: "اختيار العقد", exit: "الخروج" } as const;
const of = (i: ReadyItem): ReactNode => <><Num v={`${i.n}`} /> من <Num v={`${i.of}`} /></>;
const span = (i: ReadyItem): ReactNode => <Num v={`${i.lo}–${i.hi}%`} />;
/* كلُّ شرطٍ باسمه وما بلغه */
const ITEMS: Record<string, [string, (i: ReadyItem) => ReactNode]> = {
  test: ["نجاح الاختبار 85% فأكثر في كل فترة", span],
  often: ["شراء أو مركز مفتوح في نصف أيام السوق", span],
  live: ["ترشيحات كُتبت قبل الجلسة وأصابت", i => <><Num v={`${i.ok ?? 0}`} /> من <Num v={`${i.of}`} /></>],
  fits: ["عقد يناسب 250$ ويربح بعد العمولة", i => (i.n ? "تحقق" : "لم يتحقق")],
  fill: ["أوامر نُفّذت في السوق", of],
  asks: ["قبول الحساب الأساسي للعقد", i => (i.n ? "تحقق" : "بانتظار الرد")],
  size: ["مراجعة حجم الصفقة", of],
  rule: ["خروج بإغلاق الجلسة دون أمر بيع", i => (i.n ? "تحقق" : "لم يتحقق")],
  paid: ["صفقات حُسمت ودخل مالها الرصيد", of],
  nights: ["ليالي تنفيذ مختلفة", of],
  match: ["مطابقة النتيجة الفعلية للمحسوبة", i => (i.n ? "تحقق" : "بعد اكتمال الصفقات")],
};
const Bar = ({ p }: { p: number }) => <i className="su-goal-b" aria-hidden><i style={{ width: `${p}%` }} /></i>;

export default function SaqrReady({ r }: { r: ReadyView }) {
  return (
    <div className="sr" data-role="su-ready" data-pct={r.pct}>
      <Fold title="الجاهزية للحساب الأساسي" note={<b className="sr-p"><Num v={`${r.pct}%`} /></b>} role="su-ready-fold" under={<Bar p={r.pct} />}>
        <div className="sr-in">
          {r.steps.map((s, n) => (
            <section key={s.k} className="sr-step" data-role="su-ready-step" data-k={s.k}>
              <header><b><Num v={`${n + 1}`} /> {NAMES[s.k]}</b><b><Num v={`${s.pct}%`} /></b><Bar p={s.pct} /></header>
              <ul>
                {s.items.map(i => (
                  <li key={i.k} data-k={i.k} data-on={i.pct >= 100 ? "1" : "0"}>
                    <i aria-hidden>{i.pct >= 100 && <Check size={11} strokeWidth={3} />}</i><span>{ITEMS[i.k]?.[0]}</span><b>{ITEMS[i.k]?.[1](i)}</b>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      </Fold>
    </div>
  );
}
