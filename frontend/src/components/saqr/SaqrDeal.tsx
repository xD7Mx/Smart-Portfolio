/* ══ ‏D1215 بطاقةُ العقد: الترشيحُ ثمّ الدخولُ ثمّ الخروج ══ (المالك 2026-12-29: «العقد المرشح ثم الدخول ثم الخروج بنفس الشكل السابق الذي كان لدينا»)
   شكلُ ‏D1026 نفسُه لكلّ ما يُتداول: ترشيحُ الليلة، والمركزُ المفتوح، والصفقةُ المغلقة، وأوامرُ الخطط — فما يُقرأ في موضعٍ يُقرأ في غيره.
   والترشيحُ من الخادم (‏saqr_pick): يُكتب قبل الجلسة ويُحكم عليه بإغلاقها، اشتراه صقرٌ أم لم يشترِه. */
import type { ReactNode } from "react";
import { Check, ChevronDown } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import { dayMonth, optionTitle, parseOption } from "../../lib/options";
import type { Session } from "../chart/LiveQuote";
import { byBroker, hhmm, money, px, rngLevels, sharesOf, smoney, spct, SPX, stamp, tone, type FastView, type PickRow, type PickView, type SaqrState, type SClosed, type SPos } from "./saqr";
import { PATH_NAMES, pathOf } from "./SaqrPerf";
import { nyDay } from "./SaqrHeart";
import Fold from "./SaqrFold";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const n0 = (v: number) => Math.ceil(v).toLocaleString("en-US");
/* ما يُقرأ معاً لا ينقسم على سطرين */
const One = ({ children }: { children: ReactNode }) => <span className="sj-one">{children}</span>;
const Ln = ({ children }: { children: ReactNode }) => <span className="sj-ln">{children}</span>;
/** اليومُ بتوقيت الرياض: «29 ديسمبر» — وجلسةُ العقد من تاريخها نفسِه (‏dayMonth) لا من ساعة إغلاقها، فهي بعد منتصف الليل هنا */
const onDay = (iso: string) => dayMonth(new Date(iso).toLocaleDateString("en-CA", { timeZone: "Asia/Riyadh" }));
type Cash = { usd: (v: number) => string; susd: (v: number) => string };

export type Step = { k: "pick" | "entry" | "exit"; label?: string; state: "done" | "now" | "next"; main: ReactNode; sub?: ReactNode };
const LABEL = { pick: "الترشيح", entry: "الدخول", exit: "الخروج" } as const;

export function Steps({ steps }: { steps: Step[] }) {
  return (
    <ol className="sj-steps" data-role="sj-steps">
      {steps.map(x => (
        <li key={x.k} className="sj-step" data-state={x.state} data-step={x.k}>
          <span className="sj-dot" aria-hidden>{x.state === "done" ? <Check size={12} strokeWidth={3} /> : null}</span>
          <span className="sj-lab">{x.label || LABEL[x.k]}</span>
          <span className="sj-main">{x.main}</span>
          {x.sub && <span className="sj-sub">{x.sub}</span>}
        </li>
      ))}
    </ol>
  );
}

type Pill = ["s-open" | "s-pre" | "s-pick" | "s-closed", string];
/** الإطارُ الواحد: الأصلُ وحالُه، والنتيجةُ في طرفه، والخطواتُ الثلاث، ثمّ ما يُطوى تحتها. ومتى مُرّر ‏toggle صار رأسُه زرَّ التفصيل */
export function Deal({ role, state, sym, name, note, pill, end, steps, flat, path, toggle, open, headRole, children }: { role: string; state: string; sym: string; name: ReactNode; note?: ReactNode; pill?: Pill; end?: ReactNode;
  steps: Step[]; flat?: boolean; path?: string; toggle?: () => void; open?: boolean; headRole?: string; children?: ReactNode }) {
  const head = <>
    <CompanyLogo symbol={sym} size={38} />
    <span className="su-pos-t"><b>{name}{pill && <span className={"sq-pill " + pill[0]}>{pill[1]}</span>}</b>{note && <small>{note}</small>}</span>
    {end}
  </>;
  return (
    <article className={"su-pos sj-deal" + (flat ? " flat" : "")} data-role={role} data-state={state} data-path={path}>
      {toggle ? <button type="button" className="sj-dh" onClick={toggle} aria-expanded={!!open} data-role={headRole}>{head}<ChevronDown size={16} className="su-row-i" aria-hidden /></button> : <header className="sj-dh">{head}</header>}
      <Steps steps={steps} />
      {children}
    </article>
  );
}
const Pl = ({ v, sub, t }: { v: ReactNode; sub?: ReactNode; t?: number | null }) => <span className={"su-pl " + tone(t)} data-role="su-pos-pl"><b>{v}</b>{sub && <small>{sub}</small>}</span>;

