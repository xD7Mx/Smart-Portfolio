// ─────────────────────────────────────────────────────────────────────────
// D1232 — محفظةُ صقر على المضاربة اليومية (المالك 2026-12-30: «أعد تصميم محفظة صقر وخليها محفظة بواجهة أبسط، وفي الصفقات ضع هناك راصد العقود… جهة السوق»
// · «عند عدم الاتفاق يذكر محايد أو أيام العرضية أو الركود» · «بطاقة الترشيح هذه تكون للصفقات… ١ العقد ٢ الدخول ٣ الخروج» · «تقدمنا السابق يكون بالأرشيف»):
//  ١ «المحفظة»: القيمةُ وصافي الربح، ثمّ صفقةُ اليوم متى وُجدت، ثمّ المنحنى والأسابيع، والأهدافُ والأرقامُ مطويّتان — لا مقارنةَ خططٍ ولا ترشيح
//  ٢ «الصفقات»: جهةُ السوق أوّلاً، ثمّ المفتوحُ بإدارته، ثمّ المغلقةُ ببطاقتها، ثمّ الأرشيفُ والسجلُّ مطويَّين — ولا سطورَ رصدٍ للخطط السابقة
//  ٣ القلب: جناحاه نصيبا الشراء والبيع بلونيهما وبينهما كلمةُ السوق — وأحوالُه كلُّها: محايد · عرضي · ركود · شراء · بيع · أمر · مفتوحة · انتهت · تعذّر · توقّف · مغلق · بلا قراءة · فات الوقت
//  ٤ البطاقةُ للعقد المشترى وحدَه: العقدُ ثمّ الدخولُ ثمّ الخروج، وفي الخروج ما حُفظ من الربح
//  ٥ الأرشيف: المحافظُ والخططُ السابقةُ بنتائجها — والمضاربةُ اليومية أوّلُ المسارات في «الإعدادات»
//  ٧ ‏D1233 · ‏D1236 «الإعدادات»: إدارةُ المخاطر — تلقائيّةٌ كلُّها، وكلُّ خيارٍ يُحفظ بضغطته وحدَه، وما يرفضه الخادمُ يُقال سببُه ويعود كما كان، والصبغةُ تنزلق
//  ٨ ‏D1234 (المالك 2026-12-30: «ضع فونيكس صقر البطاقة البنفسجية في تبويب الصفقات والغِ الصفَّ فوقها»، و«احذف الاثنين… ونكتفي بالحالة فقط»، و«احذف كلمة صافي الربح 30/12»):
//    الفينيكسُ في رأس بطاقة «جهة السوق» بلا صفٍّ فوقها، وسببُ ما لم يُشترَ سطرٌ فيها؛ وتحت القلب كلمةُ الحال وحدَها؛ وصافي الربح رقمٌ بلا عبارة؛ و«ألاحظ خطاً أحمر فوق الأخضر»: لا نقطةَ حمراءَ في نصيب الأخضر من الشريط، نقطةً نقطةً على شاشة الجوال
//  ٩ ‏D1267 (المالك 2026-12-31: «أوامر الخروج… لا تتحدث مع حركة السعر» · «والأوامر في إدارة المركز متعطلة»): سطرُ المركز من أوامر الوسيط القائمة، و«الأوامر» تُحفظ
//    على صفقة المضاربة وتُقال بعد قيامها، و«تلقائي» يعيدها إلى الإعدادات، وما يرفضه الخادمُ يُقال سببُه، و«إغلاق» يقول «يُباع الآن» ويخفي أزرارَه
//  ٦ المظهران والحاسوبُ والجوال: لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيض، والحركةُ تسكن مع تقليلها
//    node scripts/audit/day_ui_d1232.mjs        (‏SHOTS=مجلّد لحفظ الصور · ‏ONLY=حالٌ واحدة)
// ─────────────────────────────────────────────────────────────────────────
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5430;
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
const SHOTS = process.env.SHOTS, ONLY = process.env.ONLY;
const H = 3600e3, M = 60e3, now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00";
const ny = d => new Date(d ?? now).toLocaleDateString("en-CA", { timeZone: "America/New_York" }), day = ny(), next = ny(now + 864e5);
const occ = (s, t, k) => `${s}${next.slice(2).replace(/-/g, "")}${t === "put" ? "P" : "C"}${String(Math.round(k * 1000)).padStart(8, "0")}`;
const CLOSED = new Set(["shut", "dawn"]);
const SES = m => ({ us: { market: "us", state: CLOSED.has(m) ? "closed" : "open", label: "", detail: "", next: iso(now + 2 * H) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * H) } });
const sd = (word, up, spy, qqq, o = {}) => ({ at: iso(now - M), today: true, word, since: iso(now - 12 * M), up, n: 37, spy, qqq, ...o });
const SIDE = { mixed: sd("mixed", 18, 1, -2), range: sd("range", 21, 0, 1), flat: sd("flat", 19, 0, 0), call: sd("call", 27, 5, 5), put: sd("put", 10, -5, -5), order: sd("put", 9, -5, -5), order3: sd("put", 9, -5, -5), hold2: sd("put", 8, -5, -4), hold: sd("put", 8, -5, -4), lock: sd("call", 30, 5, 5), watch: sd("call", 30, 5, 5), done: sd("mixed", 17, 2, -1),
  error: sd("call", 26, 5, 5), fault: sd("call", 26, 5, 5, { at: iso(now - 9 * M) }), off: sd("put", 11, -5, -5), shut: sd("put", 12, -5, -5, { today: false, at: iso(now - 20 * H) }), dawn: null, none: null, late: sd("mixed", 20, 2, 1), early: sd("call", 25, 5, 5), wait15: sd("call", 26, 5, 5), no: sd("put", 10, -5, -5) };
const C = occ("SPY", "put", 702), row = (state, o = {}) => ({ contract: C, symbol: "SPY", type: "put", strike: 702, expiry: next, ask: 1.68, state, err: null, ...o });
const BUY = iso(now + 9 * M);      // ‏D1258: ثبتت الجهةُ ولم يبلغها سعرُ الوسيط المتأخّر
const DAILY = m => ({ buy: m === "wait15" ? BUY : null, why: m === "no" ? "لا يوجد عقد يتسع له الرصيد الآن." : null, from: iso(now + (m === "early" ? 20 * M : -90 * M)), to: iso(now + (m === "late" ? -5 * M : 2 * H)), row: m === "order" ? row("sent") : m === "order3" ? row("sent", { qty: 3 }) : m === "error" ? row("error", { err: "رفض الوسيط الأمر." }) : m === "late" ? row("missed") : ["hold", "lock", "watch", "hold2"].includes(m) ? row("held") : m === "done" ? row("closed") : null });
const UP = m => m === "lock" || m === "watch";                         // ‏watch (‏D1244): بلغ ربحَه وأمرُ بيعه ليس لدى الوسيط
const POS = m => ({ id: "x1", kind: "option", contract: C, symbol: "SPY", type: "put", strike: 702, expiry: next, qty: m === "hold2" ? 2 : 1, entry_px: 1.64, cost: 165.2, opened: iso(now - 70 * M), stop: 0, peak: UP(m) ? 2.46 : 1.7, bid: UP(m) ? 2.4 : 1.51, S: 703.1, why: [], src: "saqr", auto: true,
  managed: true, fwd: true, day: `${day}#1`, lock: UP(m) ? 2.05 : null, bk: { sleeve: "main", state: "held", fill_px: 1.64 }, value: UP(m) ? 240 : 151, pl: UP(m) ? 74.8 : -14.2, pl_pct: UP(m) ? 45.3 : -8.6 });
