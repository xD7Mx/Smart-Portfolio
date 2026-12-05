import { useSearchParams } from "react-router-dom";
import { CandlestickChart, Bot } from "lucide-react";
import TradeRoom from "../components/market/TradeRoom";
import MemberSaqr from "../components/market/MemberSaqr";
import ResearchLab from "./ResearchLab";
import { useIsMember } from "../hooks/useMe";

/* ══ غرفة التداول ══ (بأمر المالك · D687 — كانت «الشاشة» · D683، وقبلها «المراقبة» · D677)
   ‏D736 (المالك 2026-11-15): «خلّها الرسم البياني الآن ومختبر الأبحاث… وألغِ الشركات، ما أشوف لها داعي». فالتبويبان:
   «الرسم البياني» (الرسمُ الاحترافيُّ وقوائمُ المراقبة) و«مختبر الأبحاث» — قسمُ الأبحاث (‏D745: تقريرٌ يوميٌّ وتوصياتٌ ومكتبة؛ كان في «تحليل الذكاء» — وروابطُه القديمة
   /stars · /ai?tab=lab · /portfolio?tab=lab تفتحه هنا). والتنقّلُ بينهما بحركةٍ لا قفزة. */
/* ‏D941 (المالك 2026-12-05: «لم تجعل التبويبَ باسم التداول الآلي… ولو كان حساباً آخر خلِّ التبويبَ نفسَ الاسم، والعباراتُ احترافيّةٌ رسميّةٌ أنيقة»):
   التبويبُ «التداول الآلي» للمالك وللعضو بالاسم والأيقونة نفسيهما — والمحتوى لكلٍّ بحسابه. */
const TABS = [["chart", "الرسم البياني", CandlestickChart], ["lab", "التداول الآلي", Bot]] as const;
/* ‏D935 (المالك 2026-12-05: «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط»): للحساب الآخر «صقري» مكانَ المختبر — دفترُه وحده يتبع صقرَ المالك */
const MEMBER_TABS = [["chart", "الرسم البياني", CandlestickChart], ["saqr", "التداول الآلي", Bot]] as const;

export default function WatchlistPage() {
  const [params, setParams] = useSearchParams();
  // ‏D879: «مختبرُ الأبحاث» (صقر وتوصياتُ الخيارات وقسمُ الأبحاث) للمالك وحده
  const member = useIsMember();
  const tabs: readonly (readonly [string, string, typeof CandlestickChart])[] = member ? MEMBER_TABS : TABS;
  const want = params.get("tab");
  const tab = member ? (want === "saqr" ? "saqr" : "chart") : (want === "lab" ? "lab" : "chart");
  const setTab = (t: string) => setParams(t === "chart" ? {} : { tab: t }, { replace: true });
  return (
    <div className="space-y-3 fade-in">
      <h1 className="text-2xl font-medium text-[var(--ink)] flex items-center gap-2">
        <CandlestickChart size={22} className="text-[var(--brand-ink)]" /> غرفة التداول
      </h1>
      <nav className="flex gap-2 pb-1" aria-label="أقسام غرفة التداول">
        {tabs.map(([id, label, Icon]) => (
          <button key={id} onClick={() => setTab(id)} aria-pressed={tab === id} data-role="room-tab"
            className="flex flex-col md:flex-row items-center justify-center gap-1 md:gap-2 flex-1 min-w-0 px-1.5 md:px-3 py-2 md:py-2.5 rounded-xl text-[10px] md:text-sm transition-colors duration-200"
            style={tab === id
              ? { background: "color-mix(in srgb, var(--brand) 12%, transparent)", color: "var(--brand-ink)", fontWeight: 700 }
              : { background: "transparent", color: "var(--ink-muted)" }}>
            <Icon size={18} className="md:w-4 md:h-4 shrink-0" />
            <span className="whitespace-nowrap">{label}</span>
          </button>
        ))}
      </nav>
      <div key={tab} className="fade-in">
        {tab === "chart" ? <TradeRoom /> : tab === "saqr" ? <MemberSaqr /> : <ResearchLab />}
      </div>
    </div>
  );
}
