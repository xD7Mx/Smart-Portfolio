/* ══ نافذةُ تنبيه السعر داخل التطبيق ══ (‏D995 · المالك 2026-12-09: «يظهر الإشعارُ في نفس التطبيق كنافذةٍ منبثقةٍ بعلامة إكس، أضغط الإكس فيذهب»)
   تقرأ ما انطلق ولم يُقرأ من تنبيهات السعر كلَّ نصف دقيقةٍ (وعند العودة إلى التطبيق)، وتعرضه أعلى الشاشة؛ وعلامةُ X تجعله مقروءاً،
   ولمسُ النصّ يفتح رسمَ الرمز. والتنبيهُ نفسُه في الجرس كسائر الإشعارات. */
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Bell, X } from "lucide-react";
import { marketApi, notificationsApi } from "../../services/api";

type Pop = { id: number; title: string; message: string; extra?: { url?: string; label?: string } };

export default function AlertPopups() {
  const qc = useQueryClient();
  const nav = useNavigate();
  const [gone, setGone] = useState<number[]>([]);
  const { data } = useQuery({
    queryKey: ["alert-popups"], queryFn: () => marketApi.alertPopups().then(r => (Array.isArray(r.data?.data) ? r.data.data as Pop[] : [])),
    refetchInterval: 30_000, refetchOnWindowFocus: true, staleTime: 10_000, retry: false,
  });
  useEffect(() => {
    const on = () => { if (document.visibilityState === "visible") qc.invalidateQueries({ queryKey: ["alert-popups"] }); };
    document.addEventListener("visibilitychange", on);
    return () => document.removeEventListener("visibilitychange", on);
  }, [qc]);
  const items = (data || []).filter(p => !gone.includes(p.id)).slice(0, 3);
  // «يهتزّ» (المالك): اهتزازةٌ قصيرةٌ عند ظهور تنبيهٍ جديد حيث يُتاح الاهتزاز — وإشعارُ الجوال يهتزّ بإعدادات الجهاز نفسِه
  const seen = useRef<Set<number>>(new Set());
  useEffect(() => {
    const fresh = items.filter(p => !seen.current.has(p.id));
    fresh.forEach(p => seen.current.add(p.id));
    if (fresh.length) try { navigator.vibrate?.([120, 60, 120]); } catch { /* */ }
  }, [items.map(p => p.id).join(",")]);   // eslint-disable-line react-hooks/exhaustive-deps
  if (!items.length) return null;
  const close = (id: number) => { setGone(g => [...g, id]); notificationsApi.read(id).catch(() => {}).finally(() => qc.invalidateQueries({ queryKey: ["notifications"] })); };
  return (
    <div className="al-pops" role="region" aria-label="تنبيهاتُ السعر" data-role="alert-pops">
      {items.map(p => (
        <div key={p.id} className={"al-pop lab-" + (p.extra?.label || "alert")} role="alert" data-role="alert-pop">
          <span className="al-pop-ico" aria-hidden><Bell size={16} /></span>
          <div className="al-pop-txt" onClick={() => { close(p.id); if (p.extra?.url) nav(p.extra.url); }}>
            <div className="al-pop-t">{p.title}</div>
            <div className="al-pop-m">{p.message}</div>
          </div>
          <button type="button" className="al-pop-x" aria-label="إغلاق" title="إغلاق" onClick={() => close(p.id)} data-role="alert-pop-x"><X size={16} /></button>
        </div>
      ))}
    </div>
  );
}
