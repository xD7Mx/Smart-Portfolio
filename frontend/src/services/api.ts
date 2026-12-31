import axios from "axios";
import type { APIResponse } from "../types";
import { useAuthStore, getToken, getViewToken, endView } from "../store/authStore";
import { getActivePortfolioId, getWealthUnified } from "../store/portfolioStore";

const BASE_URL = import.meta.env.VITE_API_URL || "/api/v1";

// Back-compat alias — the auth store (reactive, drives the UI) is now the
// source of truth; this just exposes the same read/write for non-React code.
export const authToken = {
  get: getToken,
  set: (t: string) => useAuthStore.getState().login(t),
  clear: () => useAuthStore.getState().logout(),
};

/* مُعرِّف جهازٍ ثابت يُولَّد مرّة ويبقى في هذا المتصفّح.
   سببه: بدونه كان كل دخولٍ من نفس الجوّال يفتح صفّاً جديداً في «الجلسات
   النشطة» — عشرة صفوف «آيفون · Safari» لجهازٍ واحد، وعشرة توكنات حيّة.
   وسم الجهاز من User-Agent لا يكفي للتمييز: جهازان متطابقان خلف نفس
   الشبكة يتشابهان تماماً. هذا رقمٌ عشوائي لا يحمل أي معلومة عنك. */
const DEVICE_KEY = "sp_device_id";
function deviceId(): string {
  try {
    let v = localStorage.getItem(DEVICE_KEY);
    if (!v) {
      v = (crypto?.randomUUID?.() || Math.random().toString(36).slice(2) + Date.now().toString(36));
      localStorage.setItem(DEVICE_KEY, v);
    }
    return v;
  } catch { return ""; }
}

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
});

// ── Interceptors ─────────────────────────────────────────────
api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  const did = deviceId();
  if (did) config.headers["X-Device-Id"] = did;
  // المحفظة النشطة — تُعزَل بياناتها في الخادم عبر هذه الترويسة.
  const pid = getActivePortfolioId();
  // ‏D613: نداءٌ يطلب محفظةً بعينها (مختبرُ الأبحاث) لا تغلبه المحفظةُ النشطة ولا التوحيد
  const explicit = !!config.headers["X-Portfolio-Id"];
  if (pid && !explicit) config.headers["X-Portfolio-Id"] = pid;
  // توحيد الثروة: قراءة مُجمَّعة عبر كل المحافظ (الإدخال يبقى للمحفظة النشطة).
  if (getWealthUnified() && !explicit) config.headers["X-Portfolio-Aggregate"] = "1";
  // للرفع بـFormData (استعادة النسخة الاحتياطية): نزيل Content-Type الافتراضي
  // (application/json) كي يضبطه المتصفح تلقائياً إلى multipart مع الـboundary
  // الصحيح — بدونه لا يستطيع الخادم قراءة الملف وتفشل الاستعادة.
  if (typeof FormData !== "undefined" && config.data instanceof FormData) {
    delete (config.headers as any)["Content-Type"];
    delete (config.headers as any)["content-type"];
  }
  return config;
});

// Some upstream sources (news, external market data) occasionally contain
// Eastern Arabic-Indic digits (٠-٩) or Extended Arabic-Indic (۰-۹) inside
// text fields — the site's own numbers are always formatted with explicit
// Latin-digit locales, but we don't control third-party text content, so we
// normalize every string in every response here, once, at the source.
const EASTERN_DIGITS_TEST = /[٠-٩۰-۹]/;
const EASTERN_DIGITS_ALL = /[٠-٩۰-۹]/g;
const toLatinDigits = (s: string) =>
  s.replace(EASTERN_DIGITS_ALL, (d) => {
    const code = d.charCodeAt(0);
    const base = code >= 0x06f0 ? 0x06f0 : 0x0660;
    return String(code - base);
  });
const normalizeDigits = (data: any): any => {
  if (typeof data === "string") return EASTERN_DIGITS_TEST.test(data) ? toLatinDigits(data) : data;
  if (Array.isArray(data)) return data.map(normalizeDigits);
  if (data && typeof data === "object") {
    for (const k of Object.keys(data)) data[k] = normalizeDigits(data[k]);
    return data;
  }
  return data;
};

api.interceptors.response.use(
  (res) => {
    if (res.data) res.data = normalizeDigits(res.data);
    return res;
  },
  (err) => {
    console.error("API Error:", err?.response?.data?.message || err.message);
    if (err?.response?.status === 401) {
      // ‏D879: انتهى عرضُ حسابٍ آخر — يعود المالكُ إلى لوحته، ولا تُمسّ جلستُه هو
      if (getViewToken()) { endView(); window.location.assign("/settings?section=accounts"); return Promise.reject(err); }
      useAuthStore.getState().logout();
    }
    return Promise.reject(err);
  }
);

