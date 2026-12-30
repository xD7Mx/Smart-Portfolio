#!/usr/bin/env python3
"""حارسُ D1247 — امتحانُ أوامر المضاربة اليومية لدى الوسيط (‏scripts/ops/ibkr_day_test.py) على وسيطٍ محاكى.

المالك 2026-12-30: «المهم أن يتقن صقر أوامر الوسيط بدقة، وجميع ما ربطناه به للوسيط، حتى لا نواجه مفاجآت».

  ١ بوسيطٍ سليم يجتاز الامتحانُ كاملاً بوقفيه، ولا يترك أمراً ولا عقداً
  ٢ وبوسيطٍ لا يقبل الوقف، أو لا ينفّذه، أو يترك أمراً بعده، يقول «لم يجتز» — ولا يترك مركزاً
  ٣ ولا يشتري والسوقُ مغلق، ولا مع صفقةٍ مفتوحة، ولا على غير التجريبيّ؛ ولا يمسّ دفترَ المضاربة
"""
import asyncio
import contextlib
import copy  # noqa: F401 — يقرؤه الحسابُ الوهميُّ
import datetime as dt
import importlib.util
import io
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1247_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import econ_calendar as EC        # noqa: E402
from app.services import market_side as MS          # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import saqr_day as DY             # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import uoa as U                   # noqa: E402

src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


BR = load("sp_bridge", "docker/ibgw/bridge.py")
_f, _d = (src(f"scripts/audit/{x}.py") for x in ("flow_put_d1156", "day_d1232"))
fail = 0
exec(_f[_f.index("def check(ok"):_f.index("def walk(")] + _f[_f.index("class Account:"):_f.index("def run(A,")])
DAY, NEXT, FAR = "2026-12-14", "2026-12-15", "2026-12-18"
exec(_d[_d.index("# ══ السوقُ المصنوع ══"):_d.index("# ٣ العقد")])
check, at, Account, book, SPOT, fresh_all = (globals()[k] for k in ("check", "at", "Account", "book", "SPOT", "fresh_all"))
REAL = asyncio.sleep


class Desk(Account):
    """وسيطٌ يبيع بسعر العقد على سعر أصله، ويردّ بيعَ ما ليس عنده، ويعدّ مراكزَه."""
    no = ()                                                            # أنواعٌ يرفضها
    deaf = False                                                       # يقبل الوقفَ ولا ينفّذه
    left = False                                                       # يترك أمراً لا يُلغى

    async def place(self, o):
        if o["kind"] in self.no:
            return None, "رفضه الوسيط"
        if o["side"] == "SELL" and int(o["qty"]) > self.own:
            return None, "بيعٌ يزيد على المملوك"
        return await super().place(o)

    def trade(self):
        if self.deaf:
            keep = [o for o in self.orders if o["kind"] in ("STP", "TRAIL")]
            self.orders = [o for o in self.orders if o not in keep]
            super().trade()
            self.orders += keep if self.own else []
        else:
            super().trade()

    async def snapshot(self, wait=30.0):
        s, e = await super().snapshot(wait)
        c = next((o for o in self.log if o["side"] == "BUY"), None)
        if self.left:
            s["orders"] += [{**o, "type": "MKT", "status": "PreSubmitted"} for o in self.log if o["kind"] == "MKT"][:1]
        return {**s, "paper": self.paper, "positions": [{"sec": "OPT", "sym": c["sym"], "expiry": c["expiry"], "strike": c["strike"], "right": c["right"], "qty": float(self.own)}] if c and self.own else []}, e
    paper = True


def trial(how="day", hm="11:00", busy=False, **kw):
    """(ما طبعه، أاجتاز؟، الحساب)."""
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    MS.load = lambda: {"date": DAY, "rows": [[hm, 32, 40, 5, 5, "call", 0]], "since": hm}
    if busy:
        DY.save({"rows": [{"id": "x", "bk": {"state": "exits"}}], "day": DAY, "why": None})
    A = Desk(ask=99.0)
    for k, v in kw.items():
        setattr(A, k, v)
    st, clock = book(2000.0), [at(DAY, hm)]
    T.load, T.save, T._now = lambda market="us": st, lambda s: None, lambda: clock[0]
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    t = load("day_test", "scripts/ops/ibkr_day_test.py")
    A.now = clock[0]
    mono = [0.0]

    async def sleep(s):
        clock[0] += dt.timedelta(seconds=s)
        mono[0] += s
        A.now = clock[0]
        A.trade()
        await REAL(0)
    pick = t.choose

    async def choose():
        r = await pick()
        if r:
            A.ask, A.bid = r["est"], round((await DY.price(r))[0], 2)
        return r
    t.choose, t.asyncio.sleep = choose, sleep
    t.time.monotonic, keep = lambda: mono[0], t.time.monotonic
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            asyncio.run(t.main(how))
    finally:
        asyncio.sleep, t.time.monotonic = REAL, keep
    return out.getvalue(), not t.fail, A


before = DY.load()
a, b = trial("day"), trial("trail")
steps = [sum(x.startswith(("✔", "✘")) for x in z[0].splitlines()) for z in (a, b)]
check(a[1] and b[1] and min(steps) >= 13 and all(not z[2].orders and z[2].own == 0 for z in (a, b)), "١ وسيطٌ سليم: يجتاز بوقف الخسارة وبالمتحرّك، ولا أمرَ ولا عقدَ بعده", (steps, "" if a[1] and b[1] else a[0] + b[0]))
kinds = [sorted({(o["side"], o["kind"]) for o in z[2].log}) for z in (a, b)]
check(all(k == [("BUY", "LMT"), ("SELL", "MKT"), ("SELL", "STP"), ("SELL", "TRAIL")] for k in kinds) and all(o["ref"].startswith("saqr:test:") for z in (a, b) for o in z[2].log), "١ب ومرّ بكلّ نوعٍ يرسله صقر، وبعلامة الامتحان وحدَها", kinds)
bad = {"يرفض الوقف": trial(no=("STP",)), "يرفض المتحرّك": trial("trail", no=("TRAIL",)), "لا ينفّذه": trial(deaf=True), "يترك أمراً": trial(left=True)}
check(all(not z[1] and "✘" in z[0] and z[2].own == 0 for z in bad.values()), "٢ ووسيطٌ يرفض أو لا ينفّذ أو يترك أمراً: لم يجتز، ولا مركزَ باقٍ", {k: (z[1], z[2].own) for k, z in bad.items()})
off = {"مغلق": trial(hm="08:00"), "آخر الجلسة": trial(hm="15:45"), "صفقةٌ مفتوحة": trial(busy=True), "ليس التجريبيّ": trial(paper=False)}
check(all(not z[1] and not z[2].log for z in off.values()), "٣ ولا يشتري والسوقُ مغلق، ولا مع صفقةٍ مفتوحة، ولا على غير التجريبيّ", {k: len(z[2].log) for k, z in off.items()})
y = src(".github/workflows/ops.yml")
trial("day")
check("DY.save" not in src("scripts/ops/ibkr_day_test.py") and DY.load()["rows"] == before["rows"] == [] and 'ibkr_day_test.py "$P"' in y and "climb|day|trail)" in y, "٣ب ولا يكتب دفترَ المضاربة، ومهمّتُه في الخادم")

print("\nالنتيجة:", "نظيف ✔" if not fail else "✖ عيوب")
sys.exit(fail)
