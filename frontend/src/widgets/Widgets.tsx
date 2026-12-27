/**
 * Widget registry — every widget is an independent, self-contained unit
 * (own data fetching via react-query, own empty state). Adding/removing/
 * moving/resizing any widget never affects the rest of the system.
 * Doctrine: NO fake data — if a widget has no real data it says so.
 */
import React, { useState } from "react";
import { useAuthStore } from "../store/authStore";
import { createPortal } from "react-dom";
import { NumInput } from "../components/common/UI";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from "recharts";
import {
  TrendingUp, TrendingDown, Wallet, Target, Activity, Landmark,
  Coins, Building2, Newspaper, CalendarDays, Sparkles, Bell, ArrowUp, ArrowDown, X, Plus, Trash2, Pencil, Gem, RotateCcw
} from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { portfolioApi, goalsApi, cashApi, marketApi, aiApi, notificationsApi, notesApi } from "../services/api";
import SectorInfographic, { buildSectorData } from "../components/common/SectorInfographic";
import { lookupCompany } from "../data/saudiCompanies";
import DateInput from "../components/common/DateInput";
import CompanyLogo from "../components/common/CompanyLogo";

/* اللوحة الأساسية الأولى (ما قبل 3d96cf1) بترتيبها الأصلي، لكنْ بالرموز
   لا بقيمٍ ثابتة: القيمة الثابتة لا تعرف المظهر ولا يطالها تغييرٌ لاحق.
   وأُخرجت منها أحبار الدلالة التي كانت مدسوسةً في مواضع ٣ و٦: الأخضر
   والأحمر هنا يقولان «القطاع رقم ٣» وهو معنًى لا يملكانه — والقاعدة
   نفسها هي ما جعل الأشرطة تُقرأ صارخةً. */
const COLORS = ["var(--chart-1)","var(--chart-2)","var(--chart-3)","var(--chart-4)","var(--chart-5)","var(--chart-6)","var(--chart-7)"];
const fmt = (n: number) => (n ?? 0).toLocaleString("en-US", { maximumFractionDigits: 0 });
const fmt2 = (n: number) => (n ?? 0).toLocaleString("en-US", { maximumFractionDigits: 2 });
const fmtPct = (n: number) => (n >= 0 ? "+" : "") + (n ?? 0).toFixed(2) + "%";

/* ── Shared data hooks (react-query dedupes across widgets) ── */
function useSummary() {
  return useQuery({ queryKey: ["portfolio-summary"], queryFn: () => portfolioApi.summary().then(r => r.data.data) });
}
function useHoldings() {
  return useQuery({
    queryKey: ["portfolio"],
    queryFn: () => portfolioApi.get().then(r => Array.isArray(r.data?.data) ? r.data.data : []),
  });
}
function useCash() {
  return useQuery({ queryKey: ["cash"], queryFn: () => cashApi.balance().then(r => r.data?.data) });
}

function Empty({ label = "لا توجد بيانات حالياً" }: { label?: string }) {
  return <div className="flex-1 flex items-center justify-center text-[var(--ink-muted)] text-[12.5px] py-4">{label}</div>;
}

/* ── Stat widgets ── */
function StatWidget({ label, value, sub, icon: Icon, ic, color, cls = "" }: any) {
  return (
    <div className="h-full flex flex-col justify-center gap-1 px-1">
      <div className={"mc-icon " + ic}><Icon size={14} style={{color}} /></div>
      <div className="mc-lbl">{label}</div>
      <div className={"mc-val " + cls}>{value}</div>
      {sub && <div className="mc-sub">{sub}</div>}
    </div>
  );
}

/* Small shared modal shell for the widget detail popups below */
function DetailModal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  // Portal to <body>: widgets live inside react-grid-layout items, which are
  // CSS-transformed — a transform creates a new containing block for
  // position:fixed, so without a portal this overlay would be trapped
  // inside the small widget tile instead of covering the screen.
  return createPortal(
    <div className="modal-overlay" onClick={e => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="modal-box fade-in" style={{ maxWidth: 460 }}>
        <div className="flex items-center justify-between mb-4">
          <h3 className="modal-title">{title}</h3>
          <button onClick={onClose} title="إغلاق" aria-label="إغلاق" className="text-[var(--ink-muted)] hover:text-[var(--ink)] p-1"><X size={16} /></button>
        </div>
        {children}
      </div>
    </div>,
    document.body
  );
}


/* ── Wealth banner ── */
export function WealthW({ actions }: { actions?: React.ReactNode } = {}) {
  const { data: s } = useSummary();
  const { data: c } = useCash();
  const mv = s?.total_current_value ?? 0, inv = s?.total_cost ?? 0;
  const u = mv - inv, up = u >= 0;
  const cash = c?.available_cash ?? c?.total_cash ?? 0;
  /* ‏D1192: ما لم يصل بعدُ «—» لا صفرٌ. كانت الثروةُ تُعرض أثناء التحميل نقداً وحده، والقيمةُ السوقيةُ «0»،
     وربحٌ «+0» — أرقامٌ لا مصدر لها. فلا يُجمع الإجماليُّ إلا وقد وصل طرفاه. */
  const hasS = s != null, hasC = c != null;

  /* نسبة التغيّر للقيمة السوقية — تُقاس من نفس المبلغ المعروض بجانبها:
     (القيمة السوقية − المدفوع) ÷ المدفوع. كانت تأخذ رقم «عائد المحفظة» من
     الخادم، وهو مقياسٌ آخر تماماً (الإنتاج المحقّق لا الارتفاع السعري)، فيظهر
     مبلغُ ربحٍ غير محقّق بجانب نسبةٍ لا تُنتجه أبداً — رقمان لا يتحققان
     أحدهما من الآخر ولا يستطيع القارئ ربطهما، فيبدوان عشوائيين. */
  const mvChangePct = inv ? u / inv * 100 : 0;

  /* **مقياسٌ واحد لا خمسة.** كان الباند يعرض «الربح المحقّق» و«الموزَّع (DPI)»
     جنباً إلى جنب، والثاني أكبر من الأول دائماً لأن بسطه يحوي رأس المال
     العائد — فيُقرأ الأكبر إنجازاً وهو ليس كذلك.
     صافي الربح = الثروة − رأس مال المشروع (صافي الضخّ المسجَّل). مربوطٌ
     بالنقد الفعلي والقيمة السوقية الفعلية، ولا يخدعه نقصٌ في السجل. والضخّ
     لا يحرّكه: كل إيداع يرفع الطرفين بنفس القدر. */
  const netProfit = s?.net_profit ?? null;

  return (
    <div className="wealth h-full">
      {actions && (
        <div style={{position: "absolute", top: 12, left: 12, display: "flex", gap: 8, zIndex: 2}}>
          {actions}
        </div>
      )}
      <div className="wealth-top">
        <div className="wealth-lbl">إجمالي الثروة</div>
        <div className="wealth-val">{hasS && hasC ? fmt(mv + cash) : "—"}</div>
        <div className={"wealth-ch" + (up ? "" : " neg")} style={hasS ? undefined : { visibility: "hidden" }}>
          {up ? <TrendingUp size={13} /> : <TrendingDown size={13} />}
          <span className="wealth-pl" dir="ltr">{(up ? "+" : "")}{fmt(u)}</span> أرباح غير محققة
          <span className="chg" dir="ltr" data-up={up ? "1" : "0"}>{fmtPct(mvChangePct)}</span>
        </div>
      </div>
      <div className="wealth-stats">
        <div><div className="wealth-stat-lbl">القيمة السوقية</div><div className="wealth-stat-val">{hasS ? fmt(mv) : "—"}</div></div>
        <div><div className="wealth-stat-lbl">إجمالي المدفوع</div><div className="wealth-stat-val">{hasS ? fmt(inv) : "—"}</div></div>
        <div title={hasS && hasC ? `الثروة ${fmt(mv + cash)} − رأس مال المشروع ${fmt(s?.contributed_capital ?? 0)}` : undefined}>
          <div className="wealth-stat-lbl">صافي الربح</div>
          {/* رقمٌ بلا نسبة: النسبة نفسها معروضةٌ أسفل الصفحة في عائد
              المحفظة، وتكرارها هنا يزحم الباند بلا معلومةٍ جديدة. */}
          <div className={"wealth-stat-val " + (netProfit != null && netProfit < 0 ? "loss" : "profit")}>
            {netProfit == null ? "—" : <span className="chg" dir="ltr" data-up={netProfit >= 0 ? "1" : "0"}>{(netProfit >= 0 ? "+" : "") + fmt(netProfit)}</span>}
          </div>
        </div>
        <div><div className="wealth-stat-lbl">السيولة المتاحة</div><div className="wealth-stat-val">{hasC ? fmt(cash) : "—"}</div></div>
      </div>
    </div>
  );
}

