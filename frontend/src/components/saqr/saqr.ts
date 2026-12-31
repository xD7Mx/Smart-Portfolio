/* ══ صقر — حالُه المشترك بين «المحفظة» و«صقر» ══ (‏D763 بأمر المالك 2026-11-18)
   نداءٌ واحدٌ لحاله كلِّه (‏/market/saqr) يقرؤه التبويبان، ويتجدّد كلَّ خمس عشرة ثانيةً والصفحةُ ظاهرة — وكلَّ ثلاثٍ والدورةُ تعمل. */
import { createContext, useContext, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { marketApi, type SaqrBook } from "../../services/api";

export type Market = "us" | "sa";
/* ‏D1107 (المالك 2026-12-22: «سندخل بالحساب الأساسيّ… وبإمكانك عمل التجارب على محفظة صقر العادية»): الأمريكيُّ دفتران —
   ‏us الحسابُ المربوط بـIBKR، و‏lab محفظةُ التجارب: محاكاةٌ بأسعار السوق بلا وسيط، تُعرض متى وُجدت وحدها.
   ‏D1133 (المالك 2026-12-23: «محفظةُ صقر هي مختلفةٌ عن حساب الوسيط، لا تدمجها»): ومتى بدأ الحسابُ الأساسيُّ دفترَه (‏us) فمحفظةُ صقر ‏own بسجلّها كلِّه */
export type Book = SaqrBook;
export type UsBook = Exclude<Book, "sa">;
/** الدفترُ المعروضُ في لوحة الأمريكيّ: ما تحتها من أوامر المالك يذهب إليه لا إلى غيره */
export const BookCtx = createContext<UsBook>("us");
export function useUsBook(): UsBook { return useContext(BookCtx); }
export function useBook(market: Market): Book { const b = useUsBook(); return market === "us" ? b : market; }
export type SPos = { id: string; kind?: "option" | "stock"; name?: string | null; contract: string; symbol: string; type: "call" | "put" | "stock";
  strike: number | null; expiry: string | null; qty: number;
  entry_px: number; cost: number; opened: string; stop: number; peak: number; bid: number | null; ask: number | null; S: number | null; S0: number | null;
  target: number | null; target_label?: string | null; delta?: number | null; iv?: number | null; why: string[]; tech?: string | null; src: "saqr" | "manual"; auto: boolean;
  value: number; pl: number; pl_pct: number | null; alert?: string; marked?: string; managed?: boolean;
  owner?: boolean; tp_pct?: number | null; sl_pct?: number | null; take_x?: number | null;
  tp_px?: number | null; sl_px?: number | null; trail_pct?: number | null; close_px?: number | null; trend?: boolean; fwd?: boolean; vol?: boolean;
  hi52?: boolean; hi52_pk?: number; hi52_hi?: number; held_n?: number; gap?: boolean; gap_pct?: number;   // ‏D1077: مسارُ الفجوة   // ‏D1060: مسارُ القمّة السنوية (السعوديّ)
  /* ‏D1098: مسارُ الارتداد — المؤشّرُ الذي أشار، وحالُ سوقه، والدفعةُ التي بلغها */
  replay?: boolean;                                                 // ‏D1120: صفقةٌ على تاريخ السوق
  dip?: boolean; mode?: "calm" | "panic"; idx?: string; n?: number;
  safe?: { stop: number | null; lock: number | null; aim: number | null } | null;   // ‏D1261: ما تبيعه عنده إدارةُ المخاطر
  day?: string; lock?: number | null; kept?: { px: number; pl: number } | null; cut?: number | null; aim?: number | null; arm?: number | null; legs?: [number, number][] | null;
  held?: { stop: number | null; take: number | null; eod: boolean } | null; own?: { take: number | null; stop: number | null; trail: number | null } | null; selling?: boolean;   // ‏D1267: أوامرُ الخروج القائمةُ لدى الوسيط · وما وضعه المالكُ عليها · وبيعٌ أُرسل
                                // ‏D1232: صفقةُ المضاربة اليومية بمعرّفها في دفترها، وسعرُ ما حُفظ من ربحها
  /* ‏D1105: النطاقُ اليوميّ — حدّاه بدرجات XSP، وما يربحه أو يخسره بالدولار، ووقتُ حسمه */
  rng?: boolean; sides?: { right: "C" | "P"; k: number; px: number; w?: number }[]; win?: number; loss?: number; close?: string };
/* ‏D1098: ما ينتظره مسارُ الارتداد اليوم — جملتُه من الخادم، ووقتُ قراره بتوقيت الرياض */
/* ‏D1104: وقراءةُ كلّ مؤشّرٍ بنقطة شرائه، وما فعله قرارُ اليوم، وأمرُه في المزاد، ومستوياتُ الجلسة القادمة متى أُغلق السوق */
export type DipIdx = { px: number | null; avg?: number; gap?: number; up?: boolean; rsi?: number; rsi_y?: number; prev?: number; buy_at?: number; fund?: string; fund_px?: number | null };
export type DipMeta = { date?: string; at?: string; next_at?: string; err?: string | null; why?: string; done?: boolean;
  do?: "open" | "add" | "sell" | "gain" | "hold" | "none" | "small" | "blocked" | "owner" | "missed";
  idx?: Record<string, DipIdx>; next?: { from: string; date: string; at: string; idx: Record<string, DipIdx> } | null;
  order?: { side: "BUY" | "SELL"; qty: number; fund: string; lmt: number } | null };
/* ‏D1105: ما ينتظره النطاقُ اليوميّ — إغلاقُ S&P 500 ومستوى شرائه، وما فعله قرارُ الليلة، وأمرُه، ومستوى الجلسة القادمة */
export type RngMeta = { date?: string; at?: string; err?: string | null; why?: string; done?: boolean;
  do?: "none" | "busy" | "small" | "tired" | "holiday" | "blocked" | "failed" | "order" | "open" | "missed"; px?: number; line?: number; avg?: number; top?: number; vol?: number;
  next?: { from: string; date: string; skip?: boolean; at: string; px: number; line: number; avg: number; top: number; weak?: number | null } | null;
  st?: number | null; weak?: number | null;   // ‏D1219: قوّةُ السوق وما تُشترى الليلةُ دونه
  last?: { date: string; px: number; in: boolean; pl: number; name: string } | null;
  order?: { qty: number; name: string; exp: string; cost: number } | null };
/* ‏D1232 (المالك 2026-12-30: «بدل كلمة راصد العقود ضع جملة جهة السوق… 10 شراء 27 بيع»، و«عند عدم الاتفاق يذكر محايد أو أيام العرضية أو الركود»):
   كلمةُ السوق الآن وما قرأه الخادمُ منها — ‏up من ‏n شركةٍ فوق افتتاحها، وميزانُ قراءات الصندوقين (‎−5…+5‎) */
export type MktSide = { at: string; today: boolean; word: "call" | "put" | "flat" | "range" | "mixed"; since: string | null; up: number; n: number; spy: number; qqq: number };
export const SIDE_AR: Record<MktSide["word"], string> = { call: "شراء", put: "بيع", flat: "ركود", range: "عرضي", mixed: "محايد" };
/* حالُ المضاربة اليومية: أمرُ اليوم متى أُرسل، أو سببُ الامتناع، ووقتُ شرائها */
export type Daily = { why: string | null; from: string; to: string; buy?: string | null;   // ‏D1258: ‏buy وقتُ الشراء بسعر الوسيط المتأخّر متى ثبتت الجهة
  row: { contract: string; symbol: string; type: "call" | "put"; strike: number; expiry: string; ask: number; qty?: number; state: string; err?: string | null } | null;
  risk?: { amount: number; size: number; loss: number; loss_pct: number; gain: number | null; gain_pct: number | null; keep: number | null; legs?: [number, number][] | null; auto: Record<string, number> } };   // ‏D1236
/** ‏D1233: العقودُ بمعدودها وجهتها — «عقد شراء» · «عقدي شراء» · «3 عقود شراء» (‏up للمرفوع: «عقدا شراء») */
export const lotsAr = (n: number, type: "call" | "put", up?: boolean): [string, string] => { const s = SIDE_AR[type]; return n > 2 ? [String(n), `عقود ${s}`] : ["", `${n === 2 ? (up ? "عقدا" : "عقدي") : "عقد"} ${s}`]; };
export const dailyRuns = (s: SaqrState) => !!s.daily && !!s.settings?.fwd && s.acct !== "live" && !s.replay;
/** ‏D1261 (المالك 2026-12-31: «تعمل بشكل عام لحماية رأس المال للمحفظة بغض النظر عن المسار نفسه»): ألِهذه المحفظة إدارةُ مخاطر، وأمفعّلةٌ هي */
export const hasGuard = (s: SaqrState) => !!s.daily?.risk && s.acct !== "live" && !s.replay;
export const guardOn = (s: SaqrState) => hasGuard(s) && s.settings?.guard !== false;
export const nyDay = (d = new Date()) => d.toLocaleDateString("en-CA", { timeZone: "America/New_York" });
/* ‏D1104: سلّمُ الأهداف (المالك 2026-12-22: «تبدأ من ‎+30٪ وبلا حدودٍ للنسبة العليا») — ما بُلغ من درجاته وما يليه */
export type SAim = { name: string; amount: number; marks: number[] };        // ‏D1237
export type SGoals = { aims?: SAim[] };
/* ‏D1104: عائدُ كلّ أسبوعٍ من عمر المحفظة كما يحسبه الخادم (بلا أثر الإيداع والسحب) */
export type SWeek = { from: string; to: string; pct: number | null; pl: number; now?: boolean };
/* ‏D1026: بطاقةُ ترشيحٍ من قاعدة الاتّجاه — دُخلت أو كانت فوق حدّ الصفقة */
export type TrendPick = { symbol: string; strike: number; expiry: string; dte: number | null; ask: number; price: number; qty: number; cost: number;
  state: "bought" | "over"; id?: string };
export type TrendMeta = { at: string; regime: "up" | "down" | "mixed" | null; bought: number; skipped: Record<string, string>; why?: string;
  picks?: TrendPick[]; per_trade?: number; small?: number };
export type SOrder = { id: string; contract: string; symbol: string; name?: string | null; type: "call" | "put"; strike: number; expiry: string; qty: number;
  limit: number | null; tp_pct: number | null; sl_pct: number | null; created: string; note?: string;
  otype?: "mkt" | "lmt" | "stp" | "stp_lmt"; stop?: number | null; tif?: "day" | "gtc"; tp_px?: number | null; sl_px?: number | null; trail_pct?: number | null;
  triggered?: string | null };
export type SListItem = { contract: string; symbol: string; name?: string | null; type: "call" | "put"; strike: number; expiry: string; dte: number;
  ask: number; bid: number | null; cost: number; px_src: string; spread_pct: number; breakeven: number; need_pct: number; target: number; target_label: string;
  gain_target: number; pop: number; p_touch: number; delta: number; iv: number; oi: number; score: number; tp30: { price: number; pct: number | null };
  pros: string[]; cons: string[]; margin: number; grade: string; fund: number | null; trend: { state: string; strength: number; ret3m: number | null };
  news: { impact: string; event: string } | null; price: number | null; team: STeam };
/* ‏D776: فريقُ صقر — ستّةُ أعضاءٍ بسطرٍ لكلّ، ونسبةُ النجاح (بلوغُ +30٪ قبل الوقف)، وسجلُّه الفعليّ */
export type SMember = { role: string; v: "ok" | "warn" | "veto"; say: string };
export type STeam = { members: SMember[]; veto: boolean; warns: number; p30: number | null; verdict: string;
  odds: { p30: number; up_pct: number; dn_pct: number; decay_wk: number; days: number } | null };
export type STrack = { open: number; closed: number; wins: number; rate: number | null; marked: string | null; since: string | null };
export type SList = { at: string; for: string; label: string; budget: number; items: SListItem[]; scanned: number; universe: number;
  excluded: Record<string, number>; cheapest: number | null; snap: boolean; calls_only: boolean; more?: boolean; levels?: Record<string, number>;
  min_win?: number; wins?: Record<string, number>; stop?: number; tp?: number; track?: STrack };
export type SClosed = SPos & { exit_px: number; proceeds: number; closed: string; reason: string; reason_ar: string; note?: string;
  fee_in?: number | null; fee_out?: number | null; bk?: { state?: string; fill_px?: number | null } | null };
/* ‏D1104: الصفقةُ التي نفّذها حسابُ IBKR نفسُه (مسارُ الارتداد: عددُها وسعرُها وعمولتُها من تنفيذه) — وما سواها محسوبٌ بأسعار السوق */
export const byBroker = (c: SPos | SClosed) => (!!c.dip || !!c.rng || !!c.day) && (c as SClosed).bk?.fill_px != null;
export type SSignal = { at: string; sym: string; name?: string | null; side?: "call" | "put"; verdict: "chosen" | "accepted" | "refused"; why: string; contract?: string; score?: number };
export type SLog = { at: string; kind: "buy" | "sell" | "alert" | "manual" | "info" | "error"; text: string; sym?: string | null };
export type Regime = { verdict: string; state: string; close: number; sma50: number; sma200: number; ret3m: number; chg: number | null };
export type Geo = { level: "منخفض" | "متوسط" | "مرتفع"; why: string; sectors: string[]; brent: string; n: number; at: string };
export type Pulse = { at: string; adv: number; dec: number; unch: number; turnover: number; leaders: [string, number][]; laggards: [string, number][];
  results: { strong: number; neutral: number; weak: number; pending: number; unknown: number }; quarter: string; brent: { px: number; chg: number; chg5: number | null } | null };
export type SaqrSettings = { per_trade: number | null; max_positions: number | null; instruments: "both" | "options" | "stocks"; sides: "both" | "calls";
  opt_stop: number; stock_stop: number; take_x: number; mode: "attack" | "balanced"; day_target: number | null; auto?: boolean; fwd?: boolean; day?: boolean; trend?: boolean; vol?: boolean; hi52?: boolean; gap?: boolean; dip?: boolean; rng?: boolean; guard?: boolean; lots?: number | null; size?: number | null; cut?: number | null; trail?: number | null; aim?: number | null; legs?: number[] | null };
export type DayState = { date: string | null; pl: number | null; target: number | null; hit: string | null; new: number; progress: number | null };
export type BudgetAdvice = {
  per_trade: number | null; seats: number; equity: number; day_loss_cap: number; measured: string | null; fits_now: number; strong?: number; cheapest?: number;
  levels: { k: number; symbol: string; side?: string; grade?: string; cost: number; budget: number; per_trade: number }[];
  record: { n: number; mean: number; p25: number; p75: number; win: number } | null; record_need?: number; record_have?: number;
};

export type SaqrState = {
  /* ‏D1107: حسابُ الدفتر (الأساسيّ · التجريبيّ · محاكاة)، وهل لصقر محفظةُ تجارب، وسببُ توقّف الأوامر متى خالف الدفترُ الحسابَ المربوط */
  acct?: "live" | "paper" | "sim"; has_lab?: boolean; has_own?: boolean; stopped?: string | null;   // ‏D1133: ‏has_own — لمحفظة صقر ملفُّها، و‏us للحساب الأساسيّ
  market: Book; ccy: "USD" | "SAR"; day?: DayState | null; orders?: SOrder[]; regime?: Regime | null; geo?: Geo | null; pulse?: Pulse | null; settings?: Partial<SaqrSettings>;
  on: boolean; capital: number; goal: number; cash: number; equity: number; pl: number; pl_pct: number | null; progress: number | null;
  started: string; tier: { frac: number; seats: number }; positions: SPos[]; closed: SClosed[]; n_closed: number; wins: number; losses: number;
  record?: Partial<Record<"dip" | "rng" | "trend" | "fwd" | "gap" | "vol" | "hi52" | "flow" | "other", { n: number; wins: number; avg: number; since: string }>>;   // ‏D1055: سجلُّ المسار عبر كلّ محفظة — للقياس لا للعرض
  win_rate: number | null; realized: number; fees: number;
  today: { wins: number; losses: number; realized: number; new: number };
  exposure: { contracts: number; cost: number; value: number; ret: number | null };
  equity_curve: [string, number][]; signals: SSignal[]; log: SLog[]; gates: string[];
  scan?: { at: string; universe: number; movers: number; pool: number; deep: number; budget: number; tier: { frac: number; seats: number };
    full?: { fallback?: boolean; cboe?: number | null; market?: number; optionable?: number; passed?: number; excluded?: Record<string, number>; up?: number; down?: number } } | null;
  /* ‏D832: آخرُ بحثٍ آليٍّ في الأمريكيّ — كم توصيةً راجع، وكم فرصةً بموافقة صقر الكاملة، وحدُّ النجاح الواحد للسوقين */
  hunt?: { at: string; book: number | null; recs: number; opps: number; floor: number; budget: number } | null;
  session?: { state: string; label: string; detail: string; next: string | null; holiday?: string } | null;
  last_cycle: string | null; last_check: string | null;
  health: { news?: boolean; events?: boolean; quotes?: string | null };
  broker: { linked: boolean; name: string }; sleeves?: Sleeves | null;
  plans?: { plans: PlansView; fast: FastView; weekly?: GoalView | null; big?: BigView | null; buy?: BigView | null; firm?: FirmView | null; cvd: CvdView; flow_put: HuntView; hunt: HuntView } | null;   // ‏D1170: خططُ محفظة صقر بسعر السوق — قرارُ حساب الوسيط نفسُه في دفترها
  path_caps?: Record<string, { full: number; mode: "scale" | "gate"; wait?: boolean }>;   // ‏D1079: أفضلُ بدايةٍ لكلّ مسار · ‏D1133: ‏wait ينتظر امتحانَه
  runs: { started: string; ended: string; capital: number; equity: number; trades: number }[];
  running: { on: boolean; msg: string; at: string | null };
  rules: any;
  opps?: { at: string; universe: number; screened: number; read: number; found: number } | null;   // ‏D784: خلاصةُ آخر مسحٍ للرسم
  /* ‏D979: الميزانيةُ المناسبة — مقاسةٌ من كلفة دخول فرص اليوم القويّة، والعائدُ من سجلّ صقر وحدَه بعد ثلاثين صفقةً مغلقة */
  budget_advice?: BudgetAdvice | null;
  replay?: { from: string; to: string; n: number } | null;          // ‏D1120: محفظةُ التجارب على تاريخ السوق
  dip?: DipMeta | null;                                             // ‏D1098
  rng?: RngMeta | null;                                             // ‏D1105
  side?: MktSide | null; daily?: Daily | null;                      // ‏D1232
  goals?: SGoals | null;
  weeks?: SWeek[];                                                  // ‏D1104
  trend?: TrendMeta | null;
  hi52?: { at: string; date: string | null; why?: string; bought?: number; seats?: number; budget?: number; skipped?: Record<string, string>;
    signals?: { symbol: string; name?: string | null; price: number; hi: number; value: number; over: number }[] } | null;   // ‏D1060
  /* ‏D1032: زخمُ الحجم — آخرُ قراءةٍ في يومها وإشاراتُها */
  vol?: { at: string; date: string | null; regime?: string | null; vix?: number | null; why?: string; bought?: number; small?: number;
    signals?: { symbol: string; ratio: number; chg: number }[]; skipped?: Record<string, string> } | null;
  fwd?: { at: string; regime: string | null; want: "call" | "put" | null; open: number; today: number; bought: number; skipped: Record<string, number>; move?: number | null; why?: string } | null;
  gap?: { at: string; date: string | null; gaps?: Record<string, number | null>; bought?: number; skipped?: Record<string, string>; why?: string } | null;   // ‏D1077   // ‏D1030     // ‏D1025/‏D1026: آخرُ دورةٍ لقاعدة الاتّجاه وبطاقاتُها
};

const hidden = () => typeof document !== "undefined" && document.visibilityState === "hidden";

export function useSaqr(market: Book = "us") {
  return useQuery<SaqrState | null>({
    queryKey: ["saqr", market],
    queryFn: () => marketApi.saqr(market).then(r => r.data?.data ?? null),
    staleTime: 5_000, retry: 0,
    refetchInterval: q => (hidden() ? false : (q.state.data as SaqrState | null)?.running?.on ? 3_000 : 15_000),
  });
}

/* ‏D1066: حسابُ المالك التجريبيّ في IBKR كما أكّدته البوّابة — لا يُطلب إلا للمالك، ويُحدَّث كلَّ نصف دقيقة */
export type BkContract = { sym: string; sec: string; right: "P" | "C" | null; strike: number | null; expiry: string | null; mult: number | null; local: string | null };
export type BkPos = BkContract & { qty: number | null; avg: number | null; px: number | null; mv: number | null; upnl: number | null };
export type BkFill = BkContract & { t: string | null; side: string; qty: number | null; px: number | null; fee: number | null; ref: string | null };
/* ‏D1211: عقدُ مؤشّرٍ انتهى بإغلاق يومه — ما دفعه من أقصى ما يدفع بالدولار ونتيجتُه، و‏w عرضُ العقدين معاً (صفرٌ للعقد اليوميّ) */
export type BkEnd = BkContract & { qty: number; w: number | null; pay: number | null; of: number | null; pl: number | null };
export type BkOrder = BkContract & { side: string; qty: number | null; type: string; lmt: number | null; stop?: number | null; status: string; ref: string | null };
export type BkDone = BkContract & { side: string; qty: number | null; type: string; lmt: number | null; status: string; filled: number | null;
  avg: number | null; ref: string | null; t: string | null };   // ‏D1067: سجلُّ الأوامر
export type BkSnap = { account: string; paper: boolean; ccy: string | null; at: string;
  summary: Record<"NetLiquidation" | "TotalCashValue" | "BuyingPower" | "UnrealizedPnL" | "RealizedPnL", number | null>;
  pnl?: { daily: number | null; unreal: number | null; real: number | null };   // ‏D1067: كما تحسبه IBKR
  positions: BkPos[]; orders: BkOrder[]; fills: BkFill[]; ended?: BkEnd[]; history?: BkDone[] };
/* ‏D1071 · ‏D1072: حصّةُ صقر وحصصُ المختبر في حساب IBKR التجريبيّ — نتائجُها من تنفيذات IBKR */
export type SleeveAgg = { sent: number; filled: number; unfilled: number; closed: number; wins: number; pl: number; open: number; slip: number[] };
export type Sleeves = { on: boolean; paused: boolean; why: string | null; last_err: string | null; held?: string | null; main: SleeveAgg;
  labs: Record<string, SleeveAgg & { label: string; capital: number }>;
  drill?: { clean: number; need: number; done: boolean; why: string | null } | null;   // ‏D1100: امتحانُ التنفيذ قبل الحساب الأساسيّ
  drill_idx?: DrillIdx | null; hunt?: HuntView | null; flow_put?: HuntView | null; fast?: FastView | null; weekly?: GoalView | null; big?: BigView | null; buy?: BigView | null; firm?: FirmView | null; firm50?: FirmView | null; cvd?: CvdView | null; plans?: PlansView | null };   // ‏D1220: ‏firm50 لحساب الوسيط وحدَه
/* ‏D1130 · ‏D1158: امتحانُ العقد اليوميّ — عملياتُه المتتاليةُ النظيفة ولياليها، وآخرُ عقوده: درجتُه بنقاط المؤشّر، وثمنُه المحسوبُ والمنفَّذُ للدولار الواحد، وما دفعه.
   و‏cmp كلُّ ما حُسم منذ البداية: الربحُ لو نُفّذ كلُّ أمرٍ بالسعر المحسوب في مقابل الفعليّ، وما لم يُنفَّذ أو رُفض، والعمولات، وتوزيعُ انحراف الثمن بالدولار لكلّ أمر، وكلُّ ليلةٍ وحدها (‏D1159: أوامرُها متجاورةٌ فهي العيّنةُ المستقلّة)،
   و‏live كم أمراً قُرئ عرضُه وطلبُه لحظيَّين عند إرساله، و‏late كم وصلا متأخّرَين — والمتأخّرُ لا يُعدّ سعرَ لحظته */
export type DrillIdx = { clean: number; need: number; nights: number; need_nights: number; done: boolean; why: string | null;
  cmp: { sent: number; filled: number; refused: number; unfilled: number; settled: number; theory: number; actual: number; fee: number; live: number; late: number;
    dev: { mean: number; p50: number; p90: number } | null; by: { date: string; sent: number; filled: number; done: boolean; theory: number; actual: number; dev: number | null }[] } | null;
  rows: { k: number; date?: string; exp: string; state: string; est: number; px: number | null; paid: number | null; pl: number | null }[] };
/* ‏D1131: صيدُ العقود الرخيصة بالرادار — ما أُغلق وما ربح منه وبكم، وآخرُ العقود: ثمنُها وما بِيعت به للسهم الواحد */
export type HuntView = { n: number; wins: number; pl: number; off?: string | null;   // ‏D1175: يومَ أُوقف شراؤه
  rows: { date: string; sym: string; type: string; strike: number; expiry: string; state: string; px: number | null; out: number | null; end?: boolean; pl: number | null }[] };
/* ‏D1218: عقدُ الشركات — رصيدُه وعقودُه، و‏st قوّةُ السوق كما قُرئت آخرَ جلسةٍ (غائبةٌ متى لم تُقرأ)، و‏buy ما دونه يُشترى */
export type FirmView = HuntView & { value: number; start: number; st: number | null; buy: number; why: string | null };
/* ‏D1154: الخطّةُ السريعة — مالُ الدورة وهدفُها وجلساتُها الباقية، وآخرُ أوامرها (العقدان معاً، والثمنُ للعقدين الواحدين)، ونتائجُ ما قبلها */
export type FastView = { n: number; value: number; start: number; goal: number; days: number; left: number; on: boolean; why: string | null; done: number; won: number;
  past: { n: number; end: string; value: number | null; how: string }[];
  rows: { date: string; exp: string; k: number; w: number; qty: number; state: string; px: number | null; paid: number | null; pl: number | null; by?: string; kind?: "strong" | "dip" }[] };
/* ‏D1160: مسارُ CVD D7M — رصيدُ الأخضر من بدايته ونتائجُه، ونتيجةُ بوتات الأحمر وحدَها، وآخرُ أوامر اللونين (‏paid ما عاد من الأمر كلِّه بالدولار) */
export type CvdView = { n: number; start: number; value: number; green: { n: number; wins: number; pl: number }; red: { n: number; wins: number; pl: number }; why: string | null;
  past: { n: number; end: string; value: number | null; how: string }[];
  rows: { date: string; side: "green" | "red"; by?: string | null; k: number; state: string; px: number | null; qty: number; paid: number | null; pl: number | null }[] };
/* ‏D1169: الخططُ جنباً إلى جنب — رصيدُ كلٍّ من البداية نفسِها، وربحُه منذ أوّل دورة، و‏short ما لم يكفِه رصيدُه، و‏unknown ما لم تصل نتيجتُه */
/* ‏D1171: خطّةُ الأهداف — هدفُ الشهر يقود الشراء: من رصيد أوّله إلى ‎+8٪، ومتى بُلغ وقف الشراءُ حتى الشهر القادم */
export type GoalView = { n: number; value: number; start: number; goal: number; share: number; odds: [number, number]; on: boolean; why: string | null; rows: FastView["rows"]; past: FastView["past"];
  week: { base: number; aim: number; pct: number; left: number; hit: boolean }; weeks: { w: string; pct: number; hit: boolean; bought: boolean }[] };
/* ‏D1174: القاعدةُ الأكبر — ثلاثةُ أرباع الرصيد ليلةَ الإشارة؛ نموُّ الأسبوع ونموُّ الدورة، والأسابيعُ السابقةُ بيوم اثنينها */
export type BigView = { n: number; value: number; start: number; goal: number; share?: number; lead?: number; ladder?: [number, number][]; rate?: [number, number]; aim?: { value: number; left: number; was: number | null }; on: boolean; why: string | null; week: number; pct: number; weeks: { w: string; pct: number }[]; rows: FastView["rows"]; past: FastView["past"] };
export type PlansView = { start: number; goal: number; past?: PlansView["rows"];   // ‏D1232: ما في الأرشيف بنتيجته
  rows: { key: "own" | "goal" | "big" | "buy" | "firm" | "firm50" | "fast" | "green" | "red" | "flow" | "hunt"; value: number; pl: number; n: number; wins: number; open: number; cycle: number; hit: number; short: number; unknown: number; off?: boolean }[] };
export type BrokerView = { linked: boolean; connected: boolean; snapshot: BkSnap | null; stale: BkSnap | null; err: string | null;
  health: { readonly?: boolean; since?: string | null; live?: boolean; held?: string | null } };   // ‏D1101: ‏live حسابُه الأساسيّ
export function useBroker(enabled: boolean) {
  return useQuery<BrokerView | null>({
    queryKey: ["saqr-broker"], enabled,
    queryFn: () => marketApi.saqrBroker().then(r => r.data?.data ?? null),
    staleTime: 10_000, retry: 0, refetchInterval: () => (hidden() ? false : 30_000),
  });
}

/* ‏D764: السوقُ المختار يُحفظ ويتشاركه التبويبان */
const readMarket = (): Market => { try { return localStorage.getItem("sp_saqr_market") === "sa" ? "sa" : "us"; } catch { return "us"; } };
export function useSaqrMarket(): [Market, (m: Market) => void] {
  const [m, setM] = useState<Market>(readMarket);
  return [m, (v: Market) => { setM(v); try { localStorage.setItem("sp_saqr_market", v); } catch { /* */ } }];
}
/** ‏D1121 · ‏D1142: ما يعرضه المبدّل — محفظةُ صقر (‏us)، وحسابُ الوسيط بشاشته المستقلّة. ‏D1133: ومعها دفترُ الأساسيّ متى بدأ */
export type SaqrView = "us" | "broker";
/* ‏D1107: وأيُّ محافظ الأمريكيّ عُرضت آخرَ مرّة — تفضيلٌ للحساب (‏ACCOUNT_PREF_KEYS) */
export const BOOK_KEY = "sp_saqr_book";
const readBook = (): SaqrView => { try { const v = localStorage.getItem(BOOK_KEY); return v === "broker" ? v : "us"; } catch { return "us"; } };
export function useSaqrBook(): [SaqrView, (b: SaqrView) => void] {
  const [b, setB] = useState<SaqrView>(readBook);
  return [b, v => { setB(v); try { localStorage.setItem(BOOK_KEY, v); } catch { /* */ } }];
}

/** المبلغُ بعملة السوق: «$1,234.56» و«-$21.50» للأمريكيّ، و«1,234.56 ر.س» للسعوديّ */
export const money = (ccy: string | undefined) => (v: number | null | undefined, d = 2) =>
  ccy === "SAR" ? (v == null || !isFinite(v) ? "—" : v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) + " ر.س") : usd(v, d);
