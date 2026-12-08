/* ══ أحداثُ الشركة ══ (‏D848 · المالك 2026-11-30)
   «أيقونةٌ داخل الرسم البيانيّ… تقسيم، منحة، توزيع — مثل تريدينج فيو… أو خارجَ الرسم في الصفّ الأوّل للشركة: أضغطها ويطلع جميعُ ما يتعلّق
   بهذه الشركة ممّا يؤثّر على نزول السهم أو طلوعه». فالاثنان: حروفٌ على شموع الرسم (‏ProChart)، وهذا الزرُّ في الصفّ الأوّل بقائمتها كاملة —
   من إفصاحات «تداول» والتوزيعات الفعلية، وما لم يتوفّر مصدرُه يُسمّى «غير متوفّر». */
import { useEffect, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink } from "lucide-react";
import { marketApi } from "../../services/api";

export type CorpEvent = {
  d: string; k: string; label: string; title: string; done: boolean; letter: string | null;
  amount?: number; negative?: boolean; url?: string; upcoming?: boolean;
  /* ‏D855: نتيجةُ إعلان الأرباح — فاقت (up) · دون (down) · في حدود (flat) — ولا لونَ بلا رقم */
  tone?: "up" | "down" | "flat" | null;
  /* ‏D983 (المالك 2026-12-08: «التجزئةُ باسم تجزئة وبجانبها معاملُها الرسميّ مثل تريدنق فيو… والكلامُ غيرُ مفهوم — لازم توضيح»):
     معاملُ التجزئة «3:2» من نصّ الإفصاح (‏null = غيرُ متوفّر)، ومراحلُ العمليّة الواحدة بتواريخها بدلَ حدثٍ لكلّ إعلان */
  factor?: string | null;
  steps?: { d: string; s: string }[];
};
/* مبلغُ التوزيع بعملته للسهم — «1.5 ريال للسهم» لا رقمٌ وحده */
export const perShare = (amount: number, sa: boolean) => `${amount.toLocaleString("en-US", { maximumFractionDigits: 4 })} ${sa ? "ريال" : "دولار"} للسهم`;
export const corpEventsQuery = (symbol: string) => ({
  queryKey: ["corp-events", symbol],
  queryFn: () => marketApi.corpEvents(symbol).then(r => r.data?.data as { events: CorpEvent[]; missing: string[] } | null),
  staleTime: 30 * 60_000, gcTime: 60 * 60_000, retry: 1,
});

/* ‏D865: الأرقامُ بإشاراتها معزولةٌ يساراً-يميناً في السطر العربيّ — كانت «+12.3٪» تُطبع «٪12.3+» (‏D479) */
export function ltrNums(s: string): ReactNode[] {
  return s.split(/([+\-−]?\d[\d,.]*(?:\s?[٪%])?)/).map((x, i) => (i % 2 ? <bdi key={i} dir="ltr">{x}</bdi> : x));
}

const FILTERS: [string, string, (e: CorpEvent) => boolean][] = [
  ["all", "الكلّ", () => true],
  ["cap", "رأس المال", e => ["bonus", "split", "paid", "reduction", "increase"].includes(e.k)],
  ["div", "التوزيعات", e => e.k === "dividend"],
  ["ern", "النتائج", e => e.k === "earnings"],
  ["mat", "جوهريّة", e => e.k === "material"],
];

/* ‏D854 (المالك 2026-12-01: «زرُّ الأحداث يرتّب لنا كلَّ حاجة — ادمج أحداثَ الشركة داخلَه، وتتغيّر مع كلّ شركةٍ أمريكيّة أو سعوديّة»):
   لا زرَّ مستقلّاً بعد اليوم — القائمةُ قسمٌ في لوحة «الأحداث» نفسِها (‏EconEvents)، والرسمُ يرسم أيقوناتِها في حافّته السفلى */
export function CorpEventsList({ symbol }: { symbol: string }) {
  const [f, setF] = useState("all");
  const q = useQuery({ ...corpEventsQuery(symbol), enabled: !!symbol });
  useEffect(() => { setF("all"); }, [symbol]);
  const all = q.data?.events || [];
  const sa = /^\d{4}(\.SR)?$/i.test(symbol);
  const pick = FILTERS.find(x => x[0] === f)![2];
  const rows = all.filter(pick);
  return (
    <div className="ce-wrap" data-role="corp-events">
      <div className="ce-filters" role="tablist" data-role="corp-events-filters">
        {FILTERS.map(([id, name, fn]) => (
          <button key={id} type="button" role="tab" aria-selected={f === id} className={"ce-f" + (f === id ? " on" : "")} onClick={() => setF(id)}>
            {name}<span className="ce-n">{all.filter(fn).length}</span>
          </button>
        ))}
      </div>
      {q.isPending ? (
        <div className="ce-wait" role="status" data-role="corp-events-wait"><i /><i /><i /></div>
      ) : q.isError ? (
        <p className="ce-empty" role="status">تعذّر الاتصالُ بالخادم — أعِد فتحَ اللوحة بعد قليل.</p>
      ) : (
        <>
          {rows.length ? (
            <ul className="ce-list" data-role="corp-events-list">
              {rows.map((e, i) => (
                <li key={`${e.d}-${e.k}-${i}`} className={"ce-row" + (e.negative ? " neg" : "") + (e.upcoming ? " soon" : "")} data-k={e.k}>
                  <span className="ce-ic" aria-hidden="true" data-tone={e.tone || undefined}>{e.letter || "!"}</span>
                  <span className="ce-main">
                    <span className="ce-top">
                      <b className="ce-label">{e.label}</b>
                      {e.factor !== undefined && (e.factor
                        ? <b className="ce-factor" dir="ltr" data-role="ce-factor">{e.factor}</b>
                        : <span className="ce-tag" data-role="ce-factor-na">المعاملُ غير متوفّر</span>)}
                      {e.amount != null && <b className="ce-amt" data-role="ce-amt">{ltrNums(perShare(e.amount, sa))}</b>}
                      {!e.done && <span className="ce-tag">{e.upcoming ? "قادم" : "معلَنٌ لم يُنفَّذ"}</span>}
                      <span className="ce-date" dir="ltr">{e.d}</span>
                    </span>
                    {e.title && e.k !== "dividend" && <span className="ce-title" dir="auto">{ltrNums(e.title)}</span>}
                    {(e.steps?.length ?? 0) > 1 && (
                      <span className="ce-steps" data-role="ce-steps">
                        {e.steps!.map((st, j) => <span key={j}>{st.s} <bdi dir="ltr">{st.d}</bdi></span>)}
                      </span>
                    )}
                  </span>
                  {e.url && (
                    <a className="ce-link" href={e.url} target="_blank" rel="noopener noreferrer" aria-label="الإفصاحُ في تداول" title="الإفصاحُ في تداول">
                      <ExternalLink size={13} />
                    </a>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="ce-empty" data-role="corp-events-empty">لا أحداثَ في هذا القسم.</p>
          )}
          {!!q.data?.missing?.length && (
            <p className="ce-miss" data-role="corp-events-missing">غير متوفّر: {q.data.missing.join(" · ")}</p>
          )}
        </>
      )}
    </div>
  );
}
