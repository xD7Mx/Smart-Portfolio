// ─────────────────────────────────────────────────────────────────────────
// ‏D934 (المالك 2026-12-05): «الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء بدل أن يكون الكلُّ منفرداً».
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى، بحسابٍ آخر (عضو) ثمّ بالمالك:
//   ١ العضو: «تحليل الذكاء» في قائمته، وفيه «محفظتي» من محفظته هو (‏D936) و«الفرص» بفرص السوق — ولا تُطلب حالةُ المزوّد ولا تقريرُ المالك
//   ٢ العضو: «رأي الذكاء بهذا السهم» في صفحة الشركة، ويُعرض الرأي
//   ٣ المالك: التبويبان «محفظتي» · «الفرص» كما كانا
//    node scripts/audit/members_ai_ui_d934.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5334;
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

const OPPS = [{ symbol: "2010", name: "سابك", change_pct: 2.1, governance_score: 74, is_undervalued: true, dividend_yield: 4.2 }];
const OPINION = { verdict: "احتفاظ — السعرُ قرب قيمته العادلة.", points: [{ t: "الربحيةُ مستقرّة", tone: "+" }], sentiment_label: "احتفاظ" };
const HOLD = { id: 17, company_id: 17, symbol: "2222", quantity: 10, market_value: 270, last_price: 27, average_price: 25,
  company: { id: 17, symbol: "2222", company_name: "أرامكو السعودية", name_ar: "أرامكو السعودية", status: "ACTIVE" } };

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(role, vp) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk });
  const page = await ctx.newPage();
  const errs = [], asked = [];
  page.on("pageerror", e => errs.push(String(e.message || e).split("\n")[0]));
  await page.route("**/api/v1/**", r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (p.startsWith("/ai/")) asked.push(p);
    if (p === "/auth/me") return r.fulfill(body({ username: role === "owner" ? "d7m" : "guest1", role }));
    if (p === "/ai/opportunities") return r.fulfill(body(OPPS));
    if (p.startsWith("/ai/stock-opinion/")) return r.fulfill(body(OPINION));
    if (p === "/holdings/17") return r.fulfill(body(HOLD));
    if (p === "/companies/17") return r.fulfill(body(HOLD.company));
    if (p === "/holdings") return r.fulfill(body([HOLD]));
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  return { ctx, page, errs, asked };
}
const tabs = page => page.evaluate(() => [...document.querySelectorAll("nav button[aria-pressed]")].map(b => b.textContent.trim()));

for (const [label, vp] of [["الحاسوب", { width: 1280, height: 900 }], ["الجوال", { width: 390, height: 844 }]]) {
  // ١ العضو: تحليلُ الذكاء
  {
    const { ctx, page, errs, asked } = await open("member", vp);
    await page.goto(`http://localhost:${PORT}/ai`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(2500);
    const t = await tabs(page), url = await page.evaluate(() => location.pathname);
    const mine = await page.locator('[data-role="ai-tab-portfolio"]').count();
    const navAi = await page.evaluate(() => [...document.querySelectorAll("nav a[href]")].some(a => a.getAttribute("href") === "/ai"));
    // ‏D936: «محفظتي» للعضو من محفظته هو — فيُطلب تقييمُها ومخاطرُها ورؤيةُ شركاتها، ولا تُطلب حالةُ المزوّد ولا تقريرُ المالك
    const own = ["/ai/evaluation", "/ai/risk", "/ai/portfolio-insight"].filter(x => asked.includes(x));
    const owner = asked.filter(p => /^\/ai\/(status|report|quota|run)/.test(p));
    await page.locator("nav button[aria-pressed]", { hasText: "الفرص" }).first().click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(900);
    const rows = await page.locator('[data-role="ai-tab-opportunities"] button', { hasText: "سابك" }).count();
    say(url === "/ai" && t.join("|") === "محفظتي|الفرص" && mine === 1 && own.length === 3 && rows === 1 && owner.length === 0 && (vp.width < 1024 || navAi),
        `${label}: ١ العضو: «تحليل الذكاء» بـ«محفظتي» من محفظته و«الفرص» بفرص السوق — ولا يُطلب ما للمالك`,
        `${url} · تبويبات ${t.join(" · ") || "—"} · محفظتي ${mine} · طلباتُه ${own.join(",") || "لا شيء"} · صفوف ${rows} · طلباتُ المالك ${owner.join(",") || "لا شيء"}${vp.width >= 1024 ? ` · في القائمة ${navAi ? "نعم" : "لا"}` : ""}`);
    // ٢ رأيُ الشركة
    await page.goto(`http://localhost:${PORT}/portfolio/17`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(2500);
    // تبويبُ «رأي الذكاء» في صفحة الشركة («الذكاء» على الشاشة الضيّقة)
    await page.locator("button", { hasText: "رأي الذكاء" }).filter({ hasNotText: "بهذا السهم" }).first().click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(600);
    const btn = page.getByRole("button", { name: /رأي الذكاء بهذا السهم/ }).first();
    const has = await btn.count();
    await btn.click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(1200);
    const shown = await page.getByText(OPINION.verdict).count();
    say(has > 0 && shown > 0 && asked.some(p => p.startsWith("/ai/stock-opinion/2222")),
        `${label}: ٢ العضو: «رأي الذكاء بهذا السهم» في صفحة الشركة، ويُعرض الرأي`, `زرّ ${has} · الرأي ${shown ? "ظاهر" : "غائب"}`);
    say(errs.length === 0, `${label}: العضو — لا خطأ`, errs[0] || "");
    await ctx.close();
  }
  // ٣ المالك
  {
    const { ctx, page, errs } = await open("owner", vp);
    await page.goto(`http://localhost:${PORT}/ai`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(2500);
    const t = await tabs(page);
    say(t.join("|") === "محفظتي|الفرص", `${label}: ٣ المالك: التبويبان «محفظتي» · «الفرص» كما كانا`, t.join(" · "));
    say(errs.length === 0, `${label}: المالك — لا خطأ`, errs[0] || "");
    await ctx.close();
  }
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
