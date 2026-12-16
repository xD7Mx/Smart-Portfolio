/* ══ صقر — الصفقة: ترشيحٌ ثمّ دخولٌ ثمّ خروج ══ (‏D1026 بأمر المالك 2026-12-14)
   «بكلّ بساطة — التعقيدُ يكون بالخلفية، أنا كمستخدمٍ أريد خروجَ بطاقة ترشيح عقدٍ ثمّ الدخول ثمّ الخروج بربح، في الواجهة بعد إعادة تصميمها».
   فالتبويبُ الأوّل بطاقةٌ لكلّ صفقةٍ من قاعدة الاتّجاه (‏D1025) بمراحلها الثلاث، وسطرُ حالٍ واحد؛ وما سواه في التبويبات الأخرى كما هو. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Check, Play, Pause } from "lucide-react";
import { marketApi } from "../../services/api";
import { money, smoney, spct, dday, tone, type SaqrState, type SPos, type SClosed, type TrendPick } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const EXIT_DTE = 2;      // ‏D1025: الخروجُ قبل الانتهاء بيومين
const DAY = 86_400_000;

/** يومُ الخروج المقرَّر: الانتهاءُ ناقصَ يومين */
const exitDay = (expiry?: string | null) => (expiry ? new Date(new Date(expiry + "T12:00:00Z").getTime() - EXIT_DTE * DAY).toISOString() : null);
const title = (sym: string, strike: number | null | undefined) => `${sym} ${strike ?? ""}`.trim();

type Step = { k: "pick" | "entry" | "exit"; label: string; state: "done" | "now" | "next"; main: ReactNode; sub?: ReactNode };

function Steps({ steps }: { steps: Step[] }) {
  return (
    <ol className="sj-steps" data-role="sj-steps">
      {steps.map(x => (
        <li key={x.k} className="sj-step" data-state={x.state} data-step={x.k}>
          <span className="sj-dot" aria-hidden>{x.state === "done" ? <Check size={12} strokeWidth={3} /> : null}</span>
          <span className="sj-lab">{x.label}</span>
          <span className="sj-main">{x.main}</span>
          {x.sub && <span className="sj-sub">{x.sub}</span>}
        </li>
      ))}
    </ol>
  );
}

function TradeCard({ p, closed, usd, susd }: { p: SPos | SClosed; closed: boolean; usd: (v: number | null | undefined, d?: number) => string;
  susd: (v: number | null | undefined, d?: number) => string }) {
  const c = closed ? (p as SClosed) : null;
  /* ‏D1030: مسارُ التدفّق يخرج عند الضعف أو يومَ الانتهاء — فمدّتُه حتى الانتهاء لا قبله بيومين */
  const out = p.vol ? exitDay(p.expiry) : p.fwd ? (p.expiry ? new Date(p.expiry + "T20:00:00Z").toISOString() : null) : exitDay(p.expiry);
  const t0 = new Date(p.opened).getTime(), t1 = out ? new Date(out).getTime() : t0;
  const done = c ? 1 : Math.min(1, Math.max(0, (Date.now() - t0) / Math.max(1, t1 - t0)));
  const pl = p.pl, pct = p.pl_pct;
  const steps: Step[] = [
    { k: "pick", label: "الترشيح", state: "done", main: <>{p.type === "put" ? "بيع" : "شراء"} عند <Num v={`${p.strike ?? "—"}`} /></>,
      sub: <>الانتهاء <Num v={dday(p.expiry)} /></> },
    { k: "entry", label: "الدخول", state: "done", main: <><Num v={`${p.qty}`} /> بسعر <Num v={p.entry_px.toFixed(2)} /></>,
      sub: <><Num v={dday(p.opened)} /> · الكلفة <Num v={usd(p.cost, 0)} /></> },
    c ? { k: "exit", label: "الخروج", state: "done", main: <>بيع بسعر <Num v={c.exit_px.toFixed(2)} /></>, sub: <><Num v={dday(c.closed)} /> · {c.reason_ar}</> }
      : p.vol ? { k: "exit", label: "الخروج", state: "now", main: <>عند <Num v={(p.entry_px * 1.5).toFixed(2)} /></>, sub: <>أو وقف <Num v={(p.entry_px * 0.5).toFixed(2)} /> أو قبل الانتهاء بيومين</> }
      : p.fwd ? { k: "exit", label: "الخروج", state: "now", main: <>عند <Num v={(p.entry_px * (p.take_x || 2)).toFixed(2)} /></>, sub: <>أو قبل الانتهاء <Num v={dday(p.expiry)} /></> }
      : { k: "exit", label: "الخروج", state: "now", main: <>يوم <Num v={dday(out)} /></>, sub: "بالأجل — بلا هدفٍ ولا وقف" },
  ];
  return (
    <article className="sj-card card" data-role="sj-trade" data-state={c ? "closed" : "open"}>
      <header className="sj-head">
        <b className="sj-sym"><Num v={title(p.symbol, p.strike)} /></b>
        <span className={"sq-pill " + (c ? "s-closed" : "s-open")}>{c ? "مغلقة" : "مفتوحة"}</span>
        <span className="sj-path" data-role="sj-path">{p.vol ? "زخم الحجم" : p.fwd ? "مسار التدفّق" : "قاعدة الاتّجاه"}</span>
        <span className={"sj-pl " + tone(pl)} data-role="sj-pl">
          <Num v={pct == null ? "—" : spct(pct)} /><small><Num v={susd(pl)} /></small>
        </span>
      </header>
      <Steps steps={steps} />
      {!c && (
        <div className="sj-hold" role="progressbar" aria-label="مدّة الاحتفاظ" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(done * 100)}>
          <i style={{ width: `${done * 100}%` }} />
        </div>
      )}
    </article>
  );
}

