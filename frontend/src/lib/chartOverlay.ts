/* طبقةُ الرسم فوق الشموع — تُرسم على لوحة الرسم نفسِها (‏D736 · المالك 2026-11-15: «سلاسةٌ ودقّةٌ وثباتٌ كتريدنق فيو»).

   كانت مستوياتُ D7M ووسومُها وخطوطُ الرسم اليدويّ عناصرَ صفحةٍ (‏DOM · SVG) يُعاد وضعُها بعد كلّ سحبٍ وتكبير — فتتأخّر عن
   الشموع إطاراً أو إطارَين وترتجف. هنا «عنصرٌ أوّليّ» تستدعيه المكتبةُ في دورة رسمها: المستوياتُ ووسومُها، وخطوطُ الاتجاه
   والقنوات، ومساراتُ الفرشاة، ونصوصُ المناطق، ووسومُ المحور المؤطَّرة (‏D713: إطارٌ بلون الخطّ لا كتلةٌ مملوءة) — كلُّها
   تتحرّك مع الشموع في الإطار نفسِه. والإحداثيُّ الأفقيّ «منطقيّ» (رقمُ الشمعة وكسرُها) فيمتدّ الخطُّ يمينَ آخر شمعة. */
import type { ISeriesApi, ISeriesPrimitive, SeriesAttachedParameter, SeriesType, Time, IChartApi, Logical } from "lightweight-charts";
import type { CanvasRenderingTarget2D } from "fancy-canvas";
import { axisLabel, fmtPrice, tickLabel, tickRank } from "./chartData";

export type Level = {
  price: number; color: string; text?: string; width?: number; dash?: number[];
  rank?: number;            // الأصغرُ أَولى بالوسم حين تتزاحم
  tag?: boolean;            // وسمٌ مؤطَّر على محور الأسعار
  bold?: boolean; line?: boolean;
  /* ‏D756 (المالك 2026-11-16): «أرقامُ المستويات أمام آخر شمعة كتريدنق فيو — لا في عمود الأسعار — فوق الخطّ أو عليه أو تحته، وبحوافّ واضحة» */
  label?: string; lx?: number; lpos?: "above" | "on" | "below"; lcolor?: string;
  /* ‏D799 (المالك 2026-11-24): «المستوياتُ ليست ثابتةً أمام الشموع — تلحقني إذا لففتُ الشارت»: موضعُ بدايتها (رقمُ شمعةٍ منطقيّ) — يُرسم الخطُّ منه
     إلى اليمين لا على عرض اللوحة، ورقمُه أمام آخر شمعةٍ وحدَها: إن خرجت من المشهد لم يُلصَق الرقمُ بحافّته */
  x0?: number;
  /* ‏D998 (المالك 2026-12-09: «التسميةُ مثل تريدنق فيو — على اليمين أو الوسط أو اليسار، أعلى الخطّ أو أسفله»): خطوطُ المستخدم (تنبيهٌ · خطٌّ أفقيّ)
     يُرسم اسمُها بمحاذاته على عرض اللوحة، لا في عمود أرقام المستويات */
  ua?: "right" | "center" | "left";
};
export type Segment = { x1: number; y1: number; x2: number; y2: number; color: string; width?: number; dash?: number[]; extend?: boolean };
export type Path = { pts: { x: number; y: number }[]; color: string; width?: number };
export type Note = { x: number; y: number; text: string; color: string };
/* ‏D854: أيقونةُ حدثٍ في الحافّة السفلى للرسم — دائرةٌ بلونها وحرفٌ بلون الخلفية (‏S · D · E)، على شمعته المنطقيّة */
/* ‏D866: حرفُ أيقونة الحدث لاتينيٌّ صريح — خطوطُ النظام بلا تذييل */
const BADGE_FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
export type Badge = { x: number; text: string; color: string; tip?: string; items?: unknown[] };   // ‏D865: ‏items أحداثُها لبطاقة الضغط
export type Band = { p1: number; p2: number; color: string; x0?: number };       // تظليلٌ بين سعرين على عرض اللوحة (مناطقُ D7M · D744)
/* ‏D995 (المالك 2026-12-09: «أضع مربّعاً نصّياً على الشارت أكتب فيه ملاحظاتي أو فكرتي»): ملاحظةٌ مثبَّتةٌ بشمعتها وسعرها — نقطةٌ عند مرساها
   وبطاقةٌ بنصّها تتحرّك مع الشموع في إطار الرسم نفسِه، والضغطُ عليها يفتحها للتعديل (‏cardAt) */
