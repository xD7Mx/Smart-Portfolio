/* ══ صقر — المسارات ══ (‏D1036 بأمر المالك 2026-12-15: «أعِد تصميمَ تبويبات صقر كاملةً بواجهةٍ بسيطة»)
   ‏D1079 (المالك 2026-12-17: «اجعل المساراتِ بقائمةٍ قابلةٍ للطيّ ومطويّةٍ تلقائيّاً… وضع أفضلَ سعرٍ ابتدائيٍّ لكلّ مسار»):
   سطرٌ لكلّ مسار — اسمُه وحالُه وحالُ رأس ماله وزرُّ تفعيله — ويُفتح بنقرةٍ على قاعدته وخروجه وقياسه بسطرٍ واحدٍ لكلٍّ.
   والأرقامُ من القياس نفسِه (‏scripts/research/saqr_paths · ‏uoa_rule_probe) — لا تُخمَّن. */
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Play, Pause, ChevronDown, BarChart3, CornerRightUp, MoonStar, Split, TrendingUp, Waves, type LucideIcon } from "lucide-react";
import { marketApi } from "../../services/api";
import Toggle from "../common/Toggle";
import { guardOn, money, useBook, type SaqrState } from "./saqr";

const Num = ({ v }: { v: string }) => <bdi dir="ltr" className="tabular-nums">{v}</bdi>;

