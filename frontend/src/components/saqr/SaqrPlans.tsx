/* ══ ‏D1170 الخططُ — لحساب الوسيط ولمحفظة صقر من ملفٍّ واحد ══ (المالك 2026-12-24: «اعطِ محفظة صقر نفس الحركة، لوحة مقارنة وخطط متعددة لنحاكي الحساب التجريبي»)
   القرارُ واحدٌ والعرضُ واحد: عند الوسيط لوحاتٌ بما نُفّذ، وفي محفظة صقر أقسامٌ بسعر السوق — ولكلٍّ دفترُه. */
import type { ReactNode } from "react";
import { Radar } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import SaqrEmblem from "./SaqrEmblem";
import Fold from "./SaqrFold";
import { optionTitle, dayMonth } from "../../lib/options";
import { money, smoney, spct, tone, type BigView, type CvdView, type FastView, type GoalView, type HuntView, type PlansView, type SaqrState, type Sleeves } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const NA = () => <span className="sqb-na">غير متوفّر</span>;
export const Idx = () => <CompanyLogo symbol="^GSPC" size={38} />;
type Cash = { usd: (v: number) => string; susd: (v: number) => string };
/* القسمُ لوحةٌ عند الوسيط، ومطويٌّ على رصيده في محفظة صقر */
const Box = ({ role, name, of, bare, children }: { role: string; name: ReactNode; of?: ReactNode; bare?: boolean; children: ReactNode }) => (bare
  ? <Fold title={name} note={of} role={role}><div className="su-plan">{children}</div></Fold>
  : <section className="bk-panel" data-role={role}><header className="su-h"><h3>{name}</h3>{of && <span className="bk-of">{of}</span>}</header>{children}</section>);
export const NIGHT: Record<string, string> = { retry: "قيد الإرسال", sent: "في السوق", held: "بانتظار الحسم", missed: "لم يُشترَ", refused: "رُفض", lost: "ليس في الحساب", done: "حُسم" };