/* ── Portfolio Health — used to be a separate financial/technical-analysis
   score (from /portfolio/health) shown right above "التقييم العام" from
   the SAME evaluate() engine used in the report — two different numbers
   confusingly labelled almost the same thing. Now it's just a visual
   (diverging bar) presentation of that one same overall_score, computed
   once in AIPage's evaluation query and passed in here, so "تقييم المحفظة"
   and "التقييم العام" are always literally the same number. ── */
export function PortfolioHealthW({ score }: { score: number | null | undefined }) {
  if (score == null) {
    return (
      <div className="flex flex-col">
        <Empty label="لا توجد بيانات تحليل كافية بعد" />
      </div>
    );
  }

  const color = score >= 70 ? "var(--pos-ink)" : score >= 45 ? "var(--warn-ink)" : "var(--neg-ink)";

  return <ScoreTrend score={score} color={color} />;
}

/**
 * شريط التقييم — نموذج «الاتجاه»: الدرجة اليوم، وخطُّ درجاتك السابقة.
 *
 * الرقم وحده يقول «أين أنت»، ولا يقول «إلى أين تسير». ومحفظةٌ عند ٦٥ صاعدةً
 * من ٥٢ ليست كمحفظةٍ عند ٦٥ هابطةً من ٧٨ — والشريط القديم يعرضهما سواءً.
 *
 * **مصدر الخطّ:** `evaluation_score` من اللقطات اليومية — وهو **نفس** الرقم
 * المعروض فوقه. ولا يُرسم من `governance_score` وإن كان أوفر تاريخاً: ذاك
 * مقياس الحوكمة والالتزام الشرعي، ورسمُ تاريخه تحت رقم التقييم يُنتج خطّاً
 * لا ينتهي إلى رقمه — بيانٌ كاذب لا يُكتشف لأنه يبدو صحيحاً.
 *
 * ولأن العمود جديد، تبدأ اللقطات القديمة فارغة. فلا يُرسم خطٌّ حتى تجتمع
 * نقطتان، ويُقال ذلك صراحةً: «يُبنى الخطّ مع الأيام» — لا فراغٌ صامت يُقرأ
 * كأنّ التقييم لم يتحرّك.
 */
function ScoreTrend({ score, color }: { score: number; color: string }) {
  const { data: hist = [] } = useQuery({
    queryKey: ["portfolio-history"],
    queryFn: () => portfolioApi.history().then(r => Array.isArray(r.data?.data) ? r.data.data : []),
  });
  const series = (hist as any[])
    .filter(p => p.evaluation_score != null)
    .map(p => ({ d: String(p.date), v: Number(p.evaluation_score) }))
    .slice(-60);

  const W = 300, H = 56, PAD = 5;
  /* ══ مقياسٌ ثابتٌ لا يتمدّد مع البيانات ══ (بأمر المالك · D188)
     كان المدى يُشتقّ من أدنى القياسات وأعلاها، فدرجةُ ‎٩٠ إن كانت أدنى ما
     سُجّل رُسمت في قاع الصندوق — «رأسُ الخطّ إلى أسفل والدرجة ٩٠+».
     المقياسُ الآن يشمل العتبتين دائماً (‏٤٥ و‎٧٠) ويتّسع لما خرج عنهما،
     فموضعُ النقطة يعني شيئاً في نفسه لا بالنسبة لجيرانها. والعتبتان
     خطّان خافتان — «مستوياتٌ مخفية» كما طلب: تُقرأ حين تُطلب ولا تزاحم. */
  let path = "", endX = 0, endY = 0, yOf = (_v: number) => 0;
  const vals = series.map(p => p.v);
  const lo = Math.max(0, Math.min(40, ...(vals.length ? vals : [40])));
  const hi = Math.min(100, Math.max(80, ...(vals.length ? vals : [80])));
  const sp = (hi - lo) || 1;
  yOf = (v: number) => PAD + (hi - v) / sp * (H - PAD * 2);
  if (series.length >= 2) {
    const x = (i: number) => PAD + i * (W - PAD * 2) / (series.length - 1);
    const y = yOf;
    path = series.map((p, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p.v).toFixed(1)).join(" ");
    endX = x(series.length - 1); endY = y(series[series.length - 1].v);
  }
  const delta = series.length >= 2 ? series[series.length - 1].v - series[0].v : null;
  const word = score >= 70 ? "جيّدة" : score >= 45 ? "متوسّطة" : "تحتاج مراجعة";

  return (
    <div className="flex flex-col">
      <div className="flex items-baseline justify-between mb-1">
        <div className="flex items-baseline gap-2">
          <span className="text-2xl font-extrabold tabular-nums" dir="ltr" style={{ color }}>
            {score.toFixed(0)}
          </span>
          <span className="text-[12.5px]" style={{ color: "var(--ink-muted)" }}>{word}</span>
        </div>
        {delta != null && (
          /* الفارق رقماً أولاً ثم نصّاً — بلا هذا الفصل ينقلب في العربية
             فيُقرأ «18+» بدل «+18». */
          <span className="text-[12.5px] font-semibold"
            style={{ color: delta >= 0 ? "var(--pos-ink)" : "var(--neg-ink)" }}>
            <span className="tabular-nums" dir="ltr">{delta >= 0 ? "+" : "−"}{Math.abs(delta).toFixed(0)}</span>
            {" "}منذ أول قياس
          </span>
        )}
      </div>

      {series.length >= 2 ? (
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full" style={{ height: 56, direction: "ltr" }}
          role="img" aria-label={`اتجاه التقييم: ${score.toFixed(0)} من 100`}>
          {/* المستويان: يُرسمان أوّلاً فيبقيان تحت الخطّ. */}
          {[45, 70].map(lvl => (
            <line key={lvl} x1={PAD} x2={W - PAD} y1={yOf(lvl)} y2={yOf(lvl)}
                  stroke="var(--hairline)" strokeWidth={1} strokeDasharray="3 4" />
          ))}
          <path d={path} fill="none" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
          <circle cx={endX} cy={endY} r={7} fill={color} opacity={0.16} />
          <circle cx={endX} cy={endY} r={3.2} fill={color} />
        </svg>
      ) : (
        <div className="text-[12.5px] py-4" style={{ color: "var(--ink-muted)" }}>
          {series.length === 1
            ? "سُجّل أول قياس — يظهر الخطّ مع القياس التالي"
            : "يُبنى خطّ الاتجاه مع الأيام — تُسجَّل درجة واحدة يومياً"}
        </div>
      )}

      {/* العتبتان مكتوبتان: الخطّ يقول الاتجاه، وهذه تقول أين تقف منه. */}
      <div className="flex items-center justify-between text-[12px] mt-1" style={{ color: "var(--ink-muted)" }}>
        {/* «جيّدة» يميناً و«متوسّطة» يساراً — بأمر المالك. */}
        <span>جيّدة عند 70</span>
        <span>متوسّطة عند 45</span>
      </div>
    </div>
  );
}


