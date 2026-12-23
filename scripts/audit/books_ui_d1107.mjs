// ─────────────────────────────────────────────────────────────────────────
// D1107 · D1114 — محفظتا صقر الأمريكيّ (المالك 2026-12-22: «حافظ عليه من النزيف لأنّ المال حقيقيّ… وبإمكانك عملُ التجارب على محفظة صقر العادية»)
//  ١ بلا محفظة تجاربَ لا مبدّل · ٢ ومتى وُجدت: مبدّلٌ باسمَي المحفظتين، و«محاكاة» على اسم التجارب وقلبها، ولا «وسيط» فيها
//  ٧ ‏D1114 «تنبيهات الراصد» في «الصفقات»: مطويّةٌ بعددها، وتُفتح على جهتيها بأسعارها الآن وأعلى ما بلغته، وسطرُ اتّجاه اليوم في التجارب وحدها
//  ٨ ‏D1120 ومتى بدأت على تاريخ السوق: ختمُ القلب يقوله، وعنوانُ صفقاتها يذكر يومَ بدايتها، وكلُّ صفقةِ عقدٍ تقول إنّ سعره محسوب
//  ٩ ‏D1121 «محفظة صقر مختلفة عن حساب الوسيط، لا تدمجها»: ثلاثةُ أسماءٍ في المبدّل، وشاشةُ الوسيط برصيده وحده بلا قلب صقر ولا تبويباته
//  ١٠ ‏D1129 (صورةُ المالك 2026-12-23): تُفتح على حساب الوسيط قبل جوابه: اسمُه في الصفّ ومؤشّرُه عليه والتبويباتُ في مكانها وتحتها انتظار، وإن تعذّر قيل ومعه الإعادة
//  ٣ وأمرُ كلّ محفظةٍ يذهب إلى دفترها وحده، ومسارُ الراصد بين العاملة في التجارب · ٤ دفترُ التجريبيّ والحسابُ الأساسيُّ مربوط: السببُ
//    وخطوةُ حلّه، والبدءُ بنقد الحساب بتأكيد ثمّ يُفتح «حساب الوسيط» · ٦ اللمسُ والخطُّ والتباينُ والحركة
//  ٥ ‏D1133 (المالك 2026-12-23: «نعم أقبل» — عقدٌ واحدٌ بعد العمليات العشر): دفترُ الأساسيّ داخل «حساب الوسيط» وحده — مركزُه وصفقاتُه ومساراه (العقدُ اليوميّ، ثمّ
//    الارتدادُ حين يبلغ بدايتَه وامتحانَه) وقيمتُه من حسابه، وأمرُه إليه — ومحفظةُ صقر في مكانها بقيمتها وسجلّها ومساراتها كلِّها
//    node scripts/audit/books_ui_d1107.mjs        (‏SHOTS=مجلّد لحفظ الصور)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5407;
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

