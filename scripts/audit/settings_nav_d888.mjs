// ─────────────────────────────────────────────────────────────────────────
// D888 — الإعداداتُ بأقسامٍ مجمَّعة: المالك 2026-12-03: «أعد تصميمَ تبويبات الإعدادات — الشكلُ الحاليّ بدائيّ».
//   ١ الحاسوب: لوحةٌ جانبيّةٌ ثابتةٌ في جهة البداية (اليمين) بخمس مجموعاتٍ وبطاقةِ صاحب الحساب، و«عام» مفتوحٌ افتراضاً،
//     والضغطُ يفتح القسمَ برأسه ويكتبه في الرابط — بلا تمريرٍ أفقيّ
//   ٢ الجوّال: القائمةُ أوّلاً، والصفّ يفتح القسمَ صفحةً بزرّ رجوع، والرجوعُ يعيد القائمة؛ والرابطُ إلى قسمٍ يفتحه مباشرة
//   ٣ المظهران: الاسمُ ≥ 12:1، والوصفُ والعنوانُ ≥ 4.5:1، ورمزُ كلّ مجموعةٍ ≥ 3:1 على مربّعه (والمختارُ كذلك)؛ أصغرُ خطٍّ ≥ 9.5px
//     وأصغرُ هدفٍ ≥ 32px
//   ٤ الحركة: القسمُ يدخل بحركة (‏setIn على الجوّال · setSwap على الحاسوب) — ولا حركةَ مع تقليلها
//   ٥ الحساب الآخر: ما يخصّه وحده — ولا تُفتح له أقسامُ المالك برابطها
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5347;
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
const browser = await chromium.launch({ executablePath: CHROME });
const b64 = o => Buffer.from(JSON.stringify(o)).toString("base64url");
const tok = p => `${b64({ alg: "HS256", typ: "JWT" })}.${b64(p)}.sig`;
const OWNER_T = tok({ sub: "1", role: "owner", un: "d7m" });
const MEMBER_T = tok({ sub: "2", role: "member", un: "guest1" });

