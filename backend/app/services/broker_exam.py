"""‏D1158 — كشفُ امتحان ليلة القوّة: الربحُ النظريّ في مقابل الفعليّ، وتوزيعُ انحراف التنفيذ لا متوسّطُه وحده.

المالك 2026-12-24: «لا تكتفِ بقياس متوسط فرق السعر… سجل أيضاً الأوامر المرفوضة وغير المنفذة، ولا تستبعدها من التقييم… قدم مقارنة بين الربح النظري والربح الفعلي، مع توزيع انحراف التنفيذ».

- النظريّ: كلُّ أمرٍ أُرسل كأنّه نُفّذ بالسعر المحسوب وعمولتِه المفروضة — وهو ما يقيسه الاختبارُ على التاريخ. والفعليّ: ما نُفّذ وحده بثمنه وعمولته.
- والفرقُ بينهما ثلاثةٌ تجمع إليه تماماً: السعرُ، والعمولةُ، وما لم يُنفَّذ (ربحُه النظريُّ الفائتُ أو خسارتُه المتجنَّبة).
- وما أوقفه المالكُ بنفسه ليس من الامتحان. وما لا سعرَ له أو لا وقتَ يُعدّ «غيرَ متوفّر» ولا يُقدَّر.

حسابٌ بلا شبكةٍ ولا كتابة — يقرؤه العرضُ والكاشف."""
from __future__ import annotations

from datetime import datetime

from app.services import saqr_spread as SS

FIELDS = (("est", "السعر المحسوب"), ("ask", "العرض والطلب لحظة الإرسال"), ("cap", "السعر المحدد"), ("px", "السعر المنفّذ"), ("filled_at", "وقت التنفيذ"), ("fee", "العمولة"),
          ("official", "سعر التسوية"), ("pl", "النتيجة الصافية"))
CUTS = (("min", 0.0), ("p10", .1), ("p25", .25), ("p50", .5), ("p75", .75), ("p90", .9), ("max", 1.0))


def est(r: dict) -> float:
    """السعرُ المحسوبُ لعقدَي الأمر من المؤشّر وVIX1D لحظةَ القرار — حسابُ محفظة صقر نفسُه (‏saqr_replay.ask)، وما لم يُحفظ مع الأمر يُعاد من قراءتيه المحفوظتين."""
    from app.services import saqr_replay as RP
    return r["est"] if r.get("est") is not None else round(RP.ask(r["spx"] / 10, r["k"], r["vol"], "C", SS.WIDE), 2)


def spread_of(xs: list[float]) -> dict | None:
    """التوزيعُ كلُّه: أدناه وأعلاه وأعشارُه وأرباعُه، ثمّ متوسّطُه."""
    if not xs:
        return None
    s = sorted(xs)

    def at(p: float) -> float:
        i = p * (len(s) - 1)
        lo = int(i)
        return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (i - lo)
    return {**{k: round(at(p), 2) for k, p in CUTS}, "mean": round(sum(s) / len(s), 2), "n": len(s)}


def theory(r: dict) -> float | None:
    """ربحُ الأمر لو نُفّذ بالسعر المحسوب — نُفّذ أو لم يُنفَّذ."""
    due = r.get("paid") if r["state"] == "done" else r.get("would")
    return None if due is None else round(due - 100 * est(r) - SS.FEE, 2)


def _secs(r: dict) -> float | None:
    try:
        return (datetime.fromisoformat(r["filled_at"]) - datetime.fromisoformat(r["sent_at"])).total_seconds()
    except (KeyError, TypeError, ValueError):
        return None


