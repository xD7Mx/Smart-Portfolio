// ─────────────────────────────────────────────────────────────────────────
// D892 — البريدُ في المتصفّح (المالك 2026-12-03: «خلِّ التسجيلَ بالإيميل، ولو يبغى يرجع كلمةَ السرّ توصله على الإيميل
// كما هو معمولٌ به في الأعراف»). يُقاس: «نسيت كلمة المرور؟» تحت حقلها بهدف لمسٍ ≥32px وتفتح الاستعادة وتركّز الحقل، والإرسالُ
// يعرض الجملةَ الواحدة ثمّ يعود إلى الدخول؛ والتسجيلُ بحقل بريد؛ وصفحةُ الرابط ترفع الرمزَ من الشريط وتعيّن الكلمة (وتردّ
// المنتهي)؛ وصفحةُ التأكيد تُرسِل مرّةً واحدةً ولو شُغّلت آثارُها مرّتين — وفي المظهرين بلا خطأٍ في الصفحة.
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5392;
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
const REPLY = "إن كان الحسابُ مسجَّلاً فسيصل رابطُ الاستعادة إلى بريده خلال دقائق — صالحٌ ساعةً واحدة.";

async function open(path, { theme = "light", valid = true, signup = true } = {}) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();
  const calls = [], errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname, json = (s, b) => r.fulfill({ status: s, contentType: "application/json", body: JSON.stringify(b) });
    calls.push(r.request().method() + " " + p);
    if (p.endsWith("/auth/signup-status")) return json(200, { success: true, data: { open: signup } });
    if (p.endsWith("/auth/forgot")) return json(200, { success: true, message: REPLY });
    if (p.endsWith("/auth/reset/check")) return json(200, { success: true, data: { valid } });
    if (p.endsWith("/auth/reset")) return json(200, { success: true, message: "عُيّنت كلمةُ المرور — ادخل بها الآن" });
    if (p.endsWith("/auth/verify-email")) return json(200, { success: true, message: "تأكّد بريدُك — وإليه يصل رابطُ الاستعادة إن نسيت كلمةَ المرور." });
    return json(200, { success: true, data: [] });
  });
  await page.addInitScript(t => {
    try { localStorage.removeItem("sp_token"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: t }, version: 99 })); } catch { /* */ }
  }, theme);
  await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 30000 });
  await page.evaluate(t => document.documentElement.classList.toggle("light", t === "light"), theme);
  return { ctx, page, calls, errs };
}

for (const theme of ["light", "dark"]) {
  // ١ «نسيت كلمة المرور؟»
  const { ctx, page, calls, errs } = await open("/login", { theme });
  await page.locator(".landing-name").waitFor({ timeout: 15000 });
  await page.waitForTimeout(1500);
  await page.locator(".landing-signin").click();
  await page.waitForTimeout(500);                                    // تنتهي حركةُ ظهور اللوحة (‏scale .98 ← 1) قبل القياس
  const f = await page.evaluate(() => {
    const b = document.querySelector(".landing-forgot"), r = b?.getBoundingClientRect(), pw = document.querySelector('input[name="password"]')?.getBoundingClientRect();
    return b ? { text: b.textContent.trim(), h: r.height, below: pw ? r.top >= pw.bottom - 1 : false, right: pw ? Math.abs(r.right - pw.right) <= 12 : false,
                 color: getComputedStyle(b).color, label: document.querySelector(".landing-field > span")?.textContent } : null;
  });
  say(!!f && f.text === "نسيت كلمة المرور؟" && f.h >= 32 && f.below && f.right && f.label === "البريد الإلكتروني أو اسم المستخدم",
      `١ [${theme}] «نسيت كلمة المرور؟» تحت حقلها على اليمين بهدف لمسٍ ≥32px — والحقلُ الأوّل «البريد أو اسم المستخدم»`, JSON.stringify(f));
  await page.locator(".landing-forgot").click();
  const g = await page.evaluate(() => ({ title: document.querySelector("#landing-sheet-title")?.textContent, foc: document.activeElement?.getAttribute("name"),
                                         go: document.querySelector(".landing-go")?.textContent.trim() }));
  say(g.title === "استعادة كلمة المرور" && g.foc === "username" && g.go === "أرسل رابط الاستعادة",
      `١ [${theme}] تفتح «استعادة كلمة المرور» وتركّز الحقلَ في اللمسة نفسِها`, JSON.stringify(g));
  await page.keyboard.type("someone@example.com");
  await page.locator(".landing-go").click();
  await page.waitForTimeout(600);
  const s = await page.evaluate(() => ({ note: document.querySelector(".landing-note")?.textContent.trim(), go: document.querySelector(".landing-go")?.textContent.trim(),
                                         inputs: document.querySelectorAll(".landing-sheet input").length }));
  say(s.note === "إن كان الحسابُ مسجَّلاً فسيصل رابطُ الاستعادة إلى بريده خلال دقائق — صالحٌ ساعةً واحدة." && s.go === "العودة إلى تسجيل الدخول"
      && s.inputs === 0 && calls.includes("POST /api/v1/auth/forgot"),
      `٢ [${theme}] الإرسالُ يعرض الجملةَ الواحدة ولا حقلَ بعدها — وزرُّه يعود إلى الدخول`, JSON.stringify(s));
  await page.locator(".landing-go").click();
  await page.waitForTimeout(400);
  const back = await page.evaluate(() => document.querySelector("#landing-sheet-title")?.textContent);
  say(back === "تسجيل الدخول" && errs.length === 0, `٢ [${theme}] والعودةُ إلى «تسجيل الدخول» — بلا خطأٍ في الصفحة`, JSON.stringify({ back, errs }));
  // ٣ التسجيلُ بالبريد — من الزاوية بعد إغلاق اللوحة (الغطاءُ يحجب زرَّي الزاوية ما دامت مفتوحة)
  await page.keyboard.press("Escape");
  await page.waitForTimeout(450);
  await page.locator(".landing-signup").click();
  const sg = await page.evaluate(() => { const i = document.activeElement; return { name: i?.getAttribute("name"), type: i?.getAttribute("type"), ac: i?.getAttribute("autocomplete") }; });
  say(sg.name === "new-email" && sg.type === "email" && sg.ac === "email", `٣ [${theme}] «إنشاء حساب» بحقل بريدٍ (‏type=email · autocomplete=email) مركَّزاً`, JSON.stringify(sg));
  await ctx.close();
}

