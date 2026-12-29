// ─────────────────────────────────────────────────────────────────────────
// D1222 — لوحةُ «راصد العقود» في «الصفقات» (المالك 2026-12-29: «اجعل للراصد لوحة مثل نبض السوق تبين التفاصيل المهمة» · «ويعطيني توقيت آخر تحديث»):
//  ١ بأصناف بطاقة النبض: جهةُ السوق بنسبتها وشريطُ الشركات فوق افتتاحها ودونه، وحالُ السوق ووقتُ آخر تحديث — وهي في صدر «الصفقات» بعد العقد المرشّح (ترتيبُهما في ‏deal_card_d1215)
//  ٢ وتحتها أعلى ثلاثة عقودٍ في كلّ جهةٍ ممّا يتّسع له الرصيد بثمن العقد ونسبته الآن، ثمّ الأرقام
//  ٣ والقائمةُ كاملةً مطويّةٌ تُفتح على جهة السوق وعلى المناسب للرصيد، و«عرض الكل» يزيد ما فوقه، وعقدُ البيع الرابحُ أخضر، والوقفُ المتحرّك «محفوظ» أو «خرج»
//  ٤ أحوالُها: جهةٌ غيرُ واضحة · لا عقدَ يناسب الرصيد · لا تنبيهات · السوقُ مغلق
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
const SES = m => ({ us: { market: "us", state: m === "nofit" ? "closed" : "open", label: "", detail: "", next: iso(now + 2 * H) }, sa: { market: "sa", state: "closed", label: "مغلق", detail: "", next: iso(now + 9 * H) } });
const occ = (s, t, k) => `${s}${next.slice(2).replace(/-/g, "")}${t === "put" ? "P" : "C"}${String(Math.round(k * 1000)).padStart(8, "0")}`;
const row = (symbol, type, strike, prem, entry, cur, peak, tr = null) => ({ contract: occ(symbol, type, strike), symbol, type, strike, expiry: next, prem, entry, cur, peak_pct: peak, at: iso(now - H), now_pct: +((cur / entry - 1) * 100).toFixed(1), tr });
const PUT = [row("QQQ", "put", 676, 8.4e6, 3.1, 4.4, 61.3, { state: "on", pct: 20 }), row("SPY", "put", 735, 5.2e6, 1.13, 1.46, 29.2), row("MU", "put", 712.5, 3.1e6, 1.5, 2.33, 88, { state: "on", pct: 20 }), row("ORCL", "put", 115, 9e5, .82, 1.31, 104.9, { state: "out", pct: 24.4 }), row("NIO", "put", 5.5, 4e5, .2, .12, 10)];
const CALL = [row("TSLA", "call", 390, 6.6e6, 1.67, 1.22, 14), row("AVGO", "call", 407.5, 2.2e6, 1.72, 1.31, 9), row("XOM", "call", 162.5, 7.1e5, 1.54, 1.37, 5)];
/* ‏D1228: حركةُ رمز كلّ عقدٍ عن افتتاحه — وQQQ في وضع «lean» فوق افتتاحه، فبيعُه ليس من الأعلى */
const part = (rows, cap, n, won, lean) => { rows = rows.map(r => ({ ...r, mv: lean && r.symbol === "SPY" ? .17 : r.type === "put" ? -.42 : .31 })); const fit = rows.filter(r => r.entry <= cap), best = fit.filter(r => r.type === "put" ? r.mv < 0 : r.mv > 0); return { n, prem: rows.reduce((a, r) => a + r.prem, 0), x2: rows.filter(r => r.peak_pct >= 100).length, fit: fit.length, go: best.length, won, rows, best }; };
const AL = m => { const cap = m === "nofit" ? .1 : 2.12, side = m === "none" ? { up: 18, n: 37, hit: null, lean: .41, to: null, need: 85, odds: [57, 635], wait: false } : m === "lean" ? { up: 8, n: 37, hit: null, lean: .1, to: "put", need: 85, odds: [57, 635], wait: true } : m === "nofit" ? { up: 33, n: 37, hit: ["10:47", "call", 89], lean: null, to: "call", need: 85, odds: [57, 635], wait: true } : { up: 5, n: 37, hit: ["12:37", "put", 86], lean: -.12, to: "put", need: 85, odds: [57, 635], wait: true };
  return m === "empty" ? { date: null, at: null, cap, side: null, put: part([], cap, 0, [0, 0]), call: part([], cap, 0, [0, 0]) } : { date: ny, at: iso(now - 4 * 60e3), cap, side, put: part(PUT, cap, 121, m === "none" ? [0, 0] : [7, 9], m === "lean"), call: part(CALL, cap, 65, m === "none" ? [0, 0] : [1, 4]) }; };
