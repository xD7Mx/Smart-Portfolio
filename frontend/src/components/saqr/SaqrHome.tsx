/* ══ ‏D1104 «المحفظة» في صقر الأمريكيّ ══ (المالك 2026-12-22: «واجهةٌ بسيطةٌ جديدةٌ ونظيفةٌ وواضحة» و«لا يكاد يمرّ يومٌ أو نهايةُ أسبوعٍ إلا وبنسبةٍ
   خضراء») — قيمتُها وصافي ربحها أوّلاً، ثمّ منحناها منذ بدايتها، ثمّ مقياسُ المالك نفسُه: لونُ كلّ أسبوعٍ بعائده، ثمّ ستّةُ أرقامٍ لا غير. */
import { useMemo, type ReactNode } from "react";
import { Banknote, Check, PieChart, ChevronLeft, ListChecks, Receipt, Target, Wallet, type LucideIcon } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import { Lead, Plans } from "./SaqrPlans";
import { money, smoney, spct, dday, tone, sharesOf, SPX, type SaqrState, type SGoal, type SGoals, type SWeek } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;

/** منحنى القيمة على الزمن لا على ترتيب النقاط، وخطُّ رأس المال تحته */
export function SuCurve({ pts, base }: { pts: [string, number][]; base: number }) {
  const g = useMemo(() => {
    const p = pts.map(([t, v]) => [new Date(t).getTime(), v] as [number, number]).filter(x => isFinite(x[0]) && isFinite(x[1]));
    if (p.length < 2 || p[p.length - 1][0] <= p[0][0]) return null;
    const W = 600, H = 132, t0 = p[0][0], t1 = p[p.length - 1][0], v = p.map(x => x[1]);
    const lo = Math.min(base, ...v), hi = Math.max(base, ...v), pad = (hi - lo) * 0.08 || base * 0.01 || 1;
    const x = (t: number) => ((t - t0) / (t1 - t0)) * W, y = (z: number) => H - ((z - lo + pad) / (hi - lo + 2 * pad)) * H;
    const d = p.map(([t, z], i) => `${i ? "L" : "M"}${x(t).toFixed(1)},${y(z).toFixed(1)}`).join(" ");
    return { W, H, d, by: y(base), ex: (x(t1) / W) * 100, ey: (y(v[v.length - 1]) / H) * 100, up: v[v.length - 1] >= base, from: pts[0][0], to: pts[pts.length - 1][0] };
  }, [pts, base]);
  if (!g) return null;
  return (
    <div className={"su-curve " + (g.up ? "pos" : "neg")} data-role="su-curve" data-up={g.up ? "1" : "0"}>
      <div className="su-curve-b" dir="ltr">
        <svg viewBox={`0 0 ${g.W} ${g.H}`} preserveAspectRatio="none" role="img" aria-label="منحنى قيمة المحفظة منذ بدايتها">
          <path d={`${g.d} L${g.W},${g.H} L0,${g.H} Z`} className="area" />
          <line x1="0" x2={g.W} y1={g.by} y2={g.by} className="base" />
          <path d={g.d} className="line" />
        </svg>
        <i className="end" style={{ left: `${g.ex}%`, top: `${g.ey}%` }} aria-hidden />
      </div>
      <div className="su-curve-x" dir="ltr"><Num v={dday(g.from)} /><span dir="rtl">الخط المتقطّع رأس المال</span><Num v={dday(g.to)} /></div>
    </div>
  );
}

const up = (v: number) => `+${v.toLocaleString("en-US")}%`;
/** نصيبُ ما تحقّق بين آخر درجةٍ بُلغت والتي تليها */
const filled = (g: SGoal) => (g.pct == null ? 0 : Math.max(0, Math.min(1, (g.pct - g.was) / (g.next - g.was))) * 100);
const Hit = ({ v }: { v: number }) => <span className="su-hit"><Check size={13} aria-hidden /> تحقّق <Num v={up(v)} /></span>;

