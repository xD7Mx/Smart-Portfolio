#!/usr/bin/env python3
"""كاشفُ تسليم D925–D928 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً، ولا يمسّ حساباً.

    docker exec sp_backend python /app/scripts/audit/deliver_d925_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ ‏D928 الشفرةُ المحمّلة: تسخينُ كاشات الذكاء 00:01 — الدقيقةُ الأولى من يوم الكاش (العمليةُ بتوقيت الرياض)
  ٢ ‏D927 الشفرةُ المحمّلة: «المستقبل» في تاريخ بداية المشروع بتقويم الرياض
  ٣ ‏D925 · ‏D927 الواجهةُ المنشورة: «اليوم» بتقويم الرياض، وسطرُ رفض المحافظ
"""
import inspect
import re
import sys
import time
import urllib.error
import urllib.request

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def get(u, t=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sp-probe"}), timeout=t) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120].encode()


print(f"    ساعةُ الحاوية: {time.strftime('%Z %z')} · ‏date.today() = {__import__('datetime').date.today()}")

# ١ ‏D926/D928 — التسخينُ 00:01 والعمليةُ بتوقيت الرياض (‏main.py يفرضه؛ هذا الكاشفُ عمليةٌ منفصلة فلا يُقاس بساعته)
try:
    from app.scheduler import scheduler as S
    src = inspect.getsource(S.start_scheduler)
    m = re.search(r"job_daily_portfolio_refresh,\s*CronTrigger\(hour=(\d+), minute=(\d+)\),\s*id=\"daily_portfolio_refresh\"", src)
    hm = (int(m.group(1)), int(m.group(2))) if m else None
    main_src = open("/app/main.py", encoding="utf-8").read() if __import__("os").path.exists("/app/main.py") else open("backend/main.py", encoding="utf-8").read()
    tz_riyadh = re.search(r'^os\.environ\["TZ"\]\s*=\s*"Asia/Riyadh"', main_src, re.M) is not None
    say(hm == (0, 1) and tz_riyadh, "١ ‏D928 التسخينُ اليوميُّ 00:01 — الدقيقةُ الأولى من يوم الكاش (العمليةُ بتوقيت الرياض)",
        f"الموعد {hm} · ‏main.py يفرض الرياض: {'نعم' if tz_riyadh else 'لا'}")
except Exception as e:                                           # noqa: BLE001
    say(False, "١ ‏D928 قراءةُ المجدوِل", f"{type(e).__name__}: {str(e)[:100]}")

# ٢ ‏D927
try:
    from app.services import project_start as PS
    body = inspect.getsource(PS.set_project_start)
    code = "\n".join(l.split("#", 1)[0] for l in body.splitlines())
    say("date.today()" not in code and "hours=3" in code, "٢ ‏D927 «المستقبل» في تاريخ بداية المشروع بتقويم الرياض")
except Exception as e:                                           # noqa: BLE001
    say(False, "٢ ‏D927 قراءةُ الشفرة", f"{type(e).__name__}: {str(e)[:100]}")

# ٣ الواجهةُ المنشورة
host = next((h for h in ("sp_nginx", "nginx") if get(f"http://{h}/api/v1/health")[0] == 200), None)
if not host:
    say(False, "٣ nginx يُصاب من داخل الخادم")
else:
    _, idx = get(f"http://{host}/")
    seen, todo = set(), [m.decode() for m in re.findall(rb'(/assets/[^"\']+\.js)', idx)]
    found = {"portfolio-error": False, "riyadh": False}
    while todo and len(seen) < 400 and not all(found.values()):
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        _, js = get(f"http://{host}{a}", 30)
        found["portfolio-error"] = found["portfolio-error"] or b"portfolio-error" in js
        # ‏riyadhToday بعد التصغير (جزءُ ‏DateInput): ‏const w=3*3600*1e3,g=(s=Date.now())=>new Date(s+w).toISOString().slice(0,10)
        found["riyadh"] = found["riyadh"] or re.search(rb"=3\*3600\*1e3,\w+=\(\w+=Date\.now\(\)\)=>new Date\(\w+\+\w+\)\.toISOString\(\)\.slice\(0,10\)", js) is not None
        for m in re.findall(rb'(?:/assets/|\./)([A-Za-z0-9_.\-]+\.js)', js):
            n = "/assets/" + m.decode()
            if n not in seen:
                todo.append(n)
    say(all(found.values()), "٣ ‏D925 · ‏D927 الواجهةُ المنشورة: «اليوم» بتقويم الرياض، وسطرُ رفض المحافظ", f"{found} · أجزاء {len(seen)}")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
