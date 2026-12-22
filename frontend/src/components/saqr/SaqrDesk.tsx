/* ══ صقر — لوحةُ وكيل التداول الآليّ ══ (‏D763 بأمر المالك 2026-11-18)
   «أضف تبويباً ثالثاً باسم صقر — وكيلُ تداولٍ آليّ… automation… يبدأ من 100 دولار ويحاول أن يوصلها إلى 10,000… وهذه صورةُ شاشته».
   فاللوحةُ من الصورة: صقرٌ في المركز وأنظمتُه حوله (الإشاراتُ وإدارةُ المخاطر والوسيطُ ومحرّكُ الأوامر والوقفُ والجنيُ والأخبارُ والمستشار)
   بحالةِ كلٍّ منها، وفي الزوايا الصفقاتُ المفتوحة والربحُ الحاليّ ورابحةُ اليوم وخاسرتُه والمحقَّقُ بعد العمولات؛ وتحتها حالُ الأنظمة والتعرّضُ
   و‏SPY وجلسةُ السوق ونسبةُ النجاح ومنحنى رأس المال — ثمّ الإشاراتُ بقبولها ورفضها وأسبابها، والسجلّ، والقواعد. والوسيطُ «غيرُ مربوط»
   صراحةً: التنفيذُ بأسعار السوق الحقيقية لحظتَها حتى يُربط ‏IBKR. */
import { useEffect, useId, useMemo, useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Radar, ShieldCheck, Cpu, ShieldAlert, Target, Newspaper, Sparkles, Play, Pause, RefreshCw,
  LayoutDashboard, Crosshair, ScrollText, SlidersHorizontal, ArrowDownRight, ArrowUpRight, Info, BellRing, Hand, LineChart, FileText, Filter, BarChart3, Check, Wallet, Layers, Activity } from "lucide-react";
import { marketApi } from "../../services/api";
import { useAuthStore } from "../../store/authStore";
import { useLive, useSessions } from "../chart/LiveQuote";
import { useSaqr, useSaqrMarket, money, smoney, spct, hhmm, dday, tone, type SaqrState, type Market, type BudgetAdvice, useBroker } from "./saqr";
import MarketSwitch from "./MarketSwitch";
import SaqrEmblem from "./SaqrEmblem";
import SaqrPortfolio from "./SaqrPortfolio";
import OptionPicks from "../market/OptionPicks";
import SaqrOpps from "./SaqrOpps";
import SaqrUnusual from "./SaqrUnusual";
import SaqrJourney from "./SaqrJourney";
import SaqrPeak from "./SaqrPeak";
import SaqrPerf from "./SaqrPerf";
import SaqrBroker, { SaqrBrokerSwitch } from "./SaqrBroker";
import SaqrPaths from "./SaqrPaths";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
type Tab = "trade" | "perf" | "paths" | "dash" | "portfolio" | "opps" | "options" | "unusual" | "log" | "rules" | "broker";
/* ‏D769 (المالك): «المحفظةُ داخل صقر — بجانب لوحة المعلومات والسجل»؛ و‏D777: «خلِّ عقود الخيارات داخل صقر» — للسوق الأمريكيّ */
/* ‏D784 (المالك): «في السوق السعوديّ بدلَ الإشارات الفرص» — و«يُطلع لي قائمة، سواءٌ السوقُ الأمريكيّ أو السعوديّ»: فرصُ مسح الرسم للسوقين */
/* ‏D980 (المالك 2026-12-08: «اجعل لوحةَ المتابعة والمحفظة في تبويبٍ واحد بشكلٍ مرتّبٍ وواضح»): المحفظةُ ثمّ حالُ صقر في تبويبٍ واحد */
/* ‏D1026 (المالك 2026-12-14: «ترشيحٌ ثمّ دخولٌ ثمّ خروجٌ بربح، بكلّ بساطة — والتعقيدُ في الخلفية»): «الصفقات» أوّلاً وافتراضاً للأمريكيّ */
/* ‏D1036 (المالك 2026-12-15: «أعِد تصميمَ تبويبات صقر كاملةً بواجهةٍ بسيطة» — ومثالُه «الصفقات»): ثلاثةُ تبويباتٍ رئيسةٍ للأمريكيّ
   (الصفقات · الأداء · المسارات)، والأدواتُ التفصيليةُ صفٌّ ثانٍ صغيرٌ تحتها كما هي — لا يُحذف شيء */
/* ‏D1038 (المالك 2026-12-15: «طلبتُ إعادةَ هيكلة التبويبات فقط لأنها فوضوية… تبويبٌ للمحفظة، وتبويبُ الصفقات داخله بطاقاتُ الترشيح، وتبويبُ
   الإعدادات» — و«لماذا حذفتَ الفينيكس؟! رجِّعه»): ثلاثةُ تبويباتٍ لا غير، والقرصُ فوقها كلِّها كما كان؛ وما كان تبويباً صار صفّاً صغيراً
   داخل تبويبه — مصادرُ الترشيح داخل «الصفقات»، والسجلُّ داخل «المحفظة» — لا يُحذف شيء */
const MAIN_US: [Tab, string, any][] = [["dash", "المحفظة", Wallet], ["trade", "الصفقات", Target], ["rules", "الإعدادات", SlidersHorizontal]];
const MAIN_SA: [Tab, string, any][] = [["dash", "المحفظة", Wallet], ["opps", "الصفقات", Crosshair], ["rules", "الإعدادات", SlidersHorizontal]];
/* الصفُّ الصغير داخل التبويب: [مفتاحُ الزرّ، التبويبُ الذي يفتحه، اسمُه] */
const SUB_TRADE: [string, Tab, string][] = [["cards", "trade", "الترشيحات"], ["unusual", "unusual", "الصفقات غير الاعتيادية"], ["opps", "opps", "الفرص"], ["options", "options", "عقود الخيارات"]];
const SUB_DASH: [string, Tab, string][] = [["pf", "dash", "المحفظة"], ["log", "log", "السجل"]];
/* ‏D1068 (المالك 2026-12-16: «تبويبٌ جديدٌ بين المحفظة والسجل باسم الوسيط… الأبسطُ والأكثرُ اعتمادية»): حسابُ IBKR في تبويبه وحده —
   يظهر متى رُبط ويغيب بفكّ الربط، فلا خيارَ يُنسى، ولا تختلط محفظةُ صقر المقيسة بحساب الوسيط في شاشةٍ واحدة */
const SUB_DASH_BK: [string, Tab, string][] = [SUB_DASH[0], ["broker", "broker", "الوسيط"], SUB_DASH[1]];
type NState = "ok" | "warn" | "off";

const ago = (iso?: string | null) => (iso ? (Date.now() - new Date(iso).getTime()) / 60000 : Infinity);

function nodes(s: SaqrState, sesOpen: boolean): { k: string; t: string; d: ReactNode; tip: string; st: NState; icon: any }[] {
  /* ‏D767 (المالك): «أزل IBKR من القائمة التي فوق علامة صقر» — والأمريكيُّ يأخذ مكانَه «الفرزُ الأساسيّ» (قلبُ عمله الآن)، والسعوديُّ نبضُ سوقه */
  const scanAge = ago(s.scan?.at);
  const frac = Math.round(s.tier.frac * 100);
  const optStop = Math.round(s.settings?.opt_stop ?? (1 - (s.rules.stop ?? 0.6)) * 100);
  const stockStop = Math.round(s.settings?.stock_stop ?? 6);
  const newsTxt = s.health.events === false ? "التقويم متعذّر" : s.health.news === false ? "القراءة متعذّرة" : "تُقرأ";
  const eng = s.on ? (sesOpen ? "يعمل" : "ينتظر الجلسة") : "موقوف";
  const unit = s.market !== "sa" && s.settings?.per_trade ? `$${s.settings.per_trade}` : `${frac}%`;   // ‏D771: ميزانيةُ العقد أمرُ المالك
  const risk = { k: "risk", t: "إدارة المخاطر", d: <><Num v={unit} /> · <Num v={`${s.tier.seats}`} /> مراكز</>, tip: `${unit} للصفقة · ${s.tier.seats} مراكز`,
    st: (s.gates.some(x => x.includes("قاطع")) ? "warn" : "ok") as NState, icon: ShieldCheck };
  const engine = { k: "engine", t: "محرّك الأوامر", d: eng, tip: eng, st: (s.on ? (sesOpen ? "ok" : "warn") : "off") as NState, icon: Cpu };
  if (s.market === "sa") {
    const r = s.regime, pu = s.pulse;
    const tasi = r ? `${r.verdict}${r.chg != null ? ` · ${r.chg > 0 ? "+" : ""}${r.chg.toFixed(1)}%` : ""}` : "غير متوفّر";
    const br = pu ? pu.adv / Math.max(1, pu.adv + pu.dec) : null;
    return [
      { k: "opps", t: "الفرص", d: s.opps ? <><Num v={`${s.opps.found}`} /> فرصة</> : "لم يمسح بعد",
        tip: s.opps ? `${s.opps.found} فرصةً من رسوم ${s.opps.read} شركة` : "لم يُمسح السوقُ بعد", st: s.opps && ago(s.opps.at) < 4 * 1440 ? "ok" : "off", icon: Crosshair },
      { k: "results", t: "النتائج الربعية", d: pu ? <><Num v={`${pu.results.strong}`} /> قوية · <Num v={`${pu.results.weak}`} /> مخيّبة</> : <>نموّ ≥ <Num v={`${s.rules.growth}%`} /></>,
        tip: `نموُّ صافي الربح ≥ ${s.rules.growth}%`, st: "ok", icon: FileText },
      { k: "tasi", t: "مؤشّر تاسي", d: tasi, tip: tasi, st: !r ? "off" : r.verdict === "هابط" ? "warn" : "ok", icon: LineChart },
      { k: "breadth", t: "اتّساع السوق", d: pu ? <><Num v={`${pu.adv}`} /> صاعدة · <Num v={`${pu.dec}`} /> هابطة</> : "يُقرأ في الجلسة",
        tip: pu ? `${pu.adv} صاعدة · ${pu.dec} هابطة · ${pu.unch} ثابتة` : "يُقرأ في الجلسة", st: br == null ? "off" : br >= 0.5 ? "ok" : "warn", icon: BarChart3 },
      risk, engine,
      { k: "stop", t: "وقف الخسارة", d: <><Num v={`-${stockStop}%`} /> ومتحرّك</>, tip: "وقفٌ ومتحرّك", st: "ok", icon: ShieldAlert },
    ];
  }
  const full = s.scan?.full;
  return [
    { k: "signals", t: "الإشارات", d: full?.optionable ? <><Num v={`${full.optionable}`} /> ورقة</> : s.scan ? <><Num v={`${s.scan.universe}`} /> رمزاً</> : "لم يمسح بعد",
      tip: full?.optionable ? `${full.optionable} ورقةً لها عقودُ خيارات` : "لم يمسح بعد", st: s.scan && scanAge < 90 ? "ok" : sesOpen ? "warn" : "off", icon: Radar },
    { k: "fund", t: "الفرز الأساسي", d: full?.passed ? <><Num v={`${full.passed}`} /> متينة</> : "قبل الفنّ", tip: "الأساسُ قبل الفنّ: لا شطبَ ولا ضيقَ ماليّ ولا ضعف",
      st: full?.passed ? "ok" : sesOpen ? "warn" : "off", icon: Filter },
    risk, engine,
    { k: "stop", t: "وقف الخسارة", d: <><Num v={`-${optStop}%`} /> ومتحرّك</>, tip: `-${optStop}% ومتحرّك`, st: "ok", icon: ShieldAlert },
    { k: "take", t: "جني الأرباح", d: <><Num v={`×${s.settings?.take_x ?? s.rules.take}`} /> أو الهدف</>, tip: "جنيٌ عند المضاعف أو الهدف", st: "ok", icon: Target },
    { k: "news", t: "الأخبار والأحداث", d: newsTxt, tip: newsTxt, st: s.health.events === false || s.health.news === false ? "warn" : "ok", icon: Newspaper },
    { k: "ai", t: "المستشار الذكي", d: "اليونانيات والحكم", tip: "اليونانيات والحكم", st: s.health.news === false ? "warn" : "ok", icon: Sparkles },
  ];
}

