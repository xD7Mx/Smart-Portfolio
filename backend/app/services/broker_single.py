"""‏D1227 — امتحانُ العقد المفرد: ما يقبله الحسابُ الأساسيُّ يُشترى كلَّ ليلةٍ على التجريبيّ بطريق خطّته نفسِها، فيُعرف تنفيذُه قبل المال الحقيقيّ.

المالك 2026-12-29: «الحساب التجريبي… هو نسخة مطابقة للحساب الأساسي، الفرق فقط في السيولة والأسعار المتأخرة». وامتحانُ الثلاثين (‏broker_drill_idx)
أوامرُه عقدان معاً، والأساسيُّ ردّ كلَّ أمرٍ فيه بيعُ عقد (2026-12-28) — فتنفيذُها لا يُثبت ما سيشتريه الأساسيّ، ولم يُنفَّذ من العقد المفرد إلا واحد. فهنا:

- حتى ستّة عقودٍ كلَّ ليلة تداولٍ لجلسة الغد، من كلّ درجةٍ واحد: عند حدّ خطّة عقد الغد (‏broker_buy) ثمّ حوله، بثمنها المحسوب وحدِّ أمرها نفسِهما.
- بعد أوامر الامتحان والخطط كلِّها في دقائق الشراء نفسِها، فلا تؤخّر أمراً؛ وشراءٌ لا بيعَ فيه، فلا تعترض أمراً.
- لا تدخل في عدّ الثلاثين ولا في حجمه ولا في رصيد خطّة، ولا تفتح شيئاً: قياسٌ للمراجعة. وتقف عند ‏NEED محسومةٍ في ‏NIGHTS ليالٍ — كشرط المالك للامتحان.
- ‏D1231 (2026-12-29): أوّلُ ليلةٍ لم يُنفَّذ فيها شيءٌ من خمسة، وعرضُ العقد 0.90 وحدُّنا 0.94 حتى الإغلاق — وقد نُفّذ مثلُه نهاراً في ثوانٍ. فمنها عقدان قبل
  الإغلاق بنصف ساعة (‏EARLY) والباقي في دقائق الخطّة، فيُعرف أمِن الوقت هو أم من التجريبيّ. وتُقرأ عروضُها أربعةً أربعة: فما فوقها ردّه الجسرُ فبقيت بلا قراءة.
- وخطواتُ الأمر من إرسالٍ وتنفيذٍ وحسمٍ خطواتُ الخطّة نفسُها (‏broker_fast)، فما يُمتحن هو ما يعمل. وعمولةُ الدفتر عمولةُ الحساب الأساسيّ، وما أُخذ في
  التجريبيّ يُحفظ معها (‏paper_fee).
"""
from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta

from app.services import broker_buy as BU
from app.services import broker_fast as FA
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

KEY = "one"
NEED, NIGHTS = 30, 5                            # محسومةٌ منفَّذةٌ في لياليها — ثمّ يقف
NIGHT, EARLY, EARLY_M = 6, 2, -30              # عقودُ الليلة · ومنها ما يُشترى مبكراً · ومتى يبدأ من الإغلاق (بالدقائق، حتى دقائق الخطّة)
READ = 4                                        # عقودٌ يقرأ الجسرُ عروضَها في الطلب الواحد
STEPS = tuple(zip("abcdefghij", (0, -1, 1, -2, 2, 3, -3, 4, 5, -4)))      # حدُّ الخطّة ثمّ ما حوله بدرجات XSP
LOW, HIGH = 0.70, 0.94                          # مدى أثمانها: دونه ليس من مدى الخطّة، وفوقه لا يبقى بين الثمن وأعلى حدٍّ ما يُنفَّذ به
LAG_M, SEE_M = 15, 4                            # البيانُ المتأخّرُ ربعَ ساعةٍ يقول بعدها ما كان عليه العرضُ دقيقةَ الإرسال