// ── Auth ──────────────────────────────────────────────────────
export const authApi = {
  // ‏D878: اسمُ المستخدم وكلمةُ المرور — والمشروعُ خاصّ: لا نقطةَ تسجيلٍ جديد
  login: (username: string, password: string) => api.post<APIResponse>("/auth/login", { username, password }),
  me: () => api.get<APIResponse>("/auth/me"),
  // ‏D879: التسجيلُ المفتوح (بحدٍّ يضبطه المالك) ولوحةُ الحسابات
  signupStatus: () => api.get<APIResponse>("/auth/signup-status"),
  signup: (p: { email: string; password: string; display_name?: string; website?: string }) =>
    api.post<APIResponse>("/auth/signup", p),
  accounts: () => api.get<APIResponse>("/auth/accounts"),
  accountsConfig: (p: { signup_open?: boolean; max_members?: number }) => api.post<APIResponse>("/auth/accounts/config", p),
  accountCreate: (p: { username: string; password: string; display_name?: string }) => api.post<APIResponse>("/auth/accounts", p),
  accountPassword: (id: number, new_password: string) => api.post<APIResponse>(`/auth/accounts/${id}/password`, { new_password }),
  accountActive: (id: number, active: boolean) => api.post<APIResponse>(`/auth/accounts/${id}/active`, { active }),
  accountDelete: (id: number, confirm: string) => api.delete<APIResponse>(`/auth/accounts/${id}`, { params: { confirm } }),
  accountView: (id: number) => api.post<APIResponse>(`/auth/accounts/${id}/view`),
  // ‏D892: البريدُ — الاستعادةُ برابطٍ إليه، وتأكيدُه، ورابطُ المالك لعضوٍ بلا بريدٍ مؤكَّد
  forgot: (username: string) => api.post<APIResponse>("/auth/forgot", { username }),
  resetCheck: (token: string) => api.get<APIResponse>("/auth/reset/check", { params: { token } }),
  reset: (p: { token: string; new_password: string }) => api.post<APIResponse>("/auth/reset", p),
  verifyEmail: (token: string) => api.post<APIResponse>("/auth/verify-email", { token }),
  setEmail: (email: string, current_password: string) => api.post<APIResponse>("/auth/email", { email, current_password }),
  resendVerification: () => api.post<APIResponse>("/auth/email/resend"),
  accountResetLink: (id: number) => api.post<APIResponse>(`/auth/accounts/${id}/reset-link`),
  // ‏D880: محافظُ المالك التي تُنسخ، ونسخُ واحدةٍ إلى حساب
  accountSourcePortfolios: () => api.get<APIResponse>("/auth/accounts/source-portfolios"),
  accountCopy: (id: number, p: { portfolio_id: number; name?: string }) =>
    api.post<APIResponse>(`/auth/accounts/${id}/copy`, p, { timeout: 120000 }),
  logout: () => api.post<APIResponse>("/auth/logout"),
  changePassword: (current_password: string, new_password: string) =>
    api.post<APIResponse>("/auth/change-password", { current_password, new_password }),
  revokeAll: () => api.post<APIResponse>("/auth/revoke-all"),
  sessions: () => api.get<APIResponse>("/auth/sessions"),
  revokeSession: (jti: string) => api.post<APIResponse>(`/auth/sessions/${jti}/revoke`),
  revokeOthers: () => api.post<APIResponse>("/auth/sessions/revoke-others"),
};

// ── Portfolio ─────────────────────────────────────────────────
export const portfolioApi = {
  get:        () => api.get<APIResponse>("/holdings"),
  summary:    () => api.get<APIResponse>("/portfolio/summary"),
  health:     () => api.get<APIResponse>("/portfolio/health"),
  roi:        () => api.get<APIResponse>("/portfolio/roi"),
  income:     () => api.get<APIResponse>("/portfolio/income"),
  statistics: () => api.get<APIResponse>("/portfolio/statistics"),
  metrics:    () => api.get<APIResponse>("/portfolio/metrics"),
  performance: () => api.get<APIResponse>("/portfolio/performance"),
  integrity:   () => api.get<APIResponse>("/portfolio/integrity"),
  history:    (days = 365) => api.get<APIResponse>(`/portfolio/history?days=${days}`),
  snapshot:   () => api.post<APIResponse>("/portfolio/snapshot"),
  governance: () => api.get<APIResponse>("/portfolio/governance"),
  governanceMarket: () => api.get<APIResponse>("/portfolio/governance-market"),
  sectorMap: () => api.get<APIResponse>("/portfolio/sector-map"),
  governanceV2: (symbol: string) => api.get<APIResponse>(`/portfolio/governance-v2/${symbol}`),
};

// ── Companies ─────────────────────────────────────────────────
export const companiesApi = {
  list:   ()          => api.get<APIResponse>("/companies"),
  get:    (id: number) => api.get<APIResponse>(`/companies/${id}`),
  add:    (data: any) => api.post<APIResponse>("/companies", data),
  update: (id: number, data: any) => api.put<APIResponse>(`/companies/${id}`, data),
  remove: (id: number) => api.delete<APIResponse>(`/companies/${id}`),
  syncSharia: () => api.post<APIResponse>("/companies/sync-sharia"),
  resolveSharia: (id: number) => api.post<APIResponse>(`/companies/${id}/resolve-sharia`),
  directory: () => api.get<APIResponse>("/companies/directory"),
  // نبذة النشاط والإدارة التنفيذية — من Yahoo حصراً
  profile: (id: number) => api.get<APIResponse>(`/companies/${id}/profile`),
  // النبذةُ نفسُها لورقةٍ لا تملك صفّاً في المحفظة (D209).
  profileBySymbol: (symbol: string) =>
    api.get<APIResponse>(`/companies/by-symbol/${symbol.replace(".SR", "")}/profile`),
  saveProfile: (id: number, data: { description?: string | null }) =>
    api.put<APIResponse>(`/companies/${id}/profile`, data),
};

// ── Holdings ──────────────────────────────────────────────────
export const holdingsApi = {
  production: (companyId: number) => api.get<APIResponse>(`/holdings/${companyId}/production`),
  list: () => api.get<APIResponse>("/holdings"),
  listFor: (pid: number | string) => api.get<APIResponse>("/holdings", { headers: { "X-Portfolio-Id": String(pid) } }),
  closed: () => api.get<APIResponse>("/holdings/closed"),
  reconcile: (data: { items: { company_id: number; quantity: number }[]; cash?: number }) =>
    api.post<APIResponse>("/holdings/reconcile", data),
  get:  (companyId: number) => api.get<APIResponse>(`/holdings/${companyId}`),
  // ترتيب العرض الذي يختاره المالك — مصدرٌ واحد تتبعه كل البطاقات.
  setOrder: (order: number[]) => api.put<APIResponse>("/holdings/order", { order }),
  update: (companyId: number, data: { quantity?: number; average_cost?: number }) =>
    api.patch<APIResponse>(`/holdings/${companyId}`, data),
};

