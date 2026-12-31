/* ══ المحفظة — محفظةُ صقر المستقلّة لعقود الخيارات ══ (‏D763 بأمر المالك 2026-11-18)
   «أضف تبويباً اسمه المحفظة… أحطّ فيها ميزانية… يبدأ من 100 دولار ويحاول أن يوصلها إلى 10,000». فالمحفظةُ رأسُ مالٍ ونقدٌ ومراكزُ وصفقاتٌ
   مغلقة — بأسعار السوق الحقيقية (الشراءُ بالعرض والبيعُ بالطلب وعمولةُ كلّ عقد) — ولا تمسّ محفظةَ المالك السعودية. والمالكُ يُدخل مركزاً نفّذه
   بنفسه أو يُغلق مركزاً بسعره (تعديلاتُه تتقدّم)، ويبدأ تجربةً جديدةً برأس مالٍ يحدّده. */
import { useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { LineChart, Plus, X, RotateCcw, Clock, MousePointerClick, ChevronDown } from "lucide-react";
import { marketApi } from "../../services/api";
import { useAuthStore } from "../../store/authStore";
import CompanyLogo from "../common/CompanyLogo";
import { optionTitle, parseOption, dayMonth, daysTo } from "../../lib/options";
import { useSaqr, useSaqrMarket, useBook, useUsBook, money, smoney, spct, px, dday, hhmm, stamp, held, tone, type SPos, type SOrder, type Market, type SaqrState } from "./saqr";
import MarketSwitch from "./MarketSwitch";
import ContractPicker from "./ContractPicker";
import { ExitFields, exitInit, exitPayload, type Exit, type Att } from "./OrderForm";
import PosChart from "./PosChart";
import { TechLine } from "./SaqrOpps";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const Dur = ({ v, className }: { v: string; className?: string }) => <bdi dir="rtl" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const lsSet = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* */ } };
const title = (c: string) => { const o = parseOption(c); return o ? optionTitle(o) : c; };
const err = (e: any) => e?.response?.data?.detail || "تعذّر التنفيذ";
const ALERT: Record<string, string> = { stop: "بلغ الوقف", trail: "الوقفُ المتحرّك", take: "بلغ الهدف", target: "بلغ السهمُ الهدف", time: "اقترب الأجل",
  stale: "لم يتقدّم", regime: "انقلب السوقُ العامّ", geo: "خطرٌ جيوسياسيّ", results: "نتائجُ مخيّبة", broken: "انكسرت الأطروحة" };

/* ‏D777: وصفُ أمر الشراء المعلّق بنوعه ومدّته — كما يكتبه الوسيط */
function ordDesc(o: SOrder) {
  const ot = o.otype || (o.limit != null ? "lmt" : "mkt");
  const tif = o.tif === "day" ? "اليوم" : "حتى الإلغاء";
  const body = ot === "mkt" ? <>بالسوق عند أوّل عرض</>
    : ot === "lmt" ? <>محدَّدٌ عند <Num v={px(o.limit)} /> أو أقلّ</>
    : ot === "stp" ? <>إيقاف: يشتري بالسوق متى بلغ العرضُ <Num v={px(o.stop)} /></>
    : <>إيقافٌ محدَّد: متى بلغ العرضُ <Num v={px(o.stop)} /> يصير محدَّداً عند <Num v={px(o.limit)} />{o.triggered ? " (فُعِّل)" : ""}</>;
  return <>{body} · {tif}</>;
}

/* ‏D1267 (المالك 2026-12-31: «أوامر الخروج… لا تتحدث مع حركة السعر»): سطرُ أوامر صفقة المضاربة كما هي لدى الوسيط الآن — لا كما أُرسلت ولا كما في الإعدادات */
function HeldOrders({ p }: { p: SPos }) {
  const h = p.held, some = !!h && (h.stop != null || h.take != null || h.eod), stop = p.lock ?? (p.cut ? p.entry_px * (1 - p.cut) : null);
  const list = some ? [h!.stop != null && <>وقف <b className={h!.stop >= p.entry_px ? "pos" : "neg"}><Num v={px(h!.stop)} /></b></>, h!.take != null && <>هدف <b className="pos"><Num v={px(h!.take)} /></b></>, h!.eod && "بيع قبل الإغلاق"].filter(Boolean) : [];
  return (
    <span data-role="sp-held" data-state={p.selling ? "selling" : some ? "held" : "none"}>
      {p.selling ? "يُباع الآن لدى الوسيط." : some ? <>{p.own ? "أوامرك" : "الأوامر"} لدى الوسيط: {list.map((x, i) => <span key={i}>{i ? "، " : ""}{x}</span>)}.</>
        : p.own ? "أوامرك قيد الإرسال إلى الوسيط." : stop != null ? <>يتابعه صقر كل دقيقة: وقف <b className="neg"><Num v={px(stop)} /></b>.</> : "يُباع قبل إغلاق اليوم."}
    </span>
  );
}
const dayExit = (p: SPos): Exit => {
  const o = p.own, tp = Math.max(p.entry_px * 1.4, (p.bid ?? 0) * 1.1), sl = p.entry_px * 0.6;
  return { att: !o ? "none" : o.trail ? "trail" : o.take && o.stop ? "bracket" : o.take ? "tp" : "sl", tp: (o?.take ?? tp).toFixed(2), tpPct: null, sl: (o?.stop ?? sl).toFixed(2), slPct: null, trail: o?.trail ? Math.round(o.trail * 100) : 15 };
};

