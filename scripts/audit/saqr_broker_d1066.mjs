// ─────────────────────────────────────────────────────────────────────────────
// D1066 (المالك 2026-12-16): «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
// بطاقةُ «حساب IBKR التجريبي» — قراءةٌ فقط — و‏D1068 (المالك: «تبويبٌ جديدٌ بين المحفظة والسجل باسم الوسيط… الأبسطُ والأكثرُ اعتمادية»): في تبويبها وحده:
//   ١ بلا ربطٍ لا بطاقة، وفي السعوديّ لا بطاقة
//   ٢ متّصلٌ: الحالُ «متّصل» و«قراءةٌ فقط»، وصافي السيولة والنقد كما أكّدتها IBKR، والغائبُ «غير متوفّر» لا رقمٌ مقدَّر،
//     والمركزُ باسم عقده وكميّته وربحه، وتنفيذاتُ اليوم — والبطاقةُ قبل خلاصة المسارات
//   ٣ انقطع: «انقطع الاتصال» بسببه، وآخرُ قراءةٍ موسومةٌ بوقتها
//   ٤ العرض: يمينٌ، ولا فيضَ أفقيّ، وأصغرُ خطٍّ ≥ 9.5px — على سطح المكتب والجوال وبالمظهرين
//   ٥ ‏D1067 (المالك: «اريد واجهة انتراكتيف بروكر تكون بياناتها عندي في التطبيق»): ربحُ اليوم والمحقّقُ وغيرُه، وسجلُّ الأوامر
//   ٦ ‏D1071 · ‏D1072: الحصصُ (حصّةُ صقر · المختبر) بنتائجها من IBKR، ومفتاحُ أوامر صقر، وعلامةُ صقر على أوامره
//   ٧ ‏D1091 (المالك 2026-12-18): حالُ الاتّصال وزرُّ «تحديث» في صفّ العنوان بدل جملة الخطأ — متّصلٌ يقرأ الآن، ومنقطعٌ يعيد البوّابة —
//     ومفتاحُ «أوامر صقر إلى IBKR» في «الإعدادات» لا في البطاقة
//   ٨ ‏D1101: متى رُبط الأساسيُّ قيل «حساب IBKR الأساسي»، وانتظارُ الموافقة على الجوال يُقال، ولا مفتاحَ أوامرٍ وهو للقراءة
//   ١٠ ‏D1127 (المالك 2026-12-23: «شاشة الوسيط غير جميلة، أعد تصميمها بشكل احترافي وجميل»): بطاقةُ الحساب ورصيدُها أكبرُ ما في الشاشة، والربطُ مرسومٌ
//     ينبض وهو قائمٌ وينقطع وهو مفصول، وقسمةُ النقد والمراكز متى كان للمراكز نصيب، وتبويباتُه الثلاثةُ كسائر المحافظ
//   ١١ ‏D1168 (المالك 2026-12-24: «البطاقة البنفسجية كل شوي تتغير وتتحرك صلحها والخلفيه السوداء لا تواكب التصميم غيرها وضع ايقونة الوسيط IBKR الاصلية»):
//     القراءةُ الدوريةُ لا تحرّك في البطاقة شيئاً ولا تبهت زرَّها، والفائتةُ لا تقلبها قبل دقيقتين ونصف، ولا حركةَ دائمةً فيها ولا خلفيّةَ سوداء، وشعارُ الوسيط بأحمره وأسوده
//   ١٢ ‏D1169 (المالك 2026-12-24: «أضف لوحة المقارنة»): كلُّ خطّةٍ من 250$ نحو 1,000$ في سطرٍ برصيدها وربحها وصفقاتها، والشريطُ بقدره
//    SHOTS=dir node scripts/audit/saqr_broker_d1066.mjs
// ─────────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5341;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّحُ أو playwright غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
let up = false;
for (let i = 0; i < 60 && !up; i++) { await new Promise(r => setTimeout(r, 500)); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(0); }

let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const SHOTS = process.env.SHOTS;
const now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00";
const ymd = ms => new Date(ms).toISOString().slice(0, 10).replace(/-/g, "");
const SES = { us: { market: "us", state: "open", label: "مفتوح", detail: "", next: iso(now + 3 * 3600e3) },
  sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * 3600e3) } };
const ST = m => ({ market: m, ccy: m === "sa" ? "SAR" : "USD", on: true, capital: 250, goal: 10000, cash: 250, equity: 250, pl: 0, pl_pct: 0, progress: 2,
  started: iso(now - 9e8), positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: null, realized: 0, fees: 0,
  today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: 0 }, equity_curve: [], signals: [], log: [], gates: [],
  settings: { per_trade: 200, auto: true, mode: "balanced", fwd: true }, orders: [], day: { pl: 0, target: 100, progress: 0 }, session: SES[m],
  health: { news: true, events: true }, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null },
  tier: { frac: 0.5, seats: 2 }, rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [150, 430], trail: [1.5, 1.8, 0.75], tiers: [[500, 0.5, 2]] },
  daily: m === "us" ? { why: null, from: iso(now - 9e5), to: iso(now + 9e6), row: null, risk: { amount: 212.5, size: 85, loss: 106.25, loss_pct: 42.5, gain: null, gain_pct: null, keep: 18, auto: { size: 85, cut: 50, trail: 15 } } } : null,   // ‏D1233 · ‏D1236
  /* ‏D1071 · ‏D1072 */
  sleeves: m === "us" ? { held: HELD.v, on: !HELD.v && SLEEVE_ON.v, paused: false, why: null, last_err: null,
    main: { sent: 2, filled: 1, unfilled: 1, closed: 1, wins: 1, pl: 166.7, open: 0, slip: [0.01] },
    labs: { "lab-trail": { label: "وقفٌ متحرّك 65٪ من القمّة بعد ×1.5", capital: 250, sent: 1, filled: 1, unfilled: 0, closed: 1, wins: 1, pl: 2.7, open: 0, slip: [] } },
    drill: { clean: 3, need: 10, done: false, why: null },
    /* ‏D1131 */
    hunt: { n: 2, wins: 1, pl: 21.4, off: "2026-12-25", rows: [{ date: "2026-12-29", sym: "AMD", type: "put", strike: 210, expiry: "2026-12-31", state: "exits", px: 1.32, out: null, pl: null },
      { date: "2026-12-29", sym: "MSTR", type: "call", strike: 162.5, expiry: "2026-12-31", state: "skipped", px: null, out: null, pl: null },
      { date: "2026-12-24", sym: "COIN", type: "call", strike: 245, expiry: "2026-12-26", state: "closed", px: 0.85, out: 0.42, pl: -44.3 }, { date: "2026-12-23", sym: "QCOM", type: "call", strike: 170, expiry: "2026-12-26", state: "closed", px: 1.34, out: 2.01, pl: 65.7 }] },
    /* ‏D1154 · ‏D1156 */
    fast: { n: 2, value: 418.4, start: 250, goal: 1000, days: 21, left: 17, on: true, why: null, done: 1, won: 0, past: [{ n: 1, end: "2026-12-22", value: 26.4, how: "out" }],
      rows: [{ date: "2026-12-29", exp: "2026-12-30", k: 7480, w: 1, qty: 1, state: "held", px: 0.66, paid: null, pl: null }, { date: "2026-12-28", exp: "2026-12-29", k: 7450, w: 1, qty: 4, state: "done", px: 0.18, paid: 400, pl: 318.4 },
        { date: "2026-12-24", exp: "2026-12-28", k: 7240, w: 1, qty: 1, state: "done", px: 0.7, paid: 0, pl: -72.4 }] },
    firm: { n: 1, wins: 1, pl: 16.4, value: 266.4, start: 250, st: 27.4, buy: 30, why: null, rows: [
      { date: "2026-12-29", sym: "BAC", type: "call", strike: 58.5, expiry: "2027-01-08", state: "exits", px: 1.84, out: null, pl: null }, { date: "2026-12-14", sym: "CSCO", type: "call", strike: 81, expiry: "2026-12-18", state: "closed", px: 1.86, out: 2.05, pl: 16.4 }] },   // ‏D1218
    firm50: { n: 1, wins: 0, pl: -71.3, value: 178.7, start: 250, st: 27.4, buy: 30, why: "صفقة مفتوحة.", rows: [
      { date: "2026-12-29", sym: "MRK", type: "call", strike: 101, expiry: "2027-01-08", state: "exits", px: 1.52, out: null, pl: null }, { date: "2026-12-14", sym: "CSCO", type: "call", strike: 82, expiry: "2026-12-18", state: "closed", px: 1.12, out: 0.42, pl: -71.3 }] },   // ‏D1220
    flow_put: { n: 1, wins: 1, pl: 278.7, rows: [{ date: "2026-12-29", sym: "SPY", type: "put", strike: 696, expiry: "2026-12-29", state: "closed", px: 0.9, out: 3.7, pl: 278.7 }] },
    /* ‏D1171 */
    weekly: { n: 1, value: 265.6, start: 250, goal: 1000, share: 0.85, odds: [70, 84], on: true, why: null, week: { base: 250, aim: 275, pct: 6.24, left: 9.4, hit: false }, weeks: [{ w: "2026-12-21", pct: 10.6, hit: true, bought: true }, { w: "2026-12-14", pct: -62.4, hit: false, bought: true }, { w: "2026-12-07", pct: 0, hit: false, bought: false }], past: [], rows: [{ date: "2026-12-29", exp: "2026-12-30", k: 7390, w: 2, qty: 1, state: "held", px: 1.67, paid: null, pl: null }, { date: "2026-12-28", exp: "2026-12-29", k: 7370, w: 1, qty: 1, state: "done", px: 0.82, paid: 100, pl: 15.6 }] },
    /* ‏D1174 */
    big: { n: 2, value: 312.4, start: 250, goal: 1000, share: 0.85, lead: 0.6, ladder: [[500, 0.6], [1000, 0.4], [2500, 0.3], [5000, 0.2], [10000, 0.1]], rate: [1.7, 4.8], aim: { value: 326.7, left: 14.3, was: 297 }, on: true, why: null, week: 15.7, pct: 25, weeks: [{ w: "2026-12-21", pct: 14.5 }, { w: "2026-12-14", pct: -70.2 }], past: [{ n: 1, end: "2026-12-16", value: 74.6, how: "out" }], rows: [{ date: "2026-12-29", exp: "2026-12-30", k: 7360, w: 2, qty: 1, state: "held", px: 1.74, paid: null, pl: null }, { date: "2026-12-29", exp: "2026-12-29", k: 7350, w: 2, qty: 1, state: "done", px: 1.36, paid: 200, pl: 61.6, by: "QQQ" }, { date: "2026-12-28", exp: "2026-12-29", k: 7340, w: 2, qty: 1, state: "done", px: 1.72, paid: 200, pl: 25.6 }] },
    /* ‏D1160 */
    cvd: { n: 2, start: 250, value: 289.6, green: { n: 1, wins: 1, pl: 39.6 }, red: { n: 1, wins: 0, pl: -81.3 }, why: null, past: [{ n: 1, end: "2026-12-28", value: 14.6, how: "out" }],
      rows: [{ date: "2026-12-31", side: "green", by: "QQQ", k: 7360, state: "held", px: 1.58, qty: 1, paid: null, pl: null }, { date: "2026-12-30", side: "red", k: 734, state: "closed", px: 0.8, qty: 1, paid: 0, pl: -81.3 },
        { date: "2026-12-29", side: "green", k: 7340, state: "done", px: 1.58, qty: 1, paid: 200, pl: 39.6 }] },
    plans: { start: 250, goal: 1000, rows: PLANS.v },
    /* ‏D1130 */
    drill_idx: { clean: 12, need: 30, nights: 2, need_nights: 5, done: false, why: null, cmp: { sent: 14, filled: 12, refused: 1, unfilled: 1, settled: 12, theory: 61.4, actual: 44.18, fee: 28.4, live: 0, late: 14, dev: { mean: 1.75, p50: 2, p90: 3.6 }, by: [{ date: "2026-12-24", sent: 6, filled: 5, done: false, theory: 0, actual: 0, dev: 2 }, { date: "2026-12-23", sent: 8, filled: 7, done: true, theory: 61.4, actual: 44.18, dev: 1.5 }] }, rows: [{ k: 7270, date: "2026-12-24", exp: "2026-12-28", state: "missed", est: 0.84, px: null, paid: null, pl: null }, { k: 7260, exp: "2026-12-28", state: "held", est: 0.78, px: 0.8, paid: null, pl: null },
      { k: 7250, exp: "2026-12-24", state: "done", est: 0.77, px: 0.79, paid: 100, pl: 20.82 }, { k: 7240, exp: "2026-12-24", state: "refused", est: 0.71, px: null, paid: null, pl: null }, { k: 7230, exp: "2026-12-24", state: "done", est: 0.8, px: 0.83, paid: 0, pl: -83.18 }] } } : null });
