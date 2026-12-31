/* ══ ‏D1232 «جهة السوق» أوّلُ «الصفقات» ══ (المالك 2026-12-30: «وفي الصفقات ضع هناك راصد العقود وخلي اللوحة أقل تشتت، بدل كلمة راصد العقود ضع جملة جهة السوق…
   بدلاً 10 فوق خليها 10 شراء 27 بيع»، و«عند عدم الاتفاق يذكر محايد أو أيام العرضية أو الركود»)
   الكلمةُ والعددان وصندوقا المؤشّر ووقتُ آخر قراءة — كلَّ دقيقةٍ من الخادم (‏market_side). وتحتها أبرزُ عقود الجهة وحدَها، والباقي كلُّه مطويّ:
   أرقامُ الراصد وتنبيهاتُه كاملةً (‏D1114 · ‏D1222). والأعلى الذي بلغه العقدُ ليس سعرَ خروج، فيُعرض معه ما يحفظه الوقفُ المتحرّك أو ما خرج به. */
import { useState, type CSSProperties } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Minus } from "lucide-react";
import { marketApi } from "../../services/api";
import CompanyLogo from "../common/CompanyLogo";
import StatusMark from "../common/StatusMark";
import type { Session } from "../chart/LiveQuote";
import { statusView } from "../../lib/marketStatus";
import { optionTitle, parseOption } from "../../lib/options";
import { dailyRuns, hhmm, px, spct, tone, dday, SIDE_AR, type MktSide, type SaqrState } from "./saqr";
import { BellBar, Mini, pulseOf, useBell } from "./SaqrHeart";
import Fold from "./SaqrFold";

type Kind = "put" | "call";
type Row = { contract: string; symbol: string; type: Kind; prem: number | null; entry: number; cur: number | null; peak_pct: number | null; now_pct: number | null; at: string; go?: boolean; mv?: number | null; tr?: { state: "on" | "out"; pct: number } | null };
type Side = { n: number; x2: number; rows: Row[]; prem: number; fit: number; go: number; won: [number, number]; best: Row[] };
type Today = { date: string | null; at: string | null; put: Side; call: Side; cap: number | null; side: MktSide | null };
const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const big = (v: number | null) => (v == null ? "—" : v >= 1e6 ? `$${(v / 1e6).toFixed(1)}M` : `$${Math.round(v / 1e3)}K`);
const nameOf = (r: Row) => { const o = parseOption(r.contract); return o ? optionTitle(o) : r.symbol; };
const NAME = { put: "بيع", call: "شراء" } as const;
/* ‏D1228: عقدٌ رمزُه نفسُه ضدّ اتجاهه ليس من الأبرز — يبقى في القائمة الكاملة وحدها */
const none = (v: Side) => (v.fit ? "لا يوجد عقد يوافق حركة سهمه حالياً." : "لا يوجد عقد يناسب الرصيد.");

/* صندوقُ المؤشّر بميزان قراءاته: صاعداً أو هابطاً أو متردّداً */
function Fund({ sym, v }: { sym: string; v: number }) {
  const I = v > 0 ? ArrowUp : v < 0 ? ArrowDown : Minus;
  return <span className="su-ms-f" data-role="radar-fund" data-idx={sym} data-t={v > 0 ? "up" : v < 0 ? "dn" : "flat"} aria-label={`${sym} ${v > 0 ? "صاعد" : v < 0 ? "هابط" : "متردد"}`}><I size={14} strokeWidth={3} aria-hidden /><Num v={sym} /></span>;
}