// ── Transactions ──────────────────────────────────────────────
export const transactionsApi = {
  /* الترشيح بالشركة على الخادم: الحدّ كان ١٠٠ للمحفظة كلّها ثم تُرشّح
     الواجهة، فتختفي عمليات الشركة القديمة بلا أثر متى تجاوز المجموع المئة. */
  list:   (companyId?: number, limit = 500) =>
    api.get<APIResponse>("/transactions" + (companyId ? `?company_id=${companyId}&limit=${limit}` : `?limit=${limit}`)),
  // ‏D958 (‏F-14): مفتاحُ عدم التكرار — واحدٌ لكلّ عمليةٍ يُدخلها المالك، يُعاد مع كلّ إعادةٍ لها فلا تُسجَّل مرّتين
  add:    (data: any, key?: string) => api.post<APIResponse>("/transactions", data, key ? { headers: { "Idempotency-Key": key } } : undefined),
  // ‏D730: معاينةُ تقسيم الشراء بين إعادة الاستثمار والسيولة — الدالّةُ نفسُها التي تحسب عند الحفظ
  // ‏D789: وللسهم الأمريكيّ سعرُ صرف العملية — السعرُ بالدولار والتمويلُ بالريال
  fundingPreview: (p: { company_id: number; quantity: number; price: number; transaction_date?: string; fx_rate?: number }) =>
    api.get<APIResponse>("/transactions/funding-preview", { params: p }),
  get:    (id: number) => api.get<APIResponse>(`/transactions/${id}`),
  // السببُ يُقيَّد في سجلّ التدقيق (D481)
  remove: (id: number, reason?: string) => api.delete<APIResponse>(`/transactions/${id}`, { params: reason ? { reason } : {} }),
  audit:  (companyId?: number) => api.get<APIResponse>("/transactions/audit", { params: companyId != null ? { company_id: companyId } : {} }),
  // مراجعة الأوسمة: كشف ما يستحيل حسابياً، وإزالته بقرار المالك وحده.
  tagAudit: () => api.get<APIResponse>("/transactions/tag-audit"),
  untag:  (ids: number[]) => api.post<APIResponse>("/transactions/untag", { ids }),
  // D614: تجزئاتٌ لم تُطبَّق — اقتراحٌ يطبّقه المالكُ بزرّ
  pendingSplits: () => api.get<APIResponse>("/transactions/pending-splits"),
  dismissSplit: (key: string) => api.post<APIResponse>("/transactions/pending-splits/dismiss", { key }),
  // تحرير كامل للعملية عدا نوعها. الخادم يعكس أثر النقد القديم ويطبّق الجديد،
  // ويعيد بناء الحيازة من إعادة تشغيل السجل — فلا يفسد رصيدٌ ولا كمية.
  patch:  (id: number, data: {
    quantity?: number; price?: number; fees?: number; amount?: number;
    executed_at?: string; notes?: string;
    funding_source?: string; set_funding_source?: boolean;
    version?: string | null;              // ‏D958 (‏F-53): بصمةُ العملية كما قُرئت — تغيّرت من جهازٍ آخر ⇒ ‎409‎
  }) => api.patch<APIResponse>(`/transactions/${id}`, data),
};

// ── Installments ──────────────────────────────────────────────
export const installmentsApi = {
  list:    ()                          => api.get<APIResponse>("/installments"),
  add:     (data: any)                 => api.post<APIResponse>("/installments", data),
  update:  (id: number, status: string) => api.patch<APIResponse>(`/installments/${id}?status=${status}`),
  nearest: ()                          => api.get<APIResponse>("/installments/nearest"),
};

// ── Cash ──────────────────────────────────────────────────────
export const cashApi = {
  get:     () => api.get<APIResponse>("/cash"),
  balance: () => api.get<APIResponse>("/cash"),
  history: (limit = 30) => api.get<APIResponse>(`/cash/history?limit=${limit}`),
  deposit: (data: any) => api.post<APIResponse>("/cash/deposit", data),
  withdraw:(data: any) => api.post<APIResponse>("/cash/withdraw", data),
  removeLedger: (id: number) => api.delete<APIResponse>(`/cash/ledger/${id}`),
  // كشف حساب بصيغة البنك (D484)
  statement: (from?: string, to?: string) => api.get<APIResponse>("/cash/statement", { params: { ...(from ? { date_from: from } : {}), ...(to ? { date_to: to } : {}) } }),
};

// ── Dividends ─────────────────────────────────────────────────
export const dividendsApi = {
  list:   () => api.get<APIResponse>("/dividends"),
  add:    (data: any) => api.post<APIResponse>("/dividends", data),
  update: (id: number, data: { dividend_per_share?: number; shares_at_time?: number; payment_date?: string }) =>
    api.patch<APIResponse>(`/dividends/${id}`, data),
  remove: (id: number) => api.delete<APIResponse>(`/dividends/${id}`),
};

// ── Bonus Shares ──────────────────────────────────────────────
export const bonusApi = {
  list: () => api.get<APIResponse>("/bonus"),
  add:  (data: any) => api.post<APIResponse>("/bonus", data),
};

// ── Goals ─────────────────────────────────────────────────────
export const goalsApi = {
  list:     () => api.get<APIResponse>("/goals"),
  add:      (data: any) => api.post<APIResponse>("/goals", data),
  update:   (id: number, currentValue: number, name?: string) => api.patch<APIResponse>(`/goals/${id}`, null, { params: { current_value: currentValue, goal_name: name } }),
  remove:   (id: number) => api.delete<APIResponse>(`/goals/${id}`),
  progress: () => api.get<APIResponse>("/goals/progress"),
  builtin:  () => api.get<APIResponse>("/goals/builtin"),
  builtinConfig: () => api.get<APIResponse>("/goals/builtin-config"),
  saveBuiltinConfig: (data: any) => api.post<APIResponse>("/goals/builtin-config", data),
  incomeHistory: () => api.get<APIResponse>("/goals/income-history"),
  incomeTimeline: () => api.get<APIResponse>("/goals/income-timeline"),
};

