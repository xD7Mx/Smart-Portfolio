// ─────────────────────────────────────────────────────────────────────────
// D907 — بأمر المالك (2026-12-03): «بطاقاتُ الفرص فيها ضوضاءٌ كثيرة — خلّها أنيقةً نظيفةً واضحةً بدون ضوضاء»،
// ومعها D908: «تداولٌ خوارزميّ… دحم وستوكاستيك RSI المدمج وRSI المدمج مع الدايفرجنس — نتفوّق في جودة الفرصة».
//   ١ على البطاقة ما يُقرَّر به وحده: الشعارُ والرمزُ (يُنسخ بلمسه) والاسمُ والجهة · نوعُ الفرصة ومدّتُها نصّاً · جودتُها رقماً كبيراً ·
//     صفُّ الخوارزمية · الدخولُ والهدفُ والحدّ · حكمُ صقر ودرجتُه وقرارُ الرابط في سطر · «التفاصيل» · زرّان — بلا صفّ رقائق الشواهد ولا شبكةِ ستّة مقاييس
//   ٢ صفُّ الخوارزمية: المؤشّراتُ الثلاثة بالترتيب، لكلٍّ نقطةٌ بلون صوته، ودرجةُ الاتّفاق بلونها (اكتمال · متعارضة)
//   ٣ «التفاصيل» مطويّةٌ خاملةٌ ثمّ تُفتح بحركة: المقاييس (والأساس) · المؤشّرات · أصواتُ الخوارزمية الثلاثة · سطرُ كلّ شاهد · قراءةُ الرابط
//   ٤ التباين: الأساسيّ (الرمز · الجودة · الدخول) ≥ 12 والثانويّ (ومنه الهدفُ والحدُّ بلونيهما) ≥ 4.5، والخطّ ≥ 9.5، واللمس ≥ 32، بلا فيض — في المظهرين والجوّال
//   ٥ الرمزُ يُنسخ بلمسه، والحركةُ تسكن مع تفضيل تقليلها، ولا خطأ في الصفحة
//    SHOTS=dir node scripts/audit/opps_card_d907.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };

const PORT = 5398;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر فحصُ المتصفّح: المتصفّحُ أو playwright غيرُ متاح."); process.exit(fail); }
const _pw = await import(pathToFileURL(pw).href);
const chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
let up = false;
for (let i = 0; i < 60 && !up; i++) { await new Promise(r => setTimeout(r, 500)); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(fail); }

const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const SHOTS = process.env.SHOTS;
const now = Date.now(), iso = ms => new Date(ms).toISOString().slice(0, 19) + "+00:00";
const SES = { market: "sa", state: "closed", label: "السوق مغلق", detail: "", next: null, source: "تداول" };
const ROLES = ["المسار", "الرسم", "الحجم", "النتائج", "الأخبار", "الأحداث", "الحيتان", "المحلّلون"];
const C = { verdict: "يوافق", score: 86, veto: false, oks: 7, warns: 0, members: ROLES.map((role, i) => ({ role, v: i === 4 ? "na" : "ok",
  say: i === 4 ? "لا خبرَ جوهريّاً في عشرة أيام" : `${role}: شاهدٌ يؤيّد بأرقامه` })) };
const LINK = { decision: "شراء", confidence: "متوسطة", link: "المسارُ الصاعدُ والسيولةُ الداخلةُ تجتمع عند منطقة الدعم.", conflict: "", watch: "إغلاقٌ دون 24.20 يُبطلها" };
const VOTES = (vs, says) => [["d7m", "دحم"], ["stoch", "ستوكاستيك RSI"], ["rsi", "RSI والتباعد"]].map(([key, name], i) => ({ key, name, v: vs[i], say: says[i] }));
const ALGO_FULL = { grade: "full", grade_ar: "اكتمال", agree: 3, oppose: 0, auto: true,
  votes: VOTES(["agree", "agree", "agree"], ["ارتدادٌ من الدعم · الاتجاه صاعد", "تقاطعٌ صاعد من ‎22", "RSI ‎46: تباعدٌ إيجابيّ ‎(31 ← 38)"]) };
