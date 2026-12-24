/* ══ ‏D1150 المبدّلُ بين جهتين ══ (المالك 2026-12-24: «اجعل التبديلَ بين السوق الأمريكي والسعودي سويتش، وداخل صقر بين محفظة صقر والوسيط سويتش آخر، بتصاميم تطبيقنا»
   — «مثل سويتش الحوكمة ما بين محفظتي والسوق»)
   مبدّلُ التطبيق نفسُه (‏.seg · ‏D202): اسمان متساويان، والمختارُ بحبر الهويّة على صبغتها — وصبغتُه هنا تنزلق بين الاسمين.
   وتُحفظ آخرُ جهةٍ عُرضت: تبديلُ السوق يبدّل اللوحةَ كلَّها، فتبدأ الصبغةُ في اللوحة الجديدة من حيث كانت وتنزلق — لا تقفز. */
import { useEffect, useState } from "react";

const LAST = new Map<string, number>();

export default function DuoSwitch<K extends string>({ value, sides, onChange, label, role, attr }: {
  value: K; sides: readonly (readonly [K, string])[]; onChange: (k: K) => void; label: string; role: string; attr: string;
}) {
  const at = Math.max(0, sides.findIndex(([k]) => k === value));
  const [pos, setPos] = useState(() => LAST.get(role) ?? at);
  useEffect(() => { LAST.set(role, at); const f = requestAnimationFrame(() => setPos(at)); return () => cancelAnimationFrame(f); }, [at, role]);
  return (
    <div className="seg duo" role="radiogroup" aria-label={label} data-role={role} data-value={value} style={{ "--i": pos } as any}>
      <i className="duo-i" aria-hidden />
      {sides.map(([k, t], i) => (
        <button key={k} type="button" role="radio" aria-checked={i === at} className={"seg-btn" + (i === at ? " on" : "")} onClick={() => i !== at && onChange(k)} {...{ [`data-${attr}`]: k }}>{t}</button>
      ))}
    </div>
  );
}