const SHOTS = process.env.SHOTS;
const now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00";
const SES = { us: { market: "us", state: "open", label: "مفتوح", detail: "", next: iso(now + 72e5) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9e6) } };
const goal = { pct: 0, was: 0, next: 30, value: 260, left: 60 };
const STOP = "الحساب المربوط هو الأساسي، وهذه محفظة الحساب التجريبي: لا أوامر حتى تبدأ محفظة الحساب الأساسي.";
const ST = (m, mode, set) => {
  const lab = m === "lab", main = mode === "live" || mode === "big", live = m === "us" && main, own = m === "own", eq = lab ? 212.4 : live ? (mode === "big" ? 640 : 207.71) : 866.7;
  return { market: m, ccy: m === "sa" ? "SAR" : "USD", acct: lab || own ? "sim" : live ? "live" : "paper", has_lab: mode !== "none" && mode !== "stop", has_own: main, stopped: m === "us" && mode === "stop" ? STOP : null,
    on: true, capital: lab || live ? 200 : 1000, goal: 1e5, cash: live ? eq - 90 : eq, equity: eq, pl: live ? 7.71 : 0, pl_pct: live ? 3.9 : 0, progress: 0, started: "2026-12-22T21:40:00+00:00", positions: live ? [HELD] : [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: 0, realized: 0, fees: 0,
    today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [["2026-12-21T20:00", eq], ["2026-12-22T20:00", eq]], signals: [], gates: [], log: [],
    settings: { per_trade: 150, mode: "balanced", auto: false, dip: !live, rng: true, gap: false, trend: false, fwd: lab, day: lab, vol: false, broker: true, ...set[m] }, orders: [], day: null, session: null, last_cycle: iso(now - 3e5), last_check: iso(now - 3e5),
    health: {}, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null }, tier: { frac: 0.3, seats: 1 }, rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [150, 430], tiers: [[500, 0.5, 2]] },
    path_caps: { dip: live ? { full: 400, mode: "gate", wait: mode === "big" } : { full: 200, mode: "scale" }, rng: { full: 95, mode: "gate" }, fwd: { full: 800, mode: "scale" }, gap: { full: 800, mode: "scale" }, vol: { full: 1000, mode: "scale" }, trend: { full: 1000, mode: "scale" } },
    weeks: [{ from: "2026-12-21", to: "2026-12-25", pct: 0, pl: 0, now: true }], goals: { total: { ...goal, steps: [30, 50, 100] }, week: goal, day: { pct: null, was: 0, next: 30, n: 0, open: false } }, dip: null, rng: null, sleeves: null,
    ...(lab && mode === "past" ? { replay: { from: "2026-01-02", to: "2026-12-22", n: 2 }, started: "2026-01-02T09:30:00-05:00", closed: [PAST(19.82, 6), PAST(-80.18, 4)], n_closed: 2, wins: 1, losses: 1, win_rate: 50, realized: -60.36 } : null),
    fwd: lab ? { at: iso(now - 3e5), regime: null, want: "put", open: 0, today: 0, bought: 0, skipped: {}, move: -0.95 } : null };
};
const HELD = { id: "m1", kind: "option", contract: "XSP 2026-12-24 727/726P", symbol: "S&P 500", name: "عند 7,270 فأعلى", type: "range", strike: null, expiry: "2026-12-24", qty: 1, entry_px: .8, cost: 82.29, fee_in: 2.29, opened: iso(now - 6e7), stop: 0, peak: .9, bid: .9, S: 7331.2, why: [], src: "rng",
  auto: true, managed: true, rng: true, sides: [{ right: "C", k: 727, px: .8, w: 1 }], win: 17.71, loss: -82.29, close: iso(now + 2e7), value: 90, pl: 7.71, pl_pct: 9.4, bk: { state: "held", fill_px: .8 } };   // ‏D1133
const PAST = (pl, i) => ({ id: `p${i}`, kind: "option", contract: `XSPBW 2026-12-1${i} 727C`, symbol: "S&P 500", name: "عند 7,270 فأعلى", type: "range", expiry: `2026-12-1${i}`, qty: 1, entry_px: .8, cost: 80.18, fee_in: .18, fee_out: 0, opened: `2026-12-1${i}T16:00:00-05:00`, closed: `2026-12-1${i + 1}T16:00:00-05:00`,
  exit_px: pl > 0 ? 1 : 0, proceeds: 80.18 + pl, pl, pl_pct: +(pl / .8018).toFixed(1), reason: "settled", reason_ar: "حُسمت بإغلاق المؤشر", why: [], src: "rng", rng: true, replay: true, sides: [{ right: "C", k: 727, px: .8 }], close: `2026-12-1${i + 1}T16:00:00-05:00` });
const BK = mode => ({ linked: true, connected: true, stale: null, err: null, health: { readonly: mode === "stop", live: mode !== "none" && mode !== "both" }, snapshot: { account: "U•••88", paper: mode === "none" || mode === "both", ccy: "USD", at: iso(now - 4e4),
  summary: { NetLiquidation: 213.479, TotalCashValue: 213.479, SettledCash: 213.479 }, pnl: { daily: 0, unreal: 0, real: 0 }, positions: [], orders: [], fills: [] } });
