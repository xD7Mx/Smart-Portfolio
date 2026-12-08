/* ══ أسطوانةُ الرموز في الرسم المكبَّر ══ (‏D981 — المالك 2026-12-08)
   «في وضع التكبير يمكن تغييرُ الشركة بالتحريك من الأسفل إلى الأعلى بطريقةٍ توضّح ما تحته وما أعلاه — مثل عدّاد التاريخ في الآيفون —
   فلا أضطرّ إلى الخروج من التكبير لأضغط الشركةَ التي تليها».
   أسطوانةٌ تُمرَّر عمودياً وتستقرّ على رمزٍ واحدٍ في عدستها (‏scroll-snap)، وما فوقه وما تحته ظاهرٌ يخفت نحو الحافّتين؛ والاستقرارُ يفتح رسمَه.
   والسحبُ فيها لا يلمس الرسم (لها لمسُها)، والنقرُ على رمزٍ ظاهرٍ يدوّرها إليه، والأسهمُ تتنقّل بها من لوحة المفاتيح. */
import { useEffect, useMemo, useRef } from "react";

export type WheelItem = { s: string; label: string; sub?: string };
const IH = 32;                                   // ارتفاعُ السطر الواحد في الأسطوانة
/* الرمزُ السعوديُّ يأتي من القائمة بلا «.SR» ومن البحث بها — فيُقارن بلا لاحقته، وإلّا وقفت العدسةُ على غير المفتوح */
const key = (s: string) => s.replace(/\.SR$/i, "").toUpperCase();

export default function SymbolWheel({ items: list, current, currentLabel, onPick }:
  { items: WheelItem[]; current: string; currentLabel?: string; onPick: (s: string) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const settle = useRef(0);
  const driving = useRef(false);                 // الدورانُ من البرنامج (لا من الإصبع) لا يُعدّ اختياراً
  // المفتوحُ من خارج القائمة (بحثٌ أو عقد) أوّلُها — فالعدسةُ عليه دائماً، والقائمةُ تحته
  const items = useMemo(() => (list.some(x => key(x.s) === key(current)) ? list : [{ s: current, label: currentLabel || current }, ...list]),
    [list, current, currentLabel]);
  const idx = Math.max(0, items.findIndex(x => key(x.s) === key(current)));
  const reduce = typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;

  const rollTo = (i: number, smooth = true) => {
    const el = box.current;
    if (!el) return;
    driving.current = true;
    el.scrollTo({ top: i * IH, behavior: smooth && !reduce ? "smooth" : "auto" });
    window.setTimeout(() => { driving.current = false; }, smooth && !reduce ? 420 : 30);
  };
  // الرمزُ المفتوح في العدسة — عند الفتح وكلّما تغيّر من خارج الأسطوانة
  useEffect(() => { rollTo(idx, false); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, []);
  useEffect(() => {
    const el = box.current;
    if (el && Math.round(el.scrollTop / IH) !== idx) rollTo(idx);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx]);

  const onScroll = () => {
    if (driving.current) return;
    window.clearTimeout(settle.current);
    settle.current = window.setTimeout(() => {
      const el = box.current;
      if (!el) return;
      const i = Math.min(items.length - 1, Math.max(0, Math.round(el.scrollTop / IH)));
      if (items[i] && key(items[i].s) !== key(current)) onPick(items[i].s);
    }, 140);
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const i = Math.min(items.length - 1, Math.max(0, idx + (e.key === "ArrowDown" ? 1 : -1)));
    if (items[i]) { rollTo(i); onPick(items[i].s); }
  };
  if (items.length < 2) return null;
  return (
    <div className="swh" data-role="troom-wheel">
      <div ref={box} className="swh-track" role="listbox" tabIndex={0} aria-label="تبديلُ الرمز — مرِّر للأعلى أو الأسفل"
        aria-activedescendant={`swh-${idx}`} onScroll={onScroll} onKeyDown={onKey}>
        <div className="swh-pad" aria-hidden />
        {items.map((it, i) => (
          <div key={it.s} id={`swh-${i}`} role="option" aria-selected={i === idx} className={"swh-item" + (i === idx ? " on" : "")}
            data-s={it.s} onClick={() => { rollTo(i); if (key(it.s) !== key(current)) onPick(it.s); }}>
            <bdi dir="ltr" className="swh-code">{it.label}</bdi>
            {it.sub && <span className="swh-sub">{it.sub}</span>}
          </div>
        ))}
        <div className="swh-pad" aria-hidden />
      </div>
      <span className="swh-lens" aria-hidden />
    </div>
  );
}
