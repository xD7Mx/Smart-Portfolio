/* ══ ‏D1107 · ‏D1121 مبدّلُ محافظ صقر الأمريكيّ ══ (المالك 2026-12-23: «محفظةُ صقر مختلفةٌ عن حساب الوسيط، لا تدمجها») — محفظةُ صقر
   برأس مالها وحسابُ الوسيط برصيده، وبينهما مبدّلُ التطبيق (‏D1150). ‏D1142: ومحفظةُ التجارب خرجت من الواجهة بطلب المالك. */
import type { SaqrState, SaqrView } from "./saqr";
import DuoSwitch from "../common/DuoSwitch";

/** اسمُ الدفتر من ختمه — لا من البوّابة، فلا تُسمّى محفظةُ صقر أساسيّةً قبل أن تبدأ محفظةُ الأساسيّ. ‏D1133: ومتى بدأت فمحفظةُ صقر في مكانها باسمها (‏sim) */
export const accountName = (acct: SaqrState["acct"]) => (acct === "live" ? "الحساب الأساسي" : "محفظة صقر");

export default function BookSwitch({ value, acct, onChange }: { value: SaqrView; acct: SaqrState["acct"]; onChange: (b: SaqrView) => void }) {
  return <DuoSwitch value={value} sides={[["us", accountName(acct)], ["broker", "حساب الوسيط"]] as const} onChange={onChange} label="محفظة صقر وحساب الوسيط" role="su-books" attr="book" />;
}
