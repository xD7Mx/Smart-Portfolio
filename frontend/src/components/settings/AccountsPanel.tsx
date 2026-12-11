import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Users, Eye, KeyRound, Pause, Play, Trash2, UserPlus, X, Copy, LifeBuoy } from "lucide-react";
import Select from "../common/Select";
import { authApi } from "../../services/api";
import { startView } from "../../store/authStore";
import Toggle from "../common/Toggle";

/* ══ ‏D879 لوحةُ الحسابات — للمالك وحده ══
   المالك 2026-12-02: «أنا لديّ لوحةُ التحكم: أستطيع رؤيةَ المسجّلين وغيرَ ذلك من أدوات التحكم، بما فيها رؤيةُ حسابهم
   بدون أن يعلموا، وأستطيع الحذف». فهنا: التسجيلُ مفتوحٌ أم مغلق وحدُّه، وقائمةُ الحسابات بأرقامها، ولكلٍّ: عرضُه (قراءةٌ
   فقط، لا يُسجَّل عنده)، وكلمةُ مرورٍ جديدة، وإيقافٌ وتفعيل، وحذفٌ نهائيٌّ بكتابة اسمه تأكيداً.
   ‏D892: وبريدُه وحالُه، و«رابطُ استعادة» لمن لا بريدَ مؤكَّداً له — يُرى مرّةً ويُسلَّم إليه (صالحٌ يوماً، لمرّةٍ واحدة). */

interface Account {
  id: number; username: string; role: string; display_name?: string | null; is_active: boolean;
  created_at?: string | null; last_login_at?: string | null; email?: string | null; email_verified?: boolean;
  last_seen?: number | null;   // ‏D1003: ثوانٍ منذ ‏epoch — أحدثُ نشاطٍ في جلساته
  stats?: { db_bytes?: number; portfolios?: number; holdings?: number; transactions?: number; last_tx_at?: string | null; error?: string };
}

const fmtDate = (s?: string | null) => (s ? new Date(s).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "—");
const fmtBytes = (b?: number) => (b == null ? "—" : b < 1024 * 1024 ? `${Math.round(b / 1024)} KB` : `${(b / 1024 / 1024).toFixed(1)} MB`);
/* ‏D1003 (المالك 2026-12-11: «آخرُ ظهورٍ في الحسابات — متّصل، غيرُ متّصل، آخرُ ظهورٍ قبل خمس دقائق»): التطبيقُ المفتوحُ يطلب
   الأسعارَ كلَّ دقيقةٍ على الأكثر، فمن نشط خلال دقيقتين متّصلٌ الآن؛ وما بعدها «آخرُ ظهورٍ قبل …» بالعدد ومعدوده */
export const ONLINE_SEC = 120;
export function seenText(ts: number | null | undefined, nowMs = Date.now()): { on: boolean; text: string } {
  if (!ts) return { on: false, text: "لم يظهر بعد" };
  const s = Math.max(0, Math.floor(nowMs / 1000 - ts));
  if (s < ONLINE_SEC) return { on: true, text: "متّصلٌ الآن" };
  const m = Math.floor(s / 60), h = Math.floor(m / 60), d = Math.floor(h / 24);
  const ago = m < 60 ? (m === 1 ? "دقيقة" : m === 2 ? "دقيقتين" : `${m} ${m <= 10 ? "دقائق" : "دقيقة"}`)
    : h < 24 ? (h === 1 ? "ساعة" : h === 2 ? "ساعتين" : `${h} ${h <= 10 ? "ساعات" : "ساعة"}`)
    : d === 1 ? "يوم" : d === 2 ? "يومين" : `${d} ${d <= 10 ? "أيام" : "يوماً"}`;
  return { on: false, text: `آخرُ ظهورٍ قبل ${ago}` };
}

const errText = (e: any) => e?.response?.data?.detail || e?.response?.data?.message || "تعذّر التنفيذ — أعد المحاولة";

