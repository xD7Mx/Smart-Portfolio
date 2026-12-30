"""‏D1071 · ‏D1072 — صقرُ الأمريكيّ يتداول في حساب المالك التجريبيّ في IBKR: حصّتُه وحصصُ المختبر.

المالك 2026-12-16: «الغرضُ من الحساب التجريبيّ القدرةُ على إنجاح نسبة الصفقات والتغلّب على المنافس» ثمّ «نعم، أضف حصصَ المختبر وابدأ البناء».
وخطّتُه في ‏docs/IBKR_LIVE_PLAN.md (المرحلة ١). ما يجري هنا:

- **حصّةُ صقر (‏main):** كلُّ شراءٍ لمسار التدفّق في محفظة صقر يُرسَل أمراً محدَّداً إلى IBKR بالكميّة نفسِها، ومتى نُفّذ أُودِع عند IBKR أمرا
  الخروج بإلغاءٍ متبادل (الهدفُ ×4، والبيعُ عند 15:45 من يوم الانتهاء) — فيخرج المركزُ ولو انقطع صقر. ومحفظةُ صقر تبقى سجلَّه المقيس كما هي،
  وما نفّذته IBKR يُسجَّل بجانبه (السعرُ والعمولةُ وما لم يُنفَّذ) فيُقاس الفرق.
- **حصصُ المختبر:** كلٌّ منها 800$ تشتري عقدَ الإشارة نفسَه بكميّة حصّة صقر نفسِها (‏D1086)، وتخرج بقاعدةٍ مرشّحةٍ لم يحسمها الاختبار — وتُحسب من تنفيذات
  IBKR وحدها. ولا يُعتمد منها شيءٌ في صقر إلا بما يتفوّق به وبمعاييرنا.
- **أسهمُ مسار الارتداد (‏D1098):** المحفظةُ هنا هي الحساب — أمرٌ محدَّدٌ في مزاد الإغلاق (‏auction)، ثمّ يُسجَّل في صقر ما نفّذته IBKR وحده: عددُه وسعرُه
  وعمولتُه (‏auction_fill). وما أغلقه المالكُ في صقر أو بلغ أمرَه يُباع بأمرٍ محدَّدٍ يُعاد حتى يُنفَّذ ثمّ يُصحَّح صفُّه بسعر التنفيذ (‏_leave)، وما بِيع في
  IBKR خارج صقر يُسجَّل فيه (‏_outside).
- **الإيقاف:** إعدادُ ‏broker (مفعّلٌ افتراضاً متى رُبط الحساب) يوقف الإرسالَ كلَّه، وخطآن في يومٍ يوقفانه آلياً حتى يُراجَع؛ وما عند IBKR من
  أوامر خروجٍ مودَعةٍ يبقى ليُخرج ما فُتح.
- لا يكسر دورةَ صقر شيءٌ هنا: كلُّ خطأٍ يُسجَّل ويُقال، ولا يُرفع.
"""
from __future__ import annotations

import asyncio
import re
import time
from asyncio import get_running_loop
from contextlib import suppress
from datetime import datetime, timedelta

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
LIFT = 0.005                           # ‏D1098: حدُّ بيع ما أغلقه المالك دون الطلب بنصفٍ بالمئة — يُنفَّذ بسعر السوق فوراً ولا يلاحق سعراً هوى
AGAIN_S = 4 * 60                       # وما لم يُنفَّذ في دورته يُلغى ويُعاد بسعر الدورة التالية
LOOK_S = 2.5                           # مهلةُ التنفيذ قبل اللقطة الثانية
FEE_S, LATE_S = 4 * 60, 25 * 60        # بعد الإغلاق: مهلةُ وصول العمولة، ومهلةُ أمرِ مزادٍ ما زال معلّقاً عند IBKR


def ref(sleeve: str, pid: str, kind: str) -> str:
    return f"saqr:{sleeve}:{re.sub(r'[^A-Za-z0-9_-]', '', pid)[:40]}:{kind}"


def tick(px: float) -> float:
    """سعرٌ على درجة العقد: 0.01 دون 3$ و0.05 فوقها — وما لا يوافقها ترفضه IBKR."""
    return round(round(px / 0.05) * 0.05, 2) if px >= 3 else round(px, 2)


def gat_of(expiry: str, hm: str = "15:45") -> str:
    return str(expiry).replace("-", "")[:8] + f" {hm}:00 US/Eastern"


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


# ══ ‏D1107: دفترٌ وحساب — لا يخرج أمرٌ من دفترٍ إلى حسابٍ ليس حسابَه ══
# (المالك 2026-12-22: «حافظ عليه من النزيف لأنّ المال حقيقيّ… وبإمكانك عملُ التجارب على محفظة صقر العادية»). كان الدفترُ لا يعرف حسابَه: بين فتح أوامر الأساسيّ
# وبدء محفظته كان دفترُ التجريبيّ بمبلغه يقود المالَ الحقيقيّ. فالختمُ في الدفتر، ويُقابَل بالحساب المربوط قبل كلّ شراءٍ وبيعٍ وإلغاءٍ وقراءةِ تنفيذ

OTHER = {"paper": "الحساب الأساسي مربوط، ومحفظة صقر ما زالت للحساب التجريبي: لا شراء ولا بيع حتى تبدأ محفظة الحساب الأساسي بمبلغه من «الإعدادات».",
         "live": "هذه محفظة الحساب الأساسي، وهو غير مربوط الآن: لا شراء ولا بيع حتى يُعاد ربطه."}


def acct_of(st: dict) -> str:
    """ختمُ الدفتر: ‏live الحسابُ الأساسيّ · paper التجريبيّ (وما كُتب قبل الختم) · sim محاكاةٌ بلا وسيط: محفظةُ التجارب والسعوديّ."""
    if st.get("market", "us") != "us":
        return "sim"
    return "live" if st.get("acct") == "live" else "paper"