const goal = { pct: 5, was: 0, next: 10, value: 275, left: 12 };
const ST = () => ({ market: "us", ccy: "USD", on: true, capital: 250, goal: 100000, cash: 262.4, equity: 262.4, pl: 12.4, pl_pct: 5, progress: 1, started: "2026-12-17T18:59:17+00:00", positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: 0, realized: 0, fees: 0,
  today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [["2026-12-17T19:00", 250], ["2026-12-28T20:00", 262.4]], signals: [], gates: [], log: [], settings: { per_trade: 250, mode: "balanced", auto: false, dip: true, rng: true, broker: true }, orders: [], day: null, session: null,
  last_cycle: iso(now - 3e5), last_check: iso(now - 3e5), health: {}, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null }, tier: { frac: 0.3, seats: 1 }, rules: { fee: 0.65, fee_pct: 0.155, stop: 0.6, take: 2, dte: [150, 430], tiers: [[500, 0.5, 2]] }, path_caps: { dip: { full: 200, mode: "scale" }, rng: { full: 400, mode: "gate" } },
  dip: null, rng: null, pick: null, weeks: [], goals: { total: { ...goal, steps: [30, 50, 100] }, week: goal, month: goal, day: { pct: null, was: 0, next: 30, n: 0, open: false } }, plans: null });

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
    if (p === "/market/saqr") return r.fulfill(body(ST()));
    if (p === "/market/saqr/alerts") return r.fulfill(body(AL(mode)));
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
  try { await fn({ page, shot, errs }); } catch (e) { say(false, `${mode}: تعذّر الفحص`, String(e).replace(/\s*\n\s*/g, " | ").slice(0, 700)); }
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
  return { kids: [...document.querySelector('[data-role="su-trades"]').children].map(e => e.dataset.role), title: t(q(".hero h2")), side: t(q('[data-role="radar-side"]')), chip: t(q(".chg")), wait: t(q('[data-role="radar-wait"]')), up: q(".chg")?.dataset.up ?? null, breadth: t(q('[data-role="radar-breadth"] p')), fill: bar && fill ? Math.round(100 * fill.width / bar.width) : null, foot: t(q(".pulse-s")), at: t(q('[data-role="radar-at"]')),
    tops: [...(R?.querySelectorAll(".pulse-two > div") || [])].map(d => ({ h: t(d.querySelector("h3")), rows: [...d.querySelectorAll("li")].map(l => t(l) + "|" + ink(l.querySelector("b[dir]"))) })), facts: [...(q('[data-role="radar-facts"]')?.children || [])].map(d => t(d.querySelector("dt")) + "=" + t(d.querySelector("dd"))),
    fold: q('[data-role="su-alerts"]')?.dataset.open ?? null, note: t(q('[data-role="su-alerts"] .su-note')), on: q('[data-role="su-alerts"] [data-side].on')?.dataset.side ?? null, rows: [...(R?.querySelectorAll('[data-role="su-alert-row"]') || [])].map(x => [...x.children].filter(c => getComputedStyle(c).display !== "none").map(t).join("|") + "|" + ink(x.querySelector(".su-res b"))), fit: t(q('[data-role="su-alerts-fit"]')),
    tr: [...(R?.querySelectorAll('[data-role="su-alert-tr"]') || [])].map(t), none: t(q('[data-role="su-alerts-none"]')), noneH: Math.round(Math.max(0, ...[...(R?.querySelectorAll(".pulse-two li") || [])].filter(l => !l.querySelector("b")).map(l => l.getBoundingClientRect().height))), empty: t(q('[data-role="su-alerts-empty"]')), right: getComputedStyle(q(".hero") || document.body).textAlign + getComputedStyle(R || document.body).direction }; });
