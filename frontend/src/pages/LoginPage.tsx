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
   الاسمُ والشعارُ وزرّان — ولوحةٌ تنزلق فوقها: دخولٌ أو إنشاءُ حساب.
   ‏D892 (المالك 2026-12-03: «خلِّ التسجيلَ بالإيميل، ولو يبغى يرجع كلمةَ السرّ توصله على الإيميل كما هو معمولٌ به في
   الأعراف»): التسجيلُ بالبريد (واسمُ المستخدم يُشتقّ منه)، والدخولُ بالبريد أو باسم المستخدم، و«نسيت كلمة المرور؟» يرسل
   رابطاً إلى البريد المؤكَّد — صالحاً ساعةً ولمرّةٍ واحدة. والردُّ واحدٌ لكلّ ما يُكتب: لا يُعرف منه بريدٌ مسجَّلٌ من غيره. */

const LAST_USER_KEY = "sp_last_user";
type Mode = "login" | "signup" | "forgot";
type Step = "ask" | "sent";
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;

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
  if ((mode === "signup" || mode === "forgot") && r?.data?.detail) return String(r.data.detail);
  return "تعذّر الاتّصال بالخادم — أعد المحاولة";
}

const TITLES: Record<Mode, string> = { login: "تسجيل الدخول", signup: "إنشاء حساب", forgot: "استعادة كلمة المرور" };