def mismatch(st: dict) -> str | None:
    """سببُ منع كلّ أمرٍ وكلّ قراءةٍ من الحساب متى لم يكن المربوطُ حسابَ هذا الدفتر — أو None. ودفترُ الأساسيّ بلا ربطٍ ممنوعٌ أيضاً: لا يصير محاكاة."""
    a = acct_of(st)
    return None if a == "sim" or (a == "live") == BK.live() else OTHER[a]


def enabled(st: dict) -> bool:
    """هل تُرسَل صفقاتُ العقود وحصصُ المختبر — وفي الحساب الأساسيّ لا يُرسَل إلا مسارُ الارتداد (‏D1101)."""
    from app.services.saqr_trader import cfg
    return acct_of(st) == "paper" and BK.configured() and not BK.live() and cfg(st).get("broker", True) is not False and not meta(st).get("paused") and not held(st)


def _err(st: dict, row: dict, text: str, now: datetime) -> None:
    row["bk"].update(state="error", err=text)
    _fault(st, row, text, now)


_SAY: set = set()                      # إشعاراتٌ في الطريق — مرجعُها هنا حتى تصل


def _shout(text: str) -> None:
    """‏D1112: خطأُ تنفيذٍ في الحساب الأساسيّ يصل المالكَ في الحال — كان يُكتب في سجلّ صقر وحده، وقد يبقى مركزٌ لم يُبع ولا يدري. ولا تنتظره الدورة."""
    from app.services.advisor_memory import notify
    said = re.sub(r"[\u064B-\u0652\u0640]", "", text).rstrip(". ")
    with suppress(RuntimeError):                                  # لا حلقةَ تعمل
        t = get_running_loop().create_task(notify("حساب IBKR الأساسي", [f"{said}.", "أوقف صقر الشراء حتى تراجعه، والبيع باقٍ. التفاصيل في «حساب الوسيط»."]))
        _SAY.add(t)
        t.add_done_callback(_SAY.discard)


def _fault(st: dict, row: dict, text: str, now: datetime) -> None:
    """خطأٌ يُقال ويُعدّ — وخطآن في يومٍ (وفي الحساب الأساسيّ خطأٌ واحد — ‏D1101) يوقفان إرسالَ الشراء حتى يُراجَع (والبيعُ لما اشتُري يبقى)."""
    from app.services.saqr_trader import log
    m = meta(st)
    day = now.date().isoformat()
    m["errors"][day] = m["errors"].get(day, 0) + 1
    log(st, "error", f"IBKR: {text}", row.get("symbol"))
    if BK.live():
        _shout(text)
    if m["errors"][day] >= (1 if BK.live() else MAX_ERR_DAY):
        n = "خطأُ تنفيذٍ في الحساب الأساسيّ" if BK.live() else "خطآن في يومٍ واحد"
        m.update(paused=True, why=f"{n} — أُوقف إرسالُ الأوامر حتى يُراجَع ({'' if BK.live() else 'آخرُهما: '}{text})", at=now.isoformat())
        log(st, "alert", f"IBKR: أُوقفت مشترياتُ صقر آلياً بعد {'خطأ تنفيذٍ في الحساب الأساسيّ' if BK.live() else 'خطأين في يوم'} — والبيعُ لما اشتُري باقٍ.")


def mark_new(p: dict) -> None:
    """يُنادى بعد شراء مسار التدفّق في محفظة صقر — والإرسالُ في ‏sync."""
    p["bk"] = {"sleeve": "main", "state": "new"}


def lab_rows(st: dict, p: dict) -> None:
    """حصصُ المختبر تشتري عقدَ الإشارة نفسِه بقواعد الحجم نفسِها — كلٌّ من نقدها. ولا مختبرَ على الحساب الأساسيّ (‏D1101)."""
    if BK.live() or acct_of(st) != "paper":
        return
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
    if st_ == "sent":
        r_in = b.get("ref") or r_in                               # ‏D1249: وما أُعيد إرسالُه بسعرٍ قبله الوسيط فبعلامته الجديدة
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
        elif (now - datetime.fromisoformat(b["sent"])).total_seconds() >= (wait := row.get("wait_min") or UNFILLED_MIN) * 60:   # ‏D1218: وأمرُ آخر الجلسة يُحسم قبل إغلاقها
            await BK.cancel(r_in)
            got = int(f["qty"]) if f else 0
            if got:
                b.update(state="open", fill_px=f["px"], fill_qty=got, fee_in=round(f["fee"], 2), filled=now.isoformat(), partial=True)
            else:
                b.update(state="unfilled", why=f"لم يُنفَّذ خلال {wait} دقائق — أُلغي")
                log(st, "info", f"IBKR ({_sl(sleeve)}): لم يُنفَّذ شراءُ {row['symbol']} {row['strike']:g} خلال {UNFILLED_MIN} دقائق — أُلغي.", row["symbol"])
        return
    if st_ == "open":
        q, fp = int(b["fill_qty"]), float(b["fill_px"])
        tp = None if row.get("take_x") == 0 else tick(min(fp * float(row.get("take_x") or 4.0), 100.0))   # ‏D1160: 0 ⇐ بلا هدف، يبقى إلى وقت بيعه
        t1, e1 = await BK.place({**c, "ref": r_tp, "side": "SELL", "qty": q, "kind": "LMT", "lmt": tp, "oca": oca, "tif": "GTC"}) if tp else ({}, None)
        t2, e2 = ({}, None) if b.get("shut") else await BK.place({**c, "ref": r_tx, "side": "SELL", "qty": q, "kind": "MKT", "gat": gat_of(row.get("leave") or row["expiry"], row.get("gat") or "15:45"), "oca": oca, "tif": "GTC"})   # ‏D1218: ‏leave آخرُ جلسةٍ له إن سبقت انتهاءَه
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
                if sleeve != "main":                               # ‏D1098: ربحُ الحصّة من IBKR لصفّ المختبر وحده — وصفُّ صقر يبقى بربحه هو
                    row["pl"] = pl
                log(st, "sell" if pl < 0 else "buy", f"IBKR ({_sl(sleeve)}): خرج {row['symbol']} {row['strike']:g} بسعر {px:.2f} — {pl:+.2f}$.", row["symbol"])
                return
        # ‏D1088 (المالك 2026-12-17: «الانتظارُ لن يغيّر شيئاً طالما القاعدةُ لم تنجح» — وأُغلق المركزُ في محفظة صقر): إغلاقُ المالك في
        # صقر يُغلق نسختَه عند IBKR — يُلغى أمرا الخروج المودَعان ويُباع بسعرٍ محدَّدٍ عند سعر إغلاقه؛ وخروجُ صقر بقاعدته تتولّاه الأوامرُ المودَعة
        # ‏D1098: وكذلك ما بِيع بأوامره (سعرُ إغلاقه أو وقفُه أو جنيُه) — لا أمرَ مودَعاً لها عند IBKR
        if sleeve == "main" and row.get("reason") in ("manual", "lmt", "tp", "sl", "trail") and st_ in ("exits", "open-noexit"):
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
    return {"main": "حصّة صقر", "hunt": "الصيد", "flow": "التدفق المؤكد", "cvd": "CVD D7M", "firm": "عقد شركة", "firm50": "عقد شركة بهدف 50%", "one": "امتحان العقد المفرد", "day": "المضاربة اليومية"}.get(s) or f"المختبر · {LABS.get(s, (s,))[0]}"


