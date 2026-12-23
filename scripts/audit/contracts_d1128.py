#!/usr/bin/env python3
"""حارسُ D1128 — أرشيفُ العقود الحقيقيّة (المالك 2026-12-23: «اجعل لدينا اسعار عقود يومية حقيقية للشركات والصناديق … ارشيف نتائج قوية ثم
ارشيف عقود كول وبوت حقيقية حتى لاناخذ وقت كبير في البحث لاحقا»).

  ١ الحفظُ بلا فقد: ما دخل يعود كما هو — كولٌ بلا بوت، وعقدٌ بلا طلب، وسعرُ تنفيذٍ بالآلاف، وشهرٌ من صفٍّ واحد
  ٢ والمكرَّرُ يُرفض، والملفُّ الذي تغيّر بايتٌ فيه يُكتشف
  ٣ الأشهرُ متّصلةٌ من شباط 2019 بلا شهرٍ ناقص، وفيها الشركاتُ والصناديقُ الأساسيّة، والكولُ والبوتُ معاً، وحجمُها محدود
  ٤ القراءةُ تعيد الجهتين بالدولار لما طُلب وحدَه، وسعرُ العرض لا يقلّ عن سعر الطلب
  ٥ تحديثُ الخادم: يومٌ كاملٌ يُحفظ، واليومُ الناقصُ لا يُحفظ ولا يترك أثراً، وضمُّه إلى الشهر لا يكرّر ولا يُسقط ما قبله
  ٦ سكربتُ الخادم سليمٌ بأوضاعه، بقفلٍ ومهلةٍ وأولويّةٍ دنيا، والمهمّةُ تقبلها، ولا مفتاحَ فيها
  ٧ والمصدرُ ورخصتُه مكتوبان في الأرشيف وعند الملفّات
"""
import csv
import gzip
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "scripts/research/saqr_paths"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("contracts", BASE / "contracts.py")
K = importlib.util.module_from_spec(spec)
sys.modules["contracts"] = K
spec.loader.exec_module(K)
HOME = K.DIR


def make(n, seed, one_side=.15):
    g = np.random.default_rng(seed)
    s, d = g.integers(0, 7, n), 17900 + g.integers(0, 25, n)
    e, k, c = d + g.integers(1, 9, n) * 7, g.integers(1, 1400, n) * g.choice([50, 100, 250, 1000], n), g.integers(0, 2, n)
    b = np.maximum(0, g.integers(-300, 9000, n))
    r = np.c_[s, d, e, k, c, b, b + g.integers(0, 400, n)]
    r = r[np.unique(r[:, :5], axis=0, return_index=True)[1]]
    other = r[g.random(len(r)) > one_side].copy()
    other[:, 4] ^= 1
    r = np.r_[r, other]
    return r[np.unique(r[:, :5], axis=0, return_index=True)[1]]


names, bad = [f"S{i}" for i in range(7)], []
for i, r in enumerate((make(4000, 1), make(300, 2, .9), make(1, 3), np.array([[0, 18000, 18021, 512000, 1, 0, 5]]))):
    _, out = K.decode(K.encode(names, *r.T))
    if not np.array_equal(np.stack(out, 1), r[np.lexsort((r[:, 4], r[:, 3], r[:, 2], r[:, 1], r[:, 0]))]):
        bad.append(i)
check(not bad, "١ الحفظُ بلا فقد: كلُّ سعرٍ يعود كما دخل بالسنت", str(bad) if bad else "أربعُ حالات")

r, caught = make(500, 5), []
try:
    K.encode(names, *np.r_[r, r[:1]].T)
except ValueError:
    caught.append("المكرَّر")
raw = bytearray(K.encode(names, *r.T))
h, p = K.head(bytes(raw))
h["rows"] += 1
j = json.dumps(h, ensure_ascii=False).encode()
for x in (K.MAGIC + len(j).to_bytes(4, "big") + j + bytes(raw[p:]), bytes(raw[:-9]) + bytes([raw[-9] ^ 255]) + bytes(raw[-8:]), b"x" * 40):
    try:
        K.decode(x)
    except Exception:                                                # noqa: BLE001
        caught.append("تالف")
