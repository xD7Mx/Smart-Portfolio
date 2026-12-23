/* ══ ‏D1106 «كشف الحساب» ══ (المالك 2026-12-22: «إخراجُ كشف حسابٍ للصفقات عندما أحتاجه بتصميم تطبيقي الخاصّ ومحدّدَ التاريخ أو كاملاً»)
   يُصدَر من دفتر المحفظة المفتوحة وحدَها، ويُحفظ برقمه كما صدر، ويُفتح في قارئ المتصفّح — ومنه الطباعةُ والحفظ. */
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ChevronLeft, FileText } from "lucide-react";
import { marketApi } from "../../services/api";
import { smoney, tone, useUsBook, type SaqrState } from "./saqr";
import { nyDay } from "./SaqrHeart";
import Fold from "./SaqrFold";

type Row = { no: string; from: string; to: string; full: boolean; issued: string; name: string; n: number; net: number };
type Span = "all" | "month" | "last" | "pick";
const SPANS: [Span, string][] = [["all", "كامل"], ["month", "هذا الشهر"], ["last", "الشهر الماضي"], ["pick", "فترة محددة"]];
const Num = ({ v }: { v: string }) => <bdi dir="ltr" className="tabular-nums">{v}</bdi>;
const dmy = (d: string) => d.slice(0, 10).split("-").reverse().join("/");

/* أيّامُ الفترة بتوقيت نيويورك كما في الدفتر */
function daysOf(k: Span, from: string, to: string): { from?: string; to?: string } {
  const now = nyDay(), y = +now.slice(0, 4), m = +now.slice(5, 7), iso = (t: number) => new Date(t).toISOString().slice(0, 10);
  if (k === "month") return { from: now.slice(0, 8) + "01", to: now };
  if (k === "last") return { from: iso(Date.UTC(y, m - 2, 1)), to: iso(Date.UTC(y, m - 1, 0)) };
  return k === "pick" ? { from, to } : {};
}

/* الصفحةُ تُفتح في لحظة الضغطة نفسِها — والمتصفّحُ يمنع فتحها بعد انتظار (‏D830) */
function blank(): Window | null {
  try {
    const w = window.open("", "_blank");
    if (w) {
      const tk = getComputedStyle(document.documentElement), v = (n: string) => tk.getPropertyValue(n).trim();
      w.document.title = "كشف الحساب";
      w.document.body.style.cssText = `margin:0;display:grid;place-items:center;height:100vh;font:15px system-ui,sans-serif;color:${v("--ink-muted")};background:${v("--bg")}`;
      w.document.body.innerHTML = '<p dir="rtl">يُفتح الكشف…</p>';
    }
    return w;
  } catch { return null; }
}
const show = (w: Window | null, path: string) => { const u = marketApi.apiUrl(path); if (w) w.location.href = u; else window.location.href = u; };
const why = (e: any, or: string) => e?.response?.data?.detail || or;

export default function SaqrStatement({ s }: { s: SaqrState }) {
  const book = useUsBook(), qc = useQueryClient(), key = ["saqr-statements", book], susd = smoney(s.ccy);
  const list = useQuery({ queryKey: key, queryFn: () => marketApi.saqrStatements(book).then(r => (r.data.data || []) as Row[]) });
  const rows = list.data || [], born = nyDay(new Date(s.started)), today = nyDay();
  const [span, setSpan] = useState<Span>("all"), [from, setFrom] = useState(born), [to, setTo] = useState(today);
  const [name, setName] = useState<string | null>(null), [all, setAll] = useState(false), [bad, setBad] = useState<string | null>(null);
  const who = name ?? rows[0]?.name ?? "", wrong = span === "pick" && (!from || !to || from > to);
  const make = useMutation({
    mutationFn: async (w: Window | null) => {
      try { const d = (await marketApi.saqrStatementIssue(book, { ...daysOf(span, from, to), name: who })).data.data; show(w, d.path); } catch (e) { w?.close(); throw e; }
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
    onError: e => setBad(why(e, "تعذّر إصدار الكشف، يُرجى المحاولة مرة أخرى.")),
  });
  const read = useMutation({
    mutationFn: async ({ no, w }: { no: string; w: Window | null }) => {
      try { show(w, (await marketApi.saqrStatementLink(no)).data.data.path); } catch (e) { w?.close(); throw e; }
    },
    onError: e => setBad(why(e, "تعذّر فتح الكشف، يُرجى المحاولة مرة أخرى.")),
  });
  const last = rows[0];
  return (
    <Fold title="كشف الحساب" note={last ? <>آخره <Num v={dmy(last.issued)} /></> : undefined} role="su-stmt">
      <div className="su-st">
        <div className="su-st-p" role="radiogroup" aria-label="فترة الكشف">
          {SPANS.map(([k, t]) => <button key={k} type="button" role="radio" aria-checked={span === k} className={span === k ? "on" : ""} onClick={() => { setSpan(k); setBad(null); }} data-span={k}>{t}</button>)}
        </div>
        <div className="su-det su-st-d" data-open={span === "pick" ? "1" : "0"} aria-hidden={span !== "pick"}><div>
          <div className="su-st-f">
            <label><span className="su-lab">من</span><input className="sp-in" type="date" value={from} min={born} max={today} onChange={e => setFrom(e.target.value)} tabIndex={span === "pick" ? 0 : -1} data-role="su-stmt-from" /></label>
            <label><span className="su-lab">إلى</span><input className="sp-in" type="date" value={to} min={born} max={today} onChange={e => setTo(e.target.value)} tabIndex={span === "pick" ? 0 : -1} data-role="su-stmt-to" /></label>
          </div>
        </div></div>
        <label className="su-st-n"><span className="su-lab">الاسم على الكشف</span><input className="sp-in" type="text" dir="auto" maxLength={80} placeholder="اختياري" value={who} onChange={e => setName(e.target.value)} data-role="su-stmt-name" /></label>
        <button type="button" className="btn-primary sq-btn su-st-go" disabled={make.isPending || wrong} onClick={() => { setBad(null); make.mutate(blank()); }} data-role="su-stmt-go"><FileText size={16} aria-hidden /> {make.isPending ? "يُصدَر الكشف" : "إصدار الكشف"}</button>
        {bad && <p className="sp-err" role="status" data-role="su-stmt-err">{bad}</p>}
        {rows.length > 0 && <div className="su-st-l" data-role="su-stmt-list">
          {(all ? rows : rows.slice(0, 3)).map(r => (
            <button key={r.no} type="button" className="su-st-r" onClick={() => { setBad(null); read.mutate({ no: r.no, w: blank() }); }} data-role="su-stmt-row">
              <span><b><Num v={r.no} /></b><small>{r.full ? "كامل حتى " : <><Num v={dmy(r.from)} /> إلى </>}<Num v={dmy(r.to)} /></small></span>
              <span><b className={tone(r.net)}><Num v={susd(r.net)} /></b><small>{r.n === 0 ? "لا صفقات مغلقة" : <>الصفقات <Num v={`${r.n}`} /></>}</small></span>
              <ChevronLeft size={16} aria-hidden />
            </button>
          ))}
          {rows.length > 3 && <button type="button" className="su-more" onClick={() => setAll(v => !v)}>{all ? "عرض الأحدث" : <>عرض الكل (<Num v={`${rows.length}`} />)</>}</button>}
        </div>}
      </div>
    </Fold>
  );
}