// ── Market ────────────────────────────────────────────────────
/** ‏D1107: دفاترُ صقر — ‏us الحسابُ المربوط بـIBKR · ‏lab محفظةُ التجارب (محاكاةٌ بلا وسيط) · ‏sa السعوديّ · ‏own محفظةُ صقر متى بدأ الحسابُ الأساسيُّ دفترَه (‏D1133) */
export type SaqrBook = "us" | "sa" | "lab" | "own";
export const marketApi = {
  directory: () => api.get<APIResponse>("/market/directory"),
  // رسومُ الشارت محفوظةٌ على الخادم لكلّ شركة (D496)
  drawings: (symbol: string) => api.get<APIResponse>(`/market/drawings/${encodeURIComponent(symbol)}`),
  saveDrawings: (symbol: string, items: any[]) => api.put<APIResponse>(`/market/drawings/${encodeURIComponent(symbol)}`, { items }),
  // ‏D995: تنبيهاتُ السعر على الرسم وإشعارُ الجوال
  alerts: (symbol?: string) => api.get<APIResponse>("/alerts", { params: symbol ? { symbol } : {} }),
  addAlert: (p: { symbol: string; price: number; label?: string; note?: string; ha?: string; va?: string; color?: string }) => api.post<APIResponse>("/alerts", p),
  patchAlert: (id: string, p: { price?: number; label?: string; note?: string; status?: string; ha?: string; va?: string; color?: string }) =>
    api.patch<APIResponse>(`/alerts/${id}`, p),
  delAlert: (id: string) => api.delete<APIResponse>(`/alerts/${id}`),
  alertPrefs: (p: { push?: boolean; email?: boolean; color?: string }) => api.put<APIResponse>("/alerts/prefs", p),
  alertPopups: () => api.get<APIResponse>("/alerts/popups"),
  pushSubscribe: (subscription: any) => api.post<APIResponse>("/alerts/push/subscribe", { subscription }),
  pushTest: () => api.post<APIResponse>("/alerts/push/test", {}),
  overview: () => api.get<APIResponse>("/market/overview"),
  movers:   () => api.get<APIResponse>("/market/movers"),
  news:     (lang: string = "ar") => api.get<APIResponse>(`/market/news?lang=${lang}`),
  /* ‏D843: لسانُ الأخبار — أحدثُ العناوين بلا ملخّصاتها، لا الأرشيفُ كلُّه في كلّ صفحة */
  newsTicker: () => api.get<APIResponse>("/market/news", { params: { lang: "ar", limit: 80, lite: true } }),
  portfolioNews: () => api.get<APIResponse>("/market/news", { params: { portfolio_only: true } }),
  resolveNewsUrl: (u: string) => api.get<APIResponse>("/market/news/resolve", { params: { u } }),
  eventDetail: (id: string) => api.get<APIResponse>(`/market/event-detail/${id}`),
  announcementText: (p: { symbol: string; title: string; date: string; u: string; name: string }) =>
    api.get<APIResponse>("/market/announcement-text", { params: p }),
  argaamIds: () => api.get<APIResponse>("/market/argaam-ids"),
  summary:  () => api.get<APIResponse>("/market/summary"),
  economicNews: () => api.get<APIResponse>("/market/economic-news"),
  feedstock: () => api.get<APIResponse>("/market/feedstock"),
  events:   () => api.get<APIResponse>("/market/events"),
  eventsMarket: () => api.get<APIResponse>("/market/events-market"),
  forecasts: () => api.get<APIResponse>("/market/forecasts"),
  quarterReport: (s: string, asOf?: string, kind = "quarter") =>
    api.get<APIResponse>(`/market/quarter-report/${encodeURIComponent(s)}`, { params: { as_of: asOf, kind } }),
  quarterReports: (s: string) => api.get<APIResponse>(`/market/quarter-reports/${encodeURIComponent(s)}`),
  tasiStars: (off?: string) => api.get<APIResponse>("/market/tasi-stars", { params: off ? { off } : {} }),
  // ‏D745: قسمُ الأبحاث
  /* ‏D788: ‏pf — «none» بلا محفظة · «all» المحافظُ مجتمعةً · رقمُ محفظة (وبلا قيمةٍ المحفظةُ النشطة) */
  researchDesk: (day?: string | null, pf?: string | null) => api.get<APIResponse>("/market/research-desk", { params: { ...(day ? { day } : {}), ...(pf ? { pf } : {}) } }),
  researchPaper: (day: string | null, part: "market" | "portfolio" | "all", pf?: string | null) =>
    api.get<APIResponse>("/market/research-desk/paper", { params: { ...(day ? { day } : {}), part, ...(pf ? { pf } : {}) } }),
  researchPdf: (day: string | null, pf?: string | null) =>
    api.get<Blob>("/market/research-desk/pdf", { params: { ...(day ? { day } : {}), ...(pf ? { pf } : {}) }, responseType: "blob", timeout: 120000 }),
  /* ‏D830: رابطُ عرض الملفّ في قارئ المتصفّح (موقَّعٌ قصيرُ العمر) — العرضُ ليس تنزيلاً فلا يحذّر كروم */
  researchPdfLink: (day: string | null, pf?: string | null) =>
    api.get<APIResponse>("/market/research-desk/pdf-link", { params: { ...(day ? { day } : {}), ...(pf ? { pf } : {}) } }),
  apiUrl: (path: string) => `${BASE_URL}${path}`,
  researchRun: () => api.post<APIResponse>("/market/research-desk/run"),
  symbolSearch: (q: string) => api.get<APIResponse>("/market/symbol-search", { params: { q } }),
  // ‏D789: ريالٌ لكلّ دولار ومصدرُه مسمّى (حيّ · آخرُ سعرٍ مقروء · السعرُ الرسميّ المثبَّت)
  fx: () => api.get<APIResponse>("/market/fx"),
  saudiDirectory: () => api.get<APIResponse>("/market/saudi-directory"),
  /* ‏D761 السعرُ الحيُّ وحالةُ السوق (مفتوح · قبل الافتتاح · بعد الإغلاق · مغلق · عطلة) */
  live: (symbol: string) => api.get<APIResponse>(`/market/live/${encodeURIComponent(symbol)}`),
  liveBoard: (symbols: string[]) => api.get<APIResponse>("/market/live-board", { params: { symbols: symbols.join(",") } }),   // ‏D1197
  sessions: () => api.get<APIResponse>("/market/sessions"),
  optionAdvice: (p: { symbol: string; budget?: number; expiry?: number; contract?: string; side?: string; min_dte?: number }) =>
    api.get<APIResponse>("/market/options-advice", { params: p, timeout: 120000 }),
  /* ‏D782: الأحداثُ للسوقين — والسعوديُّ بقراءته هو وأحداثِ الشركة المفتوحة */
  econEvents: (market: "us" | "sa" = "us", symbol?: string, name?: string) =>
    api.get<APIResponse>("/market/econ-events", { params: { market, ...(symbol ? { symbol } : {}), ...(name ? { name } : {}) }, timeout: 60000 }),
  /* ‏D782: «تحليلُ الرسم» — لقطةُ الرسم (صورتُه وأرقامُه) لكلّ شاشة */
  chartRead: (snap: { symbol: string; name?: string; market: "us" | "sa"; frames: Record<string, any>[] }) =>
    api.post<APIResponse>("/market/chart-read", snap, { timeout: 120000 }),
  /* ‏D759 مُنتقي عقود الخيارات طويلة الأجل بميزانية العقد */
  optionPicks: (budget: number) => api.get<APIResponse>("/market/options-picks", { params: { budget } }),
  optionPicksRun: (budget: number) => api.post<APIResponse>("/market/options-picks/run", { budget }),
  /* ‏D763: صقر — وكيلُ التداول الآليّ ومحفظتُه المستقلّة */
  saqr: (market: SaqrBook = "us") => api.get<APIResponse>("/market/saqr", { params: { market } }),
  // ‏D935: صقرُ الحساب السعوديّ — دفترُه وحده، يتبع صقرَ المالك
  saqrMine: () => api.get<APIResponse>("/market/saqr-mine"),
  saqrMineStart: (capital?: number) => api.post<APIResponse>("/market/saqr-mine/start", capital != null ? { capital } : {}),
  saqrMineStop: () => api.post<APIResponse>("/market/saqr-mine/stop", {}),
  saqrMineCapital: (amount: number) => api.post<APIResponse>("/market/saqr-mine/capital", { amount }),
  saqrRun: (market: SaqrBook = "us") => api.post<APIResponse>("/market/saqr/run", { market }),
  saqrSettings: (upd: Record<string, any>, market: SaqrBook = "us") => api.post<APIResponse>("/market/saqr/settings", { ...upd, market }),
  saqrToggle: (on: boolean, market: SaqrBook = "us") => api.post<APIResponse>("/market/saqr/toggle", { on, market }),
  saqrCapital: (amount: number, market: SaqrBook = "us") => api.post<APIResponse>("/market/saqr/capital", { amount, confirm: true, market }),
  saqrBrokerReconnect: () => api.post<APIResponse>("/market/saqr/broker/reconnect", {}),   // ‏D1091: إعادةُ البوّابة بطلب المالك
  saqrBrokerLink: (on: boolean) => api.post<APIResponse>("/market/saqr/broker/link", { on }),   // ‏D1122: فكُّ الربط وإعادتُه بأمر المالك
  /* ‏D1106: كشوفُ الحساب — إصدارُها من دفتر المحفظة، ورابطُ عرضها موقَّعٌ قصيرُ العمر */
  saqrStatements: (market: SaqrBook = "us") => api.get<APIResponse>("/market/saqr/statements", { params: { market } }),
  saqrStatementIssue: (market: SaqrBook, body: { from?: string; to?: string; name?: string }) => api.post<APIResponse>("/market/saqr/statements", body, { params: { market }, timeout: 120000 }),
  saqrStatementLink: (no: string) => api.get<APIResponse>("/market/saqr/statements/link", { params: { no } }),
  saqrBroker: () => api.get<APIResponse>("/market/saqr/broker"),   // ‏D1066: حسابُ المالك التجريبيّ في IBKR — قراءةٌ فقط
  saqrOpen: (contract: string, qty: number, price?: number | null, market: SaqrBook = "us", managed = false) =>
    api.post<APIResponse>("/market/saqr/open", { contract, qty, price: price ?? null, market, managed }, { timeout: 60000 }),
  saqrClose: (id: string, price?: number | null, market: SaqrBook = "us") =>
    api.post<APIResponse>(`/market/saqr/close/${encodeURIComponent(id)}`, { price: price ?? null, market }, { timeout: 60000 }),
  /* ‏D780: «أغلق بسعرٍ محدَّد» — أمرُ بيعٍ محدَّدٌ للمركز كلِّه (وnull يلغيه) */
  saqrCloseLimit: (id: string, limit: number | null, market: SaqrBook = "us") =>
    api.post<APIResponse>(`/market/saqr/close-limit/${encodeURIComponent(id)}`, { limit, market }, { timeout: 60000 }),
  /* ‏D771: قائمةُ صقر وأوامرُ المالك (شراءٌ بسعره، وجنيُ الربح ووقفُ الخسارة، وأوامرٌ معلّقة) */
  saqrList: () => api.get<APIResponse>("/market/saqr/list"),
  saqrListRun: () => api.post<APIResponse>("/market/saqr/list/run", {}),
  /* ‏D784: فرصُ صقر من مسح الرسم اليوميّ للسوق كلِّه — والتنفيذُ للمالك */
  saqrOpps: (market: "us" | "sa") => api.get<APIResponse>("/market/saqr/opportunities", { params: { market } }),
  saqrOppsRun: (market: "us" | "sa") => api.post<APIResponse>("/market/saqr/opportunities/run", { market }),
  /* ‏D1014: الصفقاتُ غير الاعتيادية — الذروةُ والمحقَّقُ بقاعدةٍ معلنة */
  /* ‏D1018: خطّةُ ما قبل الافتتاح الأمريكيّ */
  saqrPresession: () => api.get<APIResponse>("/market/saqr/presession"),
  saqrAlerts: (full?: boolean) => api.get<APIResponse>("/market/saqr/alerts", full ? { params: { full: true } } : undefined),   // ‏D1114 · ‏D1250: كلُّها متى فُتحت القائمة
  saqrUnusual: (limit = 200) => api.get<APIResponse>("/market/saqr/unusual", { params: { limit } }),
  /* ‏D778: طلبُ العقد وعرضُه الآن — رأسُ تذكرة الأمر */
  saqrQuote: (contract: string) => api.get<APIResponse>(`/market/saqr/quote/${encodeURIComponent(contract)}`),
  /* ‏D777: تذكرةُ الشراء كإنتراكتف بروكرز — النوعُ والمدّةُ والأوامرُ المرفقة */
  saqrOrder: (p: { contract: string; qty: number; limit?: number | null; tp_pct?: number | null; sl_pct?: number | null; otype?: "mkt" | "lmt" | "stp" | "stp_lmt";
    stop?: number | null; tif?: "day" | "gtc"; tp_px?: number | null; sl_px?: number | null; trail_pct?: number | null }, market: Exclude<SaqrBook, "sa"> = "us") =>
    api.post<APIResponse>("/market/saqr/order", { ...p, market }, { timeout: 60000 }),
  saqrOrderCancel: (id: string, market: Exclude<SaqrBook, "sa"> = "us") => api.post<APIResponse>(`/market/saqr/order/${encodeURIComponent(id)}/cancel`, { market }),
  saqrSetOrders: (pid: string, p: { tp_pct?: number | null; sl_pct?: number | null; tp_px?: number | null; sl_px?: number | null; trail_pct?: number | null },
    market: SaqrBook = "us") =>
    api.post<APIResponse>(`/market/saqr/orders/${encodeURIComponent(pid)}`, { ...p, market }, { timeout: 60000 }),
  optionChain: (symbol: string, date?: number | null) =>
    api.get<APIResponse>(`/market/options/${encodeURIComponent(symbol)}`, { params: date ? { date } : {} }),
  officialNames: () => api.get<APIResponse>("/market/official-names"),
  companyEvents: (symbol: string, name?: string) => api.get<APIResponse>(`/market/events/${symbol}`, { params: name ? { name } : undefined }),
  results:  () => api.get<APIResponse>("/market/results"),
  company:  (symbol: string) => api.get<APIResponse>(`/market/company/${symbol}`),
  // عمقُ السوق: مستوًى واحدٌ من لقطة «تداول» (D272).
  depth:    (symbol: string) => api.get<APIResponse>(`/market/depth/${symbol}`),
  // الصفقاتُ الخاصة — كلُّ السوق أو لشركةٍ (D288).
  specialDeals: (days = 30, symbol?: string) => api.get<APIResponse>(
    `/market/special-deals?days=${days}` + (symbol ? `&symbol=${symbol}` : "")),
  history:  (symbol: string, range = "3mo") => api.get<APIResponse>(`/market/history/${encodeURIComponent(symbol)}?range=${range}`),
  bars:     (symbol: string, tf = "1wk") => api.get<APIResponse>(`/market/history/${encodeURIComponent(symbol)}?tf=${tf}`),
  fairValueModels: (symbol: string) => api.get<APIResponse>(`/market/fair-value-models/${encodeURIComponent(symbol)}`),
  materialEvents: (symbol: string) => api.get<APIResponse>(`/market/material-events/${encodeURIComponent(symbol)}`),
  corpEvents: (symbol: string) => api.get<APIResponse>(`/market/corp-events/${encodeURIComponent(symbol)}`),
  health: (symbol: string) => api.get<APIResponse>(`/market/health/${encodeURIComponent(symbol)}`),
  frames:   (symbol: string) => api.get<APIResponse>(`/market/frames/${encodeURIComponent(symbol)}`),
  recommendations: (symbol: string) => api.get<APIResponse>(`/market/recommendations/${symbol}`),
  financials: (symbol: string, period: "annual" | "quarterly" = "annual") =>
    api.get<APIResponse>(`/market/financials/${symbol}?period=${period}`),
  ownership:  (symbol: string) => api.get<APIResponse>(`/market/ownership/${symbol}`),
  dividends:  (symbol: string) => api.get<APIResponse>(`/market/dividends/${symbol}`),
  sectors:  () => api.get<APIResponse>("/market/sectors"),
  screener:   () => api.get<APIResponse>("/market/screener"),
  // حاسبةُ الاكتتاب — مضاعفاتُ القطاعات، والتقييمُ بالمحرّك نفسِه (D231).
  ipoSectors: () => api.get<APIResponse>("/market/ipo-sectors"),
  ipoValue: (p: { sector: string; net_profit: number; equity: number; shares: number; offer_price?: number }) =>
    api.get<APIResponse>("/market/ipo-value", { params: p }),
  watchlist:  (groupId?: number | string) => api.get<APIResponse>("/market/watchlist", { params: groupId ? { group_id: groupId } : undefined }),
  watchAdd:   (symbol: string, name?: string, groupId?: number | string) => api.post<APIResponse>("/market/watchlist", { symbol, name, group_id: groupId }),
  watchRemove: (symbol: string, groupId?: number | string) => api.delete<APIResponse>(`/market/watchlist/${symbol}`, { params: groupId ? { group_id: groupId } : undefined }),
  watchMembership: (symbol: string) => api.get<APIResponse>("/market/watchlist/membership", { params: { symbol } }),
  watchOrder: (symbols: string[], groupId?: number | string) => api.put<APIResponse>("/market/watchlist/order", { symbols, group_id: groupId }),
  watchGroups: () => api.get<APIResponse>("/market/watchlist/groups"),
  watchGroupCreate: (body: { name: string; color?: string }) => api.post<APIResponse>("/market/watchlist/groups", body),
  watchGroupUpdate: (id: number | string, body: { name?: string; color?: string }) => api.patch<APIResponse>(`/market/watchlist/groups/${id}`, body),
  watchGroupRemove: (id: number | string) => api.delete<APIResponse>(`/market/watchlist/groups/${id}`),
  /* ‏D783: ترتيبُ القوائم نفسِها بيد المالك */
  watchGroupsOrder: (ids: number[]) => api.put<APIResponse>("/market/watchlist/groups/order", { ids }),
};

