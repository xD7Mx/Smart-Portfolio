// ─────────────────────────────────────────────────────────────────────────
// D1215 · D1216 — بطاقةُ العقد ومسارُ الجاهزية في محفظة صقر الأمريكية (المالك 2026-12-29: «ويكون شكل العقد بالمحفظة في التطبيق العقد المرشح ثم الدخول ثم
// الخروج بنفس الشكل السابق الذي كان لدينا» و«لنضع له مسار نسبة حتى 100% الجاهزية الكاملة … ولنجعل المسار على ثلاث مراحل»):
//  ١ «المحفظة»: ما هو مفتوحٌ ثمّ العقدُ المرشّحُ أوّلُ ما يُرى بعد القيمة، كلٌّ بخطواته الثلاث، وما بُلغ منها عليه علامتُه
//  ٢ المرشّحُ في أحواله: يتبع السعرَ والسوقُ مفتوح · يُحدَّد في الجلسة القادمة وعند أيّ سعرٍ يُشترى · قبل عطلةٍ طويلة · كُتب واشتُري · كُتب ولم يُشترَ
//  ٣ مسارُ الجاهزية سطرٌ بنسبته وشريطه، يُفتح على مراحله الثلاث وشروطها كلِّها بأسمائها
//  ٤ «الصفقات»: المغلقةُ بالبطاقة نفسِها — دفعت أو لم تدفع أو بيعت — وتُفتح على تفصيلها، وما زاد على أربعٍ خلف «عرض الكل»
//  ٥ أوامرُ الخطط بالبطاقة نفسِها ونوعُ ليلتها (‏D1214)، والترشيحاتُ السابقةُ مطويّةً على حصيلتها
//  ٦ المظهران والحاسوبُ والجوال: لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيضٍ ولا نصٍّ مقصوص، والحركةُ تسكن مع تقليلها
//    node scripts/audit/deal_card_d1215.mjs        (‏SHOTS=مجلّد لحفظ الصور)
// ─────────────────────────────────────────────────────────────────────────
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5428;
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
const nyDay = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" }), day = n => new Date(now + n * D).toLocaleDateString("en-CA", { timeZone: "America/New_York" });
const OPEN = { wait: 0, skip: 0, none: 0 };                          // هذه والسوقُ مغلق، وغيرُها مفتوح
const SES = m => ({ us: { market: "us", state: m in OPEN ? "closed" : "open", label: "", detail: "", next: iso(now + 2 * H) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * H) } });
const PAIR = { id: "r1", kind: "option", name: "عند 7,370 فأعلى", contract: "XSP 2026-12-30 737/736P", symbol: "S&P 500", type: "range", strike: null, expiry: "2026-12-30", qty: 1, entry_px: 0.82, cost: 84.4, opened: "2026-12-29T20:56:00+00:00", stop: 0, peak: 0.9, bid: 0.9, S: 7412.3,
  why: [], src: "saqr", auto: true, managed: true, rng: true, sides: [{ right: "C", k: 737, px: 0.82, w: 1 }], win: 15.6, loss: -84.4, close: "2026-12-30T21:00:00+00:00", value: 90, pl: 5.6, pl_pct: 6.6, bk: { state: "held", fill_px: 0.82 } };
const DIP = { id: "d1", kind: "stock", contract: "TQQQ", symbol: "TQQQ", type: "stock", strike: null, expiry: null, qty: 3, entry_px: 49.42, cost: 148.26, opened: iso(now - 2 * D), stop: 0, peak: 52, bid: 51.88, ask: 51.9, S: 51.89,
  why: [], src: "saqr", auto: true, dip: true, mode: "calm", idx: "QQQ", n: 1, managed: true, value: 155.64, pl: 7.38, pl_pct: 5.0 };