type P = { k: "dip" | "rng" | "trend" | "fwd" | "gap" | "vol" | "hi52"; name: string; rule: string; exit: string; proof: string; limit: (s: SaqrState) => number | null; limLab?: string; limTxt?: string; day?: { rule: string; proof: string } };
/* ‏D1089 (المالك: «اعتمد 3 بالمئة»): الحدُّ 200$ أو ربعُ المحفظة الصغيرة، ومتى زاد 3٪ منها على 200$ فهو الحدّ — وللتدفّق لليوم كلِّه */
const dayLimit = (s: SaqrState) => Math.round(Math.max(Math.min(200, (s.equity || 0) * 0.25), (s.equity || 0) * 0.03)) || null;
const PATHS: P[] = [
  /* ‏D1098 (المالك 2026-12-21: «أريد أن أرى المحفظةَ خضراء… والأهمّ أن تنجح برأس مالٍ ابتدائيٍّ 200 دولار»): القاعدةُ وقياسُها في ‏scripts/research/saqr_paths/rebound_close.py */
  { k: "dip", name: "مسار الارتداد", rule: "هبوطٌ حاد في QQQ أو SPY يُشترى بسعر الإغلاق بأسهم TQQQ أو UPRO: أربع دفعات في السوق الصاعد، ومرةٌ بنصف النقد في الهابط.",
    exit: "عند الارتداد والمركز رابح. وبأيّ نتيجةٍ إذا نزل المؤشر دون متوسط 200 يوم، أو بعد 10 جلسات في السوق الهابط.",
    proof: "20 سنة بأسعار QQQ وSPY من IBKR وعمولاتها المتدرّجة: 200$ صارت 2,032$ (+12% في السنة)، ونجح 91% من 266 صفقة، و17 سنةً رابحة من 21، وأعمق هبوطٍ −37%.", limit: () => null, limLab: "حجم الدخول", limTxt: "حتى كامل النقد" },
  /* ‏D1105 (المالك 2026-12-22: «أريد نتائجَ يوميةً وأسبوعية»): القاعدةُ وقياسُها في ‏scripts/research/saqr_paths/range_daily.py */
  { k: "rng", name: "النطاق اليومي", rule: "‏S&P 500 قبل الإغلاق فوق أعلى إغلاقٍ في 20 جلسة ومتوسط 200 يوم: يشتري للجلسة القادمة عند حدٍّ أدنى للمؤشر، بعقدين من عقود XSP في أمرٍ واحد: يبيع عند الحدّ ويشتري تحته.",
    exit: "يُحسم وحده بإغلاق الجلسة القادمة: يربح عند الحدّ فأعلى، وأكبر خسارةٍ كلفتُه.",
    proof: "1,601 ليلةً منذ 1991 بأسعارٍ محسوبة على أسعار IBKR: نجح 83% منها بعرض نقطةٍ واحدة ومتوسط الصفقة بعد العمولة +5.3% من كلفتها، و84% بعرض ثلاث ومتوسطها +7.0%.", limit: () => null, limLab: "حجم الدخول", limTxt: "نحو 20% من المحفظة، و30% ليلةَ ينزل مؤشر الخوف 5%، ولا يقلّ عن أمرٍ واحد." },   /* ‏D1116 · ‏D1139 */
  /* المساراتُ الأربعةُ السابقة: أُعيد قياسُها على حركة الصندوق أو السهم نفسِه بلا تسعير عقود (‏scripts/research/saqr_paths/old_paths.py) فلم تثبت أفضليّتُها */
  /* ‏D1232 (المالك 2026-12-30: «دعنا نطبق المضاربة اليومي بدون اختبار… ولنرى ما سيحدث»): قياسُ جهتها في ‏H305، وعقدُها يُقاس وهو يعمل */
  { k: "fwd", name: "المضاربة اليومية", rule: "صفقة واحدة في اليوم في جهة السوق: شراء إذا اتفقت قراءات SPY وQQQ ومعظم الشركات الكبرى على الصعود، وبيع إذا اتفقت على الهبوط. والعقد من تنبيهات الراصد بما يتسع له الرصيد.",
    exit: "في يومه: عند وقف الخسارة، أو الوقف المتحرك الذي يحمي الربح، أو متى انقلبت الجهة، وإلا قبل الإغلاق بعشر دقائق.",
    proof: "أكمل السوق في الجهة نفسها في 57% من 1,297 يوماً منذ 2016، وفي 61% منذ 2022. ونتيجة العقد تُقاس الآن في الحساب التجريبي.", limit: () => null, limLab: "حجم الدخول", limTxt: "من إعدادات إدارة المخاطر.",   /* ‏D1056 · ‏D1089 · ‏D1114: وفي محفظة التجارب باتّجاه اليوم نفسِه */
    day: { rule: "أعلى تنبيهات الراصد قيمةً لأجل يومٍ أو أقل باتجاه اليوم نفسه: عقود بيعٍ متى نزل SPY وQQQ ‏0.3% عن إغلاق أمس، وعقود شراءٍ متى صعدا مثلها.",
      proof: "5,134 تنبيهاً في سبعة أيام بأسعارها الحقيقية: عقود البيع خسرت في كل أيامها، والعقود الرخيصة خسرت 15 إلى 50%، فلا أفضلية مثبتة." } },
  /* ‏D1077 (المالك 2026-12-17: «الماضي هو دليلُ وإثباتُ المستقبل»): من صفقة المنافس الثاني، مقيسٌ بمعاييرنا */
  { k: "gap", name: "مسار الفجوة", rule: "يفتح SPY أو QQQ أو IWM هابطاً 1% أو أكثر: عقد شراءٍ لأجل اليوم فوق الافتتاح بـ1%، صفقةٌ واحدة في اليوم.",
    exit: "عند ×4، وإلا قبل إغلاق اليوم، بلا وقف.",
    proof: "أُعيد قياسه على حركة الصناديق نفسها منذ 2006: +0.02% في اليوم مقابل +0.01% لكل الأيام، فلا أفضلية مثبتة.",
    limit: dayLimit },
  { k: "vol", name: "زخم الحجم", rule: "سهمٌ بحجمٍ فوق 150% من متوسطه في يومٍ صاعد، والسوق صاعدٌ أو الخوف منخفض.",
    exit: "عند +50% أو −50%، وإلا قبل الانتهاء بيومين.",
    proof: "أُعيد قياسه على السهم نفسه منذ 2006: −0.04% عن أيامه المعتادة، فلا أفضلية مثبتة.", limit: () => 250 },
  { k: "trend", name: "قاعدة الاتّجاه", rule: "شراءٌ عند السعر لصناديق المؤشرات والقطاعات والسوق صاعد، بأجلٍ أقربه إلى 45 يوماً.",
    exit: "قبل الانتهاء بيومين، بلا هدفٍ ولا وقف.",
    proof: "أُعيد قياسه على الصناديق نفسها منذ 2006: +0.5% في الشهر والسوق صاعد مقابل +1.6% في غيره، فلا أفضلية مثبتة.", limit: s => (s.settings?.per_trade as number) || null },
];

/* ‏D1133 (المالك 2026-12-23: «نعم أقبل» — عقدٌ واحدٌ بعد العمليات العشر): ما يعمل في الحساب الأساسيّ وحدَه — عقدُ ليالي القوّة، ثمّ الارتدادُ من 400$ */
const PATHS_MAIN: P[] = [
  { ...PATHS[1], name: "ليلة القوّة", rule: "‏S&P 500 قبل الإغلاق فوق أعلى إغلاقٍ في 20 جلسة ومتوسط 200 يوم: يشتري للجلسة القادمة عند حدٍّ أدنى للمؤشر، بعقدين من عقود XSP في أمرٍ واحد.",
    exit: "يُحسم وحده بإغلاق الجلسة القادمة: يربح إن أُغلق المؤشر عند الحدّ فأعلى.",
    proof: "1,601 ليلةً منذ 1991 بأسعارٍ محسوبة: نجح 83% منها، ومتوسط الصفقة بعد عمولة الحساب +5.4% من كلفتها.", limTxt: "أمرٌ واحد في الليلة، نحو 80$." },
  PATHS[0],
];

