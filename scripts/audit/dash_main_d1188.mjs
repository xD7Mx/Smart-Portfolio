// ─────────────────────────────────────────────────────────────────────────
// ‏D1188 (المالك 2026-12-27): «لوحة التحكم > رئيسي أريد إعادة تصميمها بأسلوب التطبيق وبهويته لأنها حالياً لا تعجبني».
// كانت شبكةً بصفوفٍ ثابتة الارتفاع: فراغاتٌ وتمريرٌ داخل البطاقات، وخاناتٌ بلا شعارات، ومربّعاتُ قطاعاتٍ بألوانٍ غريبةٍ عن الهويّة،
// وعمودا رأس المال والثروة على مقياسٍ واحدٍ فلا يُرى الربحُ بينهما. يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى:
//   ١ خمسةُ أقسامٍ بترتيبها، كلٌّ بارتفاع محتواه، بلا تمريرٍ داخليّ ولا عرضٍ زائد (‏360 · 390 · 820 · 1366)
//   ٢ الأرقامُ أرقامُ الخادم نفسُها: نموُّ العائد، وأوائلُ الارتفاع والانخفاض بترتيبها، والأهداف، والقطاعات، وصافي الربح
//   ٣ الرابحةُ لا تُذكر في المنخفضة ولا الخاسرةُ في المرتفعة
//   ٤ أعمدةُ الأشهر بقدر صافي ربحها حول خطّ الصفر، ولمسُ شهرٍ يكتب رأسَ ماله وثروتَه
//   ٥ هدفٌ سالبٌ أو بلا مرجع: شريطُه فارغٌ تماماً
//   ٦ ترتيبُ الأقسام بالسحب يُحفظ على الخادم ويعود بعد الفتح، ومواضعُ التخطيط القديم ومقاساتُه لا تتغيّر
//   ٧ الهويّة: نصٌّ لا يقلّ عن ‎9.5px‎، وهدفُ لمسٍ لا يقلّ عن ‎32px‎، وتباينٌ ‎≥ 4.5:1‎ في المظهرين
//   ٨ الانتظارُ لا يقول «لا توجد» · وتقليلُ الحركة يُحترم
//    node scripts/audit/dash_main_d1188.mjs          (‏SHOTS=مجلّد يحفظ الصور)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = 5421;
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js", "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href), chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const T0 = Date.now(), say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${process.env.CLOCK ? ((Date.now() - T0) / 1000).toFixed(1) + "s " : ""}${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const near = (a, b, t) => Math.abs(a - b) <= t;

const C = [["1120", "مصرف الراجحي", "البنوك", 11580, 17.11], ["2222", "أرامكو السعودية", "الطاقة", 10647, -9.79], ["7010", "الاتصالات السعودية", "خدمات الاتصالات", 7848, 9.55],
  ["1180", "البنك الأهلي السعودي", "البنوك", 5685, 7.67], ["4190", "جرير للتسويق", "تجزئة السلع الكمالية", 6050, -6.2], ["2280", "المراعي", "إنتاج الأغذية", 5022, 3.1]];
const HOLD = C.map(([symbol, name, sector, v, pct], i) => ({ id: i + 1, company_id: i + 1, company: { id: i + 1, symbol, name, name_ar: name, sector }, current_value: v, market_value: v, unrealized_profit_pct: pct }));
const pt = (date, wealth, contributed) => ({ date, market_value: wealth * .9, cash_balance: wealth * .1, invested_amount: contributed * .9, contributed, net_profit: wealth - contributed });
const HIST = [pt("2026-09-30", 50500, 50000), pt("2026-10-31", 51000, 50000), pt("2026-11-30", 57800, 58000), pt("2026-12-26", 60000, 58000)];
const now = new Date(), ago = n => new Date(now - n * 864e5).toISOString().slice(0, 10);
const EV = [{ date: ago(200), amount: 3000 }, { date: ago(20), amount: 1200 }];
const DATA = { "/portfolio": HOLD, "/holdings": HOLD, "/portfolio/history": HIST, "/portfolio/summary": { market_value: 46832, total_cost: 52000, net_profit: 2000, capital_growth_pct: 3.45 },
  "/cash": { available_cash: 6240 }, "/cash/balance": { available_cash: 6240 }, "/goals/income-timeline": { events: EV, invested: 60000 }, "/goals/builtin-config": { growth_target_pct: 100, order: ["million", "income", "growth"] },
  "/goals/builtin": { million: { current: 60000, target: -1, pct: -6000000 }, income: { current: -500, target: 20000, pct: -2.5 } },
  "/goals/progress": [{ id: 1, name: "صندوق الطوارئ", current_value: 9000, target_value: 15000, target_type: "AMOUNT", pct: 60 }], "/profile": { name: "صقر" } };

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(w, theme, opt = {}) {
  const store = opt.store ?? { layout: null };   // تخطيطُ المالك على الخادم المُحاكى
  const desk = w >= 1024;
  const ctx = await browser.newContext({ viewport: { width: w, height: 900 }, isMobile: !desk, hasTouch: !desk, timezoneId: "Asia/Riyadh", reducedMotion: opt.calm ? "reduce" : "no-preference" });
  const page = await ctx.newPage(), errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  let gate; const held = new Promise(r => { gate = r; });
  await page.route("**/*", async r => {
    const u = new URL(r.request().url());
    if (u.hostname !== "localhost") return r.abort();
    if (!u.pathname.startsWith("/api/v1/")) return r.continue();
    const p = u.pathname.replace("/api/v1", "");
    if (p === "/settings/layout") {
      if (r.request().method() === "POST") store.layout = { ...(store.layout ?? {}), ...JSON.parse(r.request().postData() || "{}") };
      return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: store.layout }) });
    }
    if (opt.wait && /^\/(portfolio|goals)/.test(p)) await held;
    const G = opt.goals;   // ‏D1204: خادمُ أهدافٍ يحفظ ما يُحذف ويُستعاد
    if (G && p === "/goals/builtin-config") { if (r.request().method() === "POST") { const d = JSON.parse(r.request().postData() || "{}"); Object.assign(G.cfg, d, { names: { ...G.cfg.names, ...d.names } }); for (const k in G.cfg.names) if (!G.cfg.names[k]) delete G.cfg.names[k]; } return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: { ...DATA[p], ...G.cfg } }) }); }
    if (G && r.request().method() === "DELETE" && /^\/goals\/\d+$/.test(p)) { G.gone.push(p); return r.fulfill({ status: 200, contentType: "application/json", body: '{"success":true}' }); }
    if (G && r.request().method() === "PATCH") { G.names.push(u.searchParams.get("goal_name")); return r.fulfill({ status: 200, contentType: "application/json", body: '{"success":true}' }); }
    if (G && p === "/goals/progress" && G.gone.length) return r.fulfill({ status: 200, contentType: "application/json", body: '{"success":true,"data":[]}' });
    return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: (opt.data ?? DATA)[p] ?? [] }) });
  });
  await page.addInitScript(([th]) => { localStorage.setItem("sp_token", "probe"); if (!localStorage.getItem("sp-app-store")) localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 })); }, [theme]);
  await page.goto(`http://localhost:${PORT}/portfolio`, { waitUntil: opt.wait ? "commit" : "load", timeout: 30000 }).catch(() => { });
  await page.locator("nav button", { hasText: "لوحة التحكم" }).first().click({ timeout: 15000 }).catch(() => { });
  await page.locator('[data-role="dash-main"]').waitFor({ state: "visible", timeout: 10000 }).catch(() => { });
  await page.waitForTimeout(opt.wait ? 500 : 1500);
  return { ctx, page, errs, gate };
}
const orderOf = page => page.locator('[data-role="dash-main"] > [data-block]').evaluateAll(els => els.map(e => { const r = e.getBoundingClientRect(); return { id: e.dataset.block, o: +getComputedStyle(e).order, t: r.top, r: r.right }; }).sort((a, b) => a.o - b.o).map(e => e.id));