const done = (p, x) => ({ ...p, id: "c" + x.closed, fee_in: 2.4, fee_out: 0, reason: "settled", reason_ar: "أُغلق S&P 500 عند 7,431.20 فوق الحد الأدنى.", ...x });
const CLOSED = [done(PAIR, { closed: "2026-12-30T21:00:00+00:00", exit_px: 1, proceeds: 100, pl: 15.6, pl_pct: 18.5 }), done(PAIR, { expiry: "2026-12-24", opened: "2026-12-23T20:56:00+00:00", closed: "2026-12-24T18:00:00+00:00", exit_px: 0, proceeds: 0, pl: -84.4, pl_pct: -100, reason_ar: "أُغلق S&P 500 عند 7,312.40 دون الحد الأدنى." }),
  done(DIP, { closed: "2026-12-22T21:00:00+00:00", exit_px: 51.2, proceeds: 153.6, pl: 5.34, pl_pct: 3.6, reason: "dip", reason_ar: "ارتدّ والمركز رابح" }), done(PAIR, { closed: "2026-12-21T21:00:00+00:00", exit_px: 1, proceeds: 100, pl: 15.6, pl_pct: 18.5 }), done(PAIR, { closed: "2026-12-18T21:00:00+00:00", exit_px: 1, proceeds: 100, pl: 12.1, pl_pct: 13.8 })];
const night = (date, exp, k, o = {}) => ({ date, exp, k, w: 0, qty: 1, state: "done", px: 0.9, paid: 100, pl: 7.71, kind: "strong", ...o });
const row = (date, exp, k, o = {}) => ({ date, exp, k, px: 7418.97, at: `${date}T20:56:00+00:00`, kind: null, close: 7431.2, ok: true, buy: null, ...o });
const PAST = [row("2026-12-23", "2026-12-24", 7330, { close: 7312.4, ok: false, kind: "dip", buy: night("2026-12-23", "2026-12-24", 7330, { paid: 0, pl: -92.29, kind: "dip" }) }), row("2026-12-22", "2026-12-23", 7280), row("2026-12-21", "2026-12-22", 7260, { kind: "strong", buy: night("2026-12-21", "2026-12-22", 7260) })];
const TOP = { bought: row(nyDay, day(1), 7360, { close: null, ok: null, kind: "dip", buy: night(nyDay, day(1), 7360, { state: "held", paid: null, pl: null, kind: "dip" }) }), none: row(nyDay, day(1), 7320, { close: null, ok: null }) };
const PICK = m => ({ n: 3, ok: 2, need: 10, test: { strong: [93, 95], dip: [85, 92] }, rows: [...(TOP[m] ? [TOP[m]] : []), ...PAST] });
const item = (k, n, of, pct, x = {}) => ({ k, n, of, pct, ...x });
const READY = { pct: 53, steps: [
  { k: "way", pct: 70, items: [item("test", 1, 1, 100, { lo: 85, hi: 95 }), item("often", 1, 1, 100, { lo: 50, hi: 52 }), item("live", 3, 10, 24, { ok: 2 })] },
  { k: "deal", pct: 48, items: [item("fits", 1, 1, 100), item("fill", 13, 30, 43), item("asks", 0, 1, 0), item("size", 1, 2, 50)] },
  { k: "exit", pct: 41, items: [item("rule", 1, 1, 100), item("paid", 7, 30, 23), item("nights", 2, 5, 40), item("match", 0, 1, 0)] }] };
const rngM = m => { const b = { date: nyDay, at: iso(now - 3e5), err: null, px: 7412.3, line: 7430.93, avg: 7105.1, top: 7430.93, next: null, last: null, order: null };
  if (m === "wait" || m === "skip") return { ...b, date: day(-1), next: { from: day(-1), date: nyDay, skip: m === "skip", at: "23:55", px: b.px, line: b.line, avg: b.avg, top: b.top, fall: 7402.6 } };
  return m === "soon" ? { ...b, soon: { k: 736, est: 0.9, kind: "strong" }, fall: null } : m === "hold" ? { ...b, soon: { k: 733, est: 0.9, kind: null }, fall: 7402.6 } : b; };
