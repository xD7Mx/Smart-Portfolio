// ─────────────────────────────────────────────────────────────────────────────
// D890 — فحصُ المتصفّح يُغلق خادمَ معاينته كلَّه وإن شُغّل وحده (خارج اللجنة).
// قِيس 2026-12-03: شُغّل فحصٌ واحدٌ (‏ui_d710) وحده قبل الجولة، فقتل ‏npx عند انتهائه وبقي تحته ‏sh و‏vite حيَّين
// (أبوهما صار الأوّل) — ثمّ بدأت الجولةُ وهو يعمل، فاجتازت فحوصَها كلَّها (3832) وسقطت بـ ‏D889 وحده بعد أربعين دقيقة.
// السببُ الجذريّ: ‏npx يشغّل ‏vite عبر ‏sh، وقتلُ ‏npx لا يبلغ حفيدَيه. ووسمُ ‏D882 يحصدهما داخل اللجنة وحدها.
// فصار كلُّ فحصٍ يشغّل ‏vite/bin/vite.js بـ node مباشرةً — فالخادمُ ابنُه، وقتلُه قتلُ الخادم نفسِه.
//   ١ لا فحصَ يشغّل الخادمَ عبر ‏npx، وكلُّ من يشغّله يشغّله مباشرةً
//   ٢ نمطُ اللجنة يعرف الصيغتين (‏.bin/vite و vite/bin/vite.js ومعهما ‏npm run dev) ولا يعدّ غلافَ ‏sh ولا ‏vitest ولا ‏esbuild
//   ٣ اللجنةُ لا تبدأ وخادمٌ موازٍ يعمل — تقول ذلك في أوّلها لا في آخرها
//   ٤ تشغيلُ ‏ui_d710 وإغلاقُه بنصّهما: لا يبقى من الخادم ولا من أبنائه شيءٌ حيّ
// ─────────────────────────────────────────────────────────────────────────────
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { spawn, spawnSync } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const AUD = join(ROOT, "scripts", "audit");
const FRONT = join(ROOT, "frontend");
const PORT = 5390;
let fail = 0;
const say = (ok, l, d = "") => { if (!ok) fail = 1; console.log(`${ok ? "PASS" : "FAIL"} ${l}${d ? " — " + d : ""}`); };

