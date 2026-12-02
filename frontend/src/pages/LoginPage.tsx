import React, { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useNavigate, useLocation } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { authApi, authToken } from "../services/api";
import Logo from "../components/common/Logo";

/* ══ واجهةُ الزائر (D878 · D879) ══
   المالك 2026-12-02: «واجهةٌ للزوّار سادة، وفي الزاوية زرُّ تسجيل دخول»، و«باسم التطبيق وشعاره، محترمة واحترافية،
   ولا يفهمها الدخلاء»، ثمّ «زرُّ تسجيل الدخول على اليمين، وزرُّ إنشاء حسابٍ على اليسار يختفي عند اكتمال العدد تلقائياً».
   فلا شيءَ هنا يُقرأ من الخادم قبل الدخول إلا سؤالٌ واحد: أمفتوحٌ التسجيلُ الآن؟ (نعم/لا — لا عددَ ولا اسم).
   الاسمُ والشعارُ وزرّان — ولوحةٌ تنزلق فوقها: دخولٌ أو إنشاءُ حساب. */

const LAST_USER_KEY = "sp_last_user";
type Mode = "login" | "signup";

function readLastUser(): string {
  try { return localStorage.getItem(LAST_USER_KEY) || ""; } catch { return ""; }
}
function rememberUser(u: string) {
  try { localStorage.setItem(LAST_USER_KEY, u.trim().toLowerCase()); } catch { /* تذكّرُ الاسم راحةٌ لا شرط */ }
}

function errorText(err: any, mode: Mode): string {
  const r = err?.response;
  if (r?.status === 429) return r?.data?.message || r?.data?.detail || "محاولاتٌ كثيرة — انتظر دقائق ثمّ أعد المحاولة";
  if (mode === "login" && r?.status === 401) return "اسمُ المستخدم أو كلمةُ المرور غير صحيحة";
  if (mode === "signup" && r?.data?.detail) return String(r.data.detail);
  return "تعذّر الاتّصال بالخادم — أعد المحاولة";
}

