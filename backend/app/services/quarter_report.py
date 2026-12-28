"""تقريرُ الربع لكلّ شركة (D528) — على نمط تقارير بيوت الخبرة، من «تداول» وحدها.

الترويسة: التوصية · آخرُ سعر · السعرُ المستهدف 12 شهراً · التغيّر · عائدُ التوزيع ·
إجماليُّ العائد المتوقّع. والتوصيةُ بحدود السوق المعروفة: فوق +15٪ شراء، ودون −15٪
بيع، وما بينهما حياد.

الجدول: الربعُ الحاليّ · المقابلُ من العام الماضي · التغيّرُ السنويّ · الربعُ السابق ·
التغيّرُ الربعيّ · توقّعاتُنا. وبنودُ الميزانية تُقرأ من عمود الملفّ الأوّل وحدَه
(الثاني فيه نهايةُ السنة لا الربعُ المقابل).

توقّعاتُنا للربع: البنودُ الدوريّة = الربعُ المقابلُ × نموُّ آخر أربعة أرباعٍ على
الأربعة قبلها؛ وبنودُ الميزانية = الربعُ السابقُ × نموُّه على ما قبله.
"""
from __future__ import annotations

from datetime import date, timedelta

BUY, SELL = 15.0, -15.0

BANK = [("bank_nfi", "صافي دخل التمويل والاستثمار", "flow"),
        ("bank_op_income", "الدخل التشغيلي الإجمالي", "flow"),
        ("net_income_parent", "صافي الدخل", "flow"),
        ("bank_loans", "المحفظة الإقراضية", "stock"),
        ("bank_deposits", "الودائع", "stock")]
GENERAL = [("revenue", "الإيرادات", "flow"),
           ("ebit", "الربح التشغيلي", "flow"),
           ("net_income_parent", "صافي الدخل", "flow"),
           ("eps", "ربحية السهم", "flow")]


def _insights(sym: str) -> list[str]:
    """‏D557: ما قرأه القارئُ البصريُّ من ملفّات الشركة."""
    out: list[str] = []
    try:
        from app.services.file_reader import knowledge
        out += knowledge(sym, 7)
    except Exception:                                             # noqa: BLE001
        pass
    return out


def _d(p) -> date | None:
    try:
        return date.fromisoformat(str(p.get("as_of"))[:10])
    except (TypeError, ValueError):
        return None


def _val(p: dict | None, key: str, kind: str):
    if not p:
        return None
    if kind == "stock" and p.get("col") not in (None, 0):
        return None
    v = p.get(key)
    if v is None and key == "net_income_parent":
        v = p.get("net_income")
    if key == "eps" and isinstance(v, (int, float)) and abs(v) > 1000:
        return None                              # D543: ربحيةُ سهمٍ بالملايين وسمٌ خاطئٌ من الملفّ (صافي الدخل)
    return v if isinstance(v, (int, float)) else None


def _chg(a, b):
    return round((a / b - 1) * 100, 1) if isinstance(a, (int, float)) and isinstance(b, (int, float)) and b else None


def _near(qs: list[dict], target: date, tol: int = 20) -> dict | None:
    best = min(qs, key=lambda p: abs((_d(p) - target).days), default=None) if qs else None
    return best if best and abs((_d(best) - target).days) <= tol else None


def periods(rows: list[dict]) -> list[str]:
    """الفتراتُ التي لها تقرير: عمودُ ملفٍّ أوّلُ بأرقامٍ — الأحدثُ أوّلاً."""
    out = [str(p.get("as_of"))[:10] for p in rows or []
           if _d(p) and p.get("col") in (None, 0)
           and any(isinstance(p.get(k), (int, float)) for k in ("revenue", "net_income", "bank_nfi"))]
    return sorted(set(out), reverse=True)


