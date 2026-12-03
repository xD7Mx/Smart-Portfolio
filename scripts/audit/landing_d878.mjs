// ─────────────────────────────────────────────────────────────────────────
// D878 — واجهةُ الزائر في المتصفّح (المالك 2026-12-02: «سادة، وفي الزاوية زرُّ تسجيل دخولٍ فقط… ولا يفهمها الدخلاء»).
// يُقاس ما لا يقوله النصّ: لا طلبَ عن المالك قبل الدخول، والتباينُ في المظهرين، والزرُّ في الزاوية على الجوّال بلا تمريرٍ
// أفقيّ، واللوحةُ تُفتح وتُركَّز في اللمسة نفسِها وتُغلق بـEsc، والدخولُ يمضي، والخطأُ يظهر، والحركةُ تسكن لمن طلب.
//   SHOT_DIR=/path node scripts/audit/landing_d878.mjs   ← يحفظ صوراً للمظهرين (اختياريّ)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5238;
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
const SHOT = process.env.SHOT_DIR || "";
const URL0 = `http://localhost:${PORT}/login`;

const browser = await chromium.launch({ executablePath: CHROME });

async function open({ width = 390, height = 844, theme = "light", reduce = false, lastUser = "", login = "ok", signup = false } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, reducedMotion: reduce ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const seen = [], errs = [];
  page.on("request", r => { const u = r.url(); if (u.includes("/api/")) seen.push(new URL(u).pathname); });
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.route("**/api/v1/**", r => {
    const u = r.request().url();
    // ‏D879: السؤالُ الوحيدُ قبل الدخول — أمفتوحٌ التسجيل؟
    if (u.endsWith("/auth/signup-status")) return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: { open: signup } }) });
    if (u.endsWith("/auth/signup")) return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: { access_token: "new-member", role: "member" } }) });
    if (u.endsWith("/auth/login")) {
      if (login === "bad") return r.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ success: false, message: "x" }) });
      return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: { access_token: "probe-token", token_type: "bearer" } }) });
    }
    return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: [] }) });
  });
  await page.addInitScript(([t, u]) => {
    try {
      if (!sessionStorage.getItem("d878-init")) {
        sessionStorage.setItem("d878-init", "1");
        localStorage.removeItem("sp_token");
        localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: t }, version: 99 }));
        if (u) localStorage.setItem("sp_last_user", u); else localStorage.removeItem("sp_last_user");
      }
    } catch { /* */ }
  }, [theme, lastUser]);
  await page.goto(URL0, { waitUntil: "load", timeout: 30000 });
  await page.locator(".landing-name").waitFor({ timeout: 15000 });
  await page.evaluate(t => document.documentElement.classList.toggle("light", t === "light"), theme);
  await page.waitForTimeout(1900);                                   // تنتهي حركةُ الظهور
  return { ctx, page, seen, errs };
}

