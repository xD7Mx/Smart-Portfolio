"""‏D1071 · ‏D1072 — صقرُ الأمريكيّ يتداول في حساب المالك التجريبيّ في IBKR: حصّتُه وحصصُ المختبر.

المالك 2026-12-16: «الغرضُ من الحساب التجريبيّ القدرةُ على إنجاح نسبة الصفقات والتغلّب على المنافس» ثمّ «نعم، أضف حصصَ المختبر وابدأ البناء».
وخطّتُه في ‏docs/IBKR_LIVE_PLAN.md (المرحلة ١). ما يجري هنا:

- **حصّةُ صقر (‏main):** كلُّ شراءٍ لمسار التدفّق في محفظة صقر يُرسَل أمراً محدَّداً إلى IBKR بالكميّة نفسِها، ومتى نُفّذ أُودِع عند IBKR أمرا
  الخروج بإلغاءٍ متبادل (الهدفُ ×4، والبيعُ عند 15:45 من يوم الانتهاء) — فيخرج المركزُ ولو انقطع صقر. ومحفظةُ صقر تبقى سجلَّه المقيس كما هي،
  وما نفّذته IBKR يُسجَّل بجانبه (السعرُ والعمولةُ وما لم يُنفَّذ) فيُقاس الفرق.
- **حصصُ المختبر:** كلٌّ منها 800$ تشتري عقدَ الإشارة نفسَه بكميّة حصّة صقر نفسِها (‏D1086)، وتخرج بقاعدةٍ مرشّحةٍ لم يحسمها الاختبار — وتُحسب من تنفيذات
  IBKR وحدها. ولا يُعتمد منها شيءٌ في صقر إلا بما يتفوّق به وبمعاييرنا.
- **الإيقاف:** إعدادُ ‏broker (مفعّلٌ افتراضاً متى رُبط الحساب) يوقف الإرسالَ كلَّه، وخطآن في يومٍ يوقفانه آلياً حتى يُراجَع؛ وما عند IBKR من
  أوامر خروجٍ مودَعةٍ يبقى ليُخرج ما فُتح.
- لا يكسر دورةَ صقر شيءٌ هنا: كلُّ خطأٍ يُسجَّل ويُقال، ولا يُرفع.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from app.services import broker_ibkr as BK

# ‏D1086: كانت 250$ فحدُّ صفقتها ربعُها (62.5$) لا يتّسع لعقد الإشارة المعتاد (0.98 = 98$) — فلم تشترِ حصّتا المختبر شيئاً يومَ أوّل صفقةٍ
# لصقر عبر الوسيط (2026-12-17)، وتجربةُ تأمين الربح (‏H004 · ‏H005) — أقربُ ما عندنا لأيّامٍ خضراءَ أكثر — نائمة. فرأسُ مالها رأسُ مال
# مسار التدفّق بقوّته (800$ — ‏D1079) وتشتري الكميّةَ نفسَها التي اشترتها حصّةُ صقر، فالفرقُ بينها قاعدةُ الخروج وحدها
CAP_LAB = 800.0
UNFILLED_MIN = 10                      # دقائقُ انتظار التنفيذ قبل إلغاء الشراء
MAX_ERR_DAY = 2
# المختبر: (الاسم، العتبة، نسبةُ الوقف المتحرّك من القمّة أو None، الوقفُ الثابتُ بعد العتبة من سعر الدخول أو None)
# — فرضيّتاه H004 · H005 في ‏docs/saqr_hypotheses.json (الساعيُّ يرجّحهما والخمسُ دقائق تنفيهما؛ والوقفُ عند الدخول رُفض: H008)
LABS = {
    "lab-trail": ("وقفٌ متحرّك 65٪ من القمّة بعد ×1.5", 1.5, 0.65, None),
    "lab-tight": ("وقفٌ متحرّك 85٪ من القمّة بعد ×1.3", 1.3, 0.85, None),
}
TERMINAL = ("closed", "unfilled", "error", "skipped")


def ref(sleeve: str, pid: str, kind: str) -> str:
    return f"saqr:{sleeve}:{re.sub(r'[^A-Za-z0-9_-]', '', pid)[:40]}:{kind}"


def tick(px: float) -> float:
    """سعرٌ على درجة العقد: 0.01 دون 3$ و0.05 فوقها — وما لا يوافقها ترفضه IBKR."""
    return round(round(px / 0.05) * 0.05, 2) if px >= 3 else round(px, 2)


def gat_of(expiry: str) -> str:
    return str(expiry).replace("-", "")[:8] + " 15:45:00 US/Eastern"


def contract_of(p: dict) -> dict:
    return {"sym": p["symbol"], "expiry": str(p["expiry"]).replace("-", ""), "strike": float(p["strike"]),
            "right": "P" if p.get("type") == "put" else "C"}


def _fills(snap: dict) -> dict:
    """لكلّ علامةٍ: الكميّةُ المنفّذة ومتوسّطُ سعرها ومجموعُ عمولتها."""
    out: dict = {}
    for f in snap.get("fills") or []:
        r = f.get("ref")
        if not r or not str(r).startswith("saqr:"):
            continue
        q, px, fee = float(f.get("qty") or 0), float(f.get("px") or 0), float(f.get("fee") or 0)
        o = out.setdefault(r, {"qty": 0.0, "val": 0.0, "fee": 0.0})
        o["qty"] += q
        o["val"] += q * px
        o["fee"] += fee
    for o in out.values():
        o["px"] = round(o["val"] / o["qty"], 4) if o["qty"] else None
    return out


def meta(st: dict) -> dict:
    m = st.setdefault("bk_meta", {})
    m.setdefault("errors", {})
    return m


def enabled(st: dict) -> bool:
    from app.services.saqr_trader import cfg
    return st.get("market", "us") == "us" and BK.configured() and cfg(st).get("broker", True) is not False and not meta(st).get("paused")


def _err(st: dict, row: dict, text: str, now: datetime) -> None:
    from app.services.saqr_trader import log
    b = row["bk"]
    b.update(state="error", err=text)
    m = meta(st)
    day = now.date().isoformat()
    m["errors"][day] = m["errors"].get(day, 0) + 1
    log(st, "error", f"IBKR: {text}", row.get("symbol"))
    if m["errors"][day] >= MAX_ERR_DAY:
        m.update(paused=True, why=f"خطآن في يومٍ واحد — أُوقف إرسالُ الأوامر حتى يُراجَع (آخرُهما: {text})", at=now.isoformat())
        log(st, "alert", "IBKR: أُوقف إرسالُ أوامر صقر آلياً بعد خطأين في يوم — أوامرُ الخروج المودَعةُ عند IBKR باقية.")


def mark_new(p: dict) -> None:
    """يُنادى بعد شراء مسار التدفّق في محفظة صقر — والإرسالُ في ‏sync."""
    p["bk"] = {"sleeve": "main", "state": "new"}


def lab_rows(st: dict, p: dict) -> None:
    """حصصُ المختبر تشتري عقدَ الإشارة نفسِه بقواعد الحجم نفسِها — كلٌّ من نقدها."""
    from app.services.saqr_trader import fwd_day_cap
    labs = st.setdefault("lab", {})
    today = str(p.get("opened") or "")[:10]
    for name in LABS:
        L = labs.setdefault(name, {"capital": CAP_LAB, "cash": CAP_LAB, "rows": []})
        if not L["rows"] and L.get("capital") != CAP_LAB:          # ‏D1086: حصّةٌ لم تشترِ بعدُ تبدأ برأس مالها الجديد
            L["capital"] = L["cash"] = CAP_LAB
        eq = L["capital"] + sum(r.get("pl") or 0 for r in L["rows"] if r["bk"].get("state") == "closed")
        n_today = sum(1 for r in L["rows"] if str(r.get("opened") or "")[:10] == today)
        if n_today >= fwd_day_cap(eq):
            continue
        ask = float(p["entry_px"])
        qty = max(0, min(int(p.get("qty") or 0), int(L["cash"] // (ask * 100 + 0.65))))   # ‏D1086: كميّةُ حصّة صقر نفسُها
        if qty < 1:
            continue
        L["rows"].append({"id": p["id"], "contract": p["contract"], "symbol": p["symbol"], "type": p["type"], "strike": p["strike"],
                          "expiry": p["expiry"], "t": p.get("t"), "qty": qty, "ask": ask, "take_x": p.get("take_x") or 4.0,
                          "opened": p.get("opened"), "bk": {"sleeve": name, "state": "new"}})


async def _bid(row: dict, st: dict) -> float | None:
    """سعرُ الطلب الآن: من مركز صقر للعقد نفسِه إن وُجد، وإلا من السلسلة."""
    m = next((x for x in st.get("positions") or [] if x.get("contract") == row["contract"]), None)
    if m and m.get("bid"):
        return float(m["bid"])
    try:
        from app.services.options_chain import chain
        ch = await chain(row["symbol"], row.get("t")) if row.get("t") else None
        r = next((x for x in ((ch or {}).get("puts" if row.get("type") == "put" else "calls") or []) if x.get("contract") == row["contract"]), None)
        return float(r["bid"]) if r and r.get("bid") else None
    except Exception:                                             # noqa: BLE001
        return None


async def _step(st: dict, row: dict, F: dict, now: datetime, lab: tuple | None) -> None:
    """خطوةٌ واحدةٌ لمركزٍ في IBKR: إرسالٌ ⇐ تنفيذٌ ⇐ أمرا الخروج ⇐ الخروج."""
    from app.services.saqr_trader import log
    b, pid, sleeve = row["bk"], row["id"], row["bk"]["sleeve"]
    c = contract_of(row)
    r_in, r_tp, r_tx, r_out, oca = (ref(sleeve, pid, k) for k in ("in", "tp", "tx", "out", "x"))
    st_ = b.get("state")
    if st_ == "new":
        if not enabled(st):
            b.update(state="skipped", why="الإرسالُ موقوف")
            return
        try:
            age = (now - datetime.fromisoformat(str(row.get("opened")))).total_seconds()
        except ValueError:
            age = 0
        if age > 5 * 60:                                          # البوّابةُ كانت منقطعة — سعرُ الإشارة قديم، فلا لحاق
            b.update(state="skipped", why="فات وقتُه — لم يُرسَل خلال خمس دقائق من الإشارة")
            return
        lmt = tick(float(row.get("entry_px") or row.get("ask")))
        res, err = await BK.place({**c, "ref": r_in, "side": "BUY", "qty": int(row["qty"]), "kind": "LMT", "lmt": lmt})
        if res is None:
            _err(st, row, f"تعذّر إرسالُ الشراء ({err})", now)
            return
        b.update(state="sent", sent=now.isoformat(), lmt=lmt, ref=r_in)
        log(st, "info", f"IBKR ({_sl(sleeve)}): أُرسل شراء {row['qty']} × {row['symbol']} {row['strike']:g} بسعرٍ محدَّد {lmt:.2f}.", row["symbol"])
        return
    if st_ == "sent":
        f = F.get(r_in)
        if f and f["qty"] >= int(row["qty"]):
            b.update(state="open", fill_px=f["px"], fill_qty=int(f["qty"]), fee_in=round(f["fee"], 2), filled=now.isoformat())
            want = float(row.get("entry_px") or row.get("ask") or 0)
            vs = f" (في محفظة صقر {want:.2f})" if sleeve == "main" and want else ""
            log(st, "info", f"IBKR ({_sl(sleeve)}): نُفّذ الشراء {int(f['qty'])} × {row['symbol']} بسعر {f['px']:.2f}{vs}.", row["symbol"])
        elif (now - datetime.fromisoformat(b["sent"])).total_seconds() >= UNFILLED_MIN * 60:
            await BK.cancel(r_in)
            got = int(f["qty"]) if f else 0
            if got:
                b.update(state="open", fill_px=f["px"], fill_qty=got, fee_in=round(f["fee"], 2), filled=now.isoformat(), partial=True)
            else:
                b.update(state="unfilled", why=f"لم يُنفَّذ خلال {UNFILLED_MIN} دقائق — أُلغي")
                log(st, "info", f"IBKR ({_sl(sleeve)}): لم يُنفَّذ شراءُ {row['symbol']} {row['strike']:g} خلال {UNFILLED_MIN} دقائق — أُلغي.", row["symbol"])
        return
    if st_ == "open":
        q, fp = int(b["fill_qty"]), float(b["fill_px"])
        tp = tick(min(fp * float(row.get("take_x") or 4.0), 100.0))
        t1, e1 = await BK.place({**c, "ref": r_tp, "side": "SELL", "qty": q, "kind": "LMT", "lmt": tp, "oca": oca, "tif": "GTC"})
        t2, e2 = await BK.place({**c, "ref": r_tx, "side": "SELL", "qty": q, "kind": "MKT", "gat": gat_of(row["expiry"]), "oca": oca, "tif": "GTC"})
        if t1 is None or t2 is None:
            _err(st, row, f"تعذّر إيداعُ أمرَي الخروج ({e1 or e2}) — المركزُ عند IBKR بلا خروجٍ مودَع، فأغلقه يدويّاً إن لزم", now)
            b["state"] = "open-noexit"
            return
        b.update(state="exits", tp=tp, peak=fp)
        return
    if st_ in ("exits", "closing", "open-noexit"):
        for r_ in (r_tp, r_tx, r_out):
            f = F.get(r_)
            if f and f["qty"] >= int(b["fill_qty"]):
                px = float(f["px"])
                pl = round((px - float(b["fill_px"])) * 100 * int(b["fill_qty"]) - float(b.get("fee_in") or 0) - f["fee"], 2)
                b.update(state="closed", exit_px=px, exit_ref=r_.rsplit(":", 1)[-1], fee_out=round(f["fee"], 2), pl=pl, closed=now.isoformat())
                row["pl"] = pl
                log(st, "sell" if pl < 0 else "buy", f"IBKR ({_sl(sleeve)}): خرج {row['symbol']} {row['strike']:g} بسعر {px:.2f} — {pl:+.2f}$.", row["symbol"])
                return
        # ‏D1088 (المالك 2026-12-17: «الانتظارُ لن يغيّر شيئاً طالما القاعدةُ لم تنجح» — وأُغلق المركزُ في محفظة صقر): إغلاقُ المالك في
        # صقر يُغلق نسختَه عند IBKR — يُلغى أمرا الخروج المودَعان ويُباع بسعرٍ محدَّدٍ عند سعر إغلاقه؛ وخروجُ صقر بقاعدته تتولّاه الأوامرُ المودَعة
        if sleeve == "main" and row.get("reason") == "manual" and st_ in ("exits", "open-noexit"):
            # بسعر الطلب الآن لا بسعر الإغلاق في صقر — قد يمضي على الإغلاق وقتٌ (نشرٌ أو انقطاع) فيبقى أمرٌ قديمُ السعر بلا تنفيذ
            bid = await _bid(row, st)
            await BK.cancel(r_tp)
            await BK.cancel(r_tx)
            px = tick(max(float(bid if bid else (row.get("exit_px") or 0)) - 0.01, 0.01))
            res, err = await BK.place({**c, "ref": r_out, "side": "SELL", "qty": int(b["fill_qty"]), "kind": "LMT", "lmt": px})
            if res is None:
                _err(st, row, f"تعذّر بيعُ ما أغلقه المالك ({err}) — أغلقه من IBKR", now)
                b["state"] = "open-noexit"
                return
            b.update(state="closing", trig=px)
            log(st, "info", f"IBKR ({_sl(sleeve)}): أغلق المالكُ {row['symbol']} {row['strike']:g} في صقر — أُلغي أمرا الخروج وأُرسل البيعُ بـ{px:.2f}.", row["symbol"])
            return
        if lab and st_ == "exits":
            await _lab_rule(st, row, now, lab, c, r_tp, r_tx, r_out)


async def _lab_rule(st: dict, row: dict, now: datetime, lab: tuple, c: dict, r_tp: str, r_tx: str, r_out: str) -> None:
    """قاعدةُ حصّة المختبر فوق الهدف والبيع عند 15:45: وقفٌ متحرّكٌ أو ثابتٌ بعد العتبة — يُلغى أمرا الخروج ويُباع بسعر الطلب."""
    _, arm, trail, stop = lab
    b = row["bk"]
    bid = await _bid(row, st)
    if not bid:
        return
    fp = float(b["fill_px"])
    b["peak"] = max(float(b.get("peak") or fp), bid)
    if b["peak"] < fp * arm:
        return
    lvl = b["peak"] * trail if trail else fp * stop
    if bid > lvl:
        return
    await BK.cancel(r_tp)
    await BK.cancel(r_tx)
    res, err = await BK.place({**c, "ref": r_out, "side": "SELL", "qty": int(b["fill_qty"]), "kind": "LMT", "lmt": tick(max(bid - 0.01, 0.01))})
    if res is None:
        _err(st, row, f"تعذّر بيعُ المختبر بقاعدته ({err})", now)
        b["state"] = "open-noexit"
        return
    b.update(state="closing", trig=round(bid, 4))


def _sl(s: str) -> str:
    return "حصّة صقر" if s == "main" else f"المختبر · {LABS.get(s, (s,))[0]}"


async def sync(st: dict, now: datetime) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: حصّةُ صقر وحصصُ المختبر خطوةً خطوة — بلقطةٍ واحدةٍ من الوسيط."""
    if st.get("market", "us") != "us" or not BK.configured():
        return
    m = meta(st)
    rows = [(p, None) for p in (st.get("positions") or []) + (st.get("closed") or [])[:60]
            if p.get("bk") and p["bk"].get("state") not in TERMINAL]
    for name, L in (st.get("lab") or {}).items():
        rows += [(r, LABS.get(name)) for r in L.get("rows") or [] if r["bk"].get("state") not in TERMINAL]
    if not rows:
        return
    try:
        snap, err = await BK.snapshot()
    except Exception as e:                                        # noqa: BLE001
        snap, err = None, f"تعذّرت قراءةُ IBKR ({type(e).__name__})"
    if snap is None:
        m.update(last_err=err, last_at=now.isoformat())
        return
    F = _fills(snap)
    for row, lab in rows:
        try:
            await _step(st, row, F, now, lab)
        except Exception as e:                                    # noqa: BLE001
            _err(st, row, f"خطوةٌ تعذّرت ({type(e).__name__})", now)
    for name, L in (st.get("lab") or {}).items():
        L["cash"] = round(L["capital"] + sum(r.get("pl") or 0 for r in L["rows"] if r["bk"].get("state") == "closed")
                          - sum(float(r["bk"].get("fill_px") or 0) * 100 * int(r["bk"].get("fill_qty") or 0) + float(r["bk"].get("fee_in") or 0)
                                for r in L["rows"] if r["bk"].get("state") in ("open", "exits", "closing", "open-noexit")), 2)
    m.update(last_err=None, last_at=now.isoformat())


