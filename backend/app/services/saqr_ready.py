"""‏D1216 — مسارُ الجاهزية للحساب الأساسيّ: الاتّجاه، ثمّ العقد، ثمّ الخروج — بنسبةٍ لكلّ مرحلةٍ حتى 100٪.

المالك 2026-12-29: «لنضع له مسار نسبة حتى 100% الجاهزية الكاملة / لنحدد كل مشكلة ولنجعل المسار على ثلاث مراحل».

- كلُّ بندٍ شرطٌ يُقاس: ما يتغيّر كلَّ ليلةٍ يُقرأ من دفتره (الترشيحاتُ ‏saqr_pick وامتحانُ التنفيذ ‏broker_drill_idx)، وما انتهى قياسُه من سجلّ البوّابة والفرضيات (‏plan_gate).
  وما ينتظر جهةً أو قراراً مكتوبٌ هنا بحاله، ولا يتغيّر إلا بعد وقوعه.
- نسبةُ المرحلة متوسّطُ بنودها، والكلُّ متوسّطُ المراحل: كم أُنجز من الشروط، لا احتمالُ الربح.
- وهو للحساب الأساسيّ من 250$، فبنودُه عقدُ الغد وحدَه. والارتدادُ بالأسهم يعمل على التجريبيّ ومحفظة صقر، ولا يعمل في الأساسيّ دون 400$ (‏DIP_MAIN):
  عمولةُ شرائه وبيعه تأكل ربحَه (‏H278). فأيّامُ الشراء فيه 37 إلى 43٪، ومع الارتداد نحو 60٪.
- توقّعُ اتّجاه الشركات ليس من بنوده: قيس على 591 شركةً فأصاب نحو النصف (‏H276)، فلا يشتري صقرٌ به. ومكانَه شرطٌ أصعب: ترشيحٌ يُكتب قبل الجلسة ويصيب.
- يقرأ ولا يفتح شيئاً: بوّابةُ الحساب الأساسيّ على ما اعتمده المالك (‏docs/IBKR_LIVE_PLAN.md)، وكلمتُه شرطُها الأخير.
"""
from __future__ import annotations

from app.services import plan_gate as PG

SURE = 85                                       # معيارُ المالك 2026-12-29: نجاحٌ ٪ في أضعف العهود
KINDS = "buy", "buy3"                           # ما يشتريه الأساسيُّ من 250$: عقدُ الغد ليلةَ الإشارة، وبعد ثالث يومٍ هابط
OFTEN, HALF = (37, 43), 50                      # ٪ من أيّام السوق فيها شراءٌ أو عقدٌ مفتوح: أقلُّ العهود وأكثرُها (‏H277)، والمطلوبُ نصفُها
ACCEPTS = False                                 # الحسابُ الأساسيّ لم يقبل العقدَ بعد: سُئل 2026-12-28 ورصيدُه صفرٌ فلم يجب عنه
REVIEWS = 1, 2                                  # مراجعةُ حجم الصفقة على 250$: قراءةٌ تمّت (‏review_250.py) وقراءةٌ بعد اكتمال الامتحان
MATCHED = False                                 # مقارنةُ النتيجة الفعلية بالمحسوبة: بعد العملية الثلاثين


def _item(k: str, n: float, of: float, **more) -> dict:
    return {"k": k, "n": n, "of": of, "pct": round(100 * max(0.0, min(1.0, n / of))), **more}


def view() -> dict:
    from app.services import broker_drill_idx as BX
    from app.services import saqr_pick as PK
    d, p = BX.load(), PK.view()
    rec = [PG.RECORD[k] for k in KINDS]
    lo, hi = min(r[0] for r in rec), max(r[1] for r in rec)
    clean, held = min(BX.NEED, d["clean"]), sum(r["state"] == "held" for r in d["rows"])
    live = _item("live", p["n"], p["need"], ok=p["ok"])
    if p["n"]:                                                    # عددُها وحدَه لا يكفي: ما أصاب دون المعيار ينقص بقدره
        live["pct"] = round(live["pct"] * min(1.0, 100 * p["ok"] / p["n"] / SURE))
    steps = {
        "way": [_item("test", int(lo >= SURE), 1, lo=lo, hi=hi), _item("often", min(OFTEN[0], HALF), HALF, lo=OFTEN[0], hi=OFTEN[1]), live],
        "deal": [_item("fits", int(all(r[2] for r in rec)), 1), _item("fill", min(BX.NEED, clean + held), BX.NEED), _item("asks", int(ACCEPTS), 1), _item("size", *REVIEWS)],
        "exit": [_item("rule", 1, 1), _item("paid", clean, BX.NEED), _item("nights", min(BX.NIGHTS, len(d["nights"])), BX.NIGHTS), _item("match", int(MATCHED), 1)],
    }
    out = [{"k": k, "pct": round(sum(i["pct"] for i in v) / len(v)), "items": v} for k, v in steps.items()]
    return {"pct": round(sum(s["pct"] for s in out) / len(out)), "steps": out}