/* ‏D1131 (المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… يقتنص عقوداً وتنجح بكلّ ثقة»): صيدُ رادارنا على الحساب التجريبيّ — عقدٌ كلَّ يومٍ على شركة، بثمنه وما بِيع به */
const HUNT: Record<string, string> = { new: "قيد الإرسال", sent: "قيد الشراء", open: "مفتوح", exits: "مفتوح", "open-noexit": "مفتوح", closing: "قيد البيع", unfilled: "لم يُشترَ", skipped: "فات وقته", error: "لم يكتمل" };
function Hunt({ d, usd, susd, role, name, bare, children }: Cash & { d: HuntView; role: string; name: string; bare?: boolean; children: ReactNode }) {
  return (
    <Box role={role} name={name} bare={bare} of={d.n > 0 && <><b className={tone(d.pl)}><Num v={susd(d.pl)} /></b> · رابحة <Num v={`${d.wins}`} /> من <Num v={`${d.n}`} /></>}>
      {d.rows.length > 0 && (
        <ul className="bk-rows" data-role={`${role}s`}>
          {d.rows.map(r => (
            <li key={`${r.date}-${r.sym}`} className="bk-row" data-state={r.state}>
              <CompanyLogo symbol={r.sym} size={38} />
              <span><b>{optionTitle({ root: r.sym, strike: r.strike, type: r.type === "put" ? "put" : "call", expiry: r.expiry })}</b>
                <small>{dayMonth(r.date)}{r.px != null && <> · الثمن <Num v={usd(r.px * 100)} /></>}</small></span>
              <span className="e">{r.pl != null && r.out != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>{r.end ? "انتهى بقيمة " : "بِيع بـ"}<Num v={usd(r.out * 100)} /></small></> : <small>{HUNT[r.state]}</small>}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="su-exit">{children}</p>
    </Box>
  );
}

/* ‏D1160 (المالك 2026-12-24: «لو كان أخضر يقدّم الكول على البوت أو العكس… ابنِ مسار CVD D7M»): رصيدُ الأخضر من 250$، ونتيجةُ الأحمر وحدَها، وآخرُ الأيّام بلونها */
function Cvd({ d, usd, susd, role, bare }: Cash & { d: CvdView; role: string; bare?: boolean }) {
  const sum = (s: CvdView["green"]) => s.n ? <><span className={tone(s.pl)}><Num v={susd(s.pl)} /></span><small>رابحة <Num v={`${s.wins}`} /> من <Num v={`${s.n}`} /></small></> : <small>لا صفقات بعد</small>;
  return (
    <Box role={role} name={<>مسار <Num v="CVD D7M" /></>} bare={bare} of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></>}>
      <dl className="su-facts sqb-cvd2" data-role={`${role}-sum`}>
        <div><dt><i className="sqb-hue green" aria-hidden />الأخضر</dt><dd>{sum(d.green)}</dd></div>
        <div><dt><i className="sqb-hue red" aria-hidden />الأحمر</dt><dd>{sum(d.red)}</dd></div>
      </dl>
      {d.rows.length > 0 && (
        <ul className="bk-rows" data-role={`${role}s`}>
          {d.rows.map(r => (
            <li key={`${r.date}-${r.side}`} className="bk-row" data-state={r.state}>
              {r.side === "green" ? <Idx /> : <CompanyLogo symbol="SPY" size={38} />}
              <span><b><i className={`sqb-hue ${r.side}`} aria-hidden />{r.side === "green" ? <><Num v="S&P 500" /> عند <Num v={r.k.toLocaleString("en-US")} /> فأعلى</> : <>بوت <Num v="SPY" /> عند <Num v={r.k.toLocaleString("en-US")} /></>}</b>
                <small>{dayMonth(r.date)}{r.by === "div" && <> · تباعد <Num v="RSI" /></>}{r.px != null && <> · {bare && r.side === "green" ? "الكلفة المحسوبة" : "الكلفة"} <Num v={usd(r.px * 100 * r.qty)} /></>}</small></span>
              <span className="e">{r.pl != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>{!r.paid ? "لم يدفع" : r.side === "green" ? <>دفع <Num v={usd(r.paid)} /></> : <>بِيع بـ<Num v={usd(r.paid)} /></>}</small></> : <small>{(r.side === "green" ? NIGHT : HUNT)[r.state]}</small>}</span>
            </li>
          ))}
        </ul>
      )}
      {d.past.length > 0 && (
        <Fold title="الدورات السابقة" note={<Num v={`${d.past.length}`} />} role={`${role}-past`}>
          <ul className="bk-rows">{d.past.map(p => <li key={p.n} className="bk-row flat"><span><b>الدورة <Num v={`${p.n}`} /></b><small>{ENDED[p.how]} · {dayMonth(p.end)}</small></span><span className="e">{p.value == null ? <NA /> : <b className={tone(p.value - d.start)}><Num v={usd(p.value)} /></b>}</span></li>)}</ul>
        </Fold>
      )}
      <p className="su-exit">{d.why || "الأخضر لون المؤشر قبل الظهر بتوقيت نيويورك، أو تباعد RSI مع الترند في أسبوع صاعد حتى الثانية، ويشتري عقدين على S&P 500 حتى الإغلاق. والأحمر عقد بوت واحد في أسبوع هابط، ونتيجته منفصلة عن الرصيد."}</p>
    </Box>
  );
}

/* ‏D1154 (المالك 2026-12-24: «شغّل الخطة السريعة على الحساب التجريبي»): مالُ الدورة بين بدايتها وهدفها، وجلساتُها الباقية، وآخرُ أوامرها ونتائجُ ما قبلها */
const ENDED: Record<string, string> = { goal: "بلغت الهدف", out: "نفد رصيدها", time: "انتهت جلساتها", lost: "انقطع الاتصال" };
/* أوامرُ عقدَي المؤشّر ليلةً ليلة، ونتائجُ الدورات السابقة — للخطّة السريعة وخطّة الأهداف */
function Nights({ rows, usd, susd, role, bare }: Cash & { rows: FastView["rows"]; role: string; bare?: boolean }) {
  return rows.length > 0 ? (
      <ul className="bk-rows" data-role={`${role}s`}>
        {rows.map(r => (
          <li key={r.date} className="bk-row" data-state={r.state}>
            <Idx />
            <span><b><Num v="S&P 500" /> عند <Num v={r.k.toLocaleString("en-US")} /> فأعلى</b>
              <small>جلسة {dayMonth(r.exp)}{r.px != null && <> · {bare ? "الكلفة المحسوبة" : "الكلفة"} <Num v={usd(r.px * 100 * r.qty)} /></>}</small></span>
            <span className="e">{r.pl != null ? <><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b><small>{r.paid ? <>دفع <Num v={usd(r.paid)} /></> : "لم يدفع"}</small></> : <small>{NIGHT[r.state]}</small>}</span>
          </li>
        ))}
      </ul>
  ) : null;
}
function Rounds({ d, usd }: { d: Pick<FastView, "past" | "start">; usd: Cash["usd"] }) {
  return d.past.length > 0 ? (
      <ul className="bk-rows" data-role="sqb-rounds">
        {d.past.map(r => (
          <li key={r.n} className="bk-row flat">
            <span><b>الدورة <Num v={`${r.n}`} /></b><small>{ENDED[r.how]} · {dayMonth(r.end)}</small></span>
            <span className="e">{r.value == null ? <NA /> : <b className={tone(r.value - d.start)}><Num v={usd(r.value)} /></b>}</span>
          </li>
        ))}
      </ul>
  ) : null;
}
function Fast({ d, usd, susd, role, bare }: Cash & { d: FastView; role: string; bare?: boolean }) {
  const at = Math.max(0, Math.min(1, d.value / d.goal));
  return (
    <Box role={role} name="الخطة السريعة" bare={bare} of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.goal)} /></>}>
      <div className="bk-run" role="img" aria-label={`رصيد الخطة ${usd(d.value)} من هدف ${usd(d.goal)}`}>
        <i style={{ transform: `scaleX(${at})` }} /><em style={{ insetInlineStart: `${(d.start / d.goal) * 100}%` }} /></div>
      <Nights rows={d.rows} usd={usd} susd={susd} role={role} bare={bare} />
      <Rounds d={d} usd={usd} />
      <p className="su-exit">{d.why || (d.on ? <>الدورة <Num v={`${d.n}`} />: بقيت <Num v={`${d.left}`} /> من <Num v={`${d.days}`} /> جلسة لبلوغ الهدف.</> : <>تبدأ الدورة <Num v={`${d.n}`} /> برصيد <Num v={usd(d.start)} /> قبيل إغلاق الجلسة القادمة.</>)}</p>
    </Box>
  );
}

/* ‏D1171 (المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق»): هدفُ الشهر يقود الشراء — الشريطُ من رصيد أوّل الشهر إلى هدفه، ثمّ الأشهرُ بنتيجتها */
const MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"];
const month = (m: string) => MONTHS[Number(m.slice(5, 7)) - 1];
function Goal({ d, usd, susd, role, bare }: Cash & { d: GoalView; role: string; bare?: boolean }) {
  const m = d.month, at = m.aim > m.base ? Math.max(0, Math.min(1, (d.value - m.base) / (m.aim - m.base))) : 0;
  return (
    <Box role={role} name="خطة الأهداف" bare={bare} of={<><b><Num v={usd(d.value)} /></b> · <span className={tone(m.pct)}><Num v={spct(m.pct)} /></span> هذا الشهر</>}>
      <dl className="su-facts sqb-cvd2" data-role={`${role}-month`}>
        <div><dt>هدف الشهر</dt><dd><Num v={usd(m.aim)} /></dd></div>
        <div><dt>{m.hit ? "الحال" : "يبقى"}</dt><dd>{m.hit ? "تحقق الهدف" : <Num v={usd(m.left)} />}</dd></div>
      </dl>
      <div className="bk-run" role="img" aria-label={`الرصيد ${usd(d.value)}، وهدف الشهر ${usd(m.aim)}`}><i style={{ transform: `scaleX(${at})` }} /></div>
      <Nights rows={d.rows} usd={usd} susd={susd} role={role} bare={bare} />
      {d.months.length > 0 && (
        <ul className="bk-rows" data-role={`${role}-months`}>
          {d.months.map(x => <li key={x.m} className="bk-row flat"><span><b>{month(x.m)}</b><small>{x.hit ? "تحقق الهدف" : "لم يتحقق الهدف"}</small></span><span className="e"><b className={tone(x.pct)}><Num v={spct(x.pct)} /></b></span></li>)}
        </ul>
      )}
      <Rounds d={d} usd={usd} />
      <p className="su-exit">{d.why || "تشتري بنصف الرصيد على الأكثر ما يكفي لهدف الشهر، ثم تتوقف عند بلوغه وتبدأ مع الشهر التالي."}</p>
    </Box>
  );
}

/* ‏D1174 (المالك 2026-12-25: «شغّل القاعدة الأكبر على الحساب التجريبي»): النموُّ أسبوعاً أسبوعاً — فهو المقياسُ المطلوب */
function Big({ d, usd, susd, role, bare }: Cash & { d: BigView; role: string; bare?: boolean }) {
  return (
    <Box role={role} name="القاعدة الأكبر" bare={bare} of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></>}>
      <dl className="su-facts sqb-cvd2" data-role={`${role}-week`}>
        <div><dt>هذا الأسبوع</dt><dd className={tone(d.week)}><Num v={spct(d.week)} /></dd></div>
        <div><dt>{d.n > 1 ? "هذه الدورة" : "منذ البداية"}</dt><dd className={tone(d.pct)}><Num v={spct(d.pct)} /></dd></div>
      </dl>
      <Nights rows={d.rows} usd={usd} susd={susd} role={role} bare={bare} />
      {d.weeks.length > 0 && (
        <ul className="bk-rows" data-role={`${role}-weeks`}>
          {d.weeks.map(x => <li key={x.w} className="bk-row flat"><span><b>أسبوع {dayMonth(x.w)}</b></span><span className="e"><b className={tone(x.pct)}><Num v={spct(x.pct)} /></b></span></li>)}
        </ul>
      )}
      <Rounds d={d} usd={usd} />
      <p className="su-exit">{d.why || <>تشتري ليلة الإشارة عقدين على <Num v="S&P 500" /> بثلاثة أرباع الرصيد، ويُحسمان بإغلاق الجلسة التالية.</>}</p>
    </Box>
  );
}

