#!/usr/bin/env python3
"""حارسُ D1107 — الحسابُ الأساسيُّ محميّاً بجانب محفظة التجارب (المالك 2026-12-22: «حافظ عليه من النزيف لأنّ المال حقيقيّ… وبإمكانك عملُ التجارب على محفظة صقر العادية»).

بوّابةٌ وهميّةٌ تكتب كلَّ نداءٍ يصل إلى الوسيط، وأمامها شيفرةُ صقر والوسيطِ الحقيقيّةُ بدفاترَ على القرص:

  ١ ختمُ الدفتر: ما كُتب قبل الختم فللتجريبيّ، ولا يُختم بالأساسيّ إلا ما بدأه المالك — ولو غاب الملفُّ أو تلف
  ٢ دفترُ التجريبيّ والبوّابةُ على الأساسيّ (والعكس): لا شراءَ ولا بيعَ ولا إلغاءَ ولا قراءةَ تنفيذٍ من أيّ طريق، والسببُ وخطوةُ حلّه يُقالان
  ٣ والأمرُ نفسُه مختومٌ: يردّه التطبيقُ ثمّ الوسيطُ متى خالف ختمُه الحساب
  ٤ بدءُ الأساسيّ: محفظةُ صقر كلُّها تصير محفظةَ التجارب بلا فقد سطر، ونسختُها في الأرشيف، والجديدةُ من صفرٍ بختمها — والترتيبُ الآمن: قراءةٌ فأوامرُ فبدء
  ٥ محفظةُ التجارب في يومٍ كامل: لا يصل منها إلى IBKR إلا قراءةُ الأسعار، والأساسيُّ وحده يُرسل أمرَه
  ٦ النطاقُ اليوميُّ فيها بعرض IBKR الحقيقيّ في وقته: ما بلغ حدَّه يُسجَّل به، وما لم يبلغه أو لم يصل يُقال — ولا سعرَ مخترعاً
  ٧ خطأُ إحداهما لا يمسّ الأخرى، والتجاربُ تتنحّى عن دقائق الحساب
  ٨ الخصوصية: محفظةُ التجارب للمالك وحده، والدروسُ وما يخرج من التطبيق يقرآنها لا الحسابَ الأساسيّ، ومهمّةُ البدء لا تطبع رقماً منه
  ٩ قراءةُ الأسعار في الوسيط: بلا أمرٍ ولو كان للقراءة، ولهذا العقد وحده، ولا سعرَ قديمٌ يُقرأ جديداً

    python3 scripts/audit/books_d1107.py
"""
import asyncio
import contextlib
import copy
import datetime as dt
import importlib.util
import io
import json
import math
import os
import re
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1107_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core import database as DB              # noqa: E402
from app.core import tenancy as TN               # noqa: E402
from app.core.config import settings             # noqa: E402
from app.services import advisor_memory as AM    # noqa: E402
from app.services import broker_drill as BD      # noqa: E402
from app.services import broker_ibkr as BK       # noqa: E402
from app.services import broker_mirror as BM     # noqa: E402
from app.services import econ_calendar as EC     # noqa: E402
from app.services import live_quote as LQ        # noqa: E402
from app.services import saqr_learn as SL        # noqa: E402
from app.services import saqr_range as RG        # noqa: E402
from app.services import saqr_spread as SS       # noqa: E402
from app.services import saqr_rebound as RB      # noqa: E402
from app.services import saqr_trader as T        # noqa: E402
from app.services import cache                   # noqa: E402


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


BR = mod("sp_bridge", "docker/ibgw/bridge.py")
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:420] if detail != '' else ''}")


# ══ البوّابةُ الوهميّة: حسابٌ واحدٌ خلف الوسيط، وكلُّ نداءٍ يُكتب بمن ناداه ══

class Gate:
    def __init__(self, mode="paper", cash=1000.0, **own):
        self.mode, self.cash, self.own = mode, cash, dict(own)
        self.calls, self.orders, self.fills, self.sent = [], [], [], []
        self.asks, self.sizes, self.type, self.err, self.up = {"C": .80, "P": .70}, {"C": 9, "P": 9}, 3, None, True

    async def get(self, path, _timeout):
        self.calls.append((WHO[0], path))
        if not self.up:
            return None, "تعذّر الوصولُ إلى وسيط IBKR"
        base = {"paper": self.mode == "paper", "account": "DU•••67" if self.mode == "paper" else "U•••21", "connected": True}
        if path == "/health":
            return base, None
        return {**base, "ccy": "USD", "positions": [{"sec": "STK", "sym": k, "qty": float(v), "mv": v * 54.0} for k, v in self.own.items() if v], "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills],
                "history": [], "summary": {"TotalCashValue": round(self.cash, 2), "SettledCash": round(self.cash, 2), "GrossPositionValue": sum(v * 54.0 for v in self.own.values())}}, None

    async def post(self, path, o, timeout=30.0):
        self.calls.append((WHO[0], path))
        if path == "/quotes":
            if self.err:
                return None, self.err
            legs, err = BR.check_quotes(o)
            return (None, err) if err else ({"at": "x", "quotes": [{**g, "bid": None, "ask": self.asks[g["right"]], "bid_size": 1.0, "ask_size": self.sizes[g["right"]], "last": None, "type": self.type} for g in legs]}, None)
        if path == "/cancel":
            self.orders = [x for x in self.orders if not x["ref"].startswith(o["prefix"])]
            return {"cancelled": 1}, None
        q, err = BR.check_order(o)
        if err:
            return None, err
        self.sent.append(dict(o))
        self.orders.append(dict(o))
        return {"ref": o["ref"], "status": "PreSubmitted", "again": False}, None

    def close(self, px, fee=0.35):
        """مزادُ الإغلاق."""
        for o in self.orders:
            if o["kind"] == "LOC" and (px <= o["lmt"] if o["side"] == "BUY" else px >= o["lmt"]):
                s = 1 if o["side"] == "BUY" else -1
                self.own[o["sym"]] = self.own.get(o["sym"], 0) + s * o["qty"]
                self.cash -= s * o["qty"] * px + fee
                self.fills.append({"sec": "STK", "sym": o["sym"], "ref": o["ref"], "side": "BOT" if s > 0 else "SLD", "qty": float(o["qty"]), "px": px, "fee": fee})
        self.orders = []


WHO, BOX = ["us"], {"state": "open", "bid": 54.0}
G = [Gate()]
BK._get = lambda path, timeout: G[0].get(path, timeout)
BK._post = lambda path, o, timeout=30.0: G[0].post(path, o, timeout)
BR.live = lambda: G[0].mode == "live"


def link(mode, orders="yes", token="t0k", **kw):
    """المالكُ ربط هذا الحساب."""
    settings.IBKR_BRIDGE_TOKEN, settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = token, mode, orders
    G[0] = Gate(mode, **kw)
    return G[0]


# ══ السوق ══
DAYS, d = [], dt.date(2026, 12, 21)
while len(DAYS) < 260:
    if d.weekday() < 5:
        DAYS.append(d.isoformat())
    d -= dt.timedelta(days=1)
DAYS = DAYS[::-1]
FALL = [300 - i * 0.5 for i in range(260)]
CL = [6000 + i * 5.0 for i in range(260)]


def at(day, hh, mm, ss=0):
    return dt.datetime(2026, 12, day, hh, mm, ss, tzinfo=NY)


def feed(day=22, k=1.0, drop=-12.0):
    extra = [x for x in ("2026-12-22", "2026-12-23") if x < f"2026-12-{day}"]
    cl = FALL + [FALL[-1] - 12.0] * len(extra)
    px, f = cl[-1] + drop, round(54.19 * k, 2)
    return {i: {"dates": DAYS + extra, "closes": cl, "px": px if i == "QQQ" else cl[-1] + 6, "seen": px, "fund": fd, "bid": f, "ask": f, "last": f, "fund_prev": None} for i, fd in RB.PAIRS}


async def _rd(now):
    return BOX["dip"], ""


async def _cpx(q, now):
    return BOX.get("px")


async def _rg(now, end=None):
    return BOX.get("rng"), BOX.get("rng_err", "لا قراءة")


async def _idx(day, end, now):
    return BOX.get("idx")


async def _quote(p):
    return BOX["bid"], BOX["bid"] + 0.02, BOX["bid"], 999


