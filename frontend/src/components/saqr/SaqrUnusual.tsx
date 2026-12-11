/* ══ الصفقاتُ غير الاعتيادية ══ (‏D1014 بأمر المالك 2026-12-11)
   «جمعتُ هذه المعلومات من المنافس ووجدتُها بسيطةً جدّاً ونحن لدينا كلُّ القوة»: لوحةُ المنافس تعرض أعلى ما بلغه كلُّ تنبيه — والذروةُ ليست ربحاً.
   فهنا الاثنان معاً لكلّ تنبيهٍ حتى انتهائه: الذروةُ التي بلغها، والمحقَّقُ بقاعدةٍ معلنة (جنيٌ ووقفٌ وإلّا البيعُ يومَ الانتهاء)، ونسبةُ الفوز —
   مقسومةً شراءً وبيعاً وشركاتٍ وصناديق. والراصدُ في الخادم (‏services/uoa) كلَّ ربع ساعةٍ في الجلسة الأمريكية. */
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Activity, Copy, Check, LineChart } from "lucide-react";
import { copyText } from "../../lib/symbols";
import { marketApi } from "../../services/api";
import { dday, hhmm } from "./saqr";

type Alert = { contract: string; symbol: string; type: "call" | "put"; strike: number; expiry: string; dte?: number; date: string; at: string;
  vol: number; oi: number; prem: number; entry: number; peak: number; peak_pct: number; cur: number; status: string;
  rule_pct?: number | null; rule_why?: string; etf?: boolean };
type Part = { n: number; open: number; peak: Record<string, number>; max_peak: number; rule_n: number; rule_win: number | null; rule_avg: number | null };
type View = { at?: string | null; rule: { tp: number; sl: number }; criteria: { max_dte: number; min_vol: number; vol_oi: number; min_prem: number };
  stats: Record<"all" | "call" | "put" | "company" | "etf", Part>; alerts: Alert[] };

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const sg = (v: number | null | undefined) => (v == null ? "—" : (v > 0 ? "+" : "") + v.toFixed(1) + "%");
const tn = (v: number | null | undefined) => (v == null || v === 0 ? "" : v > 0 ? "pos" : "neg");
const kfmt = (v: number) => (v >= 1e6 ? (v / 1e6).toFixed(1) + "M" : v >= 1e3 ? Math.round(v / 1e3) + "K" : String(v));
const PARTS: [keyof View["stats"], string][] = [["all", "الكلّ"], ["call", "شراء"], ["put", "بيع"], ["company", "شركات"], ["etf", "صناديق"]];

