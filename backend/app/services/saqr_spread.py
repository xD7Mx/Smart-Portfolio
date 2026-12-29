"""‏D1137 — عقدا ليلة القوّة: الرهانُ نفسُه الذي يحمله العقدُ اليوميّ (‏XSPBW) بعقدين عاديّين على XSP في أمرٍ واحد — يُباع بوتُ الحدّ ويُشترى الذي تحته بنقطة.

2026-12-23: طُلب عقدُ جلسة الغد اليوميُّ على الحساب التجريبيّ فلم يكن له بائع — قُرئ عرضُه خمسَ مرّاتٍ في الجلسة فلا طلبَ ولا عرض، وبقي أمران بسعر 0.97 بلا تنفيذ — وعقدُ
اليوم نفسِه نُفّذ في ثانيته. والمسارُ يشتري للغد قبيل الإغلاق، فلا يُنفَّذ بذاك العقد. وعقودُ XSP العاديّةُ للغد مسعّرةٌ طوال الجلسة، وكلفةُ الفارق فوق وسطه نحو سنتٍ واحد
(أسعارُ الوسيط في ثلاثة أيّام).

  يُغلق المؤشّرُ عند الحدّ فأعلى ⇐ يبقى المحصَّلُ كلُّه، ودون الأدنى ⇐ يُخسر ما بينهما ناقص المحصَّل، وبينهما بقدره. فالكلفةُ نقطةٌ (100$) ناقص المحصَّل، وما يُدفع 100$ أو أقلّ منها
  — كالعقد اليوميّ، فالحدُّ والسعرُ والحسمُ بلغته نفسِها. والعقدان أوروبيّان يُحسمان نقداً بالإغلاق الرسميّ: لا تسليمَ أسهمٍ ولا أمرَ بيع.
  أعلى سعر: متوسّطُ نسبة التحقّق المقيسة بين الحدّين ناقص عمولة الأمر وسنتٍ لكلّ نقطة.

‏D1139: ومسارُ صقر نفسُه يشتري بهما (‏saqr_range.PAIR). والعرضُ من نقطةٍ إلى ثلاث بحجم المحفظة: العمولةُ وكلفةُ العرض للأمر لا للنقطة، فالأعرضُ يربح من كلّ دولارٍ أكثر — ومن 200$ نقطةٌ واحدة.
‏D1143: وحدُّهما أقربُ إلى السعر من حدّ العقد اليوميّ بعد أن قبل المالكُ نجاحَ 80٪ فأكثر — في محفظة صقر والحساب الأساسيّ معاً.

القياسُ في ‏scripts/research/saqr_paths/put_spread.py (‏H124)، والحارسان ‏scripts/audit/spread_d1137.py و‏pair_d1139.py.
"""
from __future__ import annotations

import asyncio
import math

from app.services import saqr_range as RG