# ══ ‏D1098: أسهمُ مسار الارتداد — أمرُ المزاد وما نُفّذ منه، وبيعُ ما أغلقه المالك ══

def held(st: dict) -> bool:
    """‏D1122: فكّ المالكُ ربطَ الحساب ليدخله بنفسه."""
    return bool(meta(st).get("held"))


def channel(st: dict, side: str, pos: dict | None = None) -> str:
    """أين يُنفَّذ أمرُ المزاد: ‏broker حسابُ IBKR · ledger محفظةُ صقر وحدها (لا وسيطَ مربوطاً، أو مركزٌ اشتُري بلا وسيط) · off أوقفه المالك · paused أوقفه خطآن (والبيعُ لا يوقفه خطأ)
    · readonly الحسابُ الأساسيُّ مربوطٌ للقراءة (‏D1101) · other المربوطُ ليس حسابَ هذا الدفتر، فلا شراءَ ولا بيع (‏D1107). ومحفظةُ التجارب ledger دائماً."""
    from app.services.saqr_trader import cfg
    if acct_of(st) == "sim":
        return "ledger"
    if mismatch(st):
        return "other"
    if (not BK.configured()) if pos is None else (not pos.get("bk")):
        return "ledger"
    if held(st):
        return "held"
    if BK.live_readonly():
        return "readonly"
    if cfg(st).get("broker", True) is False:
        return "off"
    return "paused" if side == "BUY" and meta(st).get("paused") else "broker"


def fault(st: dict, sym: str, text: str, now: datetime) -> None:
    _fault(st, {"symbol": sym}, text, now)


def _age(iso: str, now: datetime) -> float:
    return (now - datetime.fromisoformat(iso)).total_seconds()


def _held(snap: dict, sym: str) -> int:
    return int(sum(float(x.get("qty") or 0) for x in snap.get("positions") or [] if x.get("sec") == "STK" and x.get("sym") == sym))


async def spendable(st: dict) -> float | None:
    """ما يُشترى به الآن: نقدُ المحفظة — وفي الحساب الأساسيّ لا يتجاوز النقدَ المسوّى فيه بالدولار كما تقوله IBKR (‏D1101)؛ وNone ما لم يصل."""
    if mismatch(st):
        return None
    if acct_of(st) != "live":
        return st["cash"]
    snap = (await BK.snapshot())[0] or {}
    s = snap.get("summary") or {}
    got = [s.get("SettledCash"), s.get("TotalCashValue")]
    return None if snap.get("ccy") != "USD" or any(x is None for x in got) else max(0.0, min(st["cash"], *(float(x) - pledged(st) for x in got)))


def _wide(x: dict) -> float:
    """عرضُ ما اشتراه الوسيطُ من العقدين معاً (نقاط) — وصفرٌ لغيرهما."""
    return float((x.get("sides") or [{}])[0].get("w") or 0) if x.get("rng") and x.get("bk") else 0.0


def pledged(st: dict) -> float:
    """‏D1139: ما في نقد الحساب وليس لصقر أن يشتري به: العقدان معاً يُدخلان ما حُصِّل ويحجزان عرضَهما كلَّه حتى يُحسما — والدفترُ يكتبهما كلفةً تُدفع. فالفرقُ عرضُهما ما داما
    قائمين، وما خُسر منه حتى تُخصم الخسارةُ بعد مقاصّة الليل."""
    rows = [(p, 0.0) for p in st.get("positions") or []] + [(c, float(c["bk"].get("exit_px") or 0)) for c in (st.get("closed") or [])[:20] if c.get("bk") and not c["bk"].get("in")]
    return round(sum(100 * float(x["qty"]) * (_wide(x) - got) for x, got in rows if _wide(x)), 2)