/* ‏D1169 (المالك 2026-12-24: «أضف لوحة المقارنة»): كلُّ خطّةٍ من 250$ نحو 1,000$ في سطرٍ — الأربحُ أوّلاً، والشريطُ رصيدُها من هدفها وعلامتُه بدايتُها */
const PLAN: Record<string, { name: ReactNode; ic: ReactNode }> = {
  own: { name: "محفظة صقر", ic: <span className="bk-ic" aria-hidden><SaqrEmblem size={38} /></span> },
  goal: { name: "خطة الأهداف", ic: <Idx /> },
  big: { name: "القاعدة الأكبر", ic: <Idx /> },
  fast: { name: "الخطة السريعة", ic: <Idx /> },
  green: { name: <><i className="sqb-hue green" aria-hidden /><Num v="CVD D7M" /> الأخضر</>, ic: <Idx /> },
  red: { name: <><i className="sqb-hue red" aria-hidden /><Num v="CVD D7M" /> الأحمر</>, ic: <CompanyLogo symbol="SPY" size={38} /> },
  flow: { name: "بوت التدفق المؤكد", ic: <CompanyLogo symbol="SPY" size={38} /> },
  hunt: { name: "صيد العقود الرخيصة", ic: <span className="bk-ic" data-side="in" aria-hidden><Radar size={18} /></span> },
};
/* وفي محفظة صقر يُذكر تحت كلّ خطّةٍ رصيدُها المنفَّذُ في حساب الوسيط متى تداول بها (‏by) — فالفرقُ بينهما هو أثرُ التنفيذ */
export function Plans({ d, by, usd, susd, role = "sqb-plans" }: Cash & { d: PlansView; by?: PlansView | null; role?: string }) {
  const exec = Object.fromEntries((by?.rows || []).filter(r => r.n > 0 || r.open > 0).map(r => [r.key, r.value]));
  return (
    <section className={by === undefined ? "bk-panel" : "su-sec su-plans"} data-role={role}>
      <header className="su-h"><h3>مقارنة الخطط</h3><span className="bk-of">من <Num v={usd(d.start)} /> إلى <Num v={usd(d.goal)} /></span></header>
      <ul className="bk-rows">
        {d.rows.map(r => (
          <li key={r.key} className="bk-row bk-plan" data-key={r.key}>
            {PLAN[r.key].ic}
            <span><b>{PLAN[r.key].name}</b>
              <small>{r.n ? <>رابحة <Num v={`${r.wins}`} /> من <Num v={`${r.n}`} /></> : r.open ? "أول صفقة مفتوحة" : "بانتظار أول صفقة"}{r.cycle > 1 && <> · الدورة <Num v={`${r.cycle}`} /></>}{(r.hit > 0 || r.value >= d.goal) && " · بلغت الهدف"}</small>
              {exec[r.key] != null && <small data-role="su-exec">في حساب الوسيط <Num v={usd(exec[r.key])} /></small>}
              {r.short > 0 && <small data-role="sqb-short">صفقات لم يكفِها الرصيد: <Num v={`${r.short}`} /></small>}
              {r.unknown > 0 && <small>صفقات نتيجتها غير متوفّرة: <Num v={`${r.unknown}`} /></small>}</span>
            <span className="e"><b><Num v={usd(r.value)} /></b>{(r.n > 0 || r.pl !== 0) && <small>{r.cycle > 1 && "منذ البداية "}<Num v={susd(r.pl)} className={tone(r.pl)} /></small>}</span>
            <div className="bk-run" data-t={tone(r.value - d.start)} role="img" aria-label={`الرصيد ${usd(r.value)} من هدف ${usd(d.goal)}`}>
              <i style={{ transform: `scaleX(${Math.max(0, Math.min(1, r.value / d.goal))})` }} /><em style={{ insetInlineStart: `${(d.start / d.goal) * 100}%` }} /></div>
          </li>
        ))}
      </ul>
    </section>
  );
}

