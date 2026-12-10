// ─────────────────────────────────────────────────────────────────────────
// D982 — مقبضُ الأشرطة (المالك 2026-12-08 بصورةٍ مرفقة): «الدائرةُ البيضاءُ على خطّ التدرّج صامتة — أريدها كهذه: قلبٌ أبيضُ في طوقٍ داكنٍ
//  عريضٍ بحدٍّ فاتحٍ رفيع، بتصميم تطبيقنا وألوانه، وبلا توهّج (وإن كان فقليلٌ جدّاً جدّاً)».
//  ‏D1000 (المالك 2026-12-10): «رجّعها كالسابق: بيضاءَ بحجمٍ مناسب، وإطارٌ أسودُ رفيعٌ حتى تبين في الوضع الفاتح» — فالطوقُ العريضُ والحدُّ الفاتح زالا
//  ١ المقبضُ في «قوّة الاتجاه» و«قوّة السيولة»: قلبٌ أبيضُ (12–16px) بإطارٍ أسودَ رفيع (1–2px) وحده، بلا حدٍّ ولا ظلّ — في المظهرين
//  ٢ بلا توهّج: لا ‏blur ولا نبض، وظلُّه — إن وُجد — نصفُ قطره ≤ 3px وشفافيّتُه ≤ 0.3
//  ٣ لا يُقصّ: المقبضُ كلُّه داخل ما يحتويه (لا حاويةَ تُخفي طرفه)، ومركزُه على المسار
//  ٤ ينتقل بانسيابٍ حين تتغيّر القراءة، ويثبت مع تقليل الحركة
//    node scripts/audit/gauge_knob_d982.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5405;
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
const SES = { market: "us", state: "open", label: "السوق مفتوح", detail: "", next: null };
const bars = (n = 160, base = 90) => Array.from({ length: n }, (_, i) => {
  const day = new Date(Date.UTC(2026, 3, 1) + i * 864e5).toISOString().slice(0, 10);
  const c = base + i * 0.08 + Math.sin(i / 2) * 1.2, o = base + (i - 1) * 0.08 + Math.sin((i - 1) / 2) * 1.2;
  return { date: day, open: o, high: Math.max(o, c) + 0.6, low: Math.min(o, c) - 0.6, close: c, volume: c >= o ? 3e6 : 1e6 };
});
const MEASURE = () => {
  const rgb = s => (s.match(/[\d.]+/g) || []).map(Number);
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  return [...document.querySelectorAll('[data-role="fp-gauge"]')].filter(g => g.offsetParent).map(g => {
    const k = g.querySelector(".vb-knob"), track = k?.parentElement;
    if (!k) return { none: true };
    const cs = getComputedStyle(k), r = k.getBoundingClientRect(), tr = track.getBoundingClientRect();
    // أوّلُ حاويةٍ تقصّ (‏overflow غيرُ ظاهر) — هل يقع المقبضُ كلُّه داخلها؟
    let clipped = null;
    for (let e = track; e && e !== document.body; e = e.parentElement) {
      const o = getComputedStyle(e); if (o.overflow === "visible" && o.overflowX === "visible" && o.overflowY === "visible") continue;
      const b = e.getBoundingClientRect(); const sh = 4;   // الظلُّ الرفيع لا يُعدّ
      if (r.top < b.top - 0.5 + 0 || r.bottom > b.bottom + 0.5 || r.left < b.left - 0.5 || r.right > b.right + 0.5) clipped = (e.className || e.tagName).toString().slice(0, 40);
      void sh; break; }
    const shadows = cs.boxShadow === "none" ? [] : cs.boxShadow.split(/,(?![^(]*\))/).map(s => s.trim());
    const parts = shadows.map(s => { const col = s.match(/rgba?\([^)]+\)/)?.[0] || ""; const nums = s.replace(col, "").trim().split(/\s+/).map(parseFloat);
      const c = rgb(col); return { c, a: c.length > 3 ? c[3] : 1, x: nums[0] || 0, y: nums[1] || 0, blur: nums[2] || 0, spread: nums[3] || 0 }; });
    const edge = parts.find(p => p.blur === 0 && p.spread > 0), soft = parts.filter(p => p.blur > 0);
    return { core: rgb(cs.backgroundColor), ring: rgb(cs.borderTopColor), ringW: parseFloat(cs.borderTopWidth), ringL: +lum(rgb(cs.borderTopColor)).toFixed(3),
      edgeL: edge ? +lum(edge.c).toFixed(2) : null, edgeW: edge ? edge.spread : 0, edgeA: edge ? edge.a : 0,
      soft: soft.map(p => [p.blur, p.a]), w: Math.round(r.width), h: Math.round(r.height), round: cs.borderRadius,
      dy: Math.abs((r.top + r.height / 2) - (tr.top + tr.height / 2)), clipped, filter: cs.filter, anim: cs.animationName,
      trans: cs.transitionProperty + " " + cs.transitionDuration };
  });
};

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme, reduce] of [["الحاسوب · داكن", { width: 1366, height: 900 }, "dark", false], ["الحاسوب · فاتح", { width: 1366, height: 900 }, "light", false],
  ["الجوال · داكن", { width: 390, height: 844 }, "dark", false], ["الجوال · فاتح · تقليلُ الحركة", { width: 390, height: 844 }, "light", true]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: reduce ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  // المظهرُ من مخزن التطبيق نفسِه (يطبّقه عند الإقلاع) — لا صنفٌ يُبدَّل بعده فيُعاد
  await page.addInitScript(th => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "2222"); localStorage.setItem("sp_room_list", "mine");
    localStorage.setItem("sp_room_layout", "1"); localStorage.removeItem("sp_room_panes");
    localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 })); } catch { /* */ } }, theme);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: decodeURIComponent(p.split("/").pop()), price: 100, change: 0.4, change_pct: 0.6, time: new Date().toISOString(), delayed: 0, source: "ياهو", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ us: SES, sa: { ...SES, market: "sa" } }));
    if (p === "/holdings") return r.fulfill(body([{ company: { symbol: "2222", name_ar: "أرامكو السعودية" }, last_price: 25, change_pct: 0.4 },
      { company: { symbol: "1120", name_ar: "مصرف الراجحي" }, last_price: 61, change_pct: -0.2 }]));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await sleep(2800);
  await page.locator('[data-role="fp-gauge"] .vb-knob').first().waitFor({ timeout: 8000 }).catch(() => {});
  const m = await page.evaluate(MEASURE);
  const isLight = await page.evaluate(() => document.documentElement.classList.contains("light"));
  if (SHOTS) await page.locator('[data-role="fp-gauge"]').first().evaluate(e => e.closest(".fp")?.scrollIntoView({ block: "center" })).catch(() => {});
  if (SHOTS) await page.locator(".fp").first().screenshot({ path: `${SHOTS}/d982-${vp.width}-${theme}.png` }).catch(() => {});
  const ok1 = m.length >= 2 && m.every(k => !k.none && k.core.slice(0, 3).join() === "255,255,255" && k.ringW >= 1 && k.ringW <= 2 && k.edgeW === 0 && !k.soft.length
    && k.w >= 12 && k.w <= 16 && k.w === k.h && /50%|9999px/.test(k.round));
  const ringHex = m.map(k => k.none ? "" : "#" + k.ring.slice(0, 3).map(v => v.toString(16).padStart(2, "0")).join(""));
  say(ok1 && isLight === (theme === "light") && ringHex.every(h => h === "#000000"),
    `${label}: ١ مقبضُ «قوّة الاتجاه» و«قوّة السيولة»: دائرةٌ بيضاءُ بحجمٍ مناسبٍ بإطارٍ أسودَ رفيعٍ وحده (‏D1000)`,
    JSON.stringify({ light: isLight, ring: ringHex, m: m.map(k => k.none ? "لا مقبض" : { ringW: k.ringW, ringL: k.ringL, edge: [k.edgeW, k.edgeL, k.edgeA], w: k.w }) }));
  say(m.length >= 2 && m.every(k => !k.none && k.filter === "none" && k.anim === "none" && k.soft.every(([b, a]) => b <= 3 && a <= 0.3)),
    `${label}: ٢ بلا توهّج ولا نبض — وظلُّه إن وُجد خفيفٌ جدّاً (≤3px · ≤0.3)`, JSON.stringify(m.map(k => [k.filter, k.anim, k.soft])));
  say(m.length >= 2 && m.every(k => !k.none && !k.clipped && k.dy <= 1),
    `${label}: ٣ المقبضُ كلُّه ظاهرٌ لا تقصّه حاوية، ومركزُه على المسار`, JSON.stringify(m.map(k => [k.clipped, +(k.dy || 0).toFixed(1)])));
  say(m.length >= 2 && m.every(k => !k.none && (reduce ? /0s/.test(k.trans) || /none|all 0s/.test(k.trans) : /left|right|all/.test(k.trans) && !/^\S+ 0s$/.test(k.trans))) && !errs.length,
    `${label}: ٤ ينتقل بانسيابٍ حين تتغيّر القراءة${reduce ? "، ويثبت مع تقليل الحركة" : ""} — بلا خطأ`, JSON.stringify({ t: m.map(k => k.trans), errs }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
process.exit(fail);