/* ══ ‏D787: حولَ صقر — هيبةٌ لا شرح ══ (المالك 2026-11-23: «الرسومُ اللي حول صورة صقر خلِّها رسميةً واحترافيةً وغامضةً قليلاً — بشكلٍ جماليّ يبعث
   الهيبة… لا تفضحه، لا تفضح قوّته: إيش يسوي هذه بيننا»). كانت حولَه ثماني بطاقاتٍ تسمّي أنظمتَه وأرقامَها؛ فصارت إطاراً كقرص أداةٍ دقيقة:
   تدريجٌ ناعم، ومدارٌ يدور ببطء، ومسحٌ كالرادار حين يعمل، وأنوارٌ بلا أسماء — كلُّ نورٍ نظامٌ بحاله (يعمل · يتحفّظ · ساكن) ولا يقول ما هو. */
function Hub({ s, sesOpen }: { s: SaqrState; sesOpen: boolean }) {
  const ns = nodes(s, sesOpen);
  /* ‏D831 (المالك 2026-11-25): «الكلماتُ خارجَ الدائرة التي فيها صقر — في دائرة النقاط نفسِها، موازيةً لخطّ الدائرة لا خطّاً أفقيّاً، تحت النقاط المعنيّة؛
     ولا يبقى شيءٌ داخل دائرة صقر… والنقاطُ كاملةً بالبنفسجيّ لتحاكي لونَ التطبيق». فدائرةُ صقر (RI) له وحده — حتى المسحُ حلقةٌ خارجها —
     وكلُّ اسمٍ على قوسٍ بين دائرة صقر ونقطته: النصفُ الأعلى مع عقارب الساعة والأسفلُ عكسَها فتبقى الحروفُ قائمة. */
  /* ‏D836 (المالك 2026-11-25): «بدلَ المربّع والمعيّن أيقوناتٌ جميلة، متّصلةٌ بطريقةٍ إبداعية كأنّها CPU من خلف علامة صقر بهذه المسمّيات» —
     وسأل: «لماذا بعضُ البنفسجيّ باهتٌ وبعضُه واضح؟» (كان الباهتُ «ساكناً»). فالأيقوناتُ كلُّها بنفسجيّةٌ كاملة، وكلٌّ يصلها سلكٌ كأسلاك اللوحة
     يخرج من تحت صقر: بين الاسمين لا عليهما، ثمّ ينعطف بزاويةٍ على المدار إلى أيقونته — والحالُ في السلك: متّصلٌ يسري فيه نبضٌ (يعمل) ·
     متقطّعٌ (يتحفّظ) · منقّطٌ (ساكن). */
  /* ‏D837 (المالك: «كبّر الفونيكس وصغّر الدائرةَ والمؤشّرات — الآن الدائرةُ أكبرُ منه»): صقرٌ بعرض 62٪ من القرص، وحلقةُ أنظمته عند الحافة —
     الأسماءُ بين 116 و132 والأيقوناتُ على 141 — مُدارةً نصفَ خطوة فيمرّ طرفا جناحيه بين الأسماء (قيس على الصورة: لا تداخل) */
  const C = 150, RO = 141, RI = 114, RT = 120, RB = 127.5, RS = 24, BADGE = 8.5;
  const uid = useId().replace(/[^a-zA-Z0-9]/g, "");
  const live = s.on && sesOpen;
  const ticks = Array.from({ length: 72 }, (_, i) => {
    const a = (i * 5 * Math.PI) / 180, mj = i % 6 === 0, r0 = mj ? 143.5 : 146.5, r1 = 149.5;
    return <line key={i} className={"sq-tick" + (mj ? " mj" : "")} x1={C + r0 * Math.sin(a)} y1={C - r0 * Math.cos(a)} x2={C + r1 * Math.sin(a)} y2={C - r1 * Math.cos(a)} />;
  });
  const sw = (36 * Math.PI) / 180;
  const P = (r: number, t: number) => `${(C + r * Math.cos(t)).toFixed(2)},${(C + r * Math.sin(t)).toFixed(2)}`;
  const ang = (i: number) => ((i + 0.5) / ns.length) * Math.PI * 2 - Math.PI / 2;
  const s0 = -Math.PI / 2;
  /* مسارُ السلك: من تحت صقر (‏RS) شعاعاً في الفُرجة بين اسم النظام واسم جاره، ثمّ شطفةٌ بزاوية، ثمّ على المدار إلى حافة أيقونته */
  const half = (i: number) => ((SHORT[ns[i].k] || ns[i].t).length * 5.3 / 2) / (Math.sin(ang(i)) > 1e-6 ? RB : RT);
  const gap = (Math.PI * 2) / Math.max(ns.length, 1);
  const trace = (i: number) => {
    const a = ang(i), j = (i + 1) % ns.length, b = a + (half(i) + gap - half(j)) / 2, ch = 7;
    return `M${P(RS, b)} L${P(RO - ch, b)} L${P(RO, b - ch / RO)} A${RO},${RO} 0 0,0 ${P(RO, a + (BADGE + 1) / RO)}`;
  };
  const via = (i: number) => { const a = ang(i), j = (i + 1) % ns.length; return a + (half(i) + gap - half(j)) / 2; };
  return (
    <div className={"sq-hub" + (live ? " live" : "")} data-role="sq-hub" data-live={live ? "1" : "0"} role="group" aria-label={`صقر — ${s.on ? (sesOpen ? "يعمل" : "ينتظر الجلسة") : "موقوف"}`}>
      <svg className="sq-wires sq-sigil" viewBox="0 0 300 300" aria-hidden>
        <defs>
          <radialGradient id={`sqSweepG${uid}`} cx="150" cy="150" r={RO} gradientUnits="userSpaceOnUse">
            <stop offset={RI / RO} style={{ stopColor: "var(--brand-ink)", stopOpacity: 0 }} />
            <stop offset="1" style={{ stopColor: "var(--brand-ink)", stopOpacity: 0.24 }} />
          </radialGradient>
        </defs>
        <circle cx={C} cy={C} r={149.5} className="sq-bezel-o" />
        <g className="sq-bezel">{ticks}</g>
        <g className="sq-sweep"><path fill={`url(#sqSweepG${uid})`} d={`M${P(RI, s0)} L${P(RO, s0)} A${RO},${RO} 0 0,1 ${P(RO, s0 + sw)} L${P(RI, s0 + sw)} A${RI},${RI} 0 0,0 ${P(RI, s0)} Z`} /></g>
        <circle cx={C} cy={C} r={RO} className="sq-orbit" />
        <circle cx={C} cy={C} r={RI} className="sq-ring-i" data-role="sq-ring-i" />
        {/* ‏D836: أسلاكُ صقر — تخرج من تحت علامته إلى أنظمته */}
        <g className="sq-traces" data-role="sq-traces">
          {ns.map((n, i) => (
            <g key={n.k} data-for={n.k}>
              <path d={trace(i)} className={"sq-trace " + n.st} data-role="sq-trace" data-state={n.st} />
              {n.st === "ok" && <path d={trace(i)} pathLength={100} className="sq-flow" style={{ animationDelay: `${-(i * 0.37).toFixed(2)}s` }} />}
              <circle cx={C + RS * Math.cos(via(i))} cy={C + RS * Math.sin(via(i))} r={2} className={"sq-via " + n.st} />
            </g>
          ))}
        </g>
        {/* ‏D808: اسمُ كلّ نظامٍ ثابتٌ عند نقطته — و‏D831: على قوسٍ موازٍ للدائرة بين دائرة صقر والنقطة */}
        <g className="sq-labels" data-role="sq-labels">
          {/* ‏D978 (المالك 2026-12-08: «الحروفُ العربية على الجوال لا تظهر بشكلها الصحيح» في قرص صقر): ‏textPath في WebKit (سفاري الآيفون)
              يضع كلَّ حرفٍ على المسار وحدَه فتنفكّ الحروفُ العربيةُ عن وصلها وقد تنعكس — فالاسمُ كلمةٌ واحدةٌ متّصلةٌ مُدارةٌ على مماسّ الدائرة عند
              نقطته: الأعلى مع العقارب والأسفلُ عكسَها (الحروفُ قائمة)، بخطّ أساس القوس نفسِه بين دائرة صقر والنقطة */}
          {ns.map((n, i) => {
            const a = ang(i), low = Math.sin(a) > 1e-6, rr = low ? RB : RT;   // خطُّ الأساس كما كان على القوس: الأعلى 120 والأسفل 127.5
            const x = +(C + rr * Math.cos(a)).toFixed(2), y = +(C + rr * Math.sin(a)).toFixed(2);
            const deg = +((a * 180) / Math.PI + (low ? -90 : 90)).toFixed(2);
            return (
              <text key={n.k} className={"sq-lbl " + n.st} data-role="sq-label" data-for={n.k} data-half={low ? "b" : "t"}
                x={x} y={y} transform={`rotate(${deg} ${x} ${y})`} textAnchor="middle"
                style={{ animationDelay: `${220 + i * 60}ms` }}>{SHORT[n.k] || n.t}</text>
            );
          })}
        </g>
        {ns.map((n, i) => {
          const a = ang(i);
          return (
            <g key={n.k} transform={`translate(${C + RO * Math.cos(a)},${C + RO * Math.sin(a)})`}>
              <g className={"sq-node " + n.st} data-role="sq-node" data-state={n.st} data-k={n.k} style={{ animationDelay: `${120 + i * 60}ms` }}>
                <circle r={BADGE} className="sq-badge" data-role="sq-badge" />
                {/* لونُها صريحٌ في سمتها: قاعدةُ المظهر الفاتح «html.light svg { color: inherit }» تعلو أيَّ صنفٍ إلّا ما حمل لونَه (‏D836) */}
                <n.icon size={11} x={-5.5} y={-5.5} strokeWidth={2.1} className="sq-ico" style={{ color: "var(--brand-ink)" }} aria-hidden focusable="false" />
              </g>
            </g>
          );
        })}
      </svg>
      <div className="sq-core" data-role="sq-core">
        <span className="sq-halo" aria-hidden />
        <SaqrEmblem size={186} live={live} rich />
      </div>
    </div>
  );
}