SYM, WIDE = "XSP", 1
# ‏D1143 (المالك 2026-12-23: «لنتنازل قليلا ونقول ان النجاح يكون 80% واكثر» — ‏H133): حدُّ العقدين أقربُ إلى السعر من حدّ العقد اليوميّ — نجح 84٪ من 1,601 ليلة
# (‏82.9 قبل 2013 و85.6 بعدها) بدل 91٪، وربحُ الأمر 17.5$ بدل 14.4$ من مالٍ أقلّ. والحسابُ الأساسيّ بالحدّ نفسِه: ما يُمتحن في محفظة صقر هو ما يعمل فيه
DOWN, HOT_DOWN = 0.5, 0.4
WIDTHS = 3, 2, 1                                # ‏D1139: الأعرضُ أوّلاً ما اتّسعت له الحصّة
SHARE, HOT_SHARE = RG.SOLO_SHARE, RG.HOT_SHARE   # حصّةُ الليلة من المحفظة وليلةُ أقوى الأيّام: على 18 بدايةً منذ آب 2024 بدوالّ الخادم صارت 866$ عند ‎−0.5 ‏4.8 أمثالها في الوسط و2.0 في الأدنى (وكانت عند ‎−0.8 ‏3.0 و1.7)، و‏.30/.45 أنفدت 200$ في إحداها
MAX_COST = 1500.0                               # حدُّ الوسيط للأمر الواحد
MAIN_FEE = RG.MAIN_FEE                          # الحسابُ الأساسيّ (المالك 2026-12-23): «للأمر الواحد تنفيذ شراء 2.29، وأمرُ البيع مثلُه» — والعقدان أمرُ شراءٍ واحدٌ يُحسم بلا بيع. ويتحقّق منها الوسيطُ قبل فتح الأوامر (‏ibkr_live_check)
FEE = 2.4                                       # عمولةُ الأمر بعقديه: قالت IBKR بين 2.00 و2.39$ — لِما تأخّر خبرُ عمولته
EDGE = 0.01
# ‏D1172: كم يزيد السوقُ على السعر المحسوب لكلّ نقطة عرض. على 368 ليلة قوّةٍ بالعرض والطلب الحقيقيّين (‏order_limit.py): حدُّ المسار نفّذ 37 إلى 78٪ من الأوامر، وهذا 79 إلى 96٪،
# وربحُ الليلة لعرض نقطةٍ 4.2 بدل 2.6 و3.3$. وفي الامتحان نُفّذت سبعةُ أوامرَ كلُّها فوق حدّ المسار، وأبعدُها 4 سنتاتٍ فوق المحسوب
REACH = 0.05
# ‏D1178 (المالك 2026-12-25: «جرّب الشراء بسعر أفضل على الحساب التجريبيّ»): عرضُ العقدين فوق وسطهما 2.4 إلى 3.4$ (‏pair_ladder.py، جلستان بأسعار XSP الفعليّة)، وما نُفّذ من أوامر 12/24 نُفّذ عند العرض نفسِه.
# والوسطُ دون السعر المحسوب بـ15 سنتاً إلى 5 فوقه — فيبدأ الأمرُ دون المحسوب بـ‏REACH لكلّ نقطةٍ ويبلغ حدَّه قبل الإغلاق بـ‏FULL_S، ويبقى عليه
FULL_S, CLIMB_MIN, CLIMB_MAX = 90, 45, 210
LOOK_S, LOOKS = 3.0, 5                          # ‏D1166: كم يُنتظر الأمرُ المجاورُ حتى يُنفَّذ — وقد نُفّذت أوامرُ الليالي في 3 إلى 7 ثوانٍ
BUSY = "أمر آخر على العقد نفسه لم يُنفَّذ بعد"


def limit(px: float, vol: float, k: float, w: int = WIDE) -> float | None:
    """أعلى ما يُدفع للعقدين عند الحدّ ‏k — وNone وهو أقربُ إلى السعر ممّا قيس، وما هو أبعدُ من المقيس فبأبعده."""
    s, x = RG.VOL_K * vol / 100 / math.sqrt(252), px / 10
    p = [RG.odds(RG.LOW, max(RG.LOW[0], math.log((k - i / 4) / x) / s)) for i in range(4 * w + 1)]
    return None if None in p else math.floor((w * sum(p) / len(p) - FEE / 100 - EDGE * w) * 100 + 1e-9) / 100


def market(px: float, vol: float, k: float, w: int = WIDE) -> float:
    """‏D1172: أعلى ما يُدفع في الحساب التجريبيّ — السعرُ المحسوبُ وما يزيده السوقُ فوقه عادةً. والتنفيذُ بسعر السوق لا بالحدّ."""
    from app.services.saqr_replay import ask
    return min(w - EDGE, round(ask(px / 10, k, vol, "C", w) + REACH * w, 2))


def lift(legs: list[dict], px: float, vol: float, cash: float) -> list[dict]:
    """‏D1172: حدُّ أمر ليلة القوّة يُرفع إلى سعر السوق ما كفى النقد — العقدُ والعددُ كما اختيرا، ولا يُخفَض حدٌّ."""
    top = lambda g: math.floor(RG.SPEND * cash / g["qty"] - FEE + 1e-9) / 100     # noqa: E731
    return [{**g, "cap": max(g["cap"], min(market(px, vol, g["k"], g["w"]), top(g)))} for g in legs]


