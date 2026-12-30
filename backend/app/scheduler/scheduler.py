"""
Smart Portfolio Scheduler
===========================
Manages all background jobs:
- Market price updates
- AI analysis
- Daily/weekly reports
- Backup
- Log cleanup
"""

from datetime import timezone, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
from app.core.config import settings

# توقيت مكة/الرياض صراحةً للجدولة (UTC+3، بلا توقيت صيفي فالإزاحة ثابتة) — كل
# ساعات المهام (`hour=…`) تُفسَّر بتوقيت مكة لا UTC، فتنضبط أطوار السوق (١٠ص–٣م)
# والتدوير اليومي (منتصف الليل) على مكة مهما كان توقيت الحاوية.
_RIYADH_TZ = timezone(timedelta(hours=3))
_scheduler = AsyncIOScheduler(timezone=_RIYADH_TZ)


# ─── Job Functions ────────────────────────────────────────────

async def job_update_market_prices():
    """Full-market movers scan (gainers/losers/advancer-decliner counts) —
    runs hourly during trading hours, not on a tight 15-min interval, since
    Yahoo (the shared price source for the whole site) is an unofficial
    endpoint that can rate-limit/block a server hitting it too often — that
    block would stop prices working everywhere on the site, not just here.
    See app/services/market_movers.py."""
    logger.info("📊 Scheduler: Computing market-wide movers...")
    try:
        from app.core.database import AsyncSessionLocal
        from app.services.market_movers import compute_market_movers
        async with AsyncSessionLocal() as db:
            await compute_market_movers(db)
    except Exception as e:
        logger.error(f"Market movers scan failed: {e}")


async def job_directory_sync():
    """مزامنةُ دليل السوق مع «تداول» — أسبوعياً (D242).

    الكونُ كان ساكناً: اكتتابٌ جديدٌ لا يظهر حتى يُضاف بيدٍ وتُبنى حزمة،
    وشركةٌ موقوفةٌ تبقى بسعرها الأخير بلا أن يُقال إنها موقوفة. والمزامنةُ
    لا تحذف أحداً أبداً: تُضيف الجديدَ وتوسم الغائبَ «موقوفاً» وترفع
    الوسمَ إن عاد، وترفض قائمةً قصيرةً لأنها جلبٌ فشل لا سوقٌ تقلّص.
    """
    logger.info("🗂️ Scheduler: syncing market directory with Tadawul...")
    try:
        from app.services.tadawul_sync import sync
        await sync()
    except Exception as e:
        logger.error(f"Directory sync failed: {e}")


async def job_argaam_results():
    """نتائجُ الشركات ربعياً وسنوياً من «أرقام» — يومياً بعد الإغلاق (D253).

    الإفصاحاتُ تصل تباعاً في موسم النتائج، وجدولٌ واحدٌ يحمل السوقَ كلَّه —
    فلا نداءَ لكلّ شركة. والرمزُ يُقرأ من معرِّف الرابط لا من اسمٍ مقارَب.
    """
    try:
        from app.services.argaam_results import refresh
        rec = await refresh()
        if rec.get("error"):
            logger.warning(f"Argaam results unread: {rec.get('error')}")
    except Exception as e:
        logger.error(f"Argaam results failed: {e}")


async def job_tadawul_snapshot():
    """لقطةُ السوق من «تداول» — نداءٌ واحدٌ لكلّ الشركات (D251).

    فيها منشوراً: السعرُ والقيمةُ السوقية والمكرّرُ ومضاعفُ الدفترية
    وحدّا العام. تحلّ محلّ الاشتقاق من المزوّد، وتُقرأ بلا حصّةٍ ولا
    نداءٍ لكلّ شركة.
    """
    try:
        from app.services.tadawul_market import refresh
        rec = await refresh()
        if not rec.get("count"):
            logger.warning(f"Tadawul snapshot unread: {rec.get('error')}")
    except Exception as e:
        logger.error(f"Tadawul snapshot failed: {e}")


OWNERSHIP_BATCH = 40           # ‏D708: شركاتٌ في الليلة من «تداول»
OWNERSHIP_BROWSER_CAP = 5      # ومتصفّحُ «أرقام» لمن لم تقرأه — حدٌّ في الليلة


async def job_ownership():
    """هيكلُ الملكية — دفعةٌ دوّارةٌ أسبوعية بالمتصفّح (D276).

    ══ التطبيقُ يقيس نفسَه ══
    دُرتُ ثلاثَ جولاتِ مسبارٍ لأعرف شكلَ الصفحة، وكلُّ جولةٍ تكلّف المالكَ
    وقتاً ولا تُوصل ميزة. فالقياسُ ينتقل إلى التطبيق: الوظيفةُ تقرأ دفعةً
    صغيرةً كلَّ أسبوع، وتسجّل في السجلّ **كم شركةً قُرئت وكم بنداً** —
    فتُعرَف التغطيةُ من السجلّ بلا مسبارٍ رابع. وما قُرئ يظهر في البطاقة،
    وما لم يُقرأ يبقى غائباً ولا يُختلق.

    وثقيلةٌ عمداً على مهلها: عشرُ شركاتٍ في الأسبوع، والمتصفّحُ صفحةً
    صفحةً، وبعد الإغلاق في عطلة نهاية الأسبوع.

    ══ والرسميُّ خفيفٌ فيُقرأ كلَّ ليلة ══ (D708)
    خمسٌ وعشرون في الأسبوع وعمرُ القراءة ثلاثون يوماً: لا تُغطّى أكثرُ من
    مئة شركةٍ في أيّ وقت — والمقيسُ 0 من 272 لأنّ القارئَ كان يفترض JSON.
    وقراءةُ «تداول» صفحةٌ وثلاثةُ نداءاتٍ بلا متصفّح، فتُقرأ أربعون كلَّ
    ليلةٍ بمهلةٍ بينها (الكونُ في سبع ليالٍ، ويتجدّد قبل أن يشيخ)، ولا
    يُفتح متصفّحُ «أرقام» إلا لخمسٍ في الليلة ممّن لم تقرأهم «تداول».
    """
    try:
        from app.data.market_universe import MARKET_UNIVERSE
        from app.data.universe import main_market
        from app.services import lastgood
        from app.services.ownership import reading, refresh

        # ══ الرسميُّ أوّلاً ══ (D277)
        # «تداول» تنشر الملكيةَ الأجنبيةَ وأعضاءَ المجلس في صفحة الشركة،
        # وتُقرأ بنداءٍ واحدٍ بلا متصفّح. فتُجرَّب لكلّ شركةٍ أوّلاً، ولا
        # يُفتح المتصفّحُ على «أرقام» إلا لمن لم تُقرأ منه.
        from app.services.tadawul_ownership import reading as t_reading
        from app.services.tadawul_ownership import refresh as t_refresh

        syms = [s for s in main_market(MARKET_UNIVERSE)
                if not t_reading(s) and not reading(s)]
        if not syms:
            return
        import asyncio as _aio
        done = fresh = browsed = 0
        for sym in syms[:OWNERSHIP_BATCH]:
            res = await t_refresh(sym)
            if not res.get("ok") and browsed < OWNERSHIP_BROWSER_CAP:
                browsed += 1
                res = await refresh(sym)          # الطبقةُ الثانية بالمتصفّح
            done += 1
            await _aio.sleep(1.0)                 # أدبٌ مع المصدر: صفحةٌ ثمّ مهلة
            if res.get("ok"):
                fresh += 1
            else:
                logger.warning("هيكلُ الملكية {}: {}", sym, res.get("error"))
        covered = sum(1 for s in main_market(MARKET_UNIVERSE)
                      if t_reading(s) or reading(s))
        logger.info("هيكلُ الملكية: قُرئت {} من {} محاولةً · التغطيةُ {} شركة",
                    fresh, done, covered)
        lastgood.save("ownership:coverage",
                      {"covered": covered, "last_batch": done, "ok": fresh})
    except Exception as e:
        logger.error(f"Ownership refresh failed: {e}")


async def job_special_deals():
    """الصفقاتُ الخاصة — كلَّ ربع ساعةٍ في وقت التداول (D273).

    تُنشَر أثناء الجلسة وبعدها، وهي بطيئةُ التغيّر مقارنةً بالسعر — فربعُ
    ساعةٍ يكفي، ولا تُجلب في مسار طلبِ المستخدم أبداً.
    """
    try:
        from app.services.special_deals import refresh
        rec = await refresh()
        if not rec.get("count"):
            logger.warning(f"Special deals unread: {rec.get('error')}")
    except Exception as e:
        logger.error(f"Special deals failed: {e}")


async def job_xbrl_statements():
    """قوائمُ XBRL الرسمية — دفعةٌ دوّارةٌ يومية (D263).

    الملفُّ الواحد ميجاباتٌ عدّة، والسوقُ ‎273 شركة — فلا تُقرأ دفعةً
    واحدة. تُقرأ دفعةٌ صغيرةٌ كلَّ ليلةٍ فتكتمل التغطيةُ في أسابيعَ وتبقى،
    ويُعاد من شاخ إيداعُه وحدَه. والإفصاحاتُ الجديدةُ تُلتقط بالدورة
    نفسِها — لا انتظارَ موسمٍ ولا نداءَ لكلّ شركةٍ كلَّ يوم.
    """
    # ══ التغطيةُ جِدٌّ لا شعار ══ (D280)
    # كانت الدفعةُ اثنتَي عشرةَ شركةً في الليلة: ‎273 شركةً تحتاج ثلاثةً
    # وعشرين ليلة — وفي هذه المدّة تبقى الدرجةُ والسعرُ العادل بلا قوائمَ
    # رسميةٍ لأكثر السوق. وقال المالك: «أيُّ عجزٍ لإظهار نتيجة شركةٍ خذلان».
    # فصارت أربعين في الدفعة، ودفعتين في الليلة — فتكتمل في أربع ليالٍ.
    #
    # وكانت القائمةُ تُؤخذ من لقطة السوق وحدَها: لقطةٌ لم تصل ⇒ **صفرُ
    # قراءةٍ تلك الليلة**، بلا سببٍ ظاهر. فالنطاقُ من السوق الرئيسة، واللقطةُ
    # تُستعمل إن وُجدت — ولا تُرتهَن التغطيةُ بمصدرٍ آخرَ قد يتأخّر.
    try:
        from app.data.market_universe import MARKET_UNIVERSE
        from app.data.universe import main_market
        from app.services.tadawul_market import snapshot
        from app.services.tadawul_xbrl import for_symbol, refresh, stale_symbols

        universe = list(snapshot() or {}) or list(main_market(MARKET_UNIVERSE))
        missing = [s for s in universe if not for_symbol(s)]
        logger.info("XBRL: {} مقروءةٌ من {} — الباقي {}",
                    len(universe) - len(missing), len(universe), len(missing))
        # ‏D579: ومن قُرئ يُعاد إن شاخت قراءتُه — كانت الدفعةُ للفارغ وحدَه، فلا تصل شركةً قُرئت مرّةً
        # نتائجُ ربعٍ جديد أبداً (قِيس: «9 أشهر» لثلاثين شركةً نشرت نتائجَ يونيو)
        due = stale_symbols(universe, 45)
        batch = (missing + [s for s in due if s not in missing])[:40]
        if not batch:
            return
        rec = await refresh(batch)
        logger.info(f"XBRL batch: {rec}")
    except Exception as e:
        logger.error(f"XBRL batch failed: {e}")