/* ‏D979 (المالك 2026-12-08: «يقول لنا صقر بعد التحليل والمسح: أحتاج 300 لا 150»): الميزانيةُ المناسبة — كلفةُ دخول فرص اليوم القويّة مقاسةً من
   سلاسلها الحيّة، وما تتّسع له ميزانيتُك الآن، وأقصى خسارة اليوم؛ والعائدُ المتوقّع من سجلّ صقر وحدَه — «غيرُ متوفّر» حتى ثلاثين صفقةً مغلقة */
/* العددُ ومعدودُه بالعربية: فرصةٌ واحدة · فرصتان · 3–10 فرصٍ · 11 فما فوق فرصةً */
const oppsN = (n: number, gen = false) => n === 1 ? (gen ? "فرصةٍ واحدة" : "فرصةٌ واحدة") : n === 2 ? (gen ? "فرصتين" : "فرصتان")
  : n >= 3 && n <= 10 ? `${n} فرصٍ` : `${n} فرصةً`;
function BudgetCard({ a, usd }: { a: BudgetAdvice; usd: (v: number | null | undefined, d?: number) => string }) {
  const lv = a.levels || [];
  return (
    <div className="sq-card card card-rise wide sq-budget" data-role="sq-budget">
      <h4><Wallet size={14} aria-hidden /> الميزانيةُ المناسبة لفرص اليوم
        {a.measured && <span className="sq-muted">قياس <Num v={`${dday(a.measured)} ${hhmm(a.measured)}`} /></span>}</h4>
      {lv.length ? <>
        <p className="sq-bud-lead" data-role="sq-budget-lead">
          اليومَ {oppsN(a.strong ?? 0)} قويّة؛ أرخصُ عقدٍ صالحٍ فيها <Num v={usd(a.cheapest)} />. ميزانيتُك (<Num v={usd(a.equity)} />
          {a.per_trade ? <> · للصفقة <Num v={usd(a.per_trade, 0)} /></> : null}) {a.fits_now
            ? <>تتّسع الآن لـ<b>{oppsN(a.fits_now, true)}</b>.</> : <>لا تتّسع الآن لأيٍّ منها.</>}
        </p>
        <ol className="sq-bud-lv" data-role="sq-budget-levels">
          {lv.map(l => (
            <li key={l.k} className={l.budget <= a.equity && (!a.per_trade || l.per_trade <= a.per_trade) ? "ok" : ""} data-k={l.k}>
              <span>{l.k === 1 ? "لأقواها" : <>لأقوى {oppsN(l.k, true)}</>}</span>
              <b><Num v={usd(l.budget, 0)} /></b>
              <small>للصفقة حتى <Num v={usd(l.per_trade, 0)} /> · آخرُها <bdi dir="ltr">{l.symbol}</bdi>{l.grade ? ` · ${l.grade}` : ""}</small>
            </li>
          ))}
        </ol>
      </> : <p className="sq-muted" data-role="sq-budget-none">غير متوفّر — يُقاس عند أوّل تجديدٍ لدفتر العقود في الجلسة.</p>}
      {/* ‏D987 (المالك 2026-12-09: «لم يعجبني السطر المظلّل»): سطرُ الحاشية صار حقيقتين متجاورتين بلغة البطاقة — رقمٌ تحت عنوانه،
          والعائدُ قبل اكتمال السجلّ «غير متوفّر» ومقياسٌ يملأ نحو الثلاثين بلا جملةٍ بين قوسين */}
      <div className="sq-bud-facts" data-role="sq-budget-facts">
        <div className="sq-bud-fact" data-role="sq-budget-cap">
          <span>أقصى خسارةٍ اليوم</span>
          <b className="neg"><Num v={usd(a.day_loss_cap)} /></b>
        </div>
        <div className="sq-bud-fact" data-role="sq-budget-record">
          <span>العائدُ المتوقَّع للصفقة</span>
          {a.record ? <>
            <b className={a.record.mean >= 0 ? "pos" : "neg"}><Num v={`${a.record.mean > 0 ? "+" : ""}${a.record.mean}%`} /></b>
            <small>بين <Num v={`${a.record.p25}%`} /> و<Num v={`${a.record.p75}%`} /> · <Num v={`${a.record.n}`} /> صفقة</small>
          </> : <>
            <b className="na">غير متوفّر</b>
            <i className="sq-bud-meter" aria-hidden><i style={{ width: `${Math.min(100, 100 * (a.record_have ?? 0) / (a.record_need || 30))}%` }} /></i>
            <small>سجلُّ صقر <Num v={`${a.record_have ?? 0}`} /> من <Num v={`${a.record_need ?? 30}`} /> صفقة</small>
          </>}
        </div>
      </div>
    </div>
  );
}

/* ‏D808: كلماتٌ افتتاحيةٌ تبيّن معنى النقاط — تحت القرص مباشرةً، بألوان الحال نفسِها */
const SHORT: Record<string, string> = {
  opps: "الفرص", results: "النتائج", tasi: "تاسي", breadth: "الاتّساع", risk: "المخاطر", engine: "المحرّك", stop: "الوقف", take: "جني الربح",
  signals: "الإشارات", fund: "الأساس", news: "الأخبار", ai: "المستشار",
};
function HubWrap({ s, sesOpen }: { s: SaqrState; sesOpen: boolean }) {
  return (
    <figure className="sq-hubw" data-role="sq-hubw">
      <Hub s={s} sesOpen={sesOpen} />
      <figcaption className="sq-legend" data-role="sq-legend">
        {/* ‏D837: حالُ صقر تحت القرص — كان فوق ذيله، والصقرُ الآن يملأ الدائرة */}
        <span className={"sq-cstate " + (s.on && sesOpen ? "on" : "")} data-role="sq-cstate">{s.on ? (sesOpen ? "يصطاد" : "ينتظر الجلسة") : "موقوف"}</span>
        <span className="sq-lead">حولَ صقر أنظمتُه — كلُّ أيقونةٍ نظامٌ باسمه، وسلكُها إليه حالُه:</span>
        <span className="sq-keys">
          <span className="sq-key ok"><i aria-hidden />يعمل</span>
          <span className="sq-key warn"><i aria-hidden />يتحفّظ</span>
          <span className="sq-key off"><i aria-hidden />ساكن</span>
        </span>
      </figcaption>
    </figure>
  );
}