// ── Portfolios (تعدّد المحافظ) ────────────────────────────────
export const portfoliosApi = {
  list:   () => api.get<APIResponse>("/portfolios"),
  create: (body: { name: string; color?: string; include_in_aggregate?: boolean }) =>
    api.post<APIResponse>("/portfolios", body),
  update: (id: number | string, body: { name?: string; color?: string; include_in_aggregate?: boolean }) =>
    api.patch<APIResponse>(`/portfolios/${id}`, body),
  setDefault: (id: number | string) => api.post<APIResponse>(`/portfolios/${id}/set-default`),
  remove: (id: number | string) => api.delete<APIResponse>(`/portfolios/${id}`),
};

// ── AI ────────────────────────────────────────────────────────
export const aiApi = {
  status:      () => api.get<APIResponse>("/ai/status"),
  /* سؤال المساعد قد يمرّ بالنموذج التوليدي، وهو أبطأ من أي نداءٍ آخر في
     التطبيق. مهلة الثلاثين ثانية العامة كانت تقطع الاتصال والخادم ما زال
     يعمل، فتظهر «تعذّر الاتصال بالخادم» والخادم بخير. ميزانية الخادم
     للنموذج عشرون ثانية، وهذه ستّون — هامشٌ يكفي ولا يترك المستخدم معلّقاً. */
  chat:        (message: string, history: any[] = []) =>
    api.post<APIResponse>("/ai/chat", { message, history }, { timeout: 60000 }),
  run:         () => api.post<APIResponse>("/ai/run"),
  report:      () => api.get<APIResponse>("/ai/report"),
  evaluation:  () => api.get<APIResponse>("/ai/evaluation"),
  opportunities:() => api.get<APIResponse>("/ai/opportunities"),
  risk:        () => api.get<APIResponse>("/ai/risk"),
  fullReport:  () => api.get<APIResponse>("/ai/full-report"),
  portfolioInsight: () => api.get<APIResponse>("/ai/portfolio-insight"),
  askAutopilot: (question: string, history: { role: string; text: string }[]) =>
    api.post<APIResponse>("/ai/portfolio-autopilot/ask", { question, history }, { timeout: 180000 }),
  portfolioAutopilot: () => api.get<APIResponse>("/ai/portfolio-autopilot", { timeout: 180000 }),
  autopilotPlan: (years: number) => api.get<APIResponse>("/ai/portfolio-autopilot/plan", { params: { years } }),
  robo: () => api.get<APIResponse>("/ai/robo"),
  roboRefresh: () => api.post<APIResponse>("/ai/robo/refresh", {}, { timeout: 180000 }),
  roboDecide: (id: string, decision: "approve" | "reject") => api.post<APIResponse>(`/ai/robo/orders/${encodeURIComponent(id)}/${decision}`),
  roboPause: (paused: boolean) => api.post<APIResponse>("/ai/robo/pause", { paused }),
  stockOpinion: (symbol: string, name?: string) => api.get<APIResponse>(`/ai/stock-opinion/${symbol}`, { params: name ? { name } : undefined }),
};