export default function LoginPage() {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState(readLastUser);
  const [password, setPassword] = useState("");
  const [nu, setNu] = useState(""); const [np, setNp] = useState(""); const [nd, setNd] = useState(""); const [trap, setTrap] = useState("");
  const userRef = useRef<HTMLInputElement>(null);
  const pwRef = useRef<HTMLInputElement>(null);
  const nuRef = useRef<HTMLInputElement>(null);
  const npRef = useRef<HTMLInputElement>(null);
  const signInRef = useRef<HTMLButtonElement>(null);
  const nav = useNavigate();
  const loc = useLocation() as any;

  // السؤالُ الوحيدُ قبل الدخول: أمفتوحٌ التسجيل؟ — والزرُّ يغيب متى أُغلق أو اكتمل العدد
  const { data: su } = useQuery({
    queryKey: ["signup-status"],
    queryFn: () => authApi.signupStatus().then(r => r.data.data),
    staleTime: 60 * 1000, retry: false,
  });
  const signupOpen = !!su?.open;

  const enter = (token: string) => {
    authToken.set(token);
    nav(loc.state?.from || "/", { replace: true });   // D534: «/» تحترم صفحةَ البداية
  };
  const mutation = useMutation({
    mutationFn: () => authApi.login(username.trim(), password).then(r => r.data),
    onSuccess: (r) => { rememberUser(username); enter(r.data.access_token); },
  });
  const signup = useMutation({
    mutationFn: () => authApi.signup({ username: nu.trim(), password: np, display_name: nd.trim() || undefined, website: trap })
      .then(r => r.data),
    onSuccess: (r) => { rememberUser(nu); enter(r.data.access_token); },
  });
  const busy = mutation.isPending || signup.isPending;
  const failed = mode === "login" ? mutation.isError : signup.isError;
  const failure = mode === "login" ? mutation.error : signup.error;

  /* سفاري الآيفون لا يُظهر لوحةَ المفاتيح لتركيزٍ خارج لمسة المستخدم (D478) — فاللوحةُ تُفتح وتُركَّز في اللمسة نفسِها:
     ‏flushSync يُظهرها قبل أن يعود المعالج، ثمّ يُركَّز الحقلُ الناقص (الاسمُ، أو كلمةُ المرور إن كان الاسمُ محفوظاً). */
  const focusFirst = (m: Mode) => {
    if (m === "login") {
      const el = pwRef.current && username.trim() ? pwRef.current : userRef.current;
      el?.focus({ preventScroll: true });
    } else {
      (nuRef.current && !nu.trim() ? nuRef.current : npRef.current)?.focus({ preventScroll: true });
    }
  };
  const openPanel = (m: Mode = "login") => {
    flushSync(() => { setMode(m); setOpen(true); });
    focusFirst(m);
  };
  const switchMode = (m: Mode) => {
    mutation.reset(); signup.reset();
    flushSync(() => setMode(m));
    focusFirst(m);
  };

  const closePanel = () => {
    (document.activeElement as HTMLElement | null)?.blur?.();
    setOpen(false);
    mutation.reset(); signup.reset();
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
    if (signup.isError) signup.reset();
  };
  const tab = open ? 0 : -1;

  return (
    <div className="landing" data-panel={open ? "open" : "closed"}>
      <div className="landing-glow" aria-hidden />

      <header className="landing-bar">
        <button ref={signInRef} type="button" className="landing-signin" onClick={() => openPanel("login")}
                aria-haspopup="dialog" aria-expanded={open && mode === "login"}>
          تسجيل الدخول
        </button>
        {signupOpen && (
          <button type="button" className="landing-signup" onClick={() => openPanel("signup")}
                  aria-haspopup="dialog" aria-expanded={open && mode === "signup"}>
            إنشاء حساب
          </button>
        )}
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
        data-mode={mode}
        noValidate
        onSubmit={e => {
          e.preventDefault();
          if (mode === "login") {
            if (!username.trim()) { userRef.current?.focus(); return; }
            if (!password) { pwRef.current?.focus(); return; }
            mutation.mutate();
          } else {
            if (!nu.trim()) { nuRef.current?.focus(); return; }
            if (np.length < 8) { npRef.current?.focus(); return; }
            signup.mutate();
          }
        }}
        /* لمسةٌ على اللوحة خارج الحقول تركّز الحقلَ الناقص (D478). وتطبيقُ الشاشة الرئيسية على الآيفون: حقلٌ مركَّزٌ مسبقاً
           لا تُظهر لمستُه اللوحة — فيُرفع التركيزُ ويُعاد، فيقع «تركيزٌ جديد» بلمسة المستخدم وتظهر اللوحة. */
        onClick={e => {
          const tag = (e.target as HTMLElement).tagName;
          if (tag === "BUTTON" || tag === "INPUT" || (e.target as HTMLElement).closest("button")) return;
          if (mode !== "login") { focusFirst(mode); return; }
          const el = pwRef.current && username.trim() ? pwRef.current : userRef.current;
          if (!el) return;
          if (document.activeElement === el) el.blur();
          el.focus();
        }}
      >
        <div className="landing-sheet-head">
          <h2 id="landing-sheet-title">{mode === "login" ? "تسجيل الدخول" : "إنشاء حساب"}</h2>
          <button type="button" className="landing-close" onClick={closePanel} aria-label="إغلاق">
            <X size={18} />
          </button>
        </div>

        {mode === "login" ? (
          <div className="landing-fields" key="login">
            <label className="landing-field">
              <span>اسم المستخدم</span>
              <input ref={userRef} className="input" type="text" name="username" dir="ltr" autoComplete="username"
                     autoCapitalize="none" autoCorrect="off" spellCheck={false} enterKeyHint="next" tabIndex={tab}
                     value={username} onChange={edit(setUsername)} />
            </label>
            <label className="landing-field">
              <span>كلمة المرور</span>
              <input ref={pwRef} className="input" type="password" name="password" dir="ltr" autoComplete="current-password"
                     enterKeyHint="go" tabIndex={tab} value={password} onChange={edit(setPassword)} />
            </label>
          </div>
        ) : (
          <div className="landing-fields" key="signup">
            <label className="landing-field">
              <span>اسم المستخدم</span>
              <input ref={nuRef} className="input" type="text" name="new-username" dir="ltr" autoComplete="username"
                     autoCapitalize="none" autoCorrect="off" spellCheck={false} enterKeyHint="next" tabIndex={tab}
                     value={nu} onChange={edit(setNu)} />
            </label>
            <label className="landing-field">
              <span>كلمة المرور — 8 أحرفٍ على الأقلّ</span>
              <input ref={npRef} className="input" type="password" name="new-password" dir="ltr" autoComplete="new-password"
                     enterKeyHint="next" tabIndex={tab} value={np} onChange={edit(setNp)} />
            </label>
            <label className="landing-field">
              <span>الاسمُ الظاهر (اختياريّ)</span>
              <input className="input" type="text" name="display-name" autoComplete="nickname" enterKeyHint="go"
                     tabIndex={tab} value={nd} onChange={edit(setNd)} />
            </label>
            {/* فخٌّ للآليّين: خارجَ الشاشة ولا يُركَّز — الإنسانُ لا يراه فلا يملؤه */}
            <input className="landing-trap" type="text" name="website" tabIndex={-1} autoComplete="off" aria-hidden="true"
                   value={trap} onChange={e => setTrap(e.target.value)} />
          </div>
        )}

        {/* الزرُّ لا يبهت قبل الملء (تباينُه يبقى): لمستُه بحقلٍ ناقصٍ تركّز ذلك الحقل — والتعطيلُ أثناء التحقّق وحده */}
        <button className="btn-primary w-full justify-center landing-go" tabIndex={tab} disabled={busy}>
          {busy ? "جارٍ التحقّق…" : mode === "login" ? "دخول" : "أنشئ الحساب"}
        </button>
        <p className="landing-error" role="alert" data-show={failed ? "1" : "0"}>
          {failed ? errorText(failure, mode) : " "}
        </p>
        {(mode === "signup" || signupOpen) && (
          <button type="button" className="landing-switch" tabIndex={tab}
                  onClick={() => switchMode(mode === "login" ? "signup" : "login")}>
            {mode === "login" ? "ليس لديك حساب؟ أنشئ حساباً" : "لديك حساب؟ سجّل الدخول"}
          </button>
        )}
      </form>
    </div>
  );
}
