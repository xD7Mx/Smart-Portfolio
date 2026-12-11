/* ══ الفرص — مسحُ الرسم اليوميّ للسوق كلِّه ══ (‏D784 بأمر المالك 2026-11-22)
   «خلِّ صقر يفهم تحليلَ الرسم ويبدأ يختار بناءً عليه… يحلّل الرسمَ لكامل السوق الأمريكي ولكامل السوق السعودي فيُظهر الفرص، ويعرف جودةَ
   الفرصة لمدّة كم: بعد شهر، بعد شهرين، حتى الربع القادم… بشكلٍ يوميّ يصيد المتغيّرات ويُطلع لي قائمة… والتنفيذُ عندي، أنا اللي أختار».
   فكلُّ فرصةٍ بطاقة: نوعُها من الرسم (ارتدادٌ من الدعم · اختراقُ المقاومة · استمرارٌ بعد تصحيح…) وجودتُها من مئة ومدّتُها، ومنطقةُ الدخول
   والهدفُ والحدُّ والعائدُ إلى المخاطرة، والاتجاهُ والسيولةُ وموضعُ السعر من المناطق الثلاث، وقراءةُ الذكاء لأفضلها — وزرٌّ يفتحها في الرسم
   (وللأمريكيّ سلسلةُ عقودها). لا تنفيذَ من هنا: المالكُ يختار. والمحرّكُ في الخادم (‏services/chart_scan).
   ‏D786 (المالك: «التحليلُ الفنيّ خطوةٌ من بين الخطوات… يقرأ ويحلّل ويربط مثل الصفة البشرية»): كلُّ فرصةٍ عرضها الرسمُ تمرّ بمجلس صقر —
   المسارُ والرسمُ والنتائجُ والأخبارُ والأحداثُ والحيتانُ والمحلّلون — فتحمل البطاقةُ حكمَ كلّ عضوٍ وسطرَه، و«الرابط» يقرؤها معاً؛ وما رفضه
   عضوٌ يُعرض في «استبعدها المجلس» بسببه. */
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Crosshair, LineChart, Layers, RefreshCw, Sparkles, Check, Copy } from "lucide-react";
import { copyText } from "../../lib/symbols";
import { marketApi } from "../../services/api";
import { useAuthStore } from "../../store/authStore";
import CompanyLogo from "../common/CompanyLogo";
import OptionChain, { type Guide } from "../market/OptionChain";
import { dday, hhmm, type Market } from "./saqr";

export type Opp = { symbol: string; name?: string | null; setup: string; side: "long" | "short"; quality: number; horizon: string; horizon_n: number;
  entry: [number, number]; target: number; stop: number; rr: number; zone: string; where: string; close: number;
  trend: { word: string; level: string; strength: number }; liq: { word?: string | null; level?: string | null; strength?: number | null; tag?: string | null };
  k: number | null; rsi: number | null; weekly?: string | null; reasons: string[]; council?: Council | null; link?: Link | null;
  algo?: Algo | null; fund?: number | null; tech?: string | null };
/** ‏D908 خوارزميةُ صقر: أصواتُ المؤشّرات الثلاثة على الرسم (دحم · ستوكاستيك RSI · RSI والتباعد) ودرجةُ اتّفاقها */
export type Vote = { key: string; name: string; v: "agree" | "oppose" | "neutral" | "na"; say: string };
export type Algo = { grade: "full" | "strong" | "weak" | "against"; grade_ar: string; agree: number; oppose: number; auto: boolean; votes: Vote[] };
export type Member = { role: string; v: "ok" | "warn" | "veto" | "na"; say: string };
export type Council = { verdict: string; score: number; veto: boolean; oks: number; warns: number; members: Member[]; veto_why?: string[] };
export type Link = { decision: string; confidence: string; link: string; conflict?: string; watch?: string };
type Rejected = { symbol: string; name?: string | null; setup: string; side: string; quality: number; why: string[] };
type Scan = { market?: Market; at?: string; universe?: number; screened?: number; read?: number; found?: number; items?: Opp[]; min_q?: number;
  rejected?: Rejected[]; job: { on: boolean; msg: string; at: string | null } };

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const lsSet = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* */ } };
const p2 = (v: number) => v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const sg = (v: number) => (v >= 0 ? "+" : "") + v.toFixed(1) + "%";
const tier = (q: number) => (q >= 75 ? "hi" : q >= 60 ? "mid" : "lo");
/** ‏D1007 (المالك 2026-12-11: «البطاقاتُ — ملاحظاتٌ فنيةٌ إن وُجدت، مُحكمةٌ مختصرةٌ تغني عن الكلام الزائد»): سطرُ الرسم وحده — الاتجاهُ ودرجتُه ·
    ‏Stoch RSI ومنطقتُه · ‏RSI · الأسبوعيّ؛ من الخادم (‏chart_scan.tech_note) وبصيغته نفسِها لمسحٍ أقدمَ منه */
