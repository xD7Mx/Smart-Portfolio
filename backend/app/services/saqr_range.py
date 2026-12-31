"""‏D1105 — «النطاقُ اليوميّ» لصقر الأمريكيّ: في يوم القوّة يشتري قبيل الإغلاق نطاقاً يُحسم عند إغلاق الجلسة القادمة.

المالك 2026-12-22: «صقر سيدخل 14 صفقة بالسنة وأنا لا أريد ذلك، أريد نتائجَ يوميةً وأسبوعيةً على الأقلّ» ثمّ «أريد سرعةً عاليةً في النموّ ولو أمكن من أوّل أسبوع».

الأداةُ عقدان من ‏XSPBW (عقدُ Cboe الثنائيّ على XSP، ‏S&P 500 ÷ 10): الأوّلُ يدفع 100$ إن أُغلق المؤشّرُ عند حدّه الأدنى فأعلى، والثاني 100$ إن أُغلق دون حدّه الأعلى.
فأحدُهما يدفع دائماً، والاثنان معاً إن أُغلق المؤشّرُ داخل النطاق. والخسارةُ معروفةٌ يومَ الشراء ولا تزيد.

  الإشارةُ بسعر ما قبل الإغلاق بخمس دقائق: ‏S&P 500 فوق متوسّط 200 يوم، وعند أعلى إغلاقٍ في عشرين جلسة (نحو 44 يوماً في السنة).
  النطاقُ للجلسة القادمة: من −0.64 إلى +0.47 من حركتها المتوقَّعة (‏0.9 × VIX1D ÷ √252)، بدرجاتٍ صحيحة تُقرَّب إلى الخارج.
  السعرُ: حدٌّ أعلى لكلّ عقدٍ هو أدنى نسبةِ تحقّقٍ قيست لبُعده في العهدين (1990–2012 · 2013–2026) ناقص سنتين — وما طلب السوقُ أكثرَ منه لا يُشترى.
  الحجمُ: أكبرُ خسارةٍ للنطاق عُشرُ المحفظة، أو نطاقٌ واحدٌ ما دامت خسارتُه دون 15٪ منها. ولا يُفتح ومسارُ الارتداد في مركز.
  المرحلتان (‏D1116 · ‏H087 · ‏H088): ما دام حدُّ الخسارة لا يتّسع لنطاق (دون نحو 400$) عقدٌ واحدٌ عند −0.9 فأعلى (نحو 86$، ويُغلق المؤشّرُ عنده فأعلى
  في 92٪ من أيّام القوّة) — ثمّ النطاقُ ومعه عقودٌ من هذا الحدّ بعُشر المحفظة. ومالُ عقدِ اليوم يعود بعد القرار (يُحسم 16:20) — كالحساب النقديّ: لا يُشترى به إلا في اليوم التالي.

ويُشترى بين 15:55 و15:59 بتوقيت نيويورك، ويُحسم بإغلاق المؤشّر الرسميّ في الجلسة القادمة بلا أمرِ بيعٍ ولا عمولة.
‏D1117: كان الشراءُ بعد الإغلاق (16:02–16:14) — وقُرئت البوّابةُ ثلاثَ مرّاتٍ في مساء 2026-12-22 فلم يكن لعقد الغد طلبٌ ولا عرضٌ في تلك الدقائق. وعند 15:55 بقيت نسبةُ
النجاح كما هي في عشر سنوات (‏92٪ لعقد الحدّ الأدنى و67٪ للنطاق، قبل الإغلاق وبعده). القياسُ في ‏scripts/research/saqr_paths/range_preclose.py.
القياسُ في ‏scripts/research/saqr_paths/range_daily.py (‏H070 · ‏H071)، والحارسُ ‏scripts/audit/range_d1105.py. ولا يعمل على الحساب الأساسيّ.

‏D1107: وفي محفظة التجارب محاكاةٌ بلا أمر: القاعدةُ والحدّان والحجمُ كما هي، والسعرُ عرضُ IBKR الحقيقيُّ للعقدين كما كان في دقائق الشراء (يصل متأخّراً ربعَ ساعة) —
متى كان عند الحدّ فأدنى سُجّلت به، وإلا قيل لماذا لم تُسجَّل. ولا سعرَ سواه.
"""
from __future__ import annotations

import asyncio
import math
from datetime import datetime, timedelta

IDX, VOL, SYM = "^GSPC", "^VIX1D", "XSPBW"
SMA_N, HIGH_N = 200, 20
VOL_K, DOWN, UP = 0.9, 0.64, 0.47               # حركةُ الجلسة المتوقَّعة من VIX1D، وحدّا النطاق بوحدتها
EDGE = 0.02                                     # هامشُنا في السعر دون نسبة التحقّق المقيسة
# نسبُ التحقّق المقيسة (الأدنى من العهدين) كلَّ 0.05 من الحركة المتوقَّعة: الإغلاقُ عند الحدّ الأدنى فأعلى من −1.40 إلى −0.30 (‏D1143: وكانت تقف عند −0.60)، ودون الحدّ الأعلى من +0.45 إلى +1.30
LOW = (-1.40, (.952, .947, .942, .935, .927, .920, .918, .916, .910, .901, .888, .882, .873, .857, .840, .828, .814, .803, .784, .770, .747, .724, .699))
HIGH = (0.45, (.714, .740, .755, .777, .792, .804, .820, .828, .842, .854, .865, .880, .896, .903, .916, .921, .929, .937))
RISK, RISK_ONE, SPEND, MAX_SETS = 0.10, 0.15, 0.98, 6
FROM_M, TO_M = -5, -1                           # ‏D1117: دقائقُ القرار والإرسال من الإغلاق — بعد أن يفرغ مسارُ الارتداد من دقائق مزاده
FRESH_S = 180                                   # أقدمُ سعرٍ للمؤشّر يُقرَّر عليه
CUT_S, SETTLE_M, NEAR_M = 0, 20, 50             # عند الإغلاق يُلغى ما لم يُنفَّذ، ووقتُ الحسم بعده — ومتى قارب الإغلاقُ حدّاً انتُظر رقمُه النهائيّ
FEE = 0.18                                      # عمولةُ العقد كما قالتها IBKR — لِما تأخّر خبرُ عمولته، ولمحفظة التجارب
QUOTE_M = 10, 15                                # ‏D1107: دقائقُ قراءة العرض المتأخّر ربعَ ساعة — يقول ما كان بين 15:55 و15:59
ONE_DOWN, CALLS = 0.8, 0.10                     # ‏D1116 · ‏D1118: العقدُ من حدٍّ واحد — بُعدُه من الحركة المتوقَّعة، وحصّتُه من المحفظة إلى جانب النطاق
# ‏D1118 · ‏H096: يومُ القوّة الذي يهبط فيه VIX خمسةً بالمئة فأكثر — نجح غدُه 91–95٪ في أربعة عهودٍ منذ 1990 والعقدُ أرخصُ من حقيقته بـ10–15 نقطة، فيُشترى أقربَ وبحصّةٍ أكبر
FEAR, FALL, HOT_DOWN, HOT_SHARE = "^VIX", -0.05, 0.7, 0.30
# ‏D1132 (المالك 2026-12-23: «أنا أتكلّم يوم يومين تداول»): في أقوى الليالي وبأمره وحده (‏back) عددُ عقودٍ يعيد المحفظةَ إلى بدايتها — وثمنُها عند
# حدّها الأعلى لا يجاوز سبعةَ أعشارها، وهو حدُّ أعلى نموٍّ لهذا العقد (نجح 92.1 · 92.2 · 93.0٪ في ثلاثة عهود)
BACK_DOWN, BACK_SHARE = 0.6, 0.70
SOLO_SHARE = 0.20                               # ‏D1120 · ‏H097: ومحفظةُ التجارب عقدُ الصعود وحده في كلّ مراحلها — نجح 92٪ من صفقاته منذ 2013
# ‏D1133 (المالك 2026-12-23: «عمولة أمر التنفيذ أو الإلغاء 2.29 لكل أمر» ثمّ «نعم أقبل» — عقدٌ واحدٌ بعد العمليات العشر): على الحساب الأساسيّ عقدُ الصعود وحده،
# واحدٌ في الليلة، ويُحطّ حدُّ سعره بما تزيده عمولةُ أمره على عمولة التجريبيّ — فلا يُشترى بسعرٍ تأكل عمولتُه ما بقي فيه من ربح
MAIN_FEE, MAIN_QTY = 2.29, 1
ONE_MIN = 0.6                                   # وعرضُه دون هذا ليس سوقاً: أدنى ما قيس من نسبة تحقّقه 81٪
PAIR = True                                      # ‏D1139: الرهانُ بعقدَي XSP معاً (‏saqr_spread) — فالعقدُ اليوميُّ قُرئ بلا بائعٍ قبل يومه (‏H121، ونقضته ‏H253: له خطّتُه في ‏broker_buy). وبـFalse يعود المسارُ إلى العقد اليوميّ إن وُجد له سوقٌ في المساء
START = 95.0                                    # أصغرُ ما يشتري هذا العقدَ وعمولتَه
LONG_D = 4                                       # ‏D1148: كم يوماً إلى الجلسة القادمة فتُترك ليلتُها
NAME = "النطاق اليومي"


