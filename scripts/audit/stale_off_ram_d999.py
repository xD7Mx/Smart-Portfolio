#!/usr/bin/env python3
"""D999 — ذاكرةُ الخلفيّة 1.2 غ.ب (المالك 2026-12-10: «لا تنسَ ذلك، اعلمها الآن»).

قِيس على الخادم (‏mem_map_d999_probe): uvicorn ‏898 م.ب مقيمة + 334 مبادَلة وذروتُها 1497، ومخزنُ الذاكرة المؤقّتة 186 م.ب منها
141 م.ب نسخٌ احتياطيّةٌ للشموع (‏bars:stale · 554) تُحفظ أربعةَ عشرَ يوماً لكلّ رمزٍ وإطارٍ يُجلب وتعيش كلُّها في الذاكرة.

  ١ النسخةُ الاحتياطيّة تُكتب على القرص وتُقرأ منه (ذرّيّاً ومضغوطة)، ولا تُعاد كتابتُها وهي حديثة، والمنتهيةُ لا تُقرأ وتُحذف
  ٢ ‏get_bars يكتب نسختَه على القرص لا في الذاكرة، ويرجع إليها حين يرفض المزوّد — ولا مفتاحَ ‏bars:stale في المخزن
  ٣ ملفُّ المخزن القديم بنسخه لا تُحمَّل منه عند الإقلاع ولا تُدمج — وما سواها يُحمَّل كما كان
  ٤ ‏D1224: والتاريخُ اليوميُّ نسخةٌ واحدةٌ على القرص لا نسختان في الذاكرة — يُعاد يومَه بلا طلب، ويُطلب بعده، ويبقى متى رُفض

    python3 scripts/audit/stale_off_ram_d999.py
"""
import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
work = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = os.path.join(str(work), "lastgood.json")   # قبل أيّ استيرادٍ من التطبيق (‏audit_sandbox)
os.environ["SP_STATE_DIR"] = str(work)
os.chdir(work)
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:300] if detail else ''}")