/* ── Charts ── */
/* ‏D1188: انتظارُ البيانات بحجمها — لا «لا توجد» تومض قبل وصولها، ولا قفزةَ حين تصل */
const Wait = ({ h }: { h: number }) => <div className="skeleton dm-wait" style={{ height: h }} role="status" aria-label="جارٍ التحميل" />;

/* ‏D1188: مبدّلُ التطبيق بصبغةٍ تنزلق بين خياراته — على زجاج البطاقة المتدرّجة */
function Pills({ opts, val, on, label, role }: { opts: readonly { k: string; label: string }[]; val: string; on: (k: string) => void; label: string; role: string }) {
  const at = Math.max(0, opts.findIndex(o => o.k === val));
  return (
    <div className="dm-pills" role="radiogroup" aria-label={label} data-role={role} style={{ "--n": opts.length, "--i": at } as any}>
      <i aria-hidden />
      {opts.map(o => <button key={o.k} type="button" role="radio" aria-checked={o.k === val} onClick={() => on(o.k)}>{o.label}</button>)}
    </div>
  );
}

function PerfW() {
  // Real daily snapshots recorded automatically by the backend — never fabricated.
  const { data: hist = [], isPending } = useQuery({
    queryKey: ["portfolio-history"],
    queryFn: () => portfolioApi.history().then(r => Array.isArray(r.data?.data) ? r.data.data : []),
  });
  const points = hist.filter((p: any) => (p.market_value || 0) > 0 || (p.invested_amount || 0) > 0);

  /* ══ الأعمدة الشهرية ══ آخرُ لقطةٍ في الشهر هي حالتُه، لا متوسّطه: المتوسّط يخترع رقماً لم يقع في يومٍ قطّ. */
  const months = React.useMemo(() => {
    const by = new Map<string, any>();
    for (const p of points) by.set(String(p.date).slice(0, 7), p);  // آخر يومٍ يغلب
    /* ‏D930 (المالك 2026-12-05: «آخرُ ثلاثة أشهرٍ أحمر مع أنّ صافي الربح موجب — اجعل الأداءَ على صافي الربح لا فارق القيمة»):
       الرقمُ واللونُ صافي الربح بالتعريف الموحّد — (السوقيةُ + النقد) − صافي الضخّ حتى ذلك الشهر — ورأسُ المال تحته.
       كان «السوقيةُ − تكلفةُ المراكز» وحده: لا نقدَ ولا ربحَ محقَّقاً ولا توزيعات.
       ولقطةٌ بلا سجلّ ضخٍّ تبقى على ما كانت (لا مرجعَ لصافي الربح فيها). */
    return [...by.entries()].slice(-8).map(([k, p]) => {
      const np = typeof p.net_profit === "number" ? p.net_profit : null;
      return {
        key: k,
        label: new Date(k + "-01").toLocaleDateString("ar-SA-u-ca-gregory-nu-latn", { month: "short" }),
        net: np !== null,
        inv: np !== null ? (p.contributed || 0) : (p.invested_amount || 0),
        mv: np !== null ? (p.market_value || 0) + (p.cash_balance || 0) : (p.market_value || 0),
        gap: np !== null ? np : (p.market_value || 0) - (p.invested_amount || 0),
      };
    });
  }, [points]);
  const [pick, setPick] = useState<string | null>(null);
  const cur = months.find(m => m.key === pick) ?? months[months.length - 1];

  /* ‏D1188 (المالك 2026-12-27: «أريد إعادة تصميمها بأسلوب التطبيق وبهويته»): كان رأسُ المال والثروةُ عمودين متجاورين على
     مقياسٍ واحد، فيبدوان متساويين والربحُ بينهما لا يُرى. فصار لكلٍّ مقياسُه: صافي الربح أعمدةً حول خطّ الصفر، ورأسُ المال
     شريطاً تحتها — والشهرُ المختارُ يكتب رأسَ ماله وثروتَه بالرقم. */
  const hi = Math.max(0, ...months.map(m => m.gap)), lo = Math.min(0, ...months.map(m => m.gap));
  const span = hi - lo || 1, zero = (hi / span) * 100;
  const cap = Math.max(1, ...months.map(m => m.inv));

  return (
    <section className="dm-panel" data-role="dm-perf">
      <header className="dm-h">
        <h3>أداء المحفظة</h3>
        {cur && (
          <dl className="dm-pair" key={cur.key} data-role="dm-perf-pick">
            <div><dt>رأس المال</dt><dd>{fmt(cur.inv)}</dd></div>
            <div><dt>{cur.net ? "الثروة" : "القيمة السوقية"}</dt><dd>{fmt(cur.mv)}</dd></div>
          </dl>
        )}
      </header>
      {isPending ? <Wait h={196} /> : months.length ? (
        <>
          {/* اتّجاه الزمن من اليسار إلى اليمين — كبقية رسوم التطبيق وكخطّ اتجاه التقييم: اختلافُهما يجعل المالك يعيد ضبط عينه بين بطاقةٍ وأخرى. */}
          <div className="dm-months" dir="ltr" data-red={lo < 0 ? "1" : undefined} data-len={Math.min(9, Math.max(...months.map(m => fmt(Math.abs(m.gap)).length + 1)))} style={{ "--zero": zero + "%" } as any}>
            {months.map((m, i) => {
              const pos = m.gap >= 0;
              const ink = pos ? "var(--pos-ink)" : "var(--neg-ink)";
              const size = (Math.abs(m.gap) / span) * 100;
              return (
                <button key={m.key} type="button" className="dm-month" aria-pressed={m.key === cur?.key} onClick={() => setPick(m.key)}
                  style={{ "--at": i } as any}
                  aria-label={`${m.label}: صافي الربح ${pos ? "+" : "−"}${fmt(Math.abs(m.gap))}، رأس المال ${fmt(m.inv)}`}>
                  <span className="dm-net">
                    <i data-up={pos ? "1" : "0"} style={{ height: `${size}%`, [pos ? "bottom" : "top"]: pos ? `${100 - zero}%` : `${zero}%`, background: ink }} />
                    <b dir="ltr" data-role="perf-net" style={{ color: pos ? "var(--pos-fill)" : "var(--neg-fill)", [pos ? "bottom" : "top"]: pos ? `calc(${100 - zero + size}% + 5px)` : `calc(${zero + size}% + 5px)` }}>
                      {pos ? "+" : "−"}{fmt(Math.abs(m.gap))}
                    </b>
                  </span>
                  {/* عمودُ رأس المال بيجٌ بأمر المالك (انظر --paid-a في globals.css) */}
                  <span className="dm-cap"><i style={{ height: `${(m.inv / cap) * 100}%` }} /></span>
                  <small>{m.label}</small>
                </button>
              );
            })}
          </div>
          <div className="dm-legend">
            <span className="flex items-center gap-1.5">
              <i style={{ width: 11, height: 3, borderRadius: 2, background: "var(--pos-ink)" }} />صافي الربح</span>
            <span className="flex items-center gap-1.5">
              <i style={{ width: 11, height: 3, borderRadius: 2,
                          background: "linear-gradient(90deg, var(--paid-b), var(--paid-a))" }} />رأس المال</span>
          </div>
        </>
      ) : <p className="dm-none">لا توجد بيانات تاريخية حالياً.</p>}
    </section>
  );
}

