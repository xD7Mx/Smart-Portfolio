"""‏D1064 — وسيطُ صقر إلى بوّابة IBKR (الحسابُ التجريبيّ، قراءةٌ فقط).

المالك 2026-12-16: صقرُ الأمريكيّ مرآةٌ لحسابه في IBKR داخل التطبيق. والوسيطُ وحدَه يكلّم البوّابة
(‏127.0.0.1:4002 داخل الحاوية)، وخادمُ التطبيق يكلّم الوسيطَ على الشبكة الداخليّة (‏ibgw:4010):

- لا يقبل إلا حساباً تجريبيّاً (يبدأ بـDU)؛ وما سواه يُقطع اتّصالُه ولا يُعرض منه شيء.
- لا يعرف كلمةَ المرور، ولا يعرض رقمَ الحساب كاملاً (‏mask).
- كلُّ طلبٍ غيرِ ‎/ping‎ برمزٍ مشترك (‏IBKR_BRIDGE_TOKEN)، وبلا رمزٍ يُغلق كلُّ شيء.
- المرحلةُ الأولى قراءةٌ: الاتّصالُ readonly، والوسيطُ لا يقرأ جسمَ طلب ولا يعرف إلا GET.
- لا رقمَ مقدَّراً: ما لا تعطيه IBKR يبقى None («غير متوفّر» في الواجهة).
- ‏D1070 (المالك 2026-12-16: «أضف حصصَ المختبر وابدأ البناء»): أوامرُ الحساب التجريبيّ — لا تعمل إلا و‏IBKR_READONLY=no،
  وبسقوفٍ هنا لا في التطبيق وحده (الكميّة · المبلغ · عددُ أوامر اليوم)، وكلُّ أمرٍ بعلامة صقر (‏saqr:<الحصّة>:<المركز>:<النوع>)،
  والعلامةُ نفسُها لا تُرسَل مرّتين، والبيعُ لا يتجاوز ما يملكه الحسابُ من العقد، والإلغاءُ لا يمسّ أمراً بغير علامة صقر.
- ‏D1098: وأسهمُ صندوقَي مسار الارتداد وحدهما (‏IBKR_STK) — بأمرٍ محدَّدٍ لليوم، في التداول (‏LMT) أو في مزاد الإغلاق (‏LOC)، وبسقفَين للعدد والمبلغ.
- ‏D1101 (المالك 2026-12-21: «هيا أنجز العمل لننتقل للحساب الأساسيّ»): الحسابُ الأساسيُّ بالبوّابة نفسِها (‏IBKR_MODE=live) — حسابٌ واحدٌ يبدأ بـU
  ببصمته المحفوظة (‏IBKR_ACCT)، يبدأ قراءةً بلا أمر، ولا تعمل أوامرُه إلا بقرارٍ مستقلّ (‏IBKR_LIVE_ORDERS=yes) والبصمةُ محفوظة: أسهمُ المسار والعقدُ اليوميّ (‏D1133) وحدهما،
  بعلامة ‏saqr:main وحدها، ولا شراءَ فوق النقد المسوّى بالدولار.
- ‏D1105: وعقدُ النطاق اليوميّ الثنائيّ (‏XSPBW) — شراءً بسعرٍ محدَّدٍ دون الدولار الذي يدفعه، ويُحسم عند انتهائه بلا أمرِ بيع. ‏D1133: وعلى الأساسيّ عقدُ صعودٍ واحدٌ وحده.
- ‏D1137: وعقدا XSP العاديّان معاً في أمرٍ واحد (‏SPR) للتجريبيّ وحده — يُباع بوتُ الحدّ ويُشترى الذي تحته: ربحُه ربحُ العقد اليوميّ نفسُه، وله بائعٌ لجلسة الغد.
- ‏D1238 (المالك 2026-12-30: «هل الوسيط جاهز لتنفيذ الوقف المتحرك كما نريده نحن؟»): ووقفا البيع يُحفظان عند IBKR على التجريبيّ — وقفُ الخسارة (‏STP) والوقفُ المتحرّك (‏TRAIL).
- ‏D1178: ويقبل على التجريبيّ أن يبدأ سعرُهما دون حدّه (‏start) ويرتفع إليه في ‏secs ثانية: الأمرُ نفسُه يُعدَّل سعرُه، فلا أمرَ ثانياً.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hmac
import json
import math
import os
import re
import signal
import sys
import time

GW_HOST, GW_PORT = "127.0.0.1", 4002
CLIENT_ID = 17
LISTEN = ("0.0.0.0", 4010)
RETRY_S, REFUSE_S = 15, 300
# ‏D1083 (صورة المالك 2026-12-17 «انقطع الاتصال — لم تردّ البوّابة في وقتها»): بعد إعادة البوّابة الليليّة (11:45 م بتوقيت نيويورك) بقي
# الاتّصالُ قائماً والبوّابةُ لا تجيب نحو تسع ساعات — فالوسيطُ يرى نفسَه «متّصلاً» ولا يعيد الاتّصال. فحارسٌ يسأل الحسابَ كلَّ دقيقتين:
# لا ردَّ ⇐ يُقطع الاتّصالُ ليُعاد؛ وربعُ ساعةٍ بلا ردٍّ ⇐ تُعاد الحاويةُ كلُّها لدخولٍ جديد (مرّةً في الساعة على الأكثر، ولا في نافذة
# إعادة IBKR الليليّة ولا صيانة نهاية الأسبوع)
WATCH_S, PROBE_T, DEAD_S, MIN_UP_S = 120, 15, 15 * 60, 60 * 60


def quiet_window(et: dt.datetime) -> bool:
    """إعادةُ خوادم IBKR الليليّة (23:30–02:00 بتوقيت نيويورك — ‏D1108: صفحتاها تقولان 23:45–00:45 و00:15–01:45 فتشملهما النافذة)
    وصيانةُ نهاية الأسبوع (الجمعة 23:00 حتى الأحد 18:00) — لا إعادةَ قسريّةً فيهما."""
    wd, m = et.weekday(), et.hour * 60 + et.minute
    if m >= 23 * 60 + 30 or m < 120:
        return True
    return wd == 5 or (wd == 4 and m >= 23 * 60) or (wd == 6 and m < 18 * 60)


def uptime_s() -> float:
    """عمرُ الحاوية (منذ بدء العمليّة الأولى) — وما لا يُقرأ صفرٌ فلا إعادة."""
    try:
        with open("/proc/1/stat") as f:
            start = int(f.read().rsplit(")", 1)[1].split()[19])
        with open("/proc/uptime") as f:
            up = float(f.read().split()[0])
        return up - start / os.sysconf("SC_CLK_TCK")
    except Exception:
        return 0.0


def et_now() -> dt.datetime:
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/New_York"))
# ‏D1070: سقوفُ الأوامر في الوسيط نفسه — تُقرأ من البيئة ولها حدودٌ افتراضيّةٌ محافظة
MAX_QTY = int(os.environ.get("IBKR_MAX_QTY", "6"))
MAX_NOTIONAL = float(os.environ.get("IBKR_MAX_NOTIONAL", "1500"))
MAX_DAY = int(os.environ.get("IBKR_MAX_ORDERS_DAY", "60"))
MAX_OUT = 4                                            # ‏D1248: وأوامرُ البيع تُعدّ وحدَها حتى أربعة أمثاله — فلا يمنع حدُّ الشراء خروجاً، ولا تأخذ أوامرُ الحماية من عدد الشراء
# ‏D1098: صندوقا مسار الارتداد وبورصةُ إدراج كلٍّ منهما — وما سواهما من الأسهم مرفوض
STK = dict(x.split(":", 1) for x in os.environ.get("IBKR_STK", "TQQQ:NASDAQ,UPRO:ARCA").split(",") if ":" in x)
MAX_SHARES = int(os.environ.get("IBKR_MAX_SHARES", "300"))
MAX_SH_NOTIONAL = float(os.environ.get("IBKR_MAX_SH_NOTIONAL", "10000"))
# ‏D1105: عقدُ النطاق اليوميّ الثنائيّ على XSP — شراءً وحده، ويُحسم عند انتهائه
BIN = os.environ.get("IBKR_BIN", "XSPBW")
# ‏D1137: والرهانُ نفسُه بعقدَي XSP العاديّين في أمرٍ واحد (يُباع بوتُ الحدّ ويُشترى الذي تحته) — أوروبيّان يُحسمان نقداً، ولهما بائعٌ لأجل الغد طوال الجلسة
SPR = os.environ.get("IBKR_SPR", "XSP")
SPR_WIDE = int(os.environ.get("IBKR_SPR_WIDE", "3"))      # أكثرُ ما يكون بين العقدين من نقاط XSP
LIVE_SPR = int(os.environ.get("IBKR_LIVE_SPR", "1"))      # ‏D1133 · ‏D1139 (المالك 2026-12-23: «نعم أقبل» — واحدٌ بعد العمليات العشر): أكثرُ ما يُشترى في أمرٍ على الأساسيّ — العقدان معاً بعرض نقطةٍ واحدة
CLIMB_S, CLIMB_MAX = int(os.environ.get("IBKR_CLIMB_S", "15")), 240      # ‏D1178: سعرُ العقدين المتدرّج: ثوانٍ بين كلّ خطوةٍ وأختها، وأطولُ ما يدوم
MILD = frozenset({105, 110, 165, 321, 329, 399, 404, 434, 492, 10167})      # تنبيهاتٌ والأمرُ قائم (كما تعدّها ‏ib_async)
KIN = ("ocaGroup", "ocaType", "parentId")
SHUT = ("Filled", "Cancelled", "ApiCancelled", "PendingCancel", "Inactive")      # أمرٌ انتهى أو في طريقه إلى الإلغاء — لا يُعدَّل
TELL_S = 60                                              # ‏D1181: بين طلبين لملخّص المراكز
QUOTE_S = float(os.environ.get("IBKR_QUOTE_S", "9"))      # ‏D1107: مهلةُ وصول الأسعار المتأخّرة
# ‏D1101: في الأساسيّ تُعاد الحاويةُ (وكلُّ إعادةٍ طلبُ موافقةٍ على جوال المالك) في ساعات يقظته وحدها، ومرّةً كلَّ ثلاث ساعاتٍ على الأكثر
LIVE_UP_S, LIVE_DAY = 3 * 60 * 60, (120, 16 * 60 + 30)
REF_RX = re.compile(r"^saqr:[a-z0-9-]{1,16}:[A-Za-z0-9_-]{1,40}:(in|tp|tx|out|test)$")
GAT_RX = re.compile(r"^\d{8} \d{2}:\d{2}:\d{2} US/Eastern$")
WANT = ("NetLiquidation", "TotalCashValue", "SettledCash", "BuyingPower", "AvailableFunds", "ExcessLiquidity",
        "GrossPositionValue", "UnrealizedPnL", "RealizedPnL")


def token() -> str:
    return os.environ.get("IBKR_BRIDGE_TOKEN", "")


def mask(acct: str) -> str:
    return (acct[:2] + "•••" + acct[-2:]) if len(acct) > 4 else "•••"


def paper_ok(accts) -> bool:
    return bool(accts) and all(isinstance(a, str) and a.startswith("DU") for a in accts)


def live() -> bool:
    return os.environ.get("IBKR_MODE", "paper") == "live"


def fp(acct: str) -> str:
    """بصمةُ الحساب برمز الوسيط — تُحفظ مكانَ رقمه، ولا يُعرف منها."""
    return hmac.new(token().encode(), acct.encode(), "sha256").hexdigest()[:32]


def acct_ok(accts) -> bool:
    """الحسابُ المقصودُ وحده: التجريبيُّ (‏DU) — أو في وضع الأساسيّ حسابٌ واحدٌ يبدأ بـU، وتطابق بصمتُه المحفوظةَ متى حُفظت."""
    if not live():
        return paper_ok(accts)
    pin = os.environ.get("IBKR_ACCT", "")
    return len(accts) == 1 and re.fullmatch(r"U\d{5,12}", str(accts[0])) is not None and (not pin or hmac.compare_digest(fp(accts[0]), pin))


def orders_on() -> bool:
    if live():
        return os.environ.get("IBKR_LIVE_ORDERS", "no") == "yes" and bool(os.environ.get("IBKR_ACCT"))
    return os.environ.get("IBKR_READONLY", "yes") == "no"


def awake(et: dt.datetime) -> bool:
    """ساعاتُ يقظة المالك (10:00 صباحاً حتى منتصف الليل والنصف بالرياض) بتوقيت نيويورك."""
    return LIVE_DAY[0] <= et.hour * 60 + et.minute < LIVE_DAY[1]


def may_restart(et: dt.datetime, up: float) -> bool:
    """هل تُعاد الحاويةُ الآن آلياً (‏D1083) — وفي الأساسيّ لا يُوقَظ المالكُ بطلب موافقةٍ ليلاً (‏D1101)."""
    if quiet_window(et):
        return False
    return up >= LIVE_UP_S and awake(et) if live() else up >= MIN_UP_S


# ‏D1101: كلُّ دخولٍ إلى الأساسيّ طلبُ موافقةٍ على جوال المالك. ‏ASKED يبقى ما بقي الطلبُ بلا جوابٍ (يُمحى متى تمّ الدخول)، و‏NOW يكتبه ضغطُه «تحديث»
ASKED, NOW = os.environ.get("IBGW_ASKED", "/root/ibc/asked"), os.environ.get("IBGW_NOW", "/root/ibc/now")


def _drop(path: str) -> bool:
    try:
        os.remove(path)
        return True
    except OSError:
        return False


# ‏D1122 (المالك 2026-12-23: «ضع خيارَ أمانٍ سويتش لفكّ الربط عندما أدخل بنفسي»): ما دام هذا الملفُّ فالبوّابةُ لا تدخل الحسابَ أصلاً، فيدخله المالكُ من تطبيق IBKR بلا جلسةٍ
# تزاحمه. وهو في مجلّدٍ يبقى بعد إعادة الحاوية وبنائها والخادم — فلا يعود الربطُ إلا بأمره
HOLD = os.environ.get("IBGW_HOLD", "/var/lib/ibgw/hold")


def freed_at() -> str | None:
    """وقتُ فكّ الربط بأمر المالك، أو None والربطُ قائم."""
    try:
        with open(HOLD, encoding="utf-8") as f:
            return f.read().strip() or "?"
    except OSError:
        return None


def hold(on: bool) -> str | None:
    if on and not freed_at():
        os.makedirs(os.path.dirname(HOLD) or ".", exist_ok=True)
        with open(HOLD + ".new", "w", encoding="utf-8") as f:
            f.write(dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
        os.replace(HOLD + ".new", HOLD)
    if not on:
        _drop(HOLD)
    return freed_at()


def hold_gate() -> None:
    """يُنادى من ‏start.sh قبل البوّابة في الوضعين: ينتظر حتى يعيد المالكُ الربط — والوسيطُ يعمل أثناءه ويقول حالَه."""
    while freed_at():
        time.sleep(2)


def may_login(et: dt.datetime, now: float) -> bool:
    """هل يُطلب الدخولُ الآن؟ في الحال أوّلَ مرّةٍ وبعد دخولٍ ناجحٍ ومتى ضغط المالكُ «تحديث» — وبعد طلبٍ لم يُجب عنه ينتظر ثلاثَ ساعاتٍ وساعةَ يقظة،
    فخروجُ البوّابة وعودتُها ليلاً لا يكرّران الطلب."""
    if _drop(NOW) or not os.path.exists(ASKED):
        return True
    return now - os.path.getmtime(ASKED) >= LIVE_UP_S and awake(et)


def login_gate() -> None:
    """يُنادى من ‏start.sh قبل البوّابة في وضع الأساسيّ — والوسيطُ يعمل أثناءه ويقول ما يُنتظر."""
    while not may_login(et_now(), time.time()):
        time.sleep(15)
    with open(ASKED, "w") as f:
        f.write(str(int(time.time())))


def check_shares(o: dict) -> tuple[dict | None, str | None]:
    """‏D1098: أمرُ أسهمٍ صالحٌ بحدوده أو سببُ رفضه — صندوقا مسار الارتداد، شراءً وبيعاً بسعرٍ محدَّدٍ لليوم وحده، في التداول أو في مزاد الإغلاق."""
    ref, sym, side, qty, lmt, kind = str(o.get("ref") or ""), str(o.get("sym") or ""), o.get("side"), o.get("qty"), num(o.get("lmt")), o.get("kind", "LMT")
    if not REF_RX.match(ref):
        return None, "علامةُ الأمر ليست علامةَ صقر"
    if sym not in STK:
        return None, "السهمُ ليس من صندوقَي المسار"
    if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1 or (side == "BUY" and qty > MAX_SHARES):      # ‏D1112: السقفُ للشراء — فلا يحبس بيعَ ما كبر أو انقسم، ويحدّه ما يملكه الحساب
        return None, f"عددُ الأسهم خارج حدّه (1–{MAX_SHARES})"
    if side not in ("BUY", "SELL") or kind not in ("LMT", "LOC") or o.get("tif", "DAY") != "DAY" or o.get("gat") or o.get("oca"):
        return None, "أمرُ الأسهم محدَّدُ السعر لليوم وحده"
    if lmt is None or not 0 < lmt <= 2000:
        return None, "السعرُ المحدَّد غيرُ مقبول"
    if side == "BUY" and qty * lmt > MAX_SH_NOTIONAL:
        return None, f"مبلغُ الأمر فوق حدّه ({MAX_SH_NOTIONAL:,.0f}$)"
    return {"sec": "STK", "ref": ref, "sym": sym, "exch": STK[sym], "side": side, "qty": qty, "kind": kind, "lmt": round(lmt, 2), "gat": None, "oca": None, "tif": "DAY"}, None


def is_binary(o: dict) -> bool:
    """العقدُ الثنائيُّ على XSP وحده، بدرجةٍ على نصف نقطة."""
    strike = num(o.get("strike"))
    return o.get("sym") == BIN and re.fullmatch(r"\d{8}", str(o.get("expiry") or "")) is not None and o.get("right") in ("P", "C") and strike is not None and strike > 0 and strike * 2 == int(strike * 2)


def is_plain(o: dict) -> bool:
    """‏D1137: بوتُ XSP العاديّ بدرجةٍ صحيحة."""
    strike = num(o.get("strike"))
    return o.get("sym") == SPR and re.fullmatch(r"\d{8}", str(o.get("expiry") or "")) is not None and o.get("right") == "P" and strike is not None and strike > 0 and strike == int(strike)


def is_stock_opt(o: dict) -> bool:
    """‏D1253: عقدُ سهمٍ أو صندوقٍ أمريكيّ — ما يشتريه مسارُ المضاربة اليومية، لا عقودُ المؤشّرات."""
    strike, sym = num(o.get("strike")), str(o.get("sym") or "")
    return re.fullmatch(r"[A-Z]{1,6}", sym) is not None and not sym.startswith(("SPX", "XSP", "NDX", "RUT", "VIX")) and re.fullmatch(r"\d{8}", str(o.get("expiry") or "")) is not None \
        and o.get("right") in ("P", "C") and strike is not None and strike > 0


def check_quotes(o) -> tuple[list[dict] | None, str | None]:
    """‏D1107: عقودٌ تُقرأ أسعارُها بلا أمر — العقدُ الثنائيُّ وحده، وأربعةٌ على الأكثر في الطلب. ‏D1137: أو بوتُ XSP العاديّ، وستّةٌ على الأكثر."""
    legs = o.get("legs") if isinstance(o, dict) else None
    if isinstance(legs, list) and 1 <= len(legs) <= 6 and all(isinstance(g, dict) and is_plain(g) for g in legs):
        return [{"sym": SPR, "expiry": str(g["expiry"]), "strike": num(g["strike"]), "right": "P"} for g in legs], None
    if isinstance(legs, list) and 1 <= len(legs) <= 2 and all(isinstance(g, dict) and is_stock_opt(g) for g in legs):
        return [{"sym": g["sym"], "expiry": str(g["expiry"]), "strike": num(g["strike"]), "right": g["right"]} for g in legs], None
    if not isinstance(legs, list) or not 1 <= len(legs) <= 4 or not all(isinstance(g, dict) and is_binary(g) for g in legs):
        return None, "العقدُ غيرُ مفهوم"
    return [{"expiry": str(g["expiry"]), "strike": num(g["strike"]), "right": g["right"]} for g in legs], None


def check_binary(o: dict) -> tuple[dict | None, str | None]:
    """‏D1105: عقدٌ ثنائيٌّ على XSP — شراءٌ بسعرٍ محدَّدٍ لليوم وحده، بدرجةٍ على نصف نقطة، وثمنُه دون الدولار الذي يدفعه."""
    ref, exp, strike, qty, lmt = str(o.get("ref") or ""), str(o.get("expiry") or ""), num(o.get("strike")), o.get("qty"), num(o.get("lmt"))
    if not REF_RX.match(ref):
        return None, "علامةُ الأمر ليست علامةَ صقر"
    if not is_binary(o):
        return None, "العقدُ غيرُ مفهوم"
    if not isinstance(qty, int) or isinstance(qty, bool) or not 1 <= qty <= MAX_QTY:
        return None, f"الكميّةُ خارج حدّها (1–{MAX_QTY})"
    if o.get("side") != "BUY" or o.get("kind", "LMT") != "LMT" or o.get("tif", "DAY") != "DAY" or o.get("gat") or o.get("oca"):
        return None, "أمرُ العقد الثنائيّ شراءٌ محدَّدُ السعر لليوم وحده"
    if lmt is None or not 0.01 <= lmt <= 0.97:
        return None, "السعرُ المحدَّد غيرُ مقبول"
    if qty * lmt * 100 > MAX_NOTIONAL:
        return None, f"مبلغُ الأمر فوق حدّه ({MAX_NOTIONAL:,.0f}$)"
    return {"sec": "BIN", "ref": ref, "sym": BIN, "expiry": exp, "strike": strike, "right": o["right"], "side": "BUY", "qty": qty, "kind": "LMT", "lmt": round(lmt, 2), "gat": None, "oca": None, "tif": "DAY"}, None


def check_spread(o: dict) -> tuple[dict | None, str | None]:
    """‏D1137: عقدا XSP في أمرٍ واحد: يُباع بوتُ ‏strike ويُشترى بوتُ ‏low الذي تحته. و‏lmt أكثرُ ما يخسره الواحدُ من مئة (ما بين الدرجتين ناقص ما يُحصَّل) —
    فهو ثمنُه كثمن العقد الثنائيّ، وسقوفُ الشراء عليه هي نفسُها."""
    ref, hi, lo, qty, lmt = str(o.get("ref") or ""), num(o.get("strike")), num(o.get("low")), o.get("qty"), num(o.get("lmt"))
    if not REF_RX.match(ref):
        return None, "علامةُ الأمر ليست علامةَ صقر"
    if not is_plain(o) or lo is None or lo != int(lo) or not 1 <= hi - lo <= SPR_WIDE:
        return None, "العقدان غيرُ مفهومين"
    if not isinstance(qty, int) or isinstance(qty, bool) or not 1 <= qty <= MAX_QTY:
        return None, f"الكميّةُ خارج حدّها (1–{MAX_QTY})"
    if o.get("side") != "BUY" or o.get("kind", "LMT") != "LMT" or o.get("tif", "DAY") != "DAY" or o.get("gat") or o.get("oca"):
        return None, "أمرُ العقدين محدَّدُ السعر لليوم وحده"
    if lmt is None or not 0.01 <= lmt <= hi - lo - 0.01 + 1e-9:
        return None, "السعرُ المحدَّد غيرُ مقبول"
    if qty * lmt * 100 > MAX_NOTIONAL:
        return None, f"مبلغُ الأمر فوق حدّه ({MAX_NOTIONAL:,.0f}$)"
    start, secs = o.get("start"), o.get("secs")
    if start is not None or secs is not None:            # ‏D1178: يبدأ دون حدّه ويرتفع إليه — للتجريبيّ وحده
        if live():
            return None, "السعرُ المتدرّج للحساب التجريبيّ وحده"
        start = num(start)
        if start is None or not 0.01 <= start < lmt or not isinstance(secs, int) or isinstance(secs, bool) or not CLIMB_S <= secs <= CLIMB_MAX:
            return None, "السعرُ المتدرّج غيرُ مقبول"
        start = round(start, 2)
    return {"sec": "SPR", "ref": ref, "sym": SPR, "expiry": str(o["expiry"]), "strike": hi, "low": lo, "right": "P", "side": "BUY", "qty": qty, "kind": "LMT", "lmt": round(lmt, 2),
            "gat": None, "oca": None, "tif": "DAY", "start": start, "secs": secs}, None


def check_kids(o: dict) -> tuple[list[dict], str | None]:
    """‏D1254: أوامرُ خروجٍ تُرسَل مع الشراء نفسِه وتعمل عند IBKR ساعةَ تنفيذه — ولو انقطع الخادمُ بينهما. للعقد نفسِه وعددِه ومجموعةٍ واحدة: وقفٌ، وبيعٌ مؤجَّل."""
    kids = o.get("with")
    if not kids:
        return [], None
    bad = [], "أوامرُ الخروج المرفقة غيرُ مقبولة"
    if o.get("side") != "BUY" or not isinstance(kids, list) or len(kids) > 2 or not all(isinstance(k, dict) and not k.get("with") for k in kids):
        return bad
    same = ("sym", "expiry", "strike", "right", "qty")
    if any(k.get("side") != "SELL" or k.get("kind") not in ("STP", "MKT") or not k.get("oca") or any(k.get(x) != o.get(x) for x in same) for k in kids):
        return bad
    if len({k["oca"] for k in kids}) != 1 or len({k["kind"] for k in kids}) != len(kids) or len({str(k.get("ref")) for k in kids} | {str(o.get("ref"))}) != len(kids) + 1:
        return bad
    out = [check_order(k) for k in kids]
    return ([], next(e for _, e in out if e)) if any(e for _, e in out) else ([q for q, _ in out], None)


def check_order(o) -> tuple[dict | None, str | None]:
    """‏D1070: أمرٌ صالحٌ بحدوده أو سببُ رفضه — دالّةٌ صافية يختبرها الحارس. عقودُ خيارات الأسهم الأمريكيّة، وأسهمُ صندوقَي الارتداد (‏D1098)."""
    if not isinstance(o, dict):
        return None, "طلبٌ غيرُ مفهوم"
    if (o.get("acct") or "paper") != ("live" if live() else "paper"):   # ‏D1107: ختمُ دفتر الأمر حسابُ هذه البوّابة نفسُه — وما لا ختمَ له فللتجريبيّ
        return None, "الأمرُ لحسابٍ غيرِ حساب البوّابة"
    if live() and (o.get("sec") not in ("STK", "SPR") or not str(o.get("ref") or "").startswith("saqr:main:")):
        return None, "الحسابُ الأساسيُّ لأسهم مسار الارتداد وعقدَي XSP معاً وحدهما"
    if live() and o.get("sec") == "SPR" and (not isinstance(o.get("qty"), int) or o["qty"] > LIVE_SPR or num(o.get("strike")) is None or num(o.get("low")) is None or num(o["strike"]) - num(o["low"]) != 1):   # ‏D1139: ما امتُحن عشراً هو ما يُرسَل
        return None, f"عقدا XSP في الحساب الأساسيّ بعرض نقطةٍ واحدة، ولا يزيد الأمرُ على {LIVE_SPR}"
    if o.get("sec") == "STK":
        return check_shares(o)
    if o.get("sec") == "BIN":
        return check_binary(o)
    if o.get("sec") == "SPR":
        return check_spread(o)
    ref, sym, exp, side, kind = str(o.get("ref") or ""), str(o.get("sym") or ""), str(o.get("expiry") or ""), o.get("side"), o.get("kind", "LMT")
    if not REF_RX.match(ref):
        return None, "علامةُ الأمر ليست علامةَ صقر"
    if not re.fullmatch(r"[A-Z]{1,6}", sym) or not re.fullmatch(r"\d{8}", exp) or o.get("right") not in ("P", "C"):
        return None, "العقدُ غيرُ مفهوم"
    try:
        strike, qty = float(o.get("strike")), o.get("qty")
    except (TypeError, ValueError):
        return None, "سعرُ التنفيذ غيرُ مفهوم"
    if not isinstance(qty, int) or isinstance(qty, bool) or not 1 <= qty <= MAX_QTY:
        return None, f"الكميّةُ خارج حدّها (1–{MAX_QTY})"
    if side not in ("BUY", "SELL") or kind not in ("LMT", "MKT", "STP", "TRAIL") or strike <= 0:
        return None, "نوعُ الأمر غيرُ مقبول"
    lmt = num(o.get("lmt")) if kind == "LMT" else None
    if kind == "LMT" and (lmt is None or not 0 < lmt <= 100):
        return None, "السعرُ المحدَّد غيرُ مقبول"
    if kind == "MKT" and (side != "SELL" or not o.get("gat")):
        return None, "أمرُ السوق للبيع المؤجَّل وحده (البيعُ قبل الإغلاق)"
    guard = {}
    if kind in ("STP", "TRAIL"):                    # ‏D1238: وقفٌ لما يُملك، مع أخيه في مجموعةٍ واحدة — فلا يُباع العقدُ مرّتين
        stop, pct = num(o.get("stop")), num(o.get("pct"))
        if side != "SELL" or not o.get("oca") or o.get("gat") or stop is None or not 0 < stop <= 100 or (kind == "TRAIL" and (pct is None or not 5 <= pct <= 50)):
            return None, "الوقفُ غيرُ مقبول: للبيع وحده، بسعره ومجموعة إلغائه"
        guard = {"stop": round(stop, 2), "pct": pct if kind == "TRAIL" else None}
    if side == "BUY" and qty * lmt * 100 > MAX_NOTIONAL:
        return None, f"مبلغُ الأمر فوق حدّه ({MAX_NOTIONAL:,.0f}$)"
    gat = o.get("gat")
    if gat is not None and not GAT_RX.match(str(gat)):
        return None, "وقتُ التفعيل غيرُ مفهوم"
    oca = o.get("oca")
    if oca is not None and not re.fullmatch(r"saqr:[a-z0-9-]{1,16}:[A-Za-z0-9_-]{1,40}:x", str(oca)):
        return None, "مجموعةُ الإلغاء المتبادل ليست لصقر"
    # ‏D1071: أمرا الخروج لعقدٍ ينتهي غداً يبقيان إلى يومه (‏GTC) — وإلا أُلغيا عند إغلاق اليوم قبل أن يعملا؛ والشراءُ لليوم وحده
    tif = o.get("tif", "DAY")
    if tif not in ("DAY", "GTC") or (tif == "GTC" and side != "SELL"):
        return None, "مدّةُ الأمر غيرُ مقبولة (الشراءُ لليوم وحده)"
    kids, err = check_kids(o)
    if err:
        return None, err
    ttl = o.get("ttl")                              # ‏D1249: شراءٌ ينقضي عند IBKR وحدَه بعد مهلته — فلا يُنفَّذ والخادمُ منقطعٌ فيبقى بلا وقف
    if ttl is not None and (side != "BUY" or not isinstance(ttl, int) or not 60 <= ttl <= 900):
        return None, "مهلةُ الأمر غيرُ مقبولة (للشراء وحده، بين دقيقةٍ وربع ساعة)"
    return {"ref": ref, "sym": sym, "expiry": exp, "strike": strike, "right": o["right"], "side": side, "qty": qty,
            "kind": kind, "lmt": lmt, "gat": gat, "oca": oca, "tif": tif, "ttl": ttl, "with": kids, **guard}, None


def num(x):
    """رقمٌ صالحٌ أو None — ‏IBKR تملأ الغائب بـnan أو بأكبر عدد (‏UNSET_DOUBLE)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and abs(v) < 1e15 else None


