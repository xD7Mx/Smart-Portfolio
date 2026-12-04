#!/usr/bin/env python3
"""حارسُ D913 — التدقيق F-28: دورةُ النشر تُعيد الخادم ولا تُعيد تحميلَ ‏nginx، ولا يصل إليه إعدادُه الجديد.

  (أ) ‏nginx يحلّ اسمَ ‎backend‎ مرّةً عند تحميله، و‎`docker compose up -d --no-deps backend`‎ في ‏complete.sh يُعيد إنشاءَ الحاوية
      متى تغيّر إعدادُها فتأخذ عنواناً جديداً — فيردّ الموقعُ ‎502‎ حتى يُعاد تحميلُ ‏nginx يدوياً.
  (ب) ملفّا إعداده مربوطان ملفّاً ملفّاً (‏docker-compose.yml)، و‎`git checkout`‎ في التسوية يستبدل الملفَّ بعقدةٍ جديدة — قِيس:
      ملفٌّ فُتح قبل التسوية بقي على محتواه القديم بروابط 0 — فالحاويةُ تقرأ القديمَ أبداً حتى تُعاد، وإعادةُ التحميل لا تراه:
      كلُّ تغييرٍ في ‏docker/nginx*.conf منذ آخر إنشاءٍ للحاوية لا يُطبَّق (أوّلُه حدُّ الرفع في ‏D912).

مقطعُ «إعادةُ الخادم» من ‏complete.sh نفسِه يُشغَّل بـ‏docker مصطنعٍ ذي حال:
  ١ الإعدادُ كما تقرؤه الحاوية ⇒ إعادةُ تحميلٍ وحدها بعد إعادة الخادم — لا إعادةَ للحاوية ولا حاويةَ عابرة
  ٢ الإعدادُ تغيّر على القرص ⇒ يُختبر في حاويةٍ عابرةٍ بمرابط ‏nginx وشبكته (‎nginx -t‎) ثمّ تُعاد الحاويةُ فتقرأ الجديد ويُقال
  ٣ الجديدُ لا يجتاز ‎nginx -t‎ ⇒ لا إعادةَ للحاوية (القديمُ يبقى يعمل) ويُقال، وإعادةُ تحميلٍ تعيد حلَّ العنوان
  ٤ تعذّرُ إعادة التحميل يُقال (⚠) ولا يُوقف الدورة

    python3 scripts/audit/nginx_reload_d913.py
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


comp = (ROOT / "scripts/ops/complete.sh").read_text(encoding="utf-8")
m = re.search(r'(?s)say "٢ · إعادةُ الخادم"\n(.*?)\nsay "٢ب', comp)
seg = m.group(1) if m else ""

STUB = r'''#!/bin/sh
echo "$*" >> "$D913_LOG"
case "$1" in
  exec)
    if [ "$3" = "cat" ]; then
      if [ -f "$D913_STATE/restarted" ] || [ "$D913_SCEN" = same ]; then
        case "$4" in */default.conf) cat docker/nginx.conf ;; */sp-app.conf) cat docker/nginx-app.conf ;; esac
      else
        echo "old-config"
      fi
      exit 0
    fi
    [ "$3" = "nginx" ] && exit "${D913_EXEC_RC:-0}"
    exit 0 ;;
  inspect) echo "nginx:d913"; exit 0 ;;
  run) exit "${D913_RUN_RC:-0}" ;;
  restart) [ "$2" = "sp_nginx" ] && touch "$D913_STATE/restarted"; exit 0 ;;
  *) exit 0 ;;
esac
'''


def run(scen: str, run_rc: int = 0, exec_rc: int = 0):
    d = pathlib.Path(tempfile.mkdtemp(prefix="sp_d913_"))
    (d / "bin").mkdir()
    (d / "docker").mkdir()
    (d / "docker/nginx.conf").write_text("server { listen 80; }\n", encoding="utf-8")
    (d / "docker/nginx-app.conf").write_text("location / { }\n", encoding="utf-8")
    for name, body in (("docker", STUB), ("sleep", "#!/bin/sh\nexit 0\n")):
        f = d / "bin" / name
        f.write_text(body, encoding="utf-8")
        f.chmod(0o755)
    log = d / "calls.log"
    env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ.get('PATH', '')}", D913_LOG=str(log), D913_STATE=str(d),
               D913_SCEN=scen, D913_RUN_RC=str(run_rc), D913_EXEC_RC=str(exec_rc))
    pr = subprocess.run(["bash", "-c", 'set -u\nC=sp_backend\n' + seg + '\necho "بعد المقطع"\n'], cwd=str(d), env=env,
                        capture_output=True, text=True, timeout=30)
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return calls, pr.stdout


def at(calls, pat):
    return next((i for i, c in enumerate(calls) if re.search(pat, c)), -1)


# ١ لا تغيير
calls, out = run("same")
i_rs, i_rl = at(calls, r"^restart sp_backend$"), at(calls, r"^exec sp_nginx nginx -s reload$")
check(bool(seg) and 0 <= at(calls, r"^compose up -d --no-deps backend") < i_rs < i_rl and at(calls, r"^run ") < 0
      and at(calls, r"^restart sp_nginx") < 0 and "أُعيد تحميلُ nginx" in out,
      "١ الإعدادُ كما تقرؤه الحاوية ⇒ بعد إعادة الخادم إعادةُ تحميلٍ وحدها (يُعاد حلُّ العنوان) — لا إعادةَ للحاوية",
      " → ".join(calls[-4:]))
# ٢ تغيّر ويجتاز
calls, out = run("changed")
i_run = at(calls, r"^run --rm --network container:sp_nginx --volumes-from sp_nginx --entrypoint nginx nginx:d913 -t$")
i_rn = at(calls, r"^restart sp_nginx$")
check(0 <= at(calls, r"^restart sp_backend$") < i_run < i_rn and "أُعيد nginx بإعداده الجديد" in out,
      "٢ الإعدادُ تغيّر على القرص ⇒ ‎nginx -t‎ في حاويةٍ عابرةٍ بالمرابط والشبكة نفسِها ثمّ إعادةُ الحاوية فتقرأ الجديد",
      " → ".join(c.split(" --")[0] for c in calls[-6:]))
# ٣ تغيّر ولا يجتاز
calls, out = run("changed", run_rc=1)
check(at(calls, r"^run ") >= 0 and at(calls, r"^restart sp_nginx") < 0 and "لم يجتز" in out
      and at(calls, r"^exec sp_nginx nginx -s reload$") >= 0 and "بعد المقطع" in out,
      "٣ الجديدُ لا يجتاز ‎nginx -t‎ ⇒ لا إعادةَ للحاوية (القديمُ يعمل) ويُقال، وإعادةُ تحميلٍ تعيد حلَّ العنوان",
      out.strip().splitlines()[-3:].__str__())
# ٤ تعذّرُ إعادة التحميل
calls, out = run("same", exec_rc=1)
check("تعذّر إعادةُ تحميل nginx" in out and "بعد المقطع" in out,
      "٤ تعذّرُ إعادة التحميل يُقال (⚠) ولا يُوقف الدورة", out.strip().splitlines()[-2:].__str__())
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
