// ─────────────────────────────────────────────────────────────────────────
// D1104 · D1105 — لوحةُ صقر الأمريكيّ (المالك 2026-12-22: «أريد التبويباتِ بواجهةٍ بسيطةٍ جديدةٍ ونظيفةٍ وواضحة، وواجهةَ الصفقات لوحةً احترافيّة…
// عناوينُ الفونيكس الدائريّة كثيرةٌ وعشوائية، أريده قلبَ صقر الحقيقيَّ النابض»؛ و«الأهداف… تبدأ من ‎+30٪ وبلا حدودٍ للنسبة العليا»):
//  ١ صفُّ تبويباتٍ واحد (المحفظة · الصفقات · الإعدادات — و‏D1121 «حساب الوسيط» في المبدّل لا فيه)، يُفتح على «المحفظة»، وما حُفظ من تبويبٍ قديمٍ يُفتح على ما يحوي محتواه
//  ٢ القلب: جناحان يمتلئ كلٌّ بقدر ما بقي حتى نقطة شرائه، بأرقام الخادم وحدها — لا كلماتِ ولا أيقوناتِ حوله
//  ٣ «المحفظة»: القيمةُ وصافي الربح، وسلّمُ الأهداف من أوّل درجةٍ لم تُبلغ، وهدفا الأسبوع والشهر بالدولار وعنوانُ كلٍّ في سطر، والأسابيعُ بألوانها، وستّةُ أرقام
//  ٤ «الصفقات»: ما يرصده ونقطةُ شرائه، والمركزُ، والمغلقةُ تُفتح على تفصيلها، والسجلُّ مطويّ — ولا سطورَ للمسارات الموقوفة
//  ٥ «الإعدادات»: العاملان بمفتاحيهما، والأربعةُ الموقوفةُ داخل «خيارات إضافية» المطويّة
//  ٦ أحوالُ القلب: ينتظر · اقترب · أمرٌ قيد التنفيذ · يحتفظ (بربحه أو خسارته) · متوقف · تعذّرت القراءة — ونبضُه يسرع ويسكن معها
//  ٧ مركزُ النطاق بخطواته الثلاث وربحه وخسارته ووقت حسمه بلا «إدارة»، ومركزُ الارتداد بإدارته ورسمه (والبطاقةُ نفسُها حارسُها ‏deal_card_d1215)
//  ٨ المظهران والحاسوبُ والجوال: لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيض، والحركةُ بانسيابٍ تسكن مع تقليلها — والسعوديُّ على لوحته
//  ٩ ‏D1106 · ‏D1155 «كشف الحساب»: مطويٌّ في «الإعدادات» لا في «الصفقات»، بأربع فترات، يُصدَر ويُفتح ويُعاد فتحُه، وما تعذّر يُقال بسببه
//  ١١ ‏D1170 (المالك 2026-12-24: «اعطِ محفظة صقر نفس الحركة، لوحة مقارنة وخطط متعددة»): اللوحةُ في «المحفظة» وتفصيلُها المطويُّ في «الصفقات»
//  ١٠ ‏D1168 (المالك 2026-12-24: «اجعل محفظة صقر تظهر ايقونات مثل محفظة الوسيط لاعطاء هوية بصرية اجمل»): شعارُ الأصل لكلّ سطرٍ يُرصد أو أُغلق، وأيقونةٌ لكلّ رقمٍ ومسار
//    node scripts/audit/saqr_us_d1104.mjs        (‏SHOTS=مجلّد لحفظ الصور)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5404;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّحُ أو playwright غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(0); }

let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const SHOTS = process.env.SHOTS;
const H = 3600e3, D = 864e5, now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00";
const nyDay = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" });
const SES = o => ({ us: { market: "us", state: o ? "open" : "closed", label: o ? "مفتوح" : "مغلق", detail: "", next: iso(now + (o ? 2 : 9) * H) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * H) } });
const PUT = { id: "c1", kind: "option", contract: "SPY261218P00717000", symbol: "SPY", type: "put", strike: 717, expiry: "2026-12-18", qty: 1, entry_px: 1.33, cost: 133.65, opened: "2026-12-18T15:10:00+00:00", stop: 0, peak: 1.33,
  bid: 0.01, S: 731, why: [], src: "saqr", auto: true, fwd: true, value: 0, pl: -133.30, pl_pct: -99.7, exit_px: 0.01, proceeds: 0.35, closed: "2026-12-18T20:45:00+00:00", reason: "expiry", reason_ar: "يومُ الانتهاء" };
const DIP = { id: "d1", kind: "stock", contract: "TQQQ", symbol: "TQQQ", type: "stock", strike: null, expiry: null, qty: 8, entry_px: 49.42, cost: 395.71, opened: iso(now - 3 * D), stop: 0, peak: 52, bid: 51.88, ask: 51.9, S: 51.89,
  why: [], src: "saqr", auto: true, dip: true, mode: "panic", idx: "QQQ", n: 1, managed: true, value: 415.04, pl: 18.98, pl_pct: 4.8 };
const RNG = { id: "r1", kind: "option", name: "بين 7,370 و7,440", contract: "XSPBW 2026-12-23 737C 744P", symbol: "S&P 500", type: "range", strike: null, expiry: "2026-12-23", qty: 1, entry_px: 1.51, cost: 151.36, opened: iso(now - 0.7 * D),
  stop: 0, peak: 1.6, bid: 1.62, S: 7412.3, why: [], src: "saqr", auto: true, managed: true, rng: true, sides: [{ right: "C", k: 737, px: 0.8 }, { right: "P", k: 744, px: 0.71 }], win: 48.64, loss: -51.36, close: iso(now + 5 * H),
  value: 162, pl: 10.64, pl_pct: 7.0, bk: { state: "held", fill_px: 1.51 } };
const ONE = { ...RNG, id: "r2", name: "عند 7,260 فأعلى", contract: "XSP 2026-12-23 726/725P", entry_px: 0.86, cost: 86.18, bid: 0.9, sides: [{ right: "C", k: 726, px: 0.86, w: 1 }], win: 13.82, loss: -86.18, value: 90, pl: 3.82, pl_pct: 4.4, bk: { state: "held", fill_px: 0.86 } };   // ‏D1115 · ‏D1139
const IDX = (q = 677.21, y = 731.23) => ({ QQQ: { px: q, avg: 687.93, gap: -1.56, up: false, buy_at: 614.62, fund: "TQQQ" }, SPY: { px: y, avg: 736.47, gap: -0.71, up: false, buy_at: 665.58, fund: "UPRO" } });
const dipM = m => { const b = { date: nyDay, at: iso(now - 3e5), next_at: "23:50", done: false, err: null, why: "", idx: IDX(), next: null, order: null };
  return m === "order" ? { ...b, idx: IDX(611.4, 676.9), done: true, do: "open", order: { side: "BUY", qty: 8, fund: "TQQQ", lmt: 50.12 } } : m === "fault" ? { ...b, err: "لم تصل أسعار QQQ في وقتها." } : b; };
const rngM = m => { const b = { date: nyDay, at: iso(now - 3e5), err: null, px: 7349.16, line: 7405.98, avg: 7385.1, top: 7405.98, next: null, last: null, order: null };
  return m === "near" ? { ...b, px: 7391.4 } : m === "holiday" ? { ...b, next: { from: "2026-12-23", date: nyDay, skip: true, at: "20:55", px: b.px, line: b.line, avg: b.avg, top: b.top } } : m === "rngorder" ? { ...b, px: 7412.31, done: true, do: "order", order: { qty: 1, name: "بين 7,370 و7,440", exp: "2026-12-23", cost: 157 } } : b; };