function Stat({ label, children, k }: { label: string; children: ReactNode; k: string }) {
  return <div className="sq-stat card" data-role="sq-stat" data-k={k}><small>{label}</small><div className="sq-sv">{children}</div></div>;
}

function Ring({ pct, wins, losses }: { pct: number | null; wins: number; losses: number }) {
  const r = 34, c = 2 * Math.PI * r, v = pct ?? 0;
  return (
    <div className="sq-ring" data-role="sq-ring">
      <svg viewBox="0 0 84 84" aria-hidden>
        <circle cx="42" cy="42" r={r} className="trk" />
        <circle cx="42" cy="42" r={r} className="val" strokeDasharray={`${(v / 100) * c} ${c}`} transform="rotate(-90 42 42)" />
      </svg>
      <b><Num v={pct == null ? "—" : `${pct.toFixed(0)}%`} /></b>
      <span className="sq-wl"><span className="pos">رابحة <Num v={`${wins}`} /></span><span className="neg">خاسرة <Num v={`${losses}`} /></span></span>
    </div>
  );
}

function Spark({ pts, base, label, role }: { pts: number[]; base?: number; label: string; role: string }) {
  if (pts.length < 2) return <div className="sq-spark empty" data-role={role}>لا نقاطَ كافية بعد</div>;
  const W = 300, H = 90;
  const lo = Math.min(...pts, base ?? Infinity), hi = Math.max(...pts, base ?? -Infinity);
  const y = (v: number) => H - 6 - ((v - lo) / (hi - lo || 1)) * (H - 12);
  const x = (i: number) => (i / (pts.length - 1)) * W;
  const d = pts.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const up = pts[pts.length - 1] >= (base ?? pts[0]);
  return (
    <svg className={"sq-spark " + (up ? "up" : "down")} viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label={label} data-role={role}>
      {[0.25, 0.5, 0.75].map(f => <line key={f} x1="0" x2={W} y1={H * f} y2={H * f} className="grid" />)}
      {base != null && <line x1="0" x2={W} y1={y(base)} y2={y(base)} className="base" />}
      <path d={`${d} L${W},${H} L0,${H} Z`} className="area" />
      <path d={d} className="line" pathLength={1} />
      <circle cx={x(pts.length - 1)} cy={y(pts[pts.length - 1])} r="3.5" className="end" />
    </svg>
  );
}

function useClock(on: boolean) {
  const [, t] = useState(0);
  useEffect(() => { if (!on) return; const i = setInterval(() => t(x => x + 1), 1000); return () => clearInterval(i); }, [on]);
}
const hms = (ms: number) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60].map(v => String(v).padStart(2, "0")).join(":");
};

function SessionCard({ market }: { market: Market }) {
  const ses = useSessions().data?.[market];
  const st = ses?.state;
  const timed = st === "open" || st === "pre" || st === "post" || st === "preopen" || st === "auction";
  useClock(timed);
  const left = ses?.next ? new Date(ses.next).getTime() - Date.now() : null;
  const early = /مبكّر/.test(ses?.detail || "");
  const span = (market === "sa" ? 5 : early ? 3.5 : 6.5) * 3600e3;
  const prog = st === "open" && left != null ? Math.max(0, Math.min(100, (1 - left / span) * 100)) : st === "post" || st === "closed" || st === "holiday" ? 100 : 0;
  return (
    <div className="sq-card card card-rise" data-role="sq-session" data-state={st || ""}>
      <h4>جلسة السوق {market === "sa" ? "السعوديّ" : "الأمريكيّ"}</h4>
      <div className="sq-ses">
        <span className={"sq-pill s-" + (st || "closed")}>{ses ? (ses.holiday ? `عطلة: ${ses.holiday}` : ses.label) : "…"}</span>
        <b><Num v={timed && left != null ? hms(left) : "—"} /></b>
      </div>
      <small className="sq-muted">{ses?.detail || ""}</small>
      <span className="sp-bar"><i style={{ width: `${prog}%` }} /></span>
    </div>
  );
}

function SpyCard() {
  const live = useLive("SPY").data;
  const bars = useQuery({ queryKey: ["bars", "SPY", "1d"], queryFn: () => marketApi.bars("SPY", "1d").then(r => r.data?.data || []), staleTime: 15 * 60e3, retry: 0 });
  const pts = ((bars.data as any[]) || []).map(b => Number(b.close)).filter(v => isFinite(v) && v > 0).slice(-60);
  if (live?.price && pts.length) pts[pts.length - 1] = live.price;
  return (
    <div className="sq-card card card-rise" data-role="sq-spy">
      <h4>SPY</h4>
      <div className="sq-ses"><b><Num v={live?.price ? live.price.toFixed(2) : "—"} /></b>
        <span className={tone(live?.change_pct)}><Num v={spct(live?.change_pct, 2)} /></span></div>
      <Spark pts={pts} label="مسارُ SPY في ستين جلسة" role="sq-spy-line" />
    </div>
  );
}

function TasiCard({ s }: { s: SaqrState }) {
  const bars = useQuery({ queryKey: ["bars", "^TASI.SR", "1d"], queryFn: () => marketApi.bars("^TASI.SR", "1d").then(r => r.data?.data || []), staleTime: 15 * 60e3, retry: 0 });
  const pts = ((bars.data as any[]) || []).map(b => Number(b.close)).filter(v => isFinite(v) && v > 0).slice(-60);
  const r = s.regime;
  return (
    <div className="sq-card card card-rise" data-role="sq-tasi">
      <h4>تاسي {r && <span className={"sq-pill " + (r.verdict === "هابط" ? "s-closed" : r.verdict === "صاعد" ? "s-open" : "s-pre")}>{r.verdict}</span>}</h4>
      <div className="sq-ses"><b><Num v={r ? r.close.toLocaleString("en-US", { maximumFractionDigits: 0 }) : "—"} /></b>
        <span className={tone(r?.chg)}><Num v={spct(r?.chg, 2)} /></span></div>
      <Spark pts={pts} label="مسارُ تاسي في ستين جلسة" role="sq-tasi-line" />
    </div>
  );
}

function SaPulse({ s }: { s: SaqrState }) {
  /* ‏D767 (المالك): «في السوق السعوديّ أعد صياغتها كاملةً بشكلٍ احترافيّ — الأحداثُ الجيوسياسية ما لها دخلٌ أن تُكتب هنا»: نبضُ السوق بمقاييسه */
  const r = s.regime, pu = s.pulse;
  const n0 = (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: 0 });
  const tot = pu ? pu.adv + pu.dec + pu.unch : 0;
  return (
    <div className="sq-card card card-rise wide" data-role="sq-pulse">
      <h4>نبضُ السوق السعوديّ {pu?.at && <span className="sq-muted"><Num v={`${dday(pu.at)} ${hhmm(pu.at)}`} /></span>}</h4>
      <div className="sq-pulse">
        <div className="sq-pk" data-k="tasi"><small>مؤشّر تاسي</small>
          {r ? <><b><Num v={n0(r.close)} /> <span className={tone(r.chg)}><Num v={spct(r.chg, 2)} /></span></b>
            <span>الاتجاه {r.verdict} · متوسّط 50 <Num v={n0(r.sma50)} /> · متوسّط 200 <Num v={n0(r.sma200)} /> · ثلاثة أشهر <Num v={spct(r.ret3m)} /></span></>
            : <span>غير متوفّر</span>}
        </div>
        <div className="sq-pk" data-k="breadth"><small>اتّساعُ السوق</small>
          {pu ? <><b><Num v={`${pu.adv}`} className="pos" /> صاعدة · <Num v={`${pu.dec}`} className="neg" /> هابطة · <Num v={`${pu.unch}`} /> ثابتة</b>
            <span className="sq-bar2" aria-hidden><i className="up" style={{ width: `${tot ? (pu.adv / tot) * 100 : 0}%` }} /><i className="fl" style={{ width: `${tot ? (pu.unch / tot) * 100 : 0}%` }} /><i className="dn" style={{ width: `${tot ? (pu.dec / tot) * 100 : 0}%` }} /></span></>
            : <span>يُقرأ في الجلسة</span>}
        </div>
        <div className="sq-pk" data-k="turnover"><small>قيمةُ التداول</small>
          {pu ? <b><Num v={(pu.turnover / 1e9).toFixed(2)} /> مليار ريال</b> : <span>يُقرأ في الجلسة</span>}
        </div>
        <div className="sq-pk" data-k="sectors"><small>القطاعاتُ اليوم</small>
          {pu?.leaders?.length ? <>
            <span>القائدة: {pu.leaders.map(([n, v], i) => <span key={n}>{i ? " · " : ""}{n} <Num v={spct(v, 2)} className={tone(v)} /></span>)}</span>
            <span>المتأخّرة: {pu.laggards.map(([n, v], i) => <span key={n}>{i ? " · " : ""}{n} <Num v={spct(v, 2)} className={tone(v)} /></span>)}</span></>
            : <span>يُقرأ في الجلسة</span>}
        </div>
        <div className="sq-pk" data-k="results"><small>موسمُ النتائج{pu ? <> — الربعُ المنتهي <Num v={pu.quarter} /></> : null}</small>
          {pu ? <b><Num v={`${pu.results.strong}`} className="pos" /> قوية · <Num v={`${pu.results.neutral}`} /> محايدة · <Num v={`${pu.results.weak}`} className="neg" /> مخيّبة</b>
            : <span>يُقرأ في الجلسة</span>}
        </div>
        <div className="sq-pk" data-k="oil"><small>خامُ برنت</small>
          {pu?.brent ? <b><Num v={`$${pu.brent.px.toFixed(2)}`} /> <span className={tone(pu.brent.chg)}><Num v={spct(pu.brent.chg, 2)} /></span></b> : <span>غير متوفّر</span>}
        </div>
      </div>
    </div>
  );
}

