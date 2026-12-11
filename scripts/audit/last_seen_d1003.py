#!/usr/bin/env python3
"""D1003 — آخرُ ظهورٍ في الحسابات (المالك 2026-12-11: «أضف ميزةَ آخرِ ظهورٍ في الحسابات: متّصل، غيرُ متّصل، آخرُ ظهورٍ قبل خمس دقائق»).

  ١ أحدثُ نشاطٍ لكلّ حسابٍ من جلساته (المفتاحُ اسمُه، و«owner» للمالك)، ويتجدّد مع كلّ طلبٍ موثَّق (‏touch)
  ٢ الجلسةُ المُنهاة أو المُستبدَلة لا تُحسب — الإنهاءُ يكتب وقتَه فيبدو صاحبُها متّصلاً وما فعل شيئاً
  ٣ قائمةُ الحسابات للمالك تحمل ‏last_seen لكلّ حساب (المالكُ بمفتاحه، والعضوُ باسمه) — والقائمةُ خلف ‏require_owner

    python3 scripts/audit/last_seen_d1003.py
"""
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
work = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = os.path.join(str(work), "lastgood.json")   # قبل أيّ استيرادٍ من التطبيق (‏audit_sandbox)
os.environ["SP_STATE_DIR"] = str(work)
os.chdir(work)                                                           # ملفُّ الجلسات بجوار auth.json في مجلّد العمل — لا الحقيقيّ
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:300] if detail else ''}")


try:
    from app.core import sessions as S
    assert str(work) in S._PATH, S._PATH
    now = time.time()
    S.open_session("j-owner", "1.1.1.1", "Mozilla/5.0 (iPhone)", expires_at=now + 3600, device_id="dev-o", user="owner")
    S.open_session("j-g1", "2.2.2.2", "Mozilla/5.0 (Windows NT 10.0)", expires_at=now + 3600, device_id="dev-g", user="guest1")
    S.open_session("j-g1b", "2.2.2.3", "Mozilla/5.0 (Android)", expires_at=now + 3600, device_id="dev-g2", user="guest1")
    S._load()["j-g1"]["last_seen"] = now - 600          # جهازٌ قبل عشر دقائق
    S._load()["j-g1b"]["last_seen"] = now - 300         # وآخرُ قبل خمس — الأحدثُ يغلب
    S._load()["j-owner"]["last_seen"] = now - 900
    S.touch("j-owner", "1.1.1.1", "Mozilla/5.0 (iPhone)", "dev-o")    # طلبٌ موثَّقٌ الآن
    m = S.last_seen_by_user()
    check(set(m) == {"owner", "guest1"} and abs(m["owner"] - now) <= 2 and abs(m["guest1"] - (now - 300)) <= 1,
          "١ أحدثُ نشاطٍ لكلّ حسابٍ من جلساته، ويتجدّد مع كلّ طلبٍ موثَّق", m)
    # ٢ — إنهاءُ جلسة g1b (يكتب وقتَه الآن) لا يجعله «متّصلاً»، والأقدمُ القائمةُ تبقى مرجعَه
    S.close_session("j-g1b")
    r = S._load().get("j-g1b") or {}
    m2 = S.last_seen_by_user()
    S.open_session("j-g1c", "2.2.2.2", "Mozilla/5.0 (Windows NT 10.0)", expires_at=now + 3600, device_id="dev-g", user="guest1")   # يستبدل j-g1
    S._load()["j-g1c"]["last_seen"] = now - 1200
    m3 = S.last_seen_by_user()
    check(bool(r.get("revoked")) and abs(m2.get("guest1", 0) - (now - 600)) <= 1 and abs(m3.get("guest1", 0) - (now - 1200)) <= 1,
          "٢ الجلسةُ المُنهاة والمُستبدَلة لا تُحسب ظهوراً", dict(revoked=r.get("revoked"), after_close=m2.get("guest1"), after_supersede=m3.get("guest1")))
except Exception as e:                                                   # noqa: BLE001
    check(False, "١–٢ ‏sessions.last_seen_by_user", f"{type(e).__name__}: {e}")

src = (ROOT / "backend/app/api/v1/endpoints/auth.py").read_text(encoding="utf-8")
blk = src[src.index('@router.get("/accounts", dependencies=[Depends(require_owner)])'):]
blk = blk[:blk.index("\n@router.")]
check("last_seen_by_user()" in blk and re.search(r'r\["last_seen"\]\s*=\s*seen\.get\("owner" if r\["role"\] == "owner" else r\["username"\]\)', blk) is not None,
      "٣ قائمةُ الحسابات (للمالك وحده) تحمل آخرَ ظهورٍ لكلّ حساب")
sys.exit(1 if fail else 0)