def chase(g: dict, x: dict | None, cash: float) -> float:
    """‏D1213: حدُّ أمرٍ قائمٍ لم يُنفَّذ بسعر المؤشّر الآن (‏lift): صعد المؤشّرُ بعد القرار فصار العقدُ نفسُه أغلى من حدّه. ولا يُخفَض، وما لم تصل قراءةٌ فكما هو."""
    return lift([g], x["px"], x["vol"], cash)[0]["cap"] if x and x["px"] is not None and x["vol"] is not None else g["cap"]


def one(px: float, vol: float, under: float | None = None, down: float | None = None) -> dict | None:
    """حدُّ العقدين بدرجات XSP (‏saqr_range.one)، وأعلى ما يُدفع لهما عنده."""
    o = RG.one(px, vol, under, down or DOWN)
    c = None if o is None else limit(px, vol, o["k"])
    return None if c is None else {"k": o["k"], "cap": c}


def choose(eq: float, cash: float, px: float, vol: float, best: bool = False) -> list[dict]:
    """‏D1139: ما يُشترى للغد — أعرضُ أمرٍ تتّسع له حصّةُ الليلة (إلى أقرب عدد)، وأصغرُه نقطةٌ واحدةٌ ما كفى النقد."""
    if (o := RG.one(px, vol, down=HOT_DOWN if best else DOWN)) is None:
        return []
    budget, room = (HOT_SHARE if best else SHARE) * eq, RG.SPEND * cash
    for w in WIDTHS:
        if (c := limit(px, vol, o["k"], w)) is None:
            return []
        one_ = 100 * c + FEE
        n = min(int(budget / one_ + 0.5) if w > WIDTHS[-1] else max(1, int(budget / one_)), int(room / one_), int(MAX_COST / (100 * c)), RG.MAX_SETS)
        if n > 0:
            return [{"id": "C", "right": "C", "k": o["k"], "w": w, "cap": c, "qty": n}]
    return []


def careful(legs: list[dict], px: float, vol: float, cash: float) -> list[dict]:
    """‏D1133 · ‏D1139 · ‏D1143: وفي الحساب الأساسيّ أمرٌ واحدٌ بعرض نقطة، عند الحدّ الذي تُمتحن به محفظةُ صقر نفسِه، بفرق العمولة إن زاد، وبما يكفيه النقدُ وعمولتُه."""
    if not legs or (c := limit(px, vol, legs[0]["k"], 1)) is None:
        return []
    c = round(c - max(0.0, MAIN_FEE - FEE) / 100, 2)
    return [{**legs[0], "w": 1, "cap": c, "qty": 1}] if c >= RG.ONE_MIN and 100 * c + MAIN_FEE <= cash else []


def climb(g: dict, left: float) -> dict | None:
    """‏D1178: من أين يبدأ سعرُ الأمر وفي كم ثانيةً يبلغ حدَّه — وNone ما لم يبقَ من الوقت ما يكفي فيُرسل بحدّه."""
    lo, secs = max(EDGE, round(g["est"] - REACH * g["w"], 2)), min(int(left) - FULL_S, CLIMB_MAX)
    return {"start": lo, "secs": secs} if secs >= CLIMB_MIN and lo < g["cap"] else None


def order(q: dict, g: dict) -> dict:
    if g.get("w") == 0:                                           # ‏D1205: عقدٌ يوميٌّ واحدٌ يُشترى — لا عقدان
        return RG.order(q, {**g, "right": "C"})
    return {**(g.get("climb") or {}), "sec": "SPR", "acct": q.get("acct") or "paper", "sym": SYM, "expiry": q["exp"].replace("-", ""), "strike": float(g["k"]), "low": float(g["k"] - g.get("w", WIDE)), "right": "P", "ref": g["ref"],
            "side": "BUY", "qty": g["qty"], "kind": "LMT", "lmt": g["cap"]}