const ALGO_AGAINST = { grade: "against", grade_ar: "متعارضة", agree: 1, oppose: 1, auto: false,
  votes: VOTES(["agree", "oppose", "neutral"], ["استمرارٌ بعد تصحيح", "تشبّعٌ شرائيّ ينقلب: K ‎88", "RSI ‎55 — بلا شاهد"]) };
const OPP = (sym, name, q, setup, extra = {}) => ({ symbol: sym, name, setup, side: "long", quality: q, horizon: "حتى الربع القادم", horizon_n: 3,
  entry: [24.6, 25.1], target: 27.4, stop: 24.2, rr: 2.3, zone: "الدعم", where: "في منطقة الدعم", close: 25.0,
  trend: { word: "صاعد", level: "قويّ", strength: 62 }, liq: { word: "داخلةٌ للصعود", level: "متوسّطة", strength: 48, tag: "تجميعٌ خفيّ" },
  k: 18.4, rsi: 44.2, weekly: "صاعد", reasons: ["الاتجاه صاعد قويّ (62/100)"], ...extra });
const SCAN = { market: "sa", at: iso(now - 3600e3), universe: 268, screened: 120, read: 120, found: 2, min_q: 50, job: { on: false, msg: "", at: null }, rejected: [],
  fund: { all: 268, pass: 120, min: 60, src: true },
  items: [OPP("2222", "أرامكو السعودية", 81, "ارتدادٌ من الدعم", { council: C, link: LINK, algo: ALGO_FULL, fund: 84 }),
    OPP("1120", "مصرف الراجحي", 58, "استمرارٌ بعد تصحيح", { council: { ...C, verdict: "يوافق بتحفّظ", score: 61 }, algo: ALGO_AGAINST, fund: 77, tech: "الاتجاه صاعد متوسّط · RSI 55" })] };
const ST = { market: "sa", ccy: "SAR", on: true, capital: 1000, goal: 100000, cash: 1000, equity: 1000, pl: 0, pl_pct: 0, progress: 0, started: iso(now - 86400e3),
  tier: { frac: 0.25, seats: 4 }, positions: [], closed: [], n_closed: 0, wins: 0, losses: 0, win_rate: null, realized: 0, fees: 0,
  today: { wins: 0, losses: 0, realized: 0, new: 0 }, exposure: { contracts: 0, cost: 0, value: 0, ret: null }, equity_curve: [[iso(now - 3600e3), 1000], [iso(now), 1000]],
  signals: [], log: [], gates: [], scan: null, session: null, last_cycle: null, last_check: null, health: {}, broker: { linked: false, name: "الوسيط السعوديّ" }, runs: [],
  running: { on: false, msg: "", at: null }, settings: { per_trade: null, max_positions: null, instruments: "both", sides: "both", opt_stop: 40, stock_stop: 6, take_x: 2,
    mode: "balanced", day_target: null, auto: false }, day: null, orders: [], pulse: null, geo: null, rules: { stop: 0.6, take: 2 },
  regime: { verdict: "صاعد", state: "صاعد", close: 11500, sma50: 11300, sma200: 11000, ret3m: 4.2, chg: 0.35 },
  opps: { at: SCAN.at, universe: SCAN.universe, screened: SCAN.screened, read: SCAN.read, found: SCAN.found } };

