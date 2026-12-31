// ─────────────────────────────────────────────────────────────────────────
// ‏D1264 (المالك 2026-12-31: «الزرّان البحثُ ودليلُ الشركات في بطاقة نبض السوق فيهما مشكلةٌ عند العرض أو الضغط») — بلمسٍ محاكًى:
//   ١ البحثُ يتّسع من موضع زرّه ويعود إليه: لا قفزةَ في العدسة، ولا يتحرّك زرُّ الدليل ولا العنوانُ في لحظةٍ من الفتح والإغلاق
//   ٢ ونتائجُه فوق لوحة المفاتيح، ولمسةٌ خارجها تُغلقه ولو لم يصل ‏mousedown (آيفون)
//   ٣ والدليلُ ورقةٌ فوق الصفحة كلِّها (الشريطُ العلويّ وزرُّ المساعد خلفها)، صفُّ الشركة بلا خلفيّة زرّ، وكلُّ نصٍّ مقروءٌ في المظهرين
//   ٤ ويُمرَّر إلى آخره ويُصفّى، ويُغلق بالزرّ وباللمس خارجه وبالخروج، والشركةُ تُفتح منه — وتعذّرُ الجلب يُقال لا «لا شركة»
//    node scripts/audit/pulse_buttons_d1264.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = process.env.APP_ROOT || resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = +(process.env.APP_PORT || 5440);
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js", "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href), chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const C = Array.from({ length: 12 }, (_, i) => [String(1010 + i * 10), `شركة ${i + 1}`]);
const HOLD = C.map(([symbol, name], i) => ({ id: i + 1, company_id: i + 1, company: { id: i + 1, symbol, name, name_ar: name, sector: "البنوك" }, quantity: 100, average_cost: 20, avg_cost: 20, last_price: 22, current_price: 22, change_pct: 1, market_value: 2200, unrealized_profit: 200, unrealized_pct: 10 }));
const DATA = [[/^\/(portfolio|holdings)$/, HOLD], [/^\/portfolio\/summary/, { market_value: 26400, total_cost: 24000, net_profit: 2400, unrealized_profit: 2400, unrealized_pct: 10 }], [/^\/cash(\/balance)?$/, { available_cash: 100 }], [/^\/market\/overview/, { tasi: { symbol: "^TASI", price: 9738.73, change: 12, change_pct: .12, prev_close: 9726 } }],
  [/^\/market\/movers/, { advancers: 148, decliners: 82, total: 244, sentiment: { label: "تفاؤل معتدل" }, sectors: [], gainers: [], losers: [] }],
  [/^\/market\/directory/, { companies: Array.from({ length: 40 }, (_, i) => ({ symbol: String(1010 + i * 10), name: `شركة ${i + 1}`, sector: i % 2 ? "البنوك" : "الطاقة", nomu: i > 34, suspended: i === 3, argaam_url: "https://x" })) }], [/^\/auth\/me/, { id: 1, username: "owner", is_owner: true, role: "owner" }]];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(path, { theme = "dark", vp = { width: 390, height: 780 }, touch = true, down = false } = {}) {
  const ctx = await browser.newContext({ viewport: vp, isMobile: touch, hasTouch: touch, timezoneId: "Asia/Riyadh" }), page = await ctx.newPage(); page.setDefaultTimeout(8000);
  await page.route("**/*", async r => {
    const u = new URL(r.request().url());
    if (u.hostname !== "localhost" || /stream/.test(u.pathname)) return r.abort();
    if (!u.pathname.startsWith("/api/v1/")) return r.continue();
    if (down && /directory/.test(u.pathname)) return r.fulfill({ status: 500, contentType: "application/json", body: "{}" });
    const hit = DATA.find(([k]) => k.test(u.pathname.replace("/api/v1", "")));
    return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: hit ? hit[1] : [] }) });
  });
  await page.addInitScript(th => { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 })); }, theme);
  for (let i = 0; i < 2; i++) {                                        // أوّلُ فتحٍ يُحزّم الشفرةَ فقد يُعاد
    await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 40000 }).catch(() => { });
    if (await page.locator('[data-role="pulse"] .inline-search-btn').first().waitFor({ state: "visible", timeout: 25000 }).then(() => 1, () => 0)) break;
  }
  await page.waitForTimeout(900);
  return { ctx, page };
}

const DIR = '.hero [aria-label="دليل الشركات"]', LENS = ".hero .inline-search-btn";
/* لقطةٌ كلَّ إطار: أين الحقلُ وزرُّ الدليل والعنوانُ بعد الضغط */
const FILM = async ([lens, dir]) => { const R = q => document.querySelector(q).getBoundingClientRect(), f = [], b = R(dir), h = R(".hero h2"), s = R(".hero .inline-search");
  document.querySelector(lens).click(); const t0 = performance.now();
  while (performance.now() - t0 < 460) { await new Promise(r => requestAnimationFrame(r)); const n = R(".hero .inline-search"); f.push([Math.abs(R(dir).left - b.left), Math.abs(R(".hero h2").left - h.left), n.left, n.right]); }
  return { n: f.length, dir: Math.max(...f.map(x => x[0])), h2: Math.max(...f.map(x => x[1])), from: [s.left, s.right], first: f[0].slice(2), out: Math.max(...f.map(x => Math.max(0, 0 - x[2], x[3] - innerWidth))), last: f.at(-1).slice(2) }; };
