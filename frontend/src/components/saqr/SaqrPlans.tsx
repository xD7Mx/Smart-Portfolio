/* ══ ‏D1170 الخططُ — لحساب الوسيط ولمحفظة صقر من ملفٍّ واحد ══ (المالك 2026-12-24: «اعطِ محفظة صقر نفس الحركة، لوحة مقارنة وخطط متعددة لنحاكي الحساب التجريبي»)
   القرارُ واحدٌ والعرضُ واحد: عند الوسيط لوحاتٌ بما نُفّذ، وفي محفظة صقر أقسامٌ بسعر السوق — ولكلٍّ دفترُه. */
import type { ReactNode } from "react";
import { Building2, Check, Radar } from "lucide-react";
import CompanyLogo from "../common/CompanyLogo";
import SaqrEmblem from "./SaqrEmblem";
import Fold from "./SaqrFold";
import { NIGHT, Nights } from "./SaqrDeal";
import { optionTitle, dayMonth } from "../../lib/options";
import { dday, money, rngLevels, smoney, spct, tone, type BigView, type CvdView, type FastView, type FirmView, type GoalView, type HuntView, type PlansView, type RngMeta, type SaqrState, type Sleeves } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const NA = () => <span className="sqb-na">غير متوفّر</span>;
export const Idx = () => <CompanyLogo symbol="^GSPC" size={38} />;
type Cash = { usd: (v: number) => string; susd: (v: number) => string };
/* ‏D1176: كلُّ خطّةٍ مطويّةٌ على رصيدها في الموضعين، و‏bare لمحفظة صقر: أسعارُها محسوبةٌ لا منفَّذة */
const Box = ({ role, name, of, children }: { role: string; name: ReactNode; of?: ReactNode; children: ReactNode }) => <Fold title={name} note={of} role={role}><div className="su-plan">{children}</div></Fold>;

/* ‏D1131 (المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… يقتنص عقوداً وتنجح بكلّ ثقة»): صيدُ رادارنا على الحساب التجريبيّ — عقدٌ كلَّ يومٍ على شركة، بثمنه وما بِيع به */
const HUNT: Record<string, string> = { new: "قيد الإرسال", sent: "قيد الشراء", open: "مفتوح", exits: "مفتوح", "open-noexit": "مفتوح", closing: "قيد البيع", unfilled: "لم يُشترَ", skipped: "فات وقته", error: "لم يكتمل" };
function Hunt({ d, usd, susd, role, name, children }: Cash & { d: HuntView; role: string; name: ReactNode; children: ReactNode }) {
  return (
    <Box role={role} name={name} of={<>{d.off && "موقوف"}{d.off && d.n > 0 && " · "}{d.n > 0 && <><b className={tone(d.pl)}><Num v={susd(d.pl)} /></b> · رابحة <Num v={`${d.wins}`} /> من <Num v={`${d.n}`} /></>}</>}>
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
    <Box role={role} name={<>مسار <Num v="CVD D7M" /></>} of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></>}>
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
                <small>{dayMonth(r.date)}{r.side === "green" && r.by && <> · إشارة <Num v={r.by} /></>}{r.px != null && <> · {bare && r.side === "green" ? "الكلفة المحسوبة" : "الكلفة"} <Num v={usd(r.px * 100 * r.qty)} /></>}</small></span>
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
      <p className="su-exit">{d.why || "الأخضر اختراق صاعد على شارت نصف الساعة في SPY أو QQQ مع لون المؤشر الأخضر، قبل الظهر بتوقيت نيويورك، ويشتري عقدين على S&P 500 عند السعر الحالي حتى الإغلاق. والأحمر عقد بوت واحد في أسبوع هابط، ونتيجته منفصلة عن الرصيد."}</p>
    </Box>
  );
}