function Settings({ s, market, owner, lean }: { s: SaqrState; market: Market; owner: boolean; lean?: boolean }) {
  /* ‏D1044 (المالك 2026-12-15: «ألغِ أوامرَك لصقر في الإعدادات — غيرُ ضرورية، غيرُ مبنيّةٍ على اختبارات وتجعل الأخطاءَ واردة… إذا كانت لا تفيدك أو تفيدني»):
     المساراتُ لا تقرأ منها شيئاً (قواعدُها ثابتةٌ مقيسة، وحدُّ قاعدة الاتّجاه محفوظٌ كما هو) — فـ‏lean قيمةُ المحفظة وحدها: مالُ المالك يزيده أو ينقصه */
  /* ‏D767 (المالك): «أضف خيارَ تحديد الميزانية — 150 أو 100 — وخلّ فيه مرونة، أقدر أغيّر الخيارات؛ هو العقلُ المدبّر وأنا أضع الأوامر» */
  const qc = useQueryClient();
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
      ...(sa ? {} : { instruments: f.instruments, sides: f.sides, opt_stop: f.opt_stop, take_x: f.take_x, day_target: f.day_target || null }), stock_stop: f.stock_stop }, market),
    onSuccess: r => { qc.setQueryData(["saqr", market], r.data.data); setBudDirty(false);
      setMsg(lean ? "حُفظت قيمةُ المحفظة — والفرقُ أُضيف إلى النقد أو سُحب منه." : "حُفظت الأوامر — تسري على الصفقات الجديدة، وقيمةُ المحفظة فوراً."); },
    onError: (e: any) => setMsg(e?.response?.data?.detail || "تعذّر الحفظ"),
  });
  const presets = sa ? (lean ? [10000, 50000, 100000] : [1000, 5000, 10000]) : [100, 150, 300, 500];
  /* ‏D1055 (المالك 2026-12-16: «رأسُ المال بالإمكان تغييرُه كلَّ يوم أو إعادةُ ضبط قيمة المحفظة والسجلّ»): محفظةٌ جديدةٌ بهذه القيمة —
     السجلُّ الحاليُّ إلى الأرشيف، وسجلُّ المسارات ونسبُها باقٍ؛ ولا تبدأ ومراكزُها قائمة */
  const [fresh, setFresh] = useState(false);
  const newRun = useMutation({
    mutationFn: () => marketApi.saqrCapital(Number(f.budget), market),
    onSuccess: r => { qc.setQueryData(["saqr", market], r.data.data); setFresh(false); setBudDirty(false); setMsg("بدأت محفظةٌ جديدة — وسجلُّ المسارات كما هو."); },
    onError: (e: any) => setMsg(e?.response?.data?.detail || "تعذّر البدء"),
  });
  const set = (k: string, v: string) => { setF(x => ({ ...x, [k]: v })); setMsg(null); if (k === "budget") setBudDirty(true); };
  const Seg = ({ k, opts }: { k: "instruments" | "sides" | "mode"; opts: [string, string][] }) => (
    <span className="seg inline-flex" role="group">
      {opts.map(([v, t]) => <button key={v} type="button" disabled={!owner} className={"seg-btn chip" + (f[k] === v ? " on" : "")} onClick={() => set(k, v)} data-v={v}>{t}</button>)}
    </span>
  );
  return (
    <form className="sq-card card card-rise wide sq-set" data-role="sq-settings" data-lean={lean ? "1" : undefined} onSubmit={e => { e.preventDefault(); if (owner && (!lean || budDirty)) save.mutate(); }}>
      <h4>{lean ? "قيمةُ المحفظة" : <>أوامرُك لصقر {sa ? "السعوديّ" : "الأمريكيّ"}</>}</h4>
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
        <small className="sq-muted">قيمتُها الآن <Num v={usd(s.equity)} /> — اكتب ما تريد، والفرقُ يُضاف إلى النقد أو يُسحب منه بلا محوٍ للسجلّ.</small>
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
            data-role="sq-newrun" title={s.positions.length ? "أغلق المراكز المفتوحة أولاً" : undefined}><RefreshCw size={14} /> محفظةٌ جديدة بهذه القيمة</button>}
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

const KIND: Record<string, [any, string]> = { buy: [ArrowUpRight, "pos"], sell: [ArrowDownRight, "neg"], alert: [BellRing, "warn"], manual: [Hand, "info"], info: [Info, ""], error: [ShieldAlert, "neg"] };