async def _sessions():
    return {"us": {"state": BOX["state"], "label": "مفتوح"}, "sa": {"state": "closed"}}


async def _none(*_a, **_k):
    return []
TOLD = []


async def _notify(title, body, *_a, **_k):
    TOLD.append(title)


async def nap(_s):
    return None
RG.PAIR = False                                    # ‏D1139: دفاترُ المحافظ بالعقد اليوميّ — وبالعقدين معاً في ‏pair_d1139.py
RB.read, RB.close_px, RG.read, RG.close_of, T.quote_position = _rd, _cpx, _rg, _idx, _quote
LQ.sessions, EC.raw_week, AM.notify = _sessions, _none, _notify
BM.asyncio = NS(sleep=nap)
BD.tick_real = BD.tick


def go(coro, now, who="us"):
    T._now = lambda: now.astimezone(UTC)
    WHO[0] = who
    try:
        return asyncio.run(coro)
    finally:
        WHO[0] = "us"


def raw(name="ledger.json"):
    p = Path(_SB) / "saqr" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def put(st, name="ledger.json"):
    p = Path(_SB) / "saqr"
    p.mkdir(parents=True, exist_ok=True)
    (p / name).write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def wipe():
    for f in (Path(_SB) / "saqr").glob("*.json*"):
        f.unlink()
    for f in (Path(_SB) / "saqr" / "archive").glob("*"):
        f.unlink()
    drill_done()


OWN = "ledger_saqr.json"                                           # ‏D1133: محفظةُ صقر متى بدأ الحسابُ الأساسيُّ دفترَه


def drill_done(done="2026-12-20T21:00:00+00:00"):
    """‏D1133: مسارُ الارتداد لا يعمل في الأساسيّ قبل اكتمال امتحان مزاد الأسهم — وامتحانٌ لم يكتمل يشتري كلَّ يوم."""
    BD.save({**BD.load(), "clean": 10 if done else 3, "done": done})


def paper_book(cash=1000.0, **kw):
    """محفظةُ صقر على الحساب التجريبيّ كما هي الليلة: بلا ختمٍ (كُتبت قبله)."""
    link("paper")
    wipe()
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True, "rng": True, **kw}
    st.pop("acct")
    put(st)
    return st


def minute(day, hh, mm, market="us"):
    now = at(day, hh, mm)
    return go(T.auction() if market == "us" else T.beside("auction"), now, market)


used = lambda who=None: sorted({p for w, p in G[0].calls if who is None or w == who})         # noqa: E731
rows_ = lambda st, k: {x["id"]: x for x in st.get(k) or []}                                    # noqa: E731

# ١ الختم
link("paper")
a = {m: T.fresh(200.0, True, m)["acct"] for m in ("us", "sa", "lab")}
paper_book()
old = T.load()["acct"]
link("live")
b = T.fresh(200.0)["acct"], T.load()["acct"], T.load("sa")["acct"]
wipe()
gone = T.load()
(Path(_SB) / "saqr" / "ledger.json").write_text("{تالف", encoding="utf-8")
bad = T.load()
put({**T.fresh(200.0), "acct": "sim"})
odd = T.load()["acct"]
check(a == {"us": "paper", "sa": "sim", "lab": "sim"} and old == "paper" and b == ("live", "paper", "sim") and gone["acct"] == bad["acct"] == odd == "paper" and BM.channel(gone, "BUY") == BM.channel(bad, "BUY") == "other",
      "١ الختم: ما كُتب قبله فللتجريبيّ، وما غاب ملفُّه أو تلف والأساسيُّ مربوطٌ لا يُتداول به — ولا يُختم بالأساسيّ إلا ما بدأه المالك", [a, old, b, gone["acct"], bad["acct"], odd])
wipe()
link("paper")
check(T.is_us("us") and T.is_us("lab") and not T.is_us("sa") and T.is_us({"market": "lab"}) and T.trial() == "us" and not T.has_lab(), "١ب «الأمريكيُّ» سوقٌ لا حساب: الدفترُ الأمريكيُّ ومحفظةُ التجارب معاً، ولا محفظةَ تجاربَ قبل بدء الأساسيّ")

# ٢ دفترُ التجريبيّ والبوّابةُ على الأساسيّ
BOX.update(dip=feed(), px=54.0)
paper_book()
minute(22, 15, 50)
G[0].close(54.0)
minute(22, 16, 1)
held = T.load()
p = RB.pos_of(held)
check(p and p["bk"]["state"] == "held" and G[0].sent[0]["acct"] == "paper" and "/order" in used(), "٢ الليلةُ كما كانت: محفظةُ التجريبيّ تُرسل إلى التجريبيّ وتُسجّل تنفيذَه", G[0].sent[0]["ref"])
book = copy.deepcopy(raw())


def every_way(day=23, k=1.02):
    """كلُّ طريقٍ يصل منه شيءٌ إلى IBKR في يومٍ كامل: الدورةُ والمزادُ والنطاقُ والامتحانُ وزرُّ الإيقاف وإغلاقُ المالك."""
    BOX.update(dip=feed(day, k), px=round(54.19 * k, 2), rng={"closes": list(CL), "px": 7310.0, "seen": 7310.0, "vol": 12.0}, idx=7300.0, state="open")
    for hh, mm in ((9, 35), (11, 0), (14, 30), (15, 45)):
        go(T.cycle(force=True), at(day, hh, mm))
    for mm in range(48, 60):
        minute(day, 15, mm)
        go(BD.tick(), at(day, 15, mm))
    G[0].close(BOX["px"])
    BOX["state"] = "closed"
    for mm in range(0, 32):
        minute(day, 16, mm)
        go(BD.tick(), at(day, 16, mm))


link("live", cash=500.0, TQQQ=50, UPRO=7)                         # وللمالك في حسابه أسهمٌ من الصندوقين أنفسِهما
every_way()
st = T.load()
v = T.view("us")
mine = RB.pos_of(st)
check(used() == ["/health"] and G[0].own == {"TQQQ": 50, "UPRO": 7} and mine and mine["qty"] == p["qty"] and st["cash"] == held["cash"] and not st.get("rng_q") and not st.get("dip_q") and st["dip_meta"]["why"] == BM.OTHER["paper"] == v["stopped"]
      and v["acct"] == "paper" and "تبدأ محفظة الحساب الأساسي" in v["stopped"],
      "٢أ البوّابةُ على الأساسيّ والدفترُ للتجريبيّ: يومٌ كاملٌ بلا أمرٍ ولا إلغاءٍ ولا قراءةِ تنفيذٍ ولا مساسٍ بأسهم المالك، والمركزُ والنقدُ كما هما — والسببُ وحلُّه يُقالان", f"{used()} · {st['dip_meta']['why']}")
n = len(G[0].calls)
go(T.settings({"broker": False}), at(23, 12, 0))
go(T.settings({"broker": True}), at(23, 12, 1))
go(T.manual_close(p["id"], 55.0), at(23, 12, 2))
go(T.cycle(force=True), at(23, 12, 5))
check(not [x for x in G[0].calls[n:] if x[1] != "/health"] and not G[0].sent, "٢ب وزرُّ الإيقاف والتفعيل وإغلاقُ المالك من صقر: لا إلغاءَ ولا بيعَ في الأساسيّ", G[0].calls[n:])
q = {"date": "2026-12-22", "close": at(22, 16, 0).isoformat(), "side": "BUY", "fund": "TQQQ", "idx": "QQQ", "qty": 9, "lmt": 56.9, "kind": "open", "mode": "panic", "sig": "2026-12-22", "why": [], "say": "x", "ref": "saqr:main:dip-2026-12-22-TQQQ:in", "held": 0, "acct": "paper", "bk": {"state": "sent"}}
rq = {"date": "2026-12-22", "close": at(22, 16, 0).isoformat(), "exp": "2026-12-23", "end": at(23, 16, 0).isoformat(), "px": 7310.0, "vol": 12.0, "line": 7310.0, "qty": 1, "acct": "paper", "bk": {"state": "sent"},
      "legs": [{"right": "C", "k": 727, "cap": .85, "ref": "saqr:main:rg-2026-12-22-C:in", "sent": "x"}, {"right": "P", "k": 734, "cap": .75, "ref": "saqr:main:rg-2026-12-22-P:in", "sent": "x"}]}
