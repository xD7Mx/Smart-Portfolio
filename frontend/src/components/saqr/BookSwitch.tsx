/* ══ ‏D1107 · ‏D1121 مبدّلُ محافظ صقر الأمريكيّ ══ (المالك 2026-12-23: «محفظةُ صقر مختلفةٌ عن حساب الوسيط، لا تدمجها») — محفظةُ صقر
   برأس مالها ثمّ حسابُ الوسيط برصيده، ومؤشّرُه ينزلق بين الاسمين. ‏D1142: ومحفظةُ التجارب خرجت من الواجهة بطلب المالك. */
import type { SaqrState, SaqrView } from "./saqr";

/** اسمُ الدفتر من ختمه — لا من البوّابة، فلا تُسمّى محفظةُ صقر أساسيّةً قبل أن تبدأ محفظةُ الأساسيّ. ‏D1133: ومتى بدأت فمحفظةُ صقر في مكانها باسمها (‏sim) */
export const accountName = (acct: SaqrState["acct"]) => (acct === "live" ? "الحساب الأساسي" : "محفظة صقر");

export default function BookSwitch({ value, views, acct, onChange }: { value: SaqrView; views: SaqrView[]; acct: SaqrState["acct"]; onChange: (b: SaqrView) => void }) {
  const name: Record<SaqrView, string> = { us: accountName(acct), broker: "حساب الوسيط" };
  return (
    <div className="su-books" role="tablist" aria-label="محافظ صقر الأمريكي" data-role="su-books" data-value={value} style={{ "--n": views.length, "--i": Math.max(0, views.indexOf(value)) } as any}>
      <i className="su-books-i" aria-hidden />
      {views.map(b => (
        <button key={b} type="button" role="tab" aria-selected={value === b} className={value === b ? "on" : ""} onClick={() => onChange(b)} data-book={b}>
          <span>{name[b]}</span>
        </button>
      ))}
    </div>
  );
}
