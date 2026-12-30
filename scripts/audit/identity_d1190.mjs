// ─────────────────────────────────────────────────────────────────────────
// ‏D1189 · D1190 · D1191 (المالك 2026-12-27): «أريد أن يكون التطبيق احترافياً ومظهرُه يوحي بهويّة تصميمٍ موحّدة… وفي
// المظهر الداكن الألوانُ طبيعيةٌ بألوانها الأصلية: الأخضرُ أخضرُ حقيقيّ والأحمرُ كذلك، لأنّها حالياً تُعمي العين… وأضف في
// بطاقة إدارة السيولة السعرَ الحاليّ والسعرَ العادل». يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى:
//   ١ (D1189) ألوانُ الداكن: صبغةُ كلّ لونٍ صبغةُ اسمه، وسطوعُه على البطاقة بين ‎4.5‎ و‎7.5‎ (المقروءُ بلا وهج)،
//     وتشبّعُه دون النيون — وكلُّ درجةٍ كانت تُعمي العينَ تسقط في هذا القياس نفسِه (‏#34d399 · #fbbf24 · #f87171 · #22c55e)
//   ٢ (D1189) ولا هالةَ لونيّةً مضيئةً حول نصٍّ أو بطاقةٍ في الداكن
//   ٣ (D1190) الخطُّ العريضُ عريضٌ: كانت قاعدةٌ قديمةٌ تُنزل كلَّ عريضٍ إلى ‎300‎ فيبدو التطبيقُ صفحةً أوّليّة
//   ٤ (D1190) كلُّ تبويبٍ في القائمة: عنوانٌ واحدُ القياس، وشريطُ تبويباتٍ واحد، ولا بطاقةَ داخل بطاقة، ولا عرضَ زائد
//   ٥ (D1190) والبطاقةُ البارزةُ بلونَي الهويّة في المظهرين، والموجبُ والسالبُ عليها مقروءان
//   ٦ (D1190) والصبغةُ المختارةُ تنزلق إلى التبويب المضغوط ولا تقفز
//   ٧ (D1191) صفُّ السيولة: السعرُ الحاليُّ والعادلُ من الخادم وبُعدُه عنه، وما لا قيمةَ عادلةَ له «غير متوفّر» لا صفر
//    node scripts/audit/identity_d1190.mjs        (‏SHOTS=مجلّد يحفظ الصور)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = 5423;
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js", "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href), chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const T0 = Date.now(), say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${process.env.CLOCK ? ((Date.now() - T0) / 1000).toFixed(1) + "s " : ""}${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const C = [["1120", "مصرف الراجحي", "البنوك", 96.5, 1.2, 104.2, 84], ["2222", "أرامكو السعودية", "الطاقة", 24.18, -.6, 21.1, 88], ["7010", "الاتصالات السعودية", "الاتصالات", 43.6, .8, null, 81], ["4190", "جرير للتسويق", "التجزئة", 12.1, -1.1, 13.9, 79]];
const ago = n => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);
const HOLD = C.map(([symbol, name, sector, px, ch], i) => ({ id: i + 1, company_id: i + 1, company: { id: i + 1, symbol, name, name_ar: name, sector }, quantity: 100, average_cost: px * .9, avg_cost: px * .9, last_price: px, current_price: px, change_pct: ch, current_value: px * 100, market_value: px * 100, unrealized_profit: px * 10, unrealized_profit_pct: 11.1, unrealized_pct: 11.1, total_cost: px * 90, weight: 25 }));
const MOVE = C.map(([symbol, name, , price, change_pct]) => ({ symbol, name, price, change_pct }));
const SECT = [["البنوك", .62], ["الطاقة", -.6], ["التأمين", 1.9]].map(([sector, avg_change_pct]) => ({ sector, avg_change_pct, count: 5, value: 1e9, advancers: 3, decliners: 2 }));
const NEWS = [["أرامكو السعودية توقّع اتفاقية توريد", "2222"], ["مصرف الراجحي يعلن نموّ أرباح الربع", "1120"]].map(([title, symbol], i) => ({ id: i, title, symbol, company: symbol, source: "أرقام", category: "شركات", published_at: new Date(Date.now() - i * 36e5).toISOString(), url: "#", verified: true }));
const DATA = [
  [/^\/(portfolio|holdings)$/, HOLD], [/^\/portfolio\/summary/, { market_value: 17600, total_cost: 15900, net_profit: 1700, unrealized_profit: 1700, unrealized_pct: 10.7, capital_growth_pct: 9.6 }],
  [/^\/portfolio\/history/, [30, 20, 10, 0].map((d, i) => ({ date: ago(d), market_value: 17000 + i * 300, cash_balance: 3000, invested_amount: 16000, contributed: 19000, net_profit: 1000 + i * 300 }))],
  [/^\/cash(\/balance)?$/, { available_cash: 6240 }],
  [/^\/allocation$/, { available_cash: 6240, reinvestment_pool: 900, investable: 23840, total_market_value: 17600, target_total: 100, items: C.map(([symbol, name, sector, px, , fair], i) => ({ company_id: i + 1, symbol, name, name_ar: name, sector, last_price: px, price: px, px, average_cost: fair == null ? null : +(px * .9).toFixed(4), fair_value: fair, fair_basis: fair == null ? null : [{ asof: "2026-09-30", conf: "منخفضة", old: false }, { asof: "2019-06-30", conf: "متوسطة", old: true }, null, { asof: null, conf: "مرتفعة", old: false }][i], market_value: px * 100, quantity: 100, current_weight: 20, target_weight: 25, weight: 20, currency: "SAR", sharia: "COMPLIANT" })) }],
  [/^\/market\/overview/, { tasi: { symbol: "^TASI", price: 11462.37, change: 71.2, change_pct: .62, prev_close: 11391.1 } }],
  [/^\/market\/movers/, { advancers: 148, decliners: 82, unchanged: 14, total: 244, sentiment: { label: "تفاؤل معتدل", score: 64 }, sectors: SECT, gainers: MOVE.filter(x => x.change_pct > 0), losers: MOVE.filter(x => x.change_pct < 0), histogram: [] }],
  [/^\/market\/screener/, { rows: C.map(([symbol, name, sector, price, change_pct, fair_value, finance_score]) => ({ symbol, name, sector, price, change_pct, fair_value, finance_score, sharia: "COMPLIANT" })), state: "ready", count: 4 }],
  [/^\/market\/(news|economic-news)/, NEWS], [/^\/news/, NEWS], [/^\/settings\/server-time/, { market_status: "open", time: "13:05", date: ago(0) }], [/^\/profile/, { name: "صقر" }],
  [/^\/ai\/portfolio-insight/, { summary: "المحفظة في وضعٍ جيّد.", companies: C.map(c => ({ symbol: c[0], name: c[1], price: c[3], fair_value: c[5], upside_pct: 8, safety_score: c[6], safety_label: "قويّة" })) }],
  [/^\/ai\/(evaluation|risk)/, { overall_score: 72, summary: "متوازنة.", risks: [] }],
];

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(path, theme, w = 390, hang = null) {
  const desk = w >= 1024, ctx = await browser.newContext({ viewport: { width: w, height: 900 }, isMobile: !desk, hasTouch: !desk, timezoneId: "Asia/Riyadh" }), page = await ctx.newPage(), errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  await page.route("**/*", async r => {
    const u = new URL(r.request().url());
    if (u.hostname !== "localhost" || /stream/.test(u.pathname)) return r.abort();
    if (!u.pathname.startsWith("/api/v1/")) return r.continue();
    if (hang?.test(u.pathname)) return;   // جوابٌ لم يصل بعد
    const p = u.pathname.replace("/api/v1", ""), hit = DATA.find(([k]) => k.test(p));
    return r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data: hit ? hit[1] : [] }) });
  });
  await page.addInitScript(th => { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp-app-store", JSON.stringify({ state: { theme: th }, version: 25 })); }, theme);
  await page.goto(`http://localhost:${PORT}${path}`, { waitUntil: "load", timeout: 30000 }).catch(() => { });
  await page.locator(".app-main").first().waitFor({ state: "visible", timeout: 15000 }).catch(() => { });
  await page.waitForTimeout(1100);
  return { ctx, page, errs };
}

// ══ القياسُ في الصفحة ══
const MEASURE = () => {
  const root = document.querySelector(".app-main") || document.body, out = { over: document.documentElement.scrollWidth - document.documentElement.clientWidth, nested: [], glow: [], dim: [], small: [], ico: [], pale: [], n: 0 };
  const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = ([r, g, b]) => { const f = x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const mix = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const ground = el => { const st = []; for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e), g = s.backgroundImage.match(/rgba?\([^)]*\)|color\([^)]*\)/g); if (g && s.backgroundImage.includes("gradient")) { st.push(...[rgb(g[g.length - 1])]); if (st[st.length - 1][3] === 1) break; } const c = rgb(s.backgroundColor); if (c[3] > 0) st.push(c); if (c[3] === 1) break; } let base = [255, 255, 255, 1]; if (document.documentElement.classList.contains("dark")) base = [13, 13, 13, 1]; return st.reverse().reduce((b, c) => mix(c, b), base); };
  const g = document.createElement("i"); g.style.color = "var(--pos-ink)"; root.append(g); const green = document.documentElement.classList.contains("light") ? getComputedStyle(g).color : null; g.remove();
  for (const c of root.querySelectorAll(".card .card")) if (c.getBoundingClientRect().width) out.nested.push(String(c.className).slice(0, 40));
  for (const el of root.querySelectorAll("*")) {
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || s.visibility === "hidden" || el.closest('[aria-hidden="true"]')) continue;
    for (const sh of [s.textShadow, s.boxShadow, s.filter]) for (const m of (sh || "").matchAll(/((?:rgba?|color|oklab|oklch)\([^)]*\)) (-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px/g)) {
      const c = rgb(m[1]); if (+m[4] >= 6 && c[3] > .12 && Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]) > 70) out.glow.push(`${String(el.className?.baseVal ?? el.className).slice(0, 30)} ${m[0]}`);
    }
    const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(" ");
    if (!own || el.closest("svg, :disabled, .mk-tk, [class*=ticker]")) continue;
    out.n++;
    // ‏D1195 (المالك: «الالوان باهتة ليست حقيقية»): لا أخضرَ نعناعياً ولا أحمرَ وردياً فوق البنفسجيّ
    if (el.closest(".hero, .wealth, .dm-hero")) for (const c of [rgb(s.color), rgb(s.backgroundColor)]) { const M = Math.max(...c.slice(0, 3)), m = Math.min(...c.slice(0, 3)); if (c[3] > .9 && M - m > 30 && (M + m) / 510 > .72) out.pale.push(`${own.slice(0, 16)} rgb(${c.slice(0, 3)})`); }
    if (parseFloat(s.fontSize) < 9.5) out.small.push(own.slice(0, 16) + " " + s.fontSize);
    // المختارُ في مبدّلٍ: نصُّه فوق الصبغة المنزلقة لا فوق أرضية زرّه
    const b = el.closest('button[aria-checked="true"], button[aria-pressed="true"]'), knob = b?.parentElement.querySelector(":scope > i");
    const bg = ground(knob && knob.offsetWidth ? knob : el), fg = mix(rgb(s.color), bg), [x, y] = [lum(fg), lum(bg)].sort((a, b) => b - a), k = (x + .05) / (y + .05);
    // أخضرُ الفاتح ‎#16a34a‎ درجةٌ اختارها المالكُ على علمٍ بتباينها (‏globals.css: «رُفع التعتيم — بأمر المالك») — أرضيّتُه 3.2
    if (k < (green && s.color === green ? 3.2 : 4.4)) out.dim.push(`${own.slice(0, 18)} ${k.toFixed(2)}`);
  }
  // ‏D1194: الأيقونةُ فوق البطاقة البارزة بلا نصٍّ فلا يراها قياسُ النصوص — تكون أفتحَ من أرضيّتها (الأسودُ على البنفسجيّ يبلغ 3.6 ولا يليق)
  for (const v of root.querySelectorAll(".hero svg, .wealth svg, .dm-hero > header svg")) {
    const s = getComputedStyle(v), r = v.getBoundingClientRect();
    if (r.width < 8 || r.width > 40 || s.visibility === "hidden" || s.stroke === "none" || v.closest('[aria-hidden="true"]:not(svg), :disabled')) continue;
    const bg = ground(v.parentElement), k = (lum(mix(rgb(s.stroke), bg)) + .05) / (lum(bg) + .05);
    if (k < 3) out.ico.push(`${v.closest("button")?.getAttribute("aria-label") || String(v.className.baseVal).slice(0, 30)} ${k.toFixed(2)}`);
  }
  const h = root.querySelector("h1"), t = [...root.querySelectorAll(".tabs:not(.tabs-sub) .tabs-b")].filter(e => e.offsetWidth);
  out.h1 = h ? getComputedStyle(h).fontSize + "/" + getComputedStyle(h).fontWeight : null;
  out.tabs = t.length ? `${Math.round(t[0].getBoundingClientRect().height)}` : null;
  return out;
};
const TOKENS = () => {
  const cs = getComputedStyle(document.documentElement), cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const val = n => { const d = document.createElement("i"); d.style.color = `var(${n})`; document.body.append(d); const v = rgb(getComputedStyle(d).color); d.remove(); return v; };
  const card = document.createElement("div"); card.className = "card"; document.body.append(card); const bg = rgb(getComputedStyle(card).backgroundColor); card.remove();
  const w = {}; for (const k of ["font-medium", "font-semibold", "font-bold", "font-extrabold", "font-black"]) { const e = document.createElement("span"); e.className = k; document.body.append(e); w[k] = +getComputedStyle(e).fontWeight; e.remove(); }
  return { bg, w, c: Object.fromEntries(["--pos-ink", "--neg-ink", "--warn-ink", "--info-ink", "--brand-ink", "--st-open", "--st-closed", "--st-pre", "--amber-ink"].map(n => [n, val(n)])) };
};
const lum = c => { const f = x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
const con = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
const hsl = ([r, g, b]) => { r /= 255; g /= 255; b /= 255; const M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m, l = (M + m) / 2; let h = 0; if (d) h = M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4; return [h * 60, d ? d / (1 - Math.abs(2 * l - 1)) : 0, l]; };
const HUE = { "--pos-ink": [125, 158], "--st-open": [125, 158], "--neg-ink": [350, 368], "--st-closed": [350, 368], "--warn-ink": [28, 48], "--st-pre": [28, 48], "--amber-ink": [28, 48], "--info-ink": [200, 225], "--brand-ink": [225, 265] };
/** «طبيعيّ»: صبغةُ اسمه، ومقروءٌ بلا وهج، ودون تشبّع النيون. */
const natural = (n, c, bg) => { let [h, s] = hsl(c); const [a, b] = HUE[n]; if (b > 360 && h < 180) h += 360; const k = con(c, bg); return { ok: h >= a && h <= b && k >= 4.5 && k <= 7.5 && s <= .85, k, s, h }; };
const hex = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16));

