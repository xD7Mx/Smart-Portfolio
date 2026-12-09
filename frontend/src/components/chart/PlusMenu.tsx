/* ══ زائدُ المؤشّر: تنبيهُ سعرٍ أو ملاحظةٌ على الرسم ══ (‏D995 · بأمر المالك 2026-12-09)
   «المؤشّرُ أريد في نهايته مثل تريدنق فيو أن يكون زائداً… أضع تنبيهاً أو مربّعاً نصّياً على الشارت أكتب فيه ملاحظاتي أو فكرتي، وأمّا الزائدُ
   الذي في الجانب فتنبيهُ السعر — السعرُ المستهدف، الوقف — جرسُ إشعار». فالزائدُ عند طرف خطّ المؤشّر على محور السعر يفتح قائمةً:
   تنبيهُ سعرٍ عند ذلك السعر (هدف · وقف · تنبيه) أو ملاحظةٌ نصّيّةٌ مثبَّتةٌ في موضعه؛ ومعها تنبيهاتُ الرمز القائمة تُحذف من مكانها. */
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, StickyNote, X, Trash2, Smartphone, Mail } from "lucide-react";
import { marketApi } from "../../services/api";
import { enablePush, pushState, PUSH_TEXT, type PushState } from "../../lib/push";
import Toggle from "../common/Toggle";

export type PlusAt = { y: number; p: number; lg: number };
export type AlertItem = { id: string; symbol: string; price: number; label: string; note?: string; dir: string; status: string };
export const ALERT_LABELS: [string, string][] = [["target", "هدف"], ["stop", "وقف"], ["alert", "تنبيه"]];
const fmt = (v: number) => (Math.abs(v) >= 1 ? v.toFixed(2) : v.toFixed(4));

export function useSymbolAlerts(symbol: string, enabled = true) {
  return useQuery({
    queryKey: ["alerts", symbol], enabled,
    queryFn: () => marketApi.alerts(symbol).then(r => r.data.data as { items: AlertItem[]; prefs: { push: boolean; email: boolean }; push: { key: string; devices: number } }),
    refetchInterval: 60_000, staleTime: 20_000,
  });
}

export default function PlusMenu({ symbol, at, axisW, H, onClose, onNote }: {
  symbol: string; at: PlusAt; axisW: number; H: number; onClose: () => void; onNote: (a: PlusAt) => void;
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
  const top = Math.max(6, Math.min(at.y - 22, H - (mode === "alert" ? 330 : 120 + items.length * 40)));

  return (
    <div className="pc-plus-pop" role="dialog" aria-label="تنبيهٌ أو ملاحظةٌ عند هذا السعر" data-role="pc-plus-pop"
      style={{ right: axisW + 36, top }} onPointerDown={e => e.stopPropagation()}>
      <div className="pc-plus-h">
        <b dir="ltr">{fmt(at.p)}</b><span>{code}</span>
        <button type="button" className="pc-plus-x" aria-label="إغلاق" title="إغلاق" onClick={onClose}><X size={15} /></button>
      </div>
      {mode === "menu" ? (<>
        <button type="button" className="pc-plus-item" data-role="pc-plus-alert" onClick={() => setMode("alert")}>
          <Bell size={16} /><span>تنبيهُ سعرٍ عند <bdi dir="ltr">{fmt(at.p)}</bdi></span></button>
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
          <label className="pc-plus-field"><span>ملاحظة (اختياريّة)</span>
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
