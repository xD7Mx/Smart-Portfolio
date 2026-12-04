// حارسُ D915 — التدقيق F-19: كاشُ أصول التطبيق في الجهاز لا يُقلَّم أبداً.
//
// ‏public/sw.js يخزّن الأصولَ المبصَّمة (‏/assets/*) أوّلَ جلبها ويقدّمها من الكاش بعده، و‏VERSION ثابتٌ ("sp-v1") فلا يحذف
// التفعيلُ شيئاً — وكلُّ نشرٍ يُنتج ملفّاتٍ بأسماءٍ جديدة، فتتراكم ملفّاتُ كلِّ النسخ السابقة في تخزين الجهاز بلا حدّ
// (والنشرُ هنا مرّاتٍ في اليوم). يُشغَّل العاملُ نفسُه في ‏vm بكاشٍ مصطنعٍ يحفظ ترتيبَ الإضافة كما في المواصفة:
//   ١ بعد 350 أصلاً مختلفاً: يبقى في الكاش 300 على الأكثر — الأحدثُ منها، والأقدمُ يُحذف
//   ٢ التفعيلُ يقلّم كذلك (كاشٌ امتلأ قبل هذا الإصدار)
//   ٣ التقليمُ لا يرمي أبداً: كاشٌ يتعطّل ‎keys()‎ فيه — والأصلُ يُقدَّم كما هو
//
//     node scripts/audit/sw_trim_d915.mjs
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const SW = readFileSync(join(ROOT, "frontend/public/sw.js"), "utf8");
let fail = 0;
const say = (ok, label, det = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${label}${det ? " — " + det : ""}`); };
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

function makeWorld({ brokenKeys = false } = {}) {
  const stores = new Map();                               // اسمُ الكاش ← Map(url → res) بترتيب الإضافة
  const open = async (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const m = stores.get(name);
    return {
      put: async (k, v) => { const u = typeof k === "string" ? k : k.url; m.delete(u); m.set(u, v); },
      addAll: async () => {},
      keys: async () => { if (brokenKeys) throw new Error("keys broken"); return [...m.keys()].map((url) => ({ url })); },
      delete: async (k) => m.delete(typeof k === "string" ? k : k.url),
    };
  };
  const caches = {
    open,
    keys: async () => [...stores.keys()],
    delete: async (n) => stores.delete(n),
    match: async (k) => { const u = typeof k === "string" ? k : k.url; for (const m of stores.values()) if (m.has(u)) return m.get(u); return undefined; },
  };
  const handlers = {};
  const self = { addEventListener: (t, f) => { handlers[t] = f; }, location: { origin: "https://app.example" }, skipWaiting: () => {}, clients: { claim: async () => {} } };
  const ok = { ok: true, status: 200, type: "basic", headers: { get: () => "application/javascript" }, clone() { return this; } };
  const ctx = { self, caches, fetch: async () => ok, URL, Response: { error: () => ({ status: 0 }) }, console, setTimeout };
  vm.createContext(ctx);
  vm.runInContext(SW, ctx);
  const asset = async (i) => {
    let out;
    handlers.fetch({ request: { method: "GET", url: `https://app.example/assets/c${i}-h.js`, mode: "no-cors", headers: { get: () => "" } },
      respondWith: (p) => { out = p; } });
    const r = await out;
    await tick();
    return r;
  };
  return { stores, handlers, asset, open };
}

// ١
{
  const w = makeWorld();
  for (let i = 0; i < 350; i++) await w.asset(i);
  await tick(20);
  const m = w.stores.get("sp-v1-assets") || new Map();
  const urls = [...m.keys()];
  say(m.size <= 300 && urls.includes("https://app.example/assets/c349-h.js") && !urls.includes("https://app.example/assets/c0-h.js"),
    "١ بعد 350 أصلاً: يبقى في الكاش 300 على الأكثر — الأحدثُ منها، والأقدمُ يُحذف", `في الكاش ${m.size}`);
}
// ٢
{
  const w = makeWorld();
  const c = await w.open("sp-v1-assets");
  for (let i = 0; i < 320; i++) await c.put(`https://app.example/assets/old${i}.js`, {});
  let p;
  w.handlers.activate({ waitUntil: (x) => { p = x; } });
  await p;
  await tick(20);
  const m = w.stores.get("sp-v1-assets");
  say(m.size <= 300 && m.has("https://app.example/assets/old319.js"), "٢ التفعيلُ يقلّم الكاشَ الممتلئ قبل هذا الإصدار", `${m.size} من 320`);
}
// ٣
{
  const w = makeWorld({ brokenKeys: true });
  let unhandled = 0;
  const onRej = () => { unhandled += 1; };
  process.on("unhandledRejection", onRej);
  const r = await w.asset(1);
  await tick(20);
  process.off("unhandledRejection", onRej);
  say(r && r.status === 200 && unhandled === 0, "٣ التقليمُ لا يرمي: كاشٌ يتعطّل ‎keys()‎ فيه والأصلُ يُقدَّم كما هو", `ردّ ${r && r.status} · رفضٌ غيرُ معالج ${unhandled}`);
}
console.log("\nالنتيجة:", fail ? "عطب ✖" : "نظيف ✔");
process.exit(fail);
