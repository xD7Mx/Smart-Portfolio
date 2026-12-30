#!/usr/bin/env python3
"""حارسُ D1236 — إدارةُ المخاطر والأهداف (المالك 2026-12-30 وكشفُه: «حاسبة لحجم الصفقة وهي فن إدارة المخاطر… بنظافة في الواجهة بدون كلام زيادة»، ثمّ «بإمكانك تغيير
الأرقام لأنها متغيرة بحسب رأس المال وهدف المضارب»، و«اجعلها تلقائية وبنفس الوقت الوقف المتحرك من ضمنها وبنفس الوقت قابلة للتعديل»).

السوقُ المصنوعُ والحسابُ الوهميُّ من حارسَي المضاربة وعدد العقود (‏day_d1232 · ‏lots_d1233):

  ١ حاسبةُ كشفه: 3,000$ بنصيب 20٪ ووقف 25٪ ⇐ مبلغٌ 600 وخسارةٌ 150 وهدفٌ 300 — والتلقائيُّ نصيبُ القاعدة ووقفٌ عند النصف
  ٢ والنصيبُ يحكم الشراء: لا أمرَ فوقه، ولا شراءَ بما لا يسع عقداً
  ٣ الوقفُ يبيع عنده لا قبله ولو ثبتت الجهة، والمتحرّكُ والهدفُ كذلك، والنتيجةُ واحدةٌ في الموضعين
  ٤ وما اشتُري يتبع إعداداتِ الخروج إن تغيّرت (‏D1239)، وصفقةٌ من قبلها بلا وقفٍ لا يبيعها وقف
  ٥ الإعدادُ: ما يُقبل وما يُرفض، ويبقى مع محفظةٍ جديدة، ولا يقرؤه الامتحان
  ٦ الأهدافُ الثلاثةُ ومحطّاتُها — و‏D1237 (المالك: «احذف هدف الأسبوع وهدف اليوم وهدف الشهر وخلي تبويب الأهداف… قابلاً لتعديل الاسم والرقم»): اسمُ كلّ هدفٍ ورقمُه بيده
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
_SB = tempfile.mkdtemp(prefix="sp_d1236_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_big as BG           # noqa: E402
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
check, at, Account, go, book, radar, fresh_all, spot_for, SPOT, SIDE = (globals()[k] for k in ("check", "at", "Account", "go", "book", "radar", "fresh_all", "spot_for", "SPOT", "SIDE"))
SIDE["rows"] = lambda hm: (32, 40, 5, 5)

# ١ الحاسبة
sheet, auto = DY.risk(book(3000.0, size=20, cut=25, aim=50)), DY.risk(book(250.0))
main = lambda x: {k: v for k, v in x.items() if k not in ("auto", "keep", "legs")}      # noqa: E731
check(main(sheet) == {"amount": 600.0, "size": 20.0, "loss": 150.0, "loss_pct": 5.0, "gain": 300.0, "gain_pct": 10.0}, "١ كشفُ المالك: 3,000$ ونصيبُ 20٪ ووقفُ 25٪ ⇐ ‏600 و150 (5٪ من الرصيد) و300", sheet)
check(main(auto) == {"amount": 212.5, "size": 85.0, "loss": 106.25, "loss_pct": 42.5, "gain": None, "gain_pct": None} and (auto["keep"], auto["auto"]) == (20, {"size": 85, "cut": 50, "trail": 15})
      and {k: T.cfg(T.fresh(250.0, True, "us"))[k] for k in ("size", "cut", "trail", "aim")} == dict.fromkeys(("size", "cut", "trail", "aim")) and DY.risk(book(250.0, trail=0))["keep"] is None
      and [DY.risk(book(x))["amount"] for x in (1000.0, 5000.0)] == [round(BG.share(x) * x, 2) for x in (1000.0, 5000.0)], "١ب والافتراضيُّ تلقائيٌّ كلُّه: نصيبُ القاعدة يصغر كلّما كبر الرصيد، ووقفٌ عند نصف الثمن، ومتحرّكٌ بـ15٪", auto)
none, cap = DY.risk(book(1000.0, size=30, cut=0)), DY.risk(book(9000.0, size=50))
check((none["loss"], none["loss_pct"]) == (300.0, 30.0) and cap["amount"] == DY.CAP == 1500.0, "١ج وبلا وقفٍ يُحسب المبلغُ كلُّه خسارةً، ولا يُعرض ما فوق حدّ البوّابة", (none, cap))


def opened(cap=250.0, rows=None, **kw):
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    A, st = Account(ask=99.0), book(cap, **kw)
    d = go(A, "10:30", "10:42", st)
    if d["rows"]:
        A.ask = d["rows"][0]["ask"]
        A.bid = round(A.ask * .98, 2)
        go(A, "10:42", "10:44", st)
    return A, st


# ٢ النصيبُ يحكم الشراء
sizes = {}
for n in (10, 20, 50):
    A, st = opened(5000.0, size=n)
    r = DY.load()["rows"][0]
    sizes[n] = (r["qty"], round(100 * r["ask"] * r["qty"], 2), 100 * r["ask"] * r["qty"] + T.FEE <= 5000 * n / 100 + .01, abs(DY.money(book(5000.0, size=n), A.now) - (5000 * n / 100 - T.FEE)) < .01)
A, st = opened(250.0, size=10)
check(all(x[2] and x[3] for x in sizes.values()) and sizes[10][0] < sizes[20][0] <= sizes[50][0] <= DY.MOST and not A.log and DY.load()["why"] == "لا عقد يناسب الرصيد في جهة السوق.",
      "٢ لا أمرَ فوق النصيب الذي حدّده، وما لا يسع عقداً لا يُشترى ويُقال", (sizes, DY.load()["why"]))

# ٣ الوقفُ والهدف
seen = {}
for name, kw, near, hit, why in (("وقف", {"cut": 25}, .78, .72, "stop"), ("نصف", {}, .55, .48, "stop"), ("هدف", {"aim": 50}, 1.42, 1.53, "take"),
                                 ("متحرّك", {}, 1.4, 1.17, "lock"), ("متحرّك 30", {"trail": 30}, 1.6, 1.1, "lock")):
    A, st = opened(**kw)
    r = DY.load()["rows"][0]
    A.bid = round(spot_for(r, near), 2)
    d = go(A, "11:00", "11:03", st)
    mid = d["rows"][0]["bk"]["state"]
    A.bid = round(spot_for(r, hit), 2)
    d = go(A, "11:05", "11:08", st)
    b, c = d["rows"][0]["bk"], (st["closed"] or [{}])[0]
    seen[name] = (mid, b["state"], b.get("out"), c.get("reason"), A.own, c.get("exit_px") == b.get("exit_px"), round(c.get("pl", 0), 2) == round(b.get("pl", 1), 2) and round(st["cash"], 2) == round(250 + b["pl"], 2), b["pl"] > 0)
check(all(v == ("exits", "closed", w := {"هدف": "take", "وقف": "stop", "نصف": "stop"}.get(k, "lock"), w, 0, True, True, w != "stop") for k, v in seen.items()), "٣ يُباع عند الوقف والمتحرّك والهدف لا قبلها، والجهةُ كما هي، والنتيجةُ واحدةٌ في الموضعين", seen)
A, st = opened(cut=0, trail=0)
free = []
for i, x in enumerate((1.7, .3)):
    A.bid = round(spot_for(DY.load()["rows"][0], x), 2)
    free.append(go(A, f"11:0{4 * i}", f"11:0{4 * i + 3}", st)["rows"][0]["bk"]["state"])
check(free == ["exits", "exits"] and st["positions"][0]["lock"] is None, "٣ب وبلا وقفٍ ولا متحرّكٍ يبقى حتى يومه أو انقلاب الجهة", free)

# ٤ إعدادُه عند شرائه
A, st = opened(cut=25)
p, was = st["positions"][0], st["positions"][0]["cut"]
why = list(p["why"])
T.apply_settings(st, {"cut": 0})
go(A, "11:00", "11:02", st)
A.bid = round(spot_for(DY.load()["rows"][0], .3), 2)
kept = go(A, "11:02", "11:06", st)["rows"][0]["bk"]
old = {"type": "call", "bk": {"fill_px": 2.0}}
check((was, p["cut"], p["aim"]) == (.25, 0, 0) and any("وقف الخسارة 25% من سعر الشراء، والوقف المتحرك 15% دون أعلى سعر، ورفع الوقف إلى نصف الربح متى بلغ 20%." in w for w in why) and kept["state"] == "exits" and A.own == 1 and DY.leave(old, .5, at(DAY, "11:00"), False) is None, "٤ وقفُ الصفقة ما في الإعدادات الآن ولو تغيّر بعد شرائها (‏D1239)، وصفقةٌ من قبلُ لا تُباع بوقفٍ لم يكن لها", (p.get("cut"), kept))

# ٥ الإعداد
st, bad = book(), []
KEYS = ("size", "cut", "trail", "aim")
now_ = lambda: [T.cfg(st)[k] for k in KEYS]                            # noqa: E731
said, got = T.apply_settings(st, dict(zip(KEYS, (20, 25, 30, 100)))), now_()
off, got0 = T.apply_settings(st, {"cut": 0, "trail": 0}), now_()
back, got2 = T.apply_settings(st, dict.fromkeys(KEYS)), now_()
for x in ({"size": 3}, {"size": 0}, {"cut": 7}, {"cut": True}, {"trail": 60}, {"aim": "x"}, {"aim": -50}, {"aim": 3}, {"size": 20, "cut": 99}):
    try:
        T.apply_settings(st, x)
        bad.append(x)
    except ValueError:
        pass
check(said == ["حجم الصفقة: 20%", "وقف الخسارة: 25%", "الوقف المتحرك: 30%", "الهدف: 100%"] and got == [20, 25, 30, 100] and off == ["وقف الخسارة: بلا وقف", "الوقف المتحرك: بلا وقف"] and got0 == [20, 0, 0, 100]
      and back == ["حجم الصفقة: تلقائي", "وقف الخسارة: تلقائي", "الوقف المتحرك: تلقائي", "الهدف: تلقائي"] and got2 == [None] * 4 and not bad and now_() == [None] * 4,
      "٥ يُقبل ما بين الحدّين وحدَه، والمرفوضُ لا يغيّر شيئاً معه، ويعود كلُّه تلقائيّاً", (said, got, off, got0, back, got2, bad))
for m, live in (("lab", False), ("us", True)):
    x = T.fresh(250.0, True, m)
    was, T.main_book = T.main_book, (lambda s: True) if live else T.main_book
    try:
        T.apply_settings(x, {"size": 20})
        bad.append((m, live))
    except ValueError:
        pass
    T.main_book = was
who = sorted(p.name for p in (ROOT / "backend/app").rglob("*.py") if "DY.SPAN" in (s := p.read_text(encoding="utf-8")) or "SPAN = {" in s)
exam = src("backend/app/services/broker_drill_idx.py") + src("backend/app/services/broker_single.py")
check(not bad and who == ["saqr_day.py", "saqr_trader.py"] and "saqr_day" not in exam, "٥ب وهو لمحفظة صقر المتّصلة بالحساب التجريبيّ وحدَها، ولا يقرؤه الامتحان", (bad, who))

# ٦ الأهداف
st, bad = book(250.0), []
own = T.goals(st)["aims"]
said = T.apply_settings(st, {"aims": [{"name": "  سيارة   جديدة ", "amount": "5000"}, {"name": "", "amount": 20000}, {"name": "بيت", "amount": 300000}]})
mine = T.goals(st)["aims"]
for x in ([], [{"name": "أ", "amount": 5000}], "x", [{"name": "أ" * 25, "amount": 50}] * 3, *([{"name": "أ", "amount": n}] * 3 for n in (9, -5, 0, None, True, "x", 1.5, 10**9 + 1, "٥٠٠"))):
    try:
        T.apply_settings(st, {"aims": x})
        bad.append(x)
    except ValueError:
        pass
kept = T.goals(st)["aims"] == mine
back, sa = T.apply_settings(st, {"aims": None}) and T.goals(st)["aims"] == own, T.fresh(1000.0, True, "sa")
try:
    T.apply_settings(sa, {"aims": None})
    bad.append("sa")
except ValueError:
    pass
check([(a["name"], a["amount"], a["marks"]) for a in own] == [("الهدف الأول", 10000, [3000, 5000, 10000]), ("الهدف الثاني", 100000, [30000, 50000, 100000]), ("الهدف الثالث", 1000000, [300000, 500000, 1000000])], "٦ أهدافُ كشفه الثلاثةُ معاً، بمحطّتين قبل كلٍّ منها", own)
check([(a["name"], a["amount"], a["marks"][0]) for a in mine] == [("سيارة جديدة", 5000, 1500), ("الهدف الثاني", 20000, 6000), ("بيت", 300000, 90000)] and said == ["الأهداف: سيارة جديدة 5,000$، الهدف الثاني 20,000$، بيت 300,000$"] and not bad and kept and back,
      "٦ب ‏D1237 وكلُّ هدفٍ يُعدَّل اسمُه ورقمُه، والمرفوضُ لا يغيّر شيئاً، وتعود إلى أصلها", (mine, bad, kept, back))

# ٧ الواجهة
ui, us, br, home = (src(f"frontend/src/components/saqr/{x}.tsx") for x in ("SaqrSettings", "SaqrUs", "SaqrBroker", "SaqrHome"))
opts = [f"min: {lo}, max: {hi}" for lo, hi in DY.SPAN.values()]
check("owner && dailyRuns(s!) && <Risk" in us and "!!owner && sq && dailyRuns(sq) && <Risk s={sq} panel />" in br and all(o in ui for o in opts) and f"min: 1, max: {DY.MOST}" in ui and 'marketApi.saqrSettings(x, "us")' in ui and "الأسبوع" not in home[home.index("function Aim("):home.index("export function Weeks")] and "edit={owner}" in home,
      "٧ بطاقةٌ واحدةٌ في إعدادات محفظة صقر وحساب الوسيط، بخيارات الخادم نفسِها", opts)

print("\n" + ("✘ سقط الحارس" if fail else "✔ إدارةُ المخاطر: تلقائيّةٌ وتُعدَّل، ومبلغُ الصفقة وخسارتُها وهدفُها كما في كشف المالك، والوقفُ والمتحرّكُ والهدفُ تبيع عندها، والأهدافُ الثلاثةُ بمحطّاتها."))
sys.exit(fail)
