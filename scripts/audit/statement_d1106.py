#!/usr/bin/env python3
"""‏D1106 — «كشف الحساب» (المالك 2026-12-22: «كشفُ حسابٍ للصفقات عندما أحتاجه بتصميم تطبيقي الخاصّ ومحدّدَ التاريخ أو كاملاً، ليكون العمل مؤرَّخاً وموثَّقاً»).

  ١ أرقامُه من الدفتر: أوّلُ الفترة وآخرُها وما بينهما يستوي، والنقدُ المُعادُ حركةً حركةً هو نقدُ الدفتر، والأشهرُ متّصلة   ٢ فترةٌ من الوسط كذلك، وما قبلها رصيدٌ منقول
  ٣ دفترٌ لا يُطابق يُكتب فرقُه ولا يُخفى   ٤ وكلُّ محفظةٍ باسمها: وما ليس مالاً حقيقيّاً مكتوبٌ عليه في كلّ صفحة   ٥ وأسماءُ الصفقات بأنواعها
  ٦ رقمٌ لا يُعاد، والكشفُ نفسُه لا يصدر مرّتين، وما صدر لا يتغيّر بتغيّر الدفتر، وكشوفُ كلّ محفظةٍ وحدها   ٧ للمالك وحده، ويُعرض برابطٍ موقَّعٍ ينتهي
  ٨ وقسمُه في «الصفقات» مطويّ
"""
import asyncio
import datetime as dt
import os
import random
import re
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="sp_d1106_")
os.environ["LASTGOOD_PATH"] = os.path.join(TMP, "l.json")
os.environ["SP_STATE_DIR"] = TMP
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "backend")]
from app.services import saqr_rebound as RB, saqr_replay as RP, saqr_report as RPT, saqr_statement as S, saqr_trader as T  # noqa: E402

fail, UTC = 0, dt.timezone.utc


def check(ok, name, got=""):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" — {str(got)[:500]}"))
    fail |= not ok


# ── دفترٌ بدوالّ الدفتر نفسِها: أسهمٌ بدفعاتٍ وبيعٌ على جزأين، ونطاقٌ وعقدان يُحسمان، وإيداعٌ وسحب
def ledger(days=75, cap=200.0, seed=4):
    rnd, st, t0, iso = random.Random(seed), T.fresh(cap, True, "us"), dt.datetime(2026, 10, 5, 14, 0, tzinfo=UTC), T._iso
    st["started"], st["equity"] = iso(t0), [[iso(t0), cap]]
    at = lambda d, h=21: (t0 + dt.timedelta(days=d)).replace(hour=h).isoformat(timespec="seconds")          # noqa: E731
    for d in range(1, days):
        if (t0 + dt.timedelta(days=d)).weekday() < 5:
            held = next(iter(st["positions"]), None)
            if d % 9 == 0 and not held:
                px = 54 + rnd.random() * 4
                p = T.buy(st, {"contract": "TQQQ", "symbol": "TQQQ", "name": "ثلاثة أضعاف QQQ", "type": "stock", "ask": px, "bid": px, "price": px, "stop": 0.0}, 1 if st["cash"] < 700 else 4, ["x"], src="dip", px=px, kind="stock", fee=.35, at=at(d))
                p.update(dip=True, legs=[{"n": 1, "at": at(d), "qty": p["qty"], "px": round(px, 4), "fee": .35}], bk={"state": "held"})
            elif held and held.get("dip") and d % 9 == 4:
                px = held["entry_px"] * (1 + rnd.uniform(-.03, .07))
                if held["qty"] >= 4:
                    T.sell(st, RB.part_of(st, held, 1)["id"], px, "rebound", "", fee=.35, at=at(d))
                T.sell(st, held["id"], px, "rebound", "", fee=.35, at=at(d, 20))
            elif d % 5 == 1 and st["cash"] > 160:
                w = d % 2                                         # يومٌ بنطاقٍ ويومٌ بعقدين معاً (‏D1139)
                px, name, sides = (.87, "عند 7,350 فأعلى", [{"right": "C", "k": 735.0, "px": .87, "w": 1}]) if w else (1.505, "بين 7,310 و7,380", [{"right": "C", "k": 731.0}, {"right": "P", "k": 738.0}])
                p = T.buy(st, {"contract": "XSP" if w else "XSPBW", "symbol": "S&P 500", "name": name, "type": "range", "expiry": at(d + 1)[:10], "ask": px, "bid": px, "price": 7349.0, "stop": 0.0}, 1, ["x"], src="rng", px=px, kind="option", fee=2.4 if w else .36, at=at(d))
                p.update(rng=True, sides=sides)
                T.sell(st, p["id"], (1.0 if w else 2.0) if rnd.random() < .7 else (0.0 if w else 1.0), "settled", "", fee=0.0, at=at(d + 1, 20))
        if d in (30, 58):
            T._iso = lambda t=None, d=d: at(d, 15)
            T.fund(st, 300.0 if d == 30 else -120.0)
            T._iso = iso
        if (t0 + dt.timedelta(days=d)).weekday() < 5:
            st["equity"].append([at(d, 22), T.equity(st)])
    return st, t0 + dt.timedelta(days=days)


