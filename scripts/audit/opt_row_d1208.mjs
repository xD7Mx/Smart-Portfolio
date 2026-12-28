// ─────────────────────────────────────────────────────────────────────────
// D1208 — المالك 2026-12-28: «في الرسم البيانيّ عند اختيار العقد زرُّ التكبير يخرج خارج الصفّ فتتوسّع الصفحة يميناً ويساراً».
//  اسمُ العقد أطولُ من رمز الشركة ومعه سعرُه ونسبتُه، والصفُّ كان سطراً واحداً لا ينزل — فيخرج آخرُ أزراره من الشاشة (قِيس على ‎360‎: ‎−17px‎ بلا سعر).
//  ١ العقدُ — لشركةٍ ولمؤشّر — على ‎390‎ و‎360‎ وفي التكبير: لا زرَّ خارج الصفّ ولا الشاشة، ولا تتّسع الصفحة، والاسمُ كاملٌ لا مقصوص
//  ٢ والسهمُ ولو بسعرٍ من ستّ خاناتٍ لا يفيض — والسعوديُّ يبقى سطراً واحداً على ‎390‎؛ وما ضاق فسطران مرتّبان لا أيقونةَ وحيدةً نازلة
//  ٣ والحاسوبُ واللوحيُّ: الأيقوناتُ كلُّها على سطرٍ واحد (كان «تكبير» ينزل وحده تحت الصفّ)
//    node scripts/audit/opt_row_d1208.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5426;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const SHOTS = process.env.SHOTS;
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
const SES = { market: "sa", state: "open", label: "السوق مفتوح", detail: "", next: null };
const bars = (n = 160, base = 90) => Array.from({ length: n }, (_, i) => {
  const day = new Date(Date.UTC(2026, 3, 1) + i * 864e5).toISOString().slice(0, 10);
  const c = base + i * 0.08 + Math.sin(i / 2) * 1.2, o = base + (i - 1) * 0.08 + Math.sin((i - 1) / 2) * 1.2;
  return { date: day, open: o, high: Math.max(o, c) + 0.6, low: Math.min(o, c) - 0.6, close: c, volume: 1e6 };
});
const C1 = "NVDA270115C00140000", C2 = "SPXW270104P07390000", PX = { [C1]: [12.35, -18.42], [C2]: [128.5, 214.06], GOOGL: [1234.56, -10.25], AAPL: [251.4, -1.85], "1120.SR": [96.5, 0.62] };
const browser = await chromium.launch({ executablePath: CHROME });
const one = async ([sym, w, wide, theme]) => {
  const tag = `${sym} · ${w}${wide ? " · مكبَّر" : ""}`, ctx = await browser.newContext({ viewport: { width: w, height: w < 500 ? 780 : 900 }, deviceScaleFactor: SHOTS ? 2 : 1, colorScheme: theme, hasTouch: w < 500, isMobile: w < 500 });
  const page = await ctx.newPage(), errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 160)));
  await page.addInitScript(([s, th]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", s); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1");
    localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 })); localStorage.removeItem("sp_room_panes"); localStorage.removeItem("sp_room_bare"); } catch { /* */ } }, [sym, theme]);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) { const s = decodeURIComponent(p.split("/").pop()), q = PX[s] || [100, .6]; return r.fulfill(body({ symbol: s, price: q[0], change: q[0] * q[1] / 100, change_pct: q[1], time: new Date().toISOString(), delayed: 15, source: "", session: SES, ext: null })); }
    if (p === "/market/sessions") return r.fulfill(body({ sa: SES, us: { ...SES, market: "us" } }));
    if (p === "/market/econ-events") return r.fulfill(body({ read_ok: true, market: "us", company: [], events: [1, 2, 3].map(i => ({ id: "e" + i, title: "CPI", ar: "تضخّم", impact: "High", impact_ar: "مرتفع", at: "2026-12-28T13:30:00Z", riyadh: "2026-12-28 16:30", day: "اليوم", past: false })) }));
    if (p === "/holdings") return r.fulfill(body(["1120", "2222"].map((symbol, i) => ({ company: { symbol, name_ar: ["مصرف الراجحي", "أرامكو السعودية"][i] }, last_price: 90, change_pct: .4 }))));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="troom-mhead"] [data-role="lq-price"]').first().waitFor({ timeout: 20000 }).catch(() => {}); await sleep(900);
  if (wide) { await page.locator('[data-role="troom-wide"]').first().click().catch(() => {}); await sleep(900); }
  const m = await page.evaluate(() => {
    const R = e => e.getBoundingClientRect(), vis = e => { const r = R(e); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== "hidden"; };
    const h = document.querySelector('[data-role="troom-mhead"]'), hr = R(h), seen = [...h.querySelectorAll("button, .swh-pill, .troom-colink, .troom-code, .troom-osub, .lq")].filter(vis);
    const box = document.querySelector(".troom-wide") ? { left: 0, right: innerWidth } : hr;
    const cut = [...h.querySelectorAll(".swh-pill-code, .troom-code")].filter(vis).filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== "inline").map(e => e.textContent);
    const by = {}; for (const e of seen.filter(e => e.tagName === "BUTTON" && !e.closest(".lq, .swh-dock, .troom-colink"))) { const k = Math.round((R(e).top + R(e).bottom) / 2 / 12); by[k] = (by[k] || 0) + 1; } const rows = Object.values(by);
    return { vw: innerWidth, doc: Math.max(document.documentElement.scrollWidth, document.querySelector(".app-main")?.scrollWidth || 0, document.body.scrollWidth), out: seen.filter(e => R(e).left < Math.max(0, box.left) - 1 || R(e).right > Math.min(innerWidth, box.right) + 1).map(e => `${String(e.className).split(" ").slice(-1)[0]} ${Math.round(R(e).left)}→${Math.round(R(e).right)}`),
      cut, h: Math.round(hr.height), rows, wide: !!h.querySelector('[data-role="troom-wide"]') || !!document.querySelector('[data-role="troom-float"], .troom-one'), px: h.querySelector('[data-role="lq-price"]')?.textContent || "" };
  });
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/d1208-${sym.replace(/\W/g, "")}-${w}${wide ? "-wide" : ""}-${theme}.png` });
  say(m.doc <= m.vw && !m.out.length && !m.cut.length && !errs.length && m.wide, `${tag}: كلُّ ما في الصفّ داخله، والصفحةُ بعرض الشاشة`, JSON.stringify({ ...m, errs }));
  const lone = m.rows.length > 1 && m.rows[m.rows.length - 1] < 3;
  if (w < 768 && !wide) say(m.rows.length <= 2 && !lone, `${tag}: سطرٌ واحدٌ أو سطران مرتّبان — لا أيقونةَ وحيدةً نازلة`, JSON.stringify(m.rows));
  else if (w < 768) say(m.rows.length === 1, `${tag}: والأيقوناتُ سطرٌ واحدٌ تحت كبسولة الرمز`, JSON.stringify(m.rows));
  else say(m.rows.length === 1, `${tag}: الأيقوناتُ كلُّها على سطرٍ واحد`, JSON.stringify(m.rows));
  if (sym === "1120.SR" && w === 390) say(m.h <= 56, `${tag}: والسعوديُّ سطرٌ واحدٌ كما كان`, String(m.h));
  await ctx.close();
};
const CASES = [[C1, 390, 0, "light"], [C1, 360, 0, "dark"], [C2, 390, 0, "dark"], [C2, 360, 0, "light"], [C1, 390, 1, "dark"], [C2, 360, 1, "light"], ["GOOGL", 390, 0, "light"], ["GOOGL", 360, 0, "dark"], ["1120.SR", 390, 0, "light"], ["1120.SR", 375, 0, "light"], ["1120.SR", 360, 0, "dark"], ["AAPL", 390, 0, "dark"], [C2, 1366, 0, "light"], [C2, 820, 0, "dark"]];
await one(CASES[0]);
for (let i = 1; i < CASES.length; i += 3) await Promise.all(CASES.slice(i, i + 3).map(one));
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