export default function AccountsPanel() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["auth-accounts"], queryFn: () => authApi.accounts().then(r => r.data.data),
    refetchInterval: 30_000 });   // ‏D1003: الحضورُ يتجدّد واللوحةُ مفتوحة
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => { const t = window.setInterval(() => setNowMs(Date.now()), 15_000); return () => window.clearInterval(t); }, []);
  /* ‏D992: نتيجةُ العمل تظهر تحت بطاقة الحساب الذي عُمل عليه — لا أعلى اللوحة بعيداً عن الزرّ (فبدا النسخُ «تجاهلاً») */
  const [msg, setMsg] = useState<{ ok: boolean; text: string; acc?: number } | null>(null);
  const [act, setAct] = useState<{ kind: "pw" | "del" | "new" | "copy"; acc?: Account } | null>(null);
  const [f1, setF1] = useState(""); const [f2, setF2] = useState(""); const [f3, setF3] = useState("");
  const [rl, setRl] = useState<{ id: number; link: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const refresh = () => qc.invalidateQueries({ queryKey: ["auth-accounts"] });
  const done = (text: string, acc?: number) => { setMsg({ ok: true, text, acc }); setAct(null); setF1(""); setF2(""); setF3(""); refresh(); };
  const fail = (e: any, acc?: number) => setMsg({ ok: false, text: errText(e), acc });

  const cfg = useMutation({ mutationFn: (p: { signup_open?: boolean; max_members?: number }) => authApi.accountsConfig(p),
                            onSuccess: () => { setMsg(null); refresh(); }, onError: e => fail(e) });
  const active = useMutation({ mutationFn: (a: Account) => authApi.accountActive(a.id, !a.is_active),
                               onSuccess: (r, a) => done(r.data.message || "تم", a.id), onError: (e, a) => fail(e, a.id) });
  const resetLink = useMutation({
    mutationFn: (a: Account) => authApi.accountResetLink(a.id).then(r => r.data.data),
    onSuccess: (d: any, a: Account) => { setMsg(null); setAct(null); setCopied(false); setRl({ id: a.id, link: String(d?.link || "") }); },
    onError: (e: any, a: Account) => fail(e, a.id),
  });
  const copyLink = (s: string) => { navigator.clipboard?.writeText(s).then(() => setCopied(true)).catch(() => setCopied(false)); };
  const view = useMutation({
    mutationFn: (a: Account) => authApi.accountView(a.id).then(r => r.data.data),
    onSuccess: d => { startView(d.access_token, d.username); window.location.assign("/portfolio"); },
    onError: (e: any, a: Account) => fail(e, a.id),
  });
  // ‏D880 (المالك: «لو قرّرتُ أعطيه نسخةً من عندي بمزاجي»): محافظُ المالك للنسخ — تُجلب حين يُفتح النموذجُ وحده
  const { data: srcs = [] } = useQuery({
    queryKey: ["accounts-source-portfolios"], enabled: act?.kind === "copy",
    queryFn: () => authApi.accountSourcePortfolios().then(r => (Array.isArray(r.data.data) ? r.data.data : [])),
  });
  const submit = useMutation({
    mutationFn: async () => {
      if (act?.kind === "copy" && act.acc) return (await authApi.accountCopy(act.acc.id, { portfolio_id: Number(f1), name: f2.trim() || undefined })).data;
      if (act?.kind === "pw" && act.acc) return (await authApi.accountPassword(act.acc.id, f1)).data;
      if (act?.kind === "del" && act.acc) return (await authApi.accountDelete(act.acc.id, f1)).data;
      return (await authApi.accountCreate({ username: f1.trim(), password: f2, display_name: f3.trim() || undefined })).data;
    },
    // الحذفُ يُزيل البطاقة — فنتيجتُه أعلى اللوحة؛ وما سواه تحت بطاقة حسابه
    onSuccess: r => done(r.message || "تم", act?.kind === "del" ? undefined : act?.acc?.id), onError: e => fail(e, act?.acc?.id),
  });

  const accounts: Account[] = (data?.accounts || []).filter((a: Account) => a.role !== "owner");
  const conf = data?.config || { signup_open: true, max_members: 5 };
  const used = data?.used ?? accounts.length;
  const hardMax = data?.hard_max ?? 10;

  return (
    <div className="card space-y-4 acc-panel" data-role="accounts-panel">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h2 className="text-base font-bold text-[var(--ink)] flex items-center gap-2"><Users size={18} className="text-[var(--brand-ink)]" /> الحسابات</h2>
        <button type="button" className="btn-primary flex items-center gap-2"
                onClick={() => { setMsg(null); setAct({ kind: "new" }); setF1(""); setF2(""); setF3(""); }}
                disabled={used >= conf.max_members}>
          <UserPlus size={15} /> حسابٌ جديد
        </button>
      </div>

      <div className="acc-config">
        <div className="acc-config-row">
          <div>
            <div className="text-sm font-bold text-[var(--ink)]">التسجيلُ من صفحة الزائر</div>
            <div className="text-xs text-[var(--ink-muted)] mt-0.5">
              {data?.signup_open_now ? "زرُّ «إنشاء حساب» ظاهرٌ للزوّار الآن" : used >= conf.max_members ? "اكتمل العدد — الزرُّ مخفيّ" : "مغلق — الزرُّ مخفيّ"}
            </div>
          </div>
          <Toggle checked={!!conf.signup_open} onChange={(v: boolean) => cfg.mutate({ signup_open: v })} />
        </div>
        <div className="acc-config-row">
          <div>
            <div className="text-sm font-bold text-[var(--ink)]">الحدُّ الأقصى للحسابات</div>
            <div className="text-xs text-[var(--ink-muted)] mt-0.5">المستعمَل <b className="text-[var(--ink)]">{used}</b> من <b className="text-[var(--ink)]">{conf.max_members}</b> — والأعلى {hardMax} حمايةً لذاكرة الخادم</div>
          </div>
          <div className="acc-stepper" role="group" aria-label="الحد الأقصى">
            <button type="button" aria-label="إنقاص" disabled={conf.max_members <= Math.max(1, used)} onClick={() => cfg.mutate({ max_members: conf.max_members - 1 })}>−</button>
            <span>{conf.max_members}</span>
            <button type="button" aria-label="زيادة" onClick={() => cfg.mutate({ max_members: conf.max_members + 1 })} disabled={conf.max_members >= hardMax}>+</button>
          </div>
        </div>
      </div>

      {msg && msg.acc == null && <p className={"text-xs " + (msg.ok ? "text-[var(--pos-ink)]" : "text-[var(--neg-ink)]")} role="status">{msg.text}</p>}

      {isLoading ? <div className="page-wait" aria-busy="true" /> : accounts.length === 0 ? (
        <p className="text-sm text-[var(--ink-muted)]">لا حساباتٍ بعد.</p>
      ) : (
        <ul className="acc-list">
          {accounts.map(a => (
            <li key={a.id} className="acc-item" data-active={a.is_active ? "1" : "0"}>
              <div className="acc-head">
                <div className="min-w-0">
                  <div className="acc-name"><b dir="ltr">{a.username}</b>{a.display_name ? <span> · {a.display_name}</span> : null}
                    <span className={"acc-pill " + (a.is_active ? "on" : "off")}>{a.is_active ? "نشِط" : "موقوف"}</span></div>
                  {(() => { const p = seenText(a.last_seen, nowMs); return (
                    <div className={"acc-seen" + (p.on ? " on" : "")} data-role="acc-seen" data-on={p.on ? "1" : "0"}
                      title={a.last_seen ? new Date(a.last_seen * 1000).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : undefined}>
                      <span className="acc-seen-dot" aria-hidden />{p.text}</div>); })()}
                  <div className="acc-meta">أُنشئ {fmtDate(a.created_at)} · آخرُ دخول {fmtDate(a.last_login_at)}</div>
                  <div className="acc-meta acc-mail">{a.email
                    ? <><span dir="ltr">{a.email}</span> <span className={"acc-pill " + (a.email_verified ? "on" : "off")}>{a.email_verified ? "بريدٌ مؤكَّد" : "غيرُ مؤكَّد"}</span></>
                    : "بلا بريد"}</div>
                </div>
              </div>
              <dl className="acc-stats">
                <div><dt>المحافظ</dt><dd>{a.stats?.portfolios ?? "—"}</dd></div>
                <div><dt>المراكز</dt><dd>{a.stats?.holdings ?? "—"}</dd></div>
                <div><dt>المعاملات</dt><dd>{a.stats?.transactions ?? "—"}</dd></div>
                <div><dt>حجمُ القاعدة</dt><dd>{fmtBytes(a.stats?.db_bytes)}</dd></div>
              </dl>
              <div className="acc-actions">
                <button type="button" onClick={() => view.mutate(a)} disabled={!a.is_active || view.isPending}><Eye size={15} /> عرض</button>
                <button type="button" onClick={() => { setMsg(null); setAct({ kind: "copy", acc: a }); setF1(""); setF2(""); }}><Copy size={15} /> نسخ محفظة إليه</button>
                <button type="button" onClick={() => { setMsg(null); setAct({ kind: "pw", acc: a }); setF1(""); }}><KeyRound size={15} /> كلمة المرور</button>
                <button type="button" onClick={() => resetLink.mutate(a)} disabled={!a.is_active || resetLink.isPending}><LifeBuoy size={15} /> رابط استعادة</button>
                <button type="button" onClick={() => active.mutate(a)}>{a.is_active ? <><Pause size={15} /> إيقاف</> : <><Play size={15} /> تفعيل</>}</button>
                <button type="button" className="danger" onClick={() => { setMsg(null); setAct({ kind: "del", acc: a }); setF1(""); }}><Trash2 size={15} /> حذف</button>
              </div>
              {msg && msg.acc === a.id && (
                <p className={"acc-result " + (msg.ok ? "ok" : "bad")} role="status" data-role="acc-result">{msg.text}</p>
              )}
              {rl?.id === a.id && (
                <div className="acc-code" role="status">
                  <span>رابطُ استعادةٍ لـ<b dir="ltr"> {a.username}</b> — سلّمه إيّاه؛ صالحٌ يوماً ولمرّةٍ واحدة</span>
                  <div className="acc-code-row">
                    <code dir="ltr" className="acc-code-link">{rl.link}</code>
                    <button type="button" onClick={() => copyLink(rl.link)}><Copy size={14} /> {copied ? "نُسخ" : "نسخ"}</button>
                    <button type="button" onClick={() => setRl(null)}><X size={14} /> إخفاء</button>
                  </div>
                </div>
              )}
              {act?.acc?.id === a.id && (
                <form className="acc-form" onSubmit={e => { e.preventDefault(); submit.mutate(); }}>
                  {act.kind === "copy" ? (
                    <>
                      <label className="landing-field"><span>محفظةٌ من محافظك تُنسخ إلى <b dir="ltr">{a.username}</b> محفظةً جديدة — ومحفظتُك كما هي</span>
                        <Select value={f1} onChange={e => setF1(e.target.value)} aria-label="المحفظة المصدر" className="input">
                          <option value="">اختر محفظة</option>
                          {(srcs as any[]).map(p => (
                            <option key={p.id} value={String(p.id)}>{p.name} · المراكز {p.holdings} · المعاملات {p.transactions}{p.is_archived ? " · مؤرشفة" : ""}</option>
                          ))}
                        </Select></label>
                      <label className="landing-field"><span>اسمُها عنده (اختياريّ)</span>
                        <input className="input" value={f2} onChange={e => setF2(e.target.value)} /></label>
                      <p className="acc-note">تُنسخ المراكزُ والمعاملاتُ والتوزيعاتُ والمنحُ والأقساطُ والنقدُ وسجلُّه واللقطاتُ والتوزيعُ المستهدفُ وخطّةُ السيولة والأهداف — ولا تُنسخ ملاحظاتُك وتقاريرُك وقوائمُ متابعتك.</p>
                    </>
                  ) : act.kind === "pw" ? (
                    <label className="landing-field"><span>كلمةُ مرورٍ جديدة لـ<b dir="ltr"> {a.username}</b> — تُنهى جلساتُه</span>
                      <input className="input" type="password" dir="ltr" autoComplete="new-password" value={f1} onChange={e => setF1(e.target.value)} /></label>
                  ) : (
                    <label className="landing-field"><span>حذفٌ نهائيّ لمحافظه ومعاملاته وملفّاته — للتأكيد اكتب <b dir="ltr">{a.username}</b></span>
                      <input className="input" dir="ltr" autoCapitalize="none" autoCorrect="off" spellCheck={false} value={f1} onChange={e => setF1(e.target.value)} /></label>
                  )}
                  <div className="acc-form-btns">
                    <button className={act.kind === "del" ? "btn-danger" : "btn-primary"} disabled={submit.isPending || !f1 || (act.kind === "del" && f1.trim().toLowerCase() !== a.username)}>
                      {act.kind === "del" ? "احذف نهائياً" : act.kind === "copy" ? (submit.isPending ? "جارٍ النسخ…" : "انسخ") : "احفظ"}</button>
                    <button type="button" className="btn-ghost" onClick={() => setAct(null)}><X size={14} /> إلغاء</button>
                  </div>
                </form>
              )}
            </li>
          ))}
        </ul>
      )}

      {act?.kind === "new" && (
        <form className="acc-form" onSubmit={e => { e.preventDefault(); submit.mutate(); }}>
          <label className="landing-field"><span>اسمُ المستخدم</span>
            <input className="input" dir="ltr" autoCapitalize="none" autoCorrect="off" spellCheck={false} value={f1} onChange={e => setF1(e.target.value)} /></label>
          <label className="landing-field"><span>كلمةُ المرور (8 أحرفٍ على الأقلّ)</span>
            <input className="input" type="password" dir="ltr" autoComplete="new-password" value={f2} onChange={e => setF2(e.target.value)} /></label>
          <label className="landing-field"><span>الاسمُ الظاهر (اختياريّ)</span>
            <input className="input" value={f3} onChange={e => setF3(e.target.value)} /></label>
          <div className="acc-form-btns">
            <button className="btn-primary" disabled={submit.isPending || !f1 || f2.length < 8}>أنشئ الحساب</button>
            <button type="button" className="btn-ghost" onClick={() => setAct(null)}><X size={14} /> إلغاء</button>
          </div>
        </form>
      )}
    </div>
  );
}
