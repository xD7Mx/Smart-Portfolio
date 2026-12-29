// ─────────────────────────────────────────────────────────────────────────
// ‏D929 (المالك 2026-12-05): «في غرفة التداول ألغِ مؤشّر CVD من أن يكون افتراضياً، وأيضاً على الجوال الرسمُ البيانيّ لا يمكن تحريكُ
// قائمة الأسعار للأعلى أو للأسفل — التحريكُ يحرّك الصفحةَ للقسم كاملاً وليس المقصود؛ المقصودُ داخل لوحة الرسم كتريدنق فيو».
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى:
//   ١ غرفةُ التداول بلا إعداداتٍ محفوظة: لا لوحةَ ‏CVD (والرسمُ وستوك RSI وRSI ظاهرة)
//   ٢ الإعداداتُ المحفوظةُ التي حملت ‏CVD بالافتراض القديم تُرحَّل مرّةً فيُطفأ — وما يُظهره المالكُ بعدها يبقى ظاهراً
//   ٣ الجوال: سحبُ الإصبع عمودياً على الرسم يحرّك الأسعارَ داخل اللوحة (يُطفأ التلقائيّ ويظهر زرُّه كتريدنق فيو)، ولا تتحرّك الصفحة
//   ٤ الجوال: ويبقى للصفحة ما تُمرَّر منه خارج الرسم (السحبُ فوقه يمرّرها)، وصفحةُ الشركة مثلُها منذ ‏D1037 (‏pan-y)
//    node scripts/audit/troom_touch_cvd_d929.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5329;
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
const bars = (n = 150) => Array.from({ length: n }, (_, i) => {
  const day = new Date(Date.UTC(2026, 3, 1) + i * 864e5).toISOString().slice(0, 10);
  const c = 100 + i * 0.2 + Math.sin(i / 3) * 4, o = 100 + (i - 1) * 0.2 + Math.sin((i - 1) / 3) * 4;
  return { date: day, open: o, high: Math.max(o, c) + 1, low: Math.min(o, c) - 1, close: c, volume: c >= o ? 3e6 : 1e6 };
});
const HOLD = [{ id: 17, company_id: 17, symbol: "2222", company: { id: 17, symbol: "2222", name_ar: "أرامكو السعودية", name: "Aramco", sector: "الطاقة", status: "ACTIVE" },
  total_shares: 100, quantity: 100, last_price: 27, current_value: 2700, market_value: 2700, average_cost: 25, invested_amount: 2500 }];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(vp, seed, path = "/watchlist") {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, isMobile: !desk, hasTouch: !desk });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e).split("\n")[0]));
  await page.route("**/api/v1/**", async r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars()));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    if (/^\/holdings\/\d+$/.test(p)) return r.fulfill(body(HOLD[0]));
    if (/^\/companies\/\d+$/.test(p)) return r.fulfill(body(HOLD[0].company));
    if (p === "/holdings") return r.fulfill(body(HOLD));
    return r.fulfill(body([]));
  });
  await page.addInitScript(s => { try {
    if (sessionStorage.getItem("d929-init")) return;
    sessionStorage.setItem("d929-init", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "2222.SR"); localStorage.setItem("sp_room_list", "mine");
    localStorage.setItem("sp_room_layout", "1"); localStorage.setItem("sp_chart_tf", "1d");
    for (const [k, v] of Object.entries(s || {})) localStorage.setItem(k, v);
  } catch { /* */ } }, seed);
  await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.locator('[data-role="pc-stage"]').first().waitFor({ state: "visible", timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(2200);
  return { ctx, page, errs };
}
const chart = page => page.locator('[data-role="troom-chart"] [data-role="pro-chart"]').first();
const panes = async page => (await chart(page).getAttribute("data-pane-h").catch(() => "") || "").split(",").filter(Boolean).length;
const tags = page => chart(page).evaluate(c => [...c.querySelectorAll('[data-role="pane-tag"]')].map(t => t.dataset.ind)).catch(() => []);
const saved = page => page.evaluate(() => { try { return JSON.parse(localStorage.getItem("sp_chart_ind_v3") || "null"); } catch { return null; } });

// ١ بلا إعداداتٍ محفوظة
for (const [label, vp] of [["الحاسوب", { width: 1440, height: 900 }], ["الجوال", { width: 390, height: 844 }]]) {
  const { ctx, page, errs } = await open(vp, {});
  const t = await tags(page), n = await panes(page);
  say(n === 3 && !t.includes("cvd") && t.includes("stochrsi") && t.includes("rsi"), `${label}: ١ غرفةُ التداول بلا إعداداتٍ محفوظة — لا لوحةَ CVD`, `لوحات ${n} · ${t.join(",")}`);
  say(errs.length === 0, `${label}: ١ لا خطأ في الصفحة`, errs[0] || "");
  await ctx.close();
}

// ٢ الترحيل: المحفوظُ القديمُ يحمل ‏CVD بالافتراض ⇒ يُطفأ مرّة؛ واختيارُ المالك بعد الترحيل يبقى
{
  const OLD = JSON.stringify({ vol: true, stochrsi: true, rsi: true, cvd: true, macd: false, d7m: true });
  const a = await open({ width: 1440, height: 900 }, { sp_chart_ind_v3: OLD });
  const ta = await tags(a.page), sa = await saved(a.page), mark = await a.page.evaluate(() => localStorage.getItem("sp_chart_ind_d929"));
  await a.ctx.close();
  const b = await open({ width: 1440, height: 900 }, { sp_chart_ind_v3: OLD, sp_chart_ind_d929: "1" });
  const tb = await tags(b.page), sb = await saved(b.page);
  await b.ctx.close();
  say(!ta.includes("cvd") && sa?.cvd === false && sa?.rsi === true && mark === "1",
      "٢أ المحفوظُ الذي حمل CVD بالافتراض القديم يُرحَّل مرّةً فيُطفأ (وبقيّةُ الاختيارات كما هي)", `${ta.join(",")} · ${JSON.stringify(sa)} · علامة ${mark}`);
  say(tb.includes("cvd") && sb?.cvd === true, "٢ب وما يُظهره المالكُ بعد الترحيل يبقى ظاهراً — لا يُطفأ كلَّ مرّة", `${tb.join(",")} · ${JSON.stringify(sb)}`);
}

// ٣ · ٤ الجوال: الإصبعُ العموديُّ للرسم في الغرفة، والصفحةُ تُمرَّر من خارجه
{
  const { ctx, page, errs } = await open({ width: 390, height: 844 }, {});
  const cdp = await ctx.newCDPSession(page);
  const drag = async (x, y0, y1) => {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y: y0 }] });
    for (let i = 1; i <= 12; i++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: y0 + (y1 - y0) * i / 12 }] }); await sleep(16); }
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    await page.waitForTimeout(700);
  };
  // مقدارُ تمرير الصفحة: النافذةُ وكلُّ حاويةٍ قابلةٍ للتمرير
  const scrolled = () => page.evaluate(() => window.scrollY + [...document.querySelectorAll("*")].reduce((a, e) => a + (e.scrollTop || 0), 0));
  // صورةُ محور الأسعار (العمودُ الأخير من جدول الرسم في اللوحة الأولى) — تتغيّر أرقامُه متى تحرّكت الأسعار
  const axis = () => chart(page).evaluate(c => { const cv = c.querySelector('[data-role="pc-stage"] table tr:first-child td:last-child canvas'); try { return cv ? cv.toDataURL() : ""; } catch { return ""; } });
  const st = await page.locator('[data-role="pc-stage"]').first().boundingBox();
  const ta = await page.evaluate(() => { const s = document.querySelector('[data-role="pc-stage"]'); return s ? getComputedStyle(s.querySelector("canvas") || s).touchAction : ""; });
  const s0 = await scrolled(), a0 = await axis();
  if (st) await drag(st.x + st.width * 0.45, st.y + st.height * 0.25, st.y + st.height * 0.25 + 140);
  const s1 = await scrolled(), a1 = await axis();
  const autoBtn = await page.locator('[data-role="pc-auto"]:visible').count();
  say(!!st && ta === "none" && Math.abs(s1 - s0) <= 2 && !!a0 && a0 !== a1 && autoBtn > 0,
      "٣ الجوال: سحبُ الإصبع عمودياً على الرسم يحرّك الأسعارَ داخل اللوحة (ويظهر «تلقائي»)، والصفحةُ لا تتحرّك",
      `touch-action ${ta || "—"} · تمريرُ الصفحة ${Math.round(s0)}→${Math.round(s1)} · محورُ الأسعار ${a0 && a0 !== a1 ? "تحرّك" : "لم يتحرّك"} · «تلقائي» ${autoBtn ? "ظاهر" : "غائب"}`);
  // ٤ خارجَ الرسم: سحبٌ لأعلى من فوقه (الأدوات) يمرّر الصفحة
  const above = st ? Math.max(140, st.y - 50) : 380;
  const s2 = await scrolled();
  await drag(195, above, above - 240);
  const s3 = await scrolled();
  say(s3 - s2 > 20 && st && st.height <= 844 * 0.75, "٤أ الجوال: للصفحة ما تُمرَّر منه خارج الرسم — والرسمُ لا يملأ الشاشة",
      `تمرير ${Math.round(s2)}→${Math.round(s3)} · ارتفاعُ الرسم ${st ? Math.round(st.height) : "—"}`);
  say(errs.length === 0, "٣ الجوال: لا خطأ في الصفحة", errs[0] || "");
  await ctx.close();
}
{
  /* ٤ب ‏D1037 (المالك 2026-12-15: «الرسمُ في صفحة الشركة ليس به مرونةُ تحريكٍ من عمود السعر، واللمسُ أحياناً يحرّك الصفحةَ لا الشموع»):
     صفحةُ الشركة كالغرفة — الإصبعُ العموديُّ على رسمها يحرّك الأسعارَ لا الصفحة، والرسمُ لا يملأ الشاشة فتُمرَّر الصفحةُ من خارجه */
  const { ctx, page } = await open({ width: 390, height: 844 }, {}, "/portfolio/17");
  await page.getByRole("button", { name: "الرسم البياني", exact: true }).first().click({ timeout: 8000 }).catch(() => {});   // ‏D1212: الصفحةُ تُفتح على «حركة السعر»
  await page.locator('[data-role="pc-stage"]').first().waitFor({ state: "visible", timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const cdp = await ctx.newCDPSession(page);
  const drag = async (x, y0, y1) => {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y: y0 }] });
    for (let i = 1; i <= 12; i++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: y0 + (y1 - y0) * i / 12 }] }); await sleep(16); }
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    await page.waitForTimeout(700);
  };
  const scrolled = () => page.evaluate(() => window.scrollY + [...document.querySelectorAll("*")].reduce((a, e) => a + (e.scrollTop || 0), 0));
  await page.locator('[data-role="pc-stage"]').first().scrollIntoViewIfNeeded().catch(() => {}); await page.waitForTimeout(500);
  const ta = await page.evaluate(() => { const s = document.querySelector('[data-role="pc-stage"]'); return s ? [getComputedStyle(s).touchAction, getComputedStyle(s.querySelector("canvas") || s).touchAction] : []; });
  const st = await page.locator('[data-role="pc-stage"]').first().boundingBox();
  const axis = () => page.evaluate(() => { const cv = document.querySelector('[data-role="pc-stage"] table tr:first-child td:last-child canvas'); try { return cv ? cv.toDataURL() : ""; } catch { return ""; } });
  const s0 = await scrolled(), a0 = await axis();
  if (st) await drag(st.x + st.width * 0.45, st.y + st.height * 0.3, st.y + st.height * 0.3 + 120);
  const s1 = await scrolled(), a1 = await axis();
  say(ta.length === 2 && ta.every(v => v === "none") && st && st.height <= 844 * 0.75 && Math.abs(s1 - s0) < 2 && a0 && a0 !== a1,
    "٤ب ‏D1037 صفحةُ الشركة كالغرفة: السحبُ العموديُّ على الرسم يحرّك الأسعار لا الصفحة، والرسمُ دون ثلاثة أرباع الشاشة",
    `${ta.join(" · ") || "لا رسم"} · تمرير ${Math.round(s0)}→${Math.round(s1)} · محور ${a0 && a0 !== a1 ? "تحرّك" : "لم يتحرّك"} · ارتفاع ${st ? Math.round(st.height) : "—"}`);
  await ctx.close();
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