/* تفصيلُ الخطط: القرارُ نفسُه عند الوسيط وفي محفظة صقر */
export function PlanBooks({ d, id, bare, ...c }: Cash & { d: Pick<Sleeves, "goal" | "big" | "fast" | "cvd" | "flow_put" | "hunt">; id: string; bare?: boolean }) {
  return <>
    {d.goal && <Goal d={d.goal} {...c} role={`${id}-goal`} bare={bare} />}
    {d.big && <Big d={d.big} {...c} role={`${id}-big`} bare={bare} />}
    {d.cvd && <Cvd d={d.cvd} {...c} role={`${id}-cvd`} bare={bare} />}
    {d.fast && <Fast d={d.fast} {...c} role={`${id}-fast`} bare={bare} />}
    {d.flow_put && <Hunt d={d.flow_put} {...c} role={`${id}-flow`} bare={bare} name="بوت التدفق المؤكد">عقد بوت واحد على <Num v="SPY" /> عندما يتفق المحور والأطر الزمنية كلها على الهبوط. يُباع قبل الإغلاق بخمس دقائق.</Hunt>}
    {d.hunt && <Hunt d={d.hunt} {...c} role={`${id}-hunt`} bare={bare} name="صيد العقود الرخيصة">حتى ثلاثة عقود في اليوم من الصفقات غير المعتادة على الشركات بمليون دولار فأكثر، إذا تحرك السهم <Num v="2%" /> في جهتها. متى ربح العقد <Num v="50%" /> يُباع عند أول انعكاس لشموع سهمه، وإلا بِيع يوم انتهائه.</Hunt>}
  </>;
}

/* محفظةُ صقر: خططُها بسعر السوق — مطويّةٌ كلٌّ على رصيدها */
export function SaqrBooks({ s }: { s: SaqrState }) {
  if (!s.plans) return null;
  return (
    <section className="su-sec bk" data-role="su-deals">
      <header className="su-h"><h3>صفقات الخطط</h3></header>
      <div className="su-deals"><PlanBooks d={s.plans} id="sup" bare usd={money(s.ccy)} susd={smoney(s.ccy)} /></div>
    </section>
  );
}