/* ‏D1154 (المالك 2026-12-24: «شغّل الخطة السريعة على الحساب التجريبي»): مالُ الدورة بين بدايتها وهدفها، وجلساتُها الباقية، وآخرُ أوامرها ونتائجُ ما قبلها */
const ENDED: Record<string, string> = { goal: "بلغت الهدف", out: "نفد رصيدها", time: "انتهت جلساتها", lost: "انقطع الاتصال" };
/* نتائجُ الدورات السابقة — للخطّة السريعة وخطّة الأهداف. وأوامرُها ليلةً ليلةً ببطاقة ‏D1215 */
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
    <Box role={role} name="الخطة السريعة" of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.goal)} /></>}>
      <div className="bk-run" role="img" aria-label={`رصيد الخطة ${usd(d.value)} من هدف ${usd(d.goal)}`}>
        <i style={{ transform: `scaleX(${at})` }} /><em style={{ insetInlineStart: `${(d.start / d.goal) * 100}%` }} /></div>
      <Nights rows={d.rows} usd={usd} susd={susd} role={role} bare={bare} every />
      <Rounds d={d} usd={usd} />
      <p className="su-exit">{d.why || (d.on ? <>الدورة <Num v={`${d.n}`} />: بقيت <Num v={`${d.left}`} /> من <Num v={`${d.days}`} /> جلسة لبلوغ الهدف.</> : <>تبدأ الدورة <Num v={`${d.n}`} /> برصيد <Num v={usd(d.start)} /> قبيل إغلاق الجلسة القادمة.</>)}</p>
    </Box>
  );
}

/* ‏D1171 · ‏D1180 (المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق» ثمّ «ولنجعل النموّ الأسبوعيّ 10٪»): هدفُ الأسبوع يقود الشراء — الشريطُ من رصيد أوّل الأسبوع إلى هدفه، ثمّ الأسابيعُ بنتيجتها */
function Goal({ d, usd, susd, role, bare }: Cash & { d: GoalView; role: string; bare?: boolean }) {
  const m = d.week, at = m.aim > m.base ? Math.max(0, Math.min(1, (d.value - m.base) / (m.aim - m.base))) : 0;
  return (
    <Box role={role} name="عقدا المؤشر بهدف أسبوعي" of={<><b><Num v={usd(d.value)} /></b> · <span className={tone(m.pct)}><Num v={spct(m.pct)} /></span> هذا الأسبوع</>}>
      <dl className="su-facts sqb-cvd2" data-role={`${role}-week`} data-n={3}>
        <div><dt>هدف الأسبوع</dt><dd><Num v={usd(m.aim)} /></dd></div>
        <div><dt>{m.hit ? "الحال" : "يبقى"}</dt><dd>{m.hit ? "تحقق الهدف" : <Num v={usd(m.left)} />}</dd></div>
        <div><dt>تحقق في الاختبار</dt><dd><Num v={`${d.odds[0]}–${d.odds[1]}%`} /><small>من أسابيع الشراء</small></dd></div>
      </dl>
      <div className="bk-run" role="img" aria-label={`الرصيد ${usd(d.value)}، وهدف الأسبوع ${usd(m.aim)}`}><i style={{ transform: `scaleX(${at})` }} /></div>
      <Nights rows={d.rows} usd={usd} susd={susd} role={role} bare={bare} />
      {d.weeks.length > 0 && (
        <ul className="bk-rows" data-role={`${role}-weeks`}>
          {d.weeks.map(x => <li key={x.w} className="bk-row flat"><span><b>أسبوع {dayMonth(x.w)}</b><small>{x.hit ? "تحقق الهدف" : x.bought ? "لم يتحقق الهدف" : "بلا شراء"}</small></span><span className="e"><b className={tone(x.pct)}><Num v={spct(x.pct)} /></b></span></li>)}
        </ul>
      )}
      <Rounds d={d} usd={usd} />
      <p className="su-exit">{d.why || <>تشتري بـ<Num v={`${Math.round(d.share * 100)}%`} /> من الرصيد على الأكثر ما يكفي لهدف الأسبوع، ثم تتوقف عند بلوغه وتبدأ مع الأسبوع التالي.</>}</p>
    </Box>
  );
}

