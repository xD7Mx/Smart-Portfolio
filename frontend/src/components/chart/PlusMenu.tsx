/* ══ زائدُ المؤشّر: تنبيهُ سعرٍ أو ملاحظةٌ على الرسم ══ (‏D995 · بأمر المالك 2026-12-09)
   «المؤشّرُ أريد في نهايته مثل تريدنق فيو أن يكون زائداً… أضع تنبيهاً أو مربّعاً نصّياً على الشارت أكتب فيه ملاحظاتي أو فكرتي، وأمّا الزائدُ
   الذي في الجانب فتنبيهُ السعر — السعرُ المستهدف، الوقف — جرسُ إشعار». فالزائدُ عند طرف خطّ المؤشّر على محور السعر يفتح قائمةً:
   تنبيهُ سعرٍ عند ذلك السعر (هدف · وقف · تنبيه) أو ملاحظةٌ نصّيّةٌ مثبَّتةٌ في موضعه؛ ومعها تنبيهاتُ الرمز القائمة تُحذف من مكانها. */
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, StickyNote, X, Trash2, Smartphone, Mail, Minus } from "lucide-react";
import { marketApi } from "../../services/api";
import { enablePush, pushState, PUSH_TEXT, type PushState } from "../../lib/push";
import Toggle from "../common/Toggle";
import ColorPick from "../common/ColorPick";

export type PlusAt = { y: number; p: number; lg: number; t?: unknown };
export type AlertItem = { id: string; symbol: string; price: number; label: string; note?: string; dir: string; status: string;
  ha?: "right" | "center" | "left"; va?: "above" | "on" | "below"; color?: string };
export type AlertPrefs = { push: boolean; email: boolean; color?: string };
export const ALERT_LABELS: [string, string][] = [["target", "هدف"], ["stop", "وقف"], ["alert", "تنبيه"]];
const fmt = (v: number) => (Math.abs(v) >= 1 ? v.toFixed(2) : v.toFixed(4));

export function useSymbolAlerts(symbol: string, enabled = true) {
  return useQuery({
    queryKey: ["alerts", symbol], enabled,
    queryFn: () => marketApi.alerts(symbol).then(r => r.data.data as { items: AlertItem[]; prefs: AlertPrefs; push: { key: string; devices: number } }),
    refetchInterval: 60_000, staleTime: 20_000,
  });
}