/* ‏D1104: ‏bare للوحة الأمريكيّ الجديدة — رأسُ المركز وأرقامُه في اللوحة، وهنا رسمُه وأوامرُه وإغلاقُه وحدها */
export function Position({ p, owner, onChart, i, market, ccy, bare }: { p: SPos; owner: boolean; onChart: (c: string) => void; i: number; market: Market; ccy: string; bare?: boolean }) {
  const qc = useQueryClient(), book = useBook(market);   // ‏D1107: أوامرُ المركز إلى دفتره
  const [closing, setClosing] = useState(false);
  /* ‏D780 (المالك): «عند الضغط على إغلاق المركز: أغلق الآن كما هو، وخيارُ أغلق بسعرٍ محدَّد» */
  const [closeHow, setCloseHow] = useState<"now" | "lmt">("now");
  const [closePx, setClosePx] = useState(() => (p.close_px ?? p.bid ?? p.entry_px).toFixed(2));
  const closeLim = useMutation({
    mutationFn: (v: number | null) => marketApi.saqrCloseLimit(p.id, v, book),
    onSuccess: r => { qc.setQueryData(["saqr", book], r.data.data); setClosing(false); again(); },
  });
  /* ‏D1267: ما أُرسل إلى الوسيط يُقرأ بعد ثوانٍ، لا في الدورة التالية */
  const again = () => { if (p.day) [4000, 10000, 20000].forEach(t => setTimeout(() => qc.invalidateQueries({ queryKey: ["saqr", book] }), t)); };
  const cpx = Number(closePx) > 0 ? Number(closePx) : null;
  const cpl = cpx != null ? (cpx - p.entry_px) * (p.kind === "stock" ? 1 : 100) * p.qty : null;
  /* ‏D771 (المالك): «أحدّد جميعَ الأوامر، سواءٌ التي سأضعها أو الموضوعةُ الآن — جنيُ ربحٍ 30٪ 40٪ أو عند أمرٍ محدّدٍ يبيع» */
  const [ordEdit, setOrdEdit] = useState(false);
  /* ‏D777: أوامرُ البيع كتذكرة الوسيط — بيعٌ محدَّدٌ بسعره (جنيُ الربح) · وقفٌ بسعره · وقفٌ مطارِد · براكت */
  const [ex, setEx] = useState<Exit>(() => {
    if (p.day) return dayExit(p);
    if (!p.owner) return exitInit(p.entry_px);
    const tpPx = p.tp_px ?? (p.take_x ? p.entry_px * p.take_x : null), stopPx = p.stop || null;
    const att: Att = p.trail_pct ? "trail" : tpPx && stopPx ? "bracket" : tpPx ? "tp" : stopPx ? "sl" : "none";
    return { att, tp: tpPx ? tpPx.toFixed(2) : "", tpPct: p.tp_pct ?? null, sl: stopPx ? stopPx.toFixed(2) : "", slPct: p.sl_pct ?? null, trail: p.trail_pct ?? 15 };
  });
  const ord = useMutation({
    mutationFn: (x: Exit) => marketApi.saqrSetOrders(p.id, exitPayload(x), book),
    onSuccess: r => { qc.setQueryData(["saqr", book], r.data.data); setOrdEdit(false); again(); },
  });
  const usd = money(ccy), susd = smoney(ccy);
  const close = useMutation({
    mutationFn: () => marketApi.saqrClose(p.id, null, book),
    onSuccess: r => { qc.setQueryData(["saqr", book], r.data.data); setClosing(false); again(); },
  });
  const stock = p.kind === "stock";
  const call = p.type === "call";
  const dte = p.expiry ? daysTo(p.expiry) : 0;
  /* ‏D839: أسبابُ الاختيار خلف سهمٍ ينسدل — فالبطاقةُ لا تكبر بالرسم */
  const [whyOpen, setWhyOpen] = useState(false);
  return (
    <article className={"sp-pos card-rise" + (bare ? " bare" : "")} style={{ animationDelay: `${i * 40}ms` }} data-role="sp-pos" data-src={p.src}>
      {!bare && <header className="sp-pos-h">
        <CompanyLogo symbol={market === "sa" ? `${p.symbol}.SR` : p.symbol} size={26} />
        {stock
          ? <span className="sp-pos-t"><b><Num v={p.symbol} />{p.name ? ` · ${p.name}` : ""}</b><small>سهمٌ بلا أجل</small></span>
          : <span className="sp-pos-t"><b>{title(p.contract)}</b><small>ينتهي {dayMonth(p.expiry || "")} · <Num v={`${dte}`} /> يوماً</small></span>}
        <span className={"sp-chip " + (p.src === "manual" ? "man" : "auto")} data-role="sp-src">{p.src === "manual" ? (p.managed ? "اختيارُك · يديره صقر" : "يدويّ") : "صقر"}</span>
        <span className="sp-side" data-side={stock ? "stock" : p.type}>{stock ? "سهم" : call ? "Call" : "Put"}</span>
      </header>}
      {/* ‏D1007: سطرُ الرسم الفنيّ يومَ الدخول — مختصرٌ مُحكم، والتبريرُ كلُّه خلف «لماذا» */}
      {p.tech && <TechLine text={p.tech} cls="sp-tech" role="sp-tech" />}
      {!bare && <p className="sp-when" data-role="sp-opened"><Clock size={12} aria-hidden /> فُتحت <Num v={stamp(p.opened)} /> <span className="sp-sub">· منذ <Dur v={held(p.opened)} /></span></p>}
      {!(bare && p.dip && !p.owner) && <p className="sp-ord" data-role="sp-ord">{p.day ? <HeldOrders p={p} /> : p.owner
        ? <>أوامرُك: {p.take_x ? <>بيعٌ محدَّدٌ عند <b className="pos"><Num v={px(p.tp_px ?? p.entry_px * p.take_x)} /></b>{p.tp_pct ? <> (<Num v={`+${p.tp_pct}%`} />)</> : null}</> : "بلا جني"}
          {" · "}{p.trail_pct ? <>وقفٌ مطارِد <Num v={`−${p.trail_pct}%`} /> من القمّة (الآن <b className="neg"><Num v={px(p.stop)} /></b>)</>
            : p.stop ? <>وقفٌ عند <b className="neg"><Num v={px(p.stop)} /></b>{p.sl_pct ? <> (<Num v={`−${p.sl_pct}%`} />)</> : null}</> : "بلا وقف"}</>
        : p.dip ? <>صقر: يبيع عند الارتداد والمركز رابح{p.safe?.stop || p.safe?.lock ? <> · وقفٌ عند <b className="neg"><Num v={px(Math.max(p.safe.lock || 0, p.safe.stop || 0))} /></b></> : null}</>            /* ‏D1098: لا وقفَ ولا جنيَ ثابتاً لمسار الارتداد */
        : <>صقر: وقفٌ عند <b className="neg"><Num v={px(p.stop)} /></b>{!stock && <> · جنيٌ عند <Num v={`×${p.take_x ?? 2}`} /></>}</>}</p>}
      {!bare && <div className="sp-pos-m">
        <span><small>{stock ? "الأسهم" : "العقود"}</small><b><Num v={`${p.qty}`} /></b></span>
        <span><small>سعرُ الشراء</small><b><Num v={px(p.entry_px)} /></b></span>
        <span><small>الطلبُ الآن</small><b><Num v={px(p.bid)} /></b></span>
        <span><small>القيمة</small><b><Num v={usd(p.value)} /></b></span>
        <span><small>الربح/الخسارة</small><b className={tone(p.pl)}><Num v={susd(p.pl)} /> <Num v={spct(p.pl_pct)} className="sp-sub" /></b></span>
        {p.dip && !p.owner ? <span><small>الدفعات</small><b>{p.mode === "calm" ? <><Num v={`${p.n ?? 1}`} /> من <Num v="4" /></> : "واحدة"}</b></span>
          : <span><small>الوقف</small><b className="neg"><Num v={px(p.stop)} /></b></span>}
      </div>}
      {/* ‏D839 (المالك): «بياناتُ المركز فوق، وفي الأسفل الرسمُ البيانيّ للعقد نفسِه أو للسهم — حتى أراقبه» — ومسارُ السهم إلى هدفه خطٌّ فيه */}
      <PosChart p={p} market={market} />
      {p.close_px ? (
        <p className="sp-ord" data-role="sp-closelim">أمرُ إغلاقٍ محدَّد: يُباع متى بلغ الطلبُ <b><Num v={px(p.close_px)} /></b>
          {owner && <button type="button" className="btn-ghost sp-btn sp-mini" onClick={() => closeLim.mutate(null)} disabled={closeLim.isPending}
            data-role="sp-closelim-cancel"><X size={13} /> إلغاء</button>}</p>
      ) : null}
      {p.alert && <p className="sp-alert" data-role="sp-alert">إشارةُ خروج: {ALERT[p.alert] || "انكسرت الأطروحة"}</p>}
      <div className="sp-acts">
        {p.why?.length > 0 && (
          <button type="button" className={"btn-ghost sp-btn sp-why-t" + (whyOpen ? " on" : "")} onClick={() => setWhyOpen(v => !v)} aria-expanded={whyOpen}
            aria-controls={`why-${p.id}`} aria-label={p.src === "manual" && !p.managed ? "لماذا هذا المركز" : "لماذا اختاره صقر"} data-role="sp-why-toggle">
            لماذا<ChevronDown size={14} className="sp-why-ic" aria-hidden />
          </button>
        )}
        <button type="button" className="btn-ghost sp-btn" onClick={() => onChart(p.contract)} data-role="sp-chart"><LineChart size={14} /> فتح في الرسم</button>
        {owner && !closing && !p.selling && <button type="button" className="btn-ghost sp-btn" onClick={() => { if (p.day && !ordEdit) setEx(dayExit(p)); ord.reset(); setOrdEdit(v => !v); }} aria-expanded={ordEdit} data-role="sp-ord-edit">الأوامر</button>}
        {owner && !closing && !p.selling && <button type="button" className="btn-ghost sp-btn" onClick={() => setClosing(true)} data-role="sp-close"><X size={14} /> إغلاق</button>}
        {owner && closing && (
          /* ‏D769 (المالك): «لما أضغط إغلاق يقفلها بنفس السعر الذي هي عليه الآن — وإن كانت بالناقص يحفظها بالناقص» */
          <div className="sp-closef" data-role="sp-closef">
            <span className="seg inline-flex" role="group" aria-label="طريقةُ الإغلاق" data-role="sp-close-how">
              <button type="button" className={"seg-btn chip" + (closeHow === "now" ? " on" : "")} aria-pressed={closeHow === "now"} onClick={() => setCloseHow("now")} data-v="now">أغلق الآن</button>
              <button type="button" className={"seg-btn chip" + (closeHow === "lmt" ? " on" : "")} aria-pressed={closeHow === "lmt"} onClick={() => setCloseHow("lmt")} data-v="lmt">بسعرٍ محدَّد</button>
            </span>
            {closeHow === "now" ? (
              <>
                <span className="sp-closeq">يُغلق الآن بسعر السوق — نحو <Num v={px(p.bid)} /> والنتيجةُ نحو <b className={tone(p.pl)}><Num v={susd(p.pl)} /></b></span>
                <button type="button" className="btn-primary sp-btn" onClick={() => close.mutate()} disabled={close.isPending} data-role="sp-close-ok">{close.isPending ? "يُغلق…" : "أغلق الآن"}</button>
              </>
            ) : (
              <>
                <label className="sp-closel"><small>سعرُ الإغلاق</small>
                  <input className="sp-in" type="number" min={0.01} step={0.01} dir="ltr" value={closePx} onChange={e => setClosePx(e.target.value)} data-role="sp-close-px" /></label>
                <span className="sp-closeq">يُباع متى بلغ الطلبُ سعرَك (الطلبُ الآن <Num v={px(p.bid)} />) — ويبقى حتى يُنفَّذ أو تلغيه
                  {cpl != null ? <> · النتيجةُ عنده نحو <b className={tone(cpl)}><Num v={susd(cpl)} /></b></> : null}</span>
                <button type="button" className="btn-primary sp-btn" onClick={() => closeLim.mutate(cpx)} disabled={!cpx || closeLim.isPending} data-role="sp-close-lmt">
                  {closeLim.isPending ? "يُسجَّل…" : "سجّل أمرَ الإغلاق"}</button>
              </>
            )}
            <button type="button" className="btn-ghost sp-btn" onClick={() => setClosing(false)}>تراجع</button>
            {close.isError && <span className="sp-err">{err(close.error)}</span>}
            {closeLim.isError && <span className="sp-err">{err(closeLim.error)}</span>}
          </div>
        )}
      </div>
      {p.why?.length > 0 && (
        <div className="sp-whyd" data-open={whyOpen ? "1" : "0"} data-role="sp-why">
          <div className="sp-why-b" id={`why-${p.id}`} aria-hidden={!whyOpen}><div><ul className="sp-why">{p.why.slice(0, 6).map((w, j) => <li key={j}>{w}</li>)}</ul></div></div>
        </div>
      )}
      {owner && (
        <div className={"sp-addf-wrap" + (ordEdit ? " open" : "")} aria-hidden={!ordEdit}>
          <div>{ordEdit && (
            <form className="of" onSubmit={e => { e.preventDefault(); ord.mutate(ex); }} data-role="sp-ord-form">
              <ExitFields ex={ex} set={setEx} base={p.entry_px} role="sp-ord" day={!!p.day} />
              <p className="of-sum">من سعر الشراء <Num v={px(p.entry_px)} />{p.bid ? <> والطلبُ الآن <Num v={px(p.bid)} /></> : null}: {(() => {
                const v = exitPayload(ex);
                if (p.day && ex.att === "none") return "بإعدادات إدارة المخاطر";
                if (p.day) return <>{v.tp_px && <>يبيع عند <b className="pos"><Num v={px(v.tp_px)} /></b></>}{v.tp_px && v.sl_px ? "، أو " : ""}{v.sl_px && <>يبيع إن نزل إلى <b className="neg"><Num v={px(v.sl_px)} /></b></>}{v.trail_pct && <>يبيع إن نزل <Num v={`${v.trail_pct}%`} /> عن أعلى سعر</>}</>;
                return <>{v.tp_px ? <>يبيع عند <b className="pos"><Num v={px(v.tp_px)} /></b></> : "بلا جني"}{" · "}
                  {v.sl_px ? <>يوقف عند <b className="neg"><Num v={px(v.sl_px)} /></b></> : v.trail_pct ? <>يطارد القمّةَ بـ<Num v={`${v.trail_pct}%`} /></> : "بلا وقف"}</>;
              })()}</p>
              <div className="of-row"><button type="submit" className="btn-primary sp-btn" disabled={ord.isPending} data-role="sp-ord-save">احفظ الأوامر</button>
                {ord.isError && ord.variables === ex && <span className="sp-err">{err(ord.error)}</span>}</div>
            </form>
          )}</div>
        </div>
      )}
    </article>
  );
}

