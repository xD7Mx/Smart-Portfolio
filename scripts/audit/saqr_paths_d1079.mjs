// ─────────────────────────────────────────────────────────────────────────
// D1079 (المالك 2026-12-17): «اجعل المساراتِ بقائمةٍ قابلةٍ للطيّ ومطويّةٍ بشكلٍ تلقائيّ حتى تكون الواجهةُ أكثرَ مساحةً وتركيزاً»
// و«ضع أفضلَ سعرٍ ابتدائيٍّ لكلّ مسار… هجينة: البدايةُ من مبلغٍ صغيرٍ حتى السعر المناسب».
//   ١ المساراتُ مطويّةٌ كلُّها عند الفتح — سطرٌ لكلٍّ باسمه وحاله وحالِ رأس ماله وزرِّه، والتفاصيلُ مخفيّة
//   ٢ مبلغُ البداية داخلَ المسار لا في سطره (‏D1259، المالك 2026-12-30: «اجعلها في داخل القائمة المنسدلة وليس بالخارج يسبب زحمة»)
//   ٣ النقرُ يفتح المسارَ بانسيابٍ ويطوي ما سواه، والزرُّ يفعّل دون أن يفتح
//   ٤ تفضيلُ تقليل الحركة يُلغي الانتقال · ٥ لمسٌ ≥32 وخطٌّ ≥9.5 بلا فيض · ٦ السعوديّ: القمّةُ تكتمل عند 10,000 · ٧ لا خطأ — في المظهرين
//    SHOTS=dir node scripts/audit/saqr_paths_d1079.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5379;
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
const CAPS = { us: { dip: { full: 200, mode: "scale" }, rng: { full: 400, mode: "gate" }, gap: { full: 800, mode: "scale" }, vol: { full: 1000, mode: "gate" }, trend: { full: 6000, mode: "gate" } },
  sa: { hi52: { full: 10000, mode: "scale" } } };
