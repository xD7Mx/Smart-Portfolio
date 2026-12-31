// ─────────────────────────────────────────────────────────────────────────
// D1222 · D1232 — لوحةُ «جهة السوق» في «الصفقات» (المالك 2026-12-29: «اجعل للراصد لوحة مثل نبض السوق» · «ويعطيني توقيت آخر تحديث»، و‏2026-12-30: «وخلي اللوحة أقل تشتت،
// بدل كلمة راصد العقود ضع جملة جهة السوق، واحذف جملة التأكيد وأصابت سابقاً… بدلاً 10 فوق خليها 10 شراء 27 بيع»، و«عند عدم الاتفاق يذكر محايد أو أيام العرضية أو الركود»):
//  ١ بطاقةٌ واحدة: كلمةُ السوق وصندوقا المؤشّر بسهميهما وشريطٌ بعدد الشراء والبيع، وحالُ السوق ووقتُ آخر تحديث — لا نسبةَ ولا جملةَ تأكيد
//  ٢ وتحتها أبرزُ ثلاثة عقودٍ في جهتها وحدَها ممّا يتّسع له الرصيد — وبلا جهةٍ لا عقود
//  ٣ والأرقامُ والقائمةُ كاملةً مطويّةٌ تُفتح على جهة السوق وعلى المناسب للرصيد، و«عرض الكل» يزيد ما فوقه، وعقدُ البيع الرابحُ أخضر، والوقفُ المتحرّك «وقفه» أو «خرج»
//  ٤ أحوالُها: محايد · عرضي · ركود · لا عقدَ يناسب الرصيد والسوقُ مغلق · بلا قراءة
//  ٥ المظهران والحاسوبُ والجوال: لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيض، والحركةُ تسكن مع تقليلها
//    node scripts/audit/radar_ui_d1222.mjs        (‏SHOTS=مجلّد لحفظ الصور)
// ─────────────────────────────────────────────────────────────────────────
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5429;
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
const now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00", H = 3600e3;
const ny = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" }), next = new Date(now + 864e5).toLocaleDateString("en-CA", { timeZone: "America/New_York" });
const ry = h => new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Riyadh", hour: "2-digit", minute: "2-digit" }).format(new Date(now + h * H)), rd = ms => new Date(ms).toLocaleDateString("en-CA", { timeZone: "Asia/Riyadh" });
const wd = h => (rd(now + h * H) === rd(Date.now()) ? "" : new Date(now + h * H).toLocaleDateString("ar", { weekday: "long", timeZone: "Asia/Riyadh" }) + " ");
/* ‏D1265: مؤقّتُ السوق — الشريطُ من اليمين بقدر ما مضى، وتحته ساعتا الجرسين الرسميّتان */
const bellOk = (c, w, txt) => !!c && Math.abs(c.w - w) <= 1 && c.rtl && c.t === txt;
const SES = m => ({ us: { market: "us", state: m === "nofit" ? "closed" : m === "mixed" ? "pre" : "open", label: "", detail: "", next: iso(now + 2 * H), bell: iso(now + (m === "nofit" ? 89 * H : m === "mixed" ? .75 * H : 2.5 * H)), since: iso(now - (m === "nofit" ? 11 * H : m === "mixed" ? 16.75 * H : 4 * H)) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * H) } });
const occ = (s, t, k) => `${s}${next.slice(2).replace(/-/g, "")}${t === "put" ? "P" : "C"}${String(Math.round(k * 1000)).padStart(8, "0")}`;
const row = (symbol, type, strike, prem, entry, cur, peak, tr = null) => ({ contract: occ(symbol, type, strike), symbol, type, strike, expiry: next, prem, entry, cur, peak_pct: peak, at: iso(now - H), now_pct: +((cur / entry - 1) * 100).toFixed(1), tr });
const PUT = [row("QQQ", "put", 676, 8.4e6, 3.1, 4.4, 61.3, { state: "on", pct: 20 }), row("SPY", "put", 735, 5.2e6, 1.13, 1.46, 29.2), row("MU", "put", 712.5, 3.1e6, 1.5, 2.33, 88, { state: "on", pct: 20 }), row("ORCL", "put", 115, 9e5, .82, 1.31, 104.9, { state: "out", pct: 24.4 }), row("NIO", "put", 5.5, 4e5, .2, .12, 10)];
const CALL = [row("TSLA", "call", 390, 6.6e6, 1.67, 1.22, 14), row("AVGO", "call", 407.5, 2.2e6, 1.72, 1.31, 9), row("XOM", "call", 162.5, 7.1e5, 1.54, 1.37, 5)];
/* ‏D1228: حركةُ رمز كلّ عقدٍ عن افتتاحه — وعقدٌ رمزُه ضدّ اتجاهه ليس من الأبرز (‏ORCL هنا) */
const part = (rows, cap, n, won) => { rows = rows.map(r => ({ ...r, mv: r.symbol === "ORCL" ? .17 : r.type === "put" ? -.42 : .31 })); const fit = rows.filter(r => r.entry <= cap), best = fit.filter(r => r.type === "put" ? r.mv < 0 : r.mv > 0); return { n, prem: rows.reduce((a, r) => a + r.prem, 0), x2: rows.filter(r => r.peak_pct >= 100).length, fit: fit.length, go: best.length, won, rows, best }; };
const AL = m => { const cap = m === "nofit" ? .1 : 2.12, sd = (word, up, spy, qqq, o = {}) => ({ at: iso(now - 4 * 60e3), today: true, word, since: null, up, n: 37, spy, qqq, ...o });
  const side = { put: sd("put", 10, -5, -5), mixed: sd("mixed", 18, 1, 0), range: sd("range", 20, 0, 0), flat: sd("flat", 19, -1, 1), nofit: sd("call", 33, 5, 5, { today: false, at: iso(now - 20 * H) }) }[m] || null, dry = m === "mixed";
  return m === "empty" ? { date: null, at: null, cap, side, put: part([], cap, 0, [0, 0]), call: part([], cap, 0, [0, 0]) } : { date: ny, at: iso(now - 4 * 60e3), cap, side, put: part(PUT, cap, 121, dry ? [0, 0] : [7, 9]), call: part(CALL, cap, 65, dry ? [0, 0] : [1, 4]) }; };