async def funded(st: dict, now: datetime) -> None:
    """‏D1101 (المالك: «أسحب منه مبالغَ الربح بشكلٍ طبيعيٍّ كأيّ حسابٍ أموّله وأصرف منه»): نقدُ صقر في الأساسيّ هو نقدُ الحساب — فما تغيّر فيه بلا صفقةٍ من صقر
    إيداعٌ أو سحبٌ يُسجَّل تمويلاً لا ربحاً ولا خسارة، بعد نظرتين بينهما أربعُ دقائق، ولا يُقرأ ولصقر أمرٌ لم يُسجَّل، ولا وأسهمُ مركزٍ خرجت من الحساب
    ولم يُسجَّل بيعُها بعد (‏D1112: كان بيعُ المالك بيده يُكتب إيداعاً ثمّ سحباً بمبلغه)."""
    from app.services import saqr_trader as T
    if acct_of(st) != "live" or mismatch(st) or BK.live_readonly():
        return
    m = meta(st)
    busy = st.get("dip_q") or st.get("rng_q") or any((p.get("bk") or {}).get("gone") for p in st.get("positions") or []) or any(c.get("bk") and c["bk"].get("state") not in TERMINAL for c in (st.get("closed") or [])[:60] + (st.get("bk_left") or []))
    snap = None if busy else (await BK.snapshot())[0]
    if snap:
        await strangers(st, snap, now)
    cash = ((snap or {}).get("summary") or {}).get("TotalCashValue")
    if cash is None or snap.get("ccy") != "USD" or snap.get("orders"):
        m.pop("fund", None)
        return
    diff = round(float(cash) - st["cash"] - sum(100 * float(p["qty"]) * _wide(p) for p in st.get("positions") or [] if _wide(p)), 2)   # ‏D1139: ‏pledged
    if due := owed(st, diff, now):                                # ‏D1133: ثمنُ عقدٍ رابحٍ لم يدخل الحسابَ بعد — ليس سحباً
        m.pop("fund", None)
        if due == "late":
            T.log(st, "alert", "الوسيط: لم يصل ثمنُ العقد اليوميّ الرابح إلى الحساب بعد — يُنتظر وصولُه، ولا يُحسب سحباً." if diff < 0 else
                  "الوسيط: لم تُخصم خسارةُ العقدين من الحساب بعد — يُنتظر خصمُها، ولا تُحسب إيداعاً.")
        return
    if abs(diff) < 1.0:                                           # سنتاتُ الرسوم والتوزيعات تتجمّع حتى تبلغ دولاراً
        m.pop("fund", None)
        return
    seen = m.get("fund") or {}
    if abs(float(seen.get("diff") or 0) - diff) > 0.01:
        m["fund"] = {"diff": diff, "at": now.isoformat()}
        return
    if _age(seen["at"], now) < AGAIN_S:
        return
    m.pop("fund")
    if 0 < -diff <= charges(st, now):                             # ‏D1133: عمولةُ أمرٍ من صقر أُلغي أو لم تُبلَّغ كاملةً — كلفةٌ تُنقص الأداء، لا سحبٌ يُنقص رأس المال
        m["sent"] = m["sent"][max(1, round(-diff / _order_fee())):]
        st["cash"] = round(st["cash"] + diff, 2)
        T.log(st, "info", f"الوسيط: خُصمت {-diff:,.2f}$ عمولةً لأوامر صقر — سُجّلت كلفةً لا سحباً، والنقدُ الآن {st['cash']:,.2f}$.")
        return
    T.fund(st, diff)
    T.log(st, "manual", f"IBKR: {'زاد' if diff > 0 else 'نقص'} نقدُ الحساب {abs(diff):,.2f}$ بلا صفقةٍ من صقر ({'إيداعٌ أو توزيع' if diff > 0 else 'سحبٌ أو رسوم'}) — سُجّل تمويلاً لا "
                        f"{'ربحاً' if diff > 0 else 'خسارة'}، والنقدُ الآن {st['cash']:,.2f}$.")


OWED_DAYS = 5
CHARGE_S = 3 * 24 * 60 * 60


def _order_fee() -> float:
    from app.services.saqr_range import MAIN_FEE
    return MAIN_FEE


def sent(st: dict, now: datetime, n: int = 1) -> None:
    """‏D1133: أمرٌ خرج إلى الحساب الأساسيّ — ولأمره عمولةٌ نُفّذ أو أُلغي (المالك 2026-12-23: «عمولة أمر التنفيذ أو الإلغاء 2.29 لكل أمر»).
    ‏D1139: وللأمر بعقديه اثنتان على الأكثر."""
    if acct_of(st) == "live":
        m = meta(st)
        m["sent"] = ([x for x in m.get("sent") or [] if _age(x, now) < CHARGE_S] + [now.isoformat()] * n)[-10:]


def charges(st: dict, now: datetime) -> float:
    """أكثرُ ما تُنقصه من نقد الحساب عمولاتُ أوامره الأخيرة (ونصفُ دولارٍ لاختلافها) — وصفرٌ متى لم يخرج منه أمرٌ في ثلاثة أيّام."""
    n = sum(_age(x, now) < CHARGE_S for x in meta(st).get("sent") or [])
    return round(n * _order_fee() + 0.5, 2) if n else 0.0


def owed(st: dict, diff: float, now: datetime) -> str | None:
    """‏D1133: عقدٌ يوميٌّ حُسم رابحاً يُكتب ثمنُه في الدفتر عند الإغلاق، ويدخل حسابَ الوسيط بعد مقاصّة الليل. فما بينهما لا يُقرأ فرقُ النقد: ‏wait حتى تُفتح الجلسةُ
    التالية، وبعدها ما دام الناقصُ هو الثمنَ نفسَه (‏late مرّةً واحدةً ليُقال) — وبعد خمسة أيّامٍ أو وصولِه يعود الفرقُ إلى قاعدته."""
    from app.services.saqr_trader import us_clock
    def due(c: dict) -> float:                                    # ‏D1139: والعقدان معاً حُصِّل ثمنُهما يومَ الشراء — فلا يبقى إلا أن تُخصم خسارتُهما
        return round(100 * (float(c["bk"].get("exit_px") or 0) - _wide(c)) * float(c["qty"]), 2)
    rows = [c for c in (st.get("closed") or [])[:20] if c.get("rng") and c.get("bk") and not c["bk"].get("in") and due(c)]
    if not rows:
        return None
    clock, last = us_clock(now), max(datetime.fromisoformat(c["bk"]["closed"]) for c in rows)
    if not clock or not clock[0] > last or now < clock[0]:
        return "wait"
    short = diff + sum(due(c) for c in rows)
    if -1.0 - charges(st, now) < short < 1.0 and now < last + timedelta(days=OWED_DAYS):
        told = all(c["bk"].get("late") for c in rows)
        for c in rows:
            c["bk"]["late"] = True
        return "wait" if told else "late"
    for c in rows:                                                # وصل — أو صار الفرقُ شيئاً آخر
        c["bk"]["in"] = True
    return None


