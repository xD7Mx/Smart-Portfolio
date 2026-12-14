/* ══ الصفقاتُ غير الاعتيادية ══ (‏D1014 بأمر المالك 2026-12-11)
   «جمعتُ هذه المعلومات من المنافس ووجدتُها بسيطةً جدّاً ونحن لدينا كلُّ القوة»: لوحةُ المنافس تعرض أعلى ما بلغه كلُّ تنبيه — والذروةُ ليست ربحاً.
   فهنا الاثنان معاً لكلّ تنبيهٍ حتى انتهائه: الذروةُ التي بلغها، والمحقَّقُ بقاعدةٍ معلنة (جنيٌ ووقفٌ وإلّا البيعُ يومَ الانتهاء)، ونسبةُ الفوز —
   مقسومةً شراءً وبيعاً وشركاتٍ وصناديق. والراصدُ في الخادم (‏services/uoa) كلَّ ربع ساعةٍ في الجلسة الأمريكية. */
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Activity, Copy, Check, LineChart, Sunrise } from "lucide-react";
import { copyText } from "../../lib/symbols";
import { marketApi } from "../../services/api";
import { dday, hhmm } from "./saqr";

type Alert = { contract: string; symbol: string; type: "call" | "put"; strike: number; expiry: string; dte?: number; date: string; at: string;
  vol: number; oi: number; prem: number; entry: number; peak: number; peak_pct: number; cur: number; status: string;
  rule_pct?: number | null; rule_why?: string; etf?: boolean; src?: "live" | "hist"; bucket?: "dte1" | "dte14" | "dte60"; reg?: "with" | "against" | null };
type Cell = { tp: number; sl: number | null; n: number; win: number | null; avg: number | null; n_all?: number; win_all?: number | null; avg_all?: number | null };
type Part = { n: number; open: number; peak: Record<string, number>; max_peak: number; rule_n: number; rule_win: number | null; rule_avg: number | null; grid?: Cell[] };
type PK = "all" | "call" | "put" | "company" | "etf" | "dte1" | "dte14" | "dte60" | "live" | "hist" | "with" | "against";
type View = { at?: string | null; rule: { tp: number; sl: number; cost?: number }; criteria: { max_dte: number; min_vol: number; vol_oi: number; min_prem: number; hist_dte?: number };
  stats: Record<PK, Part>; alerts: Alert[]; regime?: string | null; scope?: { core: number; wide: number }; bf?: { done: number; total: number; found: number; at?: string | null } };

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const sg = (v: number | null | undefined) => (v == null ? "—" : (v > 0 ? "+" : "") + v.toFixed(1) + "%");
const tn = (v: number | null | undefined) => (v == null || v === 0 ? "" : v > 0 ? "pos" : "neg");
const kfmt = (v: number) => (v >= 1e6 ? (v / 1e6).toFixed(1) + "M" : v >= 1e3 ? Math.round(v / 1e3) + "K" : String(v));
/* ‏D1016: والأقسامُ بالأجل (يومٌ فأقلّ · حتى أسبوعين · حتى شهرين) وبالمصدر (حيّ · من الماضي) — كقسمة المنافس «نفس اليوم · انتهاءٌ لاحق» */
const PARTS: [PK, string][] = [["all", "الكلّ"], ["call", "شراء"], ["put", "بيع"], ["company", "شركات"], ["etf", "صناديق"],
  ["dte1", "يومٌ فأقلّ"], ["dte14", "حتى أسبوعين"], ["dte60", "حتى شهرين"], ["live", "حيّ"], ["hist", "من الماضي"],
  ["with", "مع السوق"], ["against", "عكس السوق"]];   /* ‏D1024: مع اتّجاه السوق يومَ التنبيه (شراءٌ في صاعد · بيعٌ في هابط) أو عكسَه */
const inPart = (a: Alert, k: PK) => k === "all" || (k === "call" || k === "put" ? a.type === k : k === "etf" ? !!a.etf : k === "company" ? !a.etf
  : k === "live" || k === "hist" ? (a.src || "live") === k : k === "with" || k === "against" ? a.reg === k : a.bucket === k);

/* ‏D1018 (المالك: «السوقُ الأمريكيُّ أصبح 23 ساعة… يتحضّر ويتجهّز قبل بدء الجلسة لاكتشاف الأرباح أين تكمن في اتّجاه الفرصة»):
   خطّةُ ما قبل الافتتاح — ما اتّفق عليه شاهدان فأكثر (الفجوة · التدفّق غير الاعتياديّ · فرصة صقر) باتّجاهه وأسبابه */
