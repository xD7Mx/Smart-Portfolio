// ─────────────────────────────────────────────────────────────────────────
// ‏D925 (التدقيق F-55): «اليوم» في نماذج الإدخال كان تاريخَ التوقيت العالميّ لا تقويمَ الرياض.
// فبين منتصف الليل والثالثة فجراً بتوقيت المالك يقترح نموذجُ العملية والإيداع **أمسِ**، ويمنع حدُّه الأعلى اختيارَ اليوم،
// ويقف كشفُ الحساب عند أمس — فتُسجَّل عمليةُ الواحدة ليلاً في اليوم السابق بصمت. والخادمُ يحكم بتقويم الرياض.
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى، والساعةُ مثبَّتةٌ على ‎2026-12-04T22:30Z‎ (الواحدة والنصف فجرَ الخامس بالرياض)،
// في جهازٍ بتوقيت الرياض وآخرَ بالتوقيت العالميّ (المالكُ مسافراً):
//   ١ نافذةُ المعاملة: التاريخُ المقترح 05/12/2026، واليومُ الخامس قابلٌ للاختيار، والمحفوظُ ‎2026-12-05‎
//   ٢ نافذةُ السيولة: الإيداعُ بتاريخ اليوم ‎2026-12-05‎
//   ٣ كشفُ الحساب يمتدّ إلى اليوم ‎2026-12-05‎
//   ٤ وظهراً (‎12:00Z‎) كما كان: ‎2026-12-04‎
//    node scripts/audit/riyadh_date_d925.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5325;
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

const CO = { id: 1, symbol: "1120", name_ar: "مصرف الراجحي", name: "Al Rajhi", sector: "البنوك", status: "ACTIVE" };
const HOLD = { id: 1, company_id: 1, company: CO, symbol: "1120", total_shares: 100, quantity: 100, last_price: 64, current_value: 6400,
  market_value: 6400, average_cost: 50, invested_amount: 5000, total_dividends_received: 0, unrealized_gain: 1400 };
const ALLOC = { items: [{ company_id: 1, symbol: "1120", name: "مصرف الراجحي", last_price: 64, quantity: 100, market_value: 6400,
  current_weight: 17.5, target_weight: 25, reinvest_share: 0, liquidity_share: 23300, sharia_status: "pure" }],
  reinvestment_pool: 0, fresh_cash: 30000, available_cash: 30000, investable: 36400 };

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function run(label, tz, iso, want, vp) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk, timezoneId: tz });
  const page = await ctx.newPage();
  await page.clock.setFixedTime(new Date(iso));
  const errs = [], posts = { tx: [], cash: [] }, stmt = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = r.request().method();
    if (p === "/transactions/funding-preview") {
      const q = Number(u.searchParams.get("quantity")), px = Number(u.searchParams.get("price"));
      return r.fulfill(body({ reinvest_qty: 0, liquidity_qty: q, reinvest_amount: 0, liquidity_amount: +(q * px).toFixed(2), company_share: 0, headroom: 0 }));
    }
    if (p === "/transactions" && m === "POST") { posts.tx.push(JSON.parse(r.request().postData() || "{}")); return r.fulfill(body({ id: 9, split: null })); }
    if (p === "/cash/deposit" && m === "POST") { posts.cash.push(JSON.parse(r.request().postData() || "{}")); return r.fulfill(body({ id: 3 })); }
    if (p === "/cash/statement") { stmt.push(u.searchParams.get("date_to")); return r.fulfill(body({ opening: 0, closing: 0, rows: [] })); }
    if (p === "/holdings") return r.fulfill(body([HOLD]));
    if (p === "/holdings/1") return r.fulfill(body(HOLD));
    if (p === "/allocation") return r.fulfill(body(ALLOC));
    if (p === "/cash") return r.fulfill(body({ available_cash: 30000, total_cash: 30000 }));
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);
  const shown = want.split("-").reverse().join("/");

  // ١ نافذةُ المعاملة
  await page.locator('button[title="شراء/بيع"]:visible').first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(700);
  const modal = page.locator(".modal-box, [role=dialog]").last();
  const dateBtn = modal.locator('button[aria-haspopup="dialog"]').first();
  const txShown = ((await dateBtn.textContent({ timeout: 5000 }).catch(() => "")) || "").trim();
  await dateBtn.click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(300);
  const day = Number(want.slice(8, 10));
  const dayBtn = modal.locator(".date-day").filter({ hasText: new RegExp(`^${day}$`) }).first();
  const dayOk = await dayBtn.isEnabled({ timeout: 3000 }).catch(() => false);
  await page.keyboard.press("Escape").catch(() => {});
  const nums = modal.locator('input[inputmode="decimal"], input[inputmode="numeric"]');
  await nums.nth(0).fill("10").catch(() => {});
  await nums.nth(1).fill("64").catch(() => {});
  await page.waitForTimeout(1200);
  await modal.locator("button.btn-primary").first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const sent = posts.tx[0]?.transaction_date;
  say(txShown.includes(shown) && dayOk && sent === want,
      `${label}: ١ نافذةُ المعاملة تقترح ${shown}، واليومُ قابلٌ للاختيار، والمحفوظُ ${want}`, `المعروض ${txShown || "—"} · اليوم ${dayOk ? "متاح" : "ممنوع"} · المرسَل ${sent || "—"}`);

  // ٢ نافذةُ السيولة · ٣ كشفُ الحساب
  await page.keyboard.press("Escape").catch(() => {});
  await page.waitForTimeout(300);
  await page.locator('button[aria-label="السيولة"]:visible').first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(900);
  const cm = page.locator(".modal-box, [role=dialog]").last();
  await cm.locator('input[inputmode="decimal"], input[inputmode="numeric"]').first().fill("500").catch(() => {});
  await cm.getByRole("button", { name: "تأكيد" }).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const cd = posts.cash[0]?.date;
  say(cd === want, `${label}: ٢ الإيداعُ بتاريخ اليوم بتقويم الرياض ${want}`, `المرسَل ${cd || "—"}`);
  await cm.getByRole("button", { name: "كشف الحساب" }).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1200);
  say(stmt.includes(want), `${label}: ٣ كشفُ الحساب يمتدّ إلى اليوم ${want}`, `إلى ${stmt.join(", ") || "—"}`);
  say(errs.length === 0, `${label}: لا خطأ في الصفحة`, errs[0] || "");
  await ctx.close();
}

await run("الحاسوب · الرياض · الواحدة والنصف فجراً", "Asia/Riyadh", "2026-12-04T22:30:00Z", "2026-12-05", { width: 1366, height: 900 });
await run("الجوال · مسافرٌ بالتوقيت العالميّ · الواحدة والنصف بالرياض", "UTC", "2026-12-04T22:30:00Z", "2026-12-05", { width: 390, height: 844 });
await run("الحاسوب · ٤ ظهراً كما كان", "Asia/Riyadh", "2026-12-04T12:00:00Z", "2026-12-04", { width: 1366, height: 900 });
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
