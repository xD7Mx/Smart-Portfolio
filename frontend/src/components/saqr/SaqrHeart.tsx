/* ══ ‏D1104 قلبُ صقر الأمريكيّ ══ (المالك 2026-12-22: «عناوينُ الفونيكس الدائريّة الكلماتُ والأيقوناتُ كثيرةٌ وعشوائية، استبدلها بخياراتٍ أقلّ
   وأكثرَ جمالاً وقوّة… أريد الفونيكسَ أن يكون قلبَ صقر الأمريكيّ الحقيقيَّ النابض وليس تصميماً عشوائيّاً»)
   كان حوله ثماني كلماتٍ وأيقوناتٍ من نظامٍ توقّف. فصار ما حوله ما يعيشه الآن وحده، وكلُّ حركةٍ فيه رقم:
   — قوسان يرتفعان كجناحيه من القاعدة إلى «نقطة الشراء» في القمّة، لكلّ طريقةٍ جناحُها (‏D1105): الارتدادُ يميناً بأقرب مؤشّريه إلى الشراء، والنطاقُ
     اليوميّ يساراً (‏S&P 500) — ومتى عمل الارتدادُ وحده فجناحاه ‏QQQ و‏SPY؛ وكلُّ شَرطةٍ 1٪ ممّا بقي؛
   — ونبضُه أسرعُ كلّما اقترب السوقُ من الشراء أو اقترب القرار، ويسكن ويبهت إن توقّف المسارُ أو تعذّرت القراءة؛
   — ومتى اشترى امتلأ القوسان بلون ربح المركز أو خسارته وصار الرقمُ في القاعدة ربحَه.
   — ‏D1232: ومع المضاربة اليومية فجناحاه جهةُ السوق: الشراءُ أخضرَ يميناً والبيعُ أحمرَ يساراً بعدد شركات كلٍّ منهما، وبينهما كلمةُ السوق الآن.
   وفي «المحفظة» يُعرض كاملاً؛ وفي غيرها على الجوّال شريطاً نابضاً بسطره ورقمه، فيُقرأ ما تحته بلا تمرير — والشاشةُ العريضةُ تعرضه كاملاً دائماً. */
import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import CompanyLogo from "../common/CompanyLogo";
import SaqrEmblem from "./SaqrEmblem";
import { useLive, type Session } from "../chart/LiveQuote";
import { dailyRuns, dday, dipLevels, dipRuns, hhmm, lotsAr, nyDay, px, rngLevels, rngRuns, sharesOf, spct, susd, tone, usd, SIDE_AR, SPX, type SaqrState } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const n2 = (v: number) => v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const SPAN = 10;                       // القوسُ كلُّه 10٪ ممّا بقي: فارغٌ عندها وممتلئٌ عند نقطة الشراء
const NEAR = { dip: 2, rng: 0.5 }, SOON_MIN = 15;   // يتسارع نبضُه وبينه وبين الشراء هذه النسبة أو بينه وبين القرار ربعُ ساعة
const IDX = ["QQQ", "SPY"] as const;

export type Leg = { k: "dip" | "rng"; idx: string; px: number | null; at: number | null; away: number | null; fill: number };
export type Mode = "off" | "fault" | "idle" | "wait" | "near" | "order" | "hold";

/** كم يبقى حتى نقطة الشراء — هبوطاً للارتداد وصعوداً للنطاق — ونصيبُ القوس الممتلئ */
export function legOf(idx: string, px: number | null | undefined, at: number | null | undefined, k: Leg["k"] = "dip"): Leg {
  const away = px && at ? Math.max(0, (k === "rng" ? at / px - 1 : 1 - at / px) * 100) : null;
  return { k, idx, px: px ?? null, at: at ?? null, away, fill: away == null ? 0 : Math.max(0, Math.min(1, 1 - away / SPAN)) };
}

const byAway = (l: Leg[]) => l.filter(x => x.away != null).sort((a, b) => a.away! - b.away!);

