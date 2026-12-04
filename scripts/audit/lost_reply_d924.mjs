// ─────────────────────────────────────────────────────────────────────────
// ‏D924 (التدقيق F-51): حفظٌ انقطع ردُّه كانت نافذتُه تقول «حدث خطأ، حاول مرة أخرى» — والخادمُ ربما حفظه.
// فيضغط المالكُ «تأكيد» ثانيةً فتتكرّر العمليةُ أو الإيداع. ولا يُحدَّث شيءٌ على الشاشة فلا يرى أنها حُفظت.
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى، ويُقطع اتّصالُ الحفظ بعد إرساله:
//   ١ نافذةُ المعاملة: الانقطاعُ يُقال كما هو («ربما سُجّلت … راجعها قبل أن تعيد») لا «حاول مرة أخرى»، والنافذةُ باقية
//   ٢ وبعده يُعاد جلبُ المراكز والسيولة فيظهر ما حُفظ
//   ٣ وسببُ الخادم النصّيُّ يُقال كما كان (400) — وتفصيلُ تحقّقٍ قائمةً (422) لا يُسقط الصفحة: يُقال البديل
//   ٤ نافذةُ السيولة: إيداعٌ انقطع ردُّه ⇒ الرسالةُ نفسُها ويُعاد جلبُ الكشف
//   ٥ حذفٌ يرفضه الخادمُ بسببٍ (عمليةٌ أو حركةٌ نقديّة) ⇒ يُقال السببُ تحت السجلّ — كان صامتاً
//   ٦ والرسالةُ تظهر بانسيابٍ، وتسكن لمن يطلب تقليلَ الحركة
//    SHOTS=dir node scripts/audit/lost_reply_d924.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, mkdirSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5324;
const SHOTS = process.env.SHOTS || "";
if (SHOTS) mkdirSync(SHOTS, { recursive: true });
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
  current_weight: 17.5, target_weight: 25, reinvest_share: 446.6, liquidity_share: 23300, sharia_status: "pure" }],
  reinvestment_pool: 1786.4, fresh_cash: 28213.6, available_cash: 30000, investable: 36400 };
const HIST = [{ kind: "tx", id: 5, label: "شراء", company: "مصرف الراجحي", date: "2026-12-01T10:00:00Z", amount: -640 },
  { kind: "ledger", id: 7, label: "إيداع", company: null, date: "2026-11-20T10:00:00Z", amount: 500 }];
const WHY_TX = "حذف هذه العملية يجعل عملية البيع رقم 12 تبيع أسهماً غير مملوكة في تاريخها، فتُقصّ كميتها ويتغيّر ربحها المحقّق.";
const WHY_LEDGER = "حذف هذا الإيداع يخصم 500.00 والمتاح 120.00 فقط. أُنفق جزءٌ منه في عمليات لاحقة.";
const LIST_422 = [{ type: "float_parsing", loc: ["body", "shares"], msg: "Input should be a valid number", input: "x" }];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

