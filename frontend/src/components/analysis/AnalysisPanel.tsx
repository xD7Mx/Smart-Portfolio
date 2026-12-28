import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { TrendingUp } from "lucide-react";
import { marketApi } from "../../services/api";
import { lookupCompany } from "../../data/saudiCompanies";
import { TrendBar, SafetyBar, FairValueBar } from "../common/ValueBars";
import LtrNums from "../common/LtrNums";
import FairValuePanel from "./FairValuePanel";
import HealthPanel from "./HealthPanel";

const TONE_COLOR: Record<string, string> = { green: "var(--pos-ink)", yellow: "var(--warn-ink)", red: "var(--neg-ink)", na: "var(--ink-muted)" };
const DECISION_COLOR: Record<string, string> = { "شراء قوي": "var(--pos-ink)", "شراء": "var(--pos-ink)", "انتظار": "var(--warn-ink)", "تجنب": "var(--neg-ink)" };

const fmt = (n: number, d = 2) => (n ?? 0).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const compact = (n: number) => {
  if (n == null) return "—";
  const a = Math.abs(n);
  if (a >= 1e9) return (n / 1e9).toLocaleString("en-US", { maximumFractionDigits: 2 }) + " مليار";
  if (a >= 1e6) return (n / 1e6).toLocaleString("en-US", { maximumFractionDigits: 2 }) + " مليون";
  return n.toLocaleString("en-US", { maximumFractionDigits: 0 });
};

const verdictColor = (v: string) =>
  v === "قوي جداً" ? "var(--pos-ink)" : v === "قوي" ? "var(--pos-ink)" : v === "متوسط" ? "var(--warn-ink)" : "var(--neg-ink)";

// Financial verdicts are now full decision sentences (not the old 4 fixed
// labels), so their color follows the score itself, not a string match.
const scoreColor = (score: number) => score >= 70 ? "var(--pos-ink)" : score >= 50 ? "var(--warn-ink)" : "var(--neg-ink)";
// Short tier word above the bar, matching the technical card's style
// ("ضعيف · هابط") — the full reasoning sentence lives on the Financial
// Statements tab, so it isn't repeated here too.
const scoreTier = (score: number) => score >= 70 ? "قوي" : score >= 50 ? "متوسط" : "ضعيف";
// Universal tag coloring rule: positive green, negative red, exactly zero
// neutral gray — applied to every indicator tag, not just one.
const signTagClass = (v: number, zeroTolerance = 0) =>
  v > zeroTolerance ? "tag-g" : v < -zeroTolerance ? "tag-r" : "tag-n";

/**
 * Full automatic company analysis — fundamentals + financial verdict +
 * technical verdict + strengths/weaknesses + AI score + decision.
 * Fetches on mount (no button); the backend caches 24h.
 */
/** ‏D1203: قوائمُ جاوزت تسعةَ أشهر ← لا رقمَ، ويُقال تاريخُ آخرها. */
function OldStatements({ asof }: { asof?: string | null }) {
  return (
    <div data-role="stmt-old">
      <div className="text-base text-[var(--ink-muted)]" style={{ fontWeight: 700 }}>غير متوفّر</div>
      {asof && <div className="text-[12px] mt-1" style={{ color: "var(--warn-ink)" }}>آخر القوائم <span dir="ltr" className="tabular-nums">{String(asof).slice(0, 7)}</span></div>}
    </div>
  );
}