# ── ١ ──
try:
    from app.services import stale_store as SS
    v = [{"date": "2026-12-01", "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10}] * 50
    w1 = SS.put("bars:stale:AAA:1d:v4", v)
    back = SS.get("bars:stale:AAA:1d:v4")
    w2 = SS.put("bars:stale:AAA:1d:v4", v[:3])                      # حديثةٌ ⇒ لا تُعاد كتابتُها
    p = SS._path("bars:stale:AAA:1d:v4")
    gz = p.endswith(".gz") and open(p, "rb").read(2) == b"\x1f\x8b"
    old = time.time() - SS.MAX_AGE - 60
    os.utime(p, (old, old))
    gone = SS.get("bars:stale:AAA:1d:v4") is None
    pruned = SS.prune()
    check(w1 and back == v and not w2 and gz and gone and pruned == 1 and not os.path.exists(p) and SS.get("nope") is None,
          "١ النسخةُ الاحتياطيّة على القرص مضغوطةً وتُقرأ منه، والحديثةُ لا تُعاد كتابتُها، والمنتهيةُ لا تُقرأ وتُحذف",
          dict(w1=w1, same=back == v, w2=w2, gz=gz, gone=gone, pruned=pruned))
except Exception as e:                                               # noqa: BLE001
    check(False, "١ مخزنُ النسخ الاحتياطيّة على القرص (‏services/stale_store)", f"{type(e).__name__}: {e}")

# ── ٢ ──
try:
    from app.services import cache, usage_tracker
    from app.services.market_data import YahooFinanceAdapter as YP

    rows = [{"date": f"2026-11-{d:02d}", "open": 10 + d, "high": 11 + d, "low": 9 + d, "close": 10.5 + d, "volume": 100} for d in range(1, 29)]
    state = {"ok": True}

    class _YP(YP):
        async def _fetch_chart_points(self, symbol, range_, interval):
            return list(rows) if state["ok"] else []

    yp = _YP()

    async def run():
        a = await yp.get_bars("ZZZ", "1d")
        for k in [k for k in list(cache._store) if k.startswith("bars:yahoo:")]:
            cache._store.pop(k, None)                               # انقضى المخبّأ
        state["ok"] = False                                         # والمزوّدُ يرفض
        b = await yp.get_bars("ZZZ", "1d")
        return a, b
    a, b = asyncio.run(run())
    in_ram = [k for k in cache._store if k.startswith("bars:stale:")]
    on_disk = os.listdir(work / "bars_stale") if (work / "bars_stale").exists() else []
    check(len(a) >= 20 and b == a and not in_ram and len(on_disk) >= 1,
          "٢ الشموعُ تُحفظ نسختُها الاحتياطيّة على القرص لا في الذاكرة، ويرجع إليها الرسمُ حين يرفض المزوّد",
          dict(first=len(a), fallback=len(b), same=b == a, in_ram=in_ram[:3], on_disk=len(on_disk)))
except Exception as e:                                               # noqa: BLE001
    check(False, "٢ ‏get_bars ونسختُه الاحتياطيّة", f"{type(e).__name__}: {e}")

# ── ٣ ──
try:
    import importlib
    from app.services import cache as C
    far = time.time() + 7 * 24 * 3600
    (work / "cache_store.json").write_text(json.dumps({"bars:stale:OLD:1d:v4": [far, [{"close": 1}] * 10],
                                                       "hist:yahoo:OLD:1y:v5": [far, [{"close": 1}] * 10], "hist:stale:OLD:1y": [far, [{"close": 1}] * 10],
                                                       "fvm:v44:KEEP": [far, {"fv": 1}]}), encoding="utf-8")
    C = importlib.reload(C)
    C._store.clear()
    C._load_disk()
    check(set(C._store) == {"fvm:v44:KEEP"},
          "٣ ملفُّ المخزن القديم: نسخُ الشموع الاحتياطيّة لا تُحمَّل عند الإقلاع، وما سواها يُحمَّل كما كان", sorted(C._store)[:5])
except Exception as e:                                               # noqa: BLE001
    check(False, "٣ تحميلُ المخزن عند الإقلاع", f"{type(e).__name__}: {e}")

# ── ٤ ──
try:
    n = {"get": 0}

    class _YH(YP):
        async def _fetch_chart_points(self, symbol, range_, interval):
            n["get"] += 1
            return [{**r, "close": r["close"] + n["get"]} for r in rows] if state["ok"] else []

    yh, state["ok"] = _YH(), True
    f = SS._path("hist:yahoo:HHH:1y:v5")

    async def hist():
        a = await yh.get_history("HHH", "1y")
        b = await yh.get_history("HHH", "1y")                       # في يومه ⇒ بلا طلب
        once, old = n["get"], time.time() - 25 * 3600
        os.utime(f, (old, old))
        c = await yh.get_history("HHH", "1y")                       # انقضى يومُه ⇒ يُطلب الجديد
        os.utime(f, (old, old))
        state["ok"] = False
        d = await yh.get_history("HHH", "1y")                       # والمصدرُ يرفض ⇒ آخرُ نسخة
        return once, a, b, c, d
    once, a, b, c, d = asyncio.run(hist())
    ram = [k for k in {**cache._store, **C._store} if str(k).startswith("hist:")]
    check(once == 1 and len(a) == len(rows) and a == b and c != a and d == c and not ram and os.path.exists(f),
          "٤ التاريخُ اليوميُّ نسخةٌ واحدةٌ على القرص: يُعاد يومَه بلا طلب، ويُطلب بعده، ويبقى متى رفض المصدر — ولا شيءَ منه في الذاكرة",
          dict(once=once, same=a == b, fresh=c != a, kept=d == c, ram=ram[:3]))
except Exception as e:                                               # noqa: BLE001
    check(False, "٤ ‏get_history ونسختُه الواحدة", f"{type(e).__name__}: {e}")

sys.exit(1 if fail else 0)