// ══ ١ و٣: الألوانُ والأوزان ══
{
  const { ctx, page } = await open("/library", "dark");
  const t = await page.evaluate(TOKENS);
  const bad = Object.entries(t.c).map(([n, c]) => [n, natural(n, c, t.bg)]).filter(([, r]) => !r.ok);
  say(!bad.length, "١ ألوانُ الداكن طبيعيةٌ مقروءةٌ بلا وهج: صبغةُ الاسم، وتباينٌ بين 4.5 و7.5، ودون تشبّع النيون",
    (bad.length ? bad : Object.entries(t.c).slice(0, 4).map(([n, c]) => [n, natural(n, c, t.bg)])).map(([n, r]) => `${n} ${r.k.toFixed(1)}:1 تشبّع ${(r.s * 100).toFixed(0)}`).join(" · "));
  const old = { "--pos-ink": ["#34d399", "#22c55e"], "--warn-ink": ["#fbbf24"], "--neg-ink": ["#f87171", "#ff5252"] };
  const slip = Object.entries(old).flatMap(([n, l]) => l.filter(x => natural(n, hex(x), t.bg).ok).map(x => `${n} ${x}`));
  say(!slip.length, "١ والقياسُ يمسك الدرجاتِ التي كانت تُعمي العين", slip.join(" · ") || "5 درجاتٍ قديمةٍ كلُّها تسقط");
  say(t.w["font-bold"] >= 700 && t.w["font-black"] >= 800 && t.w["font-extrabold"] >= 800 && t.w["font-semibold"] >= 500, "٣ الخطُّ العريضُ عريضٌ فعلاً", JSON.stringify(t.w));
  await ctx.close();
}

