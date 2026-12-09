"""نسخُ محفظةٍ من المالك إلى حسابٍ آخر (D880).

المالك 2026-12-02: «يستفيد من التطبيق بشكلٍ منفصل، مع دعم النسخ الاحتياطي لو قرّرتُ أعطيه نسخةً من عندي بمزاجي».
فالمالكُ يختار محفظةً من محافظه وحساباً، فتُنسخ إلى قاعدة ذلك الحساب **محفظةً جديدة** — وأرقامُ المالك تُقرأ ولا تُمسّ
(الخطُّ الأحمرُ الأوّل): القراءةُ من الأصليّة بجلسةٍ لا تكتب، والكتابةُ في قاعدة الحساب وحدها، في معاملةٍ واحدة: تتمّ كلُّها
أو لا يبقى منها شيء.

  · ما يُنسخ: المراكزُ والمعاملاتُ والتوزيعاتُ والمنحُ والأقساطُ والنقدُ وسجلُّه واللقطاتُ اليوميّةُ والتوزيعُ المستهدفُ
    وخطّةُ السيولة والأهداف — بأعمدتها كما هي في القاعدة (ما أضافته الترحيلاتُ أيضاً، لا ما في النماذج وحدها).
  · ما لا يُنسخ: ملاحظاتُ المالك وتقاريرُه (ملفّاتٌ على خادمه) وقوائمُ متابعته — ولا ملاحظاتُه على الشركات.
  · الشركاتُ تُطابَق بالرمز: الموجودةُ في قاعدة الحساب تُستعمل، والغائبةُ تُنشأ بوصفها (بلا ملاحظات المالك).
  · المعرّفاتُ تُعاد كلُّها: المحفظةُ والشركاتُ والمعاملاتُ (توزيعٌ يشير إلى معاملته يشير إلى نسختها).
  · ‏D992 (المالك 2026-12-09: «طلبتُ نسخَ محفظةٍ إلى حسابٍ ولم يتمّ النقل — تجاهلني!»): قِيس على الخادم — النسخةُ وصلت كاملة (12 مركزاً
    و42 معاملة) لكنّها محفظةٌ ثانيةٌ غيرُ افتراضيّة، والحسابُ يفتح على افتراضيّته الفارغة فبدا كأنّ شيئاً لم يُنسخ. فالنسخةُ إلى حسابٍ
    افتراضيّتُه فارغة (بلا معاملةٍ ولا مركزٍ ولا حركةِ نقد) تصير هي الافتراضيّة؛ وما نُسخ قبل ذلك يُصحَّح عند الإقلاع بالقاعدة نفسِها
    (‏promote_copy_if_default_empty) — ولا يُحذف شيء، والفارغةُ تبقى محفظةً عاديّة.
"""
from __future__ import annotations

from loguru import logger
from sqlalchemy import text

# ترتيبُ الإدراج يتبع الروابط: المعاملاتُ قبل التوزيعات (‏dividends.transaction_id)
COPY_TABLES = ("holdings", "transactions", "dividends", "bonus_shares", "installments", "cash", "cash_ledger",
               "portfolio_snapshots", "allocation", "liquidity_plan", "goals")
NOT_COPIED = ("notes", "reports", "watchlist", "watchlist_groups")
# أعمدةٌ لا تُنقل كما هي: المعرّفُ يُولَّد، والروابطُ تُعاد
_REMAP = {"id", "portfolio_id", "company_id", "transaction_id"}


async def _columns(conn, table: str) -> list[str]:
    rows = (await conn.execute(text(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = :t "
        "ORDER BY ordinal_position"), {"t": table})).all()
    return [r[0] for r in rows]


async def _insert(conn, table: str, row: dict) -> int:
    cols = list(row)
    sql = f'INSERT INTO {table} ({", ".join(cols)}) VALUES ({", ".join(":" + c for c in cols)}) RETURNING id'
    return (await conn.execute(text(sql), row)).scalar()


async def _default_is_empty(conn) -> tuple[int | None, bool]:
    """الافتراضيّةُ الحاليّة وهل هي فارغة: لا معاملةَ ولا مركزَ قائماً ولا حركةَ نقدٍ فيها."""
    d = (await conn.execute(text("SELECT id FROM portfolio WHERE is_default ORDER BY id LIMIT 1"))).scalar()
    if d is None:
        return None, True
    busy = (await conn.execute(text(
        "SELECT EXISTS (SELECT 1 FROM transactions WHERE portfolio_id = :p) "
        "OR EXISTS (SELECT 1 FROM holdings WHERE portfolio_id = :p AND COALESCE(quantity, 0) > 0) "
        "OR EXISTS (SELECT 1 FROM cash_ledger WHERE portfolio_id = :p)"), {"p": d})).scalar()
    return d, not busy


async def _make_default(conn, pid: int) -> None:
    await conn.execute(text("UPDATE portfolio SET is_default = (id = :p) WHERE is_default OR id = :p"), {"p": pid})


