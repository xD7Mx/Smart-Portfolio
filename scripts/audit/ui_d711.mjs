// ─────────────────────────────────────────────────────────────────────────
// D711 (بأمر المالك 2026-10-14): «أضف لتقرير المحفظة الرسمَ البيانيَّ بالشموع — فكرةٌ جميلةٌ تعطي هويّةَ التطبيق».
// ‏D717 (بأمر المالك): «الشموعُ لتاسي فقط — احذف شموعَ الربح».
// ‏D863 (المالك 2026-12-01): «مؤشّرُ تاسي داخل قسم تقارير المحفظة — الأسبوعيّ والشهريّ والبقيّة — استبدله بمؤشّر تاسي الموجود في قسم
// الأبحاث». فالرسمُ صار رسمَ ورقة قسم الأبحاث بعينه (‏research_paper.svg_d7m) لا الشموعَ الشهريّة لخمس سنوات (‏D717).
// يُفتح التطبيقُ الحقيقيّ (‏vite) ويُفتح تقريرُ محفظةٍ من «التقارير» بما يُرسله الخادمُ فعلاً — الرسمُ يُولَّد هنا بدالّة الخادم نفسِها
// (‏reports.tasi_chart) — ويُقاس من الـDOM: صورةُ الرسم تُفكّ وتملأ عرضَ الورقة، وفيها ما في رسم قسم الأبحاث (‏EMA 20 و50 وستوكاستيك
// ‏RSI وعنوانُ تاسي)، ولا شموعَ شهريّةً ولا شموعَ ربحٍ ولو حملها تقريرٌ مؤرشَف، والخطُّ ≥ 9.5px بعد التحجيم، والأرقامُ لاتينية؛ وبلا رسمٍ
// لا قسم.
//    SHOTS=dir node scripts/audit/ui_d711.mjs   ← لقطةٌ للمراجعة
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, mkdirSync, mkdtempSync } from "node:fs";
import { execFileSync, spawn } from "node:child_process";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = Number(process.env.SP_D711_PORT || 5253);
const SHOTS = process.env.SHOTS || "";
if (SHOTS) mkdirSync(SHOTS, { recursive: true });
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href);
const chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const body = (data) => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

// ── الرسمُ من دالّة الخادم نفسِها على شموعٍ يوميةٍ ثابتة (سنةٌ ونصف) — في مخزنٍ معزول لا يمسّ حالةَ التطبيق
const SB = mkdtempSync(join(tmpdir(), "d863-"));
const PY = `
import asyncio, datetime as dt, json, math, sys
sys.path.insert(0, "backend")
from app.api.v1.endpoints import reports as R
from app.services import market_data
bars, p, d = [], 11000.0, dt.date(2025, 5, 1)
while len(bars) < 380:
    d += dt.timedelta(days=1)
    if d.weekday() in (4, 5):
        continue
    k = len(bars)
    o = p
    c = p * (1 + 0.012 * math.sin(k / 9) + 0.004 * math.cos(k / 3))
    bars.append({"date": d.isoformat(), "open": o, "high": max(o, c) * 1.004, "low": min(o, c) * 0.996, "close": c, "volume": 2e8})
    p = c
async def fake(sym, iv):
    return bars if (sym, iv) == ("^TASI.SR", "1d") else []
market_data.market_service.get_bars = fake
print(json.dumps(asyncio.run(R.tasi_chart("2026-09-30"))))
`;
let CHART = null;
try {
  CHART = JSON.parse(execFileSync("python3", ["-c", PY], { cwd: ROOT, encoding: "utf-8", timeout: 120000,
    env: { ...process.env, LASTGOOD_PATH: join(SB, "lastgood.json"), SP_STATE_DIR: SB } }).trim().split("\n").pop());
} catch (e) { console.log("… تعذّر توليدُ الرسم من الخادم:", String(e.message || e).slice(0, 300)); }
say(!!CHART?.svg && CHART.asof === "2026-09-30", "١ الخادمُ يرسم تاسي برسم قسم الأبحاث منتهياً بيوم التقرير", CHART?.asof || "—");
const legacy = [];
for (let i = 0; i < 60; i++) {
  const d = new Date(Date.UTC(2021, 9 + i, 1)).toISOString().slice(0, 10);
  legacy.push({ d, o: 11000 + i, h: 11100 + i, l: 10900 + i, c: 11050 + i });
}
const REPORT = (withChart) => ({
  id: 7, type: "MONTHLY", period: "شهري · ينتهي 2026-09-30", generated_at: "2026-09-30T12:00:00",
  metrics: { market_value: 120000, total_invested: 110000, wealth: 125000, net_profit: 9000, capital_growth_pct: 8.2, cagr_pct: null, cash_pct: 4 },
  positions: [{ name: "أرامكو السعودية", symbol: "2222", shares: 100, market_value: 2700, pnl: 120, pnl_pct: 4.6 }],
  content: "خلاصة",
  // تقريرٌ قديمٌ مؤرشَف قد يحمل شموعَ الربح (‏D711) وشموعَ تاسي الشهريّة (‏D717) — فلا تُرسم بعد اليوم
  candles: { interval: "أسبوعي", series: "صافي الربح", points: legacy.map(p => ({ ...p, o: -p.o, c: -p.c })), from: "2026-09-01", to: "2026-09-30" },
  tasi_candles: { interval: "شهري", series: "تاسي", points: legacy, from: "2026-09-01", to: "2026-09-30" },
  tasi_chart: withChart ? CHART : null,
});