// ── Notifications ─────────────────────────────────────────────
export const notificationsApi = {
  list:      () => api.get<APIResponse>("/notifications"),
  read:      (id: number) => api.patch<APIResponse>(`/notifications/${id}/read`),
  delete:    (id: number) => api.delete<APIResponse>(`/notifications/${id}`),
  readAll:   () => api.patch<APIResponse>("/notifications/read-all"),
  deleteRead:() => api.delete<APIResponse>("/notifications/read"),
  deleteAll: () => api.delete<APIResponse>("/notifications"),
};

// ── Reports ───────────────────────────────────────────────────
export const reportsApi = {
  list:     () => api.get<APIResponse>("/reports"),
  generate: (type: string) => api.post<APIResponse>(`/reports/generate?report_type=${type}`),
  get:      (id: number) => api.get<APIResponse>(`/reports/${id}`),
  remove:   (id: number) => api.delete<APIResponse>(`/reports/${id}`),
};

// ── Library (المكتبة) ─────────────────────────────────────────
// ملف الـPDF محميّ بالتوكن، فلا يصلح تمريره مباشرةً في <iframe>/<a>؛ نجلبه
// blob عبر axios (يضيف الـAuthorization) ونصنع Object URL للمعاينة/التحميل.
export const libraryApi = {
  list:    () => api.get<APIResponse>("/library"),
  insight: (id: number, slot = 0) => api.get<APIResponse>(`/library/${id}/insight?slot=${slot}`),
  reader:  (id: number) => api.get<APIResponse>(`/library/${id}/reader`),
  fileBlob: (id: number, download = false) =>
    api.get(`/library/${id}/file${download ? "?download=true" : ""}`, { responseType: "blob" }),
  coverBlob: (id: number, ver = 0) => api.get(`/library/${id}/cover?v=${ver}`, { responseType: "blob" }),
  pageImage: (id: number, n: number, scale = 2) =>
    api.get(`/library/${id}/page/${n}?scale=${scale}`, { responseType: "blob" }),
  setCover: (id: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<APIResponse>(`/library/${id}/cover`, form, { timeout: 60000 });
  },
  upload:  (file: File, title: string, author: string, onProgress?: (pct: number) => void) => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    form.append("author", author);
    // مهلة واسعة: الكتب المصوّرة تمرّ بـOCR عربي عند الرفع (مرّة واحدة) وقد يطول.
    return api.post<APIResponse>("/library/upload", form, {
      timeout: 600000,
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100));
      },
    });
  },
  remove:  (id: number) => api.delete<APIResponse>(`/library/${id}`),
  reorder: (ids: number[]) => api.post<APIResponse>("/library/reorder", { ids }),
};

