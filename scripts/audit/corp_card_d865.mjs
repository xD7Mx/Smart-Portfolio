// ─────────────────────────────────────────────────────────────────────────
// D865 (المالك 2026-12-01): «عند الضغط على الأيقونة تتفاعل وتخرج قائمةٌ جميلةٌ من وحي تصميم تطبيقنا تُظهر التفاصيل — تفيد إذا كانت أكثرُ
// من أيقونةٍ بجانب بعضها: الضغطُ على واحدةٍ منها يُظهرها كلَّها مثل تريدنق فيو».
// يُفتح الرسمُ الحقيقيّ (‏vite) بأحداثٍ ثابتة — توزيعٌ ثمّ إعلانُ نتائجَ بعده بيومين (أيقونتان متلاصقتان) — على الحاسوب والجوال، ويُقاس:
//   ١ المرورُ على الحافّة السفلى يجد الأيقونات بتلميحها.
//   ٢ الضغطُ على أيقونة التوزيع يفتح بطاقةً فيها الحدثان معاً، الأحدثُ أوّلاً، داخلَ حدود الرسم.
//   ٣ وفيها وسمُ النتيجة وتفصيلُها، والرقمُ بإشارته يُقرأ صحيحاً في السطر العربيّ («+12.3٪» لا «٪12.3+»).
//   ٤ وتُغلق بـEsc، وبالضغط خارجها.
//    SHOTS=dir node scripts/audit/corp_card_d865.mjs   ← لقطةٌ للمراجعة
// ─────────────────────────────────────────────────────────────────────────
import { existsSync, mkdirSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const FRONT = join(ROOT, "frontend");
const PORT = Number(process.env.SP_D865_PORT || 5341);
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

const bars = Array.from({ length: 150 }, (_, i) => {
  const day = new Date(Date.UTC(2026, 3, 1) + i * 864e5).toISOString().slice(0, 10);
  const c = 100 + i * 0.2 + Math.sin(i / 3) * 4, o = 100 + (i - 1) * 0.2 + Math.sin((i - 1) / 3) * 4;
  return { date: day, open: o, high: Math.max(o, c) + 1, low: Math.min(o, c) - 1, close: c, volume: 2e6 };
});
const EV = { missing: [], events: [
  { d: "2026-08-22", k: "earnings", label: "إعلانُ النتائج", title: "صافي ربح 1,250.4 مليون · +12.3٪ عن الربع المماثل", done: true, letter: "E", tone: "up" },
  { d: "2026-08-20", k: "dividend", label: "توزيعٌ نقديّ", title: "", amount: 0.5, done: true, letter: "D" },
  /* ‏D983: العمليّةُ الواحدة حدثٌ «تجزئة» بمعاملها وسطرها ومراحلها — كما يُرجعها الخادم للتعاونية */
  { d: "2026-07-01", k: "bonus", label: "تجزئة", title: "بمنح سهمٍ مجانيٍّ لكلّ سهمين · عددُ الأسهم من 150 مليون إلى 225 مليون", done: true, letter: "S",
    factor: "3:2", steps: [{ d: "2026-04-23", s: "توصيةُ مجلس الإدارة" }, { d: "2026-07-01", s: "إقرارُ الجمعية" }, { d: "2026-07-20", s: "إيداعُ مبالغ الكسور" }] },
  { d: "2026-05-20", k: "earnings", label: "إعلانُ النتائج", title: "", done: true, letter: "E", tone: "down" },
] };

const VCFG = process.env.SP_VITE_CONFIG ? ["--config", process.env.SP_VITE_CONFIG] : [];
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), ...VCFG, "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
process.on("exit", () => { try { vite.kill("SIGKILL"); } catch { } });
let up = false;
for (let i = 0; i < 90 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { } }
if (!up) { console.log("… لم يقلع خادمُ التطوير — لا حكم."); process.exit(0); }
const browser = await chromium.launch({ executablePath: CHROME });