def filled(snap: dict, ref: str, k: float, w: int = WIDE) -> tuple[int, float, float] | None:
    """ما نُفّذ من أمر العقدين اليوم: (العدد، الكلفة، العمولة). ‏IBKR تقول تنفيذَ الأمر وتنفيذَي عقديه بالعلامة نفسِها — فيُؤخذ العقدان، والأمرُ ما لم يصلا."""
    if w == 0:                                                    # ‏D1205: العقدُ اليوميُّ الواحد
        f = [x for x in snap.get("fills") or [] if x.get("ref") == ref and x.get("sec") == "OPT" and x.get("right") == "C" and abs(float(x.get("strike") or 0) - k) < 1e-6]
        n = sum(float(x.get("qty") or 0) for x in f)
        fee = 0.0 if any(x.get("fee") is None for x in f) else sum(float(x["fee"]) for x in f)
        return (int(round(n)), round(sum(float(x["qty"]) * float(x["px"]) for x in f) / n, 4), round(fee, 2)) if n else None
    n, val, whole, fee, wait = {}, {}, [], 0.0, False
    for f in snap.get("fills") or []:
        if f.get("ref") != ref:
            continue
        fee += float(f.get("fee") or 0)
        q, px = float(f.get("qty") or 0), float(f.get("px") or 0)
        if f.get("sec") == "BAG":
            whole.append((q, px))
        elif f.get("sec") == "OPT" and f.get("right") == "P":
            s = float(f.get("strike") or 0)
            n[s], val[s] = n.get(s, 0.0) + q, val.get(s, 0.0) + q * px
            wait = wait or f.get("fee") is None                    # ‏D1139: عمولةُ أحد العقدين تأخّرت — فلا تُقال ناقصةً
    hi, lo = float(k), float(k - w)
    if n.get(hi) and n.get(hi) == n.get(lo):
        qty, cost = n[hi], w - val[hi] / n[hi] + val[lo] / n[lo]
    elif not n and whole:
        qty = sum(q for q, _ in whole)
        cost = w + sum(q * px for q, px in whole) / qty           # يُشترى بما يُحصَّل بالسالب
    else:                                                         # عقدٌ وصل خبرُه قبل صاحبه — فالدقيقةُ التالية
        return None
    return (int(round(qty)), round(cost, 4), 0.0 if wait else round(fee, 2)) if 0 < cost < w else None


def _leg(snap: dict, exp: str, k: float) -> dict | None:
    e = exp.replace("-", "")
    return next((x for x in snap.get("positions") or [] if x.get("sym") == SYM and x.get("sec") == "OPT" and x.get("right") == "P" and str(x.get("expiry"))[:8] == e
                 and abs(float(x.get("strike") or 0) - k) < 1e-6), None)


def owned(snap: dict, exp: str, g: dict) -> tuple[int, float, float] | None:
    """‏D1139: انقطعت البوّابةُ ليلتَها فلا تنفيذاتِ تُقرأ — فالعددُ والكلفةُ من مركزَي العقدين في الحساب (وعمولتُهما فيها)."""
    if g["w"] == 0:
        x = RG._have(snap, exp, {**g, "right": "C"})
        n = int(min(float(x["qty"]), g["qty"])) if x and x.get("avg") else 0
        return (n, round(float(x["avg"]) / 100, 4), 0.0) if n > 0 else None
    hi, lo = _leg(snap, exp, g["k"]), _leg(snap, exp, g["k"] - g["w"])
    if not hi or not lo or not hi.get("avg") or not lo.get("avg"):
        return None
    n = int(min(-float(hi["qty"]), float(lo["qty"]), g["qty"]))
    cost = g["w"] - (abs(float(hi["avg"])) - abs(float(lo["avg"]))) / 100
    return (n, round(cost, 4), 0.0) if n > 0 and 0 < cost < g["w"] else None


def worth(snap: dict, exp: str, s: dict) -> float | None:
    """قيمةُ العقدين الآن كما تسعّرهما IBKR — وNone ما غاب سعرُ أحدهما أو استحال."""
    a, b = ((_leg(snap, exp, k) or {}).get("px") for k in (s["k"], s["k"] - s["w"]))
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return None
    v = round(s["w"] - a + b, 4)
    return v if 0 <= v <= s["w"] else None


def ask_of(hi: dict, lo: dict, w: int) -> float | None:
    """كلفةُ العقدين فوراً من عرضَيهما: يُباع الأعلى بطلبه ويُشترى الأدنى بعرضه — من بيانٍ متأخّر (‏saqr_range.ask_of) وله طلبٌ وعرض."""
    b, a = hi.get("bid"), lo.get("ask")
    if any(x.get("type") not in (3, 4) for x in (hi, lo)) or not isinstance(b, (int, float)) or not isinstance(a, (int, float)) or b <= 0 or a <= 0 or lo.get("ask_size") == 0 or hi.get("bid_size") == 0:
        return None
    v = round(w - b + a, 4)
    return v if 0 < v < w else None