export default function SaqrUnusual() {
  const nav = useNavigate();
  const q = useQuery({ queryKey: ["saqr-unusual"], queryFn: () => marketApi.saqrUnusual().then(r => r.data.data as View), refetchInterval: 60_000 });
  const [part, setPart] = useState<keyof View["stats"]>("all");
  const [more, setMore] = useState(false);
  const [copied, setCopied] = useState("");
  const v = q.data;
  const list = useMemo(() => (v?.alerts || []).filter(a => part === "all" ? true : part === "call" || part === "put" ? a.type === part
    : part === "etf" ? !!a.etf : !a.etf), [v, part]);
  if (q.isLoading) return <div className="h-40 skeleton rounded-xl" />;
  if (!v) return <div className="sq-card card" data-role="uoa"><p className="sq-muted">غير متوفّر الآن.</p></div>;
  const s = v.stats[part];
  const shown = more ? list : list.slice(0, 30);
  const copy = (c: string) => { copyText(c); setCopied(c); setTimeout(() => setCopied(""), 1400); };
  const openChart = (sym: string) => { try { localStorage.setItem("sp_room_symbol", sym); } catch { /* */ } nav("/watchlist"); };

  return (
    <div className="uoa" data-role="uoa">
      <div className="sq-card card card-rise">
        <h4><Activity size={15} /> الصفقاتُ غير الاعتيادية
          <span className="sq-muted">آخرُ رصد <Num v={v.at ? `${dday(v.at)} ${hhmm(v.at)}` : "—"} /> · كلَّ ربع ساعةٍ في الجلسة</span></h4>
        <div className="uoa-crit">
          <span><b>الشرط</b> أجلٌ حتى <Num v={String(v.criteria.max_dte)} /> يوماً · حجمٌ من <Num v={String(v.criteria.min_vol)} /> يبلغ ضعفَي العقود القائمة · قيمةٌ من <Num v={"$" + kfmt(v.criteria.min_prem)} /></span>
          <span><b>القاعدة</b> جنيٌ عند <Num v={"+" + v.rule.tp + "%"} /> · وقفٌ عند <Num v={v.rule.sl + "%"} /> · وإلّا البيعُ يومَ الانتهاء</span>
        </div>
        <nav className="seg inline-flex uoa-parts" role="tablist" aria-label="تقسيم النتائج">
          {PARTS.map(([k, t]) => (
            <button key={k} type="button" role="tab" aria-selected={part === k} className={"seg-btn chip" + (part === k ? " on" : "")}
              onClick={() => setPart(k)} data-part={k}>{t} <Num v={String(v.stats[k].n)} className="uoa-cnt" /></button>
          ))}
        </nav>
        <div className="uoa-board" data-role="uoa-board">
          <div className="uoa-tile"><small>بلغت الذروة</small>
            <div className="uoa-levels">
              {Object.entries(s.peak).map(([L, c]) => (
                <span key={L} className="uoa-lv" data-lv={L}><Num v={"+" + L + "%"} /><b><Num v={String(c)} /></b></span>
              ))}
            </div>
          </div>
          <div className="uoa-tile"><small>أعلى ذروة</small><b className={tn(s.max_peak)}><Num v={sg(s.max_peak)} /></b></div>
          <div className="uoa-tile" data-role="uoa-win"><small>الفوزُ بالقاعدة</small>
            <b><Num v={s.rule_win == null ? "—" : s.rule_win.toFixed(0) + "%"} /></b>
            <span className="sq-muted">من <Num v={String(s.rule_n)} /> محسومة</span></div>
          <div className="uoa-tile" data-role="uoa-avg"><small>متوسّطُ المحقَّق</small><b className={tn(s.rule_avg)}><Num v={sg(s.rule_avg)} /></b>
            <span className="sq-muted">مستمرّة <Num v={String(s.open)} /></span></div>
        </div>
      </div>

      <div className="sq-card card" data-role="uoa-list">
        <h4>التنبيهات <span className="sq-muted"><Num v={String(list.length)} /></span></h4>
        {list.length === 0 ? <p className="sq-muted">لا تنبيهاتٍ بعد — يبدأ الرصدُ مع الجلسة الأمريكية.</p> : (
          <ul className="uoa-rows">
            {shown.map(a => (
              <li key={a.contract + a.date} className="uoa-row" data-type={a.type} data-done={a.rule_pct != null ? 1 : 0}>
                <div className="uoa-id">
                  <button type="button" className="uoa-sym" onClick={() => openChart(a.symbol)} aria-label={`افتح رسم ${a.symbol}`}>
                    <LineChart size={13} /><Num v={a.symbol} /></button>
                  <span className={"uoa-side " + a.type}>{a.type === "call" ? "شراء" : "بيع"}</span>
                  <Num v={`${a.strike} · ${dday(a.expiry + "T12:00:00Z")}`} className="uoa-k" />
                  <button type="button" className="uoa-copy" onClick={() => copy(a.contract)} aria-label="انسخ رمز العقد">
                    {copied === a.contract ? <Check size={13} /> : <Copy size={13} />}</button>
                </div>
                <div className="uoa-m">
                  <span><small>الحجم/القائمة</small><Num v={`${kfmt(a.vol)}/${kfmt(a.oi)}`} /></span>
                  <span><small>القيمة</small><Num v={"$" + kfmt(a.prem)} /></span>
                  <span><small>الدخول</small><Num v={a.entry.toFixed(2)} /></span>
                  <span><small>الذروة</small><b className={tn(a.peak_pct)}><Num v={sg(a.peak_pct)} /></b></span>
                  <span><small>{a.rule_pct != null ? "المحقَّق" : "الآن"}</small>
                    <b className={tn(a.rule_pct != null ? a.rule_pct : a.entry ? (a.cur / a.entry - 1) * 100 : null)}>
                      <Num v={sg(a.rule_pct != null ? a.rule_pct : a.entry ? (a.cur / a.entry - 1) * 100 : null)} /></b></span>
                </div>
                <div className="uoa-foot sq-muted">{a.rule_why || a.status} · <Num v={`${dday(a.at)} ${hhmm(a.at)}`} /></div>
              </li>
            ))}
          </ul>
        )}
        {list.length > 30 && <button type="button" className="btn-ghost uoa-more" onClick={() => setMore(m => !m)}>{more ? "أقلّ" : `الكلّ (${list.length})`}</button>}
      </div>
    </div>
  );
}
