/* ══ تطبيقُ الرسم المستقلّ ══ (‏D850 · المالك 2026-11-30)
   «أطمح بإنشاء تطبيقٍ داخل المحفظة الذكية… اختصارٌ ينزل لي على الآيفون… فقط يظهر لي الرسمُ البيانيّ كتريدينج فيو… بديلاً عن تريدينج فيو…
   مؤشّراتُنا الخاصة… قوائمُنا الخاصة… تطبيقٌ منبثقٌ يخصّ الرسمَ البيانيّ وحده… خارج التطبيق بشكلٍ منفصل علشان ألعب وأرسم».
   فهذه الصفحةُ غرفةُ التداول نفسُها (المؤشّراتُ والقوائمُ والرسمُ والشاشاتُ، محفوظةً ومتزامنةً مع التطبيق) بلا إطار التطبيق وقوائمه،
   ولها بيانُ تطبيقٍ وأيقونةٌ واسمٌ خاصّةٌ بها — فـ«إضافةٌ إلى الشاشة الرئيسية» من هنا تُنشئ أيقونةً ثانيةً تفتح الرسمَ وحده. */
import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Share, X, LayoutGrid } from "lucide-react";

const TradeRoom = React.lazy(() => import("../components/market/TradeRoom"));
const HINT_KEY = "sp_chartapp_hint";

/** يبدّل بيانَ التطبيق وأيقونتَه واسمَه في رأس الصفحة ما دامت مفتوحة — ويُعيدها عند المغادرة */
function useAppIdentity() {
  useEffect(() => {
    const head = document.head;
    const set = (sel: string, attr: string, val: string) => {
      const el = head.querySelector<HTMLElement>(sel);
      if (!el) return () => {};
      const old = el.getAttribute(attr) || "";
      el.setAttribute(attr, val);
      return () => el.setAttribute(attr, old);
    };
    const undo = [
      set('link[rel="manifest"]', "href", "/chart.webmanifest?v=1"),
      set('link[rel="apple-touch-icon"]', "href", "/icons/chart/apple-touch-icon.png?v=1"),
      set('meta[name="apple-mobile-web-app-title"]', "content", "الرسم"),
    ];
    const title = document.title;
    document.title = "الرسم — المحفظة الذكية";
    document.documentElement.classList.add("chartapp-on");
    return () => { undo.forEach(f => f()); document.title = title; document.documentElement.classList.remove("chartapp-on"); };
  }, []);
}

const standalone = () =>
  (typeof window !== "undefined" && (window.matchMedia?.("(display-mode: standalone)").matches || (navigator as any).standalone === true));

export default function ChartAppPage() {
  useAppIdentity();
  const [hint, setHint] = useState(() => {
    if (standalone()) return false;
    try { return localStorage.getItem(HINT_KEY) !== "0"; } catch { return true; }
  });
  const closeHint = () => { setHint(false); try { localStorage.setItem(HINT_KEY, "0"); } catch { /* */ } };
  return (
    <div className="chartapp" data-role="chartapp" dir="rtl">
      <header className="chartapp-bar" data-role="chartapp-bar">
        <span className="chartapp-name">
          <img src="/icons/chart/icon-192.png?v=1" alt="" width={22} height={22} />الرسم
        </span>
        <Link to="/portfolio" className="btn-ghost chartapp-home" data-role="chartapp-home" title="المحفظة الذكية" aria-label="المحفظة الذكية">
          <LayoutGrid size={15} /><span>المحفظة</span>
        </Link>
      </header>
      {hint && (
        <div className="chartapp-hint" role="note" data-role="chartapp-hint">
          <span>لتثبيته تطبيقاً منفصلاً: <Share size={13} className="inline-block align-[-2px]" /> مشاركة ← «إضافة إلى الشاشة الرئيسية»</span>
          <button type="button" className="btn-ghost chartapp-hint-x" onClick={closeHint} aria-label="إخفاء"><X size={14} /></button>
        </div>
      )}
      <main className="chartapp-main">
        <React.Suspense fallback={<div className="page-wait" aria-busy="true" />}>
          <TradeRoom />
        </React.Suspense>
      </main>
    </div>
  );
}
