// ─────────────────────────────────────────────────────────────────────────
// ‏D935 (المالك 2026-12-05): «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط؛ أنا لي الأمريكيّ والسعوديّ كلاهما».
// يُفتح التطبيقُ الحقيقيّ (‏vite) والخادمُ مُحاكًى:
//   ١ العضو: غرفةُ التداول «الرسم البياني» · «صقر» — بلا مختبر الأبحاث
//   ٢ العضو: صقرٌ لم يبدأ ⇒ رأسُ المال وزرُّ «شغّل صقر»، والتشغيلُ يرسل رأسَ المال ويعرض الدفتر (الثروة والنتيجة والمراكز)
//   ٣ العضو: «إيقاف» يُرسل الإيقافَ ويقول «موقوف»؛ والخطأُ يُقال لا يُبلع
//   ٤ المالك: «مختبر الأبحاث» كما كان — بلا «صقر»
//    node scripts/audit/saqr_mirror_ui_d935.mjs
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = 5335;
const CHROME = ["/opt/pw-browsers/chromium-1194/chrome-linux/chrome", "/opt/pw-browsers/chromium"].find(p => existsSync(p));
const PW = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!PW || !CHROME) { console.log("… تعذّر الفحص: المتصفّح غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(PW).href);
const chromium = _pw.chromium || _pw.default?.chromium;
let fail = 0;
const say = (ok, label, detail = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`); };
const body = (data, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(status === 200 ? { success: true, data } : { detail: data }) });
const sleep = ms => new Promise(r => setTimeout(r, ms));

const LEDGER = on => ({ started: true, on, ccy: "SAR", capital: 5000, cash: 4000, equity: 5150.5, pl: 150.5, pl_pct: 3.01, trades: 2, win_rate: 50,
  positions: [{ id: "p1", symbol: "2222", name: "أرامكو", qty: 40, entry_px: 25, cost: 1000.15, bid: 26.2, stop: 23.5, target: 28, mark: 1048 }],
  closed: [{ symbol: "2010", name: "سابك", qty: 10, entry_px: 50, exit_px: 52, pl: 19.8, pl_pct: 4, reason_ar: "بلغ الهدف" }],
  equity_curve: [], log: [{ at: "2026-12-05T10:00:00", kind: "buy", text: "شراء 40 سهم من أرامكو تبعاً لصقر" }] });

const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

async function open(role, vp, { failStop = false } = {}) {
  const desk = vp.width >= 1024;
  const ctx = await browser.newContext({ viewport: vp, isMobile: !desk, hasTouch: !desk });
  const page = await ctx.newPage();
  const errs = [], posts = [];
  let state = { started: false, ccy: "SAR", start_hint: 1000 };
  page.on("pageerror", e => errs.push(String(e.message || e).split("\n")[0]));
  await page.route("**/api/v1/**", r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, ""), m = r.request().method();
    if (p === "/auth/me") return r.fulfill(body({ username: role === "owner" ? "d7m" : "guest1", role }));
    if (p === "/market/saqr-mine" && m === "GET") return r.fulfill(body(state));
    if (p === "/market/saqr-mine/start") { posts.push(["start", JSON.parse(r.request().postData() || "{}")]); state = LEDGER(true); return r.fulfill(body(state)); }
    if (p === "/market/saqr-mine/stop") {
      posts.push(["stop"]);
      if (failStop) return r.fulfill(body("تعذّر الإيقافُ الآن.", 500));
      state = LEDGER(false); return r.fulfill(body(state));
    }
    return r.fulfill(body([]));
  });
  await page.addInitScript(() => { try { localStorage.setItem("sp_token", "probe"); } catch { } });
  return { ctx, page, errs, posts };
}
const tabs = page => page.evaluate(() => [...document.querySelectorAll('[data-role="room-tab"]')].map(b => b.textContent.trim()));

for (const [label, vp] of [["الحاسوب", { width: 1280, height: 900 }], ["الجوال", { width: 390, height: 844 }]]) {
  {
    const { ctx, page, errs, posts } = await open("member", vp);
    await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    /* ‏D1081: أوّلُ صفحةٍ بعد إقلاع خادم المعاينة وسط اللجنة تُترجَم على البارد فتتجاوز انتظاراً ثابتاً (2.5 ثانية) — سقطت مرّتين على الحاسوب وحده
       (أوّلِ الجولة) بقائمةٍ فارغة. فيُنتظر ظهورُ التبويبات نفسِها حتى عشرين ثانية، وما لم يظهر يسقط كما كان */
    await page.waitForSelector('[data-role="room-tab"]', { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(400);
    const t = await tabs(page);
    say(t.join("|") === "الرسم البياني|التداول الآلي", `${label}: ١ العضو: غرفةُ التداول «الرسم البياني» · «صقر» — بلا مختبر`, t.join(" · "));
    await page.locator('[data-role="room-tab"]', { hasText: "التداول الآلي" }).first().click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(1200);
    const url = await page.evaluate(() => location.pathname + location.search);
    const startBtn = await page.locator('[data-role="saqr-mine-start"]').count();
    await page.locator('[data-role="saqr-mine-cap"]').fill("5000").catch(() => {});
    await page.locator('[data-role="saqr-mine-start"]').click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(1000);
    const stats = ((await page.locator('[data-role="saqr-mine-stats"]').textContent({ timeout: 3000 }).catch(() => "")) || "");
    const posRows = await page.locator('[data-role="saqr-mine-positions"] > div').count();
    const sent = posts.find(p => p[0] === "start");
    say(url === "/watchlist?tab=saqr" && startBtn === 1 && sent && sent[1].capital === 5000 && /5,150\.50/.test(stats) && /\+150\.50/.test(stats) && posRows === 1,
        `${label}: ٢ صقرٌ لم يبدأ ⇒ رأسُ المال و«شغّل صقر»، والتشغيلُ يرسل رأسَ المال ويعرض الدفتر`,
        `${url} · زرّ ${startBtn} · أُرسل ${JSON.stringify(sent?.[1] || null)} · مراكز ${posRows} · ${stats.replace(/\s+/g, " ").slice(0, 80)}`);
    await page.locator('[data-role="saqr-mine-toggle"]').click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(900);
    const st = ((await page.locator('[data-role="saqr-mine-state"]').textContent().catch(() => "")) || "");
    say(posts.some(p => p[0] === "stop") && /موقوف/.test(st), `${label}: ٣ «إيقاف» يُرسل الإيقافَ ويقول «موقوف»`, st);
    say(errs.length === 0, `${label}: العضو — لا خطأ`, errs[0] || "");
    await ctx.close();
  }
  {
    const { ctx, page } = await open("member", vp, { failStop: true });
    await page.goto(`http://localhost:${PORT}/watchlist?tab=saqr`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(2000);
    await page.locator('[data-role="saqr-mine-start"]').click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(900);
    await page.locator('[data-role="saqr-mine-toggle"]').click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(900);
    const e = ((await page.locator('[data-role="saqr-mine-error"]').first().textContent({ timeout: 3000 }).catch(() => "")) || "").trim();
    say(e.includes("تعذّر الإيقافُ الآن"), `${label}: ٣ب والخطأُ يُقال تحت الدفتر لا يُبلع`, e || "—");
    await ctx.close();
  }
  {
    const { ctx, page, errs } = await open("owner", vp);
    await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    /* ‏D1081: أوّلُ صفحةٍ بعد إقلاع خادم المعاينة وسط اللجنة تُترجَم على البارد فتتجاوز انتظاراً ثابتاً (2.5 ثانية) — سقطت مرّتين على الحاسوب وحده
       (أوّلِ الجولة) بقائمةٍ فارغة. فيُنتظر ظهورُ التبويبات نفسِها حتى عشرين ثانية، وما لم يظهر يسقط كما كان */
    await page.waitForSelector('[data-role="room-tab"]', { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(400);
    const t = await tabs(page);
    say(t.join("|") === "الرسم البياني|التداول الآلي", `${label}: ٤ المالك: «مختبر الأبحاث» كما كان — بلا «صقر»`, t.join(" · "));
    say(errs.length === 0, `${label}: المالك — لا خطأ`, errs[0] || "");
    await ctx.close();
  }
}
await browser.close();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