const LATE = 6 * 60_000;                      // قراءةُ الجهة كلَّ دقيقة: فما تأخّر عن هذا والسوقُ مفتوحٌ قيل انقطاعُه
const lots = (n: number, type: "call" | "put", up?: boolean) => { const [k, t] = lotsAr(n, type, up); return <>{k && <><Num v={k} /> </>}{t}</>; };   // ‏D1233
type Pulse = { mode: Mode; beat: number; title: ReactNode; sub: ReactNode; tag?: string; note?: ReactNode };
/** ‏D1232: حالُ المضاربة اليومية — الصفقةُ أوّلاً، ثمّ أمرُها، ثمّ جهةُ السوق وما ينتظره منها.
    ‏D1234: ‏tag كلمةُ الحال وحدَها تحت جهة السوق، و‏note ما يُقال في بطاقة الجهة متى كان له سببٌ لا يُقرأ في غيرها */
function dailyOf(s: SaqrState, open: boolean): Pulse {
  const d = s.daily!, m = s.side?.today ? s.side : null, r = d.row, rest = open ? 2.6 : 4.8, p = s.positions.find(x => x.day), t = Date.now(), done = s.closed.find(c => c.day?.startsWith(nyDay()));
  if (p) return { mode: "hold", beat: rest, tag: "صفقة مفتوحة", title: <>يحتفظ {p.qty > 2 ? "بـ" : "ب"}{lots(p.qty, p.type as "call" | "put")} على <Num v={p.symbol} /></>, sub: p.kept ? <>الربح المحفوظ <Num v={susd(p.kept.pl)} /></> : "يبيعه قبل إغلاق اليوم" };
  if (!s.on) return { mode: "off", beat: 0, title: "صقر متوقف", sub: "لا مشتريات جديدة حتى يُفعَّل من الإعدادات", note: "صقر متوقف. لا مشتريات جديدة حتى يُفعَّل من الإعدادات." };
  if (r && (r.state === "new" || r.state === "sent")) {
    const what = <>{lots(r.qty || 1, r.type, true)} <Num v={`${r.symbol} ${r.strike}`} /> بحدّ <Num v={usd(r.ask * 100 * (r.qty || 1))} /></>;
    return { mode: "order", beat: 1.3, title: "أمر شراء قيد التنفيذ", sub: what, note: <>أمر شراء قيد التنفيذ: {what}</> };
  }
  if (done) return { mode: "wait", beat: rest, title: "انتهت صفقة اليوم", sub: <>النتيجة <Num v={susd(done.pl)} className={tone(done.pl)} /></> };
  if (r?.state === "error") return { mode: "wait", beat: rest, title: "لم يُنفَّذ شراء اليوم", sub: r.err || "", note: <>لم يُنفَّذ شراء اليوم. {r.err}</> };
  if (!open) return { mode: "wait", beat: rest, title: "ينتظر الجلسة", sub: "يقرأ جهة السوق بعد نصف ساعة من الافتتاح" };
  if (!m) return { mode: "idle", beat: rest, title: "ينتظر أول قراءة", sub: "تظهر جهة السوق بعد نصف ساعة من الافتتاح" };
  if (t - new Date(m.at).getTime() > LATE) return { mode: "fault", beat: 0, title: "تعذّرت قراءة السوق", sub: <>آخر قراءة <Num v={hhmm(m.at)} />، وتُعاد تلقائياً</>, note: "تعذّرت قراءة السوق، وتُعاد تلقائياً." };
  if (d.buy) return { mode: "near", beat: 1.3, title: <>يشتري <Num v={hhmm(d.buy)} /></>, sub: "أسعار الحساب التجريبي متأخرة ربع ساعة", note: <>يشتري <Num v={hhmm(d.buy)} />، فأسعار الحساب التجريبي متأخرة ربع ساعة.</> };   // ‏D1258
  if (t > new Date(d.to).getTime()) return { mode: "wait", beat: rest, title: "انتهى وقت الشراء اليوم", sub: r ? "لم يُنفَّذ الأمر بالسعر المحدد" : "لم تثبت جهة السوق في وقته", note: r ? "انتهى وقت الشراء اليوم، ولم يُنفَّذ الأمر بالسعر المحدد." : "انتهى وقت الشراء اليوم، ولم تثبت جهة السوق في وقته." };
  /* كلمةُ السوق فوقه، فلا تُعاد هنا: ما يفعله صقرٌ بها */
  if (m.word === "call" || m.word === "put") return d.why ? { mode: "near", beat: 1.3, title: "ينتظر عقداً مناسباً", sub: d.why, note: d.why }
    : t < new Date(d.from).getTime() ? { mode: "near", beat: 1.3, title: <>يبدأ الشراء <Num v={hhmm(d.from)} /></>, sub: "إن بقيت الجهة ثابتة" } : { mode: "near", beat: 1.3, title: "يختار العقد", sub: "من تنبيهات الراصد بما يتسع له الرصيد" };
  return { mode: "wait", beat: rest, title: "لا شراء الآن", sub: "ينتظر اتفاق السوق على جهة" };
}