export default function PlusMenu({ symbol, at, axisW, H, onClose, onNote, onLine }: {
  symbol: string; at: PlusAt; axisW: number; H: number; onClose: () => void; onNote: (a: PlusAt) => void; onLine: (a: PlusAt) => void;
}) {
  const qc = useQueryClient();
  const { data } = useSymbolAlerts(symbol);
  const items = (data?.items || []).filter(a => a.status === "active");
  const [mode, setMode] = useState<"menu" | "alert">("menu");
  const [price, setPrice] = useState(fmt(at.p));
  const [label, setLabel] = useState("alert");
  const [note, setNote] = useState("");
  const [err, setErr] = useState("");
  const [ps, setPs] = useState<PushState | null>(null);
  useEffect(() => { pushState().then(setPs).catch(() => setPs("unsupported")); }, []);
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopImmediatePropagation(); onClose(); } };
    window.addEventListener("keydown", k, true);
    return () => window.removeEventListener("keydown", k, true);
  }, [onClose]);
  const refresh = () => qc.invalidateQueries({ queryKey: ["alerts", symbol] });
  const add = useMutation({
    mutationFn: () => marketApi.addAlert({ symbol, price: Number(price), label, note: note.trim() || undefined }),
    onSuccess: () => { refresh(); onClose(); },
    onError: (e: any) => setErr(e?.response?.data?.detail || "تعذّر وضعُ التنبيه — أعد المحاولة"),
  });
  const del = useMutation({ mutationFn: (id: string) => marketApi.delAlert(id), onSuccess: refresh });
  const prefs = useMutation({ mutationFn: (p: { push?: boolean; email?: boolean }) => marketApi.alertPrefs(p), onSuccess: refresh });
  const turnOn = async () => {
    try { setPs(await enablePush(data?.push?.key || "")); refresh(); } catch { setErr("تعذّر تفعيلُ إشعارات هذا الجهاز"); }
  };
  const code = symbol.replace(".SR", "");
  /* ‏D998: القائمةُ تبقى داخل جزء السعر بارتفاعها المقيس — التقديرُ الثابت (لبندين) أنزلها بعد البند الثالث تحت فاصل الأجزاء فغطّى مقبضُه آخرَ بنودها */
  const popRef = useRef<HTMLDivElement>(null);
  const [ph, setPh] = useState(0);
  useLayoutEffect(() => {
    const el = popRef.current;
    if (!el) return;
    const m = () => setPh(el.offsetHeight);
    m();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(m) : null;
    ro?.observe(el);
    return () => ro?.disconnect();
  }, [mode]);
  const top = Math.max(6, Math.min(at.y - 22, H - (ph || (mode === "alert" ? 330 : 170 + items.length * 40)) - 6));

  return (
    <div ref={popRef} className="pc-plus-pop" role="dialog" aria-label="تنبيهٌ أو ملاحظةٌ عند هذا السعر" data-role="pc-plus-pop"
      style={{ right: axisW + 36, top }} onPointerDown={e => e.stopPropagation()}>
      <div className="pc-plus-h">
        <b dir="ltr">{fmt(at.p)}</b><span>{code}</span>
        <button type="button" className="pc-plus-x" aria-label="إغلاق" title="إغلاق" onClick={onClose}><X size={15} /></button>
      </div>
      {mode === "menu" ? (<>
        <button type="button" className="pc-plus-item" data-role="pc-plus-alert" onClick={() => setMode("alert")}>
          <Bell size={16} /><span>تنبيهُ سعرٍ عند <bdi dir="ltr">{fmt(at.p)}</bdi></span></button>
        <button type="button" className="pc-plus-item" data-role="pc-plus-line" onClick={() => onLine(at)}>
          <Minus size={16} /><span>خطٌّ أفقيّ عند <bdi dir="ltr">{fmt(at.p)}</bdi></span></button>
        <button type="button" className="pc-plus-item" data-role="pc-plus-note" onClick={() => onNote(at)}>
          <StickyNote size={16} /><span>ملاحظةٌ هنا على الرسم</span></button>
        {items.length > 0 && (
          <div className="pc-plus-list" data-role="pc-plus-list">
            <div className="pc-plus-sub">تنبيهاتُ {code} القائمة</div>
            {items.map(a => (
              <div key={a.id} className={"pc-plus-row lab-" + a.label} data-role="pc-plus-row">
                <Bell size={13} /><span>{ALERT_LABELS.find(l => l[0] === a.label)?.[1] || "تنبيه"}</span>
                <bdi dir="ltr" className="pc-plus-px">{fmt(a.price)}</bdi>
                <button type="button" className="pc-plus-del" aria-label="حذفُ التنبيه" title="حذفُ التنبيه" onClick={() => del.mutate(a.id)}><Trash2 size={14} /></button>
              </div>
            ))}
          </div>
        )}
      </>) : (
        <form className="pc-plus-form" onSubmit={e => { e.preventDefault(); setErr(""); if (Number(price) > 0) add.mutate(); else setErr("أدخل سعراً موجباً"); }}>
          <label className="pc-plus-field"><span>السعر</span>
            <input className="input" dir="ltr" inputMode="decimal" value={price} onChange={e => setPrice(e.target.value)} data-role="pc-plus-price" /></label>
          <div className="pc-plus-chips" role="group" aria-label="نوعُ التنبيه">
            {ALERT_LABELS.map(([k, l]) => (
              <button key={k} type="button" className={"pc-plus-chip lab-" + k + (label === k ? " on" : "")} aria-pressed={label === k} onClick={() => setLabel(k)}>{l}</button>
            ))}
          </div>
          <label className="pc-plus-field"><span>الاسم (اختياريّ)</span>
            <input className="input" value={note} maxLength={200} onChange={e => setNote(e.target.value)} /></label>
          <div className="pc-plus-deliver" data-role="pc-plus-deliver">
            <div className="pc-plus-sub">يصلك داخل التطبيق دائماً، ومعه:</div>
            <Toggle className="pc-plus-tog" checked={!!data?.prefs?.push} onChange={v => prefs.mutate({ push: v })}
              label={<span className="pc-plus-togl"><Smartphone size={14} />إشعارُ الجوال</span>} />
            {data?.prefs?.push && ps && ps !== "on" && (
              ps === "off" ? <button type="button" className="pc-plus-enable" data-role="pc-plus-enable" onClick={turnOn}>فعِّل إشعاراتِ هذا الجهاز</button>
                : <p className="pc-plus-hint">{PUSH_TEXT[ps]}</p>
            )}
            {ps === "on" && <p className="pc-plus-hint ok">{PUSH_TEXT.on}</p>}
            <Toggle className="pc-plus-tog" checked={!!data?.prefs?.email} onChange={v => prefs.mutate({ email: v })}
              label={<span className="pc-plus-togl"><Mail size={14} />البريدُ الإلكترونيّ</span>} />
          </div>
          {err && <p className="pc-plus-err" role="alert">{err}</p>}
          <div className="pc-plus-btns">
            <button className="btn-primary" disabled={add.isPending} data-role="pc-plus-save">{add.isPending ? "جارٍ الحفظ…" : "ضع التنبيه"}</button>
            <button type="button" className="btn-ghost" onClick={() => setMode("menu")}>رجوع</button>
          </div>
        </form>
      )}
    </div>
  );
}