const goal = (pct, was, next, x = {}) => ({ pct, was, next, value: 325, left: 70, ...x });
const BUY = { n: 1, value: 165.42, start: 250, goal: 1000, share: 0.85, rate: [1.4, 3.8], on: true, why: null, week: -7.8, pct: -33.8, weeks: [], past: [],
  rows: [TOP.bought.buy, PAST[0].buy, PAST[2].buy, night("2026-12-18", "2026-12-21", 7240, { state: "missed", px: null, paid: null, pl: null })] };
const plan = (key, value) => ({ key, value, pl: +(value - 250).toFixed(2), n: 1, wins: 1, open: 0, cycle: 1, hit: 0, short: 0, unknown: 0 });
const ST = m => {
  const pos = m === "hold" ? [PAIR, DIP] : [], cash = 262.4, eq = +(cash + pos.reduce((a, p) => a + p.value, 0)).toFixed(2);
  return { market: "us", ccy: "USD", on: true, capital: 250, goal: 100000, cash, equity: eq, pl: +(eq - 250).toFixed(2), pl_pct: +((eq / 250 - 1) * 100).toFixed(1), progress: 1, started: "2026-12-17T18:59:17+00:00", positions: pos, closed: CLOSED, n_closed: CLOSED.length, wins: 4, losses: 1, win_rate: 80, realized: -35.7, fees: 9.6,
    today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [["2026-12-17T19:00", 250], ["2026-12-21T20:45", 258], ["2026-12-28T20:00", 262.4]], signals: [], gates: [], log: [],
    settings: { per_trade: 250, mode: "balanced", auto: false, dip: true, rng: true, broker: true }, orders: [], day: null, session: null, last_cycle: iso(now - 3e5), last_check: iso(now - 3e5), health: {}, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null }, tier: { frac: 0.3, seats: 1 },
    rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [150, 430], tiers: [[500, 0.5, 2]] }, path_caps: { dip: { full: 200, mode: "scale" }, rng: { full: 400, mode: "gate" } },
    dip: { date: nyDay, at: iso(now - 3e5), next_at: "23:50", done: false, err: null, why: "", idx: { QQQ: { px: 677.21, avg: 640, gap: -1.5, up: true, buy_at: 662.1, fund: "TQQQ" }, SPY: { px: 741.2, avg: 710, gap: -0.7, up: true, buy_at: 731.9, fund: "UPRO" } }, next: null, order: null }, rng: rngM(m),
    pick: PICK(m), ready: READY, weeks: [{ from: "2026-12-14", to: "2026-12-18", pct: 3.1, pl: 7.7 }, { from: "2026-12-21", to: "2026-12-25", pct: 1.8, pl: 4.6, now: true }],
    goals: { total: goal(5, 0, 30, { steps: [30, 50, 100, 200, 300, 500] }), week: goal(1.8, 0, 10, { value: 275, left: 12.6 }), month: goal(5, 0, 8, { value: 270, left: 7.6 }), day: { pct: null, was: 0, next: 30, n: 0, open: false } },
    plans: { plans: { start: 250, goal: 1000, rows: [plan("own", eq), plan("buy", 165.42)] }, big: null, buy: BUY, weekly: null, fast: null, cvd: null, flow_put: null, hunt: null } };
};