async def strangers(st: dict, snap: dict, now: datetime) -> None:
    """‏D1112: أسهمٌ من صندوقَي المسار في الأساسيّ لا يعرفها دفترُ صقر (اشتراها المالك، أو نُفّذ شيءٌ لم يُسجَّل): لا يبيعها صقرُ ولا يحسبها —
    فإشعارٌ واحدٌ للمالك كلّما تغيّر عددُها، بعد نظرتين بينهما أربعُ دقائق. ولا يوقف ذلك شيئاً."""
    from app.services import saqr_trader as T
    from app.services.saqr_rebound import PAIRS
    m, more = meta(st), {}
    for _, sym in PAIRS:
        n = _held(snap, sym) - sum(int(p["qty"]) for p in st.get("positions") or [] if p.get("legs") and p.get("bk") and p["symbol"] == sym)
        if n > 0:
            more[sym] = n
    if not more:
        m.pop("more", None)
        return
    seen = m.get("more") or {}
    if seen.get("n") != more:
        m["more"] = {"n": more, "at": now.isoformat()}
        return
    if seen.get("told") or _age(seen["at"], now) < AGAIN_S:
        return
    seen["told"] = True
    text = " و".join(f"{n} من أسهم {sym}" for sym, n in more.items())
    T.log(st, "alert", f"IBKR: في الحساب {text} ليست في محفظة صقر — لا يبيعها ولا يحسبها.")
    from app.services.advisor_memory import notify
    await notify("حساب IBKR الأساسي", [f"في الحساب {text} ليست في محفظة صقر، فلا يبيعها ولا يحسبها.", "إن لم تشترها بنفسك فبعها من تطبيق IBKR."])


WAITS = ["البوابة غير متصلة بالحساب، ولا يشتري صقر ولا يبيع حتى تتصل.", "افتح «حساب الوسيط» في صقر الأمريكي واضغط «تحديث»، ثم وافق على الدخول في تطبيق IBKR على جوالك."]


async def waiting(st: dict, now: datetime) -> None:
    """‏D1101: السوقُ مفتوحٌ والأساسيُّ غيرُ متّصلٍ في نظرتين بينهما أربعُ دقائق — إشعارٌ واحدٌ في اليوم بما يفعله المالك، قبل دقائق المزاد بساعات."""
    from app.services import saqr_trader as T
    clock = T.us_clock(now)
    if acct_of(st) != "sim" and held(st):
        return await _still_held(st, now, clock)
    if not BK.live() or st.get("market", "us") != "us" or not clock or not clock[0] <= now < clock[1]:
        return
    m, today = meta(st), clock[0].date().isoformat()
    if m.get("told") == today:
        return
    if (await BK.health()).get("connected"):
        m.pop("down", None)
        return
    if not m.get("down") or _age(m["down"], now) > 3600:           # الأولى — أو بقيّةُ انقطاعٍ قديم
        m["down"] = now.isoformat()
        return
    if _age(m["down"], now) < AGAIN_S:
        return
    m.pop("down")
    m["told"] = today
    from app.services.advisor_memory import notify
    await notify("حساب IBKR الأساسي", WAITS)


FREED = "الحساب مفصول بطلبك: لا أوامر حتى تعيد الربط من «حساب الوسيط»."


async def _still_held(st: dict, now: datetime, clock) -> None:
    """‏D1122: ما دام الربطُ مفصولاً بأمر المالك — تُعاد كتابتُه في البوّابة إن فقدته، ويُذكَّر المالكُ مرّةً في كلّ جلسة كي لا يُنسى."""
    h = await BK.health()
    if "held" in h and not h["held"]:
        await BK.hold(True)
    m = meta(st)
    if clock and clock[0] <= now < clock[1] and m.get("held_told") != (today := clock[0].date().isoformat()):
        m["held_told"] = today
        from app.services.advisor_memory import notify
        await notify("حساب الوسيط", ["ربط الحساب مفصول بطلبك، ولا يرسل صقر إليه أي أمر.", "لإعادته افتح «حساب الوسيط» وفعّل «الربط بالحساب»."])


async def link(on: bool) -> list[str]:
    """‏D1122 (المالك 2026-12-23: «سويتش لفكّ الربط عندما أدخل بنفسي»). الفكُّ: تُلغى المشترياتُ المعلّقة، وتخرج جلسةُ صقر من IBKR، ولا يُرسَل شيءٌ حتى يعيده المالك.
    ولا يُكتب إلا ما أكّدته البوّابة — فلا يُقال «مفصول» والجلسةُ قائمة."""
    from app.services import saqr_trader as T
    if not BK.configured():
        raise ValueError("لا حساب مربوط.")
    async with T._LOCK:
        st = T.load("us")
        if held(st) == (not on):
            return []
        said = [] if on else await halt(st)
        if not on:
            meta(st)["held"] = T._iso()                     # قبل الطلب: لا أمرَ يخرج بين الفكّ وجوابه
            T.save(st)
        res, err = await BK.hold(not on)
        if res is None or bool(res.get("held")) != (not on):
            if not on:
                meta(st).pop("held", None)
                T.save(st)
            raise ValueError(f"لم {'يُعَد' if on else 'يُفصل'} الربط: {err or 'لم تؤكّده البوّابة'}.")
        if on:
            meta(st).pop("held", None)
            meta(st).pop("held_told", None)
        done = ["أعاد المالك ربط الحساب" if on else "فصل المالك ربط الحساب ليدخله بنفسه"] + said
        T.log(st, "manual", " · ".join(done) + ".")
        T.save(st)
        return done