const CONTRAST = () => {
  const parse = s => { s = (s || "").trim();
    let m = s.match(/^rgba?\(([^)]+)\)$/);
    if (m) { const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
    m = s.match(/^color\(srgb\s+([^)]+)\)$/);
    if (m) { const [a, al] = m[1].split("/"); const p = a.trim().split(/\s+/).map(Number); return [p[0] * 255, p[1] * 255, p[2] * 255, al ? Number(al) : 1]; }
    return [0, 0, 0, 0]; };
  const over = (top, bot) => { const a = top[3] + bot[3] * (1 - top[3]); if (!a) return [0, 0, 0, 0];
    return [0, 1, 2].map(i => (top[i] * top[3] + bot[i] * bot[3] * (1 - top[3])) / a).concat(a); };
  const bgOf = el => { const layers = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    let acc = parse(getComputedStyle(document.body).backgroundColor); if (acc[3] < 1) acc = [255, 255, 255, 1];
    for (let i = layers.length - 1; i >= 0; i--) acc = over(layers[i], acc); return acc; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  return el => { const bg = bgOf(el), fg = over(parse(getComputedStyle(el).color), bg); const a = lum(fg), b = lum(bg); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
};

const browser = await chromium.launch({ executablePath: CHROME });
for (const [label, vp, theme] of [["سطح المكتب · فاتح", { width: 1366, height: 900 }, "light"], ["الجوال · داكن", { width: 390, height: 844 }, "dark"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, permissions: ["clipboard-read", "clipboard-write"] });
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).split("\n")[0].slice(0, 200)));
  const paint = () => page.evaluate(th => { const el = document.documentElement; el.classList.toggle("light", th === "light"); el.classList.toggle("dark", th === "dark"); }, theme);
  await page.addInitScript(() => { try {
    if (sessionStorage.getItem("d907-init")) return;
    sessionStorage.setItem("d907-init", "1");
    localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_saqr_tools", "1"); /* ‏D1042: الواجهاتُ القديمةُ خلف مفتاح الفحص */ localStorage.setItem("sp_saqr_tab", "opps"); localStorage.setItem("sp_saqr_market", "sa");
  } catch { /* */ } });
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, ""), m = r.request().method();
    if (p.startsWith("/market/live/")) return r.fulfill(body({ symbol: "X", price: 25.0, change: 0.1, change_pct: 0.4, time: new Date().toISOString(), delayed: 0, source: "تداول", session: SES, ext: null }));
    if (p === "/market/sessions") return r.fulfill(body({ us: { ...SES, market: "us" }, sa: SES }));
    if (p === "/market/saqr" && m === "GET") return r.fulfill(body(ST));
    if (p === "/market/saqr/opportunities" && m === "GET") return r.fulfill(body(SCAN));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist?tab=lab`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2600); await paint(); await page.waitForTimeout(300);
  await page.locator('[data-role="sq-nav"] [data-view="opps"]').click().catch(() => {}); await page.waitForTimeout(800);
  await page.locator('[data-role="so-card"]').first().waitFor({ state: "visible", timeout: 8000 }).catch(() => {});
  if (SHOTS) await page.locator('[data-role="so-card"]').first().screenshot({ path: `${SHOTS}/d907-card-${vp.width}-${theme}.png` }).catch(() => {});

  // ١ ما على البطاقة
  const c1 = await page.evaluate(() => {
    const card = document.querySelector('[data-role="so-card"]');
    /* المرئيُّ حقّاً: ‏checkVisibility يعرف محتوى ‏<details> المطويّ (‏content-visibility) */
    const vis = el => !!el && el.checkVisibility({ contentVisibilityAuto: true, opacityProperty: true, visibilityProperty: true }) && el.getBoundingClientRect().height > 0;
    const pills = [...card.querySelectorAll("*")].filter(e => vis(e) && !e.closest("button") && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
      && getComputedStyle(e).backgroundColor !== "rgba(0, 0, 0, 0)" && getComputedStyle(e).backgroundColor !== "transparent").map(e => e.textContent.trim().slice(0, 14));
    const q = card.querySelector('[data-role="so-q"] > b');
    return {
      code: card.querySelector('[data-role="so-code"]')?.textContent.trim(), name: card.querySelector(".so-name")?.textContent.trim(),
      side: card.querySelector('[data-role="so-side-chip"]')?.textContent.trim(), setup: card.querySelector('[data-role="so-setup"]')?.textContent.trim(),
      hz: card.querySelector('[data-role="so-hz"]')?.textContent.trim(), q: q?.textContent.trim(), qSize: q ? parseFloat(getComputedStyle(q).fontSize) : 0,
      lv: [...card.querySelectorAll(".so-lvls dt")].map(x => x.textContent.trim()), verdict: card.querySelector('[data-role="so-verdict"]')?.textContent.trim(),
      lkd: card.querySelector('[data-role="so-lkd"]')?.textContent.trim(), more: card.querySelector('[data-role="so-why"]')?.open,
      sum: card.querySelector('[data-role="so-why"] summary')?.textContent.trim(),
      btns: [...card.querySelectorAll("button")].filter(vis).map(b => b.dataset.role),
      hidden: ["so-ind", "so-link", "so-member", "so-votes"].every(r => !vis(card.querySelector(`[data-role="${r}"]`))),
      chipsRow: !!card.querySelector(".so-members"), sixGrid: !!card.querySelector(".op-m"), pills };
  });
  say(c1.code === "2222" && c1.name === "أرامكو السعودية" && c1.side === "شراء" && c1.setup === "ارتدادٌ من الدعم" && c1.hz === "حتى الربع القادم"
      && c1.q === "81" && c1.qSize >= 17 && JSON.stringify(c1.lv) === JSON.stringify(["الدخول", "الهدف", "الحدّ"]) && c1.verdict === "صقر يوافق" && /شراء/.test(c1.lkd || "")
      && c1.more === false && c1.sum === "التفاصيل" && JSON.stringify(c1.btns) === JSON.stringify(["so-code", "so-open"]) && c1.hidden && !c1.chipsRow && !c1.sixGrid
      && c1.pills.length <= 2,
    `${label}: ١ البطاقةُ نظيفة — الرمزُ والاسمُ والجهة، ونوعُ الفرصة ومدّتُها، والجودةُ رقماً كبيراً، والمستوياتُ الثلاثة، وحكمُ صقر في سطر، و«التفاصيل» مطويّة — بلا رقائقِ شواهد ولا شبكةِ مقاييس (رقاقتان على الأكثر)`,
    JSON.stringify({ q: c1.q, qs: c1.qSize, btns: c1.btns, pills: c1.pills, hidden: c1.hidden }));

  // ١ب ‏D1007 (المالك 2026-12-11: «البطاقاتُ — ملاحظاتٌ فنيةٌ إن وُجدت، مُحكمةٌ مختصرةٌ تغني عن الكلام الزائد»): سطرُ الرسم على وجه البطاقة تحت نوعها —
  // من الخادم إن حمله، وإلا بصيغته نفسِها من أرقام المسح — بلا حكمٍ ولا تبرير، سطرٌ ثانويٌّ هادئٌ بلا رقاقة ولا فيض
  const t1 = await page.evaluate(() => [...document.querySelectorAll('[data-role="so-card"]')].map(card => {
    const t = card.querySelector('[data-role="so-tech"]'), st = card.querySelector('.so-setup');
    if (!t) return null;
    const cs = getComputedStyle(t), r = t.getBoundingClientRect(), cr = card.getBoundingClientRect();
    return { text: t.textContent.trim(), after: !!(st && (st.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING)), inDetails: !!t.closest("details"),
      fs: parseFloat(cs.fontSize), bg: cs.backgroundColor, fits: r.right <= cr.right + 0.5 && r.left >= cr.left - 0.5, h: r.height };
  }));
  const [ta, tb] = t1;
  say(ta && tb && ta.text === "الاتجاه صاعد قويّ · Stoch RSI 18 تشبّعُ بيع · RSI 44 · الأسبوعيّ صاعد" && tb.text === "الاتجاه صاعد متوسّط · RSI 55"
      && t1.every(t => t.after && !t.inDetails && t.fs >= 11 && /rgba\(0, 0, 0, 0\)|transparent/.test(t.bg) && t.fits && t.h > 0)
      && !t1.some(t => /صقر|يوافق|لأنّ|\/100/.test(t.text)),
    `${label}: ١ب ‏D1007 سطرُ الرسم الفنيّ على وجه البطاقة تحت نوعها — الاتجاهُ · Stoch RSI ومنطقتُه · RSI · الأسبوعيّ، من الخادم أو بصيغته، بلا حكمٍ ولا تبرير`,
    JSON.stringify(t1.map(t => t && t.text)));

  // ٢ صفُّ الخوارزمية
  const c2 = await page.evaluate(() => {
    const rows = [...document.querySelectorAll('[data-role="so-card"] [data-role="so-algo"]')];
    const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
    const probe = document.createElement("i"); document.body.appendChild(probe);
    const tok = v => { probe.style.color = `var(${v})`; return getComputedStyle(probe).color; };
    const pos = tok("--pos-fill"), neg = tok("--neg-fill");   /* لونُ النصّ الدلاليّ الأعمق — والنقطةُ بحبرها */
    const posDot = tok("--pos-ink"), negDot = tok("--neg-ink"); probe.remove();
    return rows.map(r => ({ grade: r.dataset.grade, votes: [...r.querySelectorAll(".so-vote")].map(v => [v.dataset.k, v.dataset.v, v.textContent.trim(), getComputedStyle(v.querySelector("i")).backgroundColor]),
      gtext: r.querySelector('[data-role="so-grade"]')?.textContent.replace(/\s+/g, " ").trim(), gcol: getComputedStyle(r.querySelector('[data-role="so-grade"]')).color, pos, neg, posDot, negDot }));
  });
  const [a1, a2] = c2;
  say(c2.length === 2 && a1.grade === "full" && JSON.stringify(a1.votes.map(v => v[2])) === JSON.stringify(["دحم", "ستوكاستيك RSI", "RSI والتباعد"])
      && a1.votes.every(v => v[1] === "agree" && v[3] === a1.posDot) && /اكتمال\s*3\/3/.test(a1.gtext) && a1.gcol === a1.pos
      && a2.grade === "against" && a2.votes[1][1] === "oppose" && a2.votes[1][3] === a2.negDot && /متعارضة/.test(a2.gtext) && a2.gcol === a2.neg,
    `${label}: ٢ صفُّ الخوارزمية — دحم · ستوكاستيك RSI · RSI والتباعد بالترتيب، لكلٍّ نقطةٌ بلون صوته، والدرجةُ بلونها (اكتمال 3/3 · متعارضة)`,
    JSON.stringify({ g1: a1?.gtext, g2: a2?.gtext, a1: a1 && [a1.grade, a1.votes.map(v => v.slice(1)), a1.gcol, a1.pos, a1.posDot], a2: a2 && [a2.grade, a2.votes[1], a2.gcol, a2.neg, a2.negDot] }));

  // ٣ التفاصيل
  await page.locator('[data-role="so-card"]').first().locator('[data-role="so-why"] summary').click(); await page.waitForTimeout(400);
  const c3 = await page.evaluate(() => {
    const d = document.querySelector('[data-role="so-card"] [data-role="so-why"]');
    return { open: d?.open, facts: [...d.querySelectorAll(".so-facts dt")].map(x => x.textContent.trim()), ind: d.querySelector('[data-role="so-ind"]')?.textContent || "",
      votes: [...d.querySelectorAll('[data-role="so-votes"] li')].map(li => li.textContent.trim().slice(0, 20)),
      members: [...d.querySelectorAll('[data-role="so-member"]')].map(li => li.dataset.k), link: !!d.querySelector('[data-role="so-link"] .ai-star'),
      anim: getComputedStyle(d.querySelector("ul")).animationName };
  });
  await page.emulateMedia({ reducedMotion: "reduce" }); await page.waitForTimeout(150);
  const anim0 = await page.evaluate(() => getComputedStyle(document.querySelector('[data-role="so-card"] [data-role="so-why"][open] ul')).animationName);
  await page.emulateMedia({ reducedMotion: "no-preference" }); await page.waitForTimeout(600);   /* عودةُ الحركة تعيد صعودَ البطاقة (‏cardRise) — يُقاس بعده */
  if (SHOTS) await page.locator('[data-role="so-card"]').first().screenshot({ path: `${SHOTS}/d907-open-${vp.width}-${theme}.png` }).catch(() => {});
  say(c3.open && JSON.stringify(c3.facts) === JSON.stringify(["العائد ÷ المخاطرة", "الاتجاه", "السيولة", "الجودةُ المالية"]) && /Stoch RSI 18/.test(c3.ind) && /RSI 44/.test(c3.ind)
      && c3.votes.length === 3 && c3.votes[0].startsWith("دحم") && JSON.stringify(c3.members) === JSON.stringify(["المسار", "الرسم", "الحجم", "النتائج", "الأخبار", "الأحداث", "الحيتان", "المحلّلون"])
      && c3.link && c3.anim !== "none" && anim0 === "none",
    `${label}: ٣ «التفاصيل» تُفتح بحركة (وتسكن مع تقليلها): المقاييسُ والأساس · المؤشّرات · أصواتُ الخوارزمية الثلاثة · سطرُ كلّ شاهد · قراءةُ الرابط`,
    JSON.stringify({ f: c3.facts.length, v: c3.votes.length, m: c3.members.length, anim: `${c3.anim} → ${anim0}` }));

  // ٤ التباينُ والخطُّ واللمسُ والفيض
  const m4 = await page.evaluate(src => {
    const cr = eval(`(${src})()`); const card = document.querySelector('[data-role="so-card"]'); const W = document.documentElement.clientWidth;
    /* الأساسيُّ بحبر النصّ: الرمزُ والجودةُ والدخول — والهدفُ والحدُّ بلونيهما الدلاليَّين ثانويّان (≥ 4.5) */
    const prim = [card.querySelector('[data-role="so-code"] bdi'), card.querySelector('[data-role="so-q"] > b'), card.querySelector(".so-lvls > div:first-child dd > bdi")].filter(Boolean).map(cr);
    const low = []; 
    let minC = 99, minF = 99, minT = 99;
    card.querySelectorAll("*").forEach(e => { if (e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      minF = Math.min(minF, parseFloat(getComputedStyle(e).fontSize)); const c = cr(e); minC = Math.min(minC, c); if (c < 4.5) low.push(`${e.className || e.tagName}:${e.textContent.trim().slice(0, 12)}:${c.toFixed(2)}`); } });
    card.querySelectorAll("button, summary").forEach(b => { const x = b.getBoundingClientRect(); if (x.width && x.height && b.offsetParent) minT = Math.min(minT, x.height); });
    const main = document.querySelector(".app-main");
    return { prim: Math.min(...prim), nPrim: prim.length, minC, minF, minT, over: Math.max(document.documentElement.scrollWidth, main ? main.scrollWidth : 0) - W, low: low.slice(0, 4) };
  }, CONTRAST.toString());
  say(m4.nPrim === 3 && m4.prim >= 12 && m4.minC >= 4.5 && m4.minF >= 9.5 && m4.minT >= 32 && m4.over <= 1,
    `${label}: ٤ التباين: الأساسيّ (الرمز · الجودة · الدخول) ≥ 12 والثانويّ (ومنه الهدفُ والحدُّ بلونيهما) ≥ 4.5 — والخطّ ≥ 9.5 واللمس ≥ 32 بلا فيض`,
    JSON.stringify({ ...m4, prim: +m4.prim.toFixed(2), minC: +m4.minC.toFixed(2) }));

  // ٥ النسخ ولا خطأ
  await page.locator('[data-role="so-card"]').first().locator('[data-role="so-code"]').click(); await page.waitForTimeout(300);
  const clip = await page.evaluate(() => navigator.clipboard.readText()).catch(() => "");
  const ok = await page.locator('[data-role="so-card"]').first().locator('[data-role="so-code"]').evaluate(b => b.classList.contains("ok"));
  say(clip === "2222" && ok && errs.length === 0, `${label}: ٥ الرمزُ يُنسخ بلمسه (وعلامةُ النسخ تظهر) — ولا خطأ في الصفحة`, JSON.stringify({ clip, ok, err: errs[0] || "" }));
  await ctx.close();
}
await browser.close();
stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
