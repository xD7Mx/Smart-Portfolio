"""‏D935 — صقرٌ سعوديٌّ لكلّ حساب: «عقلٌ واحد ومحافظُ كثيرة».

المالك 2026-12-05: «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط؛ أنا لي الأمريكيّ والسعوديّ كلاهما، أمّا البقيّة فقط السعوديّ» ثمّ «ما رأيك أن
تكون الحساباتُ كلُّها مستفيدةً من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء بدل أن يكون الكلُّ منفرداً؟».

فصقرُ المالك السعوديّ يقرّر مرّةً واحدة (مسحٌ ومراجعةٌ وبوّابات)، ولكلّ عضوٍ شغّل صقرَه دفترٌ ورقيٌّ في مجلّده — لا مسحَ له ولا ذكاء:
  · كلُّ شراءٍ آليٍّ في دفتر المالك يُنسخ إلى كلّ دفترٍ مفعَّل **بالنسبة نفسها من الثروة**، بالسعر نفسِه واللحظةِ نفسِها، وبعمولة السوق؛
    وما لا يتّسع له نقدُ العضو أو يقلّ عن سهمٍ واحد لا يُشترى ويُذكر سببُه في سجلّه
  · وكلُّ بيعٍ آليٍّ يبيع المركزَ المنسوخَ منه كلَّه بسعر المالك وسببِه
  · وفي آخر كلّ دورةٍ تُنسخ علاماتُ الأسعار (العرض والطلب والقمّة والوقف) من مراكز المالك إلى نُسخها، فتُقرأ ثروةُ العضو بلا طلبِ سعرٍ واحد
  · وصفقاتُ المالك اليدويّة له وحده — لا تُنسخ
والدفترُ في ‏/app/data/users/u<رقمه>/saqr_sa.json — لا يمسّ دفترَ المالك ولا قاعدتَه ولا قاعدةَ العضو.
"""
from __future__ import annotations

import math
import os

from loguru import logger

from app.services import saqr_trader as SQ

FILE = "saqr_sa.json"


def _root() -> str:
    return "/app/data" if os.path.isdir("/app/data") else os.environ.get("SP_DATA_DIR") or os.getcwd()


def path(uid: int) -> str:
    return os.path.join(_root(), "users", f"u{int(uid)}", FILE)


def load(uid: int) -> dict | None:
    """دفترُ العضو — أو ‏None إن لم يشغّل صقرَه قطّ."""
    from app.core.state_file import load_json
    p = path(uid)
    if not os.path.exists(p):
        return None
    st = load_json(p)
    if not st:
        return None
    base = SQ.fresh(st.get("capital"), st.get("on", True), "sa")
    return {**base, **st, "market": "sa", "ccy": "SAR", "uid": int(uid)}


def save(uid: int, st: dict) -> None:
    from app.core.state_file import save_json
    os.makedirs(os.path.dirname(path(uid)), exist_ok=True)
    save_json(path(uid), {k: v for k, v in st.items() if k != "uid"})


def members() -> list[int]:
    """أرقامُ الأعضاء الذين لهم دفترٌ — من مجلّداتهم، لا من القاعدة."""
    d = os.path.join(_root(), "users")
    out = []
    try:
        for name in os.listdir(d):
            if name.startswith("u") and name[1:].isdigit() and os.path.exists(os.path.join(d, name, FILE)):
                out.append(int(name[1:]))
    except OSError:
        return []
    return sorted(out)


def start(uid: int, capital: float | None = None) -> dict:
    """يشغّل صقرَ العضو بدفترٍ جديد (أو يعيد تشغيلَ دفتره القائم كما هو)."""
    st = load(uid)
    if st is None:
        st = SQ.fresh(capital, True, "sa")
        SQ.log(st, "start", f"تم تفعيل التداول الآلي برأس مال تجريبي قدره {st['capital']:,.0f} ريال، وتُنفَّذ صفقات النظام بالنسبة ذاتها من رأس المال.")
    else:
        st["on"] = True
    save(uid, st)
    return st


def stop(uid: int) -> dict | None:
    st = load(uid)
    if st is None:
        return None
    st["on"] = False
    SQ.log(st, "stop", "تم إيقاف التداول الآلي؛ لن تُفتح صفقات جديدة، وتُدار المراكز القائمة حتى إغلاقها.")
    save(uid, st)
    return st


