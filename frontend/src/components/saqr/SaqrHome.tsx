/* ══ ‏D1104 «المحفظة» في صقر الأمريكيّ ══ (المالك 2026-12-22: «واجهةٌ بسيطةٌ جديدةٌ ونظيفةٌ وواضحة» و«لا يكاد يمرّ يومٌ أو نهايةُ أسبوعٍ إلا وبنسبةٍ
   خضراء») — قيمتُها وصافي ربحها أوّلاً، ثمّ صفقةُ اليوم ببطاقتها، ثمّ منحناها ولونُ كلّ أسبوعٍ بعائده.
   ‏D1232 (المالك 2026-12-30: «أعد تصميم محفظة صقر وخليها محفظة بواجهة أبسط»): والأهدافُ والأرقامُ مطويّتان، ومقارنةُ الخطط خرجت إلى الأرشيف. */
import { useMemo, useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Banknote, Check, Pencil, PieChart, ListChecks, Receipt, Target, Wallet, type LucideIcon } from "lucide-react";
import { TradeDeal } from "./SaqrDeal";
import Fold from "./SaqrFold";
import { marketApi } from "../../services/api";
import { latin } from "../../lib/symbols";
import { money, smoney, spct, dday, nyDay, tone, type SaqrState, type SAim, type SWeek } from "./saqr";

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
      <div className="su-curve-x" dir="ltr"><Num v={dday(g.from)} /><Num v={dday(g.to)} /></div>
    </div>
  );
}

/* ‏D1237 (المالك 2026-12-30): «احذف هدف الأسبوع وهدف اليوم وهدف الشهر، وخلي تبويب الأهداف بنفس التصميم قابلاً لتعديل الاسم والرقم، ولم أجد فيه إلا الهدف الأول» —
   أهدافُه الثلاثةُ معاً، لكلٍّ اسمُه ورقمُه ومحطّتان قبله، والقلمُ يفتح حقليه تحت عنوانه */
function Aim({ a, eq, next, usd, put }: { a: SAim; eq: number; next?: number; usd: (v: number) => string; put?: (x: { name: string; amount: string }) => Promise<unknown> }) {
  const [open, setOpen] = useState(false), [name, setName] = useState(a.name), [num, setNum] = useState(`${a.amount}`);
  const save = useMutation({ mutationFn: () => put!({ name, amount: num }), onSuccess: () => setOpen(false) });
  const toggle = () => { if (!open) { setName(a.name); setNum(`${a.amount}`); save.reset(); } setOpen(!open); };
  return (
    <section className="su-aim" data-role="su-aim" data-edit={open ? "1" : "0"} data-done={eq >= a.amount ? "1" : undefined}>
      <header><h4>{a.name}</h4>
        {put && <button type="button" className="su-aim-p" aria-label={`تعديل ${a.name}`} aria-expanded={open} onClick={toggle} data-role="su-aim-edit"><Pencil size={15} aria-hidden /></button>}
        <b data-role="su-aim-v"><Num v={usd(a.amount)} /></b></header>
      {put && <form className="su-aim-f" onSubmit={e => { e.preventDefault(); if (open && num && !save.isPending) save.mutate(); }} data-role="su-aim-form"><div><div className="su-aim-g">
        <label><span className="su-lab">الاسم</span><input className="sp-in" type="text" dir="auto" maxLength={24} value={name} onChange={e => setName(e.target.value)} data-role="su-aim-name" /></label>
        <label><span className="su-lab">الرقم</span><input className="sp-in" type="text" inputMode="numeric" dir="ltr" value={num} onChange={e => setNum(latin(e.target.value).replace(/\D/g, "").slice(0, 10))} data-role="su-aim-num" /></label>
        <span><button type="submit" className="btn-primary sq-btn" disabled={save.isPending || !num} data-role="su-aim-save"><Check size={14} aria-hidden /> حفظ</button>
          <button type="button" className="btn-ghost sq-btn" onClick={toggle} data-role="su-aim-no">إلغاء</button></span>
        {save.isError && <p className="sp-err" role="alert" data-role="su-aim-err">{(save.error as any)?.response?.data?.detail || "تعذّر الحفظ، والهدف كما كان."}</p>}
      </div></div></form>}
      <ol className="su-rungs" data-role="su-rungs" aria-label={`محطات ${a.name}`}>
        {a.marks.map((v, k) => <li key={k} data-role="su-rung" data-next={v === next ? "1" : undefined} data-done={eq >= v ? "1" : undefined}>
          <i aria-hidden><i style={{ width: `${Math.max(0, Math.min(1, eq / v)) * 100}%` }} /></i><b><Num v={usd(v)} /></b></li>)}
      </ol>
    </section>
  );
}