// ══ ١ و٧: كلُّ عرضٍ ومظهر ══
const look = async (w, theme) => {
  const { ctx, page, errs } = await open(w, theme);
  const m = await page.evaluate(() => {
    const main = document.querySelector('[data-role="dash-main"]'), out = { scroll: [], small: [], touch: [], dim: [], over: document.documentElement.scrollWidth - document.documentElement.clientWidth, n: 0 };
    const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
    const lum = ([r, g, b]) => { const f = x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
    const mix = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
    const ground = el => { const st = []; for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e), g = s.backgroundImage.match(/rgba?\([^)]*\)|color\([^)]*\)/g); if (g && s.backgroundImage.includes("gradient")) { st.push(...[rgb(g[g.length - 1])]); if (st[st.length - 1][3] === 1) break; } const c = rgb(s.backgroundColor); if (c[3] > 0) st.push(c); if (c[3] === 1) break; } let base = [255, 255, 255, 1]; if (document.documentElement.classList.contains("dark")) base = [13, 13, 13, 1]; return st.reverse().reduce((b, c) => mix(c, b), base); };
    for (const el of main.querySelectorAll("*")) {
      const s = getComputedStyle(el), r = el.getBoundingClientRect();
      if (r.width < 1 || s.visibility === "hidden") continue;
      if (/auto|scroll/.test(s.overflowY) && el.scrollHeight > el.clientHeight + 1) out.scroll.push(el.className);
      if (el.tagName === "BUTTON" && !el.classList.contains("dm-grip") && (r.height < 32 || r.width < 32)) out.touch.push(`${el.textContent.trim().slice(0, 14)} ${r.width.toFixed(0)}×${r.height.toFixed(0)}`);
      const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(" ");
      if (!own) continue;
      out.n++;
      if (parseFloat(s.fontSize) < 9.5) out.small.push(own.slice(0, 16) + " " + s.fontSize);
      const knob = el.matches?.('.dm-pills button[aria-checked="true"]') && el.parentElement.querySelector("i");   // النصُّ فوق الصبغة المنزلقة
      const svg = el instanceof SVGElement, ink = rgb(svg ? s.fill : s.color), bg = ground(knob || svg ? knob || el.closest("svg").parentElement : el), fg = mix(ink, bg);
      const [x, y] = [lum(fg), lum(bg)].sort((a, b) => b - a), k = (x + .05) / (y + .05);
      if (k < 4.5) out.dim.push(`${own.slice(0, 14)} ${k.toFixed(2)}`);
    }
    return out;
  });
  const ids = await orderOf(page);
  const tag = `${w} ${theme === "dark" ? "الداكن" : "الفاتح"}`;
  say(ids.join() === "growth,movers,goals,sectors,perf" && !m.scroll.length && m.over <= 0 && !errs.length, `${tag}: ١ خمسةُ أقسامٍ بترتيبها، بلا تمريرٍ داخليّ ولا عرضٍ زائد`, [ids.length + " أقسام", ...m.scroll, m.over > 0 ? `زيادة ${m.over}` : "", errs[0] || ""].filter(Boolean).join(" · "));
  say(m.n > 60 && !m.small.length && !m.touch.length && !m.dim.length, `${tag}: ٧ الخطُّ واللمسُ والتباين`, [`${m.n} نصّاً`, ...m.small, ...m.touch, ...m.dim].slice(0, 7).join(" · "));
  if (process.env.SHOTS) { const h = await page.evaluate(() => Math.max(document.documentElement.scrollHeight, (document.querySelector(".app-main")?.scrollHeight || 0) + 120)); await page.setViewportSize({ width: w, height: Math.min(4200, h) }); await page.waitForTimeout(700); await page.screenshot({ path: join(process.env.SHOTS, `dash-${w}-${theme}.png`) }); }
  await ctx.close();
};