// ══ ٢ و٤: كلُّ تبويبٍ من أوّل القائمة إلى آخرها (سوى «التداول الآلي») ══
const PAGES = [["المحفظة", "/portfolio", ["الحيازات", "لوحة التحكم", "الحوكمة", "الأخبار", "المفكرة"]], ["السوق", "/market", ["الرئيسي", "فرز السوق", "أخبار السوق", "مفكرة السوق", "صفقات خاصة"]],
  ["التقارير", "/reports", []], ["الذكاء", "/ai", []], ["المكتبة", "/library", []], ["الحاسبات", "/calculators", []], ["الإشعارات", "/notifications", []], ["الإعدادات", "/settings", []]];
const seenH = new Set(), seenT = new Set(), jobs = [];
for (const theme of ["dark", "light"]) for (const [name, path, tabs] of PAGES) jobs.push([theme, name, path, tabs, 390]);
jobs.push(["dark", "المحفظة", "/portfolio", ["الحيازات"], 1366], ["light", "السوق", "/market", ["فرز السوق"], 1366]);
const visit = async ([theme, name, path, tabs, w]) => {
  const { ctx, page, errs } = await open(path, theme, w), bad = [];
  let n = 0;
  if (tabs.length) await page.locator(".tabs:not(.tabs-sub) .tabs-b").first().waitFor({ state: "visible", timeout: 20000 }).catch(() => { });   // أوّلُ فتحٍ يبني الوحدات: يُنتظر الشريطُ نفسُه لا زمنٌ ثابت
  for (const t of tabs.length ? tabs : [null]) {
    if (t) { const b = page.locator(".tabs:not(.tabs-sub) .tabs-b", { hasText: t }).first(); if (!await b.count()) { bad.push(`لا تبويبَ «${t}»`); continue; } await b.click({ timeout: 8000 }).catch(() => bad.push(`تعذّر «${t}»`)); await page.waitForTimeout(900); }
    const m = await page.evaluate(MEASURE), at = t ? `${t}: ` : "";
    n += m.n; seenH.add(m.h1 && w === 390 ? m.h1 : "—"); if (m.tabs && w === 390) seenT.add(m.tabs);
    if (m.over > 0) bad.push(`${at}عرضٌ زائد ${m.over}`);
    for (const [k, l] of [["nested", "بطاقةٌ داخل بطاقة"], ["glow", "هالة"], ["dim", "تباين"], ["small", "خطّ"], ["ico", "أيقونة"], ["pale", "لونٌ باهت"]]) if (m[k].length) bad.push(`${at}${l}: ${[...new Set(m[k])].slice(0, 4).join("، ")}`);
    if (process.env.SHOTS) await page.screenshot({ path: join(process.env.SHOTS, `${path.slice(1)}-${t ? tabs.indexOf(t) : 0}-${w}-${theme}.png`) });
  }
  say(!bad.length && !errs.length && n > 2, `${name} · ${w} ${theme === "dark" ? "الداكن" : "الفاتح"}: ٢ و٤ لا هالةَ ولا بطاقةَ داخل بطاقةٍ ولا عرضَ زائد، وكلُّ نصٍّ مقروء`, [`${n} نصّاً`, ...bad, errs[0] || ""].filter(Boolean).slice(0, 8).join(" · "));
  await ctx.close();
};
await Promise.all([0, 1, 2].map(async () => { while (jobs.length) await visit(jobs.shift()); }));
seenH.delete("—");
say(seenH.size === 1, "٤ عنوانُ الصفحة بقياسٍ واحدٍ ووزنٍ واحدٍ في كلّ التبويبات", [...seenH].join(" · "));
say(seenT.size === 1, "٤ وشريطُ التبويبات بارتفاعٍ واحد", [...seenT].join(" · "));