# ══ دوالُّ صافية ══

def watch(closes: list[float]) -> dict:
    """مستوى الشراء من إغلاقات ما قبل اليوم: أعلى إغلاقٍ في تسع عشرة جلسة، ومتوسّطُ ما يجعل اليومَ فوق متوسّط 200 يوم."""
    avg, top = sum(closes[-(SMA_N - 1):]) / (SMA_N - 1), max(closes[-(HIGH_N - 1):])
    return {"avg": avg, "top": top, "line": max(avg, top)}


def strong(closes: list[float], px: float) -> bool:
    w = watch(closes)
    return px > w["avg"] and px >= w["top"]


def odds(table: tuple, x: float) -> float | None:
    """نسبةُ التحقّق المقيسة لعقدٍ بُعدُه ‏x من الحركة المتوقَّعة — وNone خارج ما قيس."""
    x0, p = table
    i = (x - x0) / 0.05
    if not 0 <= i <= len(p) - 1:
        return None
    a = min(int(i), len(p) - 2)
    return p[a] + (p[a + 1] - p[a]) * (i - a)


def cap(table: tuple, x: float) -> float | None:
    """أعلى سعرٍ يُدفع لهذا العقد — وNone خارج ما قيس."""
    p = odds(table, x)
    return None if p is None else math.floor((p - EDGE) * 100 + 1e-9) / 100


def plan(px: float, vol: float) -> dict | None:
    """نطاقُ الجلسة القادمة من إغلاق المؤشّر وVIX1D: حدّاه بدرجات XSP الصحيحة، وأعلى ما يُدفع لكلٍّ منهما."""
    if not 4 < vol < 100 or px <= 0:
        return None
    s, x = VOL_K * vol / 100 / math.sqrt(252), px / 10
    lo, hi = math.floor(x * math.exp(-DOWN * s) + 1e-9), math.ceil(x * math.exp(UP * s) - 1e-9)
    cl, ch = cap(LOW, math.log(lo / x) / s), cap(HIGH, math.log(hi / x) / s)
    return None if cl is None or ch is None else {"lo": lo, "hi": hi, "cl": cl, "ch": ch}


def fits(eq: float, cl: float, ch: float) -> bool:
    """أيتّسع حدُّ خسارة المحفظة لنطاقٍ واحد — من نحو 400$."""
    return 100 * (cl + ch - 1) <= RISK_ONE * eq + 1e-6


def sets(eq: float, cash: float, cl: float, ch: float) -> int:
    """كم نطاقاً: أكبرُ خسارةٍ (الكلفةُ عند الحدّين ناقص ما يدفعه أحدُهما دائماً) عُشرُ المحفظة — أو واحدٌ ما دامت دون 15٪ منها."""
    worst = 100 * (cl + ch - 1)
    k = int(RISK * eq / worst)
    if k < 1 and fits(eq, cl, ch):
        k = 1
    return max(0, min(k, int(SPEND * cash / (100 * (cl + ch))), MAX_SETS))


def hot(fear: float | None) -> bool:
    """أهبط مؤشّرُ الخوف اليومَ بما يجعل يومَ القوّة أقواها — وبلا قراءةٍ فيومٌ كغيره."""
    return fear is not None and fear <= FALL


def real(st: dict) -> bool:
    """‏D1133: دفترُ الحساب الأساسيّ — مالٌ حقيقيٌّ بعمولة أمره."""
    from app.services.saqr_trader import main_book
    return main_book(st)


def solo(st: dict) -> bool:
    """‏D1120: محفظةُ التجارب تشتري عقدَ الصعود وحده في كلّ مراحلها — بلا نطاق. ‏D1133: وكذلك الحسابُ الأساسيّ."""
    return st.get("market") == "lab" or real(st)


def careful(legs: list[dict], cash: float) -> list[dict]:
    """‏D1133: ما يُشترى في الحساب الأساسيّ — عقدٌ واحدٌ بحدٍّ أدنى من حدّ التجريبيّ بفرق العمولة. ولا شيءَ متى نزل الحدُّ عمّا يكون سعراً لهذا العقد، أو لم يكفِ النقدُ ثمنَه وعمولتَه."""
    out = [{**g, "qty": min(g["qty"], MAIN_QTY)} for g in legs[:1]]
    out = [{**g, "cap": math.floor(g["cap"] * 100 - (MAIN_FEE - FEE * g["qty"]) / g["qty"] + 1e-9) / 100} for g in out]
    return [g for g in out if g["cap"] >= ONE_MIN and g["qty"] * 100 * g["cap"] + MAIN_FEE <= cash]


def one(px: float, vol: float, under: float | None = None, down: float | None = None) -> dict | None:
    """‏D1115 · ‏D1116: عقدُ الحدّ الأدنى وحده — أبعدَ من حدّ النطاق (‏under) بدرجةٍ على الأقلّ حين يرافقه، وبحدّ سعرٍ من الجدول نفسِه."""
    if not 4 < vol < 100 or px <= 0:
        return None
    s, x = VOL_K * vol / 100 / math.sqrt(252), px / 10
    lo = math.floor(x * math.exp(-(down or ONE_DOWN) * s) + 1e-9)
    lo = lo if under is None else min(lo, under - 1)
    c = cap(LOW, math.log(lo / x) / s)
    return None if c is None else {"k": lo, "cap": c}