export default function LoginPage() {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<Mode>("login");
  const [step, setStep] = useState<Step>("ask");
  const [username, setUsername] = useState(readLastUser);
  const [password, setPassword] = useState("");
  const [nu, setNu] = useState(""); const [np, setNp] = useState(""); const [nd, setNd] = useState(""); const [trap, setTrap] = useState("");
  const [notice, setNotice] = useState<{ ok: boolean; text: string } | null>(null);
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
    mutationFn: () => authApi.signup({ email: nu.trim(), password: np, display_name: nd.trim() || undefined, website: trap })
      .then(r => r.data),
    onSuccess: (r) => { rememberUser(nu); enter(r.data.access_token); },
  });
  // ‏D892: الطلبُ يُجاب بالجملة نفسِها لكلّ ما يُكتب — فتنتقل اللوحةُ إلى «أُرسل» دائماً
  const forgot = useMutation({
    mutationFn: () => authApi.forgot(username.trim()).then(r => r.data),
    onSuccess: (r) => {
      setNotice({ ok: true, text: r?.message || "إن كان الحسابُ مسجَّلاً فسيصل رابطُ الاستعادة إلى بريده خلال دقائق — صالحٌ ساعةً واحدة." });
      setStep("sent");
    },
  });
  const current = mode === "login" ? mutation : mode === "signup" ? signup : forgot;
  const busy = mutation.isPending || signup.isPending || forgot.isPending;
  const failed = current.isError;
  const failure = current.error;

  /* سفاري الآيفون لا يُظهر لوحةَ المفاتيح لتركيزٍ خارج لمسة المستخدم (D478) — فاللوحةُ تُفتح وتُركَّز في اللمسة نفسِها:
     ‏flushSync يُظهرها قبل أن يعود المعالج، ثمّ يُركَّز الحقلُ الناقص (الاسمُ، أو كلمةُ المرور إن كان الاسمُ محفوظاً). */
  const focusFirst = (m: Mode) => {
    if (m === "login") {
      const el = pwRef.current && username.trim() ? pwRef.current : userRef.current;
      el?.focus({ preventScroll: true });
    } else if (m === "signup") {
      (nuRef.current && !nu.trim() ? nuRef.current : npRef.current)?.focus({ preventScroll: true });
    } else {
      userRef.current?.focus({ preventScroll: true });     // ‏D892: الاستعادةُ — البريدُ أو اسمُ المستخدم
    }
  };
  const resetAll = () => { mutation.reset(); signup.reset(); forgot.reset(); };
  const openPanel = (m: Mode = "login") => {
    setNotice(null);
    flushSync(() => { setMode(m); setStep("ask"); setOpen(true); });
    focusFirst(m);
  };
  const switchMode = (m: Mode) => {
    resetAll(); setNotice(null);
    flushSync(() => { setMode(m); setStep("ask"); });
    focusFirst(m);
  };

  const closePanel = () => {
    (document.activeElement as HTMLElement | null)?.blur?.();
    setOpen(false);
    resetAll();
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
    if (current.isError) current.reset();
    if (notice?.ok && mode === "login") setNotice(null);
  };
  const tab = open ? 0 : -1;
  const goLabel = busy
    ? (mode === "forgot" ? "جارٍ الإرسال…" : "جارٍ التحقّق…")
    : mode === "login" ? "دخول" : mode === "signup" ? "أنشئ الحساب" : "أرسل رابط الاستعادة";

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
          } else if (mode === "signup") {
            if (!EMAIL_RE.test(nu.trim())) { nuRef.current?.focus(); return; }
            if (np.length < 8) { npRef.current?.focus(); return; }
            signup.mutate();
          } else if (step === "ask") {
            if (!username.trim()) { userRef.current?.focus(); return; }
            forgot.mutate();
          } else {
            switchMode("login");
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
          <h2 id="landing-sheet-title">{TITLES[mode]}</h2>
          <button type="button" className="landing-close" onClick={closePanel} aria-label="إغلاق">
            <X size={18} />
          </button>
        </div>

        {mode === "login" ? (
          <div className="landing-fields" key="login">
            {notice?.ok && <p className="landing-note" data-tone="ok" role="status">{notice.text}</p>}
            <label className="landing-field">
              <span>البريد الإلكتروني أو اسم المستخدم</span>
              <input ref={userRef} className="input" type="text" name="username" dir="ltr" autoComplete="username"
                     inputMode="email" autoCapitalize="none" autoCorrect="off" spellCheck={false} enterKeyHint="next" tabIndex={tab}
                     value={username} onChange={edit(setUsername)} />
            </label>
            <label className="landing-field">
              <span>كلمة المرور</span>
              <input ref={pwRef} className="input" type="password" name="password" dir="ltr" autoComplete="current-password"
                     enterKeyHint="go" tabIndex={tab} value={password} onChange={edit(setPassword)} />
            </label>
            <button type="button" className="landing-forgot" tabIndex={tab} onClick={() => switchMode("forgot")}>
              نسيت كلمة المرور؟
            </button>
          </div>
        ) : mode === "signup" ? (
          <div className="landing-fields" key="signup">
            <label className="landing-field">
              <span>البريد الإلكتروني</span>
              <input ref={nuRef} className="input" type="email" name="new-email" dir="ltr" autoComplete="email"
                     inputMode="email" autoCapitalize="none" autoCorrect="off" spellCheck={false} enterKeyHint="next" tabIndex={tab}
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
        ) : step === "ask" ? (
          <div className="landing-fields" key="forgot-ask">
            <label className="landing-field">
              <span>البريد الإلكتروني أو اسم المستخدم</span>
              <input ref={userRef} className="input" type="text" name="username" dir="ltr" autoComplete="username"
                     inputMode="email" autoCapitalize="none" autoCorrect="off" spellCheck={false} enterKeyHint="send" tabIndex={tab}
                     value={username} onChange={edit(setUsername)} />
            </label>
          </div>
        ) : (
          <div className="landing-fields" key="forgot-sent">
            {notice && <p className="landing-note" data-tone="ok" role="status">{notice.text}</p>}
          </div>
        )}

        {/* الزرُّ لا يبهت قبل الملء (تباينُه يبقى): لمستُه بحقلٍ ناقصٍ تركّز ذلك الحقل — والتعطيلُ أثناء التحقّق وحده */}
        <button className="btn-primary w-full justify-center landing-go" tabIndex={tab} disabled={busy}>
          {mode === "forgot" && step === "sent" ? "العودة إلى تسجيل الدخول" : goLabel}
        </button>
        <p className="landing-error" role="alert" data-show={failed ? "1" : "0"}>
          {failed ? errorText(failure, mode) : " "}
        </p>
        {mode === "forgot" ? (step === "ask" && (
          <button type="button" className="landing-switch" tabIndex={tab} onClick={() => switchMode("login")}>
            العودة إلى تسجيل الدخول
          </button>
        )) : (mode === "signup" || signupOpen) && (
          <button type="button" className="landing-switch" tabIndex={tab}
                  onClick={() => switchMode(mode === "login" ? "signup" : "login")}>
            {mode === "login" ? "ليس لديك حساب؟ أنشئ حساباً" : "لديك حساب؟ سجّل الدخول"}
          </button>
        )}
      </form>
    </div>
  );
}
