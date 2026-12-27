import Seg, { PageHead, Tabs } from "../components/common/Seg";
import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import StockSheet from "../components/market/StockSheet";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { aiApi } from "../services/api";
import { Brain, Zap, Briefcase } from "lucide-react";
import { PortfolioHealthW } from "../widgets/Widgets";
import CompanyLogo from "../components/common/CompanyLogo";
import { FairValueBar, fairValueTier, safeColor } from "../components/common/ValueBars";
import { useIsMember } from "../hooks/useMe";


const grade = (v: number) => v >= 70 ? "var(--pos-ink)" : v >= 45 ? "var(--warn-ink)" : "var(--neg-ink)";

// ── Portfolio insight — fair value + safety per holding ──
function PortfolioInsight() {
  const { data } = useQuery({ queryKey: ["ai-portfolio-insight"], queryFn: () => aiApi.portfolioInsight().then(r => r.data.data) });
  const companies = data?.companies ?? [];
  // أخضر موحّد مع حالة القيمة العادلة («جيد» = var(--pos-ink)) لتطابق مظهر الحالتين.
  return (
    <div className="card">
      <h2 className="card-title mb-3">رؤية الذكاء لشركات محفظتك</h2>
      {companies.length === 0 ? (
        <p className="empty-n">أضف شركات إلى محفظتك لتظهر رؤية الذكاء عنها تلقائياً.</p>
      ) : (
        <>
          {/* Desktop table */}
          <div className="overflow-x-auto hidden md:block">
            <table className="w-full text-sm min-w-[640px]">
              <thead><tr className="border-b border-[var(--hairline)]">
                {["الشركة", "السعر", "السعر العادل", "الفرصة", "التقييم", "درجة الجودة المالية"].map(h => <th key={h} className="th text-start">{h}</th>)}
              </tr></thead>
              <tbody>
                {companies.map((c: any) => (
                  <tr key={c.symbol} className="border-b border-[var(--hairline)]/40 hover:bg-[var(--field)]">
                    <td className="td"><span className="text-[var(--ink)] font-semibold text-[13px]">{c.name}</span> <span className="tag-b ms-1" style={{ fontSize: 11.5 }}>{c.symbol}</span></td>
                    <td className="td tabular-nums">{c.price != null ? c.price.toFixed(2) : "—"}</td>
                    {/* ══ سعرٌ عادلٌ واحد: تقديرُ المحرّك ══ (بأمر المالك · D431)
                        لا يحلّ محلَّه هدفُ المحللين ولا النسبيُّ إلى القطاع،
                        والفجوةُ فجوتُه هو. وحيث يمتنع المحرّكُ «—». */}
                    <td className="td tabular-nums">{c.fair_value != null ? c.fair_value.toFixed(2) : "—"}</td>
                    <td className="td">{c.upside_pct != null
                      ? <span style={{ color: c.upside_pct >= 0 ? "var(--pos-ink)" : "var(--neg-ink)" }} className="text-[12.5px] font-bold"><span dir="ltr">{c.upside_pct >= 0 ? "+" : ""}{c.upside_pct}%</span></span>
                      : "—"}</td>
                    <td className="td"><FairValueBar upside={c.upside_pct ?? null} /></td>
                    <td className="td">
                      {/* ══ الدرجةُ غائبةٌ حقّاً أحياناً ══
                          كانت تُستبدَل بـ50 فلم يقع الغياب. ولمّا صارت
                          تُعاد عدماً، خرج `width: "null%"` — شريطٌ ممتلئٌ
                          بلا معنى فوق كلمة «غير متاحة». فيُفحص الغيابُ
                          صراحةً ولا يُرسَم شريطٌ لِما لم يُقَس.
                          وحُذف معه بريقٌ ضبابيٌّ نابضٌ ونقطةٌ بيضاء: زينةٌ
                          على رقمٍ من مئة، والشريطُ وحده يقوله. */}
                      {c.safety_score == null ? (
                        <span className="text-[12.5px] text-[var(--ink-muted)]">غير متاحة</span>
                      ) : (
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 rounded-full bg-[var(--surface)] overflow-hidden" style={{ width: 46 }}>
                            <div className="h-full rounded-full" style={{
                              width: `${Math.max(0, Math.min(100, c.safety_score))}%`,
                              background: safeColor(c.safety_score),
                            }} />
                          </div>
                          <span className="text-[12.5px] font-bold tabular-nums" style={{ color: safeColor(c.safety_score) }} dir="ltr">
                            {c.safety_score}
                          </span>
                          <span className="text-[12px] text-[var(--ink-muted)]">{c.safety_label}</span>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile: visually-consistent bordered cards (one per company),
              matching the portfolio's mobile card language. */}
          <div className="md:hidden">
            {companies.map((c: any) => (
              <div key={c.symbol} className="row-l">
                <div className="co-l"><CompanyLogo symbol={c.symbol} size={38} /><span><b>{c.name}</b><small dir="ltr">{c.symbol}</small></span></div>
                <dl className="nums nums-0 pi-n">
                  <div><dt>السعر</dt><dd><span dir="ltr">{c.price != null ? c.price.toFixed(2) : "—"}</span></dd></div>
                  <div><dt>السعر العادل</dt><dd><span dir="ltr">{c.fair_value != null ? c.fair_value.toFixed(2) : "—"}</span></dd></div>
                  <div><dt>الفرصة</dt><dd style={{ color: c.upside_pct == null ? "var(--ink-muted)" : c.upside_pct >= 0 ? "var(--pos-ink)" : "var(--neg-ink)" }}><span dir="ltr">{c.upside_pct != null ? `${c.upside_pct >= 0 ? "+" : ""}${c.upside_pct}%` : "—"}</span></dd></div>
                </dl>
                <div className="pi-g">
                  <div><small>مقابل السعر العادل <b style={{ color: fairValueTier(c.upside_pct ?? null).color }}>{fairValueTier(c.upside_pct ?? null).label}</b></small><FairValueBar upside={c.upside_pct ?? null} hideLabel width="100%" /></div>
                  {/* الغيابُ يُعلَن ولا يُرسَم له شريط — كما في الجدول. */}
                  <div>{c.safety_score == null ? <small>الجودة المالية <b>غير متوفّر</b></small> : (<>
                    <small>الجودة المالية <b style={{ color: safeColor(c.safety_score) }}><span dir="ltr">{c.safety_score}</span> {c.safety_label}</b></small>
                    <div className="bar-b"><i style={{ width: `${Math.max(0, Math.min(100, c.safety_score))}%`, background: safeColor(c.safety_score) }} /></div></>)}</div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

// ── AI Portfolio Analysis ─────────────────────────────────────
/* ‏D694 (بأمر المالك): «مختبر الأبحاث» تبويبٌ داخل تحليل الذكاء — كان في المحفظة، و«الحوكمة» مكانه هناك. تبويبان بلغة تبويبات
   المحفظة وغرفة التداول، والتنقّلُ بينهما بحركة؛ ورابطاه القديمان (/stars · /portfolio?tab=lab) يفتحانه هنا. */
// ‏D697 (بأمر المالك): «المستشار» تبويبٌ ثالثٌ بجانب المختبر — كان بطاقةً في آخر «التحليل»؛ وأيقونتُه حقيبتُه نفسُها
// ‏D736 (المالك 2026-11-15): «مختبر الأبحاث» انتقل إلى غرفة التداول تبويباً بجانب «الرسم البياني» — ورابطُه القديم هنا يفتحه هناك
/* ‏D931 (المالك 2026-12-05): «احذف المستشار الآليّ وأعد هيكلة قسم تحليل AI بشكلٍ أفضل». فلا «مستشار»، والتحليلُ تبويبان بما
   يخصّ كلّاً: «محفظتي» — القرارُ أوّلاً (تقييمُ المحفظة)، ثمّ مخاطرُها، ثمّ رؤيةُ كلّ شركة — و«الفرص» — فرصُ زخم السوق وهي
   عن السوق لا عن المحفظة. ورابطُ المستشار القديم (‏?tab=advisor) يفتح «محفظتي». */
const AI_TABS = [["portfolio", "محفظتي", Briefcase], ["opportunities", "الفرص", Zap]] as const;

export default function AIPage() {
  const [params, setParams] = useSearchParams();
  const _t = params.get("tab");
  /* ‏D934: العضوُ يرى ما يُحسب مرّةً للسوق — «الفرص». و‏D936: و«محفظتي» لكلّ حسابٍ من محفظته هو، ومخزنُها بمفتاح الحساب؛
     وحالةُ المزوّد للمالك وحده */
  const member = useIsMember();
  const tabs = AI_TABS;
  const tab = _t === "opportunities" ? "opportunities" : "portfolio";
  const navigate = useNavigate();
  useEffect(() => {
    if (_t === "lab") navigate("/watchlist?tab=lab", { replace: true });
    else if (_t && _t !== "opportunities") setParams({}, { replace: true });   // ‏D931: ‏advisor وما لا تبويبَ له ⇒ «محفظتي»
  }, [_t]);   // eslint-disable-line react-hooks/exhaustive-deps
  const setTab = (t: string) => setParams(t === "portfolio" ? {} : { tab: t }, { replace: true });
  const qc = useQueryClient();
  // بطاقة الشركة تُفتح فوق صفحة الذكاء نفسها — يبقى المستخدم في سياقه.
  const [sheet, setSheet] = useState<string | null>(null);

  const { data: status } = useQuery({
    queryKey: ["ai-status"],
    queryFn: () => aiApi.status().then(r => r.data.data),
    refetchInterval: 30000,
    enabled: !member,
  });
  const { data: evaluation } = useQuery({
    queryKey: ["ai-evaluation"],
    queryFn: () => aiApi.evaluation().then(r => r.data.data),
  });
  const { data: opportunities } = useQuery({
    queryKey: ["ai-opportunities"],
    queryFn: () => aiApi.opportunities().then(r => r.data.data),
  });
  const { data: risk } = useQuery({
    queryKey: ["ai-risk"],
    queryFn: () => aiApi.risk().then(r => r.data.data),
  });

  // فلتر الحوكمة للفرص — «المبخّسة فقط» (أرخص من متوسط القطاع)، والفرز إمّا
  // بأعلى درجة حوكمة (الافتراضي) أو بأعلى عائد توزيع.
  const [oppUnderOnly, setOppUnderOnly] = useState(false);
  const [oppSort, setOppSort] = useState<"governance" | "dividend">("governance");
  const filteredOpps = React.useMemo(() => {
    let list = [...(opportunities || [])];
    if (oppUnderOnly) list = list.filter((o: any) => o.is_undervalued);
    if (oppSort === "dividend") {
      list.sort((a: any, b: any) => (b.dividend_yield ?? -1) - (a.dividend_yield ?? -1));
    } else {
      list.sort((a: any, b: any) => (b.governance_score ?? b.ai_score ?? 0) - (a.governance_score ?? a.ai_score ?? 0));
    }
    return list;
  }, [opportunities, oppUnderOnly, oppSort]);

  const runMutation = useMutation({
    mutationFn: () => aiApi.run().then(r => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["ai-report"] });
      qc.invalidateQueries({ queryKey: ["ai-evaluation"] });
      qc.invalidateQueries({ queryKey: ["ai-status"] });
    },
  });

  return (
    <div className="space-y-5 fade-in">
      <PageHead title="تحليل الذكاء">
        {status && <span className="live-dot" data-on={status.is_running ? "1" : "0"} title={status.is_running ? "التحليل يعمل الآن" : "التحليل جاهز"}><i /><Brain size={17} /></span>}
      </PageHead>

      <Tabs label="أقسام تحليل الذكاء" value={tab} onChange={setTab} items={tabs.map(([id, label, Icon]: any) => ({ id, label, Icon }))} />

      {tab === "opportunities" ? (
      <div key="opportunities" className="space-y-5 fade-in" data-role="ai-tab-opportunities">
      {/* Opportunities — top-momentum companies not already held, re-ranked
          by the same real ai_score used on every company's own page (never
          AI-generated text): computed hourly alongside the market-wide
          movers scan, so this list only refreshes then. */}
      <div className="card">
          <div className="flex items-center gap-2 mb-3">
            <h2 className="card-title">فرص من زخم السوق</h2>
            <span className="text-[12px] text-[var(--ink-muted)] ms-auto">فرز آلي حسب الحوكمة</span>
          </div>

          {!opportunities ? (
            <p className="empty-n">جارٍ التحميل…</p>
          ) : opportunities.length === 0 ? (
            <p className="empty-n" data-role="ai-opp-empty">لا توجد فرصٌ من زخم السوق الآن.</p>
          ) : (<>

          {/* فلتر الحوكمة: «المبخّسة فقط» + فرز حسب الحوكمة/عائد التوزيع */}
          <div className="flex items-center gap-2 flex-wrap mb-3">
            <button type="button" onClick={() => setOppUnderOnly(v => !v)} aria-pressed={oppUnderOnly} className={"seg-btn" + (oppUnderOnly ? " on" : "")}>مبخّسة فقط</button>
            <div className="flex items-center gap-2 ms-auto">
              <Seg className="seg inline-flex" aria-label="الفرز">
                {([["governance","الحوكمة"],["dividend","عائد التوزيع"]] as const).map(([k, lbl]) => (
                  <button key={k} type="button" onClick={() => setOppSort(k)} aria-pressed={oppSort === k} className={"seg-btn" + (oppSort === k ? " on" : "")}>{lbl}</button>
                ))}
              </Seg>
            </div>
          </div>

          {filteredOpps.length === 0 ? (
            <p className="empty-n">لا توجد فرص مطابقة للفلتر الحالي.</p>
          ) : (
          <div>
            {filteredOpps.map((op: any) => (
              <button key={op.symbol} onClick={() => setSheet(op.symbol)}
                className="row-l row-t w-full flex items-center justify-between gap-3 text-start">
                <span className="flex items-center gap-2.5 min-w-0">
                  <CompanyLogo symbol={op.symbol} size={38} />
                  <span className="min-w-0">
                    <span className="flex items-center gap-1.5">
                      <span className="text-[var(--ink)] font-extrabold text-[15px] truncate">{op.name}</span>
                      {op.is_undervalued && <span className="tag-g shrink-0" style={{fontSize: 11.5}}>مبخّس</span>}
                    </span>
                    <span className="flex items-center gap-1.5 text-[12.5px] text-[var(--ink-muted)]">
                      <span dir="ltr">{op.symbol}</span>
                      <span className={op.change_pct >= 0 ? "text-[var(--pos-ink)]" : "text-[var(--neg-ink)]"}>
                        <span dir="ltr">{(op.change_pct ?? 0) >= 0 ? "+" : ""}{(op.change_pct ?? 0).toFixed(2)}%</span>
                      </span>
                      {op.dividend_yield != null && (
                        <span className="text-[var(--warn-ink)]">توزيع <span dir="ltr">{op.dividend_yield}%</span></span>
                      )}
                    </span>
                  </span>
                </span>
                <span className="flex flex-col items-end gap-1 shrink-0">
                  <b className="text-[21px] font-black tabular-nums" dir="ltr" title="درجة الجودة المالية" style={{ color: grade(op.governance_score ?? op.ai_score) }}>{op.governance_score ?? op.ai_score}</b>
                </span>
              </button>
            ))}
          </div>
          )}
          </>)}
        </div>
      </div>
      ) : (
      <div key="portfolio" className="space-y-5 fade-in" data-role="ai-tab-portfolio">
      {/* Portfolio evaluation — the fair analysis-based bar, plus a textual (no-numbers) decision + analysis */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <h2 className="card-title">تقييم المحفظة</h2>
        </div>

        <PortfolioHealthW score={evaluation?.overall_score} />

        {evaluation && (
          <div className="mt-5 pt-5" style={{ borderTop: "1px solid var(--hairline)" }}>
            {/* الحالُ كلمةٌ بلونها في شبكةٍ واحدة — لا حبّاتٌ ملوّنةٌ متجاورة (‏D1190) */}
            <dl className="nums nums-0 ev-n">
              {([
                [evaluation.diversification_basis === "plan" ? "الالتزام بالخطة" : "توازن المحفظة", evaluation.diversification_score],
                ["إدارة المخاطر", evaluation.risk_score],
              ] as [string, number | undefined][]).map(([l, v]) => v !== undefined && (
                <div key={l}><dt>{l}</dt><dd style={{ color: grade(v) }}>{v >= 70 ? "جيد" : v >= 45 ? "متوسط" : "ضعيف"}</dd></div>
              ))}
              {evaluation.overall_score !== undefined && (
                <div><dt>القرار</dt><dd style={{ color: grade(evaluation.overall_score) }}>{evaluation.overall_score >= 70 ? "وضع جيد" : evaluation.overall_score >= 45 ? "وضع متوسط، يحتاج مراجعة" : "تحتاج إعادة هيكلة"}</dd></div>
              )}
              {!!evaluation.performance_boost && (
                <div title="أثر الأداء الفعلي على التقييم مقابل تقلّب السوق"><dt>الأداء ضد السوق</dt><dd style={{ color: evaluation.performance_boost > 0 ? "var(--pos-ink)" : "var(--warn-ink)" }}><span dir="ltr">{evaluation.performance_boost > 0 ? "+" : ""}{evaluation.performance_boost}</span> <small>نقطة</small></dd></div>
              )}
              {evaluation.capital_recovered_pct != null && (
                <div title="نسبة استرداد رأس المال المدفوع عبر التوزيعات والمنح وإعادة الاستثمار"><dt>استرداد رأس المال</dt><dd><span dir="ltr">{evaluation.capital_recovered_pct}%</span>{!!evaluation.recovery_boost && <small dir="ltr"> +{evaluation.recovery_boost}</small>}</dd></div>
              )}
            </dl>
            {evaluation.diversification_basis === "plan" && evaluation.unplanned_pct > 0 && (
              <p className="text-[12.5px] text-[var(--ink-muted)] mt-2">{evaluation.unplanned_pct}% من المحفظة بلا نسبة مستهدفة</p>
            )}

            {/* ══ سطرُ الذكاء خاتمةُ البطاقة ══ (بأمر المالك · D189)
                كانت تحته «خطوات الوصول للدرجة الكاملة» — قائمةٌ تُملي على
                المالك ما يفعل بمحفظته، وقد أمر بحذفها. فحلّ سطرُ الذكاء
                محلَّها خاتمةً: الوسومُ تقول الحال، والسطرُ يقول خلاصتَه. */}
            {evaluation.summary && (
              <div className="sub mt-4">
                <p className="m-0 text-[15px] font-medium leading-loose text-[var(--ink)]">{evaluation.summary}</p>
              </div>
            )}

          </div>
        )}
      </div>

      {/* Risk */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <h2 className="card-title">تحليل المخاطر</h2>
        </div>
        {/* ══ الصدقُ لا يكفي فيه أن يكون الحقلُ «صادقاً» ══ (D216)
            كان الشرطُ `!risk`، و`[]` أو `{}` قيمةٌ صادقةٌ في جافاسكربت —
            فيدخل فرعَ العرض ولا يُرسَم شيءٌ تحت العنوان: بطاقةٌ فارغةٌ
            بعنوانٍ يَعِد. فيُسأل عن **مضمون** لا عن وجود. */}
        {!(risk && (risk.overall_risk_level || risk.summary
                    || (Array.isArray(risk.risks) && risk.risks.length > 0))) ? (
          <p className="empty-n">لا توجد بيانات حالياً — يُبنى تحليل المخاطر تلقائياً عند وجود شركات في المحفظة وتفعيل مفتاح الذكاء</p>
        ) : (
        <>
          {risk.overall_risk_level && (
            <p className="m-0 mb-3 text-[14px] font-semibold text-[var(--ink-muted)]">مستوى المخاطر <b className="text-[17px] font-black" style={{ color: risk.overall_risk_level === "LOW" ? "var(--pos-ink)" : risk.overall_risk_level === "MEDIUM" ? "var(--warn-ink)" : "var(--neg-ink)" }}>{risk.overall_risk_level === "LOW" ? "منخفض" : risk.overall_risk_level === "MEDIUM" ? "متوسط" : "عالٍ"}</b></p>
          )}
          {risk.summary && (
            <div className="sub">
                <p className="m-0 text-[15px] font-medium leading-loose text-[var(--ink)]">{risk.summary}</p>
            </div>
          )}
          {risk.risks && risk.risks.length > 0 && (
            <ol className="rk-l">
              {risk.risks.map((r: any, i: number) => <li key={i} className="row-l"><b dir="ltr">{i + 1}</b><span>{r.description || r}</span></li>)}
            </ol>
          )}
        </>
        )}
      </div>

      {/* Portfolio insight — fair value + safety per holding */}
      <PortfolioInsight />

      </div>
      )}
      {sheet && <StockSheet symbol={sheet} onClose={() => setSheet(null)} />}
    </div>
  );
}
