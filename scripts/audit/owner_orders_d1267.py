#!/usr/bin/env python3
"""حارسُ D1267 — أوامرُ الخروج تتبع السعر، وأوامرُ المالك من «إدارة المركز» تعمل على صفقة المضاربة وتصل الوسيطَ من ساعتها.

المالك 2026-12-31: «أنهيت الصفقة بنفسي كالبارحة، أوامر الخروج التلقائية غير فعالة ولا تتحدث مع حركة السعر»، ثمّ «والأوامر في إدارة المركز متعطلة».
وقِيس عند الوسيط يومَها: متحرّكُه صعد من 2.06 إلى 2.64 والشاشةُ على 2.32 (وقفٌ أُودع عند 2.62 ولم يُرفع بعده)، و«الأوامر» تردّ كلَّ أمرٍ على صفقة المضاربة،
و«إغلاق» ينتظر دورةَ الدقيقة.

  ١ ما على البطاقة سعرُ الأمر القائم لدى الوسيط، ويتبع أعلى سعرٍ بلغه العقدُ دقيقةً بدقيقة في أمرٍ واحد
  ٢ هدفُ المالك ووقفُه بسعريهما: يقومان لدى الوسيط، وتقولهما البطاقةُ بعد قيامهما لا قبله، ولا تبدّلهما الإعدادات
  ٣ والوسيطُ ينفّذ الهدفَ وحدَه ساعةَ بلوغه، ويُقيَّد بسببه وسعره
  ٤ والمتحرّكُ بنسبته يعمل من ساعته، و«تلقائي» يعيدها إلى الإعدادات
  ٥ وما لا يصحّ يُردّ بسببه: هدفٌ دون السعر، ووقفٌ فوقه، ونسبةٌ خارج حدّها، وصفقةٌ يُباع عقدُها
  ٦ و«إغلاق» وكلُّ أمرٍ للمالك يُرسَل من فوره بلا انتظار الدقيقة، ولا يُحسب ذلك من دقائق الانتظار
  ٧ والواجهةُ: السطرُ من أوامر الوسيط، و«تلقائي» في التذكرة، والمهلةُ تكفي
"""
import asyncio
import copy  # noqa: F401 — يقرؤه الحسابُ الوهميُّ
import datetime as dt
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1267_")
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
_f, _d, _r = (src(f"scripts/audit/{x}.py") for x in ("flow_put_d1156", "day_d1232", "risk_d1236"))
spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0
exec(_f[_f.index("def check(ok"):_f.index("def walk(")] + _f[_f.index("class Account:"):_f.index("def run(A,")])
DAY, NEXT, FAR = "2026-12-14", "2026-12-15", "2026-12-18"
exec(_d[_d.index("# ══ السوقُ المصنوع ══"):_d.index("# ٣ العقد")])
exec(_d[_d.index("def spot_for("):_d.index("spot_for(r | ")])
exec(_r[_r.index("def opened("):_r.index("# ٢ النصيبُ")])
check, at, Account, go, book, opened, spot_for, SPOT, SIDE = (globals()[k] for k in ("check", "at", "Account", "go", "book", "opened", "spot_for", "SPOT", "SIDE"))
SIDE["rows"] = lambda hm: (32, 40, 5, 5)
rests = lambda A: {o["kind"]: o.get("lmt") if o["kind"] == "LMT" else o.get("stop") for o in A.orders}      # noqa: E731
row = lambda: DY.load()["rows"][0]                                     # noqa: E731


def move(A, x):
    A.bid = round(spot_for(row(), x), 2)


def setx(st, **k):
    return asyncio.run(T.set_orders(st["positions"][0]["id"], **k))


# ١ الشاشةُ تتبع السعر
A, st = opened()
p, fp = st["positions"][0], row()["bk"]["fill_px"]
seen = []
for i, x in enumerate((1.15, 1.23, 1.30, 1.42, 1.38, 1.53, 1.531, 1.45)):
    move(A, x)
    b = go(A, f"11:0{i}", f"11:0{i + 1}", st)["rows"][0]["bk"]
    A.trade()
    seen.append((round(b["hi"], 2), p["stop"], (p["kept"] or {}).get("px"), max(rests(A)["STP"], rests(A).get("TRAIL") or 0), round(max(b["hi"] - .5 * (b["hi"] - fp), .85 * b["hi"]) if b["hi"] >= 1.2 * fp - 1e-6 else fp * .5, 2)))