stuck = T.fresh(1000.0, True, "us")
stuck.update(acct="paper", dip_q=copy.deepcopy(q), rng_q=copy.deepcopy(rq))
put(stuck)
link("live", TQQQ=9)
BOX["px"] = 54.0
for day, hh, mm in ((22, 16, 5), (22, 16, 15), (23, 10, 0), (23, 16, 30)):
    minute(day, hh, mm)
st = T.load()
check(set(used()) <= {"/health"} and st["dip_q"]["bk"]["state"] == "sent" and st["rng_q"] and not st["positions"] and st["cash"] == 1000.0,
      "٢ج أمرٌ أُرسل إلى التجريبيّ وبُدّلت البوّابةُ قبل تسجيله: تسعةُ أسهمٍ في الأساسيّ لا تُقرأ تنفيذاً له، ولا يُلغى هناك شيء", used())
wipe()
link("live", cash=500.0)
go(T.set_capital(500.0), at(22, 12, 0))
BOX.update(dip=feed(), px=54.0, state="open")
minute(22, 15, 50)
G[0].close(54.0)
minute(22, 16, 1)
own = raw()
was = RB.pos_of(own)
out = {}
for name, kw in (("التجريبيّ", dict(mode="paper", cash=9000.0)), ("بلا ربط", dict(mode="live", token=None)), ("بلا ربطٍ ولا وضع", dict(mode="paper", token=None))):
    put(own)
    link(**kw)
    every_way()
    s = T.load()
    x = RB.pos_of(s)
    out[name] = [p_ for w, p_ in G[0].calls if p_ not in ("/health",)], s["dip_meta"]["why"] == BM.OTHER["live"] == T.view("us")["stopped"], bool(x) and x["qty"] == was["qty"] and s["cash"] == own["cash"], T.cfg(s)["rng"]
check(was and own["acct"] == "live" and all(o_[1:] == (True, True, True) for o_ in out.values()) and not out["بلا ربط"][0] and not out["بلا ربطٍ ولا وضع"][0] and not [c for c in G[0].sent],
      "٢د والعكس — دفترُ الأساسيّ والبوّابةُ على التجريبيّ أو بلا ربط: لا أمرَ ولا محاكاة، ومركزُه لا يُقرأ «بيع خارج صقر»، والسببُ يُقال", out)
put(own)
drill_done(None)
link("paper", cash=9000.0)
every_way()
drill = [c for w, c in G[0].calls if c not in ("/health", "/snapshot")]
drill_done()
check(not drill and not G[0].sent and out["التجريبيّ"][0] == [], "٢هـ وامتحانُ التنفيذ لا يشتري والدفترُ لحسابٍ آخر", drill)

# ٣ ختمُ الأمر
o = {"sec": "STK", "sym": "TQQQ", "ref": "saqr:main:dip-2026-12-22-TQQQ:in", "side": "BUY", "qty": 1, "kind": "LOC", "lmt": 56.9}
seen = {}
for mode in ("paper", "live"):
    g = link(mode)
    for stamp in (None, "paper", "live"):
        r = asyncio.run(BK.place({**o, **({"acct": stamp} if stamp else {})}))
        seen[mode, stamp] = (r[0] is not None, len(g.sent))
        g.sent.clear()
ok_ = {("paper", None): (True, 1), ("paper", "paper"): (True, 1), ("paper", "live"): (False, 0), ("live", None): (False, 0), ("live", "paper"): (False, 0), ("live", "live"): (True, 1)}
check(seen == ok_, "٣ التطبيقُ لا يُرسل أمراً ختمُه غيرُ الحساب المربوط، وما لا ختمَ له فللتجريبيّ", seen)
G[0].mode = "live"
br = {s: BR.check_order({**o, **({"acct": s} if s else {})})[1] for s in (None, "paper", "live")}
G[0].mode = "paper"
br2 = {s: BR.check_order({**o, **({"acct": s} if s else {})})[1] for s in (None, "paper", "live")}
check(br["live"] is None and br[None] == br["paper"] == br2["live"] and "غيرِ حساب البوّابة" in br["paper"] and br2[None] is None and br2["paper"] is None,
      "٣ب والوسيطُ نفسُه يردّه ولو أخطأ التطبيقُ حسابَه", br["paper"])
places = re.findall(r"BK\.place\(", (ROOT / "backend/app/services/broker_mirror.py").read_text(encoding="utf-8") + (ROOT / "backend/app/services/saqr_range.py").read_text(encoding="utf-8"))
other = [str(f.relative_to(ROOT)) for f in (ROOT / "backend/app").rglob("*.py") if "IBKR_BRIDGE_URL" in f.read_text(encoding="utf-8") and f.name not in ("broker_ibkr.py", "config.py")]
check(places and not other, "٣ج ولا طريقَ إلى الوسيط إلا من هذا الباب", other)

# ٤ بدءُ الأساسيّ
paper = copy.deepcopy(book)                                        # محفظةُ التجريبيّ وفيها مركزٌ من IBKR
paper["closed"] = [{"id": f"c{i}", "symbol": "TQQQ", "contract": "TQQQ", "type": "stock", "kind": "stock", "dip": True, "qty": 1, "cost": 50.0, "opened": "2026-12-01T00:00:00+00:00", "closed": "2026-12-02T00:00:00+00:00", "pl": 1.5 * i, "pl_pct": 3.0 * i, "exit_px": 51.0, "legs": 1,
                    "reason": "rebound", "bk": {"sleeve": "main", "state": "closing" if i == 1 else "closed", "fill_qty": 1, "fill_px": 50.0}} for i in range(1, 4)]
paper.update(record=[{"path": "fwd", "pl_pct": -20.0}], runs=[{"started": "2026-11-01", "ended": "2026-12-01", "capital": 1000, "equity": 866.7, "trades": 9}], fundings=[{"at": "2026-12-10T00:00:00+00:00", "delta": 500.0}], orders=[{"id": "o1", "contract": "SPY"}],
             lab={"lab-trail": {"capital": 800.0, "rows": [{"id": "z"}]}}, signals=[{"s": 1}], bk_meta={"errors": {}}, extra_unknown={"x": 1})
paper["settings"].update(broker=True, max_positions=2, fwd=True, gap=True, back=True)     # ‏D1133: مساراتٌ تُجرَّب في محفظة صقر — لا يرثها الأساسيّ
put(paper)
src = (Path(_SB) / "saqr" / "ledger.json").read_bytes()
link("live", orders="no", cash=512.4, TQQQ=50)                     # الخطوةُ الأولى: قراءةٌ وحدها
BOX.update(dip=feed(23, 1.02), px=55.27, state="open", rng=None)
minute(23, 15, 50)
step1 = used(), T.load()["dip_meta"]["why"]
link("live", orders="yes", cash=512.4, TQQQ=50)                    # الثانية: الأوامرُ مفتوحة — والمحفظةُ ما زالت للتجريبيّ
minute(23, 15, 51)
step2 = used(), T.load()["dip_meta"]["why"]
put(json.loads(src))
real_save = T.save


def no_disk(st):
    raise OSError("القرصُ ممتلئ")
T.save = no_disk
try:
    go(T.set_capital(200.0), at(23, 12, 0))
    broke = "لم يُرفع"
except OSError:
    broke = (Path(_SB) / "saqr" / "ledger.json").read_bytes() == src and not T.has_own()
T.save = real_save
check(broke is True, "٤ ما لم يُحفظ لا يُستبدل: عطلٌ في القرص أثناء البدء يُبقي المحفظةَ كما هي", broke)
allow = T.moves(T.load())
go(T.set_capital(200.0), at(23, 12, 0))
new, lab = raw(), raw(OWN)
arch = [f for f in (Path(_SB) / "saqr" / "archive").glob("ledger-*.json") if f.read_bytes() == src]
diff = sorted(k for k in paper if lab.get(k) != paper[k])
strip = lambda r: {k: v for k, v in r.items() if k not in ("bk", "bk0")}                        # noqa: E731
lost = [k for k in ("positions", "closed") if [strip(x) for x in lab[k]] != [strip(x) for x in paper[k]] or [x.get("bk0") or x.get("bk") for x in lab[k]] != [x.get("bk") for x in paper[k]]]
check(allow and arch and not lost and set(diff) <= {"positions", "closed", "log", "market", "acct", "broker"} and lab["log"][-len(paper["log"]):] == paper["log"] and lab["market"] == "own" and lab["acct"] == "sim" and lab["cash"] == paper["cash"]
      and lab["extra_unknown"] == {"x": 1} and lab["closed"][0].get("bk0") and not lab["closed"][0].get("bk") and lab["closed"][1].get("bk") and T.has_own() and not T.has_lab() and T.trial() == "own" and lab["capital"] == paper["capital"]
      and T.cfg(lab)["fwd"] is T.cfg(lab)["gap"] is T.cfg(lab)["back"] is True,
      "٤ب ‏(‏D1133) بدءُ الأساسيّ: محفظةُ صقر كلُّها — رأسُ مالها ومراكزُها وصفقاتُها وسجلُّها ومنحناها وأوامرُها وإعداداتُها — تستمرّ مستقلّةً في ملفّها بلا فقد سطر، ونسختُها حرفاً بحرفٍ في الأرشيف", f"تغيّر: {diff}")
