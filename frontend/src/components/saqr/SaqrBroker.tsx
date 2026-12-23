/* ══ ‏D1066: حسابُ IBKR التجريبيّ في «المحفظة» — مرآةٌ للقراءة ══
   المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
   ما يُعرض هو ما أكّدته IBKR لا ما نواه صقر: بلا ربطٍ لا تظهر البطاقة، والانقطاعُ يُقال بسببه، وآخرُ قراءةٍ تُعرض بوقتها موسومةً بها،
   والغائبُ «غير متوفّر» لا رقمٌ مقدَّر. وهي للمالك وحده (‏/market/saqr/broker). */
import { useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useAuthStore } from "../../store/authStore";
import { marketApi } from "../../services/api";
import { optionTitle, dayMonth } from "../../lib/options";
import { useBroker, useSaqr, money, smoney, tone, hhmm, stamp, type BkContract, type SleeveAgg } from "./saqr";
import Fold from "./SaqrFold";
import Toggle from "../common/Toggle";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const NA = () => <span className="sqb-na">غير متوفّر</span>;

const isoDay = (e: string | null) => (e && /^\d{8}$/.test(e) ? `${e.slice(0, 4)}-${e.slice(4, 6)}-${e.slice(6, 8)}` : null);
/* ‏D1105: عقدُ النطاق (‏XSPBW) بما يعنيه لا برمزه: ‏C يدفع عند درجته فأعلى و‏P دونها — ودرجتُه عُشرُ نقاط المؤشّر */
const isBin = (c: BkContract) => c.sym === "XSPBW" && c.strike != null && !!c.right;
const title = (c: BkContract): ReactNode => {
  const d = isoDay(c.expiry);
  if (isBin(c)) { const k = <Num v={(c.strike! * 10).toLocaleString("en-US")} />; return <><Num v="S&P 500" /> {c.right === "C" ? <>عند {k} فأعلى</> : <>دون {k}</>}</>; }
  return c.sec === "OPT" && c.strike != null && c.right && d
    ? optionTitle({ root: c.sym, strike: c.strike, type: c.right === "C" ? "call" : "put", expiry: d })
    : c.sym;
};
const sub = (c: BkContract) => {
  const d = isoDay(c.expiry);
  if (isBin(c)) return d ? `عقد نطاق · ${dayMonth(d)}` : "عقد نطاق";
  return c.sec === "OPT" ? (d ? `عقد خيار · ${dayMonth(d)}` : "عقد خيار") : c.sec === "STK" ? "سهم" : c.sec;
};
const SIDE: Record<string, string> = { BOT: "شراء", BUY: "شراء", SLD: "بيع", SELL: "بيع" };
/* ‏D1067: حالُ الأمر في سجلّ IBKR بالعربية — وما لا يُعرف يُعرض كما جاء */
const STATUS: Record<string, string> = { Filled: "منفَّذ", Cancelled: "ملغى", ApiCancelled: "ملغى", Inactive: "غير نشط", Submitted: "مُرسَل",
  PreSubmitted: "بانتظار التفعيل", PendingSubmit: "قيد الإرسال", PendingCancel: "قيد الإلغاء" };
const OTYPE: Record<string, string> = { MKT: "بسعر السوق", MOC: "بسعر الإغلاق", STP: "وقف", TRAIL: "وقفٌ متحرّك" };
const LIMIT: Record<string, string> = { LMT: "محدَّد عند", LOC: "بسعر الإغلاق في حدّ" };
/* ‏IBKR تعطي متوسّطَ تكلفة العقد مضروباً في مضاعفه (100) وسعرَه السوقيَّ للسهم الواحد — فيُعرضان بوحدةٍ واحدة */
const perUnit = (p: { sec: string; mult: number | null; avg: number | null }) => (p.avg == null ? null : p.sec === "OPT" && p.mult ? p.avg / p.mult : p.avg);