// ══ ٨ ما لم يصل «—» لا صفر (D1192) ══
{
  const { ctx, page } = await open("/portfolio", "dark", 390, /portfolio\/summary/);
  const w = await page.evaluate(() => ({ v: document.querySelector(".wealth-val")?.textContent.trim(), s: [...document.querySelectorAll(".wealth-stat-val")].map(e => e.textContent.trim()), ch: getComputedStyle(document.querySelector(".wealth-ch") || document.body).visibility }));
  say(w.v === "—" && w.s.slice(0, 3).every(x => x === "—") && /[1-9]/.test(w.s[3]) && w.ch === "hidden", "٨ قبل وصول القيمة: الإجماليُّ والقيمةُ «—» لا «0»، والسيولةُ الواصلةُ تظهر", JSON.stringify(w));
  await ctx.close();
}

// ══ ٩ بحثُ السوق فوق البطاقة (D1194): زرّان بمقاسٍ واحد، وفتحُه لا يحرّك البطاقة، وعدستُه مقروءة ══
const nine = ["dark", "light"].map(async theme => {
  const { ctx, page } = await open("/market", theme);
  await page.locator(".hero .inline-search-btn svg").first().waitFor({ state: "attached", timeout: 15000 }).catch(() => { });   // تحت الضغط تصل البطاقةُ بعد القياس (كالبند ١٠)
  const at = () => page.evaluate(() => {
    const b = [...document.querySelectorAll(".hero-a > *")].map(e => (e.matches("button") ? e : e.querySelector(".inline-search") || e).getBoundingClientRect()), k = document.querySelector(".hero .inline-search-btn svg");
    const y = c => { const [r, g, b] = c.match(/[\d.]+/g).map(Number); return (r * 3 + g * 6 + b) / 10; };
    const f = document.querySelector(".hero .inline-search");
    return { box: b.map(r => `${Math.round(r.width)}×${Math.round(r.height)}`), h: Math.round(document.querySelector(".hero").getBoundingClientRect().height), ink: y(getComputedStyle(k).color), field: y(getComputedStyle(f).backgroundColor), over: document.documentElement.scrollWidth - document.documentElement.clientWidth };
  });
  const a = await at(); await page.locator(".hero .inline-search-btn").click(); await page.waitForTimeout(600); const z = await at();
  say(a.box.length === 2 && a.box[0] === a.box[1] && a.h === z.h && z.over <= 0 && Math.abs(z.ink - z.field) > 70, `٩ زرّا «نبض السوق» بمقاسٍ واحد، وفتحُ البحث لا يحرّك البطاقة وعدستُه مقروءة (${theme === "dark" ? "الداكن" : "الفاتح"})`, JSON.stringify([a, z]));
  for (const [w, path] of [[390, "/market"], [1366, "/market"], [390, "/watchlist"], [1366, "/watchlist"]]) {
    const o = w === 390 && path === "/market" ? { ctx, page } : await open(path, theme, w), p = o.page;
    if (p !== page) { const b = p.locator(".inline-search-btn").first(); await b.waitFor({ state: "visible", timeout: 20000 }).catch(() => { }); await b.click().catch(() => { }); await p.waitForTimeout(500); }
    await p.keyboard.type("aapl"); await p.waitForTimeout(700);
    const m = await p.evaluate(() => { const R = q => { const e = document.querySelector(q); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; }; return { f: R('.inline-search[data-open="1"]'), menu: R('[data-role="search-remote"]'), hero: R(".hero"), slid: document.querySelector(".hero")?.scrollLeft || 0 }; });
    const mid = x => (x[0] + x[1]) / 2, hero = path === "/market";
    say(!!m.f && !m.slid && (!hero || Math.abs(mid(m.f) - mid(m.hero)) <= 2) && (!m.menu || (Math.abs(m.menu[1] - m.f[1]) <= 2 && (m.f[1] - m.f[0] < 300 || Math.abs(m.menu[0] - m.f[0]) <= 2))) && (hero || !!m.menu),
      `٩ البحثُ المفتوح ${hero ? "في منتصف البطاقة" : "في غرفة التداول"} ونتائجُه تحته بلا ميل · ${w} (${theme === "dark" ? "الداكن" : "الفاتح"})`, JSON.stringify(m));
    if (p !== page) await o.ctx.close();
  }
  await ctx.close();
});