// ── Settings ──────────────────────────────────────────────────
// ‏D791: ويدجت الآيفون — رمزٌ يُنشئه المالك (يُعرض مرّة) ويُلغيه، والسكربتُ يقرأ /widget/summary به
export const widgetApi = {
  status: () => api.get<APIResponse>("/widget/token"),
  create: () => api.post<APIResponse>("/widget/token"),
  revoke: () => api.delete<APIResponse>("/widget/token"),
};

export const settingsApi = {
  get:       () => api.get<APIResponse>("/settings"),
  ai:        () => api.get<APIResponse>("/settings/ai"),
  telegram:  () => api.get<APIResponse>("/settings/telegram"),
  telegramTest: () => api.post<APIResponse>("/settings/telegram/test"),
  providers: () => api.get<APIResponse>("/settings/providers"),
  system:    () => api.get<APIResponse>("/settings/system"),
  integrations: (refresh = false) => api.get<APIResponse>("/settings/integrations" + (refresh ? "?refresh=true" : "")),
  refreshPortfolioData: () => api.post<APIResponse>("/settings/refresh-portfolio-data"),
  serverTime: () => api.get<APIResponse>("/settings/server-time"),
  projectStart: () => api.get<APIResponse>("/settings/project-start"),
  saveProjectStart: (start_date: string | null) =>
    api.post<APIResponse>("/settings/project-start", { start_date }),
  getLayout: () => api.get<APIResponse>("/settings/layout"),
  saveLayout: (payload: { pageOrder: string[]; hiddenPages: string[]; startPage: string; layouts?: any; activeLayout?: string }) =>
    api.post<APIResponse>("/settings/layout", payload),
};

