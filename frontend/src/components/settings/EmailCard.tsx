import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Mail, Send } from "lucide-react";
import { authApi } from "../../services/api";

/* ══ ‏D892 البريدُ الإلكترونيّ لصاحب الجلسة ══
   المالك 2026-12-03: «لو يبغى يرجع كلمةَ السرّ توصله على الإيميل كما هو معمولٌ به في الأعراف». فهنا بريدُ الحساب وحالُه
   (مؤكَّدٌ أم لا)، وتغييرُه بكلمة المرور الحاليّة، وإعادةُ رابط التأكيد — ورابطُ الاستعادة لا يصل إلا إلى بريدٍ مؤكَّد.
   ‏D905 (المالك: «تبريرٌ زائد… كونوا محترفين كالشركات العالمية»): بلا سطرٍ يشرح غرضَ البريد — وهو للدخول والاستعادة معاً؛
   والبريدُ القائمُ يُعرض بحاله وزرِّ «تغيير»، ونموذجُ التغيير ينفتح بحركةٍ عند طلبه. */

const errText = (e: any) => e?.response?.data?.detail || e?.response?.data?.message || "تعذّر — أعد المحاولة";

export default function EmailCard({ me }: { me: any }) {
  const qc = useQueryClient();
  const [email, setEmail] = useState(""); const [pw, setPw] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [open, setOpen] = useState(false);
  const done = (text: string) => { setMsg({ ok: true, text }); setEmail(""); setPw(""); setOpen(false); qc.invalidateQueries({ queryKey: ["auth-me"] }); };
  const save = useMutation({ mutationFn: () => authApi.setEmail(email.trim(), pw).then(r => r.data),
                             onSuccess: r => done(r.message || "حُفظ البريد"), onError: e => setMsg({ ok: false, text: errText(e) }) });
  const resend = useMutation({ mutationFn: () => authApi.resendVerification().then(r => r.data),
                               onSuccess: r => setMsg({ ok: true, text: r.message || "أُرسل" }), onError: e => setMsg({ ok: false, text: errText(e) }) });
  const has = !!me?.email;
  const form = !has || open;
  return (
    <div className="card email-card" data-role="email-card">
      <label className="text-[12.5px] font-bold text-[var(--ink-muted)] flex items-center gap-2 mb-3"><Mail size={14} /> البريد الإلكتروني</label>
      {has ? (
        <div className="email-now">
          <b dir="ltr" className="text-[var(--ink)]">{me.email}</b>
          <span className={"acc-pill " + (me.email_verified ? "on" : "off")}>{me.email_verified ? "مؤكَّد" : "غيرُ مؤكَّد"}</span>
          {!me.email_verified && (
            <button type="button" className="email-resend" disabled={resend.isPending || !me.mail_ready} onClick={() => { setMsg(null); resend.mutate(); }}>
              <Send size={13} /> {resend.isPending ? "جارٍ الإرسال…" : "إعادة إرسال رابط التأكيد"}
            </button>
          )}
          <span className="email-gap" aria-hidden />
          <button type="button" className="email-change" data-role="email-change" aria-expanded={open}
                  onClick={() => { setOpen(o => !o); setMsg(null); setEmail(""); setPw(""); }}>
            {open ? "إلغاء" : "تغيير"}
          </button>
        </div>
      ) : null}
      <div className={"email-form-wrap" + (form ? " open" : "")} data-role="email-form" aria-hidden={!form}
           {...(form ? {} : { inert: "" })}>
        <div>
          <form className="space-y-2 max-w-sm pt-3" onSubmit={e => { e.preventDefault(); if (email.trim() && pw) { setMsg(null); save.mutate(); } }}>
            <input type="email" className="input" dir="ltr" autoComplete="email" inputMode="email" autoCapitalize="none" spellCheck={false}
                   placeholder={has ? "البريد الجديد" : "البريد الإلكتروني"} value={email} onChange={e => { setEmail(e.target.value); setMsg(null); }} />
            <input type="password" className="input" autoComplete="current-password" placeholder="كلمة المرور الحالية"
                   value={pw} onChange={e => { setPw(e.target.value); setMsg(null); }} />
            <button className="btn-primary w-full justify-center" disabled={save.isPending || !email.trim() || !pw}>
              {save.isPending ? "جارٍ الحفظ…" : "حفظ"}
            </button>
          </form>
        </div>
      </div>
      {msg && <p className={"text-[12.5px] mt-2 " + (msg.ok ? "text-[var(--pos-ink)]" : "text-[var(--neg-ink)]")} role="status">{msg.text}</p>}
    </div>
  );
}
