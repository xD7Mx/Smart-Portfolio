// ─────────────────────────────────────────────────────────────────────────
// ‏D927 (التدقيق F-57): رفضُ الخادم كان صامتاً في موضعين — يصل سببُه بالعربية ولا يُرى، فيظنّ المالكُ أن ما فعله تمّ:
//   · حفظُ «تاريخ بداية المشروع» (‏400 «تاريخ غير صالح أو في المستقبل») — ومنه يُحسب العائدُ المركّب
//   · مبدّلُ المحافظ: الحذفُ (‏422 «لا يمكن حذف المحفظة الوحيدة») والإنشاءُ والتسمية
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى:
//   ١ الإعدادات ← عام: رفضُ حفظ التاريخ يُقال تحت الحقل، ولا تظهر «حُفظ»
//   ٢ المحافظ: رفضُ الحذف يُقال تحت القائمة، والإنشاءُ المرفوضُ كذلك (والمحاولةُ الجديدة تمحو رسالةَ ما قبلها)
//    node scripts/audit/silent_refusal_d927.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5326;
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href);
const chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const body = (data, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(status === 200 ? { success: true, data } : { detail: data }) });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const WHY_DATE = "تاريخ غير صالح أو في المستقبل.";
const WHY_DEL = "لا يمكن حذف المحفظة الوحيدة — أنشئ محفظة أخرى أولاً.";
const WHY_NEW = "اسم المحفظة مطلوب";
const PFS = [{ id: 1, name: "الرئيسيّة", color: "#3b82f6", is_default: true }, { id: 2, name: "النموّ", color: "#10b981", is_default: false }];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

for (const [label, vp] of [["الحاسوب", { width: 1366, height: 900 }], ["الجوال", { width: 390, height: 844 }]]) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  page.on("dialog", d => d.accept());
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = r.request().method();
    if (p === "/settings/project-start" && m === "POST") return r.fulfill(body(WHY_DATE, 400));
    if (p === "/settings/project-start") return r.fulfill(body({ start_date: "2026-09-06" }));
    if (p === "/portfolios" && m === "GET") return r.fulfill(body(PFS));
    if (p.startsWith("/portfolios/") && m === "DELETE") return r.fulfill(body(WHY_DEL, 422));
    if (p === "/portfolios" && m === "POST") return r.fulfill(body(WHY_NEW, 422));
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });

  // ١ تاريخُ بداية المشروع
  await page.goto(`http://localhost:${PORT}/settings?section=general`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);
  const card = page.locator(".card").filter({ hasText: "تاريخ بداية المشروع" }).first();
  await card.getByRole("button", { name: "حفظ" }).click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(900);
  const t1 = ((await card.locator('[data-role="save-error"]').textContent({ timeout: 3000 }).catch(() => "")) || "").trim();
  const saidOk = await card.getByText("تم حفظ").count().catch(() => 0);
  say(t1.includes(WHY_DATE) && !saidOk, `${label}: ١ رفضُ حفظ تاريخ البداية يُقال تحت الحقل — لا صمت ولا «حُفظ»`, t1 || "—");

  // ٢ المحافظ
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);
  await page.locator('button[title="الرئيسيّة"]:visible').first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(500);
  await page.locator('button[title="حذف المحفظة"]:visible').first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const t2 = ((await page.locator('[data-role="portfolio-error"]').first().textContent({ timeout: 3000 }).catch(() => "")) || "").trim();
  await page.getByRole("button", { name: "إنشاء محفظة" }).first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(300);
  await page.locator('input[placeholder="اسم المحفظة"]').first().fill("تجربة").catch(() => {});
  await page.getByRole("button", { name: "إنشاء", exact: true }).first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const t3 = ((await page.locator('[data-role="portfolio-error"]').first().textContent({ timeout: 3000 }).catch(() => "")) || "").trim();
  say(t2.includes("لا يمكن حذف المحفظة الوحيدة") && t3.includes(WHY_NEW) && !t3.includes("لا يمكن حذف"),
      `${label}: ٢ رفضُ حذف محفظةٍ وإنشائها يُقال تحت القائمة، والمحاولةُ الجديدة تمحو رسالةَ ما قبلها`, `${t2.slice(0, 40) || "—"} | ${t3 || "—"}`);
  say(errs.length === 0, `${label}: لا خطأ في الصفحة`, errs[0] || "");
  await ctx.close();
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
