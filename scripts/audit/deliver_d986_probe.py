#!/usr/bin/env python3
"""كاشفُ تسليم D986 · D987 على الخادم — قارئٌ فقط: يقرأ الواجهةَ المنشورة ولا يكتب شيئاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d986_probe.py

  ١ ‏D986: الواجهةُ المنشورة تحمل كبسولتي الجوال (‏troom-dock · ‏swh-pill · ‏pc-top-dock) والأسطوانةَ التي تتبع الإصبع (‏swh-view)
     — ولا تمريرَ أصليّاً قديماً (‏swh-track)
  ٢ ‏D987: بطاقةُ الميزانية حقيقتان (‏sq-bud-facts · «أقصى خسارةٍ اليوم» · مقياسُ السجلّ) — ولا سطرَ الحاشية القديم («بقاطعه»)
"""
import os
import re
import sys
import urllib.request

bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def get(u, t=10):
    return urllib.request.urlopen(u, timeout=t).read().decode("utf-8", "replace")


HAS = (("١ كبسولتا الجوال في التكبير", "troom-dock"), ("١ كبسولةُ الرمز بالشعار", "swh-pill"), ("١ شريطُ الأدوات في الكبسولة", "pc-top-dock"),
       ("١ الأسطوانةُ تتبع الإصبع", "swh-view"), ("٢ حقيقتا الميزانية", "sq-bud-facts"), ("٢ مقياسُ سجلّ صقر", "sq-bud-meter"),
       ("٢ «أقصى خسارةٍ اليوم»", "أقصى خسارةٍ اليوم"))
GONE = (("١ لا تمريرَ أصليّاً قديماً", "swh-track"), ("٢ لا سطرَ الحاشية القديم", "بقاطعه"))
base = html = None
for u in (*filter(None, [os.environ.get("SP_FRONT_URL")]), "http://sp_frontend:3000/", "http://frontend:3000/", "http://sp_nginx/"):
    try:
        html, base = get(u, 8), u.rstrip("/")
        break
    except Exception:                                              # noqa: BLE001
        continue
if not base:
    say(False, "الوصولُ إلى الواجهة من داخل الخادم")
else:
    todo, seen, text = re.findall(r'/assets/[\w\-.]+\.(?:js|css)', html), set(), ""
    while todo and len(seen) < 160:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        try:
            body = get(base + a)
        except Exception:                                          # noqa: BLE001
            continue
        text += body
        todo += ["/assets/" + x for x in re.findall(r'["\'/(]([\w\-.]+\.(?:js|css))["\')]', body) if not x.startswith("http")]
    for label, needle in HAS:
        say(needle in text, label, f"{len(seen)} ملفّاً")
    for label, needle in GONE:
        say(needle not in text, label)
print("\nالنتيجة:", "التسليمُ على الخادم سليم ✔" if not bad else f"✖ {bad} لم يُطابق")
sys.exit(1 if bad else 0)