/* ‏D1174 (المالك 2026-12-25: «شغّل القاعدة الأكبر على الحساب التجريبي»): النموُّ أسبوعاً أسبوعاً — فهو المقياسُ المطلوب */
const Tag = () => <em className="sqb-tag">الخطة المعتمدة</em>;
function BigFacts({ d, usd, role }: { d: BigView; usd: Cash["usd"]; role: string }) {
  const a = d.aim;                                                // ‏D1179: هدفُ الأسبوع من رصيد أوّله، ومتى تحقّق ارتفع
  return (
    <dl className="su-facts sqb-cvd2" data-role={`${role}-week`} data-n={2 + (d.rate ? 1 : 0) + (a ? 1 : 0)}>
      {a && <div data-role={`${role}-aim`}><dt>هدف الأسبوع</dt><dd><Num v={usd(a.value)} /><small className="sqb-aim">{a.was != null && <span className="su-hit"><Check size={13} aria-hidden /> تحقّق <Num v={usd(a.was)} /></span>}{" "}<span>يبقى <Num v={usd(a.left)} /></span></small></dd></div>}
      <div><dt>هذا الأسبوع</dt><dd className={tone(d.week)}><Num v={spct(d.week)} /></dd></div>
      <div><dt>{d.n > 1 ? "هذه الدورة" : "منذ البداية"}</dt><dd className={tone(d.pct)}><Num v={spct(d.pct)} /></dd></div>
      {d.rate && <div><dt>أسبوعياً في الاختبار</dt><dd><Num v={`${d.rate[0]}–${d.rate[1]}%`} /></dd></div>}
    </dl>
  );
}
function BigLog({ d, usd, susd, role, bare }: Cash & { d: BigView; role: string; bare?: boolean }) {
  return <>
    <Nights rows={d.rows} usd={usd} susd={susd} role={role} bare={bare} />
    {d.weeks.length > 0 && (
      <ul className="bk-rows" data-role={`${role}-weeks`}>
        {d.weeks.map(x => <li key={x.w} className="bk-row flat"><span><b>أسبوع {dayMonth(x.w)}</b></span><span className="e"><b className={tone(x.pct)}><Num v={spct(x.pct)} /></b></span></li>)}
      </ul>
    )}
    <Rounds d={d} usd={usd} />
  </>;
}

/* ‏D1176 (المالك 2026-12-25: «اجعل سير العمل واضح وطبّق الخطة التي وصلت إليها أعلى نسبة»): الخطّةُ المعتمدةُ فوق المقارنة — ثلاثُ خطواتٍ بترتيبها، وما بُلغ منها.
   ومستوى الإشارة هو مستوى محفظة صقر نفسُه (‏rngLevels)، وما لم يصل يُقال بمعناه لا برقمٍ مقدَّر */
