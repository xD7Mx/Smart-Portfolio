// ─────────────────────────────────────────────────────────────────────────
// D1212 — المالك 2026-12-29 على صورةٍ من جوّاله: «الإشارةُ الصفراء ضع مسافةً آمنة · الصفُّ الذي تحت اليد — حالةُ السوق وسعرُ الشركة
//  ونسبتُها — خلّيها على اليمين · وخلّي حركةَ السعر هي الافتراضيَّ في العرض». صفحةُ الشركة في متصفّحٍ حقيقيّ، المظهران والجوالُ والحاسوب:
//  ١ شارةُ الربح لا تلاصق جملتَها ولا الرقمَ فوقها ولا الأرقامَ تحتها  ٢ تُفتح على «حركة السعر» ولو حفظ الجهازُ اختياراً قديماً، ولكلّ شركة
//  ٣ رأسُ الرسم: الحالُ فالسعرُ فالتغيّرُ من اليمين، واللقطةُ وملءُ الشاشة في السطر نفسِه يساراً، والأدواتُ سطرٌ واحدٌ تحته  ٤ لا فيضَ ولا خطأ
//    node scripts/audit/co_head_d1212.mjs        (‏SHOTS=dir للصور)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = 5427, SHOTS = process.env.SHOTS;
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
const CO = (id, symbol, name_ar, px, avg, n) => ({ id, company_id: id, symbol, company: { id, symbol, name_ar, name: symbol, sector: "المواد", status: "ACTIVE" },
  total_shares: n, quantity: n, last_price: px, current_value: px * n, market_value: px * n, average_cost: avg, invested_amount: avg * n, unrealized_pl: (px - avg) * n, unrealized_pct: (px / avg - 1) * 100 });
const HOLD = [CO(17, "1001", "شركةٌ للفحص", 40, 50, 100), CO(18, "1002", "شركةٌ ثانية", 30, 25, 100)];
const BARS = Array.from({ length: 150 }, (_, i) => { const c = 42 + Math.sin(i / 9) * 4, o = 42 + Math.sin((i - 1) / 9) * 4;
  return { date: new Date(Date.UTC(2026, 6, 1) + i * 864e5).toISOString().slice(0, 10), open: o, high: Math.max(o, c) + .6, low: Math.min(o, c) - .6, close: c, volume: 1e6 }; });
const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox"] });