const row = (sym, t, k, prem, entry, cur, peak) => ({ contract: `${sym}261222${t === "put" ? "P" : "C"}${String(k * 1000).padStart(8, "0")}`, symbol: sym, type: t, strike: k, expiry: "2026-12-22", prem, entry, cur, peak_pct: peak, now_pct: +((cur / entry - 1) * 100).toFixed(1), at: iso(now - 6e6) });
const AL = { date: new Date(now).toLocaleDateString("en-CA", { timeZone: "America/New_York" }), at: iso(now - 6e5), put: { n: 370, x2: 19, rows: [row("MSFT", "put", 455, 2.4e6, .61, .9, 157), row("QQQ", "put", 663, 8.1e5, 1.2, .4, 142)] }, call: { n: 331, x2: 0, rows: [row("SPY", "call", 735, 9.9e5, .5, .1, 40)] } };
const browser = await chromium.launch({ executablePath: CHROME });
const PHONE = { width: 390, height: 844 }, DESK = { width: 1366, height: 900 };
async function scene({ vp = PHONE, theme = "light", mode, still = false, saved = "", broker = null }, fn) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: still ? "reduce" : "no-preference" });
  const page = await ctx.newPage(), errs = [], posts = [], set = {};
  let cur = mode;
  page.setDefaultTimeout(8000);
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(([th, sv]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_theme", th); localStorage.setItem("sp_saqr_market", "us"); if (sv) localStorage.setItem("sp_saqr_book", sv); } catch { /* */ } }, [theme, saved]);
  await page.route(u => !/^(localhost|127\.0\.0\.1)$/.test(u.hostname) && u.protocol.startsWith("http"), r => r.abort());
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = u.searchParams.get("market") || "us", b = r.request().method() === "POST" ? JSON.parse(r.request().postData() || "{}") : null;
    if (p === "/market/saqr/settings") { posts.push({ p: "settings", ...b }); const { market, ...x } = b; set[market] = { ...set[market], ...x }; return r.fulfill(body(ST(market, cur, set))); }
    if (p === "/market/saqr/capital") { posts.push({ p: "capital", ...b }); cur = "live"; return r.fulfill(body(ST("us", cur, set))); }
    if (p === "/market/saqr/broker") return broker ? broker(r) : r.fulfill(body(BK(cur)));
    if (p === "/market/saqr") return r.fulfill(body(ST(m, cur, set)));
    if (p === "/market/saqr/alerts") return r.fulfill(body(cur === "stop" ? { date: null, at: null, put: { n: 0, x2: 0, rows: [] }, call: { n: 0, x2: 0, rows: [] } } : AL));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 40000 }).catch(() => {});
  await page.waitForSelector(saved ? '[data-role="su-books"]' : '[data-role="su-heart"]', { timeout: 30000, state: "attached" }).catch(() => {});
  await page.evaluate(x => { const el = document.documentElement; el.classList.toggle("light", x === "light"); el.classList.toggle("dark", x === "dark"); }, theme);
  await sleep(1200);
  const go = async t => { await page.locator(`[data-role="sq-nav-main"] [data-view="${t}"]`).click().catch(() => {}); await sleep(600); };
  const book = async b => { await page.locator(`[data-book="${b}"][role="tab"]`).click().catch(() => {}); await sleep(800); };
  const see = () => page.evaluate(() => { const t = s => (document.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(), on = document.querySelector('[data-role="su-books"] .on')?.getBoundingClientRect(), i = document.querySelector(".su-books-i")?.getBoundingClientRect();
    return { book: document.querySelector('[data-role="sq"]')?.dataset.book, sw: t('[data-role="su-books"]'), stamp: t('[data-role="su-stamp"]'), stop: t('[data-role="su-stop"] p'), tabs: [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(x => x.dataset.view).join(),
      paths: [...document.querySelectorAll('[data-role="su-pane"] [data-role="sqx-path"]')].filter(x => !x.closest('[data-role="su-extra"]')).map(x => x.dataset.path).join(), extra: document.querySelectorAll('[data-role="su-extra"]').length, eq: t('[data-role="su-equity"]'),
      ink: on && i ? Math.round(Math.abs(on.left + on.width / 2 - i.left - i.width / 2)) : null }; });
  const shot = async n => { if (SHOTS) await page.screenshot({ path: `${SHOTS}/books-${n}-${vp.width}-${theme}.png` }).catch(() => {}); };
  try { await fn({ page, go, book, see, shot, posts, errs }); } catch (e) { say(false, `${mode}: تعذّر الفحص`, String(e).split("\n")[0].slice(0, 200)); }
  await ctx.close();
}
const flip = async (page, k) => { await page.locator(`[data-role="sqx-path"][data-path="${k}"] [role="switch"]`).click().catch(() => {}); await sleep(450); };

await scene({ mode: "none" }, async ({ see, errs }) => { const a = await see(); say(a.book === "us" && a.sw === "محفظة صقرحساب الوسيط" && !a.stamp && a.tabs === "dash,trade,rules" && !errs.length, "١ بلا محفظة تجاربَ: محفظةُ صقر وحسابُ الوسيط، بلا خانة تجارب", JSON.stringify(a)); });
const both = async (vp, theme, l) => scene({ mode: "both", vp, theme }, async ({ page, go, book, see, shot, posts, errs }) => {
  const a = await see(); await book("lab"); const b = await see(); await shot("lab");
  say(a.book === "us" && a.sw === "محفظة التجاربمحاكاةمحفظة صقرحساب الوسيط" && !a.stamp && a.eq === "$866.70" && a.ink <= 4 && b.book === "lab" && b.stamp === "محاكاة" && b.tabs === "dash,trade,rules" && b.eq === "$212.40" && b.ink <= 4, `${l}: ٢ المبدّلُ باسمَي المحفظتين، والتجاربُ مختومةٌ «محاكاة» بقيمتها وبلا «وسيط»`, JSON.stringify([a, b]));
  const fits = [await fit(page)];
  await go("rules"); const c = await see(); fits.push(await fit(page)); await shot("lab-rules"); await flip(page, "fwd"); await book("us"); await go("rules"); const d = await see(); await flip(page, "rng"); fits.push(await fit(page));
  say(c.paths === "dip,rng,fwd" && d.paths === "dip,rng" && posts.length === 2 && posts[0].market === "lab" && posts[0].fwd === false && posts[1].market === "us" && posts[1].rng === false, `${l}: ٣ مسارُ الراصد بين العاملة في التجارب، وأمرُ كلّ محفظةٍ إلى دفترها وحده`, JSON.stringify([c.paths, d.paths, posts]));
  await book("broker"); const k = await page.evaluate(() => { const t = s => (document.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(); return { card: !!document.querySelector('[data-role="su-broker"] [data-role="sqb"]'), name: t('[data-role="sqb-name"]'), figs: t('[data-role="sqb"]'), heart: !!document.querySelector('[data-role="su-heart"]'), nav: [...document.querySelectorAll('[data-role="sq-nav-main"] [data-view]')].map(x => x.dataset.view).join() }; }), ks = await see(); fits.push(await fit(page)); await shot("broker");
  say(k.card && /^حساب IBKR/.test(k.name) && /213\.48/.test(k.figs) && !/866/.test(k.figs) && !k.heart && k.nav === "dash,trade,rules" && ks.book === "broker" && ks.ink <= 4, `${l}: ٩ حسابُ الوسيط بشاشته ورصيده وحده — لا قيمةَ محفظة صقر ولا قلبَها فيها، وبالتبويبات الثلاثة نفسِها (‏D1127)`, JSON.stringify([k, ks.ink]));
  await book("us"); await go("dash"); const u = await see(), inside = await page.locator('[data-role="sqb"]').count(); say(u.eq === "$866.70" && !inside && u.tabs === "dash,trade,rules", `${l}: ٩ب ومحفظةُ صقر بقيمتها ونتائجها، ولا بطاقةَ وسيطٍ داخلها`, JSON.stringify([u.eq, inside, u.tabs]));
  await book("lab"); await page.reload({ waitUntil: "load" }).catch(() => {}); await page.waitForSelector('[data-role="su-books"]').catch(() => {}); await sleep(900);
  say((await see()).book === "lab" && !errs.length, `${l}: ٣ب وتُفتح على ما عُرض آخرَ مرّة`, errs[0] || "");
  say(fits.every(okFit), `${l}: ٦ لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيض`, JSON.stringify(fits));
});
await both(PHONE, "light", "الجوال · فاتح");
const board = (vp, theme, l) => scene({ mode: "both", vp, theme }, async ({ page, go, book, shot, errs }) => {
  const read = () => page.evaluate(() => { const f = document.querySelector('[data-role="su-alerts"]'), t = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), w = document.querySelector('[data-idx="UOA"]');
    return { open: f?.dataset.open, h: Math.round(f?.querySelector(".su-fold-b")?.getBoundingClientRect().height || 0), head: t(f?.querySelector(".su-note")), seg: [...(f?.querySelectorAll("[data-side]") || [])].map(x => t(x) + (x.classList.contains("on") ? "*" : "")).join(), x2: t(f?.querySelector('[data-role="su-alerts-x2"]')),
      rows: [...(f?.querySelectorAll('[data-role="su-alert-row"]') || [])].map(x => [...x.children].filter(c => getComputedStyle(c).display !== "none").map(t).join("|")), day: t(w), why: t(document.querySelector('[data-role="su-uoa-why"]')) }; });
  await go("trade"); const a = await read(); await page.locator('[data-role="su-alerts-open"]').click().catch(() => {}); await sleep(600);
  const b = await read(), f1 = await fit(page); await page.locator('[data-role="su-alerts"]').scrollIntoViewIfNeeded().catch(() => {}); await sleep(250); await shot("alerts"); await page.locator('[data-side="call"]').click().catch(() => {}); await sleep(500); const c = await read();
  await book("lab"); await go("trade"); const d = await read(), f2 = await fit(page); await shot("lab-trade");
  say(a.open === "0" && a.h <= 1 && / · 701$/.test(a.head) && b.open === "1" && b.h > 120 && b.seg === "بيع 370*,شراء 331" && /بلغ ضعف سعره منها 19 /.test(b.x2) && b.rows.length === 2 && /MSFT/.test(b.rows[0]) && /0\.61\|\+47\.5%\|\+157\.0%$/.test(b.rows[0]) && /-66\.7%/.test(b.rows[1])
    && c.seg === "بيع 370,شراء 331*" && c.rows.length === 1 && /SPY/.test(c.rows[0]) && okFit(f1) && !errs.length, `${l}: ٧ «تنبيهات الراصد» مطويّةٌ بعددها، وتُفتح على جهتيها بسعرها الآن وأعلى ما بلغته`, JSON.stringify([a, b, c, f1, errs[0]]));
  say(!a.day && /^تنبيهات الراصدعقود بيع باتجاه اليوم-0\.95%±0\.30%0\.00%$/.test(d.day.replace(/ (?=[-±0])/g, "")) && /لا تنبيه يوافق حد اليوم/.test(d.why) && okFit(f2), `${l}: ٧ب واتّجاهُ اليوم وسببُ الامتناع في محفظة التجارب وحدها`, JSON.stringify([a.day, d.day, d.why, f2]));
});
await board(PHONE, "dark", "الجوال · داكن");
const past = (vp, theme, l) => scene({ mode: "past", vp, theme }, async ({ page, go, book, see, shot, errs }) => {
  await book("lab"); const a = await see(), f1 = await fit(page), heart = await page.evaluate(() => ["su-say", "su-base", "su-gem-t", "sq-run"].map(r => document.querySelector(`[data-role="${r}"], .${r}`)?.textContent || "").join(" ").replace(/\s+/g, " ").trim()); await shot("past"); await go("trade"); await page.locator('[data-role="su-closed-row"]').first().click().catch(() => {}); await sleep(500);
  const b = await page.evaluate(() => { const t = s => (document.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(); return { head: t('[data-role="su-replay"]'), det: t('[data-role="su-closed-det"][data-open="1"] .su-exit') }; }), f2 = await fit(page); await shot("past-trade");
  say(/حتى جلسة 22\/12\/2026/.test(heart) && /تُضاف كل جلسة بعد إغلاقها/.test(heart) && /رأس المال ?\$200\.00 ?النمو ?-?\+?[\d.]+% ?القيمة الآن ?\$212\.40/.test(heart) && !/ينتظر|يقرر|سعر الشراء/.test(heart), `${l}: ٨ب وعلى الماضي وحده: آخرُ جلسةٍ مضافة ونموُّها وقيمتُها، ولا انتظارَ سعر`, heart);
  say(a.stamp === "على تاريخ السوق" && b.head === "على تاريخ السوق منذ 02/01/2026" && /على تاريخ السوق، وسعر العقد محسوب$/.test(b.det) && !/IBKR/.test(b.det) && okFit(f1) && okFit(f2) && !errs.length, `${l}: ٨ محفظةُ التجارب على تاريخ السوق: الختمُ ويومُ البداية وسعرُ العقد المحسوب ظاهرة`, JSON.stringify([a.stamp, b, f1, f2]));
});
await past(PHONE, "light", "الجوال · فاتح");
const late = (vp, theme, l) => {
  let st = "hang"; const held = [], ans = r => (st === "ok" ? r.fulfill(body(BK("both"))) : r.fulfill({ status: 504, contentType: "application/json", body: '{"detail":"-"}' }));
  return scene({ mode: "both", vp, theme, saved: "broker", broker: r => (st === "hang" ? new Promise(ok => held.push(() => ok(ans(r).catch(() => {})))) : ans(r)) }, async ({ page, go, book, see, shot, errs }) => {
    const look = () => page.evaluate(() => { const t = s => (document.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(), w = document.querySelector('[data-role="sqb-wait"]'), f = document.querySelector('[data-role="su-books"]')?.getBoundingClientRect(), i = document.querySelector(".su-books-i")?.getBoundingClientRect();
      return { st: w?.dataset.state || (document.querySelector('[data-role="sqb"]') ? "card" : "none"), sk: w ? w.querySelectorAll(".skeleton").length : 0, h: Math.round(document.querySelector('[data-role="su-broker"]')?.getBoundingClientRect().height || 0), msg: t('[data-role="sqb-wait"] [role="alert"]'), in: !!(f && i && i.left >= f.left - 1 && i.right <= f.right + 1) }; });
    const a = await see(), A = await look(), f1 = await fit(page); await shot("late"); await go("trade"); const a2 = await see(); await go("dash");
    st = "lost"; held.splice(0).forEach(x => x()); await sleep(900); const b = await see(), B = await look(), f2 = await fit(page); await shot("lost");
    st = "ok"; await page.locator('[data-role="sqb-again"]').click().catch(() => {}); await sleep(900); const c = await see(), C = await look(); await book("us"); const d = await see();
    say(a.book === "broker" && /حساب الوسيط$/.test(a.sw) && a.ink <= 4 && A.in && A.st === "wait" && A.sk > 0 && A.h > 300 && a.tabs === "dash,trade,rules" && a2.book === "broker" && okFit(f1), `${l}: ١٠ وقبل جواب الوسيط: اسمُه في الصفّ ومؤشّرُه عليه، والتبويباتُ في مكانها وتحتها انتظار`, JSON.stringify([a.sw, a.ink, A, a.tabs, f1]));
    say(b.book === "broker" && b.ink <= 4 && B.in && B.st === "lost" && /تعذّر الوصول إلى حساب الوسيط/.test(B.msg) && okFit(f2) && c.book === "broker" && C.st === "card" && d.book === "us" && d.eq === "$866.70" && !errs.length, `${l}: ١٠ب وإن تعذّر جوابُه قيل ذلك ومعه الإعادة، وتعود الشاشةُ متى وصل`, JSON.stringify([b.sw, b.ink, B, f2, C, d.eq, errs[0] || ""]));
  });
};
await Promise.all([late({ width: 414, height: 896 }, "dark", "الجوال ٤١٤ · داكن"), late(PHONE, "light", "الجوال · فاتح")]);
const main = (vp, theme, l, mode = "live") => scene({ mode, vp, theme }, async ({ page, go, book, see, shot, posts, errs }) => {
  const rd = () => page.evaluate(() => { const t = s => (document.querySelector(s)?.textContent || "").replace(/\s+/g, " ").trim(), B = '[data-role="su-broker"] [data-role="sqb-main"]', P = [...document.querySelectorAll(`${B} [data-role="sqx-path"]`)], hw = document.querySelector(`${B} [data-role="su-hw"]`), x = e => { const r = e?.getBoundingClientRect(); return r ? [Math.round(r.left), Math.round(r.right)].join() : ""; };
    return { n: document.querySelectorAll(B).length, strip: t(`${B} [data-role="su-strip"]`), full: Math.round(hw?.querySelector(".su-hw-f")?.getBoundingClientRect().height || 0), pos: t(`${B} [data-role="su-pos"]`), trades: !!document.querySelector(`${B} [data-role="su-trades"]`), paths: P.map(p => p.dataset.path).join(),
      sw: P.map(p => { const k = p.querySelector('[role="switch"]'); return `${k?.getAttribute("aria-checked")}${k?.disabled || k?.getAttribute("aria-disabled") === "true" ? "/مقفل" : ""}`; }).join(), caps: P.map(p => (p.querySelector('[data-role="sqx-cap"]')?.textContent || "").replace(/\s+/g, " ").trim()).join("·"),
      v: t(`${B} [data-role="sq-live-v"]`), inp: document.querySelectorAll(`${B} input:not([type=checkbox])`).length, extra: document.querySelectorAll('[data-role="su-extra"]').length, big: t('[data-role="sqb-fig"][data-k="net"] b'), line: x(document.querySelector(B)) === x(document.querySelector('[data-role="sqb-pane"]')) }; });
  const a = await see(), f0 = await fit(page); await go("rules"); const a2 = await see(); await shot("main-saqr"); await go("dash");
  await book("broker"); const b = await rd(), s1 = await see(), f1 = await fit(page); await shot(mode); await go("trade"); const c = await rd(), f2 = await fit(page); await shot(mode + "-trade");
  await go("rules"); const d = await rd(), f3 = await fit(page); await shot(mode + "-rules"); await flip(page, "rng"); const n1 = posts.length; await flip(page, "dip");
  await book("us"); await go("rules"); await flip(page, "rng"); const w = posts.map(x => `${x.market}:${Object.keys(x).filter(k => !["p", "market"].includes(k)).map(k => k + "=" + x[k])}`).join();
  if (mode === "live") say(/^محفظة التجاربمحاكاةمحفظة صقرحساب الوسيط$/.test(a.sw) && a.book === "us" && a.eq === "$866.70" && a2.paths === "dip,rng" && a2.extra === 1 && s1.book === "broker" && s1.ink <= 4 && okFit(f0), `${l}: ٥ ‏D1133 ومتى بدأ الأساسيُّ بقيت محفظةُ صقر في مكانها بقيمتها ومساراتها كلِّها، والأسماءُ ثلاثةٌ كما هي`, JSON.stringify([a.sw, a.eq, a2.paths, a2.extra, s1.ink, f0]));
  say(b.n === 1 && b.full <= 1 && b.line && /يحتفظ بعقدين على S&P 500/.test(b.strip) && /عقدان معاً/.test(c.pos) && /\+9\.4%/.test(b.strip) && /213\.48/.test(b.big) && c.trades && /عند 7,270 فأعلى/.test(c.pos) && !/866/.test(b.strip + c.pos) && okFit(f1) && okFit(f2),
    `${l}: ٥ب ودفترُ الأساسيّ في «حساب الوسيط»: نبضُه شريطٌ بمركزه وربحه الآن فوق أموال الحساب، وصفقتُه في «الصفقات»`, JSON.stringify([b, c.pos.slice(0, 90), f1, f2]));
  say(d.paths === "rng,dip" && d.sw === "true,false/مقفل" && d.caps === (mode === "big" ? "·ينتظر اكتمال امتحان الأسهم" : "·يبدأ عند $400") && (mode === "big" ? /640\.00/ : /207\.71/).test(d.v) && d.inp === 0 && d.extra === 0 && n1 === 1 && w === "us:rng=false,own:rng=false" && okFit(f3) && !errs.length,
    `${l}: ٥ج ‏(${mode === "big" ? "640$ قبل اكتمال الامتحان" : "207$"}) مساراه ليلةُ القوّة ثمّ الارتدادُ مقفلاً حتى بدايته، وقيمتُه تُعرض ولا تُكتب، وأمرُه إليه وأمرُ محفظة صقر إليها`, JSON.stringify([d.paths, d.sw, d.caps, d.v, d.inp, d.extra, n1, w, f3, errs[0]]));
});
await Promise.all([main(PHONE, "light", "الجوال · فاتح"), main(DESK, "dark", "الحاسوب · داكن"), main(PHONE, "dark", "الجوال · داكن", "big")]);
await Promise.all([
  both(DESK, "dark", "الحاسوب · داكن"), late(DESK, "light", "الحاسوب · فاتح"), past(DESK, "dark", "الحاسوب · داكن"), board(DESK, "light", "الحاسوب · فاتح"),
  scene({ mode: "stop", theme: "dark" }, async ({ page, see, shot, posts, errs }) => {
    const a = await see(); await shot("stop"); await page.locator('[data-role="su-stop-go"]').click().catch(() => {}); await sleep(700);
    const cash = await page.locator('[data-role="sq-start-cash"]').textContent().catch(() => ""), f = await fit(page), n0 = posts.length;
    await page.locator('[data-role="sq-start-go"]').click().catch(() => {}); await sleep(300); const mid = posts.length; await page.locator('[data-role="sq-start-ok"]').click().catch(() => {}); await sleep(900);
    const z = posts.at(-1) || {}, b = await see(), at = await page.locator('[data-role="su-broker"] [data-role="sqb-main"]').count();
    say(a.stop === STOP && /213\.47/.test(cash) && n0 === 0 && mid === 0 && z.p === "capital" && z.amount === 213.47 && z.market === "us" && z.confirm === true && !b.stop && b.book === "broker" && at === 1 && okFit(f) && !errs.length, "٤ دفترُ التجريبيّ والأساسيُّ مربوط: السببُ وخطوةُ حلّه، والبدءُ بنقد الحساب بعد تأكيد — ثمّ يُفتح «حساب الوسيط» وفيه ما بدأ", JSON.stringify([a.stop, cash, z, b.stop, b.book, at, f, errs[0]]));
  }),
  scene({ mode: "both", still: true }, async ({ page, book }) => {
    const q = () => page.evaluate(() => getComputedStyle(document.querySelector(".su-books-i")).transitionDuration); const s0 = await q(); await page.emulateMedia({ reducedMotion: "no-preference" }); await book("lab"); const s1 = await q();
    say(/^0s/.test(s0) && !/^0s/.test(s1), "٦ب المؤشّرُ ينزلق بانسياب، ويسكن مع تقليل الحركة", `${s0} · ${s1}`);
  }),
]);
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
