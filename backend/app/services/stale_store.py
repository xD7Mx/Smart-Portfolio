"""‏D999: نسخُ الشموع الاحتياطيّة («stale») على القرص لا في الذاكرة.

قِيس على الخادم (‏mem_map_d999_probe، 2026-12-10): عمليّةُ الخلفيّة 898 م.ب مقيمة + 334 مبادَلة وذروتُها 1497 — ومخزنُ الذاكرة
المؤقّتة 186 م.ب منها 141 م.ب نسخٌ احتياطيّةٌ للشموع (‏bars:stale · 554 نسخة) تُحفظ لكلّ رمزٍ وإطارٍ يُجلب أربعةَ عشرَ يوماً،
فمسحةُ صقر والجلبُ المسبق للقائمة يملآنها بمئات الرموز، وتبقى كلُّها أجساماً حيّةً في الذاكرة وتُسلسَل مع المخزن كلّه في كلّ كتابة.
وهي لا تُقرأ إلّا حين يرفض المزوّدُ الطلب — فمكانُها القرص: ملفٌّ مضغوطٌ لكلّ مفتاح يُقرأ عند الحاجة وحدها.
"""
import gzip
import hashlib
import json
import os
import tempfile
import time

from loguru import logger

MAX_AGE = 14 * 24 * 3600          # عمرُ النسخة كما كان في المخزن
MIN_REWRITE = 20 * 60             # نسخةٌ أحدثُ من عشرين دقيقة لا تُعاد كتابتُها (الأساسُ اليوميُّ يتجدّد كلَّ خمس دقائق)
_PRUNE_EVERY = 6 * 3600
_pruned_at = 0.0


def _dir() -> str:
    return os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "bars_stale")


def _path(key: str) -> str:
    return os.path.join(_dir(), hashlib.sha1(key.encode("utf-8")).hexdigest() + ".json.gz")


def put(key: str, value) -> bool:
    """يكتب النسخةَ ذرّيّاً (ملفٌّ مؤقّتٌ ثمّ استبدال) — ويتركها إن كانت حديثة. ولا يرفع خطأً: النسخةُ احتياطٌ لا شرط."""
    p = _path(key)
    try:
        if time.time() - os.stat(p).st_mtime < MIN_REWRITE:
            return False
    except OSError:
        pass
    tmp = None
    try:
        os.makedirs(_dir(), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=_dir(), suffix=".tmp")
        with os.fdopen(fd, "wb") as fh:
            fh.write(gzip.compress(json.dumps({"k": key, "v": value}, ensure_ascii=False).encode("utf-8"), 5))
        os.replace(tmp, p)
        tmp = None
    except (OSError, TypeError, ValueError) as e:
        logger.debug(f"stale_store put {key}: {e}")
        return False
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    _maybe_prune()
    return True


def get(key: str, max_age: float = MAX_AGE):
    """النسخةُ إن وُجدت ولم يتجاوز عمرُها ‏max_age (أربعةَ عشرَ يوماً) — وإلّا ‏None."""
    p = _path(key)
    try:
        if time.time() - os.stat(p).st_mtime > max_age:
            return None
        with open(p, "rb") as fh:
            d = json.loads(gzip.decompress(fh.read()).decode("utf-8"))
    except (OSError, ValueError, EOFError):
        return None
    return d.get("v") if isinstance(d, dict) and d.get("k") == key else None


def prune(now: float | None = None) -> int:
    """يحذف ما تجاوز عمرَه من النسخ — ويُعيد عددَه."""
    now = now or time.time()
    n = 0
    try:
        names = os.listdir(_dir())
    except OSError:
        return 0
    for name in names:
        fp = os.path.join(_dir(), name)
        try:
            if now - os.stat(fp).st_mtime > MAX_AGE:
                os.unlink(fp)
                n += 1
        except OSError:
            pass
    return n


def _maybe_prune() -> None:
    global _pruned_at
    now = time.time()
    if now - _pruned_at >= _PRUNE_EVERY:
        _pruned_at = now
        prune(now)