const DONE = { ...POS("lock"), lock: null, exit_px: 2.05, proceeds: 203.8, closed: iso(now - 12 * M), pl: 38.6, pl_pct: 23.4, fee_in: 1.2, fee_out: 1.2, reason: "lock", reason_ar: "نزل إلى الوقف المتحرك" };
const CUT = { ...DONE, id: "x0", contract: occ("QQQ", "call", 603), symbol: "QQQ", type: "call", strike: 603, day: `${ny(now - 864e5 * 2)}#1`, opened: iso(now - 50 * H), closed: iso(now - 47 * H), exit_px: 1.12, pl: -54.4, pl_pct: -33, reason: "flip", reason_ar: "انقلبت جهة السوق" };
const goal = { pct: 5, was: 0, next: 10, value: 275, left: 12 };
const AIMS = own => (own || [{ name: "الهدف الأول", amount: 10000 }, { name: "الهدف الثاني", amount: 100000 }, { name: "الهدف الثالث", amount: 1000000 }]).map(a => ({ name: a.name, amount: +a.amount, marks: [30, 50, 100].map(x => Math.round(a.amount * x / 100)) }));   // ‏D1237
/* ‏D1239: المفتوحُ يتبع إعداداتِ الخروج، كما في الخادم */
const LEGS = (s, n) => (n > 1 ? Array.from({ length: n }, (_, i) => [i + 1, s.legs?.[i] ?? s.aim ?? 0]) : null);   // ‏D1240
const EXIT = (p, m, s) => { const cut = (s.cut ?? 50) / 100, tr = (s.trail ?? 15) / 100, L = LEGS(s, p.qty), aim = !L ? (s.aim ?? 0) / 100 : L.every(x => x[1] === L[0][1]) ? L[0][1] / 100 : null, fl = p.peak * (1 - tr); return { ...p, cut, aim, legs: L && L.map(([i, a]) => [i, a / 100]), arm: tr ? Math.ceil(100 * (1.64 + .03) / (1 - tr)) / 100 : null, lock: !tr || fl < 1.67 ? null : UP(m) && tr === .15 ? p.lock : fl, kept: m === "lock" && tr === .15 ? { px: 2.05, pl: 39.15 } : null }; };
const RISK = (eq, s, q) => { const k = q || s.lots || 1, L = LEGS(s, k), n = s.size ?? 85, cut = s.cut ?? 50, tr = s.trail ?? 15, x = eq * n / 100, r = v => +v.toFixed(2), p = v => +(100 * v / eq).toFixed(1), lose = x * (cut || 100) / 100, win = (L ? x * L.reduce((a, l) => a + l[1], 0) / k : x * (s.aim || 0)) / 100 || null;
  return { amount: r(x), size: n, loss: r(lose), loss_pct: p(lose), gain: win && r(win), gain_pct: win && p(win), legs: L, keep: tr ? Math.ceil(100 * (x / 100 + .03) / (1 - tr / 100) / (x / 100) - 100) : null, auto: { size: 85, cut: 50, trail: 15 } }; };
const plan = (key, pl, n, wins) => ({ key, value: 250 + pl, pl, n, wins, open: 0, cycle: 1, hit: 0, short: 0, unknown: 0 });
const ST = (m, set) => {
  const pos = ["hold", "lock", "watch", "hold2"].includes(m) ? [EXIT(POS(m), m, set.guard === false ? {} : set)] : [], closed = m === "done" ? [DONE, CUT] : ["mixed", "lock"].includes(m) ? [CUT] : [], cash = 250 + closed.reduce((a, c) => a + c.pl, 0) - (pos.length ? 165.2 : 0), eq = +(cash + pos.reduce((a, p) => a + p.value, 0)).toFixed(2);
  return { market: "us", ccy: "USD", on: m !== "off", capital: 250, goal: 100000, cash, equity: eq, pl: +(eq - 250).toFixed(2), pl_pct: +((eq / 250 - 1) * 100).toFixed(1), progress: 1, started: "2026-12-30T07:00:00+00:00", positions: pos, closed, n_closed: closed.length, wins: closed.filter(c => c.pl > 0).length, losses: closed.filter(c => c.pl <= 0).length,
    win_rate: closed.length ? 50 : null, realized: 0, fees: 2.4, today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [["2026-12-30T07:00", 250], ["2026-12-30T17:00", 262.4], ["2026-12-30T20:00", eq]], signals: [], gates: [], log: [{ at: iso(now - 70 * M), kind: "buy", text: "شراء عقد SPY." }],
    settings: { per_trade: 250, mode: "balanced", auto: true, dip: false, rng: false, fwd: true, broker: true, ...set }, orders: [], day: null, session: null, last_cycle: iso(now - M), last_check: iso(now - M), health: {}, broker: { linked: true, name: "IBKR" }, running: { on: false, msg: "", at: null }, tier: { frac: 0.3, seats: 1 },
    record: { fwd: { n: 45, wins: 32, avg: 12.4, since: "2026-12-30" }, dip: { n: 3, wins: 1, avg: -4.1, since: "2026-12-21" } },      // ‏D1259
    runs: [{ started: "2026-12-17T18:59:00+00:00", ended: "2026-12-30T07:00:00+00:00", capital: 1000, equity: 866.7, trades: 4 }], rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [1, 8], tiers: [[500, 0.5, 2]] }, path_caps: { dip: { full: 200, mode: "scale" }, rng: { full: 400, mode: "gate" }, gap: { full: 800, mode: "scale" }, vol: { full: 1000, mode: "gate" }, trend: { full: 6000, mode: "gate" } },
    dip: null, rng: null, side: SIDE[m], daily: { ...DAILY(m), risk: RISK(eq, set.guard === false ? {} : set, pos[0]?.qty) }, weeks: [{ from: "2026-12-28", to: "2027-01-01", pct: 1.8, pl: 4.6, now: true }], goals: { aims: AIMS(set.aims), week: goal, month: goal },
    plans: { plans: { start: 250, goal: 1000, rows: [], past: [plan("buy", 19.42, 2, 2), plan("goal", 20.9, 2, 2), plan("flow", -65.3, 1, 0)] }, big: null, buy: null, weekly: null, fast: null, cvd: null, flow_put: null, hunt: null } };
};
const arow = (symbol, type, strike, entry, cur, mv, tr = null) => ({ contract: occ(symbol, type, strike), symbol, type, prem: 3.1e6, entry, cur, peak_pct: 40, now_pct: +((cur / entry - 1) * 100).toFixed(1), at: iso(now - H), mv, tr });
const PUT = [arow("SPY", "put", 702, 1.51, 1.64, -.6), arow("QQQ", "put", 598, 1.9, 2.4, -.8, { state: "on", pct: 20 }), arow("NVDA", "put", 176, 1.2, 1.5, -1.4), arow("TSLA", "put", 430, 2.0, 1.8, -.7)], CALL = [arow("AAPL", "call", 262.5, 1.4, 1.75, .9), arow("SPY", "call", 706, 1.6, 1.9, .5)];
const part = rows => ({ n: rows.length + 3, prem: 9e6, x2: 0, fit: rows.length, go: rows.length, won: [2, 3], rows, best: rows });
const AL = m => (["none", "dawn"].includes(m) ? { date: null, at: null, cap: 2.12, side: null, put: { ...part([]), n: 0 }, call: { ...part([]), n: 0 } } : { date: day, at: iso(now - 4 * M), cap: 2.12, side: SIDE[m], put: part(PUT), call: part(CALL) });