vu = T.view("us")
check(new["acct"] == "live" and new["capital"] == new["cash"] == 200.0 and not new["positions"] and not new["closed"] and not new["runs"] and not new.get("record") and not new.get("bk_left") and not new.get("fundings")
      and new["settings"] == {k: v for k, v in paper["settings"].items() if k not in T.MAIN_OFF} and vu["stopped"] is None and vu["has_own"] is True and vu["has_lab"] is False and vu["acct"] == "live" and T.view("own")["acct"] == "sim",
      "٤ج والجديدةُ من صفر: 200$ بختم الأساسيّ وإعدادات المالك إلا المساراتِ التي تُجرَّب، بلا تجاربَ منسوبةٍ إليها ولا سهمٍ من التجريبيّ ينتظر بيعَه هنا — ولا يُمنع أمرُها", [new["acct"], new["cash"], new["runs"]])
on_ = {k: bool(T.cfg(new).get(k)) for k in ("rng", "dip", *T.MAIN_OFF)}
at400 = {**copy.deepcopy(new), "cash": 400.0}
drill_done(None)
half_ = T.cfg(at400)["dip"], T.path_caps(at400)["dip"]
drill_done()
whole = T.cfg(at400)["dip"], T.path_caps(at400)["dip"], T.path_caps(lab)["dip"]
new_ = T.apply_settings(kept0 := copy.deepcopy(new), {"max_positions": 3})
check(on_ == {"rng": True, "dip": False, **{k: False for k in T.MAIN_OFF}} and half_ == (False, {"full": 400.0, "mode": "gate", "wait": True}) and whole == (True, {"full": 400.0, "mode": "gate", "wait": False}, {"full": 200.0, "mode": "scale"})
      and new_ and kept0["settings"]["dip"] is True and kept0["settings"]["rng"] is True,
      "٤ط ‏(‏D1133) وفي الأساسيّ العقدُ اليوميُّ وحده من 200$، ثمّ الارتدادُ من 400$ بعد اكتمال امتحان الأسهم — وحفظُ إعدادٍ آخر لا يُطفئ مساراً ينتظر بدايتَه", [on_, half_, whole])
check(set(step1[0] + step2[0]) <= {"/health"} and step1[1] == step2[1] == BM.OTHER["paper"],
      "٤د والترتيبُ آمن: القراءةُ ثمّ فتحُ الأوامر لا يُخرجان أمراً حتى تبدأ المحفظة", [step1, step2])
lab_bytes = (Path(_SB) / "saqr" / OWN).read_bytes()
put({**T.fresh(500.0), "acct": "paper", "closed": [{"id": "k", "symbol": "TQQQ", "pl": 1.0, "pl_pct": 1.0, "legs": 1, "bk": {"state": "closing"}}]})
again = T.moves(T.load())
go(T.set_capital(300.0), at(23, 12, 30))
x = raw()
check(not again and (Path(_SB) / "saqr" / OWN).read_bytes() == lab_bytes and x["acct"] == "live" and x["runs"][0]["archive"] and not x.get("bk_left") and not x.get("record"),
      "٤هـ ومحفظةُ صقر المستقلّةُ لا تُستبدل: الدفترُ يُؤرشف كالمعتاد، ولا سهمَ حسابٍ يُباع من حساب", x["runs"][0])
stuck = {**json.loads(src), "acct": "paper", "rng_q": {**copy.deepcopy(rq), "date": "2026-12-23", "close": at(23, 16, 0).isoformat()}}
wipe()
put(stuck)
try:
    go(T.set_capital(200.0), at(23, 16, 10))
    held_ = ""
except ValueError as e:
    held_ = str(e)
go(T.set_capital(200.0), at(24, 16, 10))
L = raw(OWN)
check("مزاد الإغلاق" in held_ and not L.get("rng_q") and L["rng_q0"]["legs"] and any("لم يُعرف ما نُفّذ منه" in x_["text"] for x_ in L["log"]) and L["cash"] == stuck["cash"],
      "٤و أمرٌ لم يُسجَّل يمنع البدءَ يومَه، وبعده يُحفظ في محفظة صقر ويُقال — ولا يُحسب مركزاً ولا نقداً", held_)


def start(amount, **kw):
    """زرُّ «بدء المحفظة» في التطبيق: ما يعيده أو سببُ رفضه."""
    from fastapi import HTTPException
    from app.api.v1.endpoints import market as MK_
    try:
        return go(MK_.saqr_capital({"amount": amount, "confirm": True, "market": "us", **kw}), at(24, 12, 0))["data"]
    except HTTPException as e:
        return e.status_code, e.detail


wipe()                                                             # مركزٌ في التجريبيّ والمربوطُ الأساسيّ، ومحفظةُ صقر منفصلةٌ من قبل: لا يُغلق من هنا فلا يمنع البدء
put(json.loads(src))
put(L, OWN)
link("paper")
same = start(200.0)                                                # والحسابُ نفسُه: يُغلق أوّلاً كما كان (‏D1055)
link("live", cash=200.0)
moved_ = start(200.0)
arch2 = [f for f in (Path(_SB) / "saqr" / "archive").glob("ledger-*.json") if f.read_bytes() == src]
check(same[0] == 409 and moved_["acct"] == "live" and not moved_["positions"] and moved_["runs"][0]["capital"] and arch2 and raw(OWN) == L,
      "٤ز مركزُ التجريبيّ لا يمنع بدءَ الأساسيّ (لا يُغلق من حسابٍ آخر) ويبقى كاملاً في الأرشيف — ومتى كان الحسابُ حسابَه يُغلق أوّلاً", same)
real = raw()
real.update(capital=213.37, cash=61.13, closed=[{"id": "r1", "symbol": "TQQQ", "contract": "TQQQ", "type": "stock", "kind": "stock", "dip": True, "qty": 1, "cost": 50.0, "opened": "2026-12-01T00:00:00+00:00", "closed": "2026-12-02T00:00:00+00:00", "pl": 7.77, "pl_pct": 15.5, "legs": 1, "bk": {"state": "closed"}}],
            positions=[{**copy.deepcopy(paper["positions"][0]), "id": "real"}])
put(real)
link("paper")
kept_ = [start(300.0), start(300.0, force=True)]                   # بمالٍ حقيقيّ، ولو بمهمّة الخادم
same_ = raw() == real
real["positions"] = []
put(real)
back = start(300.0)
text = json.dumps(raw(), ensure_ascii=False) + json.dumps(back, ensure_ascii=False)
check([k[0] for k in kept_] == [409, 409] and "أعِد ربطه" in kept_[1][1] and same_ and back["acct"] == "paper" and not [r_ for r_ in back["runs"] if r_.get("acct") == "live"] and not [w for w in ("7.77", "61.13", "213.37") if w in text]
      and any(json.loads(f.read_text(encoding="utf-8")) == real for f in (Path(_SB) / "saqr" / "archive").glob("ledger-*.json")),
      "٤ح مركزٌ بمالٍ حقيقيٍّ لا يُترك بلا متابعة: لا تبدأ محفظةٌ أخرى حتى يُربط حسابُه ويُغلق؛ وبعده لا ينتقل رقمٌ من الأساسيّ إلى دفترٍ غيرِه — وهو كاملٌ في الأرشيف", kept_)

