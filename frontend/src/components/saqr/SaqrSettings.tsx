/* ══ أوامرُ المالك لصقر — قيمةُ المحفظة ومحفظةٌ جديدة، وأوامرُ الصيد المعتاد خلف مفتاح الفحص ══
   كانت داخل ‏SaqrDesk، ونُقلت كما هي في ‏D1104 لتقرأها لوحةُ الأمريكيّ الجديدة والسعوديّ معاً. */
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, ChevronDown, RefreshCw } from "lucide-react";
import { marketApi } from "../../services/api";
import Seg from "../common/Seg";
import Stepper from "../common/Stepper";
import Toggle from "../common/Toggle";
import { money, useBook, useBroker, type Market, type SaqrState } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;

/** ‏D1107 · ‏D1133: بدءُ محفظة الحساب الأساسيّ — بنقد الحساب كما تقوله IBKR لا برقمٍ يُكتب؛ ومحفظةُ صقر تستمرّ وحدها برأس مالها وسجلّها (وما بعدها يُؤرشف) */
function StartMain({ s, owner, onStarted }: { s: SaqrState; owner: boolean; onStarted?: () => void }) {
  const qc = useQueryClient(), usd = money("USD");
  const v = useBroker(owner).data, snap = v?.connected ? v.snapshot : null;
  const cash = snap && !snap.paper && snap.ccy === "USD" ? snap.summary?.TotalCashValue ?? null : null;
  const amt = cash == null ? null : Math.floor(cash * 100 + 1e-6) / 100, ok = amt != null && amt >= 10;
  const [sure, setSure] = useState(false), [bad, setBad] = useState<string | null>(null);
  const go = useMutation({
    mutationFn: () => marketApi.saqrCapital(amt!, "us"),
    onSuccess: r => { onStarted?.(); qc.setQueryData(["saqr", "us"], r.data.data); },   // يُفتح «حساب الوسيط» وفيه ما بدأ
    onError: (e: any) => { setSure(false); setBad(e?.response?.data?.detail || "تعذّر البدء، يُرجى المحاولة مرة أخرى."); },
  });
  return (
    <section className="sq-card card card-rise wide sq-set" data-role="sq-start" data-ok={ok ? "1" : "0"}>
      <h4>بدء محفظة الحساب الأساسي</h4>
      <p className="su-livev"><small>نقد الحساب الأساسي الآن</small><b data-role="sq-start-cash">{amt == null ? "غير متوفّر" : <Num v={usd(amt)} />}</b></p>
      <small className="sq-muted">{amt == null ? "يُقرأ متى اتصل الحساب من «حساب الوسيط»." : ok ? "تبدأ المحفظة بهذا المبلغ، ويتبعه ما يُودع في الحساب أو يُسحب منه."
        : <>أقل مبلغٍ للبدء <Num v={usd(10, 0)} />، ويُقرأ الإيداع فور وصوله إلى الحساب.</>}</small>
      {owner && <div className="sq-set-act">
        {!sure && <button type="button" className="btn-primary sq-btn" onClick={() => { setSure(true); setBad(null); }} disabled={!ok} data-role="sq-start-go"><Check size={14} /> بدء المحفظة</button>}
        {sure && <span className="sq-newrun" data-role="sq-start-confirm">
          <small className="sq-muted">{s.has_own ? "تُحفظ محفظة الوسيط السابقة كاملةً في الأرشيف" : "تستمر محفظة صقر مستقلةً برأس مالها وسجلّها"}، وتبدأ محفظة الحساب الأساسي بـ<Num v={usd(amt)} />. هل تريد المتابعة؟</small>
          <button type="button" className="btn-primary sq-btn" onClick={() => go.mutate()} disabled={go.isPending || !ok} data-role="sq-start-ok">بدء المحفظة</button>
          <button type="button" className="btn-ghost sq-btn" onClick={() => setSure(false)} disabled={go.isPending}>تراجع</button>
        </span>}
        {bad && <span className="sp-err" role="status" data-role="sq-save-msg">{bad}</span>}
      </div>}
    </section>
  );
}