/* ملاحظةُ الرسم: نصُّها وحذفُها — تُفتح عند إنشائها أو بالضغط على بطاقتها */
export function NoteEditor({ text, axisW, onSave, onDelete, onClose }: {
  text: string; axisW: number; onSave: (t: string) => void; onDelete: () => void; onClose: () => void;
}) {
  const [t, setT] = useState(text);
  return (
    <div className="pc-plus-pop pc-note-ed" role="dialog" aria-label="ملاحظةٌ على الرسم" data-role="pc-note-ed" style={{ right: axisW + 36, top: 10 }}
      onPointerDown={e => e.stopPropagation()}>
      <div className="pc-plus-h"><StickyNote size={15} /><span>ملاحظةٌ على الرسم</span>
        <button type="button" className="pc-plus-x" aria-label="إغلاق" title="إغلاق" onClick={onClose}><X size={15} /></button></div>
      <textarea className="input pc-note-ta" value={t} maxLength={240} rows={3} autoFocus placeholder="اكتب فكرتك أو ملاحظتك"
        onChange={e => setT(e.target.value)} data-role="pc-note-text" />
      <div className="pc-plus-btns">
        <button type="button" className="btn-primary" disabled={!t.trim()} onClick={() => onSave(t.trim())} data-role="pc-note-save">احفظ</button>
        <button type="button" className="btn-ghost pc-plus-delnote" onClick={onDelete} data-role="pc-note-del"><Trash2 size={14} /> حذف</button>
      </div>
    </div>
  );
}

/* ══ إعداداتُ الخطّ ══ (‏D998 · المالك 2026-12-09: «مثل تريدنق فيو بالضبط — التسميةُ على اليمين أو الوسط أو اليسار، أعلى الخطّ أو أسفله، واللون»)
   تُفتح بالضغط على خطّ تنبيهٍ أو خطٍّ أفقيّ: الاسمُ والسعرُ وموضعُ النصّ واللون (ونوعُ التنبيه) — والحذف */