def _path() -> str:
    return os.path.join(os.path.dirname(FA._path()), "broker_single.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"n": 1, "cash": 0.0, "rows": [], "day": None, "done": None, "why": None, **load_json(_path())}


def save(d: dict) -> None:
    FA.save(d, _path())


def _close(d: dict, day: str, how: str) -> None:
    """لا دورةَ هنا تُطوى: ما لا يُعرف مصيرُه يبقى سطرُه وحدَه."""


async def tick(now: datetime | None = None) -> None:
    """في دقائق الإغلاق وما بعدها: يُتابَع ما أُرسل، ثمّ يُحسم ما انتهت جلستُه، ثمّ تُشترى عقودُ الليلة."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():                          # للتجريبيّ وحده
        return
    now = now or T._now()
    d, clock = load(), T.us_clock(now)
    for r in FA._of(d, "retry", "sent"):
        await _follow(d, r, now)
    await _settle(d, now)
    await _seen(d, now)
    if not clock or d["done"] or d["day"] == RG._today(now):
        return
    if RG._time(now, clock):
        await _buy(d, now, clock)
    elif d.get("early") != RG._today(now) and clock[1] + timedelta(minutes=EARLY_M) <= now < clock[1] + timedelta(minutes=RG.FROM_M):
        await _buy(d, now, clock, early=True)


def halted() -> list[str]:
    return FA.halted(sys.modules[__name__])


async def _send(d: dict, r: dict) -> None:
    from app.services import saqr_trader as T
    r["sent_at"] = T._now().isoformat(timespec="seconds")
    await FA._send(d, r, sys.modules[__name__])
    if r["state"] == "retry" and not r.get("halted"):             # وكلُّ رفضٍ بوقته وسببه يبقى
        r["log"] = [*(r.get("log") or []), {"at": r["sent_at"], "err": r["err"]}]
        save(d)


async def _follow(d: dict, r: dict, now: datetime) -> None:
    if r["state"] == "retry" and not r.get("halted") and (now - datetime.fromisoformat(r["close"])).total_seconds() < RG.TO_M * 60:
        return await _send(d, r)
    was = r["state"]
    await FA._night(d, r, now, sys.modules[__name__])
    if r["state"] == "missed":
        r["miss"] = "refused" if was == "retry" else "price"
        save(d)


async def _settle(d: dict, now: datetime) -> None:
    """ما نُفّذ يُحسم بالإغلاق الرسميّ، وما لم يُنفَّذ يُحفظ له ما كان سيدفعه — فلا يُستبعد من المقابلة (‏broker_exam)."""
    await FA._mature(d, now, save)
    for r in d["rows"]:
        end = datetime.fromisoformat(r["end"])
        if r["state"] != "missed" or r.get("halted") or "would" in r or now < end + timedelta(minutes=RG.SETTLE_M):
            continue
        x = await RG.close_of(r["exp"], end, now)
        if x is not None and (RG._today(now) != r["exp"] or now >= end + timedelta(minutes=RG.NEAR_M) or abs(x - 10 * r["k"]) >= 1):
            r.update(official=round(x, 2), would=round(100 * SS.paid(r["k"], x, 0) * r["qty"], 2))
            save(d)
    got = [r for r in d["rows"] if r["state"] == "done"]
    if not d["done"] and len(got) >= NEED and len({r["date"] for r in got}) >= NIGHTS:
        d.update(done=now.isoformat(), why=None)
        save(d)


async def _seen(d: dict, now: datetime) -> None:
    """طلبُ العقود وعرضُها دقيقةَ الإرسال كما يقولهما البيانُ المتأخّرُ بعد ربع ساعة: أكان للعقد بائع؟ وبكم؟"""
    from app.services import saqr_trader as T
    age = lambda r: (now - datetime.fromisoformat(r["sent_at"])).total_seconds() / 60 if r.get("sent_at") else -1      # noqa: E731
    rows = [r for r in d["rows"] if r["date"] == RG._today(now) and "after" not in r and LAG_M - .5 <= age(r) < LAG_M + SEE_M][:NIGHT]
    if not rows:
        return
    for part in (rows[i:i + READ] for i in range(0, len(rows), READ)):
        got, _ = await BK.quotes([{"sym": RG.SYM, "expiry": r["exp"].replace("-", ""), "strike": float(r["k"]), "right": "C"} for r in part])
        for r, x in zip(part, got or []):
            r["after"] = {k: x.get(k) for k in ("bid", "ask", "bid_size", "ask_size", "type")} | {"at": T._now().isoformat(timespec="seconds"), "live": False}
    if any("after" in r for r in rows):
        save(d)


async def _buy(d: dict, now: datetime, clock: tuple[datetime, datetime], early: bool = False) -> None:
    from app.services import saqr_trader as T
    from app.services.saqr_rebound import _next_day
    if BM.channel(T.load(), "SELL", {"bk": True}) != "broker":    # أوقف المالكُ الأوامر أو فكّ الربط، أو المربوطُ ليس حسابَ هذا الدفتر
        return
    snap, err = await BK.snapshot()
    if snap is not None and (snap.get("paper") is not True or not str(snap.get("account") or "").startswith("DU")):
        return
    x, why = await RG.read(now, clock[1]) if snap is not None else (None, f"ينتظر الاتصال بالوسيط ({err}).")
    if x is None or x["px"] is None or x["vol"] is None or not 4 < x["vol"] < 100:
        d["why"] = why or "لم تصل قراءة S&P 500 أو VIX1D بعد."
        return save(d)
    today, px, vol = RG._today(now), x["px"], x["vol"]
    nxt, k = _next_day(date.fromisoformat(today), 1), BU.strike(px, vol)
    d.update({"early" if early else "day": today, "why": None})
    if RG.far(today, nxt.isoformat()):                            # كالخطّة: لا شراءَ قبل عطلةٍ طويلة
        d["why"] = "لا شراء الليلة: عطلة طويلة قبل الجلسة القادمة."
        return save(d)
    have = {r["k"]: r["id"] for r in d["rows"] if r["date"] == today}      # ما اشتُري مبكراً لا يُعاد، وحرفُه لغيره لا يُعطى
    new = [(k + s, *BU.price(px, vol, k + s)) for _, s in STEPS if k + s not in have]
    for i, (kk, est, cap) in zip([i for i, _ in STEPS if i not in have.values()], [g for g in new if LOW <= g[1] <= HIGH][:EARLY if early else NIGHT - len(have)]):
        d["rows"].append(FA.row(d, {"id": i, "early": early, "k": kk, "w": 0, "qty": 1, "est": est, "cap": cap}, x, now, nxt, clock, right="C", strong=RG.strong(x["closes"], px), one_fee=BU.FEE, std=BU.FEE,
                                state="retry", ref=BM.ref(KEY, f"{today}-{i}", "in")))
    save(d)                                                       # في الدفتر أوّلاً ثمّ إلى الوسيط
    for r in FA._of(d, "retry"):
        await _send(d, r)
