"""‏D1137 — عقدا ليلة القوّة: الرهانُ نفسُه الذي يحمله العقدُ اليوميّ (‏XSPBW) بعقدين عاديّين على XSP في أمرٍ واحد — يُباع بوتُ الحدّ ويُشترى الذي تحته بنقطة.

2026-12-23: طُلب عقدُ جلسة الغد اليوميُّ على الحساب التجريبيّ فلم يكن له بائع — قُرئ عرضُه خمسَ مرّاتٍ في الجلسة فلا طلبَ ولا عرض، وبقي أمران بسعر 0.97 بلا تنفيذ — وعقدُ
اليوم نفسِه نُفّذ في ثانيته. والمسارُ يشتري للغد قبيل الإغلاق، فلا يُنفَّذ بذاك العقد. وعقودُ XSP العاديّةُ للغد مسعّرةٌ طوال الجلسة، وكلفةُ الفارق فوق وسطه نحو سنتٍ واحد
(أسعارُ الوسيط في ثلاثة أيّام).

  يُغلق المؤشّرُ عند الحدّ فأعلى ⇐ يبقى المحصَّلُ كلُّه، ودون الأدنى ⇐ يُخسر ما بينهما ناقص المحصَّل، وبينهما بقدره. فالكلفةُ نقطةٌ (100$) ناقص المحصَّل، وما يُدفع 100$ أو أقلّ منها
  — كالعقد اليوميّ، فالحدُّ والسعرُ والحسمُ بلغته نفسِها. والعقدان أوروبيّان يُحسمان نقداً بالإغلاق الرسميّ: لا تسليمَ أسهمٍ ولا أمرَ بيع.
  أعلى سعر: متوسّطُ نسبة التحقّق المقيسة بين الحدّين ناقص عمولة الأمر وسنتٍ.

القياسُ في ‏scripts/research/saqr_paths/put_spread.py (‏H124)، والحارسُ ‏scripts/audit/spread_d1137.py. يعمل الآن في امتحان التنفيذ على الحساب التجريبيّ (‏broker_drill_idx).
"""
from __future__ import annotations

import math

from app.services import saqr_range as RG

SYM, WIDE = "XSP", 1
FEE = 2.4                                       # عمولةُ الأمر بعقديه: قالت IBKR بين 2.00 و2.39$ — لِما تأخّر خبرُ عمولته
EDGE = 0.01


def limit(px: float, vol: float, k: float) -> float | None:
    """أعلى ما يُدفع للعقدين عند الحدّ ‏k — وNone وهو أقربُ إلى السعر ممّا قيس، وما هو أبعدُ من المقيس فبأبعده."""
    s, x = RG.VOL_K * vol / 100 / math.sqrt(252), px / 10
    p = [RG.odds(RG.LOW, max(RG.LOW[0], math.log((k - WIDE * i / 4) / x) / s)) for i in range(5)]
    return None if None in p else math.floor((sum(p) / 5 - FEE / 100 - EDGE) * 100 + 1e-9) / 100


def one(px: float, vol: float, under: float | None = None, down: float | None = None) -> dict | None:
    """حدُّ العقد اليوميّ نفسُه (‏saqr_range.one)، وأعلى ما يُدفع للعقدين عنده."""
    o = RG.one(px, vol, under, down)
    c = None if o is None else limit(px, vol, o["k"])
    return None if c is None else {"k": o["k"], "cap": c}


def order(q: dict, g: dict) -> dict:
    return {"sec": "SPR", "acct": q.get("acct") or "paper", "sym": SYM, "expiry": q["exp"].replace("-", ""), "strike": float(g["k"]), "low": float(g["k"] - WIDE), "right": "P", "ref": g["ref"],
            "side": "BUY", "qty": g["qty"], "kind": "LMT", "lmt": g["cap"]}


def filled(snap: dict, ref: str, k: float) -> tuple[int, float, float] | None:
    """ما نُفّذ من أمر العقدين اليوم: (العدد، الكلفة، العمولة). ‏IBKR تقول تنفيذَ الأمر وتنفيذَي عقديه بالعلامة نفسِها — فيُؤخذ العقدان، والأمرُ ما لم يصلا."""
    n, val, whole, fee = {}, {}, [], 0.0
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
    hi, lo = float(k), float(k - WIDE)
    if n.get(hi) and n.get(hi) == n.get(lo):
        qty, cost = n[hi], WIDE - val[hi] / n[hi] + val[lo] / n[lo]
    elif not n and whole:
        qty = sum(q for q, _ in whole)
        cost = WIDE + sum(q * px for q, px in whole) / qty        # يُشترى بما يُحصَّل بالسالب
    else:                                                         # عقدٌ وصل خبرُه قبل صاحبه — فالدقيقةُ التالية
        return None
    return (int(round(qty)), round(cost, 4), round(fee, 2)) if 0 < cost < WIDE else None


def held(snap: dict, exp: str) -> dict:
    """ما في الحساب من بوت XSP لأجلٍ واحد: لكلّ درجةٍ عددُها (المبيعُ بالسالب)."""
    e = exp.replace("-", "")
    return {float(x["strike"]): float(x["qty"]) for x in snap.get("positions") or [] if x.get("sym") == SYM and x.get("sec") == "OPT" and x.get("right") == "P"
            and str(x.get("expiry"))[:8] == e and x.get("strike") and x.get("qty")}


def inside(snap: dict, exp: str, ks: list) -> set:
    """أيُّ هذه الأوامر عقداه في الحساب؟ المشترى في أمرٍ هو المبيعُ في جاره الأدنى فيتقاصّان عند IBKR ولا يبقى منهما شيء — فيُحسب من أعلى الحدود نزولاً. وما لا يستقيم فلا شيء."""
    got, on = held(snap, exp), {}
    for k in sorted({float(k) for k in ks}, reverse=True):
        on[k] = on.get(k + WIDE, 0.0) - got.get(k, 0.0)
    if any(k - WIDE not in on and got.get(k - WIDE, 0.0) != n for k, n in on.items()):
        return set()
    return {k for k, n in on.items() if n >= 1}


def paid(k: float, px: float) -> float:
    """ما دُفع من الدولار عند إغلاق المؤشّر: كلُّه عند الحدّ فأعلى، ولا شيءَ دون الأدنى، وبينهما بقدره. و‏XSP عُشرُ المؤشّر بخانتين."""
    return round(min(max(round(px / 10, 2) - (k - WIDE), 0.0), WIDE), 2)