export type Card = { id: string; x: number; y: number; text: string; color: string; bg: string; ink: string };

/** خلفيةٌ بين مستويين في لوحة مؤشّر — ‏fill(h0, h1) في سكربت تريدنق فيو (‏Stoch RSI بين 80 و20 · D741). */
export class BandFill implements ISeriesPrimitive<Time> {
  private s: ISeriesApi<SeriesType> | null = null;
  constructor(private hi: number, private lo: number, private color: string) {}
  attached(p: SeriesAttachedParameter<Time>) { this.s = p.series; }
  detached() { this.s = null; }
  paneViews() {
    return [{ zOrder: () => "bottom" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => t.useMediaCoordinateSpace(({ context: c, mediaSize }) => {
      const a = this.s?.priceToCoordinate(this.hi), b = this.s?.priceToCoordinate(this.lo);
      if (a == null || b == null) return;
      c.fillStyle = this.color;
      c.fillRect(0, Math.min(a as number, b as number), mediaSize.width, Math.abs((b as number) - (a as number)));
    }) }) }];
  }
}

/* ══ ‏D1199: تاريخُ الشموع تحت الشموع ══ (المالك 2026-12-27: «مؤشّرُ التاريخ وجدتُه أسفلَ جميع المؤشّرات وعندما تضيق الشاشةُ لا أراه —
   خلِّه مكرّراً بالأسفل كما هو الآن، وأضف واحداً آخر للشارت الرئيسيّ للشموع»). المكتبةُ لا تعرف إلا محورَ زمنٍ واحداً تحت اللوحات كلِّها،
   فيُرسم هنا سطرٌ ثانٍ في ذيل لوحة الشموع بالعلامات والصيغة نفسِها، ومعه وسمُ خطّ التقاطع — ولا يظهر إلا وتحت الشموع لوحةُ مؤشّر. */
