/* ══ أسطوانةُ الرموز في الرسم المكبَّر ══ (‏D981 — المالك 2026-12-08)
   «في وضع التكبير يمكن تغييرُ الشركة بالتحريك من الأسفل إلى الأعلى بطريقةٍ توضّح ما تحته وما أعلاه — مثل عدّاد التاريخ في الآيفون —
   فلا أضطرّ إلى الخروج من التكبير لأضغط الشركةَ التي تليها».
   ‏D986 (المالك 2026-12-09: «الأسطوانةُ وجدتُها ثابتة… وترتيبُ تريدنق فيو بالأسفل أجمل، ويكتفي بالرمز بجانب الشعار بدون الاسم لضيق المساحة»):
   كانت تمريراً أصليّاً (‏overflow + scroll-snap + قناع) — وسفاري الآيفون لا يحرّك عنصراً مقنَّعاً يُمرَّر بالإصبع، وفحصُنا كان يحرّكها برمجيّاً
   فلم يرَ ذلك. فصارت تتبع الإصبعَ نفسَه (‏Pointer Events و‏touch-action: none): السحبُ يدوّرها، والإفلاتُ يكمل بزخمه ثمّ يستقرّ على رمزٍ واحد
   في العدسة ويفتح رسمَه؛ والنقرُ على ظاهرٍ يدوّرها إليه؛ والأسهمُ وعجلةُ الفأرة كذلك. ووجهان:
     · عائمة (الحاسوب): ثلاثةُ أسطرٍ في زاوية الرسم.
     · كبسولة (‏dock — الجوال): الشعارُ والرمزُ وحدَهما في كبسولةٍ أسفلَ الشاشة كتريدنق فيو؛ السحبُ عليها عموديّاً يفتح الأسطوانةَ فوقها ويدوّرها
       مع الإصبع، والنقرُ يفتحها للتصفّح، والاختيارُ يطويها. */
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";

export type WheelItem = { s: string; label: string; sub?: string };
const IH = 32;                                   // ارتفاعُ السطر الواحد
/* الرمزُ السعوديُّ يأتي من القائمة بلا «.SR» ومن البحث بها — فيُقارن بلا لاحقته، وإلّا وقفت العدسةُ على غير المفتوح */
const key = (s: string) => s.replace(/\.SR$/i, "").toUpperCase();

/* ‏D1015 (المالك 2026-12-11: «حركةُ الضغط على الشركة والتمرير حتى في وضع عدم التكبير»): الكبسولةُ نفسُها في صفّ الجوال غيرِ المكبَّر —
   ونقطةُ حالة السوق شارةٌ على شعارها (‏badge)، وصفحةُ الشركة زرٌّ في الأسطوانة المفتوحة (‏onInfo) فلا يضيع ما كان للنقر على الشركة (‏D1004) */