/** ما ينفّذه المالكُ بنفسه: اختيارُ عقدٍ يشتريه صقر الآن، وتسجيلُ مركزٍ نفّذه (‏D763 · ‏D777) — وفي ‏D1104 تقرؤه «الإعدادات» أيضاً */
export function ManualTools({ s, owner, market, title }: { s: SaqrState; owner: boolean; market: Market; title: ReactNode }) {
  const qc = useQueryClient(), book = useBook(market);
  const [picking, setPicking] = useState(false);
  const [adding, setAdding] = useState(false);
  const [f, setF] = useState({ contract: "", qty: "1", price: "" });
  const open = useMutation({
    mutationFn: () => marketApi.saqrOpen(f.contract.trim().toUpperCase(), Number(f.qty) || 1, f.price ? Number(f.price) : null, book),
    onSuccess: r => { qc.setQueryData(["saqr", book], r.data.data); setAdding(false); setF({ contract: "", qty: "1", price: "" }); },
  });
  return (
    <>
      <header className="sp-sec-h">
        {title}
        {owner && (
          <span className="sp-acts">
            {market === "us" && (
              <button type="button" className={"btn-primary sp-btn" + (picking ? " on" : "")} onClick={() => { setPicking(v => !v); setAdding(false); }} aria-expanded={picking}
                data-role="sp-pick"><MousePointerClick size={14} /> اختر عقداً بنفسك</button>
            )}
            <button type="button" className={"btn-ghost sp-btn" + (adding ? " on" : "")} onClick={() => { setAdding(a => !a); setPicking(false); }} aria-expanded={adding} data-role="sp-add">
              <Plus size={14} /> مركزٌ نفّذتُه
            </button>
          </span>
        )}
      </header>
      {market === "us" && (
        <div className={"sp-addf-wrap" + (picking ? " open" : "")} aria-hidden={!picking}>
          <div>{picking && <ContractPicker budget={s.settings?.per_trade} onDone={() => setPicking(false)} />}</div>
        </div>
      )}
      <div className={"sp-addf-wrap" + (adding ? " open" : "")} aria-hidden={!adding}>
        <form className="sp-addf" onSubmit={e => { e.preventDefault(); open.mutate(); }} data-role="sp-addf">
          <label><small>{market === "sa" ? "رمزُ الشركة" : "رمزُ العقد أو السهم"}</small><input className="sp-in wide" dir="ltr"
            placeholder={market === "sa" ? "2222" : "F270115C00012000 · AAPL"} value={f.contract}
            onChange={e => setF({ ...f, contract: e.target.value })} required tabIndex={adding ? 0 : -1} /></label>
          <label><small>الكمّية</small><input className="sp-in" type="number" min={1} step={1} dir="ltr" value={f.qty} onChange={e => setF({ ...f, qty: e.target.value })} tabIndex={adding ? 0 : -1} /></label>
          <label><small>سعرُ التنفيذ</small><input className="sp-in" type="number" min={0} step="0.01" dir="ltr" placeholder="العرضُ الحيّ" value={f.price}
            onChange={e => setF({ ...f, price: e.target.value })} tabIndex={adding ? 0 : -1} /></label>
          <button type="submit" className="btn-primary sp-btn" disabled={open.isPending || !f.contract} tabIndex={adding ? 0 : -1}>أضِف</button>
          {open.isError && <span className="sp-err">{err(open.error)}</span>}
        </form>
      </div>
    </>
  );
}

