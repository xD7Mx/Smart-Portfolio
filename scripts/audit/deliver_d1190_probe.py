#!/usr/bin/env python3
"""كاشفُ تسليم D1189 · D1190 · D1191 على الخادم — قارئٌ فقط: لا يكتب شيئاً، ولا يطبع رقماً من أرقام الحساب.

    docker exec sp_backend python /app/scripts/audit/deliver_d1190_probe.py      (مهمّةُ ‏ops: ‏probe)

الواجهةُ التي يسلّمها nginx فعلاً: درجاتُ الداكن الطبيعية في ملفّ الأنماط، والمكوّنُ الواحد للتبويبات، وبطاقةُ
السيولة بالسعرين؛ ثمّ نقطةُ التوزيع في الخادم تحمل السعرَ العادل لشركات السوق التي لها قيمة (عددٌ لا أرقام).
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
    text = {k: v.decode("utf-8", "replace") for k, v in js.items()}
    marks = ["seg-thumb", "tabs-b", "liq-now", "السعر العادل", "السعر الحالي", "pg-h", "hold-price-chg"]
    lost = [k for k in marks if not any(k in b for b in text.values())]
    say(not lost, "الشفرةُ المنشورة تحمل المبدّلَ الواحد والترويسةَ وبطاقةَ السعرين", f"أجزاء {len(js)}" + (f" · ينقص {lost}" if lost else ""))
    c = css.decode("utf-8", "replace").replace(" ", "").lower()
    tones = ["#2ea85c", "#ec5d5e", "#d99a2b", "#5096e0"]
    gone = [k for k in tones + [".seg-thumb", ".hero", ".row-l", ".lm"] if k not in c]
    say(not gone, "وألوانُ الداكن الطبيعيةُ وأنماطُ الهويّة منشورة", f"{len(css) // 1024} ك.ب" + (f" · ينقص {gone}" if gone else ""))
    old = [k for k in ("--pos-ink:#34d399", "--neg-ink:#f87171", "--warn-ink:#fbbf24") if k in c]
    say(not old, "ولا درجةَ من الدرجات المشعّة القديمة", str(old) if old else "")

try:
    sys.path.insert(0, "/app")
    from app.services.market_screener import get_cached_screener
    rows = get_cached_screener() or []
    fv = [r for r in rows if isinstance(r.get("fair_value"), (int, float)) and r["fair_value"] > 0]
    say(len(rows) > 100 and len(fv) > 50, "ومخزنُ السوق الذي تقرأ منه بطاقةُ السيولة فيه القيمُ العادلة", f"{len(fv)} من {len(rows)} شركة")
    src = open("/app/app/api/v1/endpoints/allocation.py", encoding="utf-8").read()
    say('"fair_value": fair_by_symbol.get(' in src, "ونقطةُ التوزيع في الخادم تحمل السعرَ العادل")
    dated = [r for r in fv if r.get("stmt_asof")]
    say('"fair_basis"' in src and len(dated) > len(fv) * .8, "وتاريخَ قوائمه وثقتَه (D1202)",
        f"بتاريخ {len(dated)} من {len(fv)} · أقدمُ من تسعة أشهر {sum((r.get('stmt_age_days') or 0) > 270 for r in dated)} · بثقة {sum(bool(r.get('fair_value_conf')) for r in fv)}")
except Exception as e:                                           # noqa: BLE001
    say(False, "قراءةُ مخزن السوق", str(e)[:160])

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
