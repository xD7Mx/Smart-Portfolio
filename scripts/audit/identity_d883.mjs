// ─────────────────────────────────────────────────────────────────────────
// D883 — الداخلُ الجديد لا يرث ما للخارج: المالك 2026-12-03: «سجّلتُ حساباً جديداً بلا اسمٍ ظاهريّ فوجدتُ اسمي داخله».
//   ١ المالكُ على جهازه (جلسةٌ قائمةٌ بلا وسم): يُوسَم صاحباً لما فيه ولا يُمسح منه شيء — اسمُه في الترحيب
//   ٢ يخرج، ويُنشئ حساباً جديداً من الواجهة نفسِها (بلا إعادة تحميل): لا اسمَ المالك ولا محفوظاتُه (المحفظةُ النشطة · المحادثة)،
//     ولا يُحفظ ترتيبُ المالك تخطيطاً للحساب الجديد — بل الترتيبُ الافتراضيّ (‏D886)
//   ٣ ‏D886: القائمةُ الافتراضيّة طويلٌ ثمّ قصير — وللحساب الآخر «التقارير» (‏D887) بلا المكتبة والذكاء
//   ٤ ‏D885: التقريرُ اليوميّ للحساب الآخر بلا اختيار محفظةٍ ولا زرّ كتابة — وللمالك كما كان
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5341;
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

const b64 = o => Buffer.from(JSON.stringify(o)).toString("base64url");
const jwt = p => `${b64({ alg: "HS256", typ: "JWT" })}.${b64(p)}.sig`;
const OWNER_T = jwt({ sub: "1", role: "owner", un: "d7m", tv: 0 });
const MEMBER_T = jwt({ sub: "2", role: "member", un: "guest1", tv: 0 });
const OWNER_NAME = "صاحبُ المحفظة";
const OWNER_ORDER = ["settings", "calculators", "reports", "ai", "library", "watchlist", "market", "portfolio"];
const DEFAULT_ORDER = ["portfolio", "market", "watchlist", "reports", "ai", "library", "calculators", "notifications", "settings"];

async function open({ token = OWNER_T, seed = {} } = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const errs = [], saves = [], profileBy = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.route("**/api/v1/**", async r => {
    const req = r.request(), u = req.url(), auth = (req.headers()["authorization"] || "").replace("Bearer ", "");
    const who = auth === OWNER_T ? "owner" : auth === MEMBER_T ? "member" : "";
    const ok = d => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: d }) });
    if (u.includes("/auth/signup-status")) return ok({ open: true });
    if (u.endsWith("/auth/signup")) return ok({ access_token: MEMBER_T, role: "member" });
    if (u.includes("/auth/logout")) return ok({});
    if (u.includes("/auth/me")) {
      if (!who) return r.fulfill({ status: 401, contentType: "application/json", body: '{"detail":"x"}' });
      return ok(who === "owner" ? { username: "d7m", role: "owner" } : { username: "guest1", role: "member" });
    }
    if (u.includes("/settings/profile")) { profileBy.push(who); return ok({ name: who === "owner" ? OWNER_NAME : "", has_avatar: false }); }
    if (u.includes("/settings/layout")) {
      if (req.method() === "POST") { saves.push({ who, body: req.postDataJSON() }); return ok({}); }
      return ok(who === "owner" ? { pageOrder: OWNER_ORDER, hiddenPages: [], startPage: "portfolio" } : null);
    }
    if (u.includes("/market/research-desk")) return ok({ report: null, dates: [], running: { on: false }, pf: "", market_only: who !== "owner" });
    return ok([]);
  });
  await page.addInitScript(([t, s]) => {
    try {
      if (!sessionStorage.getItem("d883-init")) {
        sessionStorage.setItem("d883-init", "1");
        localStorage.clear();
        if (t) localStorage.setItem("sp_token", t);
        for (const [k, v] of Object.entries(s)) localStorage.setItem(k, v);
      }
    } catch { /* */ }
  }, [token, seed]);
  return { ctx, page, errs, saves, profileBy };
}
const greet = page => page.evaluate(() => document.querySelector("main h1")?.textContent || "");
/* ‏D984: الترحيبُ يُنتظر حتى يُرسم (وبالاسم حين يُطلب) لا مهلةً ثابتة — قِيس في اللجنة 177: تحت حملها بقي العنوانُ فارغاً بعد 2.5 ث فسقط ١
   والشفرةُ سليمة (يجتاز منفرداً بـ«مساء الخير، صاحبُ المحفظة») */