/* ‏D1071: علامةُ الأمر — صقر · المختبر · امتحان — وما بلا علامةٍ أمرٌ للمالك نفسه */
const tag = (ref: string | null) => {
  const r = String(ref || "");
  if (!r.startsWith("saqr:")) return null;
  const k = r.split(":")[1] || "";
  return <span className="sq-pill s-closed sqb-tag" data-role="sqb-tag">{k === "main" ? "صقر" : k === "test" ? "امتحان" : "المختبر"}</span>;
};

/* ‏D1071 · ‏D1072: الحصص — نتائجُها من تنفيذات IBKR (حصّةُ صقر بجانب محفظته المقيسة، وحصصُ المختبر بقاعدتها) */
function Sleeve({ name, a, susd }: { name: string; a: SleeveAgg; susd: (v: number) => string }) {
  return (
    <li className="su-line" data-role="sqb-sleeve">
      <span><b>{name}</b><small>نُفّذ <Num v={`${a.filled}`} /> من <Num v={`${a.sent}`} /> · مغلقة <Num v={`${a.closed}`} />{a.closed > 0 && <>، رابحة <Num v={`${a.wins}`} /></>}{a.open > 0 && <> · مفتوحة <Num v={`${a.open}`} /></>}</small></span>
      <b className={tone(a.pl)}><Num v={susd(a.pl)} /></b>
    </li>
  );
}

/* ‏D1122 (المالك 2026-12-23: «ضع خيارَ أمانٍ سويتش لفكّ الربط عندما أدخل بنفسي أو سويتش لوقف الأوامر ذاتية القيادة للحساب»): مفتاحا الأمان في شاشة
   الحساب نفسِه — الربطُ (جلسةُ صقر في IBKR)، والأوامرُ الآليّة وسببُ إيقافها. (وكان مفتاحُ الأوامر في «الإعدادات» منذ ‏D1091 والحسابُ تبويباً في صقر) */