function SectorsW() {
  const { data: h = [], isPending } = useHoldings();
  const data = buildSectorData(h.map((x: any) => ({ sector: x.company?.sector, value: x.current_value || 0 })));
  return (
    <section className="dm-panel" data-role="dm-sectors">
      <header className="dm-h">
        <h3>توزيع القطاعات</h3>
        {data.length > 0 && <span className="dm-note"><b>{data.length}</b> {data.length === 1 ? "قطاع" : data.length === 2 ? "قطاعان" : data.length <= 10 ? "قطاعات" : "قطاعاً"}</span>}
      </header>
      {isPending ? <Wait h={196} /> : data.length ? <SectorInfographic data={data} /> : <p className="dm-none">لا توجد قطاعات حالياً.</p>}
    </section>
  );
}

/* ── Goals / Summary ── */
/* ‏D1204 (المالك 2026-12-27: «اجعل الأهداف الاستثمارية قابلةً للحذف»): زرٌّ واحدٌ لكلّ هدف — اللمسةُ الأولى تسأل والثانيةُ تحذف */
function GoalDelete({ onDelete, busy }: { onDelete: () => void; busy?: boolean }) {
  const [ask, setAsk] = useState(false);
  return (
    <div className="dm-del" data-role="goal-delete" data-ask={ask ? "1" : undefined}>
      <button type="button" disabled={busy} onClick={() => (ask ? onDelete() : setAsk(true))}><Trash2 size={15} aria-hidden />{ask ? "تأكيد الحذف" : "حذف الهدف"}</button>
      {ask && <button type="button" onClick={() => setAsk(false)}>تراجع</button>}
    </div>
  );
}
function GoalName({ value, onChange, focus }: { value: string; onChange: (v: string) => void; focus?: boolean }) {
  return <div><label className="label">اسم الهدف</label><input className="input" data-role="goal-name" maxLength={60} value={value} onChange={e => onChange(e.target.value)} autoFocus={focus} /></div>;
}
function GoalEditModal({ goal, onClose }: { goal: any; onClose: () => void }) {
  const qc = useQueryClient();
  const [name, setName] = useState<string>(goal.name ?? "");
  const [current, setCurrent] = useState(String(goal.current_value ?? 0));
  const updateMut = useMutation({
    mutationFn: () => goalsApi.update(goal.id, Number(current) || 0, name.trim()).then(r => r.data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["goals-progress"] }); onClose(); },
  });
  const deleteMut = useMutation({
    mutationFn: () => goalsApi.remove(goal.id).then(r => r.data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["goals-progress"] }); onClose(); },
  });
  return (
    <DetailModal title={`تعديل هدف: ${goal.name}`} onClose={onClose}>
      <div className="space-y-3">
        <GoalName value={name} onChange={setName} />
        <div>
          <label className="label">القيمة الحالية المحققة نحو الهدف</label>
          <NumInput value={current} onChange={setCurrent} />
        </div>
        <p className="text-[12.5px] text-[var(--ink-muted)]">الهدف: {goal.target_type === "PERCENT" ? `${fmt(goal.target_value)}%` : fmt(goal.target_value)}{goal.deadline ? ` — بحلول ${new Date(goal.deadline).toLocaleDateString("en-GB")}` : ""}</p>
        <div className="flex gap-2 pt-2">
          <button className="btn-primary flex-1" disabled={!name.trim() || updateMut.isPending} onClick={() => updateMut.mutate()}>حفظ</button>
        </div>
        <GoalDelete busy={deleteMut.isPending} onDelete={() => deleteMut.mutate()} />
      </div>
    </DetailModal>
  );
}