# ٥ يومٌ كاملٌ للمحفظتين
wipe()
put({**json.loads(src), "settings": {"dip": True, "rng": True}})
link("live", cash=500.0)
go(T.set_capital(500.0), at(22, 12, 0))
L = T.load("own")
L.update(positions=[], cash=1000.0, dip_meta={}, rng_meta={})     # محفظةُ صقر بلا مركزٍ قائمٍ ولا قرارٍ ليومها
T.save(L)
put({**T.fresh(700.0, True, "lab"), "settings": {"dip": True, "rng": True}}, "ledger_lab.json")
BOX.update(dip=feed(), px=54.0, state="open", rng={"closes": list(CL), "px": 7310.0, "seen": 7310.0, "vol": 12.0}, idx=7300.0)


def day_of(day, close_px, sent=True):
    """عملُ يومٍ كما يرتّبه الجدول: الدورةُ كلَّ خمس دقائق ثمّ دقائقُ المزاد — الحسابُ أوّلاً ثمّ التجارب."""
    BOX["state"] = "open"
    for hh, mm in ((9, 35), (12, 0), (15, 40), (15, 45), (15, 50), (15, 55)):
        go(T.cycle(), at(day, hh, mm))
        go(T.beside("cycle"), at(day, hh, mm, 20), "lab")
    for hh, mm in [(15, m) for m in range(48, 60)] + [(16, m) for m in range(0, 32)]:
        if (hh, mm) == (16, 0):
            BOX["state"] = "closed"
            G[0].close(close_px)
        minute(day, hh, mm)
        go(BD.tick(), at(day, hh, mm))
        minute(day, hh, mm, "lab")
        go(T.after_close(), at(day, hh, mm))
        go(T.beside("after_close"), at(day, hh, mm), "lab")


async def lv(now):
    return {"day": "x"}
RB.levels, RG.levels = lv, lv
day_of(22, 54.0)
U, L, B = T.load("us"), T.load("own"), T.load("lab")
up, lp, bp = RB.pos_of(U), RB.pos_of(L), RB.pos_of(B)
check(set(used("lab")) <= {"/quotes"} and len(G[0].sent) == 1 and G[0].sent[0]["acct"] == "live" and G[0].sent[0]["qty"] == up["qty"] == 5 and up["bk"]["state"] == "held" and lp and bp and not lp.get("bk") and not bp.get("bk") and lp["qty"] > bp["qty"] > up["qty"]
      and abs(U["cash"] - G[0].cash) < 0.01 and G[0].own == {"TQQQ": 5} and [x_["capital"] for x_ in (U, L, B)] == [500.0, 1000.0, 700.0],
      "٥ يومٌ كامل: من الأساسيّ أمرٌ واحدٌ بختمه ونقدُه نقدُ الحساب، ومن محفظة صقر ومحفظة التجارب صفقةٌ في دفتر كلٍّ منهما ولا أمرَ ولا إلغاءَ ولا قراءةَ حساب", f"us {used('us')} · lab {used('lab')} · الأسهم {[x_['qty'] if x_ else None for x_ in (up, lp, bp)]}")
check(all(T.cfg(x_)["rng"] is T.cfg(x_)["dip"] is True for x_ in (U, L, B)) and not U.get("rng_q") and "مركز الارتداد" in U["rng_meta"]["why"], "٥ب ومالُ مركز الارتداد في مزاد الإغلاق لا يُشترى به عقدُ الغد", U["rng_meta"]["why"])
refuse = []
for what in (lambda m: T.settings({"fwd": True}, m), lambda m: T.settings({"budget": 999}, m), lambda m: T.manual_open("AAPL", 1, 100.0, m)):
    for m in ("us", "own", "lab"):
        try:
            go(what(m), at(22, 17, 0))
            refuse.append((m, True))
        except ValueError:
            refuse.append((m, False))
sim_ = []
for m in ("lab", "own"):
    try:
        go(T.settings({"broker": True}, m), at(22, 17, 0))
    except ValueError as e:
        sim_.append(str(e))
check([r for r in refuse if r[0] == "us"] == [("us", False)] * 3 and [r for r in refuse if r[0] != "us"] == [("own", True), ("lab", True)] * 3 and len(sim_) == 2 and "محفظة التجارب محاكاة بلا وسيط" in sim_[0] and "محفظة صقر محاكاة بلا وسيط" in sim_[1]
      and set(used("lab")) <= {"/quotes"} and T.view("us")["positions"] and not [x_ for x_ in T.load("us")["positions"] if x_["symbol"] == "AAPL"],
      "٥ج وما يُرفض على الأساسيّ (مسارٌ يُجرَّب · قيمةٌ تُكتب · مركزٌ يدويّ) يُقبل في محفظة صقر ومحفظة التجارب — ولا وسيطَ يُفعَّل لهما", [refuse, sim_])

# ٦ النطاقُ اليوميّ بعرض IBKR
SOLO, RG.solo = RG.solo, lambda _s: False          # ‏D1120: ومن ٦ إلى ٦ح تسجيلُ النطاق نفسُه — وقاعدةُ محفظة التجارب في ٦ط
CALLS, RG.CALLS = RG.CALLS, 0.0                    # ‏D1116: حتى ٦و النطاقُ وحده، ثمّ القاعدةُ كاملة
base_lab = T.fresh(1000.0, True, "lab")
base_lab["settings"] = {"dip": True, "rng": True}


def night(asks=None, sizes=None, typ=3, err=None, mode="live", cash=1000.0, mins=range(-10, 32), change=None):
    """يومُ نطاقٍ في محفظة التجارب وحدها (‏D1117): القرارُ 15:55 وعرضُه المتأخّرُ يُقرأ من 16:10. والدقائقُ من الإغلاق."""
    s = copy.deepcopy(base_lab)
    s.update(cash=cash, capital=cash)
    put(s, "ledger_lab.json")
    g = link(mode)
    BOX.update(rng={"closes": list(CL), "px": 7310.0, "seen": 7310.0, "vol": 12.0}, dip=feed(22, 1.0, 5.0), state="closed")
    g.asks, g.sizes, g.type, g.err = {"C": .80, "P": .70, **(asks or {})}, {"C": 9, "P": 9, **(sizes or {})}, typ, err
    for mm in mins:
        if change and mm in change:
            g.asks.update(change[mm])
        minute(22, 16 if mm >= 0 else 15, mm % 60, "lab")
    s = T.load("lab")
    return s, g, [x_ for x_ in s["positions"] if x_.get("rng")]


s, g, ps = night(mins=range(-10, 10))
wait = s["rng_q"], len(g.calls), s["rng_meta"]["why"]
check(wait[0]["sim"] and not wait[0].get("bk") and wait[1] == 0 and "محاكاة" in wait[2] and all("ref" not in x_ for x_ in wait[0]["legs"]), "٦ القرارُ 15:55 بلا أمر، ولا يُسأل عن العرض قبل 16:10: بيانُه متأخّرٌ ربعَ ساعة فيقول ما كان وقتَ الشراء", wait[2])
s, g, ps = night()
q_ = [c for c in g.calls]
c0 = round(80 + 70 + 2 * RG.FEE, 2)
check(len(ps) == 1 and ps[0]["cost"] == c0 and ps[0]["qty"] == 1 and not ps[0].get("bk") and ps[0]["win"] == round(200 - c0, 2) and s["cash"] == round(1000 - c0, 2) and q_ == [("lab", "/quotes")] and "محاكاة بسعر عرض IBKR: 0.80$ و0.70$." in ps[0]["why"] and not s.get("rng_q"),
      "٦ب العرضُ عند الحدّ فأدنى يُسجَّل به كما قالته IBKR ومعه عمولتُها — بنداء قراءةٍ واحد", [ps[0]["cost"] if ps else None, q_])
