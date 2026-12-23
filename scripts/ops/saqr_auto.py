#!/usr/bin/env python3
"""‏D1023 — إيقافُ شراء صقر الآليّ أو تشغيلُه، بأمر المالك (2026-12-11: «حتى تثبت القاعدةُ الرابحة»).

    docker exec sp_backend python /app/scripts/ops/saqr_auto.py us:off        (مهمّةُ ‏ops: ‏saqr_auto)

يمرّ بواجهة التطبيق نفسِها (‏POST /market/saqr/settings ‏{"auto": …}) — كزرّ «أوقف التداول الآليّ» في لوحة صقر تماماً — فيكتب الدفترَ
خادمُ التطبيق وحده تحت قفله. لا يمسّ النقدَ ولا المراكزَ ولا بقيّةَ الأوامر؛ والمراكزُ القائمةُ (إن وُجدت) يديرها صقرٌ بوقفها وجنيها كما هي.
والتوكنُ للمالك قصيرُ العمر (خمسُ دقائق) يُبطَل بعد الطلب، ولا يُطبع.
"""
import asyncio
import os
import re
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)

API = os.environ.get("SP_API", "http://localhost:8000")
UA = "sp-ops/saqr-auto (D1023, owner request)"


async def set_auto(client, market: str, on) -> dict:
    """يقرأ الحالَ ثمّ يضبط الشراءَ الآليّ — ويعيد (قبل، بعد). ‏client: ‏httpx.AsyncClient إلى واجهة التطبيق."""
    from app.core.auth import create_access_token
    tok = create_access_token(minutes=5)
    H = {"Authorization": f"Bearer {tok}", "User-Agent": UA}
    try:
        r0 = await client.get("/api/v1/market/saqr", params={"market": market}, headers=H)
        r0.raise_for_status()
        before = r0.json()["data"]
        pt = None
        if isinstance(on, str) and on.startswith("trend="):            # ‏D1025: «us:trend=1500» — القاعدةُ مع حدّ الصفقة (المالك 2026-12-14)
            on, pt = "trend", int(on.split("=", 1)[1])
        body = ({"fwd": True} if on == "fwd" else {"fwd": False} if on == "fwd-off" else {"trend": True} if on == "trend"
                else {"trend": False} if on == "trend-off" else {"vol": True} if on == "vol"
                else {"vol": False} if on == "vol-off" else {on.split("-")[0]: "-" not in on} if on in ("gap", "gap-off", "back", "back-off") else {"auto": on})   # ‏D1131 · ‏D1132: ومسارُ الفجوة، والعودةُ في ليلةٍ واحدة
        if pt:
            body["per_trade"] = pt
        r1 = await client.post("/api/v1/market/saqr/settings", json={**body, "market": market}, headers=H)
        if r1.status_code != 200:
            raise SystemExit(f"✘ رُفض الطلب ({r1.status_code}): {(r1.json() or {}).get('detail')} — لم يتغيّر شيء")
        return {"before": before, "after": r1.json()["data"]}
    finally:
        try:
            await client.post("/api/v1/auth/logout", headers=H)
        except Exception:                                             # noqa: BLE001
            pass


async def main(market: str, on) -> int:
    import httpx
    async with httpx.AsyncClient(base_url=API, timeout=60) as c:
        res = await set_auto(c, market, on)
    b, a = res["before"], res["after"]
    sb, sa = b.get("settings") or {}, a.get("settings") or {}
    pt = int(on.split("=", 1)[1]) if isinstance(on, str) and on.startswith("trend=") else None
    on = "trend" if pt else on
    print(f"قبل: آليّ {sb.get('auto')} · أماميّ {sb.get('fwd')} · اتّجاه {sb.get('trend')} · زخم {sb.get('vol')} · فجوة {sb.get('gap')} · عودة {sb.get('back')} · حدُّ الصفقة {sb.get('per_trade')} · النقد {b.get('cash')} · مراكز {len(b.get('positions') or [])}")
    print(f"بعد: آليّ {sa.get('auto')} · أماميّ {sa.get('fwd')} · اتّجاه {sa.get('trend')} · زخم {sa.get('vol')} · فجوة {sa.get('gap')} · عودة {sa.get('back')} · حدُّ الصفقة {sa.get('per_trade')} · النقد {a.get('cash')} · مراكز {len(a.get('positions') or [])}")
    same = {k: v for k, v in sb.items() if k not in ("auto", "fwd", "trend", "vol", "gap", "back", "per_trade")} == {k: v for k, v in sa.items() if k not in ("auto", "fwd", "trend", "vol", "gap", "back", "per_trade")}
    same = same and (sa.get("per_trade") == pt if pt else sb.get("per_trade") == sa.get("per_trade")) and b.get("cash") == a.get("cash")
    if on == "vol":
        ok, msg = sa.get("vol") is True and not sa.get("auto") and same, "✔ زخمُ الحجم يعمل بجانب المسارين"
    elif on == "vol-off":
        ok, msg = not sa.get("vol") and same, "✔ زخمُ الحجم موقوف"
    elif on in ("gap", "gap-off", "back", "back-off"):
        k, want = on.split("-")[0], "-" not in on
        ok, msg = bool(sa.get(k)) is want and same, {"gap": "✔ مسارُ الفجوة: ", "back": "✔ العودةُ في ليلةٍ واحدة: "}[k] + ("تعمل" if want else "إيقاف")
    elif on == "trend":
        ok, msg = sa.get("trend") is True and not sa.get("auto") and not sa.get("fwd") and same, "✔ قاعدةُ الاتّجاه تعمل (والصيدُ المعتادُ والاختبارُ الأماميُّ موقوفان)"
    elif on == "trend-off":
        ok, msg = not sa.get("trend") and same, "✔ قاعدةُ الاتّجاه موقوفة"
    elif on == "fwd":
        ok, msg = sa.get("fwd") is True and sa.get("auto") is False and same, "✔ الاختبارُ الأماميّ يعمل (والصيدُ المعتادُ موقوف)"
    elif on == "fwd-off":
        ok, msg = not sa.get("fwd") and same, "✔ الاختبارُ الأماميّ موقوف"
    else:
        ok, msg = sa.get("auto") is on and same, "✔ الشراءُ الآليُّ " + ("يعمل" if on else "موقوف")
    print((msg + "، والنقدُ والمراكزُ وبقيّةُ الأوامر كما هي") if ok else "✘ الحالُ بعدها لا يطابق المتوقَّع — يُراجَع")
    return 0 if ok else 1


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lower()
    m, _, v = arg.partition(":")
    if m not in ("us", "sa", "lab", "own") or not (v in ("on", "off", "fwd", "fwd-off", "trend", "trend-off", "vol", "vol-off", "gap", "gap-off", "back", "back-off")
                                     or re.fullmatch(r"trend=\d{2,7}", v)):
        print("الصيغة: us:off · us:on · us:fwd · us:fwd-off · us:trend · us:trend-off · us:trend=1500 · us:vol · us:vol-off · us:gap · us:gap-off · us:back · us:back-off")
        sys.exit(2)
    sys.exit(asyncio.run(main(m, v if v.startswith(("fwd", "trend", "vol", "gap", "back")) else v == "on")))
