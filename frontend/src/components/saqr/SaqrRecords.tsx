/* ══ ‏D1259 «السجل والأرشيف» ══ (المالك 2026-12-30: «انقل السجل والأرشيف من صفحة الصفقات إلى صفحة الإعدادات بشكل مخفي نظيف حتى لا تتكدس الإعدادات»)
   سطرٌ واحدٌ مطويٌّ لهما في «الإعدادات»، ويُبدَّل بينهما داخله في إطارٍ يُمرَّر — في محفظة صقر وحساب الوسيط بالشكل نفسِه */
import { useState, type ReactNode } from "react";
import type { SaqrState } from "./saqr";
import { money, smoney } from "./saqr";
import SaqrLog from "./SaqrLog";
import { Archive } from "./SaqrPlans";
import Fold from "./SaqrFold";

export default function Records({ role, log, archive, name = "السجل" }: { role: string; log: ReactNode; archive?: ReactNode; name?: string }) {
  const [at, setAt] = useState<"log" | "arch">("log");
  return (
    <Fold title={archive ? "السجل والأرشيف" : name} role={role}>
      {archive && <div className="su-al-seg" role="tablist" aria-label="السجل والأرشيف" data-value={at}>
        <i aria-hidden />
        {([["log", name], ["arch", "الأرشيف"]] as const).map(([k, t]) => <button key={k} type="button" role="tab" aria-selected={at === k} className={at === k ? "on" : ""} onClick={() => setAt(k)} data-v={k}>{t}</button>)}
      </div>}
      <div className="su-rec" key={at} role={archive ? "tabpanel" : undefined} tabIndex={0} data-role={`${role}-in`} data-v={at}>{archive && at === "arch" ? archive : log}</div>
    </Fold>
  );
}

/** محفظةُ صقر: ما فعله صقرٌ بوقته، والمحافظُ والخططُ السابقةُ بنتائجها */
export function SaqrRecords({ s }: { s: SaqrState }) {
  const past = s.plans?.plans.past;
  return <Records role="su-records" log={s.log.length ? <SaqrLog log={s.log} /> : <p className="su-empty">لا توجد أحداث حالياً.</p>}
    archive={(s.runs?.length || past?.length) ? <Archive runs={s.runs} past={past} usd={money(s.ccy)} susd={smoney(s.ccy)} role="su-archive" /> : undefined} />;
}