/** أوامرُ الشراء المعلّقة — تظهر متى وُجدت (‏D777)؛ وفي ‏D1104 تقرؤها لوحةُ «الصفقات» أيضاً */
export function PendingOrders({ s, owner }: { s: SaqrState; owner: boolean }) {
  const qc = useQueryClient(), book = useUsBook();
  const cancel = useMutation({
    mutationFn: (id: string) => marketApi.saqrOrderCancel(id, book),
    onSuccess: r => qc.setQueryData(["saqr", book], r.data.data),
  });
  const rows = s.orders || [];
  if (!rows.length) return null;
  return (
    <div className="sp-pend" data-role="sp-orders">
      <h4>أوامرُ شراءٍ معلّقة <Num v={`${rows.length}`} className="sp-count" /></h4>
      {rows.map(o => (
        <div key={o.id} className="sp-pend-r" data-role="sp-order">
          <span><b>{title(o.contract)}</b> × <Num v={`${o.qty}`} /> · {ordDesc(o)}
            {o.tp_px ? <> · جني <Num v={px(o.tp_px)} /></> : o.tp_pct ? <> · جني <Num v={`+${o.tp_pct}%`} /></> : null}
            {o.trail_pct ? <> · وقفٌ مطارِد <Num v={`−${o.trail_pct}%`} /></> : o.sl_px ? <> · وقف <Num v={px(o.sl_px)} /></> : o.sl_pct ? <> · وقف <Num v={`−${o.sl_pct}%`} /></> : null}
            {o.note ? <small className="sq-muted"> — {o.note}</small> : null}</span>
          {owner && <button type="button" className="btn-ghost sp-btn" onClick={() => cancel.mutate(o.id)} disabled={cancel.isPending} data-role="sp-order-cancel"><X size={14} /> إلغاء</button>}
        </div>
      ))}
    </div>
  );
}