export const techOf = (x: Opp): string => x.tech || [
  x.trend?.word && `الاتجاه ${x.trend.word} ${x.trend.level || ""}`.trim(),
  x.k != null && `Stoch RSI ${x.k.toFixed(0)}${x.k <= 20 ? " تشبّعُ بيع" : x.k >= 80 ? " تشبّعُ شراء" : ""}`,
  x.rsi != null && `RSI ${x.rsi.toFixed(0)}`,
  x.weekly && `الأسبوعيّ ${x.weekly}`,
].filter(Boolean).join(" · ");
/** أجزاءُ السطر كلٌّ في عزلته (‏bdi) لا ينكسر داخلَه — فلا يقفز رقمٌ لاتينيٌّ عن كلمته ولا يُقسَم «الأسبوعيّ صاعد» على سطرين */
export function TechLine({ text, cls, role }: { text: string; cls: string; role: string }) {
  return <p className={cls} data-role={role}>{text.split(" · ").map((t, i) => <span key={i}>{i > 0 && <span className="tl-dot" aria-hidden> · </span>}<bdi dir="rtl" className="tl-seg">{t}</bdi></span>)}</p>;
}
const V_WORD = { ok: "يوافق", warn: "يتحفّظ", veto: "يرفض", na: "غير متوفّر" } as const;

/** رمزُ البحث: السعوديُّ برقمه (‏TADAWUL:1120 في تريدنق فيو) والأمريكيُّ برمزه */
const codeOf = (x: Opp) => x.symbol.replace(".SR", "");
/** دليلُ السلسلة من الفرصة: جهتُها ونوعُها ومنطقةُ دخولها وهدفُها وحدُّها ومدّتُها */
const guideOf = (x: Opp): Guide => ({ side: x.side, setup: x.setup, entry: x.entry, target: x.target, stop: x.stop, close: x.close,
  horizon_n: x.horizon_n, horizon: x.horizon });

/** ‏D807 (المالك 2026-11-24): «صقرٌ واحد — لا مجلسَ ولا أعضاء»: حكمُ صقر ودرجتُه في سطر، والتفاصيلُ مطويّة.
    ‏D907 (المالك 2026-12-03: «بطاقاتُ الفرص فيها ضوضاءٌ كثيرة — خلّها أنيقةً نظيفةً واضحة»): على البطاقة ما يُقرَّر به وحده — الحكمُ ودرجتُه وقرارُ
    الرابط — وتحت «التفاصيل» المقاييسُ والمؤشّراتُ وأصواتُ الخوارزمية وسطرُ كلّ شاهدٍ وقراءةُ الرابط كاملة */
function CouncilBox({ c, x }: { c: Council; x: Opp }) {
  return (
    <div className="so-council" data-role="so-council" data-verdict={c.verdict}>
      <div className="so-chead">
        <span className={"so-verdict " + (c.verdict === "يوافق" ? "ok" : "warn")} data-role="so-verdict">صقر {c.verdict}</span>
        <span className="so-score"><Num v={`${c.score}/100`} /></span>
        {x.link?.decision && <span className="so-lkd" data-role="so-lkd"><Sparkles size={11} className="ai-star" aria-hidden /> {x.link.decision}</span>}
      </div>
      <More x={x} c={c} />
    </div>
  );
}