def choose(eq: float, cash: float, k: dict, px: float, vol: float, best: bool = False, alone: bool = False) -> list[dict]:
    """ما يُشترى للغد: لكلّ عقدٍ علامتُه وجهتُه ودرجتُه وأعلى سعره وعددُه. ما لم يتّسع حدُّ الخسارة لنطاقٍ فعقدُ الحدّ الأدنى وحده؛ وإلا فالنطاقُ ثمّ عقودُه بما بقي من النقد."""
    leg = lambda i, r, s, c, n: {"id": i, "right": r, "k": s, "cap": c, "qty": n}   # noqa: E731
    if (best or alone) and (o := one(px, vol, down=HOT_DOWN if best else None)):   # ‏D1118: أقوى الأيّام للصعود وحده — وعقدٌ واحدٌ على الأقلّ ما كفى النقد
        n = min(max(1, int((HOT_SHARE if best else SOLO_SHARE) * eq / (100 * o["cap"]))), int(SPEND * cash / (100 * o["cap"])), MAX_SETS)
        return [leg("C", "C", o["k"], o["cap"], n)] if n > 0 else []
    if not fits(eq, k["cl"], k["ch"]):
        o = one(px, vol)
        return [leg("C", "C", o["k"], o["cap"], 1)] if o and 100 * o["cap"] <= SPEND * cash else []
    n = sets(eq, cash, k["cl"], k["ch"])
    o, left = one(px, vol, k["lo"]), SPEND * cash - n * 100 * (k["cl"] + k["ch"])
    m = min(int(CALLS * eq / (100 * o["cap"])), int(left / (100 * o["cap"])), MAX_SETS) if o else 0
    return ([leg("C", "C", k["lo"], k["cl"], n), leg("P", "P", k["hi"], k["ch"], n)] if n else []) + ([leg("X", "C", o["k"], o["cap"], m)] if m > 0 else [])


def regain(px: float, vol: float, need: float, eq: float, cash: float) -> list[dict]:
    """‏D1132: عقودُ ليلةٍ واحدةٍ تردّ ما ينقص المحفظةَ عن بدايتها (‏need) — وما زاد على ستّةٍ (حدُّ الوسيط للأمر) بالدرجة التي دونها، ولا يُجاوَز الحدّ."""
    win, room = (lambda g: 100 * (1 - g["cap"]) - FEE), min(BACK_SHARE * eq, SPEND * cash)
    legs, o = [], one(px, vol, down=BACK_DOWN) if need > 0 else None
    for i in ("C", "X"):
        n = min(math.ceil(need / win(o) - 1e-9), MAX_SETS, int(room / (100 * o["cap"]) + 1e-9)) if o and need > 1e-6 else 0
        if n < 1:
            break
        legs.append({"id": i, "right": "C", "k": o["k"], "cap": o["cap"], "qty": n})
        need, room, o = need - n * win(o), room - n * 100 * o["cap"], one(px, vol, o["k"], BACK_DOWN) if n == MAX_SETS else None
    return legs


def cost_of(legs: list[dict]) -> float:
    return round(100 * sum(g["qty"] * g["cap"] for g in legs), 2)


def paid(sides: list[dict], px: float) -> float:
    """كم دُفع لكلّ ما اشتُري: ‏XSP عُشرُ المؤشّر بخانتين، والأوّلُ يدفع عند حدّه فأعلى والثاني دونه — والعقدان معاً (‏D1139) عرضَهما كلَّه أو بعضَه بين الحدّين."""
    x = round(px / 10, 2)
    return sum(_pair().paid(s["k"], px, s["w"]) if s.get("w") else 1 if (x >= s["k"] if s["right"] == "C" else x < s["k"]) else 0 for s in sides)


def most(sides: list[dict]) -> int:
    """أقصى ما يدفعه ما اشتُري إن أُغلق المؤشّرُ حيث يربح كلُّه."""
    return sum(s.get("w") or 1 for s in sides)


def _pair():
    from app.services import saqr_spread
    return saqr_spread


def say(sides: list[dict]) -> str:
    """النطاقُ بنقاط S&P 500: «بين 7,310 و7,380» · «عند 7,310 فأعلى» · «دون 7,380»."""
    k = {s["right"]: f"{s['k'] * 10:,.0f}" for s in sides}
    return f"بين {k['C']} و{k['P']}" if len(k) == 2 else f"عند {k['C']} فأعلى" if "C" in k else f"دون {k['P']}"


def dm(day: str) -> str:
    return f"{int(day[8:10])}/{int(day[5:7])}"


def sized(n: int, legs: int = 2, wide: int = 0) -> str:
    if wide:                                                      # ‏D1139: كلُّ أمرٍ عقدان
        return "عقدين معاً" if n == 1 else f"{2 * n} {'عقود' if n <= 5 else 'عقداً'}"
    if legs == 1:
        return "عقد واحد" if n == 1 else "عقدين" if n == 2 else f"{n} عقود"
    return "نطاق واحد" if n == 1 else "نطاقين" if n == 2 else f"{n} نطاقات"


def parts(legs: list[dict]) -> list[list[dict]]:
    """ما في الأمر من صفقات: النطاقُ بعقديه أوّلاً، ثمّ كلُّ عقدٍ وحده."""
    both = [g for g in legs if g["id"] in ("C", "P")]
    return ([both] if len(both) == 2 else [[g] for g in both]) + [[g] for g in legs if g["id"] not in ("C", "P")]


def told(legs: list[dict]) -> str:
    """«نطاق واحد بين 7,270 و7,340» · «عقدين عند 7,260 فأعلى» · وهما معاً."""
    return " و".join(f"{sized(x[0]['qty'], len(x), x[0].get('w') or 0)} {say(x)}" for x in parts(legs))


def held_of(legs: list[dict]) -> int:
    """كم عقداً في الأمر: العقدان معاً عقدان."""
    return sum(2 if g.get("w") else 1 for g in legs)


def names(legs: list[dict]) -> str:
    return "، و".join(say(x) for x in parts(legs))


def what(n: int, mine_: bool = False) -> str:
    """العقدُ بعدده في الجملة: «العقد» · «العقدين» · «العقود» — أو «عقده» · «عقديه» · «عقوده»."""
    return (("عقده", "عقديه", "عقوده") if mine_ else ("العقد", "العقدين", "العقود"))[min(n, 3) - 1]


# ══ الدفتر ══

def far(day: str, nxt: str) -> bool:
    """‏D1148 · ‏H143: أبين اليوم والجلسة القادمة عطلةٌ طويلة؟ منذ 1990 كُسر حدُّنا في 34٪ من هذه الليالي مقابل 26٪ في غيرها، ونجاحُ أوامرها دون ما يغطّي ثمنَها."""
    return (datetime.fromisoformat(nxt[:10]) - datetime.fromisoformat(day[:10])).days >= LONG_D


def mine(st: dict) -> list[dict]:
    return [p for p in st["positions"] if p.get("rng")]


def on(st: dict) -> bool:
    from app.services.saqr_trader import cfg, is_us
    return is_us(st) and bool(cfg(st).get("rng"))


def ripe(p: dict, now: datetime) -> bool:
    return now >= datetime.fromisoformat(p["close"]) + timedelta(minutes=SETTLE_M)


def _today(now: datetime) -> str:
    from app.services.market_session import NY
    return now.astimezone(NY).date().isoformat()


def _time(now: datetime, clock: tuple[datetime, datetime]) -> bool:
    return clock[1] + timedelta(minutes=FROM_M) <= now < clock[1] + timedelta(minutes=TO_M)


