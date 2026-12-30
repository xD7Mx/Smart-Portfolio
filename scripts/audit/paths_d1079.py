#!/usr/bin/env python3
"""حارسُ D1079 — أفضلُ بدايةٍ لكلّ مسار (المالك 2026-12-17: «ضع أفضلَ سعرٍ ابتدائيٍّ لكلّ مسارٍ حتى لا نظلمَ المسارَ وقوّتَه…
اجعلها هجينة: البدايةُ من مبلغٍ صغيرٍ وحتى الوصول للسعر المناسب للمسار — فلا اختيارَ يلغي آخر»).

  ١ العرضُ يحمل رأسَ المال الذي يعمل عنده كلُّ مسارٍ بقوّته: التدفّقُ والفجوةُ 800$ (حدُّ الصفقة 200$ ربعُ المحفظة) يتدرّجان،
    وزخمُ الحجم 1,000$ وقاعدةُ الاتّجاه أربعةُ أضعاف حدّ صفقتها ينتظرانه — والقمّةُ السنويةُ في السعوديّ 10,000 ر.س تتدرّج
  ٢ المتدرّجُ يعمل دونه بحجمٍ مخفَّف (ربعُ المحفظة) ويبلغ حدَّه كاملاً عنده بالضبط — فلا يُمنع الصغير
  ٣ المنتظرُ يرفض الدخولَ دونه بالرقم نفسِه الذي يعرضه (لا رقمين لشيءٍ واحد)
  ٤ القمّةُ السنوية عند 10,000 ر.س خمسةُ مراكزَ بألفَي ريال، ودونه أربعةٌ بربع المحفظة
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1079_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T          # noqa: E402
from app.services import saqr_sa as SA             # noqa: E402
import app.services.uoa as UOA                     # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


# ١
us = T.fresh(250, True, "us")
us["settings"] = {"per_trade": 1500}
c = T.path_caps(us)
sa = T.path_caps(T.fresh(1000, True, "sa"))
v = T.view("us")
check(c == {"dip": {"full": 200.0, "mode": "scale"}, "rng": {"full": 95.0, "mode": "gate"}, "gap": {"full": 800.0, "mode": "scale"}, "vol": {"full": 1000.0, "mode": "gate"},
            "trend": {"full": 6000.0, "mode": "gate"}} and sa == {"hi52": {"full": 10000.0, "mode": "scale"}} and "path_caps" in v
      and T.path_caps({**us, "market": "lab"})["fwd"] == {"full": 800.0, "mode": "scale"},
      "١ الارتدادُ من 200$ (‏D1098)، والنطاقُ من 95$ (‏D1115)، والفجوةُ 800$ متدرّجة (ومثلُها التدفّقُ في محفظة التجارب، والمضاربةُ اليومية بلا رأس مالٍ تنتظره — ‏D1232)، والزخمُ 1,000$ والاتّجاهُ 6,000$ (حدُّه 1,500$) منتظران، والقمّةُ 10,000 ر.س — في العرض", str(c))

# ٢
small = [T.fwd_budget(e) for e in (200, 500, 799)]
check(small == [50.0, 125.0, 199.75] and T.fwd_budget(800) == 200.0 and T.fwd_budget(5000) == 200.0,
      "٢ دون 800$ يعمل بربع المحفظة (200$ ⇐ 50$ · 500$ ⇐ 125$)، وعند 800$ حدُّه كاملاً 200$ ثمّ يثبت", str(small))


# ٣
async def _regime():
    return "up"


async def _mok():
    return True, "up", 14.0


UOA.regime_now = _regime
T._market_ok = _mok
NOW = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)
lo = T.fresh(5999, True, "us")
lo["settings"] = {"per_trade": 1500, "trend": True}
asyncio.run(T._trend_hunt(lo, NOW))
tm = lo.get("trend_meta") or {}
lv = T.fresh(999, True, "us")
lv["settings"] = {"vol": True}
asyncio.run(T._vol_hunt(lv, datetime(2026, 12, 17, 20, 20, tzinfo=timezone.utc)))    # 15:20 نيويورك — نافذةُ الزخم
vm = lv.get("vol_meta") or {}
check(tm.get("small") == T.path_caps(lo)["trend"]["full"] == 6000.0 and vm.get("small") == T.path_caps(lv)["vol"]["full"]
      and T.path_caps(lv)["vol"]["full"] == T.VOL_BUDGET * 4,
      "٣ الاتّجاهُ دون 6,000$ يرفض بالرقم المعروض نفسِه، والزخمُ دون 1,000$ كذلك", f"trend={tm.get('small')} vol={vm.get('small')}")

# ٤
check(SA.tier(10000) == (0.20, 5) and SA.tier(9999) == (0.25, 4) and abs(0.20 * T.SA_HI52_FULL - 2000) < 1e-9,
      "٤ القمّةُ السنوية عند 10,000 ر.س خمسةُ مراكزَ بألفَي ريال، ودونه أربعةٌ بربع المحفظة", str(SA.tier(10000)))

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