/** ما يعيشه صقرٌ الآن: حالُه وجملتُه وسرعةُ نبضه — من حال الخادم وحدها */
export function pulseOf(s: SaqrState, open: boolean, legs: Leg[], minsTo: number | null): Pulse {
  const dm = s.dip, rm = s.rng, dip = !!s.settings?.dip, rng = !!s.settings?.rng, pos = s.positions.find(p => p.rng) || s.positions.find(p => p.dip);
  const rest = open ? 2.6 : 4.8, spx = <Num v={SPX} />;
  if (s.stopped) return { mode: "off", beat: 0, title: "أوامر صقر متوقفة", sub: "الحساب المربوط الآن غير حساب هذه المحفظة" };   // ‏D1107: ولا يُقال «يحتفظ» أو «ينتظر» ولا أمرَ يخرج
  if (dailyRuns(s) && !(pos && !s.positions.some(p => p.day)) && !dm?.order && !rm?.order) return dailyOf(s, open);
  if (dm?.order) return { mode: "order", beat: 1.3, title: dm.order.side === "BUY" ? "أمر شراء في مزاد الإغلاق" : "أمر بيع في مزاد الإغلاق",
    sub: <>{sharesOf(dm.order.qty)[0] && <><Num v={sharesOf(dm.order.qty)[0]} /> </>}{sharesOf(dm.order.qty)[1]} من <Num v={dm.order.fund} /> بحدّ <Num v={`$${n2(dm.order.lmt)}`} /></> };
  if (rm?.order) return { mode: "order", beat: 1.3, title: "أمر شراء للجلسة القادمة", sub: <>{spx} {rm.order.name}، بكلفةٍ لا تتجاوز <Num v={`$${n2(rm.order.cost)}`} /></> };
  if (pos?.rng) return { mode: "hold", beat: rest, title: <>{pos.sides?.[0]?.w ? "يحتفظ بعقدين على" : pos.sides?.length === 1 ? "يحتفظ بعقدٍ على" : "يحتفظ بنطاقٍ على"} {spx}</>, sub: <>يربح إن أُغلق المؤشر {pos.name}</> };
  if (pos) return { mode: "hold", beat: rest, title: <>يحتفظ بـ{sharesOf(pos.qty)[0] && <><Num v={sharesOf(pos.qty)[0]} /> </>}{sharesOf(pos.qty)[1]} من <Num v={pos.symbol} /></>,
    sub: pos.owner ? "يُباع بأوامرك على المركز" : pos.mode === "calm" ? "يبيع عند الارتداد والمركز رابح" : "يبيع في أول يومٍ يُغلق فيه المركز رابحاً" };
  if (s.replay) return { mode: "wait", beat: rest, title: <>حتى جلسة <Num v={s.replay.to.split("-").reverse().join("/")} /></>, sub: "تُضاف كل جلسة بعد إغلاقها" };   // ‏D1125: على الماضي وحده — لا تنتظر سعراً
  if (!s.on || !(dip || rng)) return { mode: "off", beat: 0, title: "صقر متوقف", sub: "لا مشتريات جديدة حتى يُفعَّل من الإعدادات" };
  const err = dip ? dm?.err : rm?.err;
  if (err) return { mode: "fault", beat: 0, title: "تعذّرت قراءة السوق", sub: `${err.replace(/[.\s]+$/, "")}، وتُعاد القراءة تلقائياً` };
  const dipDone = open && !!dm?.done && dm.date === nyDay() && !!dm.do && dm.do !== "hold";
  if (dipDone && (!rng || dm!.do !== "none")) return { mode: "wait", beat: rest, title: dm!.do === "none" ? "لا شراء اليوم" : "لم يُنفَّذ شراء اليوم", sub: dm!.why || "" };
  if (!open && rm?.done && rm.do && rm.do !== "none" && rm.do !== "open" && !rngLevels(rm)?.next) return { mode: "wait", beat: rest, title: "لا نطاق للجلسة القادمة", sub: rm.why || "" };
  const best = byAway(dipDone ? legs.filter(l => l.k === "rng") : legs)[0];
  if (!best) return { mode: "idle", beat: rest, title: "ينتظر أول قراءة", sub: "يقرأ السوق مع بداية الجلسة" };
  const near = best.away! < NEAR[best.k], soon = open && minsTo != null && minsTo <= SOON_MIN, hit = best.away === 0;
  const at = <Num v={n2(best.at!)} />;
  return { mode: near ? "near" : "wait", beat: near || soon ? 1.3 : rest,
    title: hit ? "بلغ السوق سعر الشراء" : near ? "اقترب من سعر الشراء" : "ينتظر سعر الشراء",
    sub: best.k === "rng" ? (hit ? <>{spx} فوق {at}، والقرار قبل الإغلاق</> : <>يشتري إن أُغلق {spx} عند {at} فأعلى</>)
      : hit ? <><Num v={best.idx} /> دون {at}، والقرار قبل الإغلاق</> : <>يشتري إن نزل <Num v={best.idx} /> إلى {at}</> };
}