const ST = (m, set) => ({ market: m, ccy: m === "sa" ? "SAR" : "USD", on: true, capital: m === "sa" ? 1000 : 900, goal: 10000, cash: m === "sa" ? 1000 : 900, equity: m === "sa" ? 1000 : 900,
  pl: 0, pl_pct: 0, progress: 9, started: iso(now - 9e8), positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: null, realized: 0, fees: 0,
  today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: 0 }, equity_curve: [], signals: [], log: [], gates: [],
  settings: m === "sa" ? { hi52: true } : { per_trade: 1500, auto: false, mode: "balanced", ...set }, orders: [], day: { pl: 0, target: 100, progress: 0 }, session: SES[m],
  health: { news: true, events: true }, broker: { linked: false, name: "IBKR" }, runs: [], running: { on: false, msg: "", at: null }, tier: { frac: 0.25, seats: 4 },
  rules: { fee: 0.65, fee_pct: 0.155, tiers: [[10000, 0.25, 4], [50000, 0.2, 5], [null, 0.1, 8]] }, path_caps: CAPS[m] });

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"], ["الجوال · فاتح", { width: 360, height: 780 }, "light"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  const errs = [], posts = [];
  let set = { dip: true, rng: true, trend: true, fwd: true, gap: true, vol: false };
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_tab", "rules"); localStorage.setItem("sp_saqr_market", "us"); } catch { /* */ } });
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/market/saqr/settings") { const b = JSON.parse(r.request().postData() || "{}"); posts.push(b); set = { ...set, ...b }; return r.fulfill(body(ST("us", set))); }
    if (p === "/market/saqr") return r.fulfill(body(ST(u.searchParams.get("market") === "sa" ? "sa" : "us", set)));
    if (p === "/market/sessions") return r.fulfill(body(SES));
    return r.fulfill(body(null));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2200); await paint(); await page.waitForTimeout(300);
  await page.locator('[data-role="sq-nav-main"] [data-view="rules"]').click().catch(() => {}); await page.waitForTimeout(700);
  const rows = () => page.evaluate(() => [...document.querySelectorAll('[data-role="sqx-path"]')].map(a => {
    const b = a.querySelector('[data-role="sqx-body"]'), r = b.getBoundingClientRect(), cap = a.querySelector('[data-role="sqx-cap"]');
    return { k: a.getAttribute("data-path"), open: a.getAttribute("data-open"), exp: a.querySelector('[data-role="sqx-open"]').getAttribute("aria-expanded"),
      h: Math.round(r.height), vis: getComputedStyle(b).visibility, cap: cap ? cap.textContent.replace(/\s+/g, " ").trim() : "", full: cap?.getAttribute("data-full") || "",
      row: a.querySelector('[data-role="sqx-cap-row"]')?.textContent.replace(/\s+/g, " ").trim() || "" };
  }));
  const a = await rows();
  say(a.map(x => x.k).join() === "fwd,dip,rng,gap,trend,vol" /* ‏D1232: المضاربةُ اليومية أوّلاً */ && a.every(x => x.open === "0" && x.exp === "false" && x.h <= 1 && x.vis === "hidden"),
    `${label}: ١ المساراتُ مطويّةٌ عند الفتح — تفاصيلُها مخفيّة`, JSON.stringify(a.map(x => [x.k, x.open, x.h, x.vis])));
  /* ‏D1098: الارتدادُ أوّلاً ثمّ المفعَّل، والموقوفُ آخراً تحت عنوانه — وتفاصيلُ الارتداد كما قيست */
  /* ‏D1104: العاملةُ في «الإعدادات»، والموقوفةُ داخل «خيارات إضافية» المطويّة */
  const order = () => page.evaluate(() => [...document.querySelectorAll('[data-role="sqx"]')].map(b => (b.closest('[data-role="su-extra"]') ? "extra:" : "") + [...b.children].map(x => x.getAttribute("data-path") || x.getAttribute("data-role")).join()).join(" | "));
  const o1 = await order();
  await page.locator('[data-role="sqx-path"][data-path="dip"] [data-role="sqx-open"]').click(); await page.waitForTimeout(600);
  const dip = await page.evaluate(() => { const r = document.querySelector('[data-role="sqx-path"][data-path="dip"]'); return { h: Math.round(r.querySelector('[data-role="sqx-body"]').getBoundingClientRect().height), txt: r.textContent.replace(/\s+/g, " ") }; });
  if (SHOTS) await page.locator('[data-role="sqx"]').screenshot({ path: `${SHOTS}/d1098-dip-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sqx-path"][data-path="dip"] [data-role="sqx-open"]').click(); await page.waitForTimeout(600);
  say(o1 === "fwd,dip,rng,gap,trend | extra:vol" && dip.h > 60 && /سعر الإغلاق/.test(dip.txt) && /TQQQ/.test(dip.txt) && /200\$/.test(dip.txt) && /حتى كامل النقد/.test(dip.txt) && !/@@/.test(dip.txt),
    `${label}: ٨ ‏D1232 المضاربةُ اليومية أوّلاً، ثمّ ما فُعِّل بقاعدته وقياسه (‏D1098)، والموقوفُ داخل «خيارات إضافية»`, JSON.stringify({ o1, h: dip.h }));
  const cap = Object.fromEntries(a.map(x => [x.k, x.cap + "|" + x.full]));
  const need = Object.fromEntries(a.map(x => [x.k, x.row]));
  say(Object.values(cap).every(x => x === "|") && need.fwd === "" && /1,000/.test(need.vol) && /ولا يدخل دونه/.test(need.vol) && /6,000/.test(need.trend),
    `${label}: ٢ ‏D1259 لا مبلغَ في سطر المسار، ومبلغُ البداية داخلَه: الزخمُ 1,000$ والاتّجاهُ 6,000$، والمضاربةُ اليومية لا تنتظر مبلغاً`, JSON.stringify({ cap, need }));
  if (SHOTS) await page.locator('[data-role="sqx"]').screenshot({ path: `${SHOTS}/d1079-closed-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="sqx-path"][data-path="fwd"] [data-role="sqx-open"]').click(); await page.waitForTimeout(600);
  const b = await rows();
  await page.locator('[data-role="sqx-path"][data-path="gap"] [data-role="sqx-open"]').click(); await page.waitForTimeout(600);
  const c = await rows();
  if (SHOTS) await page.locator('[data-role="sqx"]').screenshot({ path: `${SHOTS}/d1079-open-${vp.width}-${theme}.png` }).catch(() => {});
  await page.locator('[data-role="su-extra-open"]').click().catch(() => {}); await page.waitForTimeout(600);
  await page.locator('[data-role="sqx-path"][data-path="vol"] [data-role="sqx-toggle"] [role="switch"]').click().catch(() => {}); await page.waitForTimeout(500);
  const o2 = await order();
  const d = await rows();
  const bf = b.find(x => x.k === "fwd"), cg = c.find(x => x.k === "gap"), cf = c.find(x => x.k === "fwd"), dv = d.find(x => x.k === "vol");
  say(bf.open === "1" && bf.exp === "true" && bf.h > 60 && bf.vis === "visible" && bf.row === "" && /\$?800\$?/.test(cg.row) && /مخفَّف/.test(cg.row)
      && cg.open === "1" && cf.open === "0" && cf.h <= 1 && posts.some(x => x.vol === true) && dv.open === "0" && o2 === "fwd,dip,rng,gap,vol,trend | extra:",
    `${label}: ٣ النقرُ يفتح المضاربةَ اليومية (بلا رأس مالٍ تنتظره) ثمّ الفجوةُ (ورأسُ مالها 800$ ودونه مخفَّف) تطويها، ومفتاحُ الزخم يفعّل دون أن يفتح وينتقل إلى العاملة`, JSON.stringify({ o2, bf, cg: [cg.open, cg.h], cf: [cf.open, cf.h], dv: dv.open, posts }));
  const m = await page.evaluate(() => {
    const root = document.querySelector('[data-role="sqx"]'); const W = document.documentElement.clientWidth;
    let minT = 99, minF = 99, over = 0;
    root.querySelectorAll("button").forEach(x => { const r = x.getBoundingClientRect(); if (r.width && r.height) minT = Math.min(minT, r.height, r.width); });
    root.querySelectorAll("*").forEach(e => { const r = e.getBoundingClientRect(); if (!r.width) return; over = Math.max(over, r.right - W, -r.left);
      if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); });
    const align = getComputedStyle(root.querySelector('[data-role="sqx-open"]')).textAlign;
    return { minT: Math.round(minT), minF, over: Math.round(over), docOver: document.documentElement.scrollWidth - W, align };
  });
  say(m.minT >= 32 && m.minF >= 9.5 && m.over <= 1 && m.docOver <= 1 && m.align === "right", `${label}: ٥ لمسٌ ≥32 وخطٌّ ≥9.5 بلا فيض ومحاذاةٌ يمنى`, JSON.stringify(m));
  await page.emulateMedia({ reducedMotion: "reduce" });
  const rm = await page.evaluate(() => getComputedStyle(document.querySelector('[data-role="sqx-body"]')).transitionDuration);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  const mo = await page.evaluate(() => getComputedStyle(document.querySelector('[data-role="sqx-body"]')).transitionDuration);
  say(/^0s(, 0s)*$/.test(rm) && /0\.32s/.test(mo), `${label}: ٤ الفتحُ والطيُّ بانسيابٍ، وتفضيلُ تقليل الحركة يُلغيه`, JSON.stringify({ rm, mo }));
  await page.locator('[data-role="sq-market"] [data-market="sa"]').click().catch(() => {}); await page.waitForTimeout(700);
  await page.locator('[data-role="sq-nav-main"] [data-view="rules"]').click().catch(() => {}); await page.waitForTimeout(700);
  const e = await rows();
  say(e.length === 1 && e[0].k === "hi52" && e[0].open === "0" && /يكتمل عند/.test(e[0].cap) && /10,000/.test(e[0].cap) && e[0].full === "0",
    `${label}: ٦ السعوديّ: القمّةُ السنوية مطويّةٌ وتكتمل عند 10,000 ر.س (المحفظةُ 1,000)`, JSON.stringify(e));
  say(errs.length === 0, `${label}: ٧ لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