def report(rows: list[dict]) -> dict:
    """الكشفُ كلُّه من صفوف الدفتر. و‏dev بالدولار لكلّ أمر: موجبُه دفعٌ فوق المحسوب."""
    use = [r for r in rows if not r.get("halted")]
    got = [r for r in use if r["state"] in ("held", "done", "lost") and r.get("px") is not None]
    end = [r for r in use if theory(r) is not None]                # حُسمت جلستُه: نُفّذ أو لم يُنفَّذ
    full = [r for r in end if r["state"] == "done" and r.get("pl") is not None]
    dark = [r for r in end if r["state"] == "done" and r.get("pl") is None or r["state"] == "lost" or r.get("miss") == "unknown"]    # لا يُعرف ثمنُه أو مصيرُه — خارج المقابلة ويُقال عددُه
    miss = [r for r in end if r["state"] == "missed" and r not in dark]
    th = {id(r): theory(r) for r in end}
    pair = [r for r in end if r not in dark]
    side = lambda xs: {"n": len(xs), "theory": round(sum(th[id(r)] for r in xs), 2), "actual": round(sum(r["pl"] for r in xs if r in full), 2),     # noqa: E731
                       "won": sum(1 for r in xs if r in full and r["pl"] > 0), "filled": sum(1 for r in xs if r in full)}
    seen = [r for r in got if r.get("ask") is not None and r.get("bid") is not None]
    price = -round(sum(100 * (r["px"] - est(r)) for r in full), 2)
    fee = -round(sum(r["fee"] - SS.FEE for r in full), 2)
    return {"sent": len(use), "filled": len([r for r in use if r["state"] in ("held", "done", "lost")]), "price": sum(1 for r in use if r["state"] == "missed" and r.get("miss", "price") == "price"),
            "refused": sum(1 for r in use if r["state"] == "missed" and r.get("miss") == "refused"), "unknown": sum(1 for r in use if r["state"] == "missed" and r.get("miss") == "unknown"),
            "lost": sum(1 for r in use if r["state"] == "lost"), "halted": len(rows) - len(use), "tries": sum(len(r.get("log") or []) for r in use), "nights": len({r["date"] for r in use}),
            "all": side(pair), "strong": side([r for r in pair if r.get("strong")]), "dark": len(dark),
            "gap": {"price": price, "fee": fee, "unfilled": -round(sum(th[id(r)] for r in miss), 2)},
            "dev": spread_of([100 * (r["px"] - est(r)) for r in got]), "mid": spread_of([100 * (r["px"] - (r["ask"] + r["bid"]) / 2) for r in seen]), "wide": spread_of([100 * (r["ask"] - r["bid"]) for r in seen]),
            "fees": spread_of([r["fee"] for r in got if r.get("fee") is not None and not r.get("fee_est")]), "secs": spread_of([s for r in got if (s := _secs(r)) is not None]),
            "over": sum(1 for r in got if r["px"] > est(r) + 1e-9), "rule": sum(1 for r in got if r.get("rule") is not None and r["px"] <= r["rule"] + 1e-9),
            "by": [{"date": day, **side([r for r in pair if r["date"] == day])} for day in sorted({r["date"] for r in pair})],
            "gaps": {name: n for k, name in FIELDS if (n := sum(1 for r in use if _lacks(r, k)))}}


def _lacks(r: dict, k: str) -> bool:
    """أينقص الأمرَ حقلٌ كان يجب أن يُعرف؟ فما لم يُنفَّذ لا ثمنَ له ولا عمولة، وما لم تُحسم جلستُه لا تسويةَ له بعد."""
    if k == "est":
        return False
    if k in ("px", "filled_at", "fee"):
        return r["state"] in ("held", "done", "lost") and (r.get(k) is None or k == "fee" and bool(r.get("fee_est")))
    if k in ("official", "pl"):
        return r["state"] == "done" and r.get(k) is None
    return r.get(k) is None


def brief(rows: list[dict]) -> dict | None:
    """لشاشة الوسيط: ما يكفي للحكم — ولا شيءَ قبل أن تُحسم أوّلُ ليلة."""
    x = report(rows)
    if not x["all"]["n"]:
        return None
    return {"sent": x["sent"], "filled": x["filled"], "refused": x["refused"] + x["unknown"], "unfilled": x["price"], "settled": x["all"]["n"], "theory": x["all"]["theory"], "actual": x["all"]["actual"],
            "dev": {k: x["dev"][k] for k in ("min", "p25", "p50", "p75", "max")} if x["dev"] else None}
