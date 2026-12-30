/* ══ صقر — الأداء ══ (‏D1036 بأمر المالك 2026-12-15: «أعِد تصميمَ تبويبات صقر كاملةً بواجهةٍ بسيطة» — ومثالُه تبويبُ «الصفقات»)
   خلاصةٌ واحدة: رأسُ المال المخصّص والنقدُ وصافي الربح والمراكزُ المفتوحة، ثمّ سطرٌ لكلّ مسارٍ بصفقاته ونتيجته، ومنحنى رأس المال. */
import { money, smoney, spct, tone, type SaqrState, type SPos, type SClosed } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;

type PathKey = "dip" | "rng" | "trend" | "fwd" | "gap" | "vol" | "hi52" | "other";
export const PATH_NAMES: Record<PathKey, string> = { dip: "مسار الارتداد", rng: "النطاق اليومي", trend: "قاعدة الاتّجاه", fwd: "المضاربة اليومية", gap: "مسار الفجوة", vol: "زخم الحجم", hi52: "مسار القمّة السنوية", other: "أوامر المالك وغيرها" };
export const pathOf = (p: SPos | SClosed): PathKey => (p.dip ? "dip" : p.rng ? "rng" : p.vol ? "vol" : p.fwd ? "fwd" : p.gap ? "gap" : p.trend ? "trend" : p.hi52 ? "hi52" : "other");   // ‏D1077

function Curve({ pts }: { pts: [string, number][] }) {
  if (pts.length < 2) return null;
  const v = pts.map(p => p[1]), lo = Math.min(...v), hi = Math.max(...v), span = hi - lo || 1;
  const W = 320, H = 64;
  const d = v.map((y, i) => `${(i / (v.length - 1)) * W},${H - ((y - lo) / span) * (H - 6) - 3}`).join(" ");
  const up = v[v.length - 1] >= v[0];
  return (
    <svg className={"sqp-curve " + (up ? "pos" : "neg")} viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label="منحنى رأس المال" data-role="sqp-curve">
      <polyline points={`0,${H} ${d} ${W},${H}`} className="fill" />
      <polyline points={d} className="line" />
    </svg>
  );
}

export default function SaqrPerf({ s }: { s: SaqrState }) {
  const usd = money(s.ccy), susd = smoney(s.ccy);
  const net = s.equity - s.capital;
  const openVal = s.positions.reduce((a, p) => a + (p.value || 0), 0);
  const keys: PathKey[] = s.market === "sa" ? ["hi52", "other"] : ["dip", "rng", "fwd", "gap", "vol", "trend", "other"];   // ‏D1098 · ‏D1077   // ‏D1062: مساراتُ كلِّ سوق
  const rows = keys.map(k => {
    const op = s.positions.filter(p => pathOf(p) === k), cl = s.closed.filter(c => pathOf(c) === k);
    const wins = cl.filter(c => c.pl > 0).length;
    /* ‏D1055 (المالك: «السجلُّ عند الإعادة يُحفظ في الأرشيف وليس ظاهراً — أنت تقيسه وتراه، وبالواجهة مخفيّ»): المحفظةُ الجديدة اختبارٌ واقعيّ
       بصفقاتها وحدها، وسجلُّ المسارات عبر كلّ محفظةٍ للقياس في الخادم */
    return { k, on: k === "other" ? null : !!(s.settings as any)?.[k], open: op.length, closed: cl.length, wins,
      real: cl.reduce((a, c) => a + c.pl, 0), unreal: op.reduce((a, p) => a + p.pl, 0),
      avg: cl.length ? cl.reduce((a, c) => a + (c.pl_pct || 0), 0) / cl.length : null };
  }).filter(r => r.k === "dip" || r.k === "hi52" || r.on || r.open || r.closed);   // ‏D1098: والموقوفُ بلا صفقاتٍ لا سطرَ له
  return (
    <section className="sqp" data-role="sqp">
      <div className="sqp-sum">
        <div className="sqp-fig card"><span className="sqp-lab">رأس المال المخصّص</span><b><Num v={usd(s.capital, 0)} /></b></div>
        <div className="sqp-fig card"><span className="sqp-lab">النقد</span><b><Num v={usd(s.cash, 0)} /></b></div>
        <div className="sqp-fig card" data-role="sqp-net"><span className="sqp-lab">صافي الربح</span>
          <b className={tone(net)}><Num v={susd(net)} /></b><small className={tone(s.pl_pct)}><Num v={spct(s.pl_pct)} /></small></div>
        <div className="sqp-fig card"><span className="sqp-lab">المراكز المفتوحة</span><b><Num v={`${s.positions.length}`} /></b><small><Num v={usd(openVal, 0)} /></small></div>
      </div>
      <Curve pts={s.equity_curve || []} />
      <h3 className="sq-sec-h">المسارات</h3>
      <ul className="sqp-paths">
        {rows.map(r => (
          <li key={r.k} className="sqp-path card" data-role="sqp-path" data-path={r.k}>
            <div className="sqp-ph">
              <b>{PATH_NAMES[r.k]}</b>
              {r.on != null && <span className={"sq-pill " + (r.on ? "s-open" : "s-closed")}>{r.on ? "مفعَّل" : "موقوف"}</span>}
              <span className={"sqp-real " + tone(r.real + r.unreal)}><Num v={susd(r.real + r.unreal)} /></span>
            </div>
            <dl className="sqp-facts">
              <div><dt>مفتوحة</dt><dd><Num v={`${r.open}`} /></dd></div>
              <div><dt>مغلقة</dt><dd><Num v={`${r.closed}`} /></dd></div>
              <div><dt>نسبة الفوز</dt><dd><Num v={r.closed ? `${Math.round((r.wins / r.closed) * 100)}%` : "—"} /></dd></div>
              <div><dt>متوسط الصفقة</dt><dd className={tone(r.avg)}><Num v={spct(r.avg)} /></dd></div>
            </dl>
          </li>
        ))}
      </ul>
      {!s.closed.length && <div className="sj-empty card" data-role="sqp-empty">لا توجد صفقات مغلقة حالياً.</div>}
    </section>
  );
}