/** التفاصيلُ المطويّة: المقاييسُ والمؤشّراتُ وأصواتُ الخوارزمية وسطرُ كلّ شاهدٍ وقراءةُ الرابط */
function More({ x, c }: { x: Opp; c: Council | null }) {
  return (
    <details className="so-why" data-role="so-why">
      <summary>التفاصيل</summary>
      <div className="so-more">
        <dl className="so-facts">
          <div><dt>العائد ÷ المخاطرة</dt><dd><Num v={`${x.rr.toFixed(1)}×`} /></dd></div>
          <div><dt>الاتجاه</dt><dd>{x.trend.word} <span className="so-lv">{x.trend.level}</span></dd></div>
          <div><dt>السيولة</dt><dd>{x.liq.word || "غير متوفّرة"} {x.liq.level && <span className="so-lv">{x.liq.level}</span>}</dd></div>
          {typeof x.fund === "number" && <div><dt>الجودةُ المالية</dt><dd><Num v={`${Math.round(x.fund)}/100`} /></dd></div>}
        </dl>
        <p className="so-ind sq-muted" data-role="so-ind">
          {[x.k != null && <bdi key="k" dir="ltr" className="tabular-nums">Stoch RSI {x.k.toFixed(0)}</bdi>,
            x.rsi != null && <bdi key="r" dir="ltr" className="tabular-nums">RSI {x.rsi.toFixed(0)}</bdi>,
            x.weekly && <span key="w">الأسبوعيّ {x.weekly}</span>, x.liq.tag && <span key="t">{x.liq.tag}</span>, <span key="z">السعرُ {x.where}</span>]
            .filter(Boolean).map((el, j) => <span key={j}>{j > 0 && " · "}{el}</span>)}
        </p>
        {x.algo && (
          <ul className="so-votes" data-role="so-votes">
            {x.algo.votes.map(v => <li key={v.key} data-v={v.v}><b>{v.name}</b> <small>{VOTE_WORD[v.v]}</small> {v.say}</li>)}
          </ul>
        )}
        {c && (
          <ul className="so-lines">
            {c.members.map(m => <li key={m.role} data-v={m.v} data-k={m.role} data-role="so-member"><b>{m.role}</b> <small>{V_WORD[m.v]}</small> {m.say}</li>)}
          </ul>
        )}
        {x.link?.link && (
          <div className="so-ai" data-role="so-link">
            <p><Sparkles size={13} className="ai-star" aria-hidden /> <b>الرابط: {x.link.decision}</b> <span className="sq-muted">· ثقةٌ {x.link.confidence}</span> — {x.link.link}</p>
            {x.link.conflict && <p className="sq-muted">التعارض: {x.link.conflict}</p>}
            {x.link.watch && <p className="sq-muted">ما يغيّر الحكم: {x.link.watch}</p>}
          </div>
        )}
      </div>
    </details>
  );
}

const VOTE_WORD = { agree: "يوافق", oppose: "يعاكس", neutral: "محايد", na: "غير متوفّر" } as const;
const GRADE_TONE = { full: "pos", strong: "brand", weak: "muted", against: "neg" } as const;

/** ‏D908: صفُّ الخوارزمية — نقطةٌ بلون صوت كلّ مؤشّر واسمُه، ودرجةُ الاتّفاق في آخره */
function AlgoRow({ a }: { a: Algo }) {
  return (
    <div className="so-algo" data-role="so-algo" data-grade={a.grade} aria-label={`الخوارزمية: ${a.grade_ar} — ${a.agree} من 3`}>
      {a.votes.map(v => <span key={v.key} className="so-vote" data-v={v.v} data-k={v.key} title={`${v.name} — ${VOTE_WORD[v.v]}: ${v.say}`}><i aria-hidden />{v.name}</span>)}
      <span className="so-grade" data-tone={GRADE_TONE[a.grade]} data-role="so-grade">{a.grade_ar} <Num v={`${a.agree}/3`} /></span>
    </div>
  );
}