async def job_stock_warm():
    """‏D581: صفحاتُ أسهم المحافظ والمراقبة تُحسب مسبقاً — فلا ينتظر المالكُ أوّلَ فتحٍ (حتى 56 ثانية)."""
    try:
        from app.services.stock_warm import warm
        await warm()
    except Exception as e:
        logger.error(f"تجهيزُ صفحات الأسهم: {e}")


async def job_market_warm():
    """‏D583: صفحاتُ أسهم السوق كلِّه — قبل الفجر، بعد القارئ البصريّ الأثقل."""
    try:
        from app.services.stock_warm import warm_market
        await warm_market()
    except Exception as e:
        logger.error(f"تجهيزُ السوق: {e}")


async def job_autopilot():
    """‏D587: رأيُ الطيار الآليّ لكلّ محفظةٍ بالوضعين، بعد الإغلاق — جاهزٌ حين يُفتح."""
    try:
        from sqlalchemy import select
        from app.core.database import AsyncSessionLocal
        from app.core.portfolio_scope import set_scope, reset_scope
        from app.models.portfolio import Portfolio
        from app.services.autopilot import opinion
        async with AsyncSessionLocal() as db:
            pids = [p.id for p in (await db.execute(select(Portfolio).execution_options(skip_portfolio_scope=True))).scalars().all()
                    if not p.is_archived]
        for pid in pids:
            set_scope(pid, False)
            try:
                async with AsyncSessionLocal() as db:
                    await opinion(db, force=True)
                # ‏D750: أوامرُ اليوم بأرقامها وبوّاباتها، ويُشعر المالكُ بما استجدّ ليعتمده (على منهج «سندباد»)
                try:
                    from app.services.robo_orders import refresh as robo_refresh
                    async with AsyncSessionLocal() as db:
                        await robo_refresh(db, notify=True)
                except Exception as e:                            # noqa: BLE001
                    logger.warning(f"أوامر المستشار: {type(e).__name__}: {e}")
            finally:
                reset_scope()
        logger.info(f"الطيار الآليّ: {len(pids)} محفظة")
    except Exception as e:
        logger.error(f"الطيار الآليّ: {e}")


async def job_library_wisdom():
    """‏D586: دراسةُ ما لم يُدرَس من كتب المكتبة — ليلاً، كتابٌ مرّةً ويبقى."""
    try:
        from app.services.library_wisdom import digest_all
        await digest_all()
    except Exception as e:
        logger.error(f"المكتبة — المبادئ: {e}")


async def job_results_announcements():
    """‏D580: نتائجُ الشركات من إعلانات «تداول» — من لا نتيجةَ حديثةَ له، الأقدمُ أوّلاً، ثمانون في الجولة."""
    try:
        from app.services.results_announcements import refresh
        logger.info(f"نتائجُ الإعلانات: {await refresh()}")
    except Exception as e:
        logger.error(f"نتائجُ الإعلانات: {e}")


async def job_tadawul_financials():
    """‏D596: جدولُ «المعلومات المالية» لكلّ السوق — الطبقةُ المعتمدة للقوائم (أحدثُ من XBRL في أكثر الأوراق)."""
    try:
        from app.services.tadawul_financials import refresh
        logger.info(f"المعلوماتُ المالية: {await refresh()}")
    except Exception as e:
        logger.error(f"المعلوماتُ المالية: {e}")
    # ‏D704: دليلُ السوق من «تداول» ليلاً — الجديدُ والمنقولُ والغائب (الاسمُ والقطاعُ وعضويةُ السوق)
    try:
        from app.services.tadawul_sync import sync_directory
        logger.info(f"دليلُ «تداول»: {await sync_directory()}")
    except Exception as e:
        logger.error(f"دليلُ «تداول»: {e}")
    # ‏D622: بعد قراءة الصفحات — أحداثُ رأس المال من الأسهم المصدرة
    try:
        from app.services.split_watch import issued_watch
        logger.info(f"الأسهمُ المصدرة: {issued_watch()}")
    except Exception as e:
        logger.error(f"الأسهمُ المصدرة: {e}")
    # ‏D674: ونوعُ الحدث من إفصاحات «تداول» — ستون شركةً في الليلة، الأقدمُ قراءةً أوّلاً (السوقُ كلُّه أسبوعياً)
    try:
        from app.services.capital_events import harvest
        logger.info(f"أحداثُ رأس المال: {await harvest(limit=60)}")
    except Exception as e:
        logger.error(f"أحداثُ رأس المال: {e}")


async def job_close_digest():
    """‏D604: ملخّصُ الإغلاق على تلغرام — المؤشرُ والقطاعاتُ ومحفظتُك وأهمُّ الأخبار، بلا حشو."""
    try:
        from app.services.market_close_digest import send
        logger.info(f"ملخّصُ الإغلاق: {await send()}")
    except Exception as e:
        logger.error(f"ملخّصُ الإغلاق: {e}")


async def job_analyst_opinions():
    """‏D664: آراءُ بيوت الخبرة لكلّ شركات السوق الرئيسيّ من «أرقام» — ليلاً، ثمّ يُعاد بناءُ «التوقعات»."""
    try:
        from app.services.analyst_opinions import refresh
        from app.services.forecasts import build
        got = await refresh()
        logger.info(f"آراءُ بيوت الخبرة: {len(got)} شركةً · التوقعات {len(await build())} بنداً")
    except Exception as e:
        logger.error(f"آراءُ بيوت الخبرة: {e}")


async def job_forecasts():
    """‏D662: تقاريرُ الجهات المرخّصة تُجمع مسبقاً — فلا ينتظر من يفتح «التوقعات» قراءةَ ثلاث جهات."""
    try:
        from app.services.forecasts import build
        logger.info(f"التوقعات: {len(await build())} بنداً")
    except Exception as e:
        logger.error(f"التوقعات: {e}")


async def job_price_alerts():
    """‏D995: تنبيهاتُ السعر — كلَّ دقيقة للمالك وكلِّ حساب، بالسعر الحيّ نفسِه الذي في الرسم."""
    try:
        from app.services.price_alerts import check_all
        n = await check_all()
        if n:
            logger.info(f"🔔 تنبيهاتُ السعر: انطلق {n}")
    except Exception as e:
        logger.error(f"تنبيهاتُ السعر: {e}")


async def job_tasi_session():
    """‏D661: جلسةُ «تداول» لتاسي تُحفظ ساعاتُها بعد الإغلاق — فيطول سجلُّ الساعة الرسميُّ وإن لم يفتح أحدٌ الرسم."""
    try:
        from app.services.tasi_history import capture
        logger.info(f"جلسةُ تاسي: {len(await capture())} جلسةً محفوظة")
    except Exception as e:
        logger.error(f"جلسةُ تاسي: {e}")


async def job_split_watch():
    """‏D614: كاشفُ التجزئة — صباحاً بعد الافتتاح يُنبِّه، وبعد الإغلاق يُنبِّه ويحفظ أسعار اليوم مرجعاً للغد."""
    try:
        from app.services.split_watch import job
        logger.info(f"كاشفُ التجزئة: {await job()}")
    except Exception as e:
        logger.error(f"كاشفُ التجزئة: {e}")