export type LineVals = { kind: "alert" | "h"; key: string; price: number; name: string; ha: "right" | "center" | "left"; va: "above" | "on" | "below";
  color: string; label?: string };
const HA: [LineVals["ha"], string][] = [["right", "يمين"], ["center", "وسط"], ["left", "يسار"]];
const VA: [LineVals["va"], string][] = [["above", "أعلى الخطّ"], ["on", "على الخطّ"], ["below", "أسفل الخطّ"]];

export function LineEditor({ v, axisW, fallback, onSave, onDelete, onClose }: {
  v: LineVals; axisW: number; fallback: string; onSave: (v: LineVals) => void; onDelete: () => void; onClose: () => void;
}) {
  const [s, setS] = useState(v);
  const [price, setPrice] = useState(fmt(v.price));
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopImmediatePropagation(); onClose(); } };
    window.addEventListener("keydown", k, true);
    return () => window.removeEventListener("keydown", k, true);
  }, [onClose]);
  const ok = Number(price) > 0;
  return (
    <div className="pc-plus-pop pc-line-ed" role="dialog" aria-label="إعداداتُ الخطّ" data-role="pc-line-ed" style={{ right: axisW + 36, top: 10 }}
      onPointerDown={e => e.stopPropagation()}>
      <div className="pc-plus-h">{v.kind === "alert" ? <Bell size={15} /> : <Minus size={15} />}
        <span>{v.kind === "alert" ? "إعداداتُ التنبيه" : "إعداداتُ الخطّ"}</span>
        <button type="button" className="pc-plus-x" aria-label="إغلاق" title="إغلاق" onClick={onClose}><X size={15} /></button></div>
      <div className="pc-plus-form">
        <label className="pc-plus-field"><span>الاسم</span>
          <input className="input" value={s.name} maxLength={60} onChange={e => setS({ ...s, name: e.target.value })} data-role="pc-line-name" /></label>
        <label className="pc-plus-field"><span>السعر</span>
          <input className="input" dir="ltr" inputMode="decimal" value={price} onChange={e => setPrice(e.target.value)} data-role="pc-line-price" /></label>
        {v.kind === "alert" && (
          <div className="pc-plus-chips" role="group" aria-label="نوعُ التنبيه">
            {ALERT_LABELS.map(([k, l]) => (
              <button key={k} type="button" className={"pc-plus-chip lab-" + k + (s.label === k ? " on" : "")} aria-pressed={s.label === k}
                onClick={() => setS({ ...s, label: k })}>{l}</button>
            ))}
          </div>
        )}
        <div className="pc-plus-sub">موضعُ النصّ</div>
        <div className="pc-plus-chips" role="group" aria-label="أفقياً" data-role="pc-line-ha">
          {HA.map(([k, l]) => <button key={k} type="button" className={"pc-plus-chip" + (s.ha === k ? " on" : "")} aria-pressed={s.ha === k} data-v={k}
            onClick={() => setS({ ...s, ha: k })}>{l}</button>)}
        </div>
        <div className="pc-plus-chips" role="group" aria-label="عمودياً" data-role="pc-line-va">
          {VA.map(([k, l]) => <button key={k} type="button" className={"pc-plus-chip" + (s.va === k ? " on" : "")} aria-pressed={s.va === k} data-v={k}
            onClick={() => setS({ ...s, va: k })}>{l}</button>)}
        </div>
        <div className="pc-line-color"><span>اللون</span>
          <ColorPick label="لونُ الخطّ" value={s.color} fallback={fallback} onChange={c => setS({ ...s, color: c })} /></div>
        <div className="pc-plus-btns">
          <button type="button" className="btn-primary" disabled={!ok} data-role="pc-line-save" onClick={() => onSave({ ...s, price: Number(price) })}>احفظ</button>
          <button type="button" className="btn-ghost pc-plus-delnote" onClick={onDelete} data-role="pc-line-del"><Trash2 size={14} /> حذف</button>
        </div>
      </div>
    </div>
  );
}