const greetWait = async (page, want) => {
  await page.waitForFunction(w => { const t = document.querySelector("main h1")?.textContent || ""; return w ? t.includes(w) : t.trim().length > 0; },
    want, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(300);
  return greet(page);
};
const ls = (page, k) => page.evaluate(key => localStorage.getItem(key), k);
const navHrefs = page => page.evaluate(() => [...document.querySelectorAll("aside nav a[href], nav a.nav-link[href]")]
  .map(a => a.getAttribute("href")).filter((h, i, all) => all.indexOf(h) === i));

{ // ١ — ٣
  const { ctx, page, errs, saves, profileBy } = await open({ seed: { sp_active_portfolio: "7", "sp:chat": "[\"محادثةُ المالك\"]",
    sp_chart_tf: "1h", sp_d7m_cfg_v2: "{\"owner\":1}", sp_room_layout: "4" } });   /* ‏D1021: إعداداتُ رسم المالك */
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load" });
  const g1 = await greetWait(page, OWNER_NAME);
  say(g1.includes(OWNER_NAME) && (await ls(page, "sp_scope_user")) === "owner" && (await ls(page, "sp_active_portfolio")) === "7"
      && (await ls(page, "sp:chat")) !== null,
      "١ المالكُ على جهازه: الجلسةُ القائمةُ تُوسَم صاحبةً لما فيه ولا يُمسح منه شيء — واسمُه في الترحيب", g1);

  await page.goto(`http://localhost:${PORT}/settings?section=profile`, { waitUntil: "load" });   // الخروجُ في «الملف الشخصي»
  await page.waitForTimeout(1200);
  await page.getByRole("button", { name: "تسجيل الخروج" }).click({ timeout: 10000 });
  await page.waitForTimeout(1000);
  const atLogin = new URL(page.url()).pathname;
  await page.locator(".landing-signup").click();
  await page.keyboard.type("guest1@example.com");   // ‏D892: التسجيلُ بالبريد
  await page.locator('input[name="new-password"]').fill("secret-88");
  await page.locator(".landing-go").click();
  /* كما وقع للمالك: الإنشاءُ يُدخل التطبيقَ من الواجهة نفسِها بلا إعادة تحميل — فالترحيبُ يُقرأ في الجلسة نفسِها (إعادةُ التحميل
     تُفرّغ الذاكرةَ فتُخفي العطب) */
  await page.waitForTimeout(1200);
  const g2 = await greetWait(page, null);
  const scoped = { scope: await ls(page, "sp_scope_user"), pid: await ls(page, "sp_active_portfolio"), chat: await ls(page, "sp:chat") };
  say(atLogin === "/login" && g2.trim() && !g2.includes(OWNER_NAME) && profileBy.includes("member"),   // ‏D984: عنوانٌ مرسومٌ لا فراغٌ يجتاز وحده
      "٢ الحسابُ الجديدُ بعد خروج المالك لا يرى اسمَه — الترحيبُ بلا اسم، والملفُّ جُلب له هو", `${atLogin} · «${g2}» · ${profileBy.join(",")}`);
  say(scoped.scope === "m2" && scoped.pid === null && scoped.chat === null,
      "٢ وما حفظه الجهازُ للمالك (المحفظةُ النشطة · محادثةُ المساعد) لا يرثه الداخلُ الجديد", JSON.stringify(scoped));
  /* ‏D1021 (المالك: «الشارتُ موحّدٌ لجميع الحسابات… والأجدرُ أن يكون كلُّ حسابٍ مستقلاً»): إعداداتُ رسم المالك لا يرثها الداخل، ومخبّأةٌ باسمه */
  const pr = { tf: await ls(page, "sp_chart_tf"), d7m: await ls(page, "sp_d7m_cfg_v2"), lay: await ls(page, "sp_room_layout"),
    stashTf: await ls(page, "sp_chart_tf@owner"), stashD7m: await ls(page, "sp_d7m_cfg_v2@owner") };
  say(pr.tf === null && pr.d7m === null && pr.lay === null && pr.stashTf === "1h" && pr.stashD7m === "{\"owner\":1}",
      "٢ب ‏D1021 إعداداتُ الرسم للحساب: الداخلُ الجديدُ لا يرث إطارَ المالك ولا مؤشّراته ولا تقسيمَ شاشاته — وهي مخبّأةٌ باسم المالك", JSON.stringify(pr));
  const mSaves = saves.filter(s => s.who === "member");
  const leaked = mSaves.some(s => JSON.stringify(s.body?.pageOrder) === JSON.stringify(OWNER_ORDER));
  const st = await page.evaluate(() => { try { return JSON.parse(localStorage.getItem("sp-app-store") || "{}").state || {}; } catch { return {}; } });
  say(!leaked && mSaves.length > 0 && mSaves.every(s => JSON.stringify(s.body?.pageOrder) === JSON.stringify(DEFAULT_ORDER))
      && JSON.stringify(st.pageOrder) === JSON.stringify(DEFAULT_ORDER),
      "٢ ولا يُحفظ ترتيبُ المالك تخطيطاً للحساب الجديد — يُبذر له الترتيبُ الافتراضيّ", JSON.stringify(mSaves.map(s => s.body?.pageOrder)));
  const hrefs = await navHrefs(page);
  // ‏D934 (المالك 2026-12-05: «الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء»): «تحليل الذكاء» للعضو في مكانه الافتراضيّ
  // ‏D942 (المالك 2026-12-05: «اجعل الأقسامَ مفعّلةً كاملةً بشكلٍ افتراضيّ للحسابات الأخرى»): «الإشعارات» ظاهرةٌ أيضاً
  say(JSON.stringify(hrefs) === JSON.stringify(["/portfolio", "/market", "/watchlist", "/reports", "/ai", "/calculators", "/notifications", "/settings"]),
      "٣ ‏D886 · D887 · D934 · D942: قائمةُ الحساب الجديد كاملةٌ بالترتيب الافتراضيّ — وفيها «التقارير» و«تحليل الذكاء» و«الإشعارات» بلا المكتبة", hrefs.join(" "));
  // ٤ التقريرُ اليوميّ للحساب الآخر — بلا اختيار محفظةٍ ولا زرّ كتابة
  await page.evaluate(() => sessionStorage.setItem("sp:market:tab", "calendar"));
  await page.goto(`http://localhost:${PORT}/market`, { waitUntil: "load" });
  await page.waitForTimeout(1500);
  await page.locator('[data-role="ev-report"]').click().catch(() => 0);
  await page.waitForTimeout(1000);
  const rm = await page.evaluate(() => ({ doc: !!document.querySelector('[data-role="daily-report"]'), pf: !!document.querySelector('[data-role="rl-pf"]'),
                                          run: !!document.querySelector('[data-role="rl-run"]') }));
  say(rm.doc && !rm.pf && !rm.run, "٤ ‏D885: التقريرُ اليوميّ للحساب الآخر — بلا اختيار محفظةٍ ولا زرّ كتابة", JSON.stringify(rm));
  say(errs.length === 0, "٤ وبلا خطأٍ في الصفحات", errs.slice(0, 2).join(" | "));
  await ctx.close();
}

{ // ٣ب · ٤ب المالك: ترتيبُه المحفوظُ كما هو، وتقريرُه باختيار المحفظة وزرّ الكتابة كما كان
  const { ctx, page, errs } = await open({ seed: { sp_scope_user: "owner" } });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load" });
  await page.waitForTimeout(2500);
  const hrefs = await navHrefs(page);
  say(hrefs[0] === "/settings" && hrefs.includes("/library") && hrefs.includes("/ai"),
      "٣ب وترتيبُ المالك المحفوظُ على الخادم يبقى له كما هو — الافتراضيُّ لمن لا ترتيبَ له", hrefs.join(" "));
  await page.evaluate(() => sessionStorage.setItem("sp:market:tab", "calendar"));
  await page.goto(`http://localhost:${PORT}/market`, { waitUntil: "load" });
  await page.waitForTimeout(1500);
  await page.locator('[data-role="ev-report"]').click().catch(() => 0);
  await page.waitForTimeout(1000);
  const rm = await page.evaluate(() => ({ pf: !!document.querySelector('[data-role="rl-pf"]'), run: !!document.querySelector('[data-role="rl-run"]') }));
  say(rm.pf && rm.run && errs.length === 0, "٤ب وتقريرُ المالك كما كان: اختيارُ المحفظة وزرُّ الكتابة", JSON.stringify(rm));
  await ctx.close();
}

{ // ٥ جهازٌ موسومٌ لحسابٍ آخر، وجلسةٌ للمالك: ما في الجهاز لغيره ⇒ يعود إلى أصله عند الإقلاع
  const { ctx, page } = await open({ seed: { sp_scope_user: "m2", sp_active_portfolio: "3", sp_report_pf: "3",
    sp_chart_tf: "1d", "sp_chart_tf@owner": "1h", "sp_d7m_cfg_v2@owner": "{\"owner\":1}" } });
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: "load" });
  await page.waitForTimeout(2000);
  const s = { scope: await ls(page, "sp_scope_user"), pid: await ls(page, "sp_active_portfolio"), rpf: await ls(page, "sp_report_pf") };
  say(s.scope === "owner" && s.pid === null && s.rpf === null, "٥ والجهازُ الموسومُ لحسابٍ آخر يعود إلى أصله حين يُقلع بجلسة غيره", JSON.stringify(s));
  const r5 = { tf: await ls(page, "sp_chart_tf"), d7m: await ls(page, "sp_d7m_cfg_v2"), mTf: await ls(page, "sp_chart_tf@m2") };
  say(r5.tf === "1h" && r5.d7m === "{\"owner\":1}" && r5.mTf === "1d",
      "٥ب ‏D1021 وتعود للمالك إعداداتُ رسمه هو (الإطارُ والمؤشّرات)، وإعداداتُ الحساب الآخر مخبّأةٌ باسمه لا تُمحى", JSON.stringify(r5));
  await ctx.close();
}

await browser.close();
stop();
console.log(`\nالنتيجة: ${fail ? "عطب ✖" : "نظيف ✔"}`);
process.exit(fail);
