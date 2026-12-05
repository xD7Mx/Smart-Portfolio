// ─────────────────────────────────────────────────────────────────────────
// D879 — الحساباتُ في المتصفّح: الحسابُ الآخر لا يرى ما للمالك، ولوحةُ المالك ترسم في المظهرين، وشريطُ العرض يعيده.
//   SHOT_DIR=/path node scripts/audit/accounts_ui_d879.mjs   ← يحفظ صوراً (اختياريّ)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5239;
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
const browser = await chromium.launch({ executablePath: CHROME });

const ACCOUNTS = {
  accounts: [
    { id: 1, username: "d7m", role: "owner", is_active: true },
    { id: 2, username: "guest1", role: "member", display_name: "ضيف", is_active: true, created_at: "2026-12-02T10:00:00Z",
      last_login_at: "2026-12-02T12:00:00Z", stats: { portfolios: 1, holdings: 3, transactions: 7, db_bytes: 9 * 1024 * 1024 } },
    { id: 3, username: "old2", role: "member", is_active: false, created_at: "2026-12-01T10:00:00Z", last_login_at: null,
      stats: { portfolios: 1, holdings: 0, transactions: 0, db_bytes: 8 * 1024 * 1024 } },
  ],
  config: { signup_open: true, max_members: 5 }, used: 2, hard_max: 10, signup_open_now: true,
};