def due(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> bool:
    """هل للدقيقة عملٌ هنا: أمرٌ ينتظر تنفيذَه، أو صفقةٌ حان حسمُها، أو قرارُ اليوم في وقته."""
    if st.get("rng_q") or any(ripe(p, now) for p in mine(st)):
        return True
    m = st.get("rng_meta") or {}
    return bool(clock) and _time(now, clock) and on(st) and not (m.get("date") == _today(now) and m.get("done"))


def waits(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> bool:
    """‏D1133: قرارُ الحساب في دقائقه ولم يُتَّخذ بعد، أو أمرٌ لم يؤكَّد وصولُه — ولأجلهما تنتظر محفظةُ صقر ومحفظةُ التجارب دقيقتَهما."""
    if not clock or not _time(now, clock):
        return False
    q, m = st.get("rng_q"), st.get("rng_meta") or {}
    return (q.get("bk") or {}).get("state") == "retry" if q else on(st) and not (m.get("date") == _today(now) and m.get("done"))


def in_order(st: dict, now: datetime) -> bool:
    """أمرُ شراءٍ لم يُعرف ما نُفّذ منه — فلا تبدأ محفظةٌ جديدةٌ قبله. ولا يحبس أمرٌ عالقٌ المالكَ أكثرَ من يوم."""
    q = st.get("rng_q")
    return bool(q) and now < datetime.fromisoformat(q["close"]) + timedelta(days=1)


# ══ القراءة ══

async def read(now: datetime, end: datetime | None = None) -> tuple[dict | None, str]:
    """إغلاقاتُ S&P 500 قبل اليوم وسعرُه الآن وVIX1D — أو سببُ التعذّر. ومتى مُرّر وقتُ الإغلاق (‏end) فهو للقرار: سعرٌ من آخر ثلاث دقائق."""
    from app.services.live_quote import close_before, prev_close
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY
    from app.services.saqr_rebound import _next_day
    try:
        bars, q = await asyncio.gather(asyncio.wait_for(M.get_bars(IDX, "1d"), 40), asyncio.wait_for(yahoo_quotes([IDX, VOL, FEAR]), 15))
    except Exception as e:                                        # noqa: BLE001
        return None, f"تعذّرت قراءة S&P 500 ({type(e).__name__})."
    today = now.astimezone(NY).date()
    hist = {str(b["date"])[:10]: float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] < today.isoformat() and isinstance(b.get("close"), (int, float))}
    row, vrow = (q or {}).get(IDX) or {}, (q or {}).get(VOL) or {}
    need = [_next_day(today, -1)]
    while len(need) < 5:
        need.append(_next_day(need[-1], -1))
    prev, px, at = close_before(row, today, need[0]), row.get("regularMarketPrice"), row.get("regularMarketTime")
    if need[0].isoformat() not in hist and isinstance(prev, (int, float)):
        hist[need[0].isoformat()] = float(prev)
    if len(hist) < SMA_N + 50 or any(x.isoformat() not in hist for x in need):
        return None, "تاريخ S&P 500 اليومي ناقص."
    if isinstance(prev, (int, float)) and abs(hist[need[0].isoformat()] / prev - 1) > 0.002:
        return None, "إغلاق أمس لمؤشر S&P 500 يختلف بين مصدرين."
    fresh = isinstance(px, (int, float)) and isinstance(at, (int, float)) and datetime.fromtimestamp(at, NY).date() == today
    if end is not None and fresh:
        fresh = now.timestamp() - at <= FRESH_S
    v, vat = vrow.get("regularMarketPrice"), vrow.get("regularMarketTime")
    # ‏VIX1D يصل متأخّراً ربعَ ساعة — وانحرافُه 10–20٪ لا يغيّر النتيجةَ المقيسة، فيُقبل ما قيل في آخر أربعين دقيقةً من الجلسة
    seen = lambda x, t: isinstance(x, (int, float)) and isinstance(t, (int, float)) and (end is None or t >= end.timestamp() - 40 * 60)   # noqa: E731
    vok, f = seen(v, vat), (q or {}).get(FEAR) or {}
    x, x0, xat = f.get("regularMarketPrice"), prev_close(f), f.get("regularMarketTime")
    fear = x / x0 - 1 if seen(x, xat) and isinstance(x0, (int, float)) and x0 > 0 and datetime.fromtimestamp(xat, NY).date() == today else None
    return {"closes": [hist[x] for x in sorted(hist)], "px": float(px) if fresh else None, "seen": px, "vol": float(v) if vok else None, "fear": fear}, ""


async def close_of(day: str, end: datetime, now: datetime) -> float | None:
    """إغلاقُ المؤشّر الرسميّ في يومه: من السعر الحيّ بعد الإغلاق، ومن التاريخ اليوميّ في يومٍ لاحق."""
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    try:
        if _today(now) == day:
            r = (await asyncio.wait_for(yahoo_quotes([IDX]), 15)).get(IDX) or {}
            px, at = r.get("regularMarketPrice"), r.get("regularMarketTime")
            return float(px) if isinstance(px, (int, float)) and isinstance(at, (int, float)) and at >= end.timestamp() - 1 else None
        bars = await asyncio.wait_for(M.get_bars(IDX, "1d"), 40)
        return next((float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] == day and isinstance(b.get("close"), (int, float))), None)
    except Exception:                                             # noqa: BLE001 — تُعاد في الدقيقة التالية
        return None


# ══ دقائقُ القرار ══