/* ‏D1169: خططٌ جرت لها صفقات · ثمّ أوّلُ ليلةٍ لا صفقةَ محسومةً فيها إلا للرادار */
const plan = (key, value, pl, n = 0, wins = 0, o = {}) => ({ key, value, pl, n, wins, open: 0, cycle: 1, hit: 0, short: 0, unknown: 0, ...o });
const PLANS0 = [plan("fast", 250, 0), plan("green", 250, 0, 0, 0, { open: 1 }), plan("red", 250, 0), plan("goal", 250, 0), plan("big", 250, 0), plan("flow", 250, 0), plan("hunt", 259.63, 9.63, 2, 1, { off: true })];
const PLANS1 = [plan("flow", 1028.7, 778.7, 3, 3), plan("goal", 265.6, 15.6, 1, 1, { open: 1 }), plan("fast", 418.4, -55.2, 2, 1, { open: 1, cycle: 2 }), plan("red", 168.7, -81.3, 1), plan("big", 312.4, -113, 6, 5, { open: 1, cycle: 2 }), plan("green", 289.6, -195.8, 1, 1, { open: 1, cycle: 2 }), plan("hunt", 271.4, 21.4, 2, 1, { open: 1, short: 3, unknown: 1, off: true })];
const PLANS = { v: PLANS1 };
const HELD = { v: null };                                          // ‏D1122: الربطُ مفصولٌ بأمر المالك
const SLEEVE_ON = { v: true };
const OPT = { sym: "SPY", sec: "OPT", right: "P", strike: 676, expiry: ymd(now), mult: 100, conId: 1, local: "SPY   261216P00676000", ccy: "USD" };
const SNAP = { account: "DU•••30", paper: true, ccy: "USD", at: iso(now - 40e3),
  summary: { NetLiquidation: 1015725.38, TotalCashValue: 1014366.95, BuyingPower: null, AvailableFunds: null, ExcessLiquidity: null,
    GrossPositionValue: 120, UnrealizedPnL: 18, RealizedPnL: 0 },
  positions: [{ ...OPT, qty: 2, avg: 51.3, px: null, mv: 120, upnl: 17.4, rpnl: 0 }],
  orders: [{ sym: "TQQQ", sec: "STK", ccy: "USD", side: "BUY", qty: 3, type: "LOC", lmt: 56.9, status: "PreSubmitted", ref: "saqr:main:dip-2026-12-22-TQQQ:in" },   // ‏D1098: أمرُ مزاد الإغلاق
    { sym: "XSP", sec: "BAG", ccy: "USD", side: "BUY", qty: 1, type: "LMT", lmt: -0.05, status: "Submitted", ref: "saqr:test:idx-2026-12-23-a:in" }],   // ‏D1137: عقدان في أمر
  fills: [{ ...OPT, t: iso(now - 3600e3), side: "BOT", qty: 2, px: 0.51, ref: "saqr:main:f1:in", exec: "e1", fee: 1.3 }],
  pnl: { daily: 12.5, unreal: null, real: 0 },   // ‏D1067
  history: [{ ...OPT, side: "BUY", qty: 2, type: "LMT", lmt: 0.52, status: "Filled", filled: 2, avg: 0.51, ref: "saqr:main:f1:in", t: iso(now - 3600e3) },
    { ...OPT, side: "BUY", qty: 1, type: "LMT", lmt: 0.4, status: "Cancelled", filled: 0, avg: null, ref: "saqr:f0", t: iso(now - 7200e3) },
    { sym: "XSP", sec: "BAG", ccy: "USD", side: "BUY", qty: 1, type: "LMT", lmt: -0.05, status: "Filled", filled: 1, avg: -0.12, ref: "saqr:test:idx-2026-12-22-a:in", t: iso(now - 86400e3) }] };
const over = (k, o) => ({ sym: "XSP", sec: "OPT", right: "P", strike: k, expiry: "20261228", mult: 100, local: null, qty: 1, w: 1, of: 100, pay: 100, pl: null, ...o });
const ENDED = [over(737, { sym: "XSPBW", right: "C", w: 0, pl: 27.73 }), over(739), over(741, { w: 6, of: 600, pay: 450 }), over(742, { pay: 0 })];
const VIEWS = {
  off: { linked: false, connected: false, snapshot: null, stale: null, err: "غير مربوط", health: {} },
  live: { linked: true, connected: true, snapshot: SNAP, stale: null, err: null, health: { readonly: true, since: iso(now - 3600e3) } },
  down: { linked: true, connected: false, snapshot: null, stale: SNAP, err: "تعذّر الاتّصالُ بالبوّابة (ConnectionRefusedError)", health: { readonly: true } },
  /* ‏D1101: الحسابُ الأساسيّ — مربوطٌ للقراءة، ومنتظرٌ موافقةَ المالك على جواله */
  main: { linked: true, connected: true, snapshot: { ...SNAP, account: "U1•••67", paper: false }, stale: null, err: null, health: { live: true, readonly: true } },
  wait: { linked: true, connected: false, snapshot: null, stale: null, err: "تنتظر البوّابةُ موافقتك على الدخول في تطبيق IBKR على جوالك", health: { live: true, readonly: true, connected: false, account: null } },
  /* ‏D1127: حسابٌ صغيرٌ ثلثُه في مركز */
  small: { linked: true, connected: true, snapshot: { ...SNAP, summary: { ...SNAP.summary, NetLiquidation: 240, TotalCashValue: 160 } }, stale: null, err: null, health: { readonly: false } },
  /* ‏D1168: قراءةٌ، والتاليةُ بأرقامٍ أطول ولونٍ آخر، والفائتةُ كما يردّها الخادمُ حين لا تجيب البوّابة: بلا صلاحيةٍ ولا نوعِ حساب */
  steady: { linked: true, connected: true, snapshot: SNAP, stale: null, err: null, health: { live: false, readonly: false } },
  miss: { linked: true, connected: false, snapshot: null, stale: SNAP, err: "ReadTimeout", health: { linked: true, connected: false, err: "ReadTimeout" } },
  swing: { linked: true, connected: true, snapshot: { ...SNAP, summary: { ...SNAP.summary, NetLiquidation: 998112.4 }, pnl: { ...SNAP.pnl, daily: -11234.56 } }, stale: null, err: null, health: { readonly: false } },
  /* ‏D1211: عقودٌ انتهت بإغلاق يومها — ربح، وزوجٌ دُفع كلُّه، وأعرضُ دُفع بعضُه، وزوجٌ لم يدفع؛ ثمّ لم يُعرف إغلاقُها بعد */
  over: { linked: true, connected: true, snapshot: { ...SNAP, pnl: { daily: 22.51, unreal: -8.24, real: 27.73 }, ended: ENDED }, stale: null, err: null, health: { readonly: false } },
  unk: { linked: true, connected: true, snapshot: { ...SNAP, pnl: { daily: null, unreal: -8.24, real: null }, ended: [{ ...ENDED[0], pay: null, pl: null }] }, stale: null, err: null, health: { readonly: false } },
  /* ‏D1069: وسيطٌ أقدمُ من ‏D1067 — لقطةٌ بلا سجلٍّ ولا ربحِ يوم */
  old: { linked: true, connected: true, snapshot: (({ pnl, history, ...rest }) => rest)(SNAP), stale: null, err: null, health: { readonly: true } },
};