function GoalAddModal({ ready, onReady, onClose }: { ready: { key: string; label: string; target: number }[]; onReady: (k: string, name: string, target: number) => void; onClose: () => void }) {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [targetType, setTargetType] = useState<"AMOUNT" | "PERCENT">("AMOUNT");
  const [target, setTarget] = useState("");
  const [deadline, setDeadline] = useState("");
  const [pick, setPick] = useState<string | null>(null);
  const full = !!name.trim() && Number(target) > 0;
  const choose = (x: { key: string; label: string; target: number }) => {
    const off = pick === x.key;
    setPick(off ? null : x.key); setName(off ? "" : x.label); setTarget(off ? "" : String(x.target));
  };
  const addMut = useMutation({
    mutationFn: () => goalsApi.add({
      goal_name: name, target_value: Number(target) || 0, target_type: targetType,
      deadline: deadline ? new Date(deadline).toISOString() : undefined,
    }).then(r => r.data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["goals-progress"] }); onClose(); },
  });
  return (
    <DetailModal title="هدف استثماري جديد" onClose={onClose}>
      <div className="space-y-3">
        {/* خياراتٌ جاهزةٌ تملأ النموذج: يتابعها التطبيقُ من أرقام المحفظة، فلا نوعَ لها ولا تاريخ */}
        {ready.length > 0 && (
          <div className="dm-ready" data-role="goals-ready">
            <span className="label">أهداف جاهزة</span>
            <div>{ready.map(x => <button key={x.key} type="button" aria-pressed={pick === x.key} onClick={() => choose(x)}>{x.label}</button>)}</div>
          </div>
        )}
        <GoalName value={name} onChange={setName} focus={!ready.length} />
        <div className="dm-fold" data-shut={pick ? "1" : undefined}><div>
          <label className="label">نوع الهدف</label>
          <div className="flex gap-2">
            <button type="button" onClick={() => setTargetType("AMOUNT")}
              className={"flex-1 py-2 rounded-xl text-[12.5px] font-bold border transition-all " +
                (targetType === "AMOUNT" ? " text-[var(--brand-ink)] border-[var(--brand)]" : "border-[var(--hairline)] text-[var(--ink-muted)]")}>
              مبلغ (ريال)
            </button>
            <button type="button" onClick={() => setTargetType("PERCENT")}
              className={"flex-1 py-2 rounded-xl text-[12.5px] font-bold border transition-all " +
                (targetType === "PERCENT" ? " text-[var(--brand-ink)] border-[var(--brand)]" : "border-[var(--hairline)] text-[var(--ink-muted)]")}>
              نسبة عائد (%)
            </button>
          </div>
        </div></div>
        <div className="dm-tgt" data-one={pick ? "1" : undefined}>
          <div>
            <label className="label">{pick === "growth" ? "الهدف (٪ من إجمالي المدفوع)" : pick || targetType === "AMOUNT" ? "المبلغ المستهدف" : "نسبة العائد المستهدفة %"}</label>
            <NumInput value={target} onChange={setTarget} />
          </div>
          <div>
            <label className="label">تاريخ مستهدف (اختياري)</label>
            <DateInput className="input" value={deadline} onChange={e => setDeadline(e.target.value)} />
          </div>
        </div>
        <button className="btn-primary w-full" disabled={!full || addMut.isPending} onClick={() => (pick ? onReady(pick, name.trim(), Number(target)) : addMut.mutate())}>
          {addMut.isPending ? "جارٍ الإضافة…" : "إضافة الهدف"}
        </button>
      </div>
    </DetailModal>
  );
}

/* ‏D1188: صفُّ الهدف — رمزُه في إطاره، واسمُه وبيانُه، ونسبتُه، وشريطُه بتدرّج الهويّة تحته. صفٌّ واحدٌ للأهداف المدمجة وأهداف المالك. */
function GoalRow({ icon: Icon, label, pct, current, target, unit = " ﷼", onEdit }: { icon: any; label: string; pct: number; current: number; target: number; unit?: string; onEdit?: () => void }) {
  /* **الخسارة**: نسبةٌ سالبة كانت تُنتج `width: -20%` — قيمةٌ غير صالحة يسقطها
     المتصفّح فيعود العرض إلى الافتراضي، أي **شريطاً ممتلئاً** في يوم خسارة.
     فيُقصّ العرض عند صفر (لا شريط سالب)، ويُكتب الرقم بالأحمر صريحاً. */
  const neg = pct < 0;
  /* ══ هدفٌ غير موجب: لا نسبة له أصلاً ══
     قِيس في المتصفّح: هدفُ «الوصول للمليون» جاء بـ‎−1 فطُبعت النسبة
     ‎−32,846,290٪. القسمة على عددٍ سالبٍ أو صفر لا تُنتج نسبةً بأي معنى،
     وطباعةُ ناتجها تُخيف المالك برقمٍ لا وجود له. فيُقال «—» ويُترك
     الشريط فارغاً: غيابُ المرجع يُعلَن ولا يُموَّه برقم. */
  const noTarget = !(target > 0) || !Number.isFinite(pct);
  const width = noTarget ? 0 : Math.max(0, Math.min(100, pct));
  const red = neg && !noTarget;
  const Row: any = onEdit ? "button" : "div";
  return (
    <Row className="dm-goal" data-role="dm-goal" {...(onEdit ? { type: "button", onClick: onEdit, title: "تعديل الهدف" } : {})}>
      <span className="dm-ic" aria-hidden><Icon size={18} /></span>
      <span className="dm-goal-n">
        <b>{label}{onEdit && <Pencil size={12} aria-hidden />}</b>
        {/* بلا هدفٍ لا خسارة: الأحمر يقول «تراجعت» والمبلغ لم يتراجع، بل المرجع غائب. فيبقى بحبر المتن. */}
        <small><span className={red ? "neg" : undefined} dir="ltr">{fmt(current)}{unit}</span>{noTarget ? " · لم يُحدَّد هدف" : <> من <span dir="ltr">{fmt(target)}{unit}</span></>}</small>
      </span>
      <strong className={red ? "neg" : undefined} dir="ltr">{noTarget ? "—" : `${pct.toFixed(0)}%`}</strong>
      <span className="dm-bar" aria-hidden><i data-z={width ? undefined : "1"} style={{ width: width + "%" }} /></span>
    </Row>
  );
}

/* تحرير هدفٍ مدمج: رقمٌ واحد لا نموذج — الهدف هو كل ما يملكه المالك هنا. */
function BuiltinGoalEditModal({ goalKey, label, value, onSave, onDelete, onClose }:
  { goalKey: string; label: string; value: number; onSave: (name: string, v: number) => void; onDelete: () => void; onClose: () => void }) {
  const [name, setName] = useState(label);
  const [v, setV] = useState<string>(String(value ?? ""));
  const isPct = goalKey === "growth";
  return (
    <DetailModal title={`تعديل هدف: ${label}`} onClose={onClose}>
      <div className="space-y-3">
        <GoalName value={name} onChange={setName} />
        <div>
          <label className="label">
            {isPct ? "الهدف (٪ من إجمالي المدفوع)" : "الهدف (﷼)"}
          </label>
          <NumInput value={v} onChange={setV} />
        </div>
        <div className="flex gap-2">
          <button className="btn-primary flex-1 text-[12.5px]" disabled={!name.trim()} onClick={() => onSave(name.trim(), Number(v) || 0)}>حفظ</button>
          <button className="btn-ghost flex-1 text-[12.5px]" onClick={onClose}>إلغاء</button>
        </div>
        <GoalDelete onDelete={onDelete} />
      </div>
    </DetailModal>
  );
}

/* الأساسيّان اثنان (المالك 2026-12-27)، والثالثُ خيارٌ جاهزٌ حتى يُضاف */
const GOAL_READY: [string, string, string][] = [["million", "الوصول للمليون", "million_target"], ["growth", "استرداد رأس المال", "growth_target_pct"], ["income", "هدف صافي الربح", "income_target"]];
const GOAL_FIELD = Object.fromEntries(GOAL_READY.map(([k, , f]) => [k, f]));
const GOAL_ICON: Record<string, any> = { million: Gem, income: TrendingUp, growth: RotateCcw };