export const STRIP_H = 20;
const STRIP_GAP = 62;                 // أقلُّ ما بين علامتين بالبكسل
export class TimeStrip implements ISeriesPrimitive<Time> {
  private chart: IChartApi | null = null;
  private req: (() => void) | null = null;
  private ranks: { of: any[]; r: Uint8Array } = { of: [], r: new Uint8Array(0) };
  private marks: { of: any[]; d: number; at: number[] } = { of: [], d: 0, at: [] };
  private cross: { i: number; t: any } | null = null;
  on = false;
  times: any[] = [];
  look = { font: "sans-serif", bg: "", ink: "", line: "", labBg: "", labInk: "" };
  shown: string[] = [];               // للحارس: ما كُتب فعلاً
  attached(p: SeriesAttachedParameter<Time>) { this.chart = p.chart as IChartApi; this.req = p.requestUpdate; }
  detached() { this.chart = null; this.req = null; }
  point(i: number | null, t: any) {
    const nx = this.on && i != null && t !== undefined ? { i, t } : null;
    if (nx?.i === this.cross?.i && nx?.t === this.cross?.t) return;
    this.cross = nx; this.req?.();
  }
  /** علاماتٌ ثابتةٌ على شموعها — الأعلى رتبةً أوّلاً، ولا تقفز مع التمرير. */
  private place(d: number): number[] {
    const T = this.times, n = T.length;
    if (this.ranks.of !== T) {
      const r = new Uint8Array(n);
      for (let i = 0; i < n; i++) r[i] = tickRank(T[i - 1], T[i]);
      this.ranks = { of: T, r };
    }
    if (this.marks.of === T && this.marks.d === d) return this.marks.at;
    const taken = new Uint8Array(n), at: number[] = [];
    for (let k = 0; k <= 4; k++) for (let i = 0; i < n; i++) {
      if (this.ranks.r[i] !== k || taken[i]) continue;
      at.push(i);
      taken.fill(1, Math.max(0, i - d + 1), Math.min(n, i + d));
    }
    this.marks = { of: T, d, at };
    return at;
  }
  paneViews() {
    return [{ zOrder: () => "top" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => t.useMediaCoordinateSpace(({ context: c, mediaSize: { width: w, height: h } }) => {
      this.shown = [];
      const chart = this.chart, n = this.times.length;
      if (!this.on || !chart || !n || h < STRIP_H * 3) return;
      const ts = chart.timeScale(), y = h - STRIP_H, L = this.look;
      c.save();
      c.direction = "ltr"; c.textAlign = "center"; c.textBaseline = "middle";
      c.fillStyle = L.bg; c.fillRect(0, y, w, STRIP_H);
      c.fillStyle = L.line; c.fillRect(0, y, w, 1);
      c.fillStyle = L.ink;
      for (const i of this.place(Math.max(1, Math.ceil(STRIP_GAP / Math.max(0.01, ts.options().barSpacing))))) {
        const x = ts.logicalToCoordinate(i as any) as number | null;
        if (x == null || x < 20 || x > w - 20) continue;
        const k = this.ranks.r[i], s = tickLabel(this.times[i], k);
        c.font = `${k <= 1 ? 700 : 400} 11px ${L.font}`;
        c.fillText(s, x, y + STRIP_H / 2 + 0.5);
        this.shown.push(s);
      }
      const x = this.cross ? ts.logicalToCoordinate(this.cross.i as any) as number | null : null;
      if (this.cross && x != null) {
        const s = axisLabel(this.cross.t);
        c.font = `400 11px ${L.font}`;
        const bw = c.measureText(s).width + 14, bx = Math.max(0, Math.min(w - bw, x - bw / 2));
        c.fillStyle = L.labBg; c.fillRect(bx, y, bw, STRIP_H);
        c.fillStyle = L.labInk; c.fillText(s, bx + bw / 2, y + STRIP_H / 2 + 0.5);
        this.shown.push(s);
      }
      c.restore();
    }) }) }];
  }
}

const LEGEND_W = 340;      // عرضُ وسيلة الإيضاح أعلى يسار الرسم (‏O H L C · D7M) — الأرقامُ لا تُكتب تحتها

export class ChartOverlay implements ISeriesPrimitive<Time> {
  private chart: IChartApi | null = null;
  private series: ISeriesApi<SeriesType> | null = null;
  private req: (() => void) | null = null;
  levels: Level[] = [];
  segments: Segment[] = [];
  paths: Path[] = [];
  notes: Note[] = [];
  bands: Band[] = [];
  badges: Badge[] = [];
  cards: Card[] = [];
  private cardRects: { id: string; x: number; y: number; w: number; h: number }[] = [];
  font = "sans-serif";
  bg = "#ffffff";
  textTop = 12;             // أسماءُ المستويات لا تُكتب فوق هذا الحدّ — مكانُ وسيلة الإيضاح
  /* ‏D799: مِهمازُ الرقم المُزاح (خطٌّ منقّط يصله بخطّه) — قال المالك عن الجوال: «إذا صغّرتُ أو كبّرتُ تظهر نقاطٌ متّصلةٌ بالأرقام». فعلى الشاشة
     الضيّقة لا مِهماز: الرقمُ على خطّه أو فوقه أو تحته، وإلّا لم يُكتب */
  leaders = true;

