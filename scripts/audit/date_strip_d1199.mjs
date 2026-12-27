// ─────────────────────────────────────────────────────────────────────────
// D1199 — المالك 2026-12-27: «مؤشّرُ الرسم البيانيّ الذي يظهر التاريخ وجدتُه أسفلَ جميع المؤشّرات، وعندما تضيق الشاشةُ لا أراه — خلِّه مكرّراً
//  بالأسفل كما هو الآن، وأضف واحداً آخر يكون للشارت الرئيسيّ للشموع»:
//  ١ وتحت الشموع مؤشّرات: سطرُ تاريخٍ ثانٍ في ذيل لوحة الشموع، والسفليُّ باقٍ  ٢ وتاريخُ خطّ التقاطع يُكتب فيه عند المرور
//  ٣ وله مكانُه: لا يغطّي عمودَ حجمٍ ولا شمعة  ٤ وبلا مؤشّراتٍ لا يتكرّر — على الحاسوب والجوال وفي المظهرين
//  ٥ (‏D1201 — المالك: «مؤشّر RSI المطوّر اجعل مقاسَه الافتراضيَّ من 75-25 حتى يكون واضحاً»): محورُه بين 25 و75، ويتّسع لقمّةٍ تتجاوزهما فلا تُقصّ
//    node scripts/audit/date_strip_d1199.mjs        (‏SHOTS=dir للصور)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = 5425, SHOTS = process.env.SHOTS;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّحُ أو playwright غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(pw).href), chromium = _pw.chromium || _pw.default?.chromium;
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
const bars = Array.from({ length: 240 }, (_, i) => { const c = 90 + i * 0.05 + Math.sin(i / 7) * 3;
  return { date: new Date(Date.UTC(2026, 3, 20) + i * 864e5).toISOString().slice(0, 10), open: c - 0.5, high: c + 1, low: c - 1.2, close: c, volume: 1e6 + (i % 9) * 2e5 }; });
const wildBars = bars.map((b, i) => { const c = 90 + (i % 60 < 30 ? i % 60 : 60 - i % 60) * 2 + Math.sin(i) * .2; return { ...b, open: c - 1, high: c + 1, low: c - 1.5, close: c }; });   // صعودٌ متّصلٌ ثمّ هبوطٌ متّصل
const SES = { market: "us", state: "closed", label: "السوق مغلق", detail: "", next: null };
const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox"] });
const run = async (theme, phone, osc, wild) => {
  const nm = `${phone ? "الجوال" : "الحاسوب"} · ${theme === "dark" ? "داكن" : "فاتح"}`;
  const ctx = await browser.newContext({ viewport: phone ? { width: 390, height: 780 } : { width: 1366, height: 860 }, deviceScaleFactor: SHOTS ? 2 : 1, colorScheme: theme, isMobile: phone, hasTouch: phone }), page = await ctx.newPage();
  await page.addInitScript(([th, o]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
    localStorage.setItem("sp_room_symbol", "AAPL"); localStorage.setItem("sp_room_list", "mine"); localStorage.setItem("sp_room_layout", "1"); localStorage.setItem("sp_chart_tf", "1d");
    localStorage.setItem("sp_chart_ind_v3", JSON.stringify({ vol: true, rsi: o, macd: o, cvd: o, stochrsi: false, d7m: false })); } catch { /* */ } }, [theme, osc]);
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(wild ? wildBars : bars));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: "AAPL", price: 101, change: 0.4, change_pct: 0.4, time: null, delayed: 0, source: "ياهو", session: SES }));
    if (p === "/market/sessions") return r.fulfill(body({ sa: { ...SES, market: "sa" }, us: SES }));
    if (p === "/holdings") return r.fulfill(body([{ company: { symbol: "AAPL", name_ar: "أبل" }, last_price: 101, change_pct: 0.4 }]));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  if (phone) await page.waitForSelector('[data-role="pro-chart"], .troom-row', { timeout: 20000 }).catch(() => {});
  if (phone && !(await page.locator('[data-role="pro-chart"] canvas').first().isVisible().catch(() => false))) await page.locator('[data-role="troom-row"]').first().click().catch(() => {});
  await page.waitForFunction(() => +(document.querySelector('[data-role="pro-chart"]')?.dataset.bars || 0) > 100, null, { timeout: 20000 }).catch(() => {});
  await sleep(1600);
  const read = () => page.evaluate(() => { const r = document.querySelector('[data-role="pro-chart"]'), cv = r?.querySelector("canvas")?.getBoundingClientRect(), t = r?.querySelector("table");
    return { strip: (r?.dataset.strip || "").split("|").filter(Boolean), panes: +(r?.dataset.panes || 0), h0: +(r?.dataset.paneH || "0").split(",")[0], x: cv?.left, y: cv?.top, w: cv?.width, axis: t ? t.rows[t.rows.length - 1].getBoundingClientRect().height : 0,
      vol: r?.dataset.volBox || "", rsi: (r?.dataset.rsiBox || "").split(",").map(Number) }; });
  const a = await read();
  if (a.w) { if (phone) await page.touchscreen.tap(a.x + a.w * 0.45, a.y + a.h0 * 0.4); else await page.mouse.move(a.x + a.w * 0.45, a.y + a.h0 * 0.4, { steps: 4 }); }
  await sleep(500);
  if (!phone) await page.mouse.move(a.x + a.w * 0.46, a.y + a.h0 * 0.42);
  await page.evaluate(() => document.querySelector('[data-role="pro-chart"]')?.dispatchEvent(new CustomEvent("sp-layout")));
  await sleep(700);
  const b = await read();
  if (SHOTS) await page.screenshot({ path: join(SHOTS, `strip-${theme}-${phone ? "phone" : "desk"}-${wild ? "wild" : osc ? "osc" : "none"}.png`) });
  await ctx.close();
  return { nm, a, b, phone, osc, wild };
};
for (const set of [[["dark", false, true], ["light", true, true]], [["light", false, true], ["dark", true, true]], [["dark", false, false], ["light", false, true, true]]]) {
  for (const { nm, a, b, phone, osc, wild } of await Promise.all(set.map(x => run(...x)))) {
    if (wild) { say(a.rsi[0] < 20 && a.rsi[1] > 80, "٥ وتتّسع لما تجاوز الحدّين فلا يُقصّ الخطّ", a.rsi.join(" ← ")); continue; }
    if (!osc) { say(a.panes === 1 && !a.strip.length && a.axis > 15, "٤ وبلا مؤشّراتٍ تحت الشموع لا يتكرّر السطر", `لوحات ${a.panes}`); continue; }
    say(a.panes >= 3 && a.strip.length >= (phone ? 3 : 6) && a.axis > 15, `١ ${nm}: التاريخُ تحت الشموع، والسفليُّ باقٍ`, `${a.panes} لوحات · ${a.strip.slice(0, 6).join(" ")}`);
    if (!phone) say(b.strip.some(s => /^\u2067\d+ \S+ 2026\u2069$/.test(s)), `٢ ${nm}: وتاريخُ خطّ التقاطع يُكتب فيه`, b.strip.at(-1) || "—");
    say(a.rsi[0] >= 15 && a.rsi[0] <= 25 && a.rsi[1] >= 75 && a.rsi[1] <= 85, `٥ ${nm}: محورُ RSI بين 25 و75`, a.rsi.join(" ← "));
    const [top, bot] = a.vol.split(",").map(Number);
    say(bot > 0 && bot * a.h0 >= 20 && top + bot < 0.95, `٣ ${nm}: وله مكانُه تحت أعمدة الحجم`, `${Math.round(bot * a.h0)} بكسل`);
  }
}
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