const goal = (pct, was, next, x = {}) => ({ pct, was, next, value: 1300, left: 433.3, ...x });
const ST = (m, mode, set) => {
  const rh = mode === "rnghold" || mode === "rngred" || mode === "rngone", pos = mode === "rngone" ? [ONE] : rh ? [mode === "rngred" ? { ...RNG, bid: 1.3, value: 130, pl: -21.36, pl_pct: -14.1 } : RNG] : mode === "hold" ? [DIP] : [], many = mode === "many", cash = rh ? 715.34 : mode === "hold" ? 470.99 : many ? 1386 : 866.70, eq = +(cash + (pos[0]?.value || 0)).toFixed(2);
  const base = { market: m, ccy: m === "sa" ? "SAR" : "USD", on: true, capital: 1000, goal: 100000, cash, equity: eq, pl: +(eq - 1000).toFixed(2), pl_pct: +((eq / 1000 - 1) * 100).toFixed(1), progress: 1, started: "2026-12-17T18:59:17+00:00",
    positions: pos, closed: [PUT], n_closed: 1, wins: 0, losses: 1, win_rate: 0, realized: -133.3, fees: 1.3, today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null },
    equity_curve: [["2026-12-17T19:00", 1000], ["2026-12-18T17:00", 930], ["2026-12-18T20:45", 866.7], ["2026-12-21T20:00", many ? 1386 : 866.7]], signals: [], gates: [],
    log: [{ at: "2026-12-18T20:45:00+00:00", kind: "sell", text: "بيع 1 × SPY Put 717 بسعر 0.01." }, { at: "2026-12-18T15:10:00+00:00", kind: "buy", text: "شراء 1 × SPY Put 717 بسعر 1.33." }],
    settings: { per_trade: 1500, mode: "balanced", auto: false, dip: true, rng: true, gap: false, trend: false, fwd: false, vol: false, broker: true, ...set, ...(mode === "off" ? { dip: false, rng: false } : {}) },
    orders: [], day: null, session: null, last_cycle: iso(now - 3e5), last_check: iso(now - 3e5), health: {}, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null }, tier: { frac: 0.3, seats: 1 },
    rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [150, 430], tiers: [[500, 0.5, 2]] }, path_caps: { dip: { full: 200, mode: "scale" }, rng: { full: 400, mode: "gate" }, fwd: { full: 800, mode: "scale" }, gap: { full: 800, mode: "scale" }, vol: { full: 1000, mode: "gate" }, trend: { full: 6000, mode: "gate" } } };
  if (m === "sa") return { ...base, positions: [], closed: [], n_closed: 0, settings: { hi52: true }, path_caps: { hi52: { full: 10000, mode: "scale" } } };
  return { ...base, dip: dipM(mode), rng: rngM(mode), sleeves: { on: true, paused: false, why: null, last_err: null, main: { sent: 0, filled: 0, unfilled: 0, closed: 0, wins: 0, pl: 0, open: 0, slip: [] }, labs: {}, drill: { clean: 0, need: 10, done: false, why: null }, plans: EXEC }, plans: mode === "gated" ? GATED : PLANS,
    weeks: [{ from: "2026-12-14", to: "2026-12-18", pct: -13.33, pl: -133.3 }, { from: "2026-12-21", to: "2026-12-25", pct: many ? 59.9 : 0, pl: 0, now: true }],
    goals: many ? { total: goal(38.6, 30, 50, { value: 1500, left: 114, steps: [50, 100, 200, 300, 500, 1000] }), week: goal(30.2, 21, 33.1, { value: 1416.9, left: 30.9 }), month: goal(9.2, 8, 15), day: { pct: 33.1, was: 30, next: 50, n: 1, open: false } }
      : { total: goal(-13.33, 0, 30, { steps: [30, 50, 100, 200, 300, 500] }), week: goal(0, 0, 10, { value: 953.37, left: 86.67 }), month: goal(-13.33, 0, 8, { value: 1080, left: 213.3 }), day: rh ? { pct: 7.03, was: 0, next: 30, n: 1, open: true } : { pct: null, was: 0, next: 30, n: 0, open: false } } };
};
/* ‏D1170: خططُ محفظة صقر بسعر السوق، ورصيدُها عند الوسيط متى تداول بها */
const plan = (key, value, n = 0, wins = 0, o = {}) => ({ key, value, pl: +(value - 250).toFixed(2), n, wins, open: 0, cycle: 1, hit: 0, short: 0, unknown: 0, ...o });
const PLANS = { plans: { start: 250, goal: 1000, rows: [plan("fast", 310.6, 1, 1, { open: 1 }), plan("own", 250), plan("green", 250), plan("flow", 184.7, 1, 0), plan("red", 250), plan("goal", 270.9, 2, 2), plan("big", 250), plan("hunt", 259.63, 2, 1, { short: 1, off: true })] },
  big: { n: 1, value: 250, start: 250, goal: 1000, share: 0.85, lead: 0.6, ladder: [[500, 0.6], [1000, 0.4], [2500, 0.3], [5000, 0.2], [10000, 0.1]], rate: [1.7, 4.8], aim: { value: 275, left: 25, was: null }, on: false, why: null, week: 0, pct: 0, weeks: [], past: [], rows: [] },
  weekly: { n: 1, value: 270.9, start: 250, goal: 1000, share: 0.85, odds: [70, 84], on: true, why: "تحقق هدف الأسبوع، ويعود الشراء مع الأسبوع القادم.", week: { base: 245, aim: 269.5, pct: 10.57, left: 0, hit: true }, weeks: [], past: [], rows: [{ date: "2026-12-28", exp: "2026-12-29", k: 7370, w: 1, qty: 1, state: "done", px: 0.82, paid: 100, pl: 15.6 }] },
  fast: { n: 1, value: 310.6, start: 250, goal: 1000, days: 21, left: 19, on: true, why: null, done: 1, won: 1, past: [], rows: [{ date: "2026-12-29", exp: "2026-12-30", k: 7440, w: 1, qty: 1, state: "held", px: 0.71, paid: null, pl: null }, { date: "2026-12-28", exp: "2026-12-29", k: 7430, w: 3, qty: 1, state: "done", px: 2.37, paid: 300, pl: 60.6 }] },
  cvd: { n: 1, start: 250, value: 250, green: { n: 0, wins: 0, pl: 0 }, red: { n: 0, wins: 0, pl: 0 }, why: null, past: [], rows: [] },
  flow_put: { n: 1, wins: 0, pl: -65.3, rows: [{ date: "2026-12-28", sym: "SPY", type: "put", strike: 739, expiry: "2026-12-28", state: "closed", px: 0.64, out: 0, end: true, pl: -65.3 }] },
  hunt: { n: 2, wins: 1, pl: 9.63, off: "2026-12-25", rows: [{ date: "2026-12-29", sym: "ANT", type: "call", strike: 160, expiry: "2026-12-31", state: "closed", px: 1.35, out: 2.03, end: false, pl: 66.63 }, { date: "2026-12-28", sym: "NVDA", type: "put", strike: 180, expiry: "2026-12-31", state: "closed", px: 1.8, out: 1.24, end: false, pl: -57 }] } };
const BUY = { n: 1, value: 269.42, start: 250, goal: 1000, share: 0.85, rate: [1.7, 3.1], on: true, why: null, week: 7.8, pct: 7.8, weeks: [], past: [],
  rows: [{ date: "2026-12-29", exp: "2026-12-30", k: 7360, w: 0, qty: 2, state: "held", px: 0.89, paid: null, pl: null }, { date: "2026-12-28", exp: "2026-12-29", k: 7350, w: 0, qty: 2, state: "done", px: 0.88, paid: 200, pl: 19.42 }] };   // ‏D1205
const DAY = { n: 2, wins: 1, pl: 21.4, value: 271.4, start: 250, why: "صفقة مفتوحة.", side: ["11:07", "put", 89], rows: [
  { date: "2026-12-29", sym: "QQQ", type: "put", strike: 701, expiry: "2026-12-30", state: "open", px: 1.88, out: null, pl: null }, { date: "2026-12-28", sym: "QQQ", type: "call", strike: 708, expiry: "2026-12-29", state: "closed", px: 1.74, out: 2.46, pl: 70.7 }] };   // ‏D1230
const GATED = { plans: { ...PLANS.plans, rows: [...PLANS.plans.rows.filter(r => ["own", "goal", "big"].includes(r.key)), plan("buy", 269.42, 1, 1, { open: 1 }), plan("day", 271.4, 2, 1, { open: 1 })] }, buy: BUY, day: DAY, big: { ...PLANS.big, share: 0.6, value: 512.4 }, weekly: PLANS.weekly, fast: null, cvd: null, flow_put: null, hunt: null };   // ‏D1185: كما تصل بعد إيقاف ما لم ينجح
const EXEC = { start: 250, goal: 1000, rows: [plan("fast", 304.2, 1, 1), plan("hunt", 250), plan("green", 250), plan("red", 250), plan("flow", 250)] };
const BK = { linked: true, connected: true, stale: null, err: null, health: { readonly: false, live: false }, snapshot: { account: "DU•••30", paper: true, ccy: "USD", at: iso(now - 4e4), summary: { NetLiquidation: 1015842.87, TotalCashValue: 1014179.79, BuyingPower: 4056719.15, UnrealizedPnL: 0, RealizedPnL: 0 },
  pnl: { daily: 0, unreal: 0, real: 0 }, positions: [{ sym: "XSPBW", sec: "OPT", right: "C", strike: 737, expiry: "20261223", mult: 100, conId: 1, local: "x", ccy: "USD", qty: 1, avg: 80.18, px: 0.86, mv: 86, upnl: 5.82, rpnl: 0 }], orders: [], fills: [], history: [] } };