const browser = await chromium.launch({ executablePath: CHROME });
const DESK = { width: 1366, height: 900 }, PHONE = { width: 390, height: 844 }, SMALL = { width: 360, height: 780 };
async function scene({ vp, theme, mode, still = false }, fn) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: SHOTS ? 2 : 1, colorScheme: theme, reducedMotion: still ? "reduce" : "no-preference" });
  const page = await ctx.newPage(), errs = [];
  page.setDefaultTimeout(8000);
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(([th]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_theme", th); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } }, [theme]);
  await page.route(u => !/^(localhost|127\.0\.0\.1)$/.test(u.hostname) && u.protocol.startsWith("http"), r => r.abort());
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr") return r.fulfill(body(ST(mode)));
    if (p === "/market/saqr/broker") return r.fulfill(body({ linked: false, connected: false, snapshot: null, stale: null, err: null, health: {} }));
    if (p === "/market/sessions") return r.fulfill(body(SES(mode)));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 40000 }).catch(() => {});
  await page.waitForSelector('[data-role="su-pick"]', { timeout: 30000, state: "attached" }).catch(() => {});
  await page.evaluate(x => { const el = document.documentElement; el.classList.toggle("light", x === "light"); el.classList.toggle("dark", x === "dark"); }, theme);
  await sleep(900);
  const go = async t => { await page.locator(`[data-role="sq-nav-main"] [data-view="${t}"]`).click().catch(() => {}); await sleep(650); };
  const shot = async (n, sel) => { if (SHOTS) await (sel ? page.locator(sel).first() : page).screenshot({ path: `${SHOTS}/dc-${n}-${vp.width}-${theme}.png` }).catch(() => {}); };
  try { await fn({ page, go, shot, errs }); } catch (e) { say(false, `${mode}: تعذّر الفحص`, String(e).replace(/\s*\n\s*/g, " | ").slice(0, 700)); }
  await ctx.close();
}
/* كلُّ بطاقةٍ كما تُقرأ: اسمُها وحالُها وطرفُها وخطواتُها */
const cards = (page, sel) => page.evaluate(q => [...document.querySelectorAll(q)].map(c => { const t = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), li = [...c.querySelectorAll('[data-role="sj-steps"] > li')], b = li.map(e => e.getBoundingClientRect());
  return { role: c.dataset.role, state: c.dataset.state, name: t(c.querySelector(".su-pos-t b")), note: t(c.querySelector(".su-pos-t > small")), end: t(c.querySelector(".su-pl")), tone: c.querySelector(".su-pl")?.className.replace(/su-pl\s*/, "").trim() || "",
    steps: li.map(e => `${e.dataset.state}|${t(e.querySelector(".sj-lab"))}|${t(e.querySelector(".sj-main"))}|${t(e.querySelector(".sj-sub"))}`), checks: li.map(e => (e.querySelector(".sj-dot svg") ? 1 : 0)).join(""), rtl: b.every((x, i) => !i || (x.right <= b[i - 1].left + 1 && Math.abs(x.top - b[0].top) < 1)), cut: li.flatMap(e => [...e.querySelectorAll(".sj-main, .sj-sub")]).filter(e => e.scrollWidth > e.clientWidth + 1).length, logo: !!c.querySelector(".co-logo"), out: Math.round(Math.max(0, ...[...c.querySelectorAll(".sj-steps, .su-more")].map(e => e.getBoundingClientRect().bottom)) - c.getBoundingClientRect().bottom) }; }), sel);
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
const okCard = c => c.steps.length === 3 && c.rtl && c.cut === 0 && c.logo && c.out <= -8;

