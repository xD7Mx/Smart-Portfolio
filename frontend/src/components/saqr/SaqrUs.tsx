/* ══ ‏D1104 لوحةُ صقر الأمريكيّ ══ (المالك 2026-12-22: «هل المساراتُ الأخرى أصبحت بلا جدوى، فقط جعلت الواجهةَ للمحفظة أو الوسيط مزدحمة؟ ضع حلاً،
   فأنا أريد التبويباتِ بواجهةٍ بسيطةٍ جديدةٍ ونظيفةٍ وواضحة»)
   المساراتُ الأربعةُ الموقوفةُ لم تثبت أفضليّتُها منذ 2006، فخرجت من الشاشات كلِّها إلى سطرٍ واحدٍ مطويٍّ في «الإعدادات» — لا يُحذف شيء.
   والباقي: شريطٌ واحد (السوقُ والحال)، وصفُّ تبويباتٍ واحدٌ ثابتُ الموضع بلا صفٍّ ثانٍ، وقلبُ صقر النابض: كاملٌ في «المحفظة»، وشريطٌ في غيرها على الجوّال.
   وعلى الشاشة العريضة يبقى القلبُ كاملاً بجانب ما يُقرأ.
   والسعوديُّ على لوحته السابقة حتى يُعاد تصميمُه بعد الأمريكيّ (قرارُ المالك).
   ‏D1107: ومتى وُجدت محفظةُ التجارب فاللوحةُ لمحفظتين بالتبويبات نفسِها، وما يأمر به المالكُ في إحداهما يذهب إلى دفترها وحده (‏BookCtx).
   ‏D1121 (المالك 2026-12-23: «محفظةُ صقر مختلفةٌ عن حساب الوسيط، لا تدمجها»): وحسابُ الوسيط ثالثُها بشاشته وحده — لا تبويبَ له داخل محفظة صقر.
   ‏D1142 (المالك 2026-12-23: «محفظةُ التجارب … تأخذ تصميماً ومساحةً بدون نتيجة، محفظةُ صقر هي المنشودة»): خرجت من الواجهة، وتبقى على الخادم بسجلّها.
   ‏D1133: ومتى بدأ الحسابُ الأساسيُّ دفترَه عُرض في «حساب الوسيط»، ومحفظةُ صقر في مكانها بسجلّها — فالأسماءُ ثلاثةٌ كما هي. */
