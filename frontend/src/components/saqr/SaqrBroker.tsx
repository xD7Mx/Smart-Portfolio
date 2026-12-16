/* ══ ‏D1066: حسابُ IBKR التجريبيّ في «المحفظة» — مرآةٌ للقراءة ══
   المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
   ما يُعرض هو ما أكّدته IBKR لا ما نواه صقر: بلا ربطٍ لا تظهر البطاقة، والانقطاعُ يُقال بسببه، وآخرُ قراءةٍ تُعرض بوقتها موسومةً بها،
   والغائبُ «غير متوفّر» لا رقمٌ مقدَّر. وهي للمالك وحده (‏/market/saqr/broker). */
import { useAuthStore } from "../../store/authStore";
import { optionTitle, dayMonth } from "../../lib/options";
import { useBroker, money, smoney, tone, hhmm, type BkContract } from "./saqr";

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
/* ‏IBKR تعطي متوسّطَ تكلفة العقد مضروباً في مضاعفه (100) وسعرَه السوقيَّ للسهم الواحد — فيُعرضان بوحدةٍ واحدة */
const perUnit = (p: { sec: string; mult: number | null; avg: number | null }) => (p.avg == null ? null : p.sec === "OPT" && p.mult ? p.avg / p.mult : p.avg);

export default function SaqrBroker() {
  const owner = useAuthStore((st: any) => st.isOwner);
  const q = useBroker(!!owner);
  const v = q.data;
  if (!owner || !v || !v.linked) return null;
  const snap = v.snapshot ?? v.stale;
  const live = v.connected && !!v.snapshot;
  const usd = money(snap?.ccy || "USD"), susd = smoney(snap?.ccy || "USD");
  const sm = snap?.summary;
  const fig = (x: number | null | undefined) => (x == null ? <NA /> : <Num v={usd(x, 0)} />);
  return (
    <section className="sqb card card-rise" data-role="sqb" data-live={live ? "1" : "0"}>
      <header className="sqb-head">
        <b className="sqb-name">حساب IBKR التجريبي</b>
        <span className={"sq-pill " + (live ? "s-open" : "s-pre")} data-role="sqb-state">{live ? "متّصل" : "انقطع الاتصال"}</span>
        {v.health?.readonly !== false && <span className="sq-pill s-closed" data-role="sqb-ro">قراءةٌ فقط</span>}
        {snap && <span className="sqb-at" data-role="sqb-at">{live ? "آخر تحديث" : "آخر قراءة"} <Num v={hhmm(snap.at)} /> · <Num v={snap.account} /></span>}
      </header>
      {!live && <p className="sqb-err" data-role="sqb-err">{v.err || "تعذّر الوصول إلى البوّابة."}</p>}
      {snap ? (
        <>
          <div className="sqb-figs" data-role="sqb-figs">
            <div><span className="sqp-lab">صافي السيولة</span><b>{fig(sm?.NetLiquidation)}</b></div>
            <div><span className="sqp-lab">النقد</span><b>{fig(sm?.TotalCashValue)}</b></div>
            <div><span className="sqp-lab">القوّة الشرائية</span><b>{fig(sm?.BuyingPower)}</b></div>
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
                  <span className="t">{SIDE[o.side] || o.side} · {title(o)}</span>
                  <span className="v"><Num v={`${o.qty ?? "—"}`} /></span>
                  <span className="d">{o.type === "LMT" && o.lmt != null ? <>محدَّد عند <Num v={usd(o.lmt)} /></> : o.type} · {o.status}</span>
                </li>
              ))}
            </ul>
          </>}
          <h4 className="sqb-h">تنفيذات اليوم</h4>
          {snap.fills.length ? (
            <ul className="sqb-list" data-role="sqb-fills">
              {snap.fills.slice(-8).reverse().map((f, i) => (
                <li key={`f-${i}`}>
                  <span className="t">{SIDE[f.side] || f.side} · {title(f)}</span>
                  <span className="v"><Num v={f.px == null ? "—" : usd(f.px)} /></span>
                  <span className="d">الكمية <Num v={`${f.qty ?? "—"}`} /> · <Num v={hhmm(f.t)} />{f.fee != null && <> · عمولة <Num v={usd(f.fee)} /></>}</span>
                </li>
              ))}
            </ul>
          ) : <p className="sqb-empty" data-role="sqb-fills-empty">لا توجد تنفيذات اليوم حالياً.</p>}
        </>
      ) : <p className="sqb-empty" data-role="sqb-none">لا توجد قراءةٌ من الحساب حالياً.</p>}
    </section>
  );
}
