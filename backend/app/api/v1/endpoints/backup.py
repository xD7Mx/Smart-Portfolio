import io
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.background import BackgroundTask
from starlette.requests import ClientDisconnect

from app.core.database import get_db
from app.core.response import success_response
from app.core.auth import require_owner
from app.models.market import Backup
from app.services.backup_service import (build_download, write_backup_file, restore_dump,
                                         RESTORE_MAX_BYTES, restore_memory)

router = APIRouter()


@router.get("", dependencies=[Depends(require_owner)])
async def get_backups(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Backup).order_by(Backup.created_at.desc()).limit(10))
    items = result.scalars().all()
    return success_response(data=[{"id": b.id, "name": b.backup_name, "type": b.backup_type, "size": b.file_size, "created_at": b.created_at.isoformat() if b.created_at else None} for b in items])


@router.get("/download", dependencies=[Depends(require_owner)])
async def download_backup(db: AsyncSession = Depends(get_db)):
    """Build a full JSON snapshot of the portfolio's data and stream it back
    as a real, downloadable file — also records it in the backups list."""
    # نسخة التنزيل تُضمّن ملفات الكتب (PDF/الغلاف/النصّ) كي تعود المكتبة كاملة
    # عند الاستعادة على سيرفر جديد — بخلاف النسخ الليلية الخفيفة على القرص.
    # ‏D922 (التدقيق F-43): تتدفّق قطعةً قطعة بالصيغة نفسِها — لا تُبنى كلُّها في الذاكرة ولا تُضغط دفعةً تُوقف الخادم.
    body, checksum = await build_download(db)
    try:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        name = f"smart-portfolio-backup-{stamp}.json"
        db.add(Backup(backup_name=name, backup_type="FULL", file_size=body.size, checksum=checksum))
        await db.commit()
    except BaseException:
        body.close()
        raise

    return StreamingResponse(
        body,                                   # تكرارٌ متزامن ⇐ يُقرأ ويُرمَّز في خيطٍ جانبيّ لا في حلقة الأحداث
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Content-Length": str(body.size)},
        background=BackgroundTask(body.close),
    )


@router.post("/create")
async def create_backup(db: AsyncSession = Depends(get_db)):
    """Write a real backup file to the server's backup volume (same engine
    as the nightly 02:00 automatic backup) — no longer just a metadata row."""
    info = await write_backup_file(db)
    return success_response(message="Backup created.", data=info)


class _TooLarge(Exception):
    pass


def _mb(n: int) -> str:
    return f"{n / 1048576:,.0f}"


def _too_big(n: int) -> str:
    return (f"حجمُ الملفّ ({_mb(n)} م.ب) أكبرُ من حدّ الاستعادة ({_mb(RESTORE_MAX_BYTES)} م.ب) — لم يُلمس شيء"
            if n > RESTORE_MAX_BYTES else f"الملفّ أكبرُ من حدّ الاستعادة ({_mb(RESTORE_MAX_BYTES)} م.ب) — لم يُلمس شيء")