def held(snap: dict, exp: str) -> dict:
    """ما في الحساب من بوت XSP لأجلٍ واحد: لكلّ درجةٍ عددُها (المبيعُ بالسالب)."""
    e = exp.replace("-", "")
    return {float(x["strike"]): float(x["qty"]) for x in snap.get("positions") or [] if x.get("sym") == SYM and x.get("sec") == "OPT" and x.get("right") == "P"
            and str(x.get("expiry"))[:8] == e and x.get("strike") and x.get("qty")}


def others(me: str, exp: str) -> list[tuple]:
    """‏D1154: ما لغير هذا الدفتر من عقدَي XSP لجلسةٍ واحدةٍ في الحساب التجريبيّ نفسِه: (الحدّ، العرض، العدد). ‏main محفظةُ صقر · ‏test الامتحان · ‏fast الخطّةُ السريعة · ‏D1160: وعقدا CVD لليوم نفسِه."""
    from app.services import broker_big as BG
    from app.services import broker_buy as BU
    from app.services import broker_cvd as CV
    from app.services import broker_drill_idx as BX
    from app.services import broker_fast as FA
    from app.services import broker_goal as GO
    from app.services import broker_ibkr as BK
    from app.services import broker_single as SI
    from app.services import saqr_trader as T
    if BK.live():                                                 # وليس في الأساسيّ غيرُ دفتره
        return []
    if me in (BU.KEY, SI.KEY):                                    # ‏D1227: والعقدُ المفردُ لا يختلط إلا بمثله في الدفتر الآخر (‏w = 0)
        return [(r["k"], 0, r["qty"]) for b in (BU, SI) if me != b.KEY for r in b.load()["rows"] if r["exp"] == exp and r["state"] == "held"]
    out = [] if me == "test" else [(r["k"], WIDE, 1) for r in BX.load()["rows"] if r["exp"] == exp and r["state"] == "held"]
    out += [(r["k"], r["w"], r["qty"]) for b in (FA, GO, BG) if me != b.KEY for r in b.load()["rows"] if r["exp"] == exp and r["state"] == "held"]
    out += [(r["k"], r["w"], r["qty"]) for r in (*CV.load()["pairs"], *BG.load()["pairs"]) if r["exp"] == exp and r["state"] == "held"]
    out += [] if me == "main" else [(s["k"], s["w"], int(p["qty"])) for p in RG.mine(T.load()) if p.get("bk") and p["expiry"] == exp for s in p["sides"] if s.get("w")]
    return out


def without(snap: dict, exp: str, pairs: list[tuple]) -> dict:
    """‏D1154: اللقطةُ كأنّ هذه العقودَ ليست فيها — فالمشترى في دفترٍ والمبيعُ في آخرَ عند الدرجة نفسِها يتقاصّان عند IBKR، ولا يُعرف من المركز لمن هو."""
    if not pairs:
        return snap
    more: dict = {}
    one: dict = {}                                                # ‏D1227: عقودٌ مفردةٌ — رمزُها غيرُ رمز العقدين
    for k, w, n in pairs:
        if not w:
            one[float(k)] = one.get(float(k), 0.0) + n
            continue
        more[float(k)] = more.get(float(k), 0.0) + n
        more[float(k - w)] = more.get(float(k - w), 0.0) - n
    e, pos = exp.replace("-", ""), []
    for x in snap.get("positions") or []:
        if x.get("sym") == SYM and x.get("sec") == "OPT" and x.get("right") == "P" and str(x.get("expiry"))[:8] == e and x.get("strike"):
            x = {**x, "qty": float(x.get("qty") or 0) + more.pop(float(x["strike"]), 0.0)}
        elif x.get("sym") == RG.SYM and x.get("right") == "C" and str(x.get("expiry"))[:8] == e and x.get("strike"):
            x = {**x, "qty": float(x.get("qty") or 0) - one.pop(float(x["strike"]), 0.0)}
        if x.get("qty"):
            pos.append(x)
    return {**snap, "positions": pos + [{"sym": SYM, "sec": "OPT", "right": "P", "expiry": e, "strike": k, "qty": n} for k, n in more.items() if n]}