/** سلّمُ الأهداف (المالك 2026-12-22: «تبدأ من ‎+30٪… وبلا حدودٍ للنسبة العليا») — سلّمُ المحفظة كلِّها، وتحته هدفا أسبوعها وشهرها (‏D1144) وهدفُ صفقة يومها.
    كلُّ درجةٍ تُبلغ تظهر التي تليها وحدها، ولا درجةَ أخيرة */
export function Goals({ g, ccy }: { g: SGoals; ccy: string }) {
  const usd = money(ccy), t = g.total;
  const one = (k: "week" | "month" | "day", x: SGoal, name: string, txt: ReactNode) => (
    <div className="su-goal" data-role="su-goal" data-k={k} data-was={x.was}>
      <span className="su-lab">{name}</span><b className="su-goal-t"><Num v={x.value != null ? usd(x.value) : up(x.next)} /></b>
      <i className="su-goal-b" aria-hidden><i style={{ width: `${filled(x)}%` }} /></i>
      <span className="su-goal-n">{txt}{x.left != null && <span>يبقى <Num v={usd(x.left)} /></span>}{x.was > 0 && <Hit v={x.was} />}</span>
    </div>
  );
  const now = (x: SGoal, of: string) => <span><b className={tone(x.pct)}><Num v={spct(x.pct)} /></b> {of}</span>;
  return (
    <section className="su-sec su-goals" data-role="su-goals" data-was={t.was}>
      <header className="su-h"><h3>الأهداف</h3>
        <span className="su-note" data-role="su-goal-left">{t.was > 0 && <Hit v={t.was} />}{t.left != null && t.value != null && <>يبقى <Num v={usd(t.left)} /> حتى <Num v={usd(t.value)} /></>}</span></header>
      <ol className="su-rungs" data-role="su-rungs" aria-label="سلّم أهداف المحفظة">
        {(t.steps || [t.next]).map((x, i) => <li key={x} data-role="su-rung" data-next={i ? undefined : "1"}><i aria-hidden><i style={{ width: `${i ? 0 : filled(t)}%` }} /></i><b><Num v={up(x)} /></b></li>)}
      </ol>
      <div className="su-goals2">
        {one("week", g.week, "هدف الأسبوع", now(g.week, "هذا الأسبوع"))}
        {g.month && one("month", g.month, "هدف الشهر", now(g.month, "هذا الشهر"))}
        {one("day", g.day, "هدف اليوم", g.day.n ? now(g.day, g.day.open ? "على المركز المفتوح" : "على صفقة اليوم") : <span>لا توجد صفقة اليوم</span>)}
      </div>
    </section>
  );
}

