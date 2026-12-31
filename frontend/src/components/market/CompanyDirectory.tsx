import React from "react";
import { createPortal } from "react-dom";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, X, ExternalLink, RefreshCw } from "lucide-react";
import { marketApi } from "../../services/api";
import CompanyLogo from "../common/CompanyLogo";
import Select from "../common/Select";
import Toggle from "../common/Toggle";

/* ══ دليلُ الشركات ══ (بأمر المالك · D256)

   «أضف ميزة دليل الشركات كزرٍّ بجانب علامة البحث في نبض السوق».

   والفرقُ بينه وبين البحث فرقُ غرض: البحثُ يعرف ما يريده قبل أن يكتب،
   والدليلُ **يتصفّح** — يرى السوقَ كلَّه مرتّباً بقطاعاته. فلا يُبنى
   بحقلٍ ثانٍ بل بلوحةٍ تُفتح وتُغلق، وفيها القطاعُ عنواناً والشركاتُ
   تحته بشعارِها ورمزِها.

   ولا سعرَ فيه: دليلُ هويّةٍ لا شاشةُ تداول — وخلطُهما يُثقل الفتحةَ
   بلا حاجة. ولمن له معرِّفٌ في «أرقام» رابطٌ إليها، ومن لا معرِّفَ له
   **لا يُختلق له رابط**: وعدٌ لا يُوفى أسوأُ من زرٍّ غائب. */

type Row = {
  symbol: string; name: string; sector?: string | null;
  logo?: string | null; argaam_url?: string | null;
  suspended?: boolean; suspended_since?: string | null;
  nomu?: boolean;
};

export default function CompanyDirectory({ onPick }: { onPick: (symbol: string) => void }) {
  const [open, setOpen] = React.useState(false);
  const [q, setQ] = React.useState("");
  /* ══ «نمو» اختياريّ والقطاعُ بلمسة (بأمر المالك · D486) ══
     الجميعُ يظهر افتراضاً، ومفتاحٌ يُخفي السوقَ الموازية لمن شاء؛ وقائمةُ
     القطاعات بجانب البحث تنقل إلى قطاعٍ بعينه مباشرةً. */
  const [showNomu, setShowNomu] = React.useState(true);
  const [sector, setSector] = React.useState("");

  const { data, isLoading, isError, isFetching, refetch } = useQuery({
    queryKey: ["market-directory"],
    queryFn: () => marketApi.directory().then(r => r.data.data),
    enabled: open,
    staleTime: 12 * 60 * 60 * 1000,
    retry: 0,
  });

  const rows: Row[] = data?.companies || [];
  const term = q.trim();
  const sectors = React.useMemo(
    () => [...new Set(rows.map(r => r.sector || "غير مصنّف"))].sort((a, b) => a.localeCompare(b, "ar")),
    [rows]);
  const shown = rows.filter(r =>
    (showNomu || !r.nomu)
    && (!sector || (r.sector || "غير مصنّف") === sector)
    && (!term || r.symbol.includes(term) || (r.name || "").includes(term)));

  const bySector = React.useMemo(() => {
    const m = new Map<string, Row[]>();
    for (const r of shown) {
      const k = r.sector || "غير مصنّف";
      (m.get(k) || m.set(k, []).get(k)!).push(r);
    }
    return [...m.entries()].sort((a, b) => b[1].length - a[1].length);
  }, [shown]);

  /* ‏D1264: كانت اللوحةُ تُرسم داخل البطاقة البنفسجية فترث زرَّها — كلُّ شركةٍ زرٌّ رماديّ، والنصُّ أبيضُ على أبيضَ في الفاتح — وتبقى تحت
     الشريط العلويّ وزرّ المساعد. فتُرسم في جذر الصفحة، وتصعد وتنزل كورقة الشركة */
  const [leaving, setLeaving] = React.useState(false);
  const close = React.useCallback((then?: () => void) => {
    setLeaving(true);
    window.setTimeout(() => { setOpen(false); setLeaving(false); then?.(); }, window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? 0 : 190);
  }, []);
  React.useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape" && !e.defaultPrevented) close(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [open, close]);

  return (
    <>
      <button type="button" onClick={() => setOpen(true)} aria-label="دليل الشركات" title="دليل الشركات" className="ico-b">
        <BookOpen size={15} />
      </button>

      {open && createPortal(
        <div className={"stock-sheet-overlay cdir-o" + (leaving ? " leaving" : "")} onClick={e => { if (e.target === e.currentTarget) close(); }}>
          <section className="stock-sheet cdir" role="dialog" aria-modal="true" aria-label="دليل الشركات" data-role="cdir">
            <header className="cdir-h">
              <h3>دليل الشركات{rows.length > 0 && <small className="tabular-nums">{shown.length}</small>}</h3>
              <button type="button" aria-label="إغلاق" onClick={() => close()} className="ico-b"><X size={16} /></button>
            </header>

            <div className="cdir-f">
              <input className="input" value={q} onChange={e => setQ(e.target.value)} placeholder="اسم الشركة أو رمزها" aria-label="اسم الشركة أو رمزها" />
              <Select value={sector} onChange={e => setSector(e.target.value)} aria-label="القطاع" className="input">
                <option value="">كل القطاعات</option>
                {sectors.map(x => <option key={x} value={x}>{x}</option>)}
              </Select>
              <Toggle checked={showNomu} onChange={setShowNomu} label="السوق الموازية «نمو»" />
            </div>

            <div className="cdir-l" data-role="cdir-list">
              {isLoading && <p>…يُحمَّل الدليل</p>}
              {isError && !isFetching && <p>تعذّر تحميل الدليل، يُرجى المحاولة مرة أخرى. <button type="button" className="ico-b" aria-label="إعادة المحاولة" onClick={() => refetch()}><RefreshCw size={15} /></button></p>}
              {!isLoading && !isError && shown.length === 0 && <p>لا شركةَ بهذا الاسم أو الرمز</p>}
              {bySector.map(([sector, list]) => (
                <section key={sector}>
                  <h4>{sector} <small className="tabular-nums">{list.length}</small></h4>
                  {list.map(r => (
                    <div key={r.symbol} className="cdir-r">
                      <button type="button" onClick={() => close(() => onPick(r.symbol))}>
                        <CompanyLogo symbol={r.symbol} size={30} />
                        <span><b>{r.name}</b><small dir="ltr" className="tabular-nums">{r.symbol}</small></span>
                      </button>
                      {r.nomu && <i>نمو</i>}
                      {r.suspended && <i data-off="1">موقوفة</i>}
                      {r.argaam_url && (
                        <a href={r.argaam_url} target="_blank" rel="noreferrer" aria-label={`${r.name} في أرقام`}><ExternalLink size={15} /></a>
                      )}
                    </div>
                  ))}
                </section>
              ))}
            </div>
          </section>
        </div>, document.body)}
    </>
  );
}