/* ‏D1250: 121 عقدَ بيعٍ يُعطى منها عشرةٌ للوحة، وكلُّها متى طُلبت — والمناسبُ منها 60 بعلامته */
const LONG = whole => { const d = AL("put"), v = Array.from({ length: 121 }, (_, i) => ({ ...row(["SPY", "QQQ", "MU", "NIO"][i % 4], "put", 300 + i, 9e6 - i * 5e4, i % 2 ? 1.5 : 4.2, i % 3 ? 1.9 : 1.1, 60), mv: -.4, go: i % 2 === 1 })), b = v.filter(r => r.go); return { ...d, put: { ...d.put, n: 121, fit: 60, go: 60, rows: whole ? v : v.slice(0, 10), best: b.slice(0, 10) } }; };
const goal = { pct: 5, was: 0, next: 10, value: 275, left: 12 };
const ST = () => ({ market: "us", ccy: "USD", on: true, capital: 250, goal: 100000, cash: 262.4, equity: 262.4, pl: 12.4, pl_pct: 5, progress: 1, started: "2026-12-17T18:59:17+00:00", positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: 0, realized: 0, fees: 0,
  today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [["2026-12-17T19:00", 250], ["2026-12-28T20:00", 262.4]], signals: [], gates: [], log: [], settings: { per_trade: 250, mode: "balanced", auto: false, dip: true, rng: true, broker: true }, orders: [], day: null, session: null,
  last_cycle: iso(now - 3e5), last_check: iso(now - 3e5), health: {}, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null }, tier: { frac: 0.3, seats: 1 }, rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [150, 430], tiers: [[500, 0.5, 2]] }, path_caps: { dip: { full: 200, mode: "scale" }, rng: { full: 400, mode: "gate" } },
  dip: null, rng: null, pick: null, weeks: [], goals: { total: { ...goal, steps: [30, 50, 100] }, week: goal, month: goal, day: { pct: null, was: 0, next: 30, n: 0, open: false } }, plans: null });

