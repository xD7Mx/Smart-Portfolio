/* ══ ‏D1066: حسابُ IBKR التجريبيّ في «المحفظة» — مرآةٌ للقراءة ══
   المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
   ما يُعرض هو ما أكّدته IBKR لا ما نواه صقر: بلا ربطٍ لا تظهر البطاقة، والانقطاعُ يُقال بسببه، وآخرُ قراءةٍ تُعرض بوقتها موسومةً بها،
   والغائبُ «غير متوفّر» لا رقمٌ مقدَّر. وهي للمالك وحده (‏/market/saqr/broker). */
import { useRef, useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowDownLeft, ArrowUpRight, Bot, Link2, Link2Off, Radar, RefreshCw } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import IbkrMark from "../common/IbkrMark";
import SaqrEmblem from "./SaqrEmblem";
import { useAuthStore } from "../../store/authStore";
import { marketApi } from "../../services/api";
import { optionTitle, dayMonth } from "../../lib/options";
import { BookCtx, useBroker, useSaqr, money, smoney, tone, hhmm, stamp, type BrokerView, type BkContract, type CvdView, type DrillIdx, type FastView, type HuntView, type PlansView, type SleeveAgg } from "./saqr";
import Fold from "./SaqrFold";
import Toggle from "../common/Toggle";
import SaqrHeart from "./SaqrHeart";
import SaqrTrades from "./SaqrTrades";
import SaqrStatement from "./SaqrStatement";
import SaqrPaths from "./SaqrPaths";
import Settings from "./SaqrSettings";
import type { Session } from "../chart/LiveQuote";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const NA = () => <span className="sqb-na">غير متوفّر</span>;
const NEAR = 150_000;   // ‏D1168: خمسُ قراءاتٍ دوريةٍ فائتةٍ قبل أن يُقال الانقطاع
const Idx = () => <CompanyLogo symbol="^GSPC" size={38} />;

const isoDay = (e: string | null) => (e && /^\d{8}$/.test(e) ? `${e.slice(0, 4)}-${e.slice(4, 6)}-${e.slice(6, 8)}` : null);
/* ‏D1105: عقدُ النطاق (‏XSPBW) بما يعنيه لا برمزه: ‏C يدفع عند درجته فأعلى و‏P دونها — ودرجتُه عُشرُ نقاط المؤشّر */
const isBin = (c: BkContract) => c.sym === "XSPBW" && c.strike != null && !!c.right;
const title = (c: BkContract): ReactNode => {
  const d = isoDay(c.expiry);
  if (c.sec === "BAG") return <>عقدان معاً على <Num v="S&P 500" /></>;
  if (isBin(c)) { const k = <Num v={(c.strike! * 10).toLocaleString("en-US")} />; return <><Num v="S&P 500" /> {c.right === "C" ? <>عند {k} فأعلى</> : <>دون {k}</>}</>; }
  return c.sec === "OPT" && c.strike != null && c.right && d
    ? optionTitle({ root: c.sym, strike: c.strike, type: c.right === "C" ? "call" : "put", expiry: d })
    : c.sym;
};
const sub = (c: BkContract) => {
  const d = isoDay(c.expiry);
  if (isBin(c)) return d ? `عقد نطاق · ${dayMonth(d)}` : "عقد نطاق";
  if (c.sec === "BAG") return "عقدان معاً";
  return c.sec === "OPT" ? (d ? `عقد خيار · ${dayMonth(d)}` : "عقد خيار") : c.sec === "STK" ? "سهم" : c.sec;
};
/* ‏D1127: السهمُ إلى الداخل شراءٌ وإلى الخارج بيع — والمركزُ بشعار أصله */
const Side = ({ s }: { s: string }) => { const sell = SIDE[s] === "بيع"; return <span className="bk-ic" data-side={sell ? "out" : "in"} aria-hidden>{sell ? <ArrowUpRight size={17} /> : <ArrowDownLeft size={17} />}</span>; };
const SIDE: Record<string, string> = { BOT: "شراء", BUY: "شراء", SLD: "بيع", SELL: "بيع" };
/* ‏D1067: حالُ الأمر في سجلّ IBKR بالعربية — وما لا يُعرف يُعرض كما جاء */
const STATUS: Record<string, string> = { Filled: "منفَّذ", Cancelled: "ملغى", ApiCancelled: "ملغى", Inactive: "غير نشط", Submitted: "مُرسَل",
  PreSubmitted: "بانتظار التفعيل", PendingSubmit: "قيد الإرسال", PendingCancel: "قيد الإلغاء" };
const OTYPE: Record<string, string> = { MKT: "بسعر السوق", MOC: "بسعر الإغلاق", STP: "وقف", TRAIL: "وقفٌ متحرّك" };
const LIMIT: Record<string, string> = { LMT: "محدَّد عند", LOC: "بسعر الإغلاق في حدّ" };
/* ‏D1137: العقدان معاً يُحصَّل فرقُهما، وسعرُ أمرهما عند IBKR بالسالب — فيُقال ما حُصِّل */
const got = (c: { sec: string }, v: number) => c.sec === "BAG" && v < 0;
/* ‏IBKR تعطي متوسّطَ تكلفة العقد مضروباً في مضاعفه (100) وسعرَه السوقيَّ للسهم الواحد — فيُعرضان بوحدةٍ واحدة */
const perUnit = (p: { sec: string; mult: number | null; avg: number | null }) => (p.avg == null ? null : p.sec === "OPT" && p.mult ? p.avg / p.mult : p.avg);

/* ‏D1071: علامةُ الأمر — صقر · المختبر · امتحان · صيد — وما بلا علامةٍ أمرٌ للمالك نفسه */
const TAGS: Record<string, string> = { main: "صقر", test: "امتحان", hunt: "صيد", flow: "التدفق", fast: "الخطة السريعة", cvd: "CVD D7M" };
const tag = (ref: string | null) => {
  const r = String(ref || "");
  if (!r.startsWith("saqr:")) return null;
  const k = r.split(":")[1] || "";
  return <span className="sq-pill s-closed sqb-tag" data-role="sqb-tag">{TAGS[k] ?? "المختبر"}</span>;
};

