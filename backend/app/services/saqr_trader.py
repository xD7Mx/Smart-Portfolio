"""صقر — وكيلُ التداول الآليّ لعقود الخيارات الأمريكية (‏D763 · بأمر المالك 2026-11-18).

«أضف تبويباً اسمه صقر… وكيلُ تداولٍ آليّ… يبدأ من ميزانية 100 دولار ويحاول أن يوصلها إلى 10,000… السوقُ الأمريكيّ كاملٌ قدّام عينه،
عقودُ الخيارات كاملة والسترايكات كاملة… يختار بحسب الميزانية الموجودة في المحفظة… لازم يفهم أنّ الموضوع جدّ، ما هو محاكاة ولا لعب».

فصقرٌ يدير **محفظةَ خياراتٍ مستقلّة** (لا تمسّ محفظةَ المالك السعودية ولا أرقامَها): نقدٌ ومراكزُ وصفقاتٌ مغلقة ومنحنى رأس مال.
والتنفيذُ بأسعار السوق الحقيقية لحظتَها — الشراءُ بسعر العرض والبيعُ بسعر الطلب وعمولةُ الوسيط على كلّ عقد — حتى يُربط وسيطٌ (‏IBKR)؛
فالنتيجةُ ما كان سيحدث فعلاً لا ما يُتمنّى. وكلُّ قرارٍ (دخولٌ أو رفضٌ أو خروج) مكتوبٌ بسببه في سجلّ التطبيق — ولا يُرسل صقرُ التداول إلى تلغرام شيئاً (‏D767 بأمر المالك:
«تلغرامُ للتقارير اليومية ومهامّ صقر الأساسية وحدها»).

الدخولُ (كلّ عشرين دقيقة في الجلسة الرسمية، ومقعدٌ شاغرٌ ونقدٌ يكفي):
  ١ السوقُ كلُّه (‏D766): كلُّ ورقةٍ لها عقودُ خيارات (دليلُ سيبوي) وسائلة، والأساسُ أوّلاً (‏saqr_universe: لا شطبَ ولا ضيقَ ماليّ ولا ضعفَ
    ولا خسارةً محترقة ولا دينَ مفرط ولا صندوقَ مرفوع)، ثمّ المسارُ من المُصفّي نفسِه.
  ٢ الاتجاهُ من المسار، والخبرُ القويُّ المعاكس يُسقطه (قراءةُ النموذج لعناوين عشرة أيام).
  ٣ لا يعاكس حركةَ اليوم، ولا يدخل قبل أرباح الشركة بثلاثة أيام (ينهار التذبذبُ بعدها).
  ٤ العقد: أجلُ 21–200 يوماً، عرضٌ وطلبٌ حيّان بفارقٍ ≤ 8٪، اهتمامٌ مفتوح ≥ 100، دلتا 0.35–0.80، تعادلٌ دون الهدف الفنيّ وعائدٌ عنده،
     تآكلٌ يوميّ ≤ 3٪ — ثمّ حكمُ المستشار بيونانياته كلِّها «مناسب» لا «بحذر».
  ٥ الحجم بالطبقة: دون 500 دولار نصفُ رأس المال لمركزين، ودون 2,000 ثلثُه لثلاثة، ودون 10,000 خُمسُه لخمسة، وما فوقها عُشرُه لثمانية.
بوّاباتٌ تمنع الدخول: أوّلُ ربع ساعةٍ وآخرُ عشرين دقيقةً من الجلسة، وحدثٌ اقتصاديٌّ عالي الأثر قريب (قرارُ الفيدراليّ يوماً كاملاً)،
وخسارةُ اليوم 15٪ (قاطع)، وثلاثُ صفقاتٍ في اليوم، ولا عودةَ إلى سهمٍ خرج بوقفٍ قبل خمسة أيام.
الخروجُ (كلّ خمس دقائق): وقفٌ عند 60٪ من سعر الشراء، ومن +50٪ يرتفع الوقفُ إلى الدخول ومن +80٪ إلى 75٪ من القمّة، وجنيٌ عند التضاعف
أو بلوغِ السهم الهدفَ، وخروجٌ قبل 14 يوماً من الانتهاء، وعند انكسار الأطروحة."""
import asyncio
import hashlib
import json
import math
import os
import time
from datetime import datetime, timedelta, timezone

from loguru import logger

from app.services import option_picks as OP
from app.services import chart_scan as CS                 # noqa: E402  ‏D1007: سطرُ الرسم الفنيّ للبطاقة

START, GOAL = 100.0, 10_000.0
PATHS = ("dip", "rng", "trend", "fwd", "gap", "vol", "hi52")          # ‏D1098: علاماتُ المسارات على المركز — كلٌّ يخرج بقاعدته وحدها
FEE = 0.65                                    # عمولةُ الوسيط لكلّ عقدٍ في كلّ اتّجاه (‏IBKR)
RULES = {"min_oi": 100, "max_spread": 0.08, "min_delta": 0.35, "max_delta": 0.80, "min_rr": 0.6, "min_pop": 0.25}
MIN_DTE, MAX_DTE = 21, 200
EXP_TARGETS = (30, 60, 120)
MAX_BURN = 0.03                               # التآكلُ اليوميّ ≤ 3٪ من قيمة العقد
STOP = 0.60                                   # الوقف: سعرُ الطلب 60٪ من سعر الشراء
TRAIL_BE, TRAIL_ON, TRAIL_KEEP = 1.5, 1.8, 0.75
TAKE = 2.0
EXIT_DTE = 14
OPEN_WAIT, CLOSE_WAIT = 15, 20                # دقائق
EVENT_BEFORE_H, FED_BEFORE_H, EVENT_AFTER_M = 2, 24, 30
# ‏D764 (قيس على الخادم 2026-11-18): «محضرُ الفيدراليّ» عالي الأثر في التقويم وكان يحجب يومَ التداول كلَّه كقرار الفائدة — فاليومُ الكاملُ للقرار
# وبيانِه ومؤتمرِه وتوقّعاتِه وحدها، والمحضرُ والخطاباتُ ساعتان كسائر الأحداث العالية الأثر
FED_RX = ("FOMC Statement", "Federal Funds Rate", "FOMC Press Conference", "FOMC Economic Projections")
DAY_LOSS = 0.15
MAX_NEW_DAY = 3
COOL_DAYS = 5
EARN_DAYS = 3
FIGHT_PCT = 1.0                               # لا شراءَ والسهمُ يهبط اليومَ أكثر من 1٪ (ولا بيعَ وهو يصعد)
SCAN_EVERY = 20 * 60
SHORTLIST, DEEP = 24, 8
TIERS = ((500, 0.50, 2), (2000, 0.30, 3), (10_000, 0.20, 5), (math.inf, 0.10, 8))
# ‏D764: سوقان ودفتران — الأمريكيّ (عقودٌ وأسهم) والسعوديّ (أسهمٌ وحدها)، والهدفُ مئةُ ضعفٍ لكلٍّ منهما
MARKETS = {"us": {"file": "ledger.json", "ccy": "USD", "start": START, "broker": "IBKR"},
           "sa": {"file": "ledger_sa.json", "ccy": "SAR", "start": 1_000.0, "broker": "الوسيط السعوديّ"},
           # ‏D1107 (المالك 2026-12-22: «حافظ عليه من النزيف لأنّ المال حقيقيّ… وبإمكانك عملُ التجارب على محفظة صقر العادية»): محفظةُ التجارب —
           # السوقُ الأمريكيُّ نفسُه وقواعدُه، محاكاةٌ بلا وسيط. ولا دفترَ لها حتى يبدأ الحسابُ الأساسيّ فتنتقل إليها محفظةُ صقر بسجلّها كلِّه
           "lab": {"file": "ledger_lab.json", "ccy": "USD", "start": START, "broker": "محاكاة"},
           # ‏D1133 (المالك 2026-12-23: «محفظة صقر هي مختلفة عن حساب الوسيط لا تدمجها»): محفظةُ صقر نفسُها متى بدأ الحسابُ الأساسيُّ دفترَه عند الوسيط —
           # برأس مالها ومراكزها وسجلّها كلِّه، محاكاةً بأسعار السوق — إلى جانب محفظة التجارب التي تمشي على تاريخه. ولا دفترَ لها قبل ذلك
           "own": {"file": "ledger_saqr.json", "ccy": "USD", "start": START, "broker": "محاكاة"}}
SIMS = ("own", "lab")                         # محاكاةٌ بلا وسيط، تعمل بعد الحساب في الأعمال نفسِها (‏beside)
GOAL_X = 100
FEE_SA = 0.00155                              # عمولةُ الوسيط السعوديّ مع ضريبتها لكلّ جهة
STOCK_STOP = 0.93                             # وقفُ السهم: −7٪
STOCK_TRAIL = (1.08, 1.12, 0.94)              # من +8٪ إلى الدخول، ومن +12٪ إلى 94٪ من القمّة
STOCK_TIME_DAYS, STOCK_TIME_GAIN = 42, 1.03   # سهمٌ لم يتقدّم 3٪ في ستّة أسابيع يُحرّر مالُه
REASON_AR = {"lmt": "أمرُ الإغلاق بسعرٍ محدَّد", "tp": "بلغ أمرُ جني الربح", "sl": "بلغ أمرُ وقف الخسارة", "stop": "بلغ الوقف", "trail": "وقفٌ متحرّكٌ يحمي الربح", "take": "بلغ الهدف — جنيُ الربح", "target": "بلغ السهمُ الهدف",
             "time": "اقترب الأجل", "hold": "أتمّ مدّتَه المقيسة", "broken": "انكسرت الأطروحة", "manual": "إغلاقٌ يدويّ من المالك", "stale": "لم يتقدّم — يُحرَّر المال",
             "regime": "انقلب السوقُ العامّ", "geo": "خطرٌ جيوسياسيّ", "results": "نتائجُ ربعيةٌ مخيّبة",
             "algo": "انقلبت الخوارزمية", "expiry": "يومُ الانتهاء", "rebound": "اكتمل الارتداد", "settled": "حُسم بإغلاق المؤشر",
             "lock": "نزل إلى الوقف المتحرك", "flip": "انقلبت جهة السوق", "eod": "انتهى يوم المضاربة"}   # ‏D908: مؤشّران من الثلاثة (دحم · ستوكاستيك RSI · RSI والتباعد) يعاكسان المركز
# ‏D767 (المالك): «أضف خيارَ تحديد الميزانية… خلّ فيه مرونة، أقدر أغيّر الخيارات — هو العقلُ المدبّر وأنا أضع الأوامر»
DEFAULTS = {"per_trade": None, "max_positions": None, "instruments": "both", "sides": "both",
            "opt_stop": round((1 - STOP) * 100), "stock_stop": round((1 - STOCK_STOP) * 100), "take_x": TAKE, "mode": "balanced", "day_target": None}
LIMITS = {"per_trade": (5, 1_000_000), "max_positions": (1, 12), "opt_stop": (20, 70), "stock_stop": (2, 20), "take_x": (1.3, 5.0),
          "day_target": (1, 1_000_000), "min_win": (0, 95)}
CHOICES = {"instruments": ("both", "options", "stocks"), "sides": ("both", "calls"), "mode": ("attack", "balanced")}
LABEL_AR = {"per_trade": "حدُّ الصفقة", "max_positions": "أقصى المراكز", "opt_stop": "وقفُ العقد ٪", "stock_stop": "وقفُ السهم ٪", "take_x": "جنيُ العقد ×",
            "instruments": "الأداة", "sides": "الاتجاه", "mode": "النمط", "day_target": "هدفُ اليوم", "min_win": "نسبةُ النجاح الدنيا ٪"}
VALUE_AR = {"both": "الكلّ", "options": "عقودٌ فقط", "stocks": "أسهمٌ فقط", "calls": "شراءٌ فقط", "attack": "هجوميّ", "balanced": "متوازن"}
# ‏D768 (المالك 2026-11-19): «صقرٌ الأمريكيّ ممتازٌ في الاصطياد لكنّه متحفّظٌ جداً، خجول — يجب أن يكون وحشاً شرساً… ميزانيةُ 100 دولار للعقد
# الواحد ويختار كما يشاء، والسوقُ الأمريكيّ كلُّه معه… أبغاه كلَّ يوم يشتغل، وأقلُّ شيءٍ 100 دولار ربحاً». وقيس على دفتره (2026-11-18):
# رأسُ ماله 100 تُقسَم نصفين فميزانيةُ الصفقة 50 وأرخصُ عقدٍ صالحٍ 96–111 ⇐ اشترى كسورَ سهمين بخمسين لكلٍّ؛ والمسحُ كلَّ عشرين دقيقة، وثلاثُ
# صفقاتٍ يومياً، وآجالٌ 30–120 يوماً بطيئةُ الحركة، وكلُّ تحفّظٍ من المستشار رفضٌ، وحركةُ يومٍ 1٪ تُسقط الإشارة (7 من 21 رُفضت بها).
# فالنمطُ الهجوميُّ للأمريكيّ افتراضاً (والمتوازنُ بأمر المالك): ميزانيةُ الصفقة أمرُ المالك لا نصفُ رأس المال، ومقعدٌ لكلّ ميزانيةِ صفقة،
# والمسحُ كلَّ دورة، وعشرُ صفقاتٍ يومياً، وآجالٌ 7–60 يوماً أسرعُ حركةً، وتحفّظُ المستشار يُكتب في المبرّر ولا يُسقط («لا» وحدها تُسقط)،
# والوقفُ المتحرّكُ أبكر. والحمايةُ باقية: الأساسُ قبل الفنّ، ووقفٌ لكلّ صفقة، وقاطعُ خسارة اليوم، ولا دخولَ قبيل الأرباح ولا حول قرار الفيدراليّ.
PROFILES = {
    "balanced": {"min_dte": MIN_DTE, "max_dte": MAX_DTE, "exp": EXP_TARGETS, "burn": MAX_BURN, "scan": SCAN_EVERY, "max_new": MAX_NEW_DAY,
                 "fight": FIGHT_PCT, "cool": COOL_DAYS, "open_wait": OPEN_WAIT, "close_wait": CLOSE_WAIT, "fed_h": FED_BEFORE_H,
                 "event_h": EVENT_BEFORE_H, "day_loss": DAY_LOSS, "exit_dte": EXIT_DTE, "trail": (TRAIL_BE, TRAIL_ON, TRAIL_KEEP), "rules": RULES,
                 "warn_ok": False},
    "attack": {"min_dte": 7, "max_dte": 60, "exp": (14, 30, 45), "burn": 0.10, "scan": 5 * 60, "max_new": 10, "fight": 2.5, "cool": 2,
               "open_wait": 10, "close_wait": 15, "fed_h": 4, "event_h": 1, "day_loss": 0.20, "exit_dte": 3, "trail": (1.3, 1.5, 0.80),
               "rules": {**RULES, "min_delta": 0.30, "max_delta": 0.75, "min_pop": 0.20}, "warn_ok": True},
}
# ‏D771 (المالك 2026-11-20): «لا نختار إلا طويلَ المدى… أبغاه يشتغل مثل السكرتير يطلع لي العقود وأنا أختار… وزرٌ أوقف التداولَ الآليّ… بالميزانية
# التي نحدّدها 150»: فالأمريكيُّ متوازنٌ طويلُ الأجل، وميزانيةُ العقد 150، والتداولُ الآليُّ موقوفٌ حتى يشغّله المالك (وإن شغّله فمن القائمة وحدها)
US_DEFAULTS = {"mode": "balanced", "per_trade": 150, "day_target": 100, "auto": False, "min_win": 0, "guard": True, "lots": None, "size": None, "cut": None, "trail": None, "aim": None, "legs": None, "aims": None}   # ‏D776: نسبةُ النجاح الدنيا بيد المالك
_LOCK = asyncio.Lock()
_JOB = {"on": False, "msg": "", "at": None}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(t: datetime | None = None) -> str:
    return (t or _now()).isoformat(timespec="seconds")


# ══ الدفتر ══

def _mk(market: str) -> str:
    return market if market in MARKETS else "us"


def is_us(m) -> bool:
    """السوقُ الأمريكيُّ لا الحساب (‏D1107): الدفترُ الأمريكيّ ومحفظةُ التجارب معاً — من اسم الدفتر أو من الدفتر نفسِه."""
    return (m.get("market", "us") if isinstance(m, dict) else m) != "sa"


def _path(market: str = "us") -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, MARKETS[_mk(market)]["file"])


def has_lab() -> bool:
    return os.path.exists(_path("lab"))


def has_own() -> bool:
    """‏D1133: بدأ الحسابُ الأساسيُّ دفترَه، فلمحفظة صقر ملفُّها."""
    return os.path.exists(_path("own"))


def trial() -> str:
    """الدفترُ الذي تقرأ منه الدروسُ والتجاربُ وما يخرج من التطبيق: محفظةُ صقر متى انفصلت عن الحساب الأساسيّ (‏D1133)، وإلا محفظةُ التجارب متى وُجدت، وإلا
    الأمريكيّ — فلا يخرج من الحساب الأساسيّ رقم (‏D1107)."""
    return "own" if has_own() else "lab" if has_lab() else "us"


def fresh(capital: float | None = None, on: bool = True, market: str = "us") -> dict:
    m = MARKETS[_mk(market)]
    cap = round(float(capital if capital is not None else m["start"]), 2)
    # ‏D1107: ختمُ الدفتر — ‏live للحساب الأساسيّ · paper للتجريبيّ · sim بلا وسيط. وبه وحدَه يعرف ‏broker_mirror أيَّ حسابٍ يجوز أن يصله منه أمر
    return {"market": _mk(market), "acct": "sim" if _mk(market) != "us" else "live" if _live() else "paper", "ccy": m["ccy"], "capital": cap, "goal": round(cap * GOAL_X, 2), "cash": cap, "started": _iso(), "on": on,
            "positions": [], "closed": [], "equity": [[_iso(), cap]], "log": [], "signals": [],
            "day": {"date": None, "start_eq": cap, "new": 0}, "last_cycle": None, "last_scan": None, "cycles": 0,
            "health": {}, "runs": [], "broker": {"linked": False, "name": m["broker"]}, "settings": {}, "_d845": 1, "_d1098": 1, "_d1232": 1}


def _blank(market: str) -> dict:
    """دفترٌ لا ملفَّ له أو لا يُفهم. ولا يُختم بختم الحساب الأساسيّ: مالٌ حقيقيٌّ لا يُتداول إلا من دفترٍ بدأه المالكُ بمبلغه (‏set_capital — ‏D1107)."""
    st = fresh(market=market)
    return {**st, "acct": "paper"} if st["acct"] == "live" else st


def load(market: str = "us") -> dict:
    # ‏D923: غائبٌ ⇒ دفترٌ جديد · تالفٌ ⇒ يُنقل جانباً ولا يُمحى · خطأُ قراءةٍ عابرٌ ⇒ يُرفع فلا يُكتب دفترٌ فارغٌ فوق الحقيقيّ
    from app.core.state_file import load_json, quarantine
    path = _path(market)
    st = load_json(path)
    if not st:
        return _blank(market)
    try:
        base = fresh(st.get("capital"), st.get("on", True), market)
        out = {**base, **st, "market": _mk(market), "ccy": MARKETS[_mk(market)]["ccy"],
               "acct": "sim" if _mk(market) != "us" else "live" if st.get("acct") == "live" else "paper"}   # ‏D1107: وما كُتب قبل الختم فدفترُ التجريبيّ
        # ‏D845 (المالك 2026-11-30: «يجد الفرصَ ولا يطبّقها — والسببُ نسبةُ النجاح التي جعلناها 90٪. لا، ما يحتاج»): حدُّ النجاح يُرفع مرّةً
        # بأمر المالك (والإعدادُ باقٍ له يضبطه متى شاء بعدها)
        if not st.get("_d845"):                                   # ما في الملفّ نفسِه — لا ما أضافه القالبُ الجديد
            out["settings"] = {**(out.get("settings") or {}), "min_win": 0}
            out["_d845"] = 1
        # ‏D1098 (المالك 2026-12-21: «بلا فلسفة… محفظةٌ خضراء»، وقاعدتُه «يُرفض ما لم ينجح ولو كان منّي شخصيّاً»): المساراتُ الأربعةُ القديمة قِيست على
        # حركة الصندوق أو السهم نفسِه فلم تثبت لواحدٍ منها أفضليّة — فتتوقّف مرّةً واحدةً ويعمل مكانها مسارُ الارتداد (‏saqr_rebound)؛ ولا يُحذف منها شيء،
        # وتفعيلُ أيٍّ منها بزرّه في يد المالك
        if _mk(market) == "us" and not st.get("_d1098"):
            out["settings"] = {**(out.get("settings") or {}), "trend": False, "fwd": False, "vol": False, "gap": False, "auto": False, "dip": True}
            out["_d1098"] = 1
            log(out, "info", "بدأ مسارُ الارتداد: يشتري الهبوطَ الحادّ في QQQ وSPY بأسهم TQQQ وUPRO ويبيع عند ارتداده. وتوقّفت مساراتُ التدفّق والفجوة وزخم الحجم والاتّجاه:"
                             " لم تثبت أفضليّتُها على حركة السوق نفسِها، ومراكزُها القائمةُ تخرج بقواعدها.")
        # ‏D1232 (المالك 2026-12-30: «دعنا نطبق المضاربة اليومي بدون اختبار»، و«تقدمنا السابق يكون بالأرشيف… الآن انطلاقة وبداية جديدة»): محفظةُ صقر للمضاربة اليومية وحدَها،
        # وعقدُ المؤشر والارتدادُ مع الخطط السابقة في الأرشيف — مرّةً واحدة، ومفاتيحُها كلُّها بيد المالك. والحسابُ الأساسيُّ ليس منها (‏MAIN_OFF)
        if _mk(market) == "us" and out["acct"] == "paper" and not st.get("_d1232"):
            out["settings"] = {**(out.get("settings") or {}), "dip": False, "rng": False, "fwd": True, "auto": False}
            out["_d1232"] = 1
            log(out, "info", "بدأت المضاربة اليومية في جهة السوق، وانتقلت الخطط السابقة إلى الأرشيف. مراكزها القائمة تُباع بقواعدها.")
        return out
    except Exception as e:                                        # noqa: BLE001 — بياناتٌ لا تُفهم: تُحفظ جانباً لا تُمحى
        quarantine(path, e)
        return _blank(market)


def save(st: dict) -> None:
    from app.core.state_file import save_json
    save_json(_path(st.get("market", "us")), st)


def log(st: dict, kind: str, text: str, sym: str | None = None) -> None:
    st["log"] = ([{"at": _iso(), "kind": kind, "text": text, "sym": sym}] + st.get("log", []))[:400]


def plain(st: dict) -> dict:
    """إعداداتُ المالك فوق الافتراضيّ — وما لم يُضبط فصقرٌ يقرّره بطبقته."""
    if st.get("market") == "sa":
        # ‏D1063 (المالك 2026-12-16: «والمساراتُ أيضاً مفعّلةٌ تلقائياً لصقر السعوديّ مثل الأمريكيّ»): مسارُ القمّة السنوية مفعّلٌ ما لم يوقفه المالك
        return {**DEFAULTS, "stock_stop": 6, "hi52": True, **(st.get("settings") or {}), "mode": "balanced"}   # السعوديّ −6٪ ومتوازنٌ دائماً
    # ‏D1098: مسارُ الارتداد مفعّلٌ ما لم يوقفه المالك (وكان الافتراضُ مسارَ الفجوة منذ ‏D1077)
    # ‏D1105: ومعه النطاقُ اليوميّ (‏saqr_range) — ما لم يوقفه المالك
    return {**DEFAULTS, **US_DEFAULTS, "dip": True, "rng": True, "gap": False, **(st.get("settings") or {})}


def cfg(st: dict) -> dict:
    """ما يعمل به الدفتر: إعداداتُ المالك، وفي الحساب الأساسيّ ما أُذن به فيه وحدَه (‏D1101 · ‏D1133)."""
    c = plain(st)
    return {**c, **MAIN_OFF, "dip": bool(c.get("dip")) and main_dip(st)} if main_book(st) else c


# ‏D1101 · ‏D1133 (قرارُ المالك 2026-12-23: «نعم أقبل» — عقدٌ واحدٌ بعد العمليات العشر): على الحساب الأساسيّ العقدُ اليوميُّ في ليالي القوّة وحده، ثمّ أسهمُ الارتداد
# من 400$ — دونها تأكل عمولةُ الأمر (2.29$) ربحَها — وبعد اكتمال امتحان مزاد الإغلاق (‏D1100)
MAIN_OFF = {"trend": False, "fwd": False, "vol": False, "gap": False, "auto": False, "back": False}
DIP_MAIN = 400.0
LIVE_ONLY_DIP = "الحساب الأساسي لا يعمل فيه إلا العقد اليومي ومسار الارتداد، والشراء اليدوي من تطبيق الوسيط."


def drilled() -> bool:
    """اكتمل امتحانُ مزاد الأسهم على الحساب التجريبيّ (‏D1100)؟"""
    from app.services.broker_drill import load as drill
    return bool(drill().get("done"))


def main_dip(st: dict) -> bool:
    """أبلغ الحسابُ الأساسيُّ ما تستحقّ معه أسهمُ الارتداد عمولتَها، واكتمل امتحانُ مزاد الأسهم؟ — والمركزُ القائمُ يُدار حتى يُباع أيّاً كان."""
    return equity(st) >= DIP_MAIN and drilled()


def _live() -> bool:
    """‏D1101: حسابُ المالك الأساسيُّ هو المربوط."""
    from app.services.broker_ibkr import live
    return live()


def main_book(st: dict) -> bool:
    """الدفترُ الأمريكيُّ والحسابُ الأساسيُّ مربوط، أو دفترُ الأساسيّ نفسُه: قيمتُه من الحساب، ولا يعمل فيه إلا العقدُ اليوميُّ والارتداد (‏D1133). ومحفظةُ التجارب بمساراتها كلِّها (‏D1107)."""
    return st.get("market", "us") == "us" and (_live() or st.get("acct") == "live")


PAST_ONLY = "محفظة التجارب على تاريخ السوق: تُضاف كل جلسةٍ بعد إغلاقها، ولا أوامر يدوية فيها."


def _not_past(market: str) -> None:
    """‏D1125: ما على تاريخ السوق لا يدخله أمرٌ من يومه — لا بيدٍ ولا بدورة."""
    if market == "lab" and load(market).get("replay"):
        raise ValueError(PAST_ONLY)


def _paper_only(st: dict) -> None:
    """ما لا يُنفَّذ في الحساب الأساسيّ لا يدخل دفترَه (‏D1101) — فنقدُ الدفتر هو نقدُ الحساب."""
    if main_book(st):
        raise ValueError(LIVE_ONLY_DIP)


def win_floor() -> float:
    """‏D832 (المالك: «مستوى النجاح والاختيار في ليفل موحّد — صقرٌ واحد»): حدُّ النجاح الأدنى واحدٌ للسوقين — أعلى ما ضبطه المالك في أيٍّ منهما."""
    vals = []
    for mk in ("us", "sa", *(["lab"] if has_lab() else []), *(["own"] if has_own() else [])):
        try:
            vals.append(float(cfg(load(mk)).get("min_win") or 0))
        except Exception:                                         # noqa: BLE001
            continue
    return max(vals or [0.0])


def profile(st: dict) -> dict:
    """عتباتُ النمط (‏D768): الهجوميُّ للأمريكيّ افتراضاً، والمتوازنُ بأمر المالك وللسعوديّ دائماً."""
    return PROFILES["attack" if cfg(st).get("mode") == "attack" and is_us(st) else "balanced"]


def day_status(st: dict) -> dict:
    """ربحُ اليوم من رأس مال أوّله (المحقَّقُ وغيرُ المحقَّق) وهدفُ المالك — يُعرض في اللوحة."""
    d, tgt = st.get("day") or {}, cfg(st).get("day_target")
    pl = round(equity(st) - d["start_eq"], 2) if d.get("start_eq") else None
    return {"date": d.get("date"), "pl": pl, "target": tgt, "hit": d.get("hit"), "new": d.get("new", 0),
            "progress": round(max(0.0, min(1.0, pl / tgt)) * 100, 1) if tgt and pl is not None else None}


def day_lock(st: dict) -> int:
    """بلغ هدفَ اليوم ⇐ كلُّ مركزٍ رابحٍ لصقر يُحمى وقفُه عند سعر دخوله (لا يعود اليومُ الأخضرُ أحمرَ منه)، والصيدُ مستمرٌّ بلا سقف."""
    ds = day_status(st)
    if not ds["target"] or ds["pl"] is None or ds["pl"] < ds["target"]:
        return 0
    n = 0
    # ‏D1074 (قِيس 2026-12-16 · مراجعةُ الليل): مراكزُ المسارات (التدفّق · الاتّجاه · الزخم · القمّة السنويّة) تخرج بقاعدتها المقيسة وحدها،
    # فلا يُرفع وقفُها هنا — كان السجلُّ يقول «الرابحاتُ محميّةٌ عند سعر دخولها (1)» عن عقد تدفّقٍ لا يقرأ الوقفَ أصلاً، فهبط إلى −98٪
    # والسجلُّ يقول محميّ. والوقفُ عند الدخول بعد الربح فرضيّةٌ رُفضت بالقياس (‏H008)، وتأمينُ الربح في المختبر (‏H004 · H005)
    paths = [p for p in st["positions"] if any(p.get(k) for k in PATHS)]
    for p in st["positions"]:
        if p in paths:
            continue
        if p.get("auto") and not p.get("owner") and (p.get("bid") or 0) > p["entry_px"] and p["stop"] < p["entry_px"]:
            p["stop"] = round(p["entry_px"], 4)
            n += 1
    if not st["day"].get("hit"):
        st["day"]["hit"] = _iso()
        tail = f" ومراكزُ المسارات ({len(paths)}) تخرج بقاعدتها المقيسة." if paths else ""
        log(st, "info", f"بلغ هدفَ اليوم: {ds['pl']:+,.2f} من {ds['target']:,.0f} — حُمي عند سعر دخوله {n} من الرابحات خارج المسارات،{tail} والصيدُ مستمرٌّ بلا سقف.")
    return n