async function ctxFor({ role = "owner", theme = "light", view = false, width = 1280, height = 900, meRaw = undefined } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  const page = await ctx.newPage();
  const seen = [], errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  page.on("request", r => { const u = r.url(); if (u.includes("/api/")) seen.push(new URL(u).pathname); });
  await page.route("**/api/v1/**", r => {
    const u = r.request().url();
    const ok = d => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: d }) });
    // كالخادم: توكنُ العرض يُجيب بالحساب المعروض (عضوٌ · قراءةٌ فقط) — لا بالمالك
    const viewing = (r.request().headers()["authorization"] || "") === "Bearer view-tok";
    if (u.includes("/auth/me")) {
      if (meRaw === 500) return r.fulfill({ status: 500, contentType: "application/json", body: '{"detail":"x"}' });
      if (meRaw !== undefined) return ok(meRaw);                     // ردٌّ تالفٌ أو فارغ — لا دورَ فيه
      return ok(viewing ? { username: "guest1", role: "member", view: true } : { username: role === "owner" ? "d7m" : "guest1", role });
    }
    if (u.endsWith("/auth/accounts")) return ok(ACCOUNTS);
    if (u.includes("/auth/accounts/2/view")) return ok({ access_token: "view-tok", username: "guest1" });
    return ok([]);
  });
  await page.addInitScript(([t, v]) => {
    try {
      if (!sessionStorage.getItem("d879-init")) {
        sessionStorage.setItem("d879-init", "1");
        localStorage.setItem("sp_token", "owner-or-member");
        localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: t }, version: 99 }));
        if (v) { sessionStorage.setItem("sp_view_token", "view-tok"); sessionStorage.setItem("sp_view_user", "guest1"); }
      }
    } catch { /* */ }
  }, [theme, view]);
  return { ctx, page, seen, errs };
}
// ‏D880 (قِيس): الأرضيّةُ الممزوجة (‏color-mix) تُقرأ «color(srgb 0.99 0.99 0.99)» بمقياس 0–1 لا 0–255 — قراءتُها 0–255
//   جعلت الأبيضَ أسودَ فأعطت تباينَ 2.4 لنصٍّ تباينُه 8.8. فالصيغتان تُقرآن هنا كلٌّ بمقياسه.
const lum = c => {
  const m = c.match(/[\d.]+/g).map(Number);
  const scale = /^color\(srgb/.test(c) ? 1 : 255;
  const [r, g, b] = m.slice(0, 3).map(v => { v /= scale; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const bgOf = el => { let e = el; while (e) { const c = getComputedStyle(e).backgroundColor; if (c && !/rgba\(0, 0, 0, 0\)|transparent/.test(c)) return c; e = e.parentElement; } return "rgb(255,255,255)"; };

{ // ١ الحسابُ الآخر: لا صفحاتِ المالك، ولا مختبرَ الأبحاث، ولا أقسامَ الإعدادات الحسّاسة
  const { ctx, page, errs } = await ctxFor({ role: "member" });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load" });
  await page.waitForTimeout(2500);
  const hrefs = await page.evaluate(() => [...document.querySelectorAll("nav a[href]")].map(a => a.getAttribute("href")));
  // ‏D887 (المالك 2026-12-03): «التقارير» لكلّ حساب — من قاعدته وحده؛ والمكتبةُ للمالك.
  // ‏D934 (المالك 2026-12-05: «الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء»): «تحليل الذكاء» له — «الفرص» وحدها
  say(hrefs.includes("/portfolio") && hrefs.includes("/reports") && hrefs.includes("/ai") && !hrefs.includes("/library"),
      "١ القائمةُ للحساب الآخر بلا المكتبة — وفيها «التقارير» (‏D887) و«تحليل الذكاء» (‏D934)", hrefs.join(" "));
  await page.goto(`http://localhost:${PORT}/library`, { waitUntil: "load" });
  await page.waitForTimeout(2000);
  say(new URL(page.url()).pathname === "/portfolio", "١ وفتحُ صفحةٍ للمالك برابطها يعيده إلى المحفظة", page.url());
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load" });
  await page.waitForTimeout(2000);
  const tabs = await page.evaluate(() => [...document.querySelectorAll('[data-role="room-tab"]')].map(b => b.textContent.trim()));
  // ‏D935 (المالك 2026-12-05: «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط»): «صقري» للحساب الآخر مكانَ المختبر — والمختبرُ (صقرُ المالك) مغلق
  say(tabs.length === 2 && tabs.some(t => t.includes("صقري")) && !tabs.join().includes("مختبر"),
      "١ وغرفةُ التداول بلا «مختبر الأبحاث» (صقر المالك) — وفيها «صقري» (‏D935)", tabs.join(" | "));
  await page.goto(`http://localhost:${PORT}/settings`, { waitUntil: "load" });
  await page.waitForTimeout(1500);
  const secs = await page.evaluate(() => [...document.querySelectorAll("nav button[aria-pressed]")].map(b => b.textContent.trim()));
  say(secs.length > 0 && !secs.some(s => /الحسابات|الأمان|النسخ|تلغرام|Telegram|الربط/.test(s)),
      "١ والإعداداتُ بما يخصّه وحده — لا الحساباتُ ولا الأمانُ ولا النسخُ ولا التلغرام", secs.join(" | "));
  const bot = await page.locator(".chat-fab").count();   // فقاعةُ «صقر» العائمة — للمالك وحده
  say(bot === 0 && errs.length === 0, "١ ولا مساعدَ ذكاءٍ عائم، وبلا خطأٍ في الصفحات", errs.slice(0, 2).join(" | "));
  await ctx.close();
}

for (const theme of ["light", "dark"]) { // ٢ لوحةُ المالك في المظهرين
  const { ctx, page, errs } = await ctxFor({ role: "owner", theme });
  await page.goto(`http://localhost:${PORT}/settings?section=accounts`, { waitUntil: "load" });
  await page.locator('[data-role="accounts-panel"] .acc-item').first().waitFor({ timeout: 15000 });
  await page.evaluate(t => document.documentElement.classList.toggle("light", t === "light"), theme);
  await page.waitForTimeout(600);
  if (SHOT) await page.screenshot({ path: join(SHOT, `accounts-${theme}.png`), fullPage: true });
  const m = await page.evaluate(bg => {
    const BG = new Function("return " + bg)();
    const items = [...document.querySelectorAll(".acc-item")];
    const name = items[0]?.querySelector(".acc-name b"), meta = items[0]?.querySelector(".acc-meta");
    const btns = [...document.querySelectorAll(".acc-actions button")].map(b => b.getBoundingClientRect().height);
    return { n: items.length, owner: items.some(i => i.textContent.includes("d7m")),
             name: name && [getComputedStyle(name).color, BG(name)], meta: meta && [getComputedStyle(meta).color, BG(meta)],
             minBtn: Math.min(...btns), stats: items[0]?.querySelectorAll(".acc-stats dd").length,
             off: items[1]?.dataset.active, hs: document.documentElement.scrollWidth - innerWidth };
  }, bgOf.toString());
  say(m.n === 2 && !m.owner && m.stats === 4 && m.off === "0", `٢ [${theme}] اللوحةُ ترسم الحسابين بأرقامهما — والمالكُ ليس منها، والموقوفُ موسوم`, JSON.stringify(m));
  say(ratio(...m.name) >= 12 && ratio(...m.meta) >= 4.5 && m.minBtn >= 32 && m.hs <= 0,
      `٢ [${theme}] الاسمُ ≥ ١٢:١ والتفاصيلُ ≥ ٤٫٥:١ وأهدافُ اللمس ≥ ٣٢ — بلا تمريرٍ أفقيّ`,
      `${ratio(...m.name).toFixed(1)} · ${ratio(...m.meta).toFixed(1)} · ${m.minBtn}`);
  const fab = await page.locator(".chat-fab").count();     // ضابطٌ إيجابيّ: الفقاعةُ موجودةٌ للمالك — فغيابُها عند العضو ليس صدفة
  say(errs.length === 0 && fab === 1, `٢ [${theme}] بلا خطأٍ في الصفحة — وفقاعةُ «صقر» حاضرةٌ للمالك`, errs.slice(0, 2).join(" | ") + ` fab=${fab}`);
  await ctx.close();
}

{ // ٣ «عرض» يفتح حسابَه بشريطٍ واضح، و«إنهاء العرض» يعيد المالكَ ولا يمسّ جلستَه
  const { ctx, page } = await ctxFor({ role: "owner" });
  await page.goto(`http://localhost:${PORT}/settings?section=accounts`, { waitUntil: "load" });
  await page.locator(".acc-actions button", { hasText: "عرض" }).first().click();
  await page.waitForURL(/\/portfolio/, { timeout: 10000 });
  await page.waitForTimeout(1500);
  const b = await page.evaluate(() => ({ tok: sessionStorage.getItem("sp_view_token"), own: localStorage.getItem("sp_token"),
                                         banner: document.querySelector('[data-role="view-banner"]')?.textContent || "" }));
  if (SHOT) await page.screenshot({ path: join(SHOT, "accounts-view.png") });
  const vh = await page.evaluate(() => [...document.querySelectorAll("nav a[href]")].map(a => a.getAttribute("href")));
  say(vh.includes("/portfolio") && vh.includes("/ai") && !vh.includes("/library") && (await page.locator(".chat-fab").count()) === 0,
      "٣ وفي العرض يرى المالكُ ما يراه صاحبُ الحساب نفسُه — بلا صفحات المالك ولا «صقر»", vh.join(" "));
  say(b.tok === "view-tok" && b.own === "owner-or-member" && b.banner.includes("guest1") && b.banner.includes("قراءةٌ فقط"),
      "٣ «عرض» يفتح حسابَ الضيف بشريط «تعرض حساب guest1 — قراءةٌ فقط»، وتوكنُ المالك محفوظٌ كما هو", JSON.stringify(b));
  await page.locator('[data-role="view-banner"] button').click();
  await page.waitForURL(/\/settings/, { timeout: 10000 });
  await page.waitForTimeout(800);
  const e = await page.evaluate(() => ({ tok: sessionStorage.getItem("sp_view_token"), own: localStorage.getItem("sp_token"),
                                         banner: !!document.querySelector('[data-role="view-banner"]') }));
  say(e.tok === null && e.own === "owner-or-member" && !e.banner, "٣ و«إنهاء العرض» يعيده إلى لوحته بجلسته هو", JSON.stringify(e));
  await ctx.close();
}

{ // ٥ ‏D880 (المالك: «لو قرّرتُ أعطيه نسخةً من عندي بمزاجي»): «نسخ محفظة إليه» من اللوحة — اختيارٌ فنسخٌ فرسالةٌ بأعدادها
  const { ctx, page, errs } = await ctxFor({ role: "owner" });
  let posted = null;
  const okj = d => ({ status: 200, contentType: "application/json", body: JSON.stringify(d) });
  await page.route("**/api/v1/auth/accounts/source-portfolios", r => r.fulfill(okj({ success: true,
    data: [{ id: 7, name: "محفظة النموّ", holdings: 3, transactions: 7, is_archived: false }] })));
  await page.route("**/api/v1/auth/accounts/2/copy", r => { posted = r.request().postDataJSON();
    return r.fulfill(okj({ success: true, message: "نُسخت «محفظة النموّ» — المراكز 3 · المعاملات 7", data: { portfolio_id: 2 } })); });
  await page.goto(`http://localhost:${PORT}/settings?section=accounts`, { waitUntil: "load" });
  await page.locator(".acc-item").first().waitFor({ timeout: 15000 });
  await page.locator(".acc-item").first().locator(".acc-actions button", { hasText: "نسخ محفظة إليه" }).click();
  await page.locator(".acc-form .sp-select").click();
  await page.locator('[role="option"]', { hasText: "محفظة النموّ" }).click();
  const note = await page.evaluate(bg => {
    const BG = new Function("return " + bg)(); const n = document.querySelector(".acc-note");
    return n ? [n.textContent, getComputedStyle(n).color, BG(n), parseFloat(getComputedStyle(n).fontSize)] : null;
  }, bgOf.toString());
  await page.locator(".acc-form button", { hasText: "انسخ" }).click();
  await page.waitForTimeout(1200);
  const msg = await page.evaluate(() => document.querySelector('[data-role="accounts-panel"] [role="status"]')?.textContent || "");
  if (SHOT) await page.screenshot({ path: join(SHOT, "accounts-copy.png") });
  say(JSON.stringify(posted) === JSON.stringify({ portfolio_id: 7 }) && msg.includes("نُسخت") && errs.length === 0,
      "٥ «نسخ محفظة إليه»: يُختار المصدرُ من محافظ المالك، ويُرسَل رقمُه وحده، وتظهر رسالةُ النسخ بأعدادها", `${JSON.stringify(posted)} · ${msg}`);
  say(!!note && /لا تُنسخ ملاحظاتُك/.test(note[0]) && ratio(note[1], note[2]) >= 4.5 && note[3] >= 9.5,
      "٥ والنموذجُ يقول ما يُنسخ وما لا يُنسخ — بتباينٍ ≥ ٤٫٥:١", note ? `${ratio(note[1], note[2]).toFixed(1)} · ${note[3]}px` : "لا سطر");
  await ctx.close();
}

// ٤ ‏D879 (قِيس في اللجنة): ردُّ «من أنا؟» الفارغُ أو التالفُ أو المتعطّل لا يجعل المالكَ عضواً — صفحاتُه و«صقر» باقية.
//    كان «كلُّ ما ليس مالكاً عضو» فأخفى ردٌّ فارغٌ صقرَ والمختبرَ والذكاءَ والتقاريرَ عن المالك (سقطت بها عشرةُ فحوصٍ للواجهة).
for (const [label, raw] of [["قائمةٌ فارغة", []], ["كائنٌ بلا دور", {}], ["خطأُ خادم", 500]]) {
  const { ctx, page } = await ctxFor({ role: "owner", meRaw: raw });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load" });
  await page.waitForTimeout(2500);
  const hrefs = await page.evaluate(() => [...document.querySelectorAll("nav a[href]")].map(a => a.getAttribute("href")));
  const fab = await page.locator(".chat-fab").count();
  say(["/library", "/ai", "/reports"].every(h => hrefs.includes(h)) && fab === 1,
      `٤ ردُّ «من أنا؟» ${label} ⇒ يبقى المالكُ مالكاً: صفحاتُه و«صقر» ظاهرة`, hrefs.join(" ") + ` fab=${fab}`);
  await ctx.close();
}

await browser.close();
stop();
console.log(fail ? "\nالنتيجة: عطب ✖" : "\nالنتيجة: نظيف ✔");
process.exit(fail);