async def auction(q: dict) -> str | None:
    """أمرُ المزاد إلى IBKR: سببُ التعذّر، أو None متى قبلته. ويُقرأ قبله ما يملكه الحسابُ من الصندوق — به يُعرف التنفيذُ غداً إن انقطعت البوّابةُ الليلة."""
    if "held" not in q:
        snap, _ = await BK.snapshot()
        if snap is not None:
            q["held"] = _held(snap, q["fund"])
    o = {"sec": "STK", "acct": q.get("acct") or "paper", "sym": q["fund"], "ref": q["ref"], "side": q["side"], "qty": q["qty"], "kind": "LOC", "lmt": q["lmt"]}
    res, err = await BK.place(o)
    if res is None:                                               # العلامةُ نفسُها فلا أمرَ ثانياً إن كان الأوّلُ قد وصل وضاع ردُّه
        await asyncio.sleep(LOOK_S)
        res, err = await BK.place(o)
    return None if res is not None else err or "بلا سبب"


async def halt(st: dict) -> list[str]:
    """‏D1102: أوقف المالكُ أوامرَ صقر إلى IBKR ⇐ يُطلب إلغاءُ مشترياته التي لم تُنفَّذ ولا تُعاد. والبيعُ باقٍ (يُنقص المخاطرة)، وما دخل المزادَ قد لا تقبل البورصةُ إلغاءَه فيُسجَّل ما نُفّذ."""
    if not BK.configured() or acct_of(st) == "sim" or mismatch(st):   # ‏D1107: ولا يُلغى في حسابٍ ليس حسابَه
        return []
    from app.services import broker_big as BG
    from app.services import broker_buy as BU
    from app.services import broker_cvd as CV
    from app.services import broker_drill as BD
    from app.services import broker_drill_idx as BX
    from app.services import broker_fast as FA
    from app.services import broker_firm as FM
    from app.services import broker_firm50 as F5
    from app.services import broker_flow as FL
    from app.services import broker_goal as GO
    from app.services import broker_hunt as HU
    from app.services import broker_single as SI
    from app.services import saqr_day as DY
    q, g = st.get("dip_q") or {}, st.get("rng_q") or {}
    refs = ["saqr:test", *DY.halted(), *HU.halted(), *FL.halted(), *FA.halted(), *GO.halted(), *BG.halted(), *BU.halted(), *CV.halted(), *FM.halted(), *F5.halted(), *SI.halted()]   # ‏D1131 · ‏D1156 · ‏D1154 · ‏D1160: وشراءُ الصيد والتدفّق والخطّة السريعة وCVD المعلَّق — والبيعُ لما اشتُري باقٍ
    if q.get("ref") and q["side"] == "BUY":
        refs.append(q["ref"])
        q["halted"] = True
    if g:                                                         # ‏D1105: وعقدا النطاق ببادئتهما الواحدة
        g["halted"] = True
        refs.append(g["legs"][0]["ref"].rsplit("-", 1)[0])
    BD.halted()
    BX.halted()                                                   # ‏D1130: وعقدا الامتحان ببادئته نفسِها
    said = [await BK.cancel(r) for r in refs]
    if any(err for _, err in said):
        return ["ولم يصل طلبُ إلغاء المشتريات المعلّقة إلى IBKR"]
    return ["وطُلب من IBKR إلغاءُ المشتريات المعلّقة"] if any((res or {}).get("cancelled") for res, _ in said) else []


async def auction_fill(q: dict, now: datetime, px: float | None) -> tuple[int, float | None, float | None] | None:
    """ما نفّذته IBKR من أمر المزاد: (العدد، السعر، العمولة) — أو None ما لم يُحسم بعد. وتنفيذاتُها ليومها وحده، فبعده يُعرف ما نُفّذ من تغيّر أسهم الحساب، بسعر الإغلاق الرسميّ."""
    from app.services.market_session import NY
    if (q.get("acct") or "paper") != BK.mode():                   # ‏D1107: أُرسل إلى حسابٍ آخر — فلا يُقرأ تنفيذُه من هذا
        return None
    snap, _ = await BK.snapshot()
    if snap is None:
        return None
    late, f = _age(q["close"], now), _fills(snap).get(q["ref"])
    wait = any(x.get("ref") == q["ref"] for x in snap.get("orders") or [])
    if f and f["qty"]:
        # ‏D1112: التنفيذُ يصل على أجزاء — فلا يُسجَّل جزءٌ وباقيه في الطريق (قِيس: 3 من 7 في الدفتر و7 في الحساب، فلا يبيع صقرُ الأربعة أبداً)
        part = int(round(f["qty"])) < q["qty"]
        if late < (LATE_S if part and wait else FEE_S) and (part or not f["fee"]):
            return None
        if wait:
            await BK.cancel(q["ref"])
        return int(round(f["qty"])), f["px"], round(f["fee"], 2) or None
    if now.astimezone(NY).date().isoformat() == q["date"]:
        if late < (LATE_S if wait else FEE_S):
            return None
        if wait:
            await BK.cancel(q["ref"])
        return 0, px, None
    if px is None:
        return None
    had = q["had"] if q.get("held") is None else q["held"]
    n = (_held(snap, q["fund"]) - had) * (1 if q["side"] == "BUY" else -1)
    return max(0, min(n, q["qty"])), px, None


def _gone(b: dict, snap: dict, sym: str, need: int, now: datetime) -> int | None:
    """أسهمٌ للمركز لم تعد في الحساب: عددُها بعد نظرتين بينهما أربعُ دقائق — وNone ما لم يثبت. ولا يُبنى على قائمة مراكزَ لا يوافق مجموعُها قيمةَ مراكز الحساب (لم يكتمل تحميلُها)."""
    held = _held(snap, sym)
    if held >= need:
        b.pop("gone", None)
        return 0
    total, mine = (snap.get("summary") or {}).get("GrossPositionValue"), sum(abs(float(x.get("mv") or 0)) for x in snap.get("positions") or [])
    if total is None or abs(float(total) - mine) > max(1.0, 0.05 * float(total)):
        return None
    b.setdefault("gone", now.isoformat())
    return need - held if _age(b["gone"], now) >= AGAIN_S else None