for (const [vp, theme] of [[{ width: 1440, height: 900 }, "dark"], [{ width: 390, height: 844 }, "light"]]) {
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, colorScheme: theme });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e.message || e)));
  await page.addInitScript(t => {
    try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", "2222.SR"); localStorage.setItem("sp_room_layout", "1");
      localStorage.setItem("sp_chart_tf", "1d"); localStorage.setItem("sp_theme", t); } catch { }
  }, theme);
  await page.route("**/api/v1/**", r => {
    const p = new URL(r.request().url()).pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) return r.fulfill(body(bars));
    if (p.startsWith("/market/corp-events/")) return r.fulfill(body(EV));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 60000 }).catch(() => {});
  await page.waitForSelector(".pc-box table tr", { timeout: 90000 }).catch(() => {});
  await page.waitForTimeout(2500);
  const pane = await page.evaluate(() => { const r = document.querySelector(".pc-box table tr")?.getBoundingClientRect(); return r && { x: r.x, y: r.y, w: r.width, h: r.height }; });
  const tag = `${vp.width}px ${theme === "dark" ? "داكن" : "فاتح"}`;
  if (!pane) { say(false, `${tag}: الرسمُ لم يُرسم`); await ctx.close(); continue; }
  const yb = pane.y + pane.h - 12, hits = [];
  for (let x = pane.x + 10; x < pane.x + pane.w - 60; x += 3) {
    await page.mouse.move(x, yb);
    const tip = page.locator('[data-role="pc-evtip"]');
    if (await tip.count()) { const t = (await tip.innerText()).split("\n")[0]; if (!hits.length || hits[hits.length - 1].t !== t) hits.push({ x, t }); }
  }
  const dv = hits.find(h => /توزيع/.test(h.t));
  say(!!dv && hits.length >= 3, `١ ${tag}: الأيقوناتُ في الحافّة السفلى بتلميحها`, hits.map(h => h.t).join(" | ").slice(0, 140));
  if (!dv) { await ctx.close(); continue; }
  await page.mouse.click(dv.x, yb);
  await page.waitForTimeout(450);
  const pop = await page.evaluate(() => {
    const p = document.querySelector('[data-role="pc-evpop"]');
    if (!p) return null;
    const r = p.getBoundingClientRect(), st = document.querySelector('[data-role="pc-stage"]').getBoundingClientRect();
    const rows = [...p.querySelectorAll('[data-role="pc-evpop-row"]')];
    const b = [...p.querySelectorAll("bdi")].find(x => x.textContent.startsWith("+"));
    let order = null;
    if (b) { const t = b.firstChild, rg = document.createRange(); const at = i => { rg.setStart(t, i); rg.setEnd(t, i + 1); return rg.getBoundingClientRect().x; };
      order = at(0) < at(t.length - 1); }
    return { ks: rows.map(x => x.getAttribute("data-k")), inside: r.left >= st.left - 1 && r.right <= st.right + 1 && r.top >= st.top - 1 && r.bottom <= st.bottom + 1,
      chip: !!p.querySelector(".pc-evpop-chip") && p.textContent.includes("نموٌّ عن الربع المماثل"), amount: /0\.5 ريال للسهم/.test(p.textContent), order,
      dates: rows.map(x => x.querySelector(".pc-evpop-d")?.textContent) };
  });
  say(pop && JSON.stringify(pop.ks) === JSON.stringify(["earnings", "dividend"]) && pop.inside,
      `٢ ${tag}: الضغطُ على أيقونة التوزيع يُظهر الحدثين المتلاصقين معاً — الأحدثُ أوّلاً — داخلَ حدود الرسم`,
      pop ? `${(pop.dates || []).join(" · ")}` : "لا بطاقة");
  say(pop && pop.chip && pop.amount && pop.order === true, `٣ ${tag}: وسمُ النتيجة وتفصيلُها، و«+12.3٪» يُقرأ صحيحاً في السطر العربيّ`);
  if (SHOTS) { const bb = await page.locator('[data-role="pc-evpop"]').boundingBox(); if (bb) await page.screenshot({ path: join(SHOTS, `d865_${vp.width}.png`),
    clip: { x: Math.max(0, bb.x - 16), y: Math.max(0, bb.y - 16), width: Math.min(vp.width - Math.max(0, bb.x - 16), bb.width + 32), height: bb.height + 48 } }); }
  await page.keyboard.press("Escape");
  await page.waitForTimeout(450);
  const afterEsc = await page.locator('[data-role="pc-evpop"]').count();
  await page.mouse.click(dv.x, yb);
  await page.waitForTimeout(350);
  const reopened = await page.locator('[data-role="pc-evpop"]').count();
  await page.mouse.click(pane.x + 30, pane.y + 30);
  await page.waitForTimeout(450);
  const afterOut = await page.locator('[data-role="pc-evpop"]').count();
  say(afterEsc === 0 && reopened === 1 && afterOut === 0, `٤ ${tag}: وتُغلق بـEsc وبالضغط خارجها`, `${afterEsc} · ${reopened} · ${afterOut}`);
  /* ٥ ‏D983: «S» تفتح «تجزئة» بمعاملها الرسميّ (‏3:2) بجانبها، وسطرُها يقول كيف، ومراحلُها بتواريخها */
  const sv = hits.find(h => /تجزئة/.test(h.t));
  let sp = null;
  if (sv) { await page.mouse.click(sv.x, yb); await page.waitForTimeout(450);
    sp = await page.evaluate(() => { const r = document.querySelector('[data-role="pc-evpop"] [data-role="pc-evpop-row"][data-k="bonus"]'); if (!r) return null;
      const f = r.querySelector('[data-role="pc-evpop-factor"]'), lab = r.querySelector(".pc-evpop-lab b");
      return { lab: lab?.textContent, f: f?.textContent, beside: !!(f && lab && Math.abs(f.getBoundingClientRect().top - lab.getBoundingClientRect().top) < 8),
        sub: r.textContent.includes("بمنح سهمٍ مجانيٍّ لكلّ سهمين"), steps: [...r.querySelectorAll('[data-role="pc-evpop-steps"] > span')].map(x => x.textContent.trim()) }; });
    if (SHOTS) { const bb = await page.locator('[data-role="pc-evpop"]').boundingBox(); if (bb) await page.screenshot({ path: join(SHOTS, `d983_${vp.width}.png`),
      clip: { x: Math.max(0, bb.x - 16), y: Math.max(0, bb.y - 16), width: Math.min(vp.width - Math.max(0, bb.x - 16), bb.width + 32), height: bb.height + 48 } }); }
    await page.keyboard.press("Escape"); await page.waitForTimeout(400); }
  say(!!sv && /تجزئة 3:2/.test(sv.t) && sp && sp.lab === "تجزئة" && sp.f === "3:2" && sp.beside && sp.sub && sp.steps.length === 3 && /توصيةُ مجلس الإدارة 2026-04-23/.test(sp.steps[0]),
    `٥ ${tag}: «S» تفتح «تجزئة» ومعاملُها 3:2 بجانبها، وسطرُها «بمنح سهمٍ مجانيٍّ لكلّ سهمين…»، ومراحلُها بتواريخها (‏D983)`,
    JSON.stringify({ tip: sv?.t, sp }).slice(0, 260));
  say(errs.length === 0, `${tag}: لا خطأ`, errs[0] || "");
  await ctx.close();
}
await browser.close();
console.log(fail ? "\nالنتيجة: عطب ✖" : "\nالنتيجة: نظيف ✔");
process.exit(fail);