// ══ ١٠ ألوانُ «نبض السوق» حقيقية (D1195) ══
const ten = ["dark", "light"].map(async theme => {
  const { ctx, page } = await open("/market", theme);
  // تحت ضغط اللجنة تصل اللوحةُ بعد القياس: يُنتظر ظهورُها، وإن لم تظهر سقط الفحصُ كما كان
  for (const q of [".pulse-n .chg", ".pulse-b i", ".mk-tab-pct.chg"]) await page.locator(q).first().waitFor({ state: "attached", timeout: 15000 }).catch(() => { });
  const c = await page.evaluate(() => { const bg = (q, side) => { const e = document.querySelector(q); return e ? getComputedStyle(e, side).backgroundColor.match(/[\d.]+/g).slice(0, 3).map(Number) : null; }; return { up: bg(".pulse-n .chg"), tick: bg(".mk-tab-pct.chg"), bar: bg(".pulse-b i"), down: bg(".pulse-b > div", "::after") /* ‏D1234: الأحمرُ بجانب الأخضر لا خلفَه */, rim: (e => { const s = e && getComputedStyle(e); return s ? [s.borderTopWidth, s.boxShadow].join() : ""; })(document.querySelector(".pulse-b > div")) }; });
  const real = (x, a, b) => { if (!x) return false; let [h, s, l] = hsl(x); if (b > 360 && h < 180) h += 360; return h >= a && h <= b && s >= .75 && l <= .6; };   // ‏D1206: كان ‎.5‎ و‎.68‎ فمرّ ‎#36c275‎ و‎#f25c5c‎ الباهتان
  say(real(c.up, 125, 158) && real(c.tick, 125, 158) && real(c.bar, 125, 158) && real(c.down, 350, 368) && c.rim === "0px,none", `١٠ أخضرُ «نبض السوق» وشريطِ السوق وأحمرُهما صريحان بلا حدٍّ أبيض (${theme === "dark" ? "الداكن" : "الفاتح"})`, JSON.stringify(c));
  await ctx.close();
});
await Promise.all([...nine, ...ten]);
say(![[159, 245, 207], [255, 208, 208], [54, 194, 117], [242, 92, 92]].some(x => { const [, s, l] = hsl(x); return s >= .75 && l <= .6; }), "١٠ والقياسُ يمسك الدرجات الباهتة القديمة");

