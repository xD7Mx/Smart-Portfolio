#!/usr/bin/env python3
"""حارسُ D1109 — الحاراتُ في اللجنة (‏scripts/audit/lanes.sh): أسرعُ، والفحوصُ نفسُها والحكمُ نفسُه.

قِيس 2026-12-23 (الجولة 294): 68 دقيقةً أكثرُها انتظارُ فحوص المتصفّح واحداً بعد واحد. فمع ‏SP_LANES=2 يجري بعضُها مع بعض — ويُختبر هنا على لجنةٍ
صغيرةٍ بدوالّ ‏run.sh نفسِها أنّ ذلك لا يُسقط فحصاً ولا يُخفي سقوطاً ولا يخلط مخرَجاً:
  ١ المخرَجُ بترتيب ‏run.sh ولو انتهى المتأخّرُ أوّلاً، وكلُّ فحصٍ جرى مرّةً واحدة
  ٢ السقوطُ سقوطٌ: يخرج 1، ويُسمّى سطرُه — ولا يُعاد الفحص
  ٣ فحصان على منفذٍ واحدٍ لا يلتقيان، وغيرُهما يلتقي (وإلا فلا فائدة)
  ٤ ما يقيس زمناً ضيّقاً يجري وحدَه بلا جار
  ٥ حارةٌ انقطعت ‏FAIL لا سكوت
  ٦ وبلا ‏SP_LANES لا تُستدعى الحاراتُ أصلاً، وكلُّ نداءٍ في ‏run.sh مرّةٌ واحدةٌ فلا يُحسب مخرَجُ فحصٍ لغيره
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

A = pathlib.Path(__file__).resolve().parent
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


run = (A / "run.sh").read_text(encoding="utf-8")
if not shutil.which("node"):
    print("… لم يُقَس (لا node في هذه البيئة)")
    sys.exit(0)

PY = 'import json, os, sys, time\nn, s, rc = {a}\nL = os.environ["LOGF"]\nopen(L, "a").write(json.dumps([n, "a", time.time()]) + "\\n")\ntime.sleep(s)\nopen(L, "a").write(json.dumps([n, "z", time.time()]) + "\\n")\nprint(("PASS" if rc == 0 else "FAIL"), n)\n{x}sys.exit(rc)\n'
JS = 'import fs from "fs"; const PORT = {port};\nconst L = process.env.LOGF, w = (k) => fs.appendFileSync(L, JSON.stringify(["{n}", k, Date.now() / 1000]) + "\\n");\nw("a"); setTimeout(() => {{ w("z"); console.log("{v} {n}"); process.exit({rc}); }}, {ms});\n'


def small(d, guards, extra=""):
    """لجنةٌ صغيرةٌ بدوالّ ‏run.sh نفسِها: ما قبل أوّل فحصٍ من الدوالّ، ثمّ هذه الفحوص، ثمّ حكمُها."""
    fns = "\n".join(re.search(rf"(?ms)^{f}\(\) \{{.*?^\}}", run).group(0) for f in ("_note", "_reap", "_foreign_vite", "_node"))
    vr = re.search(r"(?m)^_VITE_RE=.*$", run).group(0)
    s = d / "scripts" / "audit"
    s.mkdir(parents=True)
    (d / "frontend" / "node_modules" / ".vite").mkdir(parents=True)
    shutil.copy(A / "lanes.sh", s / "lanes.sh")
    call = []
    for g in guards:
        if g["f"].endswith(".py"):
            (s / g["f"]).write_text(PY.format(a=(g["f"], g["s"], g.get("rc", 0)), x=g.get("x", "")), encoding="utf-8")
            call.append(f'python3 scripts/audit/{g["f"]} || _note "$LINENO"')
        else:
            (s / g["f"]).write_text(JS.format(port=g["port"], n=g["f"], v="FAIL" if g.get("rc") else "PASS", rc=g.get("rc", 0), ms=int(g["s"] * 1000)), encoding="utf-8")
            call.append(f'_node scripts/audit/{g["f"]} || _note "$LINENO"')
    (s / "run.sh").write_text("\n".join(["set -u", "fail=0", '_FAILED_AT=""', "_SKIPPED=0", '_FOREIGN=""', vr, fns, '_build_front() { echo "PASS build"; }',
                                         'if [ "${SP_LANES:-0}" -ge 2 ]; then . scripts/audit/lanes.sh; fi', *call[:2], '_build_front || _note "$LINENO"', *call[2:], extra,
                                         'if [ -n "${_LD:-}" ]; then _lanes_end || _note "$LINENO"; fi', 'echo "سقط:$_FAILED_AT"', 'exit "$fail"']), encoding="utf-8")
    log = d / "log"
    log.write_text("")
    t = time.time()
    r = subprocess.run(["bash", "scripts/audit/run.sh"], cwd=d, capture_output=True, text=True, timeout=60, env={**os.environ, "SP_LANES": "2", "LOGF": str(log)})
    ev = [json.loads(x) for x in log.read_text().splitlines()]
    span = {n: (min(e[2] for e in ev if e[0] == n), max(e[2] for e in ev if e[0] == n)) for n in {e[0] for e in ev}}
    return r, ev, span, time.time() - t, (s / "run.sh").read_text(encoding="utf-8").splitlines()


meet = lambda sp, a, b: sp[a][0] < sp[b][1] - .02 and sp[b][0] < sp[a][1] - .02   # noqa: E731
with tempfile.TemporaryDirectory() as td:
    G = [{"f": "a.py", "s": .7}, {"f": "w1.mjs", "s": .9, "port": 5901}, {"f": "w2.mjs", "s": .5, "port": 5901}, {"f": "bad.mjs", "s": .1, "port": 5902, "rc": 1},
         {"f": "b.py", "s": .1}, {"f": "options_d747.mjs", "s": .4, "port": 5903}, {"f": "w3.mjs", "s": .6, "port": 5904}, {"f": "w4.mjs", "s": .6, "port": 5905}]
    r, ev, sp, took, lines = small(pathlib.Path(td) / "a", G)
    said = [x.split()[1] for x in r.stdout.splitlines() if x.startswith(("PASS ", "FAIL ")) and "D1109" not in x and "build" not in x]
    once = all(sum(e[0] == g["f"] and e[1] == "a" for e in ev) == 1 for g in G)
    check(said == [g["f"] for g in G] and once, "١ المخرَجُ بترتيب اللجنة وكلُّ فحصٍ جرى مرّةً واحدة", " ".join(said) + (r.stderr[-200:] if not said else ""))
    bad = next((i + 1 for i, x in enumerate(lines) if "bad.mjs" in x), 0)
    check(r.returncode == 1 and f"سقط: {bad}" in r.stdout and r.stdout.count("FAIL bad.mjs") == 1, "٢ السقوطُ يُسقط اللجنة ويُسمّى سطرُه ولا يُعاد", f"رمز {r.returncode} · سطر {bad}")
    others = [x for x in sp if x.endswith(".mjs") and x not in ("w1.mjs", "w2.mjs", "options_d747.mjs")]
    par = any(meet(sp, x, y) for x in ("w1.mjs", "w2.mjs", *others) for y in ("w1.mjs", "w2.mjs", *others) if x != y)
    check(not meet(sp, "w1.mjs", "w2.mjs") and par, "٣ فحصان على منفذٍ واحدٍ لا يلتقيان، وغيرُهما يجري معاً", f"{took:.1f} ث لما مجموعُه {sum(g['s'] for g in G):.1f}")
    check(not any(meet(sp, "options_d747.mjs", x) for x in sp if x != "options_d747.mjs") and sp["options_d747.mjs"][1] <= min(v[0] for k, v in sp.items() if k != "options_d747.mjs") + .02,
          "٤ وما يقيس زمناً ضيّقاً يجري قبلها وحدَه")
    check("PASS ‏D1109" in r.stdout and not list(pathlib.Path(td).glob("a/frontend/node_modules/.vite-lane*")), "٤ب ولا يبقى فحصٌ بلا مخرَجٍ ولا كاشٌ منسوخ")
    kill = [{"f": "a.py", "s": .1}, {"f": "k.py", "s": .3, "x": "import signal\nos.killpg(os.getpgid(0), signal.SIGKILL)\n"}, {"f": "late.py", "s": .1}, {"f": "w5.mjs", "s": 4, "port": 5906}]
    r, ev, sp, took, _ = small(pathlib.Path(td) / "k", kill)
    check(r.returncode == 1 and r.stdout.count("FAIL ‏D1109 انقطعت حارةُ الفحص") == 3 and "PASS a.py" in r.stdout and took < 20,
          "٥ وحارةٌ انقطعت تُسقط كلَّ فحصٍ لم يكتمل فيها — لا سكوتَ ولا انتظارَ بلا نهاية", f"رمز {r.returncode} في {took:.1f} ث")

calls = re.findall(r"(?m)^(?:python3|_node) scripts/audit/([A-Za-z0-9_]+\.(?:py|mjs))(.*?)\|\| _note", run)
twice = sorted({n for n, _ in calls if sum(m == n for m, _ in calls) > 1})
args = sorted(f"{n}{a.rstrip()}" for n, a in calls if a.strip())
gate = re.search(r"(?m)^if \[ \"\$\{SP_LANES:-0\}\" -ge 2 \] 2>/dev/null && command -v node >/dev/null 2>&1; then \. scripts/audit/lanes\.sh; fi$", run)
check(bool(gate) and not twice and len(calls) > 300 and "_lanes_end || _note" in run, "٦ وبلا ‏SP_LANES تبقى بالتسلسل، وكلُّ نداءٍ مرّةٌ واحدة",
      f"نداءات {len(calls)} · بمعاملاتٍ فتجري في موضعها: {args}" + (f" · مكرَّر {twice}" if twice else ""))
solo = re.search(r'(?m)^_SOLO="(.*)"$', (A / "lanes.sh").read_text(encoding="utf-8")).group(1).split()
vc = (A.parent.parent / "frontend" / "vite.config.ts").read_text(encoding="utf-8")
check({"options_d747.mjs", "ui_d683.mjs", "vite_stop_d890.mjs"} <= set(solo) and all((A / x).exists() for x in solo) and re.search(r'cacheDir: .*SP_VITE_CACHE \|\| "node_modules/\.vite"', vc),
      "٧ وما يقيس زمناً ضيّقاً أو يعدّ العمليّات مسمّى، ولكلّ حارةٍ كاشُها", " ".join(solo))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