def _contract(c) -> dict:
    return {"sym": c.symbol, "sec": c.secType, "right": c.right or None, "strike": num(c.strike) or None,
            "expiry": c.lastTradeDateOrContractMonth or None, "mult": num(c.multiplier) or None,
            "conId": c.conId, "local": c.localSymbol or None, "ccy": c.currency or None}


class Link:
    """اتّصالٌ دائمٌ بالبوّابة يُعاد كلّما انقطع — ويرفض أيَّ حسابٍ غيرِ المقصود."""

    def __init__(self, ib=None):
        if ib is None:
            from ib_async import IB
            ib = IB()
        self.ib = ib
        self.accts: list[str] = []
        self.since: float | None = None
        self.err = ""
        self.refused = False
        self.loading = False                           # ‏D1110: الاتّصالُ يُحمِّل الأوامرَ والمراكز ولم يكتمل
        self.pnl = None
        self.day: dict[str, int] = {}                 # ‏D1070: عددُ أوامر الشراء كلَّ يوم
        self.out: dict[str, int] = {}                 # ‏D1248: وعددُ أوامر البيع
        self.one = asyncio.Lock()                      # ‏D1112: أمرٌ بعد أمر — فلا يسبق طلبٌ ثانٍ تسجيلَ الأوّل
        self.ask = asyncio.Lock()                      # ‏D1181: سؤالُ المراكز واحدٌ بعد واحد — فالثاني في ‏ib_async يُضيع جوابَ الأوّل
        self.told = 0.0                                # ‏D1181: متى طُلب ملخّصُ المراكز من جديد
        self.over: dict = {}                           # ‏D1211: ما انتهى بإغلاق يومه — وما قيّدته IBKR عليه وحده
        self.climbs: list = []                         # ‏D1178: ما يتدرّج سعرُه الآن
        self.moved: dict = {}                          # ‏D1178: ما عُدّل سعرُه من الأوامر، وما طُلب إلغاؤه
        self.cut: set = set()
        self.heard: dict = {}                          # ‏D1256: ما قالته IBKR عن كلّ أمر (الرمزُ ونصُّه) كما وصل
        self.hears = False
        self.kin: dict = {}                            # ‏D1266: مجموعةُ كلّ أمرٍ ونوعُها وأصلُه كما هي عند IBKR الآن
        self.bad_since: float | None = None            # ‏D1083: منذ متى لا تردّ البوّابة
        self.kill = lambda: os.kill(1, signal.SIGTERM)  # ‏D1083: تخرج الحاويةُ فيعيدها دوكر (unless-stopped) بدخولٍ جديد

    def _hear(self, oid, code, msg, contract=None) -> None:
        """‏D1256 (اختبارُ الأوامر 2026-12-30): متى سبق «أُلغي» نصَّ الرفض أسقطت المكتبةُ النصَّ (الأمرُ عندها انتهى)، فلم يُعرف أنّ IBKR ردّته ولا كم تقبل."""
        if oid and oid > 0 and code not in MILD and not 2100 <= code < 2200:
            self.heard[oid] = (code, str(msg))
            if len(self.heard) > 500:
                self.heard.pop(next(iter(self.heard)))

    def _listen(self, w) -> None:
        """‏D1266: المكتبةُ لا تنقل من جواب IBKR مجموعةَ أمرٍ أرسلناه إن بدّلتها — فتُحفظ كما وصلت."""
        if (tell := getattr(w, "openOrder", None)) is None:
            return

        def said(oid, contract, order, state):
            if not order.whatIf:
                self.kin[oid] = (order.ocaGroup, order.ocaType, order.parentId)
                if len(self.kin) > 500:
                    self.kin.pop(next(iter(self.kin)))
            tell(oid, contract, order, state)
        w.openOrder = said

    def connected(self) -> bool:
        # ‏D1110: أثناء إعادة الاتّصال يكون المقبسُ موصولاً قبل أن تُحمَّل الأوامرُ والمراكز — فأمرٌ يُعاد إرسالُه حينها قد يخرج مرّتين
        return bool(self.ib.isConnected()) and not self.loading and acct_ok(self.accts) and not freed_at()

    async def connect_once(self) -> None:
        self.loading = True
        if not self.hears and getattr(self.ib, "errorEvent", None) is not None:
            self.ib.errorEvent += self._hear
            self.hears = True
            self._listen(getattr(self.ib, "wrapper", None))
        try:
            await self.ib.connectAsync(GW_HOST, GW_PORT, clientId=CLIENT_ID, timeout=20, readonly=not orders_on())
        except Exception as e:  # البوّابةُ لم تُكمل دخولَها بعد، أو انقطعت
            self.since, self.err = None, f"تعذّر الاتّصالُ بالبوّابة ({type(e).__name__})"
            if live():                                 # ‏D1101: الدخولُ إلى الأساسيّ بموافقةٍ على جوال المالك (‏IB Key)
                self.err = "تنتظر البوّابةُ موافقتك على الدخول في تطبيق IBKR على جوالك"
            return
        finally:
            self.loading = False
        self.accts = list(self.ib.managedAccounts())
        if not acct_ok(self.accts):
            self.refused, self.since = True, None
            self.err = ("الحسابُ ليس حسابَ المالك الأساسيَّ المحفوظ" if live() else "الحسابُ ليس تجريبيّاً (لا يبدأ بـDU)") + " — قُطع الاتّصال ولا يُعرض منه شيء"
            self.ib.disconnect()
            return
        self.refused, self.since, self.err = False, time.time(), ""
        self.over = {}                                  # ‏D1211: اشتراكاتُ الاتّصال السابق انتهت معه
        _drop(ASKED)                                    # ‏D1101: تمّ الدخول — فالإعادةُ بعده في الحال
        try:   # ‏D1067: ربحُ اليوم كما تحسبه IBKR — اشتراكٌ يتحدّث وحده ما دام الاتّصال
            self.pnl = self.ib.reqPnL(self.accts[0])
        except Exception:
            self.pnl = None

    async def keep(self) -> None:
        while True:
            if freed_at():                                 # ‏D1122
                self.since, self.err = None, ""
                await asyncio.sleep(2)
                continue
            if not self.ib.isConnected():
                self.since = None
                await self.connect_once()
            await asyncio.sleep(REFUSE_S if self.refused else RETRY_S)

    async def probe(self) -> bool:
        """البوّابةُ تجيب؟ — ‏D1090 (2026-12-18: انقطع الوسيطُ بعد الإعادة الليليّة مرّةً ثانيةً والحارسُ يراه سليماً): ملخّصُ الحساب يأتي من
        ذاكرة ‏ib_async بعد أوّل طلبٍ فلا يكشف شيئاً، والذي توقّف هو التنفيذات — فيُسأل عنها هي (طلبٌ إلى البوّابة في كلّ مرّة)."""
        try:
            await asyncio.wait_for(self.ib.reqExecutionsAsync(), PROBE_T)
            return True
        except Exception:
            return False

    async def watch_step(self, now: float, et: dt.datetime, up: float) -> str:
        """خطوةُ الحارس (‏D1083): ok · reconnect · wait · restart · refused · held (‏D1122: فكّه المالك فلا يُعاد شيء)."""
        if freed_at():
            self.bad_since = None
            return "held"
        if self.refused:
            return "refused"
        if self.connected():
            if await self.probe():
                self.bad_since = None
                return "ok"
            self.bad_since = self.bad_since or now
            self.err = "البوّابةُ متّصلةٌ ولا تجيب — يُعاد الاتّصال"
            self.ib.disconnect()                       # ‏keep() يعيده خلال ثوانٍ
            act = "reconnect"
        else:
            self.bad_since = self.bad_since or now
            act = "wait"
        if now - self.bad_since >= DEAD_S and may_restart(et, up):
            print(f"• البوّابةُ لا تجيب منذ {int((now - self.bad_since) // 60)} دقيقة — تُعاد الحاويةُ لدخولٍ جديد", flush=True)
            self.kill()
            return "restart"
        return act

    async def watch(self) -> None:
        while True:
            await asyncio.sleep(WATCH_S)
            try:
                await self.watch_step(time.time(), et_now(), uptime_s())
            except Exception as e:                     # الحارسُ لا يسقط الوسيط
                self.err = f"تعذّر فحصُ البوّابة ({type(e).__name__})"

    async def settled(self) -> float | None:
        """‏D1101: ما يُشترى به في الأساسيّ — النقدُ المسوّى بالدولار، وما لا تعطيه IBKR لا يُشترى به."""
        summ = await asyncio.wait_for(self.ib.accountSummaryAsync(self.accts[0]), 15)
        got = {v.tag: num(v.value) for v in summ if v.account == self.accts[0] and v.currency == "USD"}
        return None if got.get("SettledCash") is None or got.get("TotalCashValue") is None else min(got["SettledCash"], got["TotalCashValue"])

    async def reserve(self) -> float:
        """‏D1139: ما يحجزه في النقد المسوّى عقدا XSP القائمان — أكثرُ ما قد يُخسر في كلّ أجل. فالعقدان يُدخلان ما حُصِّل يومَ شرائهما، ونقدُ الحساب لا يقول ما عليه."""
        by: dict = {}
        for p in await self._now(self.accts[0]):
            c = p.contract
            if getattr(c, "symbol", "") == SPR and getattr(c, "secType", "") == "OPT" and getattr(c, "right", "")[:1] == "P":
                by.setdefault(c.lastTradeDateOrContractMonth, []).append((float(c.strike), float(p.position)))
        return sum(max(0.0, *(-100 * sum(n * max(k - s, 0.0) for k, n in x) for s in (0.0, *(k for k, _ in x)))) for x in by.values())

    def health(self) -> dict:
        ok = self.connected()
        return {"connected": ok, "held": freed_at(), "paper": paper_ok(self.accts), "live": live(), **({"fp": fp(self.accts[0])} if ok and live() and not os.environ.get("IBKR_ACCT") else {}),
                "stale_since": dt.datetime.fromtimestamp(self.bad_since, dt.timezone.utc).isoformat() if self.bad_since else None,
                "account": mask(self.accts[0]) if self.accts else None,
                "since": dt.datetime.fromtimestamp(self.since, dt.timezone.utc).isoformat() if self.since else None,
                "readonly": not orders_on(), "err": self.err or None}

    def _pending(self) -> float:
        """‏D1112: ثمنُ أوامر الشراء المعلّقة — لا يُنقصها النقدُ المسوّى عند IBKR حتى تُنفَّذ. ‏D1133: والعقدُ بمئة. ‏D1139: والعقدان معاً بما يُحصَّل
        بالسالب، فثمنُهما نقطةٌ ناقص ما يُحصَّل (ولا أعرضَ من نقطةٍ في الأساسيّ)."""
        def cost(t) -> float:
            kind, px = getattr(t.contract, "secType", ""), float(num(t.order.lmtPrice) or 0)
            return 100 * (1 + px) if kind == "BAG" else 100 * px if kind == "OPT" else px
        return sum(float(getattr(t.orderStatus, "remaining", None) or t.order.totalQuantity or 0) * cost(t) for t in list(self.ib.openTrades()) if t.order.action == "BUY")

    def _by_ref(self, ref: str):
        for t in list(self.ib.trades()):
            if (t.order.orderRef or "") == ref:
                return t
        return None

    async def place(self, o: dict) -> tuple[int, dict]:
        """‏D1112: طلبٌ واحدٌ في كلّ مرّة — بين النظر في الأوامر وإرسالِ أمرٍ انتظارٌ يمرّ فيه طلبٌ ثانٍ بالعلامة نفسِها (قِيس: ثلاثةُ أوامر من ثلاثة طلبات)."""
        async with self.one:
            return await self._place(o)

    async def _place(self, o: dict) -> tuple[int, dict]:
        """‏D1070: أمرٌ واحدٌ إلى الحساب بعد حدوده — والعلامةُ المرسَلةُ من قبلُ تعيد أمرَها لا أمراً ثانياً."""
        if not orders_on():
            return 403, {"error": "الأوامرُ موقوفة — الوسيطُ للقراءة فقط"}
        if freed_at():
            return 409, {"error": FREED}
        if not self.connected():
            return 503, {"error": "البوّابةُ غيرُ متّصلة"}
        q, err = check_order(o)
        if err:
            return 422, {"error": err}
        old = self._by_ref(q["ref"])
        if old is None:                                 # ‏D1112: ذاكرةُ الوسيط قد تنقصها أوامرُ ما قبل إعادته — فتُسأل IBKR قبل كلّ أمرٍ جديد، وما لم تُجب لا يُرسَل (ويُعاد بعد دقيقة)
            await asyncio.wait_for(self.ib.reqOpenOrdersAsync(), 10)
            old = self._by_ref(q["ref"])
        if old is not None:
            if q.get("sec") == "SPR" and q["start"] is None:      # ‏D1178: العلامةُ نفسُها بحدّها الكامل — فما وقف سعرُه في الطريق يُرفع إليه
                self._lift(old, q, q["lmt"])
            if q["kind"] == "STP":
                return await self._raise(old, q)
            return self._said(old, q["ref"], True)
        if any((getattr(f.execution, "orderRef", "") or "") == q["ref"] for f in list(self.ib.fills())):
            return 200, {"ref": q["ref"], "id": None, "perm": None, "status": "Filled", "again": True}      # ‏D1098: نُفّذ قبل أن يُعاد الاتّصال فلا أمرَ له في الذاكرة
        today = dt.date.today().isoformat()
        n, top = (self.out, MAX_DAY * MAX_OUT) if q["side"] == "SELL" else (self.day, MAX_DAY)
        if n.get(today, 0) >= top:
            return 429, {"error": f"بلغت أوامرُ اليوم حدَّها ({top})"}
        if live() and q["side"] == "BUY" and q["qty"] * q["lmt"] * (1 if q.get("sec") == "STK" else 100) + self._pending() > (await self.settled() or 0) - await self.reserve():   # ‏D1133: وسعرُ العقد لكلّ واحدٍ من مئة
            return 422, {"error": "مبلغُ الأمر مع المشتريات المعلّقة فوق النقد المسوّى في الحساب"}
        from ib_async import LimitOrder, MarketOrder, Option, Stock
        stk = q.get("sec") == "STK"
        if q.get("sec") == "SPR":                        # ‏D1137: يُشترى الأدنى ويُباع الأعلى معاً — وسعرُ الأمر عند IBKR ما يُحصَّل بالسالب
            from ib_async import ComboLeg, Contract
            two = [Option(SPR, q["expiry"], k, "P", "SMART", multiplier="100", currency="USD", tradingClass=SPR) for k in (q["low"], q["strike"])]
            await asyncio.wait_for(self.ib.qualifyContractsAsync(*two), 15)
            if not all(getattr(x, "conId", 0) for x in two):
                return 422, {"error": "أحدُ العقدين غيرُ موجودٍ عند IBKR"}
            c = Contract(symbol=SPR, secType="BAG", exchange="SMART", currency="USD")
            c.comboLegs = [ComboLeg(conId=x.conId, ratio=1, action=a, exchange="SMART") for x, a in zip(two, ("BUY", "SELL"))]
            code, said = await self._go(c, LimitOrder("BUY", q["qty"], round((q["start"] or q["lmt"]) - (q["strike"] - q["low"]), 2)), q, today)
            if q["start"] and code == 200:
                self.climbs = [x for x in self.climbs if not x.done()] + [asyncio.ensure_future(self._climb(q))]
            return code, said
        c = Stock(q["sym"], "SMART", "USD", primaryExchange=q["exch"]) if stk else Option(q["sym"], q["expiry"], q["strike"], q["right"], "SMART", multiplier="100", currency="USD",
                                                                                                          **({"tradingClass": q["sym"]} if q.get("sec") == "BIN" else {}))
        got = await asyncio.wait_for(self.ib.qualifyContractsAsync(c), 15)
        if not got or not getattr(got[0], "conId", 0):
            return 422, {"error": "السهمُ غيرُ موجودٍ عند IBKR" if stk else "العقدُ غيرُ موجودٍ عند IBKR"}
        c = got[0]
        acct = self.accts[0]
        if q["side"] == "SELL":
            # لا بيعَ على المكشوف: الكميّةُ مع أوامر البيع المعلّقة لا تتجاوز ما يملكه الحساب — ومجموعةُ الإلغاء المتبادل تُعدّ مرّةً واحدة
            held = await self._held(acct, c.conId)
            groups, loose = {}, 0.0
            for t in list(self.ib.openTrades()):
                if getattr(t.contract, "conId", None) != c.conId or getattr(t.order, "action", "") != "SELL":
                    continue
                rem = float(getattr(t.orderStatus, "remaining", None) or t.order.totalQuantity or 0)
                g = getattr(t.order, "ocaGroup", "") or ""
                if g and g == q["oca"]:
                    continue
                if g:
                    groups[g] = max(groups.get(g, 0.0), rem)
                else:
                    loose += rem
            busy = loose + sum(groups.values())
            if held < q["qty"] + busy:
                return 422, {"error": f"البيعُ يتجاوز ما يملكه الحسابُ من {'السهم' if stk else 'العقد'} مع أوامر البيع المعلّقة — لا بيعَ على المكشوف (يملك {held:g} ويُباع {busy:g})"}
        if q.get("with") and any(self._by_ref(k["ref"]) for k in q["with"]):
            return 422, {"error": "علامةُ أمر خروجٍ مرفقٍ أُرسلت من قبل"}
        od = MarketOrder(q["side"], q["qty"]) if q["kind"] == "MKT" else LimitOrder(q["side"], q["qty"], q["lmt"])
        if q["kind"] == "LOC":                          # ‏D1098: محدَّدٌ في مزاد الإغلاق — ينفَّذ بسعر الإغلاق الرسميّ إن وافق حدَّه
            od.orderType = "LOC"
        if q["kind"] in ("STP", "TRAIL"):               # ‏D1238: يُحفظ عند IBKR ويعمل فيها ولو انقطع الخادم — والمتحرّكُ يصعد مع السعر عندها
            od = self._stop(q)
        return await self._go(c, od, q, today)

    @staticmethod
    def _stop(q: dict):
        from ib_async import Order
        return Order(action=q["side"], totalQuantity=q["qty"], orderType=q["kind"], **({"auxPrice": q["stop"]} if q["kind"] == "STP" else {"trailStopPrice": q["stop"], "trailingPercent": q["pct"]}))

    def _dress(self, od, q: dict) -> None:
        """علامةُ الأمر ومدّتُه وحسابُه ووقتُه ومجموعتُه."""
        od.orderRef, od.tif, od.account, od.outsideRth = q["ref"], q["tif"], self.accts[0], False
        if q.get("ttl"):
            od.tif, od.goodTillDate = "GTD", (et_now() + dt.timedelta(seconds=q["ttl"])).strftime("%Y%m%d %H:%M:%S") + " US/Eastern"      # بصيغة المؤجَّل المجرَّبة
        if q["gat"]:
            od.goodAfterTime = q["gat"]
        if q["oca"]:
            od.ocaGroup, od.ocaType = q["oca"], 1

    def _lift(self, t, q: dict, px: float) -> bool:
        """‏D1178: يُرفع سعرُ أمر العقدين القائمِ نفسِه — تعديلٌ لا أمرٌ ثانٍ، فلا يُشترى مرّتين. ولا يُخفَض، ولا يُمسّ ما انتهى أو طُلب إلغاؤه، ولا الحسابُ الأساسيّ."""
        if t is None or live() or not orders_on() or freed_at() or not self.connected():
            return False
        st, od, old = t.orderStatus.status, t.order, num(t.order.lmtPrice)
        if st in SHUT or od.orderId in self.cut or getattr(t.contract, "secType", "") != "BAG" or od.action != "BUY" or old is None:
            return False
        new = round(px - (q["strike"] - q["low"]), 2)
        if new > old + 1e-9 or (st == "ValidationError" and new >= old):      # وما ردّته IBKR من تعديلٍ فالأمرُ على سعره قبله — فيُعاد
            od.lmtPrice = new
            self.moved[od.orderId] = t
            self.ib.placeOrder(t.contract, od)
        return True

    async def _raise(self, t, q: dict) -> tuple[int, dict]:
        """‏D1252 (اختبارُ الأوامر 2026-12-30): إلغاءُ وقفٍ يُلغي عند IBKR كلَّ ما في مجموعته — فسقط معه البيعُ قبل الإغلاق. فالوقفُ يُرفع في أمره
        نفسِه بعلامته: لا لحظةَ بلا وقف، ولا يُخفَض. وما ردّته IBKR فالأمرُ على سعره قبله، ويُقال رفضُه."""
        od, was = t.order, num(t.order.auxPrice)
        if t.orderStatus.status in SHUT or od.orderId in self.cut or was is None or q["stop"] <= was + 1e-9:
            return self._said(t, q["ref"], True)
        mine = tuple(getattr(od, k, None) for k in KIN)
        now = self.kin.get(od.orderId) or mine
        for way in dict.fromkeys((now, (*now[:2], 0), mine)):               # ‏D1266: ما أُرسل مع الشراء تردّ IBKR رفعَه بمجموعته الأولى (الرمز 10326) — فيُرفع بما هو عليه عندها
            n = len(getattr(t, "log", None) or [])
            for k, v in zip(KIN, way):
                setattr(od, k, v)
            od.auxPrice = q["stop"]
            self.moved[od.orderId] = t
            self.ib.placeOrder(t.contract, od)
            await asyncio.sleep(1.5)
            bad = next((e for e in list(getattr(t, "log", None) or [])[n:] if getattr(e, "errorCode", 0)), None)
            if bad is None or t.orderStatus.status == "Filled":
                return self._said(t, q["ref"], True)
            od.auxPrice = was
            print(f"• ردّت IBKR رفعَ الوقف {q['ref']} بمجموعته {way} وأُرسل بـ{mine}: {bad.errorCode} {str(bad.message)[:300]}", flush=True)
            try:                                        # المكتبةُ تعدّ ردَّ التعديل إلغاءً والأمرُ قائم — فتُسأل IBKR عن حاله، فلا يغيب عمّن يتابعه
                await asyncio.wait_for(self.ib.reqOpenOrdersAsync(), 10)
            except asyncio.TimeoutError:
                pass
            if bad.errorCode != 10326 or t.orderStatus.status in SHUT:
                break
        for k, v in zip(KIN, now):
            setattr(od, k, v)
        return 422, {"error": f"رفضته IBKR (الرمز {bad.errorCode})"}

    async def _climb(self, q: dict) -> None:
        """‏D1178 (المالك 2026-12-25: «جرّب الشراء بسعر أفضل على الحساب التجريبيّ»): سعرُ الأمر من ‏start إلى حدّه ‏lmt بخطىً متساويةٍ في ‏secs ثانية — ويقف متى نُفّذ أو أُلغي."""
        n = max(1, q["secs"] // CLIMB_S)
        try:
            for i in range(1, n + 1):
                await asyncio.sleep(CLIMB_S)
                async with self.one:                    # لا يُعدَّل وأمرٌ أو إلغاءٌ في طريقه — ويُبحث عنه من جديدٍ كلَّ مرّة، فقد يُعاد الاتّصالُ بينهما
                    if not self._lift(self._by_ref(q["ref"]), q, round(q["start"] + (q["lmt"] - q["start"]) * i / n, 2)):
                        return
        except Exception as e:                          # noqa: BLE001 — والتطبيقُ يرفعه إلى حدّه قبل الإغلاق
            print(f"• وقف تدرّجُ سعر الأمر {q['ref']}: {type(e).__name__}", flush=True)

    async def _now(self, acct: str) -> list:
        async with self.ask:
            rows = await asyncio.wait_for(self.ib.reqPositionsAsync(), 8)
        return [p for p in rows or [] if getattr(p, "account", acct) == acct]

    async def _whole(self, acct: str) -> bool | None:
        """‏D1181 (قِيس 2026-12-25): سُئلت البوّابةُ عن ملخّص المراكز لحظةَ دخولها قبل أن تُحمّلها فأجابت بلا شيء، ولا يصل بعدها إلا ما تغيّر سعرُه — فبقيت «مراكز 0» يومَ العطلة وفي الحساب سبعة.
        فتُقابَل القائمةُ بما في الحساب الآن، وما نقص منها يُطلب من جديد: يُوقف الطلبُ ثمّ يُعاد (وإعادتُه بلا إيقافٍ لا تُجاب). ويعود بـTrue إن اكتملت، وNone ما لم تُجب البوّابة."""
        def have() -> dict:
            return {p.contract.conId: float(p.position) for p in self.ib.portfolio(acct) if p.position}
        try:
            want = {p.contract.conId: float(p.position) for p in await self._now(acct) if p.position}
        except asyncio.TimeoutError:
            return None
        if have() != want and time.time() - self.told >= TELL_S:
            self.told = time.time()
            self.ib.client.reqAccountUpdates(False, acct)
            try:
                await asyncio.wait_for(self.ib.reqAccountUpdatesAsync(acct), 10)
            except asyncio.TimeoutError:
                pass
        return have() == want

    async def _held(self, acct: str, con: int) -> float:
        """‏D1138: ما يملكه الحسابُ من العقد كما تقوله IBKR لحظةَ البيع — لا من القائمة المحفوظة: طلبُها عند الاتّصال إن لم يُجَب بقيت فارغةً بلا خبر، فيُرفض كلُّ بيعٍ (قِيس 2026-12-23: خمسٌ وعشرون
        محاولةً لبيع عقدٍ في الحساب). وما لم تُجب فمن مراكز الملخّص، وهي اشتراكٌ آخر."""
        try:
            rows = await self._now(acct)
        except asyncio.TimeoutError:
            rows = self.ib.portfolio(acct)
        return sum(float(p.position) for p in rows if p.contract.conId == con)

    async def _go(self, c, od, q: dict, today: str) -> tuple[int, dict]:
        """البابُ الواحدُ إلى IBKR — بعلامة الأمر ومدّته وحسابه."""
        from ib_async import MarketOrder
        self._dress(od, q)
        kids = q.get("with") or []
        if kids:                                        # ‏D1254: لا يعمل الشراءُ عند IBKR حتى يصلها آخرُ أوامر خروجه — فتُقبل معاً، وتقوم بتنفيذه وتسقط بسقوطه
            od.orderId, od.transmit = self.ib.client.getReqId(), False
        t = self.ib.placeOrder(c, od)
        for i, k in enumerate(kids):
            x = MarketOrder(k["side"], k["qty"]) if k["kind"] == "MKT" else self._stop(k)
            self._dress(x, k)
            x.parentId, x.transmit = od.orderId, i == len(kids) - 1
            self.ib.placeOrder(c, x)
            self.out[today] = self.out.get(today, 0) + 1
        n = self.out if od.action == "SELL" else self.day
        n[today] = n.get(today, 0) + 1
        await asyncio.sleep(1.5)
        return self._said(t, q["ref"], False)

    def _said(self, t, ref: str, again: bool) -> tuple[int, dict]:
        """حالُ الأمر عند IBKR — وما رفضته ولم يُنفَّذ منه شيءٌ رفضٌ برمزه لا «أُرسل» (‏D1098)؛ ونصُّ الرفض في سجلّ الحاوية."""
        bad = next((e for e in reversed(getattr(t, "log", None) or []) if getattr(e, "errorCode", 0)), None)
        oid, st = t.order.orderId, t.orderStatus.status
        code, msg = (bad.errorCode, str(bad.message)) if bad is not None else self.heard.get(oid, (0, ""))
        if st in ("Cancelled", "ApiCancelled", "Inactive") and (code or st != "Inactive") and not num(getattr(t.orderStatus, "filled", 0)):      # ‏D1256: وما أُلغي بلا نصٍّ ولم نطلبه فهو ردٌّ أيضاً
            if not again:
                print(f"• رفضت IBKR الأمرَ {ref}: {code} {msg[:300]}", flush=True)
            if code not in (0, 202):                    # ‏202 إلغاءٌ طلبناه
                return 422, {"error": f"رفضته IBKR (الرمز {code})"}
            if oid not in self.cut:         # ‏D1249 (قِيس 2026-12-30): أو لم نطلبه — حدُّ السعر فوق ما تقبله عن سعرها (وهو متأخّرٌ ربعَ ساعة)، ويُقال كم تقبل؛ أو أُلغي في تطبيقها
                cap, mkt = (re.search(rf"{w} (\d+(?:\.\d+)?)", msg) for w in ("aggressive than", "market price of"))
                return 200, {"ref": ref, "id": oid, "perm": t.order.permId, "status": st, "again": again, "dropped": True,
                             "cap": float(cap[1]) if cap else None, "mkt": float(mkt[1]) if mkt else None}
        return 200, {"ref": ref, "id": t.order.orderId, "perm": t.order.permId, "status": t.orderStatus.status, "again": again}

    async def quotes(self, o) -> tuple[int, dict]:
        """‏D1107: طلبُ العقد الثنائيّ وعرضُه كما تقولهما IBKR الآن — قراءةٌ بلا أمر، ولو كان الوسيطُ للقراءة. ويُقال نوعُ البيان (3 · 4 متأخّرٌ ربعَ ساعة)، وما لم يصل يبقى None."""
        legs, err = check_quotes(o)
        if err:
            return 422, {"error": err}
        if not self.connected():
            return 503, {"error": "البوّابةُ غيرُ متّصلة"}
        from ib_async import Option
        cs = [Option(g["sym"], g["expiry"], g["strike"], g["right"], "SMART", multiplier="100", currency="USD") if is_stock_opt(g) else
              Option(g.get("sym") or BIN, g["expiry"], g["strike"], g["right"], "CBOE", multiplier="100", currency="USD", tradingClass=g.get("sym") or BIN) for g in legs]
        await asyncio.wait_for(self.ib.qualifyContractsAsync(*cs), 12)
        if not all(getattr(c, "conId", 0) for c in cs):
            return 422, {"error": "العقدُ غيرُ موجودٍ عند IBKR"}
        late = set()

        def heard(_id, code, _msg, contract=None):
            if code == 10167:                           # «لا اشتراكَ فالمعروضُ متأخّر»
                late.add(getattr(contract, "conId", None))
        self.ib.errorEvent += heard
        self.ib.reqMarketDataType(4)
        ts = [self.ib.reqMktData(c, "", False, False) for c in cs]
        for t in ts:                                    # ‏ib_async يعيد كائنَ العقد من القراءة السابقة بأسعاره — فلا يُقرأ قديمُه جديداً
            t.bid = t.ask = t.last = t.bidSize = t.askSize = math.nan
        ok = lambda x: x if (x := num(x)) and x > 0 else None      # noqa: E731 — ‏−1 عند IBKR: لا طلبَ أو لا عرض
        try:
            for _ in range(int(QUOTE_S * 2)):
                await asyncio.sleep(0.5)
                if all(ok(t.ask) and num(t.askSize) is not None for t in ts):
                    break
        finally:
            self.ib.errorEvent -= heard
            for c in cs:
                self.ib.cancelMktData(c)
        return 200, {"at": dt.datetime.now(dt.timezone.utc).isoformat(),
                     "quotes": [{**g, "bid": ok(t.bid), "ask": ok(t.ask), "bid_size": num(t.bidSize), "ask_size": num(t.askSize), "last": ok(t.last), "type": 3 if c.conId in late else getattr(t, "marketDataType", None)}
                                for g, t, c in zip(legs, ts, cs)]}

    async def cancel(self, prefix: str) -> tuple[int, dict]:
        """‏D1070: إلغاءُ أوامر صقر المفتوحة ببادئة علامتها — ولا يمسّ أمراً بغير علامة صقر."""
        if not orders_on():
            return 403, {"error": "الأوامرُ موقوفة — الوسيطُ للقراءة فقط"}
        if not self.connected():
            return 503, {"error": "البوّابةُ غيرُ متّصلة"}
        if not re.fullmatch(r"saqr:[a-z0-9-]{1,16}(:[A-Za-z0-9_-]{1,40})?(:[a-z]{1,4})?", str(prefix or "")):
            return 422, {"error": "البادئةُ ليست لصقر"}
        n = 0
        async with self.one:                            # ‏D1112: بعد أمرٍ في طريقه — فلا يفوت الإيقافَ أمرٌ لم يُسجَّل بعد
            open_ = list(self.ib.openTrades())
            lost = [t for i, t in self.moved.items() if i not in self.cut and t not in open_ and t.orderStatus.status != "Filled"]      # ‏D1178: رفضُ التعديل تعدّه المكتبةُ إلغاءً والأمرُ قائمٌ عند IBKR — فيُطلب إلغاؤه منها أيضاً
            for t in open_ + lost:
                ref = t.order.orderRef or ""
                if ref.startswith(str(prefix)) and ref.startswith("saqr:"):
                    self.cut.add(getattr(t.order, "orderId", None))
                    self.ib.cancelOrder(t.order)
                    n += 1
        await asyncio.sleep(1.0)
        return 200, {"cancelled": n}

    async def _ended(self, fills: list, acct: str) -> dict:
        """‏D1211 (المالك 2026-12-29: «وجدت الخسارة هل هي مقصودة»): العقدُ المنتهي يخرج بتنفيذٍ سعرُه صفرٌ بلا علامة أمر، وحقُّه يُدفع
        نقداً خارج ربح اليوم — فيُقال كم قيّدت IBKR عليه وحده: رقمٌ، أو None إن لم يدخل في يومها، ولا يُقال شيءٌ قبل أن يصل جوابُها."""
        ids = {f.contract.conId for f in fills if f.contract.secType == "OPT" and not f.execution.orderRef and f.execution.price == 0}
        new = [i for i in ids if i not in self.over]
        for i in new:
            self.over[i] = self.ib.reqPnLSingle(acct, "", i)
        for _ in range(20 if new else 0):              # الجوابُ في أقلَّ من ثانية، وما تأخّر يصل مع اللقطة التالية
            if all(num(self.over[i].value) is not None for i in new):
                break
            await asyncio.sleep(0.1)
        return {i: num(self.over[i].realizedPnL) for i in ids if num(self.over[i].value) is not None}

    async def snapshot(self) -> dict | None:
        if not self.connected():
            return None
        ib, acct = self.ib, self.accts[0]
        summ = await asyncio.wait_for(ib.accountSummaryAsync(acct), 15)
        summary = {t: None for t in WANT}
        ccy = None
        for v in summ:
            if v.tag in WANT and v.account == acct:
                summary[v.tag] = num(v.value)
                ccy = ccy or v.currency
        full = await self._whole(acct)
        positions = [{**_contract(p.contract), "qty": num(p.position), "avg": num(p.averageCost),
                      "px": num(p.marketPrice), "mv": num(p.marketValue), "upnl": num(p.unrealizedPNL),
                      "rpnl": num(p.realizedPNL)} for p in ib.portfolio(acct)]
        orders = [{**_contract(t.contract), "id": t.order.orderId, "perm": t.order.permId,
                   "ref": t.order.orderRef or None, "side": t.order.action, "qty": num(t.order.totalQuantity),
                   "type": t.order.orderType, "lmt": num(t.order.lmtPrice), "status": t.orderStatus.status,
                   "stop": num(t.order.trailStopPrice if t.order.orderType == "TRAIL" else t.order.auxPrice) if t.order.orderType in ("STP", "TRAIL") else None,
                   "filled": num(t.orderStatus.filled)} for t in ib.openTrades()]
        fills = await asyncio.wait_for(ib.reqExecutionsAsync(), 15)
        # ‏D1140: ما يعود به الطلبُ نسخٌ جديدةٌ بعمولةٍ فارغة (صفرٌ بلا معرّف)، والعمولةُ حين تصل تُكتب في التنفيذ المحفوظ وحده — فتُقرأ منه، والفارغةُ لم تصل بعد لا صفر
        seen = {f.execution.execId: f.commissionReport for f in list(ib.fills())}
        try:
            over = await self._ended(fills, acct)
        except Exception:                              # خبرٌ للعرض وحده — لا تسقط به لقطةٌ تُقيَّد منها الأوامر
            over = {}
        fl = []
        for f in fills:
            e = f.execution
            cr = seen.get(e.execId) or f.commissionReport
            fl.append({**_contract(f.contract), "t": e.time.isoformat() if e.time else None, "side": e.side,
                       "qty": num(e.shares), "px": num(e.price), "ref": e.orderRef or None, "exec": e.execId,
                       "fee": num(cr.commission) if cr and cr.execId else None,
                       **({"rpnl": over[f.contract.conId]} if not e.orderRef and e.price == 0 and f.contract.conId in over else {})})
        pn = self.pnl
        pnl = {"daily": num(getattr(pn, "dailyPnL", None)), "unreal": num(getattr(pn, "unrealizedPnL", None)),
               "real": num(getattr(pn, "realizedPnL", None))}
        # ‏D1067: سجلُّ الأوامر — المنفّذةُ والملغاةُ كما في تبويب الأوامر في IBKR (أحدثُها أوّلاً، عشرون على الأكثر)
        try:
            done = await asyncio.wait_for(ib.reqCompletedOrdersAsync(False), 15)
        except asyncio.TimeoutError:
            done = []
        # ‏D1087 (فحصُ منتصف الجلسة 2026-12-17: «Filled 0.0 / 0.0 · بلا سعرٍ ولا وقت»): الأوامرُ المكتملةُ من IBKR بلا حال تنفيذٍ ولا سجلّ —
        # الكميّةُ المنفّذة في ‏order.filledQuantity، والمتوسّطُ والوقتُ من تنفيذات اليوم بالمعرّف الدائم (‏permId)، وما لا مصدرَ له غيرُ متوفّر
        ex: dict = {}
        bag = {f.execution.permId for f in fills if getattr(f.contract, "secType", "") == "BAG"}
        for f in fills:
            e = f.execution
            if e.permId in bag and f.contract.secType != "BAG":      # ‏D1137: تنفيذا العقدين بمعرّف أمرهما — والسجلُّ بالأمر وحده
                continue
            q, v, tm = ex.get(e.permId, (0.0, 0.0, None))
            ex[e.permId] = (q + (num(e.shares) or 0), v + (num(e.shares) or 0) * (num(e.price) or 0), max(x for x in (tm, e.time) if x) if (tm or e.time) else None)
        hist = []
        for t in done:
            o, s = t.order, t.orderStatus
            e = ex.get(getattr(o, "permId", None))
            filled = num(s.filled) or num(getattr(o, "filledQuantity", None)) or (e[0] if e else None) or 0.0
            avg = num(s.avgFillPrice) or ((e[1] / e[0]) if e and e[0] else None)
            last = t.log[-1].time if getattr(t, "log", None) else (e[2] if e else None)
            hist.append({**_contract(t.contract), "side": o.action, "qty": num(o.totalQuantity) or filled or None,
                         "type": o.orderType, "lmt": num(o.lmtPrice), "status": s.status,
                         "filled": filled, "avg": round(avg, 4) if avg else None,
                         "ref": o.orderRef or None, "t": last.isoformat() if last else None})
        hist.sort(key=lambda h: h["t"] or "", reverse=True)
        return {"account": mask(acct), "paper": not live(), "ccy": ccy, "at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "summary": summary, "pnl": pnl, "positions": positions, "full": full, "orders": orders, "fills": fl, "history": hist[:20]}


FREED = "الحسابُ مفصولٌ بطلبك — أعِد الربطَ أوّلاً"


def _reply(code: int, body: dict) -> bytes:
    data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
    head = (f"HTTP/1.1 {code} {'OK' if code == 200 else 'ERR'}\r\nContent-Type: application/json; charset=utf-8\r\n"
            f"Content-Length: {len(data)}\r\nConnection: close\r\n\r\n")
    return head.encode("ascii") + data


async def route(link: Link, method: str, path: str, hdr: dict, body: bytes = b"") -> tuple[int, dict]:
    if path == "/ping":
        return 200, {"ok": True}
    tok = token()
    if not tok or not hmac.compare_digest(hdr.get("x-bridge-token", ""), tok):
        return 401, {"error": "رمزُ الوسيط مفقودٌ أو غيرُ مطابق"}
    if method == "POST" and path == "/hold":
        # ‏D1122: الفكُّ يُكتب أوّلاً ثمّ تُعاد الحاويةُ فتخرج الجلسةُ من IBKR، والإعادةُ يكفيها رفعُ الملفّ — فالبوّابةُ تنتظره
        try:
            on = json.loads(body.decode("utf-8") or "{}").get("on")
        except (ValueError, UnicodeDecodeError, AttributeError):
            on = None
        if not isinstance(on, bool):
            return 400, {"error": "طلبٌ غيرُ مفهوم"}
        was = freed_at()
        if not on and was and live():                   # المالكُ أمام جواله — فيُطلب الدخولُ في الحال
            with open(NOW, "w") as f:
                f.write("1")
        at = hold(on)
        if on and not was:
            asyncio.get_running_loop().call_later(1.0, link.kill)
        return 200, {"held": at}
    if method == "POST" and path == "/reconnect":
        if freed_at():
            return 409, {"error": FREED}
        # ‏D1091 (المالك 2026-12-18: «ضع حالةَ الاتّصال بالوسيط وبنفس الصفّ زرَّ تحديثٍ يدويّ… لمثل هذه الظروف أعمل له تحديثاً بنفسي»):
        # إعادةُ الحاوية كلِّها لدخولٍ جديد — ما أصلح العطلَ مرّتين — ولا تُعاد قبل دقيقتين من آخر إعادة؛ والأوامرُ المودَعة عند IBKR باقية
        if uptime_s() < 120:
            return 429, {"error": "أُعيدت البوّابةُ قبل قليل — تتّصل الآن"}
        if live():                                      # ‏D1101: طلبُ موافقةٍ جديدٌ في الحال — المالكُ أمام جواله
            with open(NOW, "w") as f:
                f.write("1")
        asyncio.get_running_loop().call_later(1.0, link.kill)
        return 202, {"restarting": True}
    if method == "POST" and path in ("/order", "/cancel"):
        # ‏D1070: الأوامرُ — وبلا ‏IBKR_READONLY=no تُرفض كلُّها
        if not orders_on():
            return 403, {"error": "الأوامرُ موقوفة — الوسيطُ للقراءة فقط"}
        try:
            o = json.loads(body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return 400, {"error": "طلبٌ غيرُ مفهوم"}
        try:
            if path == "/order":
                return await link.place(o)
            return await link.cancel(o.get("prefix") if isinstance(o, dict) else None)
        except asyncio.TimeoutError:
            return 504, {"error": "لم تردّ البوّابةُ في وقتها"}
    if method == "POST" and path == "/quotes":
        # ‏D1107: قراءةُ أسعارٍ بلا أمر — تعمل والوسيطُ للقراءة، لأيّ الحسابين
        try:
            return await link.quotes(json.loads(body.decode("utf-8") or "{}"))
        except (ValueError, UnicodeDecodeError):
            return 400, {"error": "طلبٌ غيرُ مفهوم"}
        except asyncio.TimeoutError:
            return 504, {"error": "لم تردّ البوّابةُ في وقتها"}
    if method != "GET":
        return 405, {"error": "الوسيطُ للقراءة فقط"}
    if path == "/health":
        return 200, link.health()
    if path == "/snapshot":
        if not link.connected():
            return 503, {"error": "البوّابةُ غيرُ متّصلة", **link.health()}
        try:
            return 200, await link.snapshot()
        except asyncio.TimeoutError:
            link.bad_since = link.bad_since or time.time()          # ‏D1090: لقطةٌ لا تأتي عطلٌ يراه الحارسُ أيضاً
            return 504, {"error": "لم تردّ البوّابةُ في وقتها"}
    return 404, {"error": "لا مسارَ بهذا الاسم"}


async def handle(link: Link, reader, writer) -> None:
    try:
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 10)
        lines = head.decode("latin-1").split("\r\n")
        method, path = lines[0].split(" ")[:2]
        hdr = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                hdr[k.strip().lower()] = v.strip()
        n = int(hdr.get("content-length") or 0)
        if n > 4096:
            raise ValueError("body")
        body = await asyncio.wait_for(reader.readexactly(n), 10) if n else b""
        code, body = await route(link, method, path.split("?")[0], hdr, body)
    except Exception as e:
        code, body = 400, {"error": f"طلبٌ غيرُ مفهوم ({type(e).__name__})"}
    try:
        writer.write(_reply(code, body))
        await writer.drain()
    finally:
        writer.close()


async def main() -> None:
    link = Link()
    asyncio.ensure_future(link.keep())
    asyncio.ensure_future(link.watch())                 # ‏D1083
    server = await asyncio.start_server(lambda r, w: handle(link, r, w), *LISTEN)
    print("• الوسيطُ يستمع على", LISTEN[1], "· الرمز:", "موجود" if token() else "غائب — كلُّ طلبٍ يُرفض")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    {"login-gate": login_gate, "hold-gate": hold_gate}.get("".join(sys.argv[1:]), lambda: asyncio.run(main()))()