// ══ ٢–٥: الأرقامُ والتفاعل ══
const figures = async () => {
  const { ctx, page, errs } = await open(390, "light");
  const T = s => page.locator(`[data-role="dash-main"] ${s}`).first().innerText().then(t => t.replace(/[\s‎‏]+/g, " ").trim()).catch(() => "—");
  const big = await T(".dm-big"), wantPct = (4200 / 60000 * 100).toFixed(2);
  say(big.includes(`+${wantPct}%`) && big.includes("+4,200"), "٢ نموُّ العائد: النسبةُ والمبلغُ من أحداث الخادم", big);
  const at = await page.evaluate(() => { const b = document.querySelector(".dm-big b").getBoundingClientRect(), g = document.querySelector(".dm-big small[data-up]").getBoundingClientRect(); return { mid: Math.round(Math.abs(b.top + b.height / 2 - g.top - g.height / 2)), side: Math.round(b.left - g.right) }; });
  say(at.mid <= 2 && at.side >= 6, "٢ وشارتُه في منتصف الرقم لا أسفلَه، وبينهما فسحة (D1196)", JSON.stringify(at));
  await page.locator('[data-role="dm-range"] button', { hasText: "شهر" }).first().click(); await page.waitForTimeout(500);
  const month = await T(".dm-big");
  say(month.includes("+2.00%") && month.includes("+1,200"), "٢ «شهر» يعدّ ما وقع فيه وحده", month);
  await page.locator('[data-role="dm-unit"] button').first().click(); await page.waitForTimeout(500);
  const sar = await T(".dm-big b");
  say(sar === "+1,200", "٢ وحدةُ الريال تقدّم المبلغ", sar);
  await page.locator('[data-role="dm-range"] button', { hasText: "أسبوع" }).click(); await page.waitForTimeout(500);
  const week = await T('[data-role="dm-growth"] .dm-none');
  say(/لا يوجد عائد/.test(week) && await page.locator('[data-role="dm-range"] button').count() === 4, "٢ فترةٌ بلا عائدٍ تُعلَن وأزرارُها باقية", week);

  const list = role => page.locator(`[data-role="${role}"] li`).evaluateAll(els => els.map(e => [e.querySelector("small span").textContent, parseFloat(e.querySelector("em").textContent)]));
  const [u, d] = [await list("dm-up"), await list("dm-down")];
  say(JSON.stringify(u) === JSON.stringify([["1120", 17.11], ["7010", 9.55], ["1180", 7.67]]) && JSON.stringify(d) === JSON.stringify([["2222", -9.79], ["4190", -6.2]]),
    "٣ الأعلى ارتفاعاً ثلاثةٌ بترتيبها، والمنخفضةُ الخاسرتان وحدهما — لا رابحةَ بينها", JSON.stringify([u, d]));
  const logos = await page.locator('[data-role="dm-movers"] li').evaluateAll(els => els.every(e => e.firstElementChild.getBoundingClientRect().width >= 30));
  say(logos, "٣ ولكلّ شركةٍ شعارُها");

  const goals = await page.locator('[data-role="dm-goal"]').evaluateAll(els => els.map(e => ({ n: e.querySelector("b").textContent.trim(), p: e.querySelector("strong").textContent.trim(), w: e.querySelector(".dm-bar > i").getBoundingClientRect().width, full: e.querySelector(".dm-bar").getBoundingClientRect().width })));
  const by = Object.fromEntries(goals.map(g => [g.n, g]));
  say(goals.length === 4 && by["الوصول للمليون"]?.p === "—" && by["الوصول للمليون"].w === 0 && by["هدف صافي الربح"]?.p === "-3%" && by["هدف صافي الربح"].w === 0, "٥ هدفٌ بلا مرجعٍ وهدفٌ سالب: شريطُهما فارغٌ تماماً", goals.map(g => `${g.n} ${g.p} ${g.w.toFixed(0)}`).join(" · "));
  say(by["استرداد رأس المال"]?.p === "3%" && near(by["استرداد رأس المال"].w / by["استرداد رأس المال"].full, .0345, .01) && by["صندوق الطوارئ"]?.p === "60%" && near(by["صندوق الطوارئ"].w / by["صندوق الطوارئ"].full, .6, .01), "٢ والأهدافُ بنسبها وشريطُها بقدرها");
  await page.locator('[data-role="dm-goal"]', { hasText: "الوصول للمليون" }).click(); await page.waitForTimeout(400);
  say(await page.getByText("تعديل هدف: الوصول للمليون").count() === 1, "٢ ولمسُ الهدف يفتح تعديله");
  await page.getByRole("button", { name: "إلغاء" }).click(); await page.waitForTimeout(400);

  const secs = await page.locator('[data-role="dm-sectors"] li button').evaluateAll(els => els.map(e => [e.querySelector("span").textContent, parseFloat(e.querySelector("b").textContent)]));
  const total = HOLD.reduce((s, h) => s + h.current_value, 0);
  say(secs.length === 5 && secs[0][0] === "البنوك" && near(secs[0][1], (11580 + 5685) / total * 100, .06) && near(secs.reduce((s, x) => s + x[1], 0), 100, .3) && secs.every((x, i) => !i || x[1] <= secs[i - 1][1]), "٢ القطاعاتُ مرتّبةٌ ومجموعُها مئة", secs.map(x => x.join(" ")).join(" · "));
  await page.locator('[data-role="dm-sectors"] li button').first().click(); await page.waitForTimeout(400);
  const picked = await T('[data-role="dm-sectors"] li button[aria-pressed="true"]');
  say(picked.includes("17,265"), "٢ ولمسُ قطاعٍ يكتب قيمتَه", picked);

  const net = await page.locator('[data-role="perf-net"]').evaluateAll(els => els.map(e => { const bar = e.previousElementSibling, z = parseFloat(getComputedStyle(bar.closest(".dm-months")).getPropertyValue("--zero")), box = bar.parentElement.getBoundingClientRect(), r = bar.getBoundingClientRect(); return { t: e.textContent.trim(), h: r.height, up: r.bottom <= box.top + box.height * z / 100 + 1.5, hit: (() => { const a = e.getBoundingClientRect(), c = bar.closest(".dm-month").querySelector(".dm-cap i").getBoundingClientRect(); return a.bottom > c.top + 1; })() }; }));
  say(net.map(x => x.t).join() === "+500,+1,000,−200,+2,000" && net.map(x => x.up).join() === "true,true,false,true" && near(net[1].h / net[3].h, .5, .02) && near(net[2].h / net[3].h, .1, .02) && !net.some(x => x.hit), "٤ عمودُ كلّ شهرٍ بقدر صافي ربحه حول خطّ الصفر، ورقمُه لا يلامس رأسَ المال", net.map(x => `${x.t} ${x.h.toFixed(0)}`).join(" · "));
  const p0 = await T('[data-role="dm-perf-pick"]');
  await page.locator(".dm-month").first().click(); await page.waitForTimeout(400);
  const p1 = await T('[data-role="dm-perf-pick"]');
  say(p0.includes("58,000") && p0.includes("60,000") && p1.includes("50,000") && p1.includes("50,500"), "٤ والشهرُ المختارُ يكتب رأسَ ماله وثروتَه", `${p0} ⇐ ${p1}`);
  say(!errs.length, "٢ لا خطأ في الصفحة", errs[0] || "");
  await ctx.close();
};