  attached(p: SeriesAttachedParameter<Time>) { this.chart = p.chart as IChartApi; this.series = p.series; this.req = p.requestUpdate; }
  detached() { this.chart = this.series = this.req = null; }
  set(part: Partial<Pick<ChartOverlay, "levels" | "segments" | "paths" | "notes" | "bands" | "badges" | "cards" | "font" | "bg" | "textTop" | "leaders">>) {
    Object.assign(this, part);
    this.req?.();
  }

  /* المكتبةُ لا تقبل رقمَ شمعةٍ كسرياً (تعيد صفراً فيُرسم الخطُّ على حافّة الرسم) — فيُحسب موضعُ الشمعة الصحيحة ويُضاف كسرُها بعرض الشمعة */
  private px(x: number): number | null {
    const ts = this.chart?.timeScale();
    if (!ts || !isFinite(x)) return null;
    const k = Math.floor(x), c = ts.logicalToCoordinate(k as Logical);
    return c == null ? null : (c as number) + (x - k) * ts.options().barSpacing;
  }
  private py(p: number): number | null {
    const c = this.series?.priceToCoordinate(p);
    return c == null ? null : (c as number);
  }

  paneViews() {
    return [{ zOrder: () => "normal" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => this.drawPane(t) }) },
            /* ‏D854: الأيقوناتُ فوق كلّ شيء (فوق أعمدة الحجم) — وإلّا بهتت تحتها */
            /* ‏D995: بطاقاتُ الملاحظات طبقةٌ مستقلّةٌ فوق الرسم — والأيقوناتُ بعدها فوق كلّ شيء كما كانت */
            { zOrder: () => "top" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => this.drawCards(t) }) },
            { zOrder: () => "top" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => this.drawBadges(t) }) }];
  }

  /* ‏D995: بطاقاتُ الملاحظات — النصُّ يُلفّ على عرضٍ أقصى، والبطاقةُ يمينَ مرساها ما اتّسع وإلّا يسارَه، وتُحفظ مستطيلاتُها للضغط */
  private drawCards(target: CanvasRenderingTarget2D) {
    target.useMediaCoordinateSpace(({ context: ctx, mediaSize }) => {
      const W = mediaSize.width, H = mediaSize.height, rects: typeof this.cardRects = [];
      ctx.save();
      ctx.font = `600 12px ${this.font}`;
      ctx.textBaseline = "top";
      const maxW = 190, pad = 7, LH = 16;
      for (const c of this.cards) {
        const ax = this.px(c.x), ay = this.py(c.y);
        if (ax == null || ay == null || ax < -40 || ax > W + 40 || ay < -40 || ay > H + 40) continue;
        const words = (c.text || "…").split(/\s+/), lines: string[] = [];
        let cur = "";
        for (const w of words) {
          const t = cur ? `${cur} ${w}` : w;
          if (ctx.measureText(t).width > maxW - pad * 2 && cur) { lines.push(cur); cur = w; } else cur = t;
          if (lines.length >= 5) break;
        }
        if (cur && lines.length < 6) lines.push(cur);
        const tw = Math.min(maxW, Math.max(40, ...lines.map(l => ctx.measureText(l).width + pad * 2)));
        const th = lines.length * LH + pad * 2 - 2;
        let bx = ax + 8, by = ay - th - 6;
        if (bx + tw > W - 4) bx = ax - 8 - tw;
        if (by < 4) by = ay + 6;
        ctx.beginPath(); ctx.arc(ax, ay, 3.5, 0, Math.PI * 2); ctx.fillStyle = c.color; ctx.fill();
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx + (bx > ax ? 0 : tw), by + (by < ay ? th : 0)); ctx.strokeStyle = c.color; ctx.lineWidth = 1; ctx.stroke();
        ctx.beginPath();
        const r = 7;
        ctx.moveTo(bx + r, by); ctx.arcTo(bx + tw, by, bx + tw, by + th, r); ctx.arcTo(bx + tw, by + th, bx, by + th, r);
        ctx.arcTo(bx, by + th, bx, by, r); ctx.arcTo(bx, by, bx + tw, by, r); ctx.closePath();
        ctx.fillStyle = c.bg; ctx.fill(); ctx.strokeStyle = c.color; ctx.lineWidth = 1.2; ctx.stroke();
        ctx.fillStyle = c.ink; ctx.textAlign = "right"; (ctx as any).direction = "rtl";
        lines.forEach((l, i) => ctx.fillText(l, bx + tw - pad, by + pad + i * LH));
        rects.push({ id: c.id, x: bx, y: by, w: tw, h: th });
      }
      this.cardRects = rects;
      ctx.restore();
    });
  }
  /** سمةُ تشخيص: مستطيلاتُ البطاقات كما رُسمت — يقرؤها الحارسُ فيضغط على البطاقة نفسِها */
  cardBoxes() { return this.cardRects.map(r => ({ id: r.id, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h) })); }
  cardAt(mx: number, my: number): string | null {
    for (let i = this.cardRects.length - 1; i >= 0; i--) {
      const r = this.cardRects[i];
      if (mx >= r.x - 3 && mx <= r.x + r.w + 3 && my >= r.y - 3 && my <= r.y + r.h + 3) return r.id;
    }
    return null;
  }
  priceAxisPaneViews() {
    return [{ zOrder: () => "normal" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => this.drawAxis(t) }) }];
  }

  private drawPane(target: CanvasRenderingTarget2D) {
    target.useMediaCoordinateSpace(({ context: ctx, mediaSize }) => {
      const W = mediaSize.width, H = mediaSize.height;
      ctx.save();
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      for (const z of this.bands) {
        const a = this.py(z.p1), b = this.py(z.p2);
        if (a == null || b == null) continue;
        const x0 = z.x0 != null ? this.px(z.x0) : 0;
        if (x0 == null || x0 >= W) continue;                               // ‏D799: بدايتُها يمينَ المشهد ⇒ لا تُرسم
        ctx.fillStyle = z.color;
        ctx.fillRect(Math.max(0, x0), Math.min(a, b), W - Math.max(0, x0), Math.max(1, Math.abs(b - a)));
      }
      // ١ المستويات: خطٌّ على عرض اللوحة
      for (const l of this.levels) {
        if (l.line === false) continue;
        const y = this.py(l.price);
        if (y == null || y < -2 || y > H + 2) continue;
        ctx.beginPath();
        ctx.strokeStyle = l.color; ctx.lineWidth = l.width ?? 1; ctx.setLineDash(l.dash ?? []);
        const yy = Math.round(y) + 0.5;
        const x0 = l.x0 != null ? this.px(l.x0) : 0;
        if (x0 == null || x0 >= W) continue;                                // ‏D799: الخطُّ يبدأ من موجته — لا يلحق المشهد
        ctx.moveTo(Math.max(0, x0), yy); ctx.lineTo(W, yy); ctx.stroke();
      }
      ctx.setLineDash([]);
      // ٢ القطع: خطوطُ الاتجاه والقنوات والرسمُ اليدويّ
      for (const s of this.segments) {
        const x1 = this.px(s.x1), x2 = this.px(s.x2), y1 = this.py(s.y1), y2 = this.py(s.y2);
        if (x1 == null || x2 == null || y1 == null || y2 == null) continue;
        let ex = x2, ey = y2;
        if (s.extend && x2 !== x1) { const k = (y2 - y1) / (x2 - x1); ex = W; ey = y2 + k * (W - x2); }
        ctx.beginPath();
        ctx.strokeStyle = s.color; ctx.lineWidth = s.width ?? 1.5; ctx.setLineDash(s.dash ?? []);
        ctx.moveTo(x1, y1); ctx.lineTo(ex, ey); ctx.stroke();
      }
      ctx.setLineDash([]);
      // ٣ مساراتُ الفرشاة
      for (const p of this.paths) {
        let started = false;
        ctx.beginPath();
        ctx.strokeStyle = p.color; ctx.lineWidth = p.width ?? 2;
        for (const q of p.pts) {
          const x = this.px(q.x), y = this.py(q.y);
          if (x == null || y == null) continue;
          if (started) ctx.lineTo(x, y); else { ctx.moveTo(x, y); started = true; }
        }
        if (started) ctx.stroke();
      }
      // ٤ النصوص: اسمُ المستوى على يسار الرسم (كتريدنق فيو)، ونصوصُ المناطق — ولا يتراكب نصّان
      ctx.textBaseline = "alphabetic";
      const placed: number[] = [];
      ctx.font = `600 10px ${this.font}`;
      ctx.textAlign = "left";
      for (const l of [...this.levels].filter(x => x.text).sort((a, b) => (a.rank ?? 9) - (b.rank ?? 9))) {
        const y = this.py(l.price);
        if (y == null || y < this.textTop || y > H - 4 || placed.some(o => Math.abs(o - y) < 12)) continue;
        placed.push(y);
        ctx.fillStyle = l.color;
        ctx.fillText(l.text as string, 8, y - 4);
      }
      // ٤ب أرقامُ المستويات أمام آخر شمعة (‏D761 · D772): السعرُ وحدَه بلون خطّه، على خطّه هو لا غيره — كتريدنق فيو.
      // ‏D783 (المالك 2026-11-21): «الأرقامُ واحدٌ يمينٌ والثاني يسار — ما هي في صفٍّ واحد. خلِّها في صفٍّ واحد بدون أن تتداخل، بشكلٍ احترافيّ»:
      // كان الرقمُ المزاحمُ يُزاح أفقياً إلى يمين جاره (‏D772) فتتفرّق الأرقامُ أعمدةً. فالآن عمودٌ واحدٌ للأرقام كلِّها، والرقمُ يلامس خطَّه هو:
      // في موضعه المختار (فوق · على · تحت) فإن زاحم جاراً ففي أحد البديلين؛ فإن ضاقت الثلاثةُ في عنقودٍ متلاصقٍ نزل إلى أقرب صفٍّ خالٍ في العمود
      // نفسِه (ثلاثةُ صفوفٍ على الأكثر) يصله بخطّه مِهمازٌ منقّطٌ بلونه. ولا فُسحةَ تقطع خطّاً، ولا يركب رقمٌ رقماً، ولا رقمَ تحت وسيلة الإيضاح.
      ctx.font = `700 10.5px ${this.font}`;
      ctx.textBaseline = "middle";
      const LH = 12;
      const labs: { l: Level; y: number; x: number; w: number }[] = [];
      for (const l of this.levels) {
        if (!l.label) continue;
        if (l.ua) {                                                          // ‏D998: اسمُ خطّ المستخدم بمحاذاته
          const y = this.py(l.price);
          if (y == null || y < 2 || y > H - 4) continue;
          const xx = l.ua === "left" ? 8 : l.ua === "center" ? W / 2 : W - 8;
          const yy = l.lpos === "below" ? y + 2 + LH / 2 : l.lpos === "on" ? y : y - LH / 2 - 2;
          ctx.textAlign = l.ua === "left" ? "left" : l.ua === "center" ? "center" : "right";   // «على الخطّ» يتوسّطه بلا فُسحةٍ تقطعه (‏D772)
          ctx.fillStyle = l.lcolor || l.color;
          ctx.fillText(l.label, xx, yy + 0.5);
          continue;
        }
        const y = this.py(l.price), x = l.lx != null ? this.px(l.lx) : null;
        if (y == null || x == null || y < 2 || y > H - 4) continue;
        if (l.x0 != null && (x > W - 8 || x < 0)) continue;              // ‏D799: آخرُ شمعةٍ خارج المشهد ⇒ لا رقمَ مُلصَقٌ بالحافّة
        labs.push({ l, y, x, w: ctx.measureText(l.label as string).width + 4 });
      }
      if (labs.length) {
        const wMax = Math.max(...labs.map(o => o.w));
        const col = Math.round(Math.min(Math.max(Math.min(...labs.map(o => o.x)), 4), W - wMax - 4));
        const used: [number, number][] = [];
        const free = (t: number) => t >= 0 && t + LH <= H && !(t < this.textTop && col < LEGEND_W) && !used.some(([a, b]) => t < b + 1 && t + LH > a - 1);
        labs.sort((a, b) => a.y - b.y || (a.l.rank ?? 9) - (b.l.rank ?? 9));
        for (const o of labs) {
          if (o.y < this.textTop && col < LEGEND_W) continue;                  // خطٌّ تحت وسيلة الإيضاح: لا رقمَ يُحشر تحتها
          const at = (q: string) => Math.round(q === "above" ? o.y - LH - 1 : q === "below" ? o.y + 2 : o.y - LH / 2);
          const pref = o.l.lpos || "above";
          let top: number | null = null, lead = false;
          for (const q of [pref, ...["above", "below", "on"].filter(z => z !== pref)]) if (free(at(q))) { top = at(q); break; }
          for (let k = 1; top == null && this.leaders && k <= 3; k++) {
            for (const t of [at("below") + k * (LH + 1), at("above") - k * (LH + 1)]) if (free(t)) { top = t; lead = true; break; }
          }
          if (top == null) continue;
          used.push([top, top + LH]);
          const c = o.l.lcolor || o.l.color;
          if (lead) {
            ctx.strokeStyle = c; ctx.lineWidth = 1; ctx.setLineDash([2, 2]);
            ctx.beginPath(); ctx.moveTo(col - 4, o.y); ctx.lineTo(col - 4, top + LH / 2); ctx.lineTo(col, top + LH / 2); ctx.stroke();
            ctx.setLineDash([]);
          }
          ctx.fillStyle = c;
          ctx.textAlign = "left";
          ctx.fillText(o.l.label as string, col + 2, top + LH / 2 + 0.5);
        }
      }
      ctx.textBaseline = "alphabetic";
      const placedN: { x: number; y: number }[] = [];
      ctx.font = `700 10.5px ${this.font}`;
      ctx.textAlign = "center";
      for (const n of this.notes) {
        const x = this.px(n.x), y = this.py(n.y);
        if (x == null || y == null || y < 10 || y > H - 4 || placedN.some(o => Math.abs(o.y - y) < 14 && Math.abs(o.x - x) < 90)) continue;
        placedN.push({ x, y });
        ctx.fillStyle = n.color;
        ctx.fillText(n.text, Math.min(Math.max(x, 40), W - 40), y + 3.5);
      }
      ctx.restore();
    });
  }

  /* ٥ ‏D854: أيقوناتُ أحداث الشركة — صفٌّ مستقلٌّ على الحافّة السفلى، لا على الشموع */
  private drawBadges(target: CanvasRenderingTarget2D) {
    target.useMediaCoordinateSpace(({ context: ctx, mediaSize }) => {
      const W = mediaSize.width, H = mediaSize.height;
      ctx.save();
      if (this.badges.length) {
        const R = 8, y = H - R - 4;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        for (const b of this.badges) {
          const x = this.px(b.x);
          if (x == null || x < R || x > W - R) continue;
          // ‏D864 (المالك 2026-12-01: «اجعل الدائرةَ غيرَ ممتلئة اللون داخليّاً»): حدٌّ ملوّنٌ وحرفٌ بلونه كتريدنق فيو — وداخلُها أرضيةُ
          // الرسم لا لونُ الحدث، فلا تعبرها الشبكةُ ولا الشموع
          ctx.beginPath(); ctx.arc(x, y, R, 0, Math.PI * 2);
          ctx.fillStyle = this.bg; ctx.fill();
          ctx.lineWidth = 1.6; ctx.strokeStyle = b.color; ctx.stroke();
          // ‏D866 (المالك 2026-12-01: «الحرفُ وحوله دائرة، والحرفُ والدائرةُ بلونٍ واحد — لونِ حالة الأيقونة»): الحرفُ بخطٍّ لاتينيٍّ صريحٍ
          // كتريدنق فيو لا بخطّ النصّ العربيّ (كان ‏E وD بحروفٍ مذيَّلةٍ صغيرةٍ تبدو غيرَ الدائرة)، وبلون الدائرة نفسِه
          ctx.fillStyle = b.color;
          ctx.font = `700 ${b.text.length > 1 ? 8 : 10.5}px ${BADGE_FONT}`;
          ctx.fillText(b.text, x, y + 0.5);
        }
      }
      ctx.restore();
    });
  }

  /** ‏D854: الأيقونةُ تحت المؤشّر (لتلميحها) — أو لا شيء */
  /** ‏D865 (المالك 2026-12-01: «الضغطُ على الأيقونة يُخرج قائمةً بالتفاصيل — ولو كانت عدّةُ أيقوناتٍ متجاورة فالضغطُ على واحدةٍ منها يُظهرها كلَّها
   *  مثل تريدنق فيو»): الأيقونةُ تحت الإصبع وجاراتُها المتلاصقة — كلُّ أيقونةٍ بينها وبين التالية أقلُّ من قطرٍ وثماني نقاط */
  badgeCluster(mx: number, my: number, H: number): Badge[] {
    const hit = this.badgeAt(mx, my, H);
    if (!hit) return [];
    const gap = 2 * 8 + 8;
    const xs = this.badges.map(b => ({ b, x: this.px(b.x) })).filter((o): o is { b: Badge; x: number } => o.x != null).sort((a, c) => a.x - c.x);
    const i = xs.findIndex(o => o.b === hit);
    if (i < 0) return [hit];
    let lo = i, hi = i;
    while (lo > 0 && xs[lo].x - xs[lo - 1].x <= gap) lo--;
    while (hi < xs.length - 1 && xs[hi + 1].x - xs[hi].x <= gap) hi++;
    return xs.slice(lo, hi + 1).map(o => o.b);
  }

  badgeAt(mx: number, my: number, H: number): Badge | null {
    const R = 8, y = H - R - 4;
    if (Math.abs(my - y) > R + 3) return null;
    for (const b of this.badges) { const x = this.px(b.x); if (x != null && Math.abs(mx - x) <= R + 2) return b; }
    return null;
  }

  private drawAxis(target: CanvasRenderingTarget2D) {
    target.useMediaCoordinateSpace(({ context: ctx, mediaSize }) => {
      const W = mediaSize.width, H = mediaSize.height;
      const placed: number[] = [];
      ctx.save();
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      for (const l of [...this.levels].filter(x => x.tag).sort((a, b) => (a.rank ?? 9) - (b.rank ?? 9))) {
        const y = this.py(l.price);
        if (y == null || y < 9 || y > H - 9 || placed.some(o => Math.abs(o - y) < 17)) continue;
        placed.push(y);
        const h = 17, w = Math.max(40, W - 5), x = 2, top = Math.round(y - h / 2) + 0.5;
        ctx.beginPath();
        if (typeof (ctx as any).roundRect === "function") (ctx as any).roundRect(x + 0.5, top, w, h, 4); else ctx.rect(x + 0.5, top, w, h);
        ctx.fillStyle = this.bg; ctx.fillRect(x, top - 2.5, w + 1, h + 5); ctx.fill();
        ctx.strokeStyle = l.color; ctx.lineWidth = l.bold ? 1.6 : 1; ctx.stroke();
        ctx.fillStyle = l.color;
        ctx.font = `${l.bold ? 800 : 600} 11px ${this.font}`;
        ctx.fillText(fmtPrice(l.price), x + 0.5 + w / 2, top + h / 2 + 0.5);
      }
      ctx.restore();
    });
  }
}
