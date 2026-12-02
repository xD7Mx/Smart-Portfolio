import React, { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useNavigate, useLocation } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { X } from "lucide-react";
import { authApi, authToken } from "../services/api";
import Logo from "../components/common/Logo";

/* ══ واجهةُ الزائر (D878) ══
   المالك 2026-12-02: «واجهةٌ للزوّار سادة، وفي الزاوية زرُّ تسجيل دخولٍ فقط — ولا تسجيلَ جديد لأنّ المشروع خاصّ»،
   و«باسم التطبيق وشعاره، محترمة واحترافية، ولا يفهمها الدخلاء».
   فلا شيءَ هنا يُقرأ من الخادم قبل الدخول: لا اسمَ المالك ولا صورتَه (كانت شاشةُ القفل تجلبهما من نقطةٍ عامّة)،
   ولا وصفَ لما وراء الباب. الاسمُ والشعارُ وزرٌّ واحد — ولوحةُ الدخول تنزلق فوقها عند طلبها. */

const LAST_USER_KEY = "sp_last_user";

function readLastUser(): string {
  try { return localStorage.getItem(LAST_USER_KEY) || ""; } catch { return ""; }
}

function errorText(err: any): string {
  const r = err?.response;
  if (r?.status === 429) return r?.data?.message || r?.data?.detail || "محاولاتٌ كثيرة — انتظر دقائق ثمّ أعد المحاولة";
  if (r?.status === 401) return "اسمُ المستخدم أو كلمةُ المرور غير صحيحة";
  return "تعذّر الاتّصال بالخادم — أعد المحاولة";
}

export default function LoginPage() {
  const [open, setOpen] = useState(false);
  const [username, setUsername] = useState(readLastUser);
  const [password, setPassword] = useState("");
  const userRef = useRef<HTMLInputElement>(null);
  const pwRef = useRef<HTMLInputElement>(null);
  const signInRef = useRef<HTMLButtonElement>(null);
  const nav = useNavigate();
  const loc = useLocation() as any;

  const mutation = useMutation({
    mutationFn: () => authApi.login(username.trim(), password).then(r => r.data),
    onSuccess: (r) => {
      try { localStorage.setItem(LAST_USER_KEY, username.trim().toLowerCase()); } catch { /* تذكّرُ الاسم راحةٌ لا شرط */ }
      authToken.set(r.data.access_token);
      nav(loc.state?.from || "/", { replace: true });   // D534: «/» تحترم صفحةَ البداية
    },
  });

  /* سفاري الآيفون لا يُظهر لوحةَ المفاتيح لتركيزٍ خارج لمسة المستخدم (D478) — فاللوحةُ تُفتح وتُركَّز في اللمسة نفسِها:
     ‏flushSync يُظهرها قبل أن يعود المعالج، ثمّ يُركَّز الحقلُ الناقص (الاسمُ، أو كلمةُ المرور إن كان الاسمُ محفوظاً). */
  const openPanel = () => {
    flushSync(() => setOpen(true));
    const el = pwRef.current && username.trim() ? pwRef.current : userRef.current;
    el?.focus({ preventScroll: true });
  };

  const closePanel = () => {
    (document.activeElement as HTMLElement | null)?.blur?.();
    setOpen(false);
    mutation.reset();
    signInRef.current?.focus({ preventScroll: true });
  };

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") closePanel(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const edit = (set: (v: string) => void) => (e: React.ChangeEvent<HTMLInputElement>) => {
    set(e.target.value);
    if (mutation.isError) mutation.reset();
  };

  return (
    <div className="landing" data-panel={open ? "open" : "closed"}>
      <div className="landing-glow" aria-hidden />

      <header className="landing-bar">
        <button ref={signInRef} type="button" className="landing-signin" onClick={openPanel}
                aria-haspopup="dialog" aria-expanded={open}>
          تسجيل الدخول
        </button>
      </header>

      <main className="landing-hero">
        <div className="landing-mark"><Logo size={88} /></div>
        <h1 className="landing-name">المحفظة الذكية</h1>
      </main>

      <div className="landing-scrim" aria-hidden onClick={closePanel} />

      <form
        className="landing-sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="landing-sheet-title"
        aria-hidden={!open}
        noValidate
        onSubmit={e => {
          e.preventDefault();
          if (!username.trim()) { userRef.current?.focus(); return; }
          if (!password) { pwRef.current?.focus(); return; }
          mutation.mutate();
        }}
        /* لمسةٌ على اللوحة خارج الحقول تركّز الحقلَ الناقص (D478). وتطبيقُ الشاشة الرئيسية على الآيفون: حقلٌ مركَّزٌ مسبقاً
           لا تُظهر لمستُه اللوحة — فيُرفع التركيزُ ويُعاد، فيقع «تركيزٌ جديد» بلمسة المستخدم وتظهر اللوحة. */
        onClick={e => {
          const tag = (e.target as HTMLElement).tagName;
          if (tag === "BUTTON" || tag === "INPUT" || (e.target as HTMLElement).closest("button")) return;
          const el = pwRef.current && username.trim() ? pwRef.current : userRef.current;
          if (!el) return;
          if (document.activeElement === el) el.blur();
          el.focus();
        }}
      >
        <div className="landing-sheet-head">
          <h2 id="landing-sheet-title">تسجيل الدخول</h2>
          <button type="button" className="landing-close" onClick={closePanel} aria-label="إغلاق">
            <X size={18} />
          </button>
        </div>

        <label className="landing-field">
          <span>اسم المستخدم</span>
          <input
            ref={userRef}
            className="input"
            type="text"
            name="username"
            dir="ltr"
            autoComplete="username"
            autoCapitalize="none"
            autoCorrect="off"
            spellCheck={false}
            enterKeyHint="next"
            tabIndex={open ? 0 : -1}
            value={username}
            onChange={edit(setUsername)}
          />
        </label>

        <label className="landing-field">
          <span>كلمة المرور</span>
          <input
            ref={pwRef}
            className="input"
            type="password"
            name="password"
            dir="ltr"
            autoComplete="current-password"
            enterKeyHint="go"
            tabIndex={open ? 0 : -1}
            value={password}
            onChange={edit(setPassword)}
          />
        </label>

        {/* الزرُّ لا يبهت قبل الملء (تباينُه يبقى): لمستُه بحقلٍ ناقصٍ تركّز ذلك الحقل — والتعطيلُ أثناء التحقّق وحده */}
        <button className="btn-primary w-full justify-center landing-go" tabIndex={open ? 0 : -1}
                disabled={mutation.isPending}>
          {mutation.isPending ? "جارٍ التحقّق…" : "دخول"}
        </button>
        <p className="landing-error" role="alert" data-show={mutation.isError ? "1" : "0"}>
          {mutation.isError ? errorText(mutation.error) : " "}
        </p>
      </form>
    </div>
  );
}
