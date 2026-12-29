import React from "react";
import Seg from "../common/Seg";
import PriceChart from "./PriceChart";
import ProChart from "../chart/ProChart";
import { useAppStore } from "../../store/appStore";

/* ‏D607: بأمر المالك — حركةُ السعر والرسمُ البيانيّ في مكانٍ واحدٍ بمفتاح، اختصاراً للمسافة.
   ‏(ملاحظةُ المالك 2026-10-09): «الرسمُ البيانيّ بجانب حركة السعر في كلّ مكانٍ تُفتح فيه صفحةُ السهم» — فصار مكوّناً
   واحداً تستعمله صفحةُ الشركة في المحفظة وصفحةُ السهم خارجها. والرسمُ هنا رسمٌ فقط بإطاراتٍ كتريدنق فيو.
   ‏D739: الرسمُ هو الاحترافيُّ نفسُه الذي في غرفة التداول (‏chart/ProChart) — محرّكٌ واحدٌ للرسم في التطبيق كلّه.
   ‏D1212 (المالك 2026-12-29): «خلي حركة السعر هي الافتراضي في العرض» — فكلُّ شركةٍ تُفتح عليها، ولا يُذكر اختيارٌ سابق. */
export default function PriceOrChart({ symbol }: { symbol: string }) {
  const theme = useAppStore(s => s.theme);
  const [view, setView] = React.useState<"price" | "chart">("price");
  React.useEffect(() => setView("price"), [symbol]);
  return (
    <div className="space-y-2">
      <Seg className="seg inline-flex seg-o">
        {([["price", "حركة السعر"], ["chart", "الرسم البياني"]] as const).map(([id, lbl]) => (
          <button key={id} type="button" onClick={() => setView(id)} aria-pressed={view === id}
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
