/* ══ ‏D1241 الرقمُ وسهماه ══ (المالك 2026-12-30: «اجعل الخيارات قابلة لتغير الرقم أو النسبة بزر أفضل من نشرها جانبياً وتأخذ مساحة كبيرة»، ثمّ «زر بسهم للأعلى أو للأسفل
   مع خيار التعديل اليدوي»): سهمٌ يرفعه وسهمٌ يخفضه، والضغطُ على الرقم يكتبه. وما ضُغط متتابعاً يُحفظ مرّةً واحدة. */
import { useEffect, useRef, useState, type ReactNode } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { latin } from "../../lib/symbols";

const WAIT = 600;
export default function Stepper({ value, min, max, step, none, unit = "", label, text, role, onSave }: {
  value: number | null; min: number; max: number; step: number; none?: boolean; unit?: string; label: string; text?: ReactNode; role: string; onSave: (v: number) => Promise<unknown> }) {
  const [draft, setDraft] = useState<number | null>(null), [typed, setTyped] = useState<string | null>(null);
  const due = useRef<{ v: number; t: number } | null>(null), save = useRef(onSave), quit = useRef(false);
  save.current = onSave;
  const send = (v: number) => { due.current = null; const done = () => setDraft(d => (d === v ? null : d)); void save.current(v).then(done, done); };
  const put = (v: number, wait = WAIT) => {
    window.clearTimeout(due.current?.t); setDraft(v);
    if (wait) due.current = { v, t: window.setTimeout(() => send(v), wait) }; else send(v);
  };
  useEffect(() => () => { if (due.current) { window.clearTimeout(due.current.t); void save.current(due.current.v).catch(() => {}); } }, []);   // غادر قبل الحفظ ⇐ يُحفظ
  const now = draft ?? value, low = none ? 0 : min;
  const up = () => put(now == null || now < min ? min : Math.min(max, (Math.floor(now / step) + 1) * step));
  const down = () => put(now == null || now <= min ? low : Math.max(min, (Math.ceil(now / step) - 1) * step));
  const enter = () => {
    const n = latin(typed || "").replace(/[^\d]/g, "");
    setTyped(null);
    if (!quit.current && n && +n !== now) put(+n, 0);
    quit.current = false;
  };
  const say = draft == null && text != null ? text : now == null ? "—" : <bdi dir="ltr" className="tabular-nums">{now}{unit}</bdi>;
  return (
    <span className="stp" role="group" aria-label={label} data-role={role} data-n={now ?? ""}>
      <button type="button" className="stp-b" onClick={up} disabled={now != null && now >= max} aria-label={`رفع ${label}`} data-role={`${role}-up`}><ChevronUp size={17} aria-hidden /></button>
      {typed != null
        ? <input className="stp-v" dir="ltr" inputMode="numeric" autoFocus value={typed} maxLength={5} aria-label={label} onFocus={e => e.target.select()} onChange={e => setTyped(e.target.value)} onBlur={enter}
            onKeyDown={e => { if (e.key === "Enter") e.currentTarget.blur(); if (e.key === "Escape") { quit.current = true; e.currentTarget.blur(); } }} data-role={`${role}-in`} />
        : <button type="button" className="stp-v" onClick={() => setTyped(now ? `${now}` : "")} aria-label={`${label}${now == null ? "" : ` ${now}${unit}`}، للكتابة`} data-role={`${role}-v`}><span key={`${now}`}>{say}</span></button>}
      <button type="button" className="stp-b" onClick={down} disabled={now != null && now <= low} aria-label={`خفض ${label}`} data-role={`${role}-down`}><ChevronDown size={17} aria-hidden /></button>
    </span>
  );
}
