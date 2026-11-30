/* ══ أحداثُ الشركة ══ (‏D848 · المالك 2026-11-30)
   «أيقونةٌ داخل الرسم البيانيّ… تقسيم، منحة، توزيع — مثل تريدينج فيو… أو خارجَ الرسم في الصفّ الأوّل للشركة: أضغطها ويطلع جميعُ ما يتعلّق
   بهذه الشركة ممّا يؤثّر على نزول السهم أو طلوعه». فالاثنان: حروفٌ على شموع الرسم (‏ProChart)، وهذا الزرُّ في الصفّ الأوّل بقائمتها كاملة —
   من إفصاحات «تداول» والتوزيعات الفعلية، وما لم يتوفّر مصدرُه يُسمّى «غير متوفّر». */
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { useQuery } from "@tanstack/react-query";
import { CalendarDays, X, ExternalLink } from "lucide-react";
import { marketApi } from "../../services/api";

export type CorpEvent = {
  d: string; k: string; label: string; title: string; done: boolean; letter: string | null;
  amount?: number; negative?: boolean; url?: string; upcoming?: boolean;
};
export const corpEventsQuery = (symbol: string) => ({
  queryKey: ["corp-events", symbol],
  queryFn: () => marketApi.corpEvents(symbol).then(r => r.data?.data as { events: CorpEvent[]; missing: string[] } | null),
  staleTime: 30 * 60_000, gcTime: 60 * 60_000, retry: 1,
});

const FILTERS: [string, string, (e: CorpEvent) => boolean][] = [
  ["all", "الكلّ", () => true],
  ["cap", "رأس المال", e => ["bonus", "split", "paid", "reduction", "increase"].includes(e.k)],
  ["div", "التوزيعات", e => e.k === "dividend"],
  ["mat", "جوهريّة", e => e.k === "material"],
];

export default function CorpEvents({ symbol }: { symbol: string }) {
  const [open, setOpen] = useState(false);
  const [shown, setShown] = useState(false);
  const [f, setF] = useState("all");
  const q = useQuery({ ...corpEventsQuery(symbol), enabled: !!symbol && open });
  useEffect(() => { if (!open) { setShown(false); return; } const id = requestAnimationFrame(() => setShown(true)); return () => cancelAnimationFrame(id); }, [open]);
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopImmediatePropagation(); setOpen(false); } };
    window.addEventListener("keydown", k, true);
    return () => window.removeEventListener("keydown", k, true);
  }, [open]);
  useEffect(() => { setOpen(false); setF("all"); }, [symbol]);
  const all = q.data?.events || [];
  const pick = FILTERS.find(x => x[0] === f)![2];
  const rows = all.filter(pick);
  return (
    <>
      <button type="button" className="btn-ghost ee-btn ce-btn" onClick={() => setOpen(true)} data-role="corp-events-btn"
        title="ما يؤثّر في السهم: التوزيعات والمنح والتقسيم وأحداثُ رأس المال والإفصاحاتُ الجوهرية" aria-label="أحداث الشركة">
        <CalendarDays size={13} /><span className="ce-lbl">أحداث الشركة</span>
      </button>
      {open && createPortal(
        <div className="d7m-modal ee-modal ce-modal" data-shown={shown ? "1" : "0"} role="dialog" aria-label="أحداث الشركة" onClick={() => setOpen(false)} data-role="corp-events">
          <div className="d7m-sheet ee-sheet ce-sheet" onClick={e => e.stopPropagation()}>
            <div className="d7m-head">
              <strong><CalendarDays size={15} className="inline-block align-[-2px] me-1" />أحداثُ الشركة <span className="cr-sym" dir="ltr">{symbol.replace(".SR", "")}</span></strong>
              <button type="button" className="d7m-btn" onClick={() => setOpen(false)} aria-label="إغلاق"><X size={15} /></button>
            </div>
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
              <p className="ce-empty" role="status">تعذّر الاتصالُ بالخادم — أعِد فتحَ القائمة بعد قليل.</p>
            ) : (
              <>
                {rows.length ? (
                  <ul className="ce-list" data-role="corp-events-list">
                    {rows.map((e, i) => (
                      <li key={`${e.d}-${e.k}-${i}`} className={"ce-row" + (e.negative ? " neg" : "") + (e.upcoming ? " soon" : "")} data-k={e.k}>
                        <span className="ce-ic" aria-hidden="true">{e.letter || "!"}</span>
                        <span className="ce-main">
                          <span className="ce-top">
                            <b className="ce-label">{e.label}</b>
                            {e.amount != null && <b className="ce-amt" dir="ltr">{e.amount.toLocaleString("en-US", { maximumFractionDigits: 4 })}</b>}
                            {!e.done && <span className="ce-tag">{e.upcoming ? "قادم" : "معلَنٌ لم يُنفَّذ"}</span>}
                            <span className="ce-date" dir="ltr">{e.d}</span>
                          </span>
                          {e.title && e.k !== "dividend" && <span className="ce-title">{e.title}</span>}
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
        </div>, document.body,
      )}
    </>
  );
}