def _rss_mb() -> int:
    try:
        with open("/proc/self/status") as fh:
            return next((int(l.split()[1]) // 1024 for l in fh if l.startswith("VmRSS:")), -1)
    except OSError:
        return -1


async def job_mem_trim():
    """‏D932 (المالك 2026-12-05: «أريد الخادمَ ألّا يستهلك كاملَ الذاكرة، بل يُبقي نصفَها متاحاً قدر الإمكان — حمايةً للمشروع
    ورفعاً للاستجابة والثبات»). ما تحرّره بايثون من الكتل المتوسّطة يبقى محجوزاً في كومة ‏glibc حتى يُطلب تقليمُها — فيُعاد إلى
    النظام كلَّ عشر دقائق. في خيطٍ جانبيّ فلا تُحبس الحلقة، وبلا ‏gc.collect (جمعٌ كاملٌ على كومةٍ كبيرةٍ يحبسها)."""
    import asyncio

    def _trim() -> int:
        try:
            import ctypes
            return int(ctypes.CDLL("libc.so.6").malloc_trim(0))
        except Exception:                                         # noqa: BLE001
            return -1

    before = _rss_mb()
    released = await asyncio.to_thread(_trim)
    after = _rss_mb()
    if before > 0 and after > 0 and before - after >= 16:
        logger.info(f"تقليمُ الذاكرة: {before} ← {after} م.ب")
    return {"released": released, "before_mb": before, "after_mb": after}


async def job_advisor_watch():
    """متابعةُ نصائح صقر (D569): ما نُفّذ، وما تحقّق شرطُه، وما يوقفها — ويُبلَّغ الجديدُ وحده."""
    try:
        from app.services.advisor_memory import watch
        await watch()
    except Exception as e:
        logger.error(f"متابعة المستشار: {e}")


_RD_INGEST = {"on": False}


async def job_research_ingest(night: bool = False):
    """قسمُ الأبحاث (D745): قراءةُ تقارير الجهات بالقارئ البصريّ — في عمليةٍ منفصلةٍ كالقارئ البصريّ (ذاكرةُ الخادم).
    ‏D806: قراءةٌ واحدةٌ في وقتٍ واحد — الإعادةُ (15:28) لا تكتب ملفَّ المعرفة فوق قراءةٍ لم تنتهِ."""
    import asyncio, sys
    if _RD_INGEST["on"]:
        logger.info("قسم الأبحاث: قراءةٌ جاريةٌ بعد — لا ثانية")
        return
    _RD_INGEST["on"] = True
    try:
        p = await asyncio.create_subprocess_exec(
            sys.executable, "-c",
            "import asyncio, sys; sys.path.insert(0, '/app'); from app.services.research_desk import ingest_cli; asyncio.run(ingest_cli())",
            *(["night"] if night else []))
        try:
            await asyncio.wait_for(p.wait(), timeout=(3 if night else 1) * 60 * 60)
        except asyncio.TimeoutError:
            p.kill()
            logger.warning("قسم الأبحاث: القراءةُ جاوزت مهلتَها فأُوقفت")
    except Exception as e:
        logger.error(f"قسم الأبحاث: القراءة {e}")
    finally:
        _RD_INGEST["on"] = False


async def job_research_night():
    await job_research_ingest(night=True)


async def job_research_backfill():
    """قسمُ الأبحاث (‏D749): أرشيفُ الجلسات الماضية — تقريرٌ لكلّ جلسةٍ بلا تقرير، وتجديدُ نصِّ ما وصلت مذكّراتُ يومه — في عمليةٍ منفصلة."""
    import asyncio, sys
    try:
        p = await asyncio.create_subprocess_exec(
            sys.executable, "-c",
            "import asyncio, sys; sys.path.insert(0, '/app'); from app.services.research_desk import backfill_cli; asyncio.run(backfill_cli())")
        try:
            await asyncio.wait_for(p.wait(), timeout=2 * 60 * 60)
        except asyncio.TimeoutError:
            p.kill()
            logger.warning("قسم الأبحاث: الأرشيفُ جاوز مهلتَه فأُوقف")
    except Exception as e:
        logger.error(f"قسم الأبحاث: الأرشيف {e}")


async def job_research_report():
    """قسمُ الأبحاث (D745 · D746): التقريرُ اليوميّ لكلّ محفظة بعد إغلاق السوق — يُحفظ ويُرسَل ملفّاً مؤرَّخاً إلى تلغرام.
    ‏D806: ولا يُرسَل إلا مكتوباً بقسم الأبحاث؛ وإن تعذّر النموذجُ بنماذجه كلّها أُجّل إلى المحاولتين التاليتين (16:30 · 17:30)."""
    try:
        from app.services.research_desk import compose_all
        await compose_all(send=True, final=False)
    except Exception as e:
        logger.error(f"قسم الأبحاث: التقرير {e}")


async def job_research_report_retry(final: bool = False):
    """‏D806 (المالك 2026-11-24: «التقريرُ كاتبٌ لا توجد أخبار — هذا عيبٌ لا أقبله»): ما لم يُرسَل تقريرُ اليوم يُعاد — تُقرأ أوّلاً تقاريرُ
    اليوم التي فشلت قراءتُها، ثمّ يُكتب؛ والأخيرةُ (‏final) ترسله ولو بأخبار مصادره كما وردت — لا «لا أخبار»."""
    try:
        from app.services import research_desk as RD
        if RD.sent_today():
            return
        await job_research_ingest()
        await RD.compose_all(send=True, final=final)
    except Exception as e:
        logger.error(f"قسم الأبحاث: إعادةُ التقرير {e}")


async def job_research_report_last():
    await job_research_report_retry(final=True)


async def job_option_book():
    """دفترُ توصيات الخيارات (‏D762): يُراجَع كلَّ يوم تداولٍ أمريكيّ والسوقُ مفتوح (22:20 بتوقيت الرياض = منتصفُ الجلسة صيفاً وشتاءً) —
    بعرضٍ وطلبٍ حيّين يُحفظان لآخر جلسة، وبقواعد الخروج — لكلّ ميزانيةٍ استعملها المالك (و150 إن لم يستعمل)."""
    try:
        from app.services import option_picks as OP
        from app.services import saqr_trader as SQ
        # ‏D779: ودفترُ ميزانية العقد عند صقر — منه يشتري التداولُ الآليّ
        per = SQ.cfg(SQ.load(SQ.trial())).get("per_trade")
        for b in sorted(set(OP.book_budgets() or [150]) | ({int(per)} if per else set())):
            await OP.run(float(b))
    except Exception as e:
        logger.error(f"دفترُ الخيارات: {e}")


async def job_saqr_cycle():
    """صقر (‏D763): دورةٌ كلَّ خمس دقائق في نافذة الجلسة الأمريكية بتوقيت الرياض (16–23 تغطّي الصيفَ والشتاء) — والدورةُ نفسُها
    لا تعمل إلا والسوقُ في جلسته الرسمية: تراجع المراكزَ بقواعد خروجها كلَّ دورة، وتبحث عن جديدٍ كلَّ عشرين دقيقة."""
    import asyncio
    try:
        from app.services import saqr_trader as SQ
        from app.services.broker_ibkr import live
        # ‏D1112: الدورةُ والمزادُ قفلٌ واحد — فدورةٌ معلّقةٌ كانت تمنع قرارَ 15:50 والبيعَ معه. وفي الحساب الأساسيّ تُقطع دورةُ 15:45 قبل 15:50 (لا بحثَ فيها يطول)، وما أُرسل محفوظٌ
        await asyncio.wait_for(SQ.cycle(), 240 if live() else 1500)
    except Exception as e:
        logger.error(f"صقر: {type(e).__name__} {e}")
    await _hunt("tick")
    await _saqr_plans("tick")
    await _saqr_lab("cycle")


async def _saqr_plans(step: str):
    """‏D1170: خططُ محفظة صقر — قرارُ حساب الوسيط نفسُه في دفترها، بعده في العمل نفسِه فالقراءاتُ في الذاكرة؛ وفي محاولةٍ مستقلّة."""
    try:
        from app.services import saqr_plans as SP
        await getattr(SP, step)()
    except Exception as e:
        logger.error(f"خططُ محفظة صقر ({step}): {type(e).__name__} {e}")


async def _single_exam():
    """‏D1227: امتحانُ العقد المفرد — ما يقبله الحسابُ الأساسيّ، بعد أوامر الخطط كلِّها وفي محاولةٍ مستقلّة."""
    try:
        from app.services import broker_single as SI
        await SI.tick()
    except Exception as e:
        logger.error(f"امتحانُ العقد المفرد: {type(e).__name__} {e}")


async def _pick():
    """‏D1215: ترشيحُ الجلسة القادمة يُكتب بعد قرار الخطط، وما انتهت جلستُه يُحكم عليه — في محاولةٍ مستقلّة، ولا يشتري شيئاً."""
    try:
        from app.services import saqr_pick as PK
        await PK.tick()
    except Exception as e:
        logger.error(f"العقدُ المرشّح: {type(e).__name__} {e}")


async def _hunt(step: str):
    """‏D1131: صيدُ العقود الرخيصة على الحساب التجريبيّ — ‏seek بعد كلّ مسحٍ للرادار و‏tick بعد كلّ دورةٍ لصقر، في محاولةٍ مستقلّة."""
    try:
        from app.services import broker_hunt as HU
        await getattr(HU, step)()
    except Exception as e:
        logger.error(f"صيدُ العقود ({step}): {type(e).__name__} {e}")


async def job_day_trade():
    """‏D1232: جهةُ السوق كلَّ دقيقةٍ والمضاربةُ اليومية بها — في وظيفةٍ وحدَها فلا تنتظر دورةَ صقرٍ ولا تؤخّرها."""
    try:
        from app.services import saqr_day as DY
        await DY.step()
    except Exception as e:
        logger.error(f"المضاربةُ اليومية: {type(e).__name__} {e}")


async def job_flow_put():
    """‏D1156: بوتُ التدفّق المؤكَّد على الحساب التجريبيّ — كلَّ خمس دقائق بعد إغلاق الشمعة، وفي وظيفةٍ وحدَها فلا ينتظر دورةَ صقر."""
    try:
        from app.services import broker_flow as FL
        await FL.step()
    except Exception as e:
        logger.error(f"بوتُ التدفّق المؤكَّد: {type(e).__name__} {e}")
    await _saqr_plans("flow")


async def job_firm():
    """‏D1218: عقدُ الشركات على الحساب التجريبيّ ثمّ في محفظة صقر — كلَّ خمس دقائق: يُتابَع ما اشتُري، وآخرَ الجلسة يُقرَّر لها مرّة. وفي وظيفةٍ وحدَها: قراءةُ الشركات تأخذ دقيقة."""
    try:
        from app.services import broker_firm as FM
        await FM.step()
    except Exception as e:
        logger.error(f"عقدُ الشركات: {type(e).__name__} {e}")
    await _saqr_plans("firm")
    try:                                                          # ‏D1220: وآخراً خطّتُه بهدف ‎+50٪ على التجريبيّ وحدَه — فلا تؤخّر سابقتَيها
        from app.services import broker_firm50 as F5
        await F5.step()
    except Exception as e:
        logger.error(f"عقدُ الشركات بهدف 50٪: {type(e).__name__} {e}")


async def job_cvd_day():
    """‏D1160: مسارُ CVD D7M على الحساب التجريبيّ — كلَّ خمس دقائق بعد إغلاق الشمعة، بعد وظيفة التدفّق بثوانٍ فالشموعُ نفسُها في الذاكرة."""
    try:
        from app.services import broker_cvd as CV
        await CV.step()
    except Exception as e:
        logger.error(f"مسارُ CVD: {type(e).__name__} {e}")
    try:                                                          # ‏D1183: ثمّ الخطّةُ المعتمدة — النمطُ نفسُه في أسبوعٍ بلا ليلة إشارة
        from app.services import broker_big as BG
        await BG.step()
    except Exception as e:
        logger.error(f"القاعدةُ الأكبر نهاراً: {type(e).__name__} {e}")
    await _saqr_plans("cvd")


async def _saqr_lab(step: str):
    """‏D1107: محفظةُ التجارب بعد الحساب في العمل نفسِه — في محاولةٍ مستقلّة: خطأُ أحدهما لا يمسّ الآخر."""
    try:
        from app.services import saqr_trader as SQ
        await SQ.beside(step)
    except Exception as e:
        logger.error(f"صقر/محفظةُ التجارب: {e}")


async def _buy_plan():
    """‏D1205: خطّةُ عقد الغد على الحساب التجريبيّ بدفترها — بعد غيرها، وفي محاولةٍ مستقلّة."""
    try:
        from app.services import broker_buy as BU
        await BU.tick()
    except Exception as e:
        logger.error(f"خطّةُ عقد الغد: {type(e).__name__} {e}")


async def _big_plan():
    """‏D1174: القاعدةُ الأكبر على الحساب التجريبيّ بدفترها — بعد غيرها، وفي محاولةٍ مستقلّة."""
    try:
        from app.services import broker_big as BG
        await BG.tick()
    except Exception as e:
        logger.error(f"القاعدةُ الأكبر: {type(e).__name__} {e}")


async def _goal_plan():
    """‏D1171: خطّةُ الأهداف على الحساب التجريبيّ بدفترها — بعد غيرها، وفي محاولةٍ مستقلّة."""
    try:
        from app.services import broker_goal as GO
        await GO.tick()
    except Exception as e:
        logger.error(f"خطّةُ الأهداف: {type(e).__name__} {e}")


async def job_saqr_auction():
    """صقر (‏D1098): دقائقُ مزاد الإغلاق لمسار الارتداد — القرارُ قبله بعشر دقائق وتسجيلُ ما نُفّذ بعده بدقيقة؛ وما سواها يعود فوراً."""
    try:
        from app.services import saqr_trader as SQ
        await SQ.auction()
    except Exception as e:
        logger.error(f"صقر/مزادُ الإغلاق: {e}")
    try:                                                          # ‏D1100: وامتحانُ التنفيذ بعده — سهمٌ واحدٌ على الحساب التجريبيّ حتى تكتمل عشرُ صفقاتٍ نظيفة
        from app.services import broker_drill as BD
        await BD.tick()
    except Exception as e:
        logger.error(f"امتحانُ التنفيذ: {e}")
    try:                                                          # ‏D1160: وما اشتراه مسارُ CVD اليومَ — بيعُ بوته وحسمُ عقديه؛ وقبل الامتحان فيُعرف ما لغيره من المراكز
        from app.services import broker_cvd as CV
        await CV.tick()
    except Exception as e:
        logger.error(f"مسارُ CVD: {type(e).__name__} {e}")
    try:                                                          # ‏D1163: وبوتُ التدفّق يُباع 15:55 — فما أُسقط بيعُه يُعاد كلَّ دقيقة
        from app.services import broker_flow as FL
        await FL.tick()
    except Exception as e:
        logger.error(f"بوتُ التدفّق المؤكَّد: {type(e).__name__} {e}")
    try:                                                          # ‏D1130: ثمّ امتحانُ العقد اليوميّ — أربعةُ عقودٍ كلَّ ليلةٍ على الحساب التجريبيّ حتى تكتمل عشرُ عملياتٍ نظيفة
        from app.services import broker_drill_idx as BX
        await BX.tick()
    except Exception as e:
        logger.error(f"امتحانُ العقد اليوميّ: {e}")
    try:                                                          # ‏D1154: ثمّ الخطّةُ السريعة بدفترها — بعدهما، فلا يلتقي قراران
        from app.services import broker_fast as FA
        await FA.tick()
    except Exception as e:
        logger.error(f"الخطّةُ السريعة: {type(e).__name__} {e}")
    await _goal_plan()
    await _big_plan()
    await _buy_plan()
    await _saqr_plans("night")
    await _single_exam()
    await _pick()
    await _saqr_lab("auction")
    await job_saqr_levels()


async def job_saqr_levels():
    """‏D1104: مستوياتُ الجلسة القادمة بعد الإغلاق — للعرض وحده، في محاولةٍ مستقلّةٍ لا تمسّ القرارَ ولا التسجيلَ قبلها؛ ومرّةً بعد الإقلاع."""
    try:
        from app.services import saqr_trader as SQ
        await SQ.after_close()
    except Exception as e:
        logger.error(f"صقر/مستوياتُ الجلسة القادمة: {e}")
    await _saqr_lab("after_close")


async def job_uoa():
    """‏D1014: الصفقاتُ غيرُ الاعتيادية في الخيارات الأمريكية — رصدٌ ومتابعةٌ كلَّ نصف ساعة (‏D1016: حصّةُ المصدر) والسوقُ في جلسته الرسمية وحدها."""
    try:
        from app.services.live_quote import sessions
        if ((await sessions()).get("us") or {}).get("state") != "open":
            return
        from app.services import uoa
        await uoa.run()
    except Exception as e:
        logger.error(f"الصفقاتُ غيرُ الاعتيادية: {e}")
    await _hunt("seek")
    await _saqr_plans("seek")


async def job_uoa_light():
    """‏D1222 (المالك 2026-12-29: «يقرأ السوق الآن ويعمل بشكلٍ محدَّث… ويعطيني توقيت آخر تحديث»): قراءةُ الأساسيّة كلَّ عشر دقائق بين دورتَي نصف الساعة."""
    try:
        from app.services.live_quote import sessions
        if ((await sessions()).get("us") or {}).get("state") != "open":
            return
        from app.services import uoa
        await uoa.run(light=True)
    except Exception as e:
        logger.error(f"الصفقاتُ غيرُ الاعتيادية (القراءةُ القصيرة): {e}")


async def job_uoa_wide():
    """‏D1017: مسحٌ واسعٌ لأنشط ‎400‎ رمزٍ له خيارات — مرّتين في الجلسة (بعد الافتتاح بساعة وقبل الإغلاق بساعةٍ ونصف) — والسوقُ مفتوح."""
    try:
        from app.services.live_quote import sessions
        if ((await sessions()).get("us") or {}).get("state") != "open":
            return
        from app.services import uoa
        await uoa.run(wide=True)
    except Exception as e:
        logger.error(f"الصفقاتُ غيرُ الاعتيادية (المسحُ الواسع): {e}")
    await _hunt("seek")
    await _saqr_plans("seek")


async def job_opt_tape(closing: bool = False):
    """‏D1217: سجلُّ أسعار العقود القصيرة — قراءةٌ أوّلَ الجلسة (‏9:52 نيويورك) وقراءةٌ بُعيد الإغلاق (‏16:08)؛ وما بينهما تحفظه دوراتُ المسح نفسُها."""
    try:
        from app.services.live_quote import sessions
        if not closing and ((await sessions()).get("us") or {}).get("state") != "open":
            return
        from app.services import opt_tape
        r = await opt_tape.sweep(closing)
        logger.info(f"سجلُّ العقود: {r}")
    except Exception as e:
        logger.error(f"سجلُّ العقود: {type(e).__name__}")


async def job_presession():
    """‏D1018: خطّةُ ما قبل الافتتاح الأمريكيّ — الفجوةُ والتدفّقُ غيرُ الاعتياديّ وفرصةُ صقر — قبل الجلسة لا بعدها."""
    try:
        from app.services import presession
        await presession.plan()
    except Exception as e:
        logger.error(f"خطّةُ ما قبل الافتتاح: {e}")


async def job_oi_snapshot():
    """‏D1078: لقطةُ العقود القائمة اليوميّة (‏SPY · QQQ · IWM) بعد الافتتاح الأمريكيّ — صغيرةٌ مضغوطة، ويُحذف ما مضى عليه 400 يوم."""
    try:
        from app.services.live_quote import sessions
        if ((await sessions()).get("us") or {}).get("state") != "open":
            return
        from app.services import oi_snapshot
        r = await oi_snapshot.snap()
        logger.info(f"لقطةُ العقود القائمة: {r}")
    except Exception as e:
        logger.error(f"لقطةُ العقود القائمة: {type(e).__name__}")


async def job_uoa_night():
    """‏D1016: ليلاً بعد إغلاق السوق الأمريكيّ — تُستبدل عيّناتُ اليوم بشموع المصدر اليومية، ثمّ يُملأ الماضي بحصّته حتى يكتمل.
    وبعد الإقلاع أيضاً (‏uoa_night_boot) فلا ينتظر الماضي ليلةً كاملة — والجلسةُ مفتوحةً لا يعمل (حصّتُها للحيّ)."""
    try:
        from app.services.live_quote import sessions
        if ((await sessions()).get("us") or {}).get("state") == "open":
            return
        from app.services import uoa
        await uoa.settle()
        await uoa.backfill()
    except Exception as e:
        logger.error(f"الصفقاتُ غيرُ الاعتيادية ليلاً: {e}")


async def job_saqr_sa_cycle():
    """صقر السعوديّ (‏D764): دورةٌ كلَّ خمس دقائق في ساعات تداول من الأحد إلى الخميس — والدورةُ لا تعمل إلا والسوقُ في جلسته."""
    try:
        from app.services import saqr_sa as SA
        await SA.cycle()
    except Exception as e:
        logger.error(f"صقر السعوديّ: {e}")


async def job_saqr_sa_close():
    """صقر السعوديّ (‏D767): قراءةُ الإغلاق — نبضُ السوق ومؤشّرُه بعد مزاد الإغلاق، فاللوحةُ تحمل الجلسةَ الأخيرة حتى الافتتاح."""
    try:
        from app.services import saqr_sa as SA
        await SA.close_read()
    except Exception as e:
        logger.error(f"صقر السعوديّ/قراءةُ الإغلاق: {e}")


async def job_chart_scan(market: str):
    """مسحُ الرسم للسوق كلِّه (‏D784 — المالك: «بشكلٍ يوميّ يصيد المتغيّرات ويُطلع لي قائمة»): فرصُ اليوم بجودتها ومدّتها — بعد إغلاق كلّ سوق
    فتُقرأ شمعةُ اليوم كاملة، والقائمةُ جاهزةٌ قبل الجلسة التالية."""
    try:
        from app.services import chart_scan as CS
        await CS.scan(market)
    except Exception as e:
        logger.error(f"مسحُ الرسم {market}: {e}")


async def job_chart_scan_boot():
    """وبعد الإقلاع: سوقٌ بلا مسحٍ حديث يُمسح — فلا تنتظر القائمةُ إغلاقَ الغد."""
    from app.services import chart_scan as CS
    for m in ("sa", "us"):
        d = CS.fresh(m, days=1)
        if not d or not d.get("read"):                            # ومسحٌ لم يقرأ رسماً كأنه لم يكن
            await job_chart_scan(m)
        elif d.get("items") and not any(x.get("council") for x in d["items"]):
            await job_chart_scan(m)                               # ‏D786: ومسحٌ قبل مجلس صقر (فرصُه بلا حكمٍ) يُعاد مرّةً — لا ينتظر المالكُ إغلاقَ الغد
        elif d.get("items") and not any(x.get("algo") for x in d["items"]):
            # ‏D908: ومسحٌ قبل خوارزمية صقر (فرصُه بلا أصوات المؤشّرات الثلاثة) يُعاد مرّةً — وإلا رفض الدخولُ الآليُّ كلَّ فرصةٍ حتى إغلاق الغد
            await job_chart_scan(m)


async def job_advisor_weekly():
    """المراجعةُ الأسبوعية (D571): كلَّ خميسٍ مساءً، ورقةٌ لكلّ محفظة في التطبيق وتلغرام."""
    try:
        from app.services.advisor_weekly import weekly
        await weekly()
    except Exception as e:
        logger.error(f"المراجعة الأسبوعية: {e}")


async def job_file_reader():
    """القارئُ البصريّ (D557): ملفّاتٌ قليلةٌ ليلاً بالتتابع — المحفظةُ أوّلاً.

    في **عمليةٍ منفصلة**: قِيس أنّ ملفّين يحجزان ~90MB في الكومة، وعلى خادمٍ بذاكرة 1GB
    لا يُترك ذلك في عملية الخادم — فتُعاد الذاكرةُ كاملةً بانتهائها، ولها مهلةٌ قصوى."""
    import asyncio, sys
    try:
        p = await asyncio.create_subprocess_exec(
            sys.executable, "-c",
            "import asyncio, sys; sys.path.insert(0, '/app'); "
            "from app.services.file_reader import nightly; asyncio.run(nightly())")
        try:
            await asyncio.wait_for(p.wait(), timeout=6 * 60 * 60)   # ‏D560: ينتهي قبل السادسة والنصف
        except asyncio.TimeoutError:
            p.kill()
            logger.warning("القارئ البصري: جاوز ستَّ ساعاتٍ فأُوقف")
    except Exception as e:
        logger.error(f"القارئ البصري: {e}")


async def job_sector_betas():
    """بيتا قطاعيةٌ مقيسةٌ من سوقنا — شهرياً (D257).

    بيتا «أرقام» لكلّ شركةٍ تُنزَع رافعتُها بهامادا ويُؤخذ وسيطُ القطاع.
    والبيتا خاصيّةٌ بطيئةُ التغيّر — فشهرياً يكفي، وحصادُها رحيمٌ بالمصدر.
    """
    try:
        from app.services.sector_betas import refresh
        rec = await refresh()
        if rec.get("error"):
            logger.warning(f"Sector betas unread: {rec.get('error')}")
    except Exception as e:
        logger.error(f"Sector betas failed: {e}")


async def job_report_stats():
    """‏D902: جدولا التقرير اليوميّ — «أفضل أسهم التوزيعات المنتظمة» و«التملّك الأجنبي» — يُقرآن من «تداول» بعد الإغلاق وقبل الكتابة."""
    try:
        from app.services.report_stats import refresh_all
        logger.info(f"جدولا التقرير: {await refresh_all()}")
    except Exception as e:                                        # noqa: BLE001
        logger.error(f"جدولا التقرير: {e}")


async def job_valuation_sweep():
    """درجةُ جودةٍ وسعرٌ عادلٌ لكلّ ورقةٍ في السوق — ليلياً (D387).

    بأمر المالك: «جميعُ شركات السوق اجعل لها درجةً للجودة ودرجةً للسعر
    العادل». ولا نداءَ خارجيّ: تُقرأ القوائمُ من الباب الواحد المخزَّن
    واللقطةُ للسعر، فتكتمل أعمدةُ الفرز من عملنا لا من رقمٍ مستعار.
    """
    logger.info("🧮 Scheduler: market-wide quality + fair value sweep...")
    try:
        from app.services import cache
        from app.services.market_valuation_sweep import sweep
        # ‏D653: مسحةُ الإقفال تقيس الآن — لا تقرأ ما حسبته مسحةُ نشرٍ في منتصف الجلسة اليوم (مفتاحُها بيومها لا بساعتها)
        n_old = cache.expire_containing(":fresh:")
        rep = await sweep()
        logger.info(f"🧮 مسحةُ التقييم (أُبطل قبلها {n_old} حساباً سابقاً): {rep}")
    except Exception as e:                                        # noqa: BLE001
        logger.error(f"Valuation sweep failed: {e}")


async def job_engine_ledger():
    """سجلُّ التحقّق — تقديرُ كلِّ شركةٍ يُسجَّل يومياً ليُقاس بالزمن لا بالرأي (‏D638)."""
    try:
        from app.services.engine_ledger import snapshot
        n = snapshot()
        logger.info(f"📒 سجلُّ التحقّق: {n} صفّاً")
    except Exception as e:                                        # noqa: BLE001
        logger.error(f"Engine ledger failed: {e}")


async def job_engine_outcomes():
    """تقريرُ التحقّق الشهريّ — ما قدّره المحرّكُ قبل 90 و180 و365 يوماً مقابل ما حدث (‏D638).
    يُحفظ دائماً، ويُرسَل للمالك متى وُجد أفقٌ مكتمل — ولا رسالةَ فارغةً قبل ذلك."""
    try:
        from app.services import lastgood
        from app.services.engine_ledger import outcomes
        res = outcomes()
        lastgood.save("engine:outcomes", {"at": __import__("datetime").date.today().isoformat(), "res": res})
        if not res:
            return
        lines = ["📒 تقريرُ التحقّق الشهريّ — المحرّكُ مقابل ما حدث فعلاً"]
        for h, v in res.items():
            a = v.get("all") or {}
            lines.append(f"بعد {h} يوماً: {a.get('n')} تقديراً · إصابةُ الاتجاه {a.get('hit')} · "
                         f"ارتباطُ الرتبة {a.get('rank_corr')} · الفجوةُ المُغلَقة {a.get('gap_closed')}")
            for c, b in (v.get("by_conf") or {}).items():
                lines.append(f"   ثقة {c}: {b.get('n')} · إصابة {b.get('hit')} · ارتباط {b.get('rank_corr')}")
            for fp, b in (v.get("by_fp") or {}).items():               # ‏D647: كلُّ إصدارٍ بأيّامه
                lines.append(f"   بصمة {fp}: {b.get('n')} · إصابة {b.get('hit')} · ارتباط {b.get('rank_corr')}")
        from app.services.advisor_memory import notify
        await notify("", lines, raw=True)
    except Exception as e:                                        # noqa: BLE001
        logger.error(f"Engine outcomes failed: {e}")


async def job_risk_free():
    """المعدَّلُ الخالي من المخاطر بالريال — أسبوعياً (D249).

    محرّكُ القيمة العادلة يرفض العملَ بمعدَّلٍ مفترَض، والقيمةُ في ملفّ
    المعايير فارغةٌ عمداً. فتُقرأ من صكٍّ سياديٍّ عشريٍّ في «تداول» بتاريخها
    وأجلِها؛ وما لم يُفهم لا يُكتب شيءٌ ويبقى المحرّكُ ممتنعاً.
    """
    logger.info("📉 Scheduler: reading SAR risk-free rate from Tadawul sukuk...")
    try:
        from app.services.risk_free import refresh
        rec = await refresh()
        if rec.get("value") is None:
            logger.warning(f"Risk-free unread: {rec.get('error')}")
    except Exception as e:
        logger.error(f"Risk-free refresh failed: {e}")


async def job_compute_screener():
    """Whole-market technical screener scan — one Yahoo history call per
    company, so it runs once daily after the close, never on-demand. Feeds the
    فرز الأسهم page (SMA50/200, RSI, 52w range). See market_screener.py."""
    logger.info("🔎 Scheduler: Computing whole-market technical screener...")
    try:
        from app.services.market_screener import compute_screener
        await compute_screener()
    except Exception as e:
        logger.error(f"Screener scan failed: {e}")


async def job_peer_distribution():
    """توزيعُ الأقران — العتبةُ تُشتقّ من السوق لا تُخترَع.

    يقرأ قوائمَ كل شركةٍ من مخزوننا (بلا نداءاتٍ جديدة) ويحسب نقاطَ القطع
    لكل مؤشّرٍ داخل نمطه، فيصير تقييمُ الشركة بحثاً في جدولٍ لا حساباً.
    يعمل بعد التحليل القطاعيّ لأن مخزونَ القوائم يكون قد امتلأ.
    """
    logger.info("📐 Scheduler: Building peer distribution...")
    try:
        from app.services.peer_distribution import build
        await build()
    except Exception as e:
        logger.error(f"Peer distribution build failed: {e}")


async def job_sector_analysis():
    """التحليل القطاعي — يعمل بعد حساب الفرز (٤:٣٠ عصراً) على نفس البيانات."""
    try:
        from app.services.sector_analysis import compute_sector_analysis
        await compute_sector_analysis()
    except Exception as e:
        logger.error(f"Sector analysis failed: {e}")


async def job_market_pulse():
    """Live TASI market pulse — fired half an hour before the open (pre-open
    outlook) and at the top of every trading hour through the close, so the
    market is read continuously from open to close. Gemini writes the brief;
    a rule-based text is the always-available fallback. The Market page's
    summary card just serves the cached snapshot this produces."""
    logger.info("🛎️ Scheduler: Refreshing live TASI market pulse...")
    try:
        from app.core.database import AsyncSessionLocal
        from app.services.ai_content import refresh_market_brief
        async with AsyncSessionLocal() as db:
            await refresh_market_brief(db)
    except Exception as e:
        logger.error(f"Market pulse refresh failed: {e}")


async def job_run_ai_analysis():
    """Daily automatic analysis — company scores + sharia, no button needed."""
    logger.info("🤖 Scheduler: Running automatic company analysis...")
    try:
        from app.core.database import AsyncSessionLocal
        from app.services.scores import refresh_company_scores
        from app.services.content_engine import warm_ai
        async with AsyncSessionLocal() as db:
            await refresh_company_scores(db)
            await warm_ai(db)  # Gemini artefacts regenerate automatically
    except Exception as e:
        logger.error(f"Automatic analysis failed: {e}")


async def job_market_calendar_rss():
    """مفكرة السوق الكاملة — دفعة RSS دوّارة على كامل كون تداول (مجانية، لا تمسّ
    حصّة ياهو). تُشغَّل كل ١٥ دقيقة فتُكمل مسحة كاملة للسوق كل ~٤ ساعات."""
    try:
        from app.services.content_engine import build_market_calendar_rss
        await build_market_calendar_rss()
    except Exception as e:
        logger.error(f"Market calendar RSS batch failed: {e}")


async def job_market_calendar_tadawul():
    """المصدر الرسمي (تداول) للمفكرة — يُشغَّل كل ٣٠ دقيقة (٧ص–١١م). أدقّ وأرسم
    من RSS؛ عند تعذّر الوصول يبقى RSS احتياطيًا بلا انقطاع."""
    try:
        from app.services.content_engine import build_market_calendar_tadawul
        await build_market_calendar_tadawul()
    except Exception as e:
        logger.error(f"Market calendar Tadawul batch failed: {e}")


async def job_market_calendar_dividends():
    """مفكرة السوق — مسحة ياهو دوّارة محدودة لتواريخ التوزيعات المُهيكلة (أحقية/
    صرف). محدودة الحصّة وذاتية الكبح، تُشغَّل مرّتين يومياً فتغطّي السوق تدريجياً."""
    try:
        from app.services.content_engine import build_market_calendar_dividends
        await build_market_calendar_dividends()
    except Exception as e:
        logger.error(f"Market calendar dividends batch failed: {e}")


async def job_fundamentals_full():
    """المسحة الليلية الشاملة للأساسيات (٣ فجراً بتوقيت مكة) — تُكمل تغطية
    «فرز الأسهم» (توزيعات كامل السوق) في ليلة واحدة بدل ~٢٠ يوماً. النافذة
    فارغة: الحصّة صُفّرت منتصف الليل، ومسح المحرّكين لا يبدأ قبل العاشرة."""
    try:
        from app.services.content_engine import build_fundamentals_full
        await build_fundamentals_full()
    except Exception as e:
        logger.error(f"Fundamentals full sweep failed: {e}")


async def job_market_calendar_earnings():
    """مفكرة السوق — مسحة ياهو دوّارة لتواريخ إعلان النتائج المالية القادمة
    (تصنيف مسبق التحديد بجودة مدفوعة). محدودة الحصّة وذاتية الكبح، مرّتين يومياً."""
    try:
        from app.services.content_engine import build_market_calendar_earnings
        await build_market_calendar_earnings()
    except Exception as e:
        logger.error(f"Market calendar earnings batch failed: {e}")


async def job_generate_daily_report():
    """Refresh & persist market content (news/events/notifications) daily."""
    logger.info("📋 Scheduler: Refreshing market content...")
    try:
        from app.core.database import AsyncSessionLocal
        from app.services.content_engine import refresh_all
        async with AsyncSessionLocal() as db:
            await refresh_all(db)
    except Exception as e:
        logger.error(f"Content refresh failed: {e}")


async def job_backup():
    """Nightly REAL backup: writes a full JSON snapshot of every portfolio
    table to /app/data/backups/ (a compose volume outside the DB container,
    so it survives restarts, rebuilds, and even a total DB-volume loss) and
    keeps the newest 14 copies. Same engine as the manual backup endpoints."""
    logger.info("💾 Scheduler: Running nightly backup...")
    try:
        from app.core.database import AsyncSessionLocal
        from app.services.backup_service import write_backup_file
        async with AsyncSessionLocal() as db:
            info = await write_backup_file(db)
            logger.info(f"💾 Nightly backup done: {info['name']} ({info['size']} bytes).")
    except Exception as e:
        logger.error(f"Nightly backup failed: {e}")


async def job_cleanup():
    """Weekly housekeeping: prune old Backup metadata rows so the list can't
    grow forever (backup FILES are already pruned to 14 by the backup job
    itself — this trims the DB-side history to the last 60 entries)."""
    logger.info("🧹 Scheduler: Housekeeping old backup records...")
    try:
        from sqlalchemy import select, delete
        from app.core.database import AsyncSessionLocal
        from app.models.market import Backup
        async with AsyncSessionLocal() as db:
            ids = (await db.execute(
                select(Backup.id).order_by(Backup.created_at.desc()).offset(60)
            )).scalars().all()
            if ids:
                await db.execute(delete(Backup).where(Backup.id.in_(ids)))
                await db.commit()
                logger.info(f"🧹 Pruned {len(ids)} old backup records.")
    except Exception as e:
        logger.error(f"Housekeeping failed: {e}")


async def job_cache_purge():
    """تنظيف يومي خفيف (٠٠:٠٥): يزيل مفاتيح الكاش المنتهية فقط — لا مسح جماعي،
    فلا يُبطِل كاشًا حيًّا ولا يستهلك حصّة مزوّد. يمنع تراكم مفاتيح الأمس المؤرّخة."""
    try:
        from app.services import cache
        removed = cache.purge_expired()
        logger.info(f"🧽 Cache purge: removed {removed} expired keys.")
    except Exception as e:
        logger.error(f"Cache purge failed: {e}")


async def job_daily_snapshot():
    """Record the daily portfolio snapshot after Tadawul close."""
    logger.info("📸 Scheduler: Taking daily portfolio snapshot...")
    try:
        from app.core.database import AsyncSessionLocal
        from app.services.snapshots import take_snapshot
        async with AsyncSessionLocal() as db:
            await take_snapshot(db)
    except Exception as e:
        logger.error(f"Daily snapshot failed: {e}")
    # ‏D879: ولكلّ حسابٍ آخر لقطتُه في قاعدته — بعد المالك لا قبله
    try:
        from app.core.database import AsyncSessionLocal, run_for_members
        from app.services.snapshots import take_snapshot

        async def _snap():
            async with AsyncSessionLocal() as db:
                await take_snapshot(db)
        await run_for_members(_snap, "daily snapshot")
    except Exception as e:
        logger.error(f"Members' daily snapshot failed: {e}")


async def job_idle_members():
    """‏D880: يُغلق اتّصالاتِ قواعد الحسابات التي لم تُستعمل منذ نصف ساعة."""
    try:
        from app.core.database import dispose_idle_members
        n = await dispose_idle_members(1800)
        if n:
            logger.info(f"💤 أُغلقت اتّصالاتُ {n} حساباً خاملاً")
    except Exception as e:
        logger.warning(f"idle members dispose failed: {e}")


async def job_daily_portfolio_refresh():
    """Precautionary safeguard, every day at 00:01 (Riyadh — the process zone set in main.py): proactively refresh every
    holding's live price/market-value/P&L instead of waiting on the first
    real page view of the day to trigger it — so the portfolio never briefly
    shows blank/stale figures the moment the site opens each morning.
    Also runs the same full batch as the manual "تحديث بيانات المحفظة"
    button (رأي الذكاء per company + المفكرة + تحليل الذكاء + الحوكمة):
    the AI opinion/evaluation caches are keyed per-day, so the first minute
    of the new day is exactly when they're cold — warming them here means
    the owner never opens the site to yesterday's opinions."""
    logger.info("🌙 Scheduler: Midnight portfolio data refresh...")
    try:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        from app.core.database import AsyncSessionLocal
        from app.models.portfolio import Holding
        from app.api.v1.endpoints.holdings import refresh_holdings_prices
        async with AsyncSessionLocal() as db:
            holdings = (await db.execute(select(Holding).options(selectinload(Holding.company)))).scalars().all()
            await refresh_holdings_prices(db, holdings)
    except Exception as e:
        logger.error(f"Midnight portfolio refresh failed: {e}")
    # ‏D879: أسعارُ مراكز الحسابات الأخرى في قواعدها (والآراءُ والذكاءُ أدناه للمالك وحده)
    try:
        from app.core.database import run_for_members

        async def _refresh():
            async with AsyncSessionLocal() as db:
                hs = (await db.execute(select(Holding).options(selectinload(Holding.company)))).scalars().all()
                await refresh_holdings_prices(db, hs)
        await run_for_members(_refresh, "midnight price refresh")
    except Exception as e:
        logger.error(f"Members' midnight refresh failed: {e}")
    try:
        from app.core.database import AsyncSessionLocal
        from app.api.v1.endpoints.settings import refresh_portfolio_data
        async with AsyncSessionLocal() as db:
            await refresh_portfolio_data(db)
        logger.info("🌙 Midnight AI opinions/governance refresh done.")
    except Exception as e:
        logger.error(f"Midnight AI/governance refresh failed: {e}")


# ─── Scheduler Control ────────────────────────────────────────

# ══ أسبوعُ التداول السعوديّ — مكتوبٌ مرّةً (D274) ══
# كانت وظائفُ السوق مجدوَلةً «mon-fri»: أسبوعُ عملٍ غربيٌّ في تطبيقٍ سوقُه
# **الأحدُ إلى الخميس**. فأثرُه مرّتان في كلّ أسبوع: يومَ الأحد يفتح السوقُ
# ولا تعمل الوظائف (فيرى المالكُ أرقامَ الخميس)، ويومَ الجمعة تعمل والسوقُ
# مغلق. ويُكتب المدى مرّةً واحدةً لا في ثلاثةَ عشرَ موضعاً — فما تكرّر نصّاً
# يختلف يوماً بلا أن يلاحظه أحد.
# (والأيامُ تُعدّ ولا تُمدّ: APScheduler ‏mon=0…sun=6، فـ«sun-thu» مدًى
#  مقلوبٌ يرفع ValueError في الإقلاع — وهو عطبُ D258 الذي أسقط التطبيق.)
TRADING_DAYS = "sun,mon,tue,wed,thu"
US_TRADING_DAYS = "mon,tue,wed,thu,fri"   # ‏D762: أسبوعُ السوق الأمريكيّ — لمهامّه وحدها (دفترُ الخيارات وصقر)، لا للسوق السعوديّ


def start_scheduler():
    if not settings.SCHEDULER_ENABLED:
        logger.info("⚠️ Scheduler is disabled.")
        return

    # Market-wide movers scan — hourly during trading hours (10:00-15:00),
    # not every 15 min: Yahoo is the site's one shared, unofficial price
    # source with no published quota, but tightening the request rate too
    # far risks it rate-limiting/blocking the server outright — which would
    # break prices everywhere on the site at once, not just here. Hourly is
    # meaningfully fresher than the original 2-runs/day without pushing into
    # that risk zone (6 runs/day vs. 28 at a 15-min interval).
    _scheduler.add_job(
        job_update_market_prices,
        CronTrigger(minute=0, hour="10-15", day_of_week=TRADING_DAYS),
        id="market_movers_hourly",
        replace_existing=True,
    )

    # Live TASI market pulse — pre-open outlook at 09:30, then a fresh read at
    # the top of every trading hour (10:00–15:00), so the Market page's summary
    # card follows the session continuously from open to close. Gemini-first,
    # rule-based fallback; the endpoint only serves the cached snapshot.
    _scheduler.add_job(
        job_market_pulse,
        CronTrigger(minute=30, hour=9, day_of_week=TRADING_DAYS),
        id="market_pulse_preopen",
        replace_existing=True,
    )
    _scheduler.add_job(
        job_market_pulse,
        CronTrigger(minute=0, hour="10-15", day_of_week=TRADING_DAYS),
        id="market_pulse_hourly",
        replace_existing=True,
    )

    # مزامنةُ الدليل — الجمعةَ فجراً: السوقُ مغلقٌ والحصّةُ فارغة، وقائمةُ
    # المدرَجين لا تتغيّر أكثرَ من مرّةٍ في الأسبوع عملياً.
    _scheduler.add_job(
        job_directory_sync,
        CronTrigger(day_of_week="fri", hour=4, minute=0),
        id="directory_sync_weekly",
        replace_existing=True,
    )

    # لقطةُ «تداول» — كلَّ دقيقةٍ في أيّام التداول وساعاتِه (D260). نداءٌ
    # واحدٌ يغطّي السوق كلَّه، فلا حصّةَ تُستهلك ولا سعرَ يشيخ في شاشة.
    _scheduler.add_job(
        job_tadawul_snapshot,
        # ══ «sun-thu» مدًى مقلوب ══ (عطبٌ أسقط التطبيق · D258)
        # ترتيبُ الأيام في APScheduler ‏mon=0…sun=6، فـ«sun-thu» يعني
        # ‏6 ← 3 فيرفع ValueError **في الإقلاع** — فلا تسقط الجدولةُ
        # وحدَها بل الخلفيةُ كلُّها. والأيامُ تُعدّ ولا تُمدّ.
        CronTrigger(day_of_week=TRADING_DAYS, hour="9-16",
                    minute="*"),
        id="tadawul_snapshot",
        replace_existing=True,
    )

    # هيكلُ الملكية — كلَّ ليلةٍ بعد منتصفها (‏D708): «تداول» خفيفةٌ بلا متصفّح،
    # فدفعةٌ ليليّةٌ تغطّي الكونَ في أسبوعٍ وتجدّده قبل أن يشيخ؛ والمتصفّحُ
    # مقيَّدٌ بخمسٍ في الليلة ولا يُشغَّل في وقت التداول.
    _scheduler.add_job(
        job_ownership,
        CronTrigger(hour=3, minute=40),
        id="ownership_nightly",
        replace_existing=True,
    )

    # الصفقاتُ الخاصة — كلَّ ربع ساعةٍ في أيّام التداول وساعاتِه، وساعةً
    # بعد الإغلاق: كثيرٌ منها يُنشَر بعد الجلسة. (والأيامُ تُعدّ لا تُمدّ.)
    _scheduler.add_job(
        job_special_deals,
        # ══ سجلٌّ تاريخيٌّ لا لقطةٌ لحظية ══ (D295)
        # صار البندُ سجلَّ عملياتٍ شهريّ/أسبوعيّ بأمر المالك، فلا معنى
        # لقراءةٍ كلَّ نصف ساعة: مرّتان في يوم التداول تكفيان — بعد
        # الإغلاق حين تُنشَر صفقاتُ اليوم، وفي الصباح لِما استُدرك.
        CronTrigger(day_of_week=TRADING_DAYS, hour="9,16", minute=20),
        id="special_deals",
        replace_existing=True,
    )

    # نتائجُ الشركات — يومياً ‎17:30 بعد إغلاق السوق ونشر الإفصاحات.
    _scheduler.add_job(
        job_argaam_results,
        CronTrigger(hour=17, minute=30),
        id="argaam_results_daily",
        replace_existing=True,
    )

    # قوائمُ XBRL — دفعةٌ صغيرةٌ كلَّ ليلةٍ بعد الإغلاق بساعات.
    _scheduler.add_job(
        job_xbrl_statements,
        CronTrigger(hour=22, minute=15),
        id="xbrl_statements_daily",
        replace_existing=True,
    )

    # ودفعةٌ ثانيةٌ بعد منتصف الليل: السوقُ مغلقٌ والمضيفُ فارغ — فتكتمل
    # التغطيةُ في أربع ليالٍ بدل ثلاثٍ وعشرين.
    _scheduler.add_job(
        job_xbrl_statements,
        CronTrigger(hour=1, minute=30),
        id="xbrl_statements_night",
        replace_existing=True,
    )
    # ‏D762: دفترُ توصيات الخيارات — منتصفَ الجلسة الأمريكية من الاثنين إلى الجمعة
    _scheduler.add_job(job_option_book, CronTrigger(day_of_week=US_TRADING_DAYS, hour=22, minute=20), id="option_book_daily", replace_existing=True)
    # ‏D763: صقر — وكيلُ التداول الآليّ: كلَّ خمس دقائق في نافذة الجلسة الأمريكية من الاثنين إلى الجمعة
    _scheduler.add_job(job_saqr_cycle, CronTrigger(day_of_week=US_TRADING_DAYS, hour="16-23", minute="*/5"), id="saqr_cycle", replace_existing=True, max_instances=1, coalesce=True)
    # ‏D1098: مزادُ الإغلاق بتوقيت نيويورك (16:00 — و13:00 في الأيّام القصيرة): كلَّ دقيقةٍ قبله وبعده
    _scheduler.add_job(job_flow_put, CronTrigger(day_of_week=US_TRADING_DAYS, hour="9-15", minute="1-59/5", timezone="America/New_York"), id="flow_put", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1156
    _scheduler.add_job(job_day_trade, CronTrigger(day_of_week=US_TRADING_DAYS, hour="10-19", minute="*", second=35, timezone="America/New_York"), id="day_trade", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1232
    _scheduler.add_job(job_firm, CronTrigger(day_of_week=US_TRADING_DAYS, hour="9-16", minute="1-59/5", second=20, timezone="America/New_York"), id="firm", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1218
    _scheduler.add_job(job_cvd_day, CronTrigger(day_of_week=US_TRADING_DAYS, hour="9-15", minute="1-59/5", second=20, timezone="America/New_York"), id="cvd_day", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1160
    _scheduler.add_job(job_saqr_auction, CronTrigger(day_of_week=US_TRADING_DAYS, hour="12,13,15,16", minute="*", timezone="America/New_York"), id="saqr_auction", replace_existing=True, max_instances=1, coalesce=True)
    _scheduler.add_job(job_uoa, CronTrigger(day_of_week=US_TRADING_DAYS, hour="16-23", minute="7,37"), id="uoa", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1014
    _scheduler.add_job(job_uoa_light, CronTrigger(day_of_week=US_TRADING_DAYS, hour="16-23", minute="17,27,47,57"), id="uoa_light", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1222
    _scheduler.add_job(job_opt_tape, CronTrigger(day_of_week=US_TRADING_DAYS, hour=9, minute=52, timezone="America/New_York"), id="opt_tape_open", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1217
    _scheduler.add_job(job_opt_tape, CronTrigger(day_of_week=US_TRADING_DAYS, hour=16, minute=8, timezone="America/New_York"), args=[True], id="opt_tape_close", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1217
    _scheduler.add_job(job_uoa_wide, CronTrigger(day_of_week=US_TRADING_DAYS, hour="18,22", minute=50), id="uoa_wide", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1017
    _scheduler.add_job(job_presession, CronTrigger(day_of_week=US_TRADING_DAYS, hour="15,16", minute=45), id="presession", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1018
    _scheduler.add_job(job_uoa_night, CronTrigger(hour=1, minute=20), id="uoa_night", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1016
    _scheduler.add_job(job_oi_snapshot, CronTrigger(day_of_week=US_TRADING_DAYS, hour=17, minute=50), id="oi_snapshot", replace_existing=True, max_instances=1, coalesce=True)   # ‏D1078: 9:50 بتوقيت نيويورك شتاءً
    # ‏D764: صقر السعوديّ — كلَّ خمس دقائق في جلسة تداول (10:00–15:00) من الأحد إلى الخميس
    _scheduler.add_job(job_saqr_sa_cycle, CronTrigger(day_of_week=TRADING_DAYS, hour="10-14", minute="*/5"), id="saqr_sa_cycle", replace_existing=True, max_instances=1, coalesce=True)
    # ‏D771: قائمةُ صقر تُبنى من دورته في الجلسة (saqr_list.kick) — خارجها يُصفّر المصدرُ العرضَ والطلب (قيس)
    # ‏D767: وقراءةُ الإغلاق بعد المزاد (ومهلتُها ربعُ ساعة لا ثانيةٌ: تُشاركها قراءةُ تاسي الدقيقةَ نفسَها) — والإقلاعُ يقرؤها بعد خمس دقائق
    _scheduler.add_job(job_saqr_sa_close, CronTrigger(day_of_week=TRADING_DAYS, hour=15, minute=25), id="saqr_sa_close", replace_existing=True,
                       misfire_grace_time=900, coalesce=True)
    # ‏D784: مسحُ الرسم للسوق كلِّه — السعوديُّ بعد إغلاقه (15:50)، والأمريكيُّ بعد إغلاقه (00:40 بتوقيت الرياض صيفاً وشتاءً: من الثلاثاء إلى السبت)
    _scheduler.add_job(job_chart_scan, CronTrigger(day_of_week=TRADING_DAYS, hour=15, minute=50), args=["sa"], id="chart_scan_sa",
                       replace_existing=True, misfire_grace_time=1800, coalesce=True, max_instances=1)
    _scheduler.add_job(job_chart_scan, CronTrigger(day_of_week="tue,wed,thu,fri,sat", hour=0, minute=40), args=["us"], id="chart_scan_us",
                       replace_existing=True, misfire_grace_time=1800, coalesce=True, max_instances=1)
    # ‏D571: المراجعةُ الأسبوعية — الخميسَ بعد آخر جلسة، وقبل مؤتمرات المساء
    _scheduler.add_job(job_advisor_weekly, CronTrigger(day_of_week="thu", hour=19, minute=15),
                       id="advisor_weekly_thu", replace_existing=True)
    # ‏D745: قسمُ الأبحاث — يقرأ صباحاً وعصراً، ويبني السياقَ ليلاً، ويكتب التقريرَ قبل الافتتاح أيامَ التداول
    _scheduler.add_job(job_research_ingest, CronTrigger(hour=8, minute=50), id="research_ingest_morning", replace_existing=True)
    _scheduler.add_job(job_research_ingest, CronTrigger(hour=15, minute=5), id="research_ingest_afternoon", replace_existing=True)
    _scheduler.add_job(job_research_night, CronTrigger(hour=2, minute=30), id="research_ingest_night", replace_existing=True)
    _scheduler.add_job(job_research_backfill, CronTrigger(hour=5, minute=10), id="research_backfill", replace_existing=True)
    # ‏D746 (بأمر المالك): «التقريرُ اليوميّ يجيني على تلغرام بعد ما يقفل السوق» — بعد مزاد الإغلاق والتداول على سعره (15:20)
    _scheduler.add_job(job_research_report, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=15, minute=40),
                       id="research_report_close", replace_existing=True)
    # ‏D902: جدولا التوزيعات المنتظمة والتملّك الأجنبي — بعد مزاد الإغلاق وقبل الكتابة، صفحةٌ لكلّ شركةٍ بثلاثٍ متزامنة
    _scheduler.add_job(job_report_stats, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=15, minute=14),
                       id="report_stats_close", replace_existing=True)
    # ‏D806: قراءةُ ما فشل قبل الكتابة، ثمّ محاولتان لما لم يُرسَل — الأخيرةُ ترسل
    _scheduler.add_job(job_research_ingest, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=15, minute=28),
                       id="research_ingest_retry", replace_existing=True)
    _scheduler.add_job(job_research_report_retry, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=16, minute=30),
                       id="research_report_retry", replace_existing=True)
    _scheduler.add_job(job_research_report_last, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=17, minute=30),
                       id="research_report_last", replace_existing=True)
    # ‏D581: قبل الافتتاح وبعد الإغلاق — والمخزَّنُ يعيش يوماً فيبقى جاهزاً بينهما
    _scheduler.add_job(job_stock_warm, CronTrigger(hour=8, minute=40), id="stock_warm_morning", replace_existing=True)
    _scheduler.add_job(job_stock_warm, CronTrigger(hour=16, minute=10), id="stock_warm_close", replace_existing=True)
    _scheduler.add_job(job_stock_warm, CronTrigger(hour=21, minute=30), id="stock_warm_evening", replace_existing=True)
    _scheduler.add_job(job_market_warm, CronTrigger(hour=6, minute=50), id="market_warm_dawn", replace_existing=True)
    # ‏D931 (المالك 2026-12-05: «احذف المستشار الآليّ»): رأيُ الطيار الآليّ وأوامرُ المستشار بعد الإغلاق لا تُبنى — كانت تغذّي تبويبَ
    # «المستشار» وحده (وإشعاراتِ أوامره)، فتستهلك حصّةَ الذكاء والذاكرة بلا قارئ. الدالّةُ وملفّاتُ بياناتها باقية؛ ومتابعةُ نصائح
    # صقر (‏advisor_watch) ومراجعتُه الأسبوعيّة على حالهما.
    _scheduler.add_job(job_library_wisdom, CronTrigger(hour=6, minute=40), id="library_wisdom_dawn", replace_existing=True)
    _scheduler.add_job(job_tadawul_financials, CronTrigger(hour=19, minute=50), id="tadawul_financials_night", replace_existing=True)
    _scheduler.add_job(job_close_digest, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=15, minute=35), id="close_digest", replace_existing=True)
    _scheduler.add_job(job_split_watch, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=10, minute=20), id="split_watch_am", replace_existing=True)
    _scheduler.add_job(job_split_watch, CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=15, minute=40), id="split_watch_pm", replace_existing=True)
    _scheduler.add_job(job_price_alerts, CronTrigger(minute="*"), id="price_alerts", replace_existing=True, max_instances=1, coalesce=True)   # ‏D995
    _scheduler.add_job(job_tasi_session, CronTrigger(day_of_week=TRADING_DAYS, hour=15, minute=25), id="tasi_session_close", replace_existing=True)
    _scheduler.add_job(job_forecasts, CronTrigger(minute=50), id="forecasts_hourly", replace_existing=True)
    _scheduler.add_job(job_analyst_opinions, CronTrigger(hour=20, minute=40), id="analyst_opinions_night", replace_existing=True)
    try:                                                      # وبعد الإقلاع إن لم يُجمع بعد — لا ينتظر التبويبُ ليلةً كاملة
        from datetime import datetime as _dt
        from apscheduler.triggers.date import DateTrigger
        from app.services.analyst_opinions import stored as _ops_stored
        if not _ops_stored():
            _scheduler.add_job(job_analyst_opinions, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=6), timezone=_RIYADH_TZ),
                               id="analyst_opinions_boot", replace_existing=True)
    except Exception as e:
        logger.error(f"آراءُ بيوت الخبرة/الإقلاع: {e}")
    # وبعد كلِّ إقلاعٍ بأربع دقائق: الإعادةُ تمحو ذاكرةَ الخادم، والمخزَّنُ في القرص لا يقرؤه خادمٌ يعمل —
    # قِيس أنّ تجهيزاً من عمليةٍ أخرى لا يصل الخادمَ الحيّ؛ فالخادمُ يُجهّز نفسَه
    from datetime import datetime as _dt
    from apscheduler.triggers.date import DateTrigger
    _scheduler.add_job(job_stock_warm, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=4), timezone=_RIYADH_TZ),
                       id="stock_warm_boot", replace_existing=True)
    _scheduler.add_job(job_saqr_sa_close, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=5), timezone=_RIYADH_TZ),
                       id="saqr_sa_close_boot", replace_existing=True, misfire_grace_time=900)
    _scheduler.add_job(job_saqr_levels, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=6), timezone=_RIYADH_TZ),
                       id="saqr_levels_boot", replace_existing=True, misfire_grace_time=1800)   # ‏D1104
    _scheduler.add_job(job_chart_scan_boot, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=9), timezone=_RIYADH_TZ),
                       id="chart_scan_boot", replace_existing=True, misfire_grace_time=1800)
    _scheduler.add_job(job_uoa_night, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=12), timezone=_RIYADH_TZ),
                       id="uoa_night_boot", replace_existing=True, misfire_grace_time=1800)   # ‏D1016: الماضي بعد الإقلاع لا بعد ليلة
    # ‏D833: صقرٌ يدرس ما لم يدرسه من كتب المكتبة بعد الإقلاع (بعد المسح) — لا ينتظر الفجر؛ والمدروسُ محفوظٌ فلا يُعاد
    _scheduler.add_job(job_library_wisdom, DateTrigger(run_date=_dt.now(_RIYADH_TZ) + timedelta(minutes=25), timezone=_RIYADH_TZ),
                       id="library_wisdom_boot", replace_existing=True, misfire_grace_time=3600)
    # ‏مهلةُ التأخّر الافتراضيةُ ثانيةٌ واحدة: الخادمُ بعد الإقلاع مشغولٌ بتجهيز الأسهم فتُفوَّت القراءةُ بصمت — قيس: نُشر ولم يُكتب النبض
    # ‏D580: مساءً بعد إغلاق السوق — إعلاناتُ النتائج تنزل نهاراً
    _scheduler.add_job(job_results_announcements, CronTrigger(hour=20, minute=20), id="results_announcements_evening",
                       replace_existing=True)
    # ‏D569: متابعةُ نصائح المستشار — بعد الإغلاق، ومساءً بعد إعلانات النتائج
    _scheduler.add_job(job_advisor_watch, CronTrigger(hour=15, minute=40), id="advisor_watch_close", replace_existing=True)
    _scheduler.add_job(job_advisor_watch, CronTrigger(hour=21, minute=10), id="advisor_watch_evening", replace_existing=True)
    # ‏D557 · D560: من منتصف الليل حتى السادسة والنصف كحدٍّ أقصى — والسوقُ مغلقٌ والخادمُ هادئ؛
    # وإن ضاقت الذاكرةُ لحظةَ حصاد XBRL انتظر ولم يتوقّف
    _scheduler.add_job(
        job_file_reader,
        CronTrigger(hour=0, minute=20),
        id="file_reader_night",
        replace_existing=True,
    )

    # البيتا القطاعية — أوّلَ جمعةٍ من كلّ شهرٍ فجراً (خاصيّةٌ بطيئةُ التغيّر).
    _scheduler.add_job(
        job_sector_betas,
        CronTrigger(day="1-7", day_of_week="fri", hour=3, minute=0),
        id="sector_betas_weekly",
        replace_existing=True,
    )

    # المعدَّلُ الخالي من المخاطر — الجمعةَ بعد مزامنة الدليل بنصف ساعة:
    # نفسُ المضيفِ ونفسُ الجلسةِ المسخَّنة، وعائدُ صكٍّ عشريٍّ لا يتحرّك
    # في اليوم حركةً تُغيّر تقييماً.
    # مسحةُ التقييم — بعد الإغلاق بساعةٍ ونصف في أيام التداول: القوائمُ
    # والأسعارُ مستقرّةٌ، ولا تُزاحم نبضَ السوق أثناء الجلسة (D387).
    _scheduler.add_job(
        job_valuation_sweep,
        CronTrigger(hour=17, minute=30, day_of_week=TRADING_DAYS),
        id="valuation_sweep_daily",
        replace_existing=True,
    )

    # ‏D638: سجلُّ التحقّق بعد المسحة بساعة وعشر دقائق، وتقريرُه أوّلَ كلّ شهر
    _scheduler.add_job(
        job_engine_ledger,
        CronTrigger(hour=18, minute=40, day_of_week=TRADING_DAYS),
        id="engine_ledger_daily",
        replace_existing=True,
    )
    _scheduler.add_job(
        job_engine_outcomes,
        CronTrigger(day=1, hour=9, minute=10),
        id="engine_outcomes_monthly",
        replace_existing=True,
    )

    _scheduler.add_job(
        job_risk_free,
        CronTrigger(day_of_week="fri", hour=4, minute=30),
        id="risk_free_weekly",
        replace_existing=True,
    )

    # Whole-market technical screener — weekdays at 16:00, after the movers
    # scan's last run and the Tadawul close, so SMA/RSI reflect the day's
    # final closes. One history call per company → daily, not intraday.
    _scheduler.add_job(
        job_compute_screener,
        CronTrigger(hour=16, minute=0, day_of_week=TRADING_DAYS),
        id="market_screener_daily",
        replace_existing=True,
    )
    # التحليل القطاعي — بعد الفرز بنصف ساعة (يقرأ نفس التواريخ المجلوبة).
    _scheduler.add_job(
        job_sector_analysis,
        CronTrigger(hour=16, minute=30, day_of_week=TRADING_DAYS),
        id="sector_analysis_daily",
        replace_existing=True,
    )

    # توزيعُ الأقران — بعد التحليل القطاعيّ، على المخزون لا على المصدر.
    _scheduler.add_job(
        job_peer_distribution,
        CronTrigger(hour=17, minute=0, day_of_week=TRADING_DAYS),
        id="peer_distribution_daily",
        replace_existing=True,
    )

    # AI analysis — weekdays at 18:00
    _scheduler.add_job(
        job_run_ai_analysis,
        CronTrigger(hour=18, day_of_week=TRADING_DAYS),
        id="ai_analysis",
        replace_existing=True,
    )

    # Daily report — weekdays at 20:00
    _scheduler.add_job(
        job_generate_daily_report,
        CronTrigger(hour=20, day_of_week=TRADING_DAYS),
        id="daily_report",
        replace_existing=True,
    )

    # Backup — daily at 02:00
    _scheduler.add_job(
        job_backup,
        CronTrigger(hour=2),
        id="backup",
        replace_existing=True,
    )

    # Housekeeping — weekly on Sunday at 03:00
    _scheduler.add_job(
        job_cleanup,
        CronTrigger(hour=3, day_of_week="sun"),
        id="log_cleanup",
        replace_existing=True,
    )

    # Daily portfolio snapshot — 15:30 (after Tadawul close, container-local time)
    _scheduler.add_job(
        job_daily_snapshot,
        CronTrigger(hour=15, minute=30),
        id="daily_snapshot",
        replace_existing=True,
    )

    # Precautionary portfolio data refresh — so prices/market values are never
    # left blank/stale waiting for the day's first visitor to trigger it.
    # ‏D928: 00:01 — الدقيقةُ الأولى من يوم الكاش. مفاتيحُ كاشات الذكاء (‏ai:opinion/eval/risk/report) ‏date.today()، وعمليةُ الخادم
    # بتوقيت الرياض (‏main.py يفرض ‏TZ=Asia/Riyadh قبل كلّ استيراد) فيومُ الكاش يبدأ منتصفَ ليل الرياض. (نقلَه ‏D926 إلى 03:10
    # ظنّاً أنّ الحاويةَ بالتوقيت العالميّ لأنّ ‏docker-compose بلا ‏TZ — وكشف سجلُّ الإقلاع على الخادم «إزاحة +3» فأُعيد.)
    _scheduler.add_job(
        job_daily_portfolio_refresh,
        CronTrigger(hour=0, minute=1),
        id="daily_portfolio_refresh",
        replace_existing=True,
    )
    # ‏D932: ما حرّرته بايثون يعود إلى النظام كلَّ عشر دقائق (الدقيقةُ الثالثة — بعيداً عن جولات الخمس والعشر)
    _scheduler.add_job(job_mem_trim, CronTrigger(minute="3-59/10"), id="mem_trim", replace_existing=True, max_instances=1, coalesce=True)
    # ‏D880: اتّصالاتُ الحسابات الخاملة (نصف ساعةٍ بلا طلب) تُغلق كلَّ عشر دقائق — الحسابُ الساكنُ لا يحجز ذاكرة
    _scheduler.add_job(
        job_idle_members,
        CronTrigger(minute="*/10"),
        id="idle_members",
        replace_existing=True,
    )
    # تنظيف كاش خفيف يومي (٠٠:٠٥) — يزيل المفاتيح المنتهية فقط، بعد تدوير مفاتيح
    # منتصف الليل المؤرّخة، فلا تتراكم في الذاكرة. لا مسح جماعي.
    _scheduler.add_job(
        job_cache_purge,
        CronTrigger(hour=0, minute=5),
        id="cache_purge",
        replace_existing=True,
    )

    # التحديث التلقائي الكامل بديل زر «تحديث بيانات المحفظة» اليدوي (أُزيل من
    # الإعدادات): نفس الدفعة (أسعار الحيازات + رأي الذكاء + المفكرة + تحليل
    # الذكاء + الحوكمة) تعمل ذاتياً قبل الافتتاح وبعد الإغلاق أيام التداول.
    # آمنة ضد الاستخدام الخاطئ بطبيعتها: كل طبقات الذكاء تُخزَّن 24 ساعة
    # والمفكرة ساعتين، فالتشغيل المتكرر في نفس النافذة لا يستهلك حصة إضافية.
    _scheduler.add_job(
        job_daily_portfolio_refresh,
        CronTrigger(hour=9, minute=20, day_of_week=TRADING_DAYS),
        id="portfolio_content_preopen",
        replace_existing=True,
    )
    _scheduler.add_job(
        job_daily_portfolio_refresh,
        CronTrigger(hour=15, minute=40, day_of_week=TRADING_DAYS),
        id="portfolio_content_postclose",
        replace_existing=True,
    )

    # مفكرة السوق الكاملة — دفعة RSS دوّارة كل ١٥ دقيقة (٧ص–١١م) تُغطّي كامل
    # السوق (~٣٩٩ شركة) كل ~٤ ساعات؛ مصدر مجاني لا يمسّ حصّة ياهو.
    _scheduler.add_job(
        job_market_calendar_rss,
        CronTrigger(minute="*/15", hour="7-23"),
        id="market_calendar_rss",
        replace_existing=True,
    )
    # المصدر الرسمي (تداول) — كل ٣٠ دقيقة (٧ص–١١م)، المصدر الأساسي للمفكرة.
    _scheduler.add_job(
        job_market_calendar_tadawul,
        CronTrigger(minute="*/30", hour="7-23"),
        id="market_calendar_tadawul",
        replace_existing=True,
    )
    # مسحة تواريخ التوزيعات المُهيكلة — مرّتان يومياً (محدودة الحصّة، دوّارة).
    _scheduler.add_job(
        job_market_calendar_dividends,
        CronTrigger(hour="8,16", minute=10),
        id="market_calendar_dividends",
        replace_existing=True,
    )
    # المسحة الليلية الشاملة للأساسيات (٣ فجراً) — تُكمل تغطية الفرز في ليلة.
    # قبل مسح المحرّكين (١٠ص) وقبل حساب الفرز (٤م) من اليوم نفسه.
    _scheduler.add_job(
        job_fundamentals_full,
        CronTrigger(hour=3, minute=0),
        id="fundamentals_full",
        replace_existing=True,
    )
    # مسحة تواريخ النتائج المالية القادمة — مرّتان يومياً (محدودة الحصّة، دوّارة).
    _scheduler.add_job(
        job_market_calendar_earnings,
        CronTrigger(hour="9,17", minute=20),
        id="market_calendar_earnings",
        replace_existing=True,
    )

    _scheduler.start()
    logger.info("✅ Scheduler started with 16 jobs.")


def stop_scheduler():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("🛑 Scheduler stopped.")


def get_scheduler():
    return _scheduler
