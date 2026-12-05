#!/usr/bin/env python3
"""كاشفُ تسليم D938 وبيّنةُ F-60 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً، ولا ينادي مصدراً خارجيّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d938_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ ‏D938 المحمَّل: اكتشافُ نقطة الإفصاحات لا يُطلق استثناءً (فلا ‎500‎ في صفحة الشركة حين لا يُصاب «تداول»)
  ٢ ‏D938 الواجهةُ المنشورة: عدّادُ الإشعارات على ‎--badge-neg‎
  ٣ بيّنةُ F-60 (للعلم لا للحكم): قيمُ نوع ‎shariastatus‎ في القاعدة، وتوزيعُ الشركات عليها، وكم شركةً يصنّفها «مقاصد» مختلطة،
    وآخرُ تحديثٍ لدرجات الشركات — هل يفشل تحديثُ الدرجات كلُّه لأنّ «مختلطة» ليست من قيم العمود؟
"""
import asyncio
import inspect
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


def info(label, det=""):
    print(f"• {label}" + (f" — {det}" if det else ""))


def get(u, t=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sp-probe"}), timeout=t) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120].encode()


# ١
try:
    from app.services import tadawul_disclosure as TD
    src = inspect.getsource(TD._endpoint)
    say("except Exception" in src and "D938" in src, "١ ‏D938 اكتشافُ نقطة الإفصاحات لا يُطلق استثناءً")
except Exception as e:                                           # noqa: BLE001
    say(False, "١ قراءةُ المحمَّل", f"{type(e).__name__}: {str(e)[:100]}")

# ٢
host = next((h for h in ("sp_nginx", "nginx") if get(f"http://{h}/api/v1/health")[0] == 200), None)
if not host:
    say(False, "٢ nginx يُصاب من داخل الخادم")
else:
    _, idx = get(f"http://{host}/")
    seen, todo, hit = set(), [m.decode() for m in re.findall(rb'(/assets/[^"\']+\.(?:js|css))', idx)], False
    while todo and len(seen) < 500 and not hit:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        _, js = get(f"http://{host}{a}", 30)
        hit = b"--badge-neg" in js
        for m in re.findall(rb'(?:/assets/|\./)([A-Za-z0-9_.\-]+\.(?:js|css))', js):
            n = "/assets/" + m.decode()
            if n not in seen:
                todo.append(n)
    say(hit, "٢ ‏D938 الواجهةُ المنشورة: عدّادُ الإشعارات على أحمرٍ مصمَت", f"أجزاء {len(seen)}")


# ٣ بيّنة F-60
async def _f60():
    from sqlalchemy import text
    from app.core.database import engine
    async with engine.connect() as c:
        vals = (await c.execute(text("select enum_range(null::shariastatus)::text"))).scalar()
        typ = (await c.execute(text("select data_type || '/' || udt_name from information_schema.columns "
                                    "where table_name='companies' and column_name='sharia_status'"))).scalar()
        dist = (await c.execute(text("select coalesce(sharia_status::text,'∅'), count(*) from companies group by 1 order by 2 desc"))).all()
        syms = [r[0] for r in (await c.execute(text("select symbol from companies"))).all()]
        last = (await c.execute(text("select max(updated_at) from companies"))).scalar()
    return vals, typ, dist, syms, last


try:
    vals, typ, dist, syms, last = asyncio.run(_f60())
    from app.services import maqasid
    mixed = sum(1 for s in syms if ((maqasid.rating(s) or {}).get("status") == "MIXED"))
    info("٣ F-60 قيمُ العمود", f"{vals} · النوع {typ}")
    info("٣ F-60 توزيعُ الشركات", " · ".join(f"{k} {n}" for k, n in dist))
    info("٣ F-60 مختلطةٌ عند «مقاصد»", f"{mixed} من {len(syms)} شركة · آخرُ تحديثٍ لصفوف الشركات {last}")
except Exception as e:                                           # noqa: BLE001
    info("٣ F-60 تعذّرت القراءة", f"{type(e).__name__}: {str(e)[:140]}")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