// ══ ٦: السحبُ يُحفظ ولا يمسّ التخطيطَ القديم ══
const drag = async () => {
  const store = { layout: null }, a = await open(1366, "light", { store });
  const strip = g => JSON.stringify(g.map(({ i, x, y, w, h }) => [i, x, y, w, h]));
  const before = await a.page.evaluate(() => JSON.parse(localStorage.getItem("sp-app-store")).state.layouts?.default?.grid ?? null);
  await a.page.locator('[data-block="sectors"]').evaluate(e => e.scrollIntoView({ block: "center" })); await a.page.waitForTimeout(400);
  const g = await a.page.locator('[data-block="sectors"] .dm-grip').boundingBox(), to = await a.page.locator('[data-block="goals"]').boundingBox();
  await a.page.mouse.move(g.x + 36, g.y + 12); await a.page.mouse.down(); await a.page.mouse.move(to.x + to.width / 2, to.y + to.height / 2, { steps: 8 });
  await a.page.waitForTimeout(60);
  const slide = await a.page.locator('[data-block="goals"]').evaluate(e => e.getAnimations().some(x => x.playState === "running" && !x.animationName));
  await a.page.waitForTimeout(450); await a.page.mouse.up();
  for (let i = 0; i < 60 && !store.layout?.layouts?.default?.grid?.some(x => x.o != null); i++) await sleep(100);   // الحفظُ مؤجَّلٌ لحظةً ليجمع التعديلات
  const after = await orderOf(a.page), grid = store.layout?.layouts?.default?.grid ?? [];
  say(after.join() === "growth,movers,sectors,goals,perf" && slide, "٦ السحبُ من المقبض يبدّل القسمين بانزلاقٍ لا قفزة", after.join(" · "));
  say(grid.length >= 10 && (!before || strip(grid) === strip(before)) && grid.every(x => Number.isInteger(x.o)), "٦ ويُحفظ على الخادم، ومواضعُ التخطيط القديم ومقاساتُه كما هي", `${grid.length} عنصراً`);
  await a.ctx.close();
  const b = await open(390, "dark", { store }); const again = await orderOf(b.page);
  say(again.join() === after.join(), "٦ ويعود بعد الفتح على جهازٍ آخر", again.join(" · "));
  await b.ctx.close();
};

