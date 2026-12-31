/* ══ ‏D1215 · ‏D1232 بطاقةُ الصفقة: ١ العقد ٢ الدخول ٣ الخروج ══ (المالك 2026-12-30: «بطاقة الترشيح هذه تكون للصفقات وليس للخطط عندما نشتري صفقة»)
   شكلٌ واحدٌ للمركز المفتوح والصفقة المغلقة وأوامر الحساب — ولا بطاقةَ قبل الشراء. */
import { Fragment, type ReactNode } from "react";
import { Check, ChevronDown } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import { dayMonth, optionTitle, parseOption } from "../../lib/options";
import { byBroker, money, px, sharesOf, smoney, spct, SPX, tone, type FastView, type SClosed, type SPos } from "./saqr";
import { PATH_NAMES, pathOf } from "./SaqrPerf";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const n0 = (v: number) => Math.ceil(v).toLocaleString("en-US");
/* ما يُقرأ معاً لا ينقسم على سطرين */
const One = ({ children }: { children: ReactNode }) => <span className="sj-one">{children}</span>;
const Ln = ({ children }: { children: ReactNode }) => <span className="sj-ln">{children}</span>;
/** اليومُ بتوقيت الرياض: «29 ديسمبر» — وجلسةُ العقد من تاريخها نفسِه (‏dayMonth) لا من ساعة إغلاقها، فهي بعد منتصف الليل هنا */
const onDay = (iso: string) => dayMonth(new Date(iso).toLocaleDateString("en-CA", { timeZone: "Asia/Riyadh" }));
type Cash = { usd: (v: number) => string; susd: (v: number) => string };

export type Step = { k: "pick" | "entry" | "exit"; label?: string; state: "done" | "now" | "next"; main: ReactNode; sub?: ReactNode };
const LABEL = { pick: "العقد", entry: "الدخول", exit: "الخروج" } as const;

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

type Pill = ["s-open" | "s-closed", string];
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
  /* ‏D1261: وما تبيعه عنده إدارةُ المخاطر قبل قاعدة مساره */
  const hold = p.safe ? Math.max(p.safe.lock || 0, p.safe.stop || 0) : 0, safe = <>{hold > 0 && <> <Ln>وقف <Num v={px(hold)} /></Ln></>}{p.safe?.aim ? <> <Ln>الهدف <Num v={px(p.safe.aim)} /></Ln></> : null}</>;
  if (p.dip) return [
    { k: "pick", state: "done", main: <>هبوط <Num v={p.idx || ""} /></>, sub: p.mode === "panic" ? "والسوق هابط" : "والسوق صاعد" },
    { k: "entry", state: "done", main: at, sub: <>{cost}{p.mode === "calm" && !p.owner && <> <Ln>الدفعة <Num v={`${p.n ?? 1}`} /> من <Num v="4" /></Ln></>}</> },
    sold || { k: "exit", state: "now", main: p.owner ? "بأوامرك" : "عند الارتداد", sub: p.owner ? "على المركز" : <>{p.mode === "panic" ? <>أول يوم رابح، أو بعد <Num v="10" /> جلسات</> : "والمركز رابح"}{safe}</> },
  ];
  const at_ = (k: number) => px(p.entry_px * (1 + k));
  /* ‏D1240: لكلّ عقدٍ هدفُه — ما اتّفق منها في سطر، والمفتوحُ يُحفظ ربحُه */
  const legs = (p.day && p.aim == null && p.legs) || [], some_ = [...new Set(legs.map(x => x[1]))].filter(Boolean).sort((a, b) => a - b).map(a => [a, legs.filter(x => x[1] === a).length] as const), open_ = legs.some(x => !x[1]);
  const mine = p.owner || pathOf(p) === "other", kept = p.day ? p.kept : null, lock = p.day && !kept ? p.held?.stop ?? p.lock ?? (p.cut ? p.entry_px * (1 - p.cut) : null) : null, live = !!p.held?.stop, arm = !kept && p.lock == null ? p.arm : null;   // ‏D1244: «محفوظ» لما أمرُ بيعه قائمٌ لدى الوسيط، وما يتابعه صقر وحدَه «وقف»
  return [
    { k: "pick", state: "done", main: p.kind === "stock" ? <>سهم <Num v={p.symbol} /></> : <>عقد {p.type === "put" ? "بيع" : "شراء"} <Num v={`${p.strike ?? "—"}`} /></>, sub: p.expiry ? <>الانتهاء {dayMonth(p.expiry)}</> : undefined },
    { k: "entry", state: "done", main: at, sub: cost },
    sold || (p.day && p.selling ? { k: "exit", state: "now", main: "يُباع الآن", sub: "لدى الوسيط" } : p.day ? { k: "exit", state: "now", main: kept ? <>ربح محفوظ <Num v={susd(kept.pl)} /></> : lock != null ? <>وقف <Num v={px(lock)} /></> : "بلا وقف", sub: p.aim ? <>الهدف <Num v={at_(p.aim)} /></> : some_.length ? <>{some_.map(([a, n]) => <Fragment key={a}><Ln>{some(n, "عقد واحد", "عقدان", "عقود", "عقداً")} عند <Num v={at_(a)} /></Ln> </Fragment>)}{open_ && arm ? <Ln>الوقف المتحرك من <Num v={px(arm)} /></Ln> : null}</> : kept ? <>أمر بيع لدى الوسيط عند <Num v={px(kept.px)} /></> : arm ? <>الوقف المتحرك من <Num v={px(arm)} /></> : lock != null ? live ? "أمر بيع لدى الوسيط" : p.lock != null ? "يتابعه صقر كل دقيقة" : "أو قبل إغلاق اليوم" : "يُباع قبل إغلاق اليوم" }
      : { k: "exit", state: "now", main: mine ? "بأوامرك" : "بقاعدة مساره", sub: mine ? "على المركز" : safe }),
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
/* ‏D1260 (المالك 2026-12-30: «وجدت البعض رفض والبعض بانتظار الحسم ولا أعرف ماذا يقصد»): ما حدث وما يُنتظر، بلا مصطلح */
export const NIGHT: Record<string, string> = { retry: "قيد الإرسال", sent: "في السوق", held: "نتيجته بعد الإغلاق", missed: "لم يُشترَ", refused: "رفضه الوسيط", lost: "ليس في الحساب", done: "حُسم" };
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
