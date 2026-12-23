#!/usr/bin/env python3
"""‏D1080 — قيمةُ محفظة صقر الآن بأمر المالك (2026-12-17: «ارفعه إلى ألف»)، كبطاقة «قيمةُ المحفظة» في الإعدادات تماماً (‏D769):

    docker exec sp_backend python /app/scripts/ops/saqr_fund.py us:1000        (مهمّةُ ‏ops: ‏saqr_fund)

يمرّ بواجهة التطبيق نفسِها (‏POST /market/saqr/settings ‏{"equity_to": …}) فيكتب الدفترَ خادمُ التطبيق وحده تحت قفله. الفرقُ بين القيمة
المسمّاة وقيمة المحفظة الآن تمويلٌ يُضاف إلى النقد (أو يُسحب منه) ويُسجَّل في «التمويل» — فلا يتغيّر صافي الربح ولا المراكزُ ولا المغلقةُ
ولا الأوامر، والتجربةُ نفسُها تستمرّ. والتوكنُ للمالك قصيرُ العمر (خمسُ دقائق) يُبطَل بعد الطلب، ولا يُطبع.
"""
import asyncio
import os
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)

API = os.environ.get("SP_API", "http://localhost:8000")
OWNER_MAX = {"us": 5000.0, "own": 5000.0, "lab": 5000.0, "sa": 100000.0}   # حدُّ المالك نفسُه في «تجربةٌ جديدة» (‏D1020 · ‏D1061)
UA = "sp-ops/saqr-fund (D1080, owner request)"   # ترويسةُ HTTP لاتينيّةٌ وحدها — يظهر في «الجلسات» فيُعرف


def _brief(s: dict) -> str:
    return (f"القيمةُ {s.get('equity')} · رأسُ المال {s.get('capital')} · النقد {s.get('cash')} {s.get('ccy') or ''} · صافي الربح {s.get('pl')}"
            f" · مراكز {len(s.get('positions') or [])} · مغلقة {s.get('n_closed', len(s.get('closed') or []))}")


async def fund(client, market: str, amount: float) -> dict:
    """يقرأ الحالَ ثمّ يجعل قيمةَ المحفظة الآن ‏amount بتمويلٍ يُضاف إلى النقد — ويعيد (قبل، بعد). ‏client: ‏httpx.AsyncClient إلى واجهة التطبيق."""
    cap = OWNER_MAX.get(market, 5000.0)
    if not (10 <= amount <= cap):
        raise SystemExit(f"✘ القيمةُ المسمّاة خارج حدّ المالك (10…{cap:.0f}): {amount} — لم يتغيّر شيء")
    from app.core.auth import create_access_token
    tok = create_access_token(minutes=5)
    H = {"Authorization": f"Bearer {tok}", "User-Agent": UA}
    try:
        r0 = await client.get("/api/v1/market/saqr", params={"market": market}, headers=H)
        r0.raise_for_status()
        before = r0.json()["data"]
        r1 = await client.post("/api/v1/market/saqr/settings", json={"equity_to": amount, "market": market}, headers=H)
        if r1.status_code != 200:
            raise SystemExit(f"✘ رُفض الطلب ({r1.status_code}): {(r1.json() or {}).get('detail')} — لم يتغيّر شيء")
        return {"before": before, "after": r1.json()["data"], "amount": amount}
    finally:
        try:
            await client.post("/api/v1/auth/logout", headers=H)          # التوكنُ يُبطَل فوراً — لا يبقى صالحاً بعد المهمّة
        except Exception:                                             # noqa: BLE001
            pass


def verdict(res: dict) -> tuple[bool, str]:
    """القيمةُ الآن هي المسمّاة، وصافي الربح والمراكزُ والمغلقةُ والأوامرُ كما كانت."""
    b, a, amt = res["before"], res["after"], res["amount"]
    ok = (abs(float(a.get("equity") or 0) - amt) <= 0.5 and abs(float(a.get("pl") or 0) - float(b.get("pl") or 0)) <= 0.5
          and len(a.get("positions") or []) == len(b.get("positions") or []) and a.get("n_closed") == b.get("n_closed")
          and (a.get("settings") or {}) == (b.get("settings") or {}))
    return ok, (f"✔ قيمةُ المحفظة الآن {amt:,.0f} بتمويلٍ يُضاف إلى النقد — وصافي الربح والمراكزُ والأوامرُ كما هي" if ok
                else "✘ الحالُ بعدها لا يطابق المتوقَّع — يُراجَع")


async def main(market: str, amount: float) -> int:
    import httpx
    async with httpx.AsyncClient(base_url=API, timeout=60) as c:
        res = await fund(c, market, amount)
    print(f"قبل: {_brief(res['before'])}")
    print(f"بعد: {_brief(res['after'])}")
    ok, msg = verdict(res)
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lower()
    m, _, amt = arg.partition(":")
    if m not in ("us", "sa", "lab", "own") or not amt.isdigit():
        print("الصيغة: السوقُ ثمّ القيمةُ بعد نقطتين — us:1000 أو sa:50000")
        sys.exit(2)
    sys.exit(asyncio.run(main(m, float(amt))))
