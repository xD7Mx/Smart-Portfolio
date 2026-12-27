// ─────────────────────────────────────────────────────────────────────────
// D1197 — المالك 2026-12-27: «أسعارُ القائمة الجانبية في الرسم البيانيّ متأخّرةٌ عن الشارت أو العكس، ليست مباشرةً موحّدةً في التطبيق —
//  السعوديُّ والأمريكيُّ والعقود». في متصفّحٍ حقيقيٍّ والأسعارُ تتحرّك من الخادم كلَّ لحظة:
//  ١ رقمُ الصفّ في القائمة هو رقمُ رأس الرسم في كلّ عيّنة — سعوديٌّ وأمريكيٌّ وعقد  ٢ والصفوفُ غيرُ المفتوحة تتحرّك معه لا بعده بدقائق
//  ٣ نداءٌ واحدٌ لكلّ الرموز لا نداءٌ لكلّ صفّ، وإيقاعُه ثانيتان  ٤ شمعةٌ بدأت ولم يرسلها المصدرُ بعدُ تُرسم من السعر الحيّ
//  ٥ وإن سكت المصدرُ رجعت القائمةُ إلى أسعار الخادم ولم تتجمّد
//    node scripts/audit/one_price_d1197.mjs        (‏SHOTS=dir للصورة)
// ─────────────────────────────────────────────────────────────────────────
import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../.."), FRONT = join(ROOT, "frontend"), PORT = 5424, SHOTS = process.env.SHOTS;
const CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome";
const pw = [join(FRONT, "node_modules", "playwright", "index.js"), "/opt/node22/lib/node_modules/playwright/index.js",
  "/usr/lib/node_modules/playwright/index.js", "/usr/local/lib/node_modules/playwright/index.js"].find(p => existsSync(p));
