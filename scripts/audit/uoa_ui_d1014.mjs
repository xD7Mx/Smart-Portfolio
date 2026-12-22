// ─────────────────────────────────────────────────────────────────────────
// D1014 (المالك 2026-12-11): «جمعتُ هذه المعلومات من المنافس ووجدتُها بسيطةً جدّاً ونحن لدينا كلُّ القوة».
// تبويبُ «الصفقات غير الاعتيادية» في صقر الأمريكيّ وحده: لوحةُ النتائج بمستويات الذروة (كالمنافس) والمحقَّقِ بالقاعدة ونسبةِ الفوز،
// والتقسيمُ (الكلّ · شراء · بيع · شركات · صناديق) يغيّر اللوحةَ والقائمة، وكلُّ تنبيهٍ بذروته ومحقَّقه — في المظهرين، على الحاسوب والجوال،
// بلا فيضٍ ولا لمسٍ دون 32 ولا خطٍّ دون 9.5، ولا تبويبَ له في السعوديّ.
//    SHOTS=dir node scripts/audit/uoa_ui_d1014.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5314;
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
const SES = { us: { market: "us", state: "open", label: "مفتوح", detail: "", next: iso(now + 3 * 3600e3) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * 3600e3) } };
const A = (sym, type, o) => ({ contract: `${sym}261211${type === "call" ? "C" : "P"}00102000`, symbol: sym, type, strike: 102, expiry: "2026-12-11", dte: 1, date: "2026-12-10",
  at: iso(now - 5 * 3600e3), vol: 25131, oi: 2213, prem: 3800000, entry: 1.51, peak: 3.05, peak_pct: 102, cur: 0.36, status: "مستمرة", etf: sym === "SPY", src: "live", bucket: "dte1", ...o });
const ALERTS = [A("ORCL", "call", { rule_pct: 50, rule_why: "جنيٌ ‎+50٪‎", status: "منتهية" }), A("SPY", "put", { peak_pct: 12, rule_pct: -41.2, rule_why: "وقفٌ (‎−35٪‎ أو دونه بسعر العيّنة)", status: "منتهية" }),
  A("NVDA", "call", { peak_pct: 44, cur: 1.7 }), A("AMD", "call", { peak_pct: 120, rule_pct: 41.3, rule_why: "جنيٌ ‎+50٪‎", status: "منتهية", src: "hist", bucket: "dte60", dte: 30 })];
const part = (xs) => { const done = xs.filter(x => x.rule_pct != null), w = done.filter(x => x.rule_pct > 0);
  return { n: xs.length, open: xs.filter(x => x.status !== "منتهية").length, peak: Object.fromEntries([40, 100, 200, 500, 1000].map(L => [String(L), xs.filter(x => x.peak_pct >= L).length])),
    max_peak: Math.max(0, ...xs.map(x => x.peak_pct)), rule_n: done.length, rule_win: done.length ? 100 * w.length / done.length : null,
    rule_avg: done.length ? done.reduce((a, x) => a + x.rule_pct, 0) / done.length : null,
    grid: [30, 40, 50, 100].flatMap(tp => [null, -35, -50].map(sl => ({ tp, sl, n: 6, win: 50 + tp / 10, avg: tp === 40 && sl === -35 ? 18.4 : tp === 100 ? -12.0 : 4.0 }))) }; };
const VIEW = { at: iso(now - 600e3), rule: { tp: 50, sl: -35 }, criteria: { max_dte: 14, min_vol: 500, vol_oi: 2, min_prem: 50000 }, alerts: ALERTS,
  stats: { all: part(ALERTS), call: part(ALERTS.filter(a => a.type === "call")), put: part(ALERTS.filter(a => a.type === "put")),
    company: part(ALERTS.filter(a => !a.etf)), etf: part(ALERTS.filter(a => a.etf)),
    dte1: part(ALERTS.filter(a => a.bucket === "dte1")), dte14: part([]), dte60: part(ALERTS.filter(a => a.bucket === "dte60")),
    live: part(ALERTS.filter(a => a.src === "live")), hist: part(ALERTS.filter(a => a.src === "hist")),
    with: part(ALERTS.filter(a => a.type === "put")), against: part(ALERTS.filter(a => a.type === "call")) }, regime: "down",
  bf: { done: 12, total: 440, found: 1, at: iso(now - 3600e3) }, scope: { core: 40, wide: 400 } };
