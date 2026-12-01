#!/usr/bin/env python3
"""كاشفُ «تعذّر جلبُ الشموع» (بلاغُ المالك 2026-12-02 00:31 بتوقيت الرياض، صورةُ NIO) — قارئٌ فقط.

    docker exec sp_backend python /app/scripts/audit/bars_now_probe.py

  ١ ردُّ الخادم الحيّ نفسِه الآن: الصحةُ وباب الشموع العامّ بزمنه.
  ٢ الشموعُ من المصدر لكلّ رمزٍ في قائمة المالك الأمريكية وإطار، بزمنها وعددها أو خطئها — وحصّةُ ياهو.
  ٣ حبساتُ حلقة الأحداث في الساعات الأخيرة (رقيبُ الحلقة · D843) والذاكرةُ المتاحة.
"""
import asyncio
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")


def http(path, t=20):
    t0 = time.time()
    try:
        with urllib.request.urlopen(f"http://localhost:8000{path}", timeout=t) as r:
            body = r.read()
            return r.status, len(body), time.time() - t0, body[:300]
    except urllib.error.HTTPError as e:
        return e.code, 0, time.time() - t0, e.read()[:300]
    except Exception as e:                                          # noqa: BLE001
        return type(e).__name__, 0, time.time() - t0, b""


print("══ ١ الخادمُ الحيّ")
for p in ("/api/v1/health", "/health", "/api/v1/market/history/NIO?tf=1d"):
    st, n, dt, body = http(p)
    print(f"  {p}: {st} · {n} بايت · {dt:.2f}ث" + (f" · {body[:160]!r}" if st != 200 else ""))


async def main():
    from app.services.market_data import market_service
    try:
        from app.services.usage_tracker import usage, can_call
        u = usage("yahoo")
        print("\n══ ٢ حصّةُ ياهو:", {k: u.get(k) for k in ("daily_used", "daily_limit", "minute_used", "minute_limit")}, "· يُسمح الآن:", can_call("yahoo"))
    except Exception as e:                                          # noqa: BLE001
        print("\n══ ٢ حصّةُ ياهو: تعذّرت قراءتُها", type(e).__name__)
    for s in ("NIO", "QQQ", "SPY", "NVDA", "^SPX", "ATR"):
        line = []
        for tf in ("1d", "1h", "1wk", "15m"):
            t0 = time.time()
            try:
                rows = await asyncio.wait_for(market_service.get_bars(s, tf), 40) or []
                line.append(f"{tf} {len(rows)}" + (f" (آخرُها {str(rows[-1]['date'])[:16]})" if rows else "") + f" {time.time() - t0:.1f}ث")
            except Exception as e:                                  # noqa: BLE001
                line.append(f"{tf} ✘ {type(e).__name__}: {str(e)[:80]} {time.time() - t0:.1f}ث")
        print(f"  {s}: " + " · ".join(line))

asyncio.run(main())

print("\n══ ٣ حبساتُ الحلقة في الساعات الستّ الأخيرة")
p = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "perf", "loop_stalls.json")
try:
    rows = json.load(open(p, encoding="utf-8"))
    since = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
    recent = [r for r in rows if str(r.get("at", "")) >= since[:19]]
    print(f"  {len(recent)} حبساً (من {len(rows)} مسجّلاً) · أطولُها {max([r.get('ms') or 0 for r in recent] or [0])}ms")
    for r in sorted(recent, key=lambda r: -(r.get("ms") or 0))[:6]:
        print(f"   {r['at']} · {r.get('ms')}ms · {' ← '.join((r.get('where') or [])[:3])}")
except Exception as e:                                              # noqa: BLE001
    print("  لا سجلّ:", type(e).__name__)
try:
    from app.services.tadawul_pdf import mem_available_mb
    print(f"  الذاكرةُ المتاحة: {mem_available_mb()} م.ب")
except Exception:                                                  # noqa: BLE001
    pass