async function open({ role = "owner", theme = "light", width = 1366, height = 900, reduce = false, path = "/settings" } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, reducedMotion: reduce ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.route("**/api/v1/**", r => {
    const u = r.request().url();
    const ok = d => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: d }) });
    if (u.includes("/auth/me")) return ok(role === "owner" ? { username: "d7m", role: "owner" } : { username: "guest1", role: "member" });
    if (u.includes("/settings/profile")) return ok({ name: role === "owner" ? "داود" : "", has_avatar: false });
    if (u.includes("/settings/layout")) return ok(null);
    return ok([]);
  });
  await page.addInitScript(([t, th, who]) => {
    try {
      if (!sessionStorage.getItem("d888")) {
        sessionStorage.setItem("d888", "1");
        localStorage.setItem("sp_token", t); localStorage.setItem("sp_scope_user", who);
        localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
      }
    } catch { /* */ }
  }, [role === "owner" ? OWNER_T : MEMBER_T, theme, role === "owner" ? "owner" : "m2"]);
  await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load" });
  await page.waitForTimeout(2200);
  return { ctx, page, errs };
}
const lum = c => {
  const m = c.match(/[\d.]+/g).map(Number);
  const scale = /^color\(srgb/.test(c) ? 1 : 255;
  const [r, g, b] = m.slice(0, 3).map(v => { v /= scale; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

// ١ الحاسوب
for (const theme of ["light", "dark"]) {
  const { ctx, page, errs } = await open({ theme });
  const g = await page.evaluate(() => {
    const side = document.querySelector('[data-role="set-side"]'), main = document.querySelector(".set-main");
    const sr = side?.getBoundingClientRect(), mr = main?.getBoundingClientRect();
    return { groups: [...document.querySelectorAll(".set-group .set-gcap")].map(x => x.textContent),
             items: [...document.querySelectorAll(".set-item")].map(b => b.dataset.sec), me: !!document.querySelector('[data-role="set-me"]'),
             sideRight: sr && mr ? sr.left > mr.left : false, sticky: side ? getComputedStyle(side).position : "",
             active: [...document.querySelectorAll('.set-item[aria-pressed="true"]')].map(b => b.dataset.sec),
             head: document.querySelector(".set-head-title")?.textContent, hs: document.documentElement.scrollWidth - innerWidth };
  });
  say(g.groups.join("·") === "الحساب·التطبيق·الربط والتنبيه·البيانات·عن التطبيق" && g.items.length === 10 && g.me && g.sideRight && g.sticky === "sticky"
      && g.active.join() === "general" && g.head === "عام" && g.hs <= 0,
      `١ الحاسوب (${theme}): لوحةٌ ثابتةٌ يميناً بخمس مجموعاتٍ وبطاقةِ صاحب الحساب، و«عام» مفتوحٌ افتراضاً — بلا تمريرٍ أفقيّ`, JSON.stringify(g));
  await page.locator('.set-item[data-sec="customize"]').click();
  await page.waitForTimeout(500);
  const g2 = await page.evaluate(() => ({ url: location.search, head: document.querySelector(".set-head-title")?.textContent,
    active: [...document.querySelectorAll('.set-item[aria-pressed="true"]')].map(b => b.dataset.sec),
    anim: getComputedStyle(document.querySelector(".set-pane")).animationName }));
  say(g2.url === "?section=customize" && g2.head === "التخصيص" && g2.active.join() === "customize" && g2.anim === "setSwap",
      `١ الحاسوب (${theme}): الضغطُ يفتح القسمَ برأسه ويكتبه في الرابط، والتبديلُ بحركة`, JSON.stringify(g2));
  // ٣ التباينُ والخطُّ والهدف
  const c = await page.evaluate(() => {
    /* الأرضيّةُ كما تُرى: طبقاتٌ شبهُ شفّافة (‏color-mix مع transparent) تُمزج فوق ما تحتها حتى أوّلِ أرضيّةٍ مُصمَتة —
       قراءتُها لوناً مُصمَتاً أعطت تباينَ 1:1 لرمزٍ تباينُه الحقيقيّ أعلى */
    const parse = c => {
      let m;
      if ((m = /^rgba?\(([^)]+)\)/.exec(c || ""))) { const q = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [q[0] / 255, q[1] / 255, q[2] / 255, q[3] ?? 1]; }
      if ((m = /^color\(srgb ([^)]+)\)/.exec(c || ""))) { const [rgb, a] = m[1].split("/"); const q = rgb.trim().split(/\s+/).map(Number); return [q[0], q[1], q[2], a ? Number(a) : 1]; }
      return null;
    };
    const bgOf = el => {
      const layers = [];
      for (let e = el; e; e = e.parentElement) { const k = parse(getComputedStyle(e).backgroundColor); if (k && k[3] > 0) { layers.push(k); if (k[3] >= 1) break; } }
      if (!layers.length || layers[layers.length - 1][3] < 1) layers.push(parse(getComputedStyle(document.documentElement).backgroundColor) || [1, 1, 1, 1]);
      let [r, g, b] = layers.pop();
      while (layers.length) { const [r2, g2, b2, a] = layers.pop(); r = r2 * a + r * (1 - a); g = g2 * a + g * (1 - a); b = b2 * a + b * (1 - a); }
      return `color(srgb ${r} ${g} ${b})`;
    };
    const out = { label: [], blurb: [], cap: [], tile: [], minFont: 99, minH: 999 };
    for (const b of document.querySelectorAll(".set-item, .set-me")) {
      const l = b.querySelector(".set-label"), d = b.querySelector(".set-blurb"), t = b.querySelector(".set-tile");
      out.label.push([getComputedStyle(l).color, bgOf(b)]);
      if (d) out.blurb.push([getComputedStyle(d).color, bgOf(b)]);
      if (t) out.tile.push([getComputedStyle(t).color, bgOf(t), b.dataset.sec]);
      out.minH = Math.min(out.minH, b.getBoundingClientRect().height);
    }
    for (const h of document.querySelectorAll(".set-gcap")) out.cap.push([getComputedStyle(h).color, bgOf(h)]);
    for (const el of document.querySelectorAll(".set-shell *")) {
      if (el.closest(".set-pane")) continue;
      if (el.childNodes.length && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) out.minFont = Math.min(out.minFont, parseFloat(getComputedStyle(el).fontSize));
    }
    return out;
  });
  const worst = (arr) => Math.min(...arr.map(([a, b]) => ratio(a, b)));
  const tileW = c.tile.map(([a, b, s]) => [s, +ratio(a, b).toFixed(2)]).sort((x, y) => x[1] - y[1]);
  say(worst(c.label) >= 12 && worst(c.blurb) >= 4.5 && worst(c.cap) >= 4.5 && tileW[0][1] >= 3 && c.minFont >= 9.5 && c.minH >= 32,
      `٣ المظهر ${theme}: الاسمُ ≥ 12:1 والوصفُ والعنوانُ ≥ 4.5:1 ورمزُ المجموعة ≥ 3:1 (والمختارُ مُصمَت) — وأصغرُ خطٍّ ≥ 9.5px وأصغرُ هدفٍ ≥ 32px`,
      `اسم ${worst(c.label).toFixed(1)} · وصف ${worst(c.blurb).toFixed(1)} · عنوان ${worst(c.cap).toFixed(1)} · أضعفُ رمز ${tileW[0].join(" ")} · خطّ ${c.minFont} · هدف ${c.minH.toFixed(0)}`);
  say(errs.length === 0, `١ الحاسوب (${theme}): بلا خطأٍ في الصفحة`, errs.slice(0, 2).join(" | "));
  await ctx.close();
}

// ٢ الجوّال: القائمةُ أوّلاً ثمّ الصفحةُ بزرّ رجوع
{
  const { ctx, page, errs } = await open({ width: 390, height: 844, theme: "dark" });
  const l1 = await page.evaluate(() => ({ list: !!document.querySelector('[data-role="set-nav"]'), pane: !!document.querySelector(".set-pane"),
    title: document.querySelector(".set-title")?.textContent, hs: document.documentElement.scrollWidth - innerWidth }));
  await page.locator('.set-item[data-sec="security"]').click();
  await page.waitForTimeout(500);
  const l2 = await page.evaluate(() => ({ url: location.search, list: !!document.querySelector('[data-role="set-nav"]'), head: document.querySelector(".set-head-title")?.textContent,
    back: (() => { const b = document.querySelector('[data-role="set-back"]'); return b ? Math.round(b.getBoundingClientRect().height) : 0; })(),
    anim: getComputedStyle(document.querySelector(".set-pane")).animationName }));
  await page.locator('[data-role="set-back"]').click();
  await page.waitForTimeout(500);
  const l3 = await page.evaluate(() => ({ url: location.search, list: !!document.querySelector('[data-role="set-nav"]'), pane: !!document.querySelector(".set-pane") }));
  say(l1.list && !l1.pane && l1.title === "الإعدادات" && l1.hs <= 0 && l2.url === "?section=security" && !l2.list && l2.head === "الأمان" && l2.back >= 32
      && l2.anim === "setIn" && l3.url === "" && l3.list && !l3.pane,
      "٢ الجوّال: القائمةُ أوّلاً، والصفُّ يفتح القسمَ صفحةً بحركةٍ وزرِّ رجوع، والرجوعُ يعيد القائمة", JSON.stringify({ l1, l2, l3 }));
  say(errs.length === 0, "٢ الجوّال: بلا خطأٍ في الصفحة", errs.slice(0, 2).join(" | "));
  await ctx.close();
}
{
  const { ctx, page } = await open({ width: 390, height: 844, path: "/settings?section=accounts" });
  const d = await page.evaluate(() => ({ head: document.querySelector(".set-head-title")?.textContent, panel: !!document.querySelector('[data-role="accounts-panel"]') }));
  say(d.head === "الحسابات" && d.panel, "٢ والرابطُ إلى قسمٍ يفتحه مباشرةً (شريطُ العرض يعود إلى «الحسابات»)", JSON.stringify(d));
  await ctx.close();
}

// ٤ تقليلُ الحركة
{
  const { ctx, page } = await open({ width: 390, height: 844, reduce: true, path: "/settings?section=general" });
  const a = await page.evaluate(() => getComputedStyle(document.querySelector(".set-pane")).animationName);
  say(a === "none", "٤ ومع تقليل الحركة يظهر القسمُ بلا حركة", a);
  await ctx.close();
}

// ٥ الحسابُ الآخر
{
  const { ctx, page } = await open({ role: "member", path: "/settings?section=telegram" });
  const m = await page.evaluate(() => ({ items: [...document.querySelectorAll(".set-item")].map(b => b.dataset.sec),
    groups: [...document.querySelectorAll(".set-gcap")].map(x => x.textContent), head: document.querySelector(".set-head-title")?.textContent,
    me: document.querySelector('[data-role="set-me"]')?.textContent || "" }));
  say(m.items.join() === "general,customize,language,widget,about" && m.groups.join("·") === "التطبيق·الربط والتنبيه·عن التطبيق" && m.head === "عام" && m.me.includes("حسابٌ مستقلّ"),
      "٥ الحسابُ الآخر: ما يخصّه وحده — وويدجتُ الآيفون له (‏D942) (وملفُّه في بطاقته) — ورابطُ قسمٍ للمالك لا يفتحه له", JSON.stringify(m));
  await ctx.close();
}

await browser.close();
stop();
console.log(`\nالنتيجة: ${fail ? "عطب ✖" : "نظيف ✔"}`);
process.exit(fail);