/* ══ المركزُ والصفقة ══ */

const nameOf = (p: SPos | SClosed) => { const o = p.kind === "stock" ? null : parseOption(p.contract); return o ? optionTitle(o) : p.symbol; };
export const symOf = (p: SPos | SClosed) => (p.rng ? "^GSPC" : p.symbol);
export const pairOf = (p: SPos | SClosed) => !!p.sides?.[0]?.w;   // ‏D1139: عقدان معاً في الأمر الواحد
const some = (n: number, one: string, two: string, few: string, many: string): ReactNode => (n === 1 ? one : n === 2 ? two : <><Num v={`${n}`} /> {n <= 10 ? few : many}</>);
const shares = (n: number) => <>{sharesOf(n)[0] && <><Num v={sharesOf(n)[0]} /> </>}{sharesOf(n)[1]}</>;
/** الكمّيةُ بمعدودها: «عقدان معاً» · «6 عقود» · «نطاق واحد» · «3 أسهم» */
export const qtyOf = (p: SPos | SClosed): ReactNode => (p.kind === "stock" ? shares(p.qty) : p.rng && pairOf(p) ? pairs(p.qty) : p.rng && (p.sides?.length || 0) > 1 ? some(p.qty, "نطاق واحد", "نطاقان", "نطاقات", "نطاقاً") : some(p.qty, "عقد واحد", "عقدان", "عقود", "عقداً"));
const pairs = (n: number): ReactNode => (n === 1 ? "عقدان معاً" : some(2 * n, "", "", "عقود", "عقداً"));

export function tradeSteps(p: SPos | SClosed, ccy: string): Step[] {
  const usd = money(ccy), susd = smoney(ccy), c = "closed" in p ? (p as SClosed) : null;
  const sold: Step | null = c && { k: "exit", state: "done", main: <>بيع بسعر <Num v={px(c.exit_px)} /></>, sub: <><Ln>{onDay(c.closed)}</Ln> {c.reason_ar}</> };
  const cost = <><Ln>{onDay(p.opened)}</Ln> <Ln>الكلفة <Num v={usd(p.cost)} /></Ln></>;
  const by = p.expiry ? <>بإغلاق {dayMonth(p.expiry)}</> : "بإغلاق الجلسة";
  if (p.rng) return [
    { k: "pick", state: "done", main: p.name, sub: "إغلاق المؤشر" },
    { k: "entry", state: "done", main: qtyOf(p), sub: cost },
    c ? { k: "exit", state: "done", main: c.proceeds > 0 ? <>دفع <Num v={usd(c.proceeds)} /></> : "لم يدفع", sub: by }
      : { k: "exit", state: "now", main: by, sub: <><Ln>ربح <Num v={susd(p.win)} /></Ln> <Ln>أو خسارة <Num v={susd(p.loss)} /></Ln></> },
  ];
  const at = <><One>{qtyOf(p)}</One> <One>بسعر <Num v={px(p.entry_px)} /></One></>;
  if (p.dip) return [
    { k: "pick", state: "done", main: <>هبوط <Num v={p.idx || ""} /></>, sub: p.mode === "panic" ? "والسوق هابط" : "والسوق صاعد" },
    { k: "entry", state: "done", main: at, sub: <>{cost}{p.mode === "calm" && !p.owner && <> <Ln>الدفعة <Num v={`${p.n ?? 1}`} /> من <Num v="4" /></Ln></>}</> },
    sold || { k: "exit", state: "now", main: p.owner ? "بأوامرك" : "عند الارتداد", sub: p.owner ? "على المركز" : p.mode === "panic" ? <>أول يوم رابح، أو بعد <Num v="10" /> جلسات</> : "والمركز رابح" },
  ];
  const mine = p.owner || pathOf(p) === "other";
  return [
    { k: "pick", state: "done", main: p.kind === "stock" ? <>سهم <Num v={p.symbol} /></> : <>عقد {p.type === "put" ? "بيع" : "شراء"} <Num v={`${p.strike ?? "—"}`} /></>, sub: p.expiry ? <>الانتهاء {dayMonth(p.expiry)}</> : undefined },
    { k: "entry", state: "done", main: at, sub: cost },
    sold || { k: "exit", state: "now", main: mine ? "بأوامرك" : "بقاعدة مساره", sub: mine ? "على المركز" : undefined },
  ];
}

