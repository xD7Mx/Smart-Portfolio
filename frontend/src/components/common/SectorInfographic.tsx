import React, { useState } from "react";

/* ══ ‏D1188 توزيعُ القطاعات ══ (المالك 2026-12-27: «أريد إعادة تصميمها بأسلوب التطبيق وبهويته»)
   كان مربّعاتٍ بسبعة ألوانٍ لا صلةَ لها بهويّة التطبيق، وأسماءُ الصغيرة منها مبتورة. فصار شريطاً واحداً بتدرّج الهويّة:
   أكبرُ القطاعات أعمقُها، والدرجةُ تخفّ مع الوزن، وتحته الأسماءُ كاملةً بنسبها بالترتيب نفسِه.
   ولمسُ قطاعٍ يُبقيه وحدَه بارزاً ويكتب قيمتَه. ولا لونَ دلالةٍ هنا: القطاعُ هويّةٌ لا ربحٌ ولا خسارة. */
export interface SectorSlice { name: string; value: number; pct: number }

export function buildSectorData(rows: { sector?: string | null; value: number }[]): SectorSlice[] {
  const map: Record<string, number> = {};
  rows.forEach(({ sector, value }) => {
    const s = sector || "غير مصنف";
    map[s] = (map[s] || 0) + (value || 0);
  });
  const total = Object.values(map).reduce((a, b) => a + b, 0);
  return Object.entries(map)
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value, pct: total ? (value / total) * 100 : 0 }))
    .sort((a, b) => b.value - a.value);
}

const fmt0 = (n: number) => (n ?? 0).toLocaleString("en-US", { maximumFractionDigits: 0 });

export default function SectorInfographic({ data }: { data: SectorSlice[] }) {
  const [pick, setPick] = useState<number | null>(null);
  if (!data.length) return null;
  const last = Math.max(1, data.length - 1);
  /* درجةُ القطاع من ترتيبه: ‏100 لأكبرها ثمّ تخفّ. وما بين ‎68 و‎74 لا يُقرأ عليه أبيضُ ولا أسود (‏4.2–4.4:1) فيُتخطّى،
     وما دونه في الفاتح نسبتُه بحبر المتن (‏data-ink). */
  const shade = (i: number) => { const p = Math.round(100 - (i / last) * 64); return p > 68 && p < 75 ? 68 : p; };
  const on = (i: number) => ({ "--p": `${shade(i)}%` }) as React.CSSProperties;
  const cell = (i: number) => ({ "data-sec": i, "data-off": pick !== null && pick !== i ? "1" : undefined });
  const press = (i: number) => setPick(p => (p === i ? null : i));
  return (
    <div className="dm-secs" data-pick={pick ?? undefined}>
      <div className="dm-secs-b" aria-hidden>
        {data.map((d, i) => <i key={d.name} {...cell(i)} onClick={() => press(i)} data-ink={shade(i) < 75 ? "1" : undefined} style={{ ...on(i), flexGrow: Math.max(d.pct, 1.2) }}>{d.pct >= 12 && <b>{`${d.pct.toFixed(0)}%`}</b>}</i>)}
      </div>
      <ul>
        {data.map((d, i) => (
          <li key={d.name}>
            <button type="button" aria-pressed={pick === i} onClick={() => press(i)} {...cell(i)}>
              <i style={on(i)} aria-hidden /><span>{d.name}{pick === i && <small dir="ltr">{fmt0(d.value)} ﷼</small>}</span><b dir="ltr">{d.pct.toFixed(1)}%</b>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