/** ‏D1236 (المالك 2026-12-30، وكشفُه «حساب حجم الصفقة»: «حاسبة لحجم الصفقة وهي فن إدارة المخاطر… بنظافة في الواجهة بدون كلام زيادة»، و«بإمكانك تغيير الأرقام لأنها
    متغيرة بحسب رأس المال وهدف المضارب»، ثمّ «اجعلها تلقائية وبنفس الوقت الوقف المتحرك من ضمنها وبنفس الوقت قابلة للتعديل») — ومعها عددُ العقود (‏D1233). كلُّ خيارٍ يُحفظ بضغطته، والمبالغُ من الخادم على الرصيد الآن؛ وهي واحدةٌ في محفظة صقر وحساب الوسيط */
type RiskKey = "size" | "cut" | "trail" | "aim" | "lots";
/* ‏D1241 (المالك 2026-12-30): كلُّ إعدادٍ في سطره — «تلقائي» وبجانبه الرقمُ بسهميه، ويُكتب باليد. وحدودُها حدودُ الخادم (‏saqr_day.SPAN) */
const RISK: { k: RiskKey; name: string; min: number; max: number; step: number; unit?: string; none?: string }[] = [
  { k: "size", name: "حجم الصفقة", min: 5, max: 100, step: 5, unit: "%" },
  { k: "cut", name: "وقف الخسارة", min: 10, max: 90, step: 5, unit: "%", none: "بلا" },
  { k: "trail", name: "الوقف المتحرك", min: 5, max: 50, step: 5, unit: "%", none: "بلا" },
  { k: "aim", name: "الهدف", min: 10, max: 500, step: 10, unit: "%", none: "مفتوح" },
  { k: "lots", name: "عدد العقود", min: 1, max: 6, step: 1 },
];
export function Risk({ s, panel }: { s: SaqrState; panel?: boolean }) {
  const qc = useQueryClient(), [err, setErr] = useState(""), [each, setEach] = useState(false), usd = money("USD"), r = s.daily?.risk, own = s.settings || {};
  const save = useMutation({
    mutationFn: (x: Partial<Record<RiskKey, number | null>> & { legs?: number[]; guard?: boolean }) => marketApi.saqrSettings(x, "us"), onMutate: () => setErr(""),
    onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data),
    onError: (e: any) => setErr(e?.response?.data?.detail || "تعذّر الحفظ، والإعداد كما كان."),
  });
  const on = own.guard !== false;                                    // ‏D1261 (المالك 2026-12-31: «اجعل لها زر تفعيل… لحماية رأس المال للمحفظة بغض النظر عن المسار نفسه»)
  const H = panel ? "h3" : "h4", legs = r?.legs || null, mixed = !!legs && legs.some(x => x[1] !== legs[0][1]), open = !!legs && (each || mixed);
  /* ‏D1240 (المالك 2026-12-30: «لو دخلنا بأكثر من عقد وقررت خروج اثنين بنسبة كذا وبقاء الثالث أو نسبة أرفعها لكل عقد»): لكلّ عقدٍ هدفُه */
  const leg = (i: number, v: number) => save.mutateAsync({ legs: Array.from({ length: Math.max(own.legs?.length || 0, ...legs!.map(x => x[0])) }, (_, k) => (k === i - 1 ? v : own.legs?.[k] ?? own.aim ?? 0)) });
  return (
    <section className={panel ? "bk-panel" : "sq-card"} data-role="sq-risk">
      <div className="sq-risk" data-on={on ? "1" : "0"}>
        <header className="sq-risk-h">
          <span><H>إدارة المخاطر</H><small key={on ? 1 : 0} data-role="sq-guard-s">{on ? "على كل المسارات" : "كل مسار بقاعدته"}</small></span>
          <span data-role="sq-guard"><Toggle checked={on} onChange={v => save.mutate({ guard: v })} disabled={save.isPending} label={<span className="sr-only">إدارة المخاطر</span>} /></span>
        </header>
        <div className="sq-risk-b" aria-hidden={!on}><div><div>
        {r && <dl aria-live="polite">
          <div data-role="sq-risk-amount"><dt>مبلغ الصفقة</dt><dd><Num v={usd(r.amount)} /></dd><small><Num v={`${r.size}%`} /> من الرصيد</small></div>
          <div data-role="sq-risk-loss"><dt>الخسارة عند الوقف</dt><dd className="neg"><Num v={`-${usd(r.loss)}`} /></dd><small><Num v={`${r.loss_pct}%`} /> من الرصيد</small></div>
          <div data-role="sq-risk-gain"><dt>الربح عند الهدف</dt>{r.gain != null ? <><dd className="pos"><Num v={`+${usd(r.gain)}`} /></dd><small><Num v={`${r.gain_pct}%`} /> من الرصيد</small></> : <><dd>مفتوح</dd><small>{r.keep != null ? <>وقف متحرك من <Num v={`+${r.keep}%`} /></> : "بلا وقف متحرك"}</small></>}</div>
        </dl>}
        <div className="sq-risk-l">
          {RISK.map(({ k, name, none, ...x }) => { const v = own[k] ?? null, now = v ?? (k === "aim" ? 0 : k === "lots" ? null : r?.auto[k] ?? null), many = k === "aim" && mixed; return (
            <div key={k} className="sq-risk-r" data-role={`sq-${k}`}>
              <span>{name}</span>
              <button type="button" className="sq-auto" aria-pressed={v == null && !many} disabled={save.isPending} onClick={() => (v != null || many) && save.mutate({ [k]: null })} data-role={`sq-${k}-auto`}>تلقائي</button>
              <Stepper {...x} value={now} none={!!none} label={name} text={many ? "متفاوت" : now === 0 ? none : undefined} role={`sq-${k}-n`} onSave={n => save.mutateAsync({ [k]: k === "aim" && !n ? null : n })} />
              {k === "aim" && legs && <div className="sq-each" data-open={open ? "1" : "0"} data-role="sq-each">
                <button type="button" className="sq-each-b" onClick={() => setEach(o => !o)} aria-expanded={open} disabled={mixed} data-role="sq-each-b">هدف كل عقد <ChevronDown size={15} aria-hidden /></button>
                <div aria-hidden={!open}><div>{legs.map(([i, n]) => <div key={i} className="sq-risk-r" data-role="sq-leg" data-i={i}>
                  <span>العقد <Num v={`${i}`} /></span>
                  <Stepper {...x} value={n} none label={`هدف العقد ${i}`} text={n ? undefined : none} role="sq-leg-n" onSave={n => leg(i, n)} />
                </div>)}</div></div>
              </div>}
            </div>); })}
        </div>
        {r && r.amount < 100 && <p data-role="sq-risk-low">قد لا يتوفر عقد بهذا المبلغ.</p>}
        </div></div></div>
      </div>
      {err && <span className="sp-err" role="alert" data-role="sq-risk-err">{err}</span>}
    </section>
  );
}

