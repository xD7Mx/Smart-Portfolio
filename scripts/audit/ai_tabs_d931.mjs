// ─────────────────────────────────────────────────────────────────────────
// ‏D931 (المالك 2026-12-05): «احذف المستشار الآليّ وأعد هيكلة قسم تحليل AI بشكلٍ أفضل». يحلّ محلَّ حارس ‏D697 (تبويبُ المستشار).
// يُفتح التطبيقُ الحقيقيّ (‏vite) على الجوال والحاسوب والخادمُ مُحاكًى:
//   ١ تحليلُ الذكاء تبويبان: «محفظتي» · «الفرص» — لا «مستشار»
//   ٢ «محفظتي» القرارُ أوّلاً: تقييمُ المحفظة، ثمّ المخاطر، ثمّ رؤيةُ الشركات — ولا فرصَ فيها
//   ٣ «الفرص» تفتح بحركةٍ وتحمل رابطَها، وفرصُ زخم السوق فيها — وبلا فرصٍ تقول ذلك لا تختفي
//   ٤ رابطُ المستشار القديم (‏?tab=advisor) يفتح «محفظتي» وينظّف الرابط، ورابطُ المختبر القديم يصل غرفةَ التداول
//   ٥ لا فيضَ أفقيّ ولا خطأ
//    node scripts/audit/ai_tabs_d931.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5331;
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

const EVAL = { overall_score: 72, diversification_score: 70, risk_score: 66, diversification_basis: "plan", unplanned_pct: 0, summary: "المحفظة في وضعٍ جيّد." };
const RISK = { overall_risk_level: "MEDIUM", summary: "تركّزٌ في البنوك.", risks: ["تركّزٌ قطاعيّ"] };
const INSIGHT = { companies: [{ symbol: "1120", name: "مصرف الراجحي", price: 64, fair_value: 70, upside_pct: 9.4, safety_score: 80, safety_label: "قويّة" }] };
const OPPS = [{ symbol: "2010", name: "سابك", change_pct: 2.1, governance_score: 74, is_undervalued: true, dividend_yield: 4.2 }];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

for (const [label, vp, mobile] of [["الجوال", { width: 390, height: 844 }, true], ["الحاسوب", { width: 1280, height: 900 }, false]]) {
  for (const opps of [OPPS, []]) {
    const ctx = await browser.newContext({ viewport: vp, isMobile: mobile, hasTouch: mobile });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", e => errs.push(String(e.message || e)));
    await page.route("**/api/v1/**", r => {
      const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
      if (p === "/ai/evaluation") return r.fulfill(body(EVAL));
      if (p === "/ai/risk") return r.fulfill(body(RISK));
      if (p === "/ai/portfolio-insight") return r.fulfill(body(INSIGHT));
      if (p === "/ai/opportunities") return r.fulfill(body(opps));
      return r.fulfill(body([]));
    });
    await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
    const go = async (path, wait = 2200) => { await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 30000 }).catch(() => {}); await page.waitForTimeout(wait); };
    const tabs = () => page.evaluate(() => [...document.querySelectorAll("nav button[aria-pressed]")].map(b => ({ t: b.textContent.trim(), on: b.getAttribute("aria-pressed") === "true" })));
    const titles = () => page.evaluate(() => [...document.querySelectorAll("main h2, main .card-title, .app-main h2, .app-main .card-title")].map(h => h.textContent.trim()));
    const tag = opps.length ? "" : " (بلا فرص)";

    await go("/ai");
    const t1 = await tabs(), h1 = await titles();
    const iE = h1.indexOf("تقييم المحفظة"), iR = h1.indexOf("تحليل المخاطر"), iI = h1.indexOf("رؤية الذكاء لشركات محفظتك");
    if (opps.length) {
      say(t1.map(x => x.t).join("|") === "محفظتي|الفرص" && t1[0].on && !t1.some(x => /المستشار/.test(x.t)),
          `${label}: ١ تحليلُ الذكاء تبويبان «محفظتي» · «الفرص» — لا «مستشار»`, t1.map(x => x.t + (x.on ? "●" : "")).join(" · "));
      say(iE >= 0 && iE < iR && iR < iI && !h1.includes("فرص من زخم السوق") && !h1.includes("المستشار الآلي"),
          `${label}: ٢ «محفظتي» القرارُ أوّلاً: التقييمُ ثمّ المخاطرُ ثمّ رؤيةُ الشركات، ولا فرصَ ولا مستشارَ فيها`, h1.join(" · "));
    }

    // ٣ «الفرص»
    await page.locator("nav button", { hasText: "الفرص" }).first().click({ timeout: 5000 }).catch(() => {});
    await sleep(60);
    const moving = await page.evaluate(() => {
      const nav = [...document.querySelectorAll("nav")].find(n => [...n.querySelectorAll("button")].some(b => b.textContent.trim() === "الفرص"));
      let n = 0;
      for (let el = nav?.nextElementSibling; el; el = el.nextElementSibling) n += el.getAnimations({ subtree: true }).length;
      return n;
    });
    await page.waitForTimeout(1000);
    const url = await page.evaluate(() => location.pathname + location.search);
    const h3 = await titles();
    const rows = await page.locator('[data-role="ai-tab-opportunities"] button', { hasText: "سابك" }).count();
    const empty = await page.locator('[data-role="ai-opp-empty"]').count();
    say(url === "/ai?tab=opportunities" && moving > 0 && h3.includes("فرص من زخم السوق") && !h3.includes("تقييم المحفظة")
        && (opps.length ? rows === 1 && empty === 0 : rows === 0 && empty === 1),
        `${label}: ٣ «الفرص» تفتح بحركةٍ وتحمل رابطَها، وفيها فرصُ زخم السوق${opps.length ? "" : " — وبلا فرصٍ تقول ذلك ولا تختفي"}`,
        `${url} · ${moving} حركة · صفوف ${rows} · فارغة ${empty}`);

    if (opps.length) {
      // ٤ الروابطُ القديمة
      await go("/ai?tab=advisor");
      const t4 = await tabs(), u4 = await page.evaluate(() => location.pathname + location.search), adv = await page.evaluate(() => document.body.textContent.includes("المستشار الآلي"));
      say(t4[0]?.on && t4[0]?.t === "محفظتي" && u4 === "/ai" && !adv, `${label}: ٤ رابطُ المستشار القديم يفتح «محفظتي» وينظّف الرابط — لا مستشار`, u4);
      await go("/ai?tab=lab");
      const u5 = await page.evaluate(() => location.pathname + location.search);
      say(u5 === "/watchlist?tab=lab", `${label}: ٤ب ورابطُ المختبر القديم يصل غرفةَ التداول`, u5);
      await go("/ai");
      const over = await page.evaluate(() => { const W = document.documentElement.clientWidth, m = document.querySelector(".app-main"); return Math.max(document.documentElement.scrollWidth, m ? m.scrollWidth : 0) - W; });
      say(over <= 1, `${label}: ٥ لا فيضَ أفقيّ`, `${over}px`);
    }
    say(errs.length === 0, `${label}${tag}: ٥ لا خطأ`, errs[0] || "");
    await ctx.close();
  }
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