const browser = await chromium.launch({ executablePath: CHROME });
/* ‏D1169 */
const readPlans = page => page.evaluate(() => { const c = document.querySelector('[data-role="sqb-plans"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null;
  const li = [...c.querySelectorAll("li")], box = (e, q) => e.querySelector(q).getBoundingClientRect(), z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim());
  const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true }), px = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
  const lum = s => { const f = px(s).slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; }, bg = lum(getComputedStyle(c).backgroundColor);
  const col = z.map(e => getComputedStyle(e).color), k = col.map(x => { const a = lum(x); return (Math.max(a, bg) + .05) / (Math.min(a, bg) + .05); }), small = [...c.querySelectorAll(".e small bdi")].map(e => getComputedStyle(e).color);
  return { head: t(c.querySelector("header")), rows: li.map(t), fill: li.map(x => Math.round(box(x, ".bk-run i").width / box(x, ".bk-run").width * 100)), mark: li.map(x => Math.round((box(x, ".bk-run").right - box(x, ".bk-run em").right) / box(x, ".bk-run").width * 100)),
    hue: li.map(x => { const [r, g, b] = px(getComputedStyle(x.querySelector(".bk-run i")).backgroundColor); return g > r && g > b ? "ربح" : r > g && r > b ? "خسارة" : "بداية"; }).join(),
    right: li.every(x => Math.abs(box(x, ".bk-run i").right - box(x, ".bk-run").right) <= 1), icons: li.filter(x => x.firstElementChild.matches(".co-logo, .bk-ic")).length, two: new Set(small).size === 2, low: Math.min(...k), over: c.scrollWidth - c.clientWidth,
    font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign, first: !!(c.compareDocumentPosition(document.querySelector('[data-role="sqb-cvd"]')) & 4) }; });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  const errs = [], posts = [], gets = { n: 0 };
  let mode = "off", market = "us";
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_tab", "dash"); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } });
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  const hold = { p: null };
  const wire = async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr/broker/reconnect") { posts.push({ reconnect: true }); return r.fulfill(body({ restarting: true })); }   // ‏D1091
    if (p === "/market/saqr/broker/link") { const b = JSON.parse(r.request().postData() || "{}"); posts.push({ link: b.on }); HELD.v = b.on ? null : new Date().toISOString(); return r.fulfill(body(ST("us"))); }   // ‏D1122
    if (p === "/market/saqr/broker") { gets.n++; if (hold.p) await hold.p; const v = VIEWS[mode]; return r.fulfill(body(HELD.v ? { ...v, connected: false, snapshot: null, stale: v.snapshot, health: { ...v.health, held: HELD.v } } : v)); }
    if (p === "/market/saqr/settings") { const b = JSON.parse(r.request().postData() || "{}"); posts.push(b); if (b.broker !== undefined) SLEEVE_ON.v = !!b.broker; return r.fulfill(body(ST("us"))); }
    if (p === "/market/saqr") return r.fulfill(body(ST(u.searchParams.get("market") === "sa" ? "sa" : market)));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    if (p === "/auth/me") return r.fulfill(body({ username: "d7m", role: "owner" }));
    return r.fulfill(body([]));
  };
  await page.route("**/api/v1/**", wire);
  const open = async m => {
    mode = m;
    await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(1800); await paint();
    await page.locator('[data-role="su-books"] [data-book="us"]').click({ timeout: 1500 }).catch(() => {});   // ‏D1121
    await page.locator('[data-role="sq-nav-main"] [data-view="dash"]').click().catch(() => {});
    await page.waitForTimeout(700);
    /* ‏D1104: «الوسيط» في صفّ التبويبات الواحد بين «الصفقات» و«الإعدادات» — لا صفَّ ثانياً */
    subs = await page.evaluate(() => [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view], [data-role="sq-nav-sub"] [data-view]')].map(b => b.textContent.trim()));
    books = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-books"] [data-book]')].map(b => b.dataset.book).join());
    inDash = await page.evaluate(() => !!document.querySelector('[data-role="su-pane"] [data-role="sqb"], .sq-pane [data-role="sqb"]'));
    await page.locator('[data-role="su-books"] [data-book="broker"]').click({ timeout: 1500 }).catch(() => {});   // ‏D1068 · ‏D1121
    await page.waitForTimeout(800);
  };
  let subs = [], books = "", inDash = false;
  const to = async t => { await page.locator(`[data-role="su-broker"] [data-view="${t}"]`).click({ timeout: 1500 }).catch(() => {}); await page.waitForTimeout(650); };   // ‏D1127: تبويباتُ حساب الوسيط
  const read = async () => { const a = await see(); if (!a.has) return a; await to("trade"); const b = await see(); await to("rules"); const c = await see(); await to("dash");
    return { ...a, fills: b.fills, hist: c.hist /* ‏D1259: في «الإعدادات» */, align: [a, b, c].every(x => x.align === "right") ? "right" : "مختلف", over: Math.max(a.over, b.over, c.over), page: Math.max(a.page, b.page, c.page), minFont: Math.min(a.minFont, b.minFont, c.minFont) }; };
  const see = () => page.evaluate(() => {
    const c = document.querySelector('[data-role="sqb"]');
    const q = s => c?.querySelector(s)?.textContent?.trim() || "";
    const all = c ? [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim()) : [];
    const sqp = document.querySelector('[data-role="su-home"], [data-role="sqp"]');
    return {
      has: !!c, live: c?.getAttribute("data-live"), state: q('[data-role="sqb-state"]'), ro: q('[data-role="sqb-ro"]'), at: q('[data-role="sqb-at"]'),
      err: q('[data-role="sqb-err"]'), figs: Object.fromEntries([...(c?.querySelectorAll('[data-role="sqb-fig"]') || [])].map(d => [d.dataset.k, d.textContent.replace(/\s+/g, " ").trim()])),
      pos: q('[data-role="sqb-pos"]'), fills: q('[data-role="sqb-fills"]'),
      daily: q('[data-role="sqb-pnl"]'), steps: c?.querySelectorAll('[data-role="sqb-drill"] .su-steps li').length, clean: c?.querySelectorAll('[data-role="sqb-drill"] .su-steps li.on').length,
      hist: [...(c?.querySelectorAll('[data-role="sqb-history"] li') || [])].map(li => li.getAttribute("data-status") + ":" + li.textContent.replace(/\s+/g, " ").trim()),
      sqpHere: !!sqp,
      align: c ? getComputedStyle(c).textAlign : "", over: c ? c.scrollWidth - c.clientWidth : 0,
      page: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      minFont: all.length ? Math.min(...all.map(e => parseFloat(getComputedStyle(e).fontSize))) : 99,
    };
  });

  await open("off");
  const a = await read();
  say(!a.has && !books && subs.join() === "المحفظة,الصفقات,الإعدادات", `${label}: ١ بلا ربطٍ لا بطاقةَ ولا تبويبَ «الوسيط»`, `${a.has ? "ظهرت · " : ""}${subs.join()}`);
  /* ‏D1068: من فُتح عنده «الوسيط» ثمّ فُكّ الربط يعود إلى «المحفظة» */
  await page.evaluate(() => { try { localStorage.setItem("sp_saqr_tab", "broker"); localStorage.setItem("sp_saqr_book", "broker"); } catch { /* */ } });
  await page.reload({ waitUntil: "load" }).catch(() => {}); await page.waitForTimeout(1800);
  const back = await page.evaluate(() => ({ sqp: !!document.querySelector('[data-role="su-home"]'), on: document.querySelector('[data-role="sq-nav-main"] [aria-selected="true"]')?.getAttribute("data-view") }));
  say(back.sqp && back.on === "dash", `${label}: ١ج ‏D1068 «الوسيط» المحفوظ بلا ربطٍ يعود إلى «المحفظة»`, JSON.stringify(back));

  await open("live");
  const b = await read();
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-live-${theme}.png` }).catch(() => {});
  say(subs.join() === "المحفظة,الصفقات,الإعدادات" && books === "us,broker" && !inDash && b.has && !b.sqpHere,
    `${label}: ٢ ‏D1068 · ‏D1104 ‏D1121 «حساب الوسيط» مستقلٌّ في المبدّل متى رُبط، وبطاقتُه فيه وحده — ومحفظةُ صقر بلا وسيطٍ داخلها`, `${books} · ${subs.join()} · inDash=${inDash}`);
  say(b.has && b.live === "1" && b.state === "متّصل" && b.ro === "قراءةٌ فقط" && /آخر تحديث/.test(b.at) && b.at.includes("DU•••30"),
    `${label}: ٢أ متّصل، وقراءةٌ فقط، وآخرُ تحديثٍ ورقمُ الحساب مقنَّعاً`, `${b.state} · ${b.ro} · ${b.at}`);
  /* ‏D1091: «تحديث» في صفّ العنوان — متّصلٌ ⇒ يُقرأ الحسابُ الآن، ولا مفتاحَ أوامرٍ في البطاقة */
  const g0 = gets.n;
  const rf = await page.evaluate(() => { const h = document.querySelector('[data-role="sqb"] [data-role="sqb-head"]'); const btn = h?.querySelector('[data-role="sqb-refresh"]');
    const r = btn?.getBoundingClientRect(); return { inHead: !!btn, txt: btn?.textContent?.trim() || "", h: r ? Math.round(r.height) : 0,
      noSwitch: !h?.querySelector('[data-role="sqb-toggle"], [data-role="sqb-on"], [role="switch"], input') }; });
  await page.locator('[data-role="sqb-refresh"]').click().catch(() => {}); await page.waitForTimeout(800);
  say(rf.inHead && rf.txt === "تحديث" && rf.h >= 32 && rf.noSwitch && gets.n > g0 && !posts.some(x => x.reconnect),
    `${label}: ٧ ‏D1091 «تحديث» في صفّ العنوان (≥32px) — متّصلٌ فيقرأ الحسابَ الآن ولا يعيد البوّابة، ولا مفتاحَ أوامرٍ في رأس البطاقة (‏D1122: مكانُه «الأمان» أسفلها)`, `${JSON.stringify(rf)} · قراءات ${g0}⇐${gets.n}`);
  say(Object.keys(b.figs).join() === "net,day,cash,power,unreal,real" && b.figs.net.includes("1,015,725") && b.figs.cash.includes("1,014,367") && b.figs.power.includes("غير متوفّر"),
    `${label}: ٢ب صافي السيولة والنقد كما أكّدتها IBKR، والغائبُ «غير متوفّر»`, JSON.stringify(b.figs));
  say(/SPY 676 بيع/.test(b.pos) && /17\.40/.test(b.pos) && /المتوسّط \$0\.51/.test(b.pos) && !/51\.30/.test(b.pos) && /غير متوفّر/.test(b.pos) && /شراء · SPY/.test(b.fills) && /0\.51/.test(b.fills),
    `${label}: ٢ج المركزُ باسم عقده وربحه ومتوسّطه للسهم الواحد كسعره (لا مضروباً في 100)، والسعرُ الغائب «غير متوفّر»، وتنفيذُ اليوم بسعره`, `${b.pos.slice(0, 90)} ‖ ${b.fills.slice(0, 70)}`);
  await to("trade");
  const od = await page.evaluate(() => document.querySelector('[data-role="sqb-orders"]')?.textContent?.replace(/\s+/g, " ").trim() || "");
  say(/شراء · TQQQ/.test(od) && /بسعر الإغلاق في حدّ \$56\.90/.test(od) && /بانتظار التفعيل/.test(od) && /شراء · عقدان معاً على S&P 500 امتحان\s*بتحصيل \$0\.05 فأكثر/.test(od) && !/LOC|PreSubmitted|BAG/.test(od),
    `${label}: ٢د ‏D1098 أمرُ مزاد الإغلاق معلَّقٌ بحدّه وحاله بالعربية`, od);
  say(b.daily === "+$12.50" && /^ربح اليوم/.test(b.figs.day) && /^غير المحقّق\s*\+\$18\.00/.test(b.figs.unreal) && /^المحقّق\s*\$0\.00/.test(b.figs.real),
    `${label}: ٥ ‏D1067 ربحُ اليوم كما تحسبه IBKR، وغيرُ المحقّق من ملخّص الحساب حين يغيب، والمحقّق`, JSON.stringify(b.figs));
  say(b.hist.length === 3 && /^Filled:شراء · عقدان معاً على S&P 500 امتحان.*الكمية 1 من 1 · حُصِّل \$0\.12.*منفَّذ/.test(b.hist[2]) && /^Filled:.*الكمية 2 من 2.*بمتوسّط \$0\.51.*منفَّذ/.test(b.hist[0]) && /^Cancelled:.*الكمية 0 من 1.*ملغى/.test(b.hist[1]) && !/بمتوسّط/.test(b.hist[1]),
    `${label}: ٥ب سجلُّ الأوامر: المنفّذُ بكميّته ومتوسّطه، والملغى بلا سعرٍ مقدَّر`, b.hist.map(h => h.slice(0, 60)).join(" ‖ "));
  say(b.align === "right" && b.over <= 1 && b.page <= 1 && b.minFont >= 9.5,
    `${label}: ٤ يمين، ولا فيضَ أفقيّ، وأصغرُ خطٍّ ≥ 9.5px`, `align=${b.align} over=${b.over} page=${b.page} min=${b.minFont}`);

  await open("old"); await to("rules");
  const o = await page.evaluate(() => ({ na: document.querySelector('[data-role="sqb-history-na"]')?.textContent?.trim() || "",
    empty: !!document.querySelector('[data-role="sqb-history-empty"]'), daily: document.querySelector('[data-role="sqb-pnl"]')?.textContent?.trim() || "" }));
  say(o.na === "سجلّ الأوامر غير متوفّر." && !o.empty && o.daily === "غير متوفّر",
    `${label}: ٥ج ‏D1069 وسيطٌ بلا سجلٍّ ⇒ «غير متوفّر» لا «لا توجد أوامر سابقة»، وربحُ اليوم الغائبُ «غير متوفّر»`, `${o.na} · ${o.daily}`);

  /* ‏D1211 (المالك 2026-12-29: «وجدت الخسارة هل هي مقصودة»): العقدُ المنتهي بما دفعه لا «بيع 0$»، وما لم يُعرف «غير متوفّر» لا صفرٌ من الملخّص */
  const ended = async m => { await open(m); const f = await see(); await to("trade");
    return { real: f.figs.real, daily: f.daily, ...await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-ended"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(), z = c ? [...c.querySelectorAll("*")].filter(e => !e.childElementCount && e.textContent.trim()) : [];
      return { head: c ? t(c.querySelector("header")) : "", rows: c ? [...c.querySelectorAll("li")].map(t) : [], fills: t(document.querySelector('[data-role="sqb-fills"]')), first: !!c && !!(c.compareDocumentPosition(document.querySelector('[data-role="sqb-today"]')) & 4),
        good: c ? c.querySelector("li b.pos") !== null : false, align: c ? getComputedStyle(c).textAlign : "", font: Math.min(99, ...z.map(e => parseFloat(getComputedStyle(e).fontSize))), over: Math.max(c ? c.scrollWidth - c.clientWidth : 0, document.documentElement.scrollWidth - document.documentElement.clientWidth) }; }) }; };
  const e1 = await ended("over");
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-ended-${theme}.png` }).catch(() => {});
  say(e1.head === "العقود المنتهية" && e1.first && e1.rows.length === 4 && /^S&P 500 عند 7,370 فأعلى\s*عقد نطاق · 28 ديسمبر\s*\+\$27\.73\s*دفع \$100\.00$/.test(e1.rows[0]) && /^S&P 500 عند 7,390 فأعلى\s*عقدان معاً · 28 ديسمبر\s*دفع \$100\.00$/.test(e1.rows[1])
      && /عند 7,410 فأعلى.*دفع \$450\.00\s*من \$600\.00$/.test(e1.rows[2]) && /عند 7,420 فأعلى.*لم يدفع$/.test(e1.rows[3]) && e1.good && !/بيع ·|\$0\.00/.test(e1.fills) && /\+\$27\.73/.test(e1.real) && e1.daily === "+$22.51",
    `${label}: ٥د ‏D1211 العقدُ المنتهي بما دفعه ونتيجتِه، والمحقّقُ وربحُ اليوم بهما — ولا «بيع 0$»`, `${e1.rows.join(" ‖ ")} · ${e1.real} · ${e1.daily}`);
  say(e1.align === "right" && e1.font >= 9.5 && e1.over <= 1, `${label}: ٥ه ‏D1211 يمين، ولا فيض، وأصغرُ خطٍّ ≥ 9.5px`, `${e1.align} · ${e1.font} · ${e1.over}`);
  const e2 = await ended("unk");
  say(e2.rows.length === 1 && /غير متوفّر$/.test(e2.rows[0]) && !/لم يدفع/.test(e2.rows[0]) && /غير متوفّر/.test(e2.real) && e2.daily === "غير متوفّر",
    `${label}: ٥و ‏D1211 لم يُعرف إغلاقُه بعد ⇒ «غير متوفّر» في صفّه ورقميه، لا خسارةٌ ولا صفر`, `${e2.rows} · ${e2.real} · ${e2.daily}`);

  /* ‏D1071 · ‏D1072: الحصصُ ومفتاحُ الأوامر وعلامةُ صقر */
  await open("live"); await to("trade");
  const sv = await page.evaluate(() => ({ on: document.querySelector('[data-role="sqb-on"]')?.textContent?.trim() || "",
    rows: [...document.querySelectorAll('[data-role="sqb-sleeve"]')].map(x => x.textContent.replace(/\s+/g, " ").trim()),
    tags: [...document.querySelectorAll('[data-role="sqb-fills"] [data-role="sqb-tag"]')].map(x => x.textContent.trim()) }));
  say(sv.rows.length === 2 && /^صفقات صقر/.test(sv.rows[0]) && /166\.70/.test(sv.rows[0]) && /نُفّذ 1 من 2/.test(sv.rows[0]) && /^المختبر/.test(sv.rows[1]) && /65٪/.test(sv.rows[1])
      && sv.tags.includes("صقر"),
    `${label}: ٦ ‏D1071 الحصصُ بنتائجها من IBKR (صفقاتُ صقر · المختبر بقاعدته) وأوامرُ صقر موسومة`, `${sv.on} · ${sv.rows.map(x => x.slice(0, 40)).join(" ‖ ")} · ${sv.tags}`);
  /* ‏D1100: امتحانُ التنفيذ — كم صفقةً نظيفةً من العشر اللازمة للحساب الأساسيّ */
  await to("dash");
  const dr = await page.evaluate(() => document.querySelector('[data-role="sqb-drill"]')?.textContent?.replace(/\s+/g, " ").trim() || "");
  if (SHOTS) await page.locator('[data-role="sqb-drill"]').screenshot({ path: `${SHOTS}/sqb-drill-${label.replace(/\W+/g, "_")}.png` }).catch(() => {});
  say(/^امتحان التنفيذ\s*3 من 10/.test(dr) && /للحساب الأساسي/.test(dr) && b.steps === 10 && b.clean === 3, `${label}: ٦ج ‏D1100 «امتحان التنفيذ» بعدد الصفقات النظيفة من العشر`, dr);
  /* ‏D1130 · D1136: امتحانُ العقد اليوميّ (خمسةُ أوامرَ في الليلة، في كلٍّ عقدان — ‏D1137) — عددُه، وكلُّ عقدٍ بدرجته وثمنه وما دفع، ولونُ ربحه وخسارته من الرموز */
  const nx = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-drill-idx"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null;
    const li = [...c.querySelectorAll('[data-role="sqb-nights"] li')], pl = li.map(x => x.querySelector(".e b:not(.bk-st)")).filter(Boolean), z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim());
    return { head: t(c.querySelector("header")), on: c.querySelectorAll(".su-steps li.on").length, rows: li.map(t), last: t(c.querySelector(".su-exit")), two: pl.length === 2 && getComputedStyle(pl[0]).color !== getComputedStyle(pl[1]).color,
      over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign, seg: Math.min(...[...c.querySelectorAll(".su-steps li")].map(e => e.offsetWidth)),
      nights: t(c.querySelector('[data-role="sqb-nights-n"]')), eve: t(c.querySelector('[data-role="sqb-nights-h"]')), shut: c.querySelector('[data-role="sqb-cmp"]')?.dataset.open, cmpH: c.querySelector('[data-role="sqb-cmp"] .su-fold-b')?.offsetHeight }; });
  if (SHOTS) await page.locator('[data-role="sqb-drill-idx"]').screenshot({ path: `${SHOTS}/sqb-idx-${theme}.png` }).catch(() => {});
  say(nx && /^امتحان عقود المؤشر\s*12 من 30/.test(nx.head) && nx.on === 12 && nx.seg >= 4 && /^الليالي المكتملة 2 من 5$/.test(nx.nights) && nx.rows.length === 5 && /7,270 فأعلى.*جلسة 28 ديسمبر\s*لم يُشترَ$/.test(nx.rows[0]) && /الكلفة \$80\.00 والمحسوبة \$78\.00\s*اشتُري\s*نتيجته بعد الإغلاق$/.test(nx.rows[1]) && /7,240 فأعلى.*رفضه الوسيط$/.test(nx.rows[3])
      && /\+\$20\.82\s*دفع \$100\.00$/.test(nx.rows[2]) && /-\$83\.18\s*لم يدفع$/.test(nx.rows[4]) && nx.two && /مستقلة عن المضاربة اليومية.*تُعرف نتيجته بعد إغلاق الجلسة التالية/.test(nx.last) && nx.eve === "أوامر مساء 24 ديسمبر" && nx.over <= 1 && nx.font >= 9.5 && nx.align === "right",
    `${label}: ٦د ‏D1130 ‏D1260 «امتحان عقود المؤشر»: عددُه وليلتُه، وكلُّ عقدٍ بدرجته وثمنه وما دفع أو حاله`, JSON.stringify(nx));
  /* ‏D1158: النظريُّ في مقابل الفعليّ مطويٌّ، ويُفتح: الأرقامُ الثلاثةُ وما لم يُنفَّذ وما رُفض وتوزيعُ الانحراف */
  await page.locator('[data-role="sqb-cmp-open"]').click(); await page.waitForTimeout(450);
  const cm = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-cmp"]'), t = e => e.textContent.replace(/\s+/g, " ").trim();
    return { open: c.dataset.open, h: c.querySelector(".su-fold-b").offsetHeight, cells: [...c.querySelectorAll("dl > div")].map(t), by: [...c.querySelectorAll('[data-role="sqb-by"] li')].map(t), over: c.scrollWidth - c.clientWidth }; });
  if (SHOTS) await page.locator('[data-role="sqb-drill-idx"]').screenshot({ path: `${SHOTS}/sqb-cmp-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sqb-cmp-open"]').click(); await page.waitForTimeout(400);
  say(nx && nx.shut === "0" && nx.cmpH === 0 && cm.open === "1" && cm.h > 60 && cm.over <= 1 && cm.cells.join("|") === "النظري+$61.40|الفعلي+$44.18|الفرق-$17.22|نُفّذ12 من 14|لم يُشترَ1|رُفض1|العمولات$28.40|الليالي المستقلة2|العرض والطلبمتأخران ربع ساعة|المتوسط+$1.75|الوسيط+$2.00|المئين 90+$3.60"
      && cm.by.join("|") === "24 ديسمبرنُفّذ 5 من 6 · متوسط الانحراف +$2.00النتيجة بعد إغلاق الجلسة|23 ديسمبرنُفّذ 7 من 8 · متوسط الانحراف +$1.50+$44.18النظري +$61.40",
    `${label}: ٦هـ ‏D1158 «الربح النظري والفعلي» مطويٌّ ويُفتح: الربحان وفرقُهما، وما لم يُشترَ وما رُفض، والعمولات، ومتوسّطُ الانحراف ووسيطُه ومئينُه التسعون، وكلُّ ليلةٍ وحدها`, JSON.stringify(cm));
  /* ‏D1176: تفصيلُ كلّ خطّةٍ مطويٌّ على رصيدها تحت المقارنة، ويُفتح بانسياب */
  const FOLDS = ["goal", "cvd", "fast", "flow", "hunt"], foldH = () => page.evaluate(ks => ks.map(k => Math.round(document.querySelector(`[data-role="sqb-${k}"] > .su-fold-b`)?.getBoundingClientRect().height ?? -1)), FOLDS), shut = await foldH();
  const seat = await page.evaluate(ks => { const at = q => document.querySelector(`[data-role="${q}"]`), after = (a, b) => !!(at(a).compareDocumentPosition(at(b)) & 4); return after("sqb-big", "sqb-plans") && after("sqb-plans", "sqb-deals") && ks.every(k => at("sqb-deals").contains(at(`sqb-${k}`))) && !at("sqb-deals").contains(at("sqb-big")); }, FOLDS);
  for (const k of FOLDS) await page.locator(`[data-role="sqb-${k}-open"]`).click().catch(() => {});
  await page.waitForTimeout(700);
  const opened = await foldH();
  if (SHOTS) await page.locator('[data-role="sqb-deals"]').screenshot({ path: `${SHOTS}/sqb-deals-${theme}.png` }).catch(() => {});
  say(shut.every(h => h >= 0 && h <= 1) && opened.every(h => h > 60) && seat, `${label}: ١٣ ‏D1176 المعتمدةُ أوّلاً ثمّ المقارنةُ ثمّ تفصيلُ الخطط مطويّاً ويُفتح`, JSON.stringify({ shut, opened, seat }));
  /* ‏D1131 · ‏D1164: صيدُ العقود الرخيصة — حصيلتُه، وكلُّ عقدٍ باسمه وثمنه وما بِيع به أو حاله، وعقدان في يومٍ واحد، وقاعدتُه الحاضرة */
  const hu = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-hunt"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null;
    const li = [...c.querySelectorAll('[data-role="sqb-hunts"] li')], pl = li.map(x => x.querySelector(".e b")).filter(Boolean), z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim());
    return { head: t(c.querySelector("header, .su-fold-h")), rows: li.map(t), last: t(c.querySelector(".su-exit")), two: pl.length === 2 && getComputedStyle(pl[0]).color !== getComputedStyle(pl[1]).color,
      over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign }; });
  if (SHOTS) await page.locator('[data-role="sqb-hunt"]').screenshot({ path: `${SHOTS}/sqb-hunt-${theme}.png` }).catch(() => {});
  say(hu && /^صيد العقود الرخيصة\s*موقوف · \+\$21\.40 · رابحة 1 من 2$/.test(hu.head) && hu.rows.length === 4 && /AMD/.test(hu.rows[0]) && /الثمن \$132\.00\s*مفتوح$/.test(hu.rows[0]) && /MSTR/.test(hu.rows[1]) && /فات وقته$/.test(hu.rows[1])
      && /-\$44\.30\s*بِيع بـ\s*\$42\.00$/.test(hu.rows[2]) && /\+\$65\.70\s*بِيع بـ\s*\$201\.00$/.test(hu.rows[3]) && hu.two && /^أُوقف الشراء في 25 ديسمبر بعد أن خسرت القاعدة في اختبارها على 33 يوماً سابقاً\. وما اشتُري من قبل يُتابَع حتى بيعه\.$/.test(hu.last) && hu.over <= 1 && hu.font >= 9.5 && hu.align === "right",
    `${label}: ٦هـ ‏D1131 «صيد العقود الرخيصة»: حصيلتُه، وكلُّ عقدٍ باسمه وثمنه وما بِيع به أو حاله`, JSON.stringify(hu));
  /* ‏D1169: مقارنةُ الخطط — سطرٌ لكلّ خطّةٍ بترتيب الخادم، والشريطُ بقدر رصيدها من الهدف وعلامتُه عند البداية */
  await page.waitForTimeout(800);
  const pc = await readPlans(page);
  if (SHOTS) await page.locator('[data-role="sqb-plans"]').screenshot({ path: `${SHOTS}/sqb-plans-${theme}.png` }).catch(() => {});
  say(pc && /^مقارنة الخطط\s*من \$250\.00 إلى \$1,000\.00$/.test(pc.head) && pc.rows.length === 7 && /^عقدا المؤشر\s*الخطة المعتمدة\s*رابحة 5 من 6 · الدورة 2\s*\$312\.40\s*منذ البداية -\$113\.00$/.test(pc.rows[4]) && /^عقدا المؤشر بهدف أسبوعي\s*رابحة 1 من 1\s*\$265\.60\s*\+\$15\.60$/.test(pc.rows[1]) && /^بوت التدفق المؤكد\s*رابحة 3 من 3 · بلغت الهدف\s*\$1,028\.70\s*\+\$778\.70$/.test(pc.rows[0])
      && /^صيد العقود الرخيصة\s*أُوقف الشراء · رابحة 1 من 2\s*صفقات لم يكفِها الرصيد: 3\s*صفقات نتيجتها غير متوفّرة: 1\s*\$271\.40\s*\+\$21\.40$/.test(pc.rows[6]) && /^الخطة السريعة\s*رابحة 1 من 2 · الدورة 2\s*\$418\.40\s*منذ البداية -\$55\.20$/.test(pc.rows[2])
      && /^CVD D7M\s*الأحمر\s*رابحة 0 من 1\s*\$168\.70\s*-\$81\.30$/.test(pc.rows[3]) && /^CVD D7M\s*الأخضر\s*رابحة 1 من 1 · الدورة 2/.test(pc.rows[5]) && pc.fill.join() === "100,27,42,17,31,29,27" && pc.hue === "ربح,ربح,ربح,خسارة,ربح,ربح,ربح" && pc.mark.every(m => m === 25) && pc.right && pc.icons === 7 && pc.two
      && pc.over <= 1 && pc.font >= 9.5 && pc.align === "right" && pc.first && pc.low >= 4.5, `${label}: ١٢ ‏D1169 «مقارنة الخطط»: لكلّ خطّةٍ رصيدُها وربحُها وصفقاتُها، والشريطُ بقدره من 1,000$`, JSON.stringify(pc));
  /* ‏D1160: مسارُ CVD D7M — رصيدُ الأخضر، ونتيجةُ الأحمر وحدَها، وكلُّ يومٍ بلونه */
  const cv = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-cvd"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null;
    const z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim()), hue = [...c.querySelectorAll('[data-role="sqb-cvds"] .sqb-hue')].map(e => getComputedStyle(e).backgroundColor);
    return { head: t(c.querySelector("header, .su-fold-h")), sum: [...c.querySelectorAll('[data-role="sqb-cvd-sum"] > div')].map(t), rows: [...c.querySelectorAll('[data-role="sqb-cvds"] li')].map(t), hue: hue.length === 3 && hue[0] === hue[2] && hue[0] !== hue[1], past: t(c.querySelector('[data-role="sqb-cvd-past"]')),
      last: t(c.querySelector(".su-exit")), over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign }; });
  if (SHOTS) await page.locator('[data-role="sqb-cvd"]').screenshot({ path: `${SHOTS}/sqb-cvd-${theme}.png` }).catch(() => {});
  say(cv && /^مسار\s*CVD D7M\s*\$289\.60\s*من\s*\$250\.00$/.test(cv.head) && /\+\$39\.60\s*رابحة 1 من 1$/.test(cv.sum[0]) && /-\$81\.30\s*رابحة 0 من 1$/.test(cv.sum[1]) && cv.rows.length === 3 && /7,360/.test(cv.rows[0]) && /إشارة QQQ · الكلفة \$158\.00\s*نتيجته بعد الإغلاق$/.test(cv.rows[0]) && !/إشارة/.test(cv.rows[1])
      && /^بوت\s*SPY\s*عند\s*734/.test(cv.rows[1]) && /-\$81\.30\s*لم يدفع$/.test(cv.rows[1]) && /\+\$39\.60\s*دفع \$200\.00$/.test(cv.rows[2]) && cv.hue && /الدورات السابقة/.test(cv.past) && /نيويورك/.test(cv.last) && cv.over <= 1 && cv.font >= 9.5 && cv.align === "right",
    `${label}: ٦ح ‏D1160 «مسار CVD D7M»: رصيدُ الأخضر من بدايته، ونتيجةُ الأحمر وحدَها، وكلُّ يومٍ بلونه وكلفته ونتيجته`, JSON.stringify(cv));
  /* ‏D1171: خطّةُ الأهداف — هدفُ الشهر وما بقي منه بشريطه من رصيد أوّل الشهر، وأوامرُها، والأشهرُ السابقة بنتيجتها */
  const go = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-goal"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null; const r = c.querySelector(".bk-run").getBoundingClientRect(), i = c.querySelector(".bk-run i").getBoundingClientRect(), z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim());
    return { head: t(c.querySelector("header, .su-fold-h")), month: [...c.querySelectorAll('[data-role="sqb-goal-week"] > div')].map(t), fill: Math.round(i.width / r.width * 100), from: Math.round(Math.abs(i.right - r.right)), rows: [...c.querySelectorAll('[data-role="sqb-goals"] > li')].map(t), months: [...c.querySelectorAll('[data-role="sqb-goal-weeks"] li')].map(t), last: t(c.querySelector(".su-exit")),
      over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign }; });
  if (SHOTS) await page.locator('[data-role="sqb-goal"]').screenshot({ path: `${SHOTS}/sqb-goal-${theme}.png` }).catch(() => {});
  say(go && /^عقدا المؤشر بهدف أسبوعي\s*\$265\.60 · \+6\.2% هذا الأسبوع$/.test(go.head) && /^هدف الأسبوع\s*\$275\.00$/.test(go.month[0]) && /^يبقى\s*\$9\.40$/.test(go.month[1]) && /^تحقق في الاختبار\s*70–84%\s*من أسابيع الشراء$/.test(go.month[2]) && go.fill === 62 && go.from <= 1 && go.rows.length === 2 && /^S&P 500\s*جلسة 30 ديسمبر\s*نتيجته بعد الإغلاق\s*العقد\s*عند 7,390 فأعلى\s*ليلة إشارة\s*الدخول\s*عقدان معاً\s*الكلفة \$167\.00\s*الخروج\s*بإغلاق 30 ديسمبر$/.test(go.rows[0]) && /\+\$15\.60.*الخروج\s*دفع \$100\.00\s*بإغلاق 29 ديسمبر$/.test(go.rows[1])
      && /^أسبوع 21 ديسمبر\s*تحقق الهدف\s*\+10\.6%$/.test(go.months[0]) && /^أسبوع 14 ديسمبر\s*لم يتحقق الهدف\s*-62\.4%$/.test(go.months[1]) && /^أسبوع 7 ديسمبر\s*بلا شراء/.test(go.months[2]) && /تشتري بـ\s*85% من الرصيد.*تتوقف عند بلوغه وتبدأ مع الأسبوع التالي/.test(go.last) && go.over <= 1 && go.font >= 9.5 && go.align === "right",
    `${label}: ٦ط ‏D1180 «عقدا المؤشر بهدف أسبوعي»: هدفُ الأسبوع وما بقي منه بشريطه وكم تحقّق في الاختبار، وأوامرُها، والأسابيعُ السابقةُ بنتيجتها`, JSON.stringify(go));
  /* ‏D1174: القاعدةُ الأكبر — نموُّ الأسبوع والدورة، وأوامرُها، ونموُّ كلّ أسبوعٍ سبق، والدورةُ المنتهية */
  const bg = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-big"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null; const z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim()), li = q => [...c.querySelectorAll(`[data-role="${q}"] > li`)];
    return { aim: [...c.querySelectorAll(".sqb-aim > span")].length === 2 && [...c.querySelectorAll(".sqb-aim > span")].every(e => e.getBoundingClientRect().height < 26), head: t(c.querySelector("header, .su-fold-h")), week: [...c.querySelectorAll('[data-role="sqb-big-week"] > div')].map(t), rows: li("sqb-bigs").map(t), weeks: li("sqb-big-weeks").map(t), hue: li("sqb-big-weeks").map(e => getComputedStyle(e.querySelector(".e b")).color), past: li("sqb-rounds").map(t), way: li("sqb-big-way").map(e => e.dataset.on + ":" + t(e)), rate: t(c.querySelector('[data-role="sqb-big-week"] > div:nth-child(4)')),
      over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign }; });
  if (SHOTS) await page.locator('[data-role="sqb-big"]').screenshot({ path: `${SHOTS}/sqb-big-${theme}.png` }).catch(() => {});
  say(bg && /^عقدا المؤشر\s*الخطة المعتمدة\s*\$312\.40 من \$250\.00$/.test(bg.head) && /^هدف الأسبوع\s*\$326\.70\s*تحقّق \$297\.00\s*يبقى \$14\.30$/.test(bg.week[0]) && bg.aim && /^هذا الأسبوع\s*\+15\.7%$/.test(bg.week[1]) && /^هذه الدورة\s*\+25\.0%$/.test(bg.week[2]) && bg.rows.length === 3 && /نتيجته بعد الإغلاق\s*العقد\s*عند 7,360 فأعلى\s*ليلة إشارة.*الكلفة \$174\.00\s*الخروج\s*بإغلاق 30 ديسمبر$/.test(bg.rows[0]) && /جلسة 29 ديسمبر\s*\+\$61\.60.*إشارة QQQ.*الكلفة \$136\.00\s*الخروج\s*دفع \$200\.00/.test(bg.rows[1]) && /\+\$25\.60.*دفع \$200\.00/.test(bg.rows[2])
      && /^أسبوع 21 ديسمبر\s*\+14\.5%$/.test(bg.weeks[0]) && /^أسبوع 14 ديسمبر\s*-70\.2%$/.test(bg.weeks[1]) && bg.hue[0] !== bg.hue[1] && /نفد رصيدها · 16 ديسمبر\s*\$74\.60$/.test(bg.past[0]) && /^done:العقد\s*تحققت الإشارة$/.test(bg.way[0]) && /^done:الدخول\s*عقدان بـ\s*\$174\.00$/.test(bg.way[1]) && /^now:3?الخروج\s*ربح كامل عند 7,360 فأعلى، بإغلاق 30 ديسمبر$/.test(bg.way[2]) && /1\.7–4\.8%$/.test(bg.rate) && bg.over <= 1 && bg.font >= 9.5 && bg.align === "right",
    `${label}: ٦ي ‏D1174 «عقدا المؤشر»: خطواتُها الثلاثُ وأين هي منها (‏D1176)، وهدفُ الأسبوع وقد ارتفع بعد تحقّقه (‏D1179)، ونموُّ الأسبوع والدورة، وكلُّ أسبوعٍ سبق بنموّه ولونه، والدورةُ المنتهيةُ باقية`, JSON.stringify(bg));
  /* ‏D1218 · ‏D1220: عقدُ الشركات وخطّتُه بهدف 50٪ — باسم كلّ عقدٍ وثمنه وحاله، وقاعدتُه في سطرٍ، وقوّةُ السوق في آخر قراءة */
  const firm = key => page.evaluate(k => { const c = document.querySelector(`[data-role="sqb-${k}"]`), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null;
    const z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim());
    return { head: t(c.querySelector("header, .su-fold-h")), rows: [...c.querySelectorAll(`[data-role="sqb-${k}s"] li`)].map(t), last: t(c.querySelector(".su-exit")), over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign }; }, key);
  const fm = await firm("firm"), f5 = await firm("firm50");
  if (SHOTS) for (const k of ["firm", "firm50"]) await page.locator(`[data-role="sqb-${k}"]`).screenshot({ path: `${SHOTS}/sqb-${k}-${theme}.png` }).catch(() => {});
  say(fm && /^عقد شركة\s*\+\$16\.40 · رابحة 1 من 1$/.test(fm.head) && fm.rows.length === 2 && /BAC/.test(fm.rows[0]) && /الثمن \$184\.00\s*مفتوح$/.test(fm.rows[0]) && /CSCO/.test(fm.rows[1]) && /\+\$16\.40\s*بِيع بـ\s*\$205\.00$/.test(fm.rows[1])
    && /يُباع عند ربح 10%، وإلا قبل إغلاق الجلسة الثالثة\. قوة السوق في آخر قراءة 27، والشراء دون 30\.$/.test(fm.last) && fm.over <= 0 && fm.font >= 9.5 && /right|start/.test(fm.align), `‏D1218: عقدُ الشركات بعقوده وقاعدته وقوّة السوق [${theme}]`, JSON.stringify(fm));
  say(f5 && /^عقد شركة بهدف 50%\s*-\$71\.30 · رابحة 0 من 1$/.test(f5.head) && f5.rows.length === 2 && /MRK/.test(f5.rows[0]) && /الثمن \$152\.00\s*مفتوح$/.test(f5.rows[0]) && /-\$71\.30\s*بِيع بـ\s*\$42\.00$/.test(f5.rows[1])
    && /يُباع عند ربح 50%، وإلا قبل إغلاق الجلسة الثالثة\. نجاحه في الاختبار من 59% إلى 72%\. قوة السوق في آخر قراءة 27، والشراء دون 30\. صفقة مفتوحة\.$/.test(f5.last) && f5.over <= 0 && f5.font >= 9.5 && /right|start/.test(f5.align), `‏D1220: وعقدُها بهدف 50٪ في لوحةٍ وحدَها بدفتره ونجاحه المقيس [${theme}]`, JSON.stringify(f5));

  /* ‏D1154 · ‏D1156: الخطّةُ السريعة — مالُها من هدفها بشريطٍ بقدره وعلامةِ بدايتها، وأوامرُها، ودوراتُها؛ وبوتُ التدفّق المؤكَّد بلوحة الصيد نفسِها */
  await page.waitForTimeout(800);
  const fa = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-fast"]'), f = document.querySelector('[data-role="sqb-flow"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c || !f) return null;
    const bar = c.querySelector(".bk-run"), r = bar.getBoundingClientRect(), i = bar.querySelector("i").getBoundingClientRect(), m = bar.querySelector("em").getBoundingClientRect(), li = q => [...c.querySelectorAll(`[data-role="${q}"] > li`)].map(t);
    const z = [...c.querySelectorAll("*"), ...f.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim()), pl = [...c.querySelectorAll('[data-role="sqb-fasts"] .su-pl b')].map(e => getComputedStyle(e).color);
    return { head: t(c.querySelector("header, .su-fold-h")), fill: Math.round(i.width / r.width * 100), from: Math.round(Math.abs(i.right - r.right)), mark: Math.round((r.right - m.right) / r.width * 100), rows: li("sqb-fasts"), rounds: li("sqb-rounds"), last: t(c.querySelector(".su-exit")),
      flow: t(f), two: pl.length === 2 && pl[0] !== pl[1], over: Math.max(c.scrollWidth - c.clientWidth, f.scrollWidth - f.clientWidth), font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign, first: !!(c.compareDocumentPosition(f) & 4) }; });
  if (SHOTS) for (const k of ["fast", "flow"]) await page.locator(`[data-role="sqb-${k}"]`).screenshot({ path: `${SHOTS}/sqb-${k}-${theme}.png` }).catch(() => {});
  say(fa && /^الخطة السريعة\s*\$418\.40 من \$1,000\.00$/.test(fa.head) && fa.fill === 42 && fa.from <= 1 && fa.mark === 25 && fa.rows.length === 3 && /جلسة 30 ديسمبر\s*نتيجته بعد الإغلاق\s*العقد\s*عند 7,480 فأعلى\s*إغلاق المؤشر.*الكلفة \$66\.00/.test(fa.rows[0]) && /\+\$318\.40.*الكلفة \$72\.00.*دفع \$400\.00/.test(fa.rows[1])
      && /-\$72\.40.*لم يدفع/.test(fa.rows[2]) && /^الدورة 1\s*نفد رصيدها · 22 ديسمبر\s*\$26\.40$/.test(fa.rounds[0]) && /^الدورة 2: بقيت 17 من 21 جلسة لبلوغ الهدف/.test(fa.last) && fa.two && fa.over <= 1 && fa.font >= 9.5 && fa.align === "right",
    `${label}: ٦و ‏D1154 «الخطة السريعة»: رصيدُها من هدفها بشريطٍ بقدره، وأوامرُها، وما قبلها من دورات`, JSON.stringify(fa));
  say(fa && /^بوت التدفق المؤكد\s*\+\$278\.70 · رابحة 1 من 1.*الثمن \$90\.00\s*\+\$278\.70\s*بِيع بـ\s*\$370\.00.*يتفق المحور والأطر الزمنية كلها على الهبوط/.test(fa.flow) && fa.first, `${label}: ٦ز ‏D1156 «بوت التدفق المؤكد»: ثمنُه وما بِيع به وقاعدتُه`, fa && fa.flow);
  /* ‏D1122: مفتاحا الأمان في شاشة الحساب نفسِه — الربطُ والأوامرُ الآليّة */
  await to("rules");
  const sw = await page.evaluate(() => ({ link: document.querySelector('[data-role="sqb-link-toggle"] [role="switch"]')?.getAttribute("aria-checked") || "", on: document.querySelector('[data-role="su-broker"] [data-role="sqb-switch"] [data-role="sqb-on"]')?.getAttribute("data-on") || "",
    aria: document.querySelector('[data-role="sqb-toggle"] [role="switch"]')?.getAttribute("aria-checked") || "" }));
  await page.locator('[data-role="sqb-switch"] [data-role="sqb-toggle"] [role="switch"]').click().catch(() => {}); await page.waitForTimeout(700);
  say(sw.on === "1" && sw.aria === "true" && sw.link === "true" && posts.some(b => b.broker === false && b.market === "us"),
    `${label}: ٦ب ‏D1091 ‏D1122 مفتاحُ «أوامر صقر الآلية» في شاشة الحساب، و«إيقاف» يوقفها`, `${sw.on} · ${JSON.stringify(posts.slice(-1))}`);
  /* ‏D1233 (المالك: «ضع خيار لعدد العقود… للوسيط في الإعدادات») · ‏D1236: الإعدادُ نفسُه في شاشة الوسيط بعد الأمان */
  const lots = await page.evaluate(() => { const b = document.querySelector('[data-role="sqb"] [data-role="sq-lots"]'), sw = document.querySelector('[data-role="sqb-switch"]'), B = b ? [...b.querySelectorAll('button')] : [], r = B.map(e => e.getBoundingClientRect());
    return b && { n: b.querySelector('[data-role="sq-lots-auto"]').getAttribute("aria-pressed"), all: B.map(e => e.dataset.role).join(), after: !!(sw.compareDocumentPosition(b) & 4), min: Math.round(Math.min(...r.flatMap(x => [x.width, x.height]))), over: b.scrollWidth - b.clientWidth, row: r.every(x => Math.abs(x.top + x.height / 2 - r[0].top - r[0].height / 2) < 3) ? 1 : 2 }; });
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-lots-${theme}.png` }).catch(() => {});
  for (let i = 0; i < 2; i++) await page.locator('[data-role="sqb"] [data-role="sq-lots-n-up"]').click().catch(() => {}); await page.waitForTimeout(1100);
  say(lots && lots.n === "true" && lots.all === "sq-lots-auto,sq-lots-n-up,sq-lots-n-v,sq-lots-n-down" && lots.after && lots.min >= 32 && lots.over <= 0 && lots.row === 1 && posts.some(b => b.lots === 2 && b.market === "us"), `${label}: ٦ج ‏D1233 عددُ العقود في إعدادات الوسيط، ويُرسل إلى محفظة صقر نفسِها`, JSON.stringify(lots));
  SLEEVE_ON.v = true;
  await open("live"); await to("rules"); await page.locator('[data-role="sqb-link-toggle"] [role="switch"]').click().catch(() => {}); await page.waitForTimeout(800);
  const hd = await page.evaluate(() => { const t = s => (document.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(); return { state: t('[data-role="sqb-state"]'), row: t('[data-role="sqb-link"]'), on: t('[data-role="sqb-on"]'), re: document.querySelector('[data-role="sqb-refresh"]')?.disabled, off: document.querySelector('[data-role="sqb-toggle"] [role="switch"]')?.disabled, over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; });
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-held-${theme}.png` }).catch(() => {});
  say(posts.some(x => x.link === false) && hd.state === "مفصول بطلبك" && /مفصول منذ \d\d:\d\d\. ادخل حسابك بنفسك، ثم أعد الربط/.test(hd.row) && /متوقفة حتى يعود الربط/.test(hd.on) && hd.re === true && hd.off === true && hd.over <= 1, `${label}: ٩ ‏D1122 فكُّ الربط: يُقال «مفصول بطلبك» ووقتُه، والأوامرُ متوقّفةٌ معه`, JSON.stringify(hd));
  await page.locator('[data-role="sqb-link-toggle"] [role="switch"]').click().catch(() => {}); await page.waitForTimeout(800);
  const rl = await page.evaluate(() => ({ state: document.querySelector('[data-role="sqb-state"]')?.textContent?.trim(), link: document.querySelector('[data-role="sqb-link-toggle"] [role="switch"]')?.getAttribute("aria-checked") }));
  say(posts.some(x => x.link === true) && rl.link === "true" && rl.state !== "مفصول بطلبك", `${label}: ٩ب وإعادتُه بالمفتاح نفسِه`, JSON.stringify(rl));

  /* ‏D1127: التصميمُ بتبويباته الثلاثة */
  const look = () => page.evaluate(() => {
    const c = document.querySelector('[data-role="sqb"]'), g = s => c.querySelector(s), cs = (s, p) => getComputedStyle(g(s), p), box = s => g(s)?.getBoundingClientRect();
    const sizes = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim()).map(e => parseFloat(getComputedStyle(e).fontSize));
    const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true }), px = s => { cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data].slice(0, 3); };
    const lum = v => { const f = v.map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
    const on = lum(px(cs('[data-role="sqb-card"]').color)), root = getComputedStyle(document.documentElement), ends = ["--brand-a", "--brand-b"].map(t => (on + .05) / (lum(px(root.getPropertyValue(t).trim())) + .05));
    const card = box('[data-role="sqb-card"]'), nav = box('[data-role="sq-nav-main"]'), pane = box('[data-role="sqb-pane"]');
    return { state: c.dataset.state, tab: c.dataset.tab, tabs: [...c.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(b => b.textContent.trim()).join(), has: ["figs", "now", "drill", "pending", "today", "sleeves", "switch", "facts", "records"].filter(k => g(`[data-role="sqb-${k}"]`)).join(),
      pulse: g('[data-role="sqb-card"]').getAnimations({ subtree: true }).filter(a => a.effect.getTiming().iterations === Infinity).length, cut: cs('[data-role="sqb-wire"] i').transform, sleep: cs('[data-role="sqb-card"]', "::before").filter, wire: Math.round(box(".bk-fold").height),
      big: parseFloat(cs('[data-role="sqb-fig"][data-k="net"] b').fontSize), max: Math.max(...sizes), ends: Math.min(...ends), bird: !!g('[data-role="sqb-wire"] [data-role="sq-emblem"]'), split: g('[data-role="sqb-split"]')?.textContent.replace(/\s+/g, " ").trim() || "", bar: g('[data-role="sqb-split"] i')?.style.width || "",
      side: card.left >= nav.right && card.left >= pane.right, stack: nav.bottom <= card.top && card.bottom <= pane.top + 1, facts: g('[data-role="sqb-facts"]')?.textContent.replace(/\s+/g, " ").trim() || "" };
  });
  await open("live"); await page.waitForTimeout(700); const v1 = await look();
  await to("trade"); const vt = await look(); await to("rules"); const vr = await look();
  await page.locator('[data-role="sqb-link-toggle"] [role="switch"]').click().catch(() => {}); await to("dash"); await page.waitForTimeout(700); const v2 = await look();
  await to("rules"); await page.locator('[data-role="sqb-link-toggle"] [role="switch"]').click().catch(() => {}); await page.waitForTimeout(500);
  await open("small"); const v3 = await look();
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-small-${theme}.png` }).catch(() => {});
  await page.emulateMedia({ reducedMotion: "reduce" }); const v4 = await look(); await page.emulateMedia({ reducedMotion: "no-preference" });
  say(v1.state === "live" && v1.pulse === 0 && v1.cut === "none" && v1.bird && v2.state === "held" && v2.pulse === 0 && /matrix\(0\.45/.test(v2.cut) && /saturate/.test(v2.sleep) && v4.pulse === 0,
    `${label}: ١٠ ‏D1127 ‏D1168 الربطُ مرسومٌ بين صقر والوسيط: ساكنٌ وهو قائم بلا حركةٍ دائمة، وينقطع وتخفت البطاقةُ وهو مفصول`, JSON.stringify([v1.pulse, v1.cut, v2.state, v2.cut, v2.sleep, v4.pulse]));
  say(v1.big === v1.max && v1.big >= 34 && v1.ends >= 4.5 && !v1.split && /نقد 66\.7%\s*مراكز 33\.3%/.test(v3.split) && /^66\.6/.test(v3.bar),
    `${label}: ١٠ب والرصيدُ أكبرُ ما في الشاشة وتباينُه ≥ 4.5 على طرفَي التدرّج، وقسمةُ النقد والمراكز متى كان لها نصيب`, JSON.stringify([v1.big, v1.max, +v1.ends.toFixed(1), v3.split, v3.bar]));
  const wide = vp.width > 1000;
  say(v1.tabs === "المحفظة,الصفقات,الإعدادات" && v1.has === "figs,now,drill" && vt.has === "pending,today,sleeves" && vr.has === "switch,facts,records" /* ‏D1259 */ && /نوع الحساب\s*تجريبي.*الصلاحية\s*قراءة فقط/.test(vr.facts)
      && v1.wire > 40 && (wide ? v1.side && vt.wire === v1.wire : v1.stack && vt.wire < 12 && vt.big < v1.big),
    `${label}: ١٠ج (المالك: «رتّبها كالبقية بثلاث تبويبات») لكلّ تبويبٍ ما يخصّه، ${wide ? "والبطاقةُ كاملةٌ بجانبها" : "والبطاقةُ مختصرةٌ في غير «المحفظة»"}`, JSON.stringify([v1.tabs, v1.has, vt.has, vr.has, vr.facts, v1.wire, vt.wire, v1.big, vt.big, v1.side, v1.stack]));

  /* ‏D1168: البطاقةُ ثابتة — ساعةٌ يُقدّمها الفاحصُ فتقع القراءاتُ الدوريةُ (كلَّ ثلاثين ثانية) أمامه: أثناءَ القراءة، وبعدها بأرقامٍ أخرى، وبعد قراءةٍ فاتت، وبعد ثلاث دقائق */
  {
    mode = "steady"; PLANS.v = PLANS0;
    const p2 = await ctx.newPage(); p2.setDefaultTimeout(6000);
    await p2.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_tab", "dash"); localStorage.setItem("sp_saqr_market", "us"); localStorage.setItem("sp_saqr_book", "broker"); } catch { /* */ } });
    await p2.route("**/api/v1/**", wire); await p2.clock.install({ time: new Date(now) });
    await p2.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await p2.locator('[data-role="sqb-card"]').waitFor({ timeout: 15000 }).catch(() => {}); await p2.clock.runFor(1500);
    await p2.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
    const see = () => p2.evaluate(() => { const c = document.querySelector('[data-role="sqb-card"]'); if (!c) return null; const o = c.getBoundingClientRect(), b = c.querySelector('[data-role="sqb-refresh"]');
      const at = s => { const r = c.querySelector(s).getBoundingClientRect(); return [r.right - o.right, r.top - o.top, r.height].map(x => Math.round(x)).join(); };
      return { place: [Math.round(o.width), Math.round(o.height), ...['[data-role="sqb-name"]', '[data-role="sqb-at"]', '[data-role="sqb-refresh"]', '[data-k="net"] b', '[data-k="day"]', '[data-k="day"] b', '[data-role="sqb-wire"]', '[data-role="sqb-state"]', '.bk-node:first-child', '.bk-node:last-child'].map(at)].join(" "),
        btn: `${b.disabled ? "معطّل" : "حيّ"} ${getComputedStyle(b).opacity} ${b.querySelector(".spin") ? "يدور" : "ساكن"}`, state: document.querySelector('[data-role="sqb"]').dataset.state, day: c.querySelector('[data-role="sqb-pnl"]').textContent.trim(), ro: c.querySelector('[data-role="sqb-ro"]') ? 1 : 0 }; });
    const beat = async ms => { const g = gets.n; await p2.clock.runFor(ms); for (let i = 0; i < 30 && gets.n === g; i++) await p2.waitForTimeout(50); await p2.waitForTimeout(250); await p2.clock.runFor(700); };
    /* موضعُ البداية بعد اكتمال الظهور: حركةُ CSS بالزمن الحقيقيّ لا بساعة الصفحة المصنوعة — فقراءةٌ في وسطها ترى «متّصل» أدنى ببكسلين */
    for (let i = 0; i < 60 && await p2.evaluate(() => (document.querySelector('[data-role="sqb-card"]')?.getAnimations({ subtree: true }) || []).some(a => a.playState === "running" && a.effect.getTiming().iterations !== Infinity)); i++) await p2.waitForTimeout(50);
    const s0 = await see(); let free; hold.p = new Promise(z => { free = z; }); mode = "swing";
    await beat(30000); const s1 = await see(); free(); hold.p = null; await p2.waitForTimeout(300); await p2.clock.runFor(700); const s2 = await see();
    mode = "miss"; await beat(30000); const s3 = await see(); for (let i = 0; i < 6; i++) await beat(30000); const s4 = await see();
    say(s0 && s0.state === "live" && s0.day === "+$12.50" && s1.btn === "حيّ 1 ساكن" && s1.place === s0.place && s2.day === "-$11,234.56" && s2.place === s0.place && s2.state === "live",
      `${label}: ١١ ‏D1168 القراءةُ الدوريةُ صامتة: لا يتحرّك في البطاقة موضعٌ ولا يبهت زرُّها، والأرقامُ تتبدّل في مكانها`, JSON.stringify([s0, s1, s2]));
    say(s3 && s3.state === "live" && s3.place === s0.place && s3.day === "-$11,234.56" && s4.state === "down", `${label}: ١١ب وقراءةٌ واحدةٌ فاتت لا تقلب البطاقة، وبعد ثلاث دقائقَ يُقال «غير متّصل»`, JSON.stringify([s3 && [s3.state, s3.day, s3.place === s0.place], s4 && s4.state]));
    const mk = await page.evaluate(() => { const c = document.querySelector('[data-role="sqb-card"]'), m = c.querySelector('[data-role="ibkr-mark"]'), cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
      const px = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; }, lum = v => { const f = v.slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
      const root = getComputedStyle(document.documentElement), tk = t => lum(px(root.getPropertyValue(t).trim())), k = (a, b) => (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
      const glass = e => { const s = getComputedStyle(e); return [s.backgroundColor, s.borderTopColor, s.borderTopWidth].join(); }, btn = glass(c.querySelector('[data-role="sqb-refresh"]'));
      return { red: getComputedStyle(m.querySelector(".ibk-r")).fill, ink: getComputedStyle(m.querySelector("stop")).stopColor, rim: getComputedStyle(m.querySelector(".ibk-line")).stroke, svg: m.querySelectorAll("path, circle").length, web: m.querySelectorAll("img, image, use").length, name: m.getAttribute("aria-label"),
        glass: [...c.querySelectorAll(".bk-node")].filter(e => glass(e) === btn).length,
        black: [c, ...c.querySelectorAll("*")].filter(e => { const b = px(getComputedStyle(e).backgroundColor); return b[3] > 200 && lum(b) < .03; }).map(e => e.className).join(), tone: Math.min(...["--pos-chip", "--neg-chip"].map(t => k(tk(t), 1))),
        day: (e => { if (!e) return ""; const [r, g, b] = px(getComputedStyle(e).backgroundColor), t = px(getComputedStyle(e).color); return `${t.slice(0, 3).every(x => x === 255) ? "أبيض" : "؟"} على ${g > 100 && r < 40 && b < 90 ? "أخضر" : r > 200 && g < 60 && b < 60 ? "أحمر" : [r, g, b]}`; })(c.querySelector(".bk-day .pos, .bk-day .neg")) }; });
    say(mk.red === "rgb(216, 18, 34)" && mk.ink === "rgb(16, 16, 16)" && mk.rim === "rgb(255, 255, 255)" && mk.name === "Interactive Brokers" && mk.svg === 6 && mk.web === 0 && mk.glass === 2 && mk.black === "" && mk.tone >= 4.5 && /^أبيض على (أخضر|أحمر)$/.test(mk.day),
      `${label}: ١١ج شعارُ الوسيط بأحمره وأسوده مرسوماً في التطبيق بحدٍّ أبيض، وأرضيّةُ الأيقونتين أرضيّةُ زرّ «تحديث» نفسُها، ولا خلفيّةَ سوداءَ في البطاقة، وربحُ اليوم وخسارتُه بالأبيض على أخضرَ وأحمرَ صريحين ≥ 4.5 — لا ورديّ (D1206)`, JSON.stringify(mk));
    const lg = await page.evaluate(() => ["pos", "nights", "hunts", "cvds", "goals", "bigs", "fasts"].map(k => { const li = [...document.querySelectorAll(`[data-role="sqb-${k}"] > li`)]; return `${k}:${li.length && li.every(x => x.querySelector(".co-logo")) ? li.length : "ناقص"}`; }).join(" "));
    say(!/ناقص/.test(lg), `${label}: ١١د كلُّ سطرٍ في قوائم الحساب بشعار أصله`, lg);
    const c0 = await readPlans(p2);
    if (SHOTS) await p2.locator('[data-role="sqb-plans"]').screenshot({ path: `${SHOTS}/sqb-plans0-${theme}.png` }).catch(() => {});
    say(c0 && /^صيد العقود الرخيصة\s*أُوقف الشراء · رابحة 1 من 2\s*\$259\.63\s*\+\$9\.63$/.test(c0.rows[6]) && /^الخطة السريعة\s*بانتظار أول صفقة\s*\$250\.00$/.test(c0.rows[0]) && /^CVD D7M\s*الأخضر\s*أول صفقة مفتوحة\s*\$250\.00$/.test(c0.rows[1]) && c0.hue === "بداية,بداية,بداية,بداية,بداية,بداية,ربح" && c0.over <= 1,
      `${label}: ١٢ب وما لم تُحسم له صفقةٌ يقول حالَه برصيد بدايته، بلا ربحٍ ولا خسارة`, JSON.stringify(c0 && c0.rows));
    await p2.close(); PLANS.v = PLANS1;
  }

  /* ‏D1101: الحسابُ الأساسيّ */
  const nm = () => page.evaluate(() => ({ name: document.querySelector('[data-role="sqb-name"]')?.textContent?.trim() || "", ask: document.querySelector('[data-role="sqb-approve"]')?.textContent?.trim() || "",
    ro: document.querySelector('[data-role="sqb-ro"]')?.textContent?.trim() || "", over: document.documentElement.scrollWidth - document.documentElement.clientWidth }));
  await open("live");                                               // عودةٌ من «الإعدادات» إلى تبويب الوسيط
  const n0 = await nm();
  await open("main");
  const n1 = await nm(); await to("rules");
  const sw1 = await page.locator('[data-role="sqb-on"]').count(), lk1 = await page.locator('[data-role="sqb-link-toggle"]').count();
  await open("wait");
  const n2 = await nm();
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-wait-${theme}.png` }).catch(() => {});
  say(n0.name === "حساب IBKR التجريبي" && !n0.ask && n1.name === "حساب IBKR الأساسي" && n1.ro === "قراءةٌ فقط" && !n1.ask && sw1 === 0 && lk1 === 1 && n2.ask === "اضغط «تحديث»، ثم وافق على الدخول في تطبيق IBKR على جوالك." && n2.over <= 1,
    `${label}: ٨ ‏D1101 «الأساسي» باسمه وقراءةً بلا مفتاح أوامر، وانتظارُ موافقة الجوال يُقال`, `${JSON.stringify([n0, n1, n2])} · مفتاح ${sw1}`);

  await open("down");
  const c = await read();
  if (SHOTS) await page.locator('[data-role="sqb"]').screenshot({ path: `${SHOTS}/sqb-down-${theme}.png` }).catch(() => {});
  say(books === "us,broker", `${label}: ٣أ المنقطعُ مربوطٌ — فشاشتُه باقيةٌ وتقول حالَه`, books);
  say(c.has && c.live === "0" && c.state === "غير متّصل" && c.err === "" && /آخر قراءة/.test(c.at) && c.figs.net?.includes("1,015,725"),
    `${label}: ٣ ‏D1091 منقطع: «غير متّصل» في صفّ العنوان بلا جملة خطأ، وآخرُ قراءةٍ موسومةٌ بوقتها`, `${c.state} · ${c.err.slice(0, 40)} · ${c.at}`);
  await page.locator('[data-role="sqb-refresh"]').click().catch(() => {}); await page.waitForTimeout(800);
  const w = await page.evaluate(() => document.querySelector('[data-role="sqb-state"]')?.textContent?.trim() || "");
  say(posts.some(x => x.reconnect) && w === "يعيد الاتصال…",
    `${label}: ٧ب ‏D1091 منقطعٌ ⇒ «تحديث» يعيد البوّابةَ ويقول «يعيد الاتصال…»`, `${w} · ${JSON.stringify(posts.slice(-1))}`);

  market = "sa";
  await page.addInitScript(() => { try { localStorage.setItem("sp_saqr_market", "sa"); } catch { /* */ } });
  await open("live");
  const d = await read();
  say(!d.has && !books && !subs.includes("الوسيط"), `${label}: ١ب في صقر السعوديّ لا بطاقةَ ولا تبويب`, `${d.has ? "ظهرت · " : ""}${subs.join()}`);
  say(!errs.length, `${label}: بلا خطأٍ في الصفحة`, errs.join(" · "));
  await ctx.close();
}
await browser.close(); stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