const lum = c => {
  const m = c.match(/[\d.]+/g).map(Number);
  const [r, g, b] = m.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

for (const theme of ["light", "dark"]) {
  const { ctx, page, seen, errs } = await open({ theme });
  const m = await page.evaluate(() => {
    const cs = e => getComputedStyle(e);
    const L = document.querySelector(".landing"), N = document.querySelector(".landing-name"), S = document.querySelector(".landing-signin");
    const r = S.getBoundingClientRect();
    const texts = [...document.querySelectorAll(".landing *")].filter(e => e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
    return {
      bg: cs(L).backgroundColor, name: cs(N).color, nameText: N.textContent, signColor: cs(S).color,
      corner: { left: r.left, top: r.top, right: innerWidth - r.right, h: r.height, w: r.width },
      hscroll: document.documentElement.scrollWidth - innerWidth,
      minFont: Math.min(...texts.map(e => parseFloat(cs(e).fontSize))),
      sheetVis: cs(document.querySelector(".landing-sheet")).visibility,
      visibleText: document.body.innerText.replace(/\s+/g, " ").trim(),
    };
  });
  if (SHOT) await page.screenshot({ path: join(SHOT, `landing-${theme}.png`) });
  const nameR = ratio(m.name, m.bg), signR = ratio(m.signColor, m.bg);
  say(nameR >= 12, `١ [${theme}] اسمُ التطبيق على الأرضية ≥ ١٢:١`, nameR.toFixed(2));
  say(signR >= 4.5, `١ [${theme}] زرُّ الدخول ≥ ٤٫٥:١`, signR.toFixed(2));
  // ‏المالك 2026-12-02: «زرُّ تسجيل الدخول خلّه على اليمين»
  say(m.corner.right <= 24 && m.corner.top <= 80 && m.corner.h >= 32 && m.hscroll <= 0,
      `٢ [${theme}] الزرُّ في الزاوية اليمنى العليا بهدف لمسٍ ≥ ٣٢، ولا تمريرَ أفقيّاً على الجوّال`, JSON.stringify(m.corner) + ` hscroll=${m.hscroll}`);
  say(m.visibleText === "تسجيل الدخول المحفظة الذكية" && m.sheetVis === "hidden",
      `٢ [${theme}] التسجيلُ مغلق ⇒ لا يُرى إلا الاسمُ وزرُّ الدخول (زرُّ الإنشاء غائب) — واللوحةُ مخفيّة`, m.visibleText);
  say(m.minFont >= 9.5, `٢ [${theme}] أصغرُ خطٍّ ≥ ٩٫٥px`, String(m.minFont));
  say([...new Set(seen)].join() === "/api/v1/auth/signup-status",
      `٣ [${theme}] الزائرُ لا يسأل الخادمَ قبل الدخول إلا «أمفتوحٌ التسجيل؟» (لا اسمَ ولا صورةَ ولا تخطيط)`, seen.join(", "));

  // اللوحة: لمسةُ الزرّ تُظهرها وتركّز اسمَ المستخدم في اللمسة نفسِها
  await page.locator(".landing-signin").click();
  const af = await page.evaluate(() => ({ name: document.activeElement?.getAttribute("name"), vis: getComputedStyle(document.querySelector(".landing-sheet")).visibility }));
  await page.waitForTimeout(400);
  if (SHOT) await page.screenshot({ path: join(SHOT, `landing-${theme}-panel.png`) });
  const sh = await page.evaluate(() => {
    const s = document.querySelector(".landing-sheet"), cs = getComputedStyle(s), r = s.getBoundingClientRect();
    const tgt = [...s.querySelectorAll("input,button")].map(e => e.getBoundingClientRect().height);
    const lab = [...s.querySelectorAll(".landing-field > span")].map(e => getComputedStyle(e).color);
    return { op: cs.opacity, bg: cs.backgroundColor, ink: getComputedStyle(s.querySelector("h2")).color, lab, minT: Math.min(...tgt),
             inside: r.left >= 0 && r.right <= innerWidth };
  });
  say(af.vis === "visible" && af.name === "username" && sh.op === "1" && sh.inside,
      `٤ [${theme}] زرُّ الدخول يُظهر اللوحةَ ويركّز «اسم المستخدم» في اللمسة نفسِها (لوحةُ مفاتيح الآيفون)`, JSON.stringify(af));
  say(ratio(sh.ink, sh.bg) >= 12 && sh.lab.every(c => ratio(c, sh.bg) >= 4.5) && sh.minT >= 32,
      `٤ [${theme}] اللوحة: العنوانُ ≥ ١٢:١ والتسمياتُ ≥ ٤٫٥:١ وأهدافُ اللمس ≥ ٣٢`, `${ratio(sh.ink, sh.bg).toFixed(1)} · ${sh.lab.map(c => ratio(c, sh.bg).toFixed(1))} · ${sh.minT}`);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(450);
  const closed = await page.evaluate(() => ({ vis: getComputedStyle(document.querySelector(".landing-sheet")).visibility, foc: document.activeElement?.className }));
  say(closed.vis === "hidden" && /landing-signin/.test(closed.foc || ""), `٤ [${theme}] ‏Esc يُغلقها ويعيد التركيزَ إلى الزرّ`, JSON.stringify(closed));
  say(errs.length === 0, `٤ [${theme}] بلا خطأٍ في الصفحة`, errs.slice(0, 2).join(" | "));
  await ctx.close();
}

{ // اسمٌ محفوظ ⇒ التركيزُ على كلمة المرور · والدخولُ يمضي ويُحفظ الاسم
  const { ctx, page } = await open({ lastUser: "d7m", width: 1280, height: 800 });
  await page.locator(".landing-signin").click();
  const f = await page.evaluate(() => [document.activeElement?.getAttribute("name"), document.querySelector('input[name="username"]').value]);
  say(f[0] === "password" && f[1] === "d7m", "٥ الاسمُ المحفوظ يُملأ، والتركيزُ يذهب إلى كلمة المرور", JSON.stringify(f));
  await page.keyboard.type("secret");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(1200);
  const after = await page.evaluate(() => [location.pathname, localStorage.getItem("sp_token"), localStorage.getItem("sp_last_user")]);
  say(after[0] !== "/login" && after[1] === "probe-token" && after[2] === "d7m", "٥ الدخولُ يمضي إلى التطبيق ويحفظ التوكنَ والاسم", JSON.stringify(after));
  await ctx.close();
}
{ // بياناتٌ خاطئة ⇒ رسالةٌ واحدة
  const { ctx, page } = await open({ login: "bad" });
  await page.locator(".landing-signin").click();
  await page.keyboard.type("someone");
  await page.locator('input[name="password"]').fill("x");
  await page.locator(".landing-go").click();
  await page.waitForTimeout(700);
  const e = await page.evaluate(() => { const p = document.querySelector(".landing-error"); return [p.dataset.show, p.textContent.trim(), getComputedStyle(p).opacity]; });
  say(e[0] === "1" && e[1] === "اسمُ المستخدم أو كلمةُ المرور غير صحيحة" && e[2] === "1", "٦ البياناتُ الخاطئة: رسالةٌ واحدة لا تكشف أيَّهما", JSON.stringify(e));
  await ctx.close();
}
{ // ‏D879: التسجيلُ مفتوح ⇒ «إنشاء حساب» في الزاوية اليسرى، ولوحتُه تُفتح وتُركَّز، والإنشاءُ يُدخل التطبيق
  const { ctx, page, errs } = await open({ signup: true });
  const g = await page.evaluate(() => {
    const a = document.querySelector(".landing-signin")?.getBoundingClientRect(), b = document.querySelector(".landing-signup")?.getBoundingClientRect();
    return a && b ? { inR: innerWidth - a.right, upL: b.left, top: Math.max(a.top, b.top), h: Math.min(a.height, b.height), gap: a.left - b.right,
                      hs: document.documentElement.scrollWidth - innerWidth } : null;
  });
  say(!!g && g.inR <= 24 && g.upL <= 24 && g.top <= 80 && g.h >= 32 && g.gap > 0 && g.hs <= 0,
      "٨ التسجيلُ مفتوح: «تسجيل الدخول» يميناً و«إنشاء حساب» يساراً — لا تداخلَ ولا تمريرَ أفقيّ", JSON.stringify(g));
  await page.locator(".landing-signup").click();
  const m = await page.evaluate(() => ({ title: document.querySelector("#landing-sheet-title")?.textContent, foc: document.activeElement?.getAttribute("name"),
                                         trap: getComputedStyle(document.querySelector(".landing-trap")).opacity }));
  // ‏D892: التسجيلُ بالبريد — واسمُ المستخدم يُشتقّ منه
  say(m.title === "إنشاء حساب" && m.foc === "new-email" && m.trap === "0",
      "٨ «إنشاء حساب» يفتح لوحتَه ويركّز البريدَ في اللمسة نفسِها — والفخُّ الخفيُّ لا يُرى", JSON.stringify(m));
  await page.keyboard.type("newguy@example.com");
  await page.locator('input[name="new-password"]').fill("secret-88");
  await page.locator(".landing-go").click();
  await page.waitForTimeout(1200);
  const after = await page.evaluate(() => [location.pathname, localStorage.getItem("sp_token")]);
  say(after[0] !== "/login" && after[1] === "new-member" && errs.length === 0, "٨ والإنشاءُ يُدخل صاحبَه التطبيقَ مباشرة", JSON.stringify(after));
  await ctx.close();
}
{ // تقليلُ الحركة: كلُّ شيءٍ ظاهرٌ فوراً بلا حركة
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: "reduce" });
  const page = await ctx.newPage();
  await page.route("**/api/v1/**", r => r.fulfill({ status: 200, contentType: "application/json", body: '{"success":true,"data":[]}' }));
  await page.goto(URL0, { waitUntil: "load" });
  await page.locator(".landing-name").waitFor();
  const r = await page.evaluate(() => [".landing-name", ".landing-signin", ".landing-mark"].map(s => {
    const cs = getComputedStyle(document.querySelector(s)); return [cs.opacity, cs.animationName];
  }));
  say(r.every(([o, a]) => o === "1" && a === "none"), "٧ لمن طلب تقليلَ الحركة: الاسمُ والشعارُ والزرُّ ظاهرةٌ فوراً بلا حركة", JSON.stringify(r));
  await ctx.close();
}

await browser.close();
stop();
console.log(fail ? "\nالنتيجة: عطب ✖" : "\nالنتيجة: نظيف ✔");
process.exit(fail);
