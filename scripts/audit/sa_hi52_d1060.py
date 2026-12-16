#!/usr/bin/env python3
"""حارسُ D1060 — مسارُ القمّة السنوية لصقر السعوديّ (المالك 2026-12-16: «طوّر صقرَ السعوديّ وأعطه المساراتِ الصحيحةَ الناجحة… رصانةً في الترشيح،
وبنفس تصميم صقر الأمريكيّ في تبويب الصفقات: ترشيحٌ ثمّ دخولٌ ثمّ خروج»).

  ١ الإشارة: السعرُ ≥ أعلى إغلاقٍ في 250 جلسةً قبل اليوم، ووسيطُ قيمة التداول في 60 جلسة ≥ 5 ملايين — وما دونهما لا إشارة
  ٢ الخروج: مرّةً في اليوم قربَ الإغلاق — وقفٌ متحرّكٌ 12٪ من أعلى سعرٍ بعد الدخول، أو 40 جلسة؛ وخارج النافذة لا شيء
  ٣ الدورة: مسارُ القمّة يوقف الصيدَ المعتاد، ومراكزُه تخرج بقاعدتها وحدها (لا وقفَ الصيد المعتاد ولا انقلابَ الخوارزمية)
  ٤ الإعداد ‏hi52 والعرض ‏hi52، والواجهة: «الصفقات» في السعوديّ بطاقاتُ المسار، و«الإعدادات» بطاقتُه بقياسه
"""
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1060_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_sa as A          # noqa: E402
from app.services import saqr_trader as T      # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


def bars(n, last=10.0, vol=1_000_000):
    return [{"date": f"2025-{1 + i // 28:02d}-{1 + i % 28:02d}"[:10] if i < 330 else "2026-12-01", "close": 9.0 + (i % 7) * 0.1, "volume": vol} for i in range(n - 1)] + \
           [{"date": "2026-12-15", "close": last, "volume": vol}]


B = bars(300, last=9.5)
hi = max(b["close"] for b in B[-250:])
s1 = A.hi52_signal(B, hi + 0.05, "2026-12-16")
s2 = A.hi52_signal(B, hi - 0.05, "2026-12-16")
s3 = A.hi52_signal(bars(300, last=9.5, vol=100_000), hi + 0.05, "2026-12-16")
s4 = A.hi52_signal(bars(200, last=9.5), 99.0, "2026-12-16")
check(s1 and s1["hi"] == round(hi, 2) and s2 is None and s3 is None and s4 is None,
      "١ الإشارة: فوق أعلى إغلاقٍ في سنةٍ بسيولة ≥ 5 ملايين ⇐ إشارة؛ ودونه أو بسيولةٍ أقلّ أو بتاريخٍ أقصر ⇐ لا", str(s1))

W = datetime(2026, 12, 16, 11, 20, tzinfo=timezone.utc)      # 14:20 بتوقيت الرياض — داخل النافذة
X = datetime(2026, 12, 16, 9, 0, tzinfo=timezone.utc)        # 12:00 — خارجها
p = {"entry_px": 10.0, "hi52_pk": 12.0, "held_n": 5}
r_out = A.hi52_exit(dict(p), 10.0, X)
p1 = dict(p); r_tr = A.hi52_exit(p1, 10.5, W)
p2 = dict(p); r_ok = A.hi52_exit(p2, 11.0, W); r_again = A.hi52_exit(p2, 9.0, W)
p3 = {"entry_px": 10.0, "hi52_pk": 10.0, "held_n": 39}; r_hold = A.hi52_exit(p3, 10.2, W)
check(r_out is None and r_tr and r_tr[0] == "trail" and r_ok is None and p2["held_n"] == 6 and r_again is None and r_hold and r_hold[0] == "hold"
      and p3["hi52_pk"] == 10.2,
      "٢ الخروج: وقفٌ 12٪ من أعلى سعر (10.5 ≤ 12×0.88) · ومرّةً في اليوم · و40 جلسة · وخارج النافذة لا شيء", f"{r_tr} · {r_hold}")

src = (ROOT / "backend/app/services/saqr_sa.py").read_text(encoding="utf-8")
check('pos = None if SQ.cfg(st).get("hi52") else await _hunt(st, now, snap, reg, g)' in src and "await _hi52_hunt(st, now, snap)" in src
      and 'if p.get("hi52"):' in src and src.index('if p.get("hi52"):') < src.index("SQ.trail(p, bid)", src.index("async def _review"))
      and 'p.update(auto=True, managed=True, hi52=True' in src,
      "٣ مسارُ القمّة يوقف الصيدَ المعتاد، ومراكزُه تخرج بقاعدتها وحدها قبل وقف الصيد المعتاد")

st = T.fresh(10000, True, "sa")
check(T.cfg(st).get("hi52") is True and T.cfg(T.fresh(5000, True, "us")).get("hi52") is None,
      "٥ ‏D1063 مسارُ القمّة السنوية مفعّلٌ تلقائياً في صقر السعوديّ (والأمريكيُّ بلا هذا المسار)")
st2 = T.fresh(10000, True, "sa"); T.apply_settings(st2, {"hi52": False})
check(T.cfg(st2).get("hi52") is False, "٥ب ‏D1063 وإيقافُ المالك يبقى إيقافاً")
done = T.apply_settings(st, {"hi52": True})
tsrc = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
desk = (ROOT / "frontend/src/components/saqr/SaqrDesk.tsx").read_text(encoding="utf-8")
paths = (ROOT / "frontend/src/components/saqr/SaqrPaths.tsx").read_text(encoding="utf-8")
check(T.cfg(st).get("hi52") is True and any("القمّة السنوية" in x for x in done) and '"hi52": st.get("hi52_meta")' in tsrc
      and '{tab === "opps" && sa && <SaqrPeak s={s} owner={owner} />}' in desk and 'k: "hi52"' in paths and 'market={sa ? "sa" : "us"}' in desk,
      "٤ الإعدادُ ‏hi52 والعرض، و«الصفقات» في السعوديّ بطاقاتُ المسار، و«الإعدادات» بطاقتُه بقياسه")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