for (const [label, vp] of [["الحاسوب", { width: 1366, height: 900 }], ["الجوال · تقليلُ الحركة", { width: 390, height: 844 }]]) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk, reducedMotion: desk ? "no-preference" : "reduce" });
  const page = await ctx.newPage();
  const errs = [], gets = [];
  const plan = { tx: [], cash: [] };          // ما يُفعل بكلّ حفظٍ بالترتيب: abort · 400 · 422 · ok
  page.on("pageerror", e => errs.push(String(e.message || e)));
  page.on("dialog", d => d.type() === "prompt" ? d.accept("تصحيح") : d.accept());
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = r.request().method();
    if (m === "GET") gets.push(p);
    const act = (k, okData) => {
      const a = plan[k].shift() || "ok";
      if (a === "abort") return r.abort("connectionreset");
      if (a === "400") return r.fulfill(body("سببٌ من الخادم: لا تكفي السيولة لهذه العملية.", 400));
      if (a === "422") return r.fulfill(body(LIST_422, 422));
      return r.fulfill(body(okData));
    };
    if (p === "/transactions/funding-preview") {
      const q = Number(u.searchParams.get("quantity")), px = Number(u.searchParams.get("price"));
      return r.fulfill(body({ reinvest_qty: 0, liquidity_qty: q, reinvest_amount: 0, liquidity_amount: +(q * px).toFixed(2), company_share: 0, headroom: 0 }));
    }
    if (p === "/transactions" && m === "POST") return act("tx", { id: 9, split: null });
    if (p === "/cash/deposit" && m === "POST") return act("cash", { id: 3 });
    if (p === "/cash/history") return r.fulfill(body(HIST));
    if (m === "DELETE" && p.startsWith("/transactions/")) return r.fulfill(body(WHY_TX, 422));
    if (m === "DELETE" && p.startsWith("/cash/ledger/")) return r.fulfill(body(WHY_LEDGER, 422));
    if (p === "/holdings") return r.fulfill(body([HOLD]));
    if (p === "/holdings/1") return r.fulfill(body(HOLD));
    if (p === "/allocation") return r.fulfill(body(ALLOC));
    if (p === "/cash") return r.fulfill(body({ available_cash: 30000, total_cash: 30000 }));
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);

  // ١–٣ نافذةُ المعاملة
  await page.locator('button[title="شراء/بيع"]:visible').first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(700);
  const modal = page.locator(".modal-box, [role=dialog]").last();
  const nums = modal.locator('input[inputmode="decimal"], input[inputmode="numeric"]');
  await nums.nth(0).fill("10");
  await nums.nth(1).fill("64");
  await page.waitForTimeout(1200);
  const confirm = modal.locator("button.btn-primary").first();
  const errLine = modal.locator('[data-role="save-error"]');
  plan.tx = ["abort", "400", "422", "ok"];
  const before = gets.filter(g => g === "/holdings" || g === "/cash").length;
  await confirm.click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const lost = (await errLine.textContent().catch(() => "")) || "";
  const after = gets.filter(g => g === "/holdings" || g === "/cash").length;
  const stillOpen = await modal.isVisible().catch(() => false);
  if (SHOTS) await modal.screenshot({ path: join(SHOTS, `lost_reply_${vp.width}.png`) }).catch(() => {});
  const anim = await errLine.evaluate(el => getComputedStyle(el).animationName).catch(() => "?");
  say(/انقطع الاتصال/.test(lost) && /ربما سُجّلت/.test(lost) && !/حاول مرة أخرى/.test(lost) && stillOpen,
      `${label}: ١ حفظُ معاملةٍ انقطع ردُّه ⇒ يُقال «ربما سُجّلت — راجعها قبل أن تعيد» لا «حاول مرة أخرى»، والنافذةُ باقية`, lost.slice(0, 90));
  say(after > before, `${label}: ٢ وبعده يُعاد جلبُ المراكز والسيولة فيظهر ما حُفظ`, `${before} ⇐ ${after}`);
  await confirm.click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const t400 = (await errLine.textContent().catch(() => "")) || "";
  await confirm.click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const t422 = (await errLine.textContent().catch(() => "")) || "";
  say(/سببٌ من الخادم/.test(t400) && /حدث خطأ/.test(t422) && errs.length === 0,
      `${label}: ٣ سببُ الخادم النصّيُّ يُقال كما كان، وتفصيلُ تحقّقٍ قائمةً لا يُسقط الصفحة`, `${t400.slice(0, 40)} | ${t422.slice(0, 40)} | ${errs[0] || ""}`);
  await confirm.click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const closed = !(await modal.isVisible().catch(() => false)) || !(await confirm.isVisible().catch(() => false));
  say(closed, `${label}: والحفظُ الناجحُ يُغلق النافذةَ كما كان`);

  // ٤ نافذةُ السيولة
  if (!closed) await page.keyboard.press("Escape").catch(() => {});
  await page.waitForTimeout(400);
  await page.locator('button[aria-label="السيولة"]:visible').first().click({ timeout: 8000 }).catch(() => {});
  await page.waitForTimeout(900);
  const cm = page.locator(".modal-box, [role=dialog]").last();
  await cm.locator('input[inputmode="decimal"], input[inputmode="numeric"]').first().fill("500").catch(() => {});
  plan.cash = ["abort"];
  const hb = gets.filter(g => g === "/cash/history" || g === "/cash").length;
  await cm.getByRole("button", { name: "تأكيد" }).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const ct = (await cm.locator('[data-role="save-error"]').textContent().catch(() => "")) || "";
  const ha = gets.filter(g => g === "/cash/history" || g === "/cash").length;
  say(/ربما سُجّلت/.test(ct) && ha > hb, `${label}: ٤ إيداعٌ انقطع ردُّه ⇒ الرسالةُ نفسُها ويُعاد جلبُ الكشف والسيولة`, `${ct.slice(0, 50)} · ${hb} ⇐ ${ha}`);
  const trash = cm.locator("button:has(svg.lucide-trash2), button:has(svg.lucide-trash-2)");
  await trash.nth(0).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const d1 = (await cm.locator('[data-role="delete-error"]').textContent().catch(() => "")) || "";
  await trash.nth(1).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(900);
  const d2 = (await cm.locator('[data-role="delete-error"]').textContent().catch(() => "")) || "";
  say(/تبيع أسهماً غير مملوكة/.test(d1) && /أُنفق جزءٌ منه/.test(d2) && !/تبيع أسهماً/.test(d2),
      `${label}: ٥ حذفٌ يرفضه الخادمُ ⇒ يُقال سببُه تحت السجلّ (عمليةٌ ثمّ حركةٌ نقديّة) — لا صمت`, `${d1.slice(0, 40)} | ${d2.slice(0, 40)}`);
  say(desk ? anim === "fadeUp" : anim === "none", `${label}: ٦ الرسالةُ تظهر بانسيابٍ وتسكن لمن يطلب تقليلَ الحركة`, anim);
  say(errs.length === 0, `${label}: لا خطأ في الصفحة`, errs[0] || "");
  await ctx.close();
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