refs = {o["ref"] for o in A.log if o["kind"] == "STP"}
check(all(s[1] == s[3] and s[1] <= s[4] + .011 and s[1] >= s[4] / 1.012 - .011 for s in seen) and all(s[1] == s[2] for s in seen[1:]) and seen[0][2] is None and [s[1] for s in seen] == sorted(s[1] for s in seen) and seen[-1][1] > seen[2][1] * 1.1 and len(refs) == 1 and sum(o["kind"] == "STP" for o in A.orders) == 1
      and A.own == 1 and not A.cancelled, "١ الوقفُ على البطاقة سعرُ أمره لدى الوسيط، ويتبع أعلى سعرٍ دقيقةً بدقيقة في أمرٍ واحدٍ ولا ينزل", seen)

# ٢ هدفُ المالك ووقفُه
A, st = opened()
p, fp = st["positions"][0], row()["bk"]["fill_px"]
move(A, 1.3)
go(A, "11:00", "11:02", st)
auto = rests(A)
tk, sl = round(fp * 1.62, 2), round(fp * 1.12, 2)
setx(st, tp_px=tk, sl_px=sl)
quiet = (p["own"], p["held"], p["kept"], p["stop"], p["tp_px"], round(p["entry_px"] * (1 - p["cut"]), 2), round(p["entry_px"] * (1 + p["aim"]), 2))
go(A, "11:02", "11:04", st)
got, card = rests(A), (p["held"], p["kept"], p["stop"], p["tp_px"])
T.apply_settings(st, {"cut": 30, "trail": 10, "aim": 200})
go(A, "11:04", "11:06", st)
after = rests(A)
T.apply_settings(st, {"cut": None, "trail": None, "aim": None})
said = " ".join(p["why"])
tk2, sl2 = DY.step_of(tk, True), DY.step_of(sl)
check(set(auto) == {"STP", "TRAIL", "MKT"} and quiet == ({"take": tk2, "stop": sl2, "trail": None}, None, None, 0.0, None, sl2, tk2) and got == {"STP": sl2, "LMT": tk2, "MKT": None} and card == ({"stop": sl2, "take": tk2, "eod": True}, p["kept"], sl2, tk2) and p["kept"]["px"] == sl2 and after == got
      and f"أوامرك: الهدف {tk2:.2f}، الوقف {sl2:.2f}." in said and len({o["oca"] for o in A.orders}) == 1 and A.own == 1 and any("أوامر المالك على" in x["text"] for x in st["log"]), "٢ هدفُ المالك ووقفُه يقومان لدى الوسيط بسعريهما، وتقولهما البطاقةُ بعد قيامهما، ولا تبدّلهما الإعدادات", (auto, quiet, got, card, after, said[-120:]))

# ٣ الوسيطُ ينفّذ الهدف
A.bid = round(tk2 + .04, 2)
A.trade()
alone = (A.own, len(A.orders))
b, c = go(A, "11:20", "11:22", st)["rows"][0]["bk"], (st["closed"] or [{}])[0]
A2, st2 = opened()
asyncio.run(T.close_limit(st2["positions"][0]["id"], round(fp * 1.5, 2), "us"))
go(A2, "11:00", "11:02", st2)
lim = rests(A2).get("LMT")
A2.bid = round(lim + .02, 2)
A2.trade()
go(A2, "11:20", "11:22", st2)
c2 = (st2["closed"] or [{}])[0]
check(alone == (0, 0) and b["out"] == c.get("reason") == "take" and c["exit_px"] == A.bid >= tk2 and st["positions"] == [] and lim == DY.step_of(round(fp * 1.5, 2), True) and c2.get("reason") == "lmt" and c2["exit_px"] == A2.bid and A2.own == 0, "٣ والوسيطُ ينفّذ الهدفَ وسعرَ الإغلاق المحدَّد وحدَه والخادمُ متوقّف، ويُقيَّد بسببه وسعره", (alone, b.get("out"), c.get("exit_px"), lim, c2.get("reason")))

# ٤ المتحرّك، والعودةُ إلى الإعدادات
A, st = opened()
p, fp = st["positions"][0], row()["bk"]["fill_px"]
move(A, 1.15)
go(A, "11:00", "11:01", st)
past = row()["bk"]["hi"]
move(A, .9)
go(A, "11:01", "11:02", st)
setx(st, trail_pct=20)
go(A, "11:02", "11:04", st)
own, hi = rests(A), row()["bk"]["own_hi"]
shown = (p["held"] or {}).get("stop"), p["kept"]
setx(st)
back0 = p["own"]
go(A, "11:04", "11:06", st)
back = rests(A)
check(set(own) == {"STP", "TRAIL", "MKT"} and own["STP"] == DY.step_of(.8 * hi) and abs(own["TRAIL"] - .8 * hi) < .011 and .8 * hi < fp and hi < .85 * past and shown == (own["TRAIL"] if own["TRAIL"] > own["STP"] else own["STP"], None) and back0 is None and back == {"STP": DY.step_of(fp * .5), "MKT": None} and A.own == 1,
      "٤ والمتحرّكُ بنسبة المالك يعمل من ساعته ومن سعرها لا من قمّةٍ مضت، ولو كان دون ثمن الشراء (ولا يُقال «ربح محفوظ»)، و«تلقائي» يعيدها إلى الإعدادات", (own, hi, shown, back))