/** مقياسُ المالك: عمودٌ لكلّ أسبوع — أخضرُ فوق الخطّ وأحمرُ تحته، والهادئُ على الخطّ */
export function Weeks({ rows }: { rows: SWeek[] }) {
  const w = rows.slice(-12);
  if (!w.length) return null;
  const top = Math.max(1, ...w.map(x => Math.abs(x.pct || 0)));
  const green = rows.filter(x => (x.pct || 0) > 0).length, red = rows.filter(x => (x.pct || 0) < 0).length;
  return (
    <section className="su-sec" data-role="su-weeks">
      <header className="su-h"><h3>الأسابيع</h3>
        <span className="su-note" data-role="su-weeks-n">رابحة <Num v={`${green}`} className={green ? "pos" : ""} /> · خاسرة <Num v={`${red}`} className={red ? "neg" : ""} /> · هادئة <Num v={`${rows.length - green - red}`} /></span></header>
      <ol className="su-weeks">
        {w.map(x => {
          const p = x.pct || 0;
          return (
            <li key={x.from} data-role="su-week" data-tone={tone(x.pct) || "flat"} title={`${dday(x.from)} – ${dday(x.to)}`}>
              <span className="bar" aria-hidden><i style={{ height: `${p ? Math.max(8, (Math.abs(p) / top) * 50) : 0}%` }} /></span>
              <b><Num v={spct(x.pct)} /></b><small>{x.now ? "الآن" : <Num v={dday(x.to)} />}</small>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/* ‏D1168 (المالك 2026-12-24: «اجعل محفظة صقر تظهر أيقوناتٍ مثل محفظة الوسيط لإعطاء هويّةٍ بصريةٍ أجمل»): لكلّ رقمٍ أيقونتُه، ولكلّ مركزٍ شعارُ أصله */
const Fact = ({ I, k, children }: { I: LucideIcon; k: string; children: ReactNode }) => <div><span className="bk-ic" aria-hidden><I size={18} /></span><dt>{k}</dt><dd>{children}</dd></div>;

export default function SaqrHome({ s, onTrades }: { s: SaqrState; onTrades: () => void }) {
  const usd = money(s.ccy), susd = smoney(s.ccy), net = s.equity - s.capital;
  const val = s.positions.reduce((a, p) => a + (p.value || 0), 0);
  return (
    <div className="su-home" data-role="su-home">
      <section className="su-val" data-role="su-val">
        <div className="su-val-m"><span className="su-lab">قيمة المحفظة</span><b data-role="su-equity"><Num v={usd(s.equity)} /></b></div>
        <div className="su-val-n" data-role="su-net"><span className="su-lab">صافي الربح منذ <Num v={dday(s.started)} /></span>
          <b className={tone(net)}><Num v={susd(net)} /> <Num v={spct(s.pl_pct)} className="su-sub" /></b></div>
      </section>
      {s.goals && <Goals g={s.goals} ccy={s.ccy} />}
      <SuCurve pts={s.equity_curve || []} base={s.capital} />
      {s.positions.map(p => (
        <button key={p.id} type="button" className="su-openrow" onClick={onTrades} data-role="su-openrow">
          <CompanyLogo symbol={p.rng ? "^GSPC" : p.symbol} size={36} /><b><Num v={p.rng ? SPX : p.symbol} /></b>
          <span className="su-note">{p.rng ? p.name : p.kind === "stock" ? <>{sharesOf(p.qty)[0] && <><Num v={sharesOf(p.qty)[0]} /> </>}{sharesOf(p.qty)[1]}</> : <><Num v={`${p.qty}`} /> عقد</>} · مركز مفتوح</span>
          <b className={"su-end " + tone(p.pl)}><Num v={susd(p.pl)} /> <Num v={spct(p.pl_pct)} className="su-sub" /></b><ChevronLeft size={16} aria-hidden className="su-go" />
        </button>
      ))}
      {s.plans?.big && <Lead d={s.plans.big} m={s.rng} id="su" home usd={usd} susd={susd} />}
      {s.plans && <Plans d={s.plans.plans} by={s.sleeves?.plans ?? null} usd={usd} susd={susd} role="su-plans" />}
      <Weeks rows={s.weeks || []} />
      <dl className="su-facts su-fic" data-role="su-facts">
        <Fact I={Banknote} k="النقد"><Num v={usd(s.cash)} /></Fact>
        <Fact I={PieChart} k="في السوق"><Num v={usd(val)} /></Fact>
        <Fact I={Wallet} k="رأس المال المخصّص"><Num v={usd(s.capital)} /></Fact>
        <Fact I={ListChecks} k="الصفقات المغلقة"><Num v={`${s.n_closed}`} /></Fact>
        <Fact I={Target} k="نسبة الفوز">{s.win_rate == null ? <span className="su-na">غير متوفّر</span> : <Num v={`${s.win_rate.toFixed(0)}%`} />}</Fact>
        <Fact I={Receipt} k="العمولات"><Num v={usd(s.fees)} /></Fact>
      </dl>
    </div>
  );
}