async def promote_copy_if_default_empty(uid: int) -> int | None:
    """‏D992: حسابٌ افتراضيّتُه فارغةٌ وعنده محفظةٌ بمعاملات (نسخةُ المالك) — تصير تلك افتراضيّتَه فيفتح عليها. يُعاد بلا أثر."""
    from app.core.database import member_engine
    async with member_engine(uid).begin() as c:
        cur, empty = await _default_is_empty(c)
        if not empty:
            return None
        cand = (await c.execute(text(
            "SELECT p.id FROM portfolio p WHERE NOT COALESCE(p.is_default, false) AND NOT COALESCE(p.is_archived, false) "
            "AND EXISTS (SELECT 1 FROM transactions t WHERE t.portfolio_id = p.id) "
            "ORDER BY (SELECT count(*) FROM transactions t WHERE t.portfolio_id = p.id) DESC, p.id LIMIT 1"))).scalar()
        if cand is None:
            return None
        await _make_default(c, cand)
    logger.info(f"📋 الحساب {uid}: افتراضيّتُه ({cur}) فارغة — صارت المحفظةُ {cand} (نسخةُ المالك) افتراضيّتَه")
    return cand


async def copy_portfolio(src_pid: int, uid: int, name: str | None = None) -> dict:
    """ينسخ محفظةَ المالك ‎src_pid‎ إلى قاعدة الحساب ‎uid‎ محفظةً جديدة — ويعيد ما نُسخ بأعداده."""
    from app.core.database import engine, ensure_member_db, member_engine
    await ensure_member_db(uid)

    # ١ القراءةُ من الأصليّة — اتّصالٌ للقراءة وحدها، لا يلتزم بشيء
    async with engine.connect() as src:
        await src.execute(text("SET TRANSACTION READ ONLY"))
        p = (await src.execute(text("SELECT * FROM portfolio WHERE id = :i"), {"i": src_pid})).mappings().first()
        if not p:
            raise ValueError("لا محفظةَ بهذا الرقم عند المالك")
        data = {}
        for t in COPY_TABLES:
            data[t] = [dict(r) for r in (await src.execute(
                text(f"SELECT * FROM {t} WHERE portfolio_id = :i ORDER BY id"), {"i": src_pid})).mappings().all()]
        cids = sorted({r["company_id"] for rows in data.values() for r in rows if r.get("company_id")})
        companies = {r["id"]: dict(r) for r in (await src.execute(
            text("SELECT * FROM companies WHERE id = ANY(:ids)"), {"ids": cids})).mappings().all()} if cids else {}
        await src.rollback()

    # ٢ الكتابةُ في قاعدة الحساب — معاملةٌ واحدة: تتمّ كلُّها أو لا شيء
    counts: dict[str, int] = {}
    async with member_engine(uid).begin() as dst:
        await dst.execute(text("SELECT set_config('sp.audit_reason', 'نسخةٌ من المالك (D880)', true)"))
        tcols = {t: set(await _columns(dst, t)) for t in (*COPY_TABLES, "portfolio", "companies")}

        base = (name or "").strip()[:80] or str(p["name"])
        taken = {r[0] for r in (await dst.execute(text("SELECT name FROM portfolio"))).all()}
        nm, k = base, 2
        while nm in taken:
            nm, k = f"{base} ({k})", k + 1
        prow = {c: v for c, v in p.items() if c in tcols["portfolio"] and c not in ("id", "account_id", "is_default")}
        prow.update({"name": nm, "is_default": False})
        new_pid = await _insert(dst, "portfolio", prow)

        cmap: dict[int, int] = {}
        created = 0
        for old_id, c in companies.items():
            got = (await dst.execute(text("SELECT id FROM companies WHERE symbol = :s"), {"s": c["symbol"]})).scalar()
            if got:
                cmap[old_id] = got                                   # موجودةٌ عنده — تُستعمل كما هي
                continue
            crow = {k2: v for k2, v in c.items() if k2 in tcols["companies"] and k2 not in ("id", "notes")}
            cmap[old_id] = await _insert(dst, "companies", crow)     # غائبةٌ — تُنشأ بوصفها بلا ملاحظات المالك
            created += 1
        counts["companies_created"] = created
        tmap: dict[int, int] = {}
        for t in COPY_TABLES:
            n = 0
            for r in data[t]:
                row = {c: v for c, v in r.items() if c in tcols[t] and c not in _REMAP}
                row["portfolio_id"] = new_pid
                if "company_id" in r and "company_id" in tcols[t]:
                    row["company_id"] = cmap.get(r["company_id"]) if r["company_id"] else None
                if "transaction_id" in r and "transaction_id" in tcols[t]:
                    row["transaction_id"] = tmap.get(r["transaction_id"]) if r["transaction_id"] else None
                new_id = await _insert(dst, t, row)
                if t == "transactions":
                    tmap[r["id"]] = new_id
                n += 1
            counts[t] = n
        counts["companies"] = len(companies)
        # ‏D992: افتراضيّةُ الحساب فارغة ⇒ النسخةُ افتراضيّتُه، فيفتح الحسابُ عليها لا على محفظةٍ فارغة
        _, empty = await _default_is_empty(dst)
        if empty:
            await _make_default(dst, new_pid)
    logger.info(f"📋 نُسخت محفظةُ المالك {src_pid} («{p['name']}») إلى الحساب {uid} محفظةً جديدة {new_pid}: {counts}")
    return {"portfolio_id": new_pid, "name": nm, "counts": counts, "not_copied": list(NOT_COPIED), "became_default": empty}