if (!pw || !existsSync(CHROME)) { console.log("… تعذّر الفحص: المتصفّحُ أو playwright غيرُ متاح."); process.exit(0); }
const _pw = await import(pathToFileURL(pw).href), chromium = _pw.chromium || _pw.default?.chromium;
const vite = spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), "--port", String(PORT), "--strictPort"], { cwd: FRONT, stdio: "ignore" });
const stop = () => { try { vite.kill("SIGKILL"); } catch { /* */ } };
process.on("exit", stop);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let up = false;
for (let i = 0; i < 60 && !up; i++) { await sleep(500); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
if (!up) { console.log("… تعذّر إقلاعُ خادم التطوير — لا حكم."); stop(); process.exit(0); }
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };
const body = data => ({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true, data }) });
const OPT = "SPY270115C00690000", T0 = Date.now(), BASE = { 2222: 25, 1120: 90, AAPL: 250, NVDA: 180, [OPT]: 12 };
const code = s => s.replace(".SR", ""), px = s => +((BASE[code(s)] || 50) + Math.floor((Date.now() - T0) / 700) * 0.01).toFixed(2);   // يتحرّك في الخادم كلَّ 0.7 ثانية
const SES = (m, state = "open") => ({ market: m, state, label: "السوق مفتوح", detail: "", next: null });
const HOLD = Object.keys(BASE).map(symbol => ({ company: { symbol, name_ar: { 2222: "أرامكو السعودية", 1120: "مصرف الراجحي" }[symbol] || symbol }, last_price: 1, change_pct: 0.4 }));
const NOW5 = Math.floor(Date.now() / 1000 / 300) * 300;
const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox"] });
const run = async (sym, opt = {}) => {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, deviceScaleFactor: SHOTS ? 2 : 1 }), page = await ctx.newPage(), ask = [];
  await page.addInitScript(([s, tf]) => { try { localStorage.setItem("sp_token", "probe"); localStorage.setItem("sp_room_symbol", s); localStorage.setItem("sp_room_list", "mine");
    localStorage.setItem("sp_room_layout", "1"); if (tf) localStorage.setItem("sp_chart_tf", tf); } catch { /* */ } }, [sym, opt.tf || ""]);
  await page.route("**/api/v1/**", async r => {
    const u = new URL(r.request().url()), p = u.pathname.replace(/^.*\/api\/v1/, "");
    if (/^\/market\/(history|bars)\//.test(p)) {
      const b = px(decodeURIComponent(p.split("/").pop())), n = 120;      // آخرُ شمعةٍ من المصدر هي السابقةُ للجارية: متأخّرةٌ كما في الواقع
      return r.fulfill(body(Array.from({ length: n }, (_, i) => { const c = b * (0.99 + Math.sin(i / 9) * 0.004); return { date: new Date((NOW5 - (n - i) * 300 + 10800) * 1000).toISOString().slice(0, 16).replace("T", " "), open: c * 0.999, high: c * 1.002, low: c * 0.997, close: c, volume: 1e5 }; })));
    }
    if (p.startsWith("/market/live/")) { const s = decodeURIComponent(p.split("/").pop());
      return r.fulfill(body({ symbol: s, price: px(s), change: 0.4, change_pct: 0.6, prev_close: px(s) - 0.4, time: new Date().toISOString(), delayed: 0, source: /^\d/.test(s) ? "تداول" : "ياهو", session: SES(/^\d/.test(s) ? "sa" : "us") })); }
    if (p === "/market/live-board") { const q = (u.searchParams.get("symbols") || "").split(",").filter(Boolean); ask.push({ t: Date.now(), q });
      return opt.dead ? r.fulfill({ status: 503, body: "{}" }) : r.fulfill(body({ q: Object.fromEntries(q.map(s => [s, [px(s), 0.6]])), us: "open" })); }
    if (p === "/market/stream") return r.fulfill({ status: 200, contentType: "text/event-stream", body: `retry: 500\n\ndata: ${JSON.stringify({ q: { 2222: [px("2222"), 0.6], 1120: [px("1120"), 0.6] } })}\n\n` });
    if (p === "/market/sessions") return r.fulfill(body({ sa: SES("sa"), us: SES("us") }));
    if (p === "/holdings") return r.fulfill(body(opt.dead ? HOLD.map(h => ({ ...h, last_price: px(h.company.symbol) })) : HOLD));
    if (p === "/auth/me") return r.fulfill(body({ id: 1, username: "owner", is_owner: true, role: "owner" }));
    return r.fulfill(body([]));
  });
  await page.goto(`http://localhost:${PORT}/watchlist`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForSelector('[data-role="troom-price"]', { timeout: 20000 }).catch(() => {});
  await page.waitForSelector('[data-role="lq-price"]', { timeout: 12000 }).catch(() => {});
  await sleep(1500);
  const read = () => page.evaluate(() => { const g = s => [...document.querySelectorAll(s)].find(e => e.offsetParent), num = t => parseFloat(String(t || "").replace(/,/g, ""));
    return { head: num(g('[data-role="lq-price"]')?.textContent), at: Date.now(), last: document.querySelector('[data-role="pro-chart"]')?.dataset.form || "", axis: num(document.querySelector('[data-role="pro-chart"]')?.dataset.last), leg: num(document.querySelector('[data-k="c"]')?.textContent),
      rows: Object.fromEntries([...document.querySelectorAll(".troom-row")].filter(e => e.offsetParent).map(e => [e.dataset.sym.replace(".SR", ""), num(e.querySelector('[data-role="troom-price"] > span')?.textContent)])) }; });
  const S = [];
  for (let i = 0; i < (opt.n || 14); i++) { const s = await read(); s.truth = Object.fromEntries(Object.keys(BASE).map(k => [k, px(k)])); S.push(s); await sleep(450); }
  if (SHOTS) await page.screenshot({ path: join(SHOTS, `price-${code(sym)}${opt.dead ? "-dead" : ""}.png`) });
  await ctx.close();
  return { S, ask };
};
const [sa, us, op, dead] = await Promise.all([run("2222.SR"), run("AAPL"), run(OPT, { tf: "5m" }), run("NVDA", { dead: true, n: 10 })]);
for (const [nm, k, r] of [["السعوديّ", "2222", sa], ["الأمريكيّ", "AAPL", us], ["العقد", OPT, op]]) {
  const off = r.S.filter(s => !(s.head > 0) || s.rows[k] !== s.head), moved = new Set(r.S.map(s => s.head)).size;
  say(!off.length && moved >= 3, `١ ${nm}: رقمُ القائمة هو رقمُ الرسم في كلّ عيّنة وهو يتحرّك`, `${r.S.length - off.length}/${r.S.length} متطابقة · ${moved} أسعار` + (off[0] ? ` · القائمة ${off[0].rows[k]} والرسم ${off[0].head}` : ""));
}
const lag = [sa, us, op].flatMap(r => r.S).flatMap(s => ["AAPL", "NVDA", OPT].map(k => Math.round((s.truth[k] - (s.rows[k] ?? 0)) * 100) * 0.7));
say(lag.length > 60 && Math.max(...lag) <= 4.5, "٢ والصفوفُ غيرُ المفتوحة لا تتأخّر عن سعر الخادم أكثرَ من أربع ثوانٍ", `أقصاه ${Math.max(...lag).toFixed(1)} ث`);
const gaps = us.ask.slice(1).map((a, i) => a.t - us.ask[i].t), all = us.ask.at(-1)?.q || [];
say(us.ask.length >= 3 && us.ask.length <= 9 && ["AAPL", "NVDA", OPT].every(k => all.includes(k)) && !all.some(s => /^\d{4}/.test(s)), "٣ نداءٌ واحدٌ يحمل كلَّ الرموز كلَّ ثانيتين", `${us.ask.length} نداءات · ${all.length} رموز · ${gaps.join("، ")} مل.ث`);
const side = op.S.filter(s => s.axis !== s.head || s.leg !== s.head);
say(op.S.length > 5 && !side.length, "٤ ووسمُ السعر على محور الرسم وإغلاقُ الشمعة في رأسه هما السعرُ الحيُّ نفسُه", side[0] ? `المحور ${side[0].axis} والشمعة ${side[0].leg} والحيّ ${side[0].head}` : `${op.S.length}/${op.S.length}`);
const forms = op.S.map(s => s.last).filter(Boolean);
say(forms.length > 5 && new Set(forms).size >= 3, "٤ الشمعةُ الجديدةُ تُرسم من السعر الحيّ قبل أن يرسلها المصدر وتتحرّك معه", `${forms.length} عيّنة · ${forms.at(-1) || "—"}`);
const d = dead.S.map(s => s.rows.AAPL);
say(d.every(v => v > 200) && dead.ask.length <= 6, "٥ وإن سكت المصدرُ بقيت أسعارُ القائمة من الخادم بلا إلحاحٍ عليه", `${d[0]} → ${d.at(-1)} · ${dead.ask.length} نداءات`);
await browser.close(); stop();
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