async def _read_dump(request: Request) -> dict:
    """‏D912 (التدقيق F-11) — قراءةُ ملفّ النسخة بعد الهويّة وبسقفٍ وبذاكرةٍ مقيسة.

    كان المعاملُ ‎`file: UploadFile = File(...)`‎ يجعل FastAPI يقرأ الرفعَ كلَّه إلى قرص الحاوية **قبل** فحص التوكن — ‏nginx يقبل
    هنا حتى 2 ج.ب — فأيُّ زائرٍ بلا حسابٍ يكتب ما شاء على قرص الخادم (قِيس: 64 م.ب تُقرأ كاملةً ثمّ 401). ثمّ ‎`await file.read()`‎
    و‎`json.loads`‎ يحملان الملفَّ ثلاثاً في الذاكرة (قِيس: 3.0× حجمِه) على خادمٍ ذاكرتُه كلُّها 2 ج.ب.
    الآن: لا معاملَ ملفٍّ فلا قراءةَ قبل الهويّة (‏require_owner)، والحجمُ المعلَن يُردّ قبل البايت الأوّل، والمقروءُ يُعدّ أثناء
    الرفع فيُقطع عند السقف، والذاكرةُ المتاحةُ تُقاس قبل التحليل، والتحليلُ من الملفّ المؤقّت مباشرةً (2.0× بدل 3.0×)."""
    cap = RESTORE_MAX_BYTES
    try:
        declared = int(request.headers.get("content-length") or 0)
    except ValueError:
        declared = 0
    if declared > cap:
        raise HTTPException(status_code=413, detail=_too_big(declared))
    seen = 0

    async def capped():
        nonlocal seen
        msg = await request.receive()
        if msg.get("type") == "http.request":
            seen += len(msg.get("body") or b"")
            if seen > cap:
                raise _TooLarge()
        return msg

    try:
        form = await Request(request.scope, capped).form(max_files=1, max_fields=4)
    except _TooLarge:
        raise HTTPException(status_code=413, detail=_too_big(seen))
    except (StarletteHTTPException, ClientDisconnect):
        raise HTTPException(status_code=400, detail="ملف النسخة الاحتياطية غير صالح أو انقطع رفعُه — لم يُلمس شيء")
    try:
        up = form.get("file")
        if up is None or isinstance(up, str) or not hasattr(up, "file"):
            raise HTTPException(status_code=400, detail="أرفق ملفَّ النسخة الاحتياطية")
        size = int(up.size or 0)
        ok, avail, need = restore_memory(size)
        if not ok:
            raise HTTPException(status_code=503, detail=(
                f"الذاكرةُ المتاحةُ على الخادم الآن ({_mb(avail or 0)} م.ب) لا تكفي لقراءة نسخةٍ بحجم {_mb(size)} م.ب "
                f"(تحتاج نحو {_mb(need)} م.ب) — لم يُلمس شيء. أعد المحاولة بعد قليل"))
        up.file.seek(0)
        text_in = io.TextIOWrapper(up.file, encoding="utf-8")
        try:
            dump = json.load(text_in)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise HTTPException(status_code=400, detail="ملف النسخة الاحتياطية غير صالح")
        finally:
            text_in.detach()
    finally:
        await form.close()
    if not isinstance(dump, dict):
        raise HTTPException(status_code=400, detail="ملف النسخة الاحتياطية غير صالح")
    return dump


@router.post("/restore", dependencies=[Depends(require_owner)])
async def restore_backup(request: Request, db: AsyncSession = Depends(get_db)):
    """Restore the portfolio's data from a JSON file produced by /download.
    Verifies the embedded checksum first (nothing is touched on failure),
    replaces all rows in one transaction, then resets the id sequences so
    the next insert can't collide with a restored primary key.
    ‏D912: الملفُّ يُقرأ بعد الهويّة وبسقفٍ وبذاكرةٍ مقيسة — ‏_read_dump."""
    dump = await _read_dump(request)

    try:
        await restore_dump(db, dump)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        await db.rollback()
        # ‏D894: التفصيلُ في السجلّ لا في الردّ — نصُّ الاستثناء الخام يكشف بنيةَ القاعدة
        from loguru import logger
        logger.exception(f"restore failed: {type(e).__name__}")
        raise HTTPException(status_code=400, detail="تعذّرت الاستعادة — لم يتغيّر شيء، والتفصيلُ في سجلّ الخادم")

    safety = dump.get("_safety_backup")
    return success_response(message="تمت استعادة البيانات بنجاح."
                            + (f" ونسخةُ ما كان قبلها محفوظة: {safety}" if safety else ""),
                            data={"safety_backup": safety})


@router.post("/factory-reset", dependencies=[Depends(require_owner)])
async def factory_reset_endpoint(payload: dict, db: AsyncSession = Depends(get_db)):
    """فورمات كامل: نسخة أمان تلقائية ثم مسح كل بيانات المستخدم وإعادة
    التطبيق لوضعه الأساسي. يتطلب إرسال {"confirm": "فورمات"} حرفياً —
    حاجز أخير ضد الاستدعاء الخاطئ. ملفات النسخ الاحتياطية تبقى سليمة
    وتُستعاد لاحقاً من شاشة الاستعادة."""
    if (payload or {}).get("confirm") != "فورمات":
        raise HTTPException(status_code=400, detail="أرسل كلمة التأكيد «فورمات» للمتابعة.")
    from app.services.backup_service import factory_reset
    try:
        result = await factory_reset(db)
    except Exception as e:
        await db.rollback()
        from loguru import logger
        logger.exception(f"factory reset failed: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="تعذّر الفورمات — التفصيلُ في سجلّ الخادم")
    return success_response(
        data=result,
        message="تمت إعادة الضبط. نسخة أمان محفوظة: " + result["safety_backup"],
    )