export function Goals({ aims, eq, ccy, edit }: { aims: SAim[]; eq: number; ccy: string; edit?: boolean }) {
  const qc = useQueryClient(), usd = (v: number) => money(ccy)(v, 0), next = aims.flatMap(a => a.marks).filter(v => v > eq).sort((a, b) => a - b)[0];
  const put = (i: number) => async (x: { name: string; amount: string }) => {
    const r = await marketApi.saqrSettings({ aims: aims.map((a, k) => (k === i ? x : { name: a.name, amount: a.amount })) }, "us");
    qc.setQueryData(["saqr", "us"], r.data.data);
  };
  return (
    <Fold title="الأهداف" role="su-aims" note={next != null && <span data-role="su-goal-left">يبقى <Num v={usd(next - eq)} /> حتى <Num v={usd(next)} /></span>}>
      <div className="su-goals" data-role="su-goals">{aims.map((a, i) => <Aim key={i} a={a} eq={eq} next={next} usd={usd} put={edit ? put(i) : undefined} />)}</div>
    </Fold>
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

export default function SaqrHome({ s, onTrades, owner }: { s: SaqrState; onTrades: () => void; owner?: boolean }) {
  const usd = money(s.ccy), susd = smoney(s.ccy), net = s.equity - s.capital;
  const val = s.positions.reduce((a, p) => a + (p.value || 0), 0), day = nyDay(), sold = s.closed.filter(c => c.day?.startsWith(day));
  return (
    <div className="su-home" data-role="su-home">
      <section className="su-val" data-role="su-val">
        <div className="su-val-m"><span className="su-lab">قيمة المحفظة</span><b data-role="su-equity"><Num v={usd(s.equity)} /></b></div>
        {/* ‏D1234 (المالك 2026-12-30: «احذف كلمة صافي الربح 30/12 لا أريدها»): الرقمُ وحدَه بلونه، واسمُه لقارئ الشاشة */}
        <div className="su-val-n" data-role="su-net" role="group" aria-label="صافي الربح"><b className={tone(net)}><Num v={susd(net)} /> <Num v={spct(s.pl_pct)} className="su-sub" /></b></div>
      </section>
      {/* ‏D1232 (المالك 2026-12-30: «بطاقة الترشيح هذه تكون للصفقات وليس للخطط عندما نشتري صفقة»): المفتوحُ، وما بِيع اليومَ حتى آخر يومه — وبلا صفقةٍ لا بطاقة */}
      {s.positions.length + sold.length > 0 && <div className="sj-list" data-role="su-contracts">
        {s.positions.map(p => <TradeDeal key={p.id} p={p} ccy={s.ccy}>{!p.rng && <button type="button" className="su-more" onClick={onTrades} data-role="su-go-manage">إدارة المركز</button>}</TradeDeal>)}
        {sold.map(c => <TradeDeal key={c.id + c.closed} p={c} ccy={s.ccy} />)}
      </div>}
      <SuCurve pts={s.equity_curve || []} base={s.capital} />
      <Weeks rows={s.weeks || []} />
      <div className="su-folds">
        {!!s.goals?.aims?.length && <Goals aims={s.goals.aims} eq={s.equity} ccy={s.ccy} edit={owner} />}
        <Fold title="أرقام المحفظة" note={<>النقد <Num v={usd(s.cash)} /></>} role="su-figs">
          <dl className="su-facts su-fic" data-role="su-facts">
            <Fact I={Banknote} k="النقد"><Num v={usd(s.cash)} /></Fact>
            <Fact I={PieChart} k="في السوق"><Num v={usd(val)} /></Fact>
            <Fact I={Wallet} k="رأس المال المخصّص"><Num v={usd(s.capital)} /></Fact>
            <Fact I={ListChecks} k="الصفقات المغلقة"><Num v={`${s.n_closed}`} /></Fact>
            <Fact I={Target} k="نسبة الفوز">{s.win_rate == null ? <span className="su-na">غير متوفّر</span> : <Num v={`${s.win_rate.toFixed(0)}%`} />}</Fact>
            <Fact I={Receipt} k="العمولات"><Num v={usd(s.fees)} /></Fact>
          </dl>
        </Fold>
      </div>
    </div>
  );
}