export default function SaqrOpps({ market }: { market: Market }) {
  const owner = useAuthStore((s: any) => s.isOwner);
  const nav = useNavigate();
  const sa = market === "sa";
  const [side, setSide] = useState<"all" | "long" | "short">("all");
  /* ‏D787: السلسلةُ تُفتح بدليل الفرصة — نطاقُ التنفيذ الأنسب لجهتها وهدفها وحدّها ومدّتها */
  const [chainFor, setChainFor] = useState<Opp | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const copy = (code: string) => { copyText(code).then(ok => { if (ok) { setCopied(code); window.setTimeout(() => setCopied(c => (c === code ? null : c)), 1600); } }); };
  const q = useQuery<Scan | null>({
    queryKey: ["saqr-opps", market],
    queryFn: () => marketApi.saqrOpps(market).then(r => r.data?.data ?? null),
    staleTime: 30_000, retry: 0,
    refetchInterval: qq => ((qq.state.data as Scan | null)?.job?.on ? 3_000 : false),
  });
  const run = useMutation({ mutationFn: () => marketApi.saqrOppsRun(market), onSuccess: () => setTimeout(() => q.refetch(), 600) });
  const d = q.data;
  const busy = !!d?.job?.on || run.isPending;
  const all = d?.items || [];
  const list = useMemo(() => all.filter(x => side === "all" || x.side === side), [all, side]);
  /* «افتح الرسم»: الشركةُ نفسُها في غرفة التداول — رسمُها بمناطقها الثلاث وStoch RSI ولوحتيها */
  const openChart = (sym: string) => { lsSet("sp_room_symbol", sa ? `${sym}.SR` : sym); nav("/watchlist"); };

  return (
    <div className="sq-card card card-rise so" data-role="so" data-market={market}>
      <h4><Crosshair size={14} aria-hidden /> فرصُ الرسم {d?.at && <span className="sq-muted"><Num v={`${dday(d.at)} ${hhmm(d.at)}`} /></span>}
        {owner && (
          <button type="button" className="btn-ghost sq-btn so-run" onClick={() => run.mutate()} disabled={busy} data-role="so-run"
            title={busy ? (d?.job?.msg || "يمسح") : "امسح السوقَ الآن"}>
            <RefreshCw size={14} className={busy ? "rl-spin" : ""} /> {busy ? (d?.job?.msg || "يمسح") : "امسح الآن"}
          </button>
        )}
      </h4>
      {d?.at ? (
        <p className="sq-muted" data-role="so-meta">
          قرأ <Num v={`${d.universe ?? 0}`} /> {sa ? "شركة من السوق الرئيسيّ كلِّه" : "ورقة لها عقودُ خيارات من السوق كلِّه"} · حلّل رسومَ <Num v={`${d.read ?? 0}`} /> بشموعها ·
          {" "}الفرص: <Num v={`${d.found ?? 0}`} />{(d.rejected || []).length > 0 && <> · تحت المراقبة: <Num v={`${(d.rejected || []).length}`} /></>}
          {" "}· يُمسح كلَّ يومٍ بعد الإغلاق
        </p>
      ) : !q.isLoading && (
        <p className="sq-muted" data-role="so-none">لم يُمسح السوقُ بعد — يُمسح كلَّ يومٍ بعد إغلاقه{owner ? "، أو الآن بزرّ «امسح الآن»" : ""}.</p>
      )}
      {all.length > 0 && !sa && (
        <div className="so-filters">
          {!sa && (
            <span className="seg inline-flex" role="group" aria-label="الجهة" data-role="so-side">
              {([["all", "الجهتان"], ["long", "شراء"], ["short", "بيع"]] as const).map(([v, t]) => (
                <button key={v} type="button" className={"seg-btn chip" + (side === v ? " on" : "")} aria-pressed={side === v} onClick={() => setSide(v)} data-v={v}>{t}</button>
              ))}
            </span>
          )}
        </div>
      )}
      {d?.at && all.length === 0 && <p className="sq-muted" data-role="so-empty">لا فرصةَ بجودة <Num v={`${d.min_q ?? 50}`} /> فأكثر في مسح اليوم.</p>}
      {all.length > 0 && list.length === 0 && <p className="sq-muted" data-role="so-empty">لا فرصةَ بهذه الجهة في مسح اليوم.</p>}
      <div className="so-grid">
        {list.map((x, i) => {
          const long = x.side === "long";
          const tp = (x.target / x.close - 1) * 100, st = (x.stop / x.close - 1) * 100;
          return (
            <article key={x.symbol} className="so-card card-rise" style={{ animationDelay: `${Math.min(i, 12) * 40}ms` }} data-role="so-card" data-side={x.side} data-h={x.horizon_n}>
              <header className="so-head">
                <CompanyLogo symbol={sa ? `${x.symbol}.SR` : x.symbol} size={32} />
                <span className="so-id">
                  {/* ‏D787: «رمزٌ أضغط عليه فأنسخه» — الرمزُ نفسُه زرُّ النسخ (‏D907: بلا إطارٍ ولا رقاقةٍ ثانية) */}
                  <button type="button" className={"so-code" + (copied === codeOf(x) ? " ok" : "")} onClick={() => copy(codeOf(x))} data-role="so-code"
                    title="انسخ الرمز" aria-label={`انسخ الرمز ${codeOf(x)}`}>
                    <bdi dir="ltr">{codeOf(x)}</bdi>{copied === codeOf(x) ? <Check size={12} aria-hidden /> : <Copy size={12} aria-hidden />}
                  </button>
                  {x.name && <small className="so-name">{x.name}</small>}
                </span>
                <span className="sp-side" data-side={long ? "call" : "put"} data-role="so-side-chip">{long ? "شراء" : "بيع"}</span>
              </header>
              <p className="so-setup"><b data-role="so-setup">{x.setup}</b><span className="so-dot" aria-hidden>·</span><span className="so-hz" data-role="so-hz">{x.horizon}</span></p>
              {techOf(x) && <TechLine text={techOf(x)} cls="so-tech" role="so-tech" />}
              <div className="so-q" data-tier={tier(x.quality)} data-role="so-q">
                <small>جودةُ الفرصة</small>
                <span className="sp-bar"><i style={{ width: `${x.quality}%` }} /></span>
                <b><bdi dir="ltr" className="tabular-nums">{x.quality}</bdi></b>
              </div>
              {x.algo && <AlgoRow a={x.algo} />}
              <dl className="so-lvls">
                <div><dt>الدخول</dt><dd><Num v={`${p2(x.entry[0])}–${p2(x.entry[1])}`} /></dd></div>
                <div><dt>الهدف</dt><dd className="so-pos"><Num v={p2(x.target)} /><Num v={sg(tp)} className="so-pct" /></dd></div>
                <div><dt>الحدّ</dt><dd className="so-neg"><Num v={p2(x.stop)} /><Num v={sg(st)} className="so-pct" /></dd></div>
              </dl>
              {x.council ? <CouncilBox c={x.council} x={x} /> : <More x={x} c={null} />}
              <div className="op-btns so-btns">
                <button type="button" className="btn-ghost op-act" onClick={() => openChart(x.symbol)} data-role="so-open"><LineChart size={14} /> افتح الرسم</button>
                {!sa && <button type="button" className="btn-ghost op-act" onClick={() => setChainFor(x)} data-role="so-chain"><Layers size={14} /> سلسلة العقود</button>}
              </div>
            </article>
          );
        })}
      </div>
      {(d?.rejected || []).length > 0 && (
        <details className="robo-held so-rej" data-role="so-rejected">
          <summary><span>تحت المراقبة (<Num v={`${(d?.rejected || []).length}`} />) — فرصٌ في الرسم ينقصها شرطٌ قبل الدخول</span></summary>
          <ul>{(d?.rejected || []).map(r => (
            <li key={r.symbol} data-role="so-rej"><b><Num v={r.symbol} /></b>{r.name ? ` ${r.name}` : ""} — {r.setup}: {r.why.join(" · ")}</li>
          ))}</ul>
        </details>
      )}
      {chainFor && <OptionChain underlying={chainFor.symbol} guide={guideOf(chainFor)} onClose={() => setChainFor(null)}
        onPick={c => { setChainFor(null); lsSet("sp_room_symbol", c); nav("/watchlist"); }} />}
    </div>
  );
}