// ── Health ────────────────────────────────────────────────────
export const healthApi = {
  check: () => api.get<APIResponse>("/health"),
};

export default api;

// ── Notes (Market / Portfolio notebooks) ─────────────────────
export const notesApi = {
  list:   (scope?: string) => api.get<APIResponse>("/notes" + (scope ? `?scope=${scope}` : "")),
  add:    (data: { scope: string; content: string; company_id?: number }) => api.post<APIResponse>("/notes", data),
  remove: (id: number) => api.delete<APIResponse>(`/notes/${id}`),
};

// ── Allocation / Rebalance ───────────────────────────────────
export const allocationApi = {
  get:        () => api.get<APIResponse>("/allocation"),
  setTargets: (items: { company_id: number; target_weight: number }[]) => api.put<APIResponse>("/allocation/targets", { items }),
  rebalance:  () => api.get<APIResponse>("/allocation/rebalance"),
  profitLiquidation: () => api.get<APIResponse>("/allocation/profit-liquidation"),
  setLiquidationThreshold: (threshold_pct: number) =>
    api.put<APIResponse>("/allocation/liquidation-threshold", { threshold_pct }),
  setCompanyThreshold: (company_id: number, threshold_pct: number | null) =>
    api.put<APIResponse>("/allocation/liquidation-threshold",
      threshold_pct == null ? { company_id, inherit: true } : { company_id, threshold_pct }),
};

// ── Backup ────────────────────────────────────────────────────
// ── Profile ───────────────────────────────────────────────────
export const profileApi = {
  get:    () => api.get<APIResponse>("/settings/profile"),
  save:   (name: string) => api.post<APIResponse>("/settings/profile", { name }),
  avatarUrl: (ver = 0) => `${BASE_URL}/settings/avatar?v=${ver}`,
  uploadAvatar: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<APIResponse>("/settings/avatar", form, { timeout: 60000 });
  },
  removeAvatar: () => api.delete<APIResponse>("/settings/avatar"),
};

export const backupApi = {
  list:     () => api.get<APIResponse>("/backups"),
  // النسخة تُضمّن ملفات الكتب (قد تبلغ مئات الميجابايت) — مهلة طويلة بدل الـ30ث
  // الافتراضية، وإلا انقطع التنزيل/الرفع الكبير قبل اكتماله (كان سبب «لا يعمل»).
  download: () => api.get("/backups/download", { responseType: "blob", timeout: 600000 }),
  restore:  (file: File) => {
    const form = new FormData();
    form.append("file", file);
    // لا نضبط Content-Type يدوياً: ضبطه "multipart/form-data" بلا boundary
    // يمنع الخادم من تحليل الملف فتفشل الاستعادة. المتصفح يضبطه تلقائياً مع
    // الـboundary الصحيح عند تمرير FormData.
    return api.post<APIResponse>("/backups/restore", form, { timeout: 600000 });
  },
  factoryReset: () => api.post<APIResponse>("/backups/factory-reset", { confirm: "فورمات" }),
};

/* إدارة السيولة — خطّة الدفعات. القراءة تُعيد الحساب من الخادم (مصدر واحد)،
   والحفظ صريح لا تلقائي: الخطّة تُعدَّل عشرات المرّات في الجلسة. */
export const liquidityApi = {
  get:  () => api.get<APIResponse>("/liquidity"),
  save: (items: any[], tranche_value?: number) =>
    api.put<APIResponse>("/liquidity", { items, tranche_value }),
};

/** ‏D958: مفتاحٌ جديدٌ لعمليةٍ جديدة — يبقى هو نفسُه لكلّ إعادة حفظٍ لها حتى تنجح */
export const newTxKey = (): string =>
  "tx-" + (typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID()
    : Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 12));