function Way({ d, m, usd, role }: { d: BigView; m?: RngMeta | null; usd: Cash["usd"]; role: string }) {
  const r = d.rows[0], at = r?.state === "held" ? 3 : r?.state === "sent" || r?.state === "retry" ? 2 : 1, lv = rngLevels(m), spx = <Num v="S&P 500" />;
  const steps: [string, ReactNode][] = [
    ["العقد", at > 1 ? "تحققت الإشارة" : lv?.skip ? "لا شراء قبل العطلة الطويلة" : <>{lv ? <>{spx} عند <Num v={Math.ceil(lv.line).toLocaleString("en-US")} /> فأعلى</> : <>أعلى إغلاق على {spx} في <Num v="20" /> جلسة</>}{d.lead && <>، أو اختراق صاعد قبل ظهر نيويورك في أسبوع بلا إشارة</>}</>],
    ["الدخول", at === 3 ? <>عقدان بـ<Num v={usd((r.px || 0) * 100 * r.qty)} /></> : at === 2 ? NIGHT[r.state] : <>عقدان بـ<Num v={`${Math.round((d.share || 0) * 100)}%`} /> من الرصيد على الأكثر{d.ladder && "، وتقل الحصة مع نموه"}، قبيل إغلاق {lv?.next && lv.day ? <>جلسة {dayMonth(lv.day)}</> : "الجلسة"}{d.lead && <>، وبـ<Num v={`${Math.round(d.lead * 100)}%`} /> نهاراً</>}</>],
    ["الخروج", at === 3 ? <>ربح كامل عند <Num v={r.k.toLocaleString("en-US")} /> فأعلى، بإغلاق {dayMonth(r.exp)}</> : d.lead ? "بإغلاق الجلسة التالية، والنهاري بإغلاق يومه" : "بإغلاق الجلسة التالية"],
  ];
  return (
    <ol className="sqb-way" data-role={`${role}-way`} data-at={at}>
      {steps.map(([k, x], i) => (
        <li key={k} data-on={i + 1 < at ? "done" : i + 1 === at ? "now" : "next"} aria-current={i + 1 === at ? "step" : undefined}>
          <i aria-hidden>{i + 1 < at ? <Check size={15} /> : i + 1}</i><span><b>{k}</b><small>{x}</small></span>
        </li>
      ))}
    </ol>
  );
}
export function Lead({ d, m, id, usd, susd, home }: Cash & { d: BigView; m?: RngMeta | null; id: string; home?: boolean }) {
  const role = `${id}-big`;
  return (
    <section className={home ? "su-sec su-plans" : "bk-panel"} data-role={role}>
      <header className="su-h"><h3>عقدا المؤشر <Tag /></h3><span className="bk-of"><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></span></header>
      <Way d={d} m={m} usd={usd} role={role} />
      <BigFacts d={d} usd={usd} role={role} />
      {!home && <BigLog d={d} usd={usd} susd={susd} role={role} />}
      {d.why && <p className="su-exit">{d.why}</p>}
    </section>
  );
}
function Big({ d, usd, susd, role, bare }: Cash & { d: BigView; role: string; bare?: boolean }) {
  const top = d.ladder?.[d.ladder.length - 1];                   // ‏D1186: آخرُ نقاط السلّم — الرصيدُ وحصّتُه
  return (
    <Box role={role} name={<>عقدا المؤشر <Tag /></>} of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></>}>
      <BigFacts d={d} usd={usd} role={role} />
      <BigLog d={d} usd={usd} susd={susd} role={role} bare={bare} />
      <p className="su-exit">{d.why || <>تشتري ليلة الإشارة عقدين على <Num v="S&P 500" /> بـ<Num v={`${Math.round((d.share || 0) * 100)}%`} /> من الرصيد على الأكثر، ويُحسمان بإغلاق الجلسة التالية.{d.lead && <> ونهاراً تشتري عقدين لليوم نفسه بـ<Num v={`${Math.round(d.lead * 100)}%`} /> على الأكثر عند اختراق صاعد في أسبوع بلا إشارة.</>}{top && <> وتقل الحصة مع نمو الرصيد حتى <Num v={`${Math.round(top[1] * 100)}%`} /> عند <Num v={usd(top[0])} />.</>}</>}</p>
    </Box>
  );
}

/* ‏D1205 (المالك 2026-12-28: «بامكانك عمل امرين بدل امر واحد مركب لحل المشكلة»): شراءٌ بلا بيع عقد — الصيغةُ التي يقبلها حسابٌ لا يُسمح فيه بالبيع */
function Buy({ d, usd, susd, role, bare }: Cash & { d: BigView; role: string; bare?: boolean }) {
  return (
    <Box role={role} name="عقد المؤشر المفرد" of={<><b><Num v={usd(d.value)} /></b> من <Num v={usd(d.start)} /></>}>
      <BigFacts d={d} usd={usd} role={role} />
      <BigLog d={d} usd={usd} susd={susd} role={role} bare={bare} />
      <p className="su-exit">{d.why || <>تشتري ليلة الإشارة عقداً يدفع <Num v="100$" /> إذا أغلق <Num v="S&P 500" /> في الجلسة التالية عند مستواه أو أعلى، بلا بيع أي عقد. وتشتري بنصف المبلغ إذا ارتفع مؤشر الخوف <Num v="VIX" /> في ذلك اليوم، وعقداً واحداً إذا تراجع السوق الصاعد ونزلت قوته دون <Num v="30" />. وتُحسب بعمولة الحساب الأساسي.</>}</p>
    </Box>
  );
}