BOX["idx"] = 7300.0
minute(23, 16, 19, "lab")
early = bool(T.load("lab")["closed"])
minute(23, 16, 20, "lab")
s2 = T.load("lab")
check(not early and s2["closed"] and s2["closed"][0]["pl"] == ps[0]["win"] and s2["cash"] == round(1000 - c0 + 200, 2) and G[0].calls == [("lab", "/quotes")], "٦ج ويُحسم بإغلاق المؤشّر الرسميّ في الجلسة القادمة كما أُعلن — بلا نداء", s2["closed"][0]["pl"] if s2["closed"] else "")
hi, g1, p1 = night(asks={"C": .92, "P": .81})
half, g2, p2 = night(asks={"P": .81})
later, g3, p3 = night(asks={"C": .92, "P": .81}, change={13: {"C": .84, "P": .74}})
check(not p1 and hi["cash"] == 1000.0 and "0.92$ و0.81$ للعقدين فوق الحدّ 0.85$ و0.75$" in hi["rng_meta"]["why"] and len(g1.calls) == 5 and len(p2) == 1 and [x_["right"] for x_ in p2[0]["sides"]] == ["C"] and p2[0]["cost"] == round(80 + RG.FEE, 2)
      and p3 and p3[0]["cost"] == round(84 + 74 + 2 * RG.FEE, 2),
      "٦د وما طلب السوقُ فيه فوق الحدّ لا يُسجَّل ويُقال كم طلب، وما بلغه أحدُ العقدين يُسجَّل وحده كما يحدث في الحساب، وما نزل في وقته يُسجَّل بأوّل عرضٍ عند الحدّ", hi["rng_meta"]["why"])
rows = {k: night(**kw) for k, kw in {"حيّ": dict(typ=1), "مجمَّد": dict(typ=2), "بلا نوع": dict(typ=None), "لا عرض": dict(asks={"C": None, "P": None}), "صفر": dict(asks={"C": 0.0, "P": 0.0}), "فوق الدولار": dict(asks={"C": 1.2, "P": 1.3}), "لا عدد": dict(sizes={"C": 0, "P": 0}),
                                     "مستحيل": dict(asks={"C": .40, "P": .45}), "بوّابةٌ لا تجيب": dict(err="لم تردّ البوّابةُ في وقتها"), "فات وقتُه": dict(mins=[-5, -4, 30, 31]), "غيرُ مربوط": None}.items() if kw}
lies = [k for k, (s_, _g, p_) in rows.items() if p_ or s_["cash"] != 1000.0 or s_.get("rng_q") or not s_["rng_meta"]["why"].startswith("لم تُسجَّل صفقة النطاق")]
check(not lies and "لم تردّ" in rows["بوّابةٌ لا تجيب"][0]["rng_meta"]["why"] and "غير متسقة" in rows["مستحيل"][0]["rng_meta"]["why"], "٦هـ ولا سعرَ مخترعاً: بيانٌ حيٌّ في غير وقته، أو بلا عرضٍ أو عدد، أو مستحيل، أو بوّابةٌ لا تجيب، أو فات وقتُه ⇐ لا صفقةَ والسببُ مكتوب",
      {k: s_["rng_meta"]["why"] for k, (s_, _g, _p) in rows.items() if k in ("لا عرض", "بوّابةٌ لا تجيب", "مستحيل", *lies)})
few, _g, pf = night(cash=2500.0, sizes={"C": 2, "P": 9})
check([(len(x_["sides"]), x_["qty"]) for x_ in pf] == [(2, 2), (1, 2)] and few["cash"] == round(2500 - 2 * 80 - 4 * 70 - 6 * RG.FEE, 2), "٦و ولا يُشترى أكثرُ مما عُرض: عقدان من أربعةٍ نطاقان، وما زاد في الآخر مركزٌ بعقده وحده", [(len(x_["sides"]), x_["qty"]) for x_ in pf])
RG.CALLS = CALLS
solo, g4, p4 = night(cash=140.0, asks={"C": .83})
odd4, _g, p5 = night(cash=140.0, asks={"C": .50})
above, _g, p6 = night(cash=140.0, asks={"C": .95})
start_, _g, p7 = night(cash=200.0)
full, g8, p8 = night()
check(len(p4) == 1 and [(x_["right"], x_["k"]) for x_ in p4[0]["sides"]] == [("C", 727)] and p4[0]["cost"] == round(83 + RG.FEE, 2) and p4[0]["loss"] == -p4[0]["cost"] and solo["cash"] == round(140 - p4[0]["cost"], 2) and "عقد واحد" in solo["rng_meta"]["why"]
      and not p5 and "غير متسقة" in odd4["rng_meta"]["why"] and not p6 and "0.95$ للعقد فوق الحدّ 0.85$" in above["rng_meta"]["why"] and [(len(x_["sides"]), x_["cost"]) for x_ in p7] == [(1, round(80 + RG.FEE, 2))] and set(g4.calls) == {("lab", "/quotes")}
      and [(x_["name"], x_["cost"]) for x_ in p8] == [("بين 7,270 و7,340", c0), ("عند 7,260 فأعلى", round(80 + RG.FEE, 2))] and full["cash"] == round(1000 - c0 - 80 - RG.FEE, 2) and g8.calls == [("lab", "/quotes")],
      "٦ح ‏(‏D1116) ومن 140$ و200$ عقدٌ واحدٌ بعرضه الحقيقيّ، ومن 1,000$ نطاقٌ وعقدٌ معه بنداءٍ واحد — وعرضٌ دون ما يكون سوقاً أو فوق الحدّ لا يُسجَّل", [solo["rng_meta"]["why"], above["rng_meta"]["why"]])
RG.solo = SOLO
big, _g, p9 = night(cash=1300.0)
who_ = [RG.solo({"market": m}) for m in ("lab", "us", "own")]     # والبوّابةُ على الأساسيّ (‏D1133)
link("paper")
who_ += [RG.solo({"market": m}) for m in ("lab", "us", "own")]
check(who_ == [True, True, False, True, False, False] and [[(x_["right"], x_["k"]) for x_ in p_["sides"]] for p_ in p9] == [[("C", 727)]] and p9[0]["qty"] == 3 and big["cash"] == round(1300 - 3 * 80 - 3 * RG.FEE, 2),
      "٦ط ‏(‏D1120 · ‏D1133) ومحفظةُ التجارب عقدُ الصعود وحده بخُمس المحفظة، بلا نطاق، وكذلك الحسابُ الأساسيّ — ومحفظةُ صقر والحسابُ التجريبيّ بقاعدتهما", [(x_["name"], x_["qty"]) for x_ in p9])
settings.IBKR_BRIDGE_TOKEN = None
s = copy.deepcopy(base_lab)
put(s, "ledger_lab.json")
link("paper", token=None)
minute(22, 15, 55, "lab")
s = T.load("lab")
check(not s.get("rng_q") and not s["positions"] and "غير مربوط" in s["rng_meta"]["why"], "٦ز وبلا بوّابةٍ أصلاً لا نطاقَ ولا انتظار", s["rng_meta"]["why"])

# ٧ الاستقلال
from app.scheduler import scheduler as SC        # noqa: E402
ran = []
keep = T.cycle, T.auction, T.after_close, BD.tick


def fake(name, us=False, lab_=False):
    async def f(*_a, market="us", **_k):
        ran.append((name, market))
        if us and market == "us" or lab_ and market == "lab":
            raise RuntimeError("عطل")
    return f


async def drilled(*_a):
    ran.append(("drill", "us"))
T._now = lambda: at(22, 12, 0).astimezone(UTC)
put(base_lab, "ledger_lab.json")
link("live")
got = {}
for name, kw in (("us", dict(us=True)), ("lab", dict(lab_=True))):
    T.cycle, T.auction, T.after_close, BD.tick = fake("cycle", **kw), fake("auction", **kw), fake("after_close", **kw), drilled
    ran.clear()
    asyncio.run(SC.job_saqr_cycle())
    asyncio.run(SC.job_saqr_auction())
    got[name] = list(ran)
want = [("cycle", "us"), ("cycle", "own"), ("cycle", "lab"), ("auction", "us"), ("drill", "us"), ("auction", "own"), ("auction", "lab"), ("after_close", "us"), ("after_close", "own"), ("after_close", "lab")]
alone = []
for f_ in ("ledger_lab.json", OWN):
    os.remove(Path(_SB) / "saqr" / f_)
    ran.clear()
    asyncio.run(SC.job_saqr_cycle())
    asyncio.run(SC.job_saqr_auction())
    alone.append(list(ran))
T.cycle, T.auction, T.after_close, BD.tick = keep
check(got == {"us": want, "lab": want} and alone == [[x_ for x_ in want if x_[1] != "lab"], [x_ for x_ in want if x_[1] == "us"]] and not {"ledger_lab.json", OWN} & set(os.listdir(Path(_SB) / "saqr")),
      "٧ الحسابُ أوّلاً ثمّ محفظةُ صقر ثمّ التجاربُ في الأعمال نفسِها، وعطلُ أيٍّ منها لا يُسقط غيرَه — وما لا دفترَ له لا يُعمل له شيءٌ ولا يُنشأ", got)
