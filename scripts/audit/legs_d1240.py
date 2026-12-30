#!/usr/bin/env python3
"""حارسُ D1240 · D1241 — لكلّ عقدٍ هدفُه، وكلُّ رقمٍ في إدارة المخاطر يُعدَّل.

المالك 2026-12-30: «لو دخلنا بأكثر من عقد وقررت خروج اثنين بنسبة كذا وبقاء الثالث أو نسبة أرفعها لكل عقد»، و«اجعل الخيارات قابلة لتغير الرقم أو النسبة بزر».

  ١ ما بلغ هدفَه من العقود يُباع وحدَه، والباقي يبقى بوقفيه وبيعِه المؤجَّل بعدده — ولا يُعرض للبيع ما لا يُملك
  ٢ وما بقي يُباع بهدفه أو بوقفه المحفوظ لدى الوسيط أو آخرَ يومه، والنقدُ والنتيجةُ والعمولةُ مجموعُ ما بِيع
  ٣ وما لم يقبله الوسيطُ أو سقط قبل تنفيذه يعود إلى الصفقة، ولا يُباع عقدٌ مرّتين
  ٤ وتغييرُ هدف عقدٍ يتبعه المفتوح، وهدفُ الصفقة لعقودها كلِّها، والعقدُ الواحدُ بهدفها
  ٥ والإعدادُ: أيُّ رقمٍ بين حدّيه، وما خالف يُرفض ولا يغيّر شيئاً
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
_SB = tempfile.mkdtemp(prefix="sp_d1240_")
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
check, at, Plain, go, book, spot_for, SPOT, SIDE, fresh_all, radar = (globals()[k] for k in ("check", "at", "Account", "go", "book", "spot_for", "SPOT", "SIDE", "fresh_all", "radar"))
SIDE["rows"] = lambda hm: (32, 40, 5, 5)


class Account(Plain):
    """ولا يقبل بيعاً يتجاوز ما يملكه مع المعلَّق، كما في البوّابة: مجموعةُ الإلغاء مرّةً واحدة."""
    over, no = 0, ()

    async def place(self, o):
        if o["side"] == "SELL":
            g = {}
            for x in self.orders:
                if x["side"] == "SELL" and not (o.get("oca") and x["oca"] == o["oca"]):
                    g[x["oca"] or x["ref"]] = max(g.get(x["oca"] or x["ref"], 0), x["qty"])
            if self.own < o["qty"] + sum(g.values()):
                self.over += 1
                return None, "البيعُ يتجاوز ما يملكه الحساب"
            if any(k in o["ref"] for k in self.no):
                self.log.append(o)
                return None, "رفضته IBKR"
        return await super().place(o)


def opened(n=3, cap=1500.0, **kw):
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    A, st = Account(ask=99.0), book(cap, lots=n, **kw)
    d = go(A, "10:30", "10:42", st)
    A.ask = d["rows"][0]["ask"]
    A.bid = round(A.ask * .98, 2)
    go(A, "10:42", "10:44", st)
    return A, st, float(DY.load()["rows"][0]["bk"]["fill_px"])


def move(A, x):
    A.bid = round(spot_for(DY.load()["rows"][0], x), 2)


held = lambda A: sorted((o["kind"], int(o["qty"])) for o in A.orders)       # noqa: E731
bk = lambda: DY.load()["rows"][0]["bk"]                                       # noqa: E731
same = lambda st, b, cap=1500.0: round(sum(c["pl"] for c in st["closed"]), 2) == round(b["pl"], 2) and round(st["cash"], 2) == round(cap + b["pl"], 2) and round(sum(c["fee_in"] + c["fee_out"] for c in st["closed"]), 2) == round(b["fee_in"] + b["fee_out"], 2)      # noqa: E731

# ١ عقدان عند 30٪ والثالثُ مفتوح
A, st, fp = opened(legs=[30, 30, 0])
p = st["positions"][0]
start = (p["qty"], p["aim"], p["legs"], held(A))
move(A, 1.33)
go(A, "11:00", "11:01", st)
wait = held(A)                                                               # بيعُهما في طريقه، والثالثُ محفوظٌ وقفاه في الدقيقة نفسِها
go(A, "11:01", "11:04", st)
c, p = st["closed"][0], st["positions"][0]
check(start == (3, None, [[1, .3], [2, .3], [3, 0]], [("MKT", 3), ("STP", 3)]) and wait == [("MKT", 1), ("MKT", 2), ("STP", 1), ("TRAIL", 1)] and held(A) == [("MKT", 1), ("STP", 1), ("TRAIL", 1)] and A.own == 1 and A.over == 0
      and (c["qty"], c["reason"], c["exit_px"]) == (2, "take", A.bid) and (p["qty"], p["aim"], p["legs"]) == (1, 0, [[3, 0]]) and bk()["state"] == "exits" and len(st["closed"]) == 1 and round(c["cost"] + p["cost"], 2) == round(300 * fp + bk()["fee_in"], 2)
      and f"العدد: عقدان. {T.REASON_AR['take']}." in st["log"][0]["text"], "١ عقدان يُباعان عند هدفهما والثالثُ يبقى بوقفيه وبيعِه المؤجَّل بعدده، ولا يُعرض ما لا يُملك", (start, wait, held(A), A.over, c["qty"], c["pl"], st["log"][0]["text"]))
go(A, "11:04", "11:20", st)
check(len(st["closed"]) == 1 and A.own == 1 and sum(o["kind"] == "MKT" and o["qty"] == 2 for o in A.log) == 1, "١ب ولا يُباع ما بِيع مرّةً أخرى", (len(st["closed"]), A.own))

# ٢ الثالثُ: بوقفه لدى الوسيط، وآخرَ يومه، وبهدفٍ أعلى
A.bid = round(next(o["stop"] for o in A.orders if o["kind"] == "TRAIL") - .01, 2)
A.trade()
b = (go(A, "11:30", "11:33", st), bk())[1]
ends = {"وقف": (b["state"], st["closed"][0]["reason"], st["closed"][0]["qty"], st["closed"][0]["exit_px"] == A.bid, A.own, len(A.orders), same(st, b), st["positions"])}
A, st, fp = opened(legs=[30, 30, 0])
move(A, 1.33)
go(A, "11:00", "11:04", st)
b = (go(A, "15:49", "15:56", st), bk())[1]
ends["آخر اليوم"] = (b["state"], st["closed"][0]["reason"], st["closed"][0]["qty"], True, A.own, len(A.orders), same(st, b), st["positions"])
A, st, fp = opened(legs=[30, 60, 100], trail=0)
for t, x in (("11:00", 1.34), ("11:10", 1.65), ("11:20", 2.1)):
    move(A, x)
    go(A, t, t[:-1] + "5", st)
b = bk()
ends["ثلاثة"] = (b["state"], st["closed"][0]["reason"], st["closed"][0]["qty"], [c["exit_px"] for c in st["closed"]] == sorted((c["exit_px"] for c in st["closed"]), reverse=True), A.own, len(A.orders), same(st, b), st["positions"])
n3 = len(st["closed"])
A, st, fp = opened(legs=[30, 30, 0])
move(A, 1.33)
go(A, "11:00", "11:04", st)
SIDE["rows"] = lambda hm: (18, 40, -2, -1)
b = (go(A, "11:10", "11:15", st), bk())[1]
SIDE["rows"] = lambda hm: (32, 40, 5, 5)
ends["انقلاب"] = (b["state"], st["closed"][0]["reason"], st["closed"][0]["qty"], True, A.own, len(A.orders), same(st, b), st["positions"])
check(ends == {k: ("closed", w, 1, True, 0, 0, True, []) for k, w in (("وقف", "lock"), ("آخر اليوم", "eod"), ("ثلاثة", "take"), ("انقلاب", "flip"))} and n3 == 3, "٢ وما بقي يخرج بسببه، والنقدُ والنتيجةُ والعمولةُ مجموعُ ما بِيع في الموضعين", (ends, n3))

# ٣ رفضٌ وسقوط
A, st, fp = opened(legs=[30, 30, 0])
A.no = ("-x",)
move(A, 1.33)
go(A, "11:00", "11:10", st)
no = (sum("-x" in o["ref"] for o in A.log), A.own, held(A), st["positions"][0]["qty"], st["closed"])
A, st, fp = opened(legs=[30, 30, 0])
move(A, 1.33)
go(A, "11:00", "11:01", st)
A.orders = [o for o in A.orders if o["ref"] != bk()["parts"][0]["ref"]]         # سقط عند IBKR قبل تنفيذه
move(A, 1.2)
go(A, "11:01", "11:07", st)
drop = (A.own, bk()["parts"], held(A), st["closed"], st["positions"][0]["legs"])
move(A, 1.33)
go(A, "11:07", "11:10", st)
check(no == (3, 3, [("MKT", 3), ("STP", 3), ("TRAIL", 3)], 3, []) and drop[:4] == (3, [], [("MKT", 3), ("STP", 3), ("TRAIL", 3)], []) and len(drop[4]) == 3 and A.own == 1 and st["closed"][0]["qty"] == 2, "٣ ما رُفض ثلاثاً يبقى في الصفقة بوقفيه، وما سقط يعود إليها ثمّ يُباع مرّةً", (no, drop, A.own))
A, st, fp = opened(legs=[30, 30, 0])
move(A, 1.33)
go(A, "11:00", "11:01", st)
asyncio.run(T.manual_close(st["positions"][0]["id"], "us"))
b = (go(A, "11:01", "11:14", st), bk())[1]
check(b["state"] == "closed" and A.own == 0 and not A.orders and sum(c["qty"] for c in st["closed"]) == 3 and same(st, b), "٣ب وأمرُ المالك وبيعُ بعضها في طريقه: تُباع كلُّها مرّةً واحدة", (b["state"], A.own, [(c["qty"], c["reason"]) for c in st["closed"]]))

# ٤ التغييرُ والمفتوح
A, st, fp = opened()
p, was = st["positions"][0], (st["positions"][0]["aim"], [x[1] for x in st["positions"][0]["legs"]])
T.apply_settings(st, {"legs": [50, 50, 0]})
now1 = (p["aim"], p["legs"], DY.risk(st)["legs"], DY.risk(st)["gain"] == round(DY.risk(st)["amount"] / 3, 2))
move(A, 1.35)
go(A, "11:00", "11:04", st)
two = len(st["closed"])
T.apply_settings(st, {"legs": [30, 50, 0]})
go(A, "11:04", "11:08", st)
one = [c["qty"] for c in st["closed"]], st["positions"][0]["legs"], DY.risk(st)["legs"]
T.apply_settings(st, {"aim": 30})
all_ = (st["settings"]["legs"], st["positions"][0]["aim"])
b = (go(A, "11:08", "11:13", st), bk())[1]
check(was == (0, [0, 0, 0]) and now1 == (None, [[1, .5], [2, .5], [3, 0]], [[1, 50], [2, 50], [3, 0]], True) and two == 0 and one == ([1], [[2, .5], [3, 0]], [[2, 50], [3, 0]]) and all_ == (None, .3) and b["state"] == "closed" and A.own == 0 and same(st, b),
      "٤ وهدفُ كلّ عقدٍ يُغيَّر والصفقةُ مفتوحة، وهدفُ الصفقة لما بقي منها كلِّه", (was, now1, two, one, all_, b["state"]))
A, st, fp = opened(1, 400.0, legs=[30, 30])
move(A, 1.4)
go(A, "11:00", "11:04", st)
check(A.own == 1 and st["positions"][0]["legs"] is None and st["positions"][0]["aim"] == 0 and DY.risk(st)["legs"] is None, "٤ب والعقدُ الواحدُ بهدف الصفقة", st["positions"][0]["legs"])

# ٥ الإعداد
st, bad = book(), []
ok = T.apply_settings(st, {"size": 33, "cut": 12, "trail": 7, "aim": 135, "legs": [30, 0, 200]})
got = [st["settings"][k] for k in ("size", "cut", "trail", "aim", "legs")]
for x in ({"size": 0}, {"size": 101}, {"cut": 5}, {"cut": 95}, {"trail": 51}, {"trail": 4}, {"aim": 5}, {"aim": 501}, {"cut": "5.5"}, {"cut": True}, {"legs": [50]}, {"legs": [50] * 7}, {"legs": [50, None]}, {"legs": [50, 5]}, {"legs": 50}, {"legs": "50,50"}, {"legs": [50, True]}, {"legs": [[50], 0]}):
    try:
        T.apply_settings(st, x)
        bad.append(x)
    except ValueError:
        pass
check(ok == ["حجم الصفقة: 33%", "وقف الخسارة: 12%", "الوقف المتحرك: 7%", "الهدف: 135%", "هدف كل عقد: 30%، مفتوح، 200%"] and got == [33, 12, 7, 135, [30, 0, 200]] and not bad and [st["settings"][k] for k in ("size", "cut", "trail", "aim", "legs")] == got, "٥ أيُّ رقمٍ بين حدّيه يُقبل، وما خالف يُرفض ولا يغيّر شيئاً", (ok, bad))

# ٦ الواجهة
ui, step, deal, css = (src(f"frontend/src/{x}") for x in ("components/saqr/SaqrSettings.tsx", "components/common/Stepper.tsx", "components/saqr/SaqrDeal.tsx", "styles/globals.css"))
span = [f'k: "{k}"' in ui and f"min: {lo}, max: {hi}" in ui[ui.index(f'k: "{k}"'):][:90] for k, (lo, hi) in DY.SPAN.items()]
check(all(span) and f'k: "lots", name: "عدد العقود", min: 1, max: {DY.MOST}' in ui and "هدف كل عقد" in ui and "seg-btn" not in ui[ui.index("export function Risk"):ui.index("export default")] and "ChevronUp" in step and 'inputMode="numeric"' in step and "p.legs" in deal and ".stp-b" in css,
      "٦ والواجهةُ بحدود الخادم نفسِها: سهمان ورقمٌ يُكتب، ولكلّ عقدٍ سطرُه", span)

print("نظيف ✔" if not fail else f"عطبٌ في {fail} ✖")
sys.exit(1 if fail else 0)