async def _outside(st: dict, p: dict, F: dict, snap: dict, now: datetime) -> bool:
    """مركزٌ قائمٌ في صقر وأسهمُه في الحساب أقلّ: باعها المالكُ في IBKR نفسِها — فتُسجَّل هنا بسعرها هناك."""
    from app.services import saqr_trader as T
    from app.services.saqr_rebound import in_auction, part_of
    sym = p["symbol"]
    if in_auction(st, now, p["id"]) or not (n := _gone(p["bk"], snap, sym, int(p["qty"]), now)):
        return False
    out = [f for f in snap.get("fills") or [] if f.get("sec") == "STK" and f.get("sym") == sym and str(f.get("side")) in ("SLD", "SELL") and not str(f.get("ref") or "").startswith("saqr:")]
    q = sum(float(f.get("qty") or 0) for f in out)
    px = round(sum(float(f["qty"]) * float(f["px"]) for f in out) / q, 4) if q else p.get("bid")
    if not px:
        return False
    c = T.sell(st, part_of(st, p, n)["id"], float(px), "manual", "بِيعت في IBKR خارج صقر" + ("." if q else "، ولم يتوفّر سعرُ بيعها فسُجّلت بسعر السوق الآن."),
               fee=round(sum(float(f.get("fee") or 0) for f in out) * min(1.0, n / q), 2) if q else None)
    c["bk"] = {**c["bk"], "state": "closed", "exit_px": c["exit_px"], "exit_ref": "out", "fee_out": c["fee_out"], "pl": c["pl"], "closed": now.isoformat()}
    p["bk"].pop("gone", None)
    T.log(st, "manual", f"IBKR: بِيع {n} من أسهم {sym} في الحساب خارج صقر — سُجّل بسعر {c['exit_px']:.2f}، والنتيجة {c['pl']:+,.2f}$.", sym)
    return False


async def _leave(st: dict, p: dict, F: dict, snap: dict, now: datetime) -> bool:
    """مركزٌ أغلقه المالكُ في صقر أو بلغ أمرَه: تُباع أسهمُه بأمرٍ محدَّدٍ يُعاد بسعرٍ جديدٍ حتى يُنفَّذ. والبيعُ لا يوقفه خطأٌ سابق، بل إيقافُ المالك وحده.
    يعيد صحيحاً إن وجبت لقطةٌ ثانيةٌ في الدورة نفسِها."""
    from app.services.saqr_trader import cfg, log, quote_position
    b, sym, have = p["bk"], p["symbol"], int(p["bk"]["fill_qty"])
    x = b.setdefault("x", {"refs": []})
    f = [F[r] for r in x["refs"] if r in F]
    q = int(round(sum(k["qty"] for k in f)))
    if q and q >= x.get("qty", 0):                                # تنفيذاتُ اليوم لا تُعاد غداً — فلا يُمحى ما قُرئ بما غاب
        x.update(qty=q, px=round(sum(k["val"] for k in f) / q, 4), fee=max(round(sum(k["fee"] for k in f), 2), x.get("fee") or 0.0))
    sold = x.get("qty", 0)
    if sold >= have:
        if not x["fee"] and _age(x["sent"], now) < AGAIN_S:
            return True                                           # العمولةُ تصل بعد التنفيذ بلحظات
        _booked(st, p, sold, x["px"], x["fee"], now)
        return False
    if cfg(st).get("broker", True) is False:
        if not b.get("told"):
            b["told"] = True
            log(st, "alert", f"IBKR: أُغلق مركزُ {sym} في صقر وأوامرُه إلى IBKR موقوفة — {have - sold} من أسهمه باقيةٌ في الحساب حتى تُفعّلها أو تبيعها.", sym)
        return False
    if x["refs"] and not x.get("cut"):
        if _age(x["sent"], now) < AGAIN_S:
            return False
        await BK.cancel(f"saqr:main:{p['id']}-x")
        x["cut"] = True                                           # يُقرأ ما نُفّذ قبل الإلغاء ثمّ يُعاد الباقي
        return True
    lost = _gone(b, snap, sym, have - sold, now)
    if lost is None:
        return False
    need = have - sold - lost
    if need <= 0:
        b.update(state="closed", why="بيعت أسهمُه من الحساب خارج صقر", closed=now.isoformat())
        log(st, "info", f"IBKR: لا أسهمَ من {sym} في الحساب — بيعت خارج صقر.", sym)
        return False
    bid = float((await quote_position(p))[0] or p["exit_px"])
    r = ref("main", f"{p['id']}-x{len(x['refs']) + 1}", "out")
    x["refs"].append(r)
    x.update(sent=now.isoformat(), cut=False)
    b["state"] = "closing"
    lmt = round(bid * (1 - LIFT), 2)
    res, err = await BK.place({"sec": "STK", "acct": acct_of(st), "sym": sym, "ref": r, "side": "SELL", "qty": need, "kind": "LMT", "lmt": lmt})
    if res is not None:
        sent(st, now)
    if res is None:
        x["bad"] = x.get("bad", 0) + 1
        if x["bad"] == 1 or x["bad"] % 12 == 0:
            _fault(st, p, f"تعذّر بيعُ {need} من أسهم {sym} ({err}) — يُعاد في الدورة التالية", now)
        return False
    log(st, "info", f"IBKR: أُرسل بيعُ {need} من أسهم {sym} بحدٍّ أدنى {lmt:.2f}.", sym)
    return True


