#!/usr/bin/env python3
"""حارسُ D1233 — عددُ العقود في الصفقة (المالك 2026-12-30: «ضع خيار لعدد العقود استطيع التحكم به وصقر يتحكم به للوسيط في الاعدادات كاعداد افتراضي»).

السوقُ المصنوعُ والحسابُ الوهميُّ وحدودُ البوّابة من حارس المضاربة (‏day_d1232)، ويُضاف إلى الحساب تنفيذُ بعض العقود دون بعض:

  ١ التلقائيُّ ما يسعه نصيبُ الصفقة بعمولته دون حدَّي البوّابة — ولا يتغيّر به العقدُ المختار
  ٢ وما حدّده المالكُ يُختار له عقدٌ يسع عددَه، وإلا فأقربُ عددٍ إليه، ولا يجاوز النصيبَ أبداً
  ٣ الشراءُ والبيعُ والقيدُ في محفظة صقر بالعدد نفسِه
  ٤ تنفيذُ بعض العقود: لا يبقى منها ما لا يُباع، ولا يُباع ما لا يُملك
  ٥ الإعدادُ: ما يُقبل وما يُرفض، ويبقى مع محفظةٍ جديدة، ولا يقرؤه الامتحانُ ولا غيرُه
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
_SB = tempfile.mkdtemp(prefix="sp_d1233_")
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
_f, _d = src("scripts/audit/flow_put_d1156.py"), src("scripts/audit/day_d1232.py")
spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0
exec(_f[_f.index("def check(ok"):_f.index("def walk(")] + _f[_f.index("class Account:"):_f.index("def run(A,")])
DAY, NEXT, FAR = "2026-12-14", "2026-12-15", "2026-12-18"
exec(_d[_d.index("# ══ السوقُ المصنوع ══"):_d.index("# ٣ العقد")])
exec(_d[_d.index("def spot_for("):_d.index("spot_for(r | ")])
check, at, Account, go, book, alert, radar, fresh_all, series, spot_for, SPOT, SIDE = (globals()[k] for k in ("check", "at", "Account", "go", "book", "alert", "radar", "fresh_all", "series", "spot_for", "SPOT", "SIDE"))
yes = lambda hm: (32, 40, 5, 5)                                        # noqa: E731
pick = lambda cash, n=1: asyncio.run(DY.pick("call", DAY, NEXT, cash, n))[0]      # noqa: E731
cost = lambda sym, k: round(next(DY.at_spot(c, r, 1)[1] for c in [series(sym, *SPOT[sym], SPOT["s"], NEXT)] for r in c["calls"] if r["strike"] == k), 2)      # noqa: E731

# ١ التلقائي
F = T.FEE
check([DY.most(1.0, 100.0), DY.most(1.0, 99.9), DY.most(1.0, 200 + F), DY.most(1.0, 200.0), DY.most(.3, 900.0), DY.most(4.0, 9000.0), DY.most(16.0, 9000.0)] == [1, 0, 2, 1, 6, 3, 0]
      and (DY.MOST, DY.CAP) == (BR.MAX_QTY, BR.MAX_NOTIONAL), "١ ما يسعه المبلغُ بعمولة كلّ عقد، دون حدَّي البوّابة: ستّةُ عقودٍ و1,500 دولار")
SPOT["NVDA"] = [120.0, 120.0]                                           # شركةٌ عقدُها أرخص
nv, spy = cost("NVDA", 120), cost("SPY", 702)
seen = alert("SPY", 702, "call", spy, 2e6), alert("NVDA", 120, "call", nv, 9e6)
move = {"SPY": .4, "NVDA": 2.0}
radar(*seen, own=move)
SIDE["rows"] = yes


def first(cap=250.0, **kw):
    """أوّلُ أمرٍ في يومٍ جهتُه شراء."""
    fresh_all()
    A, st = Account(ask=99.0), book(cap, **kw)
    d = go(A, "10:30", "10:42", st)
    return (d["rows"][0] if d["rows"] else None), A, st


rows = {}
for cap in (250.0, 700.0, 5000.0):
    r, A, st = first(cap)
    room = DY.money(st, A.now)
    rows[cap] = (r["symbol"], r["qty"], r["qty"] == DY.most(r["ask"], room), A.log[0]["qty"] == r["qty"], r["want"])
check(rows[250.0][:2] == ("SPY", 1) and 1 < rows[700.0][1] <= 6 and rows[700.0][0] == "SPY" and rows[5000.0][1] == 6 and all(x[2:] == (True, True, None) for x in rows.values()),
      "١ب والتلقائيُّ عقدٌ حتى يسع النصيبُ أكثر، والعقدُ المختارُ واحدٌ في كلّ حال", rows)

# ٢ ما حدّده المالك
one, two, six = (first(lots=n)[0] for n in (1, 2, 6))
c1, c2, c6 = pick(212.0), pick(212.0, 2), pick(212.0, 6)
check((one["symbol"], one["qty"]) == ("SPY", 1) and (two["symbol"], two["qty"], two["want"]) == ("NVDA", 2, 2) and c1["symbol"] == "SPY" and c2["symbol"] == "NVDA" and c2["n"] >= 2, "٢ العددُ يُختار له عقدٌ يسعه الرصيد: عقدان من الأرخص بدل عقدٍ من SPY",
      (one["symbol"], two["symbol"], c2["n"]))
check(six["symbol"] == "NVDA" and six["want"] == 6 and 1 < six["qty"] < 6 and six["qty"] == c6["n"] and 100 * six["ask"] * six["qty"] <= 212.5 and "العدد المحدد في الإعدادات: 6 عقود. والمشترى:" in " ".join(DY.reason(six)) and "العدد المحدد" not in " ".join(DY.reason(two)),
      "٢ب وما لا يسعه يُشترى أقربُ عددٍ إليه ويُقال ذلك، والنصيبُ لا يُجاوَز", (six["qty"], six["ask"]))
big, A, st = first(5000.0, lots=2)
check((big["symbol"], big["qty"]) == ("SPY", 2) and 2 < DY.most(big["ask"], DY.money(st, A.now)), "٢ج والعددُ المحدّدُ لا يُزاد عليه وإن اتّسع الرصيد", big["qty"])
radar()
fund = pick(240.0), pick(240.0, 2), pick(500.0, 2)
check([(x["symbol"], x["strike"]) for x in fund] == [("SPY", 700.0), ("QQQ", 602.0), ("SPY", 700.0)] and fund[0]["n"] == 1 and fund[1]["n"] >= 2 <= fund[2]["n"] and all(x["from"] == "fund" for x in fund), "٢د وبلا تنبيهٍ فأقربُ درجةٍ في SPY ثمّ QQQ تسع العدد", [(x["symbol"], x["strike"], x["n"]) for x in fund])

# ٣ العددُ في الموضعين
radar(seen[0], own=move)


def held(n=3, cls=Account, cap=700.0):
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0])
    A, st = cls(ask=99.0), book(cap, lots=n)
    d = go(A, "10:30", "10:42", st)
    A.ask = d["rows"][0]["ask"]
    A.bid = round(A.ask * .98, 2)
    return A, st, go(A, "10:42", "10:44", st)


A, st, d = held()
r, p, tx = d["rows"][0], st["positions"][0], [o for o in A.log if o["side"] == "SELL" and o["kind"] == "MKT"]
fp = r["bk"]["fill_px"]
check((r["qty"], r["bk"]["fill_qty"], p["qty"], A.own) == (3, 3, 3, 3) and [o["qty"] for o in tx] == [3] and round(st["cash"], 2) == round(700 - 300 * fp - r["bk"]["fee_in"], 2) and "العدد: 3 عقود." in st["log"][0]["text"],
      "٣ ثلاثةُ عقودٍ تُشترى ويُودع بيعُها ثلاثةً، وتُقيَّد ثلاثةً بنقدها", (st["cash"], st["log"][0]["text"]))
A.bid = round(spot_for(r, 1.6), 2)
go(A, "11:00", "11:02", st)
A.bid = round(spot_for(r, 1.2), 2)
b, c = go(A, "11:10", "11:13", st)["rows"][0]["bk"], (st["closed"] or [{}])[0]
check(b["state"] == "closed" and A.own == 0 and not A.orders and c["qty"] == 3 and round(c["pl"], 2) == round(b["pl"], 2) == round(300 * (b["exit_px"] - fp) - b["fee_in"] - b["fee_out"], 2) and round(st["cash"], 2) == round(700 + b["pl"], 2),
      "٣ب وتُباع الثلاثةُ معاً، والنتيجةُ واحدةٌ في الموضعين", b["pl"])

# ٤ بعضُ العقود


class Part(Account):
    """يُنفَّذ من الشراء واحدٌ، وواحدٌ بين اللقطة والإلغاء؛ ومن البيع المؤجَّل واحدٌ ثمّ ما يُرسل بعده كلُّه — ولا يُباع ما لا يُملك كما في البوّابة."""
    late = 1

    async def place(self, o):
        busy = sum(x["qty"] for x in self.orders if x["side"] == "SELL" and not (o.get("oca") and x["oca"] == o["oca"]))
        if o["side"] == "SELL" and o["qty"] + busy > self.own:
            self.log.append({**o, "refused": True})
            return None, "البيعُ يتجاوز ما يملكه الحساب"
        return await super().place(o)

    def hit(self, o, n, px):
        o["qty"] -= n
        self.own += n if o["side"] == "BUY" else -n
        self.fills.append({"sec": "OPT", "sym": o["sym"], "ref": o["ref"], "side": "BOT" if o["side"] == "BUY" else "SLD", "qty": float(n), "px": px, "fee": .65})

    def trade(self):
        for o in list(self.orders):
            mine = any(f["ref"] == o["ref"] for f in self.fills)
            if o["side"] == "BUY":
                if self.ask <= o["lmt"] and not mine:
                    self.hit(o, 1, self.ask)
            elif o["gat"] and self.now.astimezone(NY).strftime("%Y%m%d %H:%M:%S") >= o["gat"][:17]:
                if o["ref"].endswith(":tx"):
                    if not mine:
                        self.hit(o, 1, self.bid)
                else:
                    self.hit(o, o["qty"], round(self.bid - .1, 2))
                    self.orders = [x for x in self.orders if x is not o]

    async def cancel(self, prefix):
        for o in self.orders:
            if o["ref"] == prefix and o["side"] == "BUY" and self.late:
                self.hit(o, self.late, self.ask)
        return await super().cancel(prefix)


A, st, d = held(cls=Part)
mid = (d["rows"][0]["bk"]["state"], len(st["positions"]))
d = go(A, "10:44", "10:50", st)
r, p = d["rows"][0], (st["positions"] or [{}])[0]
check(mid == ("sent", 0) and A.own == 2 and r["bk"]["state"] == "exits" and r["bk"]["fill_qty"] == p.get("qty") == 2 and [o["qty"] for o in A.log if o["side"] == "SELL"] == [2, 2] and "والمشترى: عقدان" in " ".join(p["why"]),
      "٤ نُفّذ واحدٌ، وثانٍ بين اللقطة والإلغاء: العقدان في الدفتر ويُودع بيعُهما معاً", (mid, A.own, r["bk"].get("fill_qty")))
A.bid = 1.0
d = go(A, "15:49", "15:57", st)
b, c, outs = d["rows"][0]["bk"], (st["closed"] or [{}])[0], [(o["ref"].rsplit(":", 1)[1], o["qty"], o.get("refused", False)) for o in A.log if o["kind"] == "MKT"]
check(b["state"] == "closed" and A.own == 0 and outs == [("tx", 2, False), ("out", 1, False)] and b["exit_px"] == .95 and c.get("qty") == 2 and round(c["pl"], 2) == round(b["pl"], 2), "٤ب بِيع واحدٌ بالأمر المودَع والباقي بأمرٍ بعده، ولا يُطلب بيعُ ما بِيع، والسعرُ متوسّطُهما",
      (b["state"], outs, b.get("exit_px"), c.get("pl"), b.get("pl")))

# ٥ الإعداد
st = book()
said = [T.apply_settings(st, {"lots": n}) + [T.cfg(st)["lots"]] for n in (3, None, "2", 0)]
bad = []
for n in (7, -1, 2.5, True, "x"):
    try:
        T.apply_settings(st, {"lots": n})
        bad.append(n)
    except ValueError:
        pass
check([x[-1] for x in said] == [3, None, 2, None] and said[0][0] == "عدد العقود في الصفقة: 3 عقود" and "يحدده صقر" in said[1][0] and not bad and T.cfg(T.fresh(250.0, True, "us")).get("lots") is None, "٥ من 1 إلى 6 أو تلقائيّ، وما عداه يُرفض بسببه، والافتراضيُّ تلقائيّ", (said, bad))
for m, live in (("lab", False), ("own", False), ("us", True)):
    x = T.fresh(250.0, True, m if m != "own" else "us")
    x["market"] = m
    was = T.main_book
    T.main_book = (lambda s: True) if live else was
    try:
        T.apply_settings(x, {"lots": 2})
        bad.append((m, live))
    except ValueError:
        pass
    T.main_book = was
check(not bad, "٥ب ولا يُقبل لغير محفظة صقر المتّصلة بالحساب التجريبيّ", bad)
keep = src("backend/app/services/saqr_trader.py")
keep = keep[keep.index("def set_capital"):]
who = sorted(p.name for p in (ROOT / "backend/app").rglob("*.py") if '"lots"' in p.read_text(encoding="utf-8"))
check(who == ["saqr_day.py", "saqr_risk.py", "saqr_trader.py"] and '"settings"' in keep[:keep.index("\nasync def ", 20) if "\nasync def " in keep[20:] else 4000], "٥ج ولا يقرؤه إلا المضاربةُ اليومية — فالامتحانُ بعقوده كما هو — ويبقى مع محفظةٍ جديدة", who)
us, br, ui = src("frontend/src/components/saqr/SaqrUs.tsx"), src("frontend/src/components/saqr/SaqrBroker.tsx"), src("frontend/src/components/saqr/SaqrSettings.tsx")
check("owner && hasGuard(s!) && <Risk" in us and "!!owner && sq && hasGuard(sq) && <Risk s={sq} panel />" in br and 'k: "lots", name: "عدد العقود", min: 1, max: 6' in ui and 'marketApi.saqrSettings(x, "us")' in ui, "٥د وإعدادٌ واحدٌ في «الإعدادات» لمحفظة صقر ولحساب الوسيط")

print("\n" + ("✘ سقط الحارس" if fail else "✔ عددُ العقود: يحدّده صقر بما يسعه الرصيد أو المالكُ بعددٍ ثابت، ويُشترى ويُباع ويُقيَّد به."))
sys.exit(fail)
