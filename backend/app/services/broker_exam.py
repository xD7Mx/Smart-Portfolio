"""‏D1158 — كشفُ امتحان ليلة القوّة: الربحُ النظريّ في مقابل الفعليّ، وتوزيعُ انحراف التنفيذ لا متوسّطُه وحده.

المالك 2026-12-24: «لا تكتفِ بقياس متوسط فرق السعر… سجل أيضاً الأوامر المرفوضة وغير المنفذة، ولا تستبعدها من التقييم… قدم مقارنة بين الربح النظري والربح الفعلي، مع توزيع انحراف التنفيذ».

- النظريّ: كلُّ أمرٍ أُرسل كأنّه نُفّذ بالسعر المحسوب وعمولتِه المفروضة — وهو ما يقيسه الاختبارُ على التاريخ. والفعليّ: ما نُفّذ وحده بثمنه وعمولته.
- والفرقُ بينهما ثلاثةٌ تجمع إليه تماماً: السعرُ، والعمولةُ، وما لم يُنفَّذ (ربحُه النظريُّ الفائتُ أو خسارتُه المتجنَّبة).
- وما أوقفه المالكُ بنفسه ليس من الامتحان. وما لا سعرَ له أو لا وقتَ يُعدّ «غيرَ متوفّر» ولا يُقدَّر.
- ‏D1159 (المالك: «افصل نتائج كل ليلة عن الأخرى، ولا تصف 30 عملية بأنها 30 عينة مستقلة»): أوامرُ الليلة الواحدة على حدودٍ متجاورةٍ وتُحسم بإغلاقٍ واحد، فالعيّنةُ المستقلّةُ هي الليلة (‏by · nightly).
- والعقدان سعرٌ صافٍ واحد في كلّ موضع: المحسوبُ والحدُّ والمنفَّذُ والعرضُ والطلب. والعرضُ والطلبُ يدخلان الحسابَ متى كانا لحظيَّين عند الإرسال وحده (‏live)، والمتأخّرُ يُعرض باسمه ولا يُقاس به.

حسابٌ بلا شبكةٍ ولا كتابة — يقرؤه العرضُ والكاشف."""
from __future__ import annotations

from datetime import datetime

from app.services import saqr_spread as SS

FIELDS = (("est", "السعر المحسوب"), ("live", "العرض والطلب اللحظيان عند الإرسال"), ("cap", "السعر المحدد"), ("px", "السعر المنفّذ"), ("filled_at", "وقت التنفيذ"), ("fee", "العمولة"),
          ("official", "سعر التسوية"), ("pl", "النتيجة الصافية"))
NEAR_S = 5                                      # أبعدُ ما بين القراءة والإرسال لتُسمّى «لحظتَه»، بالثواني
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
    return None if due is None else round(due - 100 * est(r) - _std(r), 2)


def _std(r: dict) -> float:
    """العمولةُ المفروضةُ في الاختبار: لأمر العقدين، وللعقد المفرد عمولتُه المحفوظةُ معه (‏D1227)."""
    return r.get("std", SS.FEE)


def live(r: dict) -> dict | None:
    """العرضُ والطلبُ الصافيان عند الإرسال إن كانا لحظيَّين وقُرئا في ثوانيه (‏NEAR_S) — وقراءةُ ما قبل ‏D1159 (‏ask · bid في الصفّ نفسِه) متأخّرةٌ كلُّها فلا تُقبل هنا."""
    q = r.get("quote") or {}
    try:
        return q if q.get("live") and abs((datetime.fromisoformat(q["at"]) - datetime.fromisoformat(r["sent_at"])).total_seconds()) <= NEAR_S else None
    except (KeyError, TypeError, ValueError):
        return None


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
    seen = [(r, q) for r in got if (q := live(r))]
    of = lambda xs: spread_of([100 * (r["px"] - est(r)) for r in xs])      # noqa: E731
    paid = lambda xs: [r["fee"] for r in xs if r.get("fee") is not None and not r.get("fee_est")]      # noqa: E731
    count = lambda xs, m: sum(1 for r in xs if r["state"] == "missed" and r.get("miss", "price") == m)      # noqa: E731

    def night(day: str) -> dict:
        mine, had = [r for r in use if r["date"] == day], [r for r in got if r["date"] == day]
        return {"date": day, "sent": len(mine), "took": sum(1 for r in mine if r["state"] in ("held", "done", "lost")), "price": count(mine, "price"), "refused": count(mine, "refused"), "unknown": count(mine, "unknown"),
                "strong": mine[0].get("strong"), "dev": of(had), "fee": round(sum(paid(had)), 2), **side([r for r in pair if r["date"] == day])}
    by = [night(day) for day in sorted({r["date"] for r in use})]
    over = [b for b in by if b["n"]]
    price = -round(sum(100 * (r["px"] - est(r)) for r in full), 2)
    fee = -round(sum(r["fee"] - _std(r) for r in full), 2)
    return {"sent": len(use), "filled": len([r for r in use if r["state"] in ("held", "done", "lost")]), "price": count(use, "price"), "refused": count(use, "refused"), "unknown": count(use, "unknown"),
            "lost": sum(1 for r in use if r["state"] == "lost"), "halted": len(rows) - len(use), "tries": sum(len(r.get("log") or []) for r in use), "nights": len(by),
            "all": side(pair), "strong": side([r for r in pair if r.get("strong")]), "dark": len(dark),
            "gap": {"price": price, "fee": fee, "unfilled": -round(sum(th[id(r)] for r in miss), 2)},
            "dev": of(got), "mid": spread_of([100 * (r["px"] - (q["ask"] + q["bid"]) / 2) for r, q in seen]), "wide": spread_of([100 * (q["ask"] - q["bid"]) for _, q in seen]),
            "fees": spread_of(paid(got)), "fee": round(sum(paid(got)), 2), "live": sum(1 for r in use if live(r)), "late": sum(1 for r in use if not live(r) and (r.get("quote") or r.get("after") or r.get("ask") is not None)), "secs": spread_of([s for r in got if (s := _secs(r)) is not None]),
            "over": sum(1 for r in got if r["px"] > est(r) + 1e-9), "rule": sum(1 for r in got if r.get("rule") is not None and r["px"] <= r["rule"] + 1e-9),
            "by": by, "nightly": {"n": len(over), "won": sum(1 for b in over if b["actual"] > 0), "actual": spread_of([b["actual"] for b in over]), "dev": spread_of([b["dev"]["mean"] for b in by if b["dev"]])},
            "gaps": {name: n for k, name in FIELDS if (n := sum(1 for r in use if _lacks(r, k)))}}


def _lacks(r: dict, k: str) -> bool:
    """أينقص الأمرَ حقلٌ كان يجب أن يُعرف؟ فما لم يُنفَّذ لا ثمنَ له ولا عمولة، وما لم تُحسم جلستُه لا تسويةَ له بعد."""
    if k == "est":
        return False
    if k == "live":
        return live(r) is None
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
    return {"sent": x["sent"], "filled": x["filled"], "refused": x["refused"] + x["unknown"], "unfilled": x["price"], "settled": x["all"]["n"], "theory": x["all"]["theory"], "actual": x["all"]["actual"], "fee": x["fee"], "live": x["live"], "late": x["late"],
            "dev": {k: x["dev"][k] for k in ("mean", "p50", "p90")} if x["dev"] else None,
            "by": [{**{k: b[k] for k in ("date", "sent", "theory", "actual")}, "filled": b["took"], "done": bool(b["n"]), "dev": b["dev"]["mean"] if b["dev"] else None} for b in reversed(x["by"])]}