export default function SymbolWheel({ items: list, current, currentLabel, onPick, dock = false, logo, badge, onInfo, infoLabel }:
  { items: WheelItem[]; current: string; currentLabel?: string; onPick: (s: string) => void; dock?: boolean; logo?: (s: string, size: number) => ReactNode;
    badge?: ReactNode; onInfo?: () => void; infoLabel?: string }) {
  // المفتوحُ من خارج القائمة (بحثٌ أو عقد) أوّلُها — فالعدسةُ عليه دائماً، والقائمةُ تحته
  const items = useMemo(() => (list.some(x => key(x.s) === key(current)) ? list : [{ s: current, label: currentLabel || current }, ...list]),
    [list, current, currentLabel]);
  const idx = Math.max(0, items.findIndex(x => key(x.s) === key(current)));
  const reduce = typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ROWS = dock ? 5 : 3, mid = Math.floor(ROWS / 2);

  const [off, setOff] = useState(idx * IH);        // موضعُ العدسة في القائمة (السطر × الارتفاع)
  const offRef = useRef(off);
  const [open, setOpen] = useState(!dock);
  const [drag, setDrag] = useState(false);
  const anim = useRef(0), pickT = useRef(0), closeT = useRef(0);
  const cur = useRef(current); cur.current = current;
  const itemsRef = useRef(items); itemsRef.current = items;
  const box = useRef<HTMLDivElement>(null);
  const setO = (v: number) => { offRef.current = v; setOff(v); };
  const max = (items.length - 1) * IH;
  const band = (v: number) => (v < 0 ? v * 0.35 : v > max ? max + (v - max) * 0.35 : v);   // مطّاطٌ عند الطرفين

  const animateTo = (target: number, done?: () => void) => {
    cancelAnimationFrame(anim.current);
    const from = offRef.current;
    if (reduce || Math.abs(target - from) < 0.5) { setO(target); done?.(); return; }
    const t0 = performance.now(), dur = Math.min(520, 180 + Math.abs(target - from) * 1.1);
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      setO(from + (target - from) * e);
      if (p < 1) anim.current = requestAnimationFrame(step); else done?.();
    };
    anim.current = requestAnimationFrame(step);
  };
  // الاستقرارُ على سطرٍ ثمّ فتحُ رسمه — بعد أن تهدأ الأسطوانة (لا رسمٌ لكلّ سطرٍ مرّ تحت الإصبع)
  const settle = (i: number) => {
    const its = itemsRef.current, j = Math.min(its.length - 1, Math.max(0, i));
    window.clearTimeout(pickT.current);
    animateTo(j * IH, () => {
      pickT.current = window.setTimeout(() => {
        const it = itemsRef.current[j];
        if (it && key(it.s) !== key(cur.current)) onPick(it.s);
        if (dock) { window.clearTimeout(closeT.current); closeT.current = window.setTimeout(() => setOpen(false), 380); }
      }, 90);
    });
  };
  // الرمزُ المفتوح من خارج الأسطوانة (القائمة · البحث) — تدور إليه
  useEffect(() => {
    if (drag) return;
    if (Math.round(offRef.current / IH) !== idx) animateTo(idx * IH);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx, items.length]);
  useEffect(() => () => { cancelAnimationFrame(anim.current); window.clearTimeout(pickT.current); window.clearTimeout(closeT.current); }, []);
  // الكبسولةُ المفتوحةُ تُطوى بلمسةٍ خارجها أو بـEsc
  useEffect(() => {
    if (!dock || !open) return;
    const away = (e: PointerEvent) => { if (box.current && !box.current.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("pointerdown", away, true);
    window.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", away, true); window.removeEventListener("keydown", esc); };
  }, [dock, open]);

  /* ── الإصبع: السحبُ يدوّر، والإفلاتُ يكمل بزخمه، والنقرُ بلا حركةٍ يختار السطرَ المنقور (أو يفتح الكبسولة) ── */
  const g = useRef<{ y0: number; o0: number; last: number; lt: number; v: number; moved: boolean } | null>(null);
  const down = (e: React.PointerEvent) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    cancelAnimationFrame(anim.current); window.clearTimeout(pickT.current); window.clearTimeout(closeT.current);
    try { (e.currentTarget as Element).setPointerCapture(e.pointerId); } catch { /* */ }
    g.current = { y0: e.clientY, o0: offRef.current, last: e.clientY, lt: performance.now(), v: 0, moved: false };
  };
  const move = (e: React.PointerEvent) => {
    const d = g.current;
    if (!d) return;
    const dy = e.clientY - d.y0;
    if (!d.moved) {
      if (Math.abs(dy) < 6) return;
      d.moved = true; setDrag(true); if (dock) setOpen(true);
    }
    const now = performance.now(), dt = Math.max(1, now - d.lt);
    d.v = 0.7 * ((d.last - e.clientY) / dt) + 0.3 * d.v;             // بكسلٌ لكلّ جزءٍ من الثانية — موجبٌ للأعلى
    d.last = e.clientY; d.lt = now;
    setO(band(d.o0 - dy));                                          // الإصبعُ للأعلى ⇐ ما تحته يصعد إلى العدسة (كعدّاد التاريخ)
  };
  const up = (e: React.PointerEvent, tapRow?: number) => {
    const d = g.current;
    g.current = null;
    if (!d) return;
    setDrag(false);
    if (d.moved) { settle(Math.round((offRef.current + d.v * 140) / IH)); return; }
    if (tapRow != null) { settle(tapRow); return; }
    if (dock) setOpen(o => !o);                                     // نقرُ الكبسولة: تُفتح للتصفّح أو تُطوى
    void e;
  };
  const cancel = () => { if (g.current) { g.current = null; setDrag(false); settle(Math.round(offRef.current / IH)); } };
  const wheelAcc = useRef(0);
  const onWheel = (e: React.WheelEvent) => {
    wheelAcc.current += e.deltaY;
    if (Math.abs(wheelAcc.current) < 40) return;
    const step = Math.sign(wheelAcc.current);
    wheelAcc.current = 0;
    settle(Math.round(offRef.current / IH) + step);
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    settle(Math.round(offRef.current / IH) + (e.key === "ArrowDown" ? 1 : -1));
  };
  if (items.length < 2) return null;

  const lensI = Math.min(items.length - 1, Math.max(0, Math.round(off / IH)));
  const rowAt = (y: number) => {                                     // السطرُ تحت نقطة النقر في الأسطوانة
    const r = box.current?.querySelector(".swh-view")?.getBoundingClientRect();
    if (!r) return undefined;
    return Math.floor((y - r.top - mid * IH + off) / IH);           // السطرُ i يبدأ عند ‎mid·IH − off + i·IH من أعلى الأسطوانة
  };
  const view = (
    <div className="swh-view" role="listbox" tabIndex={0} aria-label="تبديلُ الرمز — اسحب للأعلى أو الأسفل" aria-activedescendant={`swh-${lensI}`}
      style={{ height: ROWS * IH }} onPointerDown={down} onPointerMove={move} onPointerUp={e => up(e, rowAt(e.clientY))} onPointerCancel={cancel}
      onWheel={onWheel} onKeyDown={onKey} data-role="troom-wheel-view">
      <div className="swh-list" style={{ transform: `translate3d(0, ${mid * IH - off}px, 0)` }}>
        {items.map((it, i) => {
          const dist = (i * IH - off) / IH;
          if (Math.abs(dist) > mid + 1.5) return <div key={it.s} className="swh-item" style={{ visibility: "hidden" }} data-s={it.s} />;
          const a = Math.min(1, Math.abs(dist));
          return (
            <div key={it.s} id={`swh-${i}`} role="option" aria-selected={i === lensI} className={"swh-item" + (i === lensI ? " on" : "")} data-s={it.s} data-i={i}
              style={{ opacity: Math.max(0.22, 1 - Math.abs(dist) * 0.32), transform: `rotateX(${Math.max(-62, Math.min(62, -dist * 20))}deg) scale(${1 - a * 0.06})` }}>
              {logo && dock && logo(it.s, 18)}
              <bdi dir="ltr" className="swh-code">{it.label}</bdi>
              {!dock && it.sub && <span className="swh-sub">{it.sub}</span>}
            </div>
          );
        })}
      </div>
      <span className="swh-lens" style={{ top: mid * IH }} aria-hidden />
    </div>
  );

  if (!dock) return <div ref={box} className={"swh" + (drag ? " drag" : "")} data-role="troom-wheel">{view}</div>;
  const it = items[idx];
  return (
    <div ref={box} className={"swh-dock" + (open ? " open" : "") + (drag ? " drag" : "")} data-role="troom-wheel" data-open={open ? "1" : "0"}>
      {open && <div className="swh-pop" data-role="troom-wheel-pop">{view}
        {onInfo && <button type="button" className="swh-info" data-role="troom-wheel-info" onClick={() => { setOpen(false); onInfo(); }}>{infoLabel || "صفحةُ الشركة"}</button>}
      </div>}
      <button type="button" className="swh-pill" data-role="troom-dock-sym" aria-haspopup="listbox" aria-expanded={open}
        aria-label={`الرمز ${it?.label || ""} — اسحب للأعلى أو الأسفل لتبديله، أو اضغط لاختياره`}
        onPointerDown={down} onPointerMove={move} onPointerUp={e => up(e)} onPointerCancel={cancel} onKeyDown={onKey}>
        {/* ‏D1040 (المالك 2026-12-15: «ألغِ أيقونةَ الحالة بجانب الرمز أو أعطني تصميماً أفضل — الشكلُ الحاليُّ ليس احترافياً»): الحالةُ حلقةٌ
            رفيعةٌ حول الشعار بلونها (مفتوح · قبل الافتتاح · بعد الإغلاق · مغلق) — لا نقطةً بجانب الرمز */}
        {logo && it && <span className="swh-pill-logo">{logo(it.s, 22)}{badge && <span className="swh-badge" data-role="troom-sdot">{badge}</span>}</span>}
        <bdi dir="ltr" className="swh-pill-code">{it?.label}</bdi>
      </button>
    </div>
  );
}