const browser = await chromium.launch({ executablePath: CHROME });
const DESK = { width: 1366, height: 900 }, PHONE = { width: 390, height: 844 }, SMALL = { width: 360, height: 780 };
async function scene({ vp, theme, mode, still = false, dpr = 1, own }, fn) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: SHOTS && !own ? 2 : dpr, colorScheme: theme, reducedMotion: still ? "reduce" : "no-preference" });
  const page = await ctx.newPage(), errs = [], posts = [], ords = [];
  let set = {}, patch = null, live = null;                            // ‏D1267: ما وُضع على المركز، ثمّ ما قام منه لدى الوسيط
  const S = () => { const d = ST(mode, set); return patch ? { ...d, positions: d.positions.map(p => ({ ...p, ...patch })) } : d; };
  page.setDefaultTimeout(8000);
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(([th]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_theme", th); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } }, [theme]);
  await page.route(u => !/^(localhost|127\.0\.0\.1)$/.test(u.hostname) && u.protocol.startsWith("http"), r => r.abort());
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr/settings") { const { market, ...x } = JSON.parse(r.request().postData() || "{}"); posts.push(x); if (x.aims?.some(a => +a.amount < 10)) return r.fulfill({ status: 422, contentType: "application/json", body: JSON.stringify({ detail: "رقم الهدف بين 10$ و1,000,000,000$." }) }); if (x.lots === 6) return r.fulfill({ status: 422, contentType: "application/json", body: JSON.stringify({ detail: "عدد العقود بين 1 و6، أو تلقائي." }) }); set = { ...set, ...("aim" in x ? { legs: null } : {}), ...x }; return r.fulfill(body(ST(mode, set))); }
    if (p === "/market/saqr") { const d = S(); if (live) { patch = { ...patch, held: live }; live = null; } return r.fulfill(body(d)); }
    if (/^\/market\/saqr\/(orders|close)\//.test(p)) {
      const { market, ...x } = JSON.parse(r.request().postData() || "{}"); ords.push([p.split("/")[3], x]);
      if (x.tp_px === 1.2) return r.fulfill({ status: 422, contentType: "application/json", body: JSON.stringify({ detail: "سعر الهدف أعلى من السعر الآن 1.51." }) });
      if (p.includes("/close/")) { patch = { ...patch, selling: true }; return r.fulfill(body(S())); }
      const own = x.tp_px || x.sl_px || x.trail_pct ? { take: x.tp_px, stop: x.sl_px, trail: x.trail_pct && x.trail_pct / 100 } : null;
      patch = { own, held: null }; live = { stop: own ? own.stop ?? null : .82, take: own?.take ?? null, eod: true };
      return r.fulfill(body(S()));
    }
    if (p === "/market/saqr/alerts") return r.fulfill(body(AL(mode)));
    if (p === "/market/saqr/broker") return r.fulfill(body({ linked: false, connected: false, snapshot: null, stale: null, err: null, health: {} }));
    if (p === "/market/sessions") return r.fulfill(body(SES(mode)));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 40000 }).catch(() => {});
  await page.waitForSelector('[data-role="su-heart"]', { timeout: 30000, state: "attached" }).catch(() => {});
  await page.evaluate(x => { const el = document.documentElement; el.classList.toggle("light", x === "light"); el.classList.toggle("dark", x === "dark"); }, theme);
  await sleep(1500);
  const go = async t => { await page.locator(`[data-role="sq-nav-main"] [data-view="${t}"]`).click().catch(() => {}); await sleep(650); };
  const shot = async n => { if (!SHOTS) return; await page.setViewportSize({ width: vp.width, height: 1900 }); await sleep(300); await page.screenshot({ path: `${SHOTS}/day-${n}-${vp.width}-${theme}.png` }).catch(() => {}); await page.setViewportSize(vp); await sleep(200); };
  try { await fn({ page, go, shot, errs, posts, ords }); } catch (e) { say(false, `${mode}: تعذّر الفحص`, String(e).replace(/\s*\n\s*/g, " | ").slice(0, 700)); }
  await ctx.close();
}
const fit = page => page.evaluate(() => {
  const root = document.querySelector('[data-role="su-pane"]'), W = document.documentElement.clientWidth;
  const lum = c => { const f = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]; };
  const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgba = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const bgOf = e => { const st = []; let img = false; for (let x = e; x; x = x.parentElement) { const c = getComputedStyle(x), b = rgba(c.backgroundColor); if (c.backgroundImage !== "none" && x !== document.body && x !== document.documentElement) img = true; if (b[3] > 0) st.push(b); if (b[3] >= 0.99) break; } let r = [255, 255, 255, 1]; for (const b of st.reverse()) r = over(b, r); return [r, img]; };
  const pr = document.createElement("i"); pr.style.color = "var(--pos-ink)"; root.appendChild(pr); const posInk = getComputedStyle(pr).color; pr.remove();
  let minT = 99, minF = 99, ov = 0; const low = [];
  const seen = e => { for (let x = e; x && x !== root; x = x.parentElement) { const c = getComputedStyle(x); if (c.visibility === "hidden" || c.display === "none" || x.getAttribute("aria-hidden") === "true") return false; } const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  root.querySelectorAll("button, input, a[href], [role=switch]").forEach(b => { if (!seen(b)) return; const r = b.getBoundingClientRect(); minT = Math.min(minT, r.height, r.width); });
  root.querySelectorAll("*").forEach(e => { if (e.closest("svg") || !seen(e)) return; const r = e.getBoundingClientRect(); ov = Math.max(ov, r.right - W, -r.left);
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return; const c = getComputedStyle(e); minF = Math.min(minF, parseFloat(c.fontSize));
    if (e.closest("[disabled]")) return; const [bg, img] = bgOf(e); if (img) return; const fg = over(rgba(c.color), bg), a = lum(fg), b = lum(bg), k = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    if (k < (c.color === posInk ? 3.2 : 4.5)) low.push(`${e.textContent.trim().slice(0, 18)}:${k.toFixed(1)}`); });
  return { minT: Math.round(minT), minF, ov: Math.round(ov), doc: document.documentElement.scrollWidth - W, low: [...new Set(low)].slice(0, 6), align: getComputedStyle(root).direction };
});
const okFit = m => m.minT >= 32 && m.minF >= 9.5 && m.ov <= 1 && m.doc <= 1 && !m.low.length && m.align === "rtl";

const heart = page => page.evaluate(() => { const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), S = q => T(document.querySelector(`[data-role="su-strip"] ${q}`)), h = document.querySelector('[data-role="su-heart"]'), t = s => (h?.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(), w = [...h.querySelectorAll(".su-side")], pick = n => { const e = document.createElement("i"); e.style.color = `var(${n})`; h.appendChild(e); const c = getComputedStyle(e).color; e.remove(); return c; }, name = { [pick("--pos-ink")]: "pos", [pick("--neg-ink")]: "neg" };
  return { mode: h.dataset.mode, beat: h.dataset.beat || "", tone: h.dataset.tone || "", title: S('[data-role="su-title"]'), sub: S('[data-role="su-sub"]'), chip: t('[data-role="sq-state"]'), chips: document.querySelectorAll('[data-role="sq-state"]').length, say: h.querySelectorAll('figcaption, [data-role="su-title"], [data-role="su-sub"]').length, base: t('[data-role="su-base"]'), word: h.querySelector('[data-role="su-side"]')?.dataset.side || "", gem: t(".su-gem-t"), ph: !!h.querySelector(".sqe"),
    fill: w.map(x => Math.round(parseFloat(x.querySelector(".su-fill").style.strokeDasharray))), ink: w.map(x => name[getComputedStyle(x.querySelector(".su-fill")).stroke] || "") }; });
/* ‏D1234: البطاقةُ وما فوقها — ارتفاعُ الشريط صفرٌ متى دُمج */
const board = page => page.evaluate(() => { const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), b = document.querySelector('[data-role="radar"]'), m = b?.querySelector('[data-role="su-mini"]'), r = m?.getBoundingClientRect(), nav = document.querySelector('[data-role="sq-nav-main"]').getBoundingClientRect(), st = document.querySelector('.su-hw-s').getBoundingClientRect();
  return { ph: Math.round(r?.width || 0), inHead: !!m?.closest(".hero-h"), beat: b?.dataset.beat || "", note: T(b?.querySelector('[data-role="radar-note"]')), strip: Math.round(st.height), top: b && b.getBoundingClientRect().top - nav.bottom > 40 ? "بعيدة" : "" }; });
/* نقاطُ الشريط كما رُسمت على الشاشة: كم صفّاً أحمرَ في نصيب الأخضر، وكم أخضر — بلا تغييرٍ في الصفحة، فإعادةُ رسمها تُخفي الخطّ */
const bar = async page => {
  await page.evaluate(() => Promise.all(document.getAnimations().filter(a => a.effect?.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0))));      // تُقاس اللوحةُ بعد انتهاء ظهورها، لا في أثنائه
  const c = await page.evaluate(() => { const p = document.querySelector('[data-role="radar-breadth"]'), r = p.querySelector("div").getBoundingClientRect(), i = p.querySelector("i").getBoundingClientRect(); return { x: i.right - i.width / 2, y: r.top - 4, h: r.height + 8 }; });
  const b = (await page.screenshot()).toString("base64");
  return page.evaluate(async ([d, c]) => { const im = new Image(); im.src = "data:image/png;base64," + d; await im.decode(); const z = im.width / innerWidth, k = document.createElement("canvas"); k.width = 1; k.height = Math.round(c.h * z); const x = k.getContext("2d"); x.drawImage(im, -Math.round(c.x * z), -Math.round(c.y * z)); const o = { red: 0, green: 0 };
    for (let j = 0; j < k.height; j++) { const [R, G, B] = x.getImageData(0, j, 1, 1).data; if (R > 150 && G < 90 && B < 90) o.red++; if (G > 110 && R < 90 && B < 130) o.green++; } return o; }, [b, c]); };
