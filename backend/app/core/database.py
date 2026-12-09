"""
Database engine, session factory, and initialization.
Single Source of Truth for all DB access.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from typing import AsyncGenerator
from loguru import logger

from app.core.config import settings


# Convert sync URL to async
DATABASE_URL = settings.DATABASE_URL.replace(
    "postgresql://", "postgresql+asyncpg://"
)

engine = create_async_engine(
    DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)

# ══ ‏D879 قاعدةٌ لكلّ حساب — داخلَ خادم Postgres نفسِه ══
# المالك 2026-12-02: «يستفيد من التطبيق بشكلٍ منفصل» و«أخشى أن نرفع الذاكرة». فالحسابُ الآخر لا يأخذ نسخةً من التطبيق
# بل قاعدةً باسمه (‏<القاعدة>_u<رقمه>) في الخادم نفسِه: محافظُه ومعاملاتُه ونقدُه وأهدافُه فيها وحدها.
# والتوجيهُ في جلسة SQLAlchemy نفسِها (‏get_bind) لا في كلّ استعلام: كلُّ جلسةٍ — من get_db أو AsyncSessionLocal في أيّ
# خدمة — تكتب وتقرأ قاعدةَ صاحب الطلب. فما فات مراجعتَه يرى الحسابَ الآخر «فارغاً» ولا يرى بياناتِ المالك أبداً،
# ولا يكتب فيها. والمهامُّ الخلفيّة والمالكُ بلا توجيه ⇒ القاعدةُ الأصليّة كما كانت حرفاً.
# والمشتركُ وحده إلى الأصليّة دائماً: الحساباتُ نفسُها، وأخبارُ السوق وأحداثُه، وعدّادُ حصص المزوّدين.
from contextvars import ContextVar as _CV
from sqlalchemy import text as _text0
from sqlalchemy.orm import Session as _SyncSession

SHARED_TABLES = frozenset({"users", "market_news", "market_events", "api_usage", "scheduler_jobs"})
MEMBER_POOL = {"pool_size": 1, "max_overflow": 3, "pool_timeout": 20, "pool_recycle": 1800}   # خفيفٌ: لا يحجز ذاكرةً لحسابٍ ساكن
_db_route: _CV[int | None] = _CV("sp_db_route", default=None)
_member_engines: dict = {}
_member_last: dict = {}          # ‏D880: آخرُ استعمالٍ لقاعدة كلّ حساب — يُغلق ما خمل منها (‏dispose_idle_members)


def member_db_name(uid: int) -> str:
    return f"{engine.url.database}_u{int(uid)}"


def member_engine(uid: int):
    import time as _time
    uid = int(uid)
    _member_last[uid] = _time.monotonic()
    eng = _member_engines.get(uid)
    if eng is None:
        eng = create_async_engine(engine.url.set(database=member_db_name(uid)), echo=settings.DEBUG,
                                  pool_pre_ping=True, **MEMBER_POOL)
        _member_engines[uid] = eng
    return eng


def set_db_route(uid: int | None) -> None:
    """يُضبط في require_auth لكلّ طلب: رقمُ الحساب العضو، أو None للمالك (القاعدةُ الأصليّة)."""
    _db_route.set(int(uid) if uid else None)


def db_route() -> int | None:
    return _db_route.get()


def _table_of(mapper) -> str | None:
    try:
        return mapper.local_table.name
    except Exception:
        return None


class RoutingSession(_SyncSession):
    def get_bind(self, mapper=None, clause=None, **kw):
        uid = _db_route.get()
        if uid is None:
            return engine.sync_engine
        if mapper is not None:
            from sqlalchemy import inspect as _insp
            try:
                m = _insp(mapper)
            except Exception:
                m = None
            if m is not None and _table_of(m) in SHARED_TABLES:
                return engine.sync_engine
        return member_engine(uid).sync_engine


AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    sync_session_class=RoutingSession,
    expire_on_commit=False,
)

# جلسةٌ على الأصليّة دائماً — للحسابات (‏users) وما يجب ألّا يتبع صاحبَ الطلب
MainSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def release(session: AsyncSession) -> None:
    """‏D937: يُنهي معاملةَ القراءة فيعود اتّصالُها إلى المجمّع — قبل انتظار مصدرٍ خارجيّ (ياهو · تداول · نموذج الذكاء).

    كلُّ طلبٍ محميٍّ يسأل القاعدةَ عن المحفظة النشطة (‏scope_portfolio) فتبدأ معاملةٌ تحجز اتّصالاً، وFastAPI ‏≥0.118 يُغلق جلسةَ
    ‏get_db **بعد** إرسال الردّ (‏F-27) — فكان الاتّصالُ محجوزاً طولَ الطلب ومنه انتظارُ المصادر: أربعون طلباً بطيئاً حجزت الثلاثين كلَّها
    (قِيس)، ومجمّعُ العضو أربعة. والجلسةُ تبدأ معاملةً جديدةً تلقائيّاً متى سُئلت بعدها؛ و‏expire_on_commit=False فلا يُفقد ما قُرئ."""
    try:
        if session.in_transaction():
            await session.commit()
    except Exception:                                             # noqa: BLE001 — معاملةٌ فاشلةٌ تُطوى ولا تُسقط الطلب
        try:
            await session.rollback()
        except Exception:                                         # noqa: BLE001 — والطيُّ نفسُه لا يُسقط الطلبَ أبداً (قِيس: جلسةٌ بديلةٌ بلا rollback في حارس D934)
            pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: provides an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db(eng=None) -> None:
    """Create all tables on startup.

    ‏D879: الأصليّةُ أوّلاً (ومنها حسابُ المالك)، ثمّ قاعدةُ كلّ حسابٍ نشِط بالبنية والترحيلات نفسِها — فيبقى مخطّطُها
    مطابقاً بعد كلّ نشر. وقاعدةُ العضو لا يُنشأ فيها جدولُ الحسابات ولا حسابٌ."""
    import app.models  # noqa: F401 — ensure all models are registered
    # عزل بيانات المحافظ على مستوى الجلسة (مُرشِّح القراءة + ختم الإدخال)
    from app.core.portfolio_scope import install_scope_listeners
    install_scope_listeners()
    main = eng is None
    eng = eng or engine
    async with eng.begin() as conn:
        if main:
            await conn.run_sync(Base.metadata.create_all)
        else:
            await conn.run_sync(lambda c: Base.metadata.create_all(
                c, tables=[t for t in Base.metadata.sorted_tables if t.name not in SHARED_TABLES]))
        # ‏D878: حسابُ المالك يُنشأ مرّةً بكلمة مروره القائمة — في نقطة حفظٍ مستقلّة: فشلُه لا يُسقط ترحيلاً ولا إقلاعاً
        if main:
            try:
                async with conn.begin_nested():
                    await conn.execute(_text0("ALTER TABLE users ADD COLUMN IF NOT EXISTS token_ver INTEGER NOT NULL DEFAULT 0"))
            except Exception as e:
                logger.warning(f"users.token_ver skipped: {e}")
            # ‏D892: البريدُ وتأكيدُه — إضافةٌ لا تمسّ صفّاً قائماً، وفريدٌ بلا اعتبار الحالة
            try:
                async with conn.begin_nested():
                    await conn.execute(_text0("ALTER TABLE users ADD COLUMN IF NOT EXISTS email VARCHAR(254)"))
                    await conn.execute(_text0("ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified_at TIMESTAMPTZ"))
                    await conn.execute(_text0("CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_uq "
                                              "ON users (lower(email)) WHERE email IS NOT NULL"))
            except Exception as e:
                logger.warning(f"users.email skipped: {e}")
            try:
                async with conn.begin_nested():
                    from app.core.users import ensure_owner
                    await ensure_owner(conn)
            except Exception as e:
                logger.warning(f"ensure_owner skipped: {e}")
        # create_all only creates brand-new tables — it never alters an
        # existing one, so a new column on an already-deployed table (like
        # portfolio_snapshots.governance_score) needs an explicit, idempotent
        # ALTER here. Safe to run every startup; a no-op once applied.
        from sqlalchemy import text

        # كل جملة ترحيل في نقطة حفظ مستقلّة.
        #
        # العلّة التي يعالجها: الترحيلات كلّها تجري في معاملةٍ واحدة، وفشلُ جملةٍ
        # في Postgres يُبطل المعاملة كلّها — فتفشل بعدها **كل** جملة بـ
        # InFailedSqlTransaction، ويُلغى ما نجح قبلها. فجملةٌ واحدة لا تنطبق على
        # هذه القاعدة (عمودٌ قديم غير موجود، أو قيمةُ enum لا تُضاف داخل معاملة)
        # كانت تُسقط كل الأعمدة الجديدة بصمت — فتبدو الميزة كأنها «لا تحفظ»
        # بلا خطأ ظاهر في السجل ولا في الواجهة.
        # ‏D969: كلُّ خطوةٍ تُقيَّد في دفتر المخطّط (‏schema_ledger) بنتيجتها — فيُعرف لكلّ قاعدةٍ أيُّ خطوةٍ طُبّقت ومتى، وأيُّها
        # يتخطّاها الإقلاعُ صامتاً وبأيّ خطأ (كان ذلك في السجلّ العابر وحده). الخطواتُ نفسُها كما هي (‏IF NOT EXISTS · لا تمسّ صفّاً)
        ledger: list[tuple[str, bool, str]] = []

        async def _safe(sql: str) -> bool:
            try:
                async with conn.begin_nested():
                    await conn.execute(text(sql))
                ledger.append((sql, True, ""))
                return True
            except Exception as e:
                logger.warning(f"Skipped migration [{sql[:70]}…]: {e}")
                ledger.append((sql, False, f"{type(e).__name__}: {e}"))
                return False

        async def _safe_p(sql: str, params: dict) -> bool:
            try:
                async with conn.begin_nested():
                    await conn.execute(text(sql), params)
                ledger.append((sql, True, ""))
                return True
            except Exception as e:
                logger.warning(f"Skipped migration [{sql[:70]}…]: {e}")
                ledger.append((sql, False, f"{type(e).__name__}: {e}"))
                return False

        await _safe("ALTER TABLE portfolio_snapshots ADD COLUMN IF NOT EXISTS governance_score NUMERIC(10,4)")
        # درجة التقييم العام — عمودٌ مستقلّ عن درجة الحوكمة أعلاه. يبدأ فارغاً
        # للقطات القديمة، ويمتلئ من أول لقطةٍ بعد التحديث؛ والواجهة لا ترسم
        # خطّاً حتى تجتمع نقطتان، وتقول ذلك صراحةً بدل أن تعرض فراغاً.
        await _safe("ALTER TABLE portfolio_snapshots ADD COLUMN IF NOT EXISTS evaluation_score NUMERIC(10,4)")
        # قوائم مراقبة متعدّدة: عمود group_id + إسقاط قيد التفرّد العالمي على
        # الرمز (صار الرمز فريدًا داخل مجموعته لا عالميًا).
        await _safe("ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS group_id INTEGER REFERENCES watchlist_groups(id)")
        await _safe("ALTER TABLE watchlist DROP CONSTRAINT IF EXISTS watchlist_symbol_key")
        await _safe("ALTER TABLE goals ADD COLUMN IF NOT EXISTS target_type VARCHAR(20) DEFAULT 'AMOUNT'")
        await _safe("ALTER TABLE holdings ADD COLUMN IF NOT EXISTS profit_reinvested NUMERIC(18,6) DEFAULT 0")
        # ‏D725: نقطةُ مطابقة المركز مع كشف الوسيط
        await _safe("ALTER TABLE holdings ADD COLUMN IF NOT EXISTS reconciled_at TIMESTAMPTZ")
        await _safe("ALTER TABLE holdings ADD COLUMN IF NOT EXISTS reconciled_quantity NUMERIC(18,6)")
        await _safe("ALTER TABLE holdings ADD COLUMN IF NOT EXISTS reconciled_invested NUMERIC(18,6)")
        await _safe("ALTER TABLE transactions ADD COLUMN IF NOT EXISTS realized_gain NUMERIC(18,6)")
        # ‏D789: السهمُ الأمريكيّ — سعرُ صرف العملية، وتكلفةُ المركز بعملة الشركة (أعمدةٌ تُضاف فارغة: لا رقمَ قائمٌ يتغيّر)
        await _safe("ALTER TABLE transactions ADD COLUMN IF NOT EXISTS fx_rate NUMERIC(18,8)")
        await _safe("ALTER TABLE holdings ADD COLUMN IF NOT EXISTS invested_native NUMERIC(18,6)")
        await _safe("ALTER TABLE holdings ADD COLUMN IF NOT EXISTS reconciled_invested_native NUMERIC(18,6)")
        # الكتب المرفوعة قبل نظام المعالجة الخلفية تُعتبَر جاهزة (DEFAULT TRUE)
        # كي لا تظهر عالقة في «جارٍ التحضير»؛ الرفع الجديد يضبطها False ثم True.
        await _safe("ALTER TABLE library_books ADD COLUMN IF NOT EXISTS ready BOOLEAN DEFAULT TRUE")
        await _safe("ALTER TABLE library_books ADD COLUMN IF NOT EXISTS position INTEGER DEFAULT 0")
        await _safe("ALTER TABLE dividends ADD COLUMN IF NOT EXISTS transaction_id INTEGER REFERENCES transactions(id)")
        # REINVESTMENT was a distinct transaction type with special
        # skip-cash/deduct-cash rules per source — simplified away in favor
        # of: every purchase is just a BUY, optionally tagged funding_source
        # for reporting, always deducting cash the same way. Migrate in
        # order: rename the old column (preserving its data) if this deploy
        # still has it, add funding_source fresh if not, recover the real
        # share count for old REINVESTMENT rows (their `quantity` was never
        # populated — only `total_amount`/`price` were), then relabel the
        # type. Each step is idempotent — a no-op once applied.
        try:
            # RENAME COLUMN بلا حارس IF EXISTS — يُفحص المخطّط أوّلاً.
            cols = {row[0] for row in (await conn.execute(text(
                "SELECT column_name FROM information_schema.columns WHERE table_name='transactions'"
            ))).all()}
        except Exception:
            cols = set()
        if "reinvestment_source" in cols and "funding_source" not in cols:
            await _safe("ALTER TABLE transactions RENAME COLUMN reinvestment_source TO funding_source")
        await _safe("ALTER TABLE transactions ADD COLUMN IF NOT EXISTS funding_source VARCHAR(20)")
        # ‏D730: الشقُّ الممَوَّل من إعادة الاستثمار في شراءٍ واحد (أسهماً) — إضافةٌ بلا مساسٍ بصفٍّ قائم
        await _safe("ALTER TABLE transactions ADD COLUMN IF NOT EXISTS reinvest_qty NUMERIC(18,6)")
        # نبذة نشاط الشركة — إضافةٌ آمنة (IF NOT EXISTS) بلا أي مساس ببيانات
        # قائمة، على نفس نمط الترحيلات أعلاه.
        await _safe("ALTER TABLE companies ADD COLUMN IF NOT EXISTS description TEXT")
        await _safe("ALTER TABLE companies ADD COLUMN IF NOT EXISTS description_source VARCHAR(20)")
        # ── سجلّ تدقيق العمليات (D481 · معيار السجلّ غير القابل للمحو) ──
        # كل إضافةٍ وتعديلٍ وحذفٍ في جدول العمليات يُقيَّد هنا بصورته قبل
        # التغيير وبعده — من قاعدة البيانات نفسها لا من الكود، فلا مسار
        # (واجهة، استعادة، فورمات، سكربت) يفلت منه. والسجلّ إلحاقيٌّ فقط:
        # تعديلُه أو حذفُ صفٍّ منه أو تفريغُه يُرفض. ربحُ البيع المحقَّق
        # حقلٌ مشتقّ تعيد حسابَه إعادةُ التشغيل، فتغيّرُه وحده لا يُقيَّد.
        await _safe("""CREATE TABLE IF NOT EXISTS transaction_audit (
            id BIGSERIAL PRIMARY KEY,
            at TIMESTAMPTZ NOT NULL DEFAULT now(),
            op VARCHAR(8) NOT NULL,
            tx_id INTEGER,
            company_id INTEGER,
            old_row JSONB,
            new_row JSONB,
            reason TEXT)""")
        await _safe("CREATE INDEX IF NOT EXISTS ix_transaction_audit_company ON transaction_audit (company_id, at)")
        await _safe("""CREATE OR REPLACE FUNCTION sp_tx_audit() RETURNS trigger AS $$
        DECLARE o JSONB; n JSONB;
        BEGIN
          IF TG_OP = 'TRUNCATE' THEN
            INSERT INTO transaction_audit (op, reason)
            VALUES ('TRUNCATE', NULLIF(current_setting('sp.audit_reason', true), ''));
            RETURN NULL;
          END IF;
          IF TG_OP <> 'INSERT' THEN o := to_jsonb(OLD); END IF;
          IF TG_OP <> 'DELETE' THEN n := to_jsonb(NEW); END IF;
          IF TG_OP = 'UPDATE' AND (o - 'realized_gain') = (n - 'realized_gain') THEN
            RETURN NULL;
          END IF;
          INSERT INTO transaction_audit (op, tx_id, company_id, old_row, new_row, reason)
          VALUES (TG_OP, COALESCE((n->>'id')::int, (o->>'id')::int),
                  COALESCE((n->>'company_id')::int, (o->>'company_id')::int), o, n,
                  NULLIF(current_setting('sp.audit_reason', true), ''));
          RETURN NULL;
        END $$ LANGUAGE plpgsql""")
        await _safe("DROP TRIGGER IF EXISTS sp_tx_audit_row ON transactions")
        await _safe("""CREATE TRIGGER sp_tx_audit_row AFTER INSERT OR UPDATE OR DELETE ON transactions
                       FOR EACH ROW EXECUTE FUNCTION sp_tx_audit()""")
        await _safe("DROP TRIGGER IF EXISTS sp_tx_audit_trunc ON transactions")
        await _safe("""CREATE TRIGGER sp_tx_audit_trunc AFTER TRUNCATE ON transactions
                       FOR EACH STATEMENT EXECUTE FUNCTION sp_tx_audit()""")
        await _safe("""CREATE OR REPLACE FUNCTION sp_tx_audit_lock() RETURNS trigger AS $$
        BEGIN
          RAISE EXCEPTION 'transaction_audit is append-only';
        END $$ LANGUAGE plpgsql""")
        await _safe("DROP TRIGGER IF EXISTS sp_tx_audit_lock_row ON transaction_audit")
        await _safe("""CREATE TRIGGER sp_tx_audit_lock_row BEFORE UPDATE OR DELETE ON transaction_audit
                       FOR EACH ROW EXECUTE FUNCTION sp_tx_audit_lock()""")
        await _safe("DROP TRIGGER IF EXISTS sp_tx_audit_lock_trunc ON transaction_audit")
        await _safe("""CREATE TRIGGER sp_tx_audit_lock_trunc BEFORE TRUNCATE ON transaction_audit
                       FOR EACH STATEMENT EXECUTE FUNCTION sp_tx_audit_lock()""")
        await _safe("UPDATE transactions SET quantity = total_amount / price "
                    "WHERE transaction_type = 'REINVESTMENT' AND price > 0 AND (quantity IS NULL OR quantity = 0)")
        await _safe("UPDATE transactions SET transaction_type = 'BUY' WHERE transaction_type = 'REINVESTMENT'")

        # ── Multi-portfolio migration (Phase 1) ───────────────────────────
        # Non-destructive: adds portfolio_id to every per-portfolio table and
        # assigns ALL existing data to the owner's current/default portfolio,
        # so the app behaves EXACTLY as before (one portfolio) until new ones
        # are created. Every statement is idempotent (a no-op once applied).
        try:
            # New Portfolio columns for the multi-portfolio UI.
            for col_sql in (
                "ALTER TABLE portfolio ADD COLUMN IF NOT EXISTS account_id INTEGER",
                "ALTER TABLE portfolio ADD COLUMN IF NOT EXISTS color VARCHAR(10) DEFAULT '#3B82F6'",
                "ALTER TABLE portfolio ADD COLUMN IF NOT EXISTS is_default BOOLEAN DEFAULT FALSE",
                "ALTER TABLE portfolio ADD COLUMN IF NOT EXISTS include_in_aggregate BOOLEAN DEFAULT TRUE",
                "ALTER TABLE portfolio ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE",
                "ALTER TABLE portfolio ADD COLUMN IF NOT EXISTS sort_order INTEGER DEFAULT 0",
                "ALTER TABLE holdings ADD COLUMN IF NOT EXISTS cost_basis_adjustment NUMERIC(18,6) DEFAULT 0",
                "ALTER TABLE holdings ADD COLUMN IF NOT EXISTS paid_in_adjustment_realized NUMERIC(18,6) DEFAULT 0",
                # إدارة السيولة: الجدول يُنشئه create_all، والفهرس يُضاف هنا
                # لأن create_all لا يُعدّل جدولاً قائماً.
                "CREATE INDEX IF NOT EXISTS ix_liquidity_plan_company ON liquidity_plan (company_id)",
                # قلبُ النموذج: مبلغٌ محجوز لكل شركة ← نسبةٌ من دفعةٍ واحدة.
                # العمود القديم يُترك ولا يُحذف: حذفُ عمودٍ فيه بيانات المالك
                # لا رجعة فيه، وتركه لا يضرّ إذ لم يعد يُقرأ.
                "ALTER TABLE liquidity_plan ADD COLUMN IF NOT EXISTS share_pct NUMERIC(10,4)",
                "ALTER TABLE allocation ADD COLUMN IF NOT EXISTS liquidation_threshold_pct NUMERIC(10,4)",
                "ALTER TABLE liquidity_plan ADD COLUMN IF NOT EXISTS exec_tranches INTEGER",
                "ALTER TABLE holdings ADD COLUMN IF NOT EXISTS sort_order INTEGER DEFAULT 0",
                # العمود القديم قد لا يوجد أصلاً على قاعدةٍ أُنشئت بعد تغيير
                # النموذج — تُترك الجملة تفشل وحدها بلا أثرٍ على غيرها.
                # ‏D894: مشروطٌ بوجوده — كان يفشل عند كلّ إقلاعٍ على قاعدةٍ بلا العمود فيملأ السجلّ تحذيراً
                "DO $$ BEGIN IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = current_schema() "
                "AND table_name = 'liquidity_plan' AND column_name = 'reserved_amount') THEN "
                "ALTER TABLE liquidity_plan ALTER COLUMN reserved_amount DROP NOT NULL; END IF; END $$",
            ):
                await _safe(col_sql)
        except Exception as e:
            logger.warning(f"Skipped portfolio column migration: {e}")

        # New calendar category «جمعية عمومية» (AGM) — add the value to the
        # native Postgres enum so MarketEvent rows can carry it. IF NOT EXISTS
        # makes it a safe no-op once applied. Must be its own transaction:
        # ADD VALUE cannot run inside a block that later uses the new value.
        # ADD VALUE لا يُقبل داخل معاملةٍ في بعض إصدارات Postgres، فيُبطلها
        # ومعها كل ما بعدها — نقطة الحفظ تحصر أثره في نفسه.
        if main:   # ‏D879: نوعُ أحداث السوق في الأصليّة وحدها (جدولُه مشترك) — فلا تحذيرَ متكرّرٌ في قاعدة كلّ حساب
            await _safe("ALTER TYPE marketeventtype ADD VALUE IF NOT EXISTS 'AGM'")

        # Ensure exactly one default portfolio exists, and capture its id.
        default_pid = None
        try:
          # نقطة حفظ حول التمهيد كلّه: فشلُ إدخالٍ هنا كان يُبطل المعاملة فتسقط
          # معه كل ترحيلات تعدّد المحافظ التي تليه.
          async with conn.begin_nested():
              row = (await conn.execute(text(
                  "SELECT id FROM portfolio ORDER BY id LIMIT 1"
              ))).first()
              if row is None:
                  # ‏D791: «غيرُ مؤرشفة» صراحةً — العمودُ أنشأه ‏create_all بلا قيمةٍ افتراضيةٍ في القاعدة، فكانت المحفظةُ الرئيسية
                  # على قاعدةٍ جديدة ‏NULL: تختفي من كلّ مرشِّح ‏is_archived = FALSE (قائمةُ المحافظ، ويُنشئ ‏_default_portfolio_id
                  # محفظةً رئيسيةً ثانية).
                  await conn.execute(text(
                      "INSERT INTO portfolio (name, currency, mode, is_default, include_in_aggregate, is_archived) "
                      "VALUES ('المحفظة الرئيسية', 'SAR', 'BUILD', TRUE, TRUE, FALSE)"
                  ))
                  row = (await conn.execute(text("SELECT id FROM portfolio ORDER BY id LIMIT 1"))).first()
              default_pid = row[0]
              # Mark it default if none is flagged yet.
              await conn.execute(text(
                  "UPDATE portfolio SET is_default = TRUE WHERE id = :pid "
                  "AND NOT EXISTS (SELECT 1 FROM portfolio WHERE is_default = TRUE)"
              ), {"pid": default_pid})
        except Exception as e:
            logger.warning(f"Skipped default-portfolio bootstrap: {e}")

        # Add portfolio_id to every per-portfolio table + backfill to default.
        if default_pid is not None:
            per_portfolio_tables = [
                "holdings", "transactions", "installments", "dividends",
                "bonus_shares", "cash_ledger", "notes", "portfolio_snapshots",
            ]
            for tbl in per_portfolio_tables:
                try:
                    await _safe(
                        f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS portfolio_id INTEGER "
                        f"REFERENCES portfolio(id) ON DELETE CASCADE")
                    await _safe_p(
                        f"UPDATE {tbl} SET portfolio_id = :pid WHERE portfolio_id IS NULL",
                        {"pid": default_pid})
                except Exception as e:
                    logger.warning(f"Skipped {tbl}.portfolio_id migration: {e}")
            # cash + goals already have portfolio_id — just backfill any NULLs.
            for tbl in ("cash", "goals"):
                try:
                    await _safe_p(
                        f"UPDATE {tbl} SET portfolio_id = :pid WHERE portfolio_id IS NULL",
                        {"pid": default_pid})
                except Exception as e:
                    logger.warning(f"Skipped {tbl}.portfolio_id backfill: {e}")
            # reports + allocation: عزلهما بالمحفظة أيضًا (تقرير كل محفظة، وأوزان
            # التوزيع النسبي الخاصة بها). allocation كان company_id فريدًا عالميًا
            # → نُسقط القيد ونجعله فريدًا لكل (محفظة، شركة).
            # ‏D535: وقائمةُ المراقبة ومجموعاتُها لكلّ محفظة — القائمُ يبقى للافتراضية.
            for tbl in ("reports", "allocation", "watchlist_groups", "watchlist"):
                try:
                    await _safe(
                        f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS portfolio_id INTEGER "
                        f"REFERENCES portfolio(id) ON DELETE CASCADE")
                    await _safe_p(
                        f"UPDATE {tbl} SET portfolio_id = :pid WHERE portfolio_id IS NULL",
                        {"pid": default_pid})
                except Exception as e:
                    logger.warning(f"Skipped {tbl}.portfolio_id migration: {e}")
            await _safe("ALTER TABLE allocation DROP CONSTRAINT IF EXISTS allocation_company_id_key")
            await _safe("CREATE UNIQUE INDEX IF NOT EXISTS ux_allocation_portfolio_company "
                        "ON allocation (portfolio_id, company_id)")
            # Snapshots: replace the old global-unique-on-date constraint with a
            # per-portfolio composite one (one snapshot per portfolio per day).
            await _safe("ALTER TABLE portfolio_snapshots DROP CONSTRAINT IF EXISTS portfolio_snapshots_snapshot_date_key")
            await _safe("DROP INDEX IF EXISTS ix_portfolio_snapshots_snapshot_date")
            await _safe("CREATE UNIQUE INDEX IF NOT EXISTS ux_snapshot_portfolio_date "
                        "ON portfolio_snapshots (portfolio_id, snapshot_date)")
            logger.info(f"✅ Multi-portfolio migration applied (default portfolio id={default_pid}).")
        await _write_ledger(conn, ledger)
    logger.info("✅ Database tables verified / created." + ("" if main else f" ({eng.url.database})"))
    if main:
        await init_member_dbs()


def schema_step_id(sql: str) -> str:
    """‏D969: هويّةُ الخطوة = بصمةُ نصّها بعد ضمّ المسافات — فتعديلُ خطوةٍ يجعلها خطوةً جديدةً في الدفتر لا تُخلط بسابقتها."""
    import hashlib
    return hashlib.sha1(" ".join(sql.split()).encode("utf-8")).hexdigest()[:16]


async def _write_ledger(conn, ledger: list) -> None:
    """‏D969: دفترُ المخطّط لكلّ قاعدة — إضافةٌ صِرفة: جدولٌ لا يقرؤه التطبيقُ ولا يكتب فيه غيرُ الإقلاع، ولا يمسّ جدولاً آخر.
    ‏first_ok_at أوّلُ إقلاعٍ نجحت فيه الخطوة (لا يتغيّر)، و‏last_* آخرُ إقلاع، و‏runs عددُ مرّاتها. ورقمُ المخطّط (‏schema_version) هو
    عددُ الخطوات التي نجحت مرّةً على الأقلّ. وفشلُ الدفتر لا يُسقط إقلاعاً ولا ترحيلاً (نقطةُ حفظٍ مستقلّة)."""
    from sqlalchemy import text
    try:
        async with conn.begin_nested():
            await conn.execute(text(
                "CREATE TABLE IF NOT EXISTS schema_ledger ("
                " step_id VARCHAR(16) PRIMARY KEY, statement TEXT NOT NULL,"
                " first_ok_at TIMESTAMPTZ, last_run_at TIMESTAMPTZ NOT NULL DEFAULT now(),"
                " last_ok BOOLEAN NOT NULL, last_error TEXT, runs INTEGER NOT NULL DEFAULT 1)"))
            seen: dict[str, tuple[str, bool, str]] = {}
            for sql, ok, err in ledger:
                k = schema_step_id(sql)
                prev = seen.get(k)
                seen[k] = (sql, ok if prev is None else (prev[1] and ok), err or (prev[2] if prev else ""))
            for k, (sql, ok, err) in seen.items():
                await conn.execute(text(
                    "INSERT INTO schema_ledger (step_id, statement, first_ok_at, last_run_at, last_ok, last_error, runs)"
                    " VALUES (:k, :s, CASE WHEN :ok THEN now() END, now(), :ok, NULLIF(:e, ''), 1)"
                    " ON CONFLICT (step_id) DO UPDATE SET last_run_at = now(), last_ok = EXCLUDED.last_ok,"
                    " last_error = EXCLUDED.last_error, runs = schema_ledger.runs + 1,"
                    " first_ok_at = COALESCE(schema_ledger.first_ok_at, EXCLUDED.first_ok_at)"),
                    {"k": k, "s": " ".join(sql.split())[:4000], "ok": ok, "e": (err or "")[:500]})
            ver = (await conn.execute(text("SELECT count(*) FROM schema_ledger WHERE first_ok_at IS NOT NULL"))).scalar()
            bad = sum(1 for v in seen.values() if not v[1])
        logger.info(f"🧾 دفترُ المخطّط: الإصدار {ver} · خطواتُ هذا الإقلاع {len(seen)} · متخطّاة {bad}")
    except Exception as e:                                        # noqa: BLE001
        logger.warning(f"schema ledger skipped: {e}")


async def ensure_member_db(uid: int) -> None:
    """‏D879: قاعدةُ الحساب — تُنشأ إن غابت (‏CREATE DATABASE خارج معاملة) ثمّ تُبنى بنيتُها. يُعاد بلا ضرر."""
    from sqlalchemy import text as _t
    name = member_db_name(uid)
    async with engine.connect() as c:
        c2 = await c.execution_options(isolation_level="AUTOCOMMIT")
        exists = (await c2.execute(_t("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name})).scalar()
        if not exists:
            await c2.execute(_t(f'CREATE DATABASE "{name}"'))
            logger.info(f"🗄️ أُنشئت قاعدةُ الحساب {uid}: {name}")
    await init_db(member_engine(uid))


async def dispose_idle_members(idle_seconds: float = 1800) -> int:
    """‏D880 (قِيس محلّياً: اتّصالُ قاعدة الحساب المفتوح ≈ 14.5 م.ب في Postgres، وعمليّةُ الخادم +1.2 م.ب للحساب):
    حسابٌ لم يُستعمل منذ نصف ساعة تُغلق اتّصالاتُه — فلا يحجز الحسابُ الساكنُ ذاكرةً، ويُفتح من جديدٍ عند أوّل طلب."""
    import time as _time
    now = _time.monotonic()
    n = 0
    for uid in list(_member_engines):
        if now - _member_last.get(uid, float("-inf")) > idle_seconds:   # بلا أثرِ استعمالٍ = خامل (لا يتعلّق بزمن إقلاع الجهاز)
            eng = _member_engines.pop(uid, None)
            if eng is not None:
                await eng.dispose()
                n += 1
    return n


async def drop_member_db(uid: int) -> None:
    """حذفٌ نهائيّ لقاعدة الحساب — تُغلق اتّصالاتُها أوّلاً. الأصليّةُ محميّةٌ: الاسمُ لا يكون إلا ‎<الأصليّة>_u<رقم>."""
    from sqlalchemy import text as _t
    name = member_db_name(uid)
    if name == engine.url.database or not name.endswith(f"_u{int(uid)}"):
        raise ValueError("refusing to drop the main database")
    eng = _member_engines.pop(int(uid), None)
    if eng is not None:
        await eng.dispose()
    async with engine.connect() as c:
        c2 = await c.execution_options(isolation_level="AUTOCOMMIT")
        await c2.execute(_t(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
    logger.info(f"🗑️ حُذفت قاعدةُ الحساب {uid}: {name}")


async def active_member_ids() -> list[int]:
    from sqlalchemy import text as _t
    async with engine.connect() as c:
        return [r[0] for r in (await c.execute(_t(
            "SELECT id FROM users WHERE role <> 'owner' AND is_active ORDER BY id"))).all()]


async def run_for_members(fn, label: str) -> None:
    """‏D879: مهمّةٌ خلفيّةٌ لكلّ حسابٍ نشِط في قاعدته — اللقطةُ اليوميّة وتحديثُ الأسعار. وفشلُ حسابٍ لا يمسّ غيرَه
    ولا الأصليّة، والتوجيهُ يُعاد بعد كلٍّ منها فلا يتسرّب إلى ما بعده."""
    try:
        ids = await active_member_ids()
    except Exception as e:
        logger.warning(f"{label}: members unavailable ({e})")
        return
    for uid in ids:
        tok = _db_route.set(uid)
        try:
            await fn()
        except Exception as e:
            logger.warning(f"{label} for member {uid} failed: {e}")
        finally:
            _db_route.reset(tok)


async def init_member_dbs() -> None:
    """عند الإقلاع: بنيةُ كلِّ حسابٍ نشِط تُطابق الأصليّة — وفشلُ حسابٍ لا يُسقط الإقلاع ولا غيرَه."""
    from sqlalchemy import text as _t
    try:
        ids = await active_member_ids()
    except Exception as e:
        logger.warning(f"init_member_dbs: users unavailable ({e})")
        return
    for uid in ids:
        try:
            await ensure_member_db(uid)
        except Exception as e:
            logger.warning(f"member db {uid} skipped: {e}")
            continue
        try:   # ‏D992: نسخةُ المالك تُفتح أوّلاً حين تكون افتراضيّةُ الحساب فارغة (ما نُسخ قبل الإصلاح أيضاً)
            from app.services.account_copy import promote_copy_if_default_empty
            await promote_copy_if_default_empty(uid)
        except Exception as e:
            logger.warning(f"member {uid} default check skipped: {e}")
