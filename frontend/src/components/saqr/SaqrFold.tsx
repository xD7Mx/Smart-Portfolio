/* ══ ‏D1104 قسمٌ يُفتح ويُطوى بانسياب — مطويٌّ افتراضاً، وما فيه لا يُحذف ولا يزاحم ══ */
import { useState, type ReactNode } from "react";
import { ChevronDown } from "lucide-react";

/* ‏under: ما يبقى ظاهراً تحت سطره مفتوحاً كان أو مطويّاً — كشريط النسبة (‏D1216) */
export default function Fold({ title, note, role, children, under, open: start = false }: { title: ReactNode; note?: ReactNode; role: string; children: ReactNode; under?: ReactNode; open?: boolean }) {
  const [open, setOpen] = useState(start);
  return (
    <section className="su-fold" data-open={open ? "1" : "0"} data-role={role}>
      <button type="button" className="su-fold-h" onClick={() => setOpen(v => !v)} aria-expanded={open} data-role={`${role}-open`}>
        <b>{title}</b>{note != null && <span className="su-note">{note}</span>}<ChevronDown size={17} className="su-fold-i" aria-hidden />
      </button>{under}
      <div className="su-fold-b" aria-hidden={!open}><div>{children}</div></div>
    </section>
  );
}
