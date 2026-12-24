/* ══ ‏D1114 «تنبيهات الراصد» في لوحة «الصفقات» ══ (المالك 2026-12-22: «وين التنبيهات وين الراصد الذي كشف طريقة المنافس»)
   ما رصده صقرٌ اليوم من صفقات الخيارات غير الاعتيادية: عددُها بجهتيها، وأعلاها قيمةً بسعر التنبيه وسعره الآن وأعلى ما بلغه — والأعلى
   ليس سعرَ خروج، فيُعرضان معاً. وما دخله صقرٌ منها مختومٌ به. مطويّةٌ افتراضاً. */
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { marketApi } from "../../services/api";
import CompanyLogo from "../common/CompanyLogo";
import { optionTitle, parseOption } from "../../lib/options";
import { hhmm, px, spct, tone, dday, type SaqrState } from "./saqr";
import Fold from "./SaqrFold";

type Row = { contract: string; symbol: string; type: "put" | "call"; prem: number | null; entry: number; cur: number | null; peak_pct: number | null; now_pct: number | null; at: string };
type Side = { n: number; x2: number; rows: Row[] };
type Today = { date: string | null; at: string | null; put: Side; call: Side };
const Num = ({ v }: { v: string }) => <bdi dir="ltr" className="tabular-nums">{v}</bdi>;
const big = (v: number | null) => (v == null ? "—" : v >= 1e6 ? `$${(v / 1e6).toFixed(1)}M` : `$${Math.round(v / 1e3)}K`);
const nameOf = (r: Row) => { const o = parseOption(r.contract); return o ? optionTitle(o) : r.symbol; };

export default function SaqrAlerts({ s }: { s: SaqrState }) {
  const q = useQuery({ queryKey: ["saqr-alerts"], queryFn: () => marketApi.saqrAlerts().then(r => r.data.data as Today), staleTime: 30_000, refetchInterval: 60_000 });
  const [pick, setPick] = useState<"put" | "call" | null>(null);
  const d = q.data, ok = !!d?.put && !!d?.call && d.put.n + d.call.n > 0;
  const side = pick || (ok && d!.call.n > d!.put.n ? "call" : "put"), v = ok ? d![side] : null;
  const mine = new Set([...s.positions, ...s.closed].map(p => p.contract));
  return (
    <Fold title="تنبيهات الراصد" note={ok ? <><Num v={dday(d!.date + "T12:00:00Z")} /> · <Num v={String(d!.put.n + d!.call.n)} /></> : undefined} role="su-alerts">
      {!v ? <p className="su-empty" data-role="su-alerts-empty">لا توجد تنبيهات حالياً، ويبدأ الرصد مع الجلسة الأمريكية.</p> : <>
        <div className="su-al-seg" role="tablist" aria-label="جهة التنبيهات" data-value={side}>
          <i aria-hidden />
          {(["put", "call"] as const).map(k => <button key={k} type="button" role="tab" aria-selected={side === k} className={side === k ? "on" : ""} onClick={() => setPick(k)} data-side={k}>{k === "put" ? "بيع" : "شراء"} <Num v={String(d![k].n)} /></button>)}
        </div>
        <p className="su-note" data-role="su-alerts-x2">بلغ ضعف سعره منها <Num v={String(v.x2)} /> في أعلى سعرٍ له، والقائمة لأعلاها قيمة.</p>
        <div className="su-tb su-al" key={side} role="table" aria-label="تنبيهات الراصد">
          <div className="su-tr hd" role="row"><span role="columnheader">العقد</span><span role="columnheader" className="su-wide">القيمة</span><span role="columnheader">سعر التنبيه</span><span role="columnheader">الآن</span><span role="columnheader">أعلى ما بلغ</span></div>
          {v.rows.map(r => (
            <div key={r.contract} className="su-tr" role="row" data-role="su-alert-row">
              <span role="cell" className="su-co"><CompanyLogo symbol={r.symbol} size={30} /><span><b><Num v={nameOf(r)} /></b><small>{mine.has(r.contract) ? "دخله صقر · " : ""}<Num v={hhmm(r.at)} /></small></span></span>
              <span role="cell" className="su-wide"><Num v={big(r.prem)} /></span>
              <span role="cell"><Num v={px(r.entry)} /></span>
              <span role="cell" className={"su-res " + tone(r.now_pct)}><b><Num v={spct(r.now_pct)} /></b></span>
              <span role="cell"><Num v={spct(r.peak_pct)} /></span>
            </div>
          ))}
        </div>
      </>}
    </Fold>
  );
}