export default function Settings({ s, market, owner, lean, onStarted }: { s: SaqrState; market: Market; owner: boolean; lean?: boolean; onStarted?: () => void }) {
  /* ‏D1044 (المالك 2026-12-15: «ألغِ أوامرَك لصقر في الإعدادات — غيرُ ضرورية، غيرُ مبنيّةٍ على اختبارات وتجعل الأخطاءَ واردة… إذا كانت لا تفيدك أو تفيدني»):
     المساراتُ لا تقرأ منها شيئاً (قواعدُها ثابتةٌ مقيسة، وحدُّ قاعدة الاتّجاه محفوظٌ كما هو) — فـ‏lean قيمةُ المحفظة وحدها: مالُ المالك يزيده أو ينقصه */
  /* ‏D767 (المالك): «أضف خيارَ تحديد الميزانية — 150 أو 100 — وخلّ فيه مرونة، أقدر أغيّر الخيارات؛ هو العقلُ المدبّر وأنا أضع الأوامر» */
  const qc = useQueryClient(), book = useBook(market);   // ‏D1107
  const sa = market === "sa";
  const st = s.settings || {};
  const usd = money(s.ccy);
  /* ‏D769: القيمةُ الآن لا المموَّل — وتُرسَل إن غيّرها المالك وحدها (المحفظةُ تتحرّك بين العرض والحفظ فلا يُموَّل فرقُها خطأً) */
  const [budDirty, setBudDirty] = useState(false);
  const [f, setF] = useState(() => ({ budget: String(Math.round(s.equity)), per_trade: st.per_trade ? String(st.per_trade) : "", max_positions: st.max_positions ? String(st.max_positions) : "",
    instruments: st.instruments || "both", sides: st.sides || "both", opt_stop: String(st.opt_stop ?? 40), stock_stop: String(st.stock_stop ?? (sa ? 6 : 7)), take_x: String(st.take_x ?? 2),
    mode: st.mode || "balanced", day_target: st.day_target ? String(st.day_target) : "" }));
  const [msg, setMsg] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () => marketApi.saqrSettings(lean ? { equity_to: f.budget } : { ...(budDirty ? { equity_to: f.budget } : {}), per_trade: f.per_trade || null, max_positions: f.max_positions || null,
      ...(sa ? {} : { instruments: f.instruments, sides: f.sides, opt_stop: f.opt_stop, take_x: f.take_x, day_target: f.day_target || null }), stock_stop: f.stock_stop }, book),
    onSuccess: r => { qc.setQueryData(["saqr", book], r.data.data); setBudDirty(false);
      setMsg(lean ? "تم حفظ القيمة، وأُضيف الفرق إلى النقد أو سُحب منه." : "حُفظت الأوامر — تسري على الصفقات الجديدة، وقيمةُ المحفظة فوراً."); },
    onError: (e: any) => setMsg(e?.response?.data?.detail || "تعذّر الحفظ"),
  });
  const presets = sa ? (lean ? [10000, 50000, 100000] : [1000, 5000, 10000]) : lean ? [200, 500, 1000] : [100, 150, 300, 500];
  /* ‏D1055 (المالك 2026-12-16: «رأسُ المال بالإمكان تغييرُه كلَّ يوم أو إعادةُ ضبط قيمة المحفظة والسجلّ»): محفظةٌ جديدةٌ بهذه القيمة —
     السجلُّ الحاليُّ إلى الأرشيف، وسجلُّ المسارات ونسبُها باقٍ؛ ولا تبدأ ومراكزُها قائمة */
  const [fresh, setFresh] = useState(false);
  const newRun = useMutation({
    mutationFn: () => marketApi.saqrCapital(Number(f.budget), book),
    onSuccess: r => { qc.setQueryData(["saqr", book], r.data.data); setFresh(false); setBudDirty(false); setMsg("تم بدء محفظة جديدة، وسجلّ المسارات كما هو."); },
    onError: (e: any) => setMsg(e?.response?.data?.detail || "تعذّر البدء"),
  });
  const set = (k: string, v: string) => { setF(x => ({ ...x, [k]: v })); setMsg(null); if (k === "budget") setBudDirty(true); };
  const Seg = ({ k, opts }: { k: "instruments" | "sides" | "mode"; opts: [string, string][] }) => (
    <span className="seg inline-flex" role="group">
      {opts.map(([v, t]) => <button key={v} type="button" disabled={!owner} className={"seg-btn chip" + (f[k] === v ? " on" : "")} onClick={() => set(k, v)} data-v={v}>{t}</button>)}
    </span>
  );
  /* ‏D1107: ومحفظةُ الحساب الأساسيّ قيمتُها من الحساب نفسِه (‏D1101) — تُعرض ولا تُكتب */
  if (lean && s.stopped && s.acct === "paper") return <StartMain s={s} owner={owner} onStarted={onStarted} />;
  if (lean && s.acct === "live") return (
    <section className="sq-card card card-rise wide sq-set" data-role="sq-live">
      <h4>قيمة المحفظة</h4>
      <p className="su-livev"><small>من الحساب الأساسي لدى الوسيط</small><b data-role="sq-live-v"><Num v={usd(s.equity)} /></b></p>
      <small className="sq-muted">ما يُودع في الحساب أو يُسحب منه يُضاف إلى القيمة تمويلاً، بلا أثرٍ على الربح.</small>
      {msg && <span className="sq-ok" role="status" data-role="sq-save-msg">{msg}</span>}
    </section>
  );
  return (
    <form className="sq-card card card-rise wide sq-set" data-role="sq-settings" data-lean={lean ? "1" : undefined} onSubmit={e => { e.preventDefault(); if (owner && (!lean || budDirty)) save.mutate(); }}>
      <h4>{lean ? "قيمة المحفظة" : <>أوامرُك لصقر {sa ? "السعوديّ" : "الأمريكيّ"}</>}</h4>
      {!sa && !lean && (
        <div className="sq-set-grid" data-k="mode">
          <label><small>هدفُ اليوم $</small><input className="sp-in" type="number" min={1} dir="ltr" placeholder="بلا هدف" value={f.day_target} disabled={!owner}
            onChange={e => set("day_target", e.target.value)} data-role="sq-day-target" /></label>
          <small className="sq-muted sq-set-note">العقودُ طويلةُ الأجل وحدها (150–430 يوماً). «حدُّ الصفقة الواحدة» هو ميزانيةُ العقد التي تُبنى بها قائمةُ صقر.</small>
        </div>
      )}
      <div className="sq-set-row" data-k="budget">
        <label><small>قيمةُ المحفظة الآن</small>
          <span className="op-field"><span aria-hidden>{sa ? "ر.س" : "$"}</span>
            <input type="number" min={10} step={10} dir="ltr" value={f.budget} disabled={!owner} onChange={e => set("budget", e.target.value)} data-role="sq-budget" aria-label="قيمةُ المحفظة الآن" /></span>
        </label>
        <span className="op-presets">{presets.map(v => <button key={v} type="button" disabled={!owner} className={"seg-btn chip" + (Number(f.budget) === v ? " on" : "")}
          onClick={() => set("budget", String(v))} data-role="sq-budget-preset"><Num v={usd(v, 0)} /></button>)}</span>
        <small className="sq-muted">القيمة الآن <Num v={usd(s.equity)} />، والفرق يُضاف إلى النقد أو يُسحب منه.</small>
      </div>
      {!lean && <div className="sq-set-grid">
        <label><small>حدُّ الصفقة الواحدة</small><input className="sp-in" type="number" min={5} dir="ltr" placeholder="تلقائيّ" value={f.per_trade} disabled={!owner}
          onChange={e => set("per_trade", e.target.value)} data-role="sq-per-trade" /></label>
        <label><small>أقصى المراكز</small><input className="sp-in" type="number" min={1} max={12} dir="ltr" placeholder="تلقائيّ" value={f.max_positions} disabled={!owner}
          onChange={e => set("max_positions", e.target.value)} data-role="sq-max-pos" /></label>
        {!sa && <label><small>وقفُ العقد ٪</small><input className="sp-in" type="number" min={20} max={70} dir="ltr" value={f.opt_stop} disabled={!owner} onChange={e => set("opt_stop", e.target.value)} /></label>}
        <label><small>وقفُ السهم ٪</small><input className="sp-in" type="number" min={2} max={20} dir="ltr" value={f.stock_stop} disabled={!owner} onChange={e => set("stock_stop", e.target.value)} /></label>
        {!sa && <label><small>جنيُ العقد ×</small><input className="sp-in" type="number" min={1.3} max={5} step={0.1} dir="ltr" value={f.take_x} disabled={!owner} onChange={e => set("take_x", e.target.value)} /></label>}
      </div>}
      {!sa && !lean && (
        <div className="sq-set-grid">
          <label><small>الأداة</small><Seg k="instruments" opts={[["both", "عقودٌ وأسهم"], ["options", "عقودٌ فقط"], ["stocks", "أسهمٌ فقط"]]} /></label>
          <label><small>الاتجاه</small><Seg k="sides" opts={[["both", "شراءٌ وبيع"], ["calls", "شراءٌ فقط"]]} /></label>
        </div>
      )}
      {owner && (
        <div className="sq-set-act">
          <button type="submit" className="btn-primary sq-btn" disabled={save.isPending || (lean && !budDirty)} data-role="sq-save"><Check size={14} /> {lean ? "حفظ القيمة" : "حفظ الأوامر"}</button>
          {lean && !fresh && <button type="button" className="btn-ghost sq-btn" onClick={() => { setFresh(true); setMsg(null); }} disabled={!!s.positions.length || !(Number(f.budget) >= 10)}
            data-role="sq-newrun" title={s.positions.length ? "أغلق المراكز المفتوحة أولاً" : undefined}><RefreshCw size={14} /> محفظة جديدة بهذه القيمة</button>}
          {lean && fresh && <span className="sq-newrun" data-role="sq-newrun-confirm">
            <small className="sq-muted">يُحفظ السجلّ الحالي في الأرشيف وتبدأ محفظةٌ جديدة بـ<Num v={usd(Number(f.budget) || 0)} />، ويبقى سجلّ المسارات ونسبها.</small>
            <button type="button" className="btn-primary sq-btn" onClick={() => newRun.mutate()} disabled={newRun.isPending} data-role="sq-newrun-ok">ابدأ</button>
            <button type="button" className="btn-ghost sq-btn" onClick={() => setFresh(false)}>تراجع</button>
          </span>}
          {msg && <span className={save.isError ? "sp-err" : "sq-ok"} role="status" data-role="sq-save-msg">{msg}</span>}
        </div>
      )}
    </form>
  );
}
