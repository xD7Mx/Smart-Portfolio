// ─────────────────────────────────────────────────────────────────────────
// D910 — التدقيق F-31 وF-30: لا شاشةَ بيضاء.
//   ١ ملفُّ صفحةٍ غاب (نسخةٌ أحدث نُشرت والتطبيقُ مفتوح) ⇐ إعادةُ تحميلٍ واحدةٌ تلقائياً ثمّ بطاقةٌ بزرّ «تحديث التطبيق» — لا حلقة،
//      والإطارُ (القائمة) باقٍ، و«تحديث التطبيق» بعد عودة الملفّ يفتح الصفحة
//   ٢ خطأُ رسمٍ في صفحة ⇐ بطاقةٌ في موضعها («تعذّر عرضُ هذه الصفحة») بزرّي «أعد المحاولة» و«تحديث التطبيق» — والإطارُ باقٍ،
//      و«أعد المحاولة» يُعيد رسمَها، والتنقّلُ إلى صفحةٍ أخرى يُصفّر الحاجز
//   ٣ البطاقةُ: تباينٌ ≥ 4.5 وخطٌّ ≥ 9.5 ولمسٌ ≥ 32 بلا فيض، وحركةُ ظهورٍ تسكن مع تقليلها — في المظهرين والجوّال
//   ٤ ‏vite:preloadError (ملفٌّ غاب في البناء المنشور) يُعيد التحميلَ مرّةً بالدالّة نفسِها
//   ٥ ‏F-30 عاملُ الخدمة: لا يُخزَّن ردُّ 5xx قشرةً للتطبيق — ويُقدَّم بدلَه آخرُ قشرةٍ سليمة، والسليمُ وحده يُخزَّن
//    node scripts/audit/error_boundary_d910.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import vm from "node:vm";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };

// ── ٤ و٥ بلا متصفّح ───────────────────────────────────────────────────────
const idx = readFileSync(join(FRONT, "src/index.tsx"), "utf8");
const EBF = join(FRONT, "src/components/common/ErrorBoundary.tsx");
const eb = existsSync(EBF) ? readFileSync(EBF, "utf8") : "";   // قبل ‏D910 لا حاجزَ أصلاً — فيسقط الفحصُ لا الحارس
say(/addEventListener\("vite:preloadError",\s*\(e\)\s*=>\s*\{\s*if \(reloadOnce\(\)\) e\.preventDefault\(\);/.test(idx) && /GAP_MS = 120_000/.test(eb)
    && /sessionStorage\.getItem\(KEY\)/.test(eb),
  "٤ ملفٌّ غاب في البناء المنشور (‏vite:preloadError) يُعيد التحميلَ مرّةً بالدالّة نفسِها — مرّةً كلَّ دقيقتين لا حلقة");

async function swCase(res, shell) {
  const handlers = {}, puts = [];
  const self = { addEventListener: (t, f) => { handlers[t] = f; }, location: { origin: "https://app.example" }, skipWaiting: () => {}, clients: { claim: () => {} } };
  const caches = { open: async () => ({ put: async (k) => { puts.push(k); }, addAll: async () => {} }), match: async () => shell, keys: async () => [] };
  const ctx = { self, caches, fetch: async () => { if (res === "offline") throw new Error("offline"); return res; }, URL, Response: { error: () => ({ status: 0, error: true }) }, console };
  vm.createContext(ctx);
  vm.runInContext(readFileSync(join(FRONT, "public/sw.js"), "utf8"), ctx);
  let out;
  handlers.fetch({ request: { method: "GET", url: "https://app.example/portfolio", mode: "navigate", headers: { get: () => "text/html" } }, respondWith: p => { out = p; } });
  const r = await out;
  await new Promise(r2 => setTimeout(r2, 10));
  return { r, puts };
}
const mk = (status, type = "basic", ct = "text/html; charset=utf-8") => ({ ok: status >= 200 && status < 300, status, type, headers: { get: () => ct }, clone() { return this; } });
const SHELL = { status: 200, shell: true };
const c502 = await swCase(mk(502), SHELL), c200 = await swCase(mk(200), SHELL), c404 = await swCase(mk(404), SHELL), cOff = await swCase("offline", SHELL),
  cJson = await swCase(mk(200, "basic", "application/json"), SHELL), c504none = await swCase(mk(504), undefined);
say(c502.puts.length === 0 && c502.r === SHELL && c200.puts.length === 1 && c200.r.status === 200 && c404.puts.length === 0 && c404.r.status === 404
    && cOff.r === SHELL && cJson.puts.length === 0 && c504none.r.status === 504,
  "٥ ‏F-30 عاملُ الخدمة: ردُّ 5xx لا يُخزَّن قشرةً ويُقدَّم بدلَه آخرُ قشرةٍ سليمة، والسليمُ (‏200 · ‏HTML) وحده يُخزَّن، وبلا شبكةٍ القشرة",
  JSON.stringify({ c502: c502.puts.length, c200: c200.puts.length, c404: c404.r.status, json: cJson.puts.length, none: c504none.r.status }));

// ── المتصفّح ─────────────────────────────────────────────────────────────
const PORT = 5402;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر فحصُ المتصفّح: المتصفّحُ أو playwright غيرُ متاح."); console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔"); process.exit(fail); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
let up = false;
for (let i = 0; i < 60 && !up; i++) { await new Promise(r => setTimeout(r, 500)); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(fail); }

const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const CONTRAST = () => {
  const parse = s => { s = (s || "").trim();
    let m = s.match(/^rgba?\(([^)]+)\)$/);
    if (m) { const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
    m = s.match(/^color\(srgb\s+([^)]+)\)$/);
    if (m) { const [a, al] = m[1].split("/"); const p = a.trim().split(/\s+/).map(Number); return [p[0] * 255, p[1] * 255, p[2] * 255, al ? Number(al) : 1]; }
    return [0, 0, 0, 0]; };
  const over = (top, bot) => { const a = top[3] + bot[3] * (1 - top[3]); if (!a) return [0, 0, 0, 0];
    return [0, 1, 2].map(i => (top[i] * top[3] + bot[i] * bot[3] * (1 - top[3])) / a).concat(a); };
  const bgOf = el => { const layers = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    let acc = parse(getComputedStyle(document.body).backgroundColor); if (acc[3] < 1) acc = [255, 255, 255, 1];
    for (let i = layers.length - 1; i >= 0; i--) acc = over(layers[i], acc); return acc; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  return el => { const bg = bgOf(el), fg = over(parse(getComputedStyle(el).color), bg); const a = lum(fg), b = lum(bg); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
};
const THROWS = 'export default function D910Probe() { if (window.__d910_ok) return null; throw new Error("d910 probe: render failed"); }\n';

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(8000);
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  let loads = 0;
  page.on("load", () => { loads += 1; });
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { /* */ } });
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  let block = true;
  await page.route(/\/src\/pages\/NotificationsPage\.tsx/, r => (block ? r.abort("failed") : r.continue()));
  await page.route(/\/src\/pages\/CalculatorsPage\.tsx/, r => r.fulfill({ status: 200, contentType: "application/javascript", body: THROWS }));

  // ١ ملفٌّ غاب
  await page.goto(`http://localhost:${PORT}/notifications`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(3500); await paint();
  const a1 = await page.evaluate(() => { const c = document.querySelector('[data-role="error-boundary"]');
    return { kind: c?.dataset.kind, title: c?.querySelector(".eb-title")?.textContent, reload: !!c?.querySelector('[data-role="eb-reload"]'), retry: !!c?.querySelector('[data-role="eb-retry"]'),
      nav: !!document.querySelector("aside, nav"), flag: sessionStorage.getItem("sp_chunk_reload_at") }; });
  const loadsAfterChunk = loads;
  block = false;
  await page.locator('[data-role="eb-reload"]').click().catch(() => {}); await page.waitForTimeout(3000); await paint();
  const a1b = await page.evaluate(() => ({ card: !!document.querySelector('[data-role="error-boundary"]'), path: location.pathname }));
  say(a1.kind === "chunk" && a1.title === "صدرت نسخةٌ أحدث من التطبيق" && a1.reload && !a1.retry && a1.nav && !!a1.flag && loadsAfterChunk === 2 && !a1b.card && a1b.path === "/notifications",
    `${label}: ١ ملفُّ صفحةٍ غاب ⇐ إعادةُ تحميلٍ واحدةٌ تلقائياً ثمّ بطاقةٌ بزرّ «تحديث التطبيق» والقائمةُ باقية — لا حلقة، وبعد عودة الملفّ تُفتح الصفحة`,
    JSON.stringify({ ...a1, loads: loadsAfterChunk, after: a1b }));

  // ٢ خطأُ رسم
  await page.goto(`http://localhost:${PORT}/calculators`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2500); await paint();
  const a2 = await page.evaluate(() => { const c = document.querySelector('[data-role="error-boundary"]');
    return { kind: c?.dataset.kind, title: c?.querySelector(".eb-title")?.textContent, retry: !!c?.querySelector('[data-role="eb-retry"]'),
      reload: !!c?.querySelector('[data-role="eb-reload"]'), nav: !!document.querySelector("aside, nav"), inMain: !!c?.closest(".app-main") }; });
  // ٣ البطاقة: تباينٌ وخطٌّ ولمسٌ وفيضٌ وحركة
  const m3 = await page.evaluate(src => { const cr = eval(`(${src})()`); const c = document.querySelector('[data-role="error-boundary"]'); const W = document.documentElement.clientWidth;
    let minC = 99, minF = 99, minT = 99;
    /* نصُّ البطاقة نفسِها — والزرّان زرّا التطبيق القياسيّان (‏btn-primary بتدرّجٍ لا لونٍ ثابت فلا يُقاس بهذه الطريقة) */
    c?.querySelectorAll("*").forEach(e => { if (e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); if (!e.closest("button")) minC = Math.min(minC, cr(e)); } });
    const std = [...(c?.querySelectorAll("button") || [])].every(b => b.classList.contains("btn-primary") || b.classList.contains("btn-ghost"));
    c?.querySelectorAll("button").forEach(b => { const r = b.getBoundingClientRect(); if (r.height) minT = Math.min(minT, r.height); });
    const main = document.querySelector(".app-main");
    return { minC: +minC.toFixed(2), minF, minT, std, over: Math.max(document.documentElement.scrollWidth, main ? main.scrollWidth : 0) - W, anim: c ? getComputedStyle(c).animationName : "" }; }, CONTRAST.toString());
  await page.emulateMedia({ reducedMotion: "reduce" }); await page.waitForTimeout(150);
  const anim0 = await page.evaluate(() => { const c = document.querySelector('[data-role="error-boundary"]'); return c ? getComputedStyle(c).animationName : ""; });
  await page.emulateMedia({ reducedMotion: "no-preference" }); await page.waitForTimeout(400);
  await page.evaluate(() => { window.__d910_ok = true; });
  await page.locator('[data-role="eb-retry"]').click().catch(() => {}); await page.waitForTimeout(600);
  const a2b = await page.evaluate(() => !document.querySelector('[data-role="error-boundary"]'));
  await page.evaluate(() => { window.__d910_ok = false; });
  await page.goto(`http://localhost:${PORT}/calculators`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);
  const before = await page.evaluate(() => !!document.querySelector('[data-role="error-boundary"]'));
  await page.evaluate(() => { history.pushState({}, "", "/library"); window.dispatchEvent(new PopStateEvent("popstate")); });
  await page.waitForTimeout(1800);
  const a2c = await page.evaluate(() => ({ card: !!document.querySelector('[data-role="error-boundary"]'), path: location.pathname }));
  say(a2.kind === "render" && a2.title === "تعذّر عرضُ هذه الصفحة" && a2.retry && a2.reload && a2.nav && a2.inMain && a2b && before && !a2c.card && a2c.path === "/library",
    `${label}: ٢ خطأُ رسمٍ ⇐ بطاقةٌ في موضع الصفحة بزرّي «أعد المحاولة» و«تحديث التطبيق» والقائمةُ باقية — و«أعد المحاولة» يُعيد الرسم، والتنقّلُ يصفّر الحاجز`,
    JSON.stringify({ ...a2, retried: a2b, before, after: a2c }));
  say(m3.minC >= 4.5 && m3.std && m3.minF >= 9.5 && m3.minT >= 32 && m3.over <= 1 && m3.anim !== "none" && anim0 === "none",
    `${label}: ٣ البطاقة: نصُّها ≥ 4.5 وزرّاها زرّا التطبيق القياسيّان، وخطٌّ ≥ 9.5 ولمسٌ ≥ 32 بلا فيض — وحركةُ ظهورٍ تسكن مع تقليلها`, JSON.stringify({ ...m3, anim0 }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