const run = async (label, vp, theme) => {
  const desk = vp.width >= 768, ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: SHOTS ? 2 : 1, isMobile: !desk, hasTouch: !desk }), page = await ctx.newPage(), errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e).split("\n")[0]));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_stock_view", "chart"); } catch { /* */ } });
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, ""), id = +(p.match(/^\/(?:holdings|companies)\/(\d+)$/)?.[1] || 0), h = HOLD.find(x => x.id === id);
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(BARS));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: "1001.SR", price: 40, change: -.2, change_pct: -.5, prev_close: 40.2, time: new Date().toISOString(), delayed: 0, source: "تداول",
      session: { market: "sa", state: "closed", label: "السوق مغلق", detail: "يفتح الأحد", next: null } }));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    if (h) return r.fulfill(body(p.startsWith("/holdings") ? h : h.company));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/portfolio/17`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForSelector('[data-role="co-hero"] .chg', { timeout: 20000 }).catch(() => {});
  const paint = () => page.evaluate(t => { const c = document.documentElement.classList; c.toggle("light", t === "light"); c.toggle("dark", t === "dark"); }, theme);
  await paint();
  await sleep(1200);
  const a = await page.evaluate(() => {
    const h = document.querySelector('[data-role="co-hero"]'), b = h?.querySelector(".chg"), t = b && [...b.parentNode.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
    if (!t) return null;
    const g = document.createRange(); g.selectNodeContents(t);
    const B = b.getBoundingClientRect(), T = g.getBoundingClientRect(), N = h.querySelector(".hero-n").getBoundingClientRect(), S = h.querySelector("dt").getBoundingClientRect(), H = h.getBoundingClientRect();
    return { side: B.left - T.right, up: B.top - N.bottom, down: S.top - B.bottom, right: H.right - B.right, num: H.right - N.right, line: Math.abs((B.top + B.bottom) / 2 - (T.top + T.bottom) / 2), text: t.textContent.trim() };
  });
  say(!!a && a.side >= 8 && a.up >= 6 && a.down >= 16 && a.line <= 3 && Math.abs(a.right - a.num) <= 1.5, `${label}: ١ مسافةٌ آمنةٌ حول شارة الربح — عن جملتها وعمّا فوقها وتحتها`,
      a ? `جملتُها ${a.side.toFixed(1)} · فوقها ${a.up.toFixed(1)} · تحتها ${a.down.toFixed(1)}` : "لم تُرسم");
  const view = () => page.evaluate(() => { const on = [...document.querySelectorAll(".seg-o .seg-btn")].find(b => b.getAttribute("aria-pressed") === "true"); return { on: on?.textContent.trim(), chart: !!document.querySelector('[data-role="stock-chart"]') }; });
  const v1 = await view();
  if (SHOTS) await page.screenshot({ path: join(SHOTS, `co-hero-${vp.width}-${theme}.png`) });
  await page.getByRole("button", { name: "الرسم البياني", exact: true }).first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForSelector('[data-role="stock-chart"] [data-role="lq-price"]', { timeout: 15000 }).catch(() => {});
  await page.locator('[data-role="stock-chart"]').first().scrollIntoViewIfNeeded().catch(() => {});
  await sleep(1300);
  const c = await page.evaluate(() => {
    const card = document.querySelector('[data-role="stock-chart"]'), top = card?.querySelector('[data-role="pc-top"]'), q = s => top?.querySelector(s)?.getBoundingClientRect();
    const st = q('[data-role="lq-session"]'), px = q('[data-role="lq-price"]'), ch = q('[data-role="lq-change"]'), full = q('[data-role="pc-full"]'), cam = q('[aria-label="لقطةٌ للرسم"]');
    if (!st || !px || !ch || !full || !cam) return null;
    const T = top.getBoundingClientRect(), mid = r => (r.top + r.bottom) / 2, ctl = [...top.querySelectorAll(":scope > .pc-group button, :scope > .pc-btn, :scope > .pc-menu-wrap > button")].filter(e => e.offsetParent).map(e => e.getBoundingClientRect());
    const rows = []; for (const r of ctl) if (!rows.some(m => Math.abs(m - mid(r)) < 10)) rows.push(mid(r));
    return { right: T.right - st.right, order: st.left >= px.right - 1 && px.left >= ch.right - 1, same: Math.max(...[px, ch, full, cam].map(r => Math.abs(mid(r) - mid(st)))), full: full.left - T.left, cam: cam.left - full.right,
      tools: ctl.filter(r => Math.abs(mid(r) - mid(st)) > 10).length, rows: rows.length, h: T.height, over: document.documentElement.scrollWidth - innerWidth, small: Math.min(...ctl.map(r => Math.min(r.width, r.height))) };
  });
  say(v1.on === "حركة السعر" && !v1.chart, `${label}: ٢ تُفتح على «حركة السعر» ولو كان في الجهاز اختيارٌ قديم`, `المعروض: ${v1.on || "—"}`);
  say(!!c && c.right <= 18 && c.order && c.same <= 8, `${label}: ٣ حالةُ السوق فالسعرُ فالتغيّرُ من اليمين في سطرٍ واحد`, c ? `بُعدُها عن اليمين ${c.right.toFixed(0)}` : "لم تُرسم");
  say(!!c && c.full >= 0 && c.full <= 14 && c.cam >= 0 && c.rows === (desk ? 1 : 2) && c.small >= 32 && (desk || c.tools >= 7), `${label}: ٣ب اللقطةُ وملءُ الشاشة في طرف السطر نفسِه، والأدواتُ كلُّها ${desk ? "معه" : "سطرٌ واحدٌ تحته"}`,
      c ? `أسطر ${c.rows} · ارتفاع ${c.h.toFixed(0)} · ملءُ الشاشة عن اليسار ${c.full.toFixed(0)}` : "لم تُرسم");
  if (SHOTS) await page.screenshot({ path: join(SHOTS, `co-chart-${vp.width}-${theme}.png`) });
  await page.evaluate(() => { history.pushState({}, "", "/portfolio/18"); window.dispatchEvent(new PopStateEvent("popstate")); });
  await page.waitForFunction(() => /1002/.test(document.body.innerText), null, { timeout: 10000 }).catch(() => {});
  await sleep(900);
  const v2 = await view();
  say(v2.on === "حركة السعر" && !v2.chart, `${label}: ٢ب والشركةُ التاليةُ كذلك وإن عُرض الرسمُ في التي قبلها`, `المعروض: ${v2.on || "—"}`);
  say(!!c && c.over <= 0 && errs.length === 0, `${label}: ٤ لا فيضَ ولا خطأ`, errs[0] || "");
  await ctx.close();
};
await Promise.all([run("الجوال · داكن", { width: 440, height: 956 }, "dark"), run("الجوال الأضيق · فاتح", { width: 375, height: 812 }, "light"), run("سطح المكتب · داكن", { width: 1366, height: 900 }, "dark")]);
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