export function TradeDeal({ p, ccy, children, ...more }: { p: SPos | SClosed; ccy: string; children?: ReactNode; toggle?: () => void; open?: boolean; headRole?: string }) {
  const c = "closed" in p;
  return (
    <Deal role={c ? "su-shut" : "su-pos"} state={c ? "closed" : "open"} path={pathOf(p)} sym={symOf(p)} name={<Num v={p.rng ? SPX : nameOf(p)} />} pill={c ? ["s-closed", "مغلقة"] : ["s-open", "مفتوحة"]}
      note={<>{pairOf(p) ? "عقدان لليوم التالي" : PATH_NAMES[pathOf(p)]}{byBroker(p) ? <> · نُفّذ في <Num v="IBKR" /></> : null}</>} end={<Pl t={p.pl} v={<Num v={spct(p.pl_pct)} />} sub={<Num v={smoney(ccy)(p.pl)} />} />}
      steps={tradeSteps(p, ccy)} {...more}>{children}</Deal>
  );
}

/* ══ أوامرُ الخطط ليلةً ليلة ══ */

type Night = FastView["rows"][number];
export const NIGHT: Record<string, string> = { retry: "قيد الإرسال", sent: "في السوق", held: "بانتظار الحسم", missed: "لم يُشترَ", refused: "رُفض", lost: "ليس في الحساب", done: "حُسم" };
const WHY = { strong: "ليلة إشارة", dip: "بعد تراجع السوق" } as const;
const GOES = new Set(["retry", "sent"]);

/* ‏every: خطّةٌ تشتري كلَّ جلسةٍ (السريعة)، فليلتُها ليست ليلةَ إشارة */
function nightSteps(r: Night, usd: Cash["usd"], bare?: boolean, every?: boolean): Step[] {
  const in_ = r.px != null;
  return [
    { k: "pick", state: "done", main: <>عند <Num v={n0(r.k)} /> فأعلى</>, sub: r.by ? <>إشارة <Num v={r.by} /></> : every ? "إغلاق المؤشر" : WHY[r.kind || "strong"] },
    { k: "entry", state: in_ ? "done" : GOES.has(r.state) ? "now" : "next", main: in_ ? (r.w ? pairs(r.qty) : some(r.qty, "عقد واحد", "عقدان", "عقود", "عقداً")) : NIGHT[r.state],
      sub: in_ ? <>{bare ? "الكلفة المحسوبة" : "الكلفة"} <Num v={usd(r.px! * 100 * r.qty)} /></> : dayMonth(r.date) },
    r.pl != null ? { k: "exit", state: "done", main: r.paid ? <>دفع <Num v={usd(r.paid)} /></> : "لم يدفع", sub: <>بإغلاق {dayMonth(r.exp)}</> }
      : { k: "exit", state: in_ ? "now" : "next", main: in_ ? <>بإغلاق {dayMonth(r.exp)}</> : "—" },
  ];
}
export function Nights({ rows, usd, susd, role, bare, every }: Cash & { rows: Night[]; role: string; bare?: boolean; every?: boolean }) {
  return rows.length > 0 ? (
    <ul className="sj-nights" data-role={`${role}s`}>
      {rows.map(r => (
        <li key={r.date + (r.by || "")} data-state={r.state}>
          <Deal flat role="su-night" state={r.state} sym="^GSPC" name={<Num v={SPX} />} note={<>جلسة {dayMonth(r.exp)}</>}
            end={r.pl != null ? <Pl t={r.pl} v={<Num v={susd(r.pl)} />} /> : <span className="su-pl"><small>{NIGHT[r.state]}</small></span>} steps={nightSteps(r, usd, bare, every)} />
        </li>
      ))}
    </ul>
  ) : null;
}

/* ══ ترشيحُ الليلة ══ */

const Test = ({ p, kind }: { p: PickView; kind?: PickRow["kind"] }) => (kind ? <span className="su-pl" data-role="su-pick-test"><b><Num v={`${p.test[kind][0]}–${p.test[kind][1]}%`} /></b><small>نجاح الاختبار</small></span> : null);