# ٥ ما لا يصحّ
said = {}
for k, v in {"هدفٌ دون السعر": {"tp_px": round(A.bid * .9, 2)}, "وقفٌ فوقه": {"sl_px": round(A.bid * 1.2, 2)}, "نسبةٌ واسعة": {"trail_pct": 80}, "وقفان": {"trail_pct": 15, "sl_px": 1.0}}.items():
    try:
        setx(st, **v)
        said[k] = None
    except ValueError as e:
        said[k] = str(e)
same = (p["own"], rests(A) == back)
asyncio.run(T.manual_close(p["id"], None, "us"))
flag = p["selling"]
try:
    setx(st, tp_px=9.0)
    late = None
except ValueError as e:
    late = str(e)
check(all(said.values()) and "السعر الآن" in said["هدفٌ دون السعر"] and "السعر الآن" in said["وقفٌ فوقه"] and same == (None, True) and flag and late == "بيع هذه الصفقة قيد التنفيذ.", "٥ وما لا يصحّ يُردّ بسببه ولا يغيّر شيئاً، ولا أمرَ على ما يُباع", (said, same, flag, late))

# ٦ من فوره
clock = [at(DAY, "11:06") + dt.timedelta(seconds=5)]
T._now = lambda: clock[0]
keep, n0, slept = asyncio.sleep, len(A.fills), []


async def nap(s):
    slept.append(s)
    clock[0] += dt.timedelta(seconds=s)
    A.now = clock[0]
    A.trade()
    await keep(0)
DY.asyncio.sleep = nap
try:
    asyncio.run(DY.hurry())
    took = (clock[0] - at(DAY, "11:06")).total_seconds() - 5
    first = (A.own, st["positions"], (st["closed"] or [{}])[0].get("reason"), took <= 20)
    A3, st3 = opened()
    T._now = lambda: clock[0]
    move(A3, 1.0)
    clock[0] = at(DAY, "11:10")
    setx(st3, tp_px=round(fp * 2, 2), sl_px=round(fp * .8, 2))
    A3.now, A = clock[0], A3
    asyncio.run(DY.hurry())
    A3.trade = lambda: None                                             # وسيطٌ يقبل ولم ينفّذ بعد
    move(A3, .79)
    asyncio.run(DY.hurry())
    grace = (row()["bk"].get("under"), row()["bk"]["state"], (st3["positions"][0]["held"] or {}).get("stop"))
finally:
    DY.asyncio.sleep = keep
ep = src("backend/app/api/v1/endpoints/market.py")
check(first == (0, [], "manual", True) and grace[0] == 1 and grace[1] == "exits" and grace[2] == DY.step_of(round(fp * .8, 2)) and ep.count("_day_now(") == 4 and "DY.soon()" in ep, "٦ الإغلاقُ وأوامرُ المالك تُرسَل من فورها، ولا تُحسب من دقائق الانتظار", (first, grace, slept, ep.count("_day_now(")))

# ٧ الواجهة
sp, of, api, deal = (src(f"frontend/src/{x}") for x in ("components/saqr/SaqrPortfolio.tsx", "components/saqr/OrderForm.tsx", "services/api.ts", "components/saqr/SaqrDeal.tsx"))
i = sp.index('data-role="sp-ord"')
line = sp[i:i + 900]
check("p.day ? <HeldOrders p={p} />" in line and 'data-role="sp-held"' in sp and "p.held" in sp and "p.own" in sp and "DAY_ATT" in of and '"تلقائي"' in of and api.count("{ timeout: 60000 }") >= 5 and "p.selling" in sp and "p.selling" in deal, "٧ السطرُ من أوامر الوسيط القائمة، و«تلقائي» في التذكرة، ومهلةُ الطلب تكفي", api.count("{ timeout: 60000 }"))

print("النتيجة: " + ("✔ سليم" if not fail else "✖ عيوب"))
sys.exit(1 if fail else 0)
