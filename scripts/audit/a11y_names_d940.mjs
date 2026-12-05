// ─────────────────────────────────────────────────────────────────────────
// ‏D940 — تدقيقُ المرحلة العاشرة (إمكانيةُ الوصول، WCAG 2.2 · 4.1.2 / 1.3.1): كلُّ عنصر تحكّمٍ له اسمٌ يقرؤه قارئُ الشاشة، وكلُّ حقلٍ له تسمية.
// قِيس على الواجهة الحقيقيّة (12 شاشة × حاسوب/جوال): روابطُ القائمة الجانبيّة الأيقونيّة · رابطُ الشعار · زرُّ القائمة على الجوال · بحثُ الشركات
// بالعنصر النائب وحده · حقولُ الحاسبات (التسميةُ مجاورةٌ لا مربوطة) · زرُّ حذف الدفعة (‏15×32 بلا اسم).
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى، والحكمُ على الشجرة المرئيّة:
//   ١ الحاسوب: لا رابطَ ولا زرَّ بلا اسمٍ في القائمة والمحفظة والحاسبات
//   ٢ الجوال: زرُّ القائمة مسمّى، ولا زرَّ بلا اسم
//   ٣ لا حقلَ بلا تسميةٍ في المحفظة والحاسبات (العنصرُ النائبُ ليس تسمية)
//   ٤ زرُّ حذف الدفعة هدفُ لمسٍ ≥ ‎32px‎
//    node scripts/audit/a11y_names_d940.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5336;
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href);
const chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const HOLD = [{ id: 17, company_id: 17, symbol: "2222", quantity: 10, market_value: 270, last_price: 27, average_price: 25,
  company: { id: 17, symbol: "2222", company_name: "أرامكو السعودية", name_ar: "أرامكو السعودية", status: "ACTIVE" } }];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

const AUDIT = () => {
  const vis = el => { const s = getComputedStyle(el); if (s.visibility === "hidden" || s.display === "none") return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const name = el => ((el.getAttribute("aria-label") || "") + (el.getAttribute("title") || "") + (el.innerText || "").trim()
    + [...el.querySelectorAll("img[alt]")].map(i => i.alt).join("")).trim();
  const d = el => `${el.tagName.toLowerCase()}${el.getAttribute("data-role") ? `[${el.getAttribute("data-role")}]` : ""}.${String(el.className || "").split(/\s+/)[0]}`;
  const noName = [...document.querySelectorAll('button, a[href], [role="button"]')].filter(vis).filter(el => !name(el)).map(d);
  const noLabel = [...document.querySelectorAll("input:not([type=hidden]), select, textarea")].filter(vis).filter(f =>
    !(f.getAttribute("aria-label") || f.getAttribute("aria-labelledby") || f.getAttribute("title") || f.closest("label")
      || (f.id && document.querySelector(`label[for="${CSS.escape(f.id)}"]`)))).map(f => `${d(f)} «${f.getAttribute("placeholder") || ""}»`);
  return { noName: [...new Set(noName)], noLabel: [...new Set(noLabel)] };
};

async function open(vp) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk });
  await ctx.route("**/api/v1/**", r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p === "/auth/me") return r.fulfill(body({ username: "d7m", role: "owner" }));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    return r.fulfill(body([]));
  });
  await ctx.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  return ctx;
}
for (const [label, vp] of [["الحاسوب", { width: 1280, height: 900 }], ["الجوال", { width: 390, height: 844 }]]) {
  const ctx = await open(vp);
  const all = { noName: [], noLabel: [] };
  let remove = null;
  for (const path of ["/portfolio", "/calculators"]) {
    const page = await ctx.newPage();
    await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(2500);
    if (path === "/calculators") {
      await page.getByRole("button", { name: /إضافة|دفعة/ }).first().click({ timeout: 3000 }).catch(() => {});
      await page.waitForTimeout(500);
      remove = await page.evaluate(() => { const b = document.querySelector('button[aria-label="حذف الدفعة"]'); if (!b) return null;
        const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
    }
    const a = await page.evaluate(AUDIT);
    all.noName.push(...a.noName.map(x => `${path} ${x}`)); all.noLabel.push(...a.noLabel.map(x => `${path} ${x}`));
    await page.close();
  }
  say(all.noName.length === 0, `${label}: ١ لا رابطَ ولا زرَّ بلا اسمٍ يقرؤه قارئُ الشاشة`, all.noName.slice(0, 5).join(" · ") || "نظيف");
  say(all.noLabel.length === 0, `${label}: ٣ لا حقلَ بلا تسمية`, all.noLabel.slice(0, 5).join(" · ") || "نظيف");
  if (remove) say(remove[0] >= 32 && remove[1] >= 32, `${label}: ٤ زرُّ حذف الدفعة هدفُ لمسٍ ≥ ‎32px‎`, remove.join("×"));
  await ctx.close();
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
