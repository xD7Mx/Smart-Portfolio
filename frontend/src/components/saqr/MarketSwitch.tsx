/* ══ مبدّلُ سوق صقر ══ (‏D764 بأمر المالك 2026-11-18)
   «نخلّي صقر للسوق السعوديّ وللسوق الأمريكيّ — ولكلٍّ منهما استراتيجيتُه». فمبدّلٌ واحدٌ أعلى المحفظة ولوحةِ صقر، يُحفظ اختيارُه. ‏D1150: بمبدّل التطبيق كما في الحوكمة. */
import type { Market } from "./saqr";
import DuoSwitch from "../common/DuoSwitch";

const SIDES = [["us", "الأمريكي"], ["sa", "السعودي"]] as const;

export default function MarketSwitch({ value, onChange }: { value: Market; onChange: (m: Market) => void }) {
  return <DuoSwitch value={value} sides={SIDES} onChange={onChange} label="سوق صقر" role="sq-market" attr="market" />;
}