/* ‏D1071 · ‏D1072: الحصص — نتائجُها من تنفيذات IBKR (حصّةُ صقر بجانب محفظته المقيسة، وحصصُ المختبر بقاعدتها) */
function Sleeve({ name, a, susd }: { name: string; a: SleeveAgg; susd: (v: number) => string }) {
  return (
    <li className="bk-row flat" data-role="sqb-sleeve">
      <span><b>{name}</b><small>نُفّذ <Num v={`${a.filled}`} /> من <Num v={`${a.sent}`} /> · مغلقة <Num v={`${a.closed}`} />{a.closed > 0 && <>، رابحة <Num v={`${a.wins}`} /></>}{a.open > 0 && <> · مفتوحة <Num v={`${a.open}`} /></>}</small></span>
      <span className="e"><b className={tone(a.pl)}><Num v={susd(a.pl)} /></b></span>
    </li>
  );
}

/* ‏D1130 (المالك 2026-12-23: «لا تتردّد الآن»): العقدُ اليوميُّ على الحساب التجريبيّ — كم عمليةً متتاليةً نظيفةً من الثلاثين وفي كم ليلة (‏D1158)، وآخرُ العقود بثمنها وما دفعت، والنظريُّ في مقابل الفعليّ مطويّاً */
const NIGHT: Record<string, string> = { retry: "قيد الإرسال", sent: "في السوق", held: "بانتظار الحسم", missed: "لم يُشترَ", refused: "رُفض", lost: "ليس في الحساب", done: "حُسم" };
function Compare({ c, usd, susd }: { c: NonNullable<DrillIdx["cmp"]>; usd: (v: number) => string; susd: (v: number) => string }) {
  return (
    <Fold title="الربح النظري والفعلي" note={<b className={tone(c.actual)}><Num v={susd(c.actual)} /></b>} role="sqb-cmp">
      <dl className="su-facts sqb-cmp">
        <div><dt>النظري</dt><dd className={tone(c.theory)}><Num v={susd(c.theory)} /></dd></div>
        <div><dt>الفعلي</dt><dd className={tone(c.actual)}><Num v={susd(c.actual)} /></dd></div>
        <div><dt>الفرق</dt><dd className={tone(c.actual - c.theory)}><Num v={susd(c.actual - c.theory)} /></dd></div>
        <div><dt>نُفّذ</dt><dd><Num v={`${c.filled}`} /> من <Num v={`${c.sent}`} /></dd></div>
        <div><dt>لم يُشترَ</dt><dd><Num v={`${c.unfilled}`} /></dd></div>
        <div><dt>رُفض</dt><dd><Num v={`${c.refused}`} /></dd></div>
        <div><dt>العمولات</dt><dd><Num v={usd(c.fee)} /></dd></div>
        <div><dt>الليالي المستقلة</dt><dd><Num v={`${c.by.length}`} /></dd></div>
        <div><dt>العرض والطلب</dt><dd>{c.live ? <>لحظيان في <Num v={`${c.live}`} /> من <Num v={`${c.sent}`} /></> : c.late ? "متأخران ربع ساعة" : "غير متوفرين"}</dd></div>
      </dl>
      {c.dev && (
        <>
          <p className="su-note sqb-dev">انحراف الثمن عن المحسوب لكل أمر</p>
          <dl className="su-facts sqb-cmp">
            <div><dt>المتوسط</dt><dd><Num v={susd(c.dev.mean)} /></dd></div>
            <div><dt>الوسيط</dt><dd><Num v={susd(c.dev.p50)} /></dd></div>
            <div><dt>المئين 90</dt><dd><Num v={susd(c.dev.p90)} /></dd></div>
          </dl>
        </>
      )}
      <p className="su-note sqb-dev">نتيجة كل ليلة وحدها</p>
      <ul className="bk-rows" data-role="sqb-by">
        {c.by.map(b => (
          <li key={b.date} className="bk-row flat">
            <span><b>{dayMonth(b.date)}</b><small>نُفّذ <Num v={`${b.filled}`} /> من <Num v={`${b.sent}`} />{b.dev != null && <> · متوسط الانحراف <Num v={susd(b.dev)} /></>}</small></span>
            <span className="e">{b.done ? <><b className={tone(b.actual)}><Num v={susd(b.actual)} /></b><small>النظري <Num v={susd(b.theory)} /></small></> : <small>بانتظار الحسم</small>}</span>
          </li>
        ))}
      </ul>
    </Fold>
  );
}
function Nightly({ d, usd, susd }: { d: DrillIdx; usd: (v: number) => string; susd: (v: number) => string }) {
  return (
    <section className="bk-panel" data-role="sqb-drill-idx">
      <header className="su-h"><h3>امتحان العقد اليومي</h3><span className="bk-of"><b><Num v={`${d.clean}`} /></b> من <Num v={`${d.need}`} /></span></header>
      <ol className="su-steps bk-steps many" aria-hidden>{Array.from({ length: d.need }, (_, i) => <li key={i} className={i < d.clean ? "on" : ""} />)}</ol>
      <p className="su-note" data-role="sqb-nights-n">الليالي المكتملة <Num v={`${d.nights}`} /> من <Num v={`${d.need_nights}`} /></p>
      {d.rows.length > 0 && (
        <ul className="bk-rows" data-role="sqb-nights">
          {d.rows.map(r => (
            <li key={`${r.exp}-${r.k}`} className="bk-row" data-state={r.state}>
              <Idx />
              <span><b><Num v="S&P 500" /> عند <Num v={r.k.toLocaleString("en-US")} /> فأعلى</b>
                <small>جلسة {dayMonth(r.exp)}</small>{r.px != null && <small>الكلفة <Num v={usd(r.px * 100)} /> والمحسوبة <Num v={usd(r.est * 100)} /></small>}</span>
              <span className="e">{r.pl != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>{r.paid ? <>دفع <Num v={usd(r.paid)} /></> : "لم يدفع"}</small></> : <small>{NIGHT[r.state]}</small>}</span>
            </li>
          ))}
        </ul>
      )}
      {d.cmp && <Compare c={d.cmp} usd={usd} susd={susd} />}
      <p className="su-exit">{d.done ? "اكتمل الامتحان، وتليه مراجعة مستقلة. لا ينتقل صقر إلى الحساب الأساسي إلا بموافقتك." : d.why || "خمسة أوامر على S&P 500 كل ليلة قبيل الإغلاق، في كل أمر عقدان، وتُحسم بإغلاق الجلسة التالية."}</p>
    </section>
  );
}

