#!/usr/bin/env python3
"""كاشفُ تسليم D937 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً.

    docker exec sp_backend python /app/scripts/audit/deliver_d937_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ المحمَّلُ في الخادم: scope_portfolio يُنهي معاملتَه فور تحديد المحفظة، ونقاطُ تحليل المحفظة تُنهيها قبل انتظار النموذج
  ٢ المجمّعُ الآن: ما يحجزه الخادمُ من اتّصالاتٍ في هذه اللحظة، وما هو «خاملٌ داخل معاملة» عند Postgres (عددٌ وحده)
"""
import asyncio
import inspect
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


try:
    from app.core import portfolio_context as PC, database as DBM
    from app.api.v1.endpoints import ai as AI
    sp = inspect.getsource(PC.scope_portfolio)
    eps = {n: inspect.getsource(getattr(AI, n)) for n in ("get_evaluation", "get_risk", "get_portfolio_insight", "get_stock_opinion")}
    ok = hasattr(DBM, "release") and "await release(db)" in sp and all("await release(db)" in v for v in eps.values())
    say(ok, "١ ‏D937 المحمَّل: المعاملةُ تُطوى بعد تحديد المحفظة وقبل انتظار النموذج", ", ".join(k for k, v in eps.items() if "await release(db)" in v))
except Exception as e:                                           # noqa: BLE001
    say(False, "١ قراءةُ المحمَّل", f"{type(e).__name__}: {str(e)[:100]}")


async def _pool():
    from sqlalchemy import text
    from app.core.database import engine
    async with engine.connect() as c:
        rows = (await c.execute(text("select state, count(*) from pg_stat_activity where datname like current_database() || '%' "
                                     "group by state"))).all()
    return {str(s): int(n) for s, n in rows}


try:
    st = asyncio.run(_pool())
    say(st.get("idle in transaction", 0) <= 2, "٢ المجمّعُ الآن: لا معاملاتٍ خاملةً محجوزة",
        " · ".join(f"{k} {v}" for k, v in sorted(st.items())))
except Exception as e:                                           # noqa: BLE001
    say(False, "٢ قراءةُ المجمّع", f"{type(e).__name__}: {str(e)[:100]}")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
