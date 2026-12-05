import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Power } from "lucide-react";
import { marketApi } from "../../services/api";
import SaqrEmblem from "../saqr/SaqrEmblem";

/* ══ صقري — صقرُ الحساب السعوديّ (‏D935) ══
   المالك 2026-12-05: «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط» و«الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ». فصقرُ العضو لا يمسح السوقَ
   ولا يسأل الذكاء: يتبع قراراتِ صقر الآليّةَ في السوق السعوديّ بالنسبة نفسها من ثروته، بسعرها ولحظتها، في دفترٍ ورقيٍّ له وحده.
   يرى العضوُ هنا دفترَه وحده — رأسَ ماله وثروتَه ومراكزَه وما أُغلق وسجلَّه — ويشغّله أو يوقفه ويضبط رأسَ ماله. */
const n0 = (v: number | null | undefined, d = 2) =>
  v == null || !isFinite(v) ? "—" : v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const sign = (v: number | null | undefined) => (v == null ? "" : v > 0 ? "+" : v < 0 ? "−" : "");
const ink = (v: number | null | undefined) => (v == null || v === 0 ? "var(--ink)" : v > 0 ? "var(--pos-ink)" : "var(--neg-ink)");

export default function MemberSaqr() {
  const qc = useQueryClient();
  const { data, isLoading, isError } = useQuery({
    queryKey: ["saqr-mine"],
    queryFn: () => marketApi.saqrMine().then(r => r.data.data),
    refetchInterval: 60_000,
  });
  const [cap, setCap] = React.useState("1000");
  const [err, setErr] = React.useState("");
  const done = (r: any) => { setErr(""); qc.setQueryData(["saqr-mine"], r.data.data); };
  const fail = (e: any) => setErr(e?.response?.data?.detail || "تعذّر الحفظ — حاول مرّةً أخرى.");
  const start = useMutation({ mutationFn: () => marketApi.saqrMineStart(Number(cap)), onSuccess: done, onError: fail });
  const resume = useMutation({ mutationFn: () => marketApi.saqrMineStart(), onSuccess: done, onError: fail });
  const stop = useMutation({ mutationFn: () => marketApi.saqrMineStop(), onSuccess: done, onError: fail });
  const recap = useMutation({ mutationFn: () => marketApi.saqrMineCapital(Number(cap)), onSuccess: done, onError: fail });

  if (isLoading) return <div className="card text-sm text-[var(--ink-muted)]" data-role="saqr-mine">جارٍ التحميل…</div>;
  if (isError || !data) return <div className="card text-sm text-[var(--ink-muted)]" data-role="saqr-mine">تعذّر تحميلُ صقرك الآن.</div>;

  const capField = (
    <div className="flex items-center gap-2 flex-wrap">
      <label className="text-xs text-[var(--ink-muted)]" htmlFor="saqr-mine-cap">رأسُ المال التجريبيّ (ريال)</label>
      <input id="saqr-mine-cap" inputMode="decimal" dir="ltr" value={cap} onChange={e => setCap(e.target.value.replace(/[^\d.]/g, ""))}
        className="input w-32 tabular-nums" data-role="saqr-mine-cap" />
    </div>
  );

  if (!data.started) {
    return (
      <div className="card space-y-4 fade-in" data-role="saqr-mine">
        <div className="flex items-center gap-3">
          <SaqrEmblem size={44} />
          <div>
            <h2 className="card-title">صقري — السوقُ السعوديّ</h2>
            <p className="text-[13px] text-[var(--ink-muted)] leading-relaxed">
              يتبع صقرُك قراراتِ صقر الآليّةَ في السوق السعوديّ بالنسبة نفسها من ثروتك، بسعرها ولحظتها — في دفترٍ تجريبيٍّ لك وحدك.
            </p>
          </div>
        </div>
        {capField}
        <button className="btn-primary min-h-[36px]" onClick={() => start.mutate()} disabled={start.isPending} data-role="saqr-mine-start">
          شغّل صقري
        </button>
        {err && <p className="text-xs text-[var(--neg-ink)]" role="alert" data-role="saqr-mine-error">{err}</p>}
      </div>
    );
  }

  return (
    <div className="space-y-3 fade-in" data-role="saqr-mine">
      <div className="card space-y-3">
        <div className="flex items-center gap-3 flex-wrap">
          <SaqrEmblem size={40} live={data.on} />
          <div className="min-w-0">
            <h2 className="card-title">صقري — السوقُ السعوديّ</h2>
            <p className="text-xs text-[var(--ink-muted)]" data-role="saqr-mine-state">{data.on ? "يعمل — يتبع صقرَ المحفظة الرئيسيّة" : "موقوف — لا صفقاتَ جديدة، والقائمةُ تُدار حتى خروجها"}</p>
          </div>
          <button onClick={() => (data.on ? stop.mutate() : resume.mutate())} disabled={stop.isPending || resume.isPending}
            className="ms-auto flex items-center gap-1.5 px-3 rounded-xl text-xs font-bold border min-h-[36px] transition-colors duration-200"
            style={{ borderColor: "var(--hairline)", color: data.on ? "var(--neg-ink)" : "var(--pos-ink)" }} data-role="saqr-mine-toggle">
            <Power size={14} /> {data.on ? "إيقاف" : "تشغيل"}
          </button>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2" data-role="saqr-mine-stats">
          {[
            ["الثروة", `${n0(data.equity)} ريال`, "var(--ink)"],
            ["النتيجة", `${sign(data.pl)}${n0(Math.abs(data.pl ?? 0))} (${sign(data.pl_pct)}${n0(Math.abs(data.pl_pct ?? 0), 1)}٪)`, ink(data.pl)],
            ["النقد", `${n0(data.cash)} ريال`, "var(--ink)"],
            ["الصفقات المغلقة", data.trades ? `${data.trades} · نجاح ${data.win_rate}٪` : "لا شيء بعد", "var(--ink)"],
          ].map(([k, v, c]) => (
            <div key={k} className="panel rounded-xl p-2.5">
              <div className="text-[10px] text-[var(--ink-muted)]">{k}</div>
              <div className="text-sm font-bold tabular-nums" dir="ltr" style={{ color: c, textAlign: "right" }}>{v}</div>
            </div>
          ))}
        </div>
        <p className="text-[11px] text-[var(--ink-muted)]">رأسُ المال {n0(data.capital, 0)} ريال</p>
      </div>

      <div className="card">
        <h3 className="card-title mb-2">المراكزُ المفتوحة</h3>
        {data.positions.length === 0 ? (
          <p className="text-[13px] text-[var(--ink-muted)] py-2" data-role="saqr-mine-empty">لا مراكزَ مفتوحةً الآن — يشتري صقرُك متى اشترى صقرُ المحفظة الرئيسيّة.</p>
        ) : (
          <div className="space-y-2" data-role="saqr-mine-positions">
            {data.positions.map((p: any) => {
              const pl = (p.mark ?? 0) - (p.cost ?? 0);
              return (
                <div key={p.id} className="panel rounded-xl p-3 flex items-center gap-3 flex-wrap">
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-[var(--ink)] truncate">{p.name || p.symbol} <span className="tag-b ms-1" style={{ fontSize: 10 }}>{p.symbol}</span></div>
                    <div className="text-[11px] text-[var(--ink-muted)] tabular-nums">{p.qty} سهم · دخول {n0(p.entry_px)} · الآن {n0(p.bid)} · الوقف {n0(p.stop)} · الهدف {n0(p.target)}</div>
                  </div>
                  <div className="ms-auto text-sm font-bold tabular-nums" dir="ltr" style={{ color: ink(pl) }}>{sign(pl)}{n0(Math.abs(pl))}</div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {data.closed.length > 0 && (
        <div className="card">
          <h3 className="card-title mb-2">ما أُغلق</h3>
          <div className="space-y-1.5" data-role="saqr-mine-closed">
            {data.closed.slice(0, 20).map((c: any, i: number) => (
              <div key={i} className="flex items-center gap-2 text-[12px] border-b border-[var(--hairline)]/40 py-1.5">
                <span className="text-[var(--ink)] font-semibold">{c.name || c.symbol}</span>
                <span className="text-[var(--ink-muted)] tabular-nums">{n0(c.entry_px)} ← {n0(c.exit_px)} · {c.reason_ar}</span>
                <span className="ms-auto font-bold tabular-nums" dir="ltr" style={{ color: ink(c.pl) }}>{sign(c.pl)}{n0(Math.abs(c.pl ?? 0))}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <details className="card">
        <summary className="card-title cursor-pointer min-h-[32px] flex items-center">رأسُ المال والسجلّ</summary>
        <div className="space-y-3 mt-3">
          {capField}
          <button className="btn-primary min-h-[36px]" onClick={() => recap.mutate()} disabled={recap.isPending} data-role="saqr-mine-recap">
            دفترٌ جديدٌ بهذا المبلغ
          </button>
          <ul className="space-y-1.5" data-role="saqr-mine-log">
            {(data.log || []).slice(0, 30).map((l: any, i: number) => (
              <li key={i} className="text-[12px] text-[var(--ink)] leading-relaxed"><span className="text-[var(--ink-muted)] tabular-nums">{String(l.at).slice(5, 16).replace("T", " ")}</span> — {l.text}</li>
            ))}
          </ul>
        </div>
      </details>
      {err && <p className="text-xs text-[var(--neg-ink)]" role="alert" data-role="saqr-mine-error">{err}</p>}
    </div>
  );
}