function Safety({ held, onLink }: { held: string | null; onLink: () => void }) {
  const owner = useAuthStore((st: any) => st.isOwner);
  const v = useBroker(!!owner).data;
  const sl = useSaqr("us").data?.sleeves;
  const qc = useQueryClient();
  const toggle = useMutation({ mutationFn: (on: boolean) => marketApi.saqrSettings({ broker: on }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  const [err, setErr] = useState("");
  const link = useMutation({ mutationFn: (on: boolean) => marketApi.saqrBrokerLink(on), onMutate: () => setErr(""),
    onSuccess: (r, on) => { const st = r.data.data; qc.setQueryData(["saqr", "us"], st); qc.setQueryData(["saqr-broker"], (o: any) => (o ? { ...o, health: { ...o.health, held: st?.sleeves?.held ?? null } } : o)); if (on) onLink(); setTimeout(() => qc.invalidateQueries({ queryKey: ["saqr-broker"] }), on ? 15e3 : 2500); },
    onError: (e: any) => setErr(e?.response?.data?.detail || "تعذّر تغيير الربط، والحال كما كانت.") });
  if (!owner || !v?.linked || !sl) return null;
  const orders = !(v.health?.live && v.health?.readonly !== false), stay = (sl.main?.open || 0) > 0 && (!!held || (orders && !sl.on));   // ‏D1101: الأساسيُّ للقراءة — لا أوامرَ تُوقَف
  return (
    <section className="su-sec sqb-switch" data-role="sqb-switch">
      <header className="su-h"><h3>الأمان</h3></header>
      <div className="sqb-sw" data-role="sqb-link" data-on={held ? "0" : "1"}>
        <span className="sqb-sw-l">الربط بالحساب<small>{link.isPending ? "ينفَّذ الآن…" : held ? <>مفصول منذ <Num v={hhmm(held)} />. ادخل حسابك بنفسك، ثم أعد الربط</> : "افصله قبل أن تدخل حسابك بنفسك"}</small></span>
        <span data-role="sqb-link-toggle"><Toggle checked={!held} onChange={x => link.mutate(x)} disabled={link.isPending} label={<span className="sr-only">الربط بالحساب</span>} /></span>
      </div>
      {orders && <div className="sqb-sw" data-role="sqb-on" data-on={sl.on ? "1" : "0"}>
        <span className="sqb-sw-l">أوامر صقر الآلية<small>{held ? "متوقفة حتى يعود الربط" : sl.on ? "يشتري صقر ويبيع في الحساب وحده" : "لا يرسل صقر أي أمر إلى الحساب"}</small></span>
        <span data-role="sqb-toggle"><Toggle checked={sl.on} onChange={v2 => toggle.mutate(v2)} disabled={toggle.isPending || !!held} label={<span className="sr-only">أوامر صقر الآلية</span>} /></span>
      </div>}
      {err && <p className="sqb-err" role="alert" data-role="sqb-link-err">{err}</p>}
      {stay && <p className="sqb-err" data-role="sqb-stay">في الحساب مركز اشتراه صقر، ولن يبيعه حتى {held ? "تعيد الربط" : "تفعّل الأوامر"}.</p>}
      {sl.paused && sl.why && <p className="sqb-err" data-role="sqb-paused">{sl.why}</p>}
    </section>
  );
}

export default function SaqrBroker() {
  const owner = useAuthStore((st: any) => st.isOwner);
  const q = useBroker(!!owner);
  const v = q.data;
  const sq = useSaqr("us").data;
  /* ‏D1091 (المالك: «بدل جملة لم تردّ البوّابة في وقتها — حالةُ الاتّصال، وبنفس الصفّ زرُّ تحديثٍ يدويّ»): متّصلٌ ⇐ يُقرأ الحسابُ الآن،
     ومنقطعٌ ⇐ تُعاد البوّابةُ بدخولٍ جديد (نحو دقيقتين) ويُتابَع حتى تتّصل */
  const [retry, setRetry] = useState<number>(0);
  const re = useMutation({ mutationFn: () => marketApi.saqrBrokerReconnect(), onSettled: () => { setRetry(Date.now() + 4 * 60e3); setTimeout(() => q.refetch(), 15e3); } });
  if (!owner || !v || !v.linked) return null;
  const sl = sq?.sleeves;
  const snap = v.snapshot ?? v.stale;
  const held = (v.health?.held || sl?.held) ?? null;                 // ‏D1122: فصله المالك
  const live = v.connected && !!v.snapshot && !held;
  const waking = !live && !held && (re.isPending || Date.now() < retry);
  const refresh = () => (live ? q.refetch() : re.mutate());
  const usd = money(snap?.ccy || "USD"), susd = smoney(snap?.ccy || "USD");
  const sm = snap?.summary;
  const fig = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={usd(x, Math.abs(x) < 10_000 ? 2 : 0)} />);   // ‏D1121: حسابٌ بمئتين يُقرأ بسنتاته
  const pl = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={susd(x)} className={tone(x)} />);
  const flow = !!sq?.settings?.fwd, labs = Object.entries(sl?.labs || {}).filter(([, L]) => L.sent > 0 && (flow || L.open > 0));   // ‏D1104: حصّةُ مختبرٍ توقّف مسارُه لا تزاحم
  const busy = !!snap && (snap.positions.length + snap.orders.length + snap.fills.length) > 0;
  return (
    <div className="su-bk" data-role="sqb" data-live={live ? "1" : "0"}>
      <header className="su-bk-h">
        <span className="su-bk-n"><b data-role="sqb-name">حساب IBKR {v.health?.live ? "الأساسي" : "التجريبي"}</b>
          {snap && <small data-role="sqb-at">{live ? "آخر تحديث" : "آخر قراءة"} <Num v={hhmm(snap.at)} /> · <Num v={snap.account} /></small>}</span>
        {v.health?.readonly !== false && <span className="sq-pill s-closed" data-role="sqb-ro">قراءةٌ فقط</span>}
        <span className={"sq-pill " + (live ? "s-open" : waking ? "s-pre" : "s-closed")} data-role="sqb-state">
          {live ? "متّصل" : held ? "مفصول بطلبك" : waking ? "يعيد الاتصال…" : "غير متّصل"}
        </span>
        <button type="button" className="sq-btn sqb-refresh" data-role="sqb-refresh" onClick={refresh} disabled={re.isPending || q.isFetching || waking || !!held}
          aria-label={live ? "تحديث" : "إعادة الاتصال"} title={live ? "تحديث" : "إعادة الاتصال"}>
          <RefreshCw size={14} className={q.isFetching || waking ? "spin" : ""} aria-hidden /> تحديث
        </button>
      </header>
      {/* ‏D1101: الدخولُ إلى الأساسيّ بموافقةٍ على جوال المالك — وهي وحدَها ما يُطلب منه هنا */}
      {!live && !held && v.health?.live && <p className="sqb-err" data-role="sqb-approve">اضغط «تحديث»، ثم وافق على الدخول في تطبيق IBKR على جوالك.</p>}
      {snap ? (
        /* ‏D1067 (المالك 2026-12-16: «اريد واجهة انتراكتيف بروكر تكون بياناتها عندي في التطبيق اراها حتى لا احتاج للدخول»): ربحُ اليوم كما تحسبه IBKR */
        <dl className="su-facts" data-role="sqb-figs">
          <div><dt>صافي السيولة</dt><dd>{fig(sm?.NetLiquidation)}</dd></div>
          <div><dt>النقد</dt><dd>{fig(sm?.TotalCashValue)}</dd></div>
          <div><dt>القوّة الشرائية</dt><dd>{fig(sm?.BuyingPower)}</dd></div>
          <div><dt>ربح اليوم</dt><dd data-role="sqb-pnl">{pl(snap.pnl?.daily)}</dd></div>
          <div><dt>غير المحقّق</dt><dd>{pl(snap.pnl?.unreal ?? sm?.UnrealizedPnL)}</dd></div>
          <div><dt>المحقّق</dt><dd>{pl(snap.pnl?.real ?? sm?.RealizedPnL)}</dd></div>
        </dl>
      ) : <p className="su-empty" data-role="sqb-none">لا توجد قراءةٌ من الحساب حالياً.</p>}

      <Safety held={held} onLink={() => setRetry(Date.now() + 4 * 60e3)} />

      {/* ‏D1100 (المالك: «هيا أنجز العمل لننتقل للحساب الأساسيّ»): كم صفقةً متتاليةً نُفّذت بلا خطأ من العشر اللازمة */}
      {sl?.drill && (
        <section className="su-sec" data-role="sqb-drill">
          <header className="su-h"><h3>امتحان التنفيذ</h3><span className="su-note"><Num v={`${sl.drill.clean}`} /> من <Num v={`${sl.drill.need}`} /></span></header>
          <ol className="su-steps" aria-hidden>{Array.from({ length: sl.drill.need }, (_, i) => <li key={i} className={i < sl.drill!.clean ? "on" : ""} />)}</ol>
          <p className="su-exit">{sl.drill.done ? "اكتمل: نُفّذت الصفقات المتتالية بلا خطأ."
            : sl.drill.why || "سهمٌ واحد يُشترى عند الإغلاق ويُباع عند إغلاق اليوم التالي، تمهيداً للحساب الأساسي."}</p>
        </section>
      )}
      {sl && <ul className="su-lines" data-role="sqb-sleeves">
        <Sleeve name="صفقات صقر" a={sl.main} susd={susd} />
        {labs.map(([k, L]) => <Sleeve key={k} name={`المختبر: ${L.label}`} a={L} susd={susd} />)}
      </ul>}

      {snap && (
        <section className="su-sec" data-role="sqb-now">
          <header className="su-h"><h3>في الحساب الآن</h3></header>
          {!busy && <p className="su-empty" data-role="sqb-empty">لا توجد مراكز ولا أوامر ولا تنفيذات اليوم.</p>}
          {snap.positions.length > 0 && <>
            <h4 className="su-h4">المراكز المفتوحة</h4>
            <ul className="su-lines" data-role="sqb-pos">
              {snap.positions.map((p, i) => (
                <li key={`${p.sym}-${p.local || i}`} className="su-line">
                  <span><b>{title(p)}</b><small>{sub(p)} · الكمية <Num v={`${p.qty ?? "—"}`} /> · المتوسّط {perUnit(p) == null ? <NA /> : <Num v={usd(perUnit(p))} />}</small></span>
                  <span className="e"><b className={tone(p.upnl ?? 0)}>{p.upnl == null ? <NA /> : <Num v={susd(p.upnl)} />}</b><small>{p.px == null ? <NA /> : <Num v={usd(p.px)} />}</small></span>
                </li>
              ))}
            </ul>
          </>}
          {snap.orders.length > 0 && <>
            <h4 className="su-h4">الأوامر المعلّقة</h4>
            <ul className="su-lines" data-role="sqb-orders">
              {snap.orders.map((o, i) => (
                <li key={`o-${i}`} className="su-line">
                  <span><b>{SIDE[o.side] || o.side} · {title(o)} {tag(o.ref)}</b>
                    <small>{LIMIT[o.type] && o.lmt != null ? <>{LIMIT[o.type]} <Num v={usd(o.lmt)} /></> : OTYPE[o.type] || o.type} · {STATUS[o.status] || o.status}</small></span>
                  <b><Num v={`${o.qty ?? "—"}`} /></b>
                </li>
              ))}
            </ul>
          </>}
          {snap.fills.length > 0 && <>
            <h4 className="su-h4">تنفيذات اليوم</h4>
            <ul className="su-lines" data-role="sqb-fills">
              {snap.fills.slice(-8).reverse().map((f, i) => (
                <li key={`f-${i}`} className="su-line">
                  <span><b>{SIDE[f.side] || f.side} · {title(f)} {tag(f.ref)}</b>
                    <small>الكمية <Num v={`${f.qty ?? "—"}`} /> · <Num v={hhmm(f.t)} />{f.fee != null && <> · عمولة <Num v={usd(f.fee)} /></>}</small></span>
                  <b><Num v={f.px == null ? "—" : usd(f.px)} /></b>
                </li>
              ))}
            </ul>
          </>}
        </section>
      )}
      {/* ‏D1067: سجلُّ الأوامر — المنفّذةُ والملغاة كما في تبويب الأوامر في IBKR. ‏D1069: وسيطٌ لا يحمله (أقدمُ من ‏D1067) ⇒ «غير متوفّر» */}
      {snap && (
        <Fold title="سجلّ الأوامر" note={snap.history === undefined ? "غير متوفّر" : <Num v={`${snap.history.length}`} />} role="sqb-log">
          {snap.history === undefined ? <p className="su-empty" data-role="sqb-history-na">سجلّ الأوامر غير متوفّر.</p> : snap.history.length ? (
            <ul className="su-lines" data-role="sqb-history">
              {snap.history.slice(0, 10).map((h, i) => (
                <li key={`h-${i}`} className="su-line" data-status={h.status}>
                  <span><b>{SIDE[h.side] || h.side} · {title(h)} {tag(h.ref)}</b>
                    <small>الكمية <Num v={`${h.filled ?? 0}`} /> من <Num v={`${h.qty ?? "—"}`} />{h.avg != null && <> · بمتوسّط <Num v={usd(h.avg)} /></>}{h.t && <> · <Num v={stamp(h.t)} /></>}</small></span>
                  <span className={"sq-pill " + (h.status === "Filled" ? "s-open" : "s-closed")}>{STATUS[h.status] || h.status}</span>
                </li>
              ))}
            </ul>
          ) : <p className="su-empty" data-role="sqb-history-empty">لا توجد أوامر سابقة حالياً.</p>}
        </Fold>
      )}
    </div>
  );
}