export const smoney = (ccy: string | undefined) => (v: number | null | undefined, d = 2) =>
  v == null ? "—" : (v > 0 ? "+" : "") + money(ccy)(v, d);

/** «$1,234.56» و«-$21.50» — الإشارةُ قبل الرمز */
export const usd = (v: number | null | undefined, d = 2) =>
  v == null || !isFinite(v) ? "—" : (v < 0 ? "-" : "") + "$" + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
export const susd = (v: number | null | undefined, d = 2) => (v == null ? "—" : (v > 0 ? "+" : "") + usd(v, d));
export const spct = (v: number | null | undefined, d = 1) => (v == null || !isFinite(v) ? "—" : (v > 0 ? "+" : "") + v.toFixed(d) + "%");
export const px = (v: number | null | undefined) => (v == null ? "—" : v.toFixed(2));
const RY: Intl.DateTimeFormatOptions = { timeZone: "Asia/Riyadh" };
export const hhmm = (iso?: string | null) => {
  if (!iso) return "—";
  try { return new Date(iso).toLocaleTimeString("en-GB", { ...RY, hour: "2-digit", minute: "2-digit" }); } catch { return "—"; }
};
export const dday = (iso?: string | null) => {
  if (!iso) return "—";
  try { return new Date(iso).toLocaleDateString("en-GB", { ...RY, day: "2-digit", month: "2-digit" }); } catch { return "—"; }
};
/** «19/11 17:42» بتوقيت الرياض — تاريخُ الصفقة ووقتُها (‏D768: «بعد إيقاف تلغرام ضع تاريخ الصفقة والوقت الذي بدأت فيه») */
export const stamp = (iso?: string | null) => (iso ? `${dday(iso)} ${hhmm(iso)}` : "—");
/** المدّة: «45 د» · «3 س 10 د» · «2 ي 4 س» — حتى الآن أو حتى الخروج؛ تُعرض من اليمين (‏<Dur>) لا في حاوية الأرقام اللاتينية */
export const held = (from?: string | null, to?: string | null) => {
  if (!from) return "—";
  const m = Math.round(((to ? new Date(to).getTime() : Date.now()) - new Date(from).getTime()) / 60000);
  if (!isFinite(m)) return "—";
  const v = Math.max(0, m), d = Math.floor(v / 1440), h = Math.floor((v % 1440) / 60), mm = v % 60;
  return d ? (h ? `${d} ي ${h} س` : `${d} ي`) : h ? (mm ? `${h} س ${mm} د` : `${h} س`) : `${mm} د`;
};
/* ‏D1098: عددُ الأسهم مع معدوده — «سهم واحد · سهمان · 3 أسهم · 16 سهماً» */
export const sharesOf = (n: number): [string, string] => (n === 1 ? ["", "سهم واحد"] : n === 2 ? ["", "سهمان"] : [`${n}`, n % 100 >= 3 && n % 100 <= 10 ? "أسهم" : "سهماً"]);
/* ‏D1104: مستوياتُ الشراء التي تُعرض الآن — مستوياتُ الجلسة القادمة متى حُسبت بعد الإغلاق، وإلا فقراءةُ اليوم */
/* والمسارُ الموقوفُ بلا مركزٍ لا يقرأ السوق — فلا تُعرض له قراءةٌ قديمة */
export const dipRuns = (s: SaqrState) => (!!s.on && !!s.settings?.dip) || s.positions.some(p => p.dip);
export function dipLevels(dm?: DipMeta | null): { idx: Record<string, DipIdx>; at?: string; day?: string; next: boolean } | null {
  const n = dm?.next;
  if (n?.idx && (!dm?.date || n.date > dm.date)) return { idx: n.idx, at: n.at, day: n.date, next: true };
  return dm?.idx ? { idx: dm.idx, at: dm.next_at, day: dm.date, next: false } : null;
}
/* ‏D1105: مستوى شراء النطاق — للجلسة القادمة متى حُسب بعد الإغلاق، وإلا فقراءةُ اليوم */
export const rngRuns = (s: SaqrState) => (!!s.on && !!s.settings?.rng) || s.positions.some(p => p.rng);
export function rngLevels(m?: RngMeta | null): { px: number | null; line: number; avg?: number; weak?: number | null; at?: string; day?: string; next: boolean; skip: boolean } | null {
  const n = m?.next, skip = !!n?.skip && (!m?.date || n.date >= m.date);   // ‏D1148: ليلةُ عطلةٍ طويلةٍ لا يُشترى فيها — فلا يُعرض لها سعرُ شراء
  if (n?.line && (!m?.date || n.date > m.date)) return { px: n.px, line: n.line, avg: n.avg, weak: n.weak, at: n.at, day: n.date, next: true, skip };
  return m?.line ? { px: m.px ?? null, line: m.line, avg: m.avg, weak: m.weak, day: m.date, next: false, skip } : null;
}
export const SPX = "S&P 500";
export const tone = (v: number | null | undefined) => (v == null || v === 0 ? "" : v > 0 ? "pos" : "neg");