/* ‏D1169 (المالك 2026-12-24: «أضف لوحة المقارنة»): كلُّ خطّةٍ من 250$ نحو 1,000$ في سطرٍ — الأربحُ أوّلاً، والشريطُ رصيدُها من هدفها وعلامتُه بدايتُها */
const PLAN: Record<string, { name: ReactNode; ic: ReactNode }> = {
  own: { name: "محفظة صقر", ic: <span className="bk-ic" aria-hidden><SaqrEmblem size={38} /></span> },
  goal: { name: "عقدا المؤشر بهدف أسبوعي", ic: <Idx /> },
  big: { name: "عقدا المؤشر", ic: <Idx /> },
  buy: { name: "عقد المؤشر المفرد", ic: <Idx /> },
  firm: { name: "عقد شركة", ic: <span className="bk-ic" data-side="in" aria-hidden><Building2 size={18} /></span> },
  firm50: { name: <>عقد شركة بهدف <Num v="50%" /></>, ic: <span className="bk-ic" data-side="in" aria-hidden><Building2 size={18} /></span> },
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
          <li key={r.key} className="bk-row bk-plan" data-key={r.key} data-off={r.off ? "1" : undefined}>
            {PLAN[r.key].ic}
            <span><b>{PLAN[r.key].name}</b>{r.key === "big" && <> <Tag /></>}
              <small>{r.off && "أُوقف الشراء · "}{r.n ? <>رابحة <Num v={`${r.wins}`} /> من <Num v={`${r.n}`} /></> : r.open ? "أول صفقة مفتوحة" : r.off ? "لا صفقات" : "بانتظار أول صفقة"}{r.cycle > 1 && <> · الدورة <Num v={`${r.cycle}`} /></>}{(r.hit > 0 || r.value >= d.goal) && " · بلغت الهدف"}</small>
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

/* ‏D1232 (المالك 2026-12-30: «تقدمنا السابق يكون بالأرشيف للاستفادة منه ولكن الآن انطلاقة وبداية جديدة»): المحافظُ السابقةُ والخططُ التي أُوقف شراؤها — بنتائجها كما انتهت، مطويّةً */
export function Archive({ runs = [], past = [], usd, susd, role }: Cash & { runs?: SaqrState["runs"]; past?: PlansView["rows"]; role: string }) {
  if (!runs.length && !past.length) return null;
  return (
    <Fold title="الأرشيف" note={runs.length && past.length ? "المحافظ والخطط السابقة" : runs.length ? "المحافظ السابقة" : "الخطط السابقة"} role={role}>
      <div className="su-arch">
        {runs.length > 0 && <>
          <h4 className="su-h4">المحافظ السابقة</h4>
          <ul className="bk-rows" data-role={`${role}-runs`}>
            {runs.map(r => (
              <li key={r.started} className="bk-row flat">
                <span><b><Num v={`${dday(r.started)} – ${dday(r.ended)}`} /></b><small>بدأت بـ<Num v={usd(r.capital)} /> · الصفقات <Num v={`${r.trades}`} /></small></span>
                <span className="e"><b><Num v={usd(r.equity)} /></b><small><Num v={susd(r.equity - r.capital)} className={tone(r.equity - r.capital)} /></small></span>
              </li>
            ))}
          </ul>
        </>}
        {past.length > 0 && <>
          <h4 className="su-h4">الخطط السابقة</h4>
          <ul className="bk-rows" data-role={`${role}-plans`}>
            {past.map(r => (
              <li key={r.key} className="bk-row" data-key={r.key}>
                {PLAN[r.key].ic}
                <span><b>{PLAN[r.key].name}</b><small>رابحة <Num v={`${r.wins}`} /> من <Num v={`${r.n}`} /></small></span>
                <span className="e"><b className={tone(r.pl)}><Num v={susd(r.pl)} /></b></span>
              </li>
            ))}
          </ul>
        </>}
      </div>
    </Fold>
  );
}

/* ‏D1218: قوّةُ السوق في آخر قراءةٍ وحدُّ الشراء، وسببُ عدم الشراء إن كان */
const Mood = ({ d }: { d: FirmView }) => <>{d.st != null && <> قوة السوق في آخر قراءة <Num v={d.st.toFixed(0)} />، والشراء دون <Num v={`${d.buy}`} />.</>}{d.why && <> {d.why}</>}</>;
/* تفصيلُ الخطط: القرارُ نفسُه عند الوسيط وفي محفظة صقر — والمعتمدةُ عند الوسيط في لوحتها فوقها */
export function PlanBooks({ d, id, bare, ...c }: Cash & { d: Pick<Sleeves, "weekly" | "big" | "buy" | "firm" | "firm50" | "fast" | "cvd" | "flow_put" | "hunt">; id: string; bare?: boolean }) {
  return <>
    {d.big && bare && <Big d={d.big} {...c} role={`${id}-big`} bare />}
    {d.buy && <Buy d={d.buy} {...c} role={`${id}-buy`} bare={bare} />}
    {d.firm && <Hunt d={d.firm} {...c} role={`${id}-firm`} name="عقد شركة">عقد كول واحد على شركة كبيرة صاعدة عندما يتراجع السوق وهو فوق متوسط <Num v="200" /> يوم. يُباع عند ربح <Num v="10%" />، وإلا قبل إغلاق الجلسة الثالثة.<Mood d={d.firm} /></Hunt>}
    {d.firm50 && <Hunt d={d.firm50} {...c} role={`${id}-firm50`} name={<>عقد شركة بهدف <Num v="50%" /></>}>عقد كول واحد بسعر تنفيذ عند سعر السهم، على شركة كبيرة صاعدة عندما يتراجع السوق وهو فوق متوسط <Num v="200" /> يوم. يُباع عند ربح <Num v="50%" />، وإلا قبل إغلاق الجلسة الثالثة. نجاحه في الاختبار من <Num v="59%" /> إلى <Num v="72%" />.<Mood d={d.firm50} /></Hunt>}
    {d.weekly && <Goal d={d.weekly} {...c} role={`${id}-goal`} bare={bare} />}
    {d.cvd && <Cvd d={d.cvd} {...c} role={`${id}-cvd`} bare={bare} />}
    {d.fast && <Fast d={d.fast} {...c} role={`${id}-fast`} bare={bare} />}
    {d.flow_put && <Hunt d={d.flow_put} {...c} role={`${id}-flow`} name="بوت التدفق المؤكد">عقد بوت واحد على <Num v="SPY" /> عندما يتفق المحور والأطر الزمنية كلها على الهبوط. يُباع قبل الإغلاق بخمس دقائق.</Hunt>}
    {d.hunt && <Hunt d={d.hunt} {...c} role={`${id}-hunt`} name="صيد العقود الرخيصة">{d.hunt.off
      ? <>أُوقف الشراء في {dayMonth(d.hunt.off)} بعد أن خسرت القاعدة في اختبارها على <Num v="33" /> يوماً سابقاً. وما اشتُري من قبل يُتابَع حتى بيعه.</>
      : <>حتى ثلاثة عقود في اليوم من الصفقات غير المعتادة على الشركات بمليون دولار فأكثر، إذا تحرك السهم <Num v="2%" /> في جهتها. متى ربح العقد <Num v="50%" /> يُباع عند أول انعكاس لشموع سهمه، وإلا بِيع يوم انتهائه.</>}</Hunt>}
  </>;
}

/* محفظةُ صقر: خططٌ ما زال لها مركزٌ مفتوح — مطويّةٌ كلٌّ على رصيدها، وتذهب إلى الأرشيف متى حُسم (‏D1232) */
export function SaqrBooks({ s }: { s: SaqrState }) {
  const p = s.plans;
  if (!p || !(p.weekly || p.big || p.buy || p.firm || p.fast || p.cvd || p.flow_put || p.hunt)) return null;
  return (
    <section className="su-sec bk" data-role="su-deals">
      <header className="su-h"><h3>صفقات الخطط السابقة</h3></header>
      <div className="su-deals"><PlanBooks d={p} id="sup" bare usd={money(s.ccy)} susd={smoney(s.ccy)} /></div>
    </section>
  );
}