function GoalsW() {
  const { isOwner } = useAuthStore();
  const { data: goals = [] } = useQuery({
    queryKey: ["goals-progress"],
    queryFn: () => goalsApi.progress().then(r => Array.isArray(r.data?.data) ? r.data.data : []),
  });
  const { data: builtin, isPending: loading } = useQuery({
    queryKey: ["goals-builtin"],
    queryFn: () => goalsApi.builtin().then(r => r.data?.data),
  });
  const { data: sum } = useSummary();
  const growth: number | null = sum?.capital_growth_pct ?? null;
  const netProfit: number | null = sum?.net_profit ?? null;
  const costBasis: number = sum?.total_cost ?? 0;
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<any>(null);

  /* ── الأهداف المدمجة: إعداداتها على الخادم (هدف كلٍّ منها وترتيبها) ── */
  const qc = useQueryClient();
  const { data: cfg } = useQuery({
    queryKey: ["goals-builtin-config"],
    queryFn: () => goalsApi.builtinConfig().then(r => r.data?.data),
  });
  const saveCfg = useMutation({
    mutationFn: (d: any) => goalsApi.saveBuiltinConfig(d).then(r => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["goals-builtin-config"] });
      qc.invalidateQueries({ queryKey: ["goals-builtin"] });
    },
  });
  const [editKey, setEditKey] = useState<string | null>(null);

  const growthTargetPct: number = cfg?.growth_target_pct ?? 100;
  const gone: string[] = cfg?.hidden ?? builtin?.config?.hidden ?? [];
  const baseOrder: string[] = (cfg?.order?.length ? cfg.order : ["million", "income", "growth"]).filter((k: string) => !gone.includes(k));

  const targetOf = (k: string): number => (k === "growth" ? growthTargetPct : k === "million" ? (builtin?.million?.target ?? 1000000) : (builtin?.income?.target ?? 0));
  const bars: Record<string, { label: string; pct: number; current: number; target: number; unit?: string }> = {
    million: {
      label: cfg?.names?.million ?? "الوصول للمليون",
      pct: builtin?.million?.pct || 0,
      current: builtin?.million?.current || 0,
      target: builtin?.million?.target || 1000000,
    },
    income: {
      /* ══ اسمٌ يصف ما يقيسه ══
         كان اسمه «عائد المحفظة» — وفي التطبيق مقياسٌ بهذا الاسم بالضبط
         يعرض نسبةً (صافي الربح ÷ تكلفة المراكز = ‎+10.27٪). فيقرأ المالك
         في الشاشة الواحدة «عائد المحفظة ٣٧٪» و«عائد المحفظة ‎+10.27٪»
         ولا يستطيع ربطهما — كشفته لجنة كشف الأعطال بمسحٍ يقارن كل تسمية
         بقيمها عبر الشاشات.
         والرقم هنا — كما يقول تعليقه الأصلي — **صافي الربح بالريال**
         منسوباً إلى هدفٍ بالريال، لا عائداً بالنسبة. فالاسم يتبع المقياس. */
      label: cfg?.names?.income ?? "هدف صافي الربح",
      pct: builtin?.income?.pct || 0,
      current: builtin?.income?.current || 0,
      target: builtin?.income?.target || 0,
    },
    // استرداد رأس المال: نسبته من الهدف المحرَّر (١٠٠٪ = مضاعفة رأس المال).
    growth: {
      label: cfg?.names?.growth ?? "استرداد رأس المال",
      // النسبة تُمرَّر كما هي ولو كانت سالبة: الشريط يقصّها عند صفر ويكتبها
      // بالأحمر، فلا تُخفى خسارةٌ خلف شريطٍ فارغ بلا تفسير.
      pct: growth != null && growthTargetPct ? growth / growthTargetPct * 100 : 0,
      current: netProfit ?? 0,
      target: costBasis * growthTargetPct / 100,
    },
  };

  /* **الترتيب بالامتلاء**: الأقرب إلى هدفه أوّلاً، ثم ما يليه — فتقرأ العين
     تقدّمك متدرّجاً بلا أن تقفز بين شريطٍ ممتلئ وآخر فارغ. والترتيب المحفوظ
     يبقى فاصلاً عند التساوي فقط. */
  const order: string[] = [...baseOrder].sort((a, b) =>
    (bars[b]?.pct ?? 0) - (bars[a]?.pct ?? 0) || baseOrder.indexOf(a) - baseOrder.indexOf(b));

  return (
    <section className="dm-panel" data-role="dm-goals">
      <header className="dm-h">
        <h3>الأهداف الاستثمارية</h3>
        {isOwner && <button type="button" className="dm-add" title="إضافة هدف" aria-label="إضافة هدف" onClick={() => setAdding(true)}><Plus size={18} /></button>}
      </header>

      {/* الأهداف الثلاثة المدمجة تُحرَّر بلمس صفّها، وتُحفظ على الخادم فتبقى بعد التحديث. */}
      {!builtin && loading && <Wait h={196} />}
      {builtin && order.map((key) => {
        const bar = bars[key];
        if (!bar) return null;
        return <GoalRow key={key} icon={GOAL_ICON[key] ?? Target} label={bar.label} pct={bar.pct} current={bar.current} target={bar.target} unit={bar.unit}
          onEdit={isOwner ? () => setEditKey(key) : undefined} />;
      })}

      {/* أهدافك المضافة بنفس القاعدة: الأقرب إلى هدفه أوّلاً. */}
      {[...goals].sort((a: any, b: any) =>
        ((b.current_value || 0) / (b.target_value || 1)) - ((a.current_value || 0) / (a.target_value || 1))
      ).map((g: any) => <GoalRow key={g.id} icon={Target} label={g.name} pct={Math.min(100, ((g.current_value || 0) / (g.target_value || 1)) * 100)}
        current={g.current_value} target={g.target_value} unit={g.target_type === "PERCENT" ? "%" : " ﷼"} onEdit={isOwner ? () => setEditing(g) : undefined} />)}
      {!loading && !goals.length && (!builtin || !order.length) && <p className="dm-none">لا توجد أهداف حالياً.</p>}
      {editKey && (
        <BuiltinGoalEditModal
          goalKey={editKey}
          label={bars[editKey]?.label ?? ""}
          value={targetOf(editKey)}
          onSave={(name: string, v: number) => {
            saveCfg.mutate({ [GOAL_FIELD[editKey]]: v, names: { [editKey]: name } });
            setEditKey(null);
          }}
          onDelete={() => { saveCfg.mutate({ hidden: [...gone, editKey], names: { [editKey]: null } }); setEditKey(null); }}
          onClose={() => setEditKey(null)}
        />
      )}
      {adding && <GoalAddModal ready={GOAL_READY.filter(([k]) => gone.includes(k)).map(([key, label]) => ({ key, label, target: targetOf(key) }))}
        onReady={(k, name, v) => { saveCfg.mutate({ hidden: gone.filter(x => x !== k), names: { [k]: name }, [GOAL_FIELD[k]]: v }); setAdding(false); }} onClose={() => setAdding(false)} />}
      {editing && <GoalEditModal goal={editing} onClose={() => setEditing(null)} />}
    </section>
  );
}

/* Rank 1/2/3 of the same sorted movers list, each a standalone card —
   the fixed grid id ("gainer1".."loser3") stays static while whichever
   holding currently ranks there changes underneath it. */