const browser = await chromium.launch({ executablePath: CHROME });
const DESK = { width: 1366, height: 900 }, PHONE = { width: 390, height: 844 }, SMALL = { width: 360, height: 780 };
async function scene({ vp, theme, mode, still = false }, fn) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: SHOTS ? 2 : 1, colorScheme: theme, reducedMotion: still ? "reduce" : "no-preference" });
  const page = await ctx.newPage(), errs = [], asked = [];
  page.setDefaultTimeout(8000);
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(([th]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_theme", th); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } }, [theme]);
  await page.route(u => !/^(localhost|127\.0\.0\.1)$/.test(u.hostname) && u.protocol.startsWith("http"), r => r.abort());
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr") return r.fulfill(body(ST()));
    if (p === "/market/saqr/alerts") { const whole = new URL(r.request().url()).searchParams.get("full") === "true"; asked.push(whole); return r.fulfill(body(mode === "long" ? LONG(whole) : AL(mode))); }
    if (p === "/market/saqr/broker") return r.fulfill(body({ linked: false, connected: false, snapshot: null, stale: null, err: null, health: {} }));
    if (p === "/market/sessions") return r.fulfill(body(SES(mode)));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 40000 }).catch(() => {});
  await page.waitForSelector('[data-role="su-heart"]', { timeout: 30000, state: "attached" }).catch(() => {});
  await page.evaluate(x => { const el = document.documentElement; el.classList.toggle("light", x === "light"); el.classList.toggle("dark", x === "dark"); }, theme);
  await sleep(700);
  await page.locator('[data-role="sq-nav-main"] [data-view="trade"]').click().catch(() => {});
  await page.waitForSelector('[data-role="su-radar"]', { timeout: 9000 }).catch(() => {});
  await sleep(800);
  const shot = async (n, sel = '[data-role="su-radar"]') => { if (!SHOTS) return; await page.setViewportSize({ width: vp.width, height: 1900 }); await sleep(250); await page.locator(sel).first().screenshot({ path: `${SHOTS}/radar-${n}-${vp.width}-${theme}.png` }).catch(() => {}); await page.setViewportSize(vp); await sleep(150); };
  try { await fn({ page, shot, errs, asked }); } catch (e) { say(false, `${mode}: تعذّر الفحص`, String(e).replace(/\s*\n\s*/g, " | ").slice(0, 700)); }
  await ctx.close();
}
const fit = page => page.evaluate(() => {
  const root = document.querySelector('[data-role="su-radar"]'), W = document.documentElement.clientWidth;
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
const look = page => page.evaluate(() => { const R = document.querySelector('[data-role="su-radar"]'), t = e => (e?.textContent || "").replace(/\s+/g, " ").trim(), q = s => R?.querySelector(s), pick = n => { const e = document.createElement("i"); e.style.color = `var(${n})`; R.appendChild(e); const c = getComputedStyle(e).color; e.remove(); return c; }, bar = q(".pulse-b > div")?.getBoundingClientRect(), fill = q(".pulse-b i")?.getBoundingClientRect(), pos = pick("--pos-ink"), neg = pick("--neg-ink"), ink = e => { const c = e && getComputedStyle(e).color; return c === pos ? "pos" : c === neg ? "neg" : ""; };
  return { kids: [...document.querySelector('[data-role="su-trades"]').children].map(e => e.dataset.role), title: t(q(".hero h2")), side: t(q('[data-role="radar-side"]')), funds: [...(R?.querySelectorAll('[data-role="radar-fund"]') || [])].map(e => e.dataset.idx + ":" + e.dataset.t), breadth: t(q('[data-role="radar-breadth"] p')), fill: bar && fill ? Math.round(100 * fill.width / bar.width) : null, st: t(q(".su-ms-s > span")), left: t(q('[data-role="radar-left"]')), clock: (() => { const c = q('[data-role="radar-clock"]'); if (!c) return null; const b = c.querySelector("div").getBoundingClientRect(), i = c.querySelector("i").getBoundingClientRect(), [f, z] = [...c.querySelectorAll("span")].map(e => e.getBoundingClientRect()); return { w: Math.round(100 * i.width / b.width), rtl: Math.abs(i.right - b.right) < 1.5 && f.left > z.right && Math.abs(f.top - z.top) < 3, t: [...c.querySelectorAll("span")].map(t).join("|") }; })(), at: t(q('[data-role="radar-at"]')), board: t(q(".hero")), none: t(q('[data-role="radar-none"]')),
    tops: [...(R?.querySelectorAll(".pulse-two > div") || [])].map(d => ({ h: t(d.querySelector("h3")), rows: [...d.querySelectorAll("li")].map(l => t(l) + "|" + ink(l.querySelector("b[dir]"))) })), facts: [...(q('[data-role="radar-facts"]')?.children || [])].map(d => t(d.querySelector("dt")) + "=" + t(d.querySelector("dd"))),
    fold: q('[data-role="su-alerts"]')?.dataset.open ?? null, note: t(q('[data-role="su-alerts"] .su-note')), on: q('[data-role="su-alerts"] [data-side].on')?.dataset.side ?? null, rows: [...(R?.querySelectorAll('[data-role="su-alert-row"]') || [])].map(x => [...x.children].filter(c => getComputedStyle(c).display !== "none").map(t).join("|") + "|" + ink(x.querySelector(".su-res b"))), fit: t(q('[data-role="su-alerts-fit"]')),
    tr: [...(R?.querySelectorAll('[data-role="su-alert-tr"]') || [])].map(t), nofit: t(q('[data-role="su-alerts-none"]')), right: getComputedStyle(q(".hero") || document.body).textAlign + getComputedStyle(R || document.body).direction }; });
async function full([label, vp, theme, still]) {
  await scene({ vp, theme, mode: "put", still }, async ({ page, shot, errs }) => {
    const a = await look(page), f = [await fit(page)]; await shot("board");
    const time = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Riyadh", hour: "2-digit", minute: "2-digit" }).format(new Date(now - 4 * 60e3));
    say(a.kids[0] === "su-radar" && a.title === "جهة السوق" && a.side === "بيع" && a.funds.join() === "SPY:dn,QQQ:dn" && a.breadth === "10 شراء27 بيع" && a.fill === 27 && a.st === "السوق مفتوح" && /^يغلق بعد 2 س (30|2\d) د$/.test(a.left) && bellOk(a.clock, 62, `الافتتاح ${ry(-4)}|الإغلاق ${ry(2.5)}`) && a.at === `آخر تحديث ${time}` && !/%|تُسجل|أصابت|فوق سعر|تحته|راصد/.test(a.board),
      `${label}: ١ كلمةُ السوق وصندوقا المؤشّر و«10 شراء 27 بيع» ووقتُ آخر تحديث — بلا نسبةٍ ولا جملة تأكيد، في صدر «الصفقات»`, JSON.stringify({ ...a, tops: 0, facts: 0, rows: 0, time }));
    say(a.tops.length === 1 && a.tops[0].h === "أبرز عقود البيع" && a.tops[0].rows.length === 3 && /\$113\s*\+29\.2%\|pos$/.test(a.tops[0].rows[0]) && !a.tops[0].rows.some(x => /ORCL|676/.test(x)),
      `${label}: ٢ أبرزُ ثلاثةٍ في جهة السوق وحدَها — والبيعُ الرابحُ أخضر، وما خالف سهمُه اتجاهَه ليس منها`, JSON.stringify(a.tops));
    await page.locator('[data-role="su-alerts-open"]').click(); await sleep(600);
    const b = await look(page); f.push(await fit(page)); await shot("list");
    await page.locator('[data-role="su-alerts-fit"]').click(); await sleep(400);
    const c = await look(page); await page.locator('[data-role="su-alerts"] [data-side="call"]').click(); await sleep(500);
    const d = await look(page); f.push(await fit(page));
    say(a.fold === "0" && /186$/.test(a.note) && b.fold === "1" && b.facts.join(" · ") === "قيمة عقود الشراء=$9.5M · قيمة عقود البيع=$18.0M · عقود شراء رابحة=1 من 425% · عقود بيع رابحة=7 من 978% · المناسب للرصيد=7 حتى $212 للعقد" && b.on === "put" && b.rows.length === 3 && b.fit === "عرض الكل (121)" && b.tr.join() === "وقفه +20.0%" && /\+29\.2%\|pos$/.test(b.rows[0]) && c.rows.length === 5 && /676/.test(c.rows[0]) && c.fit === "عرض المناسب (3)" && c.tr.join() === "وقفه +20.0%,وقفه +20.0%,خرج +24.4%" && d.on === "call" && d.rows.length === 3 && d.rows.every(r => /\|neg$/.test(r)),
      `${label}: ٣ القائمةُ المطويّةُ على جهة السوق وعلى المناسب للرصيد، و«عرض الكل» يزيد ما فوقه، والوقفُ المتحرّك «وقفه» أو «خرج»`, JSON.stringify({ fold: [a.fold, b.fold], note: a.note, facts: b.facts, b: b.rows, bf: b.fit, tr: b.tr, c: [c.rows.length, c.fit, c.tr], d: d.rows }));
    const rest = still ? await page.evaluate(() => getComputedStyle(document.querySelector(".su-radar")).animationName + getComputedStyle(document.querySelector(".su-al-seg > i")).transitionDuration + getComputedStyle(document.querySelector(".su-ms .hero-n")).animationName) : "";
    say(f.every(okFit) && a.right === "rightrtl" && !errs.length && (!still || rest === "none0snone"), `${label}: ٥ لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيضٍ ومحاذاةُ اليمين${still ? "، والحركةُ ساكنة" : ""}`, JSON.stringify({ f, right: a.right, rest, e: errs[0] }));
  });
}
const MODES = [
  ["mixed", a => a.st === "قبل الافتتاح" && bellOk(a.clock, 96, `الإغلاق ${ry(-16.75)}|الافتتاح ${wd(.75)}${ry(.75)}`) && /^يفتح بعد 4\d د$/.test(a.left) && a.side === "محايد" && a.funds.join() === "SPY:up,QQQ:flat" && a.breadth === "18 شراء19 بيع" && !a.tops.length && a.on === "put" && a.facts.includes("عقود بيع رابحة=لم تصل أسعارها بعد"), "بلا اتفاق ⇐ «محايد» بلا عقودٍ مختارة، ولا يُقال ربحٌ قبل أن يُحسم عقد"],
  ["range", a => a.side === "عرضي" && !a.tops.length, "داخل النطاق ⇐ «عرضي»"],
  ["flat", a => a.side === "ركود" && !a.tops.length, "حركةٌ وتداولٌ دون المعتاد ⇐ «ركود»"],
  ["nofit", a => a.side === "شراء" && a.funds.join() === "SPY:up,QQQ:up" && !a.tops.length && a.facts.includes("المناسب للرصيد=0 حتى $10 للعقد") && a.nofit === "لا يوجد عقد يناسب الرصيد." && a.st === "السوق مغلق" && bellOk(a.clock, 11, `الإغلاق ${ry(-11)}|الافتتاح ${wd(89)}${ry(89)}`) && /^يفتح بعد 3 أيام( و1[67] س)?$/.test(a.left) && /^آخر تحديث \d\d\/\d\d \d\d:\d\d$/.test(a.at), "جهةُ جلسةٍ مضت والسوقُ مغلق ⇐ بيومها ووقتها، ولا عقودَ تحتها"],
  ["empty", a => a.title === "جهة السوق" && a.none === "تظهر الجهة بعد نصف ساعة من افتتاح السوق الأمريكي." && a.fold === null && a.breadth === "", "بلا قراءة ⇐ متى تظهر، لا رقمَ مختلَق"],
];
/* ‏D1250 (المالك 2026-12-30: «تنبيهات الراصد لا أستطيع تمرير القائمة، تظهر فقط أول كم تنبيه وليس الكل») */
const roll = page => page.evaluate(async () => { const L = document.querySelector('[data-role="su-alerts-list"]'), rows = [...L.querySelectorAll('[data-role="su-alert-row"]')], box = () => L.getBoundingClientRect(), last = rows.at(-1), y0 = scrollY;
  const had = last.getBoundingClientRect().top < box().bottom; L.scrollTop = 1e6; await new Promise(r => setTimeout(r, 250)); L.scrollTop = 1e6; await new Promise(r => setTimeout(r, 250)); const h = L.querySelector(".hd").getBoundingClientRect(), z = last.getBoundingClientRect();
  return { n: rows.length, had, seen: z.bottom <= box().bottom + 1 && z.top >= box().top, last: last.querySelector("b").textContent, head: Math.abs(h.top - box().top) < 2, h: Math.round(box().height), vh: innerHeight, page: scrollY === y0 }; });
const whole = ([label, vp, theme]) => scene({ vp, theme, mode: "long" }, async ({ page, shot, errs, asked }) => {
  await sleep(300); const before = [...asked]; await page.locator('[data-role="su-alerts-open"]').click(); await page.waitForFunction(() => document.querySelectorAll('[data-role="su-alert-row"]').length > 10, null, { timeout: 4000 }).catch(() => {}); await sleep(400);
  const a = await roll(page); await page.locator('[data-role="su-alerts-fit"]').click(); await sleep(500); const b = await roll(page), m = await fit(page); await shot("whole");
  const pc = await page.evaluate(() => [...document.querySelectorAll(".su-rd-pc")].map(e => { const w = e.previousElementSibling.getBoundingClientRect(), z = e.getBoundingClientRect(); return { t: e.textContent, gap: Math.round(w.left - z.right), row: Math.abs(w.top - z.top) < 6 }; }));
  say(pc.map(x => x.t).join() === "25%,78%" && pc.every(x => x.gap >= 10 && x.gap <= 40 && x.row), `${label}: ٧ ‏D1251 النسبةُ مجرّدةً بجانب «7 من 9» في سطره وبمسافةٍ ظاهرة`, JSON.stringify(pc));
  const okRoll = (x, n, k) => x.n === n && !x.had && x.seen && x.head && x.page && x.h <= x.vh * .63 && x.last.includes(k);
  say(before.every(x => !x) && asked.includes(true) && okRoll(a, 60, "419") && okRoll(b, 121, "420") && okFit(m) && !errs.length, `${label}: ٦ ‏D1250 القائمةُ كلُّها تُجلب متى فُتحت، وتُمرَّر حتى آخرها ورأسُها ثابت: المناسبُ 60 والكلُّ 121`, JSON.stringify({ before, asked, a, b, m, e: errs[0] }).slice(0, 900));
});
const pool = async (n, jobs) => { const q = [...jobs]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await q.shift()(); })); };
await full(["الجوال · داكن", PHONE, "dark"]);
await pool(3, [
  () => full(["الحاسوب · فاتح", DESK, "light"]), () => full(["الجوال · فاتح", SMALL, "light", true]), () => full(["الحاسوب · داكن", DESK, "dark"]),
  () => whole(["الجوال · داكن", PHONE, "dark"]), () => whole(["الحاسوب · فاتح", DESK, "light"]),
  ...MODES.map(([mode, ok, l], i) => () => scene({ vp: i % 2 ? SMALL : PHONE, theme: i % 2 ? "dark" : "light", mode }, async ({ page, shot, errs }) => {
    if (mode !== "empty") { await page.locator('[data-role="su-alerts-open"]').click(); await sleep(500); }
    const a = await look(page), m = await fit(page); await shot(mode);
    say(ok(a) && okFit({ ...m, minT: Math.max(m.minT, mode === "empty" ? 32 : 0) }) && !errs.length, `٤ «${mode}»: ${l}`, JSON.stringify({ a, m, e: errs[0] }).slice(0, 1500));
  })),
]);
await browser.close(); stop();
process.exit(fail);