const kids = (page, role) => page.evaluate(r => [...document.querySelector(`[data-role="${r}"]`).children].map(e => e.dataset.role || e.className), role);
const cards = (page, sel) => page.evaluate(q => [...document.querySelectorAll(q)].map(c => { const t = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), li = [...c.querySelectorAll('[data-role="sj-steps"] > li')]; return { name: t(c.querySelector(".su-pos-t b")), end: t(c.querySelector(".su-pl")), cut: li.flatMap(e => [...e.querySelectorAll(".sj-main, .sj-sub")]).filter(e => e.scrollWidth > e.clientWidth + 1).length,
  steps: li.map(e => `${e.dataset.state}|${t(e.querySelector(".sj-lab"))}|${t(e.querySelector(".sj-main"))}|${t(e.querySelector(".sj-sub"))}`) }; }), sel);
const txt = page => page.evaluate(() => document.querySelector('[data-role="su-pane"]').textContent.replace(/\s+/g, " "));

async function full([label, vp, theme, mode, still]) {
  await scene({ vp, theme, mode, still, dpr: vp.width < 1024 ? 3 : 1 }, async ({ page, go, shot, errs, posts }) => {
    const held = mode === "lock", h = await kids(page, "su-home"), c = await cards(page, '[data-role="su-contracts"] > article'), f = [await fit(page)], folds = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-home"] .su-fold')].map(e => e.dataset.role + ":" + e.dataset.open));
    await shot(mode + "-home");
    const val = await page.evaluate(() => { const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), n = document.querySelector('[data-role="su-net"]'), a = document.querySelector('[data-role="su-equity"]').getBoundingClientRect(), b = n.getBoundingClientRect(); return { net: T(n), aria: n.getAttribute("aria-label"), low: Math.round(Math.abs(a.bottom - b.bottom)), x: T(document.querySelector(".su-curve-x")) }; });
    say(/^[+-]?\$[\d.,]+ [+-]?[\d.]+%$/.test(val.net) && val.aria === "صافي الربح" && val.low <= 12 && /^[\d/]+$/.test(val.x), `${label}: ٨ج صافي الربح رقمٌ بلا عبارة، وعلى خطّ القيمة، ولا حاشيةَ تحت المنحنى`, JSON.stringify(val));
    say(h.join() === (held ? "su-val,su-contracts,su-curve,su-weeks,su-folds" : "su-val,su-curve,su-weeks,su-folds") && folds.join() === "su-aims:0,su-figs:0" && (!held || (c.length === 1 && c[0].name === "SPY 702 بيعمفتوحة" && c[0].end === "+45.3%+$74.80")),
      `${label}: ١ «المحفظة»: القيمةُ${held ? " ثمّ صفقةُ اليوم" : ""} ثمّ المنحنى والأسابيع، والباقي مطويّ`, JSON.stringify({ h, folds, c }));
    await page.locator('[data-role="su-aims-open"]').click(); await page.locator('[data-role="su-figs-open"]').click(); await sleep(500); f.push(await fit(page));
    /* ‏D1237 (المالك 2026-12-30): «احذف هدف الأسبوع وهدف اليوم وهدف الشهر، وخلي تبويب الأهداف بنفس التصميم قابلاً لتعديل الاسم والرقم، ولم أجد فيه إلا الهدف الأول» */
    const aim = () => page.evaluate(() => { const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), A = [...document.querySelectorAll('[data-role="su-aim"]')]; return { left: T(document.querySelector('[data-role="su-goal-left"]')), all: A.map(e => `${T(e.querySelector("h4"))} ${T(e.querySelector('[data-role="su-aim-v"]'))} | ${[...e.querySelectorAll('[data-role="su-rung"]')].map(x => T(x) + (x.dataset.next ? "*" : "") + (x.dataset.done ? "✓" : "")).join(" ")}`),
      open: A.map(e => e.dataset.edit).join(""), h: A.map(e => Math.round(e.querySelector('[data-role="su-aim-form"]').getBoundingClientRect().height)), seen: A.map(e => getComputedStyle(e.querySelector("input")).visibility).join(), old: /هدف (الأسبوع|الشهر|اليوم)/.test(document.querySelector('[data-role="su-pane"]').textContent), err: T(document.querySelector('[data-role="su-aim-err"]')) }; });
    const G0 = await aim(), eq0 = mode === "lock" ? "$2,730" : "$2,804";
    say(G0.all.join(" / ") === "الهدف الأول $10,000 | $3,000* $5,000 $10,000 / الهدف الثاني $100,000 | $30,000 $50,000 $100,000 / الهدف الثالث $1,000,000 | $300,000 $500,000 $1,000,000" && G0.left === `يبقى ${eq0} حتى $3,000` && !G0.old && G0.open === "000" && G0.h.every(x => x === 0) && G0.seen === "hidden,hidden,hidden",
      `${label}: ٩ الأهدافُ الثلاثةُ معاً بمحطّاتها، ولا هدفَ أسبوعٍ ولا شهرٍ ولا يوم، والتعديلُ مطويّ`, JSON.stringify(G0));
    const box = page.locator('[data-role="su-aim"]').first(), fill = async (n, v) => { await box.locator('[data-role="su-aim-name"]').fill(n); await box.locator('[data-role="su-aim-num"]').fill(v); await box.locator('[data-role="su-aim-save"]').click(); await sleep(600); };
    await box.locator('[data-role="su-aim-edit"]').click(); await sleep(60); const mid = (await aim()).h[0]; await sleep(600); const G1 = await aim(); f.push(await fit(page)); await shot(mode + "-aims");
    await fill("سيارة جديدة", "5"); const G2 = await aim(); await fill("سيارة جديدة", "٥٠٠"); const G3 = await aim(); await shot(mode + "-aims2");
    say(G1.open === "100" && G1.h[0] > 90 && (still || mid < G1.h[0]) && G1.seen.startsWith("visible") && G2.err === "رقم الهدف بين 10$ و1,000,000,000$." && G2.open === "100" && G3.open === "000" && G3.h[0] === 0 && G3.all[0].startsWith("سيارة جديدة $500 | $150✓ $250") && G3.all[1].startsWith("الهدف الثاني $100,000")
      && JSON.stringify(posts.filter(x => x.aims).at(-1).aims) === '[{"name":"سيارة جديدة","amount":"500"},{"name":"الهدف الثاني","amount":100000},{"name":"الهدف الثالث","amount":1000000}]', `${label}: ٩ب والقلمُ يفتح الاسمَ والرقم بانسياب، ويُقبل الرقمُ العربيّ، والمرفوضُ بسببه والحقولُ مفتوحة`, JSON.stringify({ mid, G1: G1.h, G2: G2.err, G3 }));
    await box.locator('[data-role="su-aim-edit"]').click(); await sleep(500); await fill("الهدف الأول", "10000");
    if (held) say(c[0].cut === 0 && c[0].steps[0].startsWith("done|العقد|عقد بيع 702|الانتهاء ") && c[0].steps[1].startsWith("done|الدخول|عقد واحد بسعر 1.64|") && c[0].steps[2] === "now|الخروج|ربح محفوظ +$39.15|أمر بيع لدى الوسيط عند 2.05", `${label}: ٤ البطاقةُ: العقدُ ثمّ الدخولُ ثمّ الخروج بما حُفظ`, JSON.stringify(c[0].steps));
    await go("trade");
    const B = await board(page), wide = vp.width >= 1024;
    say(wide ? B.ph === 0 && B.strip === 0 : B.ph >= 56 && B.inHead && !B.top && B.strip === 0, `${label}: ٨د ${wide ? "القلبُ الكاملُ بجانب البطاقة فلا يتكرّر فيها" : "الفينيكسُ في البطاقة أوّلَ الشاشة"}`, JSON.stringify(B));
    await page.evaluate(() => document.querySelector('[data-role="radar"]').scrollIntoView({ block: "center" })); await sleep(300);
    const px1 = await bar(page); say(px1.red === 0 && px1.green >= 8, `${label}: ٨هـ لا خطَّ أحمرَ فوق الأخضر في شريط الجهتين`, JSON.stringify(px1));
    const k = await kids(page, "su-trades"), t = await txt(page), cl = await cards(page, '[data-role="su-closed"] article');
    await page.locator('[data-role="su-alerts-open"]').click(); await sleep(600); f.push(await fit(page)); await shot(mode + "-trade");
    const seeAr = () => page.evaluate(() => ({ runs: [...document.querySelectorAll('[data-role="su-archive-runs"] li')].map(e => e.textContent.replace(/\s+/g, " ").trim()), plans: [...document.querySelectorAll('[data-role="su-archive-plans"] li')].map(e => e.dataset.key + "|" + e.textContent.replace(/\s+/g, " ").trim()) }));
    say(k[0] === "su-radar" && k[1] === "su-open" && k.at(-1) === "su-closed" && !/السجل|الأرشيف/.test(t) && !k.includes("su-watch") && !k.includes("su-deals") && !/الترشيح|مرشّح|راصد العقود|أصابت سابقاً|تُسجل الجهة/.test(t) && cl.length === 1 && /^done\|الخروج\|بيع بسعر 1\.12\|.*انقلبت جهة السوق$/.test(cl[0].steps[2]),
      `${label}: ٢ «الصفقات»: جهةُ السوق ثمّ المفتوحُ ثمّ المغلقةُ آخرَها (‏D1259: ولا سجلَّ ولا أرشيف) — ولا ترشيحَ ولا رصدَ لخطّةٍ سابقة`, JSON.stringify({ k, cl }));
    await go("rules"); f.push(await fit(page)); await shot(mode + "-rules");
    const first = await page.evaluate(() => { const b = document.querySelector('[data-role="su-pane"] [role="switch"]'), r = b?.closest("li, article, [data-k], [data-role]"); return (r?.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60); });
    say(first.startsWith("المضاربة اليومية"), `${label}: ٥ب والمضاربةُ اليومية أوّلُ المسارات بمفتاحها`, first);
    /* ‏D1259 (المالك 2026-12-30: «انقل السجل والأرشيف… إلى صفحة الإعدادات بشكل مخفي نظيف»، «تسجل نسبة الفوز أمام كل مسار») */
    const rec = () => page.evaluate(() => { const b = document.querySelector('[data-role="su-records"]'), T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), x = b?.querySelector('[data-role="su-records-in"]');
      return { open: b?.dataset.open, title: T(b?.querySelector(".su-fold-h b")), h: Math.round(b?.querySelector(".su-fold-b").getBoundingClientRect().height ?? -1), v: x?.dataset.v, rows: b?.querySelectorAll('[data-role="sq-log-row"]').length, folds: [...document.querySelector(".su-set").children].filter(e => e.classList.contains("su-fold")).map(e => e.dataset.role).join() }; });
    const R0 = await rec(); await page.locator('[data-role="su-records-open"]').click(); await sleep(600); const R1 = await rec(); f.push(await fit(page)); await shot(mode + "-log");
    await page.locator('[data-role="su-records"] [data-v="arch"]').first().click(); await sleep(500); const R2 = await rec(), ar = await seeAr(); f.push(await fit(page)); await shot(mode + "-archive"); await page.locator('[data-role="su-records-open"]').click(); await sleep(500); const R3 = await rec();
    say(R0.open === "0" && R0.h <= 1 && R0.title === "السجل والأرشيف" && R0.folds === "su-stmt,su-records,su-extra" && R1.open === "1" && R1.h > 40 && R1.v === "log" && R2.v === "arch" && R2.rows === 0 && R3.h <= 1, `${label}: ٥ج السجلُّ والأرشيفُ سطرٌ واحدٌ مطويٌّ في «الإعدادات» يُبدَّل بينهما داخله`, JSON.stringify([R0, R1, R2, R3]));
    say(ar.runs.length === 1 && /^17\/12 – 30\/12بدأت بـ\$1,000\.00 · الصفقات 4\$866\.70-\$133\.30$/.test(ar.runs[0]) && ar.plans.length === 3 && ar.plans[0].startsWith("buy|") && /رابحة 2 من 2\+\$19\.42$/.test(ar.plans[0]), `${label}: ٥ الأرشيفُ: المحافظُ والخططُ السابقةُ بنتائجها`, JSON.stringify(ar));
    const win = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll('[data-role="sqx-path"]')].map(e => { const T = x => (x?.textContent || "").replace(/\s+/g, " ").trim(); return [e.dataset.path, `${T(e.querySelector('[data-role="sqx-win"]'))}|${/\$/.test(T(e.querySelector(".sqx-head")))}|${T(e.querySelector('[data-role="sqx-rec"] dd'))}`]; })));
    say(win.fwd === "71%|false|رابحة 32 من 45 · متوسط الصفقة +12.4% · منذ 30/12/2026" && win.dip === "33%|false|رابحة 1 من 3 · متوسط الصفقة -4.1% · منذ 21/12/2026" && win.rng === "|false|لا صفقات" && Object.keys(win).length === 6 && Object.values(win).every(x => x.includes("|false|")), `${label}: ٥د ونسبةُ الفوز مجرّدةً أمام كلّ مسارٍ من سجلّه بلا مبلغٍ بجانبها، وتفصيلُها داخلَه`, JSON.stringify(win));
    /* ‏D1236 · ‏D1241 (المالك: «اجعل الخيارات قابلة لتغير الرقم أو النسبة بزر أفضل من نشرها جانبياً»، «زر بسهم للأعلى أو للأسفل مع خيار التعديل اليدوي طبعاً بجانب التلقائي»): سطرٌ لكلّ إعداد، وما ضُغط متتابعاً يُحفظ مرّةً */
    const risk = () => page.evaluate(() => { const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), b = document.querySelector('[data-role="sq-risk"]'), row = r => { const B = [...r.children].filter(e => !e.matches(".sq-each")), t = B.map(e => e.getBoundingClientRect());
        return { name: T(B[0]), on: r.querySelector(".sq-auto")?.getAttribute("aria-pressed") === "true", v: T(r.querySelector(".stp-v")), one: Math.max(...t.map(x => x.top + x.height / 2)) - Math.min(...t.map(x => x.top + x.height / 2)) < 3, seq: B.map(e => e.className || "name").join() }; };
      const each = b.querySelector('[data-role="sq-each"]'), box = each?.querySelector(":scope > div");
      return { ...Object.fromEntries(["size", "cut", "trail", "aim", "lots"].map(k => [k, row(b.querySelector(`[data-role="sq-${k}"]`))])), dl: [...b.querySelectorAll("dl > div")].map(T), low: T(b.querySelector('[data-role="sq-risk-low"]')), err: T(b.querySelector('[data-role="sq-risk-err"]')), order: [...b.querySelectorAll(".sq-risk-l > .sq-risk-r")].map(e => e.dataset.role).join(),
        tall: Math.round(b.querySelector(".sq-risk-l").getBoundingClientRect().height), each: each && { open: each.dataset.open, h: Math.round(box.getBoundingClientRect().height), seen: getComputedStyle(box).visibility, rows: [...each.querySelectorAll('[data-role="sq-leg"]')].map(e => ({ ...row(e), i: e.dataset.i })) } }; });
    const at = (k, x) => page.locator(k > 0 ? `[data-role="sq-leg"][data-i="${k}"] [data-role="sq-leg-n-${x}"]` : `[data-role="sq-${k}-n-${x}"]`);
    const press = async (k, x, n = 1) => {
      if (x === "auto") await page.locator(`[data-role="sq-${k}-auto"]`).click(); else if (x === "up" || x === "down") for (let i = 0; i < n; i++) await at(k, x).click();
      else { await at(k, "v").click(); await at(k, "in").fill(`${x}`); await at(k, "in").press("Enter"); }
      await sleep(x === "up" || x === "down" ? 1150 : 600); return risk(); };
    const L = [await risk(), await press("lots", "up", 3), await press("lots", 6), await press("lots", "auto")], K = ["size", "cut", "trail", "aim", "lots"];
    await shot(mode + "-risk");
    say(K.every(k => L[0][k].on && L[0][k].one && L[0][k].seq === "name,sq-auto,stp") && L[0].order === "sq-size,sq-cut,sq-trail,sq-aim,sq-lots" && K.map(k => `${L[0][k].name} ${L[0][k].v}`).join() === "حجم الصفقة 85%,وقف الخسارة 50%,الوقف المتحرك 15%,الهدف مفتوح,عدد العقود —" && L[0].tall <= (wide ? 175 : 285) && !L[0].each
      && /^مبلغ الصفقة\$[\d.]+\s*85% من الرصيد$/.test(L[0].dl[0]) && /^الخسارة عند الوقف-\$[\d.]+\s*42\.5% من الرصيد$/.test(L[0].dl[1]) && /^الربح عند الهدفمفتوح\s*وقف متحرك من \+(19|20)%$/.test(L[0].dl[2]) && !L[0].low,
      `${label}: ٧ إدارةُ المخاطر: خمسةُ أسطرٍ لا أكثر، «تلقائي» وبجانبه الرقمُ بسهميه، والمبلغُ والخسارةُ والهدفُ فوقها`, JSON.stringify(L[0]));
    say(L[1].lots.v === "3" && !L[1].lots.on && L[2].lots.v === "3" && L[2].err === "عدد العقود بين 1 و6، أو تلقائي." && L[3].lots.on && !L[3].err && JSON.stringify(posts.filter(x => "lots" in x)) === '[{"lots":3},{"lots":6},{"lots":null}]',
      `${label}: ٧ب وثلاثُ ضغطاتٍ متتابعةٍ تُحفظ مرّةً، والرقمُ يُكتب، والمرفوضُ بسببه ويعود كما كان`, JSON.stringify({ posts, L: L.map(x => [x.lots, x.err]) }));
    await press("size", 20); await press("cut", "٢٥"); await press("trail", "down", 3); const M2 = await press("aim", "50%"); f.push(await fit(page)); await shot(mode + "-risk2");
    say(/^مبلغ الصفقة\$[\d.]+\s*20% من الرصيد$/.test(M2.dl[0]) && /5% من الرصيد$/.test(M2.dl[1]) && /^الربح عند الهدف\+\$[\d.]+\s*10% من الرصيد$/.test(M2.dl[2]) && M2.trail.v === "بلا" && M2.size.v === "20%" && !M2.size.on && M2.low === "قد لا يتوفر عقد بهذا المبلغ." && JSON.stringify(posts.slice(-4)) === '[{"size":20},{"cut":25},{"trail":0},{"aim":50}]',
      `${label}: ٧ج وبأرقام كشف المالك ‏20 و25 و50٪: خسارةُ 5٪ من الرصيد وهدفُ 10٪`, JSON.stringify({ dl: M2.dl, low: M2.low, posts: posts.slice(-4) }));
    /* ‏D1240 (المالك: «لو دخلنا بأكثر من عقد وقررت خروج اثنين بنسبة كذا وبقاء الثالث أو نسبة أرفعها لكل عقد») */
    if (!held) {
      await press("size", "auto"); await press("aim", "auto"); const e0 = await press("lots", 3); await page.locator('[data-role="sq-each-b"]').click(); await sleep(500); const e1 = await risk();
      await press(1, 50); const e2 = await press(2, "up", 5); f.push(await fit(page)); await shot(mode + "-legs"); const e3 = await press("aim", "auto"); await press("lots", "auto");
      say(e0.each?.open === "0" && e0.each.h === 0 && e0.each.seen === "hidden" && e1.each.open === "1" && e1.each.h >= 140 && e1.each.rows.map(r => `${r.name} ${r.v}`).join() === "العقد 1 مفتوح,العقد 2 مفتوح,العقد 3 مفتوح" && e2.each.rows.map(r => r.v).join() === "50%,50%,مفتوح" && e2.each.rows.every(r => r.one) && e2.aim.v === "متفاوت" && !e2.aim.on
        && /^الربح عند الهدف\+\$[\d.]+/.test(e2.dl[2]) && e3.each.rows.every(r => r.v === "مفتوح") && e3.aim.on && JSON.stringify(posts.filter(x => "legs" in x)) === '[{"legs":[50,0,0]},{"legs":[50,50,0]}]', `${label}: ٧هـ ولكلّ عقدٍ هدفُه متى زادت على عقد: اثنان عند 50٪ والثالثُ مفتوح`, JSON.stringify({ e0: e0.each, e2: [e2.each, e2.aim, e2.dl[2]], e3: e3.each?.rows.map(r => r.v), p: posts.filter(x => "legs" in x) }));
    }
    /* ‏D1239 (المالك 2026-12-30): «عند وضع العقد مثلاً بلا وقف هل تسجل البطاقة بلا وقف» */
    if (held) {
      const out = async () => { await go("dash"); const x = (await cards(page, '[data-role="su-contracts"] > article'))[0]; return x.steps[2] + (x.cut ? " مقطوع" : ""); };
      const o1 = await out(); f.push(await fit(page)); await go("rules"); await press("aim", "auto"); await press("cut", 0); const o2 = await out(); await shot(mode + "-nostop"); await go("rules"); await press("cut", "auto"); await press("trail", "auto"); const o3 = await out();
      say(o1 === "now|الخروج|وقف 1.23|الهدف 2.46" && o2 === "now|الخروج|بلا وقف|يُباع قبل إغلاق اليوم" && o3 === "now|الخروج|ربح محفوظ +$39.15|أمر بيع لدى الوسيط عند 2.05", `${label}: ٧د وما يُغيَّر من الخروج يظهر على بطاقة الصفقة المفتوحة ساعتَه`, JSON.stringify([o1, o2, o3]));
    }
    /* ‏D1261 (المالك 2026-12-31: «اجعل لها زر تفعيل، عندما تكون مفعلة فهي تعمل بشكل عام لحماية رأس المال للمحفظة بغض النظر عن المسار نفسه») */
    await go("rules");
    const gd = () => page.evaluate(() => { const T = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), b = document.querySelector('[data-role="sq-risk"]'), w = b.querySelector(".sq-risk-b"), d = k => [...document.querySelectorAll(`[data-role="sqx-path"][data-path="${k}"] .sqx-rows > div`)].map(e => [T(e.querySelector("dt")), T(e.querySelector("dd"))]);
      const t = b.querySelector('[data-role="sq-guard"] .switch'); return { on: t.getAttribute("aria-checked") ?? t.className, s: T(b.querySelector('[data-role="sq-guard-s"]')), h: Math.round(w.getBoundingClientRect().height), all: Math.round(b.getBoundingClientRect().height), seen: getComputedStyle(w).visibility, move: getComputedStyle(w).transitionDuration.split(",")[0], x: d("dip").concat(d("rng"), d("fwd")).filter(x => /^(الخروج|حدّ الصفقة|حجم)/.test(x[0])).map(x => x[1]) }; });
    const g0 = await gd(); await page.locator('[data-role="sq-guard"] .switch').click(); await sleep(700); const g1 = await gd(); f.push(await fit(page)); await shot(mode + "-guard-off"); await page.locator('[data-role="sq-guard"] .switch').click(); await sleep(700); const g2 = await gd(); await shot(mode + "-guard-on");
    say(g0.s === "على كل المسارات" && g0.h > 150 && g1.s === "كل مسار بقاعدته" && g1.h === 0 && g1.seen === "hidden" && g1.all < 90 && g2.h === g0.h && g2.s === g0.s && g0.on !== g1.on && (still ? g0.move === "0s" : g0.move !== "0s") && JSON.stringify(posts.filter(x => "guard" in x)) === '[{"guard":false},{"guard":true}]'
      && g0.x.filter(x => x.includes("إدارة المخاطر")).length === 4 && !g1.x.some(x => x.includes("إدارة المخاطر")), `${label}: ٧و زرُّ إدارة المخاطر: مفعّلةً تُعرض أرقامُها ويقول كلُّ مسارٍ ما تفعله به، وموقوفةً تُطوى`, JSON.stringify([g0, g1, g2.h, posts.filter(x => "guard" in x)]));
    const rest = still ? await page.evaluate(() => getComputedStyle(document.querySelector(".su-fill")).transitionDuration + getComputedStyle(document.querySelector('[data-role="su-pane"]')).animationName) : "";
    say(f.every(okFit) && !errs.length && (!still || rest === "0snone"), `${label}: ٦ لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيض${still ? "، والحركةُ ساكنة" : ""}`, JSON.stringify({ f, rest, e: errs[0] }));
  });
}
/* ٣ أحوالُ القلب: ما يُقرأ فيه وسرعةُ نبضه */
/* ما يُقال في بطاقة «جهة السوق» متى كان له سبب — وما عداها بلا سطر */
const NOTE = { no: "لا يوجد عقد يتسع له الرصيد الآن.", order: "أمر شراء قيد التنفيذ: عقد بيع SPY 702 بحدّ $168.00", order3: "أمر شراء قيد التنفيذ: 3 عقود بيع SPY 702 بحدّ $504.00", error: "لم يُنفَّذ شراء اليوم. رفض الوسيط الأمر.", late: "انتهى وقت الشراء اليوم، ولم يُنفَّذ الأمر بالسعر المحدد.", fault: "تعذّرت قراءة السوق، وتُعاد تلقائياً.", off: "صقر متوقف. لا مشتريات جديدة حتى يُفعَّل من الإعدادات.",
  wait15: `يشتري ${new Date(BUY).toLocaleTimeString("en-GB", { timeZone: "Asia/Riyadh", hour: "2-digit", minute: "2-digit" })}، فأسعار الحساب التجريبي متأخرة ربع ساعة.` };