function MoverRankW({ dir, rank }: { dir: 1 | -1; rank: number }) {
  const { data: h = [] } = useHoldings();
  const sorted = [...h].filter((x: any) => x.company).sort((a: any, b: any) => dir * ((b.unrealized_profit_pct || 0) - (a.unrealized_profit_pct || 0)));
  const top = sorted[rank];
  const up = dir === 1;
  return (
    <div className="h-full flex flex-col justify-center px-1">
      <p className="mc-lbl flex items-center gap-1">
        {up ? <ArrowUp size={12} className="text-[var(--pos-ink)]" /> : <ArrowDown size={12} className="text-[var(--neg-ink)]" />}
        {up ? "الأعلى ارتفاعاً" : "الأعلى انخفاضاً"} #{rank + 1}
      </p>
      {top ? (
        <>
          <p className="text-[var(--ink)] font-bold text-sm mt-1">{top.company.name_ar || top.company.name} <span className="text-[var(--ink-muted)] text-[12.5px]">{top.company.symbol}</span></p>
          <p className="text-sm font-bold mt-0.5" style={{color: (top.unrealized_profit_pct || 0) >= 0 ? "var(--pos-ink)" : "var(--neg-ink)"}}>{fmtPct(top.unrealized_profit_pct || 0)}</p>
        </>
      ) : <Empty />}
    </div>
  );
}

/* ‏D1188: الأعلى ارتفاعاً والأعلى انخفاضاً قائمتين متقابلتين بشعارات الشركات، وشريطُ كلّ شركةٍ بقدر نسبتها إلى أكبر القائمتين.
   والرابحةُ لا تُذكر في المنخفضة ولا العكس: محفظةٌ كلُّها رابحةٌ كانت تعرض «الأعلى انخفاضاً ‎+3%». */
const MoverList = ({ title, rows, peak, up }: { title: string; rows: any[]; peak: number; up: boolean }) => (
  <div className="dm-movs" data-role={up ? "dm-up" : "dm-down"}>
    <h3>{up ? <ArrowUp size={15} aria-hidden /> : <ArrowDown size={15} aria-hidden />}{title}</h3>
    {rows.length ? (
      <ul>
        {rows.map((x: any) => (
          <li key={x.id ?? x.company.symbol}>
            <CompanyLogo symbol={x.company.symbol} logoUrl={x.company.logo_url} size={36} />
            <span>
              <b title={x.company.name_ar || x.company.name}>{x.company.name_ar || x.company.name}</b>
              <small><em dir="ltr">{fmtPct(x.unrealized_profit_pct)}</em><span>{x.company.symbol}</span></small>
            </span>
            <i className="dm-bar" aria-hidden><i style={{ width: `${(Math.abs(x.unrealized_profit_pct) / peak) * 100}%` }} /></i>
          </li>
        ))}
      </ul>
    ) : <p className="dm-none">{up ? "لا توجد شركات مرتفعة حالياً." : "لا توجد شركات منخفضة حالياً."}</p>}
  </div>
);
function MoversW() {
  const { data: h = [], isPending } = useHoldings();
  const all = h.filter((x: any) => x.company && Number.isFinite(x.unrealized_profit_pct));
  const top = (dir: 1 | -1) => all.filter((x: any) => dir * x.unrealized_profit_pct > 0)
    .sort((a: any, b: any) => dir * (b.unrealized_profit_pct - a.unrealized_profit_pct)).slice(0, 3);
  const up = top(1), down = top(-1);
  const peak = Math.max(0.01, ...[...up, ...down].map((x: any) => Math.abs(x.unrealized_profit_pct)));
  return (
    <section className="dm-panel dm-two" data-role="dm-movers">
      {isPending ? <><Wait h={210} /><Wait h={210} /></> : <>
        <MoverList title="الأعلى ارتفاعاً" rows={up} peak={peak} up />
        <MoverList title="الأعلى انخفاضاً" rows={down} peak={peak} up={false} />
      </>}
    </section>
  );
}

/* ── نمو العائد ──────────────────────────────────────────────
 * التصميم السابق (أزرار الفترة أسبوع/شهر/٣أشهر/منذ التأسيس + مبدّل %/ر.س)، لكن
 * الحساب من «المحصول» نفسه (توزيعات + حصيلة البيع الرابحة + قيمة أسهم المنحة)
 * بتواريخه الفعلية — تراكمي من الصفر، لا يُستنتج من فارق القيمة السوقية. */
const RG_RANGES: { k: string; label: string; days: number | null }[] = [
  { k: "7",   label: "أسبوع",       days: 7 },
  { k: "30",  label: "شهر",         days: 30 },
  { k: "90",  label: "3 أشهر",      days: 90 },
  { k: "all", label: "منذ التأسيس", days: null },
];
const RG_UNITS = [{ k: "sar", label: "ر.س" }, { k: "pct", label: "%" }];

const DAY = 864e5;
const dm = (t: number) => new Date(t).toLocaleDateString("en-GB", { day: "2-digit", month: "2-digit", timeZone: "UTC" });
const mon = (t: number) => new Date(t).toLocaleDateString("ar-SA-u-ca-gregory-nu-latn", { month: "short", timeZone: "UTC" });