// ══ ٨ ══
const rest = async () => {
  // الحيازاتُ تصل قبل ظهور التبويبات (الصفحةُ كلُّها تنتظرها)، فالمنتظرُ هنا العائدُ والأهدافُ والأداء
  const w = await open(390, "light", { wait: true });
  const t = await w.page.locator('[data-role="dash-main"]').innerText().catch(() => ""), waits = await w.page.locator(".dm-wait").count();
  w.gate(); await w.page.waitForTimeout(900);
  const done = await w.page.locator(".dm-wait").count();
  say(waits === 3 && t.includes("نمو العائد") && !/لا توجد|لا يوجد/.test(t) && done === 0, "٨ الانتظارُ أقسامٌ بحجمها — لا «لا توجد» قبل وصول البيانات", `${waits} ⇐ ${done}`);
  await w.ctx.close();
  const c = await open(390, "light", { calm: true });
  const moving = await c.page.evaluate(() => document.querySelector('[data-role="dash-main"]').getAnimations({ subtree: true }).length);
  say(moving === 0, "٨ وتقليلُ الحركة يُحترم", `${moving} حركة`);
  await c.ctx.close();
};

// ══ ٩ الأساسيّان اثنان، وكلُّ هدفٍ يُحذف ويُعدَّل اسمُه، والجاهزُ خيارٌ في نافذة الإضافة (D1204) ══
const drop = async () => {
  const goals = { cfg: { hidden: ["income"] }, gone: [], names: [] }, { ctx, page, errs } = await open(390, process.env.GTHEME || "light", { goals });
  const names = () => page.locator('[data-role="dm-goal"] b').allTextContents(), row = n => page.locator('[data-role="dm-goal"]', { hasText: n }).first(), del = page.locator('[data-role="goal-delete"] button').first();
  const shot = n => process.env.SHOTS ? page.screenshot({ path: join(process.env.SHOTS, `goal-${n}.png`) }) : null, name = page.locator('[data-role="goal-name"]');
  const save = page.getByRole("button", { name: "حفظ", exact: true });
  say((await names()).sort().join() === ["استرداد رأس المال", "الوصول للمليون", "صندوق الطوارئ"].sort().join(), "٩ الأساسيّان اثنان ومعهما أهدافُ المالك", (await names()).join(" · "));
  await row("الوصول للمليون").click(); await page.waitForTimeout(400); await name.fill("بيت العمر"); await shot("edit"); await save.click(); await page.waitForTimeout(700);
  await row("صندوق الطوارئ").click(); await page.waitForTimeout(400); await name.fill("صندوق السفر"); await save.click(); await page.waitForTimeout(700);
  say((await names()).includes("بيت العمر") && goals.cfg.names?.million === "بيت العمر" && goals.names.join() === "صندوق السفر", "٩ والاسمُ يُعدَّل في الأساسيّ وفي هدف المالك", [...await names(), ...goals.names].join(" · "));
  await row("بيت العمر").click(); await page.waitForTimeout(400); await del.click(); await page.waitForTimeout(300);
  const asked = (await del.textContent()).trim(), still = goals.cfg.hidden.length === 1; await shot("delete"); await del.click(); await page.waitForTimeout(700);
  say(asked === "تأكيد الحذف" && still && goals.cfg.hidden.includes("million") && !(await names()).includes("بيت العمر"), "٩ والحذفُ بعد تأكيدٍ لا من اللمسة الأولى", (await names()).join(" · "));
  for (const n of ["صندوق", "استرداد رأس المال"]) { await row(n).click(); await page.waitForTimeout(400); await del.click(); await page.waitForTimeout(120); await del.click(); await page.waitForTimeout(600); }
  say(!(await names()).length && goals.gone.join() === "/goals/1" && await page.locator('[data-role="dm-goals"]').getByText("لا توجد أهداف حالياً.").count() === 1, "٩ وتُحذف كلُّها، ويُقال «لا توجد أهداف حالياً.»");
  await page.getByRole("button", { name: "إضافة هدف", exact: true }).first().click(); await page.waitForTimeout(400); await shot("ready");
  const chips = await page.locator('[data-role="goals-ready"] button').allTextContents(), back = await page.getByText(/استعادة|تستعيد|محذوفة/).count();
  await page.locator('[data-role="goals-ready"] button', { hasText: "استرداد رأس المال" }).click(); await page.waitForTimeout(450); await shot("picked");
  const filled = await name.inputValue(), date = await page.getByText("تاريخ مستهدف").isVisible(), kind = await page.getByText("نوع الهدف").isVisible();
  await name.fill("عودة المال"); await page.getByRole("button", { name: "إضافة الهدف" }).click(); await page.waitForTimeout(700);
  say(chips.join() === "الوصول للمليون,استرداد رأس المال,هدف صافي الربح" && !back && filled === "استرداد رأس المال" && !date && !kind, "٩ والجاهزةُ خياراتٌ تملأ نموذج الإضافة، بلا كلمة استعادة", chips.join(" · "));
  say((await names()).join() === "عودة المال" && goals.cfg.hidden.sort().join() === "income,million" && goals.cfg.growth_target_pct === 100 && !errs.length, "٩ وتُضاف بالاسم الذي يكتبه المالك", `${(await names()).join()} ${errs[0] || ""}`);
  await ctx.close();
};

await Promise.all([look(360, "light"), look(390, "dark"), figures(), drag()]);
await Promise.all([look(820, "light"), look(1366, "light"), look(1366, "dark"), rest(), drop()]);
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
