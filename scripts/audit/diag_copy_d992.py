#!/usr/bin/env python3
"""تشخيصُ D992 على الخادم — قارئٌ فقط: هل وصلت نسخةُ المحفظة إلى الحساب؟ (المالك 2026-12-09: «طلبتُ نسخَ محفظةٍ بضغط الزرّ إلى حسابٍ معيّن
ولم يتمّ النقل — تجاهلني!»)

    docker exec sp_backend python /app/scripts/audit/diag_copy_d992.py

لكلّ حسابٍ عضو: هل قاعدتُه موجودة، ومحافظُه (رقمٌ · افتراضيّة · مؤرشفة · في المجموع · المراكز · المعاملات)، وما قيّده سجلُّ تدقيق المعاملات
بسبب «نسخةٌ من المالك (D880)» (العدد وأوّلُه وآخرُه). لا يطبع اسمَ حسابٍ ولا اسمَ محفظةٍ ولا رقماً مالياً — أرقامٌ تعريفيّةٌ وأعدادٌ فقط.
"""
import asyncio
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sqlalchemy import text                                            # noqa: E402


async def main():
    from app.core.database import engine, member_db_name, member_engine
    async with engine.connect() as c:
        await c.execute(text("SET TRANSACTION READ ONLY"))
        users = (await c.execute(text("SELECT id, role, is_active FROM users ORDER BY id"))).mappings().all()
        dbs = {r[0] for r in (await c.execute(text("SELECT datname FROM pg_database"))).all()}
        own = (await c.execute(text("SELECT count(*) FROM portfolio"))).scalar()
        await c.rollback()
    print(f"المالك: {own} محفظة · الحسابات: {sum(1 for u in users if u['role'] != 'owner')}")
    for u in users:
        if u["role"] == "owner":
            continue
        uid = u["id"]
        name = member_db_name(uid)
        if name not in dbs:
            print(f"· الحساب {uid} ({'نشِط' if u['is_active'] else 'موقوف'}): لا قاعدةَ له بعد")
            continue
        async with member_engine(uid).connect() as m:
            await m.execute(text("SET TRANSACTION READ ONLY"))
            cols = {r[0] for r in (await m.execute(text(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'portfolio'"))).all()}
            inc = "include_in_aggregate" if "include_in_aggregate" in cols else "NULL"
            arc = "is_archived" if "is_archived" in cols else "NULL"
            ps = (await m.execute(text(
                f"SELECT p.id, p.is_default, {arc} AS arc, {inc} AS inc, "
                "(SELECT count(*) FROM holdings h WHERE h.portfolio_id = p.id AND COALESCE(h.quantity, 0) > 0) AS hold, "
                "(SELECT count(*) FROM transactions t WHERE t.portfolio_id = p.id) AS tx "
                "FROM portfolio p ORDER BY p.id"))).mappings().all()
            aud = (await m.execute(text(
                "SELECT count(*) AS n, min(at) AS a, max(at) AS b FROM transaction_audit WHERE reason LIKE '%D880%'"))).mappings().first() \
                if "transaction_audit" in {r[0] for r in (await m.execute(text(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"))).all()} else None
            await m.rollback()
        print(f"· الحساب {uid} ({'نشِط' if u['is_active'] else 'موقوف'}): {len(ps)} محفظة")
        for p in ps:
            print(f"    محفظة {p['id']}: {'افتراضيّة' if p['is_default'] else 'غيرُ افتراضيّة'}"
                  f"{' · مؤرشفة' if p['arc'] else ''}{' · خارج المجموع' if p['inc'] is False else ''} · المراكز {p['hold']} · المعاملات {p['tx']}")
        if aud is not None:
            print(f"    سجلُّ التدقيق «نسخةٌ من المالك»: {aud['n']} معاملة" + (f" · من {aud['a']:%Y-%m-%d %H:%M} إلى {aud['b']:%Y-%m-%d %H:%M} (UTC)" if aud['n'] else ""))


asyncio.run(main())