// ١ النصّ: لا ‏npx، والصيغةُ المباشرة وحدها
const DIRECT = 'spawn(process.execPath, [join(FRONT, "node_modules", "vite", "bin", "vite.js"), ';
const viaNpx = [], direct = [], other = [];
for (const f of readdirSync(AUD).filter(n => n.endsWith(".mjs") && n !== "vite_stop_d890.mjs").sort()) {
  const s = readFileSync(join(AUD, f), "utf8");
  if (/spawn\(\s*["']npx["']\s*,\s*\[\s*["']vite["']/.test(s)) viaNpx.push(f);
  else if (s.includes(DIRECT)) direct.push(f);
  else if (/spawn\([^)]*vite/.test(s)) other.push(f);
}
say(viaNpx.length === 0 && other.length === 0 && direct.length >= 50,
  "١ لا فحصَ يشغّل خادمَ المعاينة عبر ‏npx — كلُّها تشغّل ‏vite.js بـ node مباشرةً",
  `مباشرة ${direct.length}` + (viaNpx.length ? ` · عبر ‏npx: ${viaNpx.join("، ")}` : "") + (other.length ? ` · بصيغةٍ أخرى: ${other.join("، ")}` : ""));

// ٢ نمطُ اللجنة — يُختبر بـ grep -E كما يقرؤه ‏pgrep (تعبيرٌ ممتدّ)
const RUN = readFileSync(join(AUD, "run.sh"), "utf8");
const re = (RUN.match(/^_VITE_RE='([^']+)'/m) || [])[1] || "";
const FE = join(ROOT, "frontend", "node_modules");
const cases = [
  [`node ${FE}/.bin/vite --port 5231 --strictPort`, true],
  [`/opt/node22/bin/node ${FE}/vite/bin/vite.js --port 5231 --strictPort`, true],
  [`node ${FE}/.bin/vite`, true],
  [`sh -c vite --port 5231 --strictPort`, false],
  [`node ${FE}/.bin/vitest run`, false],
  [`${FE}/@esbuild/linux-x64/bin/esbuild --service=0.21.5 --ping`, false],
];
const hit = line => re && spawnSync("grep", ["-qE", re], { input: line + "\n" }).status === 0;
const wrong = cases.filter(([l, want]) => hit(l) !== want).map(([l, want]) => `${want ? "فات" : "عُدّ"}: ${l.replace(ROOT, "…").slice(0, 70)}`);
say(!!re && wrong.length === 0 && /_vite_n\(\) \{ pgrep -fc "\$_VITE_RE"/.test(RUN) && /pgrep -f "\$_VITE_RE"/.test(RUN),
  "٢ نمطُ اللجنة يعرف الصيغتين و«npm run dev» ولا يعدّ غلافَ ‏sh ولا ‏vitest ولا ‏esbuild",
  re ? (wrong.join(" | ") || `${cases.length} حالات`) : "لا ‏_VITE_RE في run.sh");

// ٣ قبل أوّل فحص: خادمٌ موازٍ يوقفها في أوّلها
const iF0 = RUN.indexOf('_F0="$(_foreign_vite');
const iFirst = RUN.search(/^_node scripts\//m);
const block = iF0 >= 0 ? RUN.slice(iF0, RUN.indexOf("\nfi\n", iF0)) : "";
say(iF0 >= 0 && iFirst > iF0 && /exit 1/.test(block) && /FAIL ‏D890/.test(block),
  "٣ اللجنةُ لا تبدأ وخادمُ معاينةٍ موازٍ يعمل — تقولها في أوّلها لا بعد أربعين دقيقة",
  iF0 < 0 ? "لا فحصَ في أوّلها" : (iFirst < iF0 ? "يأتي بعد أوّل فحص" : ""));

// ٤ التشغيلُ والإغلاقُ كما في الفحوص
const VITE_JS = join(FRONT, "node_modules", "vite", "bin", "vite.js");
if (!existsSync(VITE_JS)) {
  console.log("… ٤ لم يُقَس: ‏vite غيرُ مثبَّت في الواجهة.");
} else {
  const kids = () => {           // ‏pid → ‏ppid والحالة، من ‏/proc
    const m = new Map();
    for (const d of readdirSync("/proc").filter(n => /^\d+$/.test(n))) {
      try {
        const st = readFileSync(`/proc/${d}/stat`, "utf8"), r = st.slice(st.lastIndexOf(")") + 2).split(" ");
        m.set(+d, { state: r[0], ppid: +r[1] });
      } catch { /* انتهى */ }
    }
    return m;
  };
  const tree = root => {          // الخادمُ وكلُّ من تحته
    const m = kids(), out = new Set([root]);
    for (let grew = true; grew;) { grew = false; for (const [p, v] of m) if (!out.has(p) && out.has(v.ppid)) { out.add(p); grew = true; } }
    return [...out];
  };
  const alive = pids => { const m = kids(); return pids.filter(p => m.has(p) && m.get(p).state !== "Z"); };
  const onPort = () => readdirSync("/proc").filter(n => /^\d+$/.test(n)).filter(d => {
    try { return readFileSync(`/proc/${d}/cmdline`, "utf8").split("\0").join(" ").includes(`--port ${PORT} `); } catch { return false; }
  });

  // التشغيلُ والإغلاقُ يُقرآن من الفحص الذي تيتّم خادمُه (‏ui_d710) ويُنفَّذان كما هما — فيُقاس ما تفعله الفحوصُ لا نسخةٌ عنه
  const SRC = readFileSync(join(AUD, "ui_d710.mjs"), "utf8");
  const spawnExpr = (SRC.match(/const vite = (spawn\([\s\S]*?\}\));/) || [])[1];
  const killExpr = (SRC.match(/const stop = \(\) => \{ try \{ (vite\.kill\([^)]*\)); \}/) || [])[1];
  if (!spawnExpr || !killExpr) { say(false, "٤ تشغيلُ الخادم وإغلاقُه يُقرآن من ‏ui_d710", "لم يُعثر عليهما"); }
  const vite = spawnExpr ? new Function("spawn", "join", "FRONT", "PORT", `return ${spawnExpr};`)(spawn, join, FRONT, PORT) : null;
  const stop = () => { try { if (vite) new Function("vite", killExpr)(vite); } catch { /* */ } };
  process.on("exit", stop);
  let up = false;
  for (let i = 0; vite && i < 60 && !up; i++) { await new Promise(r => setTimeout(r, 500)); try { up = (await fetch(`http://localhost:${PORT}/`)).ok; } catch { /* */ } }
  if (!vite) {
    /* قيل أعلاه */
  } else if (!up) {
    console.log("… ٤ لم يُقَس: تعذّر إقلاعُ خادم المعاينة.");
    stop();
  } else {
    const before = tree(vite.pid);
    stop();
    let left = before;
    for (let i = 0; i < 16 && left.length; i++) { await new Promise(r => setTimeout(r, 250)); left = alive(before); }
    const port = onPort();
    say(left.length === 0 && port.length === 0,
      "٤ خادمٌ يُشغَّل ويُقتل كما في الفحوص لا يبقى منه ولا من أبنائه شيءٌ حيّ",
      left.length || port.length
        ? `بقي ${[...new Set([...left.map(String), ...port])].join("، ")}`
        : `أُغلق ${before.length} (الخادمُ وأبناؤه)`);
    for (const p of [...left, ...port.map(Number)]) { try { process.kill(p, "SIGKILL"); } catch { /* */ } }   // لا يُترك ما كُشف
  }
}

console.log(fail ? "\nالنتيجة: عطب ✖" : "\nالنتيجة: نظيف ✔");
process.exit(fail);
