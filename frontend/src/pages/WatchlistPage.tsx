import { PageHead, Tabs } from "../components/common/Seg";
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
/* ‏D935 (المالك 2026-12-05: «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط»): للحساب الآخر «صقر» مكانَ المختبر — دفترُه وحده يتبع صقرَ المالك */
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
      <PageHead title="غرفة التداول" />
      <Tabs label="أقسام غرفة التداول" value={tab} onChange={setTab} itemRole="room-tab" items={tabs.map(([id, label, Icon]) => ({ id, label, Icon }))} />
      <div key={tab} className="fade-in">
        {tab === "chart" ? <TradeRoom /> : tab === "saqr" ? <MemberSaqr /> : <ResearchLab />}
      </div>
    </div>
  );
}