const browser = await chromium.launch({ executablePath: CHROME });
const DESK = { width: 1366, height: 900 }, PHONE = { width: 390, height: 844 }, SMALL = { width: 360, height: 780 };
async function scene({ vp, theme, mode = "now", open = false, linked = true, tab = null, still = false, stmt = null }, fn) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: still ? "reduce" : "no-preference" });
  const page = await ctx.newPage(), errs = [], posts = [];
  let set = {}, stmts = stmt || [];
  page.setDefaultTimeout(8000);
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(([th, t]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_theme", th); localStorage.setItem("sp_saqr_market", "us"); if (t) localStorage.setItem("sp_saqr_tab", t); } catch { /* */ } }, [theme, tab]);
  await page.route(u => !/^(localhost|127\.0\.0\.1)$/.test(u.hostname) && u.protocol.startsWith("http"), r => r.abort());
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = u.searchParams.get("market") === "sa" ? "sa" : "us";
    if (p === "/market/saqr/settings") { const b = JSON.parse(r.request().postData() || "{}"); posts.push(b); const { market, ...x } = b; set = { ...set, ...x }; return r.fulfill(body(ST("us", mode, set))); }
    if (p === "/market/saqr/broker") return r.fulfill(body(linked ? BK : { linked: false, connected: false, snapshot: null, stale: null, err: null, health: {} }));
    if (p.startsWith("/market/saqr/statements")) {                    // ‏D1106
      const k = p.slice("/market/saqr/statements".length), bk = u.searchParams.get("market");
      if (k === "/view") return r.fulfill({ status: 200, contentType: "text/html", body: `<title>${u.searchParams.get("no")}</title>` });
      if (k === "/link") return r.fulfill(body({ path: `/market/saqr/statements/view?no=${u.searchParams.get("no")}&exp=1&sig=x` }));
      if (r.request().method() === "GET") return r.fulfill(body(bk === "us" ? stmts : []));
      const b = JSON.parse(r.request().postData() || "{}"); posts.push({ bk, ...b });
      if (b.name === "خطأ") return r.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "تعذّرت طباعةُ الكشف" }) });
      const row = { no: `SQ-2026-${String(stmts.length + 1).padStart(4, "0")}`, from: b.from || "2026-12-17", to: b.to || nyDay, full: !b.from, issued: iso(now), name: b.name, n: 1, net: -133.3 }; stmts = [row, ...stmts];
      return r.fulfill(body({ row, path: `/market/saqr/statements/view?no=${row.no}&exp=1&sig=x` }));
    }
    if (p === "/market/saqr") return r.fulfill(body(ST(m, mode, set)));
    if (p === "/market/sessions") return r.fulfill(body(SES(open)));
    if (p.startsWith("/market/history/")) return r.fulfill(body(Array.from({ length: 60 }, (_, i) => { const c = 48 + i * 0.06 + Math.sin(i / 3) * 0.5, t = new Date(now - (60 - i) * H).toISOString(); return { date: `${t.slice(0, 10)} ${t.slice(11, 16)}`, open: c, high: c * 1.01, low: c * 0.99, close: c, volume: 100 }; })));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 40000 }).catch(() => {});
  await page.waitForSelector('[data-role="su-heart"]', { timeout: 30000, state: "attached" }).catch(() => {});
  await page.evaluate(x => { const el = document.documentElement; el.classList.toggle("light", x === "light"); el.classList.toggle("dark", x === "dark"); }, theme);
  await sleep(1500);                                                  // القوسان يرتفعان من القاعدة
  const T = async s => ((await page.locator(s).first().textContent({ timeout: 1500 }).catch(() => "")) || "").replace(/\s+/g, " ").trim();
  const go = async t => { await page.locator(`[data-role="sq-nav-main"] [data-view="${t}"]`).click().catch(() => {}); await sleep(650); };
  const shot = async n => { if (SHOTS) await page.screenshot({ path: `${SHOTS}/us-${n}-${vp.width}-${theme}.png`, fullPage: false }).catch(() => {}); };
  try { await fn({ page, T, go, shot, posts, errs }); } catch (e) { say(false, `${mode}: تعذّر الفحص`, String(e).replace(/\s*\n\s*/g, " | ").slice(0, 700)); }   // بسجلّ النقرة: أيُّ زرٍّ وما الذي حال دونه
  await ctx.close();
}
const heart = page => page.evaluate(() => { const h = document.querySelector('[data-role="su-heart"]'), t = s => (h?.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim();
  return h ? { mode: h.dataset.mode, tone: h.dataset.tone || "", beat: h.dataset.beat || "", title: t('[data-role="su-title"]'), sub: t('[data-role="su-sub"]'), when: t('[data-role="su-when"]'), base: t('[data-role="su-base"]'), pl: t('[data-role="su-pl"]'),
    legs: [...h.querySelectorAll('[data-role="su-leg"]')].map(l => `${l.dataset.k}:${l.dataset.idx}:${l.querySelector("b").textContent.trim()}`), fill: [...h.querySelectorAll(".su-fill")].map(f => parseFloat(f.style.strokeDasharray)),
    words: h.querySelectorAll(".sq-lbl, .sq-badge, .sq-ico").length, wing: getComputedStyle(h.querySelector(".sqe-wing") || h).animationName } : null; });
/* الفونيكسُ داخل الدائرة (المالك 2026-12-22): أبعدُ بكسلٍ ظاهرٍ من صورته عن مركز القوسين بوحدة الرسم (نصفُ قطرهما 143) — والرفرفةُ تزيده ستّاً على الأكثر — وذيلُه فوق وقت القرار */
const inside = page => page.evaluate(async () => {
  const d = document.querySelector('[data-role="su-heart"] .su-dial'), r = d.getBoundingClientRect(), e = d.querySelector(".sqe").getBoundingClientRect(), src = d.querySelector("img.sqe-body");
  const im = new Image(); im.src = src.currentSrc || src.src; await im.decode();
  const cv = document.createElement("canvas"); cv.width = im.naturalWidth; cv.height = im.naturalHeight; const cx = cv.getContext("2d"); cx.drawImage(im, 0, 0);
  const a = cx.getImageData(0, 0, cv.width, cv.height).data; let far = 0, low = 0;
  for (let v = 0; v < cv.height; v += 2) for (let u = 0; u < cv.width; u += 2) if (a[(v * cv.width + u) * 4 + 3] > 60) {
    const x = e.x + u / cv.width * e.width - r.x - r.width / 2, y = e.y + v / cv.height * e.height - r.y - r.height / 2; far = Math.max(far, Math.hypot(x, y)); low = Math.max(low, e.y + v / cv.height * e.height); }
  return { far: +(far * 320 / r.width).toFixed(1), w: +(e.width / r.width).toFixed(3), clear: +(document.querySelector('[data-role="su-base"] .su-mid small').getBoundingClientRect().top - low).toFixed(1) };
});
/* المقاسُ والتباينُ في التبويب المفتوح — كلُّ نصٍّ ظاهرٍ على أقرب خلفيّةٍ مصمتةٍ له */
const fit = page => page.evaluate(() => {
  const root = document.querySelector('[data-role="sq"]'), W = document.documentElement.clientWidth, px = s => (s.match(/[\d.]+/g) || []).map(Number);
  const lum = c => { const f = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]; };
  const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgba = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const bgOf = e => { const st = []; let img = false; for (let x = e; x; x = x.parentElement) { const c = getComputedStyle(x), b = rgba(c.backgroundColor); if (c.backgroundImage !== "none" && x !== document.body && x !== document.documentElement) img = true; if (b[3] > 0) st.push(b); if (b[3] >= 0.99) break; } let r = [255, 255, 255, 1]; for (const b of st.reverse()) r = over(b, r); return [r, img]; };
  const pr = document.createElement("i"); pr.style.color = "var(--pos-ink)"; root.appendChild(pr); const posInk = getComputedStyle(pr).color; pr.remove();
  let minT = 99, minF = 99, ov = 0, low = [];
  const seen = e => { for (let x = e; x && x !== root; x = x.parentElement) { const c = getComputedStyle(x); if (c.visibility === "hidden" || c.display === "none" || x.getAttribute("aria-hidden") === "true") return false; } const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  root.querySelectorAll("button, input, a[href], [role=switch]").forEach(b => { if (!seen(b)) return; const r = b.getBoundingClientRect(); minT = Math.min(minT, r.height, r.width); });
  root.querySelectorAll("*").forEach(e => { if (e.closest("svg") || !seen(e)) return; const r = e.getBoundingClientRect(); ov = Math.max(ov, r.right - W, -r.left);
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return; const c = getComputedStyle(e); minF = Math.min(minF, parseFloat(c.fontSize));
    if (e.closest("[disabled]") || e.closest(".sr-only")) return; const [bg, img] = bgOf(e); if (img) return; const fg = over(rgba(c.color), bg), a = lum(fg), b = lum(bg), k = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    /* أخضرُ الربح في الفاتح (‏--pos-ink) درجتُه 3.30 على الورق بقرار المالك (رفعُ التعتيم) — وعلى صبغةٍ من لونه تُستعمل الدرجةُ العميقة */
    if (k < (c.color === posInk ? 3.2 : 4.5)) low.push(`${e.textContent.trim().slice(0, 18)}:${k.toFixed(1)}`); });
  return { minT: Math.round(minT), minF, ov: Math.round(ov), doc: document.documentElement.scrollWidth - W, low: [...new Set(low)].slice(0, 6), dir: getComputedStyle(root).direction };
});
const okFit = m => m.minT >= 32 && m.minF >= 9.5 && m.ov <= 1 && m.doc <= 1 && !m.low.length && m.dir === "rtl";

async function main([label, vp, theme]) {
  await scene({ vp, theme }, async ({ page, T, go, shot, posts, errs }) => {
    const nav = await page.evaluate(() => [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(b => b.dataset.view + (b.getAttribute("aria-selected") === "true" ? "*" : "")).join());
    /* ‏D1155 (المالك 2026-12-24): «حالة ينتظر الجلسة خليها تحت الوقت وليس بالأعلى» — في وسطه وفوق عنوان الحالة */
    const under = await page.evaluate(() => { const b = s => document.querySelector(s)?.getBoundingClientRect(), w = b('[data-role="su-when"]'), p = b('[data-role="sq-state"]'), t = b('[data-role="su-title"]');
      return !!w && !!p && !!t && p.top >= w.bottom && p.bottom <= t.top && Math.abs(p.left + p.width / 2 - w.left - w.width / 2) < 2; });
    say(nav === "dash*,trade,rules" && await page.locator('[data-role="sq-nav-sub"], [data-role="sq-hub"], [data-role="sj"]').count() === 0 && /ينتظر الجلسة/.test(await T('[data-role="sq-state"]')) && under,
      `${label}: ١ صفُّ تبويباتٍ واحد يُفتح على «المحفظة»، بلا صفٍّ ثانٍ ولا القرصِ القديم ولا سطورِ المسارات`, nav);
    const h = await heart(page), f1 = (1 - (1 - 665.58 / 731.23) * 10) * 100, f2 = (1 - (7405.98 / 7349.16 - 1) * 10) * 100;
    say(h && h.mode === "wait" && h.words === 0 && h.legs.join() === "dip:SPY:9.0%,rng:S&P 500:0.8%" && Math.abs(h.fill[0] - f1) < 0.1 && Math.abs(h.fill[1] - f2) < 0.1 && h.title === "ينتظر سعر الشراء" && h.sub === "يشتري إن أُغلق S&P 500 عند 7,405.98 فأعلى" && /23:50/.test(h.when) && h.wing !== "none",
      `${label}: ٢ القلبُ بجناحين يمتلئان بقدر ما بقي: ‏SPY ‏9.0٪ و‏S&P 500 ‏0.8٪ — بلا كلماتٍ ولا أيقونات`, JSON.stringify(h));
    const q = await inside(page);
    say(q.far <= 126 && q.w >= 0.62 && q.clear >= 6, `${label}: ٢أ الفونيكسُ كلُّه داخل الدائرة بمسافةٍ تسع رفرفتَه، وذيلُه فوق وقت القرار`, JSON.stringify(q));
    const home = await page.evaluate(() => ({ rungs: [...document.querySelectorAll('[data-role="su-rung"]')].map(r => r.textContent.trim() + (r.dataset.next ? "*" : "")).join(" "), left: document.querySelector('[data-role="su-goal-left"]')?.textContent.replace(/\s+/g, " ").trim(),
      one: [...document.querySelectorAll('[data-role="su-goal"] > .su-lab')].every(e => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects().length === 1; }),
      goals: [...document.querySelectorAll('[data-role="su-goal"]')].map(g => g.dataset.k + ":" + g.textContent.replace(/\s+/g, " ").trim()), wk: [...document.querySelectorAll('[data-role="su-week"]')].map(w => w.dataset.tone).join(), wn: document.querySelector('[data-role="su-weeks-n"]')?.textContent.replace(/\s+/g, " ").trim(),
      facts: document.querySelectorAll('[data-role="su-facts"] > div').length, eq: document.querySelector('[data-role="su-equity"]')?.textContent, net: document.querySelector('[data-role="su-net"] b')?.textContent.trim(), curve: document.querySelector('[data-role="su-curve"]')?.dataset.up }));
    say(home.eq === "$866.70" && home.net === "-$133.30 -13.3%" && home.rungs === "+30%* +50% +100% +200% +300% +500%" && home.left === "يبقى $433.30 حتى $1,300.00" && /^week:هدف الأسبوع\$953\.37\s*0\.0% هذا الأسبوع\s*يبقى \$86\.67/.test(home.goals[0]) && /^month:هدف الشهر\$1,080\.00\s*-13\.3% هذا الشهر\s*يبقى \$213\.30/.test(home.goals[1]) && /^day:هدف اليوم\+30%لا توجد صفقة اليوم/.test(home.goals[2]) && home.wk === "neg,flat"
        && home.wn === "رابحة 0 · خاسرة 1 · هادئة 1" && home.facts === 6 && home.curve === "0" && home.one, `${label}: ٣ «المحفظة»: القيمةُ وصافي الربح، وسلّمُ الأهداف من ‎+30٪، وهدفا الأسبوع والشهر بالدولار وعنوانُ كلٍّ في سطر، والأسابيعُ بألوانها، وستّةُ أرقام`, JSON.stringify(home));
    const fits = [await fit(page)];
    await shot("dash");
    /* ‏D1168 */
    const ic = { legs: await page.locator('[data-role="su-base"] [data-role="su-leg"] .co-logo').count(), facts: await page.locator('[data-role="su-facts"] > div > .bk-ic svg').count() };
    if (SHOTS) await page.locator('[data-role="su-goals"]').screenshot({ path: `${SHOTS}/us-goals-${vp.width}-${theme}.png` }).catch(() => {});
    if (SHOTS) await page.locator('[data-role="su-facts"]').screenshot({ path: `${SHOTS}/us-facts-${vp.width}-${theme}.png` }).catch(() => {});
    /* ‏D1170 */
    const pl = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-plans"] .bk-plan')].map(r => ({ k: r.dataset.key, t: r.textContent.replace(/\s+/g, " ").trim(), ic: !!r.firstElementChild?.querySelector("svg, img, canvas, span") || r.firstElementChild?.classList.contains("co-logo"),
      bar: +(100 * new DOMMatrixReadOnly(getComputedStyle(r.querySelector(".bk-run i")).transform).a).toFixed(0), tone: r.querySelector(".bk-run").dataset.t, x: r.querySelector('[data-role="su-exec"]')?.textContent.replace(/\s+/g, " ").trim() })));
    const by = Object.fromEntries(pl.map(r => [r.k, r]));
    say(pl.map(r => r.k).join() === "fast,own,green,flow,red,goal,big,hunt" && pl.every(r => r.ic) && by.fast.bar === 31 && by.fast.tone === "pos" && by.flow.tone === "neg" && by.own.bar === 25 && by.goal.bar === 27 && /عقدا المؤشر بهدف أسبوعي/.test(by.goal.t) && /\$310\.60/.test(by.fast.t) && /محفظة صقر/.test(by.own.t) && by.fast.x === "في حساب الوسيط $304.20" && !by.hunt.x && !by.own.x && /لم يكفِها الرصيد: 1/.test(by.hunt.t) && /أُوقف الشراء · رابحة 1 من 2/.test(by.hunt.t) && /عقدا المؤشر\s*الخطة المعتمدة/.test(by.big.t),
      `${label}: ١١ ‏D1170 مقارنةُ الخطط في «المحفظة»: ثمانيةُ أسطرٍ بشريطها، وتحت ما تداول به الوسيطُ رصيدُه عنده`, JSON.stringify(pl));
    /* ‏D1176 */
    const ld = await page.evaluate(() => { const c = document.querySelector('[data-role="su-big"]'), t = e => e.textContent.replace(/\s+/g, " ").trim(); if (!c) return null; const li = [...c.querySelectorAll('[data-role="su-big-way"] > li')], b = li.map(e => e.getBoundingClientRect()), z = [...c.querySelectorAll("*")].filter(e => e.childElementCount === 0 && e.textContent.trim());
      return { head: t(c.querySelector("header")), way: li.map(e => e.dataset.on + ":" + t(e)), facts: [...c.querySelectorAll('[data-role="su-big-week"] > div')].map(t), first: !!(c.compareDocumentPosition(document.querySelector('[data-role="su-plans"]')) & 4), row: b.every((x, i) => !i || Math.abs(x.top - b[0].top) <= 1), rtl: b.every((x, i) => !i || x.left < b[i - 1].left || x.top > b[i - 1].top), now: li.filter(e => e.getAttribute("aria-current") === "step").length,
        over: c.scrollWidth - c.clientWidth, font: Math.min(...z.map(e => parseFloat(getComputedStyle(e).fontSize))), align: getComputedStyle(c).textAlign }; });
    if (SHOTS) await page.locator('[data-role="su-big"]').screenshot({ path: `${SHOTS}/us-lead-${vp.width}-${theme}.png` }).catch(() => {});
    say(ld && /^عقدا المؤشر\s*الخطة المعتمدة\s*\$250\.00 من \$250\.00$/.test(ld.head) && /^now:1\s*الترشيح\s*S&P 500 عند 7,406 فأعلى، أو اختراق صاعد قبل ظهر نيويورك في أسبوع بلا إشارة$/.test(ld.way[0]) && /^next:2\s*الدخول\s*عقدان بـ\s*85% من الرصيد على الأكثر، وتقل الحصة مع نموه، قبيل إغلاق الجلسة، وبـ\s*60% نهاراً$/.test(ld.way[1]) && /^next:3\s*الخروج\s*بإغلاق الجلسة التالية، والنهاري بإغلاق يومه$/.test(ld.way[2]) && ld.facts.length === 4 && /^هدف الأسبوع\s*\$275\.00\s*يبقى \$25\.00$/.test(ld.facts[0]) && /1\.7–4\.8%$/.test(ld.facts[3])
        && ld.first && ld.rtl && ld.now === 1 && ld.over <= 1 && ld.font >= 9.5 && ld.align === "right", `${label}: ١٢ ‏D1176 الخطّةُ المعتمدةُ فوق المقارنة بخطواتها الثلاث ومستوى إشارتها، وهدفُ أسبوعها بالدولار (‏D1179)`, JSON.stringify(ld));
    if (SHOTS) await page.locator('[data-role="su-plans"]').screenshot({ path: `${SHOTS}/us-plans-${vp.width}-${theme}.png` }).catch(() => {});
    await go("trade");
    const strip = await page.evaluate(() => { const w = document.querySelector('[data-role="su-hw"]'), s = document.querySelector('[data-role="su-strip"]').getBoundingClientRect(), d = document.querySelector('[data-role="su-heart"]').getBoundingClientRect(); return { c: w.dataset.compact, strip: Math.round(s.height), clip: Math.round(document.querySelector(".su-hw-f").getBoundingClientRect().height), h: Math.round(d.height) }; });
    const desk = vp.width > 900;
    say(desk ? strip.clip > 300 : strip.c === "1" && strip.clip <= 1 && strip.strip > 40, `${label}: ٢ب في غير «المحفظة» ${desk ? "يبقى القلبُ كاملاً بجانب ما يُقرأ" : "شريطٌ نابضٌ بسطره ورقمه"}`, JSON.stringify(strip));
    const tr = await page.evaluate(() => ({ watch: [...document.querySelectorAll('[data-role="su-watch-row"]')].map(r => r.dataset.idx + ":" + r.querySelectorAll('[role="cell"]')[2].textContent.trim()), empty: document.querySelector('[data-role="su-open-empty"]')?.textContent, rows: document.querySelectorAll('[data-role="su-closed-row"]').length,
      det: Math.round(document.querySelector('[data-role="su-closed-det"]').getBoundingClientRect().height), log: document.querySelector('[data-role="su-log"]').dataset.open, old: document.querySelectorAll('[data-role="sj"], [data-role="sj-trade"], [data-role="sj-pick"]').length, step: [...document.querySelectorAll('[data-role="su-closed"] [data-role="sj-steps"] > li')].map(e => e.dataset.state + ":" + e.querySelector(".sj-main").textContent.replace(/\s+/g, " ").trim()).join(" · ") }));
    await page.locator('[data-role="su-closed-row"]').first().click().catch(() => {}); await sleep(550);
    const det = await page.evaluate(() => { const d = document.querySelector('[data-role="su-closed-det"]'); return { h: Math.round(d.getBoundingClientRect().height), t: d.textContent.replace(/\s+/g, " ") }; });
    await page.locator('[data-role="su-log-open"]').click().catch(() => {}); await sleep(550);
    const logs = await page.locator('[data-role="su-log"] [data-role="sq-log-row"]').count();
    say(tr.watch.join() === "SPX:7,405.98,QQQ:614.62,SPY:665.58" && tr.empty === "لا توجد مراكز مفتوحة حالياً." && tr.rows === 1 && tr.det <= 1 && det.h > 60 && /مسار التدفّق/.test(det.t) && /محاكاة بأسعار السوق/.test(det.t) && tr.log === "0" && logs === 2 && tr.old === 0 && tr.step === "done:عقد بيع 717 · done:عقد واحد بسعر 1.33 · done:بيع بسعر 0.01",
      `${label}: ٤ «الصفقات»: ثلاثةُ مؤشّراتٍ بنقاط شرائها، والمغلقةُ تُفتح على تفصيلها، والسجلُّ مطويٌّ يُفتح — ولا أثرَ للمسارات الموقوفة`, JSON.stringify({ tr, det: det.h, logs }));
    fits.push(await fit(page));
    await shot("trade");
    const dl = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-deals"] .su-fold')].map(f => f.dataset.role + f.dataset.open + ":" + f.querySelector(".su-note")?.textContent.replace(/\s+/g, " ").trim()));
    for (const k of ["goal", "fast", "flow", "hunt"]) await page.locator(`[data-role="sup-${k}-open"]`).click().catch(() => {});
    await sleep(600);
    const dt = await page.evaluate(() => Object.fromEntries(["goal", "fast", "flow", "hunt"].map(k => { const f = document.querySelector(`[data-role="sup-${k}"]`); return [k, { o: f?.dataset.open, h: Math.round(f?.querySelector(".su-fold-b").getBoundingClientRect().height || 0), t: (f?.querySelector(".su-fold-b")?.textContent || "").replace(/\s+/g, " ").trim() }]; })));
    say(dl.map(x => x.split(":")[0]).join() === "sup-big0,sup-goal0,sup-cvd0,sup-fast0,sup-flow0,sup-hunt0" && /\$250\.00 من \$250\.00/.test(dl[0]) && /\$270\.90 · \+10\.6% هذا الأسبوع/.test(dl[1]) && /الحال\s*تحقق الهدف\s*تحقق في الاختبار\s*70–84%\s*من أسابيع الشراء/.test(dt.goal.t) && /\$310\.60 من \$1,000/.test(dl[3]) && /-\$65\.30/.test(dl[4]) && /موقوف · \+\$9\.63/.test(dl[5]) && Object.values(dt).every(x => x.o === "1" && x.h > 80) && /الخروج\s*بإغلاق 30 ديسمبر/.test(dt.fast.t) && /الكلفة المحسوبة \$71\.00/.test(dt.fast.t) && /دفع \$300\.00/.test(dt.fast.t) && /انتهى بقيمة \$0\.00/.test(dt.flow.t) && /بِيع بـ\$203\.00/.test(dt.hunt.t),
      `${label}: ١١ب وفي «الصفقات» خططُها الستُّ مطويّةٌ على رصيدها، وتُفتح على صفقاتها`, JSON.stringify({ dl, dt }).slice(0, 900));
    fits.push(await fit(page));
    if (SHOTS) await page.locator('[data-role="su-deals"]').screenshot({ path: `${SHOTS}/us-deals-${vp.width}-${theme}.png` }).catch(() => {});
    Object.assign(ic, await page.evaluate(() => { const all = q => { const e = [...document.querySelectorAll(q)]; return e.length ? e.filter(x => { const l = x.querySelector(".co-logo"); if (!l) return false; const a = l.getBoundingClientRect(), b = l.nextElementSibling.getBoundingClientRect(); return a.width >= 24 && a.left >= b.right; }).length + "/" + e.length : "لا سطور"; };
      return { watch: all('[data-role="su-watch-row"]'), closed: all('[data-role="su-closed-row"]') }; }));
    await page.locator('[data-role="su-books"] [data-book="broker"]').click().catch(() => {}); await sleep(650); await go("dash");   // ‏D1127: مراكزُه في «المحفظة»
    const bk = await T('[data-role="sqb-pos"]');
    say(/S&P 500 عند 7,370 فأعلى/.test(bk) && /عقد نطاق/.test(bk) && !/XSPBW/.test(bk), `${label}: ٤ب ‏D1105 وعقدُ النطاق في «حساب الوسيط» بمعناه لا برمزه`, bk);
    fits.push(await fit(page));
    await page.locator('[data-role="su-books"] [data-book="us"]').click().catch(() => {}); await sleep(650);
    await go("rules");
    const st0 = await page.evaluate(() => ({ live: [...document.querySelectorAll('[data-role="su-pane"] .sqx')].map(b => (b.closest('[data-role="su-extra"]') ? "extra:" : "") + [...b.children].map(x => x.dataset.path).join()).join(" | "), extra: document.querySelector('[data-role="su-extra"]').dataset.open,
      lean: document.querySelector('[data-role="sq-settings"]').dataset.lean, pre: [...document.querySelectorAll('[data-role="sq-budget-preset"]')].map(b => b.textContent.trim()).join() }));
    fits.push(await fit(page));
    await page.locator('[data-role="sqx-path"][data-path="rng"] [role="switch"]').click().catch(() => {}); await sleep(500);
    const sw = await page.locator('[data-role="sqx-path"][data-path="rng"] [role="switch"]').getAttribute("aria-checked").catch(() => "");
    ic.paths = await page.evaluate(() => { const e = [...document.querySelectorAll('[data-role="su-pane"] [data-role="sqx-path"]')]; return e.filter(x => x.querySelector(".sqx-sum > .bk-ic svg")).length + "/" + e.length; });
    say(ic.legs === 2 && ic.facts === 6 && ic.watch === "3/3" && ic.closed === "1/1" && ic.paths === "6/6", `${label}: ١٠ ‏D1168 شعارُ الأصل يمينَ كلّ سطرٍ يُرصد أو أُغلق وتحت القلب، وأيقونةٌ لكلّ رقمٍ ولكلّ مسار`, JSON.stringify(ic));
    await page.locator('[data-role="su-extra-open"]').click().catch(() => {}); await sleep(600);
    fits.push(await fit(page));
    say(st0.live === "dip,rng | extra:fwd,gap,vol,trend" && st0.extra === "0" && st0.lean === "1" && st0.pre === "$200,$500,$1,000" && posts.some(b => b.rng === false && b.market === "us") && sw === "false",
      `${label}: ٥ «الإعدادات»: العاملان بمفتاحيهما (إيقافُ النطاق يرسل ‏{rng: false})، والأربعةُ داخل «خيارات إضافية» المطويّة`, JSON.stringify({ st0, posts, sw }));
    await shot("rules");
    say(fits.every(okFit), `${label}: ٨ لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيض، في كلّ تبويب`, JSON.stringify(fits));
    /* ‏D1150: وتبديلُ السوق يبدّل اللوحةَ كلَّها، فتبدأ الصبغةُ في اللوحة الجديدة من حيث كانت وتنزلق — لا تقفز */
    await page.evaluate(() => { window.__k = []; const t0 = performance.now(), f = () => { const w = document.querySelector('[data-role="sq-market"]'), k = w?.querySelector(".duo-i"); if (w?.dataset.value === "sa" && k) window.__k.push(Math.round(-100 * new DOMMatrixReadOnly(getComputedStyle(k).transform).m41 / k.offsetWidth)); if (performance.now() - t0 < 4000) requestAnimationFrame(f); }; f(); });
    await page.locator('[data-role="sq-market"] [data-market="sa"]').click().catch(() => {}); await sleep(900);
    const slide = await page.evaluate(() => window.__k);
    say(slide[0] <= 5 && slide.at(-1) === 100 && slide.some(x => x > 5 && x < 95), `${label}: ٨ج صبغةُ السوق تنزلق إلى الجهة المختارة وإن تبدّلت اللوحة`, [...new Set(slide)].join());
    const sa = await page.evaluate(() => ({ hub: document.querySelectorAll('[data-role="sq-hub"]').length, us: document.querySelectorAll('[data-design="us"]').length }));
    say(sa.hub === 1 && sa.us === 0 && !errs.length, `${label}: ٨ب والسعوديُّ على لوحته — ولا خطأ في الصفحة`, JSON.stringify({ sa, e: errs[0] }));
  });
}

