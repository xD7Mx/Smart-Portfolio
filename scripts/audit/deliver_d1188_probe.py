#!/usr/bin/env python3
"""كاشفُ تسليم D1188 على الخادم — قارئٌ فقط: لا يكتب شيئاً، ولا يستعمل توكناً، ولا يطبع رقماً من أرقام الحساب.

    docker exec sp_backend python /app/scripts/audit/deliver_d1188_probe.py      (مهمّةُ ‏ops: ‏probe)

الواجهةُ التي يسلّمها nginx فعلاً: أقسامُ «الرئيسي» الخمسةُ في الشفرة، ونمطُها في ملفّ الأنماط، والشبكةُ القديمةُ خرجت من صفحة المحفظة.
"""
import re
import sys
import urllib.request

bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def get(u, t=30):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sp-probe"}), timeout=t) as r:
            return r.status, r.read()
    except Exception as e:                                       # noqa: BLE001
        return getattr(e, "code", 0), b""


host = next((h for h in ("sp_nginx", "nginx") if get(f"http://{h}/api/v1/health")[0] == 200), None)
if not host:
    say(False, "nginx يُصاب من داخل الخادم")
else:
    _, idx = get(f"http://{host}/")
    seen, todo, css, js = set(), [m.decode() for m in re.findall(rb'(/assets/[^"\']+\.(?:js|css))', idx)], b"", {}
    while todo and len(seen) < 500:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        _, body = get(f"http://{host}{a}")
        if a.endswith(".css"):
            css += body
        else:
            js[a] = body
        for m in re.findall(rb'(?:/assets/|\./)([A-Za-z0-9_.\-]+\.(?:js|css))', body):
            n = "/assets/" + m.decode()
            if n not in seen:
                todo.append(n)
    marks = [b"dm-growth", b"dm-movers", b"dm-goals", b"dm-sectors", b"dm-perf-pick", b"dash-main"]
    lost = [k.decode() for k in marks if not any(k in b for b in js.values())]
    say(not lost, "الشفرةُ المنشورة تحمل أقسامَ «الرئيسي» الخمسة", f"أجزاء {len(js)}" + (f" · ينقص {lost}" if lost else ""))
    rules = [b".dm-hero", b".dm-months", b".dm-secs", b".dm-goal", b"dmGrow"]
    gone = [k.decode() for k in rules if k not in css]
    say(not gone, "وأنماطُها منشورةٌ معها", f"{len(css) // 1024} ك.ب" + (f" · ينقص {gone}" if gone else ""))
    page = next((b for b in js.values() if b"dash-main" in b), b"")
    say(bool(page) and b"react-grid-item" not in page, "وصفحةُ المحفظة بلا الشبكة القديمة")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