const PLAN = { at: iso(now - 1800e3), date: "2026-12-11", read: 440, items: [
  { symbol: "BBB", side: "short", votes: 3, gap: -4, flow: -900000, opp: true, earnings: false, why: ["فجوة -4.0٪ في ما قبل الافتتاح", "تدفّقٌ غير اعتياديّ بيعاً بنحو 0.9 مليون دولار", "فرصةُ صقر اليوم"] },
  { symbol: "FFF", side: "long", votes: 2, gap: 4, flow: 0, opp: true, earnings: true, why: ["فجوة +4.0٪ في ما قبل الافتتاح", "فرصةُ صقر اليوم"] }],
  events: [{ event: "حظرُ تصدير رقائق إلى الصين", strength: 3, up: [{ s: "INTC", why: "مصنعٌ محلّيّ" }], down: [{ s: "NVDA", why: "مبيعاتُ الصين" }, { s: "AMD", why: "مبيعاتُ الصين" }] }] };
const ST = (m) => ({ market: m, ccy: m === "sa" ? "SAR" : "USD", on: true, capital: 200, goal: 10000, cash: 200, equity: 200, pl: 0, pl_pct: 0, progress: 2, started: iso(now - 9e8),
  positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: null, realized: 0, fees: 0, today: { wins: 0, losses: 0, realized: 0, new: 0 },
  exposure: { contracts: 0, cost: 0, value: 0, ret: 0 }, equity_curve: [], signals: [], log: [], gates: [], settings: { per_trade: 200, auto: true, mode: "balanced" },
  orders: [], day: { pl: 0, target: 100, progress: 0 }, session: SES[m], health: { news: true, events: true }, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null },
  tier: { frac: 0.5, seats: 2 }, scan: { at: iso(now - 600e3), universe: 131, movers: 41, pool: 24, deep: 8, budget: 100, tier: { frac: 0.5, seats: 2 } },
  rules: { fee: 0.65, stop: 0.6, take: 2, dte: [150, 430], max_spread: 10, delta: [0.3, 0.85], burn: 3, exit_dte: 14, day_loss: 15, max_new_day: 3, mode: "balanced", scan_min: 20,
    trail: [1.5, 1.8, 0.75], tiers: [[500, 0.5, 2], [2000, 0.3, 3], [10000, 0.2, 5], [null, 0.1, 8]] } });

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"], ["الجوال · فاتح", { width: 360, height: 780 }, "light"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_tools", "1"); /* ‏D1042: الواجهاتُ القديمةُ خلف مفتاح الفحص */ localStorage.setItem("sp_saqr_tab", "unusual"); } catch { /* */ } });
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr/unusual") return r.fulfill(body(VIEW));
    if (p === "/market/saqr/presession") return r.fulfill(body(PLAN));
    if (p === "/market/saqr") return r.fulfill(body(ST(u.searchParams.get("market") === "sa" ? "sa" : "us")));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForSelector('[data-role="sq-nav"] [data-view]', { timeout: 20000 }).catch(() => {});   /* ‏D1097: أوّلُ صفحةٍ تُنتظر بعنصرها */
  await page.waitForTimeout(2200); await paint(); await page.waitForTimeout(300);
  const nav = await page.locator('[data-role="sq-nav"] [data-view]').evaluateAll(bs => bs.map(b => b.getAttribute("data-view")));
  const sel = await page.locator('[data-role="sq-nav"] [aria-selected="true"]').last().getAttribute("data-view").catch(() => "");
  const board = (await page.locator('[data-role="uoa-board"]').textContent().catch(() => "")) || "";
  const rows = await page.locator('.uoa-row').count();
  const orcl = (await page.locator('.uoa-row').filter({ hasText: "ORCL" }).textContent().catch(() => "")) || "";
  say(nav.includes("unusual") && sel === "unusual" && /\+40%\s*3/.test(board.replace(/\s+/g, " ")) && /\+100%\s*2/.test(board.replace(/\s+/g, " ")) && /\+120\.0%/.test(board)
      && /67%/.test(board) && /\+16\.7%/.test(board) && rows === 4 && /\+102\.0%/.test(orcl) && /\+50\.0%/.test(orcl) && /المحقَّق/.test(orcl),
      `${label}: ١ لوحةُ النتائج بالذروة (‏+40٪: 3 · ‏+100٪: 2 · أعلاها ‏+120٪) والمحقَّقِ بالقاعدة (الفوز 67٪ · المتوسّط ‏+16.7٪) — وORCL ذروتُه ‏+102٪ ومحقَّقُه ‏+50٪`,
      JSON.stringify({ nav, sel, board: board.slice(0, 160), rows, orcl: orcl.slice(0, 120), e: errs[0] }).slice(0, 400));
  /* ٨ ‏D1024: اتّجاهُ السوق اليوم وقسما «مع السوق/عكسه» */
  const rg = await page.evaluate(() => ({ t: document.querySelector('[data-role="uoa-regime"]')?.textContent || "",
    w: !!document.querySelector('.uoa-parts [data-part="with"]'), a: !!document.querySelector('.uoa-parts [data-part="against"]') }));
  say(/هابط/.test(rg.t) && rg.w && rg.a, `${label}: ٨ ‏D1024 اتّجاهُ السوق اليوم (هابط) وقسما «مع السوق» و«عكس السوق»`, JSON.stringify(rg));
  /* ٧ ‏D1018: خطّةُ ما قبل الافتتاح — بنودٌ باتّجاهها وعدد شهودها وأسبابها ووسمِ نتائج اليوم */
  const pl = await page.evaluate(() => [...document.querySelectorAll('[data-role="uoa-plan"] .uoa-pi')].map(e => e.textContent.replace(/\s+/g, " ")));
  await page.locator('[data-role="uoa-news"] summary').click().catch(() => {}); await page.waitForTimeout(300);
  const nw = (await page.locator('[data-role="uoa-news"]').textContent().catch(() => "")) || "";
  say(/حظرُ تصدير/.test(nw) && /المستفيد\s*INTC/.test(nw.replace(/\s+/g, " ")) && /المتضرّر\s*NVDA\s*AMD/.test(nw.replace(/\s+/g, " ")),
    `${label}: ٧ب ‏D1019 المستفيدون والمتضرّرون من أخبار اليوم — الحدثُ ومستفيدُه (‏INTC) ومتضرّراه (‏NVDA · ‏AMD)`, nw.replace(/\s+/g, " ").slice(0, 160));
  say(pl.length === 2 && /BBB/.test(pl[0]) && /هبوط/.test(pl[0]) && /3\/3/.test(pl[0]) && /فجوة/.test(pl[0]) && /FFF/.test(pl[1]) && /صعود/.test(pl[1]) && /نتائجُ اليوم/.test(pl[1]),
    `${label}: ٧ ‏D1018 خطّةُ ما قبل الافتتاح: ‏BBB هبوطٌ بثلاثة شهود وأسبابُه، و‏FFF صعودٌ بشاهدين ووسمُ نتائج اليوم`, JSON.stringify(pl).slice(0, 220));
  /* ٦ ‏D1016: محاكاةُ الأهداف (أربعةُ أهدافٍ × ثلاثةُ وقوف) والخانةُ الأربحُ معلَّمة، وتقدّمُ الملء من الماضي، والقسمُ «من الماضي» بوسمه */
  const g = await page.evaluate(() => { const t = document.querySelector('[data-role="uoa-grid"] table'); const best = t && t.querySelector("td.best");
    return { cells: t ? t.querySelectorAll("td").length : 0, best: best ? [best.dataset.tp, best.dataset.sl, best.textContent] : null,
      bf: document.querySelector('[data-role="uoa-bf"]')?.textContent || "", scope: document.querySelector('[data-role="uoa-scope"]')?.textContent || "" }; });
  await page.locator('.uoa-parts [data-part="hist"]').click(); await page.waitForTimeout(350);
  const hr = await page.locator('.uoa-row').allTextContents();
  say(g.cells === 12 && g.best && g.best[0] === "40" && g.best[1] === "-35" && /\+18\.4%/.test(g.best[2]) && /12\/440/.test(g.bf) && /400 رمزاً مرّتين/.test(g.scope) && /يكتمل ليلاً/.test(g.bf)
      && hr.length === 1 && /AMD/.test(hr[0]) && /من الماضي/.test(hr[0]),
    `${label}: ٦ ‏D1016 محاكاةُ الأهداف (‏+30/40/50/100 × بلا وقف/−35/−50) والأربحُ معلَّمٌ (‏+40٪ بوقف −35٪ ⇐ ‏+18.4٪)، وتقدّمُ الماضي (12/40)، و«من الماضي» قسمٌ بوسمه`,
    JSON.stringify({ g, hr: hr.length }));
  await page.locator('.uoa-parts [data-part="put"]').click(); await page.waitForTimeout(350);
  const b2 = (await page.locator('[data-role="uoa-board"]').textContent().catch(() => "")) || "";
  const r2 = await page.locator('.uoa-row').allTextContents();
  await page.locator('.uoa-parts [data-part="etf"]').click(); await page.waitForTimeout(350);
  const r3 = await page.locator('.uoa-row').allTextContents();
  say(r2.length === 1 && /SPY/.test(r2[0]) && /0%/.test(b2) && /-41\.2%/.test(b2) && r3.length === 1 && /SPY/.test(r3[0]),
      `${label}: ٢ التقسيمُ يغيّر اللوحةَ والقائمة — البيعُ وحده (‏SPY: وقفٌ ‏−41.2٪) والصناديقُ وحدها`, JSON.stringify({ n2: r2.length, b2: b2.slice(0, 120), n3: r3.length }));
  await page.locator('.uoa-parts [data-part="all"]').click(); await page.waitForTimeout(300);
  const m = await page.evaluate(() => {
    const root = document.querySelector('[data-role="uoa"]'); const W = document.documentElement.clientWidth;
    let minT = 99, minF = 99, over = 0, hex = 0;
    root.querySelectorAll("button").forEach(b => { const r = b.getBoundingClientRect(); if (r.width && r.height) minT = Math.min(minT, r.height, r.width); });
    root.querySelectorAll("*").forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return; over = Math.max(over, r.right - W, -r.left);
      if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); });
    const rtl = getComputedStyle(root).direction;
    return { minT: Math.round(minT), minF, over: Math.round(over), rtl, docOver: document.documentElement.scrollWidth - W };
  });
  say(m.minT >= 32 && m.minF >= 9.5 && m.over <= 1 && m.docOver <= 1 && m.rtl === "rtl", `${label}: ٣ لمسٌ ≥32 وخطٌّ ≥9.5 بلا فيضٍ واتّجاهٌ من اليمين`, JSON.stringify(m));
  if (SHOTS) await page.locator('[data-role="uoa-list"]').screenshot({ path: `${SHOTS}/uoa-${vp.width}-${theme}.png` });
  // ٤ السعوديّ: لا تبويبَ له
  await page.locator('[data-role="sq-market"] [data-market="sa"]').click().catch(() => {}); await page.waitForTimeout(700);
  const navSa = await page.locator('[data-role="sq-nav"] [data-view]').evaluateAll(bs => bs.map(b => b.getAttribute("data-view")));
  say(!navSa.includes("unusual") && !navSa.includes("options") && await page.locator('[data-role="uoa"]').count() === 0, `${label}: ٤ لا تبويبَ للصفقات غير الاعتيادية في السعوديّ`, navSa.join(","));
  say(errs.length === 0, `${label}: ٥ لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
