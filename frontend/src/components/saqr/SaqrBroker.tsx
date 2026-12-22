/* ══ ‏D1066: حسابُ IBKR التجريبيّ في «المحفظة» — مرآةٌ للقراءة ══
   المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
   ما يُعرض هو ما أكّدته IBKR لا ما نواه صقر: بلا ربطٍ لا تظهر البطاقة، والانقطاعُ يُقال بسببه، وآخرُ قراءةٍ تُعرض بوقتها موسومةً بها،
   والغائبُ «غير متوفّر» لا رقمٌ مقدَّر. وهي للمالك وحده (‏/market/saqr/broker). */
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useAuthStore } from "../../store/authStore";
import { marketApi } from "../../services/api";
import { optionTitle, dayMonth } from "../../lib/options";
import { useBroker, useSaqr, money, smoney, tone, hhmm, stamp, type BkContract, type SleeveAgg } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const NA = () => <span className="sqb-na">غير متوفّر</span>;

const isoDay = (e: string | null) => (e && /^\d{8}$/.test(e) ? `${e.slice(0, 4)}-${e.slice(4, 6)}-${e.slice(6, 8)}` : null);
const title = (c: BkContract) => {
  const d = isoDay(c.expiry);
  return c.sec === "OPT" && c.strike != null && c.right && d
    ? optionTitle({ root: c.sym, strike: c.strike, type: c.right === "C" ? "call" : "put", expiry: d })
    : c.sym;
};
const sub = (c: BkContract) => {
  const d = isoDay(c.expiry);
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
function Sleeve({ name, a, usd, susd, sub }: { name: string; a: SleeveAgg; usd: (v: number, d?: number) => string; susd: (v: number) => string; sub?: string }) {
  return (
    <li className="sqb-sleeve" data-role="sqb-sleeve">
      <span className="t">{name}</span>
      <span className={"v " + tone(a.pl)}><Num v={susd(a.pl)} /></span>
      <span className="d">{sub ? <>{sub} · </> : null}أُرسل <Num v={`${a.sent}`} /> · نُفّذ <Num v={`${a.filled}`} /> · لم يُنفَّذ <Num v={`${a.unfilled}`} /> · مغلقة <Num v={`${a.closed}`} /> (رابحة <Num v={`${a.wins}`} />) · مفتوحة <Num v={`${a.open}`} /></span>
    </li>
  );
}

/* ‏D1091 (المالك 2026-12-18: «صفُّ أوامر صقر مفعّلة مكانُه في الإعدادات لا في الواجهة — الواجهةُ بسيطةٌ واحترافية»): مفتاحُ إرسال أوامر صقر
   إلى IBKR وسببُ إيقافه الآليّ في «الإعدادات» */
export function SaqrBrokerSwitch() {
  const owner = useAuthStore((st: any) => st.isOwner);
  const v = useBroker(!!owner).data;
  const sl = useSaqr("us").data?.sleeves;
  const qc = useQueryClient();
  const toggle = useMutation({ mutationFn: (on: boolean) => marketApi.saqrSettings({ broker: on }, "us"), onSuccess: r => qc.setQueryData(["saqr", "us"], r.data.data) });
  if (!owner || !v?.linked || !sl || (v.health?.live && v.health?.readonly !== false)) return null;   // ‏D1101: الأساسيُّ للقراءة — لا أوامرَ تُوقَف
  return (
    <section className="sqb-switch card" data-role="sqb-switch">
      <div className="sqb-sw">
        <span className="sqb-sw-l">أوامر صقر إلى IBKR</span>
        <span className={"sq-pill " + (sl.on ? "s-open" : "s-closed")} data-role="sqb-on">{sl.on ? "مفعَّلة" : "موقوفة"}</span>
        <button type="button" className="sq-btn" data-role="sqb-toggle" disabled={toggle.isPending} onClick={() => toggle.mutate(!sl.on)}>
          {sl.on ? "إيقاف" : "تفعيل"}
        </button>
      </div>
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
  const live = v.connected && !!v.snapshot;
  const waking = !live && (re.isPending || Date.now() < retry);
  const refresh = () => (live ? q.refetch() : re.mutate());
  const usd = money(snap?.ccy || "USD"), susd = smoney(snap?.ccy || "USD");
  const sm = snap?.summary;
  const fig = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={usd(x, 0)} />);
  const pl = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={susd(x)} className={tone(x)} />);
  return (
    <section className="sqb card card-rise" data-role="sqb" data-live={live ? "1" : "0"}>
      <header className="sqb-head">
        <b className="sqb-name" data-role="sqb-name">حساب IBKR {v.health?.live ? "الأساسي" : "التجريبي"}</b>
        <span className={"sq-pill " + (live ? "s-open" : waking ? "s-pre" : "s-closed")} data-role="sqb-state">
          {live ? "متّصل" : waking ? "يعيد الاتصال…" : "غير متّصل"}
        </span>
        {v.health?.readonly !== false && <span className="sq-pill s-closed" data-role="sqb-ro">قراءةٌ فقط</span>}
        {snap && <span className="sqb-at" data-role="sqb-at">{live ? "آخر تحديث" : "آخر قراءة"} <Num v={hhmm(snap.at)} /> · <Num v={snap.account} /></span>}
        <button type="button" className="sq-btn sqb-refresh" data-role="sqb-refresh" onClick={refresh} disabled={re.isPending || q.isFetching || waking}
          aria-label={live ? "تحديث" : "إعادة الاتصال"} title={live ? "تحديث" : "إعادة الاتصال"}>
          <RefreshCw size={14} className={q.isFetching || waking ? "spin" : ""} aria-hidden /> تحديث
        </button>
      </header>
      {/* ‏D1101: الدخولُ إلى الأساسيّ بموافقةٍ على جوال المالك — وهي وحدَها ما يُطلب منه هنا */}
      {!live && v.health?.live && <p className="sqb-err" data-role="sqb-approve">اضغط «تحديث»، ثم وافق على الدخول في تطبيق IBKR على جوالك.</p>}
      {sl && (
        <div className="sqb-sleeves" data-role="sqb-sleeves">
          <ul className="sqb-list">
            <Sleeve name="حصّة صقر" a={sl.main} usd={usd} susd={susd} sub="صفقات المسارات" />
            {/* ‏D1098: حصّةُ المختبر تظهر متى كان لها أمرٌ واحدٌ على الأقلّ */}
            {Object.entries(sl.labs).filter(([, L]) => L.sent > 0).map(([k, L]) => <Sleeve key={k} name="المختبر" a={L} usd={usd} susd={susd} sub={L.label} />)}
            {/* ‏D1100 (المالك: «هيا أنجز العمل لننتقل للحساب الأساسيّ»): كم صفقةً متتاليةً نُفّذت بلا خطأ من العشر اللازمة */}
            {sl.drill && (
              <li className="sqb-sleeve" data-role="sqb-drill">
                <span className="t">امتحان التنفيذ</span>
                <span className="v"><Num v={`${sl.drill.clean}`} /> من <Num v={`${sl.drill.need}`} /></span>
                <span className="d">{sl.drill.done ? "اكتمل: نُفّذت الصفقات المتتالية بلا خطأ."
                  : sl.drill.why || "سهمٌ واحد يُشترى عند الإغلاق ويُباع عند إغلاق اليوم التالي، تمهيداً للحساب الأساسي."}</span>
              </li>
            )}
          </ul>
        </div>
      )}
      {snap ? (
        <>
          <div className="sqb-figs" data-role="sqb-figs">
            <div><span className="sqp-lab">صافي السيولة</span><b>{fig(sm?.NetLiquidation)}</b></div>
            <div><span className="sqp-lab">النقد</span><b>{fig(sm?.TotalCashValue)}</b></div>
            <div><span className="sqp-lab">القوّة الشرائية</span><b>{fig(sm?.BuyingPower)}</b></div>
          </div>
          {/* ‏D1067 (المالك 2026-12-16: «اريد واجهة انتراكتيف بروكر تكون بياناتها عندي في التطبيق اراها حتى لا احتاج للدخول»): ربحُ اليوم كما تحسبه IBKR */}
          <div className="sqb-figs" data-role="sqb-pnl">
            <div><span className="sqp-lab">ربح اليوم</span><b>{pl(snap.pnl?.daily)}</b></div>
            <div><span className="sqp-lab">غير المحقّق</span><b>{pl(snap.pnl?.unreal ?? sm?.UnrealizedPnL)}</b></div>
            <div><span className="sqp-lab">المحقّق</span><b>{pl(snap.pnl?.real ?? sm?.RealizedPnL)}</b></div>
          </div>
          <h4 className="sqb-h">المراكز المفتوحة</h4>
          {snap.positions.length ? (
            <ul className="sqb-list" data-role="sqb-pos">
              {snap.positions.map((p, i) => (
                <li key={`${p.sym}-${p.local || i}`}>
                  <span className="t">{title(p)}</span>
                  <span className={"v " + tone(p.upnl ?? 0)}>{p.upnl == null ? <NA /> : <Num v={susd(p.upnl)} />}</span>
                  <span className="d">{sub(p)} · الكمية <Num v={`${p.qty ?? "—"}`} /> · المتوسّط {perUnit(p) == null ? <NA /> : <Num v={usd(perUnit(p))} />}</span>
                  <span className="d v">{p.px == null ? <NA /> : <Num v={usd(p.px)} />}</span>
                </li>
              ))}
            </ul>
          ) : <p className="sqb-empty" data-role="sqb-pos-empty">لا توجد مراكز مفتوحة حالياً.</p>}
          {snap.orders.length > 0 && <>
            <h4 className="sqb-h">الأوامر المعلّقة</h4>
            <ul className="sqb-list" data-role="sqb-orders">
              {snap.orders.map((o, i) => (
                <li key={`o-${i}`}>
                  <span className="t">{SIDE[o.side] || o.side} · {title(o)} {tag(o.ref)}</span>
                  <span className="v"><Num v={`${o.qty ?? "—"}`} /></span>
                  <span className="d">{LIMIT[o.type] && o.lmt != null ? <>{LIMIT[o.type]} <Num v={usd(o.lmt)} /></> : OTYPE[o.type] || o.type} · {STATUS[o.status] || o.status}</span>
                </li>
              ))}
            </ul>
          </>}
          <h4 className="sqb-h">تنفيذات اليوم</h4>
          {snap.fills.length ? (
            <ul className="sqb-list" data-role="sqb-fills">
              {snap.fills.slice(-8).reverse().map((f, i) => (
                <li key={`f-${i}`}>
                  <span className="t">{SIDE[f.side] || f.side} · {title(f)} {tag(f.ref)}</span>
                  <span className="v"><Num v={f.px == null ? "—" : usd(f.px)} /></span>
                  <span className="d">الكمية <Num v={`${f.qty ?? "—"}`} /> · <Num v={hhmm(f.t)} />{f.fee != null && <> · عمولة <Num v={usd(f.fee)} /></>}</span>
                </li>
              ))}
            </ul>
          ) : <p className="sqb-empty" data-role="sqb-fills-empty">لا توجد تنفيذات اليوم حالياً.</p>}
          {/* ‏D1067: سجلُّ الأوامر — المنفّذةُ والملغاة كما في تبويب الأوامر في IBKR */}
          <h4 className="sqb-h">سجلّ الأوامر</h4>
          {/* ‏D1069: وسيطٌ لا يحمل السجلَّ (أقدمُ من ‏D1067) ⇒ «غير متوفّر» — لا «لا توجد أوامر» كأنّ الحسابَ بلا أوامر */}
          {snap.history === undefined ? <p className="sqb-empty" data-role="sqb-history-na">سجلّ الأوامر غير متوفّر.</p> : snap.history.length ? (
            <ul className="sqb-list" data-role="sqb-history">
              {snap.history.slice(0, 10).map((h, i) => (
                <li key={`h-${i}`} data-status={h.status}>
                  <span className="t">{SIDE[h.side] || h.side} · {title(h)} {tag(h.ref)}</span>
                  <span className={"sq-pill " + (h.status === "Filled" ? "s-open" : "s-closed")}>{STATUS[h.status] || h.status}</span>
                  <span className="d">الكمية <Num v={`${h.filled ?? 0}`} /> من <Num v={`${h.qty ?? "—"}`} />{h.avg != null && <> · بمتوسّط <Num v={usd(h.avg)} /></>}{h.t && <> · <Num v={stamp(h.t)} /></>}</span>
                </li>
              ))}
            </ul>
          ) : <p className="sqb-empty" data-role="sqb-history-empty">لا توجد أوامر سابقة حالياً.</p>}
        </>
      ) : <p className="sqb-empty" data-role="sqb-none">لا توجد قراءةٌ من الحساب حالياً.</p>}
    </section>
  );
}
