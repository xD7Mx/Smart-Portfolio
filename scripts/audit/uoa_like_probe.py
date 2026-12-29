#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-29، وأشار إلى كول ‏SPY 736 لليوم نفسِه بـ1.08 وقد ربح 165٪: «لماذا لم ندخله؟ … استهدف عقوداً بهذا الشكل: سعرٌ مناسبٌ وربحٌ قويّ»):
كلُّ عقدٍ رصده الرادارُ بهذا الشكل — ينتهي اليومَ أو غداً، وثمنُه بين 40 و245$ — وما صار إليه، فيُعرف كم منه ربح وكم انتهى بلا ثمن.
  ١ يوماً يوماً: كم عقدَ كولٍ وبوتٍ رُصد، وكم بلغ الضعفَ، وكم خسر نصفَ ثمنه فأكثر عند آخر سعرٍ في يومه
  ٢ ما كان يستطيع مضاربٌ أن يختاره لحظتَها: الأعلى مالاً في أوّل مسحٍ بعد نصف ساعة، ومع اتّجاه السوق وعكسَه
  ٣ والشركاتُ بالثمن نفسِه لأسبوعٍ فأقلّ
البيعُ بالعرض أو آخر صفقة كلَّ نصف ساعة، وفارقُ 3٪ في كلّ جهة. لا يكتب شيئاً ولا يذكر حساباً ولا محفظة."""
import asyncio
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app" if os.path.isdir("/app/app") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../backend"))
from app.services import uoa as U                                   # noqa: E402

COST, LO, HI = .03, .40, 2.45
FUND = {"SPY", "QQQ", "IWM", "^SPX"}


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def ny(t):
    return t - timedelta(hours=5)                                   # ديسمبر — توقيتُ الشتاء


def play(a, tp=None):
    """(ما قُبض ٪، أعلى ما بلغه ٪): أمرُ بيعٍ عند الهدف إن وُضع، وإلا آخرُ سعرٍ قبل انتهائه — أو قبل إغلاق الغد لما ينتهي بعده."""
    buy, last, top = a["entry"] * (1 + COST), None, 0.0
    t0 = when(a).strftime("%Y-%m-%dT%H:%M")
    days = sorted({t[:10] for t, _ in a.get("ticks") or [] if t > t0})
    end = min(a["expiry"], days[1] if len(days) > 1 and days[0] == a["date"] else days[0] if days else a["expiry"])
    for t, px in a.get("ticks") or []:
        if t <= t0 or t[:10] > end:
            continue
        top, last = max(top, px), px
        if tp and px >= a["entry"] * (1 + tp):
            return (a["entry"] * (1 + tp) * (1 - COST) / buy - 1) * 100, (top / a["entry"] - 1) * 100
    return (None, None) if last is None else ((last * (1 - COST) / buy - 1) * 100, (top / a["entry"] - 1) * 100)


def show(v, tp=None):
    r = [x for x in (play(a, tp) for a in v) if x[0] is not None]
    if not r:
        return "—"
    w = [x for x, _ in r]
    return f"{len(r):3d} عقداً · ربح {100 * sum(x > 0 for x in w) / len(w):3.0f}٪ · المتوسّط {sum(w) / len(w):+5.0f}٪ · بلغ الضعفَ {100 * sum(t >= 100 for _, t in r) / len(r):3.0f}٪ · خسر نصفَه فأكثر {100 * sum(x <= -50 for x in w) / len(w):3.0f}٪"


async def main():
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("dte") is not None and LO <= a["entry"] <= HI]
    idx = [a for a in al if a["symbol"] in FUND and a["dte"] <= 1]
    five = {}
    try:
        from app.services.market_data import market_service as M
        five = {b["date"]: b["close"] for b in await M.get_bars("SPY", "5m") or [] if b.get("close")}
    except Exception as e:                                          # noqa: BLE001
        print("شموعُ SPY لم تُقرأ:", type(e).__name__)
    ry = lambda t: (t + timedelta(hours=3)).strftime("%Y-%m-%d %H:%M")                    # noqa: E731

    def move(a):
        """حركةُ SPY من افتتاح يومه إلى لحظة الرصد ٪"""
        k = ry(when(a))
        v = [c for x, c in sorted(five.items()) if x[:10] == k[:10] and x <= k]
        return (v[-1] / v[0] - 1) * 100 if len(v) > 1 else None
    print(f"عقودُ اليوم والغد على {'، '.join(sorted(FUND))} بثمن {LO * 100:.0f}–{HI * 100:.0f}$: {len(idx)} رصداً في {len({a['date'] for a in idx})} يوماً")
    print("\n١ يوماً يوماً — البيعُ بآخر سعر")
    for d in sorted({a["date"] for a in idx}):
        v = [a for a in idx if a["date"] == d]
        for nm, k in (("كول", "call"), ("بوت", "put")):
            print(f"  {d} {nm}: {show([a for a in v if a['type'] == k])}")
    print("\n   الكلّ: كول", show([a for a in idx if a["type"] == "call"]), "‖ بوت", show([a for a in idx if a["type"] == "put"]))
    for tp in (.3, .5, 1.0):
        print(f"   بهدف +{tp * 100:.0f}٪: كول", show([a for a in idx if a["type"] == "call"], tp), "‖ بوت", show([a for a in idx if a["type"] == "put"], tp))
    print("\n٢ ما يُختار لحظتَها: عقدٌ واحدٌ كلَّ يوم — الأعلى مالاً في أوّل مسحٍ يراه (10:00–10:20 بنيويورك)")
    first = defaultdict(list)
    for a in idx:
        t = ny(when(a))
        if a["dte"] == 0 and (t.hour, t.minute) >= (9, 55) and (t.hour, t.minute) <= (10, 25):
            first[a["date"]].append(a)
    rules = {"الأعلى مالاً من الجهتين": lambda v: v, "الأعلى مالاً من الكول": lambda v: [a for a in v if a["type"] == "call"], "الأعلى مالاً من البوت": lambda v: [a for a in v if a["type"] == "put"],
             "مع حركة السوق من افتتاحه": lambda v: [a for a in v if (m := move(a)) is not None and (m > 0) == (a["type"] == "call")],
             "عكسَ حركة السوق من افتتاحه": lambda v: [a for a in v if (m := move(a)) is not None and (m > 0) != (a["type"] == "call")]}
    for nm, f in rules.items():
        got = [max(x, key=lambda a: a["prem"]) for d in sorted(first) if (x := f(first[d]))]
        print(f"  {nm}: {show(got)}")
        print("     ", " · ".join(f"{a['date'][5:]} {a['symbol']} {a['strike']:g}{'ك' if a['type'] == 'call' else 'ب'} {a['entry']:.2f}→{r:+.0f}٪" for a in got if (r := play(a)[0]) is not None))
    print("\n٣ عقودُ الشركات بالثمن نفسِه لأسبوعٍ فأقلّ — من لحظة الرصد إلى آخر الغد")
    co = [a for a in al if a["symbol"] not in U.ETFS and not a["symbol"].startswith("^") and a["dte"] <= 7]
    for d in sorted({a["date"] for a in co}):
        v = [a for a in co if a["date"] == d]
        print(f"  {d}: كول {show([a for a in v if a['type'] == 'call'])} ‖ بوت {show([a for a in v if a['type'] == 'put'])}")
    for tp in (None, .3, .5, 1.0):
        print(f"   {'بلا هدف' if tp is None else f'بهدف +{tp * 100:.0f}٪'}: كول", show([a for a in co if a["type"] == "call"], tp), "‖ بوت", show([a for a in co if a["type"] == "put"], tp))


asyncio.run(main())