check(len(caught) == 4, "٢ المكرَّرُ يُرفض والملفُّ المتغيّرُ يُكتشف", " · ".join(caught))

F = K.files()
H = []
for f in F:
    with open(Path(HOME) / f, "rb") as g:
        H.append(K.head(g.read())[0])
months = [f[:7] for f in F]
want = []
y, m = 2019, 2
while months and f"{y}-{m:02d}" <= months[-1]:
    want.append(f"{y}-{m:02d}")
    y, m = y + m // 12, m % 12 + 1
have, last = set().union(*(set(h["syms"]) for h in H)) if H else set(), set(H[-1]["syms"]) if H else set()
need = {"SPY", "DIA", "XLF", "XLE", "XLK", "XLU", "AAPL", "MSFT", "NVDA", "AMD", "AMZN", "TSLA", "META", "QCOM", "MU", "BAC", "F", "INTC"}
rows, calls = sum(h["rows"] for h in H), sum(h["calls"] for h in H)
mb = sum((Path(HOME) / f).stat().st_size for f in F) / 1e6
check(months == want and len(months) >= 95 and need <= last and len(have) >= 250 and rows > 2e7 and .4 < calls / max(rows, 1) < .6 and mb < 95,
      "٣ الأشهرُ متّصلةٌ منذ شباط 2019، بالشركات والصناديق الأساسيّة وبالجهتين", f"{len(months)} شهراً · {len(have)} اسماً · {rows / 1e6:.0f} مليون سعر · {mb:.0f} م.ب · ناقصٌ {sorted(need - last)}")

q = K.load(["AMD", "SPY"], "2022-03-10", "2022-04-20") if "2022-03.spoc" in F and "2022-04.spoc" in F else None
if q:
    d = q["d"]
    per = {(x, bool(c)) for x, c in zip(q["s"], q["c"])}
    check(q["syms"] == ["AMD", "SPY"] and len(per) == 4 and d.min() >= K.num("2022-03-10") and d.max() <= K.num("2022-04-20") and (q["a"] >= q["b"]).mean() > .999
          and 300 < np.median(q["k"][q["s"] == 1]) < 550 and 60 < np.median(q["k"][q["s"] == 0]) < 160 and (q["e"] >= d).all(),
          "٤ القراءةُ تعيد الجهتين بالدولار لما طُلب وحدَه", f"{len(d)} سعراً")
else:
    check(False, "٤ القراءةُ تعيد الجهتين بالدولار لما طُلب وحدَه", "الشهرُ غائب")

with tempfile.TemporaryDirectory() as tmp:
    arch, out = Path(tmp) / "a", Path(tmp) / "d"
    K.DIR = str(arch)
    base = make(3000, 9)
    base = base[base[:, 1] <= 17920]
    K.write_month("2019-01", None, [np.array(names)[base[:, 0]]] + list(base[:, 1:].T))
    first = K.load()
    day = int(base[:, 1].max()) + 1
    full = [(n, day, day + 14, 5000 + 100 * i, c, 90 + i, 110 + i) for n in names for i in range(4) for c in (0, 1)]
    seen = {"full": full, "part": [x for x in full if x[0] in names[:3]]}
    state = {"m": "part"}
    K.have_day = lambda x: x == K.iso(day)
    K.day_rows = lambda x, syms, **k: seen[state["m"]]
    K.today = lambda: K.iso(day + 1)
    import contextlib
    import io
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        K.fetch(str(out))
        half = sorted(x.name for x in out.iterdir())
        state["m"] = "full"
        K.fetch(str(out))
        K.fetch(str(out))
    kept = sorted(x.name for x in out.iterdir())
    with gzip.open(out / (K.iso(day) + ".csv.gz"), "rt") as g:
        lines = list(csv.reader(g))
    with contextlib.redirect_stdout(log):
        K.merge(str(out))
        K.merge(str(out))
    after = K.load()
    z = after["d"] == day
    same = all(np.array_equal(after[x][~z], first[x]) for x in "sdekcba")
    check(half == [] and kept == [K.iso(day) + ".csv.gz"] and len(lines) == len(full) and z.sum() == len(full) and same,
          "٥ اليومُ الكاملُ يُحفظ ويُضمّ مرّةً واحدة، والناقصُ لا يُحفظ", f"ناقص ⇐ {half} · كامل ⇐ {kept} · بعد الضمّ {int(z.sum())} من {len(full)}")
    K.DIR = HOME