{ // ٤ صفحةُ الرابط: الرمزُ يُرفع من الشريط، والتعيينُ يمضي
  const { ctx, page, calls, errs } = await open("/reset-password?token=abc123", { valid: true });
  await page.locator(".auth-link-card").waitFor({ timeout: 15000 });
  await page.locator('input[name="new-password"]').waitFor({ timeout: 10000 });
  const u0 = await page.evaluate(() => [location.pathname, location.search, localStorage.getItem("sp_last_place") || ""]);
  await page.locator('input[name="new-password"]').fill("brand-new-892");
  await page.locator('input[name="confirm-password"]').fill("brand-new-89X");
  await page.locator(".landing-go").click();
  const mis = await page.evaluate(() => document.querySelector(".landing-error")?.textContent.trim());
  await page.locator('input[name="confirm-password"]').fill("brand-new-892");
  await page.locator(".landing-go").click();
  await page.waitForTimeout(600);
  const ok = await page.evaluate(() => document.querySelector('.landing-note[data-tone="ok"]')?.textContent.trim());
  const places = await page.evaluate(() => Object.keys(localStorage).map(k => localStorage.getItem(k) || "").filter(v => v.includes("abc123")).length);
  say(u0[0] === "/reset-password" && u0[1] === "" && places === 0 && mis === "الكلمتان غيرُ متطابقتين" && ok === "عُيّنت كلمةُ المرور — ادخل بها الآن"
      && calls.includes("GET /api/v1/auth/reset/check") && calls.includes("POST /api/v1/auth/reset") && errs.length === 0,
      "٤ صفحةُ الرابط: الرمزُ يُرفع من الشريط ولا يُحفظ، والكلمتان تُطابَقان، والتعيينُ يمضي", JSON.stringify({ u0, places, mis, ok, errs }));
  await ctx.close();
}
{ // ٥ رابطٌ منتهٍ
  const { ctx, page } = await open("/reset-password?token=old", { valid: false });
  await page.locator(".auth-link-card").waitFor({ timeout: 15000 });
  await page.waitForTimeout(500);
  const t = await page.evaluate(() => [document.querySelector('.landing-note[data-tone="bad"]')?.textContent.trim(), document.querySelectorAll(".auth-link-card input").length]);
  say(/غيرُ صالحٍ أو انتهت مدّتُه/.test(t[0] || "") && t[1] === 0, "٥ الرابطُ المنتهي يقول ذلك ولا يعرض نموذجاً", JSON.stringify(t));
  await ctx.close();
}
{ // ٦ التأكيدُ مرّةً واحدة
  const { ctx, page, calls, errs } = await open("/verify-email?token=v1");
  await page.locator(".auth-link-card").waitFor({ timeout: 15000 });
  await page.waitForTimeout(800);
  const n = calls.filter(c => c === "POST /api/v1/auth/verify-email").length;
  const t = await page.evaluate(() => document.querySelector('.landing-note[data-tone="ok"]')?.textContent.trim());
  say(n === 1 && /تأكّد بريدُك/.test(t || "") && errs.length === 0, "٦ صفحةُ التأكيد تُرسِل مرّةً واحدةً وتعرض النتيجة", JSON.stringify({ n, t, errs }));
  await ctx.close();
}

await browser.close();
stop();
console.log(fail ? "\nالنتيجة: عطب ✖" : "\nالنتيجة: نظيف ✔");
process.exit(fail);