put(base_lab, "ledger_lab.json")
wipe_us = T.fresh(500.0)
wipe_us["settings"] = {"dip": True}
put({**wipe_us, "acct": "live"})
T.cycle = fake("cycle")
when = {}
for hh, mm in ((9, 35), (15, 45), (15, 46), (15, 47), (15, 50), (15, 55), (16, 0), (16, 5)):
    ran.clear()
    go(T.beside("cycle"), at(22, hh, mm, 30), "lab")
    when[f"{hh}:{mm:02d}"] = bool(ran)
T.cycle = keep[0]
check(when == {"9:35": True, "15:45": True, "15:46": True, "15:47": False, "15:50": False, "15:55": False, "16:0": True, "16:5": True} or when == {"9:35": True, "15:45": True, "15:46": True, "15:47": False, "15:50": False, "15:55": False, "16:00": True, "16:05": True},
      "٧ب ودورةُ التجارب لا تحمل القفلَ في دقائق قرار الحساب ولا تمتدّ إليها", when)
BOX.update(dip=feed(), px=54.0, state="open")
T.auction = fake("auction")
ran.clear()
go(T.beside("auction"), at(22, 15, 50), "lab")                    # قرارُ الأساسيّ لم يُتَّخذ بعد
before = list(ran)
T.auction = keep[1]
minute(22, 15, 50)
T.auction = fake("auction")
go(T.beside("auction"), at(22, 15, 50, 20), "lab")
T.auction = keep[1]
check(not before and ran == [("auction", "lab")] and G[0].sent, "٧ج وتنتظر دقيقةُ التجارب حتى يُرسَل أمرُ الحساب", [before, list(ran)])
real_us, day_ = raw(), {}                                          # ‏D1133: وكذلك العقدُ اليوميّ — أمرُ الحساب الأساسيّ قبل قرار محفظةِ صقر والتجارب
put({**wipe_us, "acct": "live", "settings": {"dip": False, "rng": True}})
link("live", cash=500.0)
RG.PAIR = True                                                     # ‏D1139: وأمرُه بعقديه


async def _past(_now):                                             # ‏D1147: آخرُ ستّين أمراً رابحة — وحكمُها في ‏tired_d1147.py
    return {"n": 60, "sum": 257.0, "won": 50, "to": "2026-12-22"}

from app.services import saqr_replay as RP  # noqa: E402
RP.past = _past
BOX.update(rng={"closes": list(CL), "px": 7310.0, "seen": 7310.0, "vol": 12.0})
for step_ in ("قبل", "بعد"):
    ran.clear()
    T.auction = fake("auction")
    go(T.beside("auction"), at(22, 15, 55, 10 if step_ == "قبل" else 30), "lab")
    T.auction = keep[1]
    day_[step_] = list(ran), len(G[0].sent)
    minute(22, 15, 55)
one_ = G[0].sent
check(day_ == {"قبل": ([], 0), "بعد": ([("auction", "lab")], 1)} and [(o_["sec"], o_["right"], o_["qty"], o_["acct"]) for o_ in one_] == [("SPR", "P", 1, "live")] and one_[0]["strike"] - one_[0]["low"] == 1 and one_[0]["lmt"] == round(SS.limit(7310.0, 12.0, one_[0]["strike"]) - max(0, SS.MAIN_FEE - SS.FEE) / 100, 2),
      "٧و ‏(‏D1133 · ‏D1143) ومن الأساسيّ أمرٌ واحدٌ بعقديه بحدّ درجته، ناقصاً ما تزيده عمولتُه على المحسوبة — ثمّ تقرّر المحفظتان بعده", [day_, one_])
RG.PAIR = False
put(real_us)
link("live")


async def hang(*_a, **_k):
    await asyncio.sleep(3600)
S0, T.LAB_CYCLE_S = T.LAB_CYCLE_S, 0.2
LQ.sessions = hang
go(T.beside("cycle"), at(22, 11, 0), "lab")
LQ.sessions = _sessions
T.LAB_CYCLE_S = S0
r = go(T.cycle(), at(22, 11, 1))
check(not T._LOCK.locked() and r["ran"] and T._JOB["on"] is False, "٧د ودورةُ تجاربَ علقت تُقطع بمهلتها، والقفلُ حرٌّ للحساب بعدها", r)
(Path(_SB) / "saqr" / "ledger_lab.json").write_text("{تالف", encoding="utf-8")
us0 = raw()
go(T.beside("cycle"), at(22, 11, 5), "lab")
r = go(T.cycle(), at(22, 11, 6))
check(r["ran"] and raw()["acct"] == "live" and raw()["cash"] == us0["cash"] and any("ledger_lab" in f and f != "ledger_lab.json" for f in os.listdir(Path(_SB) / "saqr")), "٧هـ وملفُّ تجاربَ تالفٌ يُحفظ جانباً ولا يمسّ الحساب", os.listdir(Path(_SB) / "saqr"))

# ٨ الخصوصية
from fastapi import HTTPException                # noqa: E402

from app.api.v1.endpoints import market as MK    # noqa: E402


def mkt(v, uid=None):
    r0 = DB.db_route
    DB.db_route = lambda: uid
    try:
        return MK._mkt(v)
    except HTTPException as e:
        return e.status_code
    finally:
        DB.db_route = r0


wipe()
none, none_ = mkt("lab"), mkt("own")
row = lambda pl, sym: {"id": sym, "symbol": sym, "contract": sym, "type": "stock", "pl": pl, "pl_pct": pl, "votes": {"trend": 1}, "opened": "2026-12-01T00:00:00+00:00", "closed": "2026-12-02T00:00:00+00:00"}          # noqa: E731
put({**wipe_us, "acct": "live", "closed": [row(-77.0, "SECRET")] * 9, "positions": []})
put({**base_lab, "closed": [row(5.0, "OPEN")] * 9, "positions": []}, "ledger_lab.json")
check(none == 404 and mkt("lab") == "lab" and mkt("LAB ") == "lab" and mkt("lab", 7) == 403 and [mkt(x_) for x_ in ("us", "sa", None, "x")] == ["us", "sa", "us", "us"],
      "٨ محفظةُ التجارب بطلبٍ من المالك وحده، وطلبُها وليست موجودةً يُرفض ولا يذهب إلى دفتر الحساب", [none, mkt("lab", 7)])
put({**base_lab, "market": "own"}, OWN)
own_ = mkt("own"), mkt("OWN "), mkt("own", 7), T.trial()
os.remove(Path(_SB) / "saqr" / OWN)
check(none_ == mkt("own") == 404 and own_ == ("own", "own", 403, "own"), "٨ز ‏(‏D1133) ومحفظةُ صقر المستقلّةُ كذلك — ومنها تقرأ الدروسُ والقائمةُ متى انفصلت", [none_, own_])
paths = ["/api/v1/market/saqr", "/api/v1/market/saqr/broker", "/api/v1/market/saqr/capital", "/api/v1/market/saqr/list", "/api/v1/market/saqr/run", "/api/v1/market/saqr/opportunities"]
check(not [x_ for x_ in paths if TN.member_allowed(x_)] and TN.member_allowed("/api/v1/market/saqr-mine"), "٨ب ولا يصل عضوٌ إلى دفترٍ من الدفاتر: دفترُه هو وحده")
reads = []
load0 = T.load
T.load = lambda market="us": (reads.append(market), load0(market))[1]
cache.set("saqr:learn:us", None, 1)
SL.lessons("us")
with contextlib.suppress(Exception):
    SL.gaps("us")
with contextlib.suppress(Exception):
    MK._saqr_list_view()
T.load = load0
src_ = {f: (ROOT / "backend/app" / f).read_text(encoding="utf-8") for f in ("services/saqr_council.py", "services/saqr_learn.py", "scheduler/scheduler.py", "services/saqr_mirror.py", "services/saqr_brief.py", "services/research_desk.py")}
direct = [f for f, t in src_.items() if re.search(r"\.load\(\s*(\"us\"|'us')?\s*\)", t) and "saqr_trader" in t and re.search(r"(SQ|TR|T)\.load\(\s*(\"us\"|'us')?\s*\)", t)]
check(reads and set(reads) == {"lab"} and not direct, "٨ج الدروسُ والقائمةُ والمجلسُ ودفترُ الخيارات يقرؤون محفظةَ التجارب لا الحسابَ الأساسيّ", [reads, direct])
os.remove(Path(_SB) / "saqr" / "ledger_lab.json")
check(T.trial() == "us", "٨د وبلا محفظة تجاربَ يقرؤون محفظةَ صقر كما كان")