/* الهندسة: دائرةٌ في 320×320، مفتوحةٌ من القاعدة (مكانَ وقت القرار) ومن القمّة (نقطةُ الشراء)؛ والزاويةُ من الأعلى مع عقارب الساعة */
const C = 160, R = 143, BASE = 152, CROWN = 7;
const P = (deg: number, r = R) => { const a = (deg * Math.PI) / 180; return `${(C + r * Math.sin(a)).toFixed(2)},${(C - r * Math.cos(a)).toFixed(2)}`; };
const ARC_R = `M${P(BASE)} A${R},${R} 0 0,0 ${P(CROWN)}`, ARC_L = `M${P(360 - BASE)} A${R},${R} 0 0,1 ${P(360 - CROWN)}`;
const TICKS = Array.from({ length: SPAN + 1 }, (_, i) => BASE - (i / SPAN) * (BASE - CROWN));

function Side({ fill, left, w }: { fill: number; left?: boolean; w?: "call" | "put" }) {
  const deg = BASE - fill * (BASE - CROWN);
  return (
    <g className="su-side" data-w={w}>
      <path d={left ? ARC_L : ARC_R} className="su-trk" />
      <path d={left ? ARC_L : ARC_R} pathLength={100} className="su-fill" style={{ strokeDasharray: `${(fill * 100).toFixed(2)} 200` }} />
      {TICKS.map((t, i) => { const a = left ? 360 - t : t; return <path key={i} d={`M${P(a, R + 7)} L${P(a, R + (i % 5 ? 10 : 13))}`} className={"su-tick" + (i % 5 ? "" : " mj")} />; })}
      <g className="su-tip" style={{ transform: `rotate(${(left ? 360 - deg : deg).toFixed(2)}deg)` }}><circle cx={C} cy={C - R} r={9} className="halo" /><circle cx={C} cy={C - R} r={3.6} className="dot" /></g>
    </g>
  );
}

