/* ══ ‏D1104 «الصفقات» في صقر الأمريكيّ — لوحةٌ واحدة ══ (المالك 2026-12-22: «واجهةُ الصفقات فيها المسارات، اجعلها لوحةً احترافيّة»)
   ما يرصده صقرٌ الآن وعند أيّ سعرٍ يشتري، ثمّ المركزُ المفتوحُ وإدارتُه، ثمّ الصفقاتُ المغلقةُ جدولاً تُفتح صفوفُه على تفصيلها، ثمّ السجلُّ مطويّاً.
   وكانت أربعةَ سطور مساراتٍ وبطاقاتٍ بثلاث مراحل، ثلاثٌ منها لمساراتٍ موقوفة. */
import { Fragment, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronDown } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import { optionTitle, parseOption } from "../../lib/options";
import type { Session } from "../chart/LiveQuote";
import { useLive } from "../chart/LiveQuote";
import { money, smoney, spct, px, dday, stamp, held, tone, sharesOf, byBroker, dipLevels, dipRuns, rngLevels, rngRuns, SPX, type SaqrState, type SPos, type SClosed } from "./saqr";
import { PATH_NAMES, pathOf } from "./SaqrPerf";
import { Position, PendingOrders } from "./SaqrPortfolio";
import { legOf, nyDay } from "./SaqrHeart";
import SaqrLog from "./SaqrLog";
import SaqrAlerts from "./SaqrAlerts";
import { SaqrBooks } from "./SaqrPlans";
import Fold from "./SaqrFold";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const n2 = (v: number | null | undefined) => (v == null ? "—" : v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
/* ‏D1105: النطاقُ باسمه «S&P 500 بين 7,310 و7,380» */
const Name = ({ p }: { p: SPos | SClosed }) => (p.rng ? <><Num v={SPX} /> {p.name}</> : <Num v={nameOf(p)} />);
const nameOf = (p: SPos | SClosed) => { const o = p.kind === "stock" ? null : parseOption(p.contract); return o ? optionTitle(o) : p.symbol; };
/* ‏D1168: كلُّ سطرٍ بشعار أصله كما في مراكز الوسيط */
const Cell = ({ sym, children }: { sym: string; children: ReactNode }) => <><CompanyLogo symbol={sym} size={30} /><span>{children}</span></>;
const symOf = (p: SPos | SClosed) => (p.rng ? "^GSPC" : p.symbol);
const pairOf = (p: SPos | SClosed) => !!p.sides?.[0]?.w;   // ‏D1139: عقدان معاً في الأمر الواحد
const qtyOf = (p: SPos | SClosed): ReactNode => (p.rng && pairOf(p) ? (p.qty === 1 ? "عقدان معاً" : <><Num v={`${2 * p.qty}`} /> {p.qty > 5 ? "عقداً" : "عقود"}</>) : p.rng && p.sides?.length === 1 ? (p.qty === 1 ? "عقد واحد" : p.qty === 2 ? "عقدان" : <><Num v={`${p.qty}`} /> عقود</>) : p.rng ? (p.qty === 1 ? "نطاق واحد" : p.qty === 2 ? "نطاقان" : <><Num v={`${p.qty}`} /> نطاقات</>) : p.kind === "stock" ? <>{sharesOf(p.qty)[0] && <><Num v={sharesOf(p.qty)[0]} /> </>}{sharesOf(p.qty)[1]}</> : <><Num v={`${p.qty}`} /> {p.qty > 2 && p.qty < 11 ? "عقود" : "عقد"}</>);

function Watch({ s, ses }: { s: SaqrState; ses?: Session }) {
  const open = ses?.state === "open", on = dipRuns(s), lv = on ? dipLevels(s.dip) : null;
  const live: Record<string, number | null | undefined> = { QQQ: useLive(open ? "QQQ" : null).data?.price, SPY: useLive(open ? "SPY" : null).data?.price };
  const rng = rngRuns(s), rl = rng ? rngLevels(s.rng) : null, sp = useLive(open && rng ? "^GSPC" : null).data?.price, rx = legOf(SPX, (open && rl && sp) || rl?.px, rl?.skip ? null : rl?.line, "rng");
  const at = lv?.at || (on ? s.dip?.next_at : null) || rl?.at;
  /* ‏D1114: والراصدُ باتّجاه اليوم في محفظة التجارب — حركةُ السوق كما قرأتها آخرُ دورةٍ اليوم، وسببُ الدخول أو الامتناع */
  const uoa = !!s.settings?.fwd && !!s.settings?.day, f = uoa && s.fwd && nyDay(new Date(s.fwd.at)) === nyDay() ? s.fwd : null, mv = f?.move ?? null;
  return (
    <section className="su-sec" data-role="su-watch">
      <header className="su-h"><h3>الرصد</h3>
        <span className="su-note">{on || rng ? at && <>القرار <Num v={at} /></> : "صقر متوقف"}</span></header>
      <div className="su-tb su-tw" role="table" aria-label="ما يرصده صقر">
        <div className="su-tr hd" role="row"><span role="columnheader">المؤشر</span><span role="columnheader">السعر</span><span role="columnheader">سعر الشراء</span><span role="columnheader">يبقى</span></div>
        {rng && (
          <div className="su-tr" role="row" data-role="su-watch-row" data-idx="SPX">
            <span role="cell" className="su-co"><Cell sym="^GSPC"><b><Num v={SPX} /></b><small>{rl?.avg == null || rx.px == null ? "غير متوفّر" : rx.px > rl.avg ? "سوق صاعد" : "سوق هابط"} · {rl?.skip ? "لا شراء قبل عطلة طويلة" : <>يشتري {s.acct === "live" || (s.equity || 0) < 400 ? "عقداً" : "نطاقاً"}</>}</small></Cell></span>
            <span role="cell"><Num v={n2(rx.px)} /></span>
            <span role="cell"><b><Num v={n2(rx.at)} /></b></span>
            <span role="cell" className="su-away"><b><Num v={rx.away == null ? "—" : `${rx.away.toFixed(1)}%`} /></b><i aria-hidden><i style={{ width: `${rx.fill * 100}%` }} /></i></span>
          </div>
        )}
        {(on || !rng) && (["QQQ", "SPY"] as const).map(i => {
          const x = lv?.idx[i], l = legOf(i, (open && lv && live[i]) || x?.px, x?.buy_at);
          return (
            <div key={i} className="su-tr" role="row" data-role="su-watch-row" data-idx={i}>
              <span role="cell" className="su-co"><Cell sym={i}><b><Num v={i} /></b><small>{x?.up == null ? "غير متوفّر" : x.up ? "سوق صاعد" : "سوق هابط"}{x?.fund && <> · يشتري <Num v={x.fund} /></>}</small></Cell></span>
              <span role="cell"><Num v={n2(l.px)} /></span>
              <span role="cell"><b><Num v={n2(l.at)} /></b></span>
              <span role="cell" className="su-away"><b><Num v={l.away == null ? "—" : `${l.away.toFixed(1)}%`} /></b><i aria-hidden><i style={{ width: `${l.fill * 100}%` }} /></i></span>
            </div>
          );
        })}
        {uoa && (
          <div className="su-tr" role="row" data-role="su-watch-row" data-idx="UOA">
            <span role="cell"><b>تنبيهات الراصد</b><small>{f?.want ? `عقود ${f.want === "put" ? "بيع" : "شراء"} باتجاه اليوم` : "تنتظر اتجاه اليوم"}</small></span>
            <span role="cell"><Num v={mv == null ? "—" : `${mv > 0 ? "+" : ""}${mv.toFixed(2)}%`} /></span>
            <span role="cell"><b><Num v="±0.30%" /></b></span>
            <span role="cell" className="su-away"><b><Num v={mv == null ? "—" : `${Math.max(0, 0.3 - Math.abs(mv)).toFixed(2)}%`} /></b><i aria-hidden><i style={{ width: `${mv == null ? 0 : Math.min(1, Math.abs(mv) / 0.3) * 100}%` }} /></i></span>
          </div>
        )}
      </div>
      {f && !f.today && <p className="su-exit" data-role="su-uoa-why">{f.why || "لا تنبيه يوافق حد اليوم حتى الآن."}</p>}
    </section>
  );
}

function OpenTrade({ p, s, owner, i, onChart, open }: { p: SPos; s: SaqrState; owner: boolean; i: number; onChart: (c: string) => void; open: boolean }) {
  const usd = money(s.ccy), susd = smoney(s.ccy), sp = useLive(p.rng && open ? "^GSPC" : null).data?.price ?? s.rng?.px;
  return (
    <article className="su-pos" data-role="su-pos" data-path={pathOf(p)}>
      <header>
        <CompanyLogo symbol={symOf(p)} size={38} />
        <span className="su-pos-t"><b><Name p={p} /></b><small>{qtyOf(p)} · {PATH_NAMES[pathOf(p)]}{byBroker(p) ? <> · نُفّذ في <Num v="IBKR" /></> : null}</small></span>
        <span className={"su-pl " + tone(p.pl)} data-role="su-pos-pl"><b><Num v={spct(p.pl_pct)} /></b><small><Num v={susd(p.pl)} /></small></span>
      </header>
      {/* ‏D1105: النطاقُ يُحسم وحده — فما يُعرض ربحُه وخسارتُه المعروفان ووقتُ حسمه، ولا أوامرَ عليه */}
      {p.rng ? <><dl className="su-facts" data-role="su-pos-rng">
        <div><dt>{p.sides?.length === 1 ? "الربح إن تحقّق" : "الربح داخل النطاق"}</dt><dd className={tone(p.win)}><Num v={susd(p.win)} /></dd></div>
        <div><dt>{pairOf(p) ? "أكبر خسارة" : p.sides?.length === 1 ? "الخسارة إن لم يتحقّق" : "الخسارة خارجه"}</dt><dd className={tone(p.loss)}><Num v={susd(p.loss)} /></dd></div>
        <div><dt>يُحسم</dt><dd><Num v={stamp(p.close)} /></dd></div>
        <div><dt>الكلفة</dt><dd><Num v={usd(p.cost)} /></dd></div>
        <div><dt>القيمة الآن</dt><dd><Num v={usd(p.value)} /></dd></div>
        <div><dt><Num v={SPX} /></dt><dd><Num v={n2(sp)} /></dd></div>
      </dl><p className="su-exit" data-role="su-exit">يُحسم وحده بإغلاق المؤشر في جلسته.</p></> : <>
      <dl className="su-facts">
        <div><dt>سعر الشراء</dt><dd><Num v={px(p.entry_px)} /></dd></div>
        <div><dt>السعر الآن</dt><dd><Num v={px(p.bid)} /></dd></div>
        <div><dt>القيمة</dt><dd><Num v={usd(p.value)} /></dd></div>
        <div><dt>الكلفة</dt><dd><Num v={usd(p.cost)} /></dd></div>
        <div><dt>الدخول</dt><dd><Num v={stamp(p.opened)} /></dd></div>
        <div><dt>{p.dip && p.mode === "calm" && !p.owner ? "الدفعات" : "المدة"}</dt><dd>{p.dip && p.mode === "calm" && !p.owner ? <><Num v={`${p.n ?? 1}`} /> من <Num v="4" /></> : held(p.opened)}</dd></div>
      </dl>
      <p className="su-exit" data-role="su-exit">{p.owner ? "الخروج بأوامرك على المركز."
        : p.dip ? (p.mode === "calm" ? "الخروج عند الارتداد والمركز رابح." : <>الخروج في أول يومٍ يُغلق فيه المركز رابحاً، أو بعد <Num v="10" /> جلسات.</>)
        : "الخروج بقاعدة مساره."}</p>
      <Fold title="إدارة المركز" note="الرسم والأوامر والإغلاق" role="su-manage"><Position p={p} owner={owner} onChart={onChart} i={i} market="us" ccy={s.ccy} bare /></Fold></>}
    </article>
  );
}

function ClosedRow({ c, s }: { c: SClosed; s: SaqrState }) {
  const usd = money(s.ccy), susd = smoney(s.ccy);
  const [open, setOpen] = useState(false);
  const fees = (c.fee_in ?? 0) + (c.fee_out ?? 0);
  return (
    <Fragment>
      <button type="button" className="su-tr" onClick={() => setOpen(v => !v)} aria-expanded={open} data-role="su-closed-row" data-tone={tone(c.pl) || "flat"}>
        <span className="su-co"><Cell sym={symOf(c)}><b><Name p={c} /></b><small><Num v={dday(c.closed)} /></small></Cell></span>
        <span className="su-wide">{qtyOf(c)}</span>
        <span><Num v={px(c.entry_px)} /></span>
        <span><Num v={px(c.exit_px)} /></span>
        <span className="su-wide">{held(c.opened, c.closed)}</span>
        <span className={"su-res " + tone(c.pl)}><b><Num v={spct(c.pl_pct)} /></b><small><Num v={susd(c.pl)} /></small></span>
        <ChevronDown size={15} className="su-row-i" aria-hidden />
      </button>
      <div className="su-det" data-open={open ? "1" : "0"} aria-hidden={!open} data-role="su-closed-det"><div>
        <dl className="su-facts">
          <div><dt>الدخول</dt><dd><Num v={stamp(c.opened)} /></dd></div>
          <div><dt>الخروج</dt><dd><Num v={stamp(c.closed)} /></dd></div>
          <div><dt>الكمية</dt><dd>{qtyOf(c)}</dd></div>
          <div><dt>الكلفة</dt><dd><Num v={usd(c.cost)} /></dd></div>
          <div><dt>الحصيلة</dt><dd><Num v={usd(c.proceeds)} /></dd></div>
          <div><dt>العمولات</dt><dd>{c.fee_in == null && c.fee_out == null ? <span className="su-na">غير متوفّر</span> : <Num v={usd(fees)} />}</dd></div>
        </dl>
        <p className="su-exit">{PATH_NAMES[pathOf(c)]} · {c.reason_ar} · {byBroker(c) ? <>نُفّذت في <Num v="IBKR" /></> : c.replay ? `على تاريخ السوق${c.rng ? "، وسعر العقد محسوب" : ""}` : "محاكاة بأسعار السوق"}</p>
      </div></div>
    </Fragment>
  );
}

export default function SaqrTrades({ s, owner, ses }: { s: SaqrState; owner: boolean; ses?: Session }) {
  const nav = useNavigate(), susd = smoney(s.ccy);
  const onChart = (c: string) => { try { localStorage.setItem("sp_room_symbol", c); } catch { /* */ } nav("/watchlist"); };
  const [all, setAll] = useState(false);
  const rows = all ? s.closed : s.closed.slice(0, 8);
  const avg = s.closed.length ? s.closed.reduce((a, c) => a + (c.pl_pct || 0), 0) / s.closed.length : null;
  const held1 = s.positions.length > 0;
  const open = (
    <section className="su-sec" data-role="su-open">
      <header className="su-h"><h3>المراكز المفتوحة</h3>{s.positions.length > 1 && <span className="su-note"><Num v={`${s.positions.length}`} /></span>}</header>
      {held1 ? s.positions.map((p, i) => <OpenTrade key={p.id} p={p} s={s} owner={owner} i={i} onChart={onChart} open={ses?.state === "open"} />)
        : <p className="su-empty" data-role="su-open-empty">لا توجد مراكز مفتوحة حالياً.</p>}
    </section>
  );
  return (
    <div className="su-trades" data-role="su-trades">
      {/* المركزُ المفتوحُ أوّلاً متى وُجد، وإلا فما يرصده صقر */}
      {held1 && open}
      <Watch s={s} ses={ses} />
      <PendingOrders s={s} owner={owner} />
      {!held1 && open}
      <section className="su-sec" data-role="su-closed">
        <header className="su-h"><h3>الصفقات المغلقة</h3>{s.replay && <span className="su-note" data-role="su-replay">على تاريخ السوق منذ <Num v={s.replay.from.split("-").reverse().join("/")} /></span>}</header>
        {s.n_closed > 0 && <dl className="su-facts four" data-role="su-closed-sum">
          <div><dt>عددها</dt><dd><Num v={`${s.n_closed}`} /></dd></div>
          <div><dt>نسبة الفوز</dt><dd><Num v={s.win_rate == null ? "—" : `${s.win_rate.toFixed(0)}%`} /></dd></div>
          <div><dt>متوسط الصفقة</dt><dd className={tone(avg)}><Num v={spct(avg)} /></dd></div>
          <div><dt>صافي النتيجة</dt><dd className={tone(s.realized)}><Num v={susd(s.realized)} /></dd></div>
        </dl>}
        {s.closed.length ? <>
          <div className="su-tb su-tc">
            <div className="su-tr hd"><span>الصفقة</span><span className="su-wide">الكمية</span><span>الشراء</span><span>البيع</span><span className="su-wide">المدة</span><span>النتيجة</span><i /></div>
            {rows.map(c => <ClosedRow key={c.id + c.closed} c={c} s={s} />)}
          </div>
          {s.closed.length > 8 && <button type="button" className="su-more" onClick={() => setAll(v => !v)} data-role="su-closed-all">{all ? "عرض الأحدث" : <>عرض الكل (<Num v={`${s.closed.length}`} />)</>}</button>}
        </> : <p className="su-empty" data-role="su-closed-empty">لا توجد صفقات مغلقة حالياً.</p>}
      </section>
      <SaqrBooks s={s} />
      <SaqrAlerts s={s} />
      <Fold title="السجل" note={s.log[0] ? <>آخره <Num v={stamp(s.log[0].at)} /></> : undefined} role="su-log">
        {s.log.length ? <SaqrLog log={s.log} /> : <p className="su-empty">لا توجد أحداث حالياً.</p>}
      </Fold>
    </div>
  );
}