/* ‏D1234 (المالك 2026-12-30: «ضع فونيكس صقر البطاقة البنفسجية في تبويب الصفقات والغِ الصفَّ فوقها حتى تُدمج بشكلٍ أنظف»): نابضاً بحاله، وسببُ ما لم يُشترَ سطرٌ واحدٌ متى وُجد */
function Board({ s, m, ses }: { s: SaqrState; m: MktSide | null | undefined; ses?: Session }) {
  const p = dailyRuns(s) ? pulseOf(s, ses?.state === "open", [], null) : null;
  const st = !ses ? null : ses.state === "open" || ses.state === "pre" || ses.state === "holiday" ? ses.state : "closed", sv = statusView(st), bell = useBell(ses);
  return (
    <div className="hero su-ms" data-role="radar" data-side={m?.word || "none"} data-beat={p?.beat || undefined} style={p ? { "--beat": `${p.beat || 4.8}s` } as CSSProperties : undefined}>
      <header className="hero-h">{p && <Mini size={64} live={p.beat > 0} />}<h2>جهة السوق</h2>{sv && <span className="su-ms-s" data-role="radar-state" data-state={st}><span><StatusMark status={st} size={9} /> {st === "holiday" ? "عطلة" : sv.label}</span>{bell && <small data-role="radar-left">{bell.left}</small>}</span>}</header>
      {bell?.part != null && <BellBar ses={ses!} part={bell.part} />}
      {m ? <>
        <div className="pulse-n"><span className="hero-n" data-role="radar-side" key={m.word}>{SIDE_AR[m.word]}</span>
          <span className="su-ms-fs"><Fund sym="SPY" v={m.spy} /><Fund sym="QQQ" v={m.qqq} /></span></div>
        <div className="pulse-b" data-role="radar-breadth">
          <div aria-hidden><i style={{ width: `${(m.up / m.n) * 100}%` }} /></div>
          <p><span><b dir="ltr">{m.up}</b> شراء</span><span><b dir="ltr">{m.n - m.up}</b> بيع</span></p>
        </div>
        <p className="pulse-s"><span data-role="radar-at">آخر تحديث <Num v={m.today ? hhmm(m.at) : `${dday(m.at)} ${hhmm(m.at)}`} /></span></p>
      </> : <p data-role="radar-none">تظهر الجهة بعد نصف ساعة من افتتاح السوق الأمريكي.</p>}
      {p?.note && <p className="su-ms-w" data-role="radar-note" key={p.mode}>{p.note}</p>}
    </div>
  );
}