function PickCard({ k, per, usd }: { k: TrendPick; per: number | null; usd: (v: number | null | undefined, d?: number) => string }) {
  const steps: Step[] = [
    { k: "pick", label: "الترشيح", state: "done", main: <>شراء عند <Num v={`${k.strike}`} /></>, sub: <>الانتهاء <Num v={dday(k.expiry)} /></> },
    { k: "entry", label: "الدخول", state: "next", main: <>العقد <Num v={usd(k.ask * 100, 0)} /></>, sub: per ? <>فوق حدّ الصفقة <Num v={usd(per, 0)} /></> : "فوق حدّ الصفقة" },
    { k: "exit", label: "الخروج", state: "next", main: <>يوم <Num v={dday(exitDay(k.expiry))} /></>, sub: "بالأجل" },
  ];
  return (
    <article className="sj-card card" data-role="sj-pick" data-state="over">
      <header className="sj-head">
        <b className="sj-sym"><Num v={title(k.symbol, k.strike)} /></b>
        <span className="sq-pill s-pre">لم يُدخل</span>
      </header>
      <Steps steps={steps} />
    </article>
  );
}

export default function SaqrJourney({ s, owner }: { s: SaqrState; owner: boolean }) {
  const qc = useQueryClient();
  const usd = money(s.ccy), susd = smoney(s.ccy);
  const on = !!s.settings?.trend;
  const meta = s.trend;
  const setOn = useMutation({ mutationFn: (v: boolean) => marketApi.saqrSettings({ trend: v }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  /* ‏D1030: المساران معاً — قاعدةُ الاتّجاه والتدفّقُ غيرُ الاعتياديّ */
  const open = s.positions.filter(p => p.trend || p.fwd || p.vol);   // ‏D1032: والمسارُ الثالث
  const shut = s.closed.filter(c => c.trend || c.fwd || c.vol).slice(0, 12);
  const flow = !!s.settings?.fwd;
  const fm = s.fwd;
  const setFlow = useMutation({ mutationFn: (v: boolean) => marketApi.saqrSettings({ fwd: v }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  const vol = !!s.settings?.vol;
  const vm = s.vol;
  const setVol = useMutation({ mutationFn: (v: boolean) => marketApi.saqrSettings({ vol: v }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  const volUp = vm?.regime === "up" || (vm?.vix != null && vm.vix < 16);
  const volTxt = !vol ? "لا صفقاتٍ جديدة من زخم الحجم، وتُدار القائمة حتى خروجها."
    : !vm?.date ? "يقرأ صقر الأسهم في آخر نصف ساعةٍ من الجلسة."
    : !volUp ? "السوق ليس صاعداً والخوف ليس منخفضاً، فلا دخول."
    : vm.small ? `يبدأ عند ${usd(vm.small, 0)}: عقده 250$ لا يتجاوز ربع المحفظة.`   /* ‏D1057 */
    : (vm.signals || []).length ? `إشاراتُ اليوم ${(vm.signals || []).length}، ودخل صقر ${vm.bought || 0}.`
    : "لا سهم اليوم بحجمٍ فوق 150% في يومٍ صاعد.";
  const flowTxt = !flow ? "لا صفقاتٍ جديدة من التدفّق، وتُدار القائمة حتى خروجها."
    : !fm ? "يدخل صقر في الجلسة القادمة مع اتجاه السوق."
    : fm.want === "put" ? "السوق هابط، فيدخل صقر عقود البيع من الصفقات غير الاعتيادية."
    : fm.regime === "up" ? "السوق صاعد، ومسار التدفّق لا يدخل: عقود الشراء لم تجتز القياس."   /* ‏D1052 */
    : "السوق متذبذب، فلا دخول حتى يتّضح اتجاهه.";
  const over = (meta?.picks || []).filter(k => k.state === "over");
  const status = !on ? "موقوف — لا ترشيحاتٍ جديدة، وتُدار الصفقات القائمة حتى أجلها."
    : !meta ? "مفعَّل — يُرشّح صقر في الجلسة القادمة."
    : meta.small ? `مفعَّل — يبدأ عند ${usd(meta.small, 0)}: عقده لا يتجاوز ربع المحفظة.`   /* ‏D1058 */
    : meta.regime === "up" ? "مفعَّل — السوق صاعد، ويُرشّح صقر عقود الشراء عند السعر."
    : "مفعَّل — السوق ليس صاعداً، فلا دخول جديد حتى يصعد.";
  const realized = shut.reduce((a, c) => a + c.pl, 0);

  return (
    <section className="sj" data-role="sj" data-on={on ? "1" : "0"}>
      <div className="sj-bars">
      <div className="sj-bar">
        <b className="sj-pname">قاعدة الاتّجاه</b>
        <span className={"sq-pill " + (on ? (meta?.regime === "up" ? "s-open" : "s-pre") : "s-closed")} data-role="sj-state">{on ? "مفعَّل" : "موقوف"}</span>
        <span className="sj-status" data-role="sj-status">{status.split(" — ")[1]}</span>
        {owner && (
          <button type="button" className={(on ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => setOn.mutate(!on)} disabled={setOn.isPending} data-role="sj-toggle" aria-pressed={on}>
            {on ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}
          </button>
        )}
      </div>
      {/* ‏D1030: المسارُ الثاني — التدفّقُ غيرُ الاعتياديّ مع اتجاه السوق، جنيٌ عند الضعف بلا وقف */}
      <div className="sj-bar" data-role="sj-flow">
        <b className="sj-pname">مسار التدفّق</b>
        <span className={"sq-pill " + (flow ? (fm?.want ? "s-open" : "s-pre") : "s-closed")} data-role="sj-flow-state">{flow ? "مفعَّل" : "موقوف"}</span>
        <span className="sj-status" data-role="sj-flow-status">{flowTxt}</span>
        {owner && (
          <button type="button" className={(flow ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => setFlow.mutate(!flow)} disabled={setFlow.isPending} data-role="sj-flow-toggle" aria-pressed={flow}>
            {flow ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}
          </button>
        )}
      </div>
      {/* ‏D1032: المسارُ الثالث — زخمُ الحجم */}
      <div className="sj-bar" data-role="sj-vol">
        <b className="sj-pname">زخم الحجم</b>
        <span className={"sq-pill " + (vol ? (volUp ? "s-open" : "s-pre") : "s-closed")} data-role="sj-vol-state">{vol ? "مفعَّل" : "موقوف"}</span>
        <span className="sj-status" data-role="sj-vol-status">{volTxt}</span>
        {owner && (
          <button type="button" className={(vol ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => setVol.mutate(!vol)} disabled={setVol.isPending} data-role="sj-vol-toggle" aria-pressed={vol}>
            {vol ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}
          </button>
        )}
      </div>
      </div>

      {open.length > 0 && <h3 className="sq-sec-h">الصفقات المفتوحة <Num v={`${open.length}`} className="sj-n" /></h3>}
      <div className="sj-grid">{open.map(p => <TradeCard key={p.id} p={p} closed={false} usd={usd} susd={susd} />)}</div>

      {open.length === 0 && over.length === 0 && (
        <div className="sj-empty card" data-role="sj-empty">لا توجد صفقات مفتوحة حالياً.</div>
      )}
      {over.length > 0 && <h3 className="sq-sec-h">ترشيحات لم تُدخل</h3>}
      <div className="sj-grid">{over.map(k => <PickCard key={k.symbol} k={k} per={meta?.per_trade ?? null} usd={usd} />)}</div>

      {shut.length > 0 && (
        <h3 className="sq-sec-h">الصفقات المغلقة <span className={"sj-real " + tone(realized)}><Num v={susd(realized)} /></span></h3>
      )}
      <div className="sj-grid">{shut.map(c => <TradeCard key={c.id} p={c} closed usd={usd} susd={susd} />)}</div>
    </section>
  );
}