export default function SaqrDesk() {
  const owner = useAuthStore((st: any) => st.isOwner);
  const qc = useQueryClient();
  const [market, setMarket] = useSaqrMarket();
  const sa = market === "sa";
  const q = useSaqr(market);
  const s = q.data;
  const ses = useSessions().data?.[market];
  const sesOpen = ses?.state === "open";
  const usd = money(s?.ccy), susd = smoney(s?.ccy);
  const [tab0, setTab] = useState<Tab>(() => { try { return (localStorage.getItem("sp_saqr_tab") as Tab) || "trade"; } catch { return "trade"; } });
  // عقودُ الخيارات للسوق الأمريكيّ وحده (‏D778)، و«الفرص» للسوقين (‏D784 — وكانت «الإشارات» للسعوديّ وحده فتُقرأ «الفرص»)
  /* ‏D1042 (المالك 2026-12-15: «التبويباتُ القديمة لم تُثبت نجاحَها وهي فوضوية — الصفقاتُ غيرُ الاعتيادية والفرصُ وعقودُ الخيارات… تشوّش عليّ،
     والتنظيمُ الجديدُ يعمل والمحفظةُ رابحة»): لا تظهر في صقر الأمريكيّ — والمحرّكاتُ خلفها باقية (الراصدُ يغذّي مسارَ التدفّق، والفرصُ للسعوديّ)،
     والواجهاتُ نفسُها خلف مفتاح فحصٍ (‏sp_saqr_tools) تُختبر به ولا يراه المستخدم */
  const tools = (() => { try { return localStorage.getItem("sp_saqr_tools") === "1"; } catch { return false; } })();
  const t0: Tab = tab0 === "portfolio" || tab0 === "perf" ? "dash" : tab0 === "paths" ? "rules" : (tab0 as string) === "signals" ? "opps" : tab0;   // ‏D980 · ‏D1038
  const t1: Tab = !sa && !tools && (t0 === "unusual" || t0 === "opps" || t0 === "options") ? "trade" : t0;
  const t2: Tab = sa && (t1 === "options" || t1 === "unusual" || t1 === "trade") ? "opps" : t1;
  /* ‏D1068: «الوسيط» للأمريكيّ وللمالك وحده ومتى رُبط — وإلا عاد «المحفظة» */
  const linked = !!useBroker(!!owner && !sa).data?.linked && !sa;
  const tab: Tab = t2 === "broker" && !linked ? "dash" : t2;
  /* ‏D1038: التبويبُ الرئيسُ الذي يحوي ما فُتح */
  const main: Tab = tab === "dash" || tab === "log" || tab === "broker" ? "dash" : tab === "rules" ? "rules" : sa ? "opps" : "trade";
  const sub = !sa && main === "trade" ? (tools ? SUB_TRADE : null) : main === "dash" ? (linked ? SUB_DASH_BK : SUB_DASH) : null;
  const pick = (t: Tab) => { setTab(t); try { localStorage.setItem("sp_saqr_tab", t); } catch { /* */ } };
  const toggle = useMutation({ mutationFn: (on: boolean) => marketApi.saqrToggle(on, market), onSuccess: r => qc.setQueryData(["saqr", market], r.data.data) });
  /* ‏D771 (المالك): «زرٌّ أوقف التداولَ الآليّ — وهو يطلع العقودَ ويشتغل مثل السكرتير»: الأمريكيُّ ينفّذ أوامرَ المالك، وآلياً من قائمته إن شغّله */
  const autoM = useMutation({ mutationFn: (on: boolean) => marketApi.saqrSettings({ auto: on }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  const run = useMutation({ mutationFn: () => marketApi.saqrRun(market), onSuccess: () => setTimeout(() => q.refetch(), 700) });
  const curve = useMemo(() => (s?.equity_curve || []).map(p => p[1]), [s?.equity_curve]);
  const sw = <MarketSwitch value={market} onChange={setMarket} />;
  const nav = (
    <nav className="sq-nav sq-nav2" aria-label="صقر" data-role="sq-nav">
      <div className="seg sq-nav-main" role="tablist" data-role="sq-nav-main">
        {(sa ? MAIN_SA : MAIN_US).map(([k, t, I]) => (
          <button key={k} type="button" role="tab" aria-selected={main === k} className={"seg-btn chip" + (main === k ? " on" : "")} onClick={() => pick(k)} data-view={k}>
            <I size={15} /> {t}
          </button>
        ))}
      </div>
      {sub && (
        <div key={main} className="sq-nav-sub" role="tablist" data-role="sq-nav-sub">
          {sub.map(([k, t, label]) => (
            <button key={k} type="button" role="tab" aria-selected={tab === t} className={"sq-tool" + (tab === t ? " on" : "")} onClick={() => pick(t)} data-view={k}>
              {label}
            </button>
          ))}
        </div>
      )}
    </nav>
  );
  // ‏D777: عقودُ الخيارات لا تنتظر حالَ صقر — تُفتح فوراً
  if (!s || !Array.isArray(s.positions)) return (
    <div className="sq" data-role="sq">{sw}{nav}{tab === "options" ? <div key="options" className="sq-pane"><OptionPicks /></div>
      : tab === "unusual" ? <div key="unusual" className="sq-pane"><SaqrUnusual /></div>
      : tab === "opps" ? <div key="opps" className="sq-pane"><SaqrOpps market={market} /></div> : <div className="h-60 skeleton rounded-xl" />}</div>
  );
  const unreal = s.positions.reduce((a, p) => a + p.pl, 0);
  /* ‏D1036: المساراتُ العاملة — والتداولُ الآليُّ المعتادُ زرُّه حين لا مسارَ يعمل وحده (لا يُخلط بها) */
  const paths = sa ? 0 : (["dip", "trend", "fwd", "gap", "vol"] as const).filter(k => !!(s.settings as any)?.[k]).length;
  const busy = s.running?.on || run.isPending;

  return (
    <div className="sq" data-role="sq" data-market={market}>
      {sw}
      <header key={market} className="sq-head">
        <span className="sq-id"><SaqrEmblem size={30} live={s.on && sesOpen} /><b>صقر {sa ? "السعوديّ" : "الأمريكيّ"}</b>
          {sa ? <span className={"sq-pill " + (s.on ? (sesOpen ? "s-open" : "s-pre") : "s-closed")} data-role="sq-state">{s.on ? (sesOpen ? "يعمل الآن" : "يعمل في الجلسة") : "موقوف"}</span>
            : paths ? <span className={"sq-pill " + (sesOpen ? "s-open" : "s-pre")} data-role="sq-state">{paths === 1 ? "مسارٌ واحد يعمل" : paths === 2 ? "مساران يعملان" : `${paths} مسارات تعمل`}</span>
            : <span className={"sq-pill " + (s.settings?.auto ? (sesOpen ? "s-open" : "s-pre") : "s-pre")} data-role="sq-state">{s.settings?.auto ? (sesOpen ? "يتداول آلياً" : "آليٌّ في الجلسة") : "ينفّذ أوامرك"}</span>}
        </span>
        <span className="sq-sub">{sa ? "أسهمُ الشركات" : paths === 1 ? "مسارٌ مقيس" : paths ? "مساراتٌ مقيسة" : "عقودُ الخيارات الطويلة"} · التنفيذُ بأسعار السوق الحقيقية</span>
        {owner && (
          <span className="sq-acts">
            <button type="button" className="btn-ghost sq-btn" onClick={() => run.mutate()} disabled={busy} data-role="sq-run" title={s.running?.msg || "دورةٌ الآن"}>
              <RefreshCw size={14} className={busy ? "rl-spin" : ""} /> {busy ? (s.running?.msg || "يعمل") : "دورةٌ الآن"}
            </button>
            {sa ? (
              <button type="button" className={(s.on ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => toggle.mutate(!s.on)} disabled={toggle.isPending} data-role="sq-toggle">
                {s.on ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تشغيل</>}
              </button>
            ) : paths ? null : (
              <button type="button" className={(s.settings?.auto ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => autoM.mutate(!s.settings?.auto)} disabled={autoM.isPending}
                data-role="sq-auto" aria-pressed={!!s.settings?.auto}>
                {s.settings?.auto ? <><Pause size={14} /> أوقف التداول الآليّ</> : <><Play size={14} /> شغّل التداول الآليّ</>}
              </button>
            )}
          </span>
        )}
      </header>

      <section className="sq-top">
        <Stat label="صفقات مفتوحة" k="open"><b><Num v={`${s.positions.length}`} /></b><span className="sq-muted">من <Num v={`${s.tier.seats}`} /></span></Stat>
        <Stat label="الربح/الخسارة الحالي" k="unreal"><b className={tone(unreal)}><Num v={susd(unreal)} /></b></Stat>
        <HubWrap s={s} sesOpen={sesOpen} />
        <Stat label="رابحة / خاسرة اليوم" k="today"><b><Num v={`${s.today.wins}`} className="pos" /> / <Num v={`${s.today.losses}`} className="neg" /></b></Stat>
        <Stat label="المحقَّق اليوم بعد العمولات" k="real"><b className={tone(s.today.realized)}><Num v={susd(s.today.realized)} /></b></Stat>
      </section>

      {nav}

      <div key={tab} className="sq-pane">
        {tab === "trade" && !sa && <SaqrJourney s={s} owner={owner} />}
        {/* ‏D1062 (المالك 2026-12-16: «اعتمد تصميمَ الواجهة للتبويبات لصقر السعوديّ تصميماً موحّداً كتصميم تبويبات صقر الأمريكيّ»): السوقان سواء */}
        {/* ‏D1066 (المالك 2026-12-16: «صقر مرآةٌ للحساب داخل التطبيق») و‏D1068: حسابُ IBKR التجريبيّ في تبويب «الوسيط» — و«المحفظة» محفظةُ صقر وحدها */}
        {tab === "broker" && <SaqrBroker />}
        {tab === "dash" && <SaqrPerf s={s} />}
        {/* ‏D1043 (المالك 2026-12-15: «في تبويب المحفظة مخلّفاتٌ للماضي: تجربةٌ جديدة وحالُ صقر والميزانيةُ المناسبة لفرص اليوم،
            ولوحةُ المحفظة وعرضُها مكرّرٌ مرّتين»): «المحفظة» في صقر الأمريكيّ خلاصةُ المسارات ثمّ المراكزُ والصفقاتُ المغلقة — وما سواها خلف مفتاح الفحص */}
        {tab === "dash" && !sa && tools && s.budget_advice && <BudgetCard a={s.budget_advice} usd={usd} />}
        {tab === "dash" && <SaqrPortfolio market={market} lean={!tools} />}
        {tab === "dash" && tools && <h3 className="sq-sec-h" data-role="sq-status-h"><LayoutDashboard size={15} aria-hidden /> حالُ صقر</h3>}
        {tab === "dash" && tools && (
          <div className="sq-grid">
            <div className="sq-card card card-rise" data-role="sq-health">
              <h4>حالة الأنظمة</h4>
              <ul className="sq-list">
                <li><span className={"sq-dot " + (sesOpen ? "ok" : "off")} />الجلسة<b>{ses ? (ses.holiday || ses.label) : "…"}</b></li>
                <li><span className={"sq-dot " + (ago(s.health.quotes) < 60 ? "ok" : "off")} />{sa ? "لقطةُ «تداول» الحيّة" : "الأسعارُ الحيّة"}<b>{s.health.quotes ? hhmm(s.health.quotes) : "—"}</b></li>
                {sa ? <>
                  <li><span className={"sq-dot " + (s.health.events === false ? "warn" : "ok")} />مسارُ تاسي<b>{s.health.events === false ? "غير متوفّر" : "يعمل"}</b></li>
                  <li><span className={"sq-dot " + (s.pulse ? "ok" : "off")} />النتائجُ الربعية<b>{s.pulse ? <><Num v={`${Object.values(s.pulse.results).reduce((a, b) => a + b, 0)}`} /> شركة</> : "—"}</b></li>
                </> : <>
                  <li><span className={"sq-dot " + (s.health.news === false ? "warn" : "ok")} />قراءةُ الأخبار<b>{s.health.news === false ? "غير متوفّرة" : "تعمل"}</b></li>
                  <li><span className={"sq-dot " + (s.health.events === false ? "warn" : "ok")} />التقويمُ الاقتصاديّ<b>{s.health.events === false ? "غير متوفّر" : "يعمل"}</b></li>
                  <li><span className={"sq-dot " + (s.scan?.full?.passed ? "ok" : "off")} />الفرزُ الأساسيّ<b>{s.scan?.full?.passed ? <><Num v={`${s.scan.full.passed}`} /> متينة</> : "—"}</b></li>
                </>}
                <li><span className="sq-dot ok" />التنفيذ<b>بأسعار السوق</b></li>
                <li><span className={"sq-dot " + (ago(s.last_cycle) < 15 ? "ok" : "off")} />آخرُ دورة<b>{s.last_cycle ? `${dday(s.last_cycle)} ${hhmm(s.last_cycle)}` : "—"}</b></li>
              </ul>
            </div>
            <div className="sq-card card card-rise" data-role="sq-exposure">
              <h4>التعرّض</h4>
              <div className="sq-kv">
                <span><small>{sa ? "الأسهم" : "العقود والأسهم"}</small><b><Num v={`${s.exposure.contracts}`} /></b></span>
                <span><small>التكلفة</small><b><Num v={usd(s.exposure.cost)} /></b></span>
                <span><small>القيمة الحالية</small><b><Num v={usd(s.exposure.value)} /></b></span>
                <span><small>العائد</small><b className={tone(s.exposure.ret)}><Num v={spct(s.exposure.ret)} /></b></span>
              </div>
            </div>
            {sa ? <TasiCard s={s} /> : <SpyCard />}
            <SessionCard market={market} />
            <div className="sq-card card card-rise" data-role="sq-win">
              <h4>نسبة النجاح</h4>
              <Ring pct={s.win_rate} wins={s.wins} losses={s.losses} />
            </div>
            <div className="sq-card card card-rise wide" data-role="sq-equity">
              <h4>منحنى رأس المال <span className="sq-muted">من <Num v={usd(s.capital, 0)} /> نحو <Num v={usd(s.goal, 0)} /></span></h4>
              <div className="sq-ses"><b><Num v={usd(s.equity)} /></b><span className={tone(s.pl)}><Num v={spct(s.pl_pct)} /></span></div>
              <Spark pts={curve} base={s.capital} label="منحنى رأس مال صقر" role="sq-curve" />
            </div>
            {sa && <SaPulse s={s} />}
            <div className="sq-card card card-rise wide" data-role="sq-gates">
              <h4>بوّاباتُ الدخول الآن</h4>
              {s.gates.length ? <ul className="sq-gl">{s.gates.map((g, i) => <li key={i}>{g}</li>)}</ul>
                : <p className="sq-muted">{s.on && sesOpen ? `مفتوحة — يدخل صقرٌ متى وجد ${sa ? "شركةً تستوفي" : "عقداً أو سهماً يستوفي"} قواعده.` : "تُقرأ في أوّل دورةٍ من الجلسة."}</p>}
            </div>
          </div>
        )}


        {/* ‏D1060: «الصفقات» في السعوديّ مسارُ القمّة السنوية بطاقاتٍ — والفرصُ المعتادةُ ما دام موقوفاً */}
        {tab === "opps" && sa && <SaqrPeak s={s} owner={owner} />}
        {tab === "opps" && (!sa || tools) && <SaqrOpps market={market} />}
        {/* ‏D832: قراراتُ صقر في السوقين — بابٌ واحد: فرصُ اليوم بموافقته الكاملة، وحكمٌ جديدٌ لحظةَ الشراء، وحدُّ النجاح الواحد */}
        {tab === "opps" && (sa || s.hunt) && (!sa || tools) && (
          <details className="robo-held sq-card card" data-role="sq-signals">
            <summary><span>قراراتُ صقر في آخر دورة {(sa ? s.scan?.at : s.hunt?.at) && <span className="sq-muted"><Num v={`${dday((sa ? s.scan?.at : s.hunt?.at)!)} ${hhmm((sa ? s.scan?.at : s.hunt?.at)!)}`} /></span>}
              {s.signals.length > 0 && <> (<Num v={`${s.signals.length}`} />)</>}</span></summary>
            {sa && s.scan && (
              <p className="sq-muted" data-role="sq-scan">قرأ <Num v={`${s.scan.universe}`} /> شركة · اجتاز السيولةَ والنتائج <Num v={`${s.scan.pool}`} /> · فحص مسارَ <Num v={`${s.scan.deep}`} />
                {" "}ورسمَه · ميزانيةُ الصفقة <Num v={usd(s.scan.budget)} /></p>
            )}
            {!sa && s.hunt && (
              <p className="sq-muted" data-role="sq-hunt">راجع <Num v={`${s.hunt.recs}`} /> توصيةً من «عقود الخيارات» · فرصُ اليوم بموافقته الكاملة <Num v={`${s.hunt.opps}`} />
                {s.hunt.floor > 0 && <> · حدُّ النجاح <Num v={`${s.hunt.floor}%`} /></>} · ميزانيةُ العقد <Num v={usd(s.hunt.budget)} /></p>
            )}
            {s.signals.length === 0 ? <p className="sq-muted">لم يصطد صقرٌ بعد — يصطاد في الجلسة الرسمية كلَّ عشرين دقيقة من الفرص وقواعده.</p> : (
              <ul className="sq-sig">
                {s.signals.map((g, i) => (
                  <li key={g.sym + i} data-role="sq-signal" data-verdict={g.verdict} style={{ animationDelay: `${i * 25}ms` }}>
                    <span className={"sq-v v-" + g.verdict}>{g.verdict === "chosen" ? "نُفّذ" : g.verdict === "accepted" ? "مقبول" : "مرفوض"}</span>
                    <b><Num v={g.sym} />{g.name ? <small className="sq-muted"> {g.name}</small> : null}</b>
                    <span className="sq-why">{g.why}</span>
                  </li>
                ))}
              </ul>
            )}
          </details>
        )}

        {/* ‏D766: مجالُ صقر الأمريكيّ — كم ورقةً لها عقودٌ قرأ وكم اجتاز الأساس، والمستبعَدُ بأسبابه (كان في «الإشارات» المخفيّة عن الأمريكيّ منذ D778) */}
        {tab === "opps" && !sa && s.scan?.full && !s.scan.full.fallback && (
          <details className="robo-held sq-card card" data-role="sq-universe">
            <summary><span>مجالُ صقر الأمريكيّ {s.scan.at && <span className="sq-muted"><Num v={`${dday(s.scan.at)} ${hhmm(s.scan.at)}`} /></span>}</span></summary>
            <p className="sq-muted" data-role="sq-scan">قرأ <Num v={`${s.scan.full.optionable ?? 0}`} /> ورقةً لها عقودُ خيارات (من دليل سيبوي) · اجتاز الأساسَ <Num v={`${s.scan.full.passed ?? 0}`} /> ·
              رشّح <Num v={`${s.scan.pool}`} /> · فحص عقودَ <Num v={`${s.scan.deep}`} /></p>
            {s.scan.full.excluded && Object.keys(s.scan.full.excluded).length > 0 && (
              <details className="robo-held" data-role="sq-fund">
                <summary><span>الأساسُ قبل الفنّ — استُبعد <Num v={`${Object.values(s.scan.full.excluded as Record<string, number>).reduce((a, b) => a + b, 0)}`} /></span></summary>
                <ul>{Object.entries(s.scan.full.excluded as Record<string, number>).map(([k, n]) => <li key={k}>{k}: <b><Num v={`${n}`} /></b></li>)}</ul>
              </details>
            )}
          </details>
        )}

        {tab === "options" && !sa && <OptionPicks />}
        {/* ‏D1014: الصفقاتُ غير الاعتيادية — الذروةُ والمحقَّقُ بقاعدةٍ معلنة، للأمريكيّ وحده */}
        {tab === "unusual" && !sa && <SaqrUnusual />}

        {tab === "log" && (
          <div className="sq-card card card-rise" data-role="sq-log">
            <h4>السجل</h4>
            {s.log.length === 0 ? <p className="sq-muted">لا شيءَ بعد.</p> : (
              <ul className="sq-logl">
                {s.log.map((l, i) => {
                  const [I, c] = KIND[l.kind] || KIND.info;
                  return (
                    <li key={l.at + i} data-role="sq-log-row" data-kind={l.kind}>
                      <span className={"sq-li " + c}><I size={13} /></span>
                      <Num v={`${dday(l.at)} ${hhmm(l.at)}`} className="sq-muted" />
                      <span>{l.text}</span>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        )}

        {tab === "rules" && <SaqrPaths s={s} owner={owner} market={sa ? "sa" : "us"} />}
        {tab === "rules" && <Settings key={market} s={s} market={market} owner={owner} lean={!tools} />}
        {tab === "rules" && !sa && <SaqrBrokerSwitch />}

        {tab === "rules" && sa && tools && (
          <div className="sq-grid">
            <div className="sq-card card card-rise wide" data-role="sq-rules">
              <h4>منهجيةُ الاختيار — أسهمُ السوق السعوديّ</h4>
              <ul className="sq-gl">
                <li>الخوارزمية: الأساسُ أوّلاً (الجودةُ الماليةُ <Num v="60" /> فأكثر)، ثمّ اتّفاقُ دحم وستوكاستيك RSI وRSI والتباعد على الرسم — «اكتمال» أو «قويّة» وحدهما.</li>
                <li>اتجاهُ المؤشّر العامّ: تاسي هابطٌ أو عرضيّ ⇐ نصفُ الحجم والصاعدُ وحده، وتراجعُه <Num v={`${s.rules.tasi_panic}%`} /> في الجلسة ⇐ لا دخولَ اليوم.</li>
                <li>النتائجُ الربعية: نموُّ صافي الربح عن الربع المماثل <Num v={`${s.rules.growth}%`} /> فأكثر بإعلانٍ حديث، وتُستبعد الخاسرةُ والمتراجعة، ولا دخولَ قبل نتائجَ لم تصدر في مهلتها.</li>
                <li>جودةُ السهم: تداولُ اليوم <Num v={`${(s.rules.min_turnover / 1e6).toFixed(0)}`} /> ملايين ريال فأكثر، وفارقُ العرض والطلب <Num v={`${s.rules.max_spread}%`} /> فأقلّ، والموقوفةُ مستبعَدة.</li>
                <li>القوّةُ النسبية: مسارٌ صاعدٌ فوق متوسّط 50، وأداءٌ يتفوّق على تاسي في ثلاثة أشهر — ولا مطاردةَ لارتفاعٍ يوميّ فوق 6٪.</li>
                <li>صقر لا يشتري قبل أن يقرأ الشركةَ من عشر جهاتٍ ويربط بينها — المسار (صاعدٌ، أو عرضيٌّ مائلٌ إلى الصعود) · الرسم (المناطقُ الثلاث وStoch RSI) · النتائج
                  (الربعُ عن مماثله والأرباعُ المتتالية وتجاوزُ التوقّعات) · الحجم (قاعدتُه وجدرانُه) · الأخبار (خبرُ الشركة وإفصاحاتُها) · الأحداث · الحيتان (سيولةُ الرسم والصفقاتُ الخاصة) ·
                  المحلّلون (بيوتُ الخبرة) · تقارير الأبحاث (مفكرةُ السوق: رأيُها في الشركة وقطاعها) · محرّكات التطبيق (السعرُ العادل والدرجةُ المالية والمكرّرُ في تاريخه) — وشاهدٌ يرفض يؤجّل الصفقة، و«الرابط» يقرؤها معاً قبل الشراء. والسوقُ الهابطُ لا يمنع السهمَ الصاعد: يُنقص الدرجةَ ويصغّر الحجم.</li>
                <li>الانضباط: لا دخولَ في أوّل ربع ساعةٍ ولا قبل المزاد، وحدٌّ يوميّ <Num v={`${s.rules.max_new_day}`} /> صفقتين، وتوقّفٌ عند خسارة <Num v={`${s.rules.day_loss}%`} /> في اليوم.</li>
              </ul>
            </div>
            <div className="sq-card card card-rise" data-role="sq-rules-exit">
              <h4>إدارةُ المركز</h4>
              <ul className="sq-gl">
                <li>وقفُ خسارةٍ عند <Num v={`-${Math.round(s.settings?.stock_stop ?? 6)}%`} />، ويرتفع إلى سعر الدخول من +8٪، وإلى 94٪ من القمّة من +12٪.</li>
                <li>جنيُ الربح عند الهدف الفنيّ (قمّةُ السنة أو +12٪).</li>
                <li>خروجٌ إذا انقلب تاسي هابطاً بعد الدخول والمركزُ خاسر، أو صدرت نتائجُ مخيّبة بعد الدخول، أو انقلبت الخوارزمية (مؤشّران يعاكسان المركز).</li>
                <li>تحريرُ المال من مركزٍ لم يتقدّم 3٪ في ستّة أسابيع.</li>
              </ul>
            </div>
            <div className="sq-card card card-rise" data-role="sq-rules-size">
              <h4>حجمُ الصفقة</h4>
              <div className="sq-tiers">
                {s.rules.tiers.map(([lim, f, n]: [number | null, number, number], i: number) => (
                  <span key={i} className={s.tier.frac === f ? "on" : ""}>
                    <small>{lim == null ? "فوق 50,000" : <>دون <Num v={usd(lim, 0)} /></>}</small>
                    <b><Num v={`${Math.round(f * 100)}%`} /> · <Num v={`${n}`} /> مراكز</b>
                  </span>
                ))}
              </div>
              <small className="sq-muted">العمولة <Num v={`${s.rules.fee_pct.toFixed(3)}%`} /> لكلّ جهة · الشراءُ بالعرض والبيعُ بالطلب من لقطة «تداول».</small>
            </div>
          </div>
        )}

        {/* ‏D1044: قواعدُ الصيد المعتاد وحجمُه (والتداولُ الآليُّ موقوف) خلف مفتاح الفحص — قاعدةُ كلّ مسارٍ وخروجُه وقياسُه في بطاقته أعلاه */}
        {tab === "rules" && !sa && tools && (
          <div className="sq-grid">
            <div className="sq-card card card-rise wide" data-role="sq-rules">
              <h4>كيف تُبنى قائمةُ العقود</h4>
              <ul className="sq-gl">
                <li>السوقُ الأمريكيّ كلُّه: كلُّ ورقةٍ لها عقودُ خيارات (دليلُ سيبوي) وسائلة.</li>
                <li>الأساسُ قبل الفنّ: لا سعرَ دون 5 دولارات (منطقةُ الشطب)، ولا قيمةَ دون ملياري دولار، ولا ضيقَ ماليّ (Altman دون 1.81)، ولا متانةَ دون
                  الممتاز (Piotroski ‏5 من 9 فأكثر)، ولا خسارةً تحرق النقد، ولا دينَ مفرطاً ولا سيولةً ضعيفة — ودرجةُ المتانة 65 فأكثر؛ والصناديقُ العميقةُ
                  وحدها (تداولٌ يوميّ ≥ 200 مليون دولار) بلا المرفوعِ ولا صناديقِ الدخل بالعقود.</li>
                <li>ثمّ المسار: صاعدٌ أو هابطٌ واضح، والخبرُ القويُّ المعاكسُ يُسقط الصفقة.</li>
                <li>وقراءةُ صقر قبلها: «عقودُ الخيارات» تبدأ بفرص الرسم التي اجتازت شواهدَه الثمانية (المسار · الرسم · الحجم · النتائج · الأخبار · الأحداث · الحيتانُ وتدفّقُ الخيارات ·
                  المحلّلون) — فرصةُ الشراء عقدُ شراء وفرصةُ البيع عقدُ بيع، فالأمريكيُّ يربح صعوداً وهبوطاً — وما لم يجتزها لا يدخل الدفتر، وتنكسر التوصيةُ بكسر حدّها على الرسم.</li>
                <li>طويلُ الأجل وحده: تختار من «عقود الخيارات» وتنفّذ من بطاقتها بأوامرك (‏D778) — والتداولُ الآليُّ <b>{s.settings?.auto ? "يعمل" : "موقوف"}</b>
                  {s.settings?.auto ? <>، يشتري من توصيات «عقود الخيارات» نفسِها — الأعلى درجةً أوّلاً — حتى <Num v={`${s.rules.max_new_day}`} /> صفقاتٍ يومياً (‏D779)</> : null}.</li>
                <li>العقد: أجلُ <Num v={`${s.rules.dte[0]}–${s.rules.dte[1]}`} /> يوماً، وكلفتُه ضمن ميزانية العقد، وعرضٌ وطلبٌ حقيقيّان بفارقٍ ≤ <Num v={`${s.rules.max_spread}%`} />،
                  ودلتا <Num v={`${s.rules.delta[0]}–${s.rules.delta[1]}`} />، ونقطةُ تعادلٍ دون الهدف الفنيّ، وربحٌ عنده <Num v="75%" /> من الكلفة فأكثر.</li>
                <li>لكلّ عقدٍ إيجابياتُه وسلبياتُه بأرقامها (المسار · الزخم · الأساس · الخبر · الربح والاحتمال · الفارق · السيولة · الأجل) — وما زادت سلبياتُه على إيجابياته لا يدخل القائمة،
                  ومعه سعرُ السهم الذي يربح عنده العقدُ <Num v="30%" />.</li>
                <li>ثمّ يحكم صقر على العقد نفسِه بستّة شواهد، كلٌّ بسطر: الأساس · الفنّ · خبرُ الشركة نفسِها · اليونانيات (الدلتا والتآكلُ الأسبوعيّ) ·
                  المخاطر (الفارق والسيولة وموعدُ الأرباح) · الاحتمال؛ وشاهدٌ يرفض يُسقط العقد. ونسبةُ النجاح احتمالُ بلوغ <Num v="+30%" /> قبل الوقف
                  وقبل الخروج كما يسعّرها التذبذبُ الضمنيّ — تقديرٌ لا وعد، والفعليُّ في سجلّه.</li>
                <li>التداولُ الآليُّ إن شغّلته: في الجلسة الرسمية وحدها، لا في أوّل ربع ساعةٍ ولا آخرِ عشرين دقيقة، ولا حول حدثٍ اقتصاديٍّ عالي الأثر، ولا بعد خسارة <Num v={`${s.rules.day_loss}%`} /> في اليوم.</li>
              </ul>
            </div>
            <div className="sq-card card card-rise" data-role="sq-rules-exit">
              <h4>كيف يخرج</h4>
              <ul className="sq-gl">
                <li>ما نفّذتَه بأوامرك: يبيعه صقر عند أمر جني الربح أو أمر الوقف كما كتبتهما، أو حين تضغط «إغلاق» بسعر السوق — وقبل الانتهاء بـ<Num v={`${s.rules.exit_dte}`} /> يوماً.</li>
                <li>وما اشتراه آلياً: وقفٌ عند <Num v={`${Math.round(s.rules.stop * 100)}%`} /> من سعر الشراء.</li>
                <li>من <Num v={`+${Math.round((s.rules.trail[0] - 1) * 100)}%`} /> يرتفع الوقفُ إلى الدخول، ومن <Num v={`+${Math.round((s.rules.trail[1] - 1) * 100)}%`} /> إلى <Num v={`${Math.round(s.rules.trail[2] * 100)}%`} /> من القمّة.</li>
                <li>بلوغُ هدف اليوم يحمي كلَّ رابحٍ عند سعر دخوله، والصيدُ مستمرٌّ بلا سقف.</li>
                <li>جنيٌ عند تضاعف العقد أو بلوغِ السهم الهدف.</li>
                <li>خروجٌ قبل <Num v={`${s.rules.exit_dte}`} /> يوماً من الانتهاء، وعند انكسار الأطروحة.</li>
              </ul>
            </div>
            <div className="sq-card card card-rise" data-role="sq-rules-size">
              <h4>حجمُ الصفقة</h4>
              {s.settings?.per_trade ? (
                <p className="sq-gl" data-role="sq-unit">ميزانيةُ الصفقة <b><Num v={usd(s.settings.per_trade, 0)} /></b> بأمرك، ومقعدٌ لكلّ <Num v={usd(s.settings.per_trade, 0)} /> في رأس المال
                  (<Num v={`${s.tier.seats}`} /> {s.tier.seats === 1 ? "مقعد" : "مقاعد"} الآن) — وكلّما كبر رأسُ المال كثرت الصفقاتُ معاً.</p>
              ) : (
              <div className="sq-tiers">
                {s.rules.tiers.map(([lim, f, n]: [number | null, number, number], i: number) => (
                  <span key={i} className={s.tier.frac === f ? "on" : ""}>
                    <small>{lim == null ? "فوق 10,000" : <>دون <Num v={usd(lim, 0)} /></>}</small>
                    <b><Num v={`${Math.round(f * 100)}%`} /> · <Num v={`${n}`} /> مراكز</b>
                  </span>
                ))}
              </div>
              )}
              <small className="sq-muted">العمولة <Num v={usd(s.rules.fee)} /> للعقد في كلّ اتّجاه · الشراءُ بالعرض والبيعُ بالطلب.</small>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