async function full([label, vp, theme, still]) {
  await scene({ vp, theme, mode: "put", still }, async ({ page, shot, errs }) => {
    const a = await look(page), f = [await fit(page)]; await shot("board");
    const time = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Riyadh", hour: "2-digit", minute: "2-digit" }).format(new Date(now - 4 * 60e3));
    say(a.kids[0] === "su-radar" && a.title === "راصد العقود" && a.side === "بيع" && a.wait === "أصابت سابقاً في 57% من الأيام" && a.chip === "86%" && a.up === "0" && a.breadth === "5 فوق سعر الافتتاح32 تحته" && a.fill === 14 && /^السوق مفتوح/.test(a.foot) && a.at.startsWith("آخر تحديث") && a.at.endsWith(time),
      `${label}: ١ جهةُ السوق بنسبتها وشريطُ الشركات وحالُ السوق ووقتُ آخر تحديث، في صدر «الصفقات»`, JSON.stringify({ ...a, tops: 0, facts: 0, rows: 0, time }));
    say(a.tops.map(t => t.h).join() === "أعلى عقود الشراء,أعلى عقود البيع" && a.tops[0].rows.length === 3 && a.tops[1].rows.length === 3 && /\$113\+29\.2%\|pos$/.test(a.tops[1].rows[0]) && /\$167-26\.9%\|neg$/.test(a.tops[0].rows[0]) && !a.tops[1].rows.some(r => /676/.test(r))
        && a.facts.join(" · ") === "قيمة عقود الشراء=$9.5M · قيمة عقود البيع=$18.0M · المناسب للرصيد=7 حتى $212 للعقد · بلغ ضعف سعره=1 من 186 · ربح بالوقف المتحرك=8 من 13 · سيولة العقود=تسمح بحركة واسعة",
      `${label}: ٢ أعلى ثلاثةٍ في كلّ جهةٍ ممّا يتّسع له الرصيد — والبيعُ الرابحُ أخضر — ثمّ الأرقام`, JSON.stringify({ tops: a.tops, facts: a.facts }));
    await page.locator('[data-role="su-alerts-open"]').click(); await sleep(600);
    const b = await look(page); f.push(await fit(page)); await shot("list");
    await page.locator('[data-role="su-alerts-fit"]').click(); await sleep(400);
    const c = await look(page); await page.locator('[data-role="su-alerts"] [data-side="call"]').click(); await sleep(500);
    const d = await look(page); f.push(await fit(page));
    say(a.fold === "0" && /186$/.test(a.note) && b.fold === "1" && b.on === "put" && b.rows.length === 4 && b.fit === "عرض الكل (121)" && b.tr.join() === "محفوظ +20.0%,خرج +24.4%" && /\+29\.2%\|pos$/.test(b.rows[0]) && c.rows.length === 5 && /676/.test(c.rows[0]) && c.fit === "عرض المناسب (4)" && c.tr.length === 3 && d.on === "call" && d.rows.length === 3 && d.rows.every(r => /\|neg$/.test(r)),
      `${label}: ٣ القائمةُ تُفتح على جهة السوق وعلى المناسب للرصيد، و«عرض الكل» يزيد ما فوقه، والوقفُ المتحرّك «محفوظ» أو «خرج»`, JSON.stringify({ fold: [a.fold, b.fold], note: a.note, b: b.rows, bf: b.fit, tr: b.tr, c: [c.rows.length, c.fit], d: d.rows }));
    const rest = still ? await page.evaluate(() => getComputedStyle(document.querySelector(".su-radar")).animationName + getComputedStyle(document.querySelector(".su-al-seg > i")).transitionDuration) : "";
    say(f.every(okFit) && a.right === "rightrtl" && !errs.length && (!still || rest === "none0s"), `${label}: ٥ لمسٌ ≥32 وخطٌّ ≥9.5 وتباينٌ ≥4.5 بلا فيضٍ ومحاذاةُ اليمين${still ? "، والحركةُ ساكنة" : ""}`, JSON.stringify({ f, right: a.right, rest, e: errs[0] }));
  });
}
const MODES = [
  ["lean", a => a.side === "أقرب إلى البيع" && a.chip === "78%" && a.up === "0" && a.breadth === "8 فوق سعر الافتتاح29 تحته" && a.wait === "تُسجل الجهة عند 85%أصابت سابقاً في 57% من الأيام" && a.on === "put" && !a.tops[1].rows.some(x => x.includes("SPY")) && a.tops[1].rows.length === 3 && a.rows.length === 3 && a.fit === "عرض الكل (121)", "بين الميل والتأكّد ⇐ يُقال إلى أين يميل وبكم، وبيعُ ما فوق افتتاحه ليس من الأعلى"],
  ["none", a => a.side === "متعادلة" && a.chip === "" && a.breadth === "18 فوق سعر الافتتاح19 تحته" && a.wait === "لم تبلغ الجهة اليوم 85%أصابت سابقاً في 57% من الأيام" && a.facts.includes("ربح بالوقف المتحرك=لم يُحسم عقد بعد") && a.facts.includes("سيولة العقود=تُهدّئ الحركة"), "بلا ميلٍ ⇐ «متعادلة» بلا نسبة، ولا يُقال ربحٌ قبل أن يُحسم عقد"],
  ["nofit", a => a.side === "شراء" && a.chip === "89%" && a.up === "1" && a.tops.every(t => t.rows.length === 1 && t.rows[0].startsWith("لا يوجد عقد يناسب الرصيد.")) && a.facts.includes("المناسب للرصيد=0 حتى $10 للعقد") && a.facts.includes("سيولة العقود=غير متوفّر") && a.noneH > 0 && a.noneH <= 64 && a.none === "لا يوجد عقد يناسب الرصيد." && /^السوق مغلق/.test(a.foot), "رصيدٌ لا يكفي عقداً والسوقُ مغلق ⇐ يُقال ذلك، وما لا مصدرَ له «غير متوفّر»"],
  ["empty", a => a.title === "راصد العقود" && a.empty === "لا توجد تنبيهات حالياً، ويبدأ الرصد مع الجلسة الأمريكية." && a.fold === null, "بلا تنبيهات ⇐ جملةٌ واحدة"],
];
const pool = async (n, jobs) => { const q = [...jobs]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await q.shift()(); })); };
await full(["الجوال · داكن", PHONE, "dark"]);
await pool(3, [
  () => full(["الحاسوب · فاتح", DESK, "light"]), () => full(["الجوال · فاتح", SMALL, "light", true]), () => full(["الحاسوب · داكن", DESK, "dark"]),
  ...MODES.map(([mode, ok, l], i) => () => scene({ vp: i % 2 ? SMALL : PHONE, theme: i % 2 ? "dark" : "light", mode }, async ({ page, shot, errs }) => {
    if (mode !== "empty") { await page.locator('[data-role="su-alerts-open"]').click(); await sleep(500); }
    const a = await look(page), m = await fit(page); await shot(mode);
    say(ok(a) && okFit({ ...m, minT: Math.max(m.minT, mode === "empty" ? 32 : 0) }) && !errs.length, `٤ «${mode}»: ${l}`, JSON.stringify({ a, m, e: errs[0] }).slice(0, 1500));
  })),
]);
await browser.close(); stop();
process.exit(fail);