/* ‏D1131 (المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… يقتنص عقوداً وتنجح بكلّ ثقة»): صيدُ رادارنا على الحساب التجريبيّ — عقدٌ كلَّ يومٍ على شركة، بثمنه وما بِيع به */
const HUNT: Record<string, string> = { new: "قيد الإرسال", sent: "قيد الشراء", open: "مفتوح", exits: "مفتوح", "open-noexit": "مفتوح", closing: "قيد البيع", unfilled: "لم يُشترَ", skipped: "فات وقته", error: "لم يكتمل" };
function Hunt({ d, usd, susd, role, name, children }: { d: HuntView; usd: (v: number) => string; susd: (v: number) => string; role: string; name: string; children: ReactNode }) {
  return (
    <section className="bk-panel" data-role={role}>
      <header className="su-h"><h3>{name}</h3>
        {d.n > 0 && <span className="bk-of"><b className={tone(d.pl)}><Num v={susd(d.pl)} /></b> · رابحة <Num v={`${d.wins}`} /> من <Num v={`${d.n}`} /></span>}</header>
      {d.rows.length > 0 && (
        <ul className="bk-rows" data-role={`${role}s`}>
          {d.rows.map(r => (
            <li key={`${r.date}-${r.sym}`} className="bk-row" data-state={r.state}>
              <CompanyLogo symbol={r.sym} size={38} />
              <span><b>{optionTitle({ root: r.sym, strike: r.strike, type: r.type === "put" ? "put" : "call", expiry: r.expiry })}</b>
                <small>{dayMonth(r.date)}{r.px != null && <> · الثمن <Num v={usd(r.px * 100)} /></>}</small></span>
              <span className="e">{r.pl != null && r.out != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>بِيع بـ<Num v={usd(r.out * 100)} /></small></> : <small>{HUNT[r.state]}</small>}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="su-exit">{children}</p>
    </section>
  );
}

/* ‏D1160 (المالك 2026-12-24: «لو كان أخضر يقدّم الكول على البوت أو العكس… ابنِ مسار CVD D7M»): رصيدُ الأخضر من 250$، ونتيجةُ الأحمر وحدَها، وآخرُ الأيّام بلونها */
function Cvd({ d, usd, susd }: { d: CvdView; usd: (v: number) => string; susd: (v: number) => string }) {
  const sum = (s: CvdView["green"]) => s.n ? <><span className={tone(s.pl)}><Num v={susd(s.pl)} /></span><small>رابحة <Num v={`${s.wins}`} /> من <Num v={`${s.n}`} /></small></> : <small>لا صفقات بعد</small>;
  return (
    <section className="bk-panel" data-role="sqb-cvd">
      <header className="su-h"><h3>مسار <Num v="CVD D7M" /></h3><span className="bk-of"><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></span></header>
      <dl className="su-facts sqb-cvd2" data-role="sqb-cvd-sum">
        <div><dt><i className="sqb-hue green" aria-hidden />الأخضر</dt><dd>{sum(d.green)}</dd></div>
        <div><dt><i className="sqb-hue red" aria-hidden />الأحمر</dt><dd>{sum(d.red)}</dd></div>
      </dl>
      {d.rows.length > 0 && (
        <ul className="bk-rows" data-role="sqb-cvds">
          {d.rows.map(r => (
            <li key={`${r.date}-${r.side}`} className="bk-row" data-state={r.state}>
              {r.side === "green" ? <Idx /> : <CompanyLogo symbol="SPY" size={38} />}
              <span><b><i className={`sqb-hue ${r.side}`} aria-hidden />{r.side === "green" ? <><Num v="S&P 500" /> عند <Num v={r.k.toLocaleString("en-US")} /> فأعلى</> : <>بوت <Num v="SPY" /> عند <Num v={r.k.toLocaleString("en-US")} /></>}</b>
                <small>{dayMonth(r.date)}{r.by === "div" && <> · تباعد <Num v="RSI" /></>}{r.px != null && <> · الكلفة <Num v={usd(r.px * 100 * r.qty)} /></>}</small></span>
              <span className="e">{r.pl != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>{!r.paid ? "لم يدفع" : r.side === "green" ? <>دفع <Num v={usd(r.paid)} /></> : <>بِيع بـ<Num v={usd(r.paid)} /></>}</small></> : <small>{(r.side === "green" ? NIGHT : HUNT)[r.state]}</small>}</span>
            </li>
          ))}
        </ul>
      )}
      {d.past.length > 0 && (
        <Fold title="الدورات السابقة" note={<Num v={`${d.past.length}`} />} role="sqb-cvd-past">
          <ul className="bk-rows">{d.past.map(p => <li key={p.n} className="bk-row flat"><span><b>الدورة <Num v={`${p.n}`} /></b><small>{ENDED[p.how]} · {dayMonth(p.end)}</small></span><span className="e">{p.value == null ? <NA /> : <b className={tone(p.value - d.start)}><Num v={usd(p.value)} /></b>}</span></li>)}</ul>
        </Fold>
      )}
      <p className="su-exit">{d.why || "الأخضر لون المؤشر قبل الظهر بتوقيت نيويورك، أو تباعد RSI مع الترند في أسبوع صاعد حتى الثانية، ويشتري عقدين على S&P 500 حتى الإغلاق. والأحمر عقد بوت واحد في أسبوع هابط، ونتيجته منفصلة عن الرصيد."}</p>
    </section>
  );
}

/* ‏D1154 (المالك 2026-12-24: «شغّل الخطة السريعة على الحساب التجريبي»): مالُ الدورة بين بدايتها وهدفها، وجلساتُها الباقية، وآخرُ أوامرها ونتائجُ ما قبلها */
const ENDED: Record<string, string> = { goal: "بلغت الهدف", out: "نفد رصيدها", time: "انتهت جلساتها", lost: "انقطع الاتصال" };
function Fast({ d, usd, susd }: { d: FastView; usd: (v: number) => string; susd: (v: number) => string }) {
  const at = Math.max(0, Math.min(1, d.value / d.goal));
  return (
    <section className="bk-panel" data-role="sqb-fast">
      <header className="su-h"><h3>الخطة السريعة</h3><span className="bk-of"><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.goal)} /></span></header>
      <div className="bk-run" role="img" aria-label={`رصيد الخطة ${usd(d.value)} من هدف ${usd(d.goal)}`}>
        <i style={{ transform: `scaleX(${at})` }} /><em style={{ insetInlineStart: `${(d.start / d.goal) * 100}%` }} /></div>
      {d.rows.length > 0 && (
        <ul className="bk-rows" data-role="sqb-fasts">
          {d.rows.map(r => (
            <li key={r.date} className="bk-row" data-state={r.state}>
              <Idx />
              <span><b><Num v="S&P 500" /> عند <Num v={r.k.toLocaleString("en-US")} /> فأعلى</b>
                <small>جلسة {dayMonth(r.exp)}{r.px != null && <> · الكلفة <Num v={usd(r.px * 100 * r.qty)} /></>}</small></span>
              <span className="e">{r.pl != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>{r.paid ? <>دفع <Num v={usd(r.paid)} /></> : "لم يدفع"}</small></> : <small>{NIGHT[r.state]}</small>}</span>
            </li>
          ))}
        </ul>
      )}
      {d.past.length > 0 && (
        <ul className="bk-rows" data-role="sqb-rounds">
          {d.past.map(r => (
            <li key={r.n} className="bk-row flat">
              <span><b>الدورة <Num v={`${r.n}`} /></b><small>{ENDED[r.how]} · {dayMonth(r.end)}</small></span>
              <span className="e">{r.value == null ? <NA /> : <b className={tone(r.value - d.start)}><Num v={usd(r.value)} /></b>}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="su-exit">{d.why || (d.on ? <>الدورة <Num v={`${d.n}`} />: بقيت <Num v={`${d.left}`} /> من <Num v={`${d.days}`} /> جلسة لبلوغ الهدف.</> : <>تبدأ الدورة <Num v={`${d.n}`} /> برصيد <Num v={usd(d.start)} /> قبيل إغلاق الجلسة القادمة.</>)}</p>
    </section>
  );
}

/* ‏D1169 (المالك 2026-12-24: «أضف لوحة المقارنة»): كلُّ خطّةٍ من 250$ نحو 1,000$ في سطرٍ — الأربحُ أوّلاً، والشريطُ رصيدُها من هدفها وعلامتُه بدايتُها */
const PLAN: Record<string, { name: ReactNode; ic: ReactNode }> = {
  fast: { name: "الخطة السريعة", ic: <Idx /> },
  green: { name: <><i className="sqb-hue green" aria-hidden /><Num v="CVD D7M" /> الأخضر</>, ic: <Idx /> },
  red: { name: <><i className="sqb-hue red" aria-hidden /><Num v="CVD D7M" /> الأحمر</>, ic: <CompanyLogo symbol="SPY" size={38} /> },
  flow: { name: "بوت التدفق المؤكد", ic: <CompanyLogo symbol="SPY" size={38} /> },
  hunt: { name: "صيد العقود الرخيصة", ic: <span className="bk-ic" data-side="in" aria-hidden><Radar size={18} /></span> },
};
function Plans({ d, usd, susd }: { d: PlansView; usd: (v: number) => string; susd: (v: number) => string }) {
  return (
    <section className="bk-panel" data-role="sqb-plans">
      <header className="su-h"><h3>مقارنة الخطط</h3><span className="bk-of">من <Num v={usd(d.start)} /> إلى <Num v={usd(d.goal)} /></span></header>
      <ul className="bk-rows">
        {d.rows.map(r => (
          <li key={r.key} className="bk-row bk-plan" data-key={r.key}>
            {PLAN[r.key].ic}
            <span><b>{PLAN[r.key].name}</b>
              <small>{r.n ? <>رابحة <Num v={`${r.wins}`} /> من <Num v={`${r.n}`} /></> : r.open ? "أول صفقة مفتوحة" : "بانتظار أول صفقة"}{r.cycle > 1 && <> · الدورة <Num v={`${r.cycle}`} /></>}{(r.hit > 0 || r.value >= d.goal) && " · بلغت الهدف"}</small>
              {r.short > 0 && <small data-role="sqb-short">صفقات لم يكفِها الرصيد: <Num v={`${r.short}`} /></small>}
              {r.unknown > 0 && <small>صفقات نتيجتها غير متوفّرة: <Num v={`${r.unknown}`} /></small>}</span>
            <span className="e"><b><Num v={usd(r.value)} /></b>{(r.n > 0 || r.pl !== 0) && <small>{r.cycle > 1 && "منذ البداية "}<Num v={susd(r.pl)} className={tone(r.pl)} /></small>}</span>
            <div className="bk-run" data-t={tone(r.value - d.start)} role="img" aria-label={`الرصيد ${usd(r.value)} من هدف ${usd(d.goal)}`}>
              <i style={{ transform: `scaleX(${Math.max(0, Math.min(1, r.value / d.goal))})` }} /><em style={{ insetInlineStart: `${(d.start / d.goal) * 100}%` }} /></div>
          </li>
        ))}
      </ul>
    </section>
  );
}

/* ‏D1122 (المالك 2026-12-23: «ضع خيارَ أمانٍ سويتش لفكّ الربط عندما أدخل بنفسي أو سويتش لوقف الأوامر ذاتية القيادة للحساب»): مفتاحا الأمان في شاشة
   الحساب نفسِه — الربطُ (جلسةُ صقر في IBKR)، والأوامرُ الآليّة وسببُ إيقافها. (وكان مفتاحُ الأوامر في «الإعدادات» منذ ‏D1091 والحسابُ تبويباً في صقر) */
function Safety({ held, onLink }: { held: string | null; onLink: () => void }) {
  const owner = useAuthStore((st: any) => st.isOwner);
  const v = useBroker(!!owner).data;
  const sl = useSaqr("us").data?.sleeves;
  const qc = useQueryClient();
  const toggle = useMutation({ mutationFn: (on: boolean) => marketApi.saqrSettings({ broker: on }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  const [err, setErr] = useState("");
  const link = useMutation({ mutationFn: (on: boolean) => marketApi.saqrBrokerLink(on), onMutate: () => setErr(""),
    onSuccess: (r, on) => { const st = r.data.data; qc.setQueryData(["saqr", "us"], st); qc.setQueryData(["saqr-broker"], (o: any) => (o ? { ...o, health: { ...o.health, held: st?.sleeves?.held ?? null } } : o)); if (on) onLink(); setTimeout(() => qc.invalidateQueries({ queryKey: ["saqr-broker"] }), on ? 15e3 : 2500); },
    onError: (e: any) => setErr(e?.response?.data?.detail || "تعذّر تغيير الربط، والحال كما كانت.") });
  if (!owner || !v?.linked || !sl) return null;
  const orders = !(v.health?.live && v.health?.readonly !== false), stay = (sl.main?.open || 0) > 0 && (!!held || (orders && !sl.on));   // ‏D1101: الأساسيُّ للقراءة — لا أوامرَ تُوقَف
  return (
    <section className="bk-panel" data-role="sqb-switch">
      <header className="su-h"><h3>الأمان</h3></header>
      <div className="bk-sw" data-role="sqb-link" data-on={held ? "0" : "1"}>
        <span className="bk-ic" aria-hidden>{held ? <Link2Off size={18} /> : <Link2 size={18} />}</span>
        <span className="bk-sw-l">الربط بالحساب<small>{link.isPending ? "ينفَّذ الآن…" : held ? <>مفصول منذ <Num v={hhmm(held)} />. ادخل حسابك بنفسك، ثم أعد الربط</> : "افصله قبل أن تدخل حسابك بنفسك"}</small></span>
        <span data-role="sqb-link-toggle"><Toggle checked={!held} onChange={x => link.mutate(x)} disabled={link.isPending} label={<span className="sr-only">الربط بالحساب</span>} /></span>
      </div>
      {orders && <div className="bk-sw" data-role="sqb-on" data-on={sl.on && !held ? "1" : "0"}>
        <span className="bk-ic" aria-hidden><Bot size={18} /></span>
        <span className="bk-sw-l">أوامر صقر الآلية<small>{held ? "متوقفة حتى يعود الربط" : sl.on ? "يشتري صقر ويبيع في الحساب وحده" : "لا يرسل صقر أي أمر إلى الحساب"}</small></span>
        <span data-role="sqb-toggle"><Toggle checked={sl.on} onChange={v2 => toggle.mutate(v2)} disabled={toggle.isPending || !!held} label={<span className="sr-only">أوامر صقر الآلية</span>} /></span>
      </div>}
      {err && <p className="sqb-err" role="alert" data-role="sqb-link-err">{err}</p>}
      {stay && <p className="sqb-err" data-role="sqb-stay">في الحساب مركز اشتراه صقر، ولن يبيعه حتى {held ? "تعيد الربط" : "تفعّل الأوامر"}.</p>}
      {sl.paused && sl.why && <p className="sqb-err" data-role="sqb-paused">{sl.why}</p>}
    </section>
  );
}

/* ‏D1127: ما الذي رُبط وبأيّ صلاحية — كما تقوله البوّابة، والغائبُ «غير متوفّر» */
function Facts({ v, snap }: { v: NonNullable<ReturnType<typeof useBroker>["data"]>; snap: BrokerView["snapshot"] }) {
  const rows: [string, ReactNode][] = [["نوع الحساب", v.health?.live ? "أساسي" : "تجريبي"], ["رقم الحساب", snap ? <Num v={snap.account} /> : <NA />],
    ["الصلاحية", v.health?.readonly !== false ? "قراءة فقط" : "قراءة وأوامر"], ["بداية الاتصال", v.connected && v.health?.since ? <Num v={stamp(v.health.since)} /> : <NA />]];
  return (
    <section className="bk-panel" data-role="sqb-facts">
      <header className="su-h"><h3>بيانات الربط</h3></header>
      <dl className="bk-figs">{rows.map(([k, x]) => <div key={k}><dt>{k}</dt><dd className="sm">{x}</dd></div>)}</dl>
    </section>
  );
}

/* ‏D1133: دفترُ الحساب الأساسيّ — ما ينتظره صقرٌ فيه وصفقاتُه ومساراه وقيمتُه — يُعرض هنا مع حسابه، وما يُؤمر به يذهب إليه لا إلى محفظة صقر */
const Main = ({ role, children }: { role: string; children: ReactNode }) => <BookCtx.Provider value="us"><div className="bk-main" data-role={role}>{children}</div></BookCtx.Provider>;

export default function SaqrBroker({ tab = "dash", nav, ses }: { tab?: "dash" | "trade" | "rules"; nav?: ReactNode; ses?: Session }) {
  const owner = useAuthStore((st: any) => st.isOwner);
  const q = useBroker(!!owner);
  const v = q.data;
  const sq = useSaqr("us").data;
  /* ‏D1091 (المالك: «بدل جملة لم تردّ البوّابة في وقتها — حالةُ الاتّصال، وبنفس الصفّ زرُّ تحديثٍ يدويّ»): متّصلٌ ⇐ يُقرأ الحسابُ الآن،
     ومنقطعٌ ⇐ تُعاد البوّابةُ بدخولٍ جديد (نحو دقيقتين) ويُتابَع حتى تتّصل */
  const [retry, setRetry] = useState<number>(0);
  const re = useMutation({ mutationFn: () => marketApi.saqrBrokerReconnect(), onSettled: () => { setRetry(Date.now() + 4 * 60e3); setTimeout(() => q.refetch(), 15e3); } });
  const lost = useRef(false);   // ‏D1129: تعذّرَ الجوابُ مرّةً ⇒ تبقى بطاقتُه حتى يصل، فلا تومض مع كلّ إعادة
  if (v) lost.current = false; else if (q.isError || v === null) lost.current = true;
  /* ‏D1168 (المالك 2026-12-24: «البطاقة البنفسجية كل شوي تتغيّر وتتحرّك»): القراءةُ الدوريةُ كلَّ ثلاثين ثانيةً صامتة — فالزرُّ لا يبهت ولا يدور إلا
     بضغطة المالك؛ وقراءةٌ واحدةٌ فاتت لا تقلب البطاقة: تبقى على آخر قراءةٍ بوقتها دقيقتين ونصفاً، ثمّ يُقال الانقطاع */
  const [busy, setBusy] = useState(false);
  const again = () => { setBusy(true); q.refetch().finally(() => setBusy(false)); };
  const good = useRef<{ t: number; live: boolean; ro: boolean; snap: NonNullable<BrokerView["snapshot"]> } | null>(null);
  if (v?.connected && v.snapshot) good.current = { t: q.dataUpdatedAt, live: !!v.health?.live, ro: v.health?.readonly !== false, snap: v.snapshot };
  if (!owner || (v && !v.linked)) return null;
  /* ‏D1129 (صورةُ المالك 2026-12-23: شاشةٌ فارغةٌ تحت الأسماء): تُفتح قبل جواب الوسيط فتبويباتُها في مكانها وتحتها انتظار، وإن تعذّر الجوابُ قيل ذلك ومعه الإعادة */
  if (!v) {
    const wait = !lost.current;
    return (
      <div className="su-body bk" data-role="sqb-wait" data-state={wait ? "wait" : "lost"} data-tab={tab}>
        {nav}
        <div className="bk-top">
          {wait ? <div className="h-60 skeleton rounded-xl" aria-hidden /> : (
            <section className="bk-card" role="alert">
              <header className="bk-h">
                <span className="bk-n"><b>حساب الوسيط</b></span>
                <button type="button" className="bk-re" data-role="sqb-again" onClick={again} disabled={busy}>
                  <RefreshCw size={15} className={busy ? "spin" : ""} aria-hidden /> إعادة المحاولة
                </button>
              </header>
              <p className="bk-none">تعذّر الوصول إلى حساب الوسيط حالياً.</p>
            </section>
          )}
        </div>
        <div key={tab} className="su-pane bk-pane" role="tabpanel" aria-label="حساب الوسيط" aria-busy={wait} data-role="sqb-pane" data-tab={tab}>
          {wait && <div className="h-60 skeleton rounded-xl" aria-hidden />}
        </div>
      </div>
    );
  }
  const sl = sq?.sleeves, main = sq?.acct === "live" && Array.isArray(sq.positions) ? sq : null;   // ‏D1133
  const held = (v.health?.held || sl?.held) ?? null;                 // ‏D1122: فصله المالك
  const near = !held && good.current && (v.health?.live ?? good.current.live) === good.current.live && q.dataUpdatedAt - good.current.t < NEAR ? good.current.snap : null;   // ‏D1168
  const snap = v.snapshot ?? near ?? v.stale;
  const live = ((v.connected && !!v.snapshot) || !!near) && !held;
  /* والقراءةُ الفائتةُ لا تقول الصلاحيةَ ولا نوعَ الحساب، فيبقيان كما قالتهما آخرُ قراءة — وكان سطرُ «قراءة فقط» يظهر معها فتطول البطاقة */
  const ro = near && !v.snapshot ? good.current!.ro : v.health?.readonly !== false, acct = v.health?.live ?? (near ? good.current!.live : false);
  const waking = !live && !held && (re.isPending || Date.now() < retry);
  const refresh = () => (live ? again() : re.mutate());
  const usd = money(snap?.ccy || "USD"), susd = smoney(snap?.ccy || "USD");
  const sm = snap?.summary;
  const fig = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={usd(x, Math.abs(x) < 10_000 ? 2 : 0)} />);   // ‏D1121: حسابٌ بمئتين يُقرأ بسنتاته
  const pl = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={susd(x)} className={tone(x)} />);
  const flow = !!sq?.settings?.fwd, labs = Object.entries(sl?.labs || {}).filter(([, L]) => L.sent > 0 && (flow || L.open > 0));   // ‏D1104: حصّةُ مختبرٍ توقّف مسارُه لا تزاحم
  const state = live ? "live" : held ? "held" : waking ? "wake" : "down";
  /* ‏D1127: كم من الحساب نقدٌ وكم في المراكز — من صافي السيولة والنقد كما أكّدهما الوسيط، ولا يُرسم إلا ومراكزُه واحدٌ بالمئة فأكثر */
  const net = sm?.NetLiquidation, cash = sm?.TotalCashValue, part = snap?.positions.length && net && cash != null ? (cash / net) * 100 : null, share = part != null && part >= 0 && part <= 99 ? part : null;
  const none = <section className="bk-panel"><p className="su-empty">لا توجد قراءةٌ من الحساب حالياً.</p></section>;
  /* ‏D1127 (المالك: «رتّبها كالبقية بثلاث تبويبات»): المحفظةُ أموالُه ومراكزُه وامتحانُه، والصفقاتُ أوامرُه وتنفيذاتُه وسجلُّها، والإعداداتُ مفتاحا الأمان وبياناتُ الربط */
  const pane = {
    dash: () => <>
      {main && <Main role="sqb-main">
        {main.stopped && <p className="su-stop" role="alert" data-role="sqb-main-stop">{main.stopped}</p>}
        <SaqrHeart s={main} ses={ses} compact />
      </Main>}
      {snap && (
        /* ‏D1067 (المالك 2026-12-16: «اريد واجهة انتراكتيف بروكر تكون بياناتها عندي في التطبيق اراها حتى لا احتاج للدخول»): الأرقامُ كما يحسبها الوسيط */
        <section className="bk-panel bk-money" data-role="sqb-figs">
          {share != null && <div className="bk-split" data-role="sqb-split">
            <span className="bk-bar" aria-hidden><i style={{ width: `${share}%` }} /><i /></span>
            <span className="bk-leg"><span><i aria-hidden /> نقد <Num v={`${share.toFixed(1)}%`} /></span><span><i aria-hidden /> مراكز <Num v={`${(100 - share).toFixed(1)}%`} /></span></span>
          </div>}
          <dl className="bk-figs">
            <div data-role="sqb-fig" data-k="cash"><dt>النقد</dt><dd>{fig(cash)}</dd></div>
            <div data-role="sqb-fig" data-k="power"><dt>القوّة الشرائية</dt><dd>{fig(sm?.BuyingPower)}</dd></div>
            <div data-role="sqb-fig" data-k="unreal"><dt>غير المحقّق</dt><dd>{pl(snap.pnl?.unreal ?? sm?.UnrealizedPnL)}</dd></div>
            <div data-role="sqb-fig" data-k="real"><dt>المحقّق</dt><dd>{pl(snap.pnl?.real ?? sm?.RealizedPnL)}</dd></div>
          </dl>
        </section>
      )}
      {snap && (
        <section className="bk-panel" data-role="sqb-now">
          <header className="su-h"><h3>المراكز المفتوحة</h3></header>
          {snap.positions.length > 0 ? (
            <ul className="bk-rows" data-role="sqb-pos">
              {snap.positions.map((p, i) => (
                <li key={`${p.sym}-${p.local || i}`} className="bk-row">
                  <CompanyLogo symbol={isBin(p) ? "^GSPC" : p.sym} size={38} />
                  <span><b>{title(p)}</b><small>{sub(p)} · الكمية <Num v={`${p.qty ?? "—"}`} /> · المتوسّط {perUnit(p) == null ? <NA /> : <Num v={usd(perUnit(p))} />}</small></span>
                  <span className="e"><b className={tone(p.upnl ?? 0)}>{p.upnl == null ? <NA /> : <Num v={susd(p.upnl)} />}</b><small>السعر {p.px == null ? <NA /> : <Num v={usd(p.px)} />}</small></span>
                </li>
              ))}
            </ul>
          ) : <p className="su-empty">لا توجد مراكز مفتوحة حالياً.</p>}
        </section>
      )}
      {sl?.plans && <Plans d={sl.plans} usd={usd} susd={susd} />}
      {sl?.cvd && <Cvd d={sl.cvd} usd={usd} susd={susd} />}
      {sl?.fast && <Fast d={sl.fast} usd={usd} susd={susd} />}
      {sl?.flow_put && <Hunt d={sl.flow_put} usd={usd} susd={susd} role="sqb-flow" name="بوت التدفق المؤكد">عقد بوت واحد على <Num v="SPY" /> عندما يتفق المحور والأطر الزمنية كلها على الهبوط. يُباع قبل الإغلاق بخمس دقائق.</Hunt>}
      {sl?.hunt && <Hunt d={sl.hunt} usd={usd} susd={susd} role="sqb-hunt" name="صيد العقود الرخيصة">حتى ثلاثة عقود في اليوم من الصفقات غير المعتادة على الشركات بمليون دولار فأكثر، إذا تحرك السهم <Num v="2%" /> في جهتها. متى ربح العقد <Num v="50%" /> يُباع عند أول انعكاس لشموع سهمه، وإلا بِيع يوم انتهائه.</Hunt>}
      {sl?.drill_idx && <Nightly d={sl.drill_idx} usd={usd} susd={susd} />}
      {/* ‏D1100 (المالك: «هيا أنجز العمل لننتقل للحساب الأساسيّ»): كم صفقةً متتاليةً نُفّذت بلا خطأ من العشر اللازمة */}
      {sl?.drill && (
        <section className="bk-panel" data-role="sqb-drill">
          <header className="su-h"><h3>امتحان التنفيذ</h3><span className="bk-of"><b><Num v={`${sl.drill.clean}`} /></b> من <Num v={`${sl.drill.need}`} /></span></header>
          <ol className="su-steps bk-steps" aria-hidden>{Array.from({ length: sl.drill.need }, (_, i) => <li key={i} className={i < sl.drill!.clean ? "on" : ""} />)}</ol>
          <p className="su-exit">{sl.drill.done ? "اكتمل: نُفّذت الصفقات المتتالية بلا خطأ."
            : sl.drill.why || "سهمٌ واحد يُشترى عند الإغلاق ويُباع عند إغلاق اليوم التالي، تمهيداً للحساب الأساسي."}</p>
        </section>
      )}
    </>,
    trade: () => <>{main && <Main role="sqb-main"><SaqrTrades s={main} owner={!!owner} ses={ses} /></Main>}{!snap ? !main && none : <>
        <section className="bk-panel" data-role="sqb-pending">
          <header className="su-h"><h3>الأوامر المعلّقة</h3></header>
          {snap.orders.length > 0 ? (
            <ul className="bk-rows" data-role="sqb-orders">
              {snap.orders.map((o, i) => (
                <li key={`o-${i}`} className="bk-row">
                  <Side s={o.side} />
                  <span><b>{SIDE[o.side] || o.side} · {title(o)} {tag(o.ref)}</b>
                    <small>{LIMIT[o.type] && o.lmt != null ? got(o, o.lmt) ? <>بتحصيل <Num v={usd(-o.lmt)} /> فأكثر</> : <>{LIMIT[o.type]} <Num v={usd(o.lmt)} /></> : OTYPE[o.type] || o.type}</small></span>
                  <span className="e"><b>الكمية <Num v={`${o.qty ?? "—"}`} /></b><small>{STATUS[o.status] || o.status}</small></span>
                </li>
              ))}
            </ul>
          ) : <p className="su-empty">لا توجد أوامر معلّقة حالياً.</p>}
        </section>
        <section className="bk-panel" data-role="sqb-today">
          <header className="su-h"><h3>تنفيذات اليوم</h3></header>
          {snap.fills.length > 0 ? (
            <ul className="bk-rows" data-role="sqb-fills">
              {snap.fills.slice(-8).reverse().map((f, i) => (
                <li key={`f-${i}`} className="bk-row">
                  <Side s={f.side} />
                  <span><b>{SIDE[f.side] || f.side} · {title(f)} {tag(f.ref)}</b>
                    <small>الكمية <Num v={`${f.qty ?? "—"}`} />{f.fee != null && <> · عمولة <Num v={usd(f.fee)} /></>}</small></span>
                  <span className="e"><b>{f.px != null && got(f, f.px) ? <>حُصِّل <Num v={usd(-f.px)} /></> : <Num v={f.px == null ? "—" : usd(f.px)} />}</b><small><Num v={hhmm(f.t)} /></small></span>
                </li>
              ))}
            </ul>
          ) : <p className="su-empty">لا توجد تنفيذات اليوم.</p>}
        </section>
        {sl && <section className="bk-panel bk-res">
            <ul className="bk-rows" data-role="sqb-sleeves">
              <Sleeve name="صفقات صقر" a={sl.main} susd={susd} />
              {labs.map(([k, L]) => <Sleeve key={k} name={`المختبر: ${L.label}`} a={L} susd={susd} />)}
            </ul>
        </section>}
        {/* ‏D1067: سجلُّ الأوامر — المنفّذةُ والملغاة كما في تبويب الأوامر في IBKR. ‏D1069: وسيطٌ لا يحمله (أقدمُ من ‏D1067) ⇒ «غير متوفّر» */}
        <div className="bk-panel bk-log">
          <Fold title="سجلّ الأوامر" note={snap.history === undefined ? "غير متوفّر" : <Num v={`${snap.history.length}`} />} role="sqb-log">
            {snap.history === undefined ? <p className="su-empty" data-role="sqb-history-na">سجلّ الأوامر غير متوفّر.</p> : snap.history.length ? (
              <ul className="bk-rows" data-role="sqb-history">
                {snap.history.slice(0, 10).map((h, i) => (
                  <li key={`h-${i}`} className="bk-row" data-status={h.status}>
                    <Side s={h.side} />
                    <span><b>{SIDE[h.side] || h.side} · {title(h)} {tag(h.ref)}</b>
                      <small>الكمية <Num v={`${h.filled ?? 0}`} /> من <Num v={`${h.qty ?? "—"}`} />{h.avg != null && (got(h, h.avg) ? <> · حُصِّل <Num v={usd(-h.avg)} /></> : <> · بمتوسّط <Num v={usd(h.avg)} /></>)}</small></span>
                    <span className="e"><b className={"bk-st" + (h.status === "Filled" ? " pos" : "")}>{STATUS[h.status] || h.status}</b>{h.t && <small><Num v={stamp(h.t)} /></small>}</span>
                  </li>
                ))}
              </ul>
            ) : <p className="su-empty" data-role="sqb-history-empty">لا توجد أوامر سابقة حالياً.</p>}
          </Fold>
        </div>
    </>}</>,
    rules: () => <>
      <Safety held={held} onLink={() => setRetry(Date.now() + 4 * 60e3)} />
      {main && <Main role="sqb-main"><div className="bk-panel su-set"><SaqrPaths s={main} owner={!!owner} only="live" /><Settings s={main} market="us" owner={!!owner} lean />{!!owner && <SaqrStatement s={main} />}</div></Main>}
      <Facts v={v} snap={snap} />
    </>,
  };
  return (
    <div className="su-body bk" data-role="sqb" data-live={live ? "1" : "0"} data-state={state} data-tab={tab}>
      {nav}
      {/* ‏D1127 (المالك 2026-12-23: «شاشة الوسيط غير جميلة، أعد تصميمها بشكل احترافي وجميل»): بطاقةُ الحساب — رصيدُه وربحُ يومه، والربطُ مرسوماً بين صقر والوسيط */}
      <div className="bk-top">
      <section className="bk-card" data-role="sqb-card">
        <header className="bk-h" data-role="sqb-head">
          <span className="bk-n"><b data-role="sqb-name">حساب IBKR {acct ? "الأساسي" : "التجريبي"}</b>
            {snap && <small data-role="sqb-at"><Num v={snap.account} /> · {live ? "آخر تحديث" : "آخر قراءة"} <Num v={hhmm(snap.at)} /></small>}</span>
          <button type="button" className="bk-re" data-role="sqb-refresh" onClick={refresh} disabled={re.isPending || busy || waking || !!held}
            aria-label={live ? "تحديث" : "إعادة الاتصال"} title={live ? "تحديث" : "إعادة الاتصال"}>
            <RefreshCw size={15} className={busy || waking ? "spin" : ""} aria-hidden /> تحديث
          </button>
        </header>
        {snap ? <div className="bk-eq">
          <div data-role="sqb-fig" data-k="net"><small>صافي السيولة</small><b>{fig(net)}</b></div>
          <div className="bk-day" data-role="sqb-fig" data-k="day"><small>ربح اليوم</small><b data-role="sqb-pnl">{pl(snap.pnl?.daily)}</b></div>
        </div> : <p className="bk-none" data-role="sqb-none">لا توجد قراءةٌ من الحساب حالياً.</p>}
        <div className="bk-fold"><div><div className="bk-link" data-role="sqb-wire">
          <span className="bk-node"><SaqrEmblem size={46} /></span>
          <span className="bk-wire"><i aria-hidden /><b className="bk-state" data-role="sqb-state" key={state}>{live ? "متّصل" : held ? "مفصول بطلبك" : waking ? "يعيد الاتصال…" : "غير متّصل"}</b><i aria-hidden /></span>
          <span className="bk-node"><IbkrMark /></span>
        </div></div></div>
        {ro && <small className="bk-ro" data-role="sqb-ro">قراءةٌ فقط</small>}
        {/* ‏D1101: الدخولُ إلى الأساسيّ بموافقةٍ على جوال المالك — وهي وحدَها ما يُطلب منه هنا */}
        {!live && !held && v.health?.live && <p className="bk-ask" data-role="sqb-approve">اضغط «تحديث»، ثم وافق على الدخول في تطبيق IBKR على جوالك.</p>}
      </section>
      </div>
      <div key={tab} className="su-pane bk-pane" role="tabpanel" aria-label="حساب الوسيط" data-role="sqb-pane" data-tab={tab}>
        {tab !== "rules" && sl?.paused && sl.why && <p className="su-stop" role="alert" data-role="sqb-paused">{sl.why}</p>}
        {pane[tab]()}
      </div>
    </div>
  );
}
