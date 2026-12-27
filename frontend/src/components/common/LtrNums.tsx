import React from "react";

/* ‏D1190: نصٌّ عربيٌّ يحمل رقماً بإشارة — «‎+1.20%‎» كانت تُرسم «‎%1.20+‎» لأنّ اتّجاه السطر يقلب الإشارةَ والنسبة.
   فكلُّ رقمٍ بإشارةٍ أو نسبةٍ يُعزل باتّجاهه، والنصُّ حوله كما هو. */
const NUM = /([+\-−]?\d[\d.,]*\s?%|[+\-−]\d[\d.,]*)/g;

export default function LtrNums({ text }: { text: string }) {
  return <>{String(text ?? "").split(NUM).map((p, i) => i % 2 ? <bdi key={i} dir="ltr" className="tabular-nums">{p}</bdi> : p)}</>;
}