def annual_table(annual: list[dict], bank: bool, as_of: str | None = None) -> dict:
    """التقريرُ السنويّ: السنةُ مقابلَ سابقتها، وتوقّعُنا من نموّ السنة السابقة."""
    ys = sorted([p for p in annual or [] if _d(p)], key=_d)
    if as_of:
        ys = [p for p in ys if str(p.get("as_of"))[:10] <= as_of]
    if not ys:
        return {}
    cur = ys[-1]
    t = _d(cur)
    y1 = _near(ys, t - timedelta(days=365), 40)
    y2 = _near(ys, t - timedelta(days=730), 40)
    rows = []
    for key, label, kind in (BANK if bank else GENERAL):
        v0 = _val(cur, key, kind)
        if v0 is None:
            continue
        b1, b2 = _val(y1, key, kind), _val(y2, key, kind)
        exp = b1 * b1 / b2 if b1 is not None and b2 else None
        rows.append({"key": key, "label": label, "cur": v0, "yoy_base": b1, "yoy": _chg(v0, b1),
                     "prev": None, "qoq": None, "expected": round(exp, 2) if exp is not None else None})
    return {"as_of": cur.get("as_of"), "prior_year": (y1 or {}).get("as_of"), "prev_quarter": None,
            "annual": True, "rows": rows}


def table(quarterly: list[dict], bank: bool, as_of: str | None = None, annual: list[dict] | None = None) -> dict:
    """جدولُ الربع — دالّةٌ نقيّةٌ يقيسها الحارس.
    ‏D547: توقّعُ بنود التدفّق من نموذج الأبحاث المدرَّب على تاريخ الشركة (بما قبل الربع
    وحده) متى كفى تاريخُها — وإلا فالمعادلةُ السابقة."""
    from app.services import research_model as _R
    qs = sorted([p for p in quarterly or [] if _d(p)], key=_d)
    if as_of:
        qs = [p for p in qs if str(p.get("as_of"))[:10] <= as_of]
    if not qs:
        return {}
    cur = qs[-1]
    t = _d(cur)
    back = lambda n: _near(qs, t - timedelta(days=round(91.3 * n)))
    q = {n: back(n) for n in range(1, 9)}
    rows = []
    for key, label, kind in (BANK if bank else GENERAL):
        v0 = _val(cur, key, kind)
        if v0 is None:
            continue
        y, p1 = _val(q[4], key, kind), _val(q[1], key, kind)
        exp = None
        if kind == "flow" and annual is not None and key != "eps":
            exp = _R.expected_at(quarterly, annual, key, str(cur.get("as_of"))[:10])
        if exp is not None:
            pass
        elif kind == "flow":
            last4 = [_val(q[n], key, kind) for n in range(1, 5)]
            prev4 = [_val(q[n], key, kind) for n in range(5, 9)]
            if y is not None and None not in last4 and None not in prev4 and sum(prev4):
                exp = y * sum(last4) / sum(prev4)
            elif y is not None and p1 is not None and _val(q[5], key, kind):
                exp = y * p1 / _val(q[5], key, kind)
        else:
            p2 = _val(q[2], key, kind)
            if p1 is not None and p2:
                exp = p1 * p1 / p2
            elif p1 is not None and y:
                # ‏D542: الربعُ الرابعُ لا يُخزَّن ربعاً (يأتي في السنويّ) — فيُمدّ نموُّ
                # الأرباع الثلاثة الأخيرة بمتوسّطه الربعيّ.
                exp = p1 * (p1 / y) ** (1 / 3)
        rows.append({"key": key, "label": label, "cur": v0, "yoy_base": y, "yoy": _chg(v0, y),
                     "prev": p1, "qoq": _chg(v0, p1), "expected": round(exp, 2) if exp is not None else None})
    return {"as_of": cur.get("as_of"), "prior_year": (q[4] or {}).get("as_of"),
            "prev_quarter": (q[1] or {}).get("as_of"), "rows": rows}


