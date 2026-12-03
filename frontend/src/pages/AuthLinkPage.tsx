import React, { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { authApi } from "../services/api";
import Logo from "../components/common/Logo";

/* ══ ‏D892 روابطُ البريد: «عيّن كلمةَ مرورٍ جديدة» و«أكِّد البريد» ══
   المالك 2026-12-03: «لو يبغى يرجع كلمةَ السرّ توصله على الإيميل كما هو معمولٌ به في الأعراف». يفتح الرابطُ هذه الصفحة بلا
   دخول: الاستعادةُ تسأل الخادمَ أصالحٌ الرابطُ (بلا استهلاك) ثمّ تعرض كلمتين — والتأكيدُ يُنفَّذ عند الفتح. ويُرفع الرمزُ من
   شريط العنوان فور قراءته — فلا يبقى في سجلّ المتصفّح ولا في صورة شاشة. */

export default function AuthLinkPage() {
  const loc = useLocation();
  const nav = useNavigate();
  const kind: "reset" | "verify" = loc.pathname.startsWith("/verify") ? "verify" : "reset";
  const [token] = useState(() => new URLSearchParams(loc.search).get("token") || "");
  const [pw, setPw] = useState(""); const [pw2, setPw2] = useState("");
  const [local, setLocal] = useState("");
  const pwRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    try { window.history.replaceState(null, "", loc.pathname); } catch { /* رفعُ الرمز من الشريط راحةٌ لا شرط */ }
  }, []);  // eslint-disable-line react-hooks/exhaustive-deps

  const check = useQuery({
    queryKey: ["reset-check", token], enabled: kind === "reset" && !!token, retry: false, staleTime: Infinity,
    queryFn: () => authApi.resetCheck(token).then(r => !!r.data?.data?.valid),
  });
  const reset = useMutation({ mutationFn: () => authApi.reset({ token, new_password: pw }).then(r => r.data) });
  // التأكيدُ طلبٌ واحدٌ عند الفتح — استعلامٌ بمفتاحه لا «طفرة» في أثر: الوضعُ الصارمُ يُعيد تركيبَ الصفحة فتضيع نتيجةُ الطفرة،
  // والاستعلامُ يُوحَّد ولا يُعاد (‏staleTime ∞) — والرمزُ يُحرق في الطلب الأوّل
  const verify = useQuery({
    queryKey: ["verify-email", token], enabled: kind === "verify" && !!token, retry: false, staleTime: Infinity, gcTime: Infinity,
    refetchOnMount: false, refetchOnWindowFocus: false, refetchOnReconnect: false,
    queryFn: () => authApi.verifyEmail(token).then(r => r.data),
  });

  const err = (e: any) => e?.response?.data?.detail || e?.response?.data?.message || "تعذّر الاتّصال بالخادم — أعد المحاولة";
  const toLogin = () => nav("/login", { replace: true });

  let title = "", body: React.ReactNode = null;
  if (kind === "verify") {
    title = "تأكيد البريد الإلكتروني";
    body = !token || verify.isError ? (
      <p className="landing-note" data-tone="bad" role="alert">{token ? err(verify.error) : "الرابطُ ناقص — افتحه كما وصلك في البريد."}</p>
    ) : verify.isSuccess ? (
      <p className="landing-note" data-tone="ok" role="status">{verify.data?.message || "تأكّد بريدُك."}</p>
    ) : (<div className="page-wait" aria-busy="true" />);
  } else {
    title = "تعيين كلمة مرور جديدة";
    if (!token || check.data === false) {
      body = <p className="landing-note" data-tone="bad" role="alert">الرابطُ غيرُ صالحٍ أو انتهت مدّتُه — اطلب رابطاً جديداً من «نسيت كلمة المرور؟».</p>;
    } else if (reset.isSuccess) {
      body = <p className="landing-note" data-tone="ok" role="status">{reset.data?.message || "عُيّنت كلمةُ المرور — ادخل بها الآن."}</p>;
    } else if (check.isLoading) {
      body = <div className="page-wait" aria-busy="true" />;
    } else {
      body = (
        <form className="landing-fields" noValidate onSubmit={e => {
          e.preventDefault();
          if (pw.length < 8) { setLocal("كلمةُ المرور 8 أحرفٍ على الأقلّ"); pwRef.current?.focus(); return; }
          if (pw !== pw2) { setLocal("الكلمتان غيرُ متطابقتين"); return; }
          setLocal(""); reset.mutate();
        }}>
          <label className="landing-field">
            <span>كلمةُ المرور الجديدة — 8 أحرفٍ على الأقلّ</span>
            <input ref={pwRef} autoFocus className="input" type="password" name="new-password" dir="ltr" autoComplete="new-password"
                   enterKeyHint="next" value={pw} onChange={e => { setPw(e.target.value); setLocal(""); reset.reset(); }} />
          </label>
          <label className="landing-field">
            <span>تأكيدُها</span>
            <input className="input" type="password" name="confirm-password" dir="ltr" autoComplete="new-password"
                   enterKeyHint="go" value={pw2} onChange={e => { setPw2(e.target.value); setLocal(""); reset.reset(); }} />
          </label>
          <button className="btn-primary w-full justify-center landing-go" disabled={reset.isPending}>
            {reset.isPending ? "جارٍ الحفظ…" : "عيّن كلمة المرور"}
          </button>
          <p className="landing-error" role="alert" data-show={local || reset.isError ? "1" : "0"}>
            {local || (reset.isError ? err(reset.error) : " ")}
          </p>
        </form>
      );
    }
  }

  return (
    <div className="landing auth-link" data-kind={kind}>
      <div className="landing-glow" aria-hidden />
      <main className="auth-link-wrap">
        <section className="auth-link-card" aria-labelledby="auth-link-title">
          <div className="auth-link-head">
            <Logo size={34} />
            <h1 id="auth-link-title">{title}</h1>
          </div>
          {body}
          <button type="button" className="landing-switch" onClick={toLogin}>الذهاب إلى تسجيل الدخول</button>
        </section>
      </main>
    </div>
  );
}