RS, RD = mod("sp_restart", "scripts/ops/saqr_restart.py"), mod("sp_ready", "scripts/ops/ibkr_ready.py")


class Client:
    """واجهةُ التطبيق كما تراها مهمّةُ البدء."""
    base = {"capital": 866.7, "cash": 716.34, "equity": 866.7, "positions": [], "closed": [], "settings": {"dip": True}, "runs": [], "on": True}
    snap = {"paper": False, "ccy": "USD", "summary": {"TotalCashValue": 213.47}}
    on = True

    def __init__(self, *_a, **_k):
        self.posts = []
        Client.last = self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_a):
        return False

    async def get(self, path, params=None, headers=None):
        data = {"connected": Client.on, "snapshot": Client.snap} if path.endswith("/broker") else {**self.base, "acct": "paper", "has_own": False}
        return NS(status_code=200, raise_for_status=lambda: None, json=lambda: {"data": data})

    async def post(self, path, json=None, headers=None):
        self.posts.append((path, json))
        return NS(status_code=200, raise_for_status=lambda: None, json=lambda: {"data": {**self.base, "capital": json["amount"], "cash": json["amount"], "equity": json["amount"], "acct": "live", "has_own": True, "settings": {"dip": False}}} if json else {"data": {}})


sys.modules["httpx"].AsyncClient, real_client = Client, sys.modules["httpx"].AsyncClient
buf, code, err_ = io.StringIO(), None, None
try:
    with contextlib.redirect_stdout(buf):
        code = asyncio.run(RS.main("us", "cash"))
except (Exception, SystemExit) as e:             # noqa: BLE001
    err_ = f"{type(e).__name__}: {e}"
said, posted = buf.getvalue(), [p_[1] for p_ in getattr(Client, "last", NS(posts=[])).posts if p_[1]]
off = []
for change_ in (dict(on=False), dict(snap={**Client.snap, "paper": True}), dict(snap={**Client.snap, "ccy": "SAR"}), dict(snap={**Client.snap, "summary": {}}), dict(snap={**Client.snap, "summary": {"TotalCashValue": 9.0}})):
    was_ = {k_: getattr(Client, k_) for k_ in change_}
    for k_, v_ in change_.items():
        setattr(Client, k_, v_)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            asyncio.run(RS.main("us", "cash"))
        off.append("بدأت")
    except SystemExit as e:
        off.append(not Client.last.posts or not [p_ for p_ in Client.last.posts if p_[1]] and "213" not in str(e))
    for k_, v_ in was_.items():
        setattr(Client, k_, v_)
sys.modules["httpx"].AsyncClient = real_client
check(code == 0 and err_ is None and posted and posted[0]["amount"] == 213.47 and posted[0]["market"] == "us" and "213" not in said and "محفظةُ الحساب الأساسيّ" in said and "ومحفظةُ صقر كاملةً بسجلّها مستقلّةٌ عن حساب الوسيط" in said and off == [True] * 5,
      "٨هـ ‏us:cash يبدأ بنقد الحساب كما تقوله IBKR ولا يكتبه ولا يطبعه — ولا يبدأ وهو غيرُ متّصلٍ أو تجريبيٌّ أو بعملةٍ أخرى أو بلا رقم", [err_, posted, off, said[-160:]])
check(RD.reasons("live", {"rng_q": {"x": 1}}, {"done": True, "clean": 10}) and RD.reasons("live", {"dip_q": {"x": 1}}, {"done": True, "clean": 10}) and not RD.reasons("live", {}, {"done": True, "clean": 10}), "٨و ولا يُبدَّل حسابٌ وأمرُ النطاق لم يُسجَّل")

# ٩ قراءةُ الأسعار في الوسيط
BR.live = lambda: False


class Event(list):
    def __iadd__(self, f):
        self.append(f)
        return self

    def __isub__(self, f):
        self.remove(f)
        return self


class IB:
    def __init__(self, asks=(.8, .7), late=True, known=True):
        self.asks, self.late, self.known, self.errorEvent, self.log, self.t = list(asks), late, known, Event(), [], {}

    def isConnected(self):
        return True

    async def qualifyContractsAsync(self, *cs):
        for i, c in enumerate(cs):
            c.conId = 100 + i if self.known else 0

    def reqMarketDataType(self, n_):
        self.log.append(("type", n_))

    def reqMktData(self, c, *_a):
        """‏ib_async يعيد كائنَ العقد نفسَه وفيه أسعارُ القراءة السابقة."""
        t = self.t.setdefault(c.conId, NS(bid=.01, ask=.02, last=.03, bidSize=5.0, askSize=5.0, marketDataType=1))
        self.log.append(("ask", c.symbol, c.exchange, c.tradingClass))
        asyncio.get_running_loop().call_later(.05, self.fill, c, t)
        return t

    def fill(self, c, t):
        px = self.asks[c.conId - 100]
        if self.late:
            for f in list(self.errorEvent):
                f(1, 10167, "delayed", c)
        if px is not None:
            t.ask, t.askSize = px, 4.0

    def cancelMktData(self, c):
        self.log.append(("cancel", c.conId))

    def placeOrder(self, *_a):
        self.log.append(("ORDER",))


fk = types.ModuleType("ib_async")
fk.Option = lambda sym, exp, k_, r_, ex, multiplier="", currency="", tradingClass="": NS(symbol=sym, exchange=ex, strike=k_, right=r_, lastTradeDateOrContractMonth=exp, tradingClass=tradingClass, conId=0)
sys.modules["ib_async"] = fk
os.environ.update(IBKR_READONLY="yes", IBKR_BRIDGE_TOKEN="k")
BR.QUOTE_S = 1.0
LEG = {"sym": "XSPBW", "expiry": "20261223", "strike": 727.0, "right": "C"}
TWO = [LEG, {**LEG, "strike": 734.0, "right": "P"}]


def bridge(ib, body, path="/quotes", method="POST", token="k"):
    L_ = BR.Link(lambda: ib)
    L_.ib = ib
    L_.connected = lambda: True
    return asyncio.run(BR.route(L_, method, path, {"x-bridge-token": token}, json.dumps(body).encode()))


ib = IB()
try:
    code1, body1 = bridge(ib, {"legs": TWO})
    ib.asks = [None, .66]
    ib.log.clear()
    code2, body2 = bridge(ib, {"legs": TWO})
    ref = [bridge(IB(), {"legs": x_})[0] for x_ in ([], [LEG] * 5, [{**LEG, "sym": "SPXW"}], [{**LEG, "strike": 727.3}], [{**LEG, "right": "X"}], [{**LEG, "expiry": "2026"}], "x")] + [bridge(IB(known=False), {"legs": TWO})[0], bridge(IB(), {"legs": TWO}, token="bad")[0]]
    boom = ""
except Exception as e:                           # noqa: BLE001
    code1 = code2 = None
    body1 = body2 = {}
    ref, boom = [], f"{type(e).__name__}: {e}"
q1 = body1.get("quotes") or [{}, {}]
q2 = body2.get("quotes") or [{}, {}]
check(code1 == 200 and [x_.get("ask") for x_ in q1] == [.8, .7] and all(x_["type"] == 3 and x_["ask_size"] == 4.0 for x_ in q1) and ("ORDER",) not in ib.log and code2 == 200 and q2[0]["ask"] is None and q2[1]["ask"] == .66 and [x_ for x_ in ib.log if x_[0] == "cancel"] == [("cancel", 100), ("cancel", 101)]
      and ("type", 4) in ib.log and not ib.errorEvent, "٩ الوسيطُ يقرأ العرضَ المتأخّرَ ويقول نوعَه ولو كان للقراءة، ويُنهي طلبَه بعده — وسعرُ القراءة السابقة لا يُقرأ جديداً", [boom, code1, q1, q2])
check(ref == [422] * 8 + [401], "٩ب ولهذا العقد وحده وبأربعةٍ على الأكثر، ولمن معه الرمز", ref)

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)