even = lambda s: abs(s["open"] + s["in"] - s["out"] + s["net"] + s["float"] - s["close"]) < .011       # noqa: E731
st, now = ledger()
d = S.build(st, now=now)
s, M = d["sum"], d["months"]
check(even(s) and d["check"]["diff"] == 0 and s["close"] == T.equity(st) and s["n"] == len(st["closed"]) >= 10 and s["in"] == 500 and s["out"] == 120
      and d["period"] == {"from": "2026-10-05", "to": "2026-12-19", "full": True}, "١ الأرقامُ من الدفتر: المعادلةُ تستوي، والنقدُ المُعادُ هو نقدُه", (s, d["check"], d["period"]))
check(len(M) == 3 and all(even(m) for m in M) and all(abs(a["close"] - b["open"]) < .011 for a, b in zip(M, M[1:])) and abs(M[-1]["close"] - s["close"]) < .011
      and abs(sum(m["net"] for m in M) - s["net"]) < .011 and s["pct"] is not None and abs(s["pct"] - T.twr(st)) < .6, "١ب والأشهرُ متّصلةٌ ومجموعُها المجموع، والعائدُ بلا أثر الإيداع", (M, s["pct"], T.twr(st)))
e = S.build(st, dt.date(2026, 11, 10), dt.date(2026, 12, 4), now)
q = e["sum"]
check(even(q) and not e["period"]["full"] and e["cash0"] > 0 and 0 < len(e["trades"]) < len(d["trades"]) and all("2026-11-10" <= x["closed"][:10] <= "2026-12-05" for x in e["trades"])
      and abs(e["cash0"] + sum(x["amt"] for x in e["cash"]) - e["cash"][-1]["bal"]) < .011, "٢ فترةٌ من الوسط: تستوي وحدها، وما قبلها رصيدٌ منقول", (q, e["cash0"], len(e["trades"])))
try:
    S.build(st, dt.date(2026, 12, 10), dt.date(2026, 12, 1), now)
    check(False, "٢ب فترةٌ معكوسةٌ تُرفض")
except ValueError as x:
    check("قبل بدايتها" in str(x), "٢ب فترةٌ معكوسةٌ تُرفض", x)
bad = {**st, "cash": round(st["cash"] + 7.5, 2)}
h = S.render(S.build(bad, now=now), "SQ-2026-0009", now)
check(S.build(bad, now=now)["check"]["diff"] == 7.5 and "7.50" in h and "تمّت المطابقة" not in h, "٣ دفترٌ لا يُطابق يُكتب فرقُه ولا يُخفى")

# ── محفظةُ التجارب على تاريخ السوق: دفترُها من دالّتها نفسِها
rnd, DAYS, x = random.Random(5), [], dt.date(2025, 1, 2)
while x <= dt.date(2026, 12, 22):
    if T.us_clock(dt.datetime.combine(x, dt.time(12), UTC)):
        DAYS.append(x.isoformat())
    x += dt.timedelta(days=1)
DATA, p, v, was = {k: {} for k in RP.SYMS}, 6000.0, 17.0, None
for x in DAYS:
    m = rnd.gauss(.0011, .008)
    p, v = p * (1 + m), max(10.0, min(45.0, v * (1 - 6 * m) + .15 * (16 - v)))
    DATA["^GSPC"][x], DATA["^VIX"][x], DATA["^VIX1D"][x] = round(p, 2), round(v, 2), round(v * .8, 2)
    for i, f, k in (("QQQ", "TQQQ", 1.3), ("SPY", "UPRO", 1.0)):
        DATA[i][x], DATA[f][x] = round(DATA[i].get(was, 600.0) * (1 + k * m), 2), round(DATA[f].get(was, 15.0) * (1 + 3 * k * m), 2)
    was = x
