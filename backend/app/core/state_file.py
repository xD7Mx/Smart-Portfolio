"""‏D923 (التدقيق F-49): ملفّاتُ الحالة — دفاترُ صقر، ودفترُ توصيات الخيارات، وأوامرُ المستشار — قراءةٌ لا تمحو ما لم تقرأه.

كانت كلُّ قراءةٍ تفشل لأيّ سببٍ تعود بحالةٍ فارغة، ثمّ يكتبها الحفظُ التالي فوق الملفّ: ملفٌّ تالفٌ أو خطأُ قراءةٍ عابرٌ يمحو
الدفترَ كلَّه بصمت — ومعه ما في الملفّ نفسِه لغيره (أوامرُ المحافظ الأخرى، ودفاترُ الميزانيّات الأخرى). الآن:
  غائبٌ ⇒ الافتراضيّ (أوّلُ تشغيل)
  تالفٌ ⇒ يُنقل جانباً باسمٍ مؤرَّخٍ (‎<الملف>.unreadable-<الوقت>‎) لا يُكتب فوقه أبداً، ثمّ الافتراضيّ — ويُسجَّل خطأً
  خطأُ قراءةٍ عابر (قرصٌ أو صلاحيّةٌ أو ملفّاتٌ مفتوحةٌ كثيرة) ⇒ يُرفع كما هو فلا يُكتب شيءٌ بدل ما لم يُقرأ
والكتابةُ: ملفٌّ مؤقّتٌ يُغلق ويُثبَّت على القرص (‏fsync) ثمّ يحلّ محلّ الأصل ذرّيّاً.
"""
from __future__ import annotations

import json
import os
import time

from loguru import logger


def quarantine(path: str, why: BaseException | str) -> str | None:
    """ينقل ملفَّ حالةٍ لا يُقرأ جانباً ولا يمحوه — ويعيد اسمَه الجديد. إن تعذّر النقلُ رُفع الخطأ: لا كتابةَ فوق ما لم يُحفظ."""
    if not os.path.exists(path):
        return None
    dst = f"{path}.unreadable-{time.strftime('%Y%m%d-%H%M%S')}"
    n = 1
    while os.path.exists(dst):
        n += 1
        dst = f"{path}.unreadable-{time.strftime('%Y%m%d-%H%M%S')}-{n}"
    os.replace(path, dst)
    logger.error(f"ملفُّ حالةٍ لا يُقرأ ({type(why).__name__ if isinstance(why, BaseException) else why}) — نُقل جانباً كما هو: {dst}")
    return dst


def load_json(path: str, default=dict, expect: type = dict):
    """محتوى ملفّ الحالة، أو ‏default() إن غاب أو تلف (والتالفُ يُنقل جانباً). وخطأُ القراءة العابرُ يُرفع."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return default()
    except (ValueError, UnicodeDecodeError) as e:                 # ‏JSONDecodeError من ValueError
        quarantine(path, e)
        return default()
    if not isinstance(data, expect):
        quarantine(path, f"نوعٌ غيرُ متوقَّع: {type(data).__name__}")
        return default()
    return data


def save_json(path: str, obj) -> None:
    """كتابةٌ ذرّيّة: مؤقّتٌ يُغلق ويُثبَّت ثمّ يحلّ محلّ الأصل — فلا يبقى ملفٌّ نصفُ مكتوب ولا يضيع الأصلُ إن انقطع شيء."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
