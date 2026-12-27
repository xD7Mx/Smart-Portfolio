/* ══ ‏D1190 المبدّلُ الواحد ══ (المالك 2026-12-27: «احترافيٌّ ومظهرُه يوحي بهويّة تصميم التطبيق الموحّدة»)
   كان شريطُ التبويبات مكتوباً باليد في سبع صفحات، والمبدّلاتُ الصغيرة في أربعين موضعاً، والاختيارُ يقفز من زرٍّ إلى آخر.
   ‏`Seg` غلافُ أيّ مجموعة خيارات: صبغةُ الاختيار عنصرٌ واحدٌ ينزلق إلى الزرّ المختار (‏.on أو ‏aria-pressed/selected).
   ‏`Tabs` شريطُ التبويبات بأيقوناته: رئيسيٌّ للصفحة، وفرعيٌّ لما تحته. */
import { createElement, forwardRef, useImperativeHandle, useLayoutEffect, useRef, type ElementType, type HTMLAttributes, type ReactNode } from "react";

const ON = ".on, [aria-pressed='true'], [aria-selected='true'], [aria-checked='true']";

type Props = HTMLAttributes<HTMLElement> & { as?: ElementType; children?: ReactNode; [k: `data-${string}`]: unknown };

const Seg = forwardRef<HTMLElement, Props>(function Seg({ as = "div", className = "", children, ...rest }, ref) {
  const box = useRef<HTMLElement>(null), thumb = useRef<HTMLElement>(null), seen = useRef("");
  useImperativeHandle(ref, () => box.current as HTMLElement);
  const place = () => {
    const b = box.current, t = thumb.current;
    if (!b || !t) return;
    const on = [...b.querySelectorAll<HTMLElement>(ON)].find(e => e.parentElement === b && e.offsetWidth);
    const at = on ? `${on.offsetLeft},${on.offsetTop},${on.offsetWidth},${on.offsetHeight}` : "";
    if (at === seen.current) return;
    const first = !seen.current;
    seen.current = at;
    if (!on) { t.style.opacity = "0"; return; }
    if (first) t.style.transition = "none";                    // أوّلُ ظهورٍ في موضعه — الحركةُ للتبديل
    t.style.opacity = "1"; t.style.width = `${on.offsetWidth}px`; t.style.height = `${on.offsetHeight}px`;
    t.style.transform = `translate(${on.offsetLeft}px, ${on.offsetTop}px)`;
    if (first) { void t.offsetWidth; t.style.transition = ""; }
  };
  useLayoutEffect(place);
  useLayoutEffect(() => {
    if (!box.current || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(place);
    ro.observe(box.current);
    return () => ro.disconnect();
  }, []);
  return createElement(as, { ...rest, ref: box, className: `seg-slide ${className}` },
    <i ref={thumb} className="seg-thumb" aria-hidden />, children);
});
export default Seg;

export type TabItem<K extends string = string> = { id: K; label: string; Icon: ElementType };

export const Tabs = forwardRef<HTMLElement, { items: readonly TabItem<any>[]; value: string; onChange: (k: any) => void; label: string; sub?: boolean; itemRole?: string }>(
  function Tabs({ items, value, onChange, label, sub, itemRole }, ref) {
    return (
      <Seg as="nav" ref={ref} className={"tabs" + (sub ? " tabs-sub" : "")} aria-label={label}>
        {items.map(({ id, label: name, Icon }) => (
          <button key={id} type="button" className="tabs-b" onClick={() => onChange(id)} aria-pressed={value === id} data-tab={id} data-role={itemRole}>
            <Icon size={sub ? 15 : 19} className="shrink-0" aria-hidden />
            <span>{name}</span>
          </button>
        ))}
      </Seg>
    );
  });

/** ترويسةُ الصفحة: عنوانٌ واحدُ القياس في كلّ التبويبات، وأفعالُها في الطرف المقابل. */
export function PageHead({ title, sub, children }: { title: ReactNode; sub?: ReactNode; children?: ReactNode }) {
  return (
    <header className="pg-h">
      <div className="min-w-0"><h1>{title}</h1>{sub ? <p>{sub}</p> : null}</div>
      {children ? <div className="pg-h-a">{children}</div> : null}
    </header>
  );
}