lab = T.fresh(1000.0, True, "lab")                              # يكفي سنةً من الصفقات أيّاً كانت نتيجتُها على سوقٍ مصنوع
lab["settings"], N2 = dict(T.LAB_START), dt.datetime(2026, 12, 23, 1, 0, tzinfo=UTC)
T._now = lambda: N2
lab = RP.walk(lab, DATA, "2026-01-20")
L = S.build(lab, now=N2)
check(even(L["sum"]) and L["check"]["diff"] == 0 and L["sum"]["n"] == len(lab["closed"]) > 5 and L["account"]["kind"] == "past" and len(L["months"]) == 12, "١ج ومحفظةُ التجارب على تاريخ السوق كذلك، من دالّتها نفسِها", (L["sum"], L["check"], L["account"], len(L["months"])))

live = {**st, "acct": "live"}
pages = {"sim": S.render(d, "SQ-2026-0001", now), "past": S.render(L, "SQ-2026-0002", N2), "live": S.render(S.build(live, now=now), "SQ-2026-0003", now)}
check(all('class="wm"><span>أموال افتراضية' in pages[k] and "position:fixed" in pages[k] for k in ("sim", "past")) and 'class="wm"' not in pages["live"] and "حقيقية" in pages["live"] and "أموال افتراضية" not in pages["live"]
      and "محفظة صقر" in pages["sim"] and "محفظة التجارب على تاريخ السوق" in pages["past"] and "الحساب الأساسي" in pages["live"] and "Interactive" not in "".join(pages.values()),
      "٤ كلُّ محفظةٍ باسمها، وما ليس مالاً حقيقيّاً مكتوبٌ عليه في كلّ صفحة", {k: [w for w in ("أموال افتراضية", "حقيقية", "Interactive") if w in p_] for k, p_ in pages.items()})
names = {t["title"] for t in d["trades"]}
day = r"لجلسة \d\d/\d\d/2026$"
check(any(re.search(r"^عقدان على S&P 500 عند 7,350 فأعلى " + day, n) for n in names) and any(re.search(r"^نطاق S&P 500 بين 7,310 و7,380 " + day, n) for n in names) and "أسهم TQQQ (ثلاثة أضعاف QQQ)" in names
      and re.fullmatch(r"عقد S&P 500 فوق 7,350 لجلسة 24/12/2026", S.title({"rng": True, "symbol": "S&P 500", "name": "فوق 7,350", "expiry": "2026-12-24", "sides": [{"right": "C", "k": 735}]}))
      and S.title({"contract": "NVDA261223P00135000", "symbol": "NVDA", "type": "put", "strike": 135.0, "expiry": "2026-12-23", "kind": "option"}) == "عقد NVDA بيع 135 ينتهي 23/12/2026",
      "٥ أسماءُ الصفقات بأنواعها: العقدان معاً، والنطاق، والعقدُ اليوميّ، والأسهم، وعقودُ الشركات", names)
S_NAME = S.build(st, now=now, name="  <b>اسم</b>   طويل ")
check("<b>اسم" not in S.render(S_NAME, "SQ-2026-0001", now) and "&lt;b&gt;اسم&lt;/b&gt; طويل" in S.render(S_NAME, "SQ-2026-0001", now), "٤ب والاسمُ المكتوبُ نصٌّ لا شيفرة")

# ── الإصدار: الطابعُ وحدَه مصنوع
printed = []


async def paper(html):
    printed.append(html)
    return b"%PDF-1.4 " + str(len(printed)).encode()


RPT.to_pdf, books = paper, {"us": st, "lab": lab}
T.load = lambda market="us": books[market]


async def issues():
    a = await S.issue("us", name="صاحب الحساب")
    b = await S.issue("us", name="صاحب الحساب")
    c = await S.issue("us", dt.date(2026, 11, 1), dt.date(2026, 11, 30))
    f = await S.issue("lab")
    return a, b, c, f


real = S.datetime


class Clock(real):
    @classmethod
    def now(cls, tz=None):
        return now