const pool = async (n, jobs) => { const q = [...jobs]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await q.shift()(); })); };
await main(["الحاسوب · فاتح", DESK, "light"]);                        // الأولى وحدَها: تُسخِّن خادمَ التطوير
const MODES = [
  ["near", { open: true }, h => h.mode === "near" && h.beat === "1.3" && h.title === "اقترب من سعر الشراء" && /^يقرر بعد1:(49|50)$/.test(h.when), "اقترب ⇐ يسرع نبضُه، ووقتُ القرار عدٌّ تنازليّ"],
  ["order", { open: true }, h => h.mode === "order" && h.beat === "1.3" && h.title === "أمر شراء في مزاد الإغلاق" && /8 أسهم من TQQQ بحدّ \$50\.12/.test(h.sub) && h.when === "الأمرقيد التنفيذ", "أمرُ مزاد الإغلاق بأسهمه وحدّه"],
  ["rngorder", {}, h => h.mode === "order" && h.title === "أمر شراء للجلسة القادمة" && /S&P 500 بين 7,370 و7,440، بكلفةٍ لا تتجاوز \$157\.00/.test(h.sub), "أمرُ النطاق بنطاقه وأقصى كلفته"],
  ["rnghold", { open: true, tab: "log" }, h => h.mode === "hold" && h.tone === "pos" && h.pl === "+7.0%" && /7,370/.test(h.base) && /7,440/.test(h.base) && h.fill.every(x => x === 100), "يحتفظ بنطاقٍ ⇐ ربحُه وحدّاه، والقوسان ممتلئان"],
  ["rngred", { open: true, theme: "light" }, h => h.mode === "hold" && h.tone === "neg" && /خسارته الآن-14\.1%/.test(h.base.replace(/\s+/g, " ")), "وخاسرٌ الآن ⇐ يقول خسارتَه"],
  ["rngone", { open: true }, h => h.mode === "hold" && h.tone === "pos" && h.pl === "+4.4%" && h.title === "يحتفظ بعقدين على S&P 500" && h.sub === "يربح إن أُغلق المؤشر عند 7,260 فأعلى" && /الحد الأدنى7,260/.test(h.base) && /المؤشر الآن[\d,]+$/.test(h.base) && !/—/.test(h.base), "‏D1115 · ‏D1139 والعقدان معاً ⇐ يُقالان بحدّهما"],
  ["hold", { open: true, tab: "portfolio" }, h => h.mode === "hold" && h.title === "يحتفظ بـ8 أسهم من TQQQ" && h.pl === "+4.8%", "يحتفظ بأسهم الارتداد بربحها"],
  ["holiday", { open: true }, h => h.mode === "wait" && h.legs.join() === "dip:SPY:9.0%,rng:S&P 500:—" && h.title === "ينتظر سعر الشراء" && /SPY/.test(h.sub) && !/S&P 500/.test(h.sub), "‏D1148 ليلةُ عطلةٍ طويلة ⇐ لا سعرَ شراءٍ لليلة القوّة، وينتظر الارتدادَ وحده"],
  ["off", { linked: false, tab: "unusual" }, h => h.mode === "off" && !h.beat && h.title === "صقر متوقف", "متوقفٌ ⇐ يسكن نبضُه"],
  ["fault", { open: true }, h => h.mode === "fault" && !h.beat && h.title === "تعذّرت قراءة السوق" && /لم تصل أسعار QQQ في وقتها، وتُعاد القراءة تلقائياً/.test(h.sub), "تعذّرت القراءة ⇐ تُقال بسببها"],
];
await pool(3, [
  () => main(["الجوال · داكن", PHONE, "dark"]), () => main(["الجوال · فاتح", SMALL, "light"]),
  ...MODES.map(([mode, o, ok, l]) => () => scene({ vp: PHONE, theme: "dark", mode, ...o }, async ({ page, T, go, shot, errs }) => {
    const on = await page.locator('[data-role="sq-nav-main"] [aria-selected="true"]').getAttribute("data-view"), tabs = await page.locator('[data-role="sq-nav-main"] [data-view]').count();
    if (o.tab === "log") { say(on === "trade", "١ب من حُفظ على «السجل» القديم يُفتح على «الصفقات»", on); await go("dash"); }
    if (o.tab === "portfolio") say(on === "dash", "١ج ومن حُفظ على «محفظة صقر» القديمة يُفتح على «المحفظة»", on);
    if (o.linked === false) say(tabs === 3 && on === "dash", "١د وبلا ربطٍ لا تبويبَ «الوسيط»، والتبويبُ القديمُ المحفوظُ «غير الاعتيادية» يُفتح على «المحفظة»", `${tabs} · ${on}`);
    const h = await heart(page);
    say(!!h && ok(h) && !errs.length, `٦ القلب «${mode}»: ${l}`, JSON.stringify(h).slice(0, 420) + (errs[0] || ""));
    await shot(mode);
    if (mode === "holiday") {
      await go("trade");
      const w = await page.evaluate(() => { const c = [...document.querySelector('[data-role="su-watch-row"][data-idx="SPX"]').querySelectorAll('[role="cell"]')].map(x => x.textContent.trim()); return { say: c[0], at: c[2], left: c[3] }; }), m = await fit(page);
      say(/لا شراء قبل عطلة طويلة/.test(w.say) && w.at === "—" && w.left === "—" && okFit(m), "٦ب وصفُّه في «الرصد» يقول سببَه بلا سعر شراء", JSON.stringify({ w, m }));
      await shot("holiday-trade");
    }
    if (mode === "rnghold" || mode === "rngone" || mode === "hold") {
      await go("trade");
      const p = await page.evaluate(() => { const a = document.querySelector('[data-role="su-pos"]'); return { path: a?.dataset.path, first: document.querySelector('[data-role="su-trades"] > *')?.dataset.role, now: (a?.querySelector('[data-role="su-pos-now"]')?.textContent || "").replace(/\s+/g, " "), step: [...(a?.querySelectorAll('[data-role="sj-steps"] > li') || [])].map(e => e.dataset.state + ":" + e.textContent.replace(/\s+/g, " ").trim()), man: a?.querySelectorAll('[data-role="su-manage"]').length, pl: a?.querySelector('[data-role="su-pos-pl"]')?.textContent.trim(), sub: (a?.querySelector(".su-pos-t small")?.textContent || "").replace(/\s+/g, " ").trim() }; });
      if (mode === "rngone") say(p.path === "rng" && p.step[0] === "done:الترشيحعند 7,260 فأعلىإغلاق المؤشر" && /^done:الدخولعقدان معاً/.test(p.step[1]) && /^now:الخروجبإغلاق 23 ديسمبر\s*ربح \+\$13\.82 أو خسارة -\$86\.18$/.test(p.step[2]) && !/نطاق/.test(p.step.join() + p.sub) && p.man === 0 && p.sub.startsWith("عقدان لليوم التالي"), "٧ج ومركزُ العقدين معاً بخطواته وربحه وأكبر خسارته، ولا يُسمّى نطاقاً", JSON.stringify(p));
      else if (mode === "rnghold") say(p.path === "rng" && p.first === "su-open" && /بين 7,370 و7,440/.test(p.step[0]) && /نطاق واحد/.test(p.step[1]) && /ربح \+\$48\.64 أو خسارة -\$51\.36$/.test(p.step[2]) && /يُحسم/.test(p.now) && /القيمة الآن\$162\.00/.test(p.now) && p.man === 0, "٧ مركزُ النطاق أوّلاً بخطواته وربحه وخسارته ووقت حسمه، بلا «إدارة المركز»", JSON.stringify(p));
      else {
        await page.locator('[data-role="su-manage-open"]').click().catch(() => {}); await sleep(1600);
        const m = await page.evaluate(() => { const b = document.querySelector('[data-role="su-manage"]'), c = [...(b?.querySelectorAll("canvas") || [])]; return { open: b?.dataset.open, pos: b?.querySelectorAll('[data-role="sp-pos"]').length, canv: c.length, h: Math.round(b?.querySelector(".su-fold-b").getBoundingClientRect().height || 0) }; });
        const ft = await fit(page);
        await go("rules");
        say(await page.locator('[data-role="sq-newrun"]').isDisabled().catch(() => false), "٥ب ‏D1055 «محفظةٌ جديدة» موقوفةٌ ومركزٌ قائم");
        say(p.path === "dip" && p.man === 1 && p.step[0] === "done:الترشيحهبوط QQQوالسوق هابط" && /^done:الدخول8 أسهم بسعر 49\.42/.test(p.step[1]) && /^now:الخروجعند الارتدادأول يوم رابح، أو بعد 10 جلسات$/.test(p.step[2]) && m.open === "1" && m.pos === 1 && m.canv > 0 && m.h > 100 && ft.ov <= 1 && ft.doc <= 1, "٧ب ومركزُ الارتداد بخروجه، و«إدارة المركز» تُفتح على رسمه وأوامره", JSON.stringify({ p, m, ov: ft.ov }));
      }
    }
  })),
  () => scene({ vp: PHONE, theme: "light", mode: "many" }, async ({ page, T, shot }) => {
    const g = await page.evaluate(() => ({ left: document.querySelector('[data-role="su-goal-left"]')?.textContent.replace(/\s+/g, " ").trim(), next: document.querySelector('[data-role="su-rung"][data-next]')?.textContent.trim(), w: +document.querySelector('[data-role="su-rung"][data-next] i i').style.width.replace("%", ""),
      goals: [...document.querySelectorAll('[data-role="su-goal"]')].map(x => x.dataset.was).join() }));
    await shot("many");
    say(/^تحقّق \+30%\s*يبقى \$114\.00 حتى \$1,500\.00$/.test(g.left) && g.next === "+50%" && Math.abs(g.w - 43) < 0.5 && g.goals === "21,8,30", "٣ب درجةٌ بُلغت ⇐ «تحقّق ‎+30٪» وتظهر التي تليها، ولكلّ هدفٍ درجتُه", JSON.stringify(g));
  }),
  /* ‏D1185 (المالك 2026-12-26): «لا نريد أن نجرب إلا الأنماط الناجحة والرابحة» — والموقوفةُ تصل فارغةً */
  ...[[PHONE, "light"], [DESK, "dark"]].map(([vp, theme]) => () => scene({ vp, theme, mode: "gated" }, async ({ page, T, go, errs }) => {
    const rows = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-plans"] .bk-plan')].map(r => r.dataset.key).join()), way = await T('[data-role="su-big-way"] > li:nth-child(2)'), f1 = await fit(page);
    await go("trade");
    const folds = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-deals"] .su-fold')].map(f => f.dataset.role).join());
    await page.locator('[data-role="sup-big-open"]').click().catch(() => {}); await sleep(600);
    const txt = await T('[data-role="sup-big"] .su-exit'), f2 = await fit(page);
    await page.locator('[data-role="sup-buy-open"]').click().catch(() => {}); await sleep(600);
    const buy = await T('[data-role="sup-buy"]'), f3 = await fit(page);
    if (SHOTS) await page.locator('[data-role="sup-buy"]').screenshot({ path: `${SHOTS}/us-buy-${vp.width}-${theme}.png` }).catch(() => {});
    if (SHOTS) await page.locator('[data-role="sup-big"]').screenshot({ path: `${SHOTS}/us-gated-${vp.width}-${theme}.png` }).catch(() => {});
    await page.locator('[data-role="sup-day-open"]').click().catch(() => {}); await sleep(600);
    const day = await T('[data-role="sup-day"]');
    if (SHOTS) await page.locator('[data-role="sup-day"]').screenshot({ path: `${SHOTS}/us-day-${vp.width}-${theme}.png` }).catch(() => {});
    say(/عقد الراصد/.test(day) && /QQQ/.test(day) && /701/.test(day) && /ويُحمى ربحه بوقف متحرك/.test(day) && okFit(await fit(page)), `${vp.width}: ‏D1230 وعقدُ الراصد في محفظة صقر بلوحته`, day);
    say(rows === "own,goal,big,buy,day" && folds === "sup-big,sup-buy,sup-day,sup-goal" && /عقد المؤشر المفرد/.test(buy) && /عند 7,360 فأعلى/.test(buy) && /1\.7–3\.1%/.test(buy) && /دفع \$200/.test(buy) && /بلا بيع أي عقد/.test(buy) && okFit(f3) && /60% من الرصيد على الأكثر، وتقل الحصة مع نموه/.test(way) && /وتقل الحصة مع نمو الرصيد حتى\s*10%\s*عند\s*\$10,000/.test(txt) && okFit(f1) && okFit(f2) && !errs.length, `١٣ ‏D1185 ‏${vp.width} الخططُ الموقوفةُ لا سطرَ لها ولا لوحة، وحصّةُ الصفقة تقلّ مع نموّ الرصيد (‏D1186)`, JSON.stringify({ rows, folds, buy, f3, way, txt, f1, f2, errs }).slice(0, 1200));
  })),
  /* ‏D1106 (المالك 2026-12-22): «كشفُ حسابٍ للصفقات… محدّدَ التاريخ أو كاملاً» */
  ...[[PHONE, "dark"], [SMALL, "light"], [DESK, "light"]].map(([vp, theme]) => () => scene({ vp, theme, stmt: [4, 3, 2, 1].map(i => ({ no: `SQ-2026-000${i}`, from: "2026-11-01", to: "2026-11-30", full: i === 4, issued: `2026-12-0${i}T18:00:00+00:00`, name: i === 4 ? "الاسم المحفوظ" : "", n: i - 1, net: 12.5 * i })) }, async ({ page, T, go, shot, posts, errs }) => {
    /* ‏D1155 (المالك 2026-12-24): «كشف حساب خليه في الإعدادات ولا يزاحم الصفحة» */
    await go("trade"); const crowd = await page.locator('[data-role="su-stmt"]').count(); await go("rules");
    const q = s => page.locator(`[data-role="${s}"]`), shut = await q("su-stmt").getAttribute("data-open");
    await q("su-stmt-open").click(); await sleep(600);
    const a = await page.evaluate(() => ({ spans: [...document.querySelectorAll('[data-role="su-stmt"] [data-span]')].map(b => b.textContent + (b.getAttribute("aria-checked") === "true" ? "*" : "")).join(), rows: document.querySelectorAll('[data-role="su-stmt-row"]').length, d: Math.round(document.querySelector(".su-st-d").getBoundingClientRect().height), name: document.querySelector('[data-role="su-stmt-name"]').value }));
    say(!crowd && shut === "0" && a.spans === "كامل*,هذا الشهر,الشهر الماضي,فترة محددة" && a.rows === 3 && a.d < 3 && a.name === "الاسم المحفوظ" && /SQ-2026-0004\s*كامل حتى 30\/11\/2026\s*\+\$50\.00\s*الصفقات 3/.test(await T('[data-role="su-stmt-row"]')), `٩ كشفُ الحساب مطويٌّ في «الصفقات» (${vp.width} · ${theme}): أربعُ فترات، وآخرُ ثلاثة كشوفٍ بأرقامها، والاسمُ كما كُتب آخرَ مرّة`, JSON.stringify({ shut, ...a, r: await T('[data-role="su-stmt-row"]') }));
    await page.locator('[data-span="pick"]').click(); await sleep(500);
    await q("su-stmt-from").fill("2026-12-18"); await q("su-stmt-to").fill("2026-12-17"); await sleep(120);
    const wrong = await q("su-stmt-go").isDisabled();
    await q("su-stmt-to").fill(nyDay); await sleep(120);
    await page.locator('[data-role="su-stmt"]').scrollIntoViewIfNeeded(); const ft = await fit(page); await shot("stmt");
    const [w] = await Promise.all([page.context().waitForEvent("page"), q("su-stmt-go").click()]); await w.waitForURL(/view\?no=SQ-2026-0005/, { timeout: 6000 }).catch(() => {}); await sleep(300);
    const p1 = posts.at(-1), first = await T('[data-role="su-stmt-row"]'), u1 = w.url();
    say(wrong && okFit(ft) && p1.bk === "us" && p1.from === "2026-12-18" && p1.to === nyDay && p1.name === "الاسم المحفوظ" && /no=SQ-2026-0005/.test(u1) && first.startsWith("SQ-2026-0005"), "٩ب فترةٌ محددة تفتح حقلَيها، والمعكوسةُ لا تُصدَر، والكشفُ يُفتح ويسبق غيرَه في القائمة", JSON.stringify({ wrong, ft, p1, u1, first }));
    /* قِيس 2026-12-24: ونافذةُ الكشف مفتوحةٌ فوق الصفحة قد يقف التمريرُ الناعم (‏.app-main) فيبقى الزرُّ خارج الشاشة ثمانيَ ثوانٍ (‏1 من 20)، والمباشرُ يعمل — فيُمرَّر إليه ثمّ يُضغط */
    const hit = async l => { await l.evaluate(e => e.scrollIntoView({ block: "center", behavior: "instant" })); return l.click(); };
    await hit(page.locator('[data-span="last"]')); await sleep(450);
    const [w2] = await Promise.all([page.context().waitForEvent("page"), hit(q("su-stmt-go"))]); await w2.waitForURL(/view\?no=/, { timeout: 6000 }).catch(() => {});
    const p2 = posts.at(-1), end = new Date(Date.UTC(+nyDay.slice(0, 4), +nyDay.slice(5, 7) - 1, 0)).toISOString().slice(0, 10);
    const [w3] = await Promise.all([page.context().waitForEvent("page"), hit(q("su-stmt-row").nth(1))]); await w3.waitForURL(/view\?no=SQ-2026-0005/, { timeout: 6000 }).catch(() => {});
    await q("su-stmt-name").fill("خطأ"); await hit(page.locator('[data-span="all"]'));
    const [w4] = await Promise.all([page.context().waitForEvent("page"), hit(q("su-stmt-go"))]); await sleep(700);
    say(p2.from === end.slice(0, 8) + "01" && p2.to === end && /no=SQ-2026-0005/.test(w3.url()) && w4.isClosed() && await T('[data-role="su-stmt-err"]') === "تعذّرت طباعةُ الكشف" && !posts.at(-1).from && !errs.length, "٩ج الشهرُ الماضي بيومَيه، وصفُّ الكشف يفتحه، وما تعذّر يُقال بسببه وتُغلق صفحتُه", JSON.stringify({ p2, end, u3: w3.url(), shut: w4.isClosed(), e: await T('[data-role="su-stmt-err"]'), last: posts.at(-1), err: errs[0] }));
  })),
  () => scene({ vp: PHONE, theme: "dark", still: true }, async ({ page, go }) => {
    const mo = () => page.evaluate(() => { const c = s => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; }; const z = x => !x || /^0s(, 0s)*$/.test(x);
      return { pane: c('[data-role="su-pane"]')?.animationName, fill: z(c(".su-fill")?.transitionDuration), fold: z(c(".su-fold-b")?.transitionDuration), wing: c(".sqe-wing")?.animationName, ink: z(c(".su-ink")?.transitionDuration) }; });
    await go("trade");
    const still = await mo();
    await page.emulateMedia({ reducedMotion: "no-preference" }); await go("rules");
    const mv = await mo();
    say(still.pane === "none" && still.fill && still.fold && still.ink && mv.pane !== "none" && !mv.fill && !mv.fold && !mv.ink, "٨ج التبويبُ والقوسان والطيُّ بانسياب — وتسكن كلُّها مع تقليل الحركة", JSON.stringify({ still, mv }));
  }),
]);
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