/* أضعفُ تباينٍ لنصٍّ ظاهرٍ في الورقة مع خلفيّته الفعلية */
const WEAK = () => { const L = c => { const v = c.map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true }), rgba = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
  const under = e => { const st = []; for (let n = e; n; n = n.parentElement) { const c = rgba(getComputedStyle(n).backgroundColor); if (c[3]) st.push(c); if (c[3] === 255) break; } let o = [255, 255, 255]; for (const c of st.reverse()) o = o.map((v, i) => v + (c[i] - v) * c[3] / 255); return o; };
  let w = [99, ""]; for (const e of document.querySelectorAll('[data-role="cdir"] :is(h3, h4, small, b, i, p, .sp-select span, [role="switch"] *, .cdir-f > *)')) { if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue; const a = L(rgba(getComputedStyle(e).color)), b = L(under(e)), k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05); if (k < w[0]) w = [+k.toFixed(2), e.textContent.trim().slice(0, 20)]; } return w; };

const phone = async theme => { const T = theme === "dark" ? "الداكن" : "الفاتح", { ctx, page } = await open("/market", { theme });
  // ══ ١ ══
  const o = await page.evaluate(FILM, [LENS, DIR]); await page.waitForTimeout(150); const c = await page.evaluate(FILM, [LENS, DIR]);
  const near = (a, b, d) => Math.abs(a - b) <= d;
  say(o.n > 8 && o.dir < 1 && o.h2 < 1 && c.dir < 1 && c.h2 < 1 && !o.out && !c.out, `١ زرُّ الدليل والعنوانُ ثابتان عند فتح البحث وإغلاقه (${T})`, JSON.stringify([o.dir, o.h2, c.dir, c.h2, o.out, c.out].map(Math.round)));
  say(o.first[0] <= o.from[0] + 1 && o.first[1] >= o.from[1] - 1 && near(c.last[0], o.from[0], 1) && near(c.last[1], o.from[1], 1), `١ والحقلُ يبدأ من موضع زرّه ويعود إليه (${T})`, JSON.stringify([o.from, o.first, c.last].map(x => x.map(Math.round))));
  // ══ ٢ ══ لوحةُ المفاتيح تأخذ نصفَ الشاشة
  await page.evaluate(() => { Object.defineProperty(window.visualViewport, "height", { configurable: true, get: () => 430 }); });
  await page.locator(LENS).tap(); await page.waitForTimeout(400); await page.locator(".hero .inline-search-input").fill("ا"); await page.waitForTimeout(400);
  const m = await page.evaluate(() => { const r = document.querySelector(".search-pop")?.getBoundingClientRect(), i = document.querySelector(".hero .inline-search").getBoundingClientRect(); return r && [r.top - i.bottom, r.bottom, r.left, innerWidth - r.right].map(Math.round); });
  say(!!m && m[0] >= 0 && m[0] < 12 && m[1] <= 430 && m[2] >= 0 && m[3] >= 0, `٢ نتائجُ البحث تحت الحقل وفوق لوحة المفاتيح (${T})`, JSON.stringify(m));
  await page.evaluate(() => { const h = document.querySelector("h1, .page-title") || document.querySelector(".app-main"); h.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, pointerType: "touch" })); delete window.visualViewport.height; }); await page.waitForTimeout(450);
  say(await page.evaluate(() => document.querySelector(".hero .inline-search").dataset.open === "0" && !document.querySelector(".search-pop") && !document.activeElement?.matches?.(".inline-search-input")), `٢ ولمسةٌ خارجه تُغلقه وتُنزل لوحةَ المفاتيح (${T})`);
  // ══ ٣ ══
  await page.locator(DIR).tap(); await page.locator('[data-role="cdir-list"] b').first().waitFor({ timeout: 8000 }).catch(() => { }); await page.waitForTimeout(450);
  const d = await page.evaluate(() => { const s = document.querySelector('[data-role="cdir"]'), up = q => { const e = document.querySelector(q); if (!e) return "غائب"; const r = e.getBoundingClientRect(); return !!document.elementFromPoint(r.x + r.width / 2, Math.min(innerHeight - 2, r.y + r.height / 2))?.closest(".cdir-o"); };
    const r = s?.getBoundingClientRect(), b = s?.querySelector(".cdir-r > button"), l = s?.querySelector('[data-role="cdir-list"]'); if (!s || !b) return null;
    return { hero: !!s.closest(".hero"), chat: up(".chat-fab"), bar: !!document.elementFromPoint(innerWidth / 2, 12)?.closest(".cdir-o"), box: [r.left, r.right, r.bottom].map(Math.round), bg: getComputedStyle(b).backgroundColor, tall: b.offsetHeight, small: [...s.querySelectorAll("button, a, input")].filter(e => e.offsetHeight < 24 || (e.offsetHeight < 32 && !e.matches('[role="switch"]'))).length, wide: l.scrollWidth - l.clientWidth, n: s.querySelectorAll(".cdir-r").length }; });
  say(!!d && !d.hero && d.chat === true && d.bar && d.box[0] === 0 && d.box[1] === 390 && d.box[2] === 780, `٣ الدليلُ ورقةٌ فوق الصفحة كلِّها (${T})`, JSON.stringify(d));
  say(!!d && d.bg === "rgba(0, 0, 0, 0)" && d.tall >= 44 && !d.small && d.wide <= 0 && d.n === 40, `٣ وصفُّ الشركة بلا خلفيّة زرّ وبهدف لمسٍ كافٍ (${T})`);
  const w = await page.evaluate(WEAK); say(w[0] >= 4.5 && w[0] < 99, `٣ وكلُّ نصٍّ في الدليل مقروء (${T})`, w.join(" · "));
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/cdir-${theme}.png` });
  // ══ ٤ ══
  const e = await page.evaluate(async () => { const l = document.querySelector('[data-role="cdir-list"]'); l.scrollTop = l.scrollHeight; await new Promise(r => setTimeout(r, 120)); const r = [...l.querySelectorAll(".cdir-r")].at(-1).getBoundingClientRect(); return [l.scrollTop > 200, Math.round(innerHeight - r.bottom)]; });
  await page.locator('[data-role="cdir"] input').first().fill("شركة 7"); await page.waitForTimeout(150); const one = await page.locator(".cdir-r").count();
  say(e[0] && e[1] >= 0 && one === 1, `٤ يُمرَّر إلى آخر شركةٍ ويُصفّى بالاسم (${T})`, `${e.join(" · ")} · ${one}`);
  const gone = () => page.locator('[data-role="cdir"]').count(), again = async () => { await page.locator(DIR).tap(); await page.waitForTimeout(500); };
  const shut = []; await page.locator('[data-role="cdir"] [aria-label="إغلاق"]').tap(); await page.waitForTimeout(60); shut.push(await page.locator(".cdir-o.leaving").count()); await page.waitForTimeout(350); shut.push(await gone());
  await again(); await page.touchscreen.tap(195, 40); await page.waitForTimeout(400); shut.push(await gone());
  await again(); await page.locator('[data-role="cdir"] .sp-select').tap(); await page.waitForTimeout(200); await page.keyboard.press("Escape"); await page.waitForTimeout(350); shut.push(await gone(), await page.locator(".sp-select-list:not(.exit-anim)").count()); await page.keyboard.press("Escape"); await page.waitForTimeout(400); shut.push(await gone());
  say(shut.join() === "1,0,0,1,0,0", `٤ ويُغلق بحركةٍ: بالزرّ وباللمس خارجه وبالخروج، والخروجُ من القطاعات لا يُغلقه (${T})`, shut.join());
  await again(); await page.locator(".cdir-r > button").first().tap(); await page.waitForTimeout(700);
  say(await gone() === 0 && await page.locator(".stock-sheet-overlay:not(.cdir-o)").count() === 1, `٤ ولمسُ الشركة يُغلق الدليلَ ويفتحها (${T})`);
  await ctx.close(); };
const desk = async () => { const { ctx, page } = await open("/market", { theme: "light", vp: { width: 1366, height: 800 }, touch: false, down: true });
  const o = await page.evaluate(FILM, [LENS, DIR]), c = (await page.waitForTimeout(150), await page.evaluate(FILM, [LENS, DIR]));
  say(o.dir < 1 && c.dir < 1 && Math.abs(c.last[0] - o.from[0]) <= 1, "٥ وعلى الحاسوب: البحثُ لا يحرّك زرَّ الدليل", JSON.stringify([o.dir, c.dir].map(Math.round)));
  await page.locator(DIR).click(); await page.locator('[data-role="cdir-list"] [aria-label="إعادة المحاولة"]').waitFor({ timeout: 15000 }).catch(() => { });
  const t = await page.evaluate(() => { const s = document.querySelector('[data-role="cdir"]'), r = s?.getBoundingClientRect(); return s && [Math.round(r.left + r.width / 2 - innerWidth / 2), Math.round(r.top) > 0, /تعذّر/.test(s.textContent), /لا شركةَ/.test(s.textContent)]; });
  say(JSON.stringify(t) === "[0,true,true,false]", "٥ والورقةُ في وسط الشاشة، وتعذّرُ الجلب يُقال بزرّ إعادةٍ لا «لا شركة»", JSON.stringify(t));
  await ctx.close(); };
await phone("dark").catch(e => say(false, "تعذّر المسار (الداكن)", String(e).slice(0, 200)));     // الأوّلُ وحده يُحمّل الشفرة
await Promise.all([phone("light").catch(e => say(false, "تعذّر المسار (الفاتح)", String(e).slice(0, 200))), desk().catch(e => say(false, "تعذّر المسار (الحاسوب)", String(e).slice(0, 200)))]);
await browser.close(); vite.kill("SIGKILL");
console.log(fail ? "FAIL D1264" : "PASS D1264 — زرّا البحث ودليل الشركات"); process.exit(fail);