def set_capital(uid: int, amount: float) -> dict:
    """رأسُ مالٍ جديد = دفترٌ جديد (والقديمُ يُحفظ جانباً) — كضبط ميزانية صقر المالك."""
    amount = float(amount)
    if not (100 <= amount <= 10_000_000):
        raise ValueError("رأسُ المال بين 100 و10,000,000 ريال.")
    old = load(uid)
    if old is not None and (old.get("positions") or old.get("closed")):
        from app.core.state_file import save_json
        save_json(path(uid).replace(".json", f"-{SQ._iso()[:19].replace(':', '')}.json"), {k: v for k, v in old.items() if k != "uid"})
    st = SQ.fresh(amount, True, "sa")
    SQ.log(st, "start", f"بدء محفظة تجريبية جديدة برأس مال قدره {amount:,.0f} ريال.")
    save(uid, st)
    return st


def _qty(frac: float, eq: float, cash: float, px: float) -> int:
    if px <= 0 or frac <= 0:
        return 0
    q = math.floor(frac * eq / px)
    while q > 0 and q * px + SQ.fee_of("sa", "stock", q, px) > cash:
        q -= 1
    return max(0, q)


def on_buy(owner_st: dict, pos: dict) -> int:
    """شراءٌ آليٌّ في دفتر المالك ⇒ نسخُه إلى كلّ دفترٍ مفعَّل بالنسبة نفسها من الثروة. يعيد عددَ النسخ."""
    if not pos.get("auto"):
        return 0
    eq0 = SQ.equity(owner_st) + float(pos.get("cost") or 0)        # ثروةُ المالك قبل الشراء (النقدُ نقص بالكلفة والمركزُ دخل بعلامته)
    eq0 = max(eq0 - SQ.mark_of(pos), 1.0)
    frac = float(pos.get("cost") or 0) / eq0
    n = 0
    for uid in members():
        try:
            st = load(uid)
            if not st or not st.get("on"):
                continue
            if any(p.get("mirror_of") == pos["id"] for p in st["positions"]):
                continue
            px = float(pos["entry_px"])
            q = _qty(frac, SQ.equity(st), st["cash"], px)
            if q < 1:
                SQ.log(st, "skip", f"لم تُنفَّذ صفقة شراء {SQ._title(pos)} بسعر {px:.2f}: الحصة المخصّصة ({frac * 100:.0f}٪ من رأس المال) لا تكفي لسهم واحد.", pos["symbol"])
                save(uid, st)
                continue
            k = {f: pos.get(f) for f in ("contract", "symbol", "name", "type", "strike", "expiry", "t", "stop", "take_x", "trail", "exit_dte",
                                         "target", "target_label", "vp")}
            k.update(ask=px, bid=pos.get("bid") or px, price=pos.get("S0"))
            mine = SQ.buy(st, k, q, list(pos.get("why") or []), src="saqr", px=px, kind="stock")
            mine["mirror_of"] = pos["id"]
            st["day"] = {**(st.get("day") or {}), "new": int((st.get("day") or {}).get("new") or 0) + 1}
            SQ.log(st, "buy", f"شراء {q} سهم من {SQ._title(mine)} بسعر {px:.2f} (الكلفة مع العمولة {mine['cost']:,.2f} ريال) — "
                              f"وفق صفقة النظام الآليّة، بنسبة {frac * 100:.0f}٪ من رأس المال.", mine["symbol"])
            SQ._point(st)
            save(uid, st)
            n += 1
        except Exception as e:                                    # noqa: BLE001 — دفترُ عضوٍ لا يُسقط دورةَ المالك
            logger.warning("نسخُ صقر للحساب {}: {}", uid, type(e).__name__)
    return n