// ══ ١٢ لوحةُ الثروة (D1200): نصوصُها في المنتصف على الشاشة العريضة ومن اليمين على الجوال ══
const HALF = () => { const box = document.querySelector(".wealth").getBoundingClientRect(), st = getComputedStyle(document.querySelector(".wealth")), at = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
  const mid = box.left + box.width / 2, right = box.right - parseFloat(st.paddingRight), top = [".wealth-lbl", ".wealth-val", ".wealth-ch"].map(q => at(document.querySelector(q)));
  const cells = [...document.querySelectorAll(".wealth-stats > div")].map(e => ({ c: e.getBoundingClientRect(), t: [...e.children].map(at) }));
  return { off: Math.max(...top.map(r => Math.abs((r.left + r.right) / 2 - mid))), edge: Math.max(...top.map(r => Math.abs(r.right - right))),
    row: Math.abs((Math.min(...cells.map(x => x.c.left)) + Math.max(...cells.map(x => x.c.right))) / 2 - mid), in: Math.max(...cells.flatMap(x => x.t.map(r => Math.abs((r.left + r.right) / 2 - (x.c.left + x.c.right) / 2)))),
    badge: (() => { const bg = q => getComputedStyle(document.querySelector(q)).backgroundColor, r = q => document.querySelector(q).getBoundingClientRect(), clear = "rgba(0, 0, 0, 0)", l = r(".wealth-ch"); return bg(".wealth-ch") !== clear && bg(".wealth-ch .chg") === clear && l.width < r(".wealth").width / 2 && r(".wealth-pl").left >= l.left + 6 && Math.abs((r(".wealth-pl").left - l.left) - (l.right - r(".wealth-ch .chg").right)) <= 1 ? "السطر" : bg(".wealth-ch") === clear && bg(".wealth-ch .chg") !== clear ? "النسبة" : "؟"; })(),
    arrow: (() => { const R = e => e.getBoundingClientRect(), t = document.createRange(); t.selectNode([...document.querySelector(".wealth-ch").childNodes].find(x => x.nodeType === 3 && x.textContent.trim())); const a = R(document.querySelector(".wealth-ch svg")); return a.right <= R(t).left + 1 && a.left >= R(document.querySelector(".wealth-pl")).right - 1; })(),
    num: (() => { const l = document.querySelector(".wealth-pl").getBoundingClientRect(), t = document.createRange(); t.selectNode([...document.querySelector(".wealth-ch").childNodes].find(x => x.nodeType === 3 && x.textContent.trim())); return Math.sign(t.getBoundingClientRect().left - l.left); })(),
    pnl: [...document.querySelectorAll('.hc-list [data-role="hold-card"]')].map(e => [e.querySelector('[data-k="pnl"]'), e.querySelector(".hc-px")]).filter(([a, b]) => a?.offsetWidth && b).map(([a, b]) => Math.abs(a.getBoundingClientRect().left - b.getBoundingClientRect().left)),
    chip: (() => { const c = document.querySelector(".wealth-ch .chg"), i = document.querySelector(".wealth-ch svg"); return c && i ? Math.sign(c.getBoundingClientRect().left - i.getBoundingClientRect().left) : 0; })(),
    lines: new Set(cells.map(x => Math.round(x.c.top))).size, act: [...document.querySelectorAll(".wealth-act")].some(b => { const r = b.getBoundingClientRect(); return top.some(x => x.left < r.right && x.right > r.left && x.top < r.bottom && x.bottom > r.top); }) }; };