export default function SaqrAlerts({ s, ses }: { s: SaqrState; ses?: Session }) {
  const q = useQuery({ queryKey: ["saqr-alerts"], queryFn: () => marketApi.saqrAlerts().then(r => r.data.data as Today), staleTime: 30_000, refetchInterval: 60_000 });
  const [pick, setPick] = useState<Kind | null>(null), [all, setAll] = useState(false), [open, setOpen] = useState(false);
  /* ‏D1250 (المالك 2026-12-30: «لا أستطيع تمرير القائمة، تظهر فقط أول كم تنبيه وليس الكل»): العشرةُ الأولى للوحة، والقائمةُ كلُّها متى فُتحت */
  const f = useQuery({ queryKey: ["saqr-alerts", "full"], queryFn: () => marketApi.saqrAlerts(true).then(r => r.data.data as Today), staleTime: 30_000, refetchInterval: 60_000, enabled: open });
  const d = f.data?.date === q.data?.date && f.data ? f.data : q.data, ok = !!d?.put && !!d?.call && d.put.n + d.call.n > 0, m = s.side ?? d?.side, now = m?.today && (m.word === "call" || m.word === "put") ? m.word : null;
  if (!ok) return <section className="su-radar" data-role="su-radar"><Board s={s} m={m} ses={ses} /></section>;
  const side = pick || now || (d.call.n > d.put.n ? "call" : "put"), v = d[side], fits = d.cap != null, rows = all ? v.rows : v.rows.length >= v.n ? v.rows.filter(r => r.go) : v.best, top = now ? d[now].best.slice(0, 3) : [];
  const mine = new Set([...s.positions, ...s.closed].map(p => p.contract));
  return (
    <section className="su-radar" data-role="su-radar">
      <Board s={s} m={m} ses={ses} />
      {top.length > 0 && <div className="pulse-two one" data-role="radar-tops"><div><h3>أبرز عقود ال{NAME[now!]}</h3><ul>
        {top.map(r => <li key={r.contract} data-role="radar-top"><CompanyLogo symbol={r.symbol} size={24} /><span><Num v={nameOf(r)} /> <Num v={`$${Math.round(r.entry * 100)}`} className="su-rd-px" /></span><b className={tone(r.now_pct)} dir="ltr">{spct(r.now_pct)}</b></li>)}
      </ul></div></div>}
      <Fold title="تنبيهات الراصد" note={<><Num v={dday(d.date + "T12:00:00Z")} /> · <Num v={String(d.put.n + d.call.n)} /></>} role="su-alerts" onOpen={() => setOpen(true)}>
        <dl className="pulse-sec su-rd-facts" data-role="radar-facts">
          <div><dt>قيمة عقود الشراء</dt><dd><b><Num v={big(d.call.prem)} /></b></dd></div>
          <div><dt>قيمة عقود البيع</dt><dd><b><Num v={big(d.put.prem)} /></b></dd></div>
          {(["call", "put"] as const).map(k => <div key={k}><dt>عقود {NAME[k]} رابحة</dt><dd>{d[k].won[1] ? <><b><Num v={String(d[k].won[0])} /></b> من <Num v={String(d[k].won[1])} /><Num className="su-rd-pc" v={`${Math.round((d[k].won[0] / d[k].won[1]) * 100)}%`} /></> : "لم تصل أسعارها بعد"}</dd></div>)}
          {fits && <div><dt>المناسب للرصيد</dt><dd><b><Num v={String(d.call.fit + d.put.fit)} /></b> حتى <Num v={`$${Math.round(d.cap! * 100)}`} /> للعقد</dd></div>}
        </dl>
        <div className="su-al-seg" role="tablist" aria-label="جهة التنبيهات" data-value={side}>
          <i aria-hidden />
          {(["put", "call"] as const).map(k => <button key={k} type="button" role="tab" aria-selected={side === k} className={side === k ? "on" : ""} onClick={() => setPick(k)} data-side={k}>{NAME[k]} <Num v={String(d[k].n)} /></button>)}
        </div>
        {v.go < v.n && <button type="button" className="su-al-fit" aria-pressed={all} onClick={() => setAll(x => !x)} data-role="su-alerts-fit">{all ? <>عرض المناسب (<Num v={String(v.go)} />)</> : <>عرض الكل (<Num v={String(v.n)} />)</>}</button>}
        {rows.length ? <div className="su-tb su-al" key={side + (all ? "a" : "f")} role="table" aria-label="تنبيهات الراصد" data-role="su-alerts-list" tabIndex={0}>
          <div className="su-tr hd" role="row"><span role="columnheader">العقد</span><span role="columnheader" className="su-wide">القيمة</span><span role="columnheader">سعر التنبيه</span><span role="columnheader">الآن</span><span role="columnheader">أعلى ما بلغ</span></div>
          {rows.map(r => (
            <div key={r.contract} className="su-tr" role="row" data-role="su-alert-row">
              <span role="cell" className="su-co"><CompanyLogo symbol={r.symbol} size={30} /><span><b><Num v={nameOf(r)} /></b><small>{mine.has(r.contract) ? "دخله صقر · " : ""}<Num v={hhmm(r.at)} />{r.mv != null && <> · <span className="su-mv" data-role="su-alert-mv">السهم <Num v={spct(r.mv, 2)} /></span></>}</small></span></span>
              <span role="cell" className="su-wide"><Num v={big(r.prem)} /></span>
              <span role="cell"><Num v={px(r.entry)} /></span>
              <span role="cell" className={"su-res " + tone(r.now_pct)}><b><Num v={spct(r.now_pct)} /></b></span>
              <span role="cell" className={"su-res " + tone(r.peak_pct)}><b><Num v={spct(r.peak_pct)} /></b>{r.tr && <small data-role="su-alert-tr" data-state={r.tr.state}>{r.tr.state === "out" ? "خرج " : "وقفه "}<Num v={spct(r.tr.pct)} /></small>}</span>
            </div>
          ))}
        </div> : <p className="su-empty" data-role="su-alerts-none">{none(v)}</p>}
      </Fold>
    </section>
  );
}
