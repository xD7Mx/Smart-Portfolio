// ─────────────────────────────────────────────────────────────────────────
// D905 — الملفُّ الشخصيّ والبريد باحترافية الشركات (المالك 2026-12-03: «تبريرٌ زائدٌ أنّ البريدَ للاستعادة وحدها وهو يصلح للدخول —
//   كونوا محترفين كالشركات العالمية»، و«زرّا الحذف: الصورةُ بعلامة X حمراء، ومسحُ النصّ أيقونةٌ داخل الخانة في آخرها يساراً»،
//   ثمّ «الـX على اليمين — الكاميرا يسارَ الأسفل — سادةٌ: X حمراءُ صغيرةٌ أنيقةٌ بلا إضافات»).
//   ١ لا زرَّ «حذف الاسم» ولا «حذف الصورة نهائيًا» تحت الخانة، ولا سطرَ يشرح غرضَ البريد
//   ٢ علامةُ X حمراءُ صغيرةٌ سادةٌ في الزاوية العليا اليمنى (والكاميرا في السفلى اليسرى) — بلا خلفيةٍ ولا إطارٍ ولا ظلّ، تباينُها على البطاقة ≥ 3:1،
//     وهدفُ لمسها ≥ 32px، تظهر وتختفي بحركة (ولا حركةَ مع تقليلها)
//   ٣ الضغطُ عليها يُعلّق الحذفَ (تختفي الصورة، و«حفظ» يتفعّل، و«لم يُحفظ بعد»)، و«إلغاء التغييرات» يعيدها، و«حفظ» يرسل الحذف
//   ٤ أيقونةُ المسح داخل خانة الاسم في آخرها يساراً، ≥ 32px، تمسح النصَّ وتُفعّل «حفظ» وتختفي بلا نصّ
//   ٥ البريدُ القائمُ بحاله وزرِّ «تغيير»، والنموذجُ مطويٌّ خامل (inert) حتى يُطلب، وبلا بريدٍ ينفتح وحده
//   ٦ الحسابُ الآخر بلا صورةٍ ولا اسمٍ لا يرى علامةً ولا مسحاً · والجوّال بلا تمريرٍ أفقيّ · وبلا خطأٍ في الصفحة
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5396;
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
const tok = p => `${b64({ alg: "HS256", typ: "JWT" })}.${b64(p)}.sig`;
const OWNER_T = tok({ sub: "1", role: "owner", un: "d7m" });
const MEMBER_T = tok({ sub: "2", role: "member", un: "guest1" });
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64");

async function open({ role = "owner", theme = "light", width = 1366, height = 900, reduce = false, email = "owner@example.com" } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, reducedMotion: reduce ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = [], calls = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  await page.route("**/api/v1/**", r => {
    const u = r.request().url(), m = r.request().method();
    const ok = d => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: d }) });
    if (u.includes("/settings/avatar")) {
      calls.push(`${m} avatar`);
      return m === "GET" ? r.fulfill({ status: 200, contentType: "image/png", body: PNG }) : ok({});
    }
    if (u.includes("/auth/me")) return ok(role === "owner"
      ? { username: "d7m", role: "owner", email, email_verified: !!email, mail_ready: true }
      : { username: "guest1", role: "member" });
    if (u.includes("/settings/profile")) {
      if (m !== "GET") calls.push(`${m} profile`);
      return ok({ name: role === "owner" ? "داود" : "", has_avatar: role === "owner" });
    }
    if (u.includes("/settings/layout")) return ok(null);
    return ok([]);
  });
  await page.addInitScript(([t, th, who]) => {
    try {
      if (!sessionStorage.getItem("d905")) {
        sessionStorage.setItem("d905", "1");
        localStorage.setItem("sp_token", t); localStorage.setItem("sp_scope_user", who);
        localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 }));
      }
    } catch { /* */ }
  }, [role === "owner" ? OWNER_T : MEMBER_T, theme, role === "owner" ? "owner" : "m2"]);
  await page.goto(`http://localhost:${PORT}/settings?section=profile`, { waitUntil: "load" });
  await page.waitForTimeout(2200);
  return { ctx, page, errs, calls };
}
const geo = page => page.evaluate(() => {
  const r = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.left, y: b.top, w: b.width, h: b.height }; };
  const x = document.querySelector('[data-role="avatar-x"]'), c = document.querySelector('[data-role="name-clear"]');
  const cs = x ? getComputedStyle(x) : null;
  return {
    av: r('[data-role="profile-avatar"] > div'), x: r('[data-role="avatar-x"]'), xOn: x?.dataset.on, xBg: cs?.backgroundColor, xInk: cs?.color,
    xBorder: cs?.borderTopStyle, xShadow: cs?.boxShadow, xSvg: x?.querySelector("svg")?.getBoundingClientRect().width,
    cam: r('[data-role="profile-avatar"] button[aria-label="رفع صورة من الجهاز"]'),
    cardBg: (() => { const c = document.querySelector(".set-pane .card"); return c ? getComputedStyle(c).backgroundColor : null; })(),
    xOp: cs ? +cs.opacity : null, xDur: cs?.transitionDuration, xProp: cs?.transitionProperty, input: r('[data-role="name-field"] input'), clr: r('[data-role="name-clear"]'),
    clrOn: c?.dataset.on, clrDur: c ? getComputedStyle(c).transitionDuration : null, clrProp: c ? getComputedStyle(c).transitionProperty : null, nameVal: document.querySelector('[data-role="name-field"] input')?.value,
    img: !!document.querySelector('[data-role="profile-avatar"] img'), text: document.querySelector(".set-pane")?.innerText || "",
    save: [...document.querySelectorAll(".set-pane button")].find(b => b.textContent.trim() === "حفظ" && !b.closest('[data-role="email-card"]'))?.disabled,
    hs: document.documentElement.scrollWidth - innerWidth,
  };
});
const red = c => { const m = (c || "").match(/[\d.]+/g)?.map(Number) || [0, 0, 0]; return m[0] > 180 && m[1] < 140 && m[2] < 140; };
const lum = c => { const m = (c || "").match(/[\d.]+/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]; };
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

