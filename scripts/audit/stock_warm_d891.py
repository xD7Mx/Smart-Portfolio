#!/usr/bin/env python3
"""حارسُ D891: تجهيزُ صفحات الأسهم (‏D581) للسعوديّة وحدها — لا يُلصق ‏.SR برمزٍ أمريكيّ ولا بمؤشّرٍ ولا بعقد خيار.

قِيس 2026-12-03 في فحص صحّة الخادم بعد النشر: بعد الإقلاع بأربع دقائق طلب التطبيقُ من ياهو
‏QQQ.SR · ‏SPY.SR · ‏NVDA.SR · ‏^SPX.SR · ‏NIO271217P00003000.SR · ‏NIO.SR — فردّت كلُّها 429 (كثرةُ الطلبات).
السببُ الجذريّ: ‏stock_warm.targets() يجمع رموزَ المحافظ وقوائم المراقبة كلَّها، و‏warm_one() يمرّر كلّاً منها
إلى صفحة السهم السعوديّة بـ ‏f"{sym}.SR" — وكُتب يوم كانت القوائمُ سعوديّةً وحدها؛ ثمّ دخلت الأسهمُ الأمريكيّة
المحافظَ (‏D789) والرموزُ والعقودُ قوائمَ المراقبة (‏D781)، فصار كلُّ تجهيزٍ (الإقلاعُ وثلاثُ مرّاتٍ يومياً) يستنزف
حصّةَ ياهو بطلباتٍ لرموزٍ لا وجود لها، والحصّةُ نفسُها تقرأ منها بقيّةُ التطبيق.

  ١ ‏is_saudi: الأرقامُ (بـ ‏.SR أو دونها) سعوديّة، وما سواها لا
  ٢ ‏targets() على قاعدةٍ مزيَّفة فيها الصنفان: لا يعود إلا بالسعوديّ، ولا يُسأل عن اسمِ غيره
  ٣ ‏warm_one() برمزٍ أمريكيٍّ لا يستدعي محرّكاً واحداً — وبالسعوديّ يستدعيها كلَّها بـ ‏2222.SR

    python3 scripts/audit/stock_warm_d891.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


work = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = str(work / "lg.json")
os.environ["SP_STATE_DIR"] = str(work)
os.environ["JWT_SECRET"] = "d891-test"
os.environ.setdefault("DATABASE_URL", "postgresql://sp@/sp_d891x?host=/tmp&port=1")
sys.path.insert(0, str(B))
from app.services import stock_warm as W  # noqa: E402

# ١
SAUDI = ["2222", "2222.SR", "4330", " 1120 ", "1120.sr"]
OTHER = ["NVDA", "QQQ", "SPY", "^SPX", "NIO271217P00003000", "NIO", "^TASI.SR", "", None]
is_saudi = getattr(W, "is_saudi", None)
wrong = ([s for s in SAUDI if not is_saudi(s)] + [s for s in OTHER if is_saudi(s)]) if is_saudi else ["لا ‏is_saudi في الوحدة"]
check(not wrong, "١ ‏is_saudi: الأرقامُ سعوديّة (بـ ‏.SR أو دونها) — والأمريكيُّ والمؤشّرُ وعقدُ الخيار لا",
      f"خطأٌ في: {wrong}" if wrong else f"{len(SAUDI)} سعوديّة · {len(OTHER)} غيرُها")
_sa = is_saudi or (lambda x: str(x or "").strip().upper().removesuffix(".SR").isdigit())   # للحكم في ٢ وإن غاب


# ٢ قاعدةٌ مزيَّفة: المحافظُ والمراقبةُ بالصنفين، كما على الخادم
class _Res:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return list(self._rows)


asked: list = []


class _Db:
    async def execute(self, q):
        sql = str(q).lower()
        if "join holdings" in sql or "holdings." in sql:
            return _Res([("2222.SR", "أرامكو السعودية"), ("NVDA", "NVIDIA"), ("NIO", "NIO Inc")])
        if "from watchlist" in sql:
            return _Res([("QQQ",), ("NIO271217P00003000",), ("^SPX",), ("1120",), ("2222",)])
        params = q.compile().params
        asked.extend(v for v in params.values() for v in (v if isinstance(v, (list, tuple)) else [v]))
        return _Res([("1120.SR", "مصرف الراجحي")])

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


import app.core.database as DBM  # noqa: E402
DBM.AsyncSessionLocal = lambda: _Db()
got = asyncio.run(W.targets())
syms = [s for s, _ in got]
bad_asked = [a for a in asked if isinstance(a, str) and not _sa(a)]
check(syms == ["2222", "1120"] and dict(got).get("1120") == "مصرف الراجحي" and not bad_asked,
      "٢ ‏targets() لا يعود إلا بالسعوديّ من المحافظ والمراقبة — ولا يُسأل عن اسمِ رمزٍ ليس سعودياً",
      f"عاد {got} · سُئل عن {bad_asked or 'السعوديّ وحده'}")

# ٣ ‏warm_one: لا محرّكَ لرمزٍ ليس سعودياً، والسعوديُّ يمرّ على المحرّكات كلِّها بـ ‏.SR
calls: list = []


def _rec(label):
    async def f(*a, **k):
        calls.append((label, a[0] if a else None))
        return {}
    return f


import app.services.analysis as AN  # noqa: E402
from app.api.v1.endpoints import market as M  # noqa: E402
AN.analyze_company = _rec("company")
for fn in ("get_fair_value_models", "get_financial_health", "get_company_recommendations",
           "get_company_events", "get_company_dividends"):
    setattr(M, fn, _rec(fn))
r_us = asyncio.run(W.warm_one("NVDA", "NVIDIA"))
r_op = asyncio.run(W.warm_one("NIO271217P00003000"))
us_calls = list(calls)
calls.clear()
r_sa = asyncio.run(W.warm_one("2222.SR", "أرامكو السعودية"))
check(not us_calls and (r_us or {}).get("skipped") and (r_op or {}).get("skipped")
      and ("company", "2222.SR") in calls and len(calls) == 6 and all(v == "ok" for k, v in r_sa.items() if k != "s"),
      "٣ ‏warm_one: رمزٌ أمريكيٌّ أو عقدُ خيارٍ لا يستدعي محرّكاً — والسعوديُّ يمرّ على الستّة بـ ‏2222.SR",
      f"أمريكيّ: {us_calls or 'لا نداء'} · سعوديّ: {len(calls)} نداءً")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