def seats_budget(st: dict, eq: float, frac: float, seats: int) -> tuple[int, float]:
    """(أقصى المراكز، ميزانيةُ الصفقة الواحدة) بعد أوامر المالك: لا تتجاوز ما حدّده ولا ما في النقد."""
    from app.services.saqr_risk import room
    c, most = cfg(st), room(st)                                   # ‏D1261
    if is_us(st) and c["per_trade"]:
        # ‏D768: ميزانيةُ الصفقة أمرُ المالك لا نصفُ رأس المال، ومقعدٌ لكلّ ميزانيةِ صفقةٍ في رأس المال (1–12)
        unit = float(c["per_trade"])
        seats = int(c["max_positions"]) if c["max_positions"] else max(1, min(12, int(eq // unit)))
        return seats, min(unit, st["cash"], most)
    if c["max_positions"]:
        seats = int(c["max_positions"])
    budget = min(st["cash"], eq * frac, most)
    if c["per_trade"]:
        budget = min(budget, float(c["per_trade"]), st["cash"])
    return seats, budget


def fund(st: dict, delta: float) -> None:
    """تمويلٌ يُضاف إلى النقد أو يُسحب منه: رأسُ المال يتبعه، فلا يتغيّر الربحُ المحسوب ولا السجلّ."""
    eq0, nb = round(equity(st), 2), round(st["capital"] + delta, 2)   # ‏D1085: القيمةُ قبل التمويل — لعائد صقر بين التمويلات
    st["cash"] = round(st["cash"] + delta, 2)
    st["capital"] = nb
    if nb > 0:
        st["goal"] = round(nb * GOAL_X, 2)
    st["day"]["start_eq"] = round((st["day"].get("start_eq") or 0) + delta, 2)
    st.setdefault("fundings", []).append({"at": _iso(), "delta": delta, "budget": nb, "eq": eq0})


def apply_settings(st: dict, upd: dict) -> list[str]:
    """يطبّق أوامرَ المالك ويعيد ما تغيّر بالعربية — والقيمةُ خارج حدودها تُرفض بسببها. والميزانيةُ تُعدَّل بلا محوٍ للسجلّ: الفرقُ يُضاف
    إلى النقد أو يُسحب منه (فلا يتغيّر الربحُ المحسوب)، والسحبُ لا يتجاوز النقدَ الحرّ."""
    c, done = plain(st), []                                       # ‏D1133: يُحفظ ما أمر به المالك — لا ما يُمنع في الأساسيّ وحده، فلا يُطفئ حفظُ إعدادٍ مساراً
    if upd.get("equity_to") not in (None, ""):
        # ‏D769 (المالك): «المحفظةُ الآن — إذا صارت مثلاً 100 أرجعُ أعدّلها من جديد»: قيمتُها الآن كما يكتبها، والفرقُ تمويلٌ يُضاف إلى النقد
        # أو يُسحب منه — فلا يتغيّر الربحُ المحسوب ولا السجلّ
        tgt = round(float(upd["equity_to"]), 2)
        if not (10 <= tgt <= 1_000_000):
            raise ValueError("قيمةُ المحفظة بين 10 و1,000,000.")
        # ‏D1085 (المالك 2026-12-17: «أسحب منه مبالغَ الربح بشكلٍ طبيعيٍّ كأيّ حسابٍ أموّله وأصرف منه — صقرٌ مسؤولُ الربح عن رأس المال
        # الموجود في المحفظة»): صافي المساهمات قد ينزل دون 10 أو دون الصفر بسحب الربح، فالحدُّ للقيمة المكتوبة لا للفرق
        upd = {**upd, "budget": round(st["capital"] + tgt - equity(st), 2), "_from_equity": True}
    if upd.get("budget") not in (None, ""):
        nb = round(float(upd["budget"]), 2)
        if not upd.get("_from_equity") and not (10 <= nb <= 1_000_000):
            raise ValueError("الميزانيةُ بين 10 و1,000,000.")
        delta = round(nb - st["capital"], 2)
        if delta and main_book(st):                               # ‏D1101: المالُ في الحساب نفسِه، وما يُودع أو يُسحب هناك يقرؤه صقر
            raise ValueError("قيمة المحفظة من حساب IBKR الأساسي: أودع فيه أو اسحب منه، ويقرؤها صقر وحده.")
        if delta < 0 and -delta > st["cash"] + 1e-9:
            raise ValueError(f"لا يُسحب {-delta:,.2f} والنقدُ الحرّ {st['cash']:,.2f} — أغلق مراكزَ أوّلاً أو اختر ميزانيةً أعلى.")
        if delta:
            fund(st, delta)
            done.append(f"الميزانية {nb - delta:,.2f} ⇐ {nb:,.2f}")
    if any(upd.get(k) for k in MAIN_OFF if k != "back"):     # ‏D1101 · ‏D1133
        _paper_only(st)
    if upd.get("broker") is not None and st.get("market") in SIMS:   # ‏D1107
        raise ValueError(f"{'محفظة صقر' if st['market'] == 'own' else 'محفظة التجارب'} محاكاة بلا وسيط: لا أوامر منها إلى الحساب.")
    if "trend" in upd and upd["trend"] is not None:          # ‏D1025: قاعدةُ الاتّجاه — توقف الصيدَ المعتاد والاختبارَ الأماميّ
        c["trend"] = bool(upd["trend"])
        if c["trend"]:
            c["auto"] = False                                     # ‏D1030: والتدفّقُ يبقى بجانبها
        done.append("قاعدةُ الاتّجاه: " + ("تعمل — شراءٌ عند السعر للصناديق والسوقُ صاعد، حتى قبل الانتهاء بيومين" if c["trend"] else "موقوفة"))
    if "hi52" in upd and upd["hi52"] is not None:            # ‏D1060: مسارُ القمّة السنوية للسوق السعوديّ — يوقف صيدَه المعتاد
        c["hi52"] = bool(upd["hi52"])
        done.append("مسارُ القمّة السنوية: " + ("يعمل — سهمٌ يغلق عند أعلى إغلاقٍ في سنة، ووقفٌ متحرّكٌ 12٪ أو 40 جلسة" if c["hi52"] else "موقوف"))
    if "vol" in upd and upd["vol"] is not None:              # ‏D1032: زخمُ الحجم — بجانب المسارين الآخرين
        c["vol"] = bool(upd["vol"])
        if c["vol"]:
            c["auto"] = False
        done.append("زخمُ الحجم: " + ("يعمل — حجمٌ فوق 150٪ في يومٍ صاعد والسوقُ صاعدٌ أو هادئ" if c["vol"] else "موقوف"))
    if "fwd" in upd and upd["fwd"] is not None:              # ‏D1024: الاختبارُ الأماميّ — ويوقف الصيدَ المعتاد ما دام يعمل
        c["fwd"] = bool(upd["fwd"])
        if c["fwd"]:
            c["auto"] = False
        done.append(("مسارُ التدفّق غير الاعتياديّ: " + ("يعمل — مع اتّجاه السوق، جنيٌ +100٪ بلا وقف" if c["fwd"] else "موقوف")) if st.get("market") == "lab"
                    else "المضاربة اليومية: " + ("تعمل — صفقة واحدة في اليوم في جهة السوق" if c["fwd"] else "موقوفة — والعقد القائم يُباع بقاعدته"))   # ‏D1232
    if upd.get("guard") is not None:                         # ‏D1261 (المالك 2026-12-31: «اجعل لها زر تفعيل… بشكل عام لحماية رأس المال للمحفظة بغض النظر عن المسار نفسه»)
        from app.services import saqr_risk as RK
        if not RK.here(st):
            raise ValueError("إدارة المخاطر إعدادٌ لمحفظة صقر الأمريكية.")
        c["guard"] = bool(upd["guard"])
        done.append("إدارة المخاطر: " + ("مفعّلة على كل المسارات" if c["guard"] else "موقوفة، وكل مسار بقاعدته"))
    if "lots" in upd:                                        # ‏D1233 (المالك 2026-12-30: «ضع خيار لعدد العقود استطيع التحكم به وصقر يتحكم به للوسيط… كاعداد افتراضي»)
        from app.services.saqr_day import MOST, count
        n = upd["lots"] or None
        if st.get("market", "us") != "us" or main_book(st):
            raise ValueError("عدد العقود إعدادٌ لمحفظة صقر الأمريكية.")
        if n is not None and (isinstance(n, bool) or not str(n).isdigit() or not 1 <= int(n) <= MOST):
            raise ValueError(f"عدد العقود بين 1 و{MOST}، أو تلقائي.")
        c["lots"] = n and int(n)
        done.append("عدد العقود في الصفقة: " + (count(c["lots"]) if n else "تلقائي، يحدده صقر بما يتسع له الرصيد"))
    if {"size", "cut", "trail", "aim", "legs"} & upd.keys():                  # ‏D1236 (المالك 2026-12-30، وكشفُه: «حاسبة لحجم الصفقة وهي فن إدارة المخاطر»)
        from app.services import saqr_day as DY
        if st.get("market", "us") != "us" or main_book(st):
            raise ValueError("إدارة المخاطر إعدادٌ لمحفظة صقر الأمريكية.")
        new = {}
        for k, name, none in (("size", "حجم الصفقة", None), ("cut", "وقف الخسارة", "بلا وقف"), ("trail", "الوقف المتحرك", "بلا وقف"), ("aim", "الهدف", "مفتوح"), ("legs", "هدف كل عقد", "مفتوح")):
            if k not in upd:
                continue
            lo, hi = DY.SPAN["aim" if k == "legs" else k]
            v = upd[k]
            if k == "legs" and v is not None and not (isinstance(v, list) and 2 <= len(v) <= DY.MOST):
                raise ValueError(f"هدف كل عقد لصفقةٍ من عقدين إلى {DY.MOST}.")
            for n in v if isinstance(v, list) and k == "legs" else [v]:              # ‏D1241: أيُّ رقمٍ بين الحدّين — «قابلة لتغير الرقم أو النسبة»
                if n is not None and (isinstance(n, bool) or not str(n).isdigit() or not (lo <= int(n) <= hi or (none and int(n) == 0))) or (k == "legs" and v is not None and n is None):
                    raise ValueError(f"{name} بين {lo}% و{hi}%{f'، أو {none}' if none else ''}.")
            new[k] = v if v is None else [int(n) for n in v] if k == "legs" else int(v)
            done.append(f"{name}: " + ("تلقائي" if v is None else "، ".join(f"{n}%" if n else none for n in (new[k] if k == "legs" else [new[k]]))))
        c.update(({"legs": None} if "aim" in new else {}) | new)                    # ‏D1240: وهدفُ الصفقة لعقودها كلِّها
    if "aims" in upd:                                                # ‏D1237 (المالك 2026-12-30: «وخلي تبويب الأهداف بنفس التصميم قابل لتعديل الاسم والرقم»)
        if st.get("market", "us") != "us":
            raise ValueError("الأهداف في محفظة صقر الأمريكية.")
        c["aims"] = _aims_in(upd["aims"])
        done.append("الأهداف: " + "، ".join(f"{n} {a:,}$" for n, a in c["aims"] or AIMS))
    if upd.get("day") is not None:                           # ‏D1114: اتّجاهُ اليوم — تجربةٌ لمحفظة التجارب وحدها
        if st.get("market") != "lab":
            raise ValueError("اتجاه اليوم تجربةٌ في محفظة التجارب وحدها.")
        c["day"] = bool(upd["day"])
        done.append("مسار التدفّق: " + ("باتجاه اليوم نفسه" if c["day"] else "باتجاه السوق"))
    if "gap" in upd and upd["gap"] is not None:              # ‏D1077: مسارُ الفجوة — بجانب المسارات الأخرى
        c["gap"] = bool(upd["gap"])
        if c["gap"]:
            c["auto"] = False
        done.append("مسارُ الفجوة: " + ("يعمل — فجوةٌ هابطة 1٪ ⇐ عقدُ شراءٍ لأجل اليوم فوق الافتتاح بـ1٪، ×4 وإلا قبل الإغلاق" if c["gap"] else "موقوف"))
    if "dip" in upd and upd["dip"] is not None:              # ‏D1098
        c["dip"] = bool(upd["dip"])
        if c["dip"]:
            c["auto"] = False
        done.append("مسارُ الارتداد: " + ("يعمل — يشتري الهبوطَ الحادّ في QQQ وSPY ويبيع عند ارتداده" if c["dip"] else "موقوف — والمركزُ القائمُ يُباع بقاعدته"))
    if "rng" in upd and upd["rng"] is not None:              # ‏D1105
        c["rng"] = bool(upd["rng"])
        if c["rng"]:
            c["auto"] = False
        done.append("النطاق اليومي: " + ("يعمل — في يوم القوة يشتري نطاقاً لمؤشر S&P 500 يُحسم بإغلاق الجلسة القادمة" if c["rng"] else "موقوف — والمركز القائم يُحسم بإغلاق جلسته"))
    if upd.get("back") is not None:                          # ‏D1132 (المالك 2026-12-23: «انا اتكلم يوم يومين تداول»)
        if st.get("market", "us") not in ("us", "own") or main_book(st):
            raise ValueError("العودة في ليلة واحدة لمحفظة صقر الأمريكية وحدها.")
        c["back"] = bool(upd["back"])
        done.append("العودة في ليلة واحدة: " + ("تعمل — في أقوى ليالي القوة يشتري عقوداً تعيد المحفظة إلى بدايتها إن ربحت" if c["back"] else "موقوفة — حجم الصفقة المعتاد"))
    if "broker" in upd and upd["broker"] is not None:        # ‏D1071: إرسالُ أوامر صقر إلى حساب IBKR التجريبيّ — والإيقافُ يُعيد ما أوقفه الخطأُ آلياً
        c["broker"] = bool(upd["broker"])
        if c["broker"]:
            st.setdefault("bk_meta", {}).update(paused=False, why=None)
        done.append("أوامرُ صقر إلى IBKR: " + (f"مفعّلة — صفقاتُ المسارات في الحساب {'الأساسيّ' if _live() else 'التجريبيّ'}" if c["broker"] else "موقوفة — وأوامرُ الخروج المودَعةُ باقية"))
    if "auto" in upd and upd["auto"] is not None:
        c["auto"] = bool(upd["auto"])
        done.append("التداولُ الآليّ: " + ("يعمل — من قائمة صقر وحدها" if c["auto"] else "موقوف — صقرٌ يُعدّ القائمةَ وينفّذ أوامرك"))
    if st.get("market") == "sa" and upd.get("mode") not in (None, "balanced"):
        raise ValueError("النمطُ الهجوميُّ للسوق الأمريكيّ وحده.")
    for k in ("per_trade", "max_positions", "opt_stop", "stock_stop", "take_x", "day_target", "min_win"):
        if k in upd:
            v = upd[k]
            if v in (None, "", 0):
                if k in ("per_trade", "max_positions", "day_target"):
                    c[k] = None
                    done.append(f"{LABEL_AR[k]}: " + ("بلا هدف" if k == "day_target" else "تلقائيّ"))
                continue
            v = float(v)
            lo, hi = LIMITS[k]
            if not (lo <= v <= hi):
                raise ValueError(f"القيمةُ {v:g} خارج حدودها ({lo:g}–{hi:g}).")
            c[k] = int(v) if k == "max_positions" else round(v, 2)
            done.append(f"{LABEL_AR[k]}: {c[k]:g}")
    for k, opts in CHOICES.items():
        if k in upd and upd[k] is not None:
            if upd[k] not in opts:
                raise ValueError("خيارٌ غيرُ معروف.")
            c[k] = upd[k]
            done.append(f"{LABEL_AR[k]}: {VALUE_AR.get(c[k], c[k])}")
    st["settings"] = c
    if {"guard", "cut", "trail", "aim", "legs"} & upd.keys():                         # ‏D1239: وصفقةُ اليوم المفتوحةُ تتبعها
        from app.services.saqr_day import shown
        shown(st)
    return done


def kind_of(p: dict) -> str:
    return p.get("kind") or "option"


def mult(p: dict) -> int:
    """العقدُ مئةُ سهم، والسهمُ سهم."""
    return 100 if kind_of(p) == "option" else 1


def fee_of(market: str, kind: str, qty: float, px: float) -> float:
    """عمولةُ جهةٍ واحدة: العقدُ الأمريكيّ 0.65 لكلّ عقد، والسهمُ الأمريكيّ عمولةُ IBKR المتدرّجة (0.0035 للسهم، لا تقلّ عن 0.35
    ولا تزيد على 1٪ من القيمة)، والسهمُ السعوديّ 0.155٪ من القيمة مع ضريبتها."""
    if _mk(market) == "sa":
        return round(qty * px * FEE_SA, 2)
    if kind == "stock":
        return round(min(max(0.35, 0.0035 * qty), 0.01 * qty * px), 2)
    return round(FEE * qty, 2)


def mark_of(p: dict) -> float:
    """قيمةُ المركز الآن: سعرُ الطلب (ما يُباع به فعلاً) × المضاعف × الكمّية — وآخرُ طلبٍ معروفٍ إن غاب."""
    return round((p.get("bid") or 0) * mult(p) * p["qty"], 2)


def equity(st: dict) -> float:
    return round(st["cash"] + sum(mark_of(p) for p in st["positions"]), 2)


def tier(eq: float) -> tuple[float, int]:
    """(نسبةُ رأس المال للصفقة الواحدة، أقصى عدد المراكز)."""
    for lim, frac, n in TIERS:
        if eq < lim:
            return frac, n
    return TIERS[-1][1], TIERS[-1][2]


def _pid(contract: str) -> str:
    return hashlib.sha1(f"{contract}|{time.time()}".encode()).hexdigest()[:10]


def buy(st: dict, k: dict, qty: float, why: list[str], src: str = "saqr", px: float | None = None, kind: str = "option", fee: float | None = None, at: str | None = None) -> dict:
    """شراءٌ بسعر العرض (أو سعرِ المالك اليدويّ) وعمولةِ السوق — يُخصم من النقد. والسهمُ بلا أجلٍ ولا تنفيذ. و‏fee وat ما نُفّذ فعلاً (‏D1098)."""
    px = float(px if px is not None else k["ask"])
    m = 100 if kind == "option" else 1
    fee = fee_of(st.get("market", "us"), kind, qty, px) if fee is None else round(fee, 2)
    cost = round(px * m * qty + fee, 2)
    st["cash"] = round(st["cash"] - cost, 2)
    stop = k["stop"] if k.get("stop") is not None else (px * (STOP if kind == "option" else STOCK_STOP))
    p = {"id": _pid(k["contract"]), "kind": kind, "contract": k["contract"], "symbol": k["symbol"], "name": k.get("name"),
         "type": k.get("type", "stock"), "strike": k.get("strike"), "expiry": k.get("expiry"), "t": k.get("t"),
         "qty": int(qty) if kind == "option" else round(float(qty), 4), "entry_px": round(px, 4), "cost": cost, "fee_in": fee, "opened": at or _iso(),
         "stop": round(stop, 4), "stop0": round(stop, 4), "take_x": k.get("take_x"), "trail": k.get("trail"), "exit_dte": k.get("exit_dte"), "peak": float(k.get("bid") or px), "bid": k.get("bid"), "ask": k.get("ask"), "S": k.get("price"),
         "S0": k.get("price"), "target": k.get("target"), "target_label": k.get("target_label"), "delta": k.get("delta"),
         "iv": k.get("iv"), "dte0": k.get("dte"), "why": why, "src": src, "auto": src == "saqr", "marked": _iso(),
         "tech": k.get("tech"),                                    # ‏D1007: سطرُ الرسم الفنيّ يومَ الدخول — على البطاقة
         "vp": k.get("vp")}                                        # ‏D818: قراءةُ الحجم يومَ الدخول — ليُقاس أثرُها على النتائج
    st["positions"].append(p)
    return p


def sell(st: dict, pid: str, px: float, reason: str, note: str = "", fee: float | None = None, at: str | None = None) -> dict | None:
    """بيعٌ بسعر الطلب (أو سعرِ المالك اليدويّ) وعمولةٍ لكلّ عقد — يُضاف إلى النقد، ويُنقل المركزُ إلى المغلقة بربحه بعد العمولات.
    و‏fee وat ما نُفّذ فعلاً (‏D1098)."""
    p = next((x for x in st["positions"] if x["id"] == pid), None)
    if not p:
        return None
    fee = fee_of(st.get("market", "us"), kind_of(p), p["qty"], px) if fee is None else round(fee, 2)
    proceeds = round(px * mult(p) * p["qty"] - fee, 2)
    st["cash"] = round(st["cash"] + proceeds, 2)
    st["positions"] = [x for x in st["positions"] if x["id"] != pid]
    pl = round(proceeds - p["cost"], 2)
    c = {**p, "exit_px": round(px, 4), "proceeds": proceeds, "fee_out": fee, "pl": pl, "pl_pct": round(pl / p["cost"] * 100, 1) if p["cost"] else None,
         "closed": at or _iso(), "reason": reason, "reason_ar": REASON_AR.get(reason, reason), "note": note}
    st["closed"] = ([c] + st["closed"])[:500]
    return c


# ══ القواعد (دوالُّ صافية — يختبرها الحارس) ══

def trail(p: dict, bid: float) -> None:
    """الوقفُ المتحرّك — لا ينزل أبداً. العقد: من +50٪ إلى سعر الدخول ومن +80٪ إلى 75٪ من القمّة؛ السهم: من +8٪ إلى الدخول ومن +12٪
    إلى 94٪ من القمّة."""
    if p.get("owner"):                      # ‏D771: مركزٌ بأوامر المالك — أوامرُه وحدها (جنيٌ ووقف) لا وقفُ صقر المتحرّك
        p["peak"] = max(float(p.get("peak") or 0), bid)
        if p.get("trail_pct"):              # ‏D777: إلا وقفُه المطارِد إن اختاره — يتبع القمّةَ بنسبته ولا ينزل أبداً
            p["stop"] = max(float(p.get("stop") or 0), round(p["peak"] * (1 - p["trail_pct"] / 100), 4))
        return
    be, on, keep = (p.get("trail") or (TRAIL_BE, TRAIL_ON, TRAIL_KEEP)) if kind_of(p) == "option" else STOCK_TRAIL
    p["peak"] = max(float(p.get("peak") or 0), bid)
    e = p["entry_px"]
    if p["peak"] >= e * be:
        p["stop"] = max(p["stop"], e)
    if p["peak"] >= e * on:
        p["stop"] = max(p["stop"], round(p["peak"] * keep, 4))


def owner_exit(p: dict, bid: float | None) -> tuple[str, str] | None:
    """أوامرُ المالك على المركز كما كتبها: سعرُ إغلاقه (‏D780)، ثمّ وقفُه وجنيُه (‏D771: «أحدّد جميعَ الأوامر»)."""
    if bid and p.get("close_px") and bid >= p["close_px"]:     # ‏D780: «أغلق بسعرٍ محدَّد» — يُباع متى بلغ الطلبُ سعرَ المالك
        return "lmt", f"سعرُ الطلب {bid:.2f} بلغ سعرَ إغلاقك {p['close_px']:.2f}."
    if p.get("owner") and bid is not None and bid > 0:
        if p.get("stop") and bid <= p["stop"]:
            if p.get("trail_pct"):
                return "trail", f"سعرُ الطلب {bid:.2f} عند الوقف المطارِد {p['stop']:.2f} (−{p['trail_pct']:g}٪ من القمّة {p['peak']:.2f})."
            return "sl", f"سعرُ الطلب {bid:.2f} عند أمر الوقف {p['stop']:.2f}" + (f" (−{p['sl_pct']:g}٪)." if p.get("sl_pct") else ".")
        if p.get("take_x") and bid >= p["entry_px"] * p["take_x"]:
            return "tp", f"سعرُ الطلب {bid:.2f} بلغ أمرَ جني الربح {p['entry_px'] * p['take_x']:.2f}" + (f" (+{p['tp_pct']:g}٪)." if p.get("tp_pct") else ".")
    return None


def path_rule(p: dict, bid: float | None, now: datetime, rule=None) -> tuple[str, str] | None:
    """‏D1098: مركزُ المسار يخرج بقاعدته — وأوامرُ المالك عليه تتقدّم (كان يضبط جنيَه ووقفَه وسعرَ إغلاقه على مركزِ مسارٍ فتُسجَّل ولا يقرؤها أحد).
    ومتى ضبطها فلا جنيَ ولا وقفَ للمسار، ويبقى خروجُ الأجل وحده."""
    if p.get("owner") and bid:
        trail(p, bid)
    r = owner_exit(p, bid)
    if r or not rule:
        return r
    r = rule(p, bid, now)
    return None if r and p.get("owner") and r[0] not in ("time", "expiry") else r


def exit_rule(p: dict, bid: float | None, S: float | None, dte: int, tr: dict | None, news: dict | None) -> tuple[str, str] | None:
    """(السبب، الشرح) إن وجب الخروج — وإلا None. الترتيب: أمرُ إغلاق المالك المحدَّد، ثمّ الأجلُ ثمّ الوقفُ ثمّ الجنيُ ثمّ الهدفُ ثمّ الأطروحة."""
    if bid and p.get("close_px") and bid >= p["close_px"]:
        return owner_exit(p, bid)
    if p.get("owner"):
        # ‏D771 (المالك): «إمّا يُقفل إلين يحقّق هدفه أو أنا أضغط إغلاق»: جنيُ الربح ووقفُ الخسارة كما كتبهما، وخروجٌ قبل الانتهاء
        if kind_of(p) == "option" and dte <= (p.get("exit_dte") or EXIT_DTE):
            return "time", f"بقي {dte} يوماً على الانتهاء — يتسارع التآكل."
        return owner_exit(p, bid)
    stock = kind_of(p) == "stock"
    call = stock or p["type"] == "call"
    base = STOCK_STOP if stock else STOP
    if not stock and dte <= (p.get("exit_dte") or EXIT_DTE):
        return "time", f"بقي {dte} يوماً على الانتهاء — يتسارع التآكل."
    if bid is not None and bid > 0:
        if bid <= p["stop"]:
            moved = p["stop"] > (p.get("stop0") or p["entry_px"] * base) + 1e-9
            return ("trail" if moved else "stop"), (f"سعرُ الطلب {bid:.2f} عند الوقف {p['stop']:.2f}"
                                                   + (f" (رُفع بعد قمّة {p['peak']:.2f})" if moved else
                                                      f" — {round((p.get('stop0') or p['entry_px'] * base) / p['entry_px'] * 100)}٪ من سعر الشراء {p['entry_px']:.2f}") + ".")
        if stock and p.get("opened"):
            held = (_now() - datetime.fromisoformat(p["opened"])).days
            if held >= STOCK_TIME_DAYS and bid < p["entry_px"] * STOCK_TIME_GAIN:
                return "stale", f"مضى {held} يوماً ولم يتقدّم السهمُ 3٪ — يُحرَّر المالُ لفرصةٍ أفضل."
        if not stock and bid >= p["entry_px"] * (p.get("take_x") or TAKE):
            return "take", f"بلغ الهدف ×{p.get('take_x') or TAKE:g}: {p['entry_px']:.2f} ⇐ {bid:.2f}."
    if S is not None and p.get("target") and ((call and S >= p["target"]) or (not call and S <= p["target"])):
        return "target", f"بلغ السهمُ {S:,.2f} الهدفَ {p['target']:,.2f}."
    if tr and not p.get("managed"):
        # السهمُ مركزُ شراءٍ (كعقد الشراء) — لا يُقرأ «stock» بيعاً فيُكسر مع كلّ مسارٍ صاعد
        v, why = OP.verdict({"type": "call" if call else "put", "target": p.get("target") or (math.inf if call else 0)}, None, None, 999, tr, news)
        if v == "broken":
            return "broken", why
    return None


def us_clock(now: datetime | None = None) -> tuple[datetime, datetime] | None:
    """(افتتاحُ الجلسة الرسمية، إغلاقُها) لليوم الأمريكيّ — أو None للعطلة ونهاية الأسبوع."""
    from app.services.market_session import NY, _us_day
    n = (now or _now()).astimezone(NY)
    day = _us_day(n.date())
    if not day:
        return None
    return datetime.combine(n.date(), day[2], NY), datetime.combine(n.date(), day[3], NY)


def event_block(events: list[dict], now: datetime, fed_h: float = FED_BEFORE_H, ev_h: float = EVENT_BEFORE_H) -> dict | None:
    """حدثٌ عالي الأثر يمنع الدخول: قبله بساعتين (والفيدراليُّ بيومٍ كامل) وبعده بنصف ساعة."""
    for e in events or []:
        if e.get("impact") != "High":
            continue
        try:
            at = datetime.fromisoformat(e["at"])
        except (KeyError, ValueError):
            continue
        fed = any(w.lower() in str(e.get("title") or "").lower() for w in FED_RX)
        if at - timedelta(hours=fed_h if fed else ev_h) <= now <= at + timedelta(minutes=EVENT_AFTER_M):
            return e
    return None


def _mins(n: int) -> str:
    return {10: "عشر دقائق", 15: "ربع ساعةٍ", 20: "عشرين دقيقةً"}.get(n, f"{n} دقيقة")


def gates(st: dict, now: datetime, clock: tuple[datetime, datetime] | None, events: list[dict]) -> list[str]:
    """ما يمنع الدخولَ الجديد الآن (فارغةٌ = مفتوح)؛ والخروجُ لا تمنعه بوّابة."""
    out, pf = [], profile(st)
    if not st.get("on"):
        out.append("صقرٌ موقوفٌ بأمر المالك.")
    if not clock or not (clock[0] <= now <= clock[1]):
        out.append("خارج الجلسة الرسمية.")
    else:
        if now < clock[0] + timedelta(minutes=pf["open_wait"]):
            out.append(f"أوّلُ {_mins(pf['open_wait'])} من الجلسة: الفوارقُ واسعةٌ والأسعارُ مضطربة — لا دخول.")
        if now > clock[1] - timedelta(minutes=pf["close_wait"]):
            out.append(f"آخرُ {_mins(pf['close_wait'])} من الجلسة — لا دخولَ جديد.")
    ev = event_block(events, now, pf["fed_h"], pf["event_h"])
    if ev:
        out.append(f"حدثٌ اقتصاديٌّ عالي الأثر: {ev.get('title')} ({ev.get('riyadh', '')[-5:]} بتوقيت الرياض) — لا دخولَ حوله.")
    eq, d = equity(st), st.get("day") or {}
    if d.get("start_eq") and eq <= d["start_eq"] * (1 - pf["day_loss"]):
        out.append(f"قاطعُ اليوم: الخسارةُ اليوم {(1 - eq / d['start_eq']) * 100:.0f}٪ — لا دخولَ حتى الغد.")
    mx = day_cap(st, pf)
    if (d.get("new") or 0) >= mx:
        out.append(f"بلغ صقرٌ {mx} صفقاتٍ اليوم — حدُّه اليوميّ.")
    return out


def day_cap(st: dict, pf: dict | None = None) -> int:
    """‏D977: حدُّ الصفقات الجديدة في اليوم يتّسع لمقاعد الميزانية — فميزانيةٌ لثلاثة مقاعد لا يحبسها حدُّ الوضع."""
    pf = pf or profile(st)
    try:
        eq = equity(st)
        frac, seats = tier(eq)
        seats, _b = seats_budget(st, eq, frac, seats)
    except Exception:                                             # noqa: BLE001
        seats = 0
    return max(int(pf["max_new"]), int(seats))


BOOK_REFRESH_S = 3600
OPP_DEEP = 6                                  # ‏D1013: عددُ فرص اليوم التي تُفحص سلاسلُها في الدورة الواحدة حين لا يكفي الدفتر


def cooling(st: dict, sym: str, now: datetime) -> bool:
    lim = (now - timedelta(days=profile(st)["cool"])).isoformat()
    return any(c["symbol"] == sym and c["reason"] in ("stop", "broken") and c["closed"] >= lim for c in st["closed"])


AFFORD_X = 3.5        # عقدٌ بدلتا نحو 0.35 وأجلِ شهرٍ أو شهرين يكلّف نحو 3.5 أضعافِ سعر السهم (قيس: أرخصُ صالحٍ لـCAT ‏2,321 ولـSLV ‏154)
EXTRA_CHEAP = 12      # مقاعدُ إضافيةٌ في القائمة القصيرة للأسهم التي تتّسع الميزانيةُ لعقودها


def affordable(close: float, budget: float) -> bool:
    return close * AFFORD_X <= budget * 1.2


def shortlist(tr_all: dict, held: set, cooling_fn, budget: float) -> list[str]:
    """القائمةُ القصيرة (‏D764 — قيس على السوق الحيّ: كانت مقاعدُها الأربعةُ والعشرون تذهب لمساراتٍ عرضية ولأسهمٍ كبيرةٍ لا تتّسع الميزانيةُ
    لعقدها فلا يصيد صقرٌ بمئة دولار شيئاً): ذوو الاتجاه وحدهم بقوّة مسارهم، ثمّ مقاعدُ إضافيةٌ لذوي الاتجاه الذين تتّسع الميزانيةُ لعقودهم."""
    ranked = [s for s, t in sorted(tr_all.items(), key=lambda kv: -kv[1]["strength"])
              if s not in held and not cooling_fn(s) and t["state"] in ("صاعد", "هابط")]
    top = ranked[:SHORTLIST]
    cheap = [s for s in ranked[SHORTLIST:] if affordable(tr_all[s]["close"], budget)][:EXTRA_CHEAP]
    return top + cheap


def size(budget: float, ask: float) -> int:
    """أكبرُ عددِ عقودٍ تتّسع له الميزانيةُ مع العمولة."""
    one = ask * 100 + FEE
    return int(budget // one) if one > 0 else 0


def pick_expiries(exps: list[dict], pf: dict | None = None) -> list[dict]:
    pf = pf or PROFILES["balanced"]
    win = [e for e in exps if pf["min_dte"] <= e["dte"] <= pf["max_dte"]]
    out = []
    for t in pf["exp"]:
        if win:
            e = min(win, key=lambda x: abs(x["dte"] - t))
            if e not in out:
                out.append(e)
    return out


# ══ السوق ══

async def movers() -> list[str]:
    """الأنشطُ تداولاً اليومَ في السوق الأمريكيّ كلّه (قيمةُ التداول ثمّ الحجمُ النسبيّ) — أسهمٌ وصناديقُ فوق ملياري دولار وحجمٍ يوميٍّ كبير؛
    مخبّأةٌ نصفَ ساعة. ‏TradingView ببصمة المتصفّح (‏docs/FETCH_METHOD.md)."""
    from app.services import cache
    hit = cache.get("saqr:movers")
    if hit is not None:
        return hit

    def blocking(sort_by: str, n: int) -> list[str]:
        from curl_cffi import requests as cr
        body = {"filter": [{"left": "market_cap_basic", "operation": "greater", "right": 2e9},
                           {"left": "close", "operation": "greater", "right": 3},
                           {"left": "average_volume_10d_calc", "operation": "greater", "right": 2e6},
                           {"left": "type", "operation": "in_range", "right": ["stock", "fund"]},
                           {"left": "exchange", "operation": "in_range", "right": ["NASDAQ", "NYSE", "AMEX"]}],
                "columns": ["name", "close", "change", "relative_volume_10d_calc", "Value.Traded"],
                "sort": {"sortBy": sort_by, "sortOrder": "desc"}, "range": [0, n]}
        with cr.Session(impersonate="chrome") as s:
            r = s.post("https://scanner.tradingview.com/america/scan", data=json.dumps(body), timeout=10,
                       headers={"Content-Type": "application/json", "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"})
        if r.status_code != 200:
            return []
        return [str((row.get("d") or [""])[0]).upper() for row in (json.loads(r.text or "{}").get("data") or []) if row.get("d")]
    out: list[str] = []
    for sort_by, n in (("Value.Traded", 50), ("relative_volume_10d_calc", 20)):
        try:
            for s in await asyncio.to_thread(blocking, sort_by, n):
                if s and s.replace(".", "").isalnum() and s not in out:
                    out.append(s.replace(".", "-"))
        except Exception as e:                                    # noqa: BLE001
            logger.debug("صقر/الأنشط: {}", type(e).__name__)
    if out:
        cache.set("saqr:movers", out, 1800)
    return out


async def trends() -> tuple[dict, int]:
    """مسارُ كلِّ رمزٍ في مجال صقر: القائمةُ الأسيلُ (مخبّأة) والأنشطُ اليوم (يُحسب لما ليس فيها ويُخبَّأ ستّ ساعات)؛ ومعه عددُ الأنشط."""
    from app.services import cache
    from app.services.market_data import market_service as M
    sc = dict(await OP.scan())
    extra = [s for s in await movers() if s not in sc][:40]
    sem = asyncio.Semaphore(6)

    async def one(s):
        hit = cache.get(f"saqr:tr:{s}")
        if hit is not None:
            return s, hit
        async with sem:
            try:
                bars = await asyncio.wait_for(M.get_bars(s, "1d"), 25) or []
            except Exception:                                     # noqa: BLE001
                return s, None
        tr = OP.trend_of(bars)
        if tr:
            cache.set(f"saqr:tr:{s}", tr, 6 * 3600)
        return s, tr
    for s, tr in await asyncio.gather(*(one(s) for s in extra)):
        if tr and tr["close"] >= OP.MIN_PRICE:
            sc[s] = tr
    return sc, len(extra)


async def quote_position(p: dict) -> tuple[float | None, float | None, float | None, int]:
    """(الطلب، العرض، سعرُ السهم، الأيامُ الباقية) لمركزٍ قائم — حيّان من السلسلة، وللسهم الأمريكيّ من ياهو المباشر."""
    from app.services.options_chain import chain
    if kind_of(p) == "stock":
        from app.services.live_quote import yahoo_quotes
        row = (await yahoo_quotes([p["symbol"]])).get(p["symbol"]) or {}
        if p.get("dip"):                                          # ‏D1098: طلبٌ وعرضٌ يبتعدان عن آخر سعرٍ لصندوقٍ فارقُه سنتٌ قراءةٌ فاسدة
            from app.services.saqr_rebound import clean_quote
            b, a, s_ = clean_quote(row)
            return b, a, s_, 999
        last = row.get("regularMarketPrice")
        bid = row.get("bid") or None
        ask = row.get("ask") or None
        if not bid and isinstance(last, (int, float)):
            bid = round(last * 0.9995, 4)
        return bid, ask, (float(last) if isinstance(last, (int, float)) else None), 999
    dte = max(0, (datetime.fromisoformat(p["expiry"]).date() - _now().date()).days)
    t = p.get("t")
    if not t:
        base = await chain(p["symbol"])
        e = next((x for x in (base or {}).get("expirations") or [] if x["date"] == p["expiry"]), None)
        t = p["t"] = e["t"] if e else None
    ch = await chain(p["symbol"], t) if t else None
    row = next((r for r in (ch or {}).get("calls" if p["type"] == "call" else "puts") or [] if r.get("contract") == p["contract"]), None)
    S = float((ch or {}).get("price") or 0) or None
    if not S:
        # ‏D1074 (قِيس 2026-12-16 · مراجعةُ الليل): عقدُ اليوم بقي مفتوحاً بعد الإغلاق — غابت سلسلتُه قربَ الانتهاء فلم يُعرف الطلبُ
        # ولا سعرُ الصندوق، فعادت ‏exit_px بلا سعرٍ وتكرّر ذلك حتى أُغلقت الجلسة. فسعرُ الصندوق من الاقتباس المباشر — وبه القيمةُ الذاتيّة
        try:
            from app.services.live_quote import yahoo_quotes
            last = ((await yahoo_quotes([p["symbol"]])).get(p["symbol"]) or {}).get("regularMarketPrice")
            S = float(last) if isinstance(last, (int, float)) and last > 0 else None
        except Exception:                                         # noqa: BLE001
            S = None
    if not row:
        return None, None, S, dte
    return (row.get("bid") or None), (row.get("ask") or None), S, dte


async def best_for(sym: str, call: bool, budget: float, tr: dict, ctx: dict, pf: dict | None = None) -> tuple[dict | None, str]:
    """أفضلُ عقدٍ لسهمٍ واتّجاه ضمن ميزانية الصفقة: آجالُ 21–200 يوماً، وقواعدُ صقر، وعرضٌ وطلبٌ حيّان، وتآكلٌ ≤ 3٪، ثمّ حكمُ المستشار."""
    from app.services import option_advisor as AD
    from app.services.options_chain import chain
    base = await chain(sym)
    if not base or not base.get("price"):
        return None, "لا سلسلةَ خيارات"
    pf = pf or PROFILES["balanced"]
    best, why, cheapest = None, "لا عقدَ يستوفي قواعد صقر", None
    from app.services import volume_profile as VP
    vps: dict = {}
    for e in pick_expiries(base.get("expirations") or [], pf):
        ch = await chain(sym, e["t"])
        if not ch:
            continue
        # ‏D820: عقودُ صقر نفسِه تُختار بالفوليوم بروفايل بنافذة أجلها (كانت بلا بروفايل — وهي القصيرةُ التي يهمّها الجدار)
        win = VP.window(e["dte"])[0]
        if win not in vps:
            try:
                vps[win] = await VP.for_symbol(sym, e["dte"], False)
            except Exception:                                     # noqa: BLE001
                vps[win] = None
        tr_e = {**(tr or {}), "vp": vps[win]}
        S = float(ch["price"] or base["price"])
        T = max(e["dte"], 1) / 365
        ref = OP.atm_iv(ch, S, T)
        if ref is None:
            continue
        rows = ch["calls"] if call else ch["puts"]
        for k in OP.candidates(rows, S, e["dte"], call, tr_e, ref_iv=ref, rules=pf["rules"]):
            if k["px_src"] != "ask":
                continue
            one = k["ask"] * 100 + FEE
            cheapest = one if cheapest is None else min(cheapest, one)
            if one > budget:
                continue
            row = dict(next((r for r in rows if r.get("contract") == k["contract"]), {}))
            AD.enrich_rows([row], S, e["dte"], call)
            g = row.get("g") or {}
            burn = -g.get("theta", 0) / (k["ask"] * 100) if k["ask"] > 0 and g.get("theta", 0) < 0 else 0
            if burn > pf["burn"]:
                continue
            if best is None or k["score"] > best["score"]:
                best = {**k, "expiry": e["date"], "t": e["t"], "symbol": sym, "name": base.get("name"), "price": S, "row": row,
                        "theta": g.get("theta"), "gamma": g.get("gamma"), "vega": g.get("vega")}
    if not best:
        return None, (f"{why} ضمن {budget:,.0f} دولار — أرخصُ عقدٍ صالح {cheapest:,.0f}" if cheapest else why)
    lvl, pros, cons = AD.judge(best["row"], call, best["price"], best["dte"], ctx, best["expiry"])
    best.update(verdict=lvl, pros=pros, cons=cons)
    best.pop("row", None)
    if lvl == "no" or (lvl == "warn" and not pf["warn_ok"]):
        return None, "المستشار: " + (cons[0] if cons else "بحذر")
    return best, ""


def thesis(sym: str, call: bool, tr: dict, news: dict | None, k: dict, chg: float | None) -> list[str]:
    out = [f"المسارُ {tr['state']}: الإغلاق {tr['close']:,.2f} و{'فوق' if tr['close'] >= tr['sma200'] else 'دون'} متوسّط 200 ({tr['sma200']:,.2f})، "
           f"وتغيّرُ ثلاثة أشهر {tr['ret3m']:+.1f}٪."]
    if news and news.get("impact") and news.get("impact") != "محايد":
        out.append(f"الأخبار ({news['impact']}): {news.get('event') or ''}".strip())
    if chg is not None:
        out.append(f"حركةُ اليوم {chg:+.2f}٪ — لا تعاكس الصفقة.")
    out.append(f"العقد: دلتا {k['delta']:+.2f} · تذبذب {k['iv']:.0f}٪ · تآكل {abs(k.get('theta') or 0):.2f} دولار يومياً · "
               f"احتمالُ الربح {k['pop']:.0f}٪ · فارق {k['spread_pct']:.1f}٪.")
    out.append(f"الهدف {k['target']:,.2f} ({k['target_label']}) والتعادل {k['breakeven']:,.2f} — العائدُ عند الهدف {k['rr']:.1f}× الكلفة.")
    out.extend((k.get("pros") or [])[:2])
    if k.get("verdict") == "warn" and k.get("cons"):
        out.append(f"تحفّظُ المستشار (يقبله النمطُ الهجوميّ): {k['cons'][0]}")
    return out


def stock_pick(sym: str, row: dict, tr: dict, budget: float) -> dict | None:
    """السهمُ الأمريكيّ بدلَ عقده: العرضُ الحيّ (أو آخرُ سعرٍ بانزلاقٍ صغير)، وكمّيةٌ تتّسع لها الميزانيةُ مع العمولة (جزءٌ من السهم
    بأربعة منازل)، ووقفٌ −7٪، والهدفُ قمّةُ السنة إن بعدت 5٪ فأكثر وإلا +15٪."""
    last = row.get("regularMarketPrice")
    ask = row.get("ask") or (round(last * 1.0005, 4) if isinstance(last, (int, float)) else None)
    bid = row.get("bid") or (round(last * 0.9995, 4) if isinstance(last, (int, float)) else None)
    if not ask or ask <= 0 or budget < 5:
        return None
    qty = math.floor((budget - 0.35) / ask * 10_000) / 10_000
    while qty > 0 and qty * ask + fee_of("us", "stock", qty, ask) > budget:
        qty = math.floor(qty * 0.995 * 10_000) / 10_000
    if qty * ask < 5:
        return None
    hi = tr.get("hi52") or 0
    tgt, lbl = (hi, "قمّة السنة") if hi >= ask * 1.05 else (round(ask * 1.15, 2), "+15٪")
    return {"contract": sym, "symbol": sym, "name": row.get("shortName"), "type": "stock", "ask": ask, "bid": bid, "price": last or ask,
            "qty": qty, "stop": round(ask * STOCK_STOP, 4), "target": round(tgt, 2), "target_label": lbl}


def stock_thesis(tr: dict, news: dict | None, chg: float | None, why_not_option: str, k: dict) -> list[str]:
    out = [f"المسارُ {tr['state']}: الإغلاق {tr['close']:,.2f} و{'فوق' if tr['close'] >= tr['sma200'] else 'دون'} متوسّط 200 ({tr['sma200']:,.2f})، "
           f"وتغيّرُ ثلاثة أشهر {tr['ret3m']:+.1f}٪."]
    if news and news.get("impact") and news.get("impact") != "محايد":
        out.append(f"الأخبار ({news['impact']}): {news.get('event') or ''}".strip())
    out.append(f"لماذا السهمُ لا العقد: {why_not_option}")
    if chg is not None:
        out.append(f"حركةُ اليوم {chg:+.2f}٪ — لا تعاكس الصفقة.")
    out.append(f"الوقف {k['stop']:.2f} والهدف {k['target']:,.2f} ({k['target_label']}).")
    return out


# ══ الدورة ══

def _title(p: dict) -> str:
    if p.get("rng"):                                              # ‏D1105: «S&P 500 بين 7,310 و7,380 · 2026-12-23»
        return f"{p['symbol']} {p['name']} · {p['expiry']}"
    if kind_of(p) == "stock":
        return f"{p['symbol']}{(' ' + p['name']) if p.get('name') else ''} · سهم"
    return f"{p['symbol']} {'Call' if p['type'] == 'call' else 'Put'} {p['strike']:g} · {p['expiry']}"


def _roll_day(st: dict, now: datetime) -> None:
    from app.services.market_session import NY
    d = now.astimezone(NY).date().isoformat()
    if (st.get("day") or {}).get("date") != d:
        st["day"] = {"date": d, "start_eq": equity(st), "new": 0, "hit": None}


def _point(st: dict) -> None:
    eq = equity(st)
    pts = st.setdefault("equity", [])
    if pts and pts[-1][0][:16] == _iso()[:16]:
        pts[-1] = [_iso(), eq]
    else:
        pts.append([_iso(), eq])
    st["equity"] = thin(pts, _now(), 12, st.get("market", "us")) if len(pts) > 2500 else pts


def thin(pts: list, now: datetime, days: int, market: str = "us") -> list:
    """‏D1104: ما مضى عليه أكثرُ من ‏days يوماً يُختصر إلى آخر قيمةٍ في كلّ يوم. وكانت النقاطُ تُقصّ عند 2,500 (نحو ستّة أسابيع) فيضيع أوّلُ المحفظة —
    والمنحنى والأسابيعُ وكشفُ الحساب تحتاجه منذ بدايتها."""
    from app.services.market_session import NY, RY
    tz, cut = (RY if market == "sa" else NY), _iso(now - timedelta(days=days))
    old = [p for p in pts if p[0] < cut]
    if not old:
        return pts
    by_day = {datetime.fromisoformat(p[0]).astimezone(tz).date(): p for p in old}
    head = [] if any(p is old[0] for p in by_day.values()) else [old[0]]   # نقطةُ البداية تبقى
    return head + list(by_day.values()) + pts[len(old):]


# ══ ‏D1024 الاختبارُ الأماميّ (المالك 2026-12-14: «ابدأ الاختبارَ الأماميّ برأس المال الافتراضي») ══
# بعد قياس الماضي (1,685 تنبيهاً): لا قاعدةَ رابحةٌ عامّةً، والبيعُ رابحٌ (+100٪ بوقف −50٪: +12٪ للصفقة) في سوقٍ هبط فيه ‏SPY ‏8.5٪ —
# فالفرضيّةُ «التداولُ مع اتّجاه السوق» تُختبر على المستقبل الذي لم تره، بدفتر صقر نفسِه ورأسِ ماله الافتراضيّ:
#   الدخولُ من تنبيهات الصفقات غير الاعتيادية الحيّة لليوم باتّجاه السوق (شراءٌ في صاعد · بيعٌ في هابط · لا شيءَ في متذبذب)، الأعلى مالاً أوّلاً،
#   ‏200$ للصفقة (حدُّ المالك)، وستٌّ جديدةٌ في اليوم وعشرٌ قائمةٌ على الأكثر، ولا فارقَ فوق 25٪، ولا لحاقَ بعقدٍ صعد 25٪ عن سعر تنبيهه؛
#   والخروجُ بالقاعدة المقيسة: جنيٌ عند +100٪، ووقفٌ عند −50٪، وإلا البيعُ قبل إغلاق يوم الانتهاء.
FWD_TP, FWD_SL, FWD_MAX_OPEN, FWD_MAX_DAY, FWD_MAX_SPREAD, FWD_CHASE, FWD_MIN_ASK = 2.0, 0.50, 10, 6, 0.25, 1.25, 0.10
# ‏D1030 (المالك 2026-12-15: «نعم أضِفه مساراً ثانياً وابدأ»): التدفّقُ غيرُ الاعتياديّ مسارٌ ثانٍ بجانب قاعدة الاتّجاه لا بدلَها — ‏200$ للصفقة
# مستقلّةً عن حدّ القاعدة، والخروجُ بما ثبت على أسعار الراصد الحقيقية (عقودُ البيع ‏+100٪ بلا وقف: 882 تنبيهاً · فوزٌ 52٪ · ‏+14.8٪):
# جنيٌ عند ‏+100٪ وإلا البيعُ قبل إغلاق يوم الانتهاء — بلا وقف
FWD_SL = None
FWD_BUDGET = 200.0
FWD_GROW = 0.03                         # ‏D1089: حدُّ اليوم 3٪ من المحفظة متى زاد على 200$
FWD_EQ_PER = 2000.0                         # ‏D1053: عقدٌ في اليوم لكلّ 2,000$ من قيمة المحفظة (1–6) — عقودُ اليوم الواحد رهانٌ واحد
FWD_MAX_DTE = 1                               # ‏D1054: عقدُ البيع لأجل يومٍ أو أقلّ — المقيسُ على 22 سنة وعلى أسعار الراصد
FWD_SKIP = {"^SPX"}                          # ‏D1051: عقدُ المؤشّر في حدّ 200$ بعيدٌ عن السعر — والرخيصُ البعيدُ أضعفُ الشرائح المقيسة (‏uoa_bucket_probe)
# ‏D1034 (المالك 2026-12-15: «التحسّنُ في النتائج دلالةٌ على الطريق الصحيح ما دامت النتيجةُ مربحة»): قِيس على كلّ تنبيهات الراصد بأسعارها
# الحقيقية (‏uoa_rule_probe — ‏2,119 تنبيهاً): عقودُ البيع بجنيٍ ‏+200٪ بلا وقف ‏+31.9٪ للصفقة (‏911 · النصفان ‏+25.0٪ / ‏+32.5٪) مقابل
# ‏+14.6٪ بجني ‏+100٪ — فهدفُ البيع ثلاثةُ أضعاف الدخول؛ وعقودُ الشراء على ‏+100٪ (لم يُقس لها تحسّن)
# ‏D1041 (المالك 2026-12-15: «لا أعرف ماذا أختار — أنت لديك المقياسُ والاختبارات… المهمّ ألّا نكون خلف منافسنا»): قِيست 13 خطّةَ خروج
# (‏uoa_ladder_probe) — الخروجُ المبكّرُ المتدرّج يقطع الرابحاتِ الكبيرة (‏40%/60% ⇐ ‏+3.5%)، والأنجحُ الثابتُ في النصفين هدفٌ واحد ‏+300%:
# المحسومةُ (280) ‏+85.3% (النصفان ‏+92.6% / ‏+85.1%) مقابل ‏+57.3% لـ‏+200%، والبيعُ كلُّه (1,268) ‏+23.8% مقابل ‏+16.4%
FWD_TP_PUT = 4.0


def path_qty(st: dict, ask: float, budget: float) -> int:
    """‏D1048: عقودُ المسار بحدّه — ولا تتجاوز النقدَ مع عمولتها. كان الشرطُ «النقدُ ≥ الحدّ» وحده، والعمولةُ ‎0.65‎ لكلّ عقدٍ فوقه،
    فيصير النقدُ سالباً بقروشٍ حين يقارب الحدَّ (رأسُ مالٍ ‎200$‎ وعقدٌ بـ‎200$‎)."""
    if not ask or ask <= 0:
        return 0
    from app.services.saqr_risk import room
    budget = min(budget, room(st))                                # ‏D1261
    return max(0, min(int(budget // (ask * 100)), int(st["cash"] // (ask * 100 + FEE))))


def fwd_dte_ok(a: dict, now: datetime) -> bool:
    """‏D1054 (المالك 2026-12-16: «أنت قرّر ما تراه مناسباً — المهمّ أن نتفوّق على منافسنا»): أجلُ العقد يومٌ أو أقلّ. على تنبيهات الراصد
    المحسومة مع السوق في الأسابيع نفسها: البيعُ لأجل 0–1 يوم ‏+127٪ للصفقة (283) مقابل ‏−10٪ لـ2–7 أيام (24) و‏−75٪ لـ8–14 (7)؛
    وهيكلُ المسار المقيسُ على 22 سنة عقدٌ لأجل يومه — فالأطولُ خارج ما ثبت."""
    from app.services.market_session import NY
    try:
        return 0 <= (datetime.fromisoformat(str(a.get("expiry"))).date() - now.astimezone(NY).date()).days <= FWD_MAX_DTE
    except Exception:                                             # noqa: BLE001
        return False


def fwd_budget(eq: float) -> float:
    """‏D1056 (المالك 2026-12-16: «شخصٌ يريد أن يبدأ بـ200 و300 و500 دولار… أكلُ العنب حبّةً حبّة — صقرٌ أقدرُ على التصرّف تحت ضغط رأس المال
    بكفاءة»): العقدُ لا يتجاوز 200$ ولا ربعَ قيمة المحفظة — فالمحفظةُ الصغيرة تُبقي احتياطاً لمحاولاتٍ تالية. على 22 سنة: فقدُ 80٪ فأكثر
    عند 200$ ‏3٪ بدل 72٪ والوسيطُ ×0.72 بدل ×0.07، وعند 500$ ‏6٪ بدل 44٪؛ ومن 800$ فأعلى الحدُّ 200$ كما كان."""
    # ‏D1089 (المالك 2026-12-17: «اعتمد 3 بالمئة»): وتعظيمُ القيمة — متى كبرت المحفظةُ فوق 6,667$ صار الحدُّ 3٪ منها. على 2006–2026 بأسعار
    # الراصد المعايَرة (‏IVM 1.45): الشهورُ الخضراء 67٪ كالحدّ الثابت، وأعمقُ هبوط −41٪ (‏5٪: −63٪)، والنموُّ البعيدُ أضعافُه (‏H037)
    return max(min(FWD_BUDGET, max(0.0, (eq or 0) * 0.25)), max(0.0, (eq or 0) * FWD_GROW))


def fwd_day_cap(eq: float) -> int:
    """‏D1053 (المالك 2026-12-16: «المحرّكُ… يسخّر المساراتِ بالتكيّف مع رأس المال المتغيّر» ثمّ «اعمل اختباراً على 22 سنة… المهمّ نسبةُ النجاح»):
    صفقاتُ اليوم بقدر قيمة المحفظة — عقودُ اليوم الواحد تتحرّك معاً فهي رهانٌ واحد. على 22 سنة (240 نافذةَ سنة): السنواتُ الرابحة
    عند 1,500$ ‏72٪ (والحاليّ ستٌّ في اليوم 41٪) · 3,000$ ‏70٪ (48٪) · 5,000$ ‏61٪ (58٪)، وفقدُ 80٪ فأكثر 0–1٪ (الحاليّ حتى 51٪)."""
    return min(FWD_MAX_DAY, max(1, int((eq or 0) // FWD_EQ_PER)))


def fwd_tp(kind: str | None) -> float:
    """هدفُ مسار التدفّق بجهة العقد: ثلاثةُ أضعافٍ للبيع، وضعفٌ للشراء."""
    return FWD_TP_PUT if kind == "put" else FWD_TP


def fwd_exit(p: dict, bid: float | None, now: datetime) -> tuple[str, str] | None:
    """خروجُ مركز الاختبار الأماميّ بقاعدته وحدها (لا خوارزميةَ ولا أطروحة)."""
    from app.services.market_session import NY
    ny = now.astimezone(NY)
    today, exp = ny.date().isoformat(), str(p.get("expiry") or "9999")
    if exp < today:
        return "expiry", "انتهى أجلُ العقد."
    if bid and bid >= p["entry_px"] * (p.get("take_x") or FWD_TP):
        return "take", f"بلغ الهدف ×{p.get('take_x') or FWD_TP:g}: {p['entry_px']:.2f} ⇐ {bid:.2f}."
    if FWD_SL and bid and bid <= p["entry_px"] * (1 - FWD_SL):
        return "stop", f"سعرُ الطلب {bid:.2f} عند الوقف −{FWD_SL * 100:.0f}٪ من {p['entry_px']:.2f}."
    if exp == today and (ny.hour, ny.minute) >= (15, 45):
        return "expiry", "يومُ الانتهاء — يُباع قبل الإغلاق."
    return None


# ‏D1084 (المالك 2026-12-17 بعد صورة المنافس «كلُّها دخلناها مع الافتتاح» ومحفظتُنا حمراء: افتتح SPY ‏+1.26٪ وصعد، واشترى التدفّقُ عقدَي بيعٍ
# عند 10:10 فهبطا نصفَهما): يومُ الفجوة الصاعدة لا عقودَ بيعٍ فيه — على 22 سنة (بلاك-شولز · ×1.3 · ×1.6 · ×2.0) وسنتين بالساعة (دخولٌ 10:30)
# القاعدةُ بلا أيّام الفجوة الصاعدة ≥ 0.5٪ أعلى في النصفين بكلّ معايرة (‏H029)، ويومُها أضعفُ أيّامها؛ وعقدُ الشراء فيه لم يجتز الساعيّ (‏H030)
FWD_GAP_UP = 0.005


async def spy_gap() -> float | None:
    """فجوةُ افتتاح SPY اليوم — أو None إن تعذّرت (فلا يُمنع الدخولُ بلا قراءة)."""
    try:
        from app.services.live_quote import yahoo_quotes
        return gap_of((await asyncio.wait_for(yahoo_quotes(["SPY"]), 15)).get("SPY") or {})
    except Exception:                                             # noqa: BLE001
        return None


# ‏D1093 (عتابُ المالك 2026-12-18: «لماذا اختار عقدَ بيعٍ والسوقُ صاعد؟» — ثالثُ بيعٍ خاسرٍ في ثلاثة أيّامٍ صعد فيها SPY من 696 إلى 726، والمتوسّطان
# ما زالا «هابطاً»): المتوسّطان يتأخّران عند الانعطاف، فحركةُ اليومين الأخيرين تكشفه — بعد يومين صعد فيهما SPY ‏2٪ فأكثر لا عقودَ بيعٍ
# (‏H043: بالساعة سنتين −87٪ للصفقة في النصفين، والقاعدةُ بدونها أعلى في النصفين بكلّ معايرة؛ ويوميّاً 22 سنة أعلى إجمالاً وفي النصف الثاني)
FWD_RALLY2 = 0.02


async def spy_rally2(now: datetime) -> float | None:
    """حركةُ SPY في الجلستين المكتملتين الأخيرتين (إغلاقُ الأمس ÷ إغلاق ما قبله بجلستين − 1) — أو None إن تعذّرت."""
    try:
        from app.services.market_data import market_service as M
        from app.services.market_session import NY
        from app.services.uoa import _bdate
        today = now.astimezone(NY).date().isoformat()
        rows = sorted((_bdate(b), b.get("close")) for b in (await asyncio.wait_for(M.get_bars("SPY", "1d"), 30) or [])
                      if _bdate(b) and isinstance(b.get("close"), (int, float)))
        c = [x for d, x in rows if d < today]
        return c[-1] / c[-3] - 1 if len(c) >= 3 and c[-3] > 0 else None
    except Exception:                                             # noqa: BLE001
        return None


# ‏D1094 (المالك 2026-12-18: «اقترح منهجيّةً لنقطة محور السوق اليوميّة كنقطةٍ فاصلةٍ بين الاتّجاه الصاعد والهابط»): لا عقودَ بيعٍ والسعرُ فوق محور
# اليوم (‏P = (أعلى + أدنى + إغلاق الأمس) ÷ 3 لـSPY) — يوميّاً 2006–2026 البيعُ دون المحور +38.3٪ مقابل +23.0٪ فوقه، وبالساعة سنتين +32.0٪
# مقابل −5.7٪، والقاعدةُ به أعلى في النصفين بالطريقين وبكلّ معايرة (‏H046)
async def spy_pivot(now: datetime) -> tuple[float | None, float | None]:
    """(سعرُ SPY الآن، محورُ اليوم من أعلى الأمس وأدناه وإغلاقه) — أو None لما تعذّر."""
    try:
        from app.services.live_quote import yahoo_quotes
        from app.services.market_data import market_service as M
        from app.services.market_session import NY
        from app.services.uoa import _bdate
        today = now.astimezone(NY).date().isoformat()
        rows = sorted((_bdate(b), b) for b in (await asyncio.wait_for(M.get_bars("SPY", "1d"), 30) or []) if _bdate(b))
        y = [b for d, b in rows if d < today]
        piv = None
        if y and all(isinstance(y[-1].get(k), (int, float)) for k in ("high", "low", "close")):
            piv = (y[-1]["high"] + y[-1]["low"] + y[-1]["close"]) / 3
        px = ((await asyncio.wait_for(yahoo_quotes(["SPY"]), 15)).get("SPY") or {}).get("regularMarketPrice")
        return (float(px) if isinstance(px, (int, float)) else None), piv
    except Exception:                                             # noqa: BLE001
        return None, None


# ‏D1114 (المالك 2026-12-22: «اليوم كان فيه هبوطٌ قويّ وتوقّعت مسارَ التدفّق يعمل… وين التنبيهات وين الراصد»): المتوسّطان يقرآن اتّجاهَ الأسابيع
# فيبقيان «متذبذباً» في يومٍ هبط فيه QQQ ‏1.5٪ — فمحفظةُ التجارب وحدَها تقرأ اتّجاهَ اليوم نفسِه: متوسّطُ حركة SPY وQQQ عن إغلاق أمس.
# تجربةٌ مسجَّلة (‏H078) لا قاعدةٌ معتمدة: لا تُفتح على حسابٍ مربوطٍ بالوسيط
DAY_MOVE = 0.003


async def day_dir() -> tuple[str | None, float | None]:
    """(جهةُ العقد باتّجاه اليوم، متوسّطُ حركة SPY وQQQ عن إغلاق أمس) — وما لم يصل السعران معاً فلا جهة."""
    try:
        from app.services.live_quote import prev_close, yahoo_quotes
        q = await asyncio.wait_for(yahoo_quotes(["SPY", "QQQ"]), 15)
        ch = [q[s]["regularMarketPrice"] / prev_close(q[s]) - 1 for s in ("SPY", "QQQ")]
        m = sum(ch) / 2
        return ("put" if m <= -DAY_MOVE else "call" if m >= DAY_MOVE else None), m
    except Exception:                                             # noqa: BLE001
        return None, None


async def _fwd_hunt(st: dict, now: datetime) -> dict | None:
    """صيدُ الاختبار الأماميّ من تنبيهات اليوم الحيّة باتّجاه السوق."""
    from app.services import uoa
    from app.services.options_chain import chain
    reg = await uoa.regime_now()
    # ‏D1052 (المالك 2026-12-16: «اعمل اختباراً بمعاييرنا للماضي وعلى 22 سنة»): عقودُ البيع لأجل اليوم والسوقُ هابط ‏+25.5٪ للصفقة مقابل ‏+0.6٪
    # للدخول العشوائيّ في النصفين؛ وعقودُ الشراء والسوقُ صاعد دون العشوائيّ في النصفين بكلّ معايرةٍ للتسعير — فالصاعدُ بلا دخول
    want = "put" if reg == "down" else None
    by_day = st.get("market") == "lab" and bool(cfg(st).get("day"))   # ‏D1114
    move = None
    if by_day:
        want, move = await day_dir()
    today = now.date().isoformat()
    fwd_open = [p for p in st["positions"] if p.get("fwd")]
    day_n = sum(1 for p in st["positions"] + st.get("closed", []) if p.get("fwd") and str(p.get("opened") or "")[:10] == today)
    held = {p["contract"] for p in st["positions"]} | {c["contract"] for c in st.get("closed", []) if str(c.get("opened") or "")[:10] == today}
    budget = fwd_budget(equity(st))                               # ‏D1030: حدُّ هذا المسار وحده · ‏D1056: وربعُ المحفظة الصغيرة
    # ‏D1089: الحدُّ لليوم كلِّه لا لكلّ صفقة — صفقاتُ اليوم الواحد متلازمة (‏H009)، فحدٌّ لكلٍّ منها يضاعف المخاطرةَ بعددها
    spent = sum(float(p.get("cost") or 0) for p in st["positions"] + st.get("closed", [])
                if p.get("fwd") and str(p.get("opened") or "")[:10] == today)
    left = max(0.0, budget - spent)
    cap = fwd_day_cap(equity(st))                                 # ‏D1053
    meta = {"at": _iso(), "regime": reg, "want": want, "open": len(fwd_open), "today": day_n, "cap": cap, "bought": 0, "skipped": {},
            "day_budget": round(budget, 2), "day_left": round(left, 2)}
    st["fwd_meta"] = meta
    if by_day:
        meta["move"] = round(move * 100, 2) if move is not None else None
        if not want:
            meta["why"] = ("لم تصل حركة SPY وQQQ في وقتها، فلا دخول." if move is None
                           else f"حركة SPY وQQQ اليوم {move * 100:+.2f}%، وهي دون 0.3% في أي اتجاه، فلا دخول.")
            return None
    if not want:
        meta["why"] = ("السوقُ صاعد — عقودُ الشراء لم تجتز القياس (دون الدخول العشوائيّ على 22 سنة)، فلا دخول." if reg == "up"
                       else "السوقُ متذبذب — لا دخولَ حتى يتّضح اتّجاهُه.")
        return None
    # ومرشّحاتُ «السوق هابط» الثلاثةُ (الفجوةُ والارتدادُ والمحور) لقاعدته وحدها — واتّجاهُ اليوم يقرأ الحركةَ نفسَها
    g = None if by_day else await spy_gap()                       # ‏D1084
    meta["gap"] = round(g * 100, 2) if g is not None else None
    if g is not None and g >= FWD_GAP_UP:
        meta["why"] = (f"افتتح SPY صاعداً {g * 100:+.2f}٪ — عقودُ البيع في يوم الفجوة الصاعدة أضعفُ أيّام المسار، والقاعدةُ بدونها أعلى في النصفين"
                       " على 22 سنة وبالساعة، فلا دخولَ اليوم.")
        return None
    r2 = None if by_day else await spy_rally2(now)                # ‏D1093
    meta["rally2"] = round(r2 * 100, 2) if r2 is not None else None
    if r2 is not None and r2 >= FWD_RALLY2:
        meta["why"] = (f"صعد SPY {r2 * 100:+.2f}٪ في الجلستين الأخيرتين — بعد ارتدادٍ كهذا يتأخّر المتوسّطان عن الانعطاف، وعقودُ البيع فيه خاسرةٌ"
                       " بالساعة سنتين في النصفين، فلا دخولَ اليوم.")
        return None
    px, piv = (None, None) if by_day else await spy_pivot(now)   # ‏D1094
    meta["pivot"] = round(piv, 2) if piv else None
    if px is not None and piv is not None and px >= piv:
        meta["why"] = (f"SPY ‏{px:,.2f} فوق محور اليوم {piv:,.2f} — عقودُ البيع فوق المحور أضعفُ بكثير (بالساعة سنتين −5.7٪ مقابل +32٪ دونه)،"
                       " فلا دخولَ حتى ينزل دونه.")
        return None
    cands = sorted((a for a in uoa.load().get("alerts") or [] if a.get("src", "live") == "live" and a.get("date") == today
                    and a.get("type") == want and a.get("contract") not in held and a.get("status") != "منتهية"
                    and a.get("symbol") not in FWD_SKIP and fwd_dte_ok(a, now)), key=lambda a: -(a.get("prem") or 0))
    bought = None

    def skip(why: str) -> None:
        meta["skipped"][why] = meta["skipped"].get(why, 0) + 1
    for a in cands:
        if len(fwd_open) >= FWD_MAX_OPEN or day_n >= cap or left < FWD_MIN_ASK * 100:
            break
        # ‏D1114: مئاتُ التنبيهات في اليوم وحدُّ المحفظة الصغيرة 50$ — فما سعرُه المرصودُ فوق الحدّ بربعه لا تُقرأ سلسلتُه، وتنتهي الدورةُ في مهلتها
        if by_day and (a.get("cur") or a.get("entry") or 0) * 100 > left * FWD_CHASE:
            skip("فوق حدّ الصفقة")
            continue
        ch = await chain(a["symbol"], a.get("t")) if a.get("t") else None
        row = next((r for r in ((ch or {}).get("calls" if want == "call" else "puts") or []) if r.get("contract") == a["contract"]), None)
        ask, bid = (row or {}).get("ask"), (row or {}).get("bid")
        if not ask or not bid or ask < FWD_MIN_ASK:
            skip("لا عرضَ وطلبَ حيّين")
            continue
        if (ask - bid) / ask > FWD_MAX_SPREAD:
            skip("فارقٌ واسع")
            continue
        if ask > (a.get("entry") or ask) * FWD_CHASE:
            skip("صعد بعد التنبيه — لا لحاق")
            continue
        qty = path_qty(st, ask, left)
        if qty < 1:
            skip("فوق حدّ الصفقة")
            continue
        k = {"contract": a["contract"], "symbol": a["symbol"], "type": a["type"], "strike": a.get("strike"), "expiry": a.get("expiry"), "t": a.get("t"),
             "ask": float(ask), "bid": float(bid), "price": (ch or {}).get("price"), "dte": a.get("dte"),
             "stop": round(ask * (1 - FWD_SL), 4) if FWD_SL else 0.0, "take_x": fwd_tp(a["type"])}
        why = [f"مسار التدفّق باتجاه اليوم: حركة SPY وQQQ {move * 100:+.2f}%، فالعقد {'شراء' if want == 'call' else 'بيع'}." if by_day else
               f"مسارُ التدفّق غير الاعتياديّ (‏D1030): السوقُ {'صاعد' if reg == 'up' else 'هابط'} فـ{'شراءٌ' if want == 'call' else 'بيعٌ'} مع اتّجاهه.",
               f"صفقةٌ غيرُ اعتيادية: حجم {a.get('vol')} مقابل {a.get('oi')} عقداً قائماً، بنحو {(a.get('prem') or 0) / 1e3:,.0f} ألف دولار.",
               f"القاعدةُ المقيسة على أسعار الراصد الحقيقية: جنيٌ +{(fwd_tp(a['type']) - 1) * 100:.0f}٪ بلا وقف، وإلا البيعُ قبل إغلاق يوم الانتهاء."]
        p = buy(st, k, qty, why, src="fwd")
        p.update(auto=True, fwd=True, managed=True, regime=reg, alert_at=a.get("at"), alert_prem=a.get("prem"))
        from app.services import broker_mirror as BM               # ‏D1071 · ‏D1072: حصّةُ صقر وحصصُ المختبر في حساب IBKR التجريبيّ
        if BM.enabled(st):
            BM.mark_new(p)
            BM.lab_rows(st, p)
        log(st, "buy", f"مسارُ التدفّق: شراء {qty} × {_title(p)} بسعر {ask:.2f} (الكلفة {p['cost']:,.2f}$) — الجني {ask * fwd_tp(a['type']):.2f}، وإلا البيعُ قبل الانتهاء.", p["symbol"])
        fwd_open.append(p)
        day_n += 1
        meta["bought"] += 1
        left = max(0.0, left - float(p.get("cost") or 0))         # ‏D1089
        held.add(a["contract"])
        bought = bought or p
    meta.update(open=len(fwd_open), today=day_n, day_left=round(left, 2))
    return bought


# ══ ‏D1077 مسارُ الفجوة — من صفقة المنافس الثاني (MGT · ‏SPX 6965 Call يوم 2026-12-16)، مقيسٌ بمعاييرنا واعتُمد بقرار المالك ══
# المالك 2026-12-17: «أخبرتك سابقاً أن نعمل بذكاءٍ وبجهدٍ أقلّ — الماضي هو دليلُ وإثباتُ المستقبل». يومٌ يفتح فيه الصندوقُ هابطاً 1٪ أو
# أكثر عن إغلاق أمسه ⇐ عقدُ شراءٍ لأجل اليوم فوق سعر الافتتاح بـ1٪، والخروجُ كالتدفّق (×4 وإلا البيعُ عند 15:45). قِيس (‏H024):
#   22 سنة يوميّاً (‏SPY · QQQ · IWM · تقلّبُ الافتتاح ×1.6): +48.7٪ للصفقة (+48.3٪/+49.1٪ في النصفين) مقابل −18.5٪ لكلّ الأيّام؛
#   وسنتان بالساعة: +31.7٪ (+40.4٪/+21.2٪) مقابل −34.8٪؛ ويتفوّق على العشوائيّ بكلّ معايرةٍ وفي النصفين.
GAP_UNIV = ["SPY", "QQQ", "IWM"]
GAP_MIN, GAP_OTM, GAP_MAX_SPREAD = -0.01, 0.01, 0.25
GAP_WINDOW = (9 * 60 + 35, 10 * 60)            # بعد الافتتاح بخمس دقائق إلى العاشرة بتوقيت نيويورك — المقيسُ دخولٌ عند الافتتاح


def gap_of(q: dict) -> float | None:
    """فجوةُ الافتتاح: سعرُ افتتاح اليوم إلى إغلاق الأمس — أو None إن غاب أحدُهما."""
    from app.services.live_quote import prev_close
    o, pc = q.get("regularMarketOpen"), prev_close(q)
    if not isinstance(o, (int, float)) or not isinstance(pc, (int, float)) or o <= 0 or pc <= 0:
        return None
    return o / pc - 1


async def _gap_hunt(st: dict, now: datetime) -> dict | None:
    """صيدُ مسار الفجوة: مرّةً في اليوم بعد الافتتاح — الأعمقُ فجوةً أوّلاً، ضمن ربع المحفظة."""
    from app.services.live_quote import yahoo_quotes
    from app.services.market_session import NY
    from app.services.options_chain import chain
    ny = now.astimezone(NY)
    today = ny.date().isoformat()
    mins = ny.hour * 60 + ny.minute
    day_n = sum(1 for p in st["positions"] + st.get("closed", []) if p.get("gap") and str(p.get("opened") or "")[:10] == today)
    if not (GAP_WINDOW[0] <= mins <= GAP_WINDOW[1]) or day_n:
        if not (st.get("gap_meta") or {}).get("date") == today:
            st["gap_meta"] = {"at": _iso(), "date": None, "why": "يُقرأ بين 9:35 و10:00 بتوقيت نيويورك."}
        return None
    q = await yahoo_quotes(GAP_UNIV)
    gaps = {s_: gap_of(q.get(s_) or {}) for s_ in GAP_UNIV}
    meta = {"at": _iso(), "date": today, "gaps": {k: (round(v * 100, 2) if v is not None else None) for k, v in gaps.items()}, "bought": 0, "skipped": {}}
    st["gap_meta"] = meta
    cands = sorted(((s_, g) for s_, g in gaps.items() if g is not None and g <= GAP_MIN), key=lambda x: x[1])
    if not cands:
        meta["why"] = "لا فجوةَ هابطةً 1٪ أو أكثر اليوم — لا دخول."
        return None
    budget = fwd_budget(equity(st))

    def skip(sym: str, why: str) -> None:
        meta["skipped"][sym] = why
    for sym, g in cands:
        o = float((q.get(sym) or {}).get("regularMarketOpen"))
        base = await chain(sym)
        e = next((x for x in (base or {}).get("expirations") or [] if x.get("date") == today), None)
        if not e:
            skip(sym, "لا أجلَ لليوم"); continue
        ch = await chain(sym, e["t"])
        rows = sorted((r for r in (ch or {}).get("calls") or [] if r.get("strike") and r["strike"] >= o * (1 + GAP_OTM)), key=lambda r: r["strike"])
        row = rows[0] if rows else None
        ask, bid = (row or {}).get("ask"), (row or {}).get("bid")
        if not ask or not bid:
            skip(sym, "لا عرضَ وطلبَ حيّين"); continue
        if (ask - bid) / ask > GAP_MAX_SPREAD:
            skip(sym, "فارقٌ واسع"); continue
        qty = path_qty(st, ask, budget)
        if qty < 1:
            skip(sym, "فوق حدّ الصفقة"); continue
        k = {"contract": row["contract"], "symbol": sym, "type": "call", "strike": row["strike"], "expiry": today, "t": e["t"],
             "ask": float(ask), "bid": float(bid), "price": (ch or {}).get("price"), "dte": 0, "stop": 0.0, "take_x": FWD_TP_PUT}
        why = [f"مسارُ الفجوة (‏D1077): افتتح {sym} هابطاً {g * 100:.1f}٪ عن إغلاق أمسه — عقدُ شراءٍ لأجل اليوم فوق الافتتاح بـ1٪.",
               "قِيس على 22 سنة: +48.7٪ للصفقة في النصفين مقابل −18.5٪ لكلّ الأيّام؛ وعلى سنتين بالساعة +31.7٪ مقابل −34.8٪.",
               f"الخروج: ×{FWD_TP_PUT:g} وإلا البيعُ عند 15:45 — بلا وقف."]
        p = buy(st, k, qty, why, src="gap")
        p.update(auto=True, gap=True, managed=True, gap_pct=round(g * 100, 2))
        log(st, "buy", f"مسارُ الفجوة: شراء {qty} × {_title(p)} بسعر {ask:.2f} (الكلفة {p['cost']:,.2f}$) — الفجوة {g * 100:.1f}٪، الجني {ask * FWD_TP_PUT:.2f}، وإلا البيعُ قبل الإغلاق.", sym)
        from app.services import broker_mirror as BM               # ‏D1071: حصّةُ صقر في حساب IBKR التجريبيّ (لا مختبرَ لهذا المسار)
        if BM.enabled(st):
            BM.mark_new(p)
        meta["bought"] = 1
        return p
    return None


# ══ ‏D1025 قاعدةُ الاتّجاه — المقيسةُ على 22 سنة (المالك 2026-12-14: «طبّق القاعدة») ══
# أُعيد تشغيلُ خوارزمية صقر يوماً بيوم من 2005 (28,154 صفقة · 51 رمزاً · تسعيرٌ بنموذج بلاك-شولز بتقلّب مؤشّر الخوف): الإشارةُ لا تزيد
# على اتّجاه السوق (الشراءُ في كلّ يومٍ صاعدٍ للصناديق +13.8٪ للصفقة مقابل +10.8٪ بالإشارة)، والبيعُ في الهابط خاسرٌ في كلّ القواعد،
# والجنيُ والوقفُ القريبان يقلبان الرابحَ خاسراً، وخارجَ المال أسوأ (3٪: الفوزُ 28٪ بدل 42٪). فالقاعدة:
#   شراءٌ وحده والسوقُ صاعد (‏SPY فوق متوسّطَيه)، من صناديق المؤشّرات والقطاعات، عقدٌ عند السعر بأجل 35–60 يوماً، دخولٌ جديدٌ للصندوق
#   بعد سبعة أيامٍ على الأقلّ، والخروجُ قبل الانتهاء بيومين — بلا جنيٍ ولا وقف؛ وما يفوق حدَّ الصفقة من الصناديق يُترك بسببه.
TREND_ETF = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU"]
TREND_DTE, TREND_EXIT_DTE, TREND_GAP_DAYS, TREND_MAX_DAY, TREND_MAX_SPREAD = (35, 60), 2, 7, 3, 0.15


def trend_exit(p: dict, bid: float | None, now: datetime) -> tuple[str, str] | None:
    """خروجُ قاعدة الاتّجاه: الأجلُ وحده (قبل الانتهاء بيومين) — وما انتهى يُحسم."""
    from app.services.market_session import NY
    today = now.astimezone(NY).date()
    try:
        left = (datetime.fromisoformat(str(p.get("expiry"))).date() - today).days
    except Exception:                                             # noqa: BLE001
        return None
    if left < 0:
        return "expiry", "انتهى أجلُ العقد."
    if left <= TREND_EXIT_DTE:
        return "time", f"بقي {left} يوماً على الانتهاء — الخروجُ بالقاعدة المقيسة."
    return None


async def _trend_hunt(st: dict, now: datetime) -> dict | None:
    """صيدُ قاعدة الاتّجاه: والسوقُ صاعدٌ وحده — عقدُ شراءٍ عند السعر لصندوقٍ لم يُدخَل منذ سبعة أيام، ضمن حدّ الصفقة."""
    from app.services import uoa
    from app.services.options_chain import chain
    reg = await uoa.regime_now()
    budget = float(cfg(st).get("per_trade") or 200)
    meta = {"at": _iso(), "regime": reg, "bought": 0, "skipped": {}, "picks": [], "per_trade": budget}   # ‏D1026: بطاقاتُ الترشيح في الواجهة
    st["trend_meta"] = meta
    if reg != "up":
        meta["why"] = "السوقُ ليس صاعداً — لا دخولَ جديد (والقائمُ إلى أجله)."
        return None
    if equity(st) * 0.25 < budget:
        # ‏D1058 (المالك 2026-12-16: «يبدأ مسارُ التدفّق حتى يزيد الرصيدُ للزخم ثمّ يصل للاتّجاه»): عقدُ الاتّجاه لا يتجاوز ربعَ المحفظة
        # — كالتدفّق (‏D1056) والزخم (‏D1057): عقدٌ بالمحفظة كلِّها يُنهي الصغيرةَ في خسارةٍ واحدة
        meta["why"] = f"المحفظةُ دون {budget * 4:,.0f}$ — عقدُ الاتّجاه ({budget:,.0f}$) يتجاوز ربعَها، فلا دخول."
        meta["small"] = budget * 4
        return None
    today = now.date()
    last: dict[str, str] = {}
    for p in st["positions"] + st.get("closed", []):
        if p.get("trend"):
            last[p["symbol"]] = max(last.get(p["symbol"], ""), str(p.get("opened") or "")[:10])
    day_n = sum(1 for p in st["positions"] + st.get("closed", []) if p.get("trend") and str(p.get("opened") or "")[:10] == today.isoformat())
    bought = None

    def skip(sym: str, why: str) -> None:
        meta["skipped"][sym] = why
    for sym in TREND_ETF:
        if day_n >= TREND_MAX_DAY or st["cash"] < budget:
            break
        if last.get(sym) and (today - datetime.fromisoformat(last[sym]).date()).days < TREND_GAP_DAYS:
            continue
        base = await chain(sym)
        exps = [e for e in (base or {}).get("expirations") or [] if TREND_DTE[0] <= (e.get("dte") or 0) <= TREND_DTE[1]]
        if not exps:
            skip(sym, "لا أجلَ بين 35 و60 يوماً")
            continue
        e = min(exps, key=lambda x: abs((x.get("dte") or 0) - 45))
        ch = await chain(sym, e["t"])
        S = (ch or {}).get("price") or (base or {}).get("price")
        rows = [r for r in (ch or {}).get("calls") or [] if r.get("strike") and r.get("ask") and r.get("bid")]
        if not S or not rows:
            skip(sym, "لا سلسلةَ حيّة")
            continue
        r = min(rows, key=lambda x: abs(x["strike"] - S))                # عند السعر — لا خارجَ المال (المقيسُ أسوأ)
        ask, bid = float(r["ask"]), float(r["bid"])
        if (ask - bid) / ask > TREND_MAX_SPREAD:
            skip(sym, f"فارقٌ واسع ({(ask - bid) / ask * 100:.0f}٪)")
            continue
        qty = path_qty(st, ask, budget)
        card = {"symbol": sym, "strike": r["strike"], "expiry": e["date"], "dte": e.get("dte"), "ask": ask, "price": S,
                "qty": max(qty, 0), "cost": round(max(qty, 1) * ask * 100, 2)}
        if qty < 1:
            skip(sym, f"العقدُ عند السعر بـ{ask * 100:,.0f}$ فوق حدّ الصفقة {budget:,.0f}$")
            if len(meta["picks"]) < 6:
                meta["picks"].append({**card, "state": "over"})
            continue
        k = {"contract": r["contract"], "symbol": sym, "type": "call", "strike": r["strike"], "expiry": e["date"], "t": e["t"], "ask": ask, "bid": bid,
             "price": S, "dte": e.get("dte"), "stop": 0.0, "take_x": None}
        why = ["قاعدةُ الاتّجاه (‏D1025) — المقيسةُ على 22 سنة: السوقُ صاعدٌ (‏SPY فوق متوسّطَيه 20 و50) فشراءٌ عند السعر لصندوق مؤشّرٍ أو قطاع.",
               f"عقدٌ بأجل {e.get('dte')} يوماً عند السعر {r['strike']:g} (السعرُ {S:,.2f}) — يُحتفظ به حتى قبل الانتهاء بيومين، بلا جنيٍ ولا وقف.",
               "في الماضي: الفوزُ 42٪ ومتوسّطُ الصفقة نحو +11–14٪ للصناديق، رابحةٌ في 14 سنةً من 21 — والسنواتُ السيّئة واردة."]
        p = buy(st, k, qty, why, src="trend")
        p.update(auto=True, trend=True, managed=True, stop=0.0, take_x=None)
        meta["picks"].append({**card, "state": "bought", "id": p["id"]})
        log(st, "buy", f"قاعدةُ الاتّجاه: شراء {qty} × {_title(p)} بسعر {ask:.2f} (الكلفة {p['cost']:,.2f}$) — يُحتفظ به حتى قبل الانتهاء بيومين.", sym)
        day_n += 1
        meta["bought"] += 1
        bought = bought or p
    return bought


# ══ ‏D1032 مسارُ زخم الحجم (المالك 2026-12-15: «ابنِ مسارَ زخم الحجم») ══
# قِيس على 2005–2026 (‏scripts/research/saqr_paths — الدفعةُ الثانية): «حجمٌ فوق 150٪ من متوسّطه في يومٍ صاعد» للأسهم والسوقُ صاعدٌ أو الخوفُ
# منخفض — 61 مساراً حقيقياً مقابل 0 وهمياً عند ‏t ≥ 2 في النصفين. وأفضلُ بنيته: عقدُ شراءٍ خارجَ السعر 6٪ بأجلٍ أقربُه إلى 14 يوماً، جنيٌ ‏+50٪
# ووقفٌ ‏−50٪ وإلا البيعُ قبل الانتهاء بيومين. والإشارةُ على إغلاق اليوم، فتُقرأ في آخر نصف ساعةٍ من الجلسة بحجم اليوم حتى لحظتها.
VOL_UNIV = ["AAPL", "ADBE", "AMD", "AMZN", "ARM", "AVGO", "BA", "BABA", "COIN", "COST", "CRM", "DIS", "GOOGL", "HOOD", "INTC", "JPM", "LULU",
            "META", "MSFT", "MSTR", "MU", "NFLX", "NIO", "NVDA", "ORCL", "PLTR", "PYPL", "RIVN", "SHOP", "SMCI", "SNOW", "SOFI", "TSLA", "TSM",
            "UBER", "WMT", "XOM"]                                  # الأسهمُ المقيسةُ نفسُها — لا غيرُها
VOL_BUDGET, VOL_OTM, VOL_DTE, VOL_TP, VOL_SL, VOL_EXIT_DTE = 250.0, 1.06, (8, 24), 1.5, 0.5, 2
# ‏D1039 (قِيس 2026-12-15): كانت النافذةُ 15:30–15:55 وبوّابةُ آخر الجلسة تمنع الدخولَ بعد 15:40 (‏CLOSE_WAIT = 20) والصيدُ كلَّ عشرين دقيقة —
# فقد لا يُصاد زخمُ الحجم يوماً قطّ. فالنافذةُ 15:00 حتى قبل البوّابة بدقيقة: محاولتان على الأقلّ، وحجمُ اليوم حتى 15:00 (نحو أربعة أخماسه) أشدُّ شرطاً لا أرخى
VOL_MAX_DAY, VOL_MAX_OPEN, VOL_GAP_DAYS, VOL_MAX_SPREAD = 3, 6, 14, 0.20
VOL_WINDOW = (15 * 60, 16 * 60 - CLOSE_WAIT - 1)


def vol_signal(bars: list[dict]) -> dict | None:
    """إشارةُ زخم الحجم على آخر شمعةٍ يومية: حجمُها فوق 150٪ من متوسّط العشرين قبلها، وإغلاقُها فوق إغلاق أمس، وقيمتُها فوق 3 ملايين دولار."""
    if len(bars) < 22:
        return None
    t, y = bars[-1], bars[-2]
    v, c, c0 = float(t.get("volume") or 0), float(t.get("close") or 0), float(y.get("close") or 0)
    avg = sum(float(b.get("volume") or 0) for b in bars[-21:-1]) / 20
    if not (avg > 0 and c > 0 and c0 > 0):
        return None
    if v > 1.5 * avg and c > c0 and c * v > 3e6:
        return {"vol": v, "avg": avg, "ratio": round(v / avg, 2), "close": c, "chg": round((c / c0 - 1) * 100, 2)}
    return None


def vol_exit(p: dict, bid: float | None, now: datetime) -> tuple[str, str] | None:
    """خروجُ زخم الحجم: جنيٌ ‏+50٪ · وقفٌ ‏−50٪ · وإلا البيعُ قبل الانتهاء بيومين — وما انتهى يُحسم."""
    from app.services.market_session import NY
    try:
        left = (datetime.fromisoformat(str(p.get("expiry"))).date() - now.astimezone(NY).date()).days
    except Exception:                                             # noqa: BLE001
        return None
    if left < 0:
        return "expiry", "انتهى أجلُ العقد."
    if bid and bid >= p["entry_px"] * VOL_TP:
        return "take", f"بلغ الجني +{(VOL_TP - 1) * 100:.0f}٪: {p['entry_px']:.2f} ⇐ {bid:.2f}."
    if bid and bid <= p["entry_px"] * (1 - VOL_SL):
        return "stop", f"سعرُ الطلب {bid:.2f} عند الوقف −{VOL_SL * 100:.0f}٪ من {p['entry_px']:.2f}."
    if left <= VOL_EXIT_DTE:
        return "time", f"بقي {left} يوماً على الانتهاء — الخروجُ بالقاعدة المقيسة."
    return None


async def _market_ok() -> tuple[bool, str, float | None]:
    """شرطُ السوق المقيس: صاعدٌ (‏SPY فوق متوسّطَيه) أو مؤشّرُ الخوف دون 16."""
    from app.services import uoa
    reg = await uoa.regime_now()
    vix = None
    try:
        from app.services.market_data import market_service as M
        vb = await asyncio.wait_for(M.get_bars("^VIX", "1d"), 30) or []
        vix = float(vb[-1]["close"]) if vb else None
    except Exception:                                             # noqa: BLE001
        vix = None
    return (reg == "up" or (vix is not None and vix < 16)), reg, vix


async def _vol_hunt(st: dict, now: datetime) -> dict | None:
    """صيدُ زخم الحجم — مرّةً في اليوم في آخر نصف ساعةٍ من الجلسة."""
    from app.services.market_session import NY
    from app.services.chart_scan import daily
    from app.services.options_chain import chain
    ny = now.astimezone(NY)
    today = ny.date().isoformat()
    meta = st.get("vol_meta") or {}
    mins = ny.hour * 60 + ny.minute
    if not (VOL_WINDOW[0] <= mins <= VOL_WINDOW[1]) or meta.get("date") == today:
        if not meta:
            st["vol_meta"] = {"at": _iso(), "date": None, "why": "يُقرأ في آخر نصف ساعةٍ من الجلسة."}
        return None
    ok, reg, vix = await _market_ok()
    meta = {"at": _iso(), "date": today, "regime": reg, "vix": vix, "signals": [], "bought": 0, "skipped": {}}
    st["vol_meta"] = meta
    if not ok:
        meta["why"] = "السوقُ ليس صاعداً والخوفُ ليس منخفضاً — لا دخول (والقائمُ إلى خروجه)."
        return None
    if equity(st) * 0.25 < VOL_BUDGET:
        # ‏D1057 (المالك 2026-12-16: «نجعلها 250 دولاراً ونكسب مسارين يعملان بدل الواحد»): عقدُ الزخم (250$) لا يتجاوز ربعَ المحفظة —
        # على 22 سنة: الزخمُ وحده من 250$ بعقدٍ بالمحفظة كلِّها رابحٌ في 4٪ من السنوات ووسيطُه ‏−58٪؛ فيبدأ من 1,000$
        meta["why"] = f"المحفظةُ دون {VOL_BUDGET * 4:,.0f}$ — عقدُ الزخم ({VOL_BUDGET:,.0f}$) يتجاوز ربعَها، فلا دخول."
        meta["small"] = VOL_BUDGET * 4
        return None
    last: dict[str, str] = {}
    for p in st["positions"] + st.get("closed", []):
        if p.get("vol"):
            last[p["symbol"]] = max(last.get(p["symbol"], ""), str(p.get("opened") or "")[:10])
    open_n = sum(1 for p in st["positions"] if p.get("vol"))
    day_n = sum(1 for p in st["positions"] + st.get("closed", []) if p.get("vol") and str(p.get("opened") or "")[:10] == today)
    held = {p["symbol"] for p in st["positions"]}
    sigs = []
    for sym in VOL_UNIV:
        try:
            sg = vol_signal(await asyncio.wait_for(daily(sym, "us"), 30))
        except Exception:                                         # noqa: BLE001
            sg = None
        if sg:
            sigs.append((sym, sg))
    sigs.sort(key=lambda x: -x[1]["ratio"])                       # الأعلى نسبةَ حجمٍ أوّلاً
    meta["signals"] = [{"symbol": s_, **g} for s_, g in sigs[:12]]
    bought = None

    def skip(sym: str, why: str) -> None:
        meta["skipped"][sym] = why
    for sym, sg in sigs:
        if day_n >= VOL_MAX_DAY or open_n >= VOL_MAX_OPEN or st["cash"] < VOL_BUDGET:
            break
        if sym in held:
            skip(sym, "مركزٌ قائمٌ على الرمز"); continue
        if last.get(sym) and (ny.date() - datetime.fromisoformat(last[sym]).date()).days < VOL_GAP_DAYS:
            skip(sym, "دُخل قبل أقلّ من أسبوعين"); continue
        base = await chain(sym)
        exps = [e for e in (base or {}).get("expirations") or [] if VOL_DTE[0] <= (e.get("dte") or 0) <= VOL_DTE[1]]
        if not exps:
            skip(sym, "لا أجلَ بين 8 و24 يوماً"); continue
        e = min(exps, key=lambda x: abs((x.get("dte") or 0) - 14))
        ch = await chain(sym, e["t"])
        S = (ch or {}).get("price") or sg["close"]
        rows = [r for r in (ch or {}).get("calls") or [] if r.get("strike") and r.get("ask") and r.get("bid")]
        if not rows:
            skip(sym, "لا سلسلةَ حيّة"); continue
        r = min(rows, key=lambda x: abs(x["strike"] - S * VOL_OTM))
        ask, bid = float(r["ask"]), float(r["bid"])
        if (ask - bid) / ask > VOL_MAX_SPREAD:
            skip(sym, f"فارقٌ واسع ({(ask - bid) / ask * 100:.0f}٪)"); continue
        qty = path_qty(st, ask, VOL_BUDGET)
        if qty < 1:
            skip(sym, f"العقدُ بـ{ask * 100:,.0f}$ فوق حدّ المسار {VOL_BUDGET:,.0f}$"); continue
        k = {"contract": r["contract"], "symbol": sym, "type": "call", "strike": r["strike"], "expiry": e["date"], "t": e["t"], "ask": ask, "bid": bid,
             "price": S, "dte": e.get("dte"), "stop": round(ask * (1 - VOL_SL), 4), "take_x": VOL_TP}
        why = [f"زخمُ الحجم (‏D1032): حجمُ اليوم {sg['ratio']:.1f}× متوسّطه وصعودٌ {sg['chg']:+.1f}٪، والسوقُ {'صاعد' if reg == 'up' else 'هادئُ الخوف'}.",
               f"عقدُ شراءٍ خارجَ السعر نحو 6٪ ({r['strike']:g}) بأجل {e.get('dte')} يوماً — جنيٌ +50٪ ووقفٌ −50٪، وإلا البيعُ قبل الانتهاء بيومين.",
               "قِيس على 22 سنة: يتفوّق على الدخول العشوائيّ في النصفين — والأسعارُ فيه تقديرٌ بنموذج، فيُثبت هنا على المحفظة التجريبية."]
        p = buy(st, k, qty, why, src="vol")
        p.update(auto=True, vol=True, managed=True)
        meta["bought"] += 1
        log(st, "buy", f"زخمُ الحجم: شراء {qty} × {_title(p)} بسعر {ask:.2f} (الكلفة {p['cost']:,.2f}$) — الجني {ask * VOL_TP:.2f} والوقف {p['stop']:.2f}.", sym)
        day_n += 1; open_n += 1; held.add(sym)
        bought = bought or p
    return bought


def exit_px(p: dict, bid: float | None, S: float | None, r: tuple[str, str] | None, now: datetime) -> float | None:
    """‏D1049 (أوّلُ جلسةٍ حيّة 2026-12-15: ‏QQQ Put 630 بِيع بسعر 0.00 عند 15:45 والراصدُ يسعّره 0.43 قبلها بثماني دقائق — غاب الطلبُ
    لحظتَها فبِيع بالصفر): سعرُ خروج المسار — الطلبُ الحيّ؛ وإن غاب عند خروج الأجل فالقيمةُ الذاتيةُ من سعر السهم لا الصفر،
    وإن غابا معاً والعقدُ لم ينتهِ يُعاد في الدورة التالية؛ وما انتهى ولا سعرَ له يُحسم بالصفر كما كان."""
    from app.services.market_session import NY
    if not r:
        return None
    if bid:
        return bid
    if r[0] != "expiry":
        return None
    # ‏D1075: ما انتهى أجلُه ولا طلبَ له يُحسم بالصفر — لا بقيمةٍ ذاتيّةٍ من سعر الصندوق بعد انتهائه (سعرُ الغد لا يسعّر عقدَ الأمس)؛
    # والقيمةُ الذاتيّةُ من سعر الصندوق ليوم الانتهاء نفسِه وحده
    if str(p.get("expiry") or "9999") < now.astimezone(NY).date().isoformat():
        return 0.0
    K = p.get("strike")
    if S and K:
        return round(max(0.0, (S - float(K)) if p.get("type") == "call" else (float(K) - S)), 4)
    return None


async def _review(st: dict, now: datetime, scan_tr: dict | None) -> list[dict]:
    """مراجعةُ المراكز: سعرُها الحيّ ووقفُها المتحرّك وقاعدةُ خروجها — صقرٌ يبيع مراكزَه، ومراكزُ المالك اليدوية يُنبَّه عليها في السجلّ ولا تُمسّ."""
    from app.services import cache
    from app.services import saqr_risk as RK
    out = []
    for p in list(st["positions"]):
        if p.get("day"):                                          # ‏D1232: يتابعه الحسابُ التجريبيُّ كلَّ دقيقة (‏saqr_day)، وهنا يُكتب ما نُفّذ
            continue
        if p.get("rng"):                                          # ‏D1105: يُحسم بإغلاق جلسته (‏saqr_range.settle)، وقيمتُه الآن من IBKR (‏broker_mirror.sync)
            continue
        bid, ask, S, dte = await quote_position(p)
        safe = RK.out(st, p, bid)                                 # ‏D1261: وقفُ إدارة المخاطر وهدفُها لكلّ مسار — ما لم تسبقها قاعدتُه
        if p.get("dip"):                                          # ‏D1098: الارتدادُ يُقرَّر آخرَ الجلسة (‏saqr_rebound.step) — وهنا أوامرُ المالك وحدها
            if bid:
                p.update(bid=bid, ask=ask, S=S, marked=_iso())
            r = None if _in_auction(st, p["id"]) else path_rule(p, bid, now) or safe
            c = sell(st, p["id"], bid, r[0], r[1]) if r else None
            if c:
                out.append(c)
                from app.services.saqr_rebound import count
                log(st, "sell", f"مسارُ الارتداد: بيع {count(c['qty'])} من {c['symbol']} بسعر {bid:.2f} — {REASON_AR[r[0]]}: {r[1]} النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}٪).", c["symbol"])
            continue
        if p.get("trend"):                                        # ‏D1025: قاعدةُ الاتّجاه وحدها (الأجل)
            if bid:
                p.update(bid=bid, marked=_iso())
            r = path_rule(p, bid, now, trend_exit) or safe
            px = exit_px(p, bid, S, r, now)                       # ‏D1049
            if r and px is not None:
                c = sell(st, p["id"], px, r[0], r[1])
                if c:
                    out.append(c)
                    log(st, "sell", f"قاعدةُ الاتّجاه: بيع {c['qty']:g} × {_title(c)} بسعر {px:.2f} — {REASON_AR[r[0]]}: {r[1]} · النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}٪).", c["symbol"])
            continue
        if p.get("vol"):                                          # ‏D1032: زخمُ الحجم بقاعدته وحدها
            if bid:
                p.update(bid=bid, marked=_iso())
            r = path_rule(p, bid, now, vol_exit) or safe
            px = exit_px(p, bid, S, r, now)                       # ‏D1049
            if r and px is not None:
                c = sell(st, p["id"], px, r[0], r[1])
                if c:
                    out.append(c)
                    log(st, "sell", f"زخمُ الحجم: بيع {c['qty']:g} × {_title(c)} بسعر {px:.2f} — {REASON_AR[r[0]]}: {r[1]} · النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}٪).", c["symbol"])
            continue
        if p.get("fwd") or p.get("gap"):                          # ‏D1024: قاعدةُ الاختبار الأماميّ وحدها · ‏D1077: ومسارُ الفجوة بقاعدته نفسِها
            if bid:
                p.update(bid=bid, marked=_iso())
            r = path_rule(p, bid, now, fwd_exit) or safe
            px = exit_px(p, bid, S, r, now)                       # ‏D1049
            if r and px is not None:
                c = sell(st, p["id"], px, r[0], r[1])
                if c:
                    out.append(c)
                    log(st, "sell", f"{'مسارُ الفجوة' if c.get('gap') else 'اختبارٌ أماميّ'}: بيع {c['qty']:g} × {_title(c)} بسعر {px:.2f} — {REASON_AR[r[0]]}: {r[1]} · النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}٪).", c["symbol"])
            continue
        if bid:
            p.update(bid=bid, marked=_iso())
            trail(p, bid)
        if ask:
            p["ask"] = ask
        if S:
            p["S"] = S
        tr = cache.get(f"saqr:tr:{p['symbol']}") or (scan_tr or cache.get("optpicks:scan:v3") or {}).get(p["symbol"])
        news = cache.get(f"optpicks:news:{p['symbol']}")
        r = exit_rule(p, bid, S, dte, tr, news) or safe
        if not r and not p.get("owner") and not p.get("managed"):
            r = await algo_exit(p, "us")
        if not r:
            continue
        code, why = r
        if not p.get("auto"):
            if p.get("alert") != code:
                p["alert"] = code
                log(st, "alert", f"إشارةُ خروجٍ لمركزك اليدويّ {_title(p)}: {REASON_AR[code]} — {why}", p["symbol"])
            continue
        if not bid:
            log(st, "info", f"{_title(p)}: {REASON_AR[code]} لكن لا طلبَ الآن — يُعاد في الدورة التالية.", p["symbol"])
            continue
        c = sell(st, p["id"], bid, code, why)
        if c:
            out.append(c)
            unit = "عقد" if kind_of(c) == "option" else "سهم"
            log(st, "sell", f"بيع {c['qty']:g} {unit} × {_title(c)} بسعر {bid:.2f} — {REASON_AR[code]}: {why} · النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}٪) بعد العمولات.",
                c["symbol"])
    return out


async def algo_exit(p: dict, market: str) -> tuple[str, str] | None:
    """‏D908: انقلابُ الخوارزمية على مركزٍ لصقر — مؤشّران من الثلاثة يعاكسان جهتَه بإغلاقٍ يوميّ (الشموعُ مخبّأةٌ ستّ ساعات) ⇐ خروج؛
    وأوامرُ المالك ومراكزُه المُدارة بقواعدها هو لا تُمسّ (‏D771)."""
    from app.services import saqr_algo as AL
    side = "long" if kind_of(p) == "stock" or p.get("type") == "call" else "short"
    try:
        a = await AL.of_symbol(p["symbol"], market, side)
    except Exception as e:                                        # noqa: BLE001
        logger.debug("صقر/الخوارزمية {}: {}", p.get("symbol"), type(e).__name__)
        return None
    why = AL.flipped(a)
    return ("algo", f"{why} ({a['oppose']} من 3 تعاكس المركز).") if why else None


def book_for(budget: float) -> tuple[int | None, list[dict]]:
    """دفترُ «عقود الخيارات» الذي يشتري منه التداولُ الآليّ (‏D779): دفترُ ميزانية العقد نفسِها، وإلا أكبرُ دفترٍ دونها — وتوصياتُه القائمةُ
    الأعلى درجةً أوّلاً."""
    have = [b for b in OP.book_budgets() if b <= budget + 1e-9]
    if not have:
        return None, []
    b = int(budget) if int(budget) in have else max(have)
    return b, sorted(OP.book_load(b)["open"], key=lambda e: -((e.get("card") or {}).get("score") or 0))


async def _hunt(st: dict, now: datetime) -> dict | None:
    """التداولُ الآليّ (‏D779 — المالك: «خلِّ التداولَ الآليَّ يشتري من عقود الخيارات»): يشتري من توصيات «عقود الخيارات» القائمة نفسِها التي يراها
    المالك — عقداً طويلَ الأجل بعرضه الحيّ ضمن ميزانية العقد، بوقفه وجنيه من أوامر المالك. لا أسهمَ ولا عقودَ قصيرة.
    ‏D832 — بابُ صقر الواحد للسوقين (‏saqr_council.gate_why): العقدُ على فرصةٍ من فرص اليوم وافق عليها صقرٌ كاملاً وباتّجاهه، ثمّ حكمٌ جديدٌ
    لحظةَ الشراء «يوافق» وقراءتُه الأخيرة «شراء/بيع»، ونسبةُ نجاحه (‏saqr_team.odds بوقف المالك) لا تقلّ عن حدّ المالك الواحد للسوقين —
    وكلُّ مرشّحٍ يُكتب حكمُه وسببُه في «قراراتُ صقر» كالسعوديّ."""
    from app.services import saqr_algo as AL
    from app.services import saqr_council as CN
    from app.services import saqr_team as TEAM
    eq = equity(st)
    frac, seats = tier(eq)
    seats, budget = seats_budget(st, eq, frac, seats)
    c = cfg(st)
    if len(st["positions"]) >= seats:
        return None
    need = seats - len(st["positions"]) - len(st.get("orders") or [])
    if need <= 0:
        return None
    bk, recs = book_for(budget)
    held = {p["symbol"] for p in st["positions"]} | {o["symbol"] for o in st.get("orders") or []}
    opps = CN.opportunities("us", wide=True)                      # ‏D977
    # ‏D977: الدفترُ يُراجَع مرّةً في اليوم — فإن قلّت توصياتُه القابلةُ للشراء عن المقاعد الشاغرة جُدِّد في الجلسة (مرّةً في الساعة على الأكثر)
    ready = [it for it in recs if it["symbol"] in opps and it["symbol"] not in held]
    last = st.get("book_refresh")
    if len(ready) < need and (not last or (now - datetime.fromisoformat(last)).total_seconds() >= BOOK_REFRESH_S):
        st["book_refresh"] = _iso()
        try:
            await OP.run(float(int(budget)))
            bk, recs = book_for(budget)
            log(st, "info", f"جُدِّد دفترُ العقود ({len(recs)} توصية) — المقاعدُ الشاغرة {need}")
        except Exception as e:                                    # noqa: BLE001
            logger.warning("صقر: تجديدُ الدفتر تعذّر ({})", type(e).__name__)
    floor = win_floor()
    sig: list[dict] = []

    def no(it: dict, why: str, council: dict | None = None) -> None:
        sig.append({"sym": it["symbol"], "name": it.get("name"), "verdict": "refused", "contract": it.get("contract"), "why": why,
                    **({"council": council} if council else {})})
    cands = []
    for it in recs:
        if it["symbol"] in held or cooling(st, it["symbol"], now) or (it["type"] == "put" and c["sides"] == "calls"):
            continue
        x = opps.get(it["symbol"])
        side = "long" if it["type"] == "call" else "short"
        if not x:
            no(it, "ليس في فرص اليوم بموافقة صقر (كاملةً، أو بتحفّظٍ مع اكتمال الخوارزمية) — لا دخولَ آليّ")
            continue
        if x.get("side") != side:
            no(it, f"فرصةُ اليوم {'صعود' if x.get('side') == 'long' else 'هبوط'} والعقدُ {'شراء' if side == 'long' else 'بيع'} — اتّجاهان مختلفان")
            continue
        # ‏D908 (المالك: «تداولٌ خوارزميّ… نتفوّق في جودة الفرصة»): الدخولُ الآليُّ باتّفاق المؤشّرات الثلاثة على رسم السهم — «اكتمال» أو «قويّة»
        why_a = AL.gate(x.get("algo"))
        if why_a:
            no(it, why_a)
            continue
        cands.append((it, x, side))
    # ‏D1013 (المالك 2026-12-11: «لماذا صقرٌ الأمريكيُّ لا يجعلني أربح… العجزُ والكسلُ والخمول»): قِيس على الخادم — دفترُ ميزانية ‎200$‎ عقدٌ واحد
    # (‏NIO بيعٌ لعام 2027 منذ 23 نوفمبر)، والدخولُ تقاطعُ الدفتر مع فرص اليوم الموافَق عليها، فبقي التقاطعُ فارغاً ولم يدخل صفقةً منذ 4 ديسمبر
    # مع 36 فرصةً في المسح. فإن قصر الدفترُ عن المقاعد اشتُقّت العقودُ من فرص اليوم الموافَق عليها نفسِها: أفضلُ عقدٍ حيٍّ ضمن الميزانية
    # (‏best_for: قواعدُ صقر وتآكلٌ محدود وحكمُ المستشار)، ثمّ البواباتُ نفسُها بعدها — الخوارزميةُ ورسمُ العقد وحكمُ صقر لحظةَ الشراء ونسبةُ النجاح
    if len(cands) < max(3, 3 * need):
        from app.services import option_advisor as AD
        have = {it["symbol"] for it in recs} | held          # ما غطّاه الدفترُ (قُبل أو رُفض بسببه) لا يُعاد من الفرص فيُمحى سببُه
        # ‏D1018: ما اتّفقت عليه خطّةُ ما قبل الافتتاح (الفجوةُ والتدفّقُ والفرصة) باتّجاه الفرصة نفسِه يُقدَّم — ترتيبٌ لا تخفيفٌ للبوابات
        from app.services import presession as PS
        plan_side = PS.sides()
        agree = lambda kv: 1 if plan_side.get(kv[0]) == ("long" if kv[1].get("side") == "long" else "short") else 0   # noqa: E731
        rank = lambda kv: -(agree(kv) * 1e6 + ((kv[1].get("council") or {}).get("score") or 0) * 1000 + (kv[1].get("quality") or 0))   # noqa: E731
        tried = 0
        for sym_, x in sorted(opps.items(), key=rank):
            if tried >= OPP_DEEP or len(cands) >= max(3, 3 * need):
                break
            if sym_ in have or cooling(st, sym_, now):
                continue
            side = "long" if x.get("side") == "long" else "short"
            stub = {"symbol": sym_, "name": x.get("name"), "contract": None}
            if side == "short" and c["sides"] == "calls":
                continue
            why_a = AL.gate(x.get("algo"))
            if why_a:
                no(stub, why_a)
                continue
            tried += 1
            try:
                k, why_k = await best_for(sym_, side == "long", min(budget, st["cash"]), x.get("tr") or {}, await AD._context(sym_))
            except Exception as e:                                # noqa: BLE001
                k, why_k = None, f"تعذّر فحصُ سلسلته ({type(e).__name__})"
            if not k:
                no(stub, why_k or "لا عقدَ يستوفي قواعد صقر ضمن الميزانية")
                continue
            cands.append(({"symbol": sym_, "name": k.get("name") or x.get("name"), "contract": k["contract"], "type": k.get("type") or ("call" if side == "long" else "put"),
                           "strike": k.get("strike"), "expiry": k.get("expiry"), "t": k.get("t"), "target": k.get("target"), "target_label": k.get("target_label"),
                           "opened": now.date().isoformat(), "src": "opps",
                           "card": {"score": k.get("score"), "iv": k.get("iv"), "delta": k.get("delta"), "reasons": list(k.get("pros") or [])[:3]}}, x, side))
            have.add(sym_)
    pos = None
    ctx = None
    bought, first = 0, None                                     # ‏D977: الأوّلُ شراءً أعلاها درجةً — هو ما تُبلِغ به الدورة
    cap = day_cap(st) - (st["day"].get("new") or 0)
    for it, x, side in cands[:max(3, 3 * need)]:
        if bought >= need or bought >= cap or st["cash"] <= 0:
            break
        budget = min(budget, st["cash"])
        q = await contract_quote(it["contract"])
        if not q or not q["live"] or not q["ask"]:
            no(it, "لا عرضَ حيٌّ للعقد الآن")
            continue
        qty = size(budget, q["ask"])
        if qty < 1:
            no(it, f"ميزانيةُ الصفقة {budget:,.0f}$ لا تتّسع لعقدٍ بـ{q['ask']:.2f}")
            continue
        card = it.get("card") or {}
        kk = {"contract": it["contract"], "type": it["type"], "strike": it["strike"], "iv": card.get("iv"), "ask": q["ask"], "dte": q["dte"]}
        od = TEAM.odds(kk, q.get("price"), c["opt_stop"] / 100)
        p30 = od["p30"] if od else None
        if floor and (p30 is None or p30 < floor):
            no(it, f"نسبةُ نجاحه {'غيرُ متوفّرة' if p30 is None else f'{p30:.0f}٪'} دون حدّك {floor:.0f}٪")
            continue
        # ‏D908 (المالك: «ويعتمد على… شارت العقود أيضاً»): المؤشّرات على سعر العقد نفسِه — لا يُشترى عقدٌ قفزت علاوتُه إلى تشبّعٍ ينقلب
        kv = await AL.contract_chart(it["contract"], momentum=x.get("setup") in AL.MOMENTUM)
        if kv["v"] == "oppose":
            no(it, kv["say"])
            continue
        if ctx is None:
            ctx = await CN.context("us")
        cand = {"symbol": it["symbol"], "name": it.get("name") or x.get("name"), "side": side, "price": q.get("price") or x.get("close"),
                "tr": x.get("tr"), "cr_side": x, "cr_any": x, "liq": x.get("liq"), "stt": None, "stxt": None, "sector": x.get("sector"),
                "rs3": None, "earn_days": CN.earn_days(it["symbol"])}
        r = (await CN.confirm("us", [cand], ctx)).get(it["symbol"]) or {}
        bd, lk = r.get("bd") or {}, r.get("lk")
        board = CN.compact(bd) if bd else None
        if r.get("why") or not bd:
            no(it, r.get("why") or "حكمُ صقر غيرُ متوفّر الآن", board)
            continue
        k = {**{y: it.get(y) for y in ("contract", "symbol", "name", "type", "strike", "expiry", "t", "target", "target_label")},
             "delta": card.get("delta"), "iv": card.get("iv"), "ask": q["ask"], "bid": q["bid"], "price": q["price"], "dte": q["dte"],
             "stop": round(q["ask"] * (1 - c["opt_stop"] / 100), 4), "take_x": c["take_x"], "tech": CS.tech_note(x, True)}
        why = [(f"من فرص اليوم مباشرةً (‏D1013): أفضلُ عقدٍ حيٍّ ضمن ميزانية {budget:,.0f}$ — درجتُه {card.get('score') or 0:.0f} من 100." if it.get("src") == "opps"
                else f"من «عقود الخيارات» (دفترُ {bk}$ · توصيةٌ منذ {it.get('opened')}): درجةُ {card.get('score', 0):.0f} من 100."),
               AL.line(x.get("algo")), f"{kv['name']}: {kv['say']}.",
               f"حكمُ صقر لحظةَ الشراء: {bd['verdict']} ({bd['score']}/100) · {bd['oks']} شاهدٌ يؤيّد · {bd['warns']} تحفّظ.",
               *CN.lines(bd),
               f"قراءةُ صقر الأخيرة ({lk['decision']} · ثقة {lk['confidence']}): {lk['link']}" + (f" التعارض: {lk['conflict']}" if lk.get("conflict") else ""),
               (f"نسبةُ النجاح {p30:.0f}٪: يبلغ +{TEAM.TP * 100:.0f}٪ قبل وقفه −{c['opt_stop']:g}٪" + (f" — وحدُّك {floor:.0f}٪" if floor else "")
                + " (تقديرٌ من تذبذب السوق لا وعد).") if p30 is not None else "نسبةُ النجاح غيرُ متوفّرة لهذا العقد."] \
            + list(card.get("reasons") or [])[:3]
        pos = buy(st, k, qty, why)
        from app.services import saqr_learn as SL                  # ‏D949: حكمُ كلِّ شاهدٍ يومَ الدخول — مادّةُ تعلّمه
        SL.stamp(pos, bd)
        st["day"]["new"] = (st["day"].get("new") or 0) + 1
        sig.append({"sym": it["symbol"], "name": it.get("name"), "verdict": "chosen", "contract": it["contract"], "council": board,
                    "algo": x.get("algo"),
                    "why": f"الخوارزمية «{(x.get('algo') or {}).get('grade_ar', '')}» · صقر يوافق ({bd['score']}/100) وقراءتُه «{lk['decision']}»"
                           + (f" · نسبةُ النجاح {p30:.0f}٪" if p30 is not None else "")})
        log(st, "buy", f"شراءٌ آليٌّ {'من فرص اليوم' if it.get('src') == 'opps' else 'من «عقود الخيارات»'}: {qty} × {_title(pos)} بسعر {pos['entry_px']:.2f} (الكلفة مع العمولة {pos['cost']:,.2f}$) — "
                       f"الوقف {pos['stop']:.2f} والجني ×{pos['take_x']:g}.", pos["symbol"])
        first = first or pos
        bought += 1                                               # ‏D977: لا يكتفي بواحدة — يملأ المقاعدَ الشاغرةَ كلَّها في الدورة نفسِها
        held.add(it["symbol"])
    order = {"chosen": 0, "accepted": 1, "refused": 2}
    st["signals"] = [{"at": _iso(), **y} for y in sorted(sig, key=lambda y: order[y["verdict"]])][:60]
    st["hunt_meta"] = {"at": _iso(), "book": bk, "recs": len(recs), "opps": len(opps), "from_opps": sum(1 for y in cands if y[0].get("src") == "opps"), "floor": floor, "budget": round(budget, 2),
                       "seats": seats, "need": need, "bought": bought}
    return first


# ══ أوامرُ المالك (‏D771): شراءٌ بسعره، وأمرا البيع — جنيُ الربح ووقفُ الخسارة — وأوامرٌ معلّقةٌ حتى تُنفَّذ أو تُلغى ══

async def contract_quote(contract: str) -> dict | None:
    """عرضُ عقدٍ بعينه وطلبُه (حيّان، أو من آخر جلسة إن أُغلق السوق) وسعرُ سهمه وأجلُه — من سلسلته."""
    from app.services.options_chain import chain, parse_option
    o = parse_option(contract)
    if not o:
        return None
    base = await chain(o["root"])
    e = next((x for x in (base or {}).get("expirations") or [] if x["date"] == o["expiry"]), None)
    ch = await chain(o["root"], e["t"]) if e else None
    row = next((r for r in (ch or {}).get("calls" if o["type"] == "call" else "puts", []) if r.get("contract") == contract), None)
    if not row:
        return None
    ask, bid = row.get("ask") or None, row.get("bid") or None
    return {"o": o, "t": e["t"], "dte": e["dte"], "ask": ask or row.get("sask"), "bid": bid or row.get("sbid"), "live": bool(ask),
            "price": (ch or {}).get("price"), "name": (base or {}).get("name")}


def _exits(o: dict, px: float) -> tuple[float, float | None, str, str]:
    """(الوقف، مضاعفُ الجني، وصفُ الجني، وصفُ الوقف) من أوامر المالك المرفقة — بالسعر (‏D777) أو بالنسبة (‏D771)، والمطارِدُ من سعر التنفيذ."""
    if o.get("trail_pct"):
        stop = round(px * (1 - o["trail_pct"] / 100), 4)
        sl = f"وقفٌ مطارِد −{o['trail_pct']:g}٪ من القمّة (يبدأ {stop:.2f})"
    elif o.get("sl_px"):
        stop, sl = float(o["sl_px"]), f"وقفٌ عند {o['sl_px']:.2f}"
    elif o.get("sl_pct"):
        stop = round(px * (1 - o["sl_pct"] / 100), 4)
        sl = f"وقفٌ عند {stop:.2f} (−{o['sl_pct']:g}٪)"
    else:
        stop, sl = 0.0, "بلا وقف"
    if o.get("tp_px"):
        take, tp = round(o["tp_px"] / px, 4), f"جنيٌ عند {o['tp_px']:.2f}"
    elif o.get("tp_pct"):
        take, tp = round(1 + o["tp_pct"] / 100, 4), f"جنيٌ عند {px * (1 + o['tp_pct'] / 100):.2f} (+{o['tp_pct']:g}٪)"
    else:
        take, tp = None, "بلا أمر جني"
    return stop, take, tp, sl


def _fill(st: dict, o: dict, ask: float, q: dict) -> dict:
    stop, take, tp, sl = _exits(o, ask)
    k = {"contract": o["contract"], "symbol": o["symbol"], "name": o.get("name"), "type": o["type"], "strike": o["strike"], "expiry": o["expiry"],
         "t": o.get("t"), "ask": ask, "bid": q.get("bid"), "price": q.get("price"), "target": None, "stop": stop, "take_x": take}
    how = OTYPES.get(o.get("otype") or ("lmt" if o.get("limit") is not None else "mkt"), "")
    p = buy(st, k, o["qty"], [f"أمرُ المالك ({how}): شراءٌ بسعر {ask:.2f} — {tp} · {sl} · وخروجٌ قبل الانتهاء بـ{EXIT_DTE} يوماً."], src="manual", px=ask)
    p.update(auto=True, managed=True, owner=True, tp_pct=o.get("tp_pct"), sl_pct=o.get("sl_pct"), tp_px=o.get("tp_px"), sl_px=o.get("sl_px"),
             trail_pct=o.get("trail_pct"))
    log(st, "buy", f"نُفّذ أمرُ المالك: {o['qty']} × {_title(p)} بسعر {ask:.2f} (الكلفة {p['cost']:,.2f}$) — {tp} · {sl}.", p["symbol"])
    return p


# ══ ‏D777 — أمرٌ كتذكرة «إنتراكتف بروكرز» بالعربية (المالك 2026-11-20): «محاكاةُ المحفظة مثل إنتراكتف بروكرز — سعرُ الشراء بأمرٍ محدّد، وسعرُ
#    البيع بأمرٍ محدّد، والوقفُ المطارِد… بالعربي عشان نتعلّم عليها». أنواعُ الشراء الأربعة، ومدّةُ الأمر، والأوامرُ المرفقة (جنيٌ · وقفٌ · مطارِدٌ · براكت).
OTYPES = {"mkt": "سوق", "lmt": "محدَّد", "stp": "إيقاف", "stp_lmt": "إيقافٌ محدَّد"}
TIFS = {"day": "اليوم", "gtc": "حتى الإلغاء"}


def _px(v) -> float | None:
    return round(float(v), 2) if v not in (None, "", 0, "0") else None


def ticket(t: dict, ask: float | None = None) -> dict:
    """تذكرةُ الشراء بعد التحقّق: ‏{qty, otype, limit, stop, tif, tp_px, sl_px, trail_pct, tp_pct, sl_pct} — وكلُّ خطأٍ برسالةٍ عربيةٍ تشرحه."""
    qty, limit, tp_pct, sl_pct = _check_order(t.get("qty"), t.get("limit"), t.get("tp_pct"), t.get("sl_pct"))
    ot = t.get("otype") or ("lmt" if limit else "mkt")
    if ot not in OTYPES:
        raise ValueError("نوعُ الأمر غيرُ معروف — سوق · محدَّد · إيقاف · إيقافٌ محدَّد.")
    stop = _px(t.get("stop"))
    if ot in ("lmt", "stp_lmt") and not limit:
        raise ValueError(f"أمرُ «{OTYPES[ot]}» يحتاج سعرَ الحدّ: أعلى ما تدفعه.")
    if ot in ("stp", "stp_lmt") and not stop:
        raise ValueError(f"أمرُ «{OTYPES[ot]}» يحتاج سعرَ التفعيل: متى بلغه العرضُ صار الأمرُ نافذاً.")
    if (limit and limit <= 0) or (stop and stop <= 0):
        raise ValueError("الأسعارُ أكبرُ من صفر.")
    if ot == "stp_lmt" and limit < stop:
        raise ValueError(f"في «إيقافٌ محدَّد» سعرُ الحدّ ({limit:.2f}) لا يقلّ عن سعر التفعيل ({stop:.2f}) — وإلا لا يُنفَّذ أبداً.")
    limit = limit if ot in ("lmt", "stp_lmt") else None
    stop = stop if ot in ("stp", "stp_lmt") else None
    tif = t.get("tif") or "gtc"
    if tif not in TIFS:
        raise ValueError("مدّةُ الأمر: اليوم أو حتى الإلغاء.")
    tp_px, sl_px = _px(t.get("tp_px")), _px(t.get("sl_px"))
    trail = float(t.get("trail_pct")) if t.get("trail_pct") not in (None, "", 0, "0") else None
    if trail is not None and not (5 <= trail <= 90):
        raise ValueError("نسبةُ الوقف المطارِد بين 5٪ و90٪.")
    if trail and (sl_px or sl_pct):
        raise ValueError("اختر وقفاً واحداً: ثابتاً بسعره أو مطارِداً بنسبته.")
    ref = limit or stop or ask
    if ref and tp_px and tp_px <= ref:
        raise ValueError(f"سعرُ جني الربح ({tp_px:.2f}) يجب أن يعلو سعرَ الشراء ({ref:.2f}).")
    if ref and sl_px and sl_px >= ref:
        raise ValueError(f"سعرُ الوقف ({sl_px:.2f}) يجب أن يكون دون سعر الشراء ({ref:.2f}).")
    return {"qty": qty, "otype": ot, "limit": limit, "stop": stop, "tif": tif, "tp_px": tp_px, "sl_px": sl_px, "trail_pct": trail,
            "tp_pct": None if tp_px else tp_pct, "sl_pct": None if (sl_px or trail) else sl_pct}


def trigger(o: dict, ask: float) -> tuple[bool, str]:
    """أيُنفَّذ الأمرُ عند هذا العرض؟ (نعم/لا، وسببُ الانتظار) — والإيقافُ يُفعَّل مرّةً متى بلغ العرضُ سعرَه ثمّ يبقى مُفعَّلاً."""
    ot = o.get("otype") or ("lmt" if o.get("limit") is not None else "mkt")
    if ot in ("stp", "stp_lmt") and not o.get("triggered"):
        if ask < o["stop"]:
            return False, f"العرضُ {ask:.2f} دون سعر التفعيل {o['stop']:.2f} — ينتظر"
        o["triggered"] = _iso()
    if ot in ("lmt", "stp_lmt") and ask > o["limit"]:
        return False, f"العرضُ الآن {ask:.2f} فوق سعرك {o['limit']:.2f}" + (" (فُعِّل)" if o.get("triggered") else "")
    return True, ""


def _desc(o: dict) -> str:
    ot = o.get("otype") or ("lmt" if o.get("limit") is not None else "mkt")
    body = {"mkt": "بالسوق", "lmt": f"محدَّدٌ عند {o.get('limit') or 0:.2f} أو أقلّ", "stp": f"إيقافٌ: يشتري بالسوق متى بلغ العرضُ {o.get('stop') or 0:.2f}",
            "stp_lmt": f"إيقافٌ محدَّد: متى بلغ العرضُ {o.get('stop') or 0:.2f} يصير محدَّداً عند {o.get('limit') or 0:.2f}"}[ot]
    att = []
    if o.get("tp_px") or o.get("tp_pct"):
        att.append(f"جنيٌ {o['tp_px']:.2f}" if o.get("tp_px") else f"جنيٌ +{o['tp_pct']:g}٪")
    if o.get("trail_pct"):
        att.append(f"وقفٌ مطارِد −{o['trail_pct']:g}٪")
    elif o.get("sl_px") or o.get("sl_pct"):
        att.append(f"وقفٌ {o['sl_px']:.2f}" if o.get("sl_px") else f"وقفٌ −{o['sl_pct']:g}٪")
    return body + f" · {TIFS.get(o.get('tif') or 'gtc')}" + (" — " + " · ".join(att) if att else "")


def _check_order(qty, limit, tp_pct, sl_pct) -> tuple[int, float | None, float | None, float | None]:
    qty = int(qty or 0)
    if qty < 1:
        raise ValueError("الكمّيةُ عقدٌ واحدٌ فأكثر.")
    limit = round(float(limit), 2) if limit not in (None, "", 0) else None
    tp_pct = float(tp_pct) if tp_pct not in (None, "", 0) else None
    sl_pct = float(sl_pct) if sl_pct not in (None, "", 0) else None
    if limit is not None and limit <= 0:
        raise ValueError("سعرُ الشراء غيرُ صالح.")
    if tp_pct is not None and not (5 <= tp_pct <= 500):
        raise ValueError("جنيُ الربح بين 5٪ و500٪.")
    if sl_pct is not None and not (5 <= sl_pct <= 95):
        raise ValueError("وقفُ الخسارة بين 5٪ و95٪.")
    return qty, limit, tp_pct, sl_pct


async def place_order(contract: str, qty, limit=None, tp_pct=None, sl_pct=None, market: str = "us", **more) -> dict:
    """أمرُ شراءٍ من المالك (تذكرةُ ‏D777): سوق · محدَّد · إيقاف · إيقافٌ محدَّد، بمدّة اليوم أو حتى الإلغاء، ومعه أوامرُ البيع المرفقة (جنيٌ بسعره ·
    وقفٌ بسعره · وقفٌ مطارِدٌ بنسبته · أو براكت يجمع الجنيَ والوقف). والسوقُ مفتوحٌ والعرضُ يستوفي الأمر ⇐ يُنفَّذ الآن بالعرض؛ وإلا يُعلَّق."""
    from app.services.live_quote import sessions
    from app.services.market_session import NY
    from app.services.saqr_list import for_session
    market = _mk(market)
    if not is_us(market):
        raise ValueError("الأوامرُ لعقود السوق الأمريكيّ.")
    _paper_only(load(market))
    sym = str(contract or "").strip().upper()
    q = await contract_quote(sym)
    if not q:
        raise ValueError("العقدُ غيرُ موجودٍ في السلسلة الآن.")
    t = ticket({"qty": qty, "limit": limit, "tp_pct": tp_pct, "sl_pct": sl_pct, **more}, q.get("ask"))
    us = (await sessions()).get("us") or {}
    open_now = us.get("state") == "open"
    async with _LOCK:
        st = load(market)
        o = {"id": _pid(sym), "contract": sym, "symbol": q["o"]["root"], "name": q.get("name"), "type": q["o"]["type"], "strike": q["o"]["strike"],
             "expiry": q["o"]["expiry"], "t": q["t"], **t, "created": _iso(),
             "for": for_session(us.get("state"), _now().astimezone(NY).date())[0]}     # يومُ أمر «اليوم»: الجلسةُ الجارية أو القادمة
        qty = t["qty"]
        ask = q["ask"] if q["live"] else None
        go, why = trigger(o, ask) if (open_now and ask) else (False, "")
        if go:
            if ask * 100 * qty + FEE * qty > st["cash"] + 1e-9:
                raise ValueError(f"الكلفةُ {ask * 100 * qty + FEE * qty:,.2f}$ والنقدُ الحرّ {st['cash']:,.2f}$ — اضبط قيمةَ المحفظة أو قلّل العقود.")
            _fill(st, o, ask, q)
        else:
            ref = t["limit"] or t["stop"] or q["ask"] or 0
            if ref and ref * 100 * qty + FEE * qty > st["cash"] + 1e-9:
                raise ValueError(f"الكلفةُ نحو {ref * 100 * qty + FEE * qty:,.2f}$ والنقدُ الحرّ {st['cash']:,.2f}$ — اضبط قيمةَ المحفظة أو قلّل العقود.")
            if why:
                o["note"] = why
            st.setdefault("orders", []).append(o)
            log(st, "manual", f"أمرُ شراءٍ معلّق: {qty} × {_title(o)} — {_desc(o)}.", o["symbol"])
        _point(st)
        save(st)
        return o


async def cancel_order(oid: str, market: str = "us") -> None:
    async with _LOCK:
        st = load(_mk(market))
        o = next((x for x in st.get("orders") or [] if x["id"] == oid), None)
        if not o:
            raise ValueError("لا أمرَ بهذا المعرّف.")
        st["orders"] = [x for x in st["orders"] if x["id"] != oid]
        log(st, "manual", f"ألغى المالك أمرَ الشراء {_title(o)}.", o["symbol"])
        save(st)


async def set_orders(pid: str, tp_pct=None, sl_pct=None, market: str = "us", tp_px=None, sl_px=None, trail_pct=None) -> dict:
    """أوامرُ البيع لمركزٍ قائم (لصقر أو للمالك) — كتذكرة إنتراكتف بروكرز (‏D777): بيعٌ محدَّدٌ عند سعرٍ (جنيُ الربح)، ووقفٌ عند سعرٍ أو بنسبة،
    أو وقفٌ مطارِدٌ يتبع القمّة — وفارغٌ = بلا أمر. ومن يومها يُدار بأوامر المالك."""
    _, _, tp_pct, sl_pct = _check_order(1, None, tp_pct, sl_pct)
    tp_px, sl_px = _px(tp_px), _px(sl_px)
    trail = float(trail_pct) if trail_pct not in (None, "", 0, "0") else None
    if trail is not None and not (5 <= trail <= 90):
        raise ValueError("نسبةُ الوقف المطارِد بين 5٪ و90٪.")
    if trail and (sl_px or sl_pct):
        raise ValueError("اختر وقفاً واحداً: ثابتاً بسعره أو مطارِداً بنسبته.")
    async with _LOCK:
        st = load(_mk(market))
        p = next((x for x in st["positions"] if x["id"] == pid), None)
        if not p:
            raise ValueError("لا مركزَ بهذا المعرّف.")
        _own_way(p)
        e = p["entry_px"]
        if p.get("day"):                                          # ‏D1267: أوامرُ المالك على صفقة المضاربة تصل الحسابَ التجريبيَّ وتقوم فيه
            from app.services import saqr_day as DY
            if p.get("selling"):
                raise ValueError("بيع هذه الصفقة قيد التنفيذ.")
            said = await DY.ask_orders(p, tp_px or (e * (1 + tp_pct / 100) if tp_pct else None), sl_px or (e * (1 - sl_pct / 100) if sl_pct else None), trail)
            log(st, "manual", f"أوامر المالك على {_title(p)}: {said}.", p["symbol"])
            save(st)
            return p
        if tp_px and tp_px <= e:
            raise ValueError(f"سعرُ البيع المحدَّد ({tp_px:.2f}) يجب أن يعلو سعرَ الشراء ({e:.2f}) — وللبيع الآن «أغلق بسعر السوق».")
        if sl_px and sl_px >= (p.get("bid") or e) and sl_px >= e:
            raise ValueError(f"سعرُ الوقف ({sl_px:.2f}) يجب أن يكون دون السعر الآن.")
        stop, take, tp, sl = _exits({"tp_px": tp_px, "tp_pct": tp_pct, "sl_px": sl_px, "sl_pct": sl_pct, "trail_pct": trail}, e)
        if trail:                                                  # المطارِدُ يبدأ من أعلى ما بلغه المركز لا من سعر الشراء
            stop = round(max(float(p.get("peak") or e), e) * (1 - trail / 100), 4)
            sl = f"وقفٌ مطارِد −{trail:g}٪ من القمّة (الآن {stop:.2f})"
        p.update(owner=True, auto=True, managed=True, tp_pct=None if tp_px else tp_pct, sl_pct=None if (sl_px or trail) else sl_pct, tp_px=tp_px,
                 sl_px=sl_px, trail_pct=trail, take_x=take, stop=stop)
        p["stop0"] = p["stop"]
        log(st, "manual", f"المالك ضبط أوامرَ {_title(p)}: {tp} · {sl}.", p["symbol"])
        save(st)
        return p


async def _fill_orders(st: dict) -> int:
    """في الجلسة: كلُّ أمرٍ معلّقٍ بلغ العرضُ الحيُّ سعرَه يُنفَّذ بالعرض — والنقدُ الذي لا يكفي يُبقيه منتظراً بسببه."""
    from app.services.market_session import NY
    n = 0
    today = _now().astimezone(NY).date().isoformat()
    for o in list(st.get("orders") or []):
        if o.get("tif") == "day" and o.get("for") and o["for"] < today:      # ‏D777: أمرُ «اليوم» ينتهي بانتهاء جلسته
            st["orders"] = [x for x in st["orders"] if x["id"] != o["id"]]
            log(st, "manual", f"انتهت مدّةُ أمر الشراء {_title(o)} (اليوم) دون تنفيذ — أُلغي.", o["symbol"])
            continue
        q = await contract_quote(o["contract"])
        if not q or not q["live"] or not q["ask"]:
            continue
        ask = q["ask"]
        go, why = trigger(o, ask)
        if not go:
            o["note"] = why
            continue
        if ask * 100 * o["qty"] + FEE * o["qty"] > st["cash"] + 1e-9:
            o["note"] = f"النقدُ الحرّ {st['cash']:,.2f}$ لا يكفي — ينتظر"
            continue
        _fill(st, o, ask, q)
        st["orders"] = [x for x in st["orders"] if x["id"] != o["id"]]
        n += 1
    return n


async def _dip_step(st: dict, now: datetime, g: list[str]) -> None:
    """‏D1098: مسارُ الارتداد في كلّ دورة (يكتب ما ينتظره، ويقرّر مرّةً قبل الإغلاق) — وقاعدتُه المقيسةُ تشمل أيّامَ الأحداث وأيّامَ الخسارة وآخرَ الجلسة،
    فلا يمنع شراءَه إلا إيقافُ المالك. ولا يكسر الدورةَ خطأٌ فيه."""
    from app.services import saqr_rebound as RB
    try:
        await asyncio.wait_for(RB.step(st, now, us_clock(now), [x for x in g if x.startswith(RB.HARD_GATES)]), 90)
    except Exception as e:                                        # noqa: BLE001
        st.setdefault("dip_meta", {})["err"] = f"تعذّرت خطوةُ المسار ({type(e).__name__})"
        logger.warning("صقر/الارتداد: {}", type(e).__name__)


def _in_auction(st: dict, pid: str | None = None) -> bool:
    from app.services import saqr_range as RG
    from app.services.saqr_rebound import in_auction
    return in_auction(st, _now(), pid) or (pid is None and RG.in_order(st, _now()))


def _own_way(p: dict) -> None:
    """‏D1105: النطاقُ لا يُباع قبل حسمه — أكبرُ خسارته معروفةٌ يومَ شرائه، وأمرُ بيعٍ عليه لا يقرؤه أحد."""
    if p.get("rng"):
        raise ValueError("يُحسم النطاق وحده بإغلاق جلسته، ولا يُباع قبلها.")


async def _rng(what, *a) -> None:
    """‏D1105: خطوةٌ من «النطاق اليوميّ» لا تكسر الدورةَ ولا دقيقةَ المزاد."""
    try:
        await asyncio.wait_for(what(*a), 100)
    except Exception as e:                                        # noqa: BLE001
        a[0].setdefault("rng_meta", {})["err"] = f"تعذّرت خطوةُ النطاق ({type(e).__name__})"
        logger.warning("صقر/النطاق اليوميّ: {}", type(e).__name__)


IN_AUCTION = "له أمرٌ في مزاد الإغلاق — يُعرف ما نُفّذ منه بعد الإغلاق بدقائق، ثمّ أعد المحاولة."


async def _funded(st: dict, now: datetime) -> None:
    """‏D1101: ما أودعه المالكُ في الحساب الأساسيّ أو سحبه، وإشعارُه متى انتظرت البوّابةُ موافقتَه — قبل القرار، ولا يكسر الدورة."""
    from app.services import broker_mirror as BM
    for step in (BM.funded, BM.waiting):
        try:
            await asyncio.wait_for(step(st, now), 35)
        except Exception as e:                                    # noqa: BLE001
            logger.warning("صقر/الحسابُ الأساسيّ ({}): {}", step.__name__, type(e).__name__)


async def auction(market: str = "us") -> dict | None:
    """‏D1098: دقائقُ مزاد الإغلاق (كلَّ دقيقةٍ حول الإغلاق): قرارُ مسار الارتداد في وقته — ويُعاد حتى يصل السعرُ ويُؤكَّد الأمر — ثمّ تسجيلُ ما نُفّذ بعد الإغلاق بدقيقة."""
    from app.services import saqr_range as RG
    from app.services import saqr_rebound as RB
    now, st = _now(), load(market)
    if not RB.due(st, now, us_clock(now)) and not RG.due(st, now, us_clock(now)):
        return None
    async with _LOCK:
        now, st = _now(), load(market)
        clock = us_clock(now)
        dip, rng = RB.due(st, now, clock), RG.due(st, now, clock)
        if not dip and not rng:                                   # سبقته الدورةُ وهي تحمل القفل
            return None
        if dip:
            await RB.settle(st, now)
            if clock and now < clock[1]:
                await _funded(st, now)
                await _dip_step(st, now, gates(st, now, clock, []))
        if rng:                                                   # ‏D1105 · ‏D1117: ونطاقُ الغد في آخر دقائق الجلسة — بعد قرار المزاد
            await _rng(RG.step, st, now, clock)
        _point(st)
        save(st)
        return st.get("dip_meta")


async def after_close(market: str = "us") -> dict | None:
    """‏D1104: بعد الإغلاق بدقائق (ومرّةً بعد الإقلاع) تُحسب مستوياتُ الجلسة القادمة لتُعرض — وحدَها: لا تمسّ أمراً ولا مركزاً ولا نقداً."""
    from app.services import saqr_range as RG
    from app.services import saqr_rebound as RB
    now, st = _now(), load(market)
    got = {k: await M.levels(now) for k, M in (("dip_meta", RB), ("rng_meta", RG)) if M.levels_due(st, now)}   # الشبكةُ خارج القفل — فلا تؤخّر قراءةُ عرضٍ أمراً
    got = {k: v for k, v in got.items() if v}
    if not got:
        return None
    async with _LOCK:
        st = load(market)
        for k, v in got.items():
            st[k] = {**(st.get(k) or {}), "next": v}
        save(st)
    return got


async def lab_day() -> list[str]:
    """‏D1125: الجلسةُ المنقضيةُ تُضاف إلى محفظة التجارب بعد إغلاقها — والشبكةُ خارج القفل، فلا يؤخّر أمراً."""
    from app.services import saqr_replay as RP
    seen = load("lab").get("replay") or {}
    past = await RP.due(load("lab"), _now())
    if not past:
        return []
    async with _LOCK:
        st = load("lab")
        if (st.get("replay") or {}) != seen:                      # بدأت محفظةٌ جديدةٌ في أثنائها
            return []
        run = RP.add(st, past)
        if run:
            save(st)
        return run


LAB_CYCLE_S, LAB_MINUTE_S = 180, 40


async def beside(step: str) -> None:
    """‏D1107 · ‏D1133: محفظةُ صقر (متى انفصلت عن الحساب الأساسيّ) ثمّ محفظةُ التجارب، بعد الحساب في العمل المجدول نفسِه — كلٌّ في محاولتها."""
    for m, has in (("own", has_own()), ("lab", has_lab())):
        if has:
            await _beside(step, m)


async def _beside(step: str, market: str) -> None:
    """‏D1107: متى وُجد دفترُها وحده، وخطؤها يُكتب ولا يُرفع. والقفلُ واحد، فلا تحمله ولصقر قرارٌ
    أو أمرٌ لم يكتمل: دورتُها بمهلةٍ تنتهي قبل دقائق المزاد، ودقيقتُها بعد أن يفرغ الحسابُ من دقيقته — المالُ الحقيقيُّ أوّلاً."""
    from app.services import saqr_range as RG
    from app.services import saqr_rebound as RB
    now = _now()
    clock = us_clock(now)
    if step == "cycle" and clock and clock[1] - timedelta(minutes=RB.DIP_FROM, seconds=LAB_CYCLE_S) < now < clock[1]:
        return
    if step == "auction" and (RB.waits(us := load("us"), now, clock) or RG.waits(us, now, clock)):
        return
    past = market == "lab" and bool(load(market).get("replay"))   # ‏D1125: على الماضي وحده — لا دورةَ لها ولا مزاد
    if past and step != "after_close":
        return
    try:
        if past:
            await asyncio.wait_for(lab_day(), LAB_CYCLE_S)
    except Exception as e:                                        # noqa: BLE001
        logger.warning("صقر/جلسةُ محفظة التجارب: {} {}", type(e).__name__, str(e)[:120])
    try:
        await asyncio.wait_for({"cycle": cycle, "auction": auction, "after_close": after_close}[step](market=market), LAB_CYCLE_S if step == "cycle" else LAB_MINUTE_S)
    except Exception as e:                                        # noqa: BLE001
        logger.warning("صقر/{} ({}): {}", "محفظةُ صقر" if market == "own" else "محفظةُ التجارب", step, type(e).__name__)


async def cycle(force: bool = False, market: str = "us") -> dict:
    """دورةُ صقر: في الجلسة الرسمية وحدها — مراجعةُ المراكز كلَّ دورة، والبحثُ عن جديدٍ كلَّ عشرين دقيقة (أو بأمر المالك)."""
    from app.services.econ_calendar import raw_week, shape
    from app.services.live_quote import sessions
    if market == "lab" and load(market).get("replay"):            # ‏D1125
        return {"ran": False, "why": PAST_ONLY}
    async with _LOCK:
        _JOB.update(on=True, msg="يبدأ", at=_iso())
        try:
            st = load(market)
            now = _now()
            ses = (await sessions()).get("us") or {}
            st["session"] = {k: ses.get(k) for k in ("state", "label", "detail", "next", "holiday")}
            st["last_check"] = _iso()
            if ses.get("state") != "open":
                save(st)
                return {"ran": False, "why": f"السوقُ الأمريكيّ {ses.get('label') or 'مغلق'} — صقرٌ يعمل في الجلسة الرسمية وحدها."}
            _roll_day(st, now)
            from app.services import saqr_range as RG
            from app.services import saqr_rebound as RB
            await RB.settle(st, now)                              # ‏D1098: أمرُ مزاد أمس إن لم يُسجَّل بعد إغلاقه (انقطعت البوّابةُ أو أُعيد الخادم)
            if RG.due(st, now, None):                             # ‏D1105: ونطاقٌ لم يُسجَّل أو لم يُحسم ليلتَه
                await _rng(RG.step, st, now, None)
            _JOB["msg"] = "مراجعةُ المراكز"
            exits = await _review(st, now, None)
            day_lock(st)
            _JOB["msg"] = "أوامرُ المالك"
            filled = await _fill_orders(st)
            # ‏D779: لا فحصَ لـ«قائمة صقر» في الخلفية — أُزيلت شاشتُها (‏D778) والتداولُ الآليُّ يشتري من «عقود الخيارات»؛ فلا حِملَ بلا قارئ
            try:
                events = shape(await raw_week(), impacts=("High",))
                st["health"]["events"] = True
            except Exception:                                     # noqa: BLE001
                events, st["health"]["events"] = [], False
            g = gates(st, now, us_clock(now), events)
            st["gates"] = g
            pos = None
            due = force or not st.get("last_scan") or (now - datetime.fromisoformat(st["last_scan"])).total_seconds() >= profile(st)["scan"] - 30
            await _funded(st, now)
            await _dip_step(st, now, g)
            await _rng(RG.look, st, now)
            # ‏D1077: مسارُ الفجوة في كلّ دورةٍ بين 9:35 و10:00 — والمقيسُ دخولٌ عند الافتتاح، فلا تنتظره بوّابةُ أوّل الجلسة وحدها
            g_gap = [x for x in g if not x.startswith("أوّلُ ")]
            gpos = (await _gap_hunt(st, now)) if not g_gap and cfg(st).get("gap") else None
            flow = market == "lab" and cfg(st).get("fwd")         # ‏D1232: وفي محفظة صقر صار المضاربةَ اليومية (‏saqr_day) بوظيفتها كلَّ دقيقة
            if not g and due and (cfg(st).get("trend") or flow or cfg(st).get("vol")):   # ‏D1030 · ‏D1032: المساراتُ معاً مكانَ الصيد المعتاد
                st["last_scan"] = _iso()
                if cfg(st).get("trend"):                       # ‏D1025: قاعدةُ الاتّجاه
                    pos = await _trend_hunt(st, now)
                if flow:                                       # ‏D1024 · ‏D1030: التدفّقُ غيرُ الاعتياديّ
                    pos = (await _fwd_hunt(st, now)) or pos
                if cfg(st).get("vol"):                         # ‏D1032: زخمُ الحجم (آخرَ نصف ساعةٍ من الجلسة)
                    pos = (await _vol_hunt(st, now)) or pos
            elif not g and due and cfg(st).get("auto"):
                st["last_scan"] = _iso()
                pos = await _hunt(st, now)
            # ‏D1071 · ‏D1072: الإرسالُ إلى IBKR ومطابقةُ تنفيذاته — لا يكسر الدورةَ ولا يؤخّرها أكثرَ من دقيقة
            try:
                from app.services import broker_mirror as BM
                await asyncio.wait_for(BM.sync(st, now), 60)
            except Exception as e:                                # noqa: BLE001
                BMm = st.setdefault("bk_meta", {})
                BMm.update(last_err=f"تعذّرت مطابقةُ IBKR ({type(e).__name__})", last_at=_iso())
            pos = pos or gpos
            st["last_cycle"] = _iso()
            st["cycles"] = (st.get("cycles") or 0) + 1
            _point(st)
            save(st)
            return {"ran": True, "exits": len(exits), "filled": filled, "bought": pos["contract"] if pos else None, "gates": g, "equity": equity(st)}
        except Exception as e:                                    # noqa: BLE001
            logger.warning("صقر: {}", type(e).__name__)
            return {"ran": False, "why": f"تعذّرت الدورة ({type(e).__name__})"}
        finally:
            _JOB.update(on=False, msg="")


# ══ أوامرُ المالك — تعديلاتُه تتقدّم على الحساب الآليّ ══

async def _stock_quote(market: str, sym: str) -> tuple[float | None, float | None, str | None]:
    """(العرض، الطلب، الاسم) لسهمٍ — السعوديُّ من لقطة «تداول» الحيّة، والأمريكيُّ من ياهو المباشر."""
    if _mk(market) == "sa":
        from app.services import tadawul_market as TM
        r = TM.snapshot().get(sym.replace(".SR", "")) or {}
        return r.get("ask") or r.get("price"), r.get("bid") or r.get("price"), r.get("name_en")
    from app.services.live_quote import yahoo_quotes
    r = (await yahoo_quotes([sym])).get(sym) or {}
    last = r.get("regularMarketPrice")
    return (r.get("ask") or last), (r.get("bid") or last), r.get("shortName")


async def manual_open(contract: str, qty: float, price: float | None = None, market: str = "us", managed: bool = False) -> dict:
    """مركزٌ يختاره المالك أو نفّذه بنفسه: عقدٌ أمريكيّ (رمزُ OCC) أو سهمٌ أمريكيّ أو سعوديّ — بسعره إن كتبه وإلا بسعر العرض الحيّ.
    و«يديره صقر» (‏D769 — المالك: «المركزُ يُقفل إلين يحقّق هدفه أو أنا أضغط إغلاق»): وقفٌ وجنيٌ ووقفٌ متحرّكٌ بأوامر المالك، ويبيعه صقر عندها."""
    from app.services.options_chain import chain, parse_option
    market = _mk(market)
    sym = str(contract or "").strip().upper().replace(".SR", "")
    o = parse_option(sym) if is_us(market) else None
    if not sym or qty <= 0:
        raise ValueError("رمزٌ غيرُ صالح أو كمّيةٌ صفر.")
    _paper_only(load(market))
    _not_past(market)
    async with _LOCK:
        st = load(market)
        if o:
            base = await chain(o["root"])
            e = next((x for x in (base or {}).get("expirations") or [] if x["date"] == o["expiry"]), None)
            ch = await chain(o["root"], e["t"]) if e else None
            row = next((r for r in (ch or {}).get("calls" if o["type"] == "call" else "puts", []) if r.get("contract") == sym), None)
            ask = price or (row or {}).get("ask") or (row or {}).get("sask")
            if not ask:
                raise ValueError("لا سعرَ عرضٍ لهذا العقد الآن — اكتب سعرَ التنفيذ الذي نفّذتَ به.")
            k = {"contract": sym, "symbol": o["root"], "type": o["type"], "strike": o["strike"], "expiry": o["expiry"],
                 "t": e["t"] if e else None, "ask": float(ask), "bid": (row or {}).get("bid"), "price": (ch or {}).get("price"), "target": None}
            if managed:
                c, pf = cfg(st), profile(st)
                k.update(stop=round(float(ask) * (1 - c["opt_stop"] / 100), 4), take_x=c["take_x"], trail=list(pf["trail"]), exit_dte=pf["exit_dte"])
            p = buy(st, k, int(qty), [_manual_why(managed, k, float(ask))], src="manual", px=float(ask))
        else:
            if market == "sa" and not (sym.isdigit() and len(sym) == 4):
                raise ValueError("رمزُ الشركة السعودية أربعةُ أرقام (مثل 2222).")
            ask, bid, name = await _stock_quote(market, sym)
            ask = price or ask
            if not ask:
                raise ValueError("لا سعرَ لهذا السهم الآن — اكتب السعرَ الذي نفّذتَ به.")
            k = {"contract": sym, "symbol": sym, "name": name, "type": "stock", "ask": float(ask), "bid": bid, "price": ask, "target": None}
            if managed:
                k["stop"] = round(float(ask) * (1 - cfg(st)["stock_stop"] / 100), 4)
            p = buy(st, k, float(qty), [_manual_why(managed, k, float(ask))], src="manual", px=float(ask), kind="stock")
        if managed:
            p["auto"], p["managed"] = True, True
        log(st, "manual", f"المالك {'اختار' if managed else 'أدخل'} {p['qty']:g} × {_title(p)} بسعر {p['entry_px']:.2f}"
                          + (f" — يديره صقر: الوقف {p['stop']:.2f}." if managed else "."), p["symbol"])
        _point(st)
        save(st)
        return p


def _manual_why(managed: bool, k: dict, px: float) -> str:
    if not managed:
        return "مركزٌ أدخله المالك يدوياً."
    tx = k.get("take_x")
    return (f"اختاره المالك بنفسه — ويديره صقر: وقفٌ عند {k['stop']:.2f}" + (f" وجنيٌ عند {px * tx:.2f} (×{tx:g})" if tx else "")
            + "، ووقفٌ متحرّكٌ يحمي الربح؛ أو يُغلقه المالك متى شاء.")


async def manual_close(pid: str, price: float | None = None, market: str = "us") -> dict:
    market = _mk(market)
    _not_past(market)
    async with _LOCK:
        st = load(market)
        p = next((x for x in st["positions"] if x["id"] == pid), None)
        if not p:
            raise ValueError("لا مركزَ بهذا المعرّف.")
        if _in_auction(st, pid):
            raise ValueError("المركزُ " + IN_AUCTION)
        _own_way(p)
        if p.get("day"):                                          # ‏D1232: يُباع في الحساب التجريبيّ ثمّ يُكتب هنا بسعره — فلا يُغلق في موضعٍ دون الآخر
            from app.services import saqr_day as DY
            if not await DY.ask_out(p, "manual"):
                raise ValueError("بيع هذه الصفقة قيد التنفيذ.")
            p["selling"] = True
            log(st, "manual", f"المالك أغلق {_title(p)}: أُرسل بيعه إلى الحساب التجريبي.", p["symbol"])
            save(st)
            return p
        px = price
        if px is None:
            if market == "sa":
                _, bid, _ = await _stock_quote("sa", p["symbol"])
            else:
                bid, _, _, _ = await quote_position(p)
            px = bid or p.get("bid")
        if not px:
            raise ValueError("لا سعرَ طلبٍ الآن — اكتب السعرَ الذي بعتَ به.")
        c = sell(st, pid, float(px), "manual", "أغلقه المالك.")
        if price is not None:
            c["typed"] = True                                     # ‏D1098: سعرٌ كتبه المالك — لا يصحّحه تنفيذُ IBKR
        log(st, "manual", f"المالك أغلق {_title(c)} بسعر {float(px):.2f} — النتيجة {c['pl']:+,.2f}.", c["symbol"])
        _point(st)
        save(st)
        return c


async def close_limit(pid: str, limit, market: str = "us") -> dict:
    """‏D780 (المالك): «عند الضغط على إغلاق المركز: أغلق الآن كما هو، وأغلق بسعرٍ محدَّد» — أمرُ بيعٍ محدَّدٌ للمركز كلِّه: يُباع متى بلغ الطلبُ سعرَه
    (وإن كان الطلبُ فوقه الآن والسوقُ مفتوح بِيع الآن بالطلب، كأمر الوسيط المحدَّد)؛ وفارغٌ يلغيه. يبقى حتى يُنفَّذ أو يُلغى."""
    from app.services.live_quote import sessions
    market = _mk(market)
    lim = _px(limit)
    if lim is not None and lim <= 0:
        raise ValueError("سعرُ الإغلاق أكبرُ من صفر.")
    _not_past(market)
    async with _LOCK:
        st = load(market)
        p = next((x for x in st["positions"] if x["id"] == pid), None)
        if not p:
            raise ValueError("لا مركزَ بهذا المعرّف.")
        if lim is not None and _in_auction(st, pid):
            raise ValueError("المركزُ " + IN_AUCTION)
        _own_way(p)
        if p.get("day"):                                          # ‏D1232
            from app.services import saqr_day as DY
            if not await DY.ask_out(p, None, lim):
                raise ValueError("بيع هذه الصفقة قيد التنفيذ.")
            p["close_px"] = lim
            log(st, "manual", f"المالك {'ألغى سعر إغلاق' if lim is None else 'يغلق'} {_title(p)}{'' if lim is None else f' متى بلغ سعره {lim:.2f}'}.", p["symbol"])
            save(st)
            return {"closed": None, "position": p}
        if lim is None:
            p.pop("close_px", None)
            log(st, "manual", f"المالك ألغى أمرَ إغلاق {_title(p)} المحدَّد.", p["symbol"])
            save(st)
            return {"closed": None, "position": p}
        p["close_px"] = lim
        log(st, "manual", f"أمرُ إغلاقٍ محدَّد: يُباع {_title(p)} متى بلغ الطلبُ {lim:.2f}.", p["symbol"])
        live_bid = None
        if ((await sessions()).get("sa" if market == "sa" else "us") or {}).get("state") == "open":
            if market == "sa":
                _, live_bid, _ = await _stock_quote("sa", p["symbol"])
            else:
                live_bid, _, _, _ = await quote_position(p)
        c = None
        if live_bid and live_bid >= lim:
            c = sell(st, pid, float(live_bid), "lmt", f"الطلبُ {live_bid:.2f} فوق سعر إغلاقك {lim:.2f} — نُفّذ الآن.")
            log(st, "sell", f"نُفّذ أمرُ الإغلاق المحدَّد الآن: {_title(c)} بسعر {live_bid:.2f} — النتيجة {c['pl']:+,.2f}.", c["symbol"])
            _point(st)
        save(st)
        return {"closed": c, "position": None if c else p}


def _archive(market: str) -> str | None:
    """‏D920: الدفترُ كما هو قبل أن يُستبدل — نسخةٌ كاملةٌ في ‎saqr/archive/‎ (لا يُحذف شيء: الصفقاتُ والسجلُّ والإشاراتُ كلُّها)."""
    src = _path(market)
    if not os.path.exists(src):
        return None
    d = os.path.join(os.path.dirname(src), "archive")
    os.makedirs(d, exist_ok=True)
    name = f"{os.path.splitext(os.path.basename(src))[0]}-{_now().strftime('%Y%m%d-%H%M%S')}.json"
    dst = os.path.join(d, name)
    with open(src, "rb") as f_in, open(dst, "wb") as f_out:
        f_out.write(f_in.read())
    return name


def _rec_row(c: dict) -> dict:
    """صفقةٌ مغلقةٌ في سجلّ المسارات — نسبتُها وسببُها لا مالُها (المالُ للمحفظة، والنسبةُ للمحرّك)."""
    return {"path": next((k for k in PATHS if c.get(k)), "other"), "symbol": c.get("symbol"),
            "type": c.get("type"), "opened": c.get("opened"), "closed": c.get("closed"), "pl_pct": c.get("pl_pct"), "reason": c.get("reason"),
            **({"day": c["day"], "qty": c.get("qty") or 1} if c.get("day") else {})}


def path_record(st: dict) -> dict:
    """‏D1055 (المالك 2026-12-16: «أن تكون المحفظةُ ورأسُ المال مستقلّين نسبياً عن المحرّكات — نجاحُ المحرّكات ثابتٌ ومتطوّر، ورأسُ المال
    بالإمكان تغييرُه كلَّ يوم أو إعادةُ ضبط قيمة المحفظة والسجلّ»): سجلُّ كلّ مسارٍ بنسبه منذ بدأ — عبر كلّ محفظةٍ جديدة.
    ‏D1259 (المالك 2026-12-30: «احفظ حقوق المسار المفعل، الصفقة التي يدخلها مسار معين تسجل نسبة الفوز أمام كل مسار»): الصفقةُ لمن دخلها ولو أُوقف بعدها،
    وما بِيع من عقودها على دفعاتٍ صفقةٌ واحدة، وتنبيهاتُ التدفّق السابقةُ (‏fwd بلا ‏day) ليست للمضاربة اليومية التي خلفتها."""
    trades: dict = {}
    for i, r in enumerate(list(st.get("record") or []) + [_rec_row(c) for c in st.get("closed") or []]):
        if isinstance(r.get("pl_pct"), (int, float)):
            trades.setdefault(r.get("day") or i, []).append(r)
    rows = [{**x[0], "path": "flow" if x[0].get("path") == "fwd" and not x[0].get("day") else x[0].get("path"),
             "pl_pct": sum(r["pl_pct"] * (r.get("qty") or 1) for r in x) / sum(r.get("qty") or 1 for r in x)} for x in trades.values()]
    out = {}
    for k in (*PATHS, "flow", "other"):
        xs = [r for r in rows if r.get("path") == k]
        if xs:
            out[k] = {"n": len(xs), "wins": sum(1 for r in xs if r["pl_pct"] > 0), "avg": round(sum(r["pl_pct"] for r in xs) / len(xs), 1),
                      "since": min(str(r.get("opened") or "") for r in xs)[:10]}
    return out


# ‏D1114 (المالك 2026-12-22: «بإمكانك عملُ التجارب على محفظة صقر العادية»): تبدأ بالمسارين اللذين ثبتا (الارتدادُ والنطاق) كما سيبدأ الحسابُ الأساسيّ من 200$.
# وشراءُ التنبيهات باتّجاه اليوم موقوفٌ فيها: خسر على أسعار الراصد الحقيقيّة (‏H078) — وزرُّه بيد المالك وحده
LAB_START = {"fwd": False, "day": True}


def moves(old: dict) -> bool:
    """بدءُ محفظة الحساب الأساسيّ: البوّابةُ عليه، والدفترُ لمحفظة صقر وله ملفّ، ولم تنفصل عنه بعد — فتنتقل كلُّها إلى ملفّها (‏D1133)، ومراكزُها معها."""
    return unclosable(old) and not has_own() and os.path.exists(_path("us"))


def unclosable(old: dict) -> bool:
    """دفترُ التجريبيّ والبوّابةُ على الأساسيّ: مراكزُه لا تُغلق من هنا — فلا تمنع بدءَ محفظة الأساسيّ، وتُحفظ معه (‏D1107)."""
    from app.services.broker_mirror import acct_of
    return acct_of(old) == "paper" and _live()


def _past_runs(old: dict, new: dict, arch: str) -> list[dict]:
    """ملخّصُ التجارب السابقة. ‏D1107: وما كان في الحساب الأساسيّ لا تُنقل أرقامُه إلى دفترٍ غيرِه — سجلّاتُ مهامّ التجريبيّ عامّة، وهي كاملةٌ في الأرشيف."""
    from app.services.broker_mirror import acct_of
    out = list(old.get("runs") or [])
    if old.get("closed") or old.get("positions"):
        out.insert(0, {"started": old["started"], "ended": _iso(), "capital": old["capital"], "equity": equity(old), "trades": len(old["closed"]),
                       **({"archive": arch} if arch else {}), **({"acct": "live"} if acct_of(old) == "live" else {})})
    return [r for r in out if r.get("acct") != "live" or acct_of(new) == "live"][:20]


def _to_own(old: dict, arch: str) -> None:
    """‏D1107 · ‏D1133: محفظةُ صقر كاملةً — رأسُ مالها ومراكزُها وصفقاتُها ومنحناها وسجلُّها وأوامرُ المالك فيها — تستمرّ في ملفّها محاكاةً بأسعار السوق. ولا يُمحى شيء: ما كان
    لمركزٍ في حساب IBKR التجريبيّ يبقى مكتوباً معه (‏bk0) ولا يُنتظر منه تنفيذ، وأمرٌ لم يُعرف ما نُفّذ منه قبل تبديل الحساب يُحفظ ويُقال."""
    import copy
    from app.services.broker_mirror import TERMINAL
    own = {**copy.deepcopy(old), "market": "own", "acct": "sim", "broker": {"linked": False, "name": MARKETS["own"]["broker"]}, "moved": {"at": _iso(), "archive": arch}}
    for p in [*(own.get("positions") or []), *(own.get("closed") or [])]:
        if p.get("bk") and p["bk"].get("state") not in TERMINAL:
            p["bk0"] = p.pop("bk")
    for k in ("dip_q", "rng_q"):
        if (own.get(k) or {}).get("bk"):
            own[f"{k}0"] = own.pop(k)
            log(own, "alert", "أمرٌ إلى حساب IBKR التجريبيّ لم يُعرف ما نُفّذ منه قبل ربط الحساب الأساسيّ — لا يُحسب مركزاً ولا نقداً.")
    log(own, "info", f"انفصلت محفظةُ صقر عن حساب الوسيط: تستمرّ محاكاةً بأسعار السوق، برأس مالها ومراكزها وصفقاتها وسجلّها كما كانت. ونسخةٌ منها في الأرشيف ({arch}).")
    save(own)


async def set_capital(amount: float, market: str = "us", replay: str | None = None) -> dict:
    """بدءُ تجربةٍ جديدة برأس مالٍ يحدّده المالك (والهدفُ مئةُ ضعفه) — والتجربةُ السابقة تُحفظ ملخّصةً في «التجارب».
    ‏D920 (المالك 2026-12-04: «بالنسبة لصقر الأمريكي ابدأ بالميزانية من جديد»): كانت التجربةُ الجديدة تمحو أوامرَ المالك أيضاً
    (‏fresh() بلا إعدادات ⇐ التداولُ الآليُّ يُطفأ وحدُّ الصفقة والنمطُ يعودان افتراضيّين) والدفترُ القديمُ لا يبقى منه إلا سطرُ ملخّص.
    فأوامرُه كما هي، والدفترُ القديمُ كاملاً في الأرشيف قبل الاستبدال.
    ‏D1107 · ‏D1133: وبدءُ محفظة الحساب الأساسيّ من هنا وحده — والبوّابةُ عليه والدفترُ ما زال لمحفظة صقر: تستمرّ كلُّها في ملفّها (‏_to_own)، ويبدأ دفترٌ جديدٌ
    بختم الأساسيّ وسجلٍّ من صفر. ولا ينتقل بين حسابين سهمٌ ينتظر البيع: أسهمُ حسابٍ لا تُباع من حساب."""
    from app.services.broker_mirror import acct_of, left_rows
    market = _mk(market)
    past = None
    if replay:                                                    # ‏D1120: على تاريخ السوق منذ يومٍ سمّاه المالك — لمحفظة التجارب وحدها، والتاريخُ يُقرأ قبل القفل
        from app.services import saqr_replay as RP
        if market != "lab":
            raise ValueError("تاريخ السوق لمحفظة التجارب وحدها.")
        past = await RP.load(replay, _now())
    async with _LOCK:
        first_lab = market == "lab" and not has_lab()             # ‏D1114: محفظةُ التجارب تبدأ بأمر المالك قبل ربط الأساسيّ أيضاً
        old = load(market)
        moved = moves(old)
        if _in_auction(old):                                      # ‏D1098: أمرٌ عند IBKR لا يعرفه الدفترُ الجديد
            raise ValueError("المحفظةُ " + IN_AUCTION.replace("له", "لها", 1))
        if acct_of(old) == "live" and not _live() and (old.get("positions") or old.get("bk_left")):   # ‏D1107: مركزٌ بمالٍ حقيقيٍّ لا يُترك بلا متابعة
            raise ValueError("في الحساب الأساسي مركزٌ قائم وهو غير مربوط الآن: أعِد ربطه وأغلق المركز أولاً، ثم ابدأ محفظةً جديدة.")
        if any(p.get("day") for p in old["positions"]):           # ‏D1232: عقدٌ مفتوحٌ في الحساب التجريبيّ لا يُترك بلا دفتر
            raise ValueError("صفقة اليوم مفتوحة. تبدأ المحفظة الجديدة بعد بيعها.")
        arch = _archive(market)
        st = fresh(amount, old.get("on", True), market)
        st["settings"] = dict(LAB_START if first_lab else old.get("settings") or {})
        st["_d845"] = 1
        if market == "us" and acct_of(st) == "paper":             # ‏D1232: ما أوقفه المالكُ يبقى موقوفاً في محفظته الجديدة
            st["settings"] = {"dip": False, "rng": False, "fwd": True, **st["settings"]}
        if acct_of(old) == acct_of(st):
            st["record"] = (list(old.get("record") or []) + [_rec_row(c) for c in old.get("closed") or []])[-5000:]   # ‏D1055: سجلُّ المسارات يبقى
            if left := left_rows(old):                            # ‏D1098
                st["bk_left"] = left
        if acct_of(st) == "live":                                 # ‏D1133: ولا يرث الأساسيُّ مساراً يُجرَّب في غيره — ولو رُفع المنعُ يوماً
            st["settings"] = {k: v for k, v in st["settings"].items() if k not in MAIN_OFF}
        if moved:                                                 # وما مضى كلُّه هناك — فلا تُنسب تجاربُ التجريبيّ إلى الأساسيّ
            _to_own(old, arch)
        else:
            st["runs"] = _past_runs(old, st, arch)
        if past:
            for k in ("dip_meta", "rng_meta"):                    # مستوياتُ الجلسة القادمة سعرُ السوق لا سعرُ المحفظة: تبقى حتى تُحسب من جديد
                if (old.get(k) or {}).get("next"):
                    st[k] = {"date": None, "next": old[k]["next"]}
            RP.walk(st, past, replay)
        log(st, "info", f"بدأت تجربةٌ جديدة برأس مال {amount:,.2f} {st['ccy']} — والهدف {st['goal']:,.0f}. أوامرُ المالك كما هي"
                        + (f"، ومحفظةُ صقر مستقلّةٌ عنها برأس مالها وسجلّها كلِّه، ونسخةٌ منها في الأرشيف ({arch})." if moved else f"، والدفترُ السابق كاملاً في الأرشيف ({arch})." if arch else "."))
        save(st)
        return st


async def settings(upd: dict, market: str = "us", by: str = "المالك عدّل الإعدادات") -> list[str]:
    """أوامرُ المالك (‏D767): الميزانيةُ وحدُّ الصفقة وأقصى المراكز والأداةُ والاتجاهُ والوقفان والجني — تُطبَّق على الصفقات الجديدة، والميزانيةُ فوراً."""
    async with _LOCK:
        st = load(market)
        done = apply_settings(st, upd or {})
        if done and (upd or {}).get("broker") is False and _mk(market) == "us":   # ‏D1102: زرُّ الإيقاف يلغي المعلَّق أيضاً — والإيقافُ يُكتب أوّلاً
            from app.services.broker_mirror import halt
            save(st)
            done += await halt(st)
        if done:
            log(st, "manual", f"{by}: " + " · ".join(done) + ".")
            _point(st)
        save(st)
        return done


async def toggle(on: bool, market: str = "us") -> dict:
    async with _LOCK:
        st = load(market)
        st["on"] = bool(on)
        log(st, "info", "شغّل المالكُ صقراً." if on else "أوقف المالكُ صقراً — لا دخولَ جديد، والمراكزُ تُراجَع بقواعد خروجها.")
        save(st)
        return st


# ══ العرض ══

def _sa_job() -> dict:
    from app.services import saqr_sa as SA
    return dict(SA._JOB)


def _sa_rules() -> dict:
    from app.services import saqr_sa as SA
    return SA.rules()


def _us_rules(st: dict) -> dict:
    pf = profile(st)
    # ‏D771: العقودُ من قائمة صقر — محرّكُ «عقود الخيارات» الطويل (150–430 يوماً · فارقٌ ≤ 10٪ · دلتا 0.30–0.85)
    return {"fee": FEE, "stop": STOP, "take": TAKE, "dte": [OP.MIN_DTE, OP.MAX_DTE], "max_spread": OP.MAX_SPREAD * 100, "list": True,
            "stock": {"stop": STOCK_STOP, "trail": list(STOCK_TRAIL), "time_days": STOCK_TIME_DAYS}, "mode": cfg(st)["mode"],
            "delta": [OP.MIN_DELTA, OP.MAX_DELTA], "burn": pf["burn"] * 100, "exit_dte": pf["exit_dte"], "day_loss": pf["day_loss"] * 100,
            "max_new_day": pf["max_new"], "scan_min": pf["scan"] // 60, "fight": pf["fight"], "open_wait": pf["open_wait"], "close_wait": pf["close_wait"],
            "fed_h": pf["fed_h"], "trail": list(pf["trail"]), "warn_ok": pf["warn_ok"], "cool": pf["cool"],
            "tiers": [[(None if math.isinf(a) else a), b, c] for a, b, c in TIERS]}


# ‏D1079 (المالك 2026-12-17: «ضع أفضلَ سعرٍ ابتدائيٍّ لكلّ مسارٍ حتى لا نظلمَ المسارَ وقوّتَه» ثمّ «اجعلها هجينة: البدايةُ من مبلغٍ صغير
# وحتى الوصول للسعر المناسب للمسار — فلا اختيارَ يلغي آخر»): رأسُ المال الذي يعمل عنده كلُّ مسارٍ بحدّه المقيس كاملاً (حدُّ صفقته ربعُ المحفظة).
# ما يتدرّج (‏scale) يعمل دونه بحجمٍ مخفَّف بقاعدة الربع، وما لا يتدرّج (‏gate — عقدُه بكلفةٍ ثابتة) ينتظره
SA_HI52_FULL = 10_000.0                                         # خمسةُ مراكزَ بألفَي ريال (‏tier)
DIP_FULL = 200.0                                                # ‏D1098: مسارُ الارتداد يعمل بكامل قاعدته من 200$ — أسهمٌ صحيحة من TQQQ


def twr(st: dict) -> float | None:
    """‏D1085 (المالك 2026-12-17: «صقرٌ مسؤولُ الربح عن رأس المال الموجود في المحفظة» — ويسحب الربحَ ويودع): عائدُ صقر مركَّباً بين
    التمويلات — كلُّ فترةٍ من قيمتها بعد التمويل إلى قيمتها قبل التالي، فلا يُحسب الإيداعُ ربحاً ولا السحبُ خسارة. وبلا تمويلٍ هو
    القيمةُ ÷ رأس المال − 1 نفسُه."""
    fl = sorted((f for f in st.get("fundings") or [] if f.get("delta")), key=lambda f: str(f.get("at") or ""))
    base = round(float(st["capital"]) - sum(float(f["delta"]) for f in fl), 2)   # رأسُ المال الأوّل
    pts = st.get("equity") or []
    g = 1.0
    for f in fl:
        eb = f.get("eq")
        if eb is None:                                            # تمويلٌ قبل ‏D1085: آخرُ نقطةٍ قبله في المنحنى
            prev = [v for t, v in pts if t <= str(f.get("at") or "")]
            eb = prev[-1] if prev else base
        if base > 0:
            g *= float(eb) / base
        base = float(eb) + float(f["delta"])
    if base <= 0:
        return None
    return round((g * equity(st) / base - 1) * 100, 2)


def net_curve(pts: list, fundings: list) -> list:
    """‏D1082 (المالك 2026-12-17 رفع المحفظةَ 195.35 ⇐ 1,000 فقفز المنحنى أخضرَ وصافي الربح ‏−54.65): التمويلُ مساهمةٌ لا ربح — فكلُّ نقطةٍ
    قبل تمويلٍ تُرفع بقدره، فيبقى شكلُ المنحنى أداءً وحده وآخرُه قيمةُ المحفظة الآن (صافي الربح = القيمة − صافي المساهمات)."""
    fund = [(str(f.get("at") or ""), float(f.get("delta") or 0)) for f in fundings if f.get("at") and f.get("delta")]
    if not fund:
        return pts
    return [[t, round(v + sum(d for a, d in fund if a > t), 2)] for t, v in pts]


def weeks(st: dict, now: datetime | None = None, keep: int = 26, monthly: bool = False) -> list[dict]:
    """‏D1104 (المالك 2026-12-22: «ولا يكاد يمرّ يومٌ أو نهايةُ أسبوعٍ إلا وبنسبةٍ خضراء وأرباحٍ حقيقية»): عائدُ كلّ أسبوعٍ من عمر المحفظة، بتوقيت نيويورك،
    مركَّباً بين التمويلات كـ‏twr — فلا يُحسب الإيداعُ ربحاً ولا السحبُ خسارة. وأسبوعٌ بلا نقطةٍ فيه لا يُخترع له رقم."""
    from app.services.market_session import NY
    now = now or _now()
    fl = sorted((f for f in st.get("fundings") or [] if f.get("delta")), key=lambda f: str(f.get("at") or ""))
    base = round(float(st["capital"]) - sum(float(f["delta"]) for f in fl), 2)
    g, last, flow, i, rows = 1.0, base, 0.0, 0, {}
    for t, v in [*(st.get("equity") or []), [_iso(now), equity(st)]]:
        while i < len(fl) and str(fl[i].get("at") or "") <= t:
            eb = float(fl[i]["eq"]) if fl[i].get("eq") is not None else last
            g *= eb / base if base > 0 else 1.0
            base, flow, i = eb + float(fl[i]["delta"]), flow + float(fl[i]["delta"]), i + 1
        last = float(v)
        d = datetime.fromisoformat(t).astimezone(NY).date()
        rows[d if monthly else d - timedelta(days=d.weekday())] = (g * last / base if base > 0 else g, last - flow)   # آخرُ قيمةٍ في أسبوعها، ومنها ما أُودع كلُّه
    today, out, was = now.astimezone(NY).date(), [], (1.0, float(st["capital"]) - sum(float(f["delta"]) for f in fl))
    if monthly:                                                   # ‏D1144: عائدُ شهرها الجاري وحده، من آخر قيمةٍ قبله
        first = today.replace(day=1)
        old = [x for d, (x, _) in sorted(rows.items()) if d < first]
        x1, x0 = rows[max(rows)][0], old[-1] if old else 1.0
        return [{"from": first.isoformat(), "pct": round((x1 / x0 - 1) * 100, 2) if x0 > 0 else None}]
    for mon, (x, net) in sorted(rows.items()):
        fri = mon + timedelta(days=4)
        out.append({"from": mon.isoformat(), "to": fri.isoformat(), "pct": round((x / was[0] - 1) * 100, 2) if was[0] > 0 else None, "pl": round(net - was[1], 2),
                    **({"now": True} if mon <= today <= fri else {})})
        was = (x, net)
    return out[-keep:]


# ‏D1144 (المالك 2026-12-23: «دعنا نضع هدف اسبوعي وهدف شهري قابل للتحقيق من 200 دولار» ثمّ «اجعلها 250 دولار»): أوّلُ درجتَي الأسبوع والشهر ممّا بُلغ في الماضي،
# والدرجاتُ بعدهما كما هي. من 250$ (كلُّ بدايةٍ منذ 2013): ‎+6٪ (15$) في 83٪ من الأسابيع ذات الصفقة، و‎+8٪ (20$) في 82٪ من الأشهر، و‎+30٪ في 45٪ منها. وثانيةُ الأسبوع معيارُه: «لنجعل المعيار 20% اسبوعي من راس مال المحفظة المتحرك» (‏week_goal.py)
MONTH_FIRST = (8, 15)
# ‏D1179 · ‏D1180 (المالك 2026-12-25: «ارفعه تدريجياً كلّما تحقّق»، ثمّ «ولنجعل النموّ الأسبوعيّ 10٪»): هدفُ الأسبوع ‎+10٪ من رصيد أوّله (‏250 ⇐ 275$)، ومتى تحقّق
# صار ‎+10٪ أخرى فوقه (‏302.5$). وهو الذي يقود شراءَ «خطّة الأهداف» (‏broker_goal.GOAL)، والقياسُ في ‏aim10.py
WEEK_STEP = 10


def rungs(first: tuple = ()):
    """سلّمُ الأهداف: يبدأ من ‎+30٪ ولا نهايةَ له — ‎30 · 50 · 100 · 200 · 300 · 500 · 1000 · 2000 … وما قبلها درجاتٌ أولى لفترتها."""
    yield from (*first, 30, 50)
    b = 100
    while True:
        yield from (b * k for k in (1, 2, 3, 5))
        b *= 10


def rung(pct: float | None, n: int = 1, first: tuple = ()) -> tuple[int, list[int]]:
    """آخرُ درجةٍ بلغها العائد (0 قبل الأولى)، وما يليها من درجات."""
    was, up = 0, []
    for x in rungs(first):
        if x <= (pct or 0) + 1e-9:
            was = x
        else:
            up.append(x)
            if len(up) == n:
                return was, up


# ‏D1236 · ‏D1237 (كشفُ المالك 2026-12-30، ثمّ: «قابل لتعديل الاسم والرقم»): أهدافُه الثلاثةُ حتى يغيّرها، ومحطّتان قبل كلٍّ منها كما في كشفه (3,000 و5,000 من 10,000)
AIMS, STOPS = (("الهدف الأول", 10_000), ("الهدف الثاني", 100_000), ("الهدف الثالث", 1_000_000)), (30, 50, 100)
AIM_NAME, AIM_FROM, AIM_TO = 24, 10, 1_000_000_000


def aims(st: dict) -> list[dict]:
    """أهدافُ المالك باسمها ورقمها، ومحطّاتُ كلٍّ منها بالدولار."""
    return [{"name": n, "amount": a, "marks": [round(a * x / 100) for x in STOPS]} for n, a in plain(st).get("aims") or AIMS]


def _aims_in(rows) -> list | None:
    """ما كتبه المالك من أهدافه — والاسمُ الفارغُ يعود إلى أصله، و‏None يعيدها كلَّها."""
    if rows is None:
        return None
    if not isinstance(rows, list) or len(rows) != len(AIMS) or not all(isinstance(r, dict) for r in rows):
        raise ValueError(f"الأهداف {len(AIMS)}: لكلٍّ اسمٌ ورقم.")
    out = []
    for r, (own, _) in zip(rows, AIMS):
        name, n = " ".join("".join(x if x.isprintable() else " " for x in str(r.get("name") or "")).split()) or own, r.get("amount")
        if len(name) > AIM_NAME:
            raise ValueError(f"اسم الهدف حتى {AIM_NAME} حرفاً.")
        if isinstance(n, bool) or not (str(n).isascii() and str(n).isdigit()) or not AIM_FROM <= int(n) <= AIM_TO:
            raise ValueError(f"رقم الهدف بين {AIM_FROM}$ و{AIM_TO:,}$.")
        out.append([name, int(n)])
    return out


def week_goal(pct: float | None) -> tuple[float, float]:
    """‏D1179: (ما تحقّق، وما يليه) من نموّ الأسبوع ٪ — كلُّ درجةٍ ‎+10٪ فوق أختها."""
    n = max(0, math.floor(math.log(max(1 + (pct or 0) / 100, 1e-9)) / math.log(1 + WEEK_STEP / 100) + 1e-3))
    return tuple(100 * ((1 + WEEK_STEP / 100) ** x - 1) for x in (n, n + 1))


def goals(st: dict, now: datetime | None = None) -> dict:
    """‏D1104 (المالك 2026-12-22: «أريد نسباً قويّةً تبدأ من ‎+30٪… وسقفُ النسبة يبدأ بـ30 ولا ينتهي بـ1000 بل يبقى بلا حدود»): سلّمٌ واحدٌ لنموّ المحفظة
    منذ بدايتها ولأسبوعها ولشهرها ولصفقة يومها — ما بُلغ من درجاته وما يليه، ومتى تحقّق هدفٌ ظهر الذي بعده وحده.
    والنموُّ مركَّبٌ بين التمويلات، فيتكيّف مع الإيداع والسحب وحده. وهو مقياسٌ يُعرض: لا يُكبِّر صفقةً ولا يفتحها."""
    from app.services.market_session import NY
    now = now or _now()
    eq, today, wk = equity(st), now.astimezone(NY).date(), weeks(st, now)

    def line(pct: float | None, n: int = 1, first: tuple = (), week: bool = False) -> dict:
        was, up = rung(pct, n, first)
        if week:
            was, up = (x := week_goal(pct))[0], [x[1]]
        k = 1 + (pct or 0) / 100
        value = round(eq * (1 + up[0] / 100) / k, 2) if k > 0 else None
        if week:
            was, up = round(was, 1), [round(up[0], 1)]
        return {"pct": pct, "was": was, "next": up[0], "value": value, "left": round(value - eq, 2) if value is not None else None, **({"steps": up} if n > 1 else {})}
    done = [c for c in st.get("closed") or [] if c.get("cost") and datetime.fromisoformat(c["closed"]).astimezone(NY).date() == today]
    rows = done or [{"pl": mark_of(p) - p["cost"], "cost": p["cost"]} for p in st["positions"] if p.get("cost")]
    was, up = rung(d := round(sum(x["pl"] for x in rows) / sum(x["cost"] for x in rows) * 100, 2) if rows else None)
    return {"aims": aims(st), "total": line(twr(st) or 0.0, 6), "week": line(wk[-1]["pct"] if wk else 0.0, week=True), "month": line(weeks(st, now, monthly=True)[0]["pct"], 1, MONTH_FIRST),
            "day": {"pct": d, "was": was, "next": up[0], "n": len(rows), "open": bool(rows) and not done}}


def _curve(st: dict) -> list:
    """منحنى اللوحة: كلُّ نقاطه ما وسعتها (600)، وإلا فآخرُ خمسة أيّامٍ بتفصيلها وما قبلها قيمةً لكلّ يوم — منذ بداية المحفظة لا آخرَ أسبوعٍ وحده."""
    pts, now, mk = net_curve(st.get("equity") or [], st.get("fundings") or []), _now(), st.get("market", "us")
    for days in (5, 0):
        if len(pts) > 600:
            pts = thin(pts, now, days, mk)
    return pts[::-(-(-len(pts) // 600))][::-1] if len(pts) > 600 else pts


def _dip_view(st: dict) -> dict | None:
    """ما يعيشه مسارُ الارتداد كما يقرؤه المالك — ومعه أمرُه المعلَّق في المزاد إن وُجد (‏D1104)."""
    m, q = st.get("dip_meta"), st.get("dip_q")
    return {**(m or {}), "order": {k: q.get(k) for k in ("side", "qty", "fund", "lmt")}} if q else m


def _rng_view(st: dict) -> dict | None:
    from app.services.saqr_range import view as rng_view
    return rng_view(st) if is_us(st) else None


def path_caps(st: dict) -> dict:
    if st.get("market", "us") == "sa":
        return {"hi52": {"full": SA_HI52_FULL, "mode": "scale"}}
    from app.services.saqr_range import START as RNG_START
    dip = {"full": DIP_MAIN, "mode": "gate", "wait": not drilled()} if main_book(st) else {"full": DIP_FULL, "mode": "scale"}   # ‏D1133
    return {"dip": dip, "rng": {"full": RNG_START, "mode": "gate"},            # ‏D1098 · ‏D1105 · ‏D1115
            **({"fwd": {"full": FWD_BUDGET * 4, "mode": "scale"}} if st.get("market") == "lab" else {}),   # ‏D1232: ومضاربةُ محفظة صقر اليوميةُ بحصّةٍ من رصيدها، فلا رأسَ مالٍ تنتظره
            "gap": {"full": FWD_BUDGET * 4, "mode": "scale"},
            "vol": {"full": VOL_BUDGET * 4, "mode": "gate"}, "trend": {"full": float(cfg(st).get("per_trade") or 200) * 4, "mode": "gate"}}


def _sleeves(st: dict) -> dict | None:
    if st.get("market", "us") != "us":
        return None
    try:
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
        from app.services import broker_mirror as BM
        from app.services import broker_plans as PL
        from app.services import plan_gate as PG
        return {**BM.summary(st), "drill": BD.view(), "drill_idx": BX.view(), "hunt": PG.seen(HU.told(HU.view()), "hunt"), "flow_put": PG.seen(FL.view(), "flow"), "fast": PG.seen(FA.view(), "fast"),   # ‏D1185
                "weekly": PG.seen(GO.view(), GO.KEY), "big": PG.seen(BG.view(), BG.KEY), "buy": PG.seen(BU.view(), BU.KEY), "firm": PG.seen(FM.view(), "firm"), "firm50": PG.seen(F5.view(), "firm50"), "cvd": PG.seen(CV.view(), "green", "red"), "plans": PL.view()}   # ‏D1100 · ‏D1130 · ‏D1131 · ‏D1156 · ‏D1154 · ‏D1160 · ‏D1169
    except Exception:                                             # noqa: BLE001
        return None


def _plans(st: dict) -> dict | None:
    """‏D1170: خططُ محفظة صقر — لدفترها وحده، لا للحساب الأساسيّ ولا لمحفظة التجارب ولا للسعوديّ."""
    try:
        from app.services import saqr_plans as SP
        return SP.view(st)
    except Exception:                                             # noqa: BLE001
        return None


def _path_view(st: dict) -> dict:
    """‏D1232: جهةُ السوق الآن وحالُ المضاربة اليومية — لمحفظة صقر الأمريكية وحدها، وتعثّرُ قراءتهما لا يكسر اللوحة."""
    if st.get("market", "us") != "us":
        return {}
    try:
        from app.services import market_side as MS
        from app.services import saqr_day as DY
        return {"side": MS.view(_now()), "daily": {**DY.view(_now()), "risk": DY.risk(st)}}
    except Exception as e:                                        # noqa: BLE001
        logger.warning("صقر/جهةُ السوق: {}", type(e).__name__)
        return {}


def _book_view(st: dict) -> dict:
    """‏D1107: أيُّ حسابٍ هذا الدفتر، وهل للتجارب محفظة ولمحفظة صقر ملفُّها (‏D1133)، وسببُ منع الأوامر وخطوةُ حلّه متى خالف الدفترُ الحسابَ المربوط."""
    if not is_us(st):
        return {}
    from app.services.broker_mirror import acct_of, mismatch
    return {"acct": acct_of(st), "has_lab": has_lab(), "has_own": has_own(), "stopped": mismatch(st)}


def view(market: str = "us") -> dict:
    """حالُ صقر للوحة: الملخّصُ والمراكزُ والمغلقةُ والمنحنى والإشاراتُ والسجلُّ وحالُ الأنظمة."""
    market = _mk(market)
    st = load(market)
    eq = equity(st)
    closed = st["closed"]
    wins = [c for c in closed if c["pl"] > 0]
    from app.services.market_session import NY
    today = _now().astimezone(NY).date().isoformat()
    from app.services.saqr_risk import levels
    tday = [c for c in closed if datetime.fromisoformat(c["closed"]).astimezone(NY).date().isoformat() == today]
    cost_open = sum(p["cost"] for p in st["positions"])
    val_open = sum(mark_of(p) for p in st["positions"])
    if market == "sa":
        from app.services import saqr_sa as SA
        frac, seats = SA.tier(eq)
    else:
        frac, seats = tier(eq)
    seats, _b = seats_budget(st, eq, frac, seats)
    c = cfg(st)
    if market == "us" and c.get("fwd") or is_us(market) and c.get("dip") and not any(c.get(k) for k in ("trend", "fwd", "gap", "vol", "auto")):
        seats = 1                                                  # ‏D1098: مسارُ الارتداد مركزٌ واحدٌ في كلّ وقت
    return {
        "market": market, "ccy": st.get("ccy", "USD"), "on": st.get("on"), "capital": st["capital"], "goal": st.get("goal", GOAL), "cash": st["cash"], "equity": eq,
        "pl": round(eq - st["capital"], 2), "pl_pct": twr(st),     # ‏D1085: عائدُ صقر على رأس المال الموجود (مركَّبٌ بين التمويلات)
        "progress": round(min(1.0, max(0.0, math.log(max(eq, 1) / st["capital"]) / math.log(st.get("goal", GOAL) / st["capital"]))) * 100, 1)
        if st["capital"] > 0 and st.get("goal", GOAL) > st["capital"] else None,
        "started": st["started"], "replay": st.get("replay"), "tier": {"frac": frac, "seats": seats},
        "positions": [{**p, "safe": levels(st, p), "value": mark_of(p), "pl": round(mark_of(p) - p["cost"], 2),
                       "pl_pct": round((mark_of(p) / p["cost"] - 1) * 100, 1) if p["cost"] and p.get("bid") else None} for p in st["positions"]],
        # ‏D1047: «تضاعف العقد» وُسمت به أهدافُ ×3 و+50٪ — يُعرض سببُ الجني بعبارته الصادقة، والمحفوظُ كما هو
        "record": path_record(st),                                 # ‏D1055
        "sleeves": _sleeves(st),                                   # ‏D1071 · ‏D1072: حصّةُ صقر وحصصُ المختبر في IBKR
        "plans": _plans(st),                                       # ‏D1170
        "path_caps": path_caps(st),                                # ‏D1079: أفضلُ بدايةٍ لكلّ مسار
        "closed": [({**c, "reason_ar": REASON_AR["take"]} if c.get("reason") == "take" else c) for c in closed[:60]], "n_closed": len(closed), "wins": len(wins), "losses": len(closed) - len(wins),
        "win_rate": round(len(wins) / len(closed) * 100, 1) if closed else None,
        "realized": round(sum(c["pl"] for c in closed), 2),
        "fees": round(sum((c.get("fee_in") if c.get("fee_in") is not None else FEE * c["qty"]) + (c.get("fee_out") if c.get("fee_out") is not None else FEE * c["qty"])
                          for c in closed) + sum((p.get("fee_in") if p.get("fee_in") is not None else FEE * p["qty"]) for p in st["positions"]), 2),
        "today": {"wins": sum(1 for c in tday if c["pl"] > 0), "losses": sum(1 for c in tday if c["pl"] <= 0), "realized": round(sum(c["pl"] for c in tday), 2),
                  "new": (st.get("day") or {}).get("new", 0) if (st.get("day") or {}).get("date") == today else 0},
        "exposure": {"contracts": sum(p["qty"] for p in st["positions"]), "cost": round(cost_open, 2), "value": round(val_open, 2),
                     "ret": round((val_open / cost_open - 1) * 100, 1) if cost_open else None},
        "equity_curve": _curve(st), "weeks": weeks(st) if is_us(market) else None, "goals": goals(st) if is_us(market) else None, "signals": st.get("signals") or [], "log": (st.get("log") or [])[:120], "gates": st.get("gates") or [],
        "scan": st.get("scan_meta"), "hunt": st.get("hunt_meta"), "fwd": st.get("fwd_meta"), "trend": st.get("trend_meta"), "vol": st.get("vol_meta"), "hi52": st.get("hi52_meta"), "gap": st.get("gap_meta"), "dip": _dip_view(st), "rng": _rng_view(st), "session": st.get("session"), "last_cycle": st.get("last_cycle"), "last_check": st.get("last_check"),
        "health": st.get("health") or {}, "settings": cfg(st), "pulse": st.get("pulse"), "day": day_status(st), "orders": st.get("orders") or [], "broker": st.get("broker") or {"linked": False, "name": "IBKR"},
        "runs": st.get("runs") or [], "running": dict(_JOB if is_us(market) else _sa_job()),
        "regime": st.get("regime"), "geo": st.get("geo"),
        "rules": _sa_rules() if market == "sa" else _us_rules(st),
        "opps": _opps("us" if is_us(market) else "sa"),                                    # ‏D784: خلاصةُ آخر مسحٍ للرسم (وقتُه وأعدادُه) لعقدة «الفرص»
        "budget_advice": budget_advice(st, eq, seats) if is_us(market) else None,   # ‏D979
        **_path_view(st), **_book_view(st),                       # ‏D1215 · ‏D1107
    }


ADVICE_MIN_CLOSED = 30      # ‏D979: دون ثلاثين صفقةً مغلقة لا يُقال ربحٌ متوقّع — يُقال «غير متوفّر»
ADVICE_MAX_AGE_H = 72


def budget_advice(st: dict, eq: float, seats: int) -> dict:
    """‏D979 (المالك 2026-12-08: «يقول لنا صقر بعد التحليل والمسح: أحتاج 300 لا 150»):
    المرحلةُ الأولى — مقاسةٌ من السوق: كلفةُ أرخصِ عقدٍ صالحٍ لكلّ فرصةٍ قويّةٍ اليوم (من سلسلتها الحيّة عند آخر تجديدٍ للدفتر)، والميزانيةُ التي
    تتّسع لأقواها واحدةً فواحدة، وما تتّسع له الميزانيةُ الآن، وأقصى خسارة اليوم بقاطعه.
    المرحلةُ الثانية — من سجلّ صقر وحدَه: متوسّطُ عائد الصفقة على كلفتها ومداه — ولا تُعرض قبل ثلاثين صفقةً مغلقة (لا اختلاق)."""
    c = cfg(st)
    unit = float(c.get("per_trade") or 0) or None
    pf = profile(st)
    out: dict = {"per_trade": unit, "seats": seats, "equity": round(eq, 2), "day_loss_cap": round(eq * pf["day_loss"], 2),
                 "levels": [], "fits_now": 0, "measured": None, "record": None}
    try:
        data = OP.load_costs()
    except Exception:                                             # noqa: BLE001
        data = {}
    items = data.get("items") or []
    age_h = None
    if data.get("at"):
        try:
            age_h = (_now() - datetime.fromisoformat(data["at"])).total_seconds() / 3600
        except ValueError:
            age_h = None
    if items and age_h is not None and age_h <= ADVICE_MAX_AGE_H:
        out["measured"] = data["at"]
        one = lambda x: round(x["min_cost"] + FEE, 2)             # عقدٌ واحد بعمولته
        total = 0.0
        for k, x in enumerate(items[:6], 1):
            total += one(x)
            out["levels"].append({"k": k, "symbol": x["symbol"], "side": x.get("side"), "grade": x.get("grade"), "cost": one(x),
                                  "budget": round(total, 2), "per_trade": round(max(one(y) for y in items[:k]), 2)})
        room, n = eq, 0
        for x in items:
            if (unit is None or one(x) <= unit) and one(x) <= room and n < seats:
                room -= one(x)
                n += 1
        out["fits_now"] = n
        out["strong"] = len(items)
        out["cheapest"] = min(one(x) for x in items)
    closed = st.get("closed") or []
    if len(closed) >= ADVICE_MIN_CLOSED:
        rets = sorted(c_["pl"] / c_["cost"] for c_ in closed if c_.get("cost"))
        if rets:
            q = lambda f: rets[min(len(rets) - 1, max(0, int(round(f * (len(rets) - 1)))))]
            out["record"] = {"n": len(closed), "mean": round(sum(rets) / len(rets) * 100, 1), "p25": round(q(0.25) * 100, 1),
                             "p75": round(q(0.75) * 100, 1), "win": round(sum(1 for r in rets if r > 0) / len(rets) * 100, 1)}
    else:
        out["record_need"] = ADVICE_MIN_CLOSED
        out["record_have"] = len(closed)
    return out


def _opps(market: str) -> dict | None:
    try:
        from app.services.chart_scan import summary
        return summary(market)
    except Exception:                                             # noqa: BLE001
        return None