const MODES = [
  ["mixed", h => h.mode === "wait" && h.word === "mixed" && h.base.startsWith("شراء18جهة السوقمحايد") && h.base.endsWith("بيع19") && h.title === "لا شراء الآن" && h.fill.join() === "49,51" && h.ink.join() === "pos,neg" && !h.gem, "بلا اتفاق ⇐ «محايد» وجناحاه نصيبا الجهتين بلونيهما"],
  ["range", h => h.word === "range" && h.base.includes("عرضي") && h.title === "لا شراء الآن", "صندوقا المؤشّر داخل نطاق أوّل نصف ساعة ⇐ «عرضي»"],
  ["flat", h => h.word === "flat" && h.base.includes("ركود") && h.title === "لا شراء الآن", "سوقٌ راكد ⇐ «ركود»"],
  ["call", h => h.mode === "near" && h.beat === "1.3" && h.word === "call" && h.base.includes("شراء27") && h.title === "يختار العقد", "جهةٌ ثابتة ⇐ يختار العقد ونبضُه أسرع"],
  ["early", h => h.mode === "near" && /^يبدأ الشراء \d\d:\d\d$/.test(h.title) && h.sub === "إن بقيت الجهة ثابتة", "قبل وقت الشراء ⇐ متى يبدأ"],
  ["wait15", h => h.mode === "near" && /^يشتري \d\d:\d\d$/.test(h.title) && h.sub === "أسعار الحساب التجريبي متأخرة ربع ساعة", "ثبتت الجهةُ وسعرُ الوسيط لم يبلغها ⇐ متى يشتري (‏D1258)"],
  ["no", h => h.mode === "near" && h.title === "ينتظر عقداً مناسباً" && h.sub === "لا يوجد عقد يتسع له الرصيد الآن.", "جهةٌ بلا عقدٍ يناسب ⇐ السببُ من الخادم"],
  ["order", h => h.mode === "order" && h.title === "أمر شراء قيد التنفيذ" && h.sub === "عقد بيع SPY 702 بحدّ $168.00", "أمرٌ قائم ⇐ عقدُه وحدُّه"],
  ["order3", h => h.mode === "order" && h.sub === "3 عقود بيع SPY 702 بحدّ $504.00", "أمرٌ بثلاثة عقودٍ ⇐ عددُها وحدُّه كلُّه"],
  ["hold2", h => h.mode === "hold" && h.title === "يحتفظ بعقدي بيع على SPY", "عقدان ⇐ بمعدودهما"],
  ["hold", h => h.mode === "hold" && h.tone === "neg" && h.title === "يحتفظ بعقد بيع على SPY" && h.sub === "يبيعه قبل إغلاق اليوم" && h.base.startsWith("سعر الشراء1.64خسارته الآن-8.6%") && h.fill.join() === "100,100", "صفقةٌ مفتوحة ⇐ متى تُباع، وخسارتُها الآن"],
  ["lock", h => h.mode === "hold" && h.tone === "pos" && h.sub === "الربح المحفوظ +$39.15", "ربحٌ أمرُ بيعه لدى الوسيط ⇐ يُقال كم"],
  ["watch", h => h.mode === "hold" && h.tone === "pos" && h.sub === "يبيعه قبل إغلاق اليوم", "وما ليس لدى الوسيط لا يُقال عنه محفوظ (‏D1244)"],
  ["done", h => h.mode === "wait" && h.title === "انتهت صفقة اليوم" && h.sub === "النتيجة +$38.60", "بِيعت ⇐ نتيجتُها"],
  ["error", h => h.title === "لم يُنفَّذ شراء اليوم" && h.sub === "رفض الوسيط الأمر.", "رفضٌ ⇐ سببُه"],
  ["late", h => h.title === "انتهى وقت الشراء اليوم" && h.sub === "لم يُنفَّذ الأمر بالسعر المحدد", "فات وقتُ الشراء ⇐ يُقال لماذا لم يُشترَ"],
  ["fault", h => h.mode === "fault" && h.beat === "" && h.title === "تعذّرت قراءة السوق" && /^آخر قراءة \d\d:\d\d، وتُعاد تلقائياً$/.test(h.sub), "قراءةٌ متأخّرة ⇐ لا تُعرض جهةً حيّة"],
  ["off", h => h.mode === "off" && h.beat === "" && h.title === "صقر متوقف", "أوقفه المالك ⇐ يسكن"],
  ["shut", h => h.title === "ينتظر الجلسة" && h.sub === "يقرأ جهة السوق بعد نصف ساعة من الافتتاح", "السوقُ مغلق ⇐ متى يُقرأ"],
  ["none", h => h.mode === "idle" && h.title === "ينتظر أول قراءة" && h.base.startsWith("شراء—") && h.fill.join() === "0,0", "مفتوحٌ بلا قراءة ⇐ لا رقمَ مختلَق"],
];
/* ٩ ‏D1267: أوامرُ المركز */
async function orders({ page, shot, ords, label }) {
  const $ = r => page.locator(`[data-role="${r}"]`), said = async () => ((await $("sp-held").textContent()) || "").replace(/\s+/g, " ").trim();
  const until = async re => { for (let i = 0; i < 24 && !re.test(await said()); i++) await sleep(500); return said(); };
  await page.locator('[data-role="su-manage"] button').first().click(); await sleep(600);
  const a = await said(), w = [];
  await $("sp-ord-edit").click(); await sleep(500);
  const first = await page.locator('[data-role="sp-ord-att"] button').evaluateAll(b => b.map(x => x.textContent + (x.getAttribute("aria-pressed") === "true" ? "*" : "")).join("،"));
  await page.locator('[data-role="sp-ord-att"] [data-v="bracket"]').click(); await sleep(450);
  await $("sp-ord-tp-px").fill("1.2"); await $("sp-ord-sl-px").fill("1.3"); await $("sp-ord-save").click(); await sleep(500);
  const no = await page.locator('[data-role="sp-ord-form"] .sp-err').textContent().catch(() => "");
  await $("sp-ord-tp-px").fill("2.5"); await sleep(200);
  const stale = await page.locator('[data-role="sp-ord-form"] .sp-err').count(), lit = await page.locator('[data-role="sp-ord-form"] .of-x.open [aria-pressed="true"]').count(); w.push(await fit(page)); await shot("orders-form"); await $("sp-ord-save").click(); await sleep(500);
  const b = await said(), c = await until(/لدى الوسيط: /); w.push(await fit(page)); await shot("orders-held");
  await $("sp-ord-edit").click(); await sleep(500);
  const again = [await page.locator('[data-role="sp-ord-att"] [aria-pressed="true"]').getAttribute("data-v"), await $("sp-ord-tp-px").inputValue(), await $("sp-ord-sl-px").inputValue()].join();
  await page.locator('[data-role="sp-ord-att"] [data-v="none"]').click(); await sleep(300); const sum = (await page.locator('[data-role="sp-ord-form"] .of-sum').textContent()).replace(/\s+/g, " ");
  await $("sp-ord-save").click(); const d = await until(/^الأوامر لدى الوسيط: /);
  await $("sp-close").click(); await sleep(300); await $("sp-close-ok").click(); await sleep(500);
  const e = await said(), left = await $("sp-ord-edit").count() + await $("sp-close").count(); w.push(await fit(page)); await shot("orders-selling");
  const T = { a, first, no, b, c, again, sum, d, e, left, ords };
  say(a === "يتابعه صقر كل دقيقة: وقف 0.82." && b === "أوامرك قيد الإرسال إلى الوسيط." && c === "أوامرك لدى الوسيط: وقف 1.30، هدف 2.50، بيع قبل الإغلاق." && d === "الأوامر لدى الوسيط: وقف 0.82، بيع قبل الإغلاق.", `٩ ${label}: سطرُ المركز من أوامر الوسيط القائمة، وما أُرسل ولم يقم يُقال عنه ذلك`, JSON.stringify(T));
  say(first === "تلقائي*،هدف،وقف خسارة،وقف متحرك،هدف ووقف" && no === "سعر الهدف أعلى من السعر الآن 1.51." && stale === 0 && lit === 0 && again === "bracket,2.50,1.30" && sum.endsWith("بإعدادات إدارة المخاطر") && JSON.stringify(ords.map(x => [x[0], x[1].tp_px, x[1].sl_px, x[1].trail_pct])) === '[["orders",1.2,1.3,null],["orders",2.5,1.3,null],["orders",null,null,null],["close",null,null,null]]',
    `٩ب ${label}: «الأوامر» تُحفظ على صفقة المضاربة، والمرفوضُ بسببه، و«تلقائي» يعيدها إلى الإعدادات`, JSON.stringify({ first, no, stale, lit, again, sum, ords }));
  say(e === "يُباع الآن لدى الوسيط." && left === 0 && w.every(okFit), `٩ج ${label}: و«إغلاق» يقول «يُباع الآن» ويخفي أزرارَه، والقياساتُ سليمة`, JSON.stringify({ e, left, w: w.filter(x => !okFit(x)) }));
}
const pool = async (n, jobs) => { const q = [...jobs]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await q.shift()(); })); };
/* الفحصُ نفسُه على النمط السابق: الأحمرُ خلفيةُ الشريط كلِّه ⇐ يرى الخطَّ فوق الأخضر، فإن لم يره فهو أعمى */
const WAS = ".pulse-b > div { display: block !important; background: var(--neg-bar) !important; } .pulse-b i { display: block !important; height: 100% !important; } .pulse-b > div::after { display: none !important; }";
await pool(4, [
  ...(!ONLY || ONLY === "bar" ? ["", WAS] : []).map(css => () => scene({ vp: PHONE, theme: "light", mode: "shut", dpr: 3, own: true /* حدُّ القياس بهذه الدقّة، ولو حُفظت الصور */ }, async ({ page, go }) => {
    if (css) await page.addStyleTag({ content: css }); await go("trade"); const n = await bar(page);
    say(n.green >= 20 && (css ? n.red > 0 : n.red === 0), css ? "٨و والفحصُ يرى الخطَّ على النمط السابق" : "٨و شريطُ الجهتين على شاشة الجوال: أخضرُ بلا خطٍّ أحمرَ فوقه", JSON.stringify(n));
  })),
  ...[["الجوال · داكن", PHONE, "dark", "mixed"], ["الحاسوب · فاتح", DESK, "light", "lock"], ["الجوال · فاتح", SMALL, "light", "lock", true], ["الحاسوب · داكن", DESK, "dark", "mixed"]].filter(x => !ONLY || ONLY === "full").map(x => () => full(x)),
  ...["light", "dark"].filter(() => !ONLY || ONLY === "orders").map(theme => () => scene({ vp: theme === "light" ? PHONE : DESK, theme, mode: "hold" }, async ({ page, go, shot, ords }) => { await go("trade"); await orders({ page, shot, ords, label: theme === "light" ? "الجوال · فاتح" : "الحاسوب · داكن" }); })),
  ...MODES.filter(([m]) => !ONLY || ONLY === m).map(([mode, ok, l], i) => () => scene({ vp: i % 2 ? SMALL : PHONE, theme: i % 3 ? "dark" : "light", mode }, async ({ page, go, shot, errs }) => {
    const h = await heart(page), f = [await fit(page)]; await shot(mode + "-m-home"); await go("trade"); f.push(await fit(page)); await shot(mode + "-m-trade");
    const b = await board(page), tag = mode.startsWith("hold") || UP(mode) ? "صفقة مفتوحة" : h.title;
    say(h.ph && ok(h) && f.every(okFit) && !errs.length, `٣ «${mode}»: ${l}`, JSON.stringify({ h, f: f.filter(x => !okFit(x)), e: errs[0] }));
    say(h.say === 0 && h.chips === 1 && h.chip === tag && b.top === "" && b.ph >= 56 && b.inHead && b.strip === 0 && b.note === (NOTE[mode] || "") && b.beat === h.beat, `٨ «${mode}»: كلمةُ الحال وحدَها تحت القلب، والفينيكسُ في البطاقة بلا صفٍّ فوقها${NOTE[mode] ? "، وسببُها فيها" : ""}`, JSON.stringify({ chip: h.chip, say: h.say, b }));
    if (mode === "hold") { await go("dash"); const x = (await cards(page, '[data-role="su-contracts"] > article'))[0]; await shot("hold-arm"); say(x.steps[2] === "now|الخروج|وقف 0.82|الوقف المتحرك من 1.97" && !x.cut, "٤ب والبطاقةُ تقول الوقفَ والسعرَ الذي يبدأ عنده حفظُ الربح (‏D1238)", JSON.stringify(x.steps)); }
    if (mode === "watch") {      // ‏D1244 (المالك: «أريده عندما تظهر كلمة محفوظ أن يكون صادقاً»)
      await go("dash"); const x = (await cards(page, '[data-role="su-contracts"] > article'))[0], all = []; for (const t of ["dash", "trade", "rules"]) { await go(t); all.push(await page.evaluate(() => document.querySelector("main, #root").innerText.split("\n").filter(l => /محفوظ(?!ة)|يُحفظ/.test(l)).join("|"))); } await go("dash"); await shot("watch-card");
      say(x.steps[2] === "now|الخروج|وقف 2.05|يتابعه صقر كل دقيقة" && all.every(t => !t), "٤د وربحٌ بلا أمر بيعٍ لدى الوسيط: لا كلمةَ «محفوظ» في شيءٍ من شاشته، بل «وقف» بسعره ومن يتابعه", JSON.stringify([x.steps[2], all]));
    }
    if (mode === "hold2") {      // ‏D1240: عقدٌ يُباع عند هدفه والآخرُ يبقى — على البطاقة ساعتَها
      await go("rules"); await page.locator('[data-role="sq-each-b"]').click(); await sleep(450); const v = page.locator('[data-role="sq-leg"][data-i="1"]'); await v.locator('[data-role="sq-leg-n-v"]').click(); await v.locator("input").fill("30"); await v.locator("input").press("Enter"); await sleep(600);
      await go("dash"); const x = (await cards(page, '[data-role="su-contracts"] > article'))[0]; await shot("hold2-legs"); say(x.steps[2] === "now|الخروج|وقف 0.82|عقد واحد عند 2.13 الوقف المتحرك من 1.97" && !x.cut, "٤ج وعقدٌ يخرج عند 30٪ والثاني يُحفظ ربحُه: البطاقةُ تقولهما", JSON.stringify(x.steps));
    }
    await go("rules"); const again = await board(page); say(again.strip >= 60, `٨ب «${mode}»: وشريطُه في «الإعدادات» كما كان`, String(again.strip));
  })),
]);
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
