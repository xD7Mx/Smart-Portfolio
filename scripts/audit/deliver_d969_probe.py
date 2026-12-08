#!/usr/bin/env python3
"""كاشفُ تسليم D969 على الخادم — قارئٌ فقط: يقرأ دفترَ المخطّط ولا يكتب شيئاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d969_probe.py

  ١ القاعدةُ الأصليّة: دفترُ المخطّط موجود، ورقمُ إصداره، وخطواتُ آخر إقلاع — وما تخطّاه الإقلاعُ يُسمّى بخطئه (لا يُخفى)
  ٢ وكلُّ قاعدةِ حسابٍ نشِط لها دفترُها ورقمُ إصدارها
"""
import asyncio
import sys

sys.path.insert(0, "/app")
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


async def read(eng):
    from sqlalchemy import text
    async with eng.connect() as c:
        ver = (await c.execute(text("SELECT count(*) FROM schema_ledger WHERE first_ok_at IS NOT NULL"))).scalar()
        last = (await c.execute(text("SELECT max(last_run_at) FROM schema_ledger"))).scalar()
        skipped = (await c.execute(text(
            "SELECT left(statement, 70), left(last_error, 90) FROM schema_ledger "
            "WHERE last_ok = false AND last_run_at >= (SELECT max(last_run_at) FROM schema_ledger) - interval '10 minutes'"))).all()
    return ver, last, skipped


async def main():
    from sqlalchemy import text
    from app.core import database as D
    try:
        ver, last, skipped = await read(D.engine)
        say(ver and ver > 0, "١ دفترُ المخطّط في الأصليّة", f"الإصدار {ver} · آخرُ إقلاع {last} · متخطّاةٌ فيه {len(skipped)}")
        for s, e in skipped:
            print(f"    · {s} … ⇐ {e}")
    except Exception as e:                                        # noqa: BLE001
        say(False, "١ دفترُ المخطّط في الأصليّة", type(e).__name__)
    try:
        uids = await D.active_member_ids()
    except Exception:                                             # noqa: BLE001
        uids = []
    vs = {}
    for uid in uids:
        try:
            v, _, sk = await read(D.member_engine(uid))
            vs[uid] = (v, len(sk))
        except Exception as e:                                    # noqa: BLE001
            vs[uid] = (type(e).__name__, None)
    say(all(isinstance(v[0], int) and v[0] > 0 for v in vs.values()), "٢ قواعدُ الحسابات لها دفاترُها",
        f"{len(vs)} حساباً · " + (", ".join(f"{k}: إصدار {v[0]}" for k, v in vs.items()) or "لا حسابات"))
    await D.engine.dispose()


asyncio.run(main())
print("\nالنتيجة: " + ("✘ عطب" if bad else "✔ نظيف"))
sys.exit(1 if bad else 0)
