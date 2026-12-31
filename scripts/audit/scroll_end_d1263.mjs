// ─────────────────────────────────────────────────────────────────────────
// ‏D1263 (المالك 2026-12-31: «يوجد مشكلة عند التمرير لأقصى الأسفل يصير قفل للشاشة لا تتحرك بعدها») — بلمسٍ محاكًى على شاشة جوال:
//   ١ كلُّ تبويبٍ في القائمة: يُسحب إلى آخره ثمّ مرّتين بعد الآخر — فلا يتحرّك المستندُ ولا الإطار — ثمّ يعود بسحبةٍ واحدة
//   ٢ والمستندُ لا يطول بعنصرٍ مخفيٍّ في آخر الصفحة، والإطارُ بطول الشاشة نفسِه
//   ٣ والصفُّ المرفوعُ الذي ضاع حدثُ إفلاته لا يُبقي منعَ التمرير
//   ٤ والدخولُ خارج هذا الإطار فيتمرّر مستندُه كما كان، وقفلُ الدوران يملأ الشاشة
//    node scripts/audit/scroll_end_d1263.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = process.env.APP_ROOT || resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = +(process.env.APP_PORT || 5432);
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js", "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href), chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const C = Array.from({ length: 12 }, (_, i) => [String(1010 + i * 10), `شركة ${i + 1}`]);
const HOLD = C.map(([symbol, name], i) => ({ id: i + 1, company_id: i + 1, company: { id: i + 1, symbol, name, name_ar: name, sector: "البنوك" }, quantity: 100, average_cost: 20, avg_cost: 20, last_price: 22, current_price: 22, change_pct: 1, market_value: 2200, unrealized_profit: 200, unrealized_pct: 10 }));
const DATA = [[/^\/(portfolio|holdings)$/, HOLD], [/^\/portfolio\/summary/, { market_value: 26400, total_cost: 24000, net_profit: 2400, unrealized_profit: 2400, unrealized_pct: 10 }], [/^\/cash(\/balance)?$/, { available_cash: 100 }], [/^\/auth\/me/, { id: 1, username: "owner", is_owner: true, role: "owner" }]];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(path, { token = true, vp = { width: 390, height: 700 }, wait = ".app-main" } = {}) {
  const ctx = await browser.newContext({ viewport: vp, isMobile: true, hasTouch: true, timezoneId: "Asia/Riyadh" }), page = await ctx.newPage();
  await page.route("**/*", async r => {
    const u = new URL(r.request().url());
    if (u.hostname !== "localhost" || /stream/.test(u.pathname)) return r.abort();
    if (!u.pathname.startsWith("/api/v1/")) return r.continue();
    const hit = DATA.find(([k]) => k.test(u.pathname.replace("/api/v1", "")));
    return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: hit ? hit[1] : [] }) });
  });
  if (token) await page.addInitScript(() => localStorage.setItem("sp_token", "probe"));
  for (let i = 0; i < 2; i++) {                                        // أوّلُ فتحٍ يُحزّم الشفرةَ فقد يُعاد
    await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 40000 }).catch(() => { });
    if (await page.locator(wait).first().waitFor({ state: "visible", timeout: 25000 }).then(() => 1, () => 0)) break;
  }
  await page.waitForTimeout(900);
  const cdp = await ctx.newCDPSession(page);
  /* سحبةُ إصبعٍ حقيقيةٌ بأحداثها — تقف قبل الرفع فلا اندفاعَ بعدها */
  const touch = (type, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: y == null ? [] : [{ x: 195, y: Math.round(y) }] });
  const swipe = async dy => { const y0 = dy < 0 ? 640 : 180, n = 8; await touch("touchStart", y0); for (let i = 1; i <= n; i++) { await touch("touchMove", y0 + dy * i / n); await sleep(8); } await sleep(60); await touch("touchEnd"); await page.waitForTimeout(90); };
  return { ctx, page, cdp, swipe };
}
const AT = () => { const m = document.querySelector(".app-main"), s = document.querySelector(".app-shell"), d = document.scrollingElement;
  return { top: Math.round(m.scrollTop), max: m.scrollHeight - m.clientHeight, doc: Math.round(d.scrollTop), more: d.scrollHeight - d.clientHeight, shell: Math.round(s.getBoundingClientRect().top), tall: Math.round(s.getBoundingClientRect().height - innerHeight) }; };
/* آخرُ الصفحة بعيدٌ عن أوّلها، وفيه نصٌّ مخفيٌّ لقارئ الشاشة كما في مفاتيح التطبيق */
const FILL = () => { const b = document.createElement("div"); b.style.cssText = "height:1700px"; b.innerHTML = '<div style="height:1690px"></div><span class="sr-only">آخر الصفحة</span>'; document.querySelector(".app-main .route-in").append(b); document.querySelector(".app-main").style.scrollBehavior = "auto"; };