// ١ – ٤ المالك بالمظهرين
for (const theme of ["light", "dark"]) {
  const { ctx, page, errs, calls } = await open({ theme });
  const g = await geo(page);
  say(!/حذف الاسم|حذف الصورة نهائي|رابطُ الاستعادة إن نسيت|إليه يصل رابط/.test(g.text),
      `١ (${theme}) لا زرَّ «حذف الاسم» ولا «حذف الصورة نهائيًا»، ولا سطرَ يشرح غرضَ البريد`);
  const topRight = g.x && g.av && (g.x.x + g.x.w / 2) > (g.av.x + g.av.w * 0.7) && (g.x.y + g.x.h / 2) < (g.av.y + g.av.h * 0.3);
  const camLeft = g.cam && g.av && (g.cam.x + g.cam.w / 2) < (g.av.x + g.av.w * 0.3) && (g.cam.y + g.cam.h / 2) > (g.av.y + g.av.h * 0.7);
  const plain = /rgba\(0, 0, 0, 0\)|transparent/.test(g.xBg) && g.xBorder === "none" && g.xShadow === "none" && g.xSvg <= 16;
  say(g.xOn === "1" && g.xOp === 1 && topRight && camLeft && plain && g.x.w >= 32 && g.x.h >= 32 && red(g.xInk) && contrast(g.xInk, g.cardBg) >= 3
      && parseFloat(g.xDur) > 0 && /opacity/.test(g.xProp),
      `٢ (${theme}) علامةُ X حمراءُ صغيرةٌ سادةٌ أعلى يمين الصورة والكاميرا أسفل يسارها — بلا خلفيةٍ ولا إطارٍ ولا ظلّ، وهدفُها ≥ 32px، بحركة`,
      `x ${JSON.stringify(g.x)} · صورة ${JSON.stringify(g.av)} · لون ${g.xInk} · خلفية ${g.xBg} · رسم ${g.xSvg}px · تباين ${contrast(g.xInk, g.cardBg).toFixed(2)}`);
  await page.locator('[data-role="avatar-x"]').click();
  await page.waitForTimeout(450);
  const g2 = await geo(page);
  say(g2.xOn === "0" && g2.xOp < 0.05 && !g2.img && g2.save === false && /لم يُحفظ بعد/.test(g2.text) && !calls.includes("DELETE avatar"),
      `٣ (${theme}) الضغطُ يُعلّق الحذف: تختفي الصورةُ والعلامة، و«حفظ» يتفعّل، و«لم يُحفظ بعد» — ولا طلبَ قبل الحفظ`,
      `on ${g2.xOn} · op ${g2.xOp} · img ${g2.img} · حفظ معطّل ${g2.save} · ${calls}`);
  await page.getByText("إلغاء التغييرات").click();
  await page.waitForTimeout(450);
  const g3 = await geo(page);
  await page.locator('[data-role="avatar-x"]').click();
  await page.waitForTimeout(300);
  await page.locator(".set-pane button", { hasText: /^حفظ$/ }).first().click();
  await page.waitForTimeout(700);
  const g4 = await geo(page);
  say(g3.xOn === "1" && g3.img && calls.includes("DELETE avatar") && g4.xOn === "0" && !g4.img && /حذف الصورة/.test(g4.text),
      `٣ (${theme}) «إلغاء التغييرات» يعيد الصورة، و«حفظ» يرسل الحذفَ ويُبقيها محذوفة`, `${calls} · ${g4.xOn}`);
  // ٤ أيقونةُ المسح
  const inside = g.clr && g.input && g.clr.x >= g.input.x && g.clr.x + g.clr.w <= g.input.x + g.input.w
    && (g.clr.x + g.clr.w / 2) < (g.input.x + g.input.w * 0.25) && Math.abs((g.clr.y + g.clr.h / 2) - (g.input.y + g.input.h / 2)) <= 2;
  say(g.clrOn === "1" && inside && g.clr.w >= 32 && g.clr.h >= 32 && parseFloat(g.clrDur) > 0 && /opacity/.test(g.clrProp),
      `٤ (${theme}) أيقونةُ المسح داخل خانة الاسم في آخرها يساراً، ≥ 32px، بحركة`, `مسح ${JSON.stringify(g.clr)} · خانة ${JSON.stringify(g.input)}`);
  await page.locator('[data-role="name-clear"]').click();
  await page.waitForTimeout(400);
  const g5 = await geo(page);
  const focused = await page.evaluate(() => document.activeElement === document.querySelector('[data-role="name-field"] input'));
  say(g5.nameVal === "" && g5.clrOn === "0" && g5.save === false && focused,
      `٤ (${theme}) المسحُ يفرّغ الخانةَ ويبقي المؤشّرَ فيها، و«حفظ» يتفعّل، والأيقونةُ تختفي`, `«${g5.nameVal}» · ${g5.clrOn} · ${g5.save}`);
  say(errs.length === 0, `٦ (${theme}) بلا خطأٍ في الصفحة`, errs.slice(0, 2).join(" | "));
  await ctx.close();
}