export function ReturnGrowthW() {
  const [range, setRange] = useState<string>("all");
  const [unit, setUnit] = useState<"pct" | "sar">("pct");
  const { data, isPending } = useQuery({
    queryKey: ["goals-income-timeline"],
    queryFn: () => goalsApi.incomeTimeline().then(r => r.data?.data),
  });
  const events: { date: string; amount: number }[] = data?.events ?? [];
  const invested = Number(data?.invested || 0);

  // منحنى تراكمي يومي من الصفر عبر أحداث العائد المؤرّخة.
  let run = 0;
  const cumAll = events.map(e => { run += Number(e.amount || 0); return { date: e.date, cum: run }; });

  const days = RG_RANGES.find(r => r.k === range)?.days ?? null;
  const cutoff = days == null ? null : (() => { const d = new Date(); d.setDate(d.getDate() - days); return d.toISOString().slice(0, 10); })();
  // خطّ الأساس: التراكم قبل بداية الفترة (فتُقاس الزيادة خلالها)؛ «منذ التأسيس»=صفر.
  const base = cutoff == null ? 0 : (cumAll.filter(p => p.date < cutoff).slice(-1)[0]?.cum ?? 0);
  const windowPts = cutoff == null ? cumAll : cumAll.filter(p => p.date >= cutoff);
  const val = (cum: number) => unit === "pct" ? (invested > 0 ? +(((cum - base) / invested) * 100).toFixed(2) : 0) : Math.round(cum - base);
  /* ‏D1188: المحورُ زمنٌ لا ترتيب — كانت الأحداثُ متساويةَ التباعد وإن فصل بينها يومٌ أو شهران. فالمنحنى يبدأ صفراً عند رأس الفترة،
     ويومُه الواحدُ نقطةٌ واحدة، وينتهي اليومَ بما بلغه. */
  const byDay = new Map<number, number>();
  for (const p of windowPts) byDay.set(Date.parse(p.date), val(p.cum));
  const points = [...byDay].map(([t, v]) => ({ t, v }));
  if (points.length) {
    const start = cutoff ? Date.parse(cutoff) : points[0].t - DAY, today = Date.parse(new Date().toISOString().slice(0, 10));
    if (points[0].t > start) points.unshift({ t: start, v: 0 });
    else points.unshift({ t: points[0].t - DAY, v: 0 });
    const last = points[points.length - 1];
    if (last.t < today) points.push({ t: today, v: last.v });
  }
  const curSar = windowPts.length ? Math.round(windowPts[windowPts.length - 1].cum - base) : 0;
  const curPct = invested > 0 ? +(((curSar) / invested) * 100).toFixed(2) : 0;
  const up = curSar >= 0;

  const t0 = points[0]?.t ?? 0, t1 = points[points.length - 1]?.t ?? 0, long = t1 - t0 > 150 * DAY;
  const ticks = [...new Set([0, 1, 2, 3].map(i => t0 + Math.round(((t1 - t0) * i) / 3 / DAY) * DAY))];
  const sar = <>{up ? "+" : "−"}{fmt(Math.abs(curSar))}</>;

  return (
    <section className="dm-hero" data-role="dm-growth">
      <header className="dm-h">
        <h3>نمو العائد</h3>
        <Pills opts={RG_UNITS} val={unit} on={k => setUnit(k as any)} label="وحدة العرض" role="dm-unit" />
      </header>
      {isPending ? <Wait h={230} /> : points.length >= 2 ? (
        <>
          <div className="dm-big" key={unit + range}>
            <b dir="ltr">{unit === "pct" ? fmtPct(curPct) : sar}</b>
            {unit === "sar" && <span>ر.س</span>}
            <small data-up={up ? "1" : "0"}>{unit === "pct" ? <><span dir="ltr">{sar}</span> ر.س</> : <span dir="ltr">{fmtPct(curPct)}</span>}</small>
          </div>
          <div className="dm-curve" dir="ltr">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={points} margin={{ top: 12, right: 14, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="dmFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" className="dm-s0" />
                    <stop offset="100%" className="dm-s1" />
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} />
                <XAxis dataKey="t" type="number" scale="time" domain={[t0, t1]} ticks={ticks} interval={0} tickLine={false} axisLine={false} tickMargin={8}
                  tickFormatter={(t: number) => long ? mon(t) : dm(t)} />
                <YAxis width={46} tickCount={4} tickLine={false} axisLine={false} tickFormatter={(v: number) => unit === "pct" ? `${v}%` : fmt(v)} />
                <Tooltip
                  contentStyle={{ background: "var(--pop)", border: "1px solid var(--line)", color: "var(--tip-text)", borderRadius: 12, fontSize: 12.5 }}
                  labelStyle={{ color: "var(--tip-text)", fontWeight: 400, marginBottom: 4 }}
                  itemStyle={{ color: "var(--tip-text)" }}
                  labelFormatter={(t: any) => new Date(Number(t)).toLocaleDateString("en-GB", { timeZone: "UTC" })}
                  formatter={(v: any) => [unit === "pct" ? `${fmtPct(Number(v))}` : `${fmt(Number(v))} ر.س`, "عائد متراكم"]}
                />
                <Area type="monotone" dataKey="v" className="dm-line" fill="url(#dmFill)" baseValue={0} isAnimationActive={false}
                  dot={(props: any) => props.index === points.length - 1
                    ? <g key="dm-end" className="dm-end"><circle cx={props.cx} cy={props.cy} r={9} /><circle cx={props.cx} cy={props.cy} r={4.5} /></g>
                    : (null as any)}
                  activeDot={{ r: 5, className: "dm-act" }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </>
      ) : <p className="dm-none">لا يوجد عائد مسجّل في هذه الفترة.</p>}
      {/* أزرار الفترة تبقى ظاهرة دائمًا حتى في الفترة الفارغة كي لا تعلق */}
      <Pills opts={RG_RANGES} val={range} on={setRange} label="الفترة" role="dm-range" />
    </section>
  );
}

/* ── Registry ─────────────────────────────────────────────── */
export interface WidgetDef {
  id: string;
  title: string;
  component: React.ComponentType;
  defaultSize: { w: number; h: number; minW?: number; minH?: number };
}

export const WIDGETS: WidgetDef[] = [
  { id: "wealth",      title: "بانر الثروة",          component: WealthW,      defaultSize: { w: 12, h: 2, minW: 6, minH: 2 } },
  { id: "perf",        title: "أداء المحفظة",         component: PerfW,        defaultSize: { w: 6, h: 3, minW: 4, minH: 3 } },
  { id: "returngrowth", title: "نمو العائد",           component: ReturnGrowthW, defaultSize: { w: 6, h: 3, minW: 4, minH: 3 } },
  { id: "sectors",     title: "توزيع القطاعات",       component: SectorsW,     defaultSize: { w: 6, h: 3, minW: 4, minH: 3 } },
  { id: "goals",       title: "الأهداف الاستثمارية",  component: GoalsW,       defaultSize: { w: 6, h: 3, minW: 3, minH: 2 } },
  { id: "gainer1",     title: "الأعلى ارتفاعاً #1",    component: () => <MoverRankW dir={1} rank={0} />,  defaultSize: { w: 4, h: 1 } },
  { id: "gainer2",     title: "الأعلى ارتفاعاً #2",    component: () => <MoverRankW dir={1} rank={1} />,  defaultSize: { w: 4, h: 1 } },
  { id: "gainer3",     title: "الأعلى ارتفاعاً #3",    component: () => <MoverRankW dir={1} rank={2} />,  defaultSize: { w: 4, h: 1 } },
  { id: "loser1",      title: "الأعلى انخفاضاً #1",    component: () => <MoverRankW dir={-1} rank={0} />, defaultSize: { w: 4, h: 1 } },
  { id: "loser2",      title: "الأعلى انخفاضاً #2",    component: () => <MoverRankW dir={-1} rank={1} />, defaultSize: { w: 4, h: 1 } },
  { id: "loser3",      title: "الأعلى انخفاضاً #3",    component: () => <MoverRankW dir={-1} rank={2} />, defaultSize: { w: 4, h: 1 } },
];

export const WIDGET_MAP: Record<string, WidgetDef> = Object.fromEntries(WIDGETS.map(w => [w.id, w]));

/* ‏D1188: أقسامُ «الرئيسي» بترتيبها المعتمد، وكلُّ قسمٍ بما يقابله في الشبكة المحفوظة (‏ids) — فتخطيطُ المالك القديمُ يبقى كما هو */
export const DASH_BLOCKS: { id: string; ids: string[]; component: React.ComponentType }[] = [
  { id: "growth",  ids: ["returngrowth"], component: ReturnGrowthW },
  { id: "movers",  ids: ["gainer1", "gainer2", "gainer3", "loser1", "loser2", "loser3"], component: MoversW },
  { id: "goals",   ids: ["goals"], component: GoalsW },
  { id: "sectors", ids: ["sectors"], component: SectorsW },
  { id: "perf",    ids: ["perf"], component: PerfW },
];
