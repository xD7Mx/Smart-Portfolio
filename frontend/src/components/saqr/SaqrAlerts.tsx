/* ══ ‏D1114 · ‏D1222 «راصد العقود» في لوحة «الصفقات» ══ (المالك 2026-12-22: «وين التنبيهات وين الراصد الذي كشف طريقة المنافس»)
   ما رصده صقرٌ اليوم من صفقات الخيارات غير الاعتيادية بجهتيها. والأعلى الذي بلغه العقدُ ليس سعرَ خروج، فيُعرض معه ما يحفظه الوقفُ المتحرّك أو ما خرج به.
   (المالك 2026-12-29: «اجعل للراصد لوحة مثل نبض السوق تبين التفاصيل المهمة»): لوحتُه بأصناف بطاقة النبض نفسِها — جهةُ السوق من اتفاق الشركات الكبرى ووقتُ آخر
   قراءة، ثمّ أعلى عقود الجهتين ممّا يتّسع له الرصيد، ثمّ أرقامُه، والقائمةُ كاملةً مطويّةٌ تحتها. */
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { marketApi } from "../../services/api";
import CompanyLogo from "../common/CompanyLogo";
import StatusMark from "../common/StatusMark";
import type { Session } from "../chart/LiveQuote";
import { statusView } from "../../lib/marketStatus";
import { optionTitle, parseOption } from "../../lib/options";
import { hhmm, px, spct, tone, dday, type SaqrState } from "./saqr";
import Fold from "./SaqrFold";

type Kind = "put" | "call";
type Row = { contract: string; symbol: string; type: Kind; prem: number | null; entry: number; cur: number | null; peak_pct: number | null; now_pct: number | null; at: string; mv?: number | null; tr?: { state: "on" | "out"; pct: number } | null };
type Side = { n: number; x2: number; rows: Row[]; prem: number; fit: number; go: number; won: [number, number]; best: Row[] };
type Today = { date: string | null; at: string | null; put: Side; call: Side; cap: number | null; side: { up: number; n: number; hit: [string, Kind, number] | null; lean: number | null; to: Kind | null; need: number; odds?: [number, number]; wait: boolean } | null };
const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const big = (v: number | null) => (v == null ? "—" : v >= 1e6 ? `$${(v / 1e6).toFixed(1)}M` : `$${Math.round(v / 1e3)}K`);
const nameOf = (r: Row) => { const o = parseOption(r.contract); return o ? optionTitle(o) : r.symbol; };
const NAME = { put: "بيع", call: "شراء" } as const;
/* ميلُ العقود القائمة قرب السعر: متى غلب فيها الشراءُ هدأت الحركةُ وتآكلت عقودُ اليوم الواحد، ومتى غلب البيعُ اتّسعت (‏H025) */
const pace = (v: number | null | undefined) => (v == null ? "غير متوفّر" : v >= 0.3 ? "تُهدّئ الحركة" : v < 0 ? "تسمح بحركة واسعة" : "معتدلة");

/* ‏D1228: عقدٌ رمزُه نفسُه ضدّ اتجاهه ليس من الأعلى — يبقى في القائمة الكاملة وحدها */
const none = (v: Side) => (v.fit ? "لا يوجد عقد يوافق حركة سهمه حالياً." : "لا يوجد عقد يناسب الرصيد.");

function Top({ v, title }: { v: Side; title: string }) {
  const rows = v.best;
  return (
    <div><h3>{title}</h3><ul>
      {rows.slice(0, 3).map(r => <li key={r.contract} data-role="radar-top"><CompanyLogo symbol={r.symbol} size={24} /><span><Num v={nameOf(r)} /> <Num v={`$${Math.round(r.entry * 100)}`} className="su-rd-px" /></span><b className={tone(r.now_pct)} dir="ltr">{spct(r.now_pct)}</b></li>)}
      {!rows.length && <li className="su-rd-none">{none(v)}</li>}
    </ul></div>
  );
}