async def step(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> None:
    """تُحسم صفقةُ الجلسة، ثمّ يُقرأ ما نُفّذ من أمر اليوم، ثمّ يُقرَّر نطاقُ الغد مرّةً واحدة."""
    await settle(st, now)
    if st.get("rng_q"):
        await (asked if _own(st["rng_q"]).get("sim") else follow)(st, now)
    elif clock and _time(now, clock) and on(st):
        await decide(st, now, clock)


def _own(q: dict) -> dict:
    """أمرٌ كُتب قبل ‏D1116: علامةُ كلّ عقدٍ جهتُه، وعددُه عددُ النطاق."""
    for g in q["legs"]:
        g.setdefault("id", g["right"])
        g.setdefault("qty", q.get("qty") or 1)
    return q


def _meta(st: dict, now: datetime) -> dict:
    m, today = st.get("rng_meta") or {}, _today(now)
    st["rng_meta"] = m if m.get("date") == today else {"date": today, **({"next": m["next"]} if m.get("next") else {})}
    return st["rng_meta"]


async def _run(st: dict, now: datetime) -> dict | None:
    """‏D1147: نتيجةُ آخر ستّين أمراً — تُقرأ كلَّ قرار، وما تعذّرت فآخرُ ما قُرئ ما لم يجاوز شهراً: ستّون أمراً لا ينقلب مجموعُها في ليالٍ."""
    from app.services import saqr_replay as RP
    try:
        run = await RP.past(now)
    except Exception:                                             # noqa: BLE001 — المحفوظُ يكفي
        run = None
    if run:
        st["rng_run"] = run
        return run
    old = st.get("rng_run")
    return old if old and old["to"] >= (now - timedelta(days=30)).date().isoformat() else None


def unsettled(st: dict, day: str) -> float:
    """‏D1149: ثمنُ أسهم الارتداد المبيعة اليوم — في الدفتر ولا يُسوَّى قبل الغد، فلا يُشترى به الليلة. و‏D1232: وعقدُ المضاربة اليومية كذلك."""
    return sum(float(c.get("proceeds") or 0) for c in (st.get("closed") or [])[:5] if (c.get("dip") or c.get("day")) and c.get("closed") and _today(datetime.fromisoformat(c["closed"])) == day)


async def decide(st: dict, now: datetime, clock: tuple[datetime, datetime]) -> None:
    from app.services import broker_ibkr as BK
    from app.services import broker_mirror as BM
    from app.services import saqr_rebound as RB
    from app.services import saqr_risk as RK
    from app.services import saqr_trader as T
    meta = _meta(st, now)
    if meta.get("done"):
        return
    if not st.get("on"):
        meta.update(done=True, do="blocked", why="صقر موقوف: لا صفقات جديدة.")
        return
    if (st.get("dip_q") or {}).get("side") == "BUY":              # أمرُ شراءٍ في مزاد الإغلاق: مالُه مرصودٌ له
        meta.update(done=True, do="busy", why="مال المحفظة مرصود لأمر الارتداد في مزاد الإغلاق: لا شراء للغد.")
        return
    if PAIR and far(meta["date"], RB._next_day(datetime.fromisoformat(meta["date"]).date(), 1).isoformat()):
        meta.update(done=True, do="holiday", why="الجلسة القادمة بعد عطلة طويلة: لا شراء اليوم.")
        T.log(st, "info", f"{NAME}: {meta['why']}")
        return
    d, err = await read(now, clock[1])
    meta.update(at=T._iso(), err=err or None)
    last = now >= clock[1] + timedelta(minutes=TO_M - 1)
    if d is None or d["px"] is None or d["vol"] is None:
        meta["why"] = err or ("لم يصل سعر S&P 500 الآن." if d["px"] is None else "لم تصل قراءة VIX1D بعد.")
        if last:
            meta.update(done=True, do="failed")
            T.log(st, "error", f"{NAME}: لا قرار اليوم — {meta['why']}")
        return
    px, w = d["px"], watch(d["closes"])
    meta.update(px=round(px, 2), line=round(w["line"], 2), avg=round(w["avg"], 2), top=round(w["top"], 2), vol=round(d["vol"], 2), fear=None if d.get("fear") is None else round(d["fear"], 4))
    if not strong(d["closes"], px):
        meta.update(done=True, do="none", why=f"S&P 500 قبل الإغلاق عند {px:,.2f} دون {w['line']:,.2f}: لا نطاق للغد.")
        return
    k = plan(px, d["vol"])
    if not k:
        meta.update(done=True, do="none", why=f"قراءة VIX1D ({d['vol']:.2f}) خارج المدى المقيس: لا نطاق للغد.")
        return
    if PAIR:                                                      # ‏D1147 · ‏H142: لا شراءَ متى خسرت آخرُ ستّين أمراً لهذه الليلة
        from app.services import saqr_replay as RP
        run = await _run(st, now)
        if run is None:
            meta["why"] = "لم تصل نتيجة آخر أوامر ليلة القوة: لا شراء قبل قراءتها."
            if last:
                meta.update(done=True, do="failed")
                T.log(st, "error", f"{NAME}: لا قرار اليوم — {meta['why']}")
            return
        if RP.tired(run):
            meta.update(done=True, do="tired", why=f"خسرت آخر {run['n']} أمراً محسوباً لليلة القوة {abs(run['sum']):,.0f}$: لا شراء حتى تعود رابحة.")
            T.log(st, "alert", f"{NAME}: {meta['why']}")
            return
    eq, best, cash = T.equity(st), hot(d.get("fear")), round(st["cash"] - unsettled(st, meta["date"]), 2)
    if real(st) and not BM.mismatch(st):                          # ‏D1133: ومن النقد المسوّى في الحساب كما يقوله الوسيط، لا من الدفتر وحده
        cash = await BM.spendable(st)
        if cash is None:
            meta["why"] = RB.NO_CASH
            if last:
                meta.update(done=True, do="failed")
                T.log(st, "error", f"{NAME}: لا قرار اليوم — {meta['why']}")
            return
    top, had = RK.worst(st), cash                                 # ‏D1261: لا تُباع قبل حسمها، فكلفتُها كلُّها لا تزيد على خسارة الوقف
    cash = min(cash, top / SPEND)
    if PAIR:                                                      # ‏D1139
        pick = _pair().choose(eq, cash, px, d["vol"], best)
        pick = _pair().careful(pick, px, d["vol"], cash) if real(st) else _pair().lift(pick, px, d["vol"], cash)
    else:
        pick = choose(eq, cash, k, px, d["vol"], best, solo(st))
        pick = careful(pick, cash) if real(st) else pick
    back = regain(px, d["vol"], float(st["capital"]) - eq, eq, cash) if best and T.cfg(st).get("back") and not solo(st) and not PAIR else []
    back = back if cost_of(back) > cost_of(pick) else []           # ما ينقصها قليلٌ فالحجمُ المعتادُ أكبر — فيبقى
    pick = back or pick
    if not pick:
        box = fits(T.equity(st), k["cl"], k["ch"]) and not hot(d.get("fear")) and not solo(st) and not PAIR
        if not box and one(px, d["vol"]) is None:
            meta.update(done=True, do="none", why=f"قراءة VIX1D ({d['vol']:.2f}) خارج المدى المقيس: لا صفقة للغد.")
            return
        meta.update(done=True, do="small", why=(f"الخسارة المحددة في إدارة المخاطر {top:,.2f}$ لا تكفي" if cash < had else f"النقد {cash:,.2f}$ لا يكفي") + f" {'نطاقاً واحداً' if box else 'أصغر أمرٍ بعقديه' if PAIR else 'عقداً واحداً'}: لا صفقة.")
        return
    way, sim = BM.channel(st, "BUY"), BM.acct_of(st) == "sim" and BK.configured()
    if way != "broker" and not sim:
        meta.update(done=True, do="blocked", why=BM.mismatch(st) or {"held": BM.FREED, "ledger": "أسعار النطاق من IBKR وحده، والحساب غير مربوط.", "readonly": "حساب IBKR الأساسي مربوط للقراءة: لا أوامر حتى تفتحها."}
                    .get(way, "أوامر صقر إلى IBKR موقوفة: لا مشتريات حتى تُفعَّل من الإعدادات."))
        T.log(st, "alert", f"{NAME}: {meta['why']}")
        return
    nxt = RB._next_day(datetime.fromisoformat(meta["date"]).date(), 1)
    legs = [{**g, **({} if sim else {"ref": BM.ref("main", f"rg-{meta['date']}-{g['id']}", "in")})} for g in pick]
    st["rng_q"] = q = {"date": meta["date"], "close": clock[1].isoformat(), "exp": nxt.isoformat(), "end": T.us_clock(datetime.combine(nxt, datetime.min.time(), clock[1].tzinfo) + timedelta(hours=12))[1].isoformat(),
                       "px": round(px, 2), "vol": round(d["vol"], 2), "line": round(w["line"], 2), "legs": legs, **({"back": True} if back else {}), **({"sim": True} if sim else {"acct": BM.acct_of(st), "bk": {"state": "retry"}})}
    meta.update(done=True, do="order")
    if sim:
        meta["why"] = f"محاكاة على S&P 500 لجلسة {dm(q['exp'])}: {told(legs)}، وتُسجَّل بأسعار IBKR متى وصلت، وهي متأخرة ربع ساعة."
        T.log(st, "info", f"{NAME}: {meta['why']}")
        return
    T.save(st)                                                    # الأمرُ في الدفتر قبل أن يخرج — فلا أمرَ عند IBKR لا يعرفه صقر
    await _send(st, meta, q)


def order(q: dict, g: dict) -> dict:
    """أمرُ العقد إلى الوسيط — لصقر ولامتحان العقد اليوميّ (‏D1130) معاً، فما يُمتحن هو ما يعمل."""
    if g.get("w"):
        return _pair().order(q, g)
    return {"sec": "BIN", "acct": q.get("acct") or "paper", "sym": SYM, "expiry": q["exp"].replace("-", ""), "strike": float(g["k"]), "right": g["right"], "ref": g["ref"], "side": "BUY", "qty": g["qty"],
            "kind": "LMT", "lmt": g["cap"]}


def _head(q: dict) -> str:
    return f"أمر شراء على S&P 500 لجلسة {dm(q['exp'])}: {told(q['legs'])}"


def _said(q: dict) -> str:
    return f"{_head(q)}، بكلفة لا تتجاوز {cost_of(q['legs']):,.0f}$."


async def _send(st: dict, meta: dict, q: dict) -> None:
    from app.services import broker_ibkr as BK
    from app.services import broker_mirror as BM
    from app.services import saqr_trader as T
    for g in q["legs"]:                                           # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
        if not g.get("sent"):
            res, err = await BK.place(order(q, g))
            g.update({"sent": T._iso(), "err": None} if res is not None else {"err": err or "بلا سبب"})
            if res is not None:
                BM.sent(st, T._now(), 2 if g.get("w") else 1)
    left = [g for g in q["legs"] if not g.get("sent")]
    if left:
        n = held_of(q["legs"])
        meta["why"] = f"{_head(q)}، ولم يؤكَّد وصول {'أحد ' if len(left) < len(q['legs']) else ''}{what(n, True)} إلى IBKR ({left[0]['err']})، ويُعاد خلال دقيقة."
        return
    q["bk"] = {"state": "sent"}
    meta["why"] = _said(q)
    T.log(st, "info", f"{NAME}: {meta['why'][:-1]} — المؤشّر قبل الإغلاق عند {q['px']:,.2f}، فوق أعلى إغلاق في {HIGH_N} جلسة ومتوسط 200 يوم.")


def _have(snap: dict, exp: str, g: dict) -> dict | None:
    e = exp.replace("-", "")
    return next((x for x in snap.get("positions") or [] if x.get("sym") == SYM and x.get("right") == g["right"] and str(x.get("expiry"))[:8] == e and abs(float(x.get("strike") or 0) - g["k"]) < 1e-6), None)


def filled(snap: dict, q: dict, today: bool) -> dict:
    """ما نُفّذ من كلّ عقد: (العدد، السعر، العمولة) — من تنفيذات اليوم، وفي يومٍ لاحقٍ ممّا يملكه الحسابُ وكلفتِه (وعمولتُه فيها)."""
    from app.services import broker_mirror as BM
    out, F = {}, BM._fills(snap)
    for g in q["legs"]:
        if g.get("w"):                                            # ‏D1139: من العقدين معاً
            if x := _pair().filled(snap, g["ref"], g["k"], g["w"]) if today or F.get(g["ref"]) else _pair().owned(_pair().without(snap, q["exp"], _pair().others("main", q["exp"])), q["exp"], g):
                out[g["id"]] = x
            continue
        f = F.get(g["ref"])
        if f and f["qty"]:
            out[g["id"]] = (int(round(f["qty"])), f["px"], round(f["fee"], 2))
        elif not today and (x := _have(snap, q["exp"], g)) and x.get("avg"):
            out[g["id"]] = (min(int(x["qty"]), g["qty"]), round(float(x["avg"]) / 100, 4), 0.0)
    return out


async def _chase(st: dict, meta: dict, q: dict, now: datetime, end: datetime) -> None:
    """‏D1213: على الحساب التجريبيّ يُرفع حدُّ أمر العقدين القائم مع المؤشّر ما كفى النقد (‏saqr_spread.chase) — والأساسيُّ على حدّه."""
    from app.services import broker_ibkr as BK
    from app.services import saqr_risk as RK
    d, _ = await read(now, end)
    cash, up = min(round(st["cash"] - unsettled(st, q["date"]), 2), RK.worst(st) / SPEND), False
    for g in q["legs"]:
        if g.get("w") and (cap := _pair().chase(g, d, cash)) > g["cap"]:
            g["cap"], up = cap, True
            await BK.place(order(q, g))
    if up:
        meta["why"] = _said(q)


async def follow(st: dict, now: datetime) -> None:
    """أمرُ اليوم حتى يكتمل أو يُغلق السوق — ثمّ يُلغى الباقي ويُسجَّل ما نُفّذ وحده."""
    from app.services import broker_ibkr as BK
    from app.services import broker_mirror as BM
    from app.services import saqr_trader as T
    if BM.mismatch(st) or (st["rng_q"].get("acct") or "paper") != BK.mode():   # ‏D1107: لا يُقرأ تنفيذُه ولا يُلغى في حسابٍ ليس حسابَه
        return
    q, meta = st["rng_q"], _meta(st, now)
    end = datetime.fromisoformat(q["close"])
    late, today = (now - end).total_seconds(), _today(now) == q["date"]
    if q["bk"]["state"] == "retry" and late < TO_M * 60 and not q.get("halted"):
        await _send(st, meta, q)
    gone = now >= datetime.fromisoformat(q["end"])                # انتهى العقدُ والبوّابةُ منقطعة — فلا مركزَ يدلّ على ما نُفّذ
    snap, _ = await BK.snapshot()
    if not today and BK.partial(snap):                            # ‏D1181: تُنتظر قائمةُ المراكز حتى تكتمل
        snap = None
    if snap is None and not gone:
        return
    got = {} if snap is None else filled(snap, q, today)
    full = all(got.get(g["id"], (0,))[0] >= g["qty"] for g in q["legs"])
    if late < CUT_S and not q.get("halted") and (not full or not all(x[2] for x in got.values())):
        if today and not full and q["bk"]["state"] == "sent" and not real(st):
            await _chase(st, meta, q, now, end)
        return                                                    # ينتظر التنفيذ — ثمّ العمولةَ، وتصل بعده بلحظات
    if not full and today and not q.get("cut"):
        q["cut"] = True
        await BK.cancel(q["legs"][0]["ref"].rsplit("-", 1)[0])    # يُقرأ ما نُفّذ قبل الإلغاء في الدقيقة التالية
        return
    st.pop("rng_q")
    bad = None if q.get("halted") else next((g["err"] for g in q["legs"] if g.get("err") and not g.get("sent")), None)
    if got:
        _book(st, T, meta, q, got, today)
        if bad:
            BM.fault(st, SYM, f"{NAME}: لم يصل أحد {what(held_of(q['legs']))} إلى IBKR ({bad})، وسُجِّل ما نُفّذ وحده.", now)
        return
    lost = gone and not today
    meta.update(do="missed", why="لم يُشترَ النطاق: " + ("أُوقفت أوامر صقر إلى IBKR." if q.get("halted") else f"لم يصل الأمر إلى IBKR ({bad})." if bad
                else "طلب السوق سعراً فوق الحدّ." if today else "انقطعت البوابة حتى انتهى العقد، ولا يُعرف ما نُفّذ منه." if lost else "لا تنفيذ في الحساب."))
    if bad or lost:
        BM.fault(st, SYM, f"{NAME}: {meta['why']}", now)
    else:
        T.log(st, "info", f"{NAME}: {meta['why']}")


def pair(px) -> str:
    return " و".join(f"{x:.2f}$" for x in px)


def ask_of(x: dict) -> float | None:
    """عرضُ العقد إن كان عرضاً: بيانٌ متأخّر (3 · 4) — فالحيُّ في هذه الدقائق ليس من وقت الشراء — وبين الصفر والدولار الذي يدفعه، ولا عددَ صفرٌ معه."""
    a, n = x.get("ask"), x.get("ask_size")
    return float(a) if x.get("type") in (3, 4) and isinstance(a, (int, float)) and 0 < a <= 1 and n != 0 else None


async def _asks(q: dict) -> tuple[list | None, str | None, list]:
    """عروضُ عقود الأمر — وللعقدين معاً (‏D1139) كلفتُهما فوراً وأقلُّ ما عُرض منهما."""
    from app.services import broker_ibkr as BK
    P, e = _pair(), q["exp"].replace("-", "")
    if not any(g.get("w") for g in q["legs"]):
        rows, err = await BK.quotes([{"sym": SYM, "expiry": e, "strike": float(g["k"]), "right": g["right"]} for g in q["legs"]])
        return rows, err, [ask_of(x) for x in rows or []]
    rows, err = await BK.quotes([{"sym": P.SYM, "expiry": e, "strike": float(k), "right": "P"} for g in q["legs"] for k in (g["k"], g["k"] - g["w"])])
    if rows is None or len(rows) != 2 * len(q["legs"]):
        return None, err or "ردٌّ ناقص", []
    two = [(rows[2 * i], rows[2 * i + 1], g) for i, g in enumerate(q["legs"])]
    size = lambda a, b: min((int(x) for x in (a.get("bid_size"), b.get("ask_size")) if x), default=None)   # noqa: E731
    return [{"ask_size": size(a, b)} for a, b, _ in two], err, [P.ask_of(a, b, g["w"]) for a, b, g in two]


def _by(legs: list[dict], asks: list) -> list[list[tuple]]:
    """عروضُ كلّ صفقةٍ في الأمر معاً: عقدا النطاق، ثمّ كلُّ عقدٍ وحده."""
    at = {g["id"]: a for g, a in zip(legs, asks)}
    return [[(g, at[g["id"]]) for g in x] for x in parts(legs)]


async def asked(st: dict, now: datetime) -> None:
    """‏D1107: محفظةُ التجارب بلا وسيط — يُقرأ عرضُ العقدين من IBKR كلَّ دقيقةٍ في وقته، وكلُّ عقدٍ يُسجَّل بأوّل عرضٍ عند حدّه فأدنى وبما عُرض من عدد. وما لم يبلغ حدَّه لا يُسجَّل."""
    from app.services import broker_ibkr as BK
    from app.services import saqr_trader as T
    q, meta = st["rng_q"], _meta(st, now)
    late, open_ = (now - datetime.fromisoformat(q["close"])).total_seconds() / 60, _today(now) == q["date"]
    open_ = open_ and late < QUOTE_M[1]
    if open_ and late < QUOTE_M[0]:
        return
    if open_:
        rows, err, asks = await _asks(q)
        if rows is None:
            q["err"] = err
        elif any(all(x[1] for x in y) and sum(x[1] for x in y) < (1 if len(y) == 2 else ONE_MIN * (y[0][0].get("w") or 1)) for y in _by(q["legs"], asks)):
            q["err"] = "قراءة غير متسقة"                          # أحدُ عقدي النطاق يدفع دولاراً دائماً — فعرضان مجموعُهما دونه ليسا سوقاً
        else:
            for g, x, a in zip(q["legs"], rows, asks):
                g["seen"] = a or g.get("seen")
                if a and a <= g["cap"] + 1e-9 and not g.get("px"):
                    g.update(px=a, n=min(g["qty"], int(x.get("ask_size") or g["qty"])), at=T._iso())
        if not all(g.get("px") for g in q["legs"]):
            return
    st.pop("rng_q")
    got = {g["id"]: (g["n"], g["px"], round((_pair().FEE if g.get("w") else FEE) * g["n"], 2)) for g in q["legs"] if g.get("px")}
    if got:
        _book(st, T, meta, q, got, True)
        return
    seen, w = [g.get("seen") for g in q["legs"]], what(held_of(q["legs"]))
    meta.update(do="missed", why="لم تُسجَّل صفقة النطاق: " + (f"طلب السوق {pair(seen)} لل{w[2:]} فوق الحدّ {pair(g['cap'] for g in q['legs'])}." if all(seen)
                else f"لم تصل أسعار {w} من IBKR ({q['err']})." if q.get("err") else f"لم تصل أسعار {w} من IBKR في وقتها."))
    T.log(st, "info", f"{NAME}: {meta['why']}")


def _book(st: dict, T, meta: dict, q: dict, got: dict, today: bool) -> None:
    """ما نُفّذ مركزاً في الدفتر: النطاقُ بعقديه، وما زاد في أحدهما مركزٌ بعقده وحده. وعمولةٌ لم يصل خبرُها تُسجَّل كما قالتها IBKR للعقد."""
    leg = {g["id"]: g for g in q["legs"]}
    two = [i for i in ("C", "P") if i in leg]
    both = min(got.get(i, (0,))[0] for i in two) if len(two) == 2 else 0
    rows = [(both, tuple(two))] if both else []
    rows += [(n, (i,)) for i, x in got.items() if (n := x[0] - (both if i in two else 0)) > 0]
    out = []
    for n, rs in rows:
        sides = [{"right": leg[r]["right"], "k": leg[r]["k"], "px": round(got[r][1], 4), **({"w": leg[r]["w"]} if leg[r].get("w") else {})} for r in rs]
        wide, top = sides[0].get("w") or 0, most(sides)
        usual = (_pair().MAIN_FEE if real(st) else _pair().FEE) if wide else MAIN_FEE if real(st) else FEE
        fee = round(sum(n * (got[r][2] / got[r][0] if got[r][2] else usual if today else 0.0) for r in rs), 2)
        px = round(sum(s["px"] for s in sides), 4)
        p = T.buy(st, {"contract": f"{_pair().SYM} {q['exp']} {sides[0]['k']:g}/{sides[0]['k'] - wide:g}P" if wide else f"{SYM} {q['exp']} " + " ".join(f"{s['k']:g}{s['right']}" for s in sides), "symbol": "S&P 500", "name": say(sides), "type": "range", "expiry": q["exp"], "ask": px, "bid": px,
                       "price": q["px"], "stop": 0.0},
                  n, [f"S&P 500 قبل الإغلاق عند {q['px']:,.2f}: فوق أعلى إغلاق في {HIGH_N} جلسة ومتوسط 200 يوم.",
                      f"يربح إن أُغلق {say(sides)} في جلسة {dm(q['exp'])}، ويُحسم وحده بإغلاقها الرسمي.",
                      *([f"عقدان على XSP في أمرٍ واحد: بيع {sides[0]['k']:g} وشراء {sides[0]['k'] - wide:g}، وأكبر خسارةٍ ثمنهما."] if wide else []),
                      *(["بحجمٍ أكبر من المعتاد لاسترداد ما خسرته المحفظة، بأمر المالك."] if q.get("back") else []),
                      *(["على تاريخ السوق: المؤشر بإغلاقه الرسمي، وسعر العقد محسوب من VIX1D."] if q.get("replay") else [f"محاكاة بسعر عرض IBKR: {pair(s['px'] for s in sides)}."] if q.get("sim") else [])],
                  src="rng", px=px, kind="option", fee=fee, at=q.get("at") or T._iso())
        p.update(auto=True, managed=True, rng=True, sides=sides, close=q["end"], v1d=q["vol"], win=round(100 * n * top - p["cost"], 2), loss=round((0 if wide else 100 * n * (len(sides) - 1)) - p["cost"], 2),
                 **({} if q.get("sim") else {"bk": {"sleeve": "main", "state": "held", "fill_qty": n, "fill_px": px, "fee_in": fee}}))
        out.append(p)
        T.log(st, "buy", f"{NAME}: شراء {sized(n, len(sides), wide)} على S&P 500 {say(sides)} لجلسة {dm(q['exp'])} بكلفة {p['cost']:,.2f}$ — الربح {p['win']:+,.2f}$ أو الخسارة {p['loss']:+,.2f}$.")
    meta.update(do="open", why=f"اشترى على S&P 500 لجلسة {dm(q['exp'])}: " + " و".join(f"{sized(int(p['qty']), len(p['sides']), p['sides'][0].get('w') or 0)} {p['name']}" for p in out) + f"، بكلفة {sum(p['cost'] for p in out):,.2f}$.")
    day = st.setdefault("day", {})
    day["new"] = int(day.get("new") or 0) + 1


def mark(p: dict, snap: dict, at: str) -> None:
    """قيمةُ النطاق الآن كما تسعّره IBKR — وقراءةٌ ناقصةٌ أو مستحيلة (أحدُ عقديه يدفع دائماً) لا تُؤخذ، فيبقى آخرُ سعرٍ معروف."""
    if p["sides"][0].get("w"):                                    # ‏D1139
        if (v := _pair().worth(snap, p["expiry"], p["sides"][0])) is not None:
            p.update(bid=v, marked=at)
        return
    px = [(_have(snap, p["expiry"], s) or {}).get("px") for s in p["sides"]]
    if any(not isinstance(x, (int, float)) or not 0 < x <= 1 for x in px):
        return
    v = round(sum(px), 4)
    if len(px) == 1 or v >= 0.9:
        p.update(bid=v, marked=at)


async def settle(st: dict, now: datetime) -> list[dict]:
    """يُحسم النطاقُ بإغلاق جلسته الرسميّ: عقدٌ يدفع 100$ أو الاثنان — بلا أمرٍ ولا عمولة."""
    from app.services import saqr_trader as T
    done = []
    for p in [x for x in mine(st) if ripe(x, now)]:
        end = datetime.fromisoformat(p["close"])
        px = await close_of(p["expiry"], end, now)
        if px is None or (_today(now) == p["expiry"] and now < end + timedelta(minutes=NEAR_M) and any((s["k"] - (s.get("w") or 0)) * 10 - 1 < px < s["k"] * 10 + 1 for s in p["sides"])):
            continue
        n = paid(p["sides"], px)
        inside = n == most(p["sides"])
        where = ("عند الحدّ فأعلى" if inside else "دون الحدّ") if p["sides"][0].get("w") else "داخل النطاق" if inside else "خارج النطاق"
        c = T.sell(st, p["id"], float(n), "settled", f"أُغلق S&P 500 عند {px:,.2f} {where}.", fee=0.0, at=p["close"])
        c.update(S=round(px, 2))
        if c.get("bk"):
            c["bk"] = {**c["bk"], "state": "closed", "exit_px": float(n), "exit_ref": "settle", "fee_out": 0.0, "pl": c["pl"], "closed": p["close"]}
        _meta(st, now)["last"] = {"date": p["expiry"], "px": round(px, 2), "in": inside, "pl": c["pl"], "name": p["name"]}
        T.log(st, "sell", f"{NAME}: أُغلق S&P 500 عند {px:,.2f} {where} ({p['name']}) — النتيجة {c['pl']:+,.2f}$ ({c['pl_pct']:+.1f}٪).")
        done.append(c)
    return done


# ══ ما يُعرض ══

async def look(st: dict, now: datetime) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: أين المؤشّرُ من مستوى الشراء — للعرض وحده، والقرارُ يقرأ من جديدٍ في دقائقه."""
    from app.services import saqr_trader as T
    if not (on(st) or mine(st)):
        return
    meta = _meta(st, now)
    d, err = await read(now)
    meta.update(at=T._iso(), err=err or None)
    if d and isinstance(d["seen"], (int, float)):
        w = watch(d["closes"])
        meta.update(px=round(float(d["seen"]), 2), line=round(w["line"], 2), avg=round(w["avg"], 2), top=round(w["top"], 2))
        from app.services import broker_buy as BU                  # ‏D1215: والعقدُ المرشّحُ لو كان القرارُ الآن · ‏D1219: وقوّةُ السوق معه
        from app.services import saqr_pick as PK
        _, s = await BU.mood(d["closes"], float(d["seen"]), now)
        meta.update(soon=PK.soon(d, now, s), st=s and round(s, 1), weak=BU.weak(float(d["seen"]), w["avg"]))


def levels_due(st: dict, now: datetime) -> bool:
    from app.services.saqr_rebound import around
    a, n = around(now), (st.get("rng_meta") or {}).get("next") or {}
    return bool(a) and on(st) and now >= a[1] + timedelta(minutes=SETTLE_M) and (n.get("from") != a[0].isoformat() or "skip" not in n)


async def levels(now: datetime) -> dict | None:
    """مستوى شراء الجلسة القادمة من إغلاقات المؤشّر حتى آخر جلسة — ولا شيءَ على تاريخٍ ناقصٍ أو إغلاقٍ لم يصل."""
    from app.services.market_data import market_service as M
    from app.services.market_session import RY
    from app.services.saqr_rebound import _next_day, around
    if not (a := around(now)):
        return None
    last, end, nxt, nxt_end = a
    px = await close_of(last.isoformat(), end, now)
    try:
        bars = await asyncio.wait_for(M.get_bars(IDX, "1d"), 40)
    except Exception:                                             # noqa: BLE001 — تُعاد في الدقيقة التالية
        return None
    hist = {str(b["date"])[:10]: float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] < last.isoformat() and isinstance(b.get("close"), (int, float))}
    need = [_next_day(last, -1)]
    while len(need) < 4:
        need.append(_next_day(need[-1], -1))
    if px is None or len(hist) < SMA_N + 50 or any(x.isoformat() not in hist for x in need):
        return None
    from app.services.broker_buy import weak
    w = watch([hist[x] for x in sorted(hist)] + [px])
    return {"from": last.isoformat(), "date": nxt.isoformat(), "skip": PAIR and far(nxt.isoformat(), _next_day(nxt, 1).isoformat()), "at": (nxt_end + timedelta(minutes=FROM_M)).astimezone(RY).strftime("%H:%M"), "px": round(px, 2),
            "line": round(w["line"], 2), "avg": round(w["avg"], 2), "top": round(w["top"], 2), "weak": weak(px, w["avg"])}


def view(st: dict) -> dict | None:
    """حالُ النطاق كما تقرؤه اللوحة — ومعه أمرُه المعلَّق إن وُجد."""
    m, q = st.get("rng_meta"), st.get("rng_q")
    if not q:
        return m
    _own(q)
    return {**(m or {}), "order": {"qty": q["legs"][0]["qty"], "name": names(q["legs"]), "exp": q["exp"], "cost": cost_of(q["legs"])}}