def on_sell(closed: dict) -> int:
    """بيعٌ آليٌّ في دفتر المالك ⇒ بيعُ نسخه كلِّها بسعره وسببه. يعيد عددَ ما بيع."""
    if not closed.get("auto"):
        return 0
    n = 0
    for uid in members():
        try:
            st = load(uid)
            if not st:
                continue
            mine = [p for p in st["positions"] if p.get("mirror_of") == closed["id"]]
            for p in mine:
                c = SQ.sell(st, p["id"], float(closed["exit_px"]), closed.get("reason") or "exit", closed.get("note") or "")
                if c:
                    SQ.log(st, "sell", f"بيع {c['qty']:g} سهم من {SQ._title(c)} بسعر {c['exit_px']:.2f} وفق صفقة النظام الآليّة — {c.get('reason_ar') or ''} · "
                                       f"النتيجة {c['pl']:+,.2f} ريال ({c['pl_pct']:+.1f}٪) بعد العمولات.", c["symbol"])
                    n += 1
            if mine:
                SQ._point(st)
                save(uid, st)
        except Exception as e:                                    # noqa: BLE001
            logger.warning("نسخُ بيع صقر للحساب {}: {}", uid, type(e).__name__)
    return n


def sync(owner_st: dict) -> int:
    """آخرُ الدورة: علاماتُ الأسعار من مراكز المالك إلى نسخها، ونقطةُ ثروةٍ لكلّ دفتر — بلا طلب سعر.
    ونسخةٌ لم يبقَ أصلُها في دفتر المالك (أغلقه المالكُ بيده أو بدأ دفتراً جديداً) تُغلق بسعر إغلاقه إن عُرف، وإلا بآخر سعرٍ معروف."""
    marks = {p["id"]: p for p in owner_st.get("positions") or []}
    shut = {c["id"]: c for c in owner_st.get("closed") or [] if c.get("id")}
    n = 0
    for uid in members():
        try:
            st = load(uid)
            if not st or not st.get("positions"):
                continue
            for p in list(st["positions"]):
                src = p.get("mirror_of")
                if not src or src in marks:
                    continue
                c0 = shut.get(src)
                px = float((c0 or {}).get("exit_px") or p.get("bid") or p.get("entry_px"))
                c = SQ.sell(st, p["id"], px, (c0 or {}).get("reason") or "manual", "أُغلق أصلُه في دفتر صقر")
                if c:
                    SQ.log(st, "sell", f"بيع {c['qty']:g} سهم من {SQ._title(c)} بسعر {px:.2f} — أُغلق المركز المقابل في النظام · "
                                       f"النتيجة {c['pl']:+,.2f} ريال.", c["symbol"])
            for p in st["positions"]:
                o = marks.get(p.get("mirror_of"))
                if o:
                    for f in ("bid", "ask", "peak", "marked", "stop"):
                        if o.get(f) is not None:
                            p[f] = o[f]
            SQ._point(st)
            save(uid, st)
            n += 1
        except Exception as e:                                    # noqa: BLE001
            logger.warning("علاماتُ صقر للحساب {}: {}", uid, type(e).__name__)
    return n


def view(uid: int) -> dict:
    """ما يراه العضو: دفترُه وحده — رأسُ المال والنقدُ والثروةُ والمراكزُ والمغلَقُ والسجلّ. لا شيءَ من دفتر المالك."""
    st = load(uid)
    if st is None:
        return {"started": False, "ccy": "SAR", "start_hint": SQ.MARKETS["sa"]["start"]}
    eq = SQ.equity(st)
    closed = st.get("closed") or []
    wins = [c for c in closed if (c.get("pl") or 0) > 0]
    return {"started": True, "on": bool(st.get("on")), "ccy": "SAR", "capital": st["capital"], "cash": st["cash"], "equity": eq,
            "pl": round(eq - st["capital"], 2), "pl_pct": round((eq - st["capital"]) / st["capital"] * 100, 2) if st["capital"] else None,
            "positions": [{k: p.get(k) for k in ("id", "symbol", "name", "qty", "entry_px", "cost", "bid", "stop", "target", "opened", "why")}
                          | {"mark": SQ.mark_of(p)} for p in st["positions"]],
            "closed": [{k: c.get(k) for k in ("symbol", "name", "qty", "entry_px", "exit_px", "pl", "pl_pct", "opened", "closed", "reason_ar")}
                       for c in closed[:50]],
            "trades": len(closed), "win_rate": round(len(wins) / len(closed) * 100) if closed else None,
            "equity_curve": (st.get("equity") or [])[-300:], "log": (st.get("log") or [])[:60], "started_at": st.get("started")}
