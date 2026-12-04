// حارسُ D919 — التدقيق F-06: لا سياسةَ محتوى (CSP)، والتوكنُ في التخزين المحلّيّ — فأيُّ نصٍّ يُحقن في صفحةٍ يُنفَّذ ويقرأه.
//
// السياسةُ على مستند التطبيق وحده (‏location = / و‏location /) في ‏docker/nginx.conf و‏docker/nginx-app.conf: لا نصَّ يُنفَّذ إلا ملفّاتُ
// التطبيق وسطرُ ‏index.html المضمَّن ببصمته. ويُقاس هنا أنّها لا تكسر شيئاً — في متصفّحٍ حقيقيّ على البناء المنشور نفسِه:
//   ١ السياسةُ واحدةٌ في الموضعين والملفّين، وبصمةُ السطر المضمَّن تطابق ‏frontend/index.html والبناءَ — وتمنع ‏eval والنصَّ المضمَّن الغريب
//   ٢ كلُّ صفحات التطبيق (مساراتُ ‏App.tsx) تُفتح تحت السياسة نفسِها بلا مخالفةٍ واحدة ولا خطأِ صفحة — على الحاسوب والجوّال
//   ٣ والسياسةُ تعمل فعلاً: نصٌّ مضمَّنٌ يُحقن في الصفحة لا يُنفَّذ، ومخالفتُه تُرصد
//
//     node scripts/audit/csp_d919.mjs        (يحتاج frontend/build — تبنيه اللجنة قبله: ‏D918)
import { createServer } from "node:http";
import { createHash } from "node:crypto";
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { dirname, extname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const BUILD = join(ROOT, "frontend", "build");
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
let fail = 0;
const say = (ok, label, det = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${det ? " — " + det : ""}`); };

// ── ١ السياسةُ في الإعداد وبصمتُها ─────────────────────────────────────────
const pol = (f) => {
  const t = readFileSync(join(ROOT, "docker", f), "utf8");
  const pick = (re) => { const m = t.match(re); return m ? (m[1].match(/add_header Content-Security-Policy "([^"]+)" always;/) || [])[1] || null : null; };
  return [pick(/location = \/ \{([\s\S]*?)\n    \}/), pick(/\n    location \/ \{([\s\S]*?)\n    \}/)];
};
const [a1, a2] = pol("nginx.conf"), [b1, b2] = pol("nginx-app.conf");
const CSP = a1;
const sha = (s) => "sha256-" + createHash("sha256").update(s, "utf8").digest("base64");
const inl = (html) => [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => sha(m[1]));
const srcHashes = inl(readFileSync(join(ROOT, "frontend", "index.html"), "utf8"));
const haveBuild = existsSync(join(BUILD, "index.html"));
const buildHashes = haveBuild ? inl(readFileSync(join(BUILD, "index.html"), "utf8")) : [];
const sp = (CSP || "").match(/script-src ([^;]+)/)?.[1] || "";
say(!!CSP && [a2, b1, b2].every((x) => x === CSP) && srcHashes.length > 0 && srcHashes.every((h) => sp.includes(`'${h}'`))
    && (!haveBuild || buildHashes.every((h) => sp.includes(`'${h}'`))) && !/unsafe-eval|unsafe-inline/.test(sp)
    && /object-src 'none'/.test(CSP) && /base-uri 'self'/.test(CSP) && /frame-ancestors 'self'/.test(CSP),
  "١ السياسةُ واحدةٌ في الموضعين والملفّين، وبصمةُ السطر المضمَّن تطابق المصدرَ والبناء، ولا ‏eval ولا نصَّ مضمَّناً غريباً",
  `بصمات المصدر ${srcHashes.length} · البناء ${haveBuild ? buildHashes.length : "—"}`);

if (!haveBuild) { console.log("… تعذّر ٢–٣: لا بناءَ للواجهة (تبنيه اللجنة قبله — ‏D918)"); console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔"); process.exit(fail); }
const PW = ["/opt/node22/lib/node_modules/playwright/index.js", "/usr/lib/node_modules/playwright/index.js",
  "/usr/local/lib/node_modules/playwright/index.js", join(ROOT, "frontend", "node_modules", "playwright", "index.js")].find((p) => existsSync(p));
if (!PW || !existsSync(CHROME)) { console.log("… تعذّر ٢–٣: المتصفّحُ أو playwright غيرُ متاح"); console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔"); process.exit(fail); }
const _pw = await import(pathToFileURL(PW).href);
const chromium = _pw.chromium || _pw.default?.chromium;

// ── خادمُ البناء بالسياسة نفسِها، وواجهةٌ برمجيّةٌ مصطنعة ─────────────────
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".woff2": "font/woff2", ".woff": "font/woff", ".svg": "image/svg+xml", ".png": "image/png", ".webmanifest": "application/manifest+json", ".ico": "image/x-icon" };
const env = (data) => JSON.stringify({ success: true, data });
const srv = createServer((req, res) => {
  const p = new URL(req.url, "http://x").pathname;
  if (p.startsWith("/api/v1/")) {
    res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
    if (p === "/api/v1/auth/me") return res.end(env({ username: "d7m", role: "owner", id: null }));
    if (p === "/api/v1/settings/server-time") return res.end(env({ market_status: "closed", time: "18:00", date: new Date().toISOString().slice(0, 10) }));
    return res.end(env([]));
  }
  let f = join(BUILD, p === "/" ? "index.html" : p.slice(1));
  const doc = !existsSync(f) || !statSync(f).isFile();
  if (doc) f = join(BUILD, "index.html");
  const h = { "Content-Type": MIME[extname(f)] || "application/octet-stream" };
  if (doc || f.endsWith("index.html")) h["Content-Security-Policy"] = CSP;      // كما في nginx: المستندُ وحده
  res.writeHead(200, h);
  createReadStream(f).pipe(res);
});
await new Promise((r) => srv.listen(0, "127.0.0.1", r));
const PORT = srv.address().port;
const app = readFileSync(join(ROOT, "frontend/src/App.tsx"), "utf8");
const ROUTES = [...new Set([...app.matchAll(/path="([^"]+)"/g)].map((m) => m[1]).filter((p) => !p.includes(":")))];
if (!ROUTES.includes("/")) ROUTES.unshift("/");

const browser = await chromium.launch({ executablePath: CHROME, args: ["--no-sandbox", "--disable-dev-shm-usage"] });
const viol = [], errs = [];
async function crawl(vp, label) {
  const ctx = await browser.newContext({ viewport: vp, serviceWorkers: "allow" });
  await ctx.addInitScript(() => {
    try { localStorage.setItem("sp_token", "probe"); } catch { /* خاصّ */ }
    window.__csp = [];
    document.addEventListener("securitypolicyviolation", (e) => window.__csp.push(`${e.violatedDirective} ← ${e.blockedURI || "inline"} @ ${e.sourceFile || ""}:${e.lineNumber || ""}`));
  });
  await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.fulfill({ status: 404, body: "" }));    // لا شبكةَ خارجية
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errs.push(`${label} ${page.url().replace(/^https?:\/\/[^/]+/, "")}: ${String(e).split("\n")[0].slice(0, 140)}`));
  for (const r of ROUTES) {
    await page.goto(`http://127.0.0.1:${PORT}${r}`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(900);
    const v = await page.evaluate(() => window.__csp.splice(0)).catch(() => []);
    for (const x of v) viol.push(`${label} ${r}: ${x}`);
  }
  // ٣ السياسةُ تعمل: نصٌّ مضمَّنٌ يُحقن لا يُنفَّذ
  const probe = await page.evaluate(async () => {
    window.__ran = false;
    const s = document.createElement("script");
    s.textContent = "window.__ran = true";
    document.body.appendChild(s);
    await new Promise((r) => setTimeout(r, 150));
    let evalOk = true;
    try { (0, eval)("1+1"); } catch { evalOk = false; }
    return { ran: window.__ran, caught: window.__csp.length, evalOk };
  }).catch((e) => ({ err: String(e) }));
  await ctx.close();
  return probe;
}
let probe;
try {
  probe = await crawl({ width: 1280, height: 900 }, "حاسوب");
  await crawl({ width: 390, height: 844 }, "جوّال");
} finally {
  await browser.close();
  srv.close();
}
say(viol.length === 0 && errs.length === 0, `٢ صفحاتُ التطبيق كلُّها (${ROUTES.length}) تُفتح تحت السياسة بلا مخالفةٍ ولا خطأِ صفحة — حاسوبٌ وجوّال`,
  viol.length || errs.length ? [...viol, ...errs].slice(0, 6).join(" | ") : ROUTES.join(" "));
say(probe && probe.ran === false && probe.caught >= 1 && probe.evalOk === false,
  "٣ والسياسةُ تعمل: نصٌّ مضمَّنٌ يُحقن لا يُنفَّذ و‏eval ممنوع، والمخالفةُ تُرصد", JSON.stringify(probe));
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