def recommendation(total) -> str | None:
    if not isinstance(total, (int, float)):
        return None
    return "شراء" if total > BUY else "بيع" if total < SELL else "حياد"


def _ret(points, days: int):
    pts = [p for p in points or [] if isinstance(p, dict) and p.get("close") and p.get("date")]
    if len(pts) < 2:
        return None
    end = date.fromisoformat(str(pts[-1]["date"])[:10])
    target = end - timedelta(days=days)
    first = next((p for p in pts if date.fromisoformat(str(p["date"])[:10]) >= target), None)
    if not first or (date.fromisoformat(str(first["date"])[:10]) - target).days > 20:
        return None
    return round((pts[-1]["close"] / first["close"] - 1) * 100, 1)


def _hit_of(track) -> int | None:
    """‏D700: نسبةُ الإصابة المقيسة من نصّ السجلّ («… في 66٪ من 268 حالةً منذ 2023»)."""
    import re
    m = re.search(r"في (\d+)٪", str(track or ""))
    return int(m.group(1)) if m else None


def candles_for(points, as_of: str | None, kind: str, latest: bool) -> dict | None:
    """‏D698 (بأمر المالك): «أضف للتقرير رسمَ شموعٍ للفترة كما تفعل تقاريرُ البنوك» — شموعٌ أسبوعيةٌ لاثني عشر شهراً تنتهي بآخر
    الفترة (وباليوم في أحدث تقرير)، وحدّا الفترة نفسِها ليُظلَّل نطاقُها. من التاريخ الذي يجلبه التقريرُ لأدائه — لا نداءَ زائد.
    ولا شموعَ مختلَقة: ما لم يغطّه التاريخُ لا يُرسم، وأقلُّ من عشر شموعٍ لا يُعدّ رسماً."""
    pts = [p for p in points or [] if isinstance(p, dict) and p.get("date") and p.get("close")]
    try:
        end_period = date.fromisoformat(str(as_of)[:10])
    except (TypeError, ValueError):
        return None
    if not pts:
        return None
    start_period = (end_period - timedelta(days=365) if kind == "annual" else end_period - timedelta(days=91))
    last = date.fromisoformat(str(pts[-1]["date"])[:10])
    end = last if latest else min(last, end_period + timedelta(days=6))
    begin = end - timedelta(days=365)
    win = [p for p in pts if begin <= date.fromisoformat(str(p["date"])[:10]) <= end]
    if len(win) < 10:
        return None
    return {"interval": "أسبوعي",
            "points": [{"d": str(p["date"])[:10], "o": p.get("open") or p["close"], "h": p.get("high") or p["close"],
                        "l": p.get("low") or p["close"], "c": p["close"]} for p in win],
            "from": start_period.isoformat(), "to": end_period.isoformat()}


def catalog(symbol: str) -> dict:
    from app.services import tadawul_xbrl
    sym = str(symbol).replace(".SR", "").strip()
    return {"quarters": periods(tadawul_xbrl.for_symbol(sym, "quarterly")),
            "years": periods(tadawul_xbrl.for_symbol(sym, "annual"))}