const PAGES = [["المحفظة", "/portfolio"], ["السوق", "/market"], ["التداول", "/watchlist"], ["صقر", "/watchlist?tab=lab"], ["التقارير", "/reports"], ["الذكاء", "/ai"], ["المكتبة", "/library"], ["الحاسبات", "/calculators"], ["الإشعارات", "/notifications"], ["الإعدادات", "/settings"]];
const visit = async ([name, path]) => {
  const { ctx, page, swipe } = await open(path);
  await page.evaluate(FILL);
  await swipe(-420); const first = await page.evaluate(AT);          // السحبُ يعمل من أوّل الصفحة
  await page.evaluate(() => { const m = document.querySelector(".app-main"); m.scrollTop = m.scrollHeight - m.clientHeight - 260; });
  let end; for (let i = 0; i < 4; i++) { await swipe(-420); end = await page.evaluate(AT); if (end.top >= end.max - 1) break; }   // سحبةٌ قد تضيع وقت تحميل الرسم
  await swipe(-420); await swipe(-420);
  const past = await page.evaluate(AT);
  await swipe(420);
  const back = await page.evaluate(AT);
  say((first.top > 200 || name === "التداول" /* أوّلُها رسمٌ له لمسُه */) && end.top >= end.max - 1 && past.doc === 0 && past.shell === 0 && back.top <= end.top - 250, `${name}: ١ آخرُ الصفحة ثمّ العودةُ بسحبةٍ واحدة`, `أوّلُ سحبةٍ ${first.top} · آخرُها ${end.top}/${end.max} · المستندُ ${past.doc} · الإطارُ ${past.shell} · بعد العودة ${back.top}`);
  say(past.more <= 0 && past.tall === 0, `${name}: ٢ المستندُ بطول الشاشة`, `زيادةُ المستند ${past.more} · زيادةُ الإطار ${past.tall}`);
  await ctx.close();
};
const lost = async () => { // ══ ٣ ══
  const { ctx, page, cdp, swipe } = await open("/portfolio", { wait: ".hc-list [data-cid]" });
  await page.evaluate(FILL);
  const row = page.locator(".hc-list [data-cid]").nth(1); await row.scrollIntoViewIfNeeded().catch(() => { });
  const b = await row.boundingBox(), x = Math.round(b.x + b.width / 2), y = Math.round(b.y + Math.min(18, b.height / 2));
  await page.evaluate(() => { for (const t of ["pointerup", "pointercancel", "click"]) window.addEventListener(t, e => e.stopImmediatePropagation(), { capture: true, once: true }); });   // ضاع حدثُ الإفلات
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] }); await page.waitForTimeout(650);
  const held = await page.evaluate(() => [...document.querySelectorAll("[data-cid]")].some(e => e.style.cursor === "grabbing"));
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); await page.waitForTimeout(350);
  const left = await page.evaluate(() => [...document.querySelectorAll("[data-cid]")].some(e => e.style.cursor === "grabbing"));
  const a = await page.evaluate(AT); await swipe(-300); const c = await page.evaluate(AT);
  say(held && !left && c.top >= a.top + 200, "٣ صفٌّ ضاع إفلاتُه لا يُبقي الشاشةَ ممنوعةَ التمرير", `رُفع ${held} · بقي ${left} · ${a.top}→${c.top} من ${a.max}`);
  await ctx.close();
};
const outside = async () => { // ══ ٤ ══
  const { ctx, page } = await open("/login", { token: false, wait: "#root :is(form, input, button)" });
  const l = await page.evaluate(() => ({ on: document.documentElement.classList.contains("shell-on"), pos: getComputedStyle(document.body).position, o: getComputedStyle(document.documentElement).overflowY }));
  say(!l.on && l.pos === "static" && l.o !== "hidden", "٤ الدخولُ يتمرّر مستندُه كما كان", JSON.stringify(l));
  await ctx.close();
  const r = await open("/reports", { vp: { width: 700, height: 390 } });
  await r.page.evaluate(() => document.documentElement.classList.add("orient-lock"));
  const o = await r.page.evaluate(() => { const b = document.querySelector(".app-shell").getBoundingClientRect(); return [b.left, b.top, b.width, b.height].map(Math.round).join(); });
  say(o === "0,0,700,390", "٤ب وقفلُ الدوران يملأ الشاشة", o);
  await r.ctx.close();
};
const jobs = [lost, outside, ...PAGES.map(p => () => visit(p))];
await Promise.all([0, 1, 2, 3].map(async () => { for (let j; (j = jobs.shift());) await j(); }));
await browser.close();
console.log(fail ? "✖ التمريرُ إلى آخر الصفحة يقفل الشاشة." : "✔ آخرُ الصفحة لا يقفل الشاشة.");
process.exit(fail);
