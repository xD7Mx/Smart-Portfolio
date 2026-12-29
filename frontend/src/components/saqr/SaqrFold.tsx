/* ══ ‏D1104 قسمٌ يُفتح ويُطوى بانسياب — مطويٌّ افتراضاً، وما فيه لا يُحذف ولا يزاحم ══ */
import { useState, type ReactNode } from "react";
import { ChevronDown } from "lucide-react";

export default function Fold({ title, note, role, children, open: start = false }: { title: ReactNode; note?: ReactNode; role: string; children: ReactNode; open?: boolean }) {
  const [open, setOpen] = useState(start);
  return (
    <section className="su-fold" data-open={open ? "1" : "0"} data-role={role}>
      <button type="button" className="su-fold-h" onClick={() => setOpen(v => !v)} aria-expanded={open} data-role={`${role}-open`}>
        <b>{title}</b>{note != null && <span className="su-note">{note}</span>}<ChevronDown size={17} className="su-fold-i" aria-hidden />
      </button>
      <div className="su-fold-b" aria-hidden={!open}><div>{children}</div></div>
    </section>
  );
}