async def build(symbol: str, as_of: str | None = None, kind: str = "quarter") -> dict:
    from app.services import fair_value_models, tadawul_xbrl
    from app.services.dividend_yield import resolve as _dy
    from app.services.market_data import market_service
    from app.services.market_screener import get_cached_screener
    from app.services.tadawul_market import row_for

    sym = str(symbol).replace(".SR", "").strip()
    arch = tadawul_xbrl._arch_of(sym)
    if kind == "annual":
        tbl = annual_table(tadawul_xbrl.for_symbol(sym, "annual"), arch == "bank", as_of)
    else:
        tbl = table(tadawul_xbrl.for_symbol(sym, "quarterly"), arch == "bank", as_of,
                    tadawul_xbrl.for_symbol(sym, "annual"))
    cat = catalog(sym)
    newest = (cat["years"] if kind == "annual" else cat["quarters"])[:1]
    latest = not as_of or (newest and as_of >= newest[0])
    snap = row_for(sym)
    price = snap.get("price")
    fvm = await fair_value_models.for_symbol(sym) or {}
    srow = next((r for r in get_cached_screener() or [] if str(r.get("symbol")) == sym), {})
    # ‏D655: السعرُ العادل وهدفُه من المُنتِج الواحد (صفحةُ السهم): رقمُ اليوم بقواعد الحجب والوسم — لا حسابُ النماذج الخام
    an: dict = {}
    if latest:
        try:
            from app.services.statement_freshness import analyze_company
            an = await analyze_company(f"{sym}.SR", srow.get("name")) or {}
        except Exception:                                         # noqa: BLE001
            an = {}
    from app.services.fair_value_view import target_from
    fair = an.get("fair_value") if isinstance(an.get("fair_value"), (int, float)) and an["fair_value"] > 0 else None
    target = target_from(fair, fvm)
    fv_note = (an.get("fair_value_unavailable_reason") if fair is None
               else an.get("fair_value_calibration_note") if an.get("fair_value_calibrated") is False else None)
    change = _chg(target, price)
    dy = None
    try:
        dy = _dy(sym, price)[0]
    except Exception:                                             # noqa: BLE001
        dy = None
    total = round(change + (dy or 0), 1) if change is not None else None
    from app.services.tasi_stars import _cap
    mcap = _cap(sym, snap)                       # D542: السعر × الأسهم حين تغيب القيمةُ السوقيةُ خارجَ الجلسة
    perf = {}
    try:
        s_h = await market_service.get_history(f"{sym}.SR", "2y")
        if not s_h:                              # D542: الحصّةُ نفدت — النداءُ المباشرُ الذي يقرأ به الفرز
            s_h = await market_service._yahoo()._fetch_chart_points(f"{sym}.SR", "2y", "1d")
        t_h = await market_service.get_history("^TASI.SR", "2y")
        for k, days in (("6m", 182), ("1y", 365), ("2y", 730)):
            perf[k] = {"stock": _ret(s_h, days), "tasi": _ret(t_h, days)}
    except Exception:                                             # noqa: BLE001
        perf = {}
        s_h = []
    candles = candles_for(s_h, tbl.get("as_of"), kind, bool(latest))
    # ══ توصيةُ التقرير قرارُ التطبيق الواحد (D548) ══ — لا قاعدةٌ ثانية (±15٪) بجواره.
    decision = (an.get("decision") or {}).get("label") if isinstance(an.get("decision"), dict) else None
    return {
        "symbol": sym, "name": srow.get("name") or snap.get("name"), "bank": arch == "bank",
        "latest": bool(latest), "kind": kind,
        "header": None if not latest else {"recommendation": decision or recommendation(total), "price": price, "target_12m": target,
                   "change": change, "dividend_yield": dy, "total_return": total,
                   # ‏D655: الرقمُ نفسُه الذي في صفحة السهم والفرز، بثقته وسبب حجبه أو وسمه
                   "fair_value": fair, "fair_value_conf": an.get("fair_value_conf") if fair else None,
                   "fair_value_track": an.get("fair_value_track") if fair else None,
                   "fair_value_hit": _hit_of(an.get("fair_value_track")) if fair else None, "fair_value_note": fv_note},
        "table": tbl,
        "market": {"high_52w": srow.get("high_52w"), "low_52w": srow.get("low_52w"),
                   "market_cap": mcap, "shares": round(mcap / price) if mcap and price else None},
        "performance": perf,
        "candles": candles,                       # ‏D698: شموعُ السعر للفترة كتقارير البنوك
        "research": _research(sym, price) if latest else None,
        "insights": _insights(sym),
    }


def _research(sym: str, price) -> dict | None:
    try:
        from app.services.research_model import note
        return note(sym, price)
    except Exception:                                             # noqa: BLE001
        return None