/* ‏D1060: مسارُ صقر السعوديّ — القمّةُ السنوية */
const PATHS_SA: P[] = [
  { k: "hi52", name: "مسار القمّة السنوية", rule: "سهمٌ سائلٌ يغلق فوق أعلى إغلاقٍ في سنة، يُشترى قرب إغلاق الجلسة.",
    exit: "وقفٌ متحرّك 12% من أعلى سعرٍ بعد الدخول، أو بعد 40 جلسة.",
    proof: "عشر سنين (380 سهماً): +4.8% للصفقة و+1.5% في النصفين مقابل +1.7% و−1.7% للعشوائي، وناجحٌ في التركيبات الأربع والعشرين.",
    limit: s => (s.hi52?.budget as number) || null },
];

/* ‏D1168: لكلّ مسارٍ أيقونتُه في صقر الأمريكيّ — بالمربّع نفسِه الذي لمفتاحي الوسيط */
const ICON: Record<P["k"], LucideIcon> = { dip: CornerRightUp, rng: MoonStar, fwd: Waves, gap: Split, vol: BarChart3, trend: TrendingUp, hi52: TrendingUp };

/* ‏D1261 (المالك 2026-12-31): ومتى فُعّلت إدارةُ المخاطر فحجمُ كلّ مسارٍ منها، ويخرج عندها قبل قاعدته — إلا النطاقَ فلا يُباع قبل حسمه */
const EXIT = (p: P, on: boolean) => (on && p.k !== "fwd" && p.k !== "rng" ? `${p.exit.replace(/، بلا (هدفٍ ولا )?وقف/, "")} وقبل ذلك إن بلغ وقف إدارة المخاطر أو هدفها.` : p.exit);
const SIZE = (p: P, on: boolean) => (p.k === "fwd" ? (on ? p.limTxt : "تلقائي: تصغر حصته كلما كبر الرصيد.") : !on ? p.limTxt : p.k === "dip" ? "حتى مبلغ الصفقة في إدارة المخاطر." : p.k === "rng" ? `${p.limTxt} ولا تزيد كلفته على الخسارة المحددة في إدارة المخاطر.` : p.limTxt);

/* ‏D1079: حالُ رأس المال — بقوّته الكاملة، أو يتدرّج حتى رأس ماله الأمثل (يعمل مخفَّفاً بقاعدة الربع)، أو ينتظره (عقدٌ بكلفةٍ ثابتة) */
function capOf(s: SaqrState, k: string, usd: (v: number, d?: number) => string) {
  const c = s.path_caps?.[k];
  if (!c) return null;
  const low = (s.equity || 0) < c.full, full = !low && !c.wait;
  return { full, at: low ? usd(c.full, 0) : "", pill: full ? "بقوّته الكاملة" : !low ? "ينتظر اكتمال امتحان الأسهم" : (c.mode === "scale" ? "يكتمل عند" : "يبدأ عند"),
    need: usd(c.full, 0), note: c.mode === "scale" ? "ودونه يعمل بحجمٍ مخفَّف" : c.wait ? "بعد اكتمال امتحان الأسهم، ولا يدخل دونه" : "ولا يدخل دونه" };
}