/** دقائقُ ما بقي حتى إغلاق الجلسة */
function useToClose(ses: Session | undefined): number | null {
  const [, tick] = useState(0);
  const on = ses?.state === "open" && !!ses.next;
  useEffect(() => { if (!on) return; const i = setInterval(() => tick(x => x + 1), 20_000); return () => clearInterval(i); }, [on]);
  return on ? (new Date(ses!.next!).getTime() - Date.now()) / 60_000 : null;
}
/** ‏D1265: ما بقي حتى الجرس القادم — «يغلق بعد 6 س 17 د» والسوقُ مفتوح، وإلا «يفتح بعد …» — يعدّ وحدَه بين نداءين */
export function useBell(ses: Session | undefined): { left: string; part: number | null } | null {
  const [, tick] = useState(0), at = ses?.bell ? new Date(ses.bell).getTime() : NaN, from = ses?.since ? new Date(ses.since).getTime() : NaN;
  useEffect(() => { if (!at) return; const i = setInterval(() => tick(x => x + 1), 15_000); return () => clearInterval(i); }, [at]);
  const m = Math.ceil((at - Date.now()) / 60_000);
  if (!(m > 0)) return null;
  const h = Math.floor(m / 60), d = Math.floor(h / 24), days = d === 1 ? "يوم" : d === 2 ? "يومين" : `${d} أيام`;
  return { left: `${ses!.state === "open" ? "يغلق" : "يفتح"} بعد ${d ? days + (h % 24 ? ` و${h % 24} س` : "") : h ? `${h} س` + (m % 60 ? ` ${m % 60} د` : "") : `${m} د`}`,
    part: at > from ? Math.min(1, Math.max(0, (Date.now() - from) / (at - from))) : null };
}
/** ‏D1265 (المالك 2026-12-31: «ضع مؤقّتاً بشريطٍ يمتلئ بشكلٍ نظيف، وتكون ساعةُ الافتتاح والإغلاق الرسمية حاضرةً أيضاً»): من الجرس السابق إلى القادم */
export function BellBar({ ses, part }: { ses: Session; part: number }) {
  const open = ses.state === "open", [w, go] = useState(0), day = (iso: string) => (dday(iso) === dday(new Date().toISOString()) ? "" : new Date(iso).toLocaleDateString("ar", { weekday: "long", timeZone: "Asia/Riyadh" }) + " ");
  useEffect(() => { const i = requestAnimationFrame(() => go(part)); return () => cancelAnimationFrame(i); }, [part]);
  return (
    <div className="su-bell" data-role="radar-clock">
      <div role="progressbar" aria-label={open ? "ما مضى من جلسة اليوم" : "ما مضى إلى الافتتاح"} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(part * 100)}><i style={{ width: `${w * 100}%` }} /></div>
      <p><span data-role="bell-from">{open ? "الافتتاح" : "الإغلاق"} <bdi dir="ltr">{hhmm(ses.since)}</bdi></span><span data-role="bell-to">{open ? "الإغلاق" : `الافتتاح ${day(ses.bell!)}`.trim()} <bdi dir="ltr">{hhmm(ses.bell)}</bdi></span></p>
    </div>
  );
}
/** قرارُ الارتداد قبل الإغلاق بعشر دقائق، وقرارُ النطاق قبله بخمس (‏D1117) — وما اتُّخذ منهما لا يُنتظر */
export const RNG_BEFORE = 5, DIP_BEFORE = 10;
/* «قرار اليوم» أو باسم يومه — فمن يقرأ في العطلة يعرف متى */
const dayOf = (d?: string) => {
  if (!d) return "القرار";
  try {
    if (d === new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Riyadh" })) return "قرار اليوم";
    return `قرار ${new Date(d + "T12:00:00Z").toLocaleDateString("ar", { weekday: "long", timeZone: "UTC" })}`;
  } catch { return "القرار"; }
};
const hm = (m: number) => `${Math.floor(m / 60)}:${String(Math.floor(m % 60)).padStart(2, "0")}`;

/** الفينيكسُ الصغيرُ بقلبه النابض — في الشريط وفي بطاقة «جهة السوق» (‏D1234)؛ وسرعةُ نبضه من ‎--beat‎ في حاويته */
export const Mini = ({ size, live }: { size: number; live: boolean }) => <span className="su-mini" data-role="su-mini"><SaqrEmblem size={size} live={live} /><i aria-hidden /></span>;
const PILL: Record<Mode, string> = { off: "s-closed", fault: "s-closed", idle: "s-pre", wait: "s-pre", near: "s-open", order: "s-open", hold: "s-open" };

export default function SaqrHeart({ s, ses, compact, merged, corners, state: said }: { s: SaqrState; ses: Session | undefined; compact?: boolean; merged?: boolean; corners?: ReactNode; state?: ReactNode }) {
  const open = ses?.state === "open" && !s.replay, dipOn = !s.stopped && dipRuns(s), rngOn = !s.stopped && rngRuns(s), lv = dipOn ? dipLevels(s.dip) : null, rl = rngOn ? rngLevels(s.rng) : null, toClose = useToClose(ses), left = s.replay ? null : toClose;
  /* في الجلسة يتحرّك القوسُ مع السعر الحيّ، وخارجها آخرُ إغلاق — لا سعرَ ما قبل الافتتاح */
  const live: Record<string, number | null | undefined> = { QQQ: useLive(open ? "QQQ" : null).data?.price, SPY: useLive(open ? "SPY" : null).data?.price, "^GSPC": useLive(open && rngOn ? "^GSPC" : null).data?.price };
  const dips = IDX.map(i => legOf(i, (open && lv && live[i]) || lv?.idx[i]?.px, lv?.idx[i]?.buy_at));
  const legs: Leg[] = rngOn ? [byAway(dips)[0] || dips[0], legOf(SPX, (open && rl && live["^GSPC"]) || rl?.px, rl?.skip ? null : rl?.line, "rng")] : dips;
  const done = !!s.stopped || (!!s.dip?.done && s.dip.date === nyDay()), dipNext = !!s.settings?.dip && !done, rngDone = !!s.rng?.done && s.rng.date === nyDay();
  const mins = left == null ? null : dipNext || !s.settings?.rng ? (done ? null : left - DIP_BEFORE) : rngDone ? null : left - RNG_BEFORE;
  const p = pulseOf(s, open, legs, mins);
  const pos = p.mode === "hold" ? s.positions.find(x => x.rng) || s.positions.find(x => x.dip) || s.positions.find(x => x.day) : null;
  const daily = dailyRuns(s) && !pos, m = daily ? s.side : null, up = m ? m.up / m.n : 0;   // ‏D1232
  /* ‏D1234 (المالك 2026-12-30: «احذف الاثنين… ونكتفي بالحالة فقط الموجودة باللون البرتقالي»): المضاربةُ اليومية بكلمة حالها وحدَها، وما فيها من سببٍ في بطاقة الجهة */
  const lean = dailyRuns(s) && !s.stopped && (daily || !!pos?.day), state = lean ? <span className={"sq-pill " + PILL[p.mode]} data-role="sq-state" key={p.mode}>{p.tag ?? p.title}</span> : said;
  const alive = p.beat > 0, past = !!s.replay && !pos;   // ‏D1125: على الماضي وحده — نموُّها مكانَ سعر الشراء ووقتِ القرار
  const [ready, setReady] = useState(false);            // القوسان يرتفعان من القاعدة عند الظهور
  useEffect(() => { const t = requestAnimationFrame(() => setReady(true)); return () => cancelAnimationFrame(t); }, []);
  const at = lv?.at || (dipOn ? s.dip?.next_at : null) || rl?.at;
  const deciding = mins != null && mins <= 0 && mins > -7;
  const best = byAway(legs)[0];
  const edge = (x: "C" | "P") => { const k = pos?.sides?.find(z => z.right === x)?.k; return k == null ? "—" : (k * 10).toLocaleString("en-US"); };
  const side = (name: string, v: string) => <span className="su-leg"><small>{name}</small><b><Num v={v} /></b></span>;
  const spot = (open && live["^GSPC"]) || rl?.px, bound = (x: "C" | "P", name: string) => (edge(x) === "—" ? side("المؤشر الآن", spot ? Math.round(spot).toLocaleString("en-US") : "—") : side(name, edge(x)));   // ‏D1115: للعقد الواحد حدٌّ واحد
  const leg = (l: Leg) => <span className="su-leg" data-role="su-leg" data-idx={l.idx} data-k={l.k}><CompanyLogo symbol={l.k === "rng" ? "^GSPC" : l.idx} size={24} /><small>{l.k === "rng" ? "إن صعد " : "إن نزل "}<Num v={l.idx} /></small><b><Num v={l.away == null ? "—" : `${l.away.toFixed(1)}%`} /></b></span>;
  const say = <><b data-role="su-title">{p.title}</b>{p.sub && <span data-role="su-sub">{p.sub}</span>}</>;
  const mark = { "data-mode": p.mode, "data-tone": pos ? tone(pos.pl) || "flat" : undefined, "data-beat": p.beat || undefined, style: { "--beat": `${p.beat || 4.8}s` } as CSSProperties };
  return (
    <div className="su-hw" data-role="su-hw" data-compact={compact ? "1" : "0"} data-merged={merged ? "1" : "0"}>
      <div className="su-hw-f"><div>
        <figure className="su-heart" data-role="su-heart" {...mark}>
          {corners}
          <div className="su-dial">
            {s.acct === "sim" && <span className="su-stamp" data-role="su-stamp">{s.replay ? "على تاريخ السوق" : "محاكاة"}</span>}
            <svg viewBox="0 0 320 320" role="img" data-role="su-arcs"
              aria-label={daily ? (m ? `شراء ${m.up}، بيع ${m.n - m.up}` : "جهة السوق: غير متوفّر") : legs.map(l => (l.away == null ? `${l.idx}: غير متوفّر` : `يشتري إن ${l.k === "rng" ? "صعد" : "نزل"} ${l.idx} ‏${l.away.toFixed(1)}%`)).join(" · ")}>
              <defs><linearGradient id="su-heat" gradientUnits="userSpaceOnUse" x1="0" y1="290" x2="0" y2="20"><stop offset="0" className="su-heat-a" /><stop offset="1" className="su-heat-b" /></linearGradient></defs>
              <g className="su-waves" aria-hidden><circle cx={C} cy={C + 20} r={R - 34} /><circle cx={C} cy={C + 20} r={R - 34} /></g>
              <Side fill={ready ? (pos || past ? 1 : daily ? up : legs[0].fill) : 0} w={daily ? "call" : undefined} />
              <Side fill={ready ? (pos || past ? 1 : daily ? (m ? 1 - up : 0) : legs[1].fill) : 0} left w={daily ? "put" : undefined} />
              <path d={`M${C},${C - R - 7} L${C + 6.5},${C - R} L${C},${C - R + 7} L${C - 6.5},${C - R} Z`} className="su-gem" data-role="su-gem" />
              {!pos && !past && !daily && p.mode !== "order" && <text x={C} y={C - R + 24} textAnchor="middle" className="su-gem-t">سعر الشراء</text>}
            </svg>
            <div className="su-core"><SaqrEmblem size={220} live={alive} rich /></div>
          </div>
          <div className="su-base" data-role="su-base">
            {pos ? <>
              {pos.rng ? bound("C", "الحد الأدنى") : side(pos.day ? "سعر الشراء" : "متوسّط الشراء", px(pos.entry_px))}
              <span className="su-midw"><span className="su-mid"><small>{tone(pos.pl) === "neg" ? "خسارته الآن" : "ربحه الآن"}</small><b className={tone(pos.pl)} data-role="su-pl"><Num v={spct(pos.pl_pct)} /></b></span>{state}</span>
              {pos.rng ? bound("P", "الحد الأعلى") : side("السعر الآن", pos.bid == null ? "—" : pos.bid.toFixed(2))}
            </> : past ? <>
              {side("رأس المال", usd(s.capital))}
              <span className="su-mid" data-role="su-past"><small>النمو</small><b className={tone(s.pl)}><Num v={spct(s.pl_pct)} /></b></span>
              {side("القيمة الآن", usd(s.equity))}
            </> : daily ? <>
              {side("شراء", m ? `${m.up}` : "—")}
              <span className="su-midw"><span className="su-mid" data-role="su-side" data-side={m?.word || "none"}><small>جهة السوق</small><b key={m?.word}>{m ? SIDE_AR[m.word] : "—"}</b></span>{state}</span>
              {side("بيع", m ? `${m.n - m.up}` : "—")}
            </> : <>
              {leg(legs[0])}
              {/* ‏D1155 (المالك 2026-12-24: «حالةُ ينتظر الجلسة خلّيها تحت الوقت») */}
              <span className="su-midw"><span className="su-mid" data-role="su-when">{p.mode === "order" ? <><small>الأمر</small><b>قيد التنفيذ</b></> : deciding ? <><small>القرار</small><b>الآن</b></>
                : mins != null && mins > 0 ? <><small>يقرر بعد</small><b><Num v={hm(mins)} /></b></> : <><small>{dayOf(lv?.day || rl?.day)}</small><b><Num v={at || "—"} /></b></>}</span>{state}</span>
              {leg(legs[1])}
            </>}
          </div>
          {!lean && <figcaption className="su-say" data-role="su-say" key={p.mode}>{say}</figcaption>}
        </figure>
      </div></div>
      <div className="su-hw-s" aria-hidden={!compact || !!merged}><div>
        <div className="su-strip" data-role="su-strip" {...mark}>
          <Mini size={58} live={alive} />
          <span className="su-strip-t" key={p.mode}>{say}</span>
          {pos ? <span className="su-strip-n"><b className={tone(pos.pl)}><Num v={spct(pos.pl_pct)} /></b><small>{tone(pos.pl) === "neg" ? "خسارته الآن" : "ربحه الآن"}</small></span>
            : past ? <span className="su-strip-n"><b className={tone(s.pl)}><Num v={spct(s.pl_pct)} /></b><small>النمو</small></span>
            : daily ? null
            : best && <span className="su-strip-n"><b><Num v={`${best.away!.toFixed(1)}%`} /></b><small>حتى الشراء</small></span>}
        </div>
      </div></div>
    </div>
  );
}