S.datetime = Clock
a, b, c, f = asyncio.run(issues())
kept = open(S.file_of(a["no"]), "rb").read()
st["closed"][0]["pl"] += 5
g = asyncio.run(S.issue("us", name="صاحب الحساب"))
check([a["no"], c["no"], f["no"], g["no"]] == [f"SQ-2026-{i:04d}" for i in (1, 2, 3, 4)] and b["no"] == a["no"] and b.get("again") and len(printed) == 4, "٦ رقمٌ لا يُعاد، والكشفُ نفسُه لا يصدر مرّتين", [x["no"] for x in (a, b, c, f, g)])
check(open(S.file_of(a["no"]), "rb").read() == kept and g["sha"] != a["sha"] and len(a["sha"]) == 64 and a["sha"] in printed[0], "٦ب وما صدر لا يتغيّر بتغيّر الدفتر، ورمزُه مطبوعٌ عليه")
check([r["no"] for r in S.rows_of("us")] == [g["no"], c["no"], a["no"]] and [r["no"] for r in S.rows_of("lab")] == [f["no"]] and S.rows_of("own") == [] and "sha" not in S.rows_of("us")[0], "٦ج وكشوفُ كلّ محفظةٍ وحدها")
check(all(S.file_of(x) is None for x in ("SQ-2026-9999", "../ledger", "", "SQ-2026-0001/../register")), "٦د ولا يُفتح إلا ما صدر")

# ── النقاط
src = open(os.path.join(ROOT, "backend", "app", "api", "v1", "endpoints", "market.py"), encoding="utf-8").read()
own = ['@router.get("/saqr/statements", dependencies=[Depends(require_owner)])', '@router.post("/saqr/statements", dependencies=[Depends(require_owner)])', '@router.get("/saqr/statements/link", dependencies=[Depends(require_owner)])']
from app.core import tenancy as TN  # noqa: E402
check(all(src.count(x) == 1 for x in own) and len(re.findall(r'"/saqr/statements', src)) == 4 and not any(TN.member_allowed("/api/v1/market/saqr/statements" + x) for x in ("", "/link")), "٧ للمالك وحده، ولا يصل إليها عضو")
os.environ.setdefault("JWT_SECRET", "x" * 40)
from fastapi import HTTPException  # noqa: E402
from app.api.v1.endpoints import market as MK  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402


def view(**kw):
    try:
        r = asyncio.run(MK.saqr_statement_view(**kw))
        return r.status_code, r.path, r.headers["content-disposition"]
    except HTTPException as x_:
        return x_.status_code


z = {k: v_[0] for k, v_ in parse_qs(urlsplit(MK._stmt_link(a["no"])).query).items()}
z["exp"] = int(z["exp"])
good = view(**z)
check(good[0] == 200 and good[1] == S.file_of(a["no"]) and good[2].startswith("inline") and view(**{**z, "no": g["no"]}) == 403 and view(**{**z, "exp": z["exp"] + 60}) == 403
      and view(no=a["no"], exp=1, sig=MK._pdf_sig("saqr-statement", a["no"], "", 1)) == 403 and view(no="SQ-2026-9999", exp=z["exp"], sig=MK._pdf_sig("saqr-statement", "SQ-2026-9999", "", z["exp"])) == 404,
      "٧ب والرابطُ موقَّعٌ بكشفه ووقته: غيرُه والمنتهي يُرفضان", good)


async def post(body, market="us"):
    try:
        return (await MK.saqr_statement_issue(body, market))
    except HTTPException as x_:
        return x_.status_code


check([asyncio.run(post(*q_)) for q_ in (({"from": "2026-13-40"},), ({"from": "2026-12-10", "to": "2026-12-01"},), ({}, "sa"))] == [422, 422, 422], "٧ج وتاريخٌ لا يُفهم أو معكوسٌ أو صقرُ السعوديّ يُرفض بسببه")

F = lambda *p_: open(os.path.join(ROOT, "frontend", "src", *p_), encoding="utf-8").read()                # noqa: E731
ui, api, us_ = F("components", "saqr", "SaqrStatement.tsx"), F("services", "api.ts"), F("components", "saqr", "SaqrUs.tsx")
check('<Fold title="كشف الحساب"' in ui and 'role="su-stmt">' in ui and all(x_ in ui for x_ in ("كامل", "هذا الشهر", "الشهر الماضي", "فترة محددة"))
      and "const stmt = owner && <SaqrStatement" in us_ and us_.count("value, stmt") == 1 and "value, paths, stmt" in us_ and "lean />{!!owner && <SaqrStatement s={main} />}" in F("components", "saqr", "SaqrBroker.tsx")
      and "tatement" not in F("components", "saqr", "SaqrTrades.tsx") and api.count("/market/saqr/statements") == 3,
      "٨ وقسمُه في «الإعدادات» مطويٌّ لكلّ محفظة، بأربع فترات، ولا يزاحم «الصفقات» (‏D1155)")

print("النتيجة: " + ("فشل ✘" if fail else "نظيف ✔"))
sys.exit(1 if fail else 0)