def _booked(st: dict, c: dict, n: int, px: float, fee: float, now: datetime) -> None:
    """نُفّذ البيعُ كلُّه: صفُّ الصفقة بسعر IBKR وعمولتها والفرقُ في النقد — إلا سعراً كتبه المالكُ بنفسه (تعديلُه يتقدّم)، ومحفظةً بدأت من جديد فالمركزُ ليس من نقدها."""
    from app.services.saqr_trader import log
    b, got = c["bk"], round(n * px - fee, 2)
    pl = round(got - c["cost"], 2)
    b.update(state="closed", exit_px=px, exit_ref="out", fee_out=fee, pl=pl, closed=now.isoformat())
    if n == c["qty"] and not c.get("typed") and any(x is c for x in st.get("closed") or []):
        st["cash"] = round(st["cash"] + got - c["proceeds"], 2)
        c.update(exit_px=px, fee_out=fee, proceeds=got, pl=pl, pl_pct=round(pl / c["cost"] * 100, 1))
    log(st, "sell" if pl < 0 else "buy", f"IBKR: بيع {n} من أسهم {c['symbol']} بسعر {px:.2f} — النتيجة {pl:+,.2f}$.", c["symbol"])


async def sync(st: dict, now: datetime) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: حصّةُ صقر وحصصُ المختبر خطوةً خطوة — بلقطةٍ واحدةٍ من الوسيط، وثانيةٍ لأمر أسهمٍ أُرسل الآن (‏D1098)."""
    if acct_of(st) == "sim" or not BK.configured() or mismatch(st):
        return
    m = meta(st)
    rows = [(p, None) for p in (st.get("positions") or []) + (st.get("closed") or [])[:60] + (st.get("bk_left") or [])
            if p.get("bk") and p["bk"].get("state") not in TERMINAL]
    for name, L in (st.get("lab") or {}).items():
        rows += [(r, LABS.get(name)) for r in L.get("rows") or [] if r["bk"].get("state") not in TERMINAL]
    if not rows:
        return
    t0 = time.monotonic()
    for turn in range(4):
        try:
            snap, err = await BK.snapshot()
        except Exception as e:                                    # noqa: BLE001
            snap, err = None, f"تعذّرت قراءةُ IBKR ({type(e).__name__})"
        if snap is None:
            m.update(last_err=err, last_at=now.isoformat())
            return
        F, again = _fills(snap), False
        for row, lab in rows:
            if row.get("rng"):                                    # ‏D1105: لا أمرَ خروجٍ لها — تُقرأ قيمتُها وحدها، ويحسمها الإغلاق
                from app.services.saqr_range import mark
                mark(row, snap, now.isoformat())
            elif row.get("legs"):
                if row["bk"].get("state") in TERMINAL:
                    continue
                try:
                    again = await (_leave if row.get("closed") else _outside)(st, row, F, snap, now) or again
                except Exception as e:                            # noqa: BLE001
                    _fault(st, row, f"خطوةُ الأسهم تعذّرت ({type(e).__name__})", now)
            elif turn == 0:
                try:
                    await _step(st, row, F, now, lab)
                except Exception as e:                            # noqa: BLE001
                    _err(st, row, f"خطوةٌ تعذّرت ({type(e).__name__})", now)
        if not again or time.monotonic() - t0 > 35:
            break
        await asyncio.sleep(LOOK_S)
    for name, L in (st.get("lab") or {}).items():
        L["cash"] = round(L["capital"] + sum(r.get("pl") or 0 for r in L["rows"] if r["bk"].get("state") == "closed")
                          - sum(float(r["bk"].get("fill_px") or 0) * 100 * int(r["bk"].get("fill_qty") or 0) + float(r["bk"].get("fee_in") or 0)
                                for r in L["rows"] if r["bk"].get("state") in ("open", "exits", "closing", "open-noexit")), 2)
    if st.get("bk_left"):
        st["bk_left"] = [r for r in st["bk_left"] if r["bk"].get("state") not in TERMINAL]
    m.update(last_err=None, last_at=now.isoformat())


def left_rows(old: dict) -> list[dict]:
    """محفظةٌ تبدأ من جديد وفي الحساب أسهمٌ لمسار الارتداد: نسخُها تنتقل إلى الدفتر الجديد لتُباع — وإلا بقيت في IBKR بلا مالك."""
    rows = [{**p, "closed": p.get("closed") or datetime.now().astimezone().isoformat(), "reason": p.get("reason") or "manual"} for p in (old.get("positions") or []) + (old.get("closed") or [])
            if p.get("legs") and p.get("bk") and p["bk"].get("state") not in TERMINAL]
    return rows + list(old.get("bk_left") or [])


def summary(st: dict) -> dict:
    """لشاشة «حساب الوسيط»: الحصصُ بنتائجها من تنفيذات IBKR — حصّةُ صقر بجانب محفظته، وحصصُ المختبر بقاعدتها."""
    def agg(items: list[dict]) -> dict:
        done = [r for r in items if r["bk"].get("state") == "closed"]
        return {"sent": sum(1 for r in items if r["bk"].get("state") not in ("new", "skipped")), "filled": sum(1 for r in items if r["bk"].get("fill_px")),
                "unfilled": sum(1 for r in items if r["bk"].get("state") == "unfilled"), "closed": len(done),
                "wins": sum(1 for r in done if (r["bk"].get("pl") or 0) > 0), "pl": round(sum(r["bk"].get("pl") or 0 for r in done), 2),
                "open": sum(1 for r in items if r["bk"].get("state") in ("open", "exits", "closing", "open-noexit", "held")),
                "slip": [round(float(r["bk"]["fill_px"]) - float(r.get("entry_px") or 0), 4) for r in items if r["bk"].get("fill_px") and r.get("entry_px")][:30]}
    main = [p for p in (st.get("positions") or []) + (st.get("closed") or []) if (p.get("bk") or {}).get("sleeve") == "main"]
    labs = {k: {"label": LABS[k][0], "capital": L.get("capital"), **agg(L.get("rows") or [])} for k, L in (st.get("lab") or {}).items() if k in LABS}
    m = meta(st)
    return {"on": acct_of(st) != "sim" and channel(st, "BUY") == "broker", "paused": bool(m.get("paused")), "held": m.get("held"), "why": mismatch(st) or m.get("why"), "last_err": m.get("last_err"),
            "main": agg(main), "labs": labs}