/** عقدُ الجلسة القادمة: والسوقُ مفتوحٌ يتبع السعر، وبعد القرار يثبت حتى يُحكم عليه. ومعه ما اشتُري أمس ولم يُحسم بعد */
export function Nominee({ s, ses }: { s: SaqrState; ses?: Session }) {
  const p = s.pick, lv = rngLevels(s.rng);
  if (!p || (!lv && !p.rows.length)) return null;
  const usd = money(s.ccy), day = nyDay(), last = p.rows[0], soon = s.rng?.date === day && last?.date !== day ? s.rng.soon : null;
  const row = !soon && last && last.ok == null ? last : null, mine = p.rows.filter(r => r !== row && r.ok == null && r.buy?.state === "held");
  const at = ses?.state === "open" && ses.next ? hhmm(new Date(new Date(ses.next).getTime() - 5 * 60_000).toISOString()) : lv?.at;
  const card = (r: PickRow) => {
    const b = r.buy, got = b?.px != null, w = b && nightSteps(b, usd, true);
    return (
      <Deal key={r.date} role="su-pick" state={b?.state || "none"} sym="^GSPC" name={<Num v={SPX} />} pill={got ? ["s-open", "مفتوحة"] : b ? ["s-pre", NIGHT[b.state]] : ["s-closed", "بلا شراء"]} note={<>جلسة {dayMonth(r.exp)}</>} end={<Test p={p} kind={r.kind} />}
        steps={[{ k: "pick", state: "done", main: <>عند <Num v={n0(r.k)} /> فأعلى</>, sub: <>كُتب <Num v={stamp(r.at)} /></> },
          w ? w[1] : { k: "entry", state: "next", main: "بلا شراء", sub: "لا إشارة شراء الليلة" },
          { k: "exit", state: "now", main: <>بإغلاق {dayMonth(r.exp)}</>, sub: got ? "دون أمر بيع" : "ويُقاس الترشيح" }]} />
    );
  };
  return <>
    {mine.map(card)}
    {row ? card(row) : (
      <Deal role="su-pick" state="soon" sym="^GSPC" name={<Num v={SPX} />} pill={["s-pick", "مرشّح"]} note={lv?.next && lv.day ? <>يُشترى في جلسة {dayMonth(lv.day)}</> : "للجلسة القادمة"} end={<Test p={p} kind={soon?.kind} />}
        steps={[{ k: "pick", state: "now", main: soon ? <>عند <Num v={n0(soon.k * 10)} /> فأعلى</> : lv?.skip ? "لا ترشيح" : "يُحدَّد في الجلسة", sub: soon ? "يتبع السعر حتى القرار" : lv?.skip ? "قبل عطلة طويلة" : undefined },
          { k: "entry", state: "next", main: lv?.skip ? "لا شراء" : <>القرار <Num v={at || "—"} /></>, sub: lv && !lv.skip ? <><Ln>عند <Num v={n0(lv.line)} /> فأعلى{lv.weak != null && "،"}</Ln>{lv.weak != null && <> <Ln>أو قوة السوق دون <Num v={n0(lv.weak)} /></Ln></>}</> : undefined },
          { k: "exit", state: "next", main: "بإغلاق الجلسة التالية", sub: "دون أمر بيع" }]} />
    )}
  </>;
}

/** ما رُشّح قبل كلّ جلسةٍ وما صار إليه — مطويٌّ على حصيلته */
export function Picks({ p }: { p: PickView }) {
  return (
    <Fold title="الترشيحات قبل الجلسات" note={p.n ? <>أصاب <Num v={`${p.ok}`} /> من <Num v={`${p.n}`} /></> : "بانتظار أول نتيجة"} role="su-picks">
      {p.rows.length ? (
        <ul className="bk-rows">
          {p.rows.map(r => (
            <li key={r.date} className="bk-row flat" data-ok={r.ok == null ? "" : r.ok ? "1" : "0"}>
              <span><b><Num v={SPX} /> عند <Num v={n0(r.k)} /> فأعلى</b><small>جلسة {dayMonth(r.exp)} · كُتب <Num v={stamp(r.at)} /> · {r.buy?.px != null ? "اشتراه صقر" : "بلا شراء"}</small></span>
              <span className="e">{r.ok == null ? <small>بانتظار الإغلاق</small> : <><b className={r.ok ? "pos" : "neg"}>{r.ok ? "أصاب" : "لم يُصب"}</b><small>أغلق <Num v={(r.close ?? 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} /></small></>}</span>
            </li>
          ))}
        </ul>
      ) : <p className="su-empty">لا توجد ترشيحات حالياً.</p>}
    </Fold>
  );
}
