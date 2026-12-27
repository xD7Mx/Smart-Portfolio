import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, ShieldCheck, Target, BookOpen, Loader2, Send, Pencil, Check, X, Lightbulb } from "lucide-react";
import { aiApi, goalsApi } from "../../services/api";
import { useAuthStore } from "../../store/authStore";
import CompanyLogo from "../common/CompanyLogo";
import RoboOrders from "./RoboOrders";

/* D587 · D591 — الطيارُ الآليّ للمحفظة (بأمر المالك): مستشارٌ يرى المحفظةَ كلَّها ويحميها من قراراتها.
   رأيٌ واحد بلا مفتاح: يفكّر كمستثمرٍ بعيد المدى ويدخل بحذر مضارب — «اشترِ» قناعةٌ مكتملةُ الشروط لا هلوسة. */

const ACTION_TONE: Record<string, string> = {
  "اشترِ الآن": "var(--pos-ink)", "انتظر": "var(--brand-ink)",
  "خفّف": "var(--warn-ink)", "صفِّ جزئياً": "var(--warn-ink)", "خذ الربح": "var(--warn-ink)",
  "لا تُضِف": "var(--neg-ink)", "اخرج عند الارتداد": "var(--neg-ink)", "احتفظ": "var(--ink-muted)",
};
/* ‏D851: الأفعالُ بترتيب الإلحاح — ما يستدعي تصرّفاً أوّلاً، و«احتفظ» سطرٌ واحد في آخرها */
const ACT_ORDER = ["اخرج عند الارتداد", "صفِّ جزئياً", "خذ الربح", "خفّف", "لا تُضِف", "اشترِ الآن", "انتظر", "احتفظ"];
const sortActs = (xs: any[]) => [...xs].sort((a, b) => (ACT_ORDER.indexOf(a.action) + 99) % 99 - (ACT_ORDER.indexOf(b.action) + 99) % 99);
const AP_TABS: [string, string][] = [["today", "اليوم"], ["goal", "الهدف"], ["why", "لماذا"], ["ask", "اسأل المستشار"]];
const mixA = (c: string, pct: number) => `color-mix(in srgb, ${c} ${pct}%, transparent)`;

/* D589 (بأمر المالك): مربعٌ يخاطب فيه المستشارَ بوجهة نظره — «سدافكو أفكّر بالخروج… رأسُ مالي قرض… أريد بديلاً» —
   فيردّ بما لديه: مسارُها الحقيقيّ على D7M، وكلفةُ الخروج عليه، وبدائلُ متوازنةٌ من قطاعها. */