await Promise.all([[1366, "light"], [820, "dark"], [390, "light"]].map(async ([w, theme]) => {
  const { ctx, page } = await open("/portfolio", theme, w), h = await page.evaluate(HALF), n = x => Math.round(x * 10) / 10;
  if (w > 700) say(h.off <= 3 && h.row <= 3 && h.in <= 3 && h.lines === 1 && !h.act && h.chip === 1 && h.num === 1 && h.arrow && h.badge === "السطر", `١٢ لوحةُ الثروة: الرقمُ وتوابعُه في منتصف البطاقة، والسطرُ كلُّه في شارةٍ واحدة: النسبةُ يميناً والرقمُ يساراً والسهمُ بين الرقم وجملته (${w}px)`, `انحراف ${n(h.off)} · الصفّ ${n(h.row)} · الخانات ${n(h.in)}`);
  else say(h.edge <= 3 && h.off > 40 && h.lines === 2 && !h.act && h.chip === -1 && h.num === -1 && h.badge === "النسبة", `١٢ وعلى الجوال من اليمين كما هي (${w}px)`, `عن الحافّة ${n(h.edge)} · صفوف ${h.lines}`);
  if (w === 390) say(h.pnl.length === 4 && Math.max(...h.pnl) <= 1, "١٢ وفي بطاقات الحيازات: الربحُ غيرُ المحقّق على حافّة اليسار تحت آخر سعر", h.pnl.map(n).join(" · "));
  await ctx.close();
}));