// ٢ب تقليلُ الحركة
{
  const { ctx, page } = await open({ reduce: true });
  const g = await geo(page);
  say(parseFloat(g.xDur) === 0 && parseFloat(g.clrDur) === 0, "٢ب مع تقليل الحركة: العلامةُ وأيقونةُ المسح بلا حركة", `${g.xDur} · ${g.clrDur}`);
  await ctx.close();
}

// ٥ البريد
{
  const { ctx, page } = await open({ theme: "dark" });
  const e1 = await page.evaluate(() => {
    const w = document.querySelector('[data-role="email-form"]');
    return { open: w?.classList.contains("open"), inert: w?.hasAttribute("inert"), h: w?.getBoundingClientRect().height,
             change: document.querySelector('[data-role="email-change"]')?.textContent.trim(),
             text: document.querySelector('[data-role="email-card"]')?.innerText || "" };
  });
  await page.locator('[data-role="email-change"]').click();
  await page.waitForTimeout(500);
  const e2 = await page.evaluate(() => {
    const w = document.querySelector('[data-role="email-form"]');
    return { open: w?.classList.contains("open"), inert: w?.hasAttribute("inert"), h: w?.getBoundingClientRect().height,
             change: document.querySelector('[data-role="email-change"]')?.textContent.trim(),
             dur: getComputedStyle(w).transitionDuration };
  });
  say(!e1.open && e1.inert && e1.h < 2 && e1.change === "تغيير" && /owner@example\.com/.test(e1.text) && /مؤكَّد/.test(e1.text)
      && !/الاستعادة|نسيت/.test(e1.text) && e2.open && !e2.inert && e2.h > 100 && e2.change === "إلغاء" && parseFloat(e2.dur) > 0,
      "٥ البريدُ القائمُ بحاله وزرِّ «تغيير»، والنموذجُ مطويٌّ خاملٌ حتى يُطلب ثمّ ينفتح بحركة — بلا شرحٍ لغرض البريد",
      `${JSON.stringify(e1).slice(0, 160)} → ${JSON.stringify(e2)}`);
  await ctx.close();
  const { ctx: c2, page: p2 } = await open({ email: null });
  const e3 = await p2.evaluate(() => { const w = document.querySelector('[data-role="email-form"]');
    return { open: w?.classList.contains("open"), inert: w?.hasAttribute("inert"), change: !!document.querySelector('[data-role="email-change"]') }; });
  say(e3.open && !e3.inert && !e3.change, "٥ بلا بريدٍ: النموذجُ مفتوحٌ وحده بلا زرِّ «تغيير»", JSON.stringify(e3));
  await c2.close();
}

// ٦ الحسابُ الآخر (يحرّر ملفَّه — بلا صورةٍ ولا اسمٍ فلا علامةَ ولا مسحَ ظاهران) · والجوّال
{
  const { ctx, page } = await open({ role: "member" });
  const g = await geo(page);
  say(g.xOn === "0" && g.xOp < 0.05 && g.clrOn === "0", "٦ الحسابُ الآخر بلا صورةٍ ولا اسم: لا علامةَ حذفٍ ولا أيقونةَ مسحٍ ظاهرتان",
      JSON.stringify({ x: g.xOn, op: g.xOp, clr: g.clrOn }));
  await ctx.close();
  const { ctx: c2, page: p2, errs } = await open({ width: 390, height: 844, theme: "dark" });
  const m = await geo(p2);
  const topRight = m.x && m.av && (m.x.x + m.x.w / 2) > (m.av.x + m.av.w * 0.7) && (m.x.y + m.x.h / 2) < (m.av.y + m.av.h * 0.3);
  say(m.hs <= 0 && topRight && m.clr && m.clr.x >= m.input.x && errs.length === 0,
      "٦ الجوّال: العلامةُ في الزاوية نفسِها والمسحُ داخل الخانة، بلا تمريرٍ أفقيّ ولا خطأ", `hs ${m.hs} · ${errs[0] || ""}`);
  await c2.close();
}

await browser.close();
stop();
process.exit(fail);