async function full([label, vp, theme, still]) {
  await scene({ vp, theme, mode: "hold", still }, async ({ page, go, shot, errs }) => {
    const kids = await page.evaluate(() => [...document.querySelector('[data-role="su-home"]').children].map(e => e.dataset.role)), c = await cards(page, '[data-role="su-contracts"] > article');
    await shot("home"); await shot("contracts", '[data-role="su-contracts"]');
    say(kids.slice(0, 3).join() === "su-val,su-contracts,su-ready" && c.map(x => x.role).join() === "su-pos,su-pos,su-pick" && c.every(okCard) && c[0].checks === "110" && c[0].name === "S&P 500مفتوحة" && c[0].end === "+6.6%+$5.60" && c[0].tone === "pos"
        && c[0].steps.join(" ") === "done|الترشيح|عند 7,370 فأعلى|إغلاق المؤشر done|الدخول|عقدان معاً|29 ديسمبر الكلفة $84.40 now|الخروج|بإغلاق 30 ديسمبر|ربح +$15.60 أو خسارة -$84.40"
        && c[1].steps.join(" ") === "done|الترشيح|هبوط QQQ|والسوق صاعد done|الدخول|3 أسهم بسعر 49.42|" + c[1].steps[1].split("|")[3] + " now|الخروج|عند الارتداد|والمركز رابح" && /الكلفة \$148\.26 الدفعة 1 من 4$/.test(c[1].steps[1])
        && c[2].steps[0] === "now|الترشيح|عند 7,330 فأعلى|يتبع السعر حتى القرار" && c[2].name === "S&P 500مرشّح" && c[2].end === "",
      `${label}: ١ «المحفظة»: المفتوحُ ثمّ المرشّحُ بعد القيمة، كلٌّ بخطواته الثلاث وما بُلغ منها`, JSON.stringify({ kids, c }).slice(0, 1500));
    const fits = [await fit(page)];
    /* ٣ */
    const r0 = await page.evaluate(() => { const r = document.querySelector('[data-role="su-ready"]'), b = r.querySelector('[data-role="su-ready-fold"] > .su-goal-b'), i = b.firstElementChild; return { pct: r.dataset.pct, open: r.querySelector('[data-role="su-ready-fold"]').dataset.open, head: r.querySelector(".su-fold-h").textContent.replace(/\s+/g, " ").trim(), fill: Math.round(i.getBoundingClientRect().width / b.getBoundingClientRect().width * 100), h: Math.round(r.getBoundingClientRect().height) }; });
    await page.locator('[data-role="su-ready-fold-open"]').click(); await sleep(600);
    const r1 = await page.evaluate(() => ({ steps: [...document.querySelectorAll('[data-role="su-ready-step"]')].map(s => { const t = e => e.textContent.replace(/\s+/g, " ").trim(); return { k: s.dataset.k, head: t(s.querySelector("header")), items: [...s.querySelectorAll("li")].map(l => `${l.dataset.on}|${t(l.querySelector("span"))}|${t(l.querySelector("b"))}`) }; }) }));
    await shot("ready", '[data-role="su-ready"]');
    fits.push(await fit(page));
    say(r0.pct === "53" && r0.open === "0" && r0.head === "الجاهزية للحساب الأساسي53%" && Math.abs(r0.fill - 53) <= 1 && r0.h < 80 && r1.steps.map(s => s.head).join() === "1 الاتجاه70%,2 اختيار العقد48%,3 الخروج41%" && r1.steps.flatMap(s => s.items).length === 11 && r1.steps.flatMap(s => s.items).every(x => x.split("|").every(Boolean))
        && r1.steps[0].items[0] === "1|نجاح الاختبار 85% فأكثر في كل فترة|85–95%" && r1.steps[0].items[2] === "0|ترشيحات كُتبت قبل الجلسة وأصابت|2 من 10" && r1.steps[1].items[1] === "0|أوامر نُفّذت في السوق|13 من 30" && r1.steps[1].items[2] === "0|قبول الحساب الأساسي للعقد|بانتظار الرد" && r1.steps[2].items[1] === "0|صفقات حُسمت ودخل مالها الرصيد|7 من 30",
      `${label}: ٣ الجاهزيةُ سطرٌ بنسبته وشريطه، يُفتح على ثلاث مراحلَ وأحد عشر شرطاً بأسمائها`, JSON.stringify({ r0, r1 }));
    /* ٤ */
    await go("trade");
    const first = await page.evaluate(() => [...document.querySelector('[data-role="su-trades"]').children].map(e => e.dataset.role)), shut = await cards(page, '[data-role="su-closed"] article'), h0 = await page.evaluate(() => Math.round(document.querySelector('[data-role="su-closed-det"]').getBoundingClientRect().height));
    await page.locator('[data-role="su-closed-row"]').first().click(); await sleep(600);
    const det = await page.evaluate(() => { const d = document.querySelector('[data-role="su-closed-det"]'); return { h: Math.round(d.getBoundingClientRect().height), t: d.textContent.replace(/\s+/g, " ") }; });
    fits.push(await fit(page)); await shot("closed", '[data-role="su-closed"]');
    const manage = await page.locator('[data-role="su-pos"] [data-role="su-manage"]').count(), nowRow = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-pos-now"]')].map(e => e.textContent.replace(/\s+/g, " ").trim()));
    await page.locator('[data-role="su-closed-all"]').click(); await sleep(300);
    const all = await page.locator('[data-role="su-closed"] article').count();
    say(first.slice(0, 3).join() === "su-open,su-pick,su-watch" && shut.length === 4 && all === 5 && shut.every(okCard) && shut.every(x => x.checks === "111" && /مغلقة$/.test(x.name)) && shut[0].steps[2] === "done|الخروج|دفع $100.00|بإغلاق 30 ديسمبر" && shut[0].tone === "pos" && shut[1].steps[2] === "done|الخروج|لم يدفع|بإغلاق 24 ديسمبر" && shut[1].tone === "neg" && shut[1].end === "-100.0%-$84.40"
        && shut[2].steps[2] === "done|الخروج|بيع بسعر 51.20|23 ديسمبر ارتدّ والمركز رابح" && h0 <= 1 && det.h > 60 && /العمولات\s*\$2\.40/.test(det.t) && /نُفّذت في IBKR/.test(det.t) && manage === 1 && /القيمة الآن\$90\.00/.test(nowRow[0]) && /يُحسم/.test(nowRow[0]) && /السعر الآن51\.88/.test(nowRow[1]),
      `${label}: ٤ «الصفقات»: المغلقةُ بالبطاقة نفسِها دفعت أو لم تدفع أو بيعت، وتُفتح على تفصيلها، والخامسةُ خلف «عرض الكل»`, JSON.stringify({ first, shut: shut.map(x => x.steps[2] + x.end), h0, det, manage, nowRow, all }).slice(0, 1400));
    /* ٥ */
    const f0 = await page.evaluate(() => document.querySelector('[data-role="su-picks"] .su-fold-h').textContent.replace(/\s+/g, " ").trim());
    await page.locator('[data-role="su-picks-open"]').click(); await page.locator('[data-role="sup-buy-open"]').click(); await sleep(650);
    const p = await page.evaluate(() => [...document.querySelectorAll('[data-role="su-picks"] .bk-row')].map(r => r.dataset.ok + "|" + r.textContent.replace(/\s+/g, " ").trim())), n = await cards(page, '[data-role="sup-buys"] article'), say2 = await page.evaluate(() => document.querySelector('[data-role="sup-buy"] .su-exit').textContent.replace(/\s+/g, " "));
    fits.push(await fit(page)); await shot("picks", '[data-role="su-picks"]'); await shot("nights", '[data-role="sup-buy"]');
    say(f0 === "الترشيحات قبل الجلساتأصاب 2 من 3" && p.length === 3 && /^0\|S&P 500 عند 7,330 فأعلىجلسة 24 ديسمبر · كُتب .+ · اشتراه صقرلم يُصبأغلق 7,312\.40$/.test(p[0]) && /^1\|.*بلا شراءأصابأغلق 7,431\.20$/.test(p[1])
        && n.length === 4 && n.every(okCard) && n[0].steps[0] === "done|الترشيح|عند 7,360 فأعلى|بعد ثلاثة أيام هبوط" && /^done\|الدخول\|عقد واحد\|الكلفة المحسوبة \$90\.00$/.test(n[0].steps[1]) && /^now\|الخروج\|بإغلاق /.test(n[0].steps[2]) && n[0].end === "بانتظار الحسم"
        && n[1].steps[2] === "done|الخروج|لم يدفع|بإغلاق 24 ديسمبر" && n[2].steps[0].endsWith("|ليلة إشارة") && n[2].steps[2].startsWith("done|الخروج|دفع $100.00") && n[3].steps[1] === "next|الدخول|لم يُشترَ|18 ديسمبر" && n[3].checks === "100" && /عقداً واحداً بعد ثلاثة أيام هبوط متتالية والسوق صاعد/.test(say2),
      `${label}: ٥ أوامرُ الخطّة بالبطاقة نفسِها ونوعُ ليلتها، والترشيحاتُ السابقةُ على حصيلتها`, JSON.stringify({ f0, p, n: n.map(x => [x.checks, x.end, ...x.steps]), say2 }).slice(0, 1900));
    const rest = still ? await page.evaluate(() => getComputedStyle(document.querySelector(".su-pos")).animationName + getComputedStyle(document.querySelector(".sj-dot")).transitionDuration) : "";
    say(fits.every(okFit) && !errs.length && (!still || rest === "none0s"), `${label}: ٦ لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيضٍ ولا نصٍّ مقصوص${still ? "، والحركةُ ساكنة" : ""}`, JSON.stringify({ fits, rest, e: errs[0] }));
  });
}
/* ٢ */
const MODES = [
  ["soon", c => c.name === "S&P 500مرشّح" && c.end === "93–95%نجاح الاختبار" && c.steps[0] === "now|الترشيح|عند 7,360 فأعلى|يتبع السعر حتى القرار" && /^next\|الدخول\|القرار \d\d:\d\d\|عند 7,431 فأعلى$/.test(c.steps[1]) && c.steps[2] === "next|الخروج|بإغلاق الجلسة التالية|دون أمر بيع", "والسوقُ مفتوح ⇐ حدُّه يتبع السعر، ومعه نجاحُ نوع ليلته ووقتُ القرار"],
  ["wait", c => /^يُشترى في جلسة /.test(c.note) && c.end === "" && c.steps[0] === "now|الترشيح|يُحدَّد في الجلسة|" && c.steps[1] === "next|الدخول|القرار 23:55|عند 7,431 فأعلى، أو دون 7,403" && c.name === "S&P 500مرشّح", "والسوقُ مغلق ⇐ وقتُ القرار القادم والسعران اللذان يُشترى عندهما"],
  ["skip", c => c.steps[0] === "now|الترشيح|لا ترشيح|قبل عطلة طويلة" && c.steps[1] === "next|الدخول|لا شراء|", "قبل عطلةٍ طويلة ⇐ لا ترشيحَ ولا شراء"],
  ["bought", c => c.state === "held" && c.name === "S&P 500مفتوحة" && c.checks === "110" && c.end === "85–92%نجاح الاختبار" && /^done\|الترشيح\|عند 7,360 فأعلى\|كُتب /.test(c.steps[0]) && c.steps[1] === "done|الدخول|عقد واحد|الكلفة المحسوبة $90.00" && /^now\|الخروج\|بإغلاق .+\|دون أمر بيع$/.test(c.steps[2]), "كُتب واشتُري ⇐ خطوتاه تمّتا وينتظر الإغلاق"],
  ["none", c => c.state === "none" && c.name === "S&P 500بلا شراء" && c.checks === "100" && c.steps[1] === "next|الدخول|بلا شراء|لا إشارة شراء الليلة" && /\|ويُقاس الترشيح$/.test(c.steps[2]) && c.end === "", "كُتب بلا إشارة ⇐ لا شراء، ويُقاس الترشيح"],
];
const pool = async (n, jobs) => { const q = [...jobs]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await q.shift()(); })); };
await full(["الجوال · داكن", PHONE, "dark"]);
await pool(3, [
  () => full(["الحاسوب · فاتح", DESK, "light"]), () => full(["الجوال · فاتح", SMALL, "light", true]), () => full(["الحاسوب · داكن", DESK, "dark"]),
  ...MODES.map(([mode, ok, l], i) => () => scene({ vp: i % 2 ? PHONE : SMALL, theme: i % 2 ? "light" : "dark", mode }, async ({ page, go, shot, errs }) => {
    const c = await cards(page, '[data-role="su-pick"]'), m = await fit(page); await shot("pick-" + mode, '[data-role="su-pick"]');
    await go("trade"); const t = await cards(page, '[data-role="su-pick"]');
    say(c.length === 1 && okCard(c[0]) && ok(c[0]) && JSON.stringify(t) === JSON.stringify(c) && okFit(m) && !errs.length, `٢ المرشّحُ «${mode}»: ${l} — والبطاقةُ واحدةٌ في التبويبين`, JSON.stringify({ c, m, e: errs[0] }).slice(0, 900));
  })),
]);
await browser.close(); stop();
process.exit(fail);