def summary(st: dict) -> dict:
    """لتبويب «الوسيط»: الحصصُ بنتائجها من تنفيذات IBKR — حصّةُ صقر بجانب محفظته، وحصصُ المختبر بقاعدتها."""
    def agg(items: list[dict]) -> dict:
        done = [r for r in items if r["bk"].get("state") == "closed"]
        return {"sent": sum(1 for r in items if r["bk"].get("state") not in ("new", "skipped")), "filled": sum(1 for r in items if r["bk"].get("fill_px")),
                "unfilled": sum(1 for r in items if r["bk"].get("state") == "unfilled"), "closed": len(done),
                "wins": sum(1 for r in done if (r["bk"].get("pl") or 0) > 0), "pl": round(sum(r["bk"].get("pl") or 0 for r in done), 2),
                "open": sum(1 for r in items if r["bk"].get("state") in ("open", "exits", "closing", "open-noexit")),
                "slip": [round(float(r["bk"]["fill_px"]) - float(r.get("entry_px") or 0), 4) for r in items if r["bk"].get("fill_px") and r.get("entry_px")][:30]}
    main = [p for p in (st.get("positions") or []) + (st.get("closed") or []) if (p.get("bk") or {}).get("sleeve") == "main"]
    labs = {k: {"label": LABS[k][0], "capital": L.get("capital"), **agg(L.get("rows") or [])} for k, L in (st.get("lab") or {}).items() if k in LABS}
    m = meta(st)
    return {"on": enabled(st), "paused": bool(m.get("paused")), "why": m.get("why"), "last_err": m.get("last_err"),
            "main": agg(main), "labs": labs}