type PlanItem = { symbol: string; name?: string | null; side: "long" | "short"; votes: number; gap?: number | null; flow: number; opp: boolean; earnings: boolean; why: string[] };
type NewsEv = { event: string; strength: number; up: { s: string; why: string }[]; down: { s: string; why: string }[] };
type Plan = { at?: string | null; date?: string | null; read: number; items: PlanItem[]; events?: NewsEv[] };
function PreSession({ open }: { open: (s: string) => void }) {
  const q = useQuery({ queryKey: ["saqr-presession"], queryFn: () => marketApi.saqrPresession().then(r => r.data.data as Plan), refetchInterval: 300_000 });
  const p = q.data;
  if (!p || !Array.isArray(p.items)) return null;
  return (
    <div className="sq-card card card-rise" data-role="uoa-plan">
      <h4><Sunrise size={15} /> خطّةُ ما قبل الافتتاح
        <span className="sq-muted">{p.at ? <>أُعدّت <Num v={`${dday(p.at)} ${hhmm(p.at)}`} /> من <Num v={String(p.read)} /> رمزاً</> : "تُعدّ قبل افتتاح الجلسة الأمريكية"}</span></h4>
      {p.items.length === 0 ? <p className="sq-muted">لا اتّفاقَ بين شاهدين على اتّجاهٍ اليوم حتى الآن.</p> : (
        <ul className="uoa-plan">
          {p.items.slice(0, 12).map(x => (
            <li key={x.symbol} className="uoa-pi" data-side={x.side}>
              <div className="uoa-id">
                <button type="button" className="uoa-sym" onClick={() => open(x.symbol)} aria-label={`افتح رسم ${x.symbol}`}><LineChart size={13} /><Num v={x.symbol} /></button>
                <span className={"uoa-side " + (x.side === "long" ? "call" : "put")}>{x.side === "long" ? "صعود" : "هبوط"}</span>
                <span className="uoa-votes" title="عددُ الشهود المتّفقة"><Num v={`${x.votes}/3`} /></span>
                {x.earnings && <span className="uoa-src">نتائجُ اليوم</span>}
              </div>
              <p className="uoa-why">{x.why.join(" · ")}</p>
            </li>
          ))}
        </ul>
      )}
      {/* ‏D1019 (المالك: «محيطاً بجميع أخبار الرموز… ويعرف من المستفيدُ من الخبر ومن غيرُ المستفيد»): أحداثُ اليوم بمستفيديها ومتضرّريها */}
      {(p.events || []).length > 0 && (
        <details className="uoa-news" data-role="uoa-news">
          <summary>المستفيدون والمتضرّرون من أخبار اليوم <Num v={String(p.events!.length)} className="uoa-cnt" /></summary>
          <ul>
            {p.events!.slice(0, 10).map((e, i) => (
              <li key={i} className="uoa-ev">
                <p className="uoa-ev-t">{e.event}</p>
                {e.up.length > 0 && <p className="uoa-ev-l pos"><b>المستفيد</b> {e.up.map(x => <span key={x.s} title={x.why}><Num v={x.s} /></span>)}</p>}
                {e.down.length > 0 && <p className="uoa-ev-l neg"><b>المتضرّر</b> {e.down.map(x => <span key={x.s} title={x.why}><Num v={x.s} /></span>)}</p>}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

export default function SaqrUnusual() {
  const nav = useNavigate();
  const q = useQuery({ queryKey: ["saqr-unusual"], queryFn: () => marketApi.saqrUnusual().then(r => r.data.data as View), refetchInterval: 60_000 });
  const [part, setPart] = useState<PK>("all");
  const [more, setMore] = useState(false);
  const [copied, setCopied] = useState("");
  const v = q.data;
  const list = useMemo(() => (v?.alerts || []).filter(a => inPart(a, part)), [v, part]);
  if (q.isLoading) return <div className="h-40 skeleton rounded-xl" />;
  if (!v) return <div className="sq-card card" data-role="uoa"><p className="sq-muted">غير متوفّر الآن.</p></div>;
  const s = v.stats[part] || v.stats.all;
  const grid = s.grid || [];
  /* ‏D1022: الحكمُ على الكلّ (المحسومُ بنتيجته والقائمُ بسعره الآن) — لا على المحسوم وحده، فقانونٌ بلا وقفٍ لا يبدو رابحاً لأنّ خاسريه لم يُغلقوا */
  const best = grid.filter(c => (c.n_all ?? c.n) >= 5 && (c.avg_all ?? c.avg) != null).sort((a, b) => ((b.avg_all ?? b.avg) || 0) - ((a.avg_all ?? a.avg) || 0))[0];
  const shown = more ? list : list.slice(0, 30);
  const copy = (c: string) => { copyText(c); setCopied(c); setTimeout(() => setCopied(""), 1400); };
  const openChart = (sym: string) => { try { localStorage.setItem("sp_room_symbol", sym); } catch { /* */ } nav("/watchlist"); };

  return (
    <div className="uoa" data-role="uoa">
      <PreSession open={openChart} />
      <div className="sq-card card card-rise">
        <h4><Activity size={15} /> الصفقاتُ غير الاعتيادية
          <span className="sq-muted">آخرُ رصد <Num v={v.at ? `${dday(v.at)} ${hhmm(v.at)}` : "—"} /></span></h4>
        {/* ‏D1017 (المالك: «المنافسُ وصل ‎1800+‎… كلّما زاد نطاقُ المسح صارت الفرصُ متوفّرةً بكثرة»): نطاقُ المسح معلَنٌ بعدده */}
        {v.regime && <p className="uoa-scope" data-role="uoa-regime">اتّجاهُ السوق اليوم (‏SPY): <b>{v.regime === "up" ? "صاعد" : v.regime === "down" ? "هابط" : "متذبذب"}</b></p>}
        <p className="uoa-scope" data-role="uoa-scope"><Num v={String(v.scope?.core ?? 40)} /> رمزاً كلَّ نصف ساعة
          {(v.scope?.wide ?? 0) > 0 ? <> · ومسحٌ واسعٌ لـ<Num v={String(v.scope!.wide)} /> رمزاً مرّتين في الجلسة</> : " · والمسحُ الواسعُ مرّتين في الجلسة"}</p>
        <div className="uoa-crit">
          <span><b>الشرط</b> أجلٌ حتى <Num v={String(v.criteria.max_dte)} /> يوماً · حجمٌ من <Num v={String(v.criteria.min_vol)} /> يبلغ ضعفَي العقود القائمة · قيمةٌ من <Num v={"$" + kfmt(v.criteria.min_prem)} /></span>
          <span><b>القاعدة</b> جنيٌ عند <Num v={"+" + v.rule.tp + "%"} /> · وقفٌ عند <Num v={v.rule.sl + "%"} /> · وإلّا البيعُ يومَ الانتهاء
            {v.rule.cost != null && <> · بعد فارق تنفيذٍ <Num v={v.rule.cost + "%"} /> لكلّ جهة</>}</span>
          {v.bf && <span data-role="uoa-bf"><b>من الماضي</b> <Num v={String(v.bf.found)} /> تنبيهاً من <Num v={`${v.bf.done}/${v.bf.total}`} /> رمزاً
            {v.bf.done < v.bf.total ? " · يكتمل ليلاً بحصّة المصدر" : ""} · المصدرُ يحفظ العقودَ القائمة وحدها</span>}
        </div>
        <nav className="seg inline-flex uoa-parts" role="tablist" aria-label="تقسيم النتائج">
          {PARTS.filter(([k]) => v.stats[k]).map(([k, t]) => (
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
        {grid.length > 0 && (
          <div className="uoa-grid" data-role="uoa-grid">
            <small>محاكاةُ الأهداف — متوسّطُ الربح لكلّ صفقة <span className="sq-muted">(الكلّ: المحسومُ بنتيجته والقائمُ بسعره الآن · ونسبةُ الفوز · والعدد)</span></small>
            <div className="uoa-tbl">
              <table>
                <thead><tr><th>الهدف</th><th>بلا وقف</th><th>وقف <Num v="-35%" /></th><th>وقف <Num v="-50%" /></th></tr></thead>
                <tbody>
                  {[30, 40, 50, 100].map(tp => (
                    <tr key={tp}><th><Num v={"+" + tp + "%"} /></th>
                      {[null, -35, -50].map(sl => { const c = grid.find(x => x.tp === tp && x.sl === sl);
                        const on = !!best && best.tp === tp && best.sl === sl;
                        return <td key={String(sl)} className={on ? "best" : ""} data-tp={tp} data-sl={String(sl)}>
                          <b className={tn(c?.avg_all ?? c?.avg)}><Num v={sg(c?.avg_all ?? c?.avg)} /></b>
                          <span className="sq-muted"><Num v={(c?.win_all ?? c?.win) == null ? "—" : (c!.win_all ?? c!.win)!.toFixed(0) + "%"} /> · <Num v={String(c?.n_all ?? c?.n ?? 0)} /></span></td>; })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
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
                  {a.src === "hist" && <span className="uoa-src" data-role="uoa-src">من الماضي</span>}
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