/* ‏D1107 · ‏D1133: ومحفظةُ الحساب الأساسيّ لا يُعرض فيها إلا ما يعمل فيها، وما لم يبلغ رأسُ ماله بدايتَه لا يُفعَّل قبلها */
/* ‏D1104: ‏only في لوحة الأمريكيّ الجديدة — المسارُ العاملُ وحده (‏live) أو الموقوفةُ وحدها داخل «خيارات إضافية» (‏idle)، والحالُ مفتاحٌ لا وسمٌ وزرّ */
export default function SaqrPaths({ s, owner, market = "us", only }: { s: SaqrState; owner: boolean; market?: "us" | "sa"; only?: "live" | "idle" }) {
  const qc = useQueryClient(), book = useBook(market);
  const usd = money(s.ccy);
  const [open, setOpen] = useState<string | null>(null);   /* مطويّةٌ كلُّها افتراضاً، ويُفتح واحدٌ في كلّ مرّة */
  const set = useMutation({ mutationFn: (u: Record<string, boolean>) => marketApi.saqrSettings(u, book), onSuccess: r => qc.setQueryData(["saqr", book], r.data.data) });
  const all = market === "sa" ? PATHS_SA : s.acct === "live" || s.stopped ? PATHS_MAIN : PATHS, isOn = (p: P) => !!(s.settings as any)?.[p.k];
  const keep = all === PATHS ? ["fwd"] : ["dip", "rng", "hi52"], live = all.filter(p => keep.includes(p.k) || isOn(p)).sort((a, b) => +(b.k === "fwd") - +(a.k === "fwd")), idle = all.filter(p => !live.includes(p));   // ‏D1098: العاملُ أوّلاً، والموقوفُ تحته بعنوانه
  return (
    <section className="sqx" data-role="sqx">
      {(only === "live" ? live : only === "idle" ? idle : [...live, null, ...idle]).map(p => {
        if (!p) return idle.length ? <h3 key="idle" className="sq-sec-h" data-role="sqx-idle">مسارات موقوفة</h3> : null;
        const on = isOn(p), safe = market === "us" && guardOn(s), size = SIZE(p, safe);
        const lim = p.limit(s), tx = (s.settings?.day && p.day) || p;
        const cap = capOf(s, p.k, usd);
        const isOpen = open === p.k;
        const bid = `sqx-b-${market}-${p.k}`, I = ICON[p.k];
        /* ‏D1259 (المالك 2026-12-30: «احفظ حقوق المسار المفعل، الصفقة التي يدخلها مسار معين تسجل نسبة الفوز أمام كل مسار في الإعدادات»): من سجلّ المسار في الخادم — يبقى له ولو أُوقف أو بدأت محفظةٌ جديدة.
           و«ضع نسبة الفوز مجردة وخلي الشكل نظيف»: النسبةُ وحدَها في السطر، وعددُها ومبلغُ البداية داخلَه */
        const w = s.record?.[p.k];
        return (
          <article key={p.k} className="sqx-card card" data-role="sqx-path" data-path={p.k} data-on={on ? "1" : "0"} data-open={isOpen ? "1" : "0"}>
            <header className="sqx-head">
              <button type="button" className="sqx-sum" onClick={() => setOpen(isOpen ? null : p.k)} aria-expanded={isOpen} aria-controls={bid} data-role="sqx-open">
                <ChevronDown size={16} className="sqx-ic" aria-hidden />
                {only && <span className="bk-ic" data-side={on ? "in" : undefined} aria-hidden><I size={18} /></span>}
                <b className="sqx-name">{p.name}</b>
                {only && w && <b className="sqx-pc"><span className="sr-only">نسبة الفوز </span><bdi dir="ltr" className="tabular-nums" data-role="sqx-win">{Math.round((w.wins / w.n) * 100)}%</bdi></b>}
                {!only && <span className={"sq-pill " + (on ? "s-open" : "s-closed")}>{on ? "مفعَّل" : "موقوف"}</span>}
                {cap && !only && <span className={"sq-pill " + (cap.full ? "s-open" : "s-pre")} data-role="sqx-cap" data-full={cap.full ? "1" : "0"}>{cap.pill}{cap.at && !cap.full && <> <Num v={cap.at} /></>}</span>}
              </button>
              {only ? <span data-role="sqx-toggle"><Toggle checked={on} onChange={v => set.mutate({ [p.k]: v })} disabled={!owner || set.isPending || (s.acct === "live" && !!cap && !cap.full && !on)} label={<span className="sr-only">{p.name}</span>} /></span> : owner && (
                <button type="button" className={(on ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => set.mutate({ [p.k]: !on })} disabled={set.isPending}
                  data-role="sqx-toggle" aria-pressed={on}>
                  {on ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}
                </button>
              )}
            </header>
            <div className="sqx-body" id={bid} data-role="sqx-body">
              <div>
                <dl className="sqx-rows">
                  {only && <div data-role="sqx-rec"><dt>نتائجه</dt><dd>{w ? <>رابحة <Num v={`${w.wins}`} /> من <Num v={`${w.n}`} /> · متوسط الصفقة <Num v={`${w.avg > 0 ? "+" : ""}${w.avg}%`} /> · منذ <Num v={w.since.split("-").reverse().join("/")} /></> : on ? "لا صفقات بعد" : "لا صفقات"}</dd></div>}
                  <div><dt>القاعدة</dt><dd>{tx.rule}</dd></div>
                  <div><dt>الخروج</dt><dd>{EXIT(p, safe)}</dd></div>
                  <div><dt>القياس</dt><dd>{tx.proof}</dd></div>
                  <div><dt>{p.limLab || "حدّ الصفقة"}</dt><dd>{size || (lim ? <Num v={usd(lim, 0)} /> : "غير متوفّر")}</dd></div>
                  {cap && <div data-role="sqx-cap-row"><dt>رأس ماله</dt><dd><Num v={cap.need} /> {cap.note}</dd></div>}
                </dl>
              </div>
            </div>
          </article>
        );
      })}
    </section>
  );
}
