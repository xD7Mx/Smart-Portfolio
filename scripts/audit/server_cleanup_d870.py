#!/usr/bin/env python3
"""حارسُ D870 — تنظيفُ الخادم بإذن المالك لا يمسّ التطبيقَ الرئيسيّ، ولا يقول «حُذف» عمّا لا وجودَ له.

المالك 2026-12-02: «توجد نسخةٌ برقم 2 للمحفظة الذكية بإمكانك حذفُها، واحذف أيَّ مشروعٍ غيرَ محفظتنا الرئيسية».
وقِيس على الخادم: مهمّةُ ‏remove_extras طبعت «حُذفت الحاوية: sp2_…» لأربعِ حاوياتٍ لم تكن موجودة — ‏docker rm -f ينجح ولو غابت.

  ١ ‏remove_extras يسأل عن وجود الحاوية قبل أن يقول «حُذفت»، ويقول «غيرُ موجودة» إن غابت.
  ٢ تقريرُ الذاكرة (‏memory) يسمّي ما في القرص قبل أيّ حذف: مجلّداتُ المستخدم وأحجامُها، وصورُ دوكر، ووحداتُ التخزين ومن يستعملها.
  ٣ ‏remove_folder يحذف مجلّداً واحداً باسمه تحت مجلّد المستخدم بعد نسخةٍ احتياطيّةٍ منه — ويرفض: التطبيقَ الرئيسيّ ومشغّلَ المهامّ ومجلّدَ
    الاحتياط بأسمائها، والرابطَ الرمزيَّ إليها، والمساراتِ والأسماءَ المخفيّة والفارغةَ وما فيه رموزُ صدفة؛ وإن تعذّرت النسخةُ لم يُحذف شيء.
    (يُشغَّل المقطعُ نفسُه من ملفّ سير العمل في مجلّدٍ مؤقّتٍ يمثّل مجلّدَ المستخدم.)

    python3 scripts/audit/server_cleanup_d870.py
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
wf = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


rx = wf[wf.index("            remove_extras)"):]
rx = rx[:rx.index("\n            ", rx.index("for c in sp2_frontend"))]
check('if docker inspect "$c" >/dev/null 2>&1; then docker rm -f "$c"' in wf and "غيرُ موجودةٍ أصلاً" in wf,
      "١ التقريرُ يسأل عن وجود الحاوية قبل أن يقول «حُذفت»")
mem = wf[wf.index("            memory)"):wf.index("            health)")]
check('du -sh "$HOME"/* "$HOME"/.[!.]*' in mem and "docker images -a" in mem and "docker volume ls -q" in mem
      and "rm " not in mem and "prune" not in mem,
      "٢ تقريرُ الذاكرة يسمّي المجلّداتِ والصورَ ووحداتِ التخزين — قراءةٌ فقط بلا حذف")

blk = wf[wf.index("            remove_folder)\n") + len("            remove_folder)\n"):]
blk = blk[:blk.index('echo "— بعد:"; df -h / | tail -1 ;;')] + 'echo "— بعد:"'
body = "\n".join(l[14:] if l.startswith(" " * 14) else l for l in blk.splitlines()).replace("sudo -n ", "")
results = {}
for name in ("old-proj", "Smart-Portfolio", "actions-runner", "removed-backups", "link-to-main", "", "a/b", ".ssh", "missing", "x;rm", "bad-tar"):
    with tempfile.TemporaryDirectory() as h:
        H = pathlib.Path(h)
        for d in ("Smart-Portfolio", "actions-runner", "removed-backups", "old-proj", ".ssh", "bad-tar"):
            (H / d).mkdir()
            (H / d / "f.txt").write_text(d)
        (H / "link-to-main").symlink_to(H / "Smart-Portfolio")
        stub = H / "stub"; stub.mkdir()
        (stub / "tar").write_text('#!/bin/sh\nfor a in "$@"; do [ "$a" = "bad-tar" ] && exit 1; done\nexec /bin/tar "$@"\n')
        (stub / "tar").chmod(0o755)
        r = subprocess.run(["bash", "-c", "set -u\n" + body], env={"HOME": h, "P": name, "PATH": f"{stub}:/usr/bin:/bin"},
                           capture_output=True, text=True)
        bks = list((H / "removed-backups").rglob("*.tgz"))
        results[name] = (r.returncode, (H / name).exists() if name and "/" not in name and ";" not in name else None, len(bks),
                         (H / "Smart-Portfolio/f.txt").exists())
ok_rm = results["old-proj"][0] == 0 and results["old-proj"][1] is False and results["old-proj"][2] == 1
refused = all(results[n][0] != 0 and results[n][3] for n in ("Smart-Portfolio", "actions-runner", "removed-backups", "link-to-main", "", "a/b",
                                                               ".ssh", "missing", "x;rm"))
kept = all(results[n][1] is not False for n in ("Smart-Portfolio", "actions-runner", "removed-backups", "link-to-main", ".ssh"))
check(ok_rm and refused and kept, "٣ يُحذف المجلّدُ الغريبُ بعد نسخته، ويُرفض الرئيسيُّ والمشغّلُ والاحتياطُ والرابطُ إليها والمخفيُّ والمسارُ ورموزُ الصدفة",
      " · ".join(f"{k or '∅'}:{v[0]}" for k, v in results.items()))
check(results["bad-tar"][0] != 0 and results["bad-tar"][1] is True,
      "٣ب وإن تعذّرت النسخةُ الاحتياطيّة لم يُحذف شيء")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
