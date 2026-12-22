/* ══ ‏D1107 مبدّلُ محفظتَي صقر الأمريكيّ ══ (المالك 2026-12-22: «سندخل بالحساب الأساسيّ… حافظ عليه من النزيف لأنّ المال حقيقيّ… وبإمكانك عملُ
   التجارب على محفظة صقر العادية») — يظهر متى وُجدت محفظةُ التجارب وحدها؛ ومؤشّرُه ينزلق بين الاسمين، و«محاكاة» ختمٌ لا يفارق اسمَها. */
import type { SaqrState } from "./saqr";

/** اسمُ المحفظة المربوطة من ختم دفترها — لا من البوّابة، فلا تُسمّى محفظةُ التجريبيّ أساسيّةً قبل أن تبدأ */
export const accountName = (acct: SaqrState["acct"]) => (acct === "live" ? "الحساب الأساسي" : "الحساب التجريبي");

export default function BookSwitch({ value, acct, onChange }: { value: "us" | "lab"; acct: SaqrState["acct"]; onChange: (b: "us" | "lab") => void }) {
  return (
    <div className="su-books" role="tablist" aria-label="محفظة صقر الأمريكي" data-role="su-books" data-value={value}>
      <i className="su-books-i" aria-hidden />
      {(["us", "lab"] as const).map(b => (
        <button key={b} type="button" role="tab" aria-selected={value === b} className={value === b ? "on" : ""} onClick={() => onChange(b)} data-book={b}>
          <span>{b === "us" ? accountName(acct) : "محفظة التجارب"}</span>{b === "lab" && <small className="su-sim" data-role="su-sim">محاكاة</small>}
        </button>
      ))}
    </div>
  );
}