sh = (ROOT / "scripts/ops/contracts_archive.sh").read_text(encoding="utf-8")
yml = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
ok = subprocess.run(["bash", "-n", str(ROOT / "scripts/ops/contracts_archive.sh")], capture_output=True).returncode == 0
with tempfile.TemporaryDirectory() as tmp:
    fake = Path(tmp) / "bin"
    fake.mkdir()
    (fake / "crontab").write_text(f'#!/bin/bash\nif [ "$1" = -l ]; then cat {tmp}/cron 2>/dev/null; else cat > {tmp}/cron.n; mv {tmp}/cron.n {tmp}/cron; fi\n')
    (fake / "crontab").chmod(0o755)
    (Path(tmp) / "cron").write_text("1 2 * * * other\n")
    env = {"HOME": tmp, "PATH": f"{fake}:/usr/bin:/bin", "SP_REPO": str(ROOT)}
    go = lambda a: subprocess.run(["bash", str(ROOT / "scripts/ops/contracts_archive.sh"), a], env=env, capture_output=True, text=True, timeout=60)
    go("setup")
    go("setup")
    two = (Path(tmp) / "cron").read_text()
    lst = go("list").returncode
    go("remove")
    none = (Path(tmp) / "cron").read_text()
    wrong = go("xx").returncode
line = [x for x in two.splitlines() if "contracts_archive.sh run" in x]
hh = int(line[0].split()[1]) if line else 0
check(ok and len(line) == 1 and "1 2 * * * other" in two and none.strip() == "1 2 * * * other" and lst == 0 and wrong == 2 and 6 <= hh <= 12
      and all(x in sh for x in ("flock -n", "timeout", "nice -n")) and re.search(r"contracts-setup\|contracts-remove\|contracts-now\|contracts-list\)", yml)
      and "scripts/ops/contracts_archive.sh" in yml and not re.search(r"(?i)token|secret|passw|api_?key", sh),
      "٦ سكربتُ الخادم: سطرٌ واحدٌ في الجدول خارجَ أوقات العمل، يُزال وحدَه، والمهمّةُ تقبله", f"الساعة {hh} UTC")

# ٦ب ‏D1134: التحديثُ الفوريُّ يعيش بعد المهمّة التي بدأته — مُشغِّلُ GitHub يقتل كلَّ عمليّةٍ تحمل علامتَه
with tempfile.TemporaryDirectory() as tmp:
    fake = Path(tmp) / "repo/scripts/ops/contracts_archive.sh"
    fake.parent.mkdir(parents=True)
    fake.write_text('echo "$1 [${RUNNER_TRACKING_ID:-}]" > "$HOME/ran.tmp" && mv "$HOME/ran.tmp" "$HOME/ran"\n', encoding="utf-8")
    subprocess.run(["bash", str(ROOT / "scripts/ops/contracts_archive.sh"), "now"], capture_output=True, timeout=30,
                   env={**os.environ, "HOME": tmp, "SP_REPO": str(Path(tmp) / "repo"), "RUNNER_TRACKING_ID": "github_x"})
    for _ in range(100):
        if (Path(tmp) / "ran").exists():
            break
        time.sleep(.05)
    ran = (Path(tmp) / "ran").read_text().strip() if (Path(tmp) / "ran").exists() else "لم يعمل"
check(ran == "run []", "٦ب والتحديثُ الفوريُّ لا يحمل علامةَ المهمّة التي بدأته، فلا يُقتل معها", ran)

doc = (ROOT / "docs/SAQR_ARCHIVE.md").read_text(encoding="utf-8")
note = BASE / "contracts/README.md"
note = note.read_text(encoding="utf-8") if note.exists() else ""
check(all("post-no-preference/options" in x and "CC BY-SA 4.0" in x for x in (doc, note)) and "contracts.py" in doc, "٧ المصدرُ ورخصتُه مكتوبان في الأرشيف وعند الملفّات")
sys.exit(fail)