const VCFG = process.env.SP_VITE_CONFIG ? ["--config", process.env.SP_VITE_CONFIG] : [];
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), ...VCFG, "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(fail); }
const browser = await chromium.launch({ executablePath: CHROME });

for (const withChart of [true, false]) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 1000 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  await page.route("**/api/v1/**", r => {
    const u = r.request().url();
    if (/\/reports\/7(\?|$)/.test(u)) return r.fulfill(body(REPORT(withChart)));
    if (/\/reports(\?|$)/.test(u)) return r.fulfill(body([{ id: 7, type: "MONTHLY", period: "شهري · ينتهي 2026-09-30",
                                                            generated_at: "2026-09-30T12:00:00", has_content: true }]));
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  await page.goto(`http://localhost:${PORT}/reports`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);
  const viewBtn = page.locator('button[title="عرض"]');
  if (await viewBtn.count()) await viewBtn.first().click({ timeout: 5000 }).catch(() => {});
  else await page.locator("button", { hasText: "عرض" }).first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(2500);
  await page.waitForFunction(() => { const i = document.querySelector('[data-role="report-tasi-chart"]'); return !i || i.complete; }, null, { timeout: 8000 }).catch(() => {});
  const m = await page.evaluate(() => {
    const doc = document.querySelector(".report-doc");
    const t = doc && doc.querySelector('[data-role="report-candles-tasi"]');
    const img = t && t.querySelector('img[data-role="report-tasi-chart"]');
    const old = doc ? doc.querySelectorAll('[data-role="report-candles"]').length : 0;
    if (!img) return { doc: !!doc, img: false, tasi: !!t, old };
    const src = img.getAttribute("src") || "";
    const svg = src.startsWith("data:image/svg+xml") ? decodeURIComponent(src.slice(src.indexOf(",") + 1)) : "";
    const x = new DOMParser().parseFromString(svg, "image/svg+xml");
    const texts = [...x.querySelectorAll("text")].map(e => e.textContent.trim());
    const sizes = [...x.querySelectorAll("text")].map(e => parseFloat(e.getAttribute("font-size") || "0"));
    const vb = (x.documentElement.getAttribute("viewBox") || "0 0 0 0").split(/\s+/).map(Number);
    const r = img.getBoundingClientRect(), dr = doc.getBoundingClientRect();
    return {
      doc: true, img: true, old, decoded: img.complete && img.naturalWidth > 0, w: r.width, h: r.height, docW: dr.width, vbW: vb[2], vbH: vb[3],
      alt: img.getAttribute("alt") || "", texts, minFont: Math.min(...sizes),
      title: [...t.querySelectorAll("div")].some(d => d.textContent.trim() === "مؤشّرُ تاسي"),
      script: /<script|on\w+=/i.test(svg), profit: doc.textContent.includes("صافي الربح — شموع"),
    };
  });
  if (withChart) {
    const all = (m.texts || []).join(" ");
    say(m.img && m.decoded && m.title, "٢ تقريرُ المحفظة يعرض «مؤشّرُ تاسي» صورةً تُفكّ — رسمَ قسم الأبحاث", `${Math.round(m.w || 0)}×${Math.round(m.h || 0)}px`);
    say(m.img && m.old === 0 && !m.profit, "٣ ولا شموعَ شهريّةً لخمس سنوات ولا شموعَ ربح — ولو حملها تقريرٌ مؤرشَف", `${m.old ?? "—"} رسماً قديماً`);
    say(m.img && /TASI · Tadawul All Shares Index · 1D/.test(all) && /EMA 20/.test(all) && /EMA 50/.test(all) && /Stoch RSI 3 3 14 14/.test(all),
        "٤ وفيه ما في رسم الورقة: عنوانُ تاسي اليوميّ والمتوسّطان الأسّيّان 20 و50 وستوكاستيك RSI", (m.texts || []).slice(-6).join(" | ").slice(0, 160));
    const scale = m.vbW ? m.w / m.vbW : 0;
    say(m.img && m.w >= m.docW * 0.8 && Math.abs(m.w / m.h - m.vbW / m.vbH) < 0.02 && m.minFont * scale >= 9.5,
        "٥ ويملأ عرضَ الورقة بنسبته، وأصغرُ خطٍّ فيه بعد التحجيم ≥ 9.5px", `${Math.round(m.w)} من ${Math.round(m.docW)} · ${(m.minFont * scale).toFixed(1)}px`);
    say(m.img && (m.texts || []).every(s => !/[٠-٩]/.test(s)) && !m.script && !!m.alt, "٦ والأرقامُ لاتينية، ولا شيفرةَ تُنفَّذ في الصورة، ولها نصٌّ بديل");
    if (SHOTS) {
      const el = await page.$(".report-doc");
      if (el) await el.screenshot({ path: join(SHOTS, "d863_portfolio_report.png") });
    }
  } else {
    say(m.doc && !m.img && !m.tasi && m.old === 0, "٧ وبلا رسمٍ (تعذّرت الشموع) لا قسم — ولا تعود الشموعُ الشهريّة المخزَّنة بديلاً");
  }
  say(errs.length === 0, `${withChart ? "مع" : "بلا"} رسم: لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close();
console.log(fail ? "\nالنتيجة: عطب ✖" : "\nالنتيجة: نظيف ✔");
process.exit(fail);
