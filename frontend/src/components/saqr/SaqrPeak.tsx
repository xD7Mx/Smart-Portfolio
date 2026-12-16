/* ══ صقر السعوديّ — مسارُ القمّة السنوية: ترشيحٌ ثمّ دخولٌ ثمّ خروج ══ (‏D1060 بأمر المالك 2026-12-16: «طوّر صقرَ السعوديّ وأعطه المساراتِ الصحيحةَ
   الناجحة… يحتاج رصانةً في الترشيح، وبنفس تصميم صقر الأمريكيّ في تبويب الصفقات: ترشيحٌ ثمّ دخولٌ ثمّ خروج»).
   سطرُ حالٍ بزرّه، ثمّ بطاقةٌ لكلّ صفقةٍ مفتوحة، وترشيحاتُ اليوم التي لم تُدخل بسببها، والصفقاتُ المغلقة. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Check, Play, Pause } from "lucide-react";
import { marketApi } from "../../services/api";
import { money, smoney, spct, dday, tone, type SaqrState, type SPos, type SClosed } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const TRAIL = 0.12, HOLD = 40;   // ‏D1060: وقفٌ متحرّكٌ 12٪ · 40 جلسة

type Step = { k: "pick" | "entry" | "exit"; label: string; state: "done" | "now" | "next"; main: ReactNode; sub?: ReactNode };

function Steps({ steps }: { steps: Step[] }) {
  return (
    <ol className="sj-steps" data-role="sj-steps">
      {steps.map(x => (
        <li key={x.k} className="sj-step" data-state={x.state} data-step={x.k}>
          <span className="sj-dot" aria-hidden>{x.state === "done" ? <Check size={12} strokeWidth={3} /> : null}</span>
          <span className="sj-lab">{x.label}</span>
          <span className="sj-main">{x.main}</span>
          {x.sub && <span className="sj-sub">{x.sub}</span>}
        </li>
      ))}
    </ol>
  );
}

function Card({ p, closed, usd, susd }: { p: SPos | SClosed; closed: boolean; usd: (v: number | null | undefined, d?: number) => string;
  susd: (v: number | null | undefined, d?: number) => string }) {
  const c = closed ? (p as SClosed) : null;
  const pk = p.hi52_pk || p.entry_px, n = p.held_n || 0;
  const steps: Step[] = [
    { k: "pick", label: "الترشيح", state: "done", main: <>قمّة سنة عند <Num v={(p.hi52_hi ?? p.entry_px).toFixed(2)} /></>, sub: "أغلق فوق أعلى إغلاقٍ في سنة" },
    { k: "entry", label: "الدخول", state: "done", main: <><Num v={`${p.qty}`} /> سهم بسعر <Num v={p.entry_px.toFixed(2)} /></>,
      sub: <><Num v={dday(p.opened)} /> · الكلفة <Num v={usd(p.cost, 0)} /></> },
    c ? { k: "exit", label: "الخروج", state: "done", main: <>بيع بسعر <Num v={c.exit_px.toFixed(2)} /></>, sub: <><Num v={dday(c.closed)} /> · {c.reason_ar}</> }
      : { k: "exit", label: "الخروج", state: "now", main: <>وقفٌ عند <Num v={(pk * (1 - TRAIL)).toFixed(2)} /></>,
          sub: <>يرتفع مع أعلى سعر · أو بعد <Num v={`${Math.max(0, HOLD - n)}`} /> جلسة</> },
  ];
  return (
    <article className="sj-card card" data-role="sj-trade" data-state={c ? "closed" : "open"}>
      <header className="sj-head">
        <b className="sj-sym">{p.name || p.symbol} <Num v={p.symbol} className="sj-code" /></b>
        <span className={"sq-pill " + (c ? "s-closed" : "s-open")}>{c ? "مغلقة" : "مفتوحة"}</span>
        <span className={"sj-pl " + tone(p.pl)} data-role="sj-pl"><Num v={p.pl_pct == null ? "—" : spct(p.pl_pct)} /><small><Num v={susd(p.pl)} /></small></span>
      </header>
      <Steps steps={steps} />
      {!c && (
        <div className="sj-hold" role="progressbar" aria-label="مدّة الاحتفاظ" aria-valuemin={0} aria-valuemax={HOLD} aria-valuenow={n}>
          <i style={{ width: `${Math.min(100, (n / HOLD) * 100)}%` }} />
        </div>
      )}
    </article>
  );
}

export default function SaqrPeak({ s, owner }: { s: SaqrState; owner: boolean }) {
  const qc = useQueryClient();
  const usd = money(s.ccy), susd = smoney(s.ccy);
  const on = !!s.settings?.hi52;
  const m = s.hi52;
  const set = useMutation({ mutationFn: (v: boolean) => marketApi.saqrSettings({ hi52: v }, "sa"), onSuccess: r => qc.setQueryData(["saqr", "sa"], r.data.data) });
  const open = s.positions.filter(p => p.hi52);
  const shut = s.closed.filter(c => c.hi52).slice(0, 12);
  const left = (m?.signals || []).filter(x => m?.skipped?.[x.symbol]);
  const status = !on ? "يعمل صقر بطريقته المعتادة حتى تفعيل المسار."
    : !m?.date ? "يقرأ صقر الأسهم قرب إغلاق الجلسة."
    : (m.signals || []).length ? `قمم اليوم ${(m.signals || []).length}، ودخل صقر ${m.bought || 0}.`
    : "لا سهم سائلاً عند أعلى إغلاقٍ في سنة اليوم.";
  const realized = shut.reduce((a, c) => a + c.pl, 0);
  return (
    <section className="sj" data-role="sj-sa" data-on={on ? "1" : "0"}>
      <div className="sj-bars">
        <div className="sj-bar" data-role="sj-hi52">
          <b className="sj-pname">مسار القمّة السنوية</b>
          <span className={"sq-pill " + (on ? "s-open" : "s-closed")} data-role="sj-hi52-state">{on ? "مفعَّل" : "موقوف"}</span>
          <span className="sj-status" data-role="sj-hi52-status">{status}</span>
          {owner && (
            <button type="button" className={(on ? "btn-ghost" : "btn-primary") + " sq-btn"} onClick={() => set.mutate(!on)} disabled={set.isPending}
              data-role="sj-hi52-toggle" aria-pressed={on}>{on ? <><Pause size={14} /> إيقاف</> : <><Play size={14} /> تفعيل</>}</button>
          )}
        </div>
      </div>
      {open.length > 0 && <h3 className="sq-sec-h">الصفقات المفتوحة <Num v={`${open.length}`} className="sj-n" /></h3>}
      <div className="sj-grid">{open.map(p => <Card key={p.id} p={p} closed={false} usd={usd} susd={susd} />)}</div>
      {on && open.length === 0 && left.length === 0 && <div className="sj-empty card" data-role="sj-empty">لا توجد صفقات مفتوحة حالياً.</div>}
      {left.length > 0 && <h3 className="sq-sec-h">ترشيحات لم تُدخل</h3>}
      <div className="sj-grid">{left.map(x => (
        <article key={x.symbol} className="sj-card card" data-role="sj-pick" data-state="over">
          <header className="sj-head"><b className="sj-sym">{x.name || x.symbol} <Num v={x.symbol} className="sj-code" /></b><span className="sq-pill s-pre">لم يُدخل</span></header>
          <Steps steps={[
            { k: "pick", label: "الترشيح", state: "done", main: <>قمّة سنة عند <Num v={x.hi.toFixed(2)} /></>, sub: <>السعر <Num v={x.price.toFixed(2)} /></> },
            { k: "entry", label: "الدخول", state: "next", main: m?.skipped?.[x.symbol] || "—" },
            { k: "exit", label: "الخروج", state: "next", main: "وقفٌ متحرّك 12%", sub: "أو 40 جلسة" },
          ]} />
        </article>
      ))}</div>
      {shut.length > 0 && <h3 className="sq-sec-h">الصفقات المغلقة <span className={"sj-real " + tone(realized)}><Num v={susd(realized)} /></span></h3>}
      <div className="sj-grid">{shut.map(c => <Card key={c.id} p={c} closed usd={usd} susd={susd} />)}</div>
    </section>
  );
}
