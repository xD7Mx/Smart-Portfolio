import React from "react";
import Seg from "../common/Seg";
import PriceChart from "./PriceChart";
import ProChart from "../chart/ProChart";
import { useAppStore } from "../../store/appStore";

/* ‏D607: بأمر المالك — حركةُ السعر والرسمُ البيانيّ في مكانٍ واحدٍ بمفتاح، اختصاراً للمسافة، والاختيارُ يُذكر.
   ‏(ملاحظةُ المالك 2026-10-09): «الرسمُ البيانيّ بجانب حركة السعر في كلّ مكانٍ تُفتح فيه صفحةُ السهم» — فصار مكوّناً
   واحداً تستعمله صفحةُ الشركة في المحفظة وصفحةُ السهم خارجها. والرسمُ هنا رسمٌ فقط بإطاراتٍ كتريدنق فيو.
   ‏D739: الرسمُ هو الاحترافيُّ نفسُه الذي في غرفة التداول (‏chart/ProChart) — محرّكٌ واحدٌ للرسم في التطبيق كلّه. */
export default function PriceOrChart({ symbol }: { symbol: string }) {
  const theme = useAppStore(s => s.theme);
  const [view, setView] = React.useState<"price" | "chart">(() => {
    try { return (localStorage.getItem("sp_stock_view") as "price" | "chart") || "price"; } catch { return "price"; }
  });
  const pick = (v: "price" | "chart") => { setView(v); try { localStorage.setItem("sp_stock_view", v); } catch {} };
  return (
    <div className="space-y-2">
      <Seg className="seg inline-flex seg-o">
        {([["price", "حركة السعر"], ["chart", "الرسم البياني"]] as const).map(([id, lbl]) => (
          <button key={id} type="button" onClick={() => pick(id)} aria-pressed={view === id}
            className={"seg-btn" + (view === id ? " on" : "")}>
            {lbl}
          </button>
        ))}
      </Seg>
      {view === "price" ? <PriceChart symbol={symbol} />
        : <div className="card !p-0 overflow-visible" data-role="stock-chart"><ProChart symbol={symbol} theme={theme === "light" ? "light" : "dark"} preset="stock" /></div>}
    </div>
  );
}
