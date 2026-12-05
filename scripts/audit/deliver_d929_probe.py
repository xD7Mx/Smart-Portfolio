#!/usr/bin/env python3
"""كاشفُ تسليم D929–D933 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً، ولا يمسّ حساباً.

    docker exec sp_backend python /app/scripts/audit/deliver_d929_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ ‏D930 الشفرةُ المحمّلة: تاريخُ المحفظة يحمل صافيَ الربح وصافيَ الضخّ لكلّ لقطة
  ٢ ‏D931 · ‏D932 المجدوِل: لا رأيَ طيارٍ بعد الإغلاق، والتقليمُ كلَّ عشر دقائق
  ٣ ‏D932 بيئةُ الحاوية: ‏MALLOC_ARENA_MAX=2 — وذاكرةُ الخادم الآن (المتاحُ ونسبتُه، والمقيمُ لعملية الخادم)
  ٤ ‏D933 حدُّ الحسابات الأعلى خمسة، والحدُّ المقروء لا يتجاوزه
  ٥ الواجهةُ المنشورة: إصبعُ الغرفة للرسم، وترحيلُ ‏CVD، وتبويبا التحليل، ورقمُ الأداء
"""
import inspect
import os
import re
import sys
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


# ١ ‏D930
try:
    from app.api.v1.endpoints import portfolio as P
    src = inspect.getsource(P.get_portfolio_history)
    say('"net_profit"' in src and '"contributed"' in src and "r.portfolio_id in flows" in src,
        "١ ‏D930 تاريخُ المحفظة يحمل صافيَ الربح وصافيَ الضخّ لكلّ لقطة (بضخّ محفظتها)")
except Exception as e:                                           # noqa: BLE001
    say(False, "١ ‏D930 قراءةُ الشفرة", f"{type(e).__name__}: {str(e)[:100]}")

# ٢ المجدوِل
try:
    from app.scheduler import scheduler as S
    st = inspect.getsource(S.start_scheduler)
    say('id="autopilot_close"' not in st and 'id="mem_trim"' in st and hasattr(S, "job_mem_trim"),
        "٢ ‏D931 · ‏D932 لا رأيَ طيارٍ بعد الإغلاق، والتقليمُ كلَّ عشر دقائق")
except Exception as e:                                           # noqa: BLE001
    say(False, "٢ قراءةُ المجدوِل", f"{type(e).__name__}: {str(e)[:100]}")

# ٣ الذاكرة
arena = os.environ.get("MALLOC_ARENA_MAX")
mem = {}
try:
    for l in open("/proc/meminfo"):
        k, v = l.split(":", 1)
        mem[k] = int(v.split()[0]) // 1024
except OSError:
    pass
rss = "?"
try:
    rss = next((int(l.split()[1]) // 1024 for l in open("/proc/1/status") if l.startswith("VmRSS:")), "?")
except OSError:
    pass
tot, av = mem.get("MemTotal", 0), mem.get("MemAvailable", 0)
say(arena == "2", "٣ ‏D932 بيئةُ الحاوية ‏MALLOC_ARENA_MAX=2",
    f"المتاح {av} من {tot} م.ب ({round(av / tot * 100) if tot else '?'}٪) · المقيمُ لعملية الخادم {rss} م.ب")

# ٤ ‏D933
try:
    from app.core import users as U
    cfg = U.signup_config()
    say(U.HARD_MAX == 5 and 1 <= cfg["max_members"] <= 5, "٤ ‏D933 حدُّ الحسابات الأعلى خمسة",
        f"الأعلى {U.HARD_MAX} · المقروء {cfg['max_members']}")
except Exception as e:                                           # noqa: BLE001
    say(False, "٤ ‏D933 قراءةُ الحدّ", f"{type(e).__name__}: {str(e)[:100]}")

# ٥ الواجهةُ المنشورة
host = next((h for h in ("sp_nginx", "nginx") if get(f"http://{h}/api/v1/health")[0] == 200), None)
if not host:
    say(False, "٥ nginx يُصاب من داخل الخادم")
else:
    _, idx = get(f"http://{host}/")
    seen, todo = set(), [m.decode() for m in re.findall(rb'(/assets/[^"\']+\.(?:js|css))', idx)]
    need = {b"chart-own-touch": False, b"sp_chart_ind_d929": False, b"ai-tab-opportunities": False, b"perf-net": False}
    while todo and len(seen) < 500 and not all(need.values()):
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        _, js = get(f"http://{host}{a}", 30)
        for k in need:
            need[k] = need[k] or k in js
        for m in re.findall(rb'(?:/assets/|\./)([A-Za-z0-9_.\-]+\.(?:js|css))', js):
            n = "/assets/" + m.decode()
            if n not in seen:
                todo.append(n)
    say(all(need.values()), "٥ الواجهةُ المنشورة: إصبعُ الغرفة للرسم · ترحيلُ CVD · تبويبُ «الفرص» · رقمُ الأداء",
        f"{ {k.decode(): v for k, v in need.items()} } · أجزاء {len(seen)}")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
