/* ══ RSI السادة — بمحرّك الترند ومكتشف التباعد ══ (‏D857 · المالك 2026-12-01)
   «أبغاك تضع الـRSI السادة — ليس مؤشّرَنا ولا ستوك RSI — إعدادُه الافتراضيّ 20، وتضيف عليه محرّكَ الترند حتى نكتشف الدايفرجنس من الرسم ومن
   الـRSI… كأقسام الأبحاث في البنوك، حتى تخرج لنا فرصٌ أنضج من صقر».

   ١ ‏RSI بمتوسّط وايلدر (دالّةُ ‏rsi نفسُها التي يقرؤها ستوك RSI) — الطولُ 20 افتراضاً، والحدودُ 70 · 50 · 30 كتريدنق فيو.
   ٢ محرّكُ ترندٍ على قيم RSI نفسِها — طريقةُ المحلّلين في خطوط ترند RSI: قمّتان محوريّتان هابطتان خطُّ مقاومة، وقاعان صاعدان خطُّ دعم،
     يمتدّ الخطُّ حتى يكسره RSI فيُعلَّم الكسر — وكسرُ ترند RSI كثيراً ما يسبق كسرَ ترند السعر. (جُرّب محرّكُ ‏autoTrend الذي يرسم خطوطَ
     الرسم فلم يُخرج خطّاً على RSI: يشترط ألّا تعبرَ شمعةٌ الخطَّ منذ أوّل محوره، وRSI مذبذبٌ بطبعه — قِيس على بياناتٍ مصطنعة: صفرُ خطوط.)
   ٣ التباعدُ كمؤشّر تريدنق فيو المدمج «RSI Divergence»: قممُ RSI وقيعانُه المحوريّة (يساراً ويميناً ‏pp شمعة)، بين 5 و60 شمعة:
       إيجابيٌّ منتظم: قاعُ RSI أعلى وقاعُ السعر أدنى · سلبيٌّ منتظم: قمّةُ RSI أدنى وقمّةُ السعر أعلى.
     ويتأكّد المحورُ بعد ‏pp شمعةً من الجانب الأيمن — فلا تباعدَ يُرسم قبل أن يكتمل (لا إعادةَ رسم). */
import { rsi, source, type SrcKey, type LineSt } from "./indicators";
import type { TLine } from "../components/analysis/d7m";

export type RsiCfg = {
  len: number; src: SrcKey; upper: number; middle: number; lower: number;
  color: string; width: number; style: LineSt; bandsOn: boolean; bgOn: boolean;
  trend: boolean; trendPP: number; div: boolean; divPP: number; divOnPrice: boolean;
};
export const RSI_DEFAULTS: RsiCfg = {
  len: 20, src: "close", upper: 70, middle: 50, lower: 30,
  color: "", width: 2, style: "solid", bandsOn: true, bgOn: true,
  trend: true, trendPP: 5, div: true, divPP: 5, divOnPrice: true,
};

export type Div = { kind: "bull" | "bear"; i1: number; i2: number; r1: number; r2: number; p1: number; p2: number };
type B = { open: number; high: number; low: number; close: number };

export function rsiSeries(bars: B[], cfg: RsiCfg): (number | null)[] {
  return rsi(source(bars, cfg.src), Math.max(2, cfg.len));
}

function pivot(r: (number | null)[], c: number, pp: number, high: boolean): boolean {
  const v = r[c];
  if (v == null || c - pp < 0 || c + pp >= r.length) return false;
  for (let k = c - pp; k <= c + pp; k++) {
    if (k === c) continue;
    const w = r[k];
    if (w == null) return false;
    if (high ? (k < c ? w > v : w >= v) : (k < c ? w < v : w <= v)) return false;
  }
  return true;
}

export type RsiBreak = { index: number; up: boolean };

/** خطوطُ ترند RSI: كلُّ قمّتين هابطتين (مقاومة) وكلُّ قاعين صاعدين (دعم) بين 5 و80 شمعة — يمتدّ الخطُّ حتى يكسره RSI؛ آخرُ ‏keep من كلٍّ */
export function rsiTrend(r: (number | null)[], pp: number, keep = 3): { lines: TLine[]; breaks: RsiBreak[] } {
  const n = r.length, hi: number[] = [], lo: number[] = [];
  for (let c = pp; c < n - pp; c++) { if (pivot(r, c, pp, true)) hi.push(c); if (pivot(r, c, pp, false)) lo.push(c); }
  const lines: TLine[] = [], breaks: RsiBreak[] = [];
  const run = (ps: number[], res: boolean) => {
    const got: { l: TLine; b: RsiBreak | null }[] = [];
    for (let k = 1; k < ps.length; k++) {
      const a = ps[k - 1], b = ps[k], ya = r[a] as number, yb = r[b] as number;
      if (b - a < 5 || b - a > 80 || (res ? yb >= ya : yb <= ya)) continue;
      const slope = (yb - ya) / (b - a);
      let end = n - 1, brk: RsiBreak | null = null;
      for (let t = b + 1; t < n; t++) {
        const v = r[t];
        if (v == null) continue;
        const at = ya + slope * (t - a);
        if (res ? v > at : v < at) { end = t; brk = { index: t, up: res }; break; }
      }
      got.push({ l: { x1: a, y1: ya, x2: end, y2: ya + slope * (end - a), major: !brk, up: !res }, b: brk });
    }
    got.slice(-keep).forEach(g => { lines.push(g.l); if (g.b) breaks.push(g.b); });
  };
  run(hi, true);
  run(lo, false);
  return { lines, breaks };
}

/** التباعدُ المنتظم بين السعر وRSI — كمؤشّر تريدنق فيو المدمج (‏lbL = lbR = pp · المدى 5–60 شمعة) */
export function rsiDivergences(bars: B[], r: (number | null)[], pp = 5, minGap = 5, maxGap = 60): Div[] {
  const out: Div[] = [];
  let lastLo = -1, lastHi = -1;
  for (let c = pp; c < r.length - pp; c++) {
    if (pivot(r, c, pp, false)) {
      if (lastLo >= 0 && c - lastLo >= minGap && c - lastLo <= maxGap) {
        const r1 = r[lastLo] as number, r2 = r[c] as number, p1 = bars[lastLo].low, p2 = bars[c].low;
        if (r2 > r1 && p2 < p1) out.push({ kind: "bull", i1: lastLo, i2: c, r1, r2, p1, p2 });
      }
      lastLo = c;
    }
    if (pivot(r, c, pp, true)) {
      if (lastHi >= 0 && c - lastHi >= minGap && c - lastHi <= maxGap) {
        const r1 = r[lastHi] as number, r2 = r[c] as number, p1 = bars[lastHi].high, p2 = bars[c].high;
        if (r2 < r1 && p2 > p1) out.push({ kind: "bear", i1: lastHi, i2: c, r1, r2, p1, p2 });
      }
      lastHi = c;
    }
  }
  return out;
}
