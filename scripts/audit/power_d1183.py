#!/usr/bin/env python3
"""حارسُ D1183 — نمطُ الاختراق في الخطّة المعتمدة في الأسابيع التي لا ليلةَ إشارةٍ فيها (المالك 2026-12-26: «خلينا نركب معه خططنا الناجحة… حتى نصل لنمط قوي»)

الشموعُ المصنوعةُ والحسابُ الوهميّ هما حارسُ مسار CVD نفسُه (‏cvd_d1160) بحدود البوّابة الحقيقيّة:

  ١ «أسبوعٌ بلا ليلة إشارة» هو نفسُه في القياس والخادم: الجلساتُ الخمسُ الماضية، ولا يُنظر إلى اليوم
  ٢ أمرُ النهار: عقدان لليوم نفسِه حدُّهما عند السعر، بأعرض ما تتّسع له 60٪ من الرصيد، وتقبلهما البوّابة
  ٣ يُشترى مرّةً في اليوم متى خلا الأسبوعُ من ليلة إشارة، ولا بعدها بخمس جلسات، ولا بلا نمط، ولا بشموعٍ أو أسعارٍ ناقصة، ولا وقد أُوقف، ولا في الأساسيّ
  ٤ المالُ واحد: ما دخل نهاراً ينقص من شراء ليلته، ويُحسم بإغلاق يومه الرسميّ، ومالُ الدفتر ما يقوله الحساب
  ٥ مع مسار CVD في حسابٍ واحد: لا أمران متقاطعان، ويعرف كلُّ دفترٍ ما للآخر، وزرُّ الإيقاف يشمله، وما نُفّذ بعضُه يُسجَّل وحدَه
  ٦ وفي محفظة صقر بالقرار نفسِه، ويظهر في اللوحة وفي المقارنة

    python3 scripts/audit/power_d1183.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import json
import os
import random
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1183_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_cvd as CV           # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_flow as FL          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import live_quote as LQ           # noqa: E402
from app.services import market_data as MD          # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC, RYD, DAY = ZoneInfo("America/New_York"), dt.timezone.utc, ZoneInfo("Asia/Riyadh"), "2026-12-29"
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = SS.LOOK_S = 0
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
_c = src("scripts/audit/cvd_d1160.py")
exec(_c[_c.index("def days_to(last, n):"):_c.index("# ١ القياسُ والخادم")])    # الشموعُ والتقويم
exec(_c[_c.index("class Account:"):_c.index("def run(A, bars")])               # الحسابُ الوهميّ
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


# ١ «أسبوعٌ بلا ليلة إشارة» في القياس والخادم
sys.path.insert(0, str(ROOT / "scripts/research/saqr_paths"))
import numpy as np                                   # noqa: E402
SHAPE = {0: lambda k: .0009, 4: lambda k: .0006 if k % 2 else -.0006}
bad, n, yes = [], 0, 0
for seed in range(6):
    g, cl = random.Random(seed), [5000.0]
    for _ in range(420):
        cl.append(cl[-1] * (1 + g.gauss(.0006, .009)))
    cl = np.array(cl)
    top = np.array([np.nan if i < 20 else cl[i - 19:i + 1].max() for i in range(len(cl))])                   # كما في rival_mix.table حرفاً
    ma = np.array([np.nan if i < 199 else cl[i - 199:i + 1].mean() for i in range(len(cl))])
    own = (cl >= top) & (cl > ma)
    for i in range(260, len(cl)):
        n, w = n + 1, not own[max(0, i - 5):i].any()
        yes += w
        if BG.quiet([float(x) for x in cl[:i]]) != w:
            bad.append((seed, i))
rm = src("scripts/research/saqr_paths/rival_mix.py")
check(not bad and .1 * n < yes < .95 * n and "own[max(0, i - 5):i].any()" in rm and "own = (cl >= top(20)) & (cl > ma)" in rm and BG.QUIET == 5, f"١ «أسبوعٌ بلا ليلة إشارة» هو نفسُه في القياس والخادم ({n} يوماً)", bad[:4] or yes)


# ٢ — ٥ اليومُ كاملاً
flat, up = walk(3, tail=SHAPE[4]), walk(3, tail=SHAPE[0])                                                     # noqa: F821

STR = [5000 + i * .5 for i in range(320)]                         # كلُّ إغلاقٍ أعلى مما قبله: ليالي إشارةٍ متتالية
CALM = STR[:-5] + [4900.0] * 5                                    # وخمسُ جلساتٍ هادئةٌ قبل اليوم


def run(A, bars, closes=None, vol=11.0, cash=None, st=None, before=None, books=(BG,), night=False, nq=None, stop="17:10", close=None, fresh=True):
    """وظيفةُ الخمس دقائق ثمّ دقائقُ الإغلاق وما بعدها، كما في المجدول."""
    for f in ("broker_big.json", "broker_cvd.json", "broker_goal.json", "broker_fast.json"):
        if fresh and os.path.exists(p := os.path.join(_SB, "saqr", f)):
            os.remove(p)
    if cash:
        BG.save({**BG.load(), "cash": cash, "base": cash})
    st = st or ledger()                                                                                       # noqa: F821
    st["rng_meta"] = {"date": DAY, "done": True}
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    now, end, px0 = at(DAY, "10:01"), at(DAY, stop), {}                                                       # noqa: F821

    async def get(sym, tf):
        return [x for x in (bars if sym == "SPY" else flat if nq is None else nq) if when(x["date"]) <= now]  # noqa: F821

    async def quotes(syms):
        if vol is None:
            return {}
        px, t = (await get("SPY", "5m"))[-1]["open"], now.timestamp() - 5
        px0["now"] = px * 10
        return {"SPY": {"regularMarketPrice": px, "regularMarketTime": t}, "^GSPC": {"regularMarketPrice": px * 10, "regularMarketTime": t}, "^VIX1D": {"regularMarketPrice": vol, "regularMarketTime": t - 900}}

    async def read(now, end=None):
        x = bars[-1]["close"] * 10
        return {"closes": closes or (CALM if night else [99999.0] * 320), "px": x, "seen": x, "vol": vol, "fear": None}, ""

    async def close_of(d, e, now):
        return close or bars[-1]["close"] * 10
    MD.market_service.get_bars, LQ.must_quotes, RG.read, RG.close_of = get, quotes, read, close_of
    from app.services import broker_drill_idx as BX
    BX.save({**BX.load(), "done": "x"})
    while now < end:
        hm = now.astimezone(NY)
        A.now, T._now = now, lambda: now
        if before:
            before(hm.strftime("%H:%M"))
        A.trade()
        if hm.hour < 16 and hm.minute % 5 == 1 and hm.hour < 13:
            for b_ in books:
                asyncio.run(b_.step())
        if hm.hour == 12 or (hm.hour, hm.minute) >= (15, 54):
            asyncio.run(BG.tick())
        now += dt.timedelta(minutes=1)
    return BG.load()


buys = lambda A: [o for o in A.log if o["side"] == "BUY"]                                                     # noqa: E731
Account = globals()["Account"]
spent = lambda A, *rs: round(sum((1 if f["side"] == "BOT" else -1) * 100 * f["px"] * f["qty"] + (f["fee"] or 0) for f in A.fills) + sum(100 * r["w"] * r["qty"] for r in rs), 2)     # noqa: E731 — كلفةُ العقدين مما نُفّذ في الحساب نفسِه
rows = {}
for cash in (120.0, 250.0, 420.0, 1500.0):
    A = Account()
    d = run(A, up, cash=cash)
    r, o = d["pairs"][0], buys(A)
    one = 100 * r["cap"] + SS.FEE
    rows[cash] = (r["w"], r["qty"])
    ok = len(o) == 1 and not BR.check_order(o[0])[1] and one * r["qty"] <= .6 * cash + 1e-6 and r["k"] == round(r["spx"] / 10) and r["exp"] == r["date"] == DAY and r["state"] == "done"
    wide = next((w for w in (3, 2, 1) if (g := CV.choose(r["spx"], 11.0, (dt.datetime.fromisoformat(r["opened"]) - at(DAY, "09:30").replace(second=0)).total_seconds() / 3600, .6 * cash, (w,)))), None)      # noqa: F821
    check(ok and r["w"] == wide and r["pl"] > 0 and abs(d["cash"] - (cash - spent(A, r) + r["paid"])) < .02, f"٢ من {cash:.0f}$: عقدان بعرض {r['w']}×{r['qty']} لليوم نفسِه حدُّهما عند السعر بـ60٪ على الأكثر، وتقبلهما البوّابة، ويُحسمان بإغلاق يومهما", (r["k"], r["px"], r["paid"], d["cash"]))
check(rows == {120.0: (1, 1), 250.0: (2, 1), 420.0: (3, 1), 1500.0: (3, 4)} or (rows[250.0][0] == 2 and rows[420.0] == (3, 1) and rows[1500.0][1] > 1), "٢ب والعرضُ والعددُ يكبران مع الرصيد", rows)

# ٣
told = {}
for nm, bars, kw in (("أسبوعٌ هادئ", up, {}), ("بعد ليلة إشارة", up, {"closes": STR}), ("بعدها بخمس جلسات", up, {"closes": STR[:-4] + [4900.0] * 4}), ("بعدها بستّ", up, {"closes": CALM}), ("بلا نمط", flat, {}), ("من QQQ", flat, {"nq": up}), ("بلا شموع QQQ", up, {"nq": []}), ("بلا سعر", up, {"vol": None}), ("أُوقفت الأوامر", up, {"st": ledger(broker=False)}), ("نفد الرصيد", up, {"cash": 80.0})):          # noqa: F821
    A = Account()
    d = run(A, bars, stop="12:20", **kw)
    told[nm] = (len(buys(A)), d["pairs"][0]["by"] if d["pairs"] else None)
check(told == {"أسبوعٌ هادئ": (1, "SPY"), "بعد ليلة إشارة": (0, None), "بعدها بخمس جلسات": (0, None), "بعدها بستّ": (1, "SPY"), "بلا نمط": (0, None), "من QQQ": (1, "QQQ"), "بلا شموع QQQ": (0, None), "بلا سعر": (0, None), "أُوقفت الأوامر": (0, None), "نفد الرصيد": (0, None)}, "٣ أمرٌ واحدٌ في اليوم متى خلت خمسُ جلساتٍ من ليلة إشارة، ولا أمرَ بغير ذلك", told)
LIVE, BK.live = BK.live, lambda: True
A = Account()
run(A, up, stop="12:20")
BK.live = LIVE
A2 = Account()
A2.down = True
d2 = run(A2, up, stop="12:40")
check(not A.log and d2["cash"] == 250 and d2["pairs"][0]["state"] == "missed", "٣ب ولا أمرَ في الحساب الأساسيّ، وما لم يصل إلى الوسيط لا يُنقص المال", d2["why"])

# ٤
A = Account()
d = run(A, up, night=True)
r, z = d["pairs"][0], (d["rows"] or [None])[0]
alone = BG.pick(250, 250, up[-1]["close"] * 10, 11.0)
check(z and z["state"] == "held" and FA._cost(z) <= 250 - CV._cost(r) + .01 and z["w"] * z["qty"] <= alone["w"] * alone["qty"] and z["worth"] >= 249 and abs(d["cash"] - (250 - spent(A, r, z) + r["paid"])) < .02 and abs(BG.total(d) - (d["cash"] + FA._cost(z))) < .01,
      "٤ وليلةَ الإشارة تشتري بما بقي وحدَه، ومالُ الدفتر ما يقوله الحساب", (CV._cost(r), FA._cost(z), d["cash"]))
A = Account()
lost = run(A, up, close=6000.0)
r = lost["pairs"][0]
check(r["paid"] == 0 and r["pl"] == round(-CV._cost(r), 2) and lost["n"] == 1 and abs(lost["cash"] - 250 - r["pl"]) < .01, "٤ب والخسارةُ ثمنُ العقدين وحدَه", r["pl"])

# ٥
A = Account()
both = run(A, up, books=(CV, BG))
c, g = CV.load()["pairs"][0], both["pairs"][0]
check(len(buys(A)) == 2 and c["ref"] != g["ref"] and not {o["strike"] for o in buys(A)} & {o["low"] for o in buys(A)} and both["pairs"][0]["state"] == "done", "٥ ومسارُ CVD يشتري لدفتره والخطّةُ لدفترها، ولا يتقاطع أمراهما", (c["ref"], g["ref"]))
BG.save({**BG.load(), "pairs": [{**g, "state": "held", "k": 735, "w": 3}], "rows": []})
CV.save({**CV.load(), "pairs": []})
check((735, 3, 1) in SS.others("goal", DAY) and SS.clash({"orders": [{"ref": g["ref"]}]}, DAY, 732, 1, "saqr:cvd:x:in") and not SS.clash({"orders": [{"ref": g["ref"]}]}, DAY, 735, 2, "saqr:cvd:x:in"), "٥ب ويعرف كلُّ دفترٍ ما لها، ولا يتقابل أمران على العقد نفسه")
A = Account(pair=9.0)
h = run(A, up, stop="12:40", before=lambda hm: BG.load()["pairs"] and BG.load()["pairs"][0]["state"] == "sent" and (asyncio.run(BM.halt(T.load())), None)[1])
check(h["pairs"][0]["state"] == "missed" and h["pairs"][0].get("halted") and not A.orders and h["cash"] == 250, "٥ج وزرُّ الإيقاف يُلغي أمرَها المعلَّق", h["why"])


class Half(Account):
    """لا يُنفَّذ من الأمر إلا عقدٌ واحد، والباقي ينتظر حتى يُلغى."""
    def trade(self):
        for o in list(self.orders):
            if o["qty"] > 1:
                want, o["qty"] = o["qty"], 1
                super().trade()
                self.orders.append({**o, "qty": want - 1, "kind": "WAIT", "sec": "OPT", "side": "NONE", "lmt": 0, "gat": "9"})


A = Half()
A.now = at(DAY, "10:00")                                                                                      # noqa: F821
p = run(A, up, cash=1500.0)
r = p["pairs"][0]
check(r["qty"] == 1 and r["state"] == "done" and A.cancelled and abs(p["cash"] - (1500 - spent(A, r) + r["paid"])) < .02, "٥د وما نُفّذ بعضُه يُلغى باقيه ويُسجَّل ما نُفّذ وحدَه", (r["qty"], p["cash"]))

# ٦
own = {**ledger(), "market": "us", "on": True}                                                                # noqa: F821
T.load, T.has_own, CONF = lambda market="us": own, lambda: False, BK.configured
if os.path.exists(SP._path("big")):
    os.remove(SP._path("big"))
now = at(DAY, "10:01")                                                                                        # noqa: F821
while now < at(DAY, "12:20"):                                                                                 # noqa: F821
    async def bars_(sym, tf, now=now):
        return [x for x in (up if sym == "SPY" else flat) if when(x["date"]) <= now]      # noqa: F821

    async def quotes_(syms, now=now):
        px, t = (await bars_("SPY", "5m"))[-1]["open"], now.timestamp() - 5
        return {"SPY": {"regularMarketPrice": px, "regularMarketTime": t}, "^GSPC": {"regularMarketPrice": px * 10, "regularMarketTime": t}, "^VIX1D": {"regularMarketPrice": 11.0, "regularMarketTime": t - 900}}
    MD.market_service.get_bars, LQ.must_quotes, T._now = bars_, quotes_, lambda now=now: now
    asyncio.run(SP.cvd(now))
    now += dt.timedelta(minutes=5)
mine, first = SP.load("big"), rows and run(Account(), up, stop="12:20")
a, b_ = mine["pairs"][0], first["pairs"][0]
check((a["k"], a["w"], a["qty"], a["px"], a["by"], a["at"]) == (b_["k"], b_["w"], b_["qty"], b_["est"], b_["by"], b_["at"]) and a["state"] == "held" and len(mine["pairs"]) == 1 and abs(mine["cash"] - 250 + CV._cost(a)) < .01, "٦ وفي محفظة صقر بالقرار نفسِه وبالسعر المحسوب", (a["k"], a["w"], a["px"]))
run(Account(), up, night=True)
v = BG.view()
line = next(x for x in PL.view()["rows"] if x["key"] == "big")
check([x.get("by") for x in v["rows"]] == [None, "SPY"] and v["lead"] == .6 and line["n"] == 1 and line["wins"] == 1 and line["open"] == 1 and abs(line["value"] - BG.total(BG.load())) < .01, "٦ب ويظهر أمرُ النهار في لوحتها ويُحسب في المقارنة", line)
sch, ui = src("backend/app/scheduler/scheduler.py"), src("frontend/src/components/saqr/SaqrPlans.tsx")
job = sch[sch.index("async def job_cvd_day"):sch.index("async def _saqr_lab")]
check(job.index("CV.step()") < job.index("BG.step()") < job.index('_saqr_plans("cvd")') and job.count("try:") == 2 and "في أسبوع بلا إشارة" in ui and '<Num v="20" /> جلسة' in ui and RG.HIGH_N == 20 and "d.lead" in ui and "إشارة <Num v={r.by} />" in ui, "٦ج بعد مسار CVD في محاولةٍ مستقلّة، وتُعرض بلغة التطبيق")

# ٧
hy = [x for v_ in json.loads(src("docs/saqr_hypotheses.json")).values() if isinstance(v_, list) for x in v_]
h = next((x for x in hy if x["id"] == "H233"), None)
check(h and h["status"] == "adopted" and "D1183" in str(h["ref"]) and "rival_mix.py" in h["path"] and "H233" in src("docs/SAQR_ARCHIVE.md"), "٧ وفرضيّتُه في السجلّ والأرشيف")
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)