import { useState, type ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { marketApi } from "../../services/api";
import { useSessions } from "../chart/LiveQuote";
import { BookCtx, dailyRuns, hasGuard, useBroker, useSaqr, useSaqrBook, type Market, type SaqrState, type SaqrView } from "./saqr";
import BookSwitch from "./BookSwitch";
import MarketSwitch from "./MarketSwitch";
import SaqrHeart from "./SaqrHeart";
import SaqrHome from "./SaqrHome";
import SaqrTrades from "./SaqrTrades";
import SaqrStatement from "./SaqrStatement";
import { SaqrRecords } from "./SaqrRecords";
import Fold from "./SaqrFold";
import SaqrBroker from "./SaqrBroker";
import SaqrPaths from "./SaqrPaths";
import Settings, { Risk } from "./SaqrSettings";
import { ManualTools } from "./SaqrPortfolio";

export type UsTab = "dash" | "trade" | "rules";
const NAMES: Record<UsTab, string> = { dash: "المحفظة", trade: "الصفقات", rules: "الإعدادات" };
/* ما حُفظ من تبويباتٍ سابقةٍ يُفتح على ما يحوي محتواه الآن */
const OLD: Record<string, UsTab> = { portfolio: "dash", perf: "dash", log: "trade", paths: "rules" };
const readTab = (): UsTab => { try { const v = localStorage.getItem("sp_saqr_tab") || ""; return v in NAMES ? (v as UsTab) : OLD[v] || "dash"; } catch { return "dash"; } };

function More({ s, owner }: { s: SaqrState; owner: boolean }) {
  return (
    <Fold title="خيارات إضافية" note="مسارات موقوفة وتنفيذ يدوي" role="su-extra">
      <div className="su-extra-in">
        <h4 className="su-h4">مسارات موقوفة</h4>
        <SaqrPaths s={s} owner={owner} only="idle" />
        {owner && <div className="sp su-manual"><ManualTools s={s} owner={owner} market="us" title={<h4 className="su-h4">تنفيذ يدوي</h4>} /></div>}
      </div>
    </Fold>
  );
}

export default function SaqrUs({ owner, setMarket }: { owner: boolean; setMarket: (m: Market) => void }) {
  const [want, setBook] = useSaqrBook(), acc = useSaqr("us");
  const bq = useBroker(!!owner), linked = !!bq.data?.linked;
  const own = !!acc.data?.has_own;                                       // ‏D1133
  const book = own ? "own" : "us";
  const atBroker = want === "broker" && !!owner && (linked || !bq.data), view: SaqrView = atBroker ? "broker" : "us";
  /* ‏D1129 (صورةُ المالك 2026-12-23): فُتحت على حساب الوسيط قبل جوابه، فغاب اسمُه من الصفّ وخرج مؤشّرُه من الشاشة — فما هو مفتوحٌ يبقى اسمُه في المبدّل */
  const two = linked || atBroker;
  const q = useSaqr(book), s = q.data, ses = useSessions().data?.us, open = ses?.state === "open";
  const [tab0, setTab] = useState<UsTab>(readTab);
  const tabs = ["dash", "trade", "rules"] as UsTab[];
  const tab = tabs.includes(tab0) ? tab0 : "dash";
  const pick = (t: UsTab) => { setTab(t); try { localStorage.setItem("sp_saqr_tab", t); } catch { /* */ } };
  const run = useMutation({ mutationFn: () => marketApi.saqrRun(book), onSuccess: () => setTimeout(() => q.refetch(), 700) });
  const ready = !!s && Array.isArray(s.positions);
  const busy = !!s?.running?.on || run.isPending;
  const works = ready && !s.stopped && s.on && (["dip", "rng", "trend", "fwd", "gap", "vol", "auto"] as const).some(k => !!(s.settings as any)?.[k]);
  const pane: Record<UsTab, () => ReactNode> = {
    dash: () => <SaqrHome s={s!} onTrades={() => pick("trade")} owner={owner} />,
    trade: () => <SaqrTrades s={s!} owner={owner} ses={ses} />,
    /* والأساسيُّ لا يعمل فيه إلا العقدُ اليوميُّ والارتداد (‏D1133)، فما يُرفض فيه من خياراتٍ إضافيةٍ لا يُعرض؛ والمتوقّفُ لمخالفة حسابه يبدأ بخطوة حلّه */
    rules: () => {
      const paths = <SaqrPaths key="paths" s={s!} owner={owner} only="live" />, value = <Settings key="value" s={s!} market="us" owner={owner} lean onStarted={() => setBook("broker")} />;
      /* ‏D1155 (المالك 2026-12-24: «كشف حساب خليه في الإعدادات ولا يزاحم الصفحة») */
      const stmt = owner && <SaqrStatement key={`stmt-${book}`} s={s!} />;
      const rec = <SaqrRecords key={`rec-${book}`} s={s!} />;            // ‏D1259
      return <div className="su-set">{s!.stopped ? [value, paths, stmt, rec]
        : [paths, owner && hasGuard(s!) && <Risk key="risk" s={s!} />, value, stmt, rec, s!.acct === "live" ? null : <More key="more" s={s!} owner={owner} />]}</div>;
    },
  };
  /* ‏D1150 (المالك 2026-12-24: «واحدٌ يمين الشاشة والثاني يسارها، بمستوى صفٍّ واحد، بشكلٍ نظيف»): الصفُّ للمبدّلين وحدهما — وقراءةُ السوق في زاوية قلب صقر، والحالُ تحت وقت القرار (‏D1155) */
  const state = ready && !s.replay && <span className={"sq-pill " + (works ? (open ? "s-open" : "s-pre") : "s-closed")} data-role="sq-state">{works ? (open ? "يعمل الآن" : "ينتظر الجلسة") : "موقوف"}</span>;
  const corners = ready && !s.replay && owner && <button type="button" className="su-ib su-c-e" onClick={() => run.mutate()} disabled={busy} data-role="sq-run" aria-label="قراءة السوق الآن" title={busy ? s.running?.msg || "يقرأ السوق" : "قراءة السوق الآن"}>
      <RefreshCw size={16} className={busy ? "rl-spin" : ""} aria-hidden /></button>;
  const at = tabs.indexOf(tab);
  /* ‏D1127 (المالك 2026-12-23: «رتّبها كالبقية بثلاث تبويبات: المحفظة والصفقات والإعدادات»): الصفُّ نفسُه لكلّ محفظةٍ ولحساب الوسيط */
  const nav = (
    <nav className="su-nav" role="tablist" aria-label={atBroker ? "حساب الوسيط" : "صقر الأمريكي"} data-role="sq-nav-main" style={{ "--n": tabs.length, "--i": at } as any}>
      {tabs.map(t => <button key={t} type="button" role="tab" aria-selected={t === tab} className={t === tab ? "on" : ""} onClick={() => pick(t)} data-view={t}>{NAMES[t]}</button>)}
      <i className="su-ink" aria-hidden />
    </nav>
  );
  return (
    <BookCtx.Provider value={book}>
    <div className="sq su" data-role="sq" data-market="us" data-design="us" data-book={view}>
      <div className="su-top" data-role="su-top">
        <MarketSwitch value="us" onChange={setMarket} />
        {two && acc.data && <BookSwitch value={view} acct={own ? "sim" : acc.data.acct} onChange={setBook} />}
      </div>
      {atBroker ? <div className="bk-in" data-role="su-broker" key="broker"><SaqrBroker tab={tab} nav={nav} ses={ses} /></div> : <>
      {ready && s.stopped && <div className="su-stop" role="alert" data-role="su-stop" key={book}>
        <p>{s.stopped}</p>
        {owner && s.acct === "paper" && tab !== "rules" && <button type="button" className="btn-primary sq-btn" onClick={() => pick("rules")} data-role="su-stop-go">بدء محفظة الحساب الأساسي</button>}
      </div>}
      <div className="su-body">
        {nav}
        {ready ? <SaqrHeart key={book} s={s} ses={ses} compact={tab !== "dash"} merged={tab === "trade" && dailyRuns(s)} corners={corners} state={state} /> : <div className="su-hw"><div className="su-wait skeleton" aria-hidden /></div>}
        <div key={`${book}-${tab}`} className="su-pane" role="tabpanel" aria-label={NAMES[tab]} data-role="su-pane" data-tab={tab}>
          {ready ? pane[tab]() : <div className="h-60 skeleton rounded-xl" />}
        </div>
      </div>
      </>}
    </div>
    </BookCtx.Provider>
  );
}
