#!/usr/bin/env python3
"""حارسُ D973 — ترقيةُ التبعيّات تسِم صورةَ الخادم باسمها هي، ولا تقلع حاويةٌ يوماً من صورةٍ غيرِ صورتها.

قِيس على الخادم 2026-12-08: ‏«docker compose config --images backend» طبع ‏«smart-portfolio-backend postgres:16-alpine» فأخذ ‏head -1
‏postgres:16-alpine — فوُسمت صورةُ الخادم باسم القاعدة، وأُعيدت حاويةُ الخادم بصورتها القديمة (لا ‏PyJWT) فلم تصحّ، وصار اسمُ القاعدة
يشير إلى صورة الخادم (إعادةُ إنشاء القاعدة يوماً كانت ستقلعها من صورةٍ غيرِ صورتها).

بـ‏docker مُحاكى (لا خادمَ ولا شبكة):
  ١ ‏retag: اسمٌ يشير إلى صورة حاويةٍ أخرى يعود إلى صورة حاويته، وما يطابق أو يشير إلى صورةٍ أحدث (الواجهةُ المحفوظة) لا يُمسّ
  ٢ الاسمُ المختار اسمُ صورة حاوية الخادم نفسِها — لا ما يطبعه ‏compose config — ويُرفض اسمٌ تحمله حاويةٌ أخرى
  ٣ بعد التبديل: إن لم تعمل الحاويةُ بالصورة الجديدة قيل ذلك ورجع، لا بوّابةُ صحّةٍ على صورةٍ أخرى

    python3 scripts/audit/deps_image_d973.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SH = ROOT / "scripts/ops/backend_deps.sh"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


DOCKER = r'''#!/usr/bin/env python3
import json, os, sys
S = os.environ["STATE"]; st = json.load(open(S)); a = sys.argv[1:]
def save(): json.dump(st, open(S, "w"))
def log(x): open(os.environ["LOG"], "a").write(x + "\n")
log(" ".join(a))
if a[:2] == ["compose", "config"]:
    print("smart-portfolio-backend\npostgres:16-alpine"); sys.exit(0)
if a[:1] == ["ps"]:
    print("\n".join(st["containers"])); sys.exit(0)
if a[:1] == ["inspect"]:
    f, c = a[2], a[3]; k = st["containers"].get(c)
    if not k: sys.exit(1)
    print(k["ref"] if "Config.Image" in f else k["id"]); sys.exit(0)
if a[:2] == ["image", "inspect"]:
    r = a[-1]; i = st["tags"].get(r)
    if not i: sys.exit(1)
    print(i); sys.exit(0)
if a[:1] == ["tag"]:
    src, dst = a[1], a[2]; st["tags"][dst] = st["tags"].get(src, src); save(); sys.exit(0)
sys.exit(0)
'''


def world(state):
    d = Path(tempfile.mkdtemp())
    (d / "docker").write_text(DOCKER); (d / "docker").chmod(0o755)
    (d / "st.json").write_text(json.dumps(state))
    env = dict(os.environ, PATH=f"{d}:{os.environ['PATH']}", STATE=str(d / "st.json"), LOG=str(d / "log"))
    return d, env


base = {"containers": {"sp_backend": {"ref": "smart-portfolio-backend", "id": "sha256:aaa"},
                       "sp_postgres": {"ref": "postgres:16-alpine", "id": "sha256:ppp"},
                       "sp_nginx": {"ref": "nginx:alpine", "id": "sha256:nnn"},
                       "sp_frontend": {"ref": "smart-portfolio-frontend", "id": "sha256:fff"}},
        "tags": {"smart-portfolio-backend": "sha256:aaa", "postgres:16-alpine": "sha256:aaa", "nginx:alpine": "sha256:nnn",
                 "smart-portfolio-frontend": "sha256:fff2"}}
d, env = world(base)
try:
    r = subprocess.run(["bash", str(SH), "retag"], env=env, capture_output=True, text=True, cwd=str(ROOT), timeout=60)
except subprocess.TimeoutExpired:
    r = subprocess.CompletedProcess([], 124, "", "‏retag لم يُعرف — مضى السكربتُ في ترقيةٍ كاملة")
st = json.loads((d / "st.json").read_text())
check(r.returncode == 0 and st["tags"]["postgres:16-alpine"] == "sha256:ppp" and st["tags"]["smart-portfolio-backend"] == "sha256:aaa"
      and st["tags"]["nginx:alpine"] == "sha256:nnn" and st["tags"]["smart-portfolio-frontend"] == "sha256:fff2" and "tag sha256:ppp postgres:16-alpine" in (d / "log").read_text()
      and "nginx:alpine" not in "".join(l for l in (d / "log").read_text().splitlines() if l.startswith("tag")),
      "١ ‏retag: اسمُ القاعدة المُزاح إلى صورة الخادم يعود إلى صورتها، وما يطابق أو يشير إلى صورةٍ أحدث (الواجهةُ المحفوظة) لا يُمسّ", (r.stdout + r.stderr).strip()[-200:])

src = SH.read_text(encoding="utf-8")
img_line = next((l for l in src.splitlines() if l.startswith("IMG=")), "")
check("compose config --images" not in img_line and "{{.Config.Image}}" in img_line and "تحمله $o أيضاً" in src,
      "٢ اسمُ الصورة اسمُ صورة حاوية الخادم نفسِها، ويُرفض اسمٌ تحمله حاويةٌ أخرى", img_line.strip())
i_sw, i_chk = src.find('swap_to "$NEXT"'), src.find('[ "$RUN_ID" = "$NEXT_ID" ] && health 120')
hb = src[src.index("health() {"):src.index("\n}", src.index("health() {"))]
check(0 < i_sw < i_chk and "retag\nCUR=" in src and "health 120" in src and "health 48" not in src and '= healthy ]' not in hb, "٣ بعد التبديل يُتحقَّق أنّ الحاويةَ تعمل بالصورة الجديدة، والبوّابةُ ردُّ الخادم نفسِه بمهلة عشر دقائق (‏D975)، والترقيةُ تبدأ بإصلاح الأسماء")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