def inside(snap: dict, exp: str, ks: list) -> set:
    """أيُّ هذه الأوامر عقداه في الحساب؟ المشترى في أمرٍ هو المبيعُ في جاره الأدنى فيتقاصّان عند IBKR ولا يبقى منهما شيء — فيُحسب من أعلى الحدود نزولاً. وما لا يستقيم فلا شيء."""
    got, on = held(snap, exp), {}
    for k in sorted({float(k) for k in ks}, reverse=True):
        on[k] = on.get(k + WIDE, 0.0) - got.get(k, 0.0)
    if any(k - WIDE not in on and got.get(k - WIDE, 0.0) != n for k, n in on.items()):
        return set()
    return {k for k, n in on.items() if n >= 1}


def _marks(exp: str) -> tuple[dict, set]:
    """(أوامرُ العقدين لجلسةٍ واحدةٍ في الدفاتر كلِّها: علامتُها ⇐ الحدّ والعرض، وما لصقر منها ولم يصل إلى الوسيط بعد)."""
    from app.services import broker_big as BG
    from app.services import broker_cvd as CV
    from app.services import broker_drill_idx as BX
    from app.services import broker_fast as FA
    from app.services import broker_goal as GO
    from app.services import saqr_trader as T
    out = {r["ref"]: (r["k"], r.get("w", WIDE)) for d in (BX.load()["rows"], FA.load()["rows"], GO.load()["rows"], BG.load()["rows"], CV.load()["pairs"], BG.load()["pairs"]) for r in d if r["exp"] == exp and r.get("ref")}
    q = T.load().get("rng_q") or {}
    mine = {g["ref"]: (g["k"], g["w"]) for g in q.get("legs") or [] if g.get("w") and g.get("ref")} if q.get("exp") == exp else {}
    return {**out, **mine}, set(mine) if (q.get("bk") or {}).get("state") == "retry" else set()


def clash(snap: dict | None, exp: str, k: float, w: int = WIDE, me: str | None = None) -> bool:
    """‏D1166: أفي السوق أمرٌ لم يُنفَّذ يشتري ما يبيعه هذا أو يبيع ما يشتريه؟ — ترفض IBKR الثاني (الرمز 201، 2026-12-24: «لا يجوز أمران مفتوحان على جهتي العقد نفسه»)
    فسقطت ثلاثةٌ من ستّة أوامر الامتحان. وأمرُ صقر الذي لم يصل بعدُ يُنتظر كذلك."""
    book, first = _marks(exp)
    there = {o.get("ref") for o in (snap or {}).get("orders") or []} | first
    return any(ref in there and ref != me and (a - b == k or a == k - w) for ref, (a, b) in book.items())


async def clear(exp: str, k: float, w: int, ref: str) -> bool:
    """يُنتظر المجاورُ ثوانيَ حتى يُنفَّذ — ولا خبرَ من البوّابة ⇐ يُرسل، فهي التي تقول."""
    from app.services import broker_ibkr as BK
    if w == 0:                                                    # ‏D1205: ليس في السوق أمرٌ يبيع العقدَ اليوميّ
        return True
    for i in range(LOOKS):
        if not clash((await BK.snapshot())[0], exp, k, w, ref):
            return True
        if i < LOOKS - 1:
            await asyncio.sleep(LOOK_S)
    return False


def paid(k: float, px: float, w: int = WIDE) -> float:
    """ما دُفع من الدولار عند إغلاق المؤشّر: كلُّه عند الحدّ فأعلى، ولا شيءَ دون الأدنى، وبينهما بقدره. و‏XSP عُشرُ المؤشّر بخانتين."""
    if w == 0:                                                    # ‏D1205: والعقدُ اليوميُّ يدفع دولارَه كلَّه أو لا يدفع
        return float(round(px / 10, 2) >= k)
    return round(min(max(round(px / 10, 2) - (k - w), 0.0), w), 2)