export default function AnalysisPanel({ symbol, name }: { symbol: string; name?: string }) {
  const { data, isLoading, error } = useQuery({
    queryKey: ["analysis", symbol],
    queryFn: () => marketApi.company(symbol).then(r => r.data.data),
    enabled: !!symbol,
    retry: 0,
  });
  /* ══ رقمٌ واحد للسعر العادل (D485) ══ الصندوقُ وتفاصيلُه من المحرّك
     المرجَّح نفسِه — كان الصندوقُ يقرأ المحرّكَ القديم والتفاصيلُ المرجَّحَ،
     فيظهر رقمان للسهم نفسِه في شاشةٍ واحدة. والقديمُ احتياطٌ إن غاب. */
  const sym4 = symbol.replace(".SR", "");
  const { data: fvm, isLoading: fvmLoading } = useQuery({
    queryKey: ["fvm", sym4],
    queryFn: () => marketApi.fairValueModels(sym4).then(x => x.data?.data || null),
    staleTime: 30 * 60 * 1000,
  });
  const [open, setOpen] = useState<null | "fv" | "hl">(null);

  if (isLoading) return (
    <div className="analysis-card space-y-3 animate-pulse">
      <div className="h-6 skeleton w-40" /><div className="h-24 skeleton" />
      <div className="grid grid-cols-3 gap-2">{[...Array(6)].map((_, i) => <div key={i} className="h-14 skeleton" />)}</div>
    </div>
  );
  if (error || !data) return (
    <div className="analysis-card"><div className="py-10 text-center text-[var(--ink-muted)] text-sm">
      لا توجد بيانات تحليل متاحة لهذا الرمز حالياً — تُجلب وتُحلَّل تلقائياً عند توفر المصدر
    </div></div>
  );

  const f = data.fundamentals || {};
  const fin = data.financial || {};
  const tech = data.technical;
  const dec = data.decision || {};
  const up = (data.change_pct ?? 0) >= 0;

  const fv = data.fair_value_detail || {};
  /* ‏D629: الرقمُ من التحليل أوّلاً — هو رقمُ المحرّك نفسه (‏D512) بعد شروط النشر (‏D624 · D628)، ويصل مع الصفحة.
     كان الصندوقُ ينتظر نداءَ النماذج وحدَه: حسابٌ باردٌ يتجاوز مهلةَ 30 ثانيةً فيُعاد مرّتين، فبقي الهيكلُ
     دقيقةً ونصفاً والشريطُ تحته مرسومٌ من رقم التحليل (رآه المالك في سدافكو). */
  const fvValue: number | null = data.fair_value ?? fvm?.value ?? null;
  const fvUp: number | null = data.fair_value != null ? (data.fair_value_upside_pct ?? null) : (fvm?.upside ?? null);
  const fvWaiting = fvmLoading && data.fair_value == null && !data.fair_value_unavailable_reason;
  // أصلُ الأرقام وتاريخُها — يصلان من المحرّك ويُعرضان مع الدرجة (D381)
  const prov: Record<string, any> = data.governance_provenance || {};
  // بطاقةُ النمط وركنُ الحوكمة — يصلان في جذر التحليل أو داخل المالية.
  const gov = data.governance || data.financial?.governance || null;

  const kpis: [string, string | null][] = [
    ["القيمة السوقية", f.market_cap ? compact(f.market_cap) : null],
    ["الإيرادات", f.revenue ? compact(f.revenue) : null],
    ["صافي الربح", f.net_income ? compact(f.net_income) : null],
    ["ربحية السهم EPS", f.eps != null ? fmt(f.eps) : null],
    ["مكرر الربحية P/E", f.pe_ratio ? fmt(f.pe_ratio) : null],
    ["العائد على الحقوق ROE", f.roe != null ? fmt(f.roe) + "%" : null],
    ["العائد على الأصول ROA", f.roa != null ? fmt(f.roa) + "%" : null],
    ["هامش الربح", f.profit_margin != null ? fmt(f.profit_margin) + "%" : null],
    ["عائد التوزيعات", f.dividend_yield != null ? fmt(f.dividend_yield) + "%" : null],
    ["التدفق النقدي التشغيلي", f.operating_cash_flow ? compact(f.operating_cash_flow) : null],
    ["التدفق النقدي الحر", f.free_cash_flow ? compact(f.free_cash_flow) : null],
    ["الدين لحقوق الملكية", f.debt_to_equity != null ? fmt(f.debt_to_equity) : null],
    ["أعلى 52 أسبوع", f.week52_high != null ? fmt(f.week52_high) : null],
    ["أدنى 52 أسبوع", f.week52_low != null ? fmt(f.week52_low) : null],
    ["تقدير المحللين", (data.analyst_target ?? f.target_mean_price) != null ? fmt(data.analyst_target ?? f.target_mean_price) : null],
    /* القيمة الدفترية للسهم (بأمر المالك) — تلي تقدير المحللين لأنها
       المرجعُ المقابل له: ذاك ما يتوقّعه السوق، وهذه ما تملكه الشركة
       فعلاً لكل سهم. وهي مدخلٌ في مضاعف الدفترية المبرَّر أيضاً، فعرضُها
       يجعل ذلك المسار قابلاً للمراجعة. */
    ["القيمة الدفترية للسهم", f.book_value != null ? fmt(f.book_value) : null],
  ].filter(([, v]) => v != null) as [string, string][];

  return (
    /* ══ إعادةُ هيكلة ══ (بأمر المالك)
       كان الكلُّ في صندوقٍ واحد بأرضيةٍ متدرّجة زرقاء-بنفسجية لا نظير لها
       في التطبيق، وداخله صناديقُ مؤطَّرة متداخلة. فبدا القسم غريباً عن
       لغة التطبيق: بطاقاتٌ مسطّحة بحدٍّ شعريّ وعنوانٍ بأيقونة.
       فصار كلُّ محورٍ **بطاقةً قائمة** (`.card`) كسائر الصفحات، والعناوين
       بـ`.card-title`، والوسوم بوسم التطبيق الصلب (`.ev-tag`). */
    <div className="space-y-4">
      {/* ══ الحكم ══ (بأمر المالك: درجةٌ ورقم)
          كانت الصفحة ثماني بطاقاتٍ متساوية الوزن، فيقع استنتاجُ التطبيق
          كلُّه في وزن شبكةِ أرقامٍ خام. والصفحة تُقرأ من أعلاها: فما
          خُلص إليه يتصدّر، وما بُني عليه يليه.
          رقمان لا أكثر: درجةُ الحوكمة والقيمة العادلة، وتحت الثانية سعرُ
          الدخول لأنه محلّ القرار لا القيمةُ نفسها. */}
      <div className="card">
        <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
          <div className="flex items-center gap-2 min-w-0">
            <p className="card-title truncate">{lookupCompany(symbol)?.name_ar || data.name || name || symbol}</p>
          </div>
          {data.price != null && (
            <div className="flex items-baseline gap-2">
              <span className="text-[21px] tabular-nums" style={{ fontWeight: 900, color: "var(--ink)" }}>{fmt(data.price)}</span>
              <span dir="ltr" className="text-[14px] font-extrabold tabular-nums" style={{ color: up ? "var(--pos-ink)" : "var(--neg-ink)" }}>{(up ? "+" : "") + (data.change_pct ?? 0).toFixed(2)}%</span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 gap-2">
          <button type="button" onClick={() => setOpen(open === "hl" ? null : "hl")} aria-expanded={open === "hl"}
            className="sub text-right min-h-[32px] transition-opacity hover:opacity-90" data-on={open === "hl" || undefined}>
            <div className="text-[13px] font-semibold text-[var(--ink-muted)] mb-1">درجة الجودة المالية</div>
            {fin.score != null ? (
              /* ══ ودرجةٌ بلا تاريخٍ تُقرأ حديثةً ══ (D381)
                 قِيس على خادم المالك: 54 ورقةً في السوق الرئيسيّ قوائمُها
                 أقدمُ من 200 يوم — 25 شركةَ تأمينٍ أرقامُها 2022، وستُّ
                 ريتاتٍ بعمر سبعِ سنوات — ودرجتُها تُعرَض رقماً مجرَّداً
                 كدرجةِ شركةٍ أودعت هذا الربع. فعمرُ الرقم جزءٌ منه لا
                 حاشيةٌ عنه: يُعرض **في السطر نفسِه** بلونِ التحذير متى
                 شاخ، فيُقرأ مع الدرجة ولا يُقرأ بعدها. */
              <div className="flex items-baseline gap-1.5 flex-wrap">
                <span className="text-[26px] tabular-nums leading-none" style={{ fontWeight: 900, color: scoreColor(fin.score) }}>{fin.score}</span>
                <span className="text-[12.5px] text-[var(--ink-muted)]">/100 · {scoreTier(fin.score)}</span>
                {prov["تاريخ الأرقام"] && (
                  <span className="text-[12px] tabular-nums" dir="ltr"
                    style={{ color: (prov["عمر الأرقام أياماً"] ?? 0) > 200
                                    ? "var(--warn-ink)" : "var(--ink-muted)" }}>
                    {String(prov["تاريخ الأرقام"]).slice(0, 7)}
                  </span>
                )}
              </div>
            ) : data.stmt_old ? (
              <OldStatements asof={data.fair_value_asof} />
            ) : fin.has_statements === false ? (
              <div className="text-base text-[var(--ink-muted)]" style={{ fontWeight: 700 }}>بانتظار القوائم</div>
            ) : (
              /* ══ القوائمُ وصلت والدرجةُ لم تُمنح: «—» لا «بانتظار القوائم» ══
                 (‏D433) رآه المالك في 4071: سعرٌ عادلٌ من قوائمها وبجانبه
                 «بانتظار القوائم» — وصفٌ كاذبٌ لسببٍ آخر. */
              <div className="text-[26px] tabular-nums leading-none text-[var(--ink-muted)]" style={{ fontWeight: 900 }}>—</div>
            )}
            {fin.score != null && <div className="mt-2"><SafetyBar score={Math.round(fin.score)} width="100%" /></div>}
          </button>

          <button type="button" onClick={() => setOpen(open === "fv" ? null : "fv")} aria-expanded={open === "fv"}
            className="sub text-right min-h-[32px] transition-opacity hover:opacity-90" data-on={open === "fv" || undefined}>
            {/* ══ سعرٌ عادلٌ واحد: تقديرُ المحرّك ══ (بأمر المالك · D431)
                «أريد رقماً واحداً للسعر العادل يكون هو الأجدرَ بهذه الثقة
                والاسم». فالاسمُ ثابتٌ والرقمُ من المحرّك وحدَه، وحيث يمتنع
                «—». لا يحلّ محلَّه هدفُ المحللين ولا النسبيُّ إلى القطاع. */}
            <div className="text-[13px] font-semibold text-[var(--ink-muted)] mb-1">السعر العادل</div>
            {/* ‏D512: لا رقمَ قبل جواب المحرّك — كان يُرسَم رقمٌ ثمّ يُستبدَل بآخر */}
            {fvWaiting ? (
              <div className="h-6 w-24 skeleton rounded" />
            ) : fvValue != null ? (
              <div className="flex items-baseline gap-1.5 flex-wrap"
                title={`المدى ${fmt(fvm?.low ?? data.fair_value_low)} – ${fmt(fvm?.high ?? data.fair_value_high)}`
                       + (data.fair_value_conf ? ` · ثقة ${data.fair_value_conf}` : "")
                       + (data.fair_value_track ? ` · ${data.fair_value_track}` : "")
                       + (data.fair_value_asof ? ` · أرقامٌ حتى ${data.fair_value_asof}` : "")
                       + (data.fair_value_calibration_note ? ` · ${data.fair_value_calibration_note}` : "")}>
                <span className="text-[26px] tabular-nums leading-none text-[var(--ink)]" style={{ fontWeight: 900 }}>{fmt(fvValue)}</span>
                {fvUp != null && (
                  <span className="text-[12.5px] tabular-nums" dir="ltr"
                    style={{ color: fvUp >= 0 ? "var(--pos-ink)" : "var(--neg-ink)" }}>
                    {fvUp > 0 ? "+" : ""}{fvUp.toFixed(1)}%
                  </span>
                )}
                {/* عمرُ الرقم جزءٌ منه (‏D380) */}
                {data.fair_value_asof && (
                  <span className="text-[12px] tabular-nums" dir="ltr"
                    style={{ color: data.fair_value_stale
                                    ? "var(--warn-ink)" : "var(--ink-muted)" }}>
                    {String(data.fair_value_asof).slice(0, 7)}
                  </span>
                )}
              </div>
            ) : data.stmt_old ? (
              <OldStatements asof={data.fair_value_asof} />
            ) : (
              <div className="text-[26px] tabular-nums leading-none text-[var(--ink-muted)]" style={{ fontWeight: 900 }}>—</div>
            )}
            {fvUp != null && <div className="mt-2"><FairValueBar upside={fvUp} hideLabel width="100%" /></div>}
          </button>
        </div>
        {open === "hl" && <div className="mt-3"><HealthPanel symbol={symbol} quality={fin.score ?? null} /></div>}
        {open === "fv" && <div className="mt-3"><FairValuePanel symbol={symbol} analystTarget={null}
                                   withheld={data.fair_value == null ? data.fair_value_unavailable_reason : null}
                                   week52={{ low: f.week52_low, high: f.week52_high }} /></div>}

        {/* ══ حُذف سعرُ الدخول وحكمُه وسطرُ «خلاصة المجلس» ══
            (بأمر المالك · D208)
            سعرُ الدخول مشتقٌّ من هامش أمانٍ يخصّ محرّكاً لا يُعرض، وحكمُه
            («دون سعر الدخول» · «فوق القيمة العادلة») يقول ما يقوله القرارُ
            نفسُه بلفظٍ آخر. والقرارُ باقٍ في موضعه من البطاقة أعلاه. */}
      </div>

      {/* ══ أرقامٌ وعناوين — لا شرحَ ولا تبرير ══ (بأمر المالك)
         حُذفت بطاقةُ «ما حكم في هذه الشركة» والحواشي التفسيرية أسفل
         البطاقات. الخطُّ الأحمر واقعةٌ لا تبرير، فيبقى بنصّه. */}
      {Array.isArray(data.red_lines) && data.red_lines.length > 0 && (
        <div className="card" style={{ borderInlineStart: "3px solid var(--neg-ink)" }}>
          <p className="card-title mb-2" style={{ color: "var(--neg-ink)" }}>خطوطٌ حمراء</p>
          <div className="space-y-1.5">
            {data.red_lines.map((r: any, i: number) => (
              <p key={i} className="text-[12.5px] text-[var(--ink)]">{r.message}</p>
            ))}
          </div>
        </div>
      )}

      {/* ‏D643 (بقرار المالك): ما لا يهدّد البقاء تحذيرٌ يُعرض بجانب الدرجة ولا يُخفيها — دَينٌ فوق السقف · تدفّقٌ حرٌّ سالب */}
      {Array.isArray(data.warnings) && data.warnings.length > 0 && (
        <div className="card" style={{ borderInlineStart: "3px solid var(--warn-ink)" }}>
          <p className="card-title mb-2" style={{ color: "var(--warn-ink)" }}>تحذيرات</p>
          <div className="space-y-1.5">
            {data.warnings.map((r: any, i: number) => (
              <p key={i} className="text-[12.5px] text-[var(--ink)]">{r.message}</p>
            ))}
          </div>
        </div>
      )}

      {/* ‏D666: الأحداثُ الجوهرية انتقلت إلى «نظرة عامة» — كان المالك لا يجدها في آخر هذا التبويب */}

      {gov && Array.isArray(gov.reads) && gov.reads.length > 0 && (
        <div className="card">
          <p className="card-title mb-3">مؤشّرات الحوكمة</p>
          <div className="space-y-2">
            {gov.reads.map((r: any) => (
              <div key={r.key} className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="inline-block w-2 h-2 rounded-full shrink-0 mt-1"
                    style={{ background: TONE_COLOR[r.tone] || "var(--ink-muted)" }} />
                  <div className="min-w-0">
                    <span className="text-[12.5px] text-[var(--ink)]">{r.label}</span>
                  </div>
                </div>
                <span className="text-[13px] tabular-nums text-[var(--ink)] shrink-0"
                  style={{ fontWeight: 700 }} dir="ltr">
                  {Number(r.value).toLocaleString("en-US", { maximumFractionDigits: 1 })}{r.unit}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ‏D537: «ميزان خبراء الحوكمة» مكانُه صفحةُ الحوكمة لا صفحةُ السهم. */}

      {/* ══ حُذفت بطاقةُ «هدف المحللين» بشريطها ══ (بأمر المالك · D208)
          الرقمُ نفسُه معروضٌ في صدر البطاقة أعلاه، والشريطُ يعيد قولَه
          شكلاً. */}

      {/* التحليل الفني (سياق ثانوي) */}
      <div className="grid grid-cols-1 gap-3">
        <div className="card">
          <div className="flex items-center justify-between mb-2">
            <span className="card-title">التحليل الفني</span>
            {tech?.verdict && <span className="text-[12.5px] font-bold" style={{ color: verdictColor(tech.verdict) }}>{tech.verdict} · {tech.trend}</span>}
          </div>
          {tech ? (
            <>
              <TrendBar score={tech.score} />
              <div className="flex flex-nowrap items-center gap-1.5 mt-2 overflow-x-auto">
                {tech.rsi != null && <span className={"shrink-0 " + signTagClass(tech.rsi - 50)}>RSI {tech.rsi}</span>}
                {tech.macd != null && <span className={"shrink-0 " + signTagClass(tech.macd)}>MACD {tech.macd}</span>}
                {/* وسمٌ فنّيّ في صفٍّ من وسومٍ فنّية (‏RSI · MACD): فالمعروض
                    هنا متوسطُ السعر لا القيمة العادلة — تلك اسمٌ محجوزٌ في
                    التطبيق لإجماع أهداف المحللين وحده. */}
                {tech.mean_basis != null && tech.pct_from_avg != null && (
                  <span className={"shrink-0 " + signTagClass(tech.pct_from_avg)}>
                    متوسط السعر {fmt(tech.mean_basis)} ({tech.pct_from_avg >= 0 ? "+" : ""}{tech.pct_from_avg}%)
                  </span>
                )}
              </div>
            </>
          ) : <p className="text-[12.5px] text-[var(--ink-muted)] mt-1">يتطلب تاريخاً سعرياً كافياً</p>}
        </div>
      </div>

      {/* Valuation — a SEPARATE question from the health score above: is the
          current price cheap or expensive relative to real sector peers? */}
      {data.valuation && (
        <div className="card">
          {/* ══ الحكمُ تحت العنوان لا يسارَ البطاقة ══ (بأمر المالك · D233)
              كان في الطرف المقابل للعنوان، فيبعد عن الأرقام التي يحكم عليها
              بعرض البطاقة كاملاً — عينٌ تقرأ يميناً وحكمٌ ينتظر يساراً.
              وهو خلاصةُ المضاعفين تحته، فموضعُه سطرٌ تابعٌ للعنوان. */}
          <div className="mb-2">
            <span className="card-title flex items-center gap-1.5">
              <TrendingUp size={14} className="text-[var(--brand-ink)]" /> التقييم مقابل القطاع ({data.valuation.sector})
            </span>
            {data.valuation.verdict && (
              <div className="text-[12.5px] font-bold mt-1" style={{
                color: data.valuation.verdict === "أرخص من متوسط القطاع" ? "var(--pos-ink)"
                  : data.valuation.verdict === "أغلى من متوسط القطاع" ? "var(--neg-ink)" : "var(--warn-ink)",
              }}>{data.valuation.verdict}</div>
            )}
          </div>
          <div className="grid grid-cols-2 gap-2">
            {data.valuation.pe != null && (
              <div className="kpi">
                <div className="kpi-lbl">مكرر الربحية P/E</div>
                <div className="kpi-val">
                  {fmt(data.valuation.pe, 1)}
                  {data.valuation.sector_avg_pe != null && (
                    <span className="text-[var(--ink-muted)] text-[12.5px] font-normal"> / متوسط القطاع {fmt(data.valuation.sector_avg_pe, 1)}</span>
                  )}
                </div>
              </div>
            )}
            {data.valuation.pb != null && (
              <div className="kpi">
                <div className="kpi-lbl">مضاعف القيمة الدفترية P/B</div>
                <div className="kpi-val">
                  {fmt(data.valuation.pb, 1)}
                  {data.valuation.sector_avg_pb != null && (
                    <span className="text-[var(--ink-muted)] text-[12.5px] font-normal"> / متوسط القطاع {fmt(data.valuation.sector_avg_pb, 1)}</span>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Fundamentals grid */}
      {(
        <div className="card">
          <p className="card-title mb-2">البيانات المالية</p>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
            {kpis.map(([lbl, v]) => (
              <div key={lbl} className="kpi"><div className="kpi-lbl">{lbl}</div><div className="kpi-val">{v}</div></div>
            ))}
          </div>
        </div>
      )}

      {/* Strengths / weaknesses */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {data.strengths?.length > 0 && (
          <div className="card">
            <p className="card-title mb-2 flex items-center gap-1.5" style={{ color: "var(--pos-ink)" }}>نقاط القوة</p>
            <ul className="space-y-1">{data.strengths.map((s: string, i: number) => (
              <li key={i} className="text-[var(--ink)] text-[14px] font-semibold leading-7 flex items-start gap-2"><span className="text-[var(--pos-ink)]">✓</span><span><LtrNums text={s} /></span></li>))}</ul>
          </div>
        )}
        {data.weaknesses?.length > 0 && (
          <div className="card">
            <p className="card-title mb-2 flex items-center gap-1.5" style={{ color: "var(--warn-ink)" }}>نقاط المخاطرة</p>
            <ul className="space-y-1">{data.weaknesses.map((s: string, i: number) => (
              <li key={i} className="text-[var(--ink)] text-[14px] font-semibold leading-7 flex items-start gap-2"><span className="text-[var(--warn-ink)]">⚠</span><span><LtrNums text={s} /></span></li>))}</ul>
          </div>
        )}
      </div>
    </div>
  );
}