function AutopilotChat() {
  const [msgs, setMsgs] = useState<{ role: "user" | "advisor"; text: string; alts?: any[] }[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const send = async () => {
    const text = q.trim();
    if (!text || busy) return;
    const history = msgs.map(m => ({ role: m.role === "user" ? "user" : "advisor", text: m.text }));
    setMsgs(m => [...m, { role: "user", text }]);
    setQ(""); setBusy(true);
    try {
      const r = await aiApi.askAutopilot(text, history);
      const d = r.data?.data || {};
      setMsgs(m => [...m, { role: "advisor", text: d.reply || "تعذّر الرد الآن.", alts: d.alternatives || [] }]);
    } catch {
      setMsgs(m => [...m, { role: "advisor", text: "تعذّر الرد الآن — حاول بعد قليل." }]);
    } finally { setBusy(false); }
  };
  return (
    <div className="pt-3 border-t border-[var(--hairline)] space-y-2.5">
      <p className="text-[12.5px] font-bold text-[var(--ink-muted)]">حاور المستشار بوجهة نظرك</p>
      {msgs.length > 0 && (
        <div className="space-y-2">
          {msgs.map((m, i) => (
            <div key={i} className={m.role === "user" ? "flex justify-start" : "flex justify-end"}>
              <div className="max-w-[92%] rounded-xl px-3 py-2 text-[13px] leading-relaxed whitespace-pre-line"
                style={m.role === "user"
                  ? { background: "var(--surface)", color: "var(--ink)" }
                  : { background: mixA("var(--brand)", 8), border: `1px solid ${mixA("var(--brand)", 20)}`, color: "var(--ink)" }}>
                {m.text}
                {m.alts && m.alts.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-[var(--hairline)] space-y-1.5">
                    {m.alts.map((a: any) => (
                      <div key={a.symbol} className="flex items-center gap-2 text-[12.5px]">
                        <CompanyLogo symbol={a.symbol} size={20} />
                        <span className="font-semibold">{a.name}</span>
                        <span className="text-[var(--ink-muted)]">جودة {a.quality ?? "—"} · الشهري {a.monthly?.state ?? "—"}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {busy && <div className="flex justify-end"><span className="text-[12.5px] text-[var(--ink-muted)] flex items-center gap-1.5"><Loader2 size={13} className="animate-spin" /> يقرأ أرقامها ومسارها وبدائلها…</span></div>}
        </div>
      )}
      <div className="flex items-end gap-2">
        <textarea value={q} onChange={e => setQ(e.target.value)} rows={2} maxLength={800}
          onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
          aria-label="وجهة نظرك للمستشار"
          className="input flex-1 text-[13px] resize-none min-h-[44px]" />
        <button onClick={send} disabled={busy || !q.trim()} aria-label="أرسل"
          className="btn-primary !p-0 min-w-[40px] min-h-[40px] justify-center">
          <Send size={16} />
        </button>
      </div>
    </div>
  );
}

/* ‏D609 (بأمر المالك): المستشارُ مساعدُ تداولٍ استثماريّ نحو الهدف في الموعد الذي يريده المستثمر —
   لا «متى يأتي الهدف» بل «كيف آتيه في كذا سنة»: العائدُ المطلوب، والضخُّ الشهريّ، وأين يذهب المالُ وما يُخفَّف. */
/* ‏D686 (بأمر المالك: «اجعل الأهداف قابلةً للتحرير وعدم حصرها للمليون»): المبلغُ يحرّره المالك هنا، ويُحفظ في إعداد
   الأهداف نفسِه (`million_target` — الحقلُ الذي يقرؤه الطيار والخطة)، فيُعاد حسابُ الرأي والخطة على الهدف الجديد */
function GoalAmount({ target }: { target?: number }) {
  const owner = useAuthStore((s: any) => s.isOwner);
  const qc = useQueryClient();
  const [edit, setEdit] = useState(false);
  const [v, setV] = useState("");
  const save = useMutation({
    mutationFn: (n: number) => goalsApi.saveBuiltinConfig({ million_target: n }),
    onSuccess: () => {
      setEdit(false);
      ["autopilot-plan", "autopilot", "goals-builtin", "builtin-goals"].forEach(k => qc.invalidateQueries({ queryKey: [k] }));
    },
  });
  const num = Number(String(v).replace(/[^0-9.]/g, ""));
  if (edit) return (
    <span className="inline-flex items-center gap-1">
      <input autoFocus inputMode="numeric" dir="ltr" value={v} onChange={e => setV(e.target.value)} aria-label="مبلغ الهدف"
        onKeyDown={e => { if (e.key === "Enter" && num > 0) save.mutate(num); if (e.key === "Escape") setEdit(false); }}
        className="input !py-1 !px-2 w-28 text-[13px] tabular-nums" />
      <button onClick={() => num > 0 && save.mutate(num)} disabled={!(num > 0) || save.isPending} aria-label="حفظ الهدف"
        className="w-8 h-8 grid place-items-center rounded-lg text-[var(--pos-ink)] disabled:opacity-40"><Check size={15} /></button>
      <button onClick={() => setEdit(false)} aria-label="إلغاء" className="w-8 h-8 grid place-items-center rounded-lg text-[var(--ink-muted)]"><X size={14} /></button>
    </span>
  );
  return (
    <span className="inline-flex items-center gap-1">
      <b className="tabular-nums text-[var(--ink)]">{typeof target === "number" ? Math.round(target).toLocaleString("en-US") : "—"}</b>
      {owner && (
        <button onClick={() => { setV(target ? String(Math.round(target)) : ""); setEdit(true); }} aria-label="تعديل الهدف" title="تعديل الهدف"
          className="w-8 h-8 grid place-items-center rounded-lg text-[var(--ink-muted)] hover:text-[var(--brand-ink)]"><Pencil size={13} /></button>
      )}
    </span>
  );
}

function GoalPlan() {
  const [years, setYears] = useState<number>(() => { try { return Number(localStorage.getItem("sp_goal_years")) || 4; } catch { return 4; } });
  const pick = (y: number) => { setYears(y); try { localStorage.setItem("sp_goal_years", String(y)); } catch {} };
  const { data } = useQuery({
    queryKey: ["autopilot-plan", years], staleTime: 10 * 60 * 1000, retry: 0,
    queryFn: () => aiApi.autopilotPlan(years).then(r => r.data.data),
  });
  const p = data?.plan || {};
  const n = (v: any) => typeof v === "number" ? Math.round(v).toLocaleString("en-US") : "—";
  return (
    <div className="pt-3 border-t border-[var(--hairline)] space-y-2.5">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <p className="text-[12.5px] font-bold text-[var(--ink-muted)] flex items-center gap-1.5"><Target size={14} /> هدفُك <GoalAmount target={data?.target} /></p>
        <div className="flex gap-1">
          {[2, 3, 4, 5, 7, 10].map(y => (
            <button key={y} onClick={() => pick(y)} aria-pressed={years === y}
              className={"seg-btn chip min-w-[32px] tabular-nums" + (years === y ? " on" : "")}>
              {y}
            </button>
          ))}
        </div>
      </div>
      {!p["العائد_المطلوب_بلا_ضخ٪"] && p["العائد_المطلوب_بلا_ضخ٪"] !== 0 ? (
        <p className="text-[13px] text-[var(--ink-muted)]">غير متوفّر</p>
      ) : (
        <>
          <p className="text-[13px] text-[var(--ink)] leading-relaxed">
            لتبلغ <b className="tabular-nums">{n(data?.target)}</b> خلال <b className="tabular-nums">{years}</b> سنوات:
            عائدٌ مركّب <b className="tabular-nums" dir="ltr">{p["العائد_المطلوب_بلا_ضخ٪"]}%</b> سنوياً بلا ضخّ — {p["الحكم"]}.
          </p>
          <div className="grid grid-cols-3 gap-2">
            <div className="kpi"><div className="kpi-lbl">عائدك الحاليّ</div><div className="kpi-val tabular-nums" dir="ltr" style={{ textAlign: "right" }}>{p["عائدك_الحالي٪"] != null ? `${p["عائدك_الحالي٪"]}%` : "—"}</div></div>
            <div className="kpi"><div className="kpi-lbl">تبلغ به</div><div className="kpi-val tabular-nums">{n(p["ما_تبلغه_بعائدك_الحالي"])}</div></div>
            <div className="kpi"><div className="kpi-lbl">ضخٌّ شهريٌّ مطلوب</div><div className="kpi-val tabular-nums" style={{ color: "var(--brand-ink)" }}>{n(p["الضخ_الشهري_المطلوب"])}</div></div>
          </div>
          {(data?.buy_now?.length > 0 || data?.trim?.length > 0) && (
            <div className="space-y-1.5">
              {data.buy_now?.length > 0 && (
                <p className="text-[12px] text-[var(--ink)]"><span className="font-bold" style={{ color: "var(--pos-ink)" }}>يذهب الضخّ إلى: </span>
                  {data.buy_now.map((x: any) => x.name || x.symbol).join("، ")}</p>
              )}
              {data.trim?.length > 0 && (
                <p className="text-[12px] text-[var(--ink)]"><span className="font-bold" style={{ color: "var(--warn-ink)" }}>يُخفَّف: </span>
                  {data.trim.map((x: any) => `${x.name || x.symbol} (${x.action})`).join("، ")}</p>
              )}
            </div>
          )}
          {data?.pack_ready && !data?.buy_now?.length && (
            <p className="text-[12px] text-[var(--ink-muted)]">لا شركةَ اكتملت قناعةُ شرائها اليوم — الضخُّ يُحفظ نقداً حتى تكتمل.</p>
          )}
        </>
      )}
    </div>
  );
}

/* ══ المستشارُ الآليّ — في «تحليل الذكاء» ══ (بأمر المالك · D679)
   انتقل من الحوكمة مكانَ «التقرير الشامل» (التقريرُ في قسم التقارير فلا يتكرّر)، ويقرأ التطبيقَ كلَّه: التحليلَ والسعرَ العادل
   وثقتَه، ومستوياتِ D7M، وآراءَ بيوت الخبرة، والأحداثَ الجوهرية، والمفكرةَ والإفصاحات، والخطوطَ الحمراء، والأهدافَ والسيولة،
   ونبضَ السوق وانتباهَ الحوكمة، ومبادئَ المكتبة. والتصميمُ بلغة التطبيق: لوحةُ حكمٍ مصبوغة، ونقاطٌ في بلاطاتٍ، وبطاقةٌ لكلّ شركة. */
export default function AutopilotCard() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["autopilot"],
    queryFn: () => aiApi.portfolioAutopilot().then(r => r.data.data),
    staleTime: 30 * 60 * 1000,
    retry: 0,
  });
  const [tab, setTab] = useState<string>(() => { try { const t = localStorage.getItem("sp_ap_tab") || ""; return AP_TABS.some(x => x[0] === t) ? t : "today"; } catch { return "today"; } });
  const pickTab = (t: string) => { setTab(t); try { localStorage.setItem("sp_ap_tab", t); } catch { /* */ } };
  const acts: any[] = Array.isArray(data?.actions) ? data.actions : [];
  const holds = acts.filter(a => a.action === "احتفظ");
  const counts = Object.entries(acts.reduce((m: Record<string, number>, a) => ({ ...m, [a.action]: (m[a.action] || 0) + 1 }), {}))
    .sort((a, b) => ACT_ORDER.indexOf(a[0]) - ACT_ORDER.indexOf(b[0])) as [string, number][];
  const section = (icon: React.ReactNode, title: string) => (
    <p className="text-[12px] font-bold text-[var(--ink-muted)] mb-2 flex items-center gap-1.5">{icon}{title}</p>
  );

  return (
    <div className="card space-y-4">
      <div className="flex items-center gap-3">
        <span className="w-10 h-10 rounded-xl grid place-items-center shrink-0"
          style={{ background: mixA("var(--brand)", 14), color: "var(--brand-ink)" }}>
          <Briefcase size={19} />
        </span>
        {/* ‏D686 (بأمر المالك): بلا سطر تبريرٍ تحت العنوان — «لا حواشي تفسيرية» */}
        <h2 className="card-title min-w-0">المستشار الآلي</h2>
        {data?.asof && <span className="ms-auto text-[12px] text-[var(--ink-muted)] tabular-nums shrink-0">{data.asof}</span>}
      </div>

      {isLoading ? (
        <div className="flex items-center gap-2 text-[12.5px] text-[var(--ink-muted)] py-6">
          <Loader2 size={14} className="animate-spin" /> يقرأ المحفظة…
        </div>
      ) : isError || !data ? (
        <p className="text-[12.5px] text-[var(--ink-muted)] py-4">تعذّر رأي المستشار الآلي الآن.</p>
      ) : (
        <>
          <div className="p-4 rounded-2xl" style={{ background: `linear-gradient(135deg, ${mixA("var(--brand)", 11)}, ${mixA("var(--brand)", 4)})`,
                                                     border: `1px solid ${mixA("var(--brand)", 22)}` }}>
            <p className="text-[15px] font-bold leading-relaxed text-[var(--ink)]">{data.verdict}</p>
            {data.goal && (
              <p className="text-[12.5px] mt-2 flex items-start gap-1.5 text-[var(--ink)]">
                <Target size={14} className="mt-0.5 shrink-0 text-[var(--brand-ink)]" /><span>{data.goal}</span>
              </p>
            )}
          </div>

          {/* ‏D851 (المالك 2026-11-30: «المستشارُ الآليّ مو عاجبني — أعد هيكلته بالكامل»): كان عشرةَ أقسامٍ متتابعةً في بطاقةٍ واحدة
              يضيع فيها القرار. فالقرارُ أوّلاً (الحكمُ وعدُّ الأفعال)، والباقي في تبويبات: اليوم · الهدف · لماذا · اسأل */}
          <div className="ap-tabs" role="tablist" aria-label="أقسام المستشار" data-role="ap-tabs">
            {AP_TABS.map(([id, name]) => (
              <button key={id} type="button" role="tab" aria-selected={tab === id} className={"ap-tab" + (tab === id ? " on" : "")}
                onClick={() => pickTab(id)} data-role={`ap-tab-${id}`}>{name}</button>
            ))}
          </div>
          <div key={tab} className="ap-pane space-y-4" role="tabpanel" data-role={`ap-pane-${tab}`}>
          {tab === "today" && (<>
          {counts.length > 0 && (
            <div className="ap-counts" data-role="ap-counts">
              {counts.map(([k, v]) => (
                <span key={k} className="ap-count" style={{ color: ACTION_TONE[k] || "var(--ink-muted)", background: mixA(ACTION_TONE[k] || "var(--ink-muted)", 10) }}>
                  {k} <b className="tabular-nums">{v}</b></span>
              ))}
            </div>
          )}
          {(data.flags || []).length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {data.flags.map((f: string, i: number) => (
                <span key={i} className="text-[12.5px] font-semibold px-2.5 py-1 rounded-lg"
                  style={{ color: "var(--warn-ink)", background: mixA("var(--warn-ink)", 10) }}>{f}</span>
              ))}
            </div>
          )}

          {(data.actions || []).length > 0 && (
            <div>
              {section(null, "ماذا أفعل في كلّ شركة")}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {sortActs(data.actions).filter((a: any) => a.action !== "احتفظ").map((a: any) => {
                  const c = ACTION_TONE[a.action] || "var(--ink-muted)";
                  return (
                    <div key={a.symbol} className="rounded-xl border border-[var(--hairline)] p-3 min-w-0">
                      <div className="flex items-center gap-2 min-w-0">
                        <CompanyLogo symbol={a.symbol} size={28} />
                        <span className="text-[13px] font-semibold text-[var(--ink)] truncate">{a.name}</span>
                        <span className="ms-auto shrink-0 text-[12.5px] font-bold px-2 py-0.5 rounded-md" style={{ color: c, background: mixA(c, 12) }}>{a.action}</span>
                      </div>
                      {(a.level || a.why) && (
                        <p className="text-[12px] text-[var(--ink-muted)] mt-2 leading-relaxed">
                          {a.level && <span className="tabular-nums font-semibold text-[var(--ink)]" dir="ltr">{a.level}</span>}
                          {a.level && a.why && " · "}{a.why}
                        </p>
                      )}
                    </div>
                  );
                })}
              </div>
              {holds.length > 0 && (
                <p className="ap-holds" data-role="ap-holds"><b>احتفظ</b>{holds.map((a: any) => a.name || a.symbol).join("، ")}</p>
              )}
            </div>
          )}

          <RoboOrders />
          </>)}
          {tab === "goal" && (<>
          <GoalPlan />
          {/* ‏D686: حلولٌ عملية نحو الهدف — بدائلُ مسمّاةٌ من الفرز، وضخٌّ محسوب، وما تقوله تقاريرُ التوقعات */}
          {(data.solutions || []).length > 0 && (
            <div className="rounded-2xl p-3.5" style={{ background: mixA("var(--pos-ink)", 6), border: `1px solid ${mixA("var(--pos-ink)", 18)}` }}>
              {section(<Lightbulb size={13} className="text-[var(--pos-ink)]" />, "حلولٌ نحو هدفك")}
              <ol className="space-y-1.5">
                {data.solutions.map((x: string, i: number) => (
                  <li key={i} className="flex gap-2 text-[13px] leading-relaxed text-[var(--ink)]">
                    <span className="w-5 h-5 rounded-full grid place-items-center shrink-0 text-[12px] font-bold tabular-nums mt-0.5"
                      style={{ color: "var(--pos-ink)", background: mixA("var(--pos-ink)", 14) }}>{i + 1}</span>
                    <span>{String(x).replace(/^\s*[0-9٠-٩]+[.)\-–]\s*/, "")}</span>
                  </li>
                ))}
              </ol>
            </div>
          )}

          </>)}
          {tab === "why" && (<>
          {Array.isArray(data.points) && data.points.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {data.points.map((p: any, i: number) => {
                const c = p.tone === "+" ? "var(--pos-ink)" : p.tone === "-" ? "var(--neg-ink)" : "var(--ink-muted)";
                return (
                  <div key={i} className="flex gap-2.5 items-start rounded-xl px-3 py-2.5 text-[13px] leading-relaxed text-[var(--ink)]"
                    style={{ background: "var(--field)" }}>
                    <span className="text-[12px] mt-1 shrink-0" style={{ color: c }}>{p.tone === "+" ? "▲" : p.tone === "-" ? "▼" : "●"}</span>
                    <span>{p.t}</span>
                  </div>
                );
              })}
            </div>
          )}

          {((data.protections || []).length > 0 || (data.principles || []).length > 0) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {(data.protections || []).length > 0 && (
                <div className="rounded-xl p-3" style={{ background: "var(--field)" }}>
                  {section(<ShieldCheck size={13} className="text-[var(--pos-ink)]" />, "حمايةٌ مفعّلة")}
                  <ul className="space-y-1">
                    {data.protections.map((b: string, i: number) => <li key={i} className="text-[12px] text-[var(--ink)] leading-relaxed">• {b}</li>)}
                  </ul>
                </div>
              )}
              {(data.principles || []).length > 0 && (
                <div className="rounded-xl p-3" style={{ background: "var(--field)" }}>
                  {section(<BookOpen size={13} className="text-[var(--chart-3)]" />, "من المكتبة")}
                  <ul className="space-y-1.5">
                    {data.principles.map((p: any, i: number) => (
                      <li key={i} className="text-[12px] text-[var(--ink)] leading-relaxed">
                        «{p.p}» <span className="text-[var(--ink-muted)]">— {p.book}، ص{p.page}</span>
                        {p.applies && <span className="block text-[var(--ink-muted)]">{p.applies}</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        {!(data.points || []).length && !(data.protections || []).length && !(data.principles || []).length && (
            <p className="text-[13px] text-[var(--ink-muted)]">غير متوفّر</p>
          )}
          </>)}
          {tab === "ask" && <AutopilotChat />}
          </div>
        </>
      )}
    </div>
  );
}