export default function SaqrAlerts({ s, ses }: { s: SaqrState; ses?: Session }) {
  const q = useQuery({ queryKey: ["saqr-alerts"], queryFn: () => marketApi.saqrAlerts().then(r => r.data.data as Today), staleTime: 30_000, refetchInterval: 60_000 });
  const [pick, setPick] = useState<Kind | null>(null), [all, setAll] = useState(false);
  const d = q.data, ok = !!d?.put && !!d?.call && d.put.n + d.call.n > 0;
  const st = !ses ? null : ses.state === "open" || ses.state === "pre" || ses.state === "holiday" ? ses.state : "closed", sv = statusView(st);
  if (!ok) return (
    <section className="su-radar" data-role="su-radar">
      <div className="hero" data-role="radar"><header className="hero-h"><h2>راصد العقود</h2></header>
        <p data-role="su-alerts-empty">لا توجد تنبيهات حالياً، ويبدأ الرصد مع الجلسة الأمريكية.</p></div>
    </section>
  );
  const hit = d.side?.hit, to = d.side?.to, side = pick || hit?.[1] || to || (d.call.n > d.put.n ? "call" : "put"), v = d[side], fits = d.cap != null, rows = all ? v.rows : v.best;
  const part = d.side ? Math.round((100 * Math.max(d.side.up, d.side.n - d.side.up)) / d.side.n) : 0;
  const mine = new Set([...s.positions, ...s.closed].map(p => p.contract)), won = [0, 1].map(i => d.put.won[i] + d.call.won[i]);
  return (
    <section className="su-radar" data-role="su-radar">
      <div className="hero" data-role="radar">
        <header className="hero-h"><h2>راصد العقود</h2></header>
        <div className="pulse-n">
          <div><small>جهة السوق اليوم</small><span className="hero-n" data-role="radar-side" data-side={hit?.[1] || "none"} data-to={to || "none"}>{hit ? NAME[hit[1]] : to ? `أقرب إلى ال${NAME[to]}` : d.side ? "متعادلة" : "لم تُقرأ بعد"}</span></div>
          {(hit || to) && <b className="chg" dir="ltr" data-up={(hit?.[1] || to) === "call" ? "1" : "0"}>{hit ? hit[2] : part}%</b>}
        </div>
        {d.side && <div className="pulse-b" data-role="radar-breadth">
          <div aria-hidden><i style={{ width: `${d.side.up / d.side.n * 100}%` }} /></div>
          <p><span><b dir="ltr">{d.side.up}</b> فوق سعر الافتتاح</span><span><b dir="ltr">{d.side.n - d.side.up}</b> تحته</span></p>
          <p data-role="radar-wait">{!hit && <span>{d.side.wait ? "تُسجل الجهة عند " : "لم تبلغ الجهة اليوم "}<b dir="ltr">{d.side.need}%</b></span>}{d.side.odds && <span>أصابت سابقاً في <b dir="ltr">{d.side.odds[0]}%</b> من الأيام</span>}</p>
        </div>}
        <p className="pulse-s"><span>{sv && <><StatusMark status={st} size={9} /> {sv.label}</>}</span><span data-role="radar-at">آخر تحديث <Num v={`${dday(d.at)} ${hhmm(d.at)}`} /></span></p>
      </div>
      <div className="pulse-two">
        <Top title="أعلى عقود الشراء" v={d.call} /><Top title="أعلى عقود البيع" v={d.put} />
      </div>
      <dl className="pulse-sec su-rd-facts" data-role="radar-facts">
        <div><dt>قيمة عقود الشراء</dt><dd><b><Num v={big(d.call.prem)} /></b></dd></div>
        <div><dt>قيمة عقود البيع</dt><dd><b><Num v={big(d.put.prem)} /></b></dd></div>
        {fits && <div><dt>المناسب للرصيد</dt><dd><b><Num v={String(d.call.fit + d.put.fit)} /></b> حتى <Num v={`$${Math.round(d.cap! * 100)}`} /> للعقد</dd></div>}
        <div><dt>بلغ ضعف سعره</dt><dd><b><Num v={String(d.call.x2 + d.put.x2)} /></b> من <Num v={String(d.call.n + d.put.n)} /></dd></div>
        <div><dt>ربح بالوقف المتحرك</dt><dd>{won[1] ? <><b><Num v={String(won[0])} /></b> من <Num v={String(won[1])} /></> : "لم يُحسم عقد بعد"}</dd></div>
        <div><dt>سيولة العقود</dt><dd>{pace(d.side?.lean)}</dd></div>
      </dl>
      <Fold title="تنبيهات الراصد" note={<><Num v={dday(d.date + "T12:00:00Z")} /> · <Num v={String(d.put.n + d.call.n)} /></>} role="su-alerts">
        <div className="su-al-seg" role="tablist" aria-label="جهة التنبيهات" data-value={side}>
          <i aria-hidden />
          {(["put", "call"] as const).map(k => <button key={k} type="button" role="tab" aria-selected={side === k} className={side === k ? "on" : ""} onClick={() => setPick(k)} data-side={k}>{NAME[k]} <Num v={String(d[k].n)} /></button>)}
        </div>
        {v.go < v.n && <button type="button" className="su-al-fit" aria-pressed={all} onClick={() => setAll(x => !x)} data-role="su-alerts-fit">{all ? <>عرض المناسب (<Num v={String(v.go)} />)</> : <>عرض الكل (<Num v={String(v.n)} />)</>}</button>}
        {rows.length ? <div className="su-tb su-al" key={side + (all ? "a" : "f")} role="table" aria-label="تنبيهات الراصد">
          <div className="su-tr hd" role="row"><span role="columnheader">العقد</span><span role="columnheader" className="su-wide">القيمة</span><span role="columnheader">سعر التنبيه</span><span role="columnheader">الآن</span><span role="columnheader">أعلى ما بلغ</span></div>
          {rows.map(r => (
            <div key={r.contract} className="su-tr" role="row" data-role="su-alert-row">
              <span role="cell" className="su-co"><CompanyLogo symbol={r.symbol} size={30} /><span><b><Num v={nameOf(r)} /></b><small>{mine.has(r.contract) ? "دخله صقر · " : ""}<Num v={hhmm(r.at)} />{r.mv != null && <> · <span className="su-mv" data-role="su-alert-mv">السهم <Num v={spct(r.mv, 2)} /></span></>}</small></span></span>
              <span role="cell" className="su-wide"><Num v={big(r.prem)} /></span>
              <span role="cell"><Num v={px(r.entry)} /></span>
              <span role="cell" className={"su-res " + tone(r.now_pct)}><b><Num v={spct(r.now_pct)} /></b></span>
              <span role="cell" className={"su-res " + tone(r.peak_pct)}><b><Num v={spct(r.peak_pct)} /></b>{r.tr && <small data-role="su-alert-tr" data-state={r.tr.state}>{r.tr.state === "out" ? "خرج " : "محفوظ "}<Num v={spct(r.tr.pct)} /></small>}</span>
            </div>
          ))}
        </div> : <p className="su-empty" data-role="su-alerts-none">{none(v)}</p>}
      </Fold>
    </section>
  );
}