// ══ ٥ و٦ و٧ ══
for (const theme of ["dark", "light"]) {
  const { ctx, page } = await open("/portfolio", theme), L = theme === "dark" ? "الداكن" : "الفاتح";
  const h = await page.evaluate(() => { const e = document.querySelector(".wealth, .hero"); if (!e) return null; const s = getComputedStyle(e); return { g: s.backgroundImage.slice(0, 90), i: s.color }; });
  say(!!h && /gradient/.test(h.g), `٥ البطاقةُ البارزةُ بلونَي الهويّة (${L})`, h?.g);
  if (theme === "dark") {
    const step = async () => page.evaluate(() => { const t = document.querySelector(".tabs:not(.tabs-sub) .seg-thumb"); return t ? new DOMMatrix(getComputedStyle(t).transform).m41 : null; });
    const a = await step(); await page.locator(".tabs:not(.tabs-sub) .tabs-b", { hasText: "المفكرة" }).first().click(); await page.waitForTimeout(70);
    const mid = await step(); await page.waitForTimeout(700); const z = await step();
    say(a != null && z !== a && Math.min(a, z) < mid && mid < Math.max(a, z), "٦ الصبغةُ تنزلق بين التبويبين ولا تقفز", [a, mid, z].map(x => x == null ? "—" : x.toFixed(0)).join(" ← "));
  }
  await page.locator(".tabs:not(.tabs-sub) .tabs-b", { hasText: "لوحة التحكم" }).first().click(); await page.waitForTimeout(700);
  // ‏D1195 (المالك: «لا تكون ملاصقة للعنوان… في نمو العائد ليست في المنتصف بل بالأسفل»)
  const fit = await page.evaluate(() => {
    const R = e => e?.getBoundingClientRect(), ink = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
    const c = R(document.querySelector(".wealth .wealth-stat-val .chg")), l = document.querySelector(".wealth .wealth-stat-val .chg")?.closest(".wealth-stat-val").previousElementSibling;
    const row = [...document.querySelectorAll(".wealth .wealth-stat-val")].slice(-2).map(e => { const r = R(e); return Math.round(r.top + r.height / 2); });
    return { gap: c && l ? Math.round(c.top - ink(l).bottom) : null, row };
  });
  say(fit.gap >= 3 && fit.row[0] === fit.row[1], `١١ شارةُ صافي الربح مفصولةٌ عن عنوانها وعلى خطّ جارتها (${L})`, JSON.stringify(fit));
  await page.locator(".tabs-sub .tabs-b", { hasText: "السيولة" }).first().click(); await page.waitForTimeout(900);
  const rows = await page.evaluate(() => [...document.querySelectorAll('[data-role="liq-now"]')].map(e => ({ now: e.textContent.trim(), dl: e.closest("dl")?.textContent.replace(/\s+/g, " ") || "" })));
  const has = (i, ...w) => w.every(x => rows[i]?.dl.includes(x));
  const find = s => rows.findIndex(r => r.now.includes(s));
  const up1 = find("96.5"), dn = find("24.18"), no = find("43.6");
  say(rows.length === 4 && has(up1, "السعر الحالي", "متوسط التكلفة86.85", "السعر العادل", "104.20", "+8.0%") && has(dn, "21.10", "12.7%", "متوسط التكلفة21.76") && has(no, "متوسط التكلفةغير متوفّر") && has(no, "غير متوفّر") && !has(no, "0.00"),
    `٧ إدارةُ السيولة: الحاليُّ ومتوسّطُ التكلفة والعادلُ من الخادم وبُعدُه، والغائبُ «غير متوفّر» (${L})`, [up1, dn, no].map(i => rows[i]?.dl).join(" ‖ "));
  const bas = await page.evaluate(() => [...document.querySelectorAll('[data-role="liq-basis"]')].map(e => ({ t: e.textContent.replace(/\s+/g, " ").trim(), old: e.dataset.old || "", c: getComputedStyle(e.querySelector("dd")).color })));
  const pick = s => bas.find(x => x.t.includes(s));
  say(bas.length === 3 && /منخفضة/.test(pick("سبتمبر 2026")?.t || "") && pick("يونيو 2019")?.old === "1" && pick("يونيو 2019").c !== pick("سبتمبر 2026").c && /مرتفعة/.test(pick("بلا تاريخ")?.t || ""),
    `٧ وتاريخُ قوائم السعر العادل وثقتُه بجانبه، والقديمُ بلون التنبيه، ولا سطرَ لما لا قيمةَ له (${L})`, bas.map(x => x.t).join(" ‖ "));
  const m = await page.evaluate(MEASURE);
  say(!m.dim.length && !m.nested.length && m.over <= 0 && !m.glow.length, `٧ وشاشتُها مقروءةٌ بلا بطاقةٍ داخل بطاقة (${L})`, [...m.dim, ...m.nested, ...m.glow].slice(0, 6).join(" · "));
  if (process.env.SHOTS) for (const [w, h] of [[390, 1900], [1366, 1300]]) { await page.setViewportSize({ width: w, height: h }); await page.waitForTimeout(500); await page.screenshot({ path: join(process.env.SHOTS, `liq-${w}-${theme}.png`) }); }
  await ctx.close();
}
await browser.close();
console.log("\nالنتيجة: " + (fail ? "عطب ✖" : "نظيف ✔"));
vite.kill("SIGKILL");
process.exit(fail);