export default function SaqrPortfolio({ market: fixed, lean }: { market?: Market; lean?: boolean } = {}) {
  /* ‏D1043 (المالك 2026-12-15: «في تبويب المحفظة مخلّفاتٌ للماضي… ولوحةُ المحفظة وعرضُها مكرّرٌ مرّتين»): ‏lean للمسارات —
     الخلاصةُ في ‏SaqrPerf وحدها، فلا لوحةَ أرقامٍ ثانيةً ولا «تجربةٌ جديدة»؛ والميزانيةُ تُعدَّل من «الإعدادات» */
  /* ‏D769 (المالك): «المحفظةُ داخل صقر — بجانب لوحة المعلومات والسجل»: تُعرض في تبويبه وسوقُها من مفتاحه */
  const owner = useAuthStore((s: any) => s.isOwner);
  const nav = useNavigate();
  const qc = useQueryClient();
  const [own, setMarket] = useSaqrMarket();
  const market = fixed ?? own;
  const q = useSaqr(market);
  const s = q.data;
  const usd = money(s?.ccy), susd = smoney(s?.ccy);
  const [reset, setReset] = useState<string | null>(null);
  /* ‏D767 (المالك): «أضف خيارَ تحديد الميزانية — 150 أو 100» — و‏D769: «المحفظةُ الآن — إذا صارت مثلاً 100 أرجعُ أعدّلها من جديد»: يكتب قيمتَها
     الآن، والفرقُ تمويلٌ يُضاف إلى النقد أو يُسحب منه — بلا محوٍ للسجلّ ولا تغييرٍ للربح المحسوب */
  const [bud, setBud] = useState<string | null>(null);
  const budM = useMutation({
    mutationFn: (b: number) => marketApi.saqrSettings({ equity_to: b }, market),
    onSuccess: r => { qc.setQueryData(["saqr", market], r.data.data); setBud(null); },
  });
  const cap = useMutation({
    mutationFn: (a: number) => marketApi.saqrCapital(a, market),
    onSuccess: r => { qc.setQueryData(["saqr", market], r.data.data); setReset(null); },
  });
  const onChart = (c: string) => { lsSet("sp_room_symbol", market === "sa" ? `${c}.SR` : c); nav("/watchlist"); };
  const head = fixed ? null : <MarketSwitch value={market} onChange={m => { setMarket(m); setReset(null); }} />;

  if (!s) return <div className="sp" data-role="sp">{head}<div className="h-40 skeleton rounded-xl" /></div>;
  const mult = s.capital ? s.equity / s.capital : 1;
  const goalX = s.capital ? s.goal / s.capital : 100;
  return (
    <div className="sp" data-role="sp" data-market={market}>
      {head}
      {!lean && <section key={market} className="sp-sum card card-rise" data-role="sp-sum">
        <div className="sp-kpi big"><small>رأسُ المال الآن</small><b><Num v={usd(s.equity)} /></b>
          <span className={tone(s.pl)}><Num v={susd(s.pl)} /> (<Num v={spct(s.pl_pct)} />) منذ البداية</span></div>
        <div className="sp-kpi"><small>النقد</small><b><Num v={usd(s.cash)} /></b><span>للصفقة الواحدة {market === "us" && s.settings?.per_trade ? <Num v={usd(s.settings.per_trade, 0)} /> : <>حتى <Num v={`${Math.round(s.tier.frac * 100)}%`} /></>} · <Num v={`${s.tier.seats}`} /> مراكز</span></div>
        <div className="sp-kpi" data-role="sp-budget"><small>الميزانية</small>
          {bud == null
            ? <b className="sp-bud"><Num v={usd(s.capital)} />{owner && <button type="button" className="btn-ghost sp-btn" onClick={() => setBud(String(Math.round(s.equity)))} data-role="sp-budget-edit">تعديل</button>}</b>
            : <form className="sp-budf" onSubmit={e => { e.preventDefault(); const b = Number(bud); if (b >= 10) budM.mutate(b); }}>
                <label><small>قيمةُ المحفظة الآن</small>
                <input className="sp-in" type="number" min={10} step={10} dir="ltr" value={bud} onChange={e => setBud(e.target.value)} aria-label="قيمةُ المحفظة الآن" data-role="sp-budget-in" /></label>
                {(market === "sa" ? [1000, 5000, 10000] : [100, 150, 300, 500, 1000]).map(v => <button key={v} type="button" className={"seg-btn chip" + (Number(bud) === v ? " on" : "")} onClick={() => setBud(String(v))}><Num v={usd(v, 0)} /></button>)}
                <button type="submit" className="btn-primary sp-btn" disabled={budM.isPending} data-role="sp-budget-ok">حفظ</button>
                <button type="button" className="btn-ghost sp-btn" onClick={() => setBud(null)}>تراجع</button>
                {budM.isError && <span className="sp-err">{err(budM.error)}</span>}
              </form>}
          <span>اكتب قيمتَها الآن — الفرقُ يُضاف إلى النقد أو يُسحب منه، والسجلُّ كما هو</span>
        </div>
        <div className="sp-kpi"><small>المحقَّق</small><b className={tone(s.realized)}><Num v={susd(s.realized)} /></b><span>العمولات <Num v={usd(s.fees)} /></span></div>
        {s.day?.target ? (
          /* ‏D980: بطاقةُ اليوم الوحيدة في «المحفظة والمتابعة» — فيها ما كان في بطاقة اللوحة: وقتُ بلوغ الهدف وصفقاتُ اليوم والنمط */
          <div className="sp-kpi" data-role="sp-day"><small>ربحُ اليوم</small><b className={tone(s.day.pl)}><Num v={susd(s.day.pl)} /></b>
            <span>هدفُ اليوم <Num v={usd(s.day.target, 0)} />{s.settings?.mode === "attack" ? " · النمطُ الهجوميّ" : ""}
              {s.day.hit ? <> · بلغه <Num v={hhmm(s.day.hit)} /> ✓</> : <> · صفقاتُ اليوم <Num v={`${s.day.new}`} /></>}</span>
            <span className="sp-bar"><i style={{ width: `${s.day.progress ?? 0}%` }} /></span></div>
        ) : null}
        <div className="sp-goal" data-role="sp-goal">
          <div className="sp-goal-h"><span>من <Num v={usd(s.capital, 0)} /> إلى <Num v={usd(s.goal, 0)} /></span><b><Num v={`×${mult.toFixed(2)}`} /> من <Num v={`×${goalX.toFixed(0)}`} /></b></div>
          <span className="sp-bar gold"><i style={{ width: `${s.progress ?? 0}%` }} /></span>
        </div>
      </section>}

      <section className="sp-sec" data-role="sp-open">
        <ManualTools key={market} s={s} owner={owner} market={market} title={<h3>المراكزُ المفتوحة <Num v={`${s.positions.length}`} className="sp-count" /></h3>} />
        <PendingOrders s={s} owner={owner} />
        {s.positions.length === 0
          ? <p className="sp-empty" data-role="sp-none">لا مراكزَ مفتوحة — {s.session?.state === "open" ? "صقرٌ يبحث في السوق." : `السوقُ الأمريكيّ ${s.session?.label || "مغلق"}${s.session?.detail ? ` (${s.session.detail})` : ""}.`}</p>
          : <div className="sp-grid">{s.positions.map((p, i) => <Position key={p.id} p={p} owner={owner} onChart={onChart} i={i} market={market} ccy={s.ccy} />)}</div>}
      </section>

      <section className="sp-sec" data-role="sp-closed">
        <header className="sp-sec-h"><h3>الصفقاتُ المغلقة <Num v={`${s.n_closed}`} className="sp-count" /></h3>
          {s.win_rate != null && <span className="sp-meta">رابحة <Num v={`${s.wins}`} /> · خاسرة <Num v={`${s.losses}`} /> · النجاح <Num v={`${s.win_rate.toFixed(0)}%`} /></span>}
        </header>
        {s.closed.length === 0 ? <p className="sp-empty">لم تُغلق صفقةٌ بعد.</p> : (
          <div className="sp-table" role="table" aria-label="الصفقاتُ المغلقة">
            <div className="sp-tr head" role="row"><span>العقد</span><span>الدخول ⇐ الخروج</span><span>السعر</span><span>النتيجة</span><span>السبب</span></div>
            {s.closed.map(c => (
              <div key={c.id + c.closed} className="sp-tr" role="row" data-role="sp-closed-row">
                <span><b>{c.kind === "stock" ? <><Num v={c.symbol} />{c.name ? ` · ${c.name}` : ""}</> : title(c.contract)}</b> <Num v={`×${c.qty}`} className="sp-sub" /></span>
                <span data-role="sp-closed-time"><Num v={`${stamp(c.opened)} ⇐ ${stamp(c.closed)}`} /> <Dur v={held(c.opened, c.closed)} className="sp-sub" /></span>
                <span><Num v={`${px(c.entry_px)} ⇐ ${px(c.exit_px)}`} /></span>
                <span className={tone(c.pl)}><Num v={susd(c.pl)} /> <Num v={spct(c.pl_pct)} className="sp-sub" /></span>
                <span className="sp-reason">{c.reason_ar}</span>
              </div>
            ))}
          </div>
        )}
      </section>

      {owner && !lean && (
        <section className="sp-sec" data-role="sp-reset">
          <header className="sp-sec-h"><h3>تجربةٌ جديدة</h3>
            {reset == null && <button type="button" className="btn-ghost sp-btn" onClick={() => setReset(String(s.capital))} data-role="sp-reset-open"><RotateCcw size={14} /> برأس مالٍ جديد</button>}
          </header>
          {reset != null && (
            <form className="sp-addf" onSubmit={e => { e.preventDefault(); const a = Number(reset); if (a >= 10) cap.mutate(a); }}>
              <label><small>رأسُ المال</small><input className="sp-in" type="number" min={10} step={10} dir="ltr" value={reset} onChange={e => setReset(e.target.value)} /></label>
              <span className="sp-warn">تُغلق التجربةُ الحالية (<Num v={usd(s.equity)} />) وتُحفظ ملخّصةً والدفترُ كاملاً في الأرشيف، وتبدأ أخرى من الصفر — وأوامرُك كما هي.</span>
              <button type="submit" className="btn-primary sp-btn" disabled={cap.isPending} data-role="sp-reset-ok">ابدأ</button>
              <button type="button" className="btn-ghost sp-btn" onClick={() => setReset(null)}>تراجع</button>
            </form>
          )}
          {s.runs.length > 0 && (
            <ul className="sp-runs">{s.runs.map(r => <li key={r.started}><Num v={`${dday(r.started)} ⇐ ${dday(r.ended)}`} /> · <Num v={usd(r.capital, 0)} /> ⇐ <Num v={usd(r.equity)} /> · <Num v={`${r.trades}`} /> صفقة</li>)}</ul>
          )}
        </section>
      )}
    </div>
  );
}
