#!/usr/bin/env python3
"""حارسُ D1265 (المالك 2026-12-31: «ظاهرٌ قبل الافتتاح والسوقُ مفتوح بدون توضيح التوقيت أو الوقت المتبقي») — حالُ السوق على الساعة لا على مصدرٍ متأخّر.

    ١ والمصدرُ متأخّرٌ ربعَ ساعة: «مفتوح» منذ الجرس لا بعده، و«مغلق» عند الإغلاق لا بعد ربع ساعة — في السوقين
    ٢ ويبقى مصدَّقاً فيما لا تعرفه الساعة: سوقٌ مغلقٌ يومَ عمل عطلةٌ — بعد مدّة تأخّره
    ٣ والجرسان مع كلّ حال: القادمُ الإغلاقُ والسوقُ مفتوح، والافتتاحُ الرسميُّ فيما سواه؛ والسابقُ معه ليمتلئ المؤقّتُ بينهما (والشاشةُ في radar_ui_d1222)
    ٤ وقرارُ صقر على حال الأسعار نفسِها كما كان، والشاشةُ وحدَها على الساعة

    python3 scripts/audit/session_clock_d1265.py
"""
import asyncio, os, pathlib, sys, tempfile   # noqa: E401
from datetime import datetime, timedelta, timezone
_SB = tempfile.mkdtemp()
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services import cache, live_quote as LQ, market_session as MS   # noqa: E402

fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


U = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)   # noqa: E731
shown = lambda f, t, live, tape=False: MS.reconcile(f(U(t)), live, "TradingView", tape, U(t))   # noqa: E731
us, sa = MS.us_session, MS.sa_session
a = [shown(us, t, live)["state"] for t, live in (("2026-12-31T14:30:00", "pre"), ("2026-12-31T14:42:00", "pre"), ("2026-12-31T21:05:00", "open"), ("2026-12-31T14:29:00", "pre"),
                                                 ("2027-01-05T01:05:00", "post"), ("2026-12-31T16:00:00", "open"))]
b = [shown(sa, t, live)["state"] for t, live in (("2026-12-31T07:05:00", "pre"), ("2026-12-31T07:05:00", "closed"), ("2026-12-31T12:05:00", "open"), ("2026-12-31T09:00:00", "open"))]
check(a == ["open", "open", "post", "pre", "closed", "open"] and b == ["open", "open", "auction", "open"],
      "١ «السوق مفتوح» منذ الجرس وإن قال المصدرُ المتأخّر «قبل الافتتاح»، ومغلقٌ عند الإغلاق وإن قال «مفتوح» — الأمريكيُّ و«تداول»", f"{a} · {b}")
c = [shown(us, "2026-12-30T16:00:00", "closed"), shown(sa, "2026-12-30T08:00:00", "closed"), shown(us, "2026-12-25T15:00:00", "closed")]
check([x["state"] for x in c] == ["holiday"] * 3 and c[0]["bell"] is None and c[2]["holiday"] == "عيد الميلاد" and c[2]["bell"],
      "٢ وسوقٌ مغلقٌ في ساعات عمله عطلةٌ يعلنها المصدر، ولا يُخترع لها موعدُ افتتاح", str([(x["state"], x["bell"]) for x in c]))
want = {"2026-12-31T13:00:00": ("pre", "2026-12-31T14:30:00"), "2026-12-31T15:00:00": ("open", "2026-12-31T21:00:00"), "2026-12-31T22:00:00": ("post", "2027-01-04T14:30:00"),
        "2027-01-02T12:00:00": ("closed", "2027-01-04T14:30:00"), "2026-12-24T16:00:00": ("open", "2026-12-24T18:00:00")}
got = {t: ((s := us(U(t)))["state"], (s["bell"] or "")[:19]) for t in want}
was = {t: (us(U(t))["since"] or "")[:16] for t in (*want, "2026-12-25T15:00:00")}
wsa = [(sa(U(t))["since"] or "")[:16] for t in ("2026-12-31T06:40:00", "2026-12-31T09:00:00", "2026-12-31T12:05:00", "2027-01-01T09:00:00")]
back = list(was.values()) == ["2026-12-30T21:00", "2026-12-31T14:30", "2026-12-31T21:00", "2026-12-31T21:00", "2026-12-24T14:30", "2026-12-24T18:00"] and wsa == ["2026-12-30T12:00", "2026-12-31T07:00", "2026-12-31T12:00", "2026-12-31T12:00"]
sg = {t: ((s := sa(U(t)))["state"], (s["bell"] or "")[:19]) for t in ("2026-12-31T06:40:00", "2026-12-31T09:00:00", "2026-12-31T12:05:00", "2027-01-01T09:00:00")}
check(got == want and back and list(sg.values()) == [("preopen", "2026-12-31T07:00:00"), ("open", "2026-12-31T12:00:00"), ("auction", "2027-01-03T07:00:00"), ("closed", "2027-01-03T07:00:00")],
      "٣ والجرسُ القادم: الإغلاقُ والسوقُ مفتوح (والمبكّرُ بوقته)، والافتتاحُ الرسميُّ التالي بعده وفي العطلة — والسابقُ معه، فبينهما يمتلئ المؤقّت", f"{got} · {sg} · {was} · {wsa}")


async def four():
    now = datetime.now(timezone.utc)
    z = lambda m: (now + timedelta(minutes=m)).isoformat(timespec="seconds")   # noqa: E731
    keep = MS.us_session, LQ.tv_scan
    MS.us_session = lambda n=None: MS._mk("us", "open", now + timedelta(hours=6), "", now + timedelta(hours=6), now - timedelta(minutes=12))

    async def scan(mkt, *_a, **_k):
        return {"x": {"close": 1, "current_session": "pre_market" if mkt == "america" else ""}}
    LQ.tv_scan = scan
    try:
        cache.set("live:sessions", None, 1)
        return (await LQ.sessions())["us"]["state"], (await LQ.clock())["us"], z(360)
    finally:
        MS.us_session, LQ.tv_scan = keep
tape, eye, bell = asyncio.run(four())
ep = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
eng = [(ROOT / "backend/app/services" / f).read_text(encoding="utf-8") for f in ("saqr_trader.py", "saqr_list.py", "option_picks.py")]
check(tape == "pre" and eye["state"] == "open" and eye["bell"] == bell and "success_response(await clock())" in ep and all("await sessions())" in s and "clock()" not in s for s in eng),
      "٤ بعد الجرس باثنتي عشرة دقيقة: الشاشةُ «مفتوح» بموعد إغلاقها، وصقرٌ على حال أسعاره المتأخّرة كما كان", f"{tape} · {eye['state']} · {eye['bell']}")
print(("FAIL" if fail else "PASS") + " D1265 — حالُ السوق على الساعة")
raise SystemExit(fail)
