"""الحساباتُ الأخرى (D879): ما يصل إليه العضو، وأين تُحفظ ملفّاتُه.

المالك 2026-12-02: «يستفيد من التطبيق بشكلٍ منفصل» و«صقر وتلغرام والتداول الآلي لي وحدي».

  · بياناتُ العضو في قاعدته وحده (‏app/core/database.py · get_bind) — وهذا يحرس ما في القاعدة.
  · وما ليس في القاعدة (ملفّاتُ التخطيط والملفّ الشخصيّ والصورة وبدايةُ المشروع وأهدافُ الأشرطة) يُحفظ للعضو في مجلّده
    ‏/app/data/users/u<رقمه>/ — والمالكُ على مساراته القديمة حرفاً.
  · والوصولُ **بالقائمة البيضاء**: ما لم يُذكر هنا يُردّ على العضو (403) — صقرٌ ومكتبةٌ وذكاءٌ ونسخٌ احتياطيّ ومجدولٌ وتلغرام
    وأدواتُ التشخيص، وكلُّ نقطةٍ تُضاف غداً حتى تُفتح له بقرار. فالمنسيُّ مغلقٌ لا مفتوح.
"""
from __future__ import annotations

import os

API_PREFIX = "/api/v1"

# مجموعاتٌ كاملة: بياناتُ المحفظة كلُّها في قاعدة العضو
MEMBER_GROUPS = frozenset({
    "portfolio", "portfolios", "companies", "holdings", "transactions", "installments", "cash", "dividends",
    "bonus", "goals", "notes", "allocation", "liquidity", "notifications",
    # ‏D995: تنبيهاتُ السعر واشتراكاتُ إشعار الجوال — في مجلّده هو (‏alerts.json · ‏push_subs.json)
    "alerts",
    # ‏D887 (المالك 2026-12-03: «أضف قسمَ التقارير لبقيّة الحسابات»): تقاريرُ المحفظة تُحسب من قاعدته وحدها (لا نموذجَ ولا ملفَّ مشترك)
    "reports",
})
# من الإعدادات: ما يخصّه وحده (ملفّاتُه في مجلّده)
MEMBER_SETTINGS = frozenset({"layout", "profile", "avatar", "server-time", "project-start"})
MEMBER_AUTH = frozenset({"me", "change-password", "email"})   # ‏D892: بريدُه وتأكيدُه
# من السوق: القراءةُ العامّة وقائمةُ المتابعة والرسوم — لا صقرَ ولا توصياتِ الخيارات ولا الذكاءَ ولا الكواشف؛
# و‏D885: التقريرُ اليوميّ من مكتب الأبحاث — تقريرُ السوق وحده يُعطى له (‏market.py · _report_for)، وكتابتُه للمالك وحده
MEMBER_MARKET = frozenset({
    "research-desk",
    "history", "frames", "company", "financials", "dividends", "ownership", "overview", "movers", "screener", "summary",
    "news", "events-market", "forecasts", "quarter-report", "quarter-reports", "tasi-stars", "official-names",
    "event-detail", "fair-value-models", "material-events", "corp-events", "health", "announcement-text", "directory",
    "live-board", "sectors", "drawings", "events", "economic-news", "feedstock", "results", "watchlist", "recommendations",
    "fair-value-coverage", "ipo-sectors", "ipo-value", "depth", "special-deals", "fx", "saudi-directory",
    "symbol-search", "sessions", "live", "options", "econ-events", "logo", "stream",
    # ‏D935: صقرُ العضو السعوديّ — دفترُه وحده (‏saqr_mirror)؛ وصقرُ المالك (‏saqr) مغلقٌ عليه كما كان
    "saqr-mine",
})

# ‏D934 (المالك 2026-12-05: «الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء بدل أن يكون كلٌّ منفرداً»): عقلٌ واحد —
# ما يُحسب مرّةً للسوق يقرؤه العضو: فرصُ زخم السوق (مخزَّنةٌ كلَّ ساعة) ورأيُ الذكاء في الشركة (مخزَّنٌ لكلّ رمزٍ يوماً، من أرقام
# التطبيق وملفّات الشركة الرسميّة وفريق الأبحاث — لا مكتبةَ المالك ولا محفظتَه). وحالةُ المزوّد وتقريرُ المحفظة وتقييمُها له وحده.
# ‏D936: وتحليلُ «محفظتي» لكلّ حسابٍ من محفظته هو — تقييمُها ومخاطرُها ورؤيةُ شركاتها — ومخزنُه بمفتاح الحساب (‏ai_content._tp)
# فلا يقرأ أحدٌ تحليلَ محفظةِ غيره، وحدٌّ يوميٌّ لما يُكتب له بالذكاء (‏MEMBER_PORTFOLIO_AI_PER_DAY). وحالةُ المزوّد وتقريرُ المحفظة للمالك.
MEMBER_AI = frozenset({"opportunities", "stock-opinion", "evaluation", "risk", "portfolio-insight"})


def member_allowed(path: str) -> bool:
    """مسارُ الطلب (بلا معاملات) ⇒ هل يصل إليه العضو؟ الأصلُ الرفض."""
    p = path or ""
    if p.startswith(API_PREFIX):
        p = p[len(API_PREFIX):]
    parts = [x for x in p.split("/") if x]
    if not parts or ".." in parts:
        return False
    head, sub = parts[0], (parts[1] if len(parts) > 1 else "")
    if head in MEMBER_GROUPS:
        return True
    if head == "settings":
        return sub in MEMBER_SETTINGS
    if head == "auth":
        return sub in MEMBER_AUTH
    if head == "market":
        return sub in MEMBER_MARKET
    if head == "ai":
        return sub in MEMBER_AI
    # ‏D942: ويدجتُ الآيفون — رمزُه في قاعدته هو (إنشاءٌ وإلغاءٌ وحال)
    if head == "widget":
        return sub == "token"
    return False


def _data_root() -> str:
    return "/app/data" if os.path.isdir("/app/data") else os.getcwd()


def member_uid() -> int | None:
    """رقمُ العضو صاحب الطلب — أو None للمالك والمهامّ الخلفيّة."""
    from app.core.database import db_route
    return db_route()


def user_path(default_path: str) -> str:
    """مسارُ ملفٍّ شخصيّ: للمالك كما كان حرفاً، وللعضو في مجلّده باسم الملفّ نفسِه."""
    uid = member_uid()
    if not uid:
        return default_path
    return os.path.join(_data_root(), "users", f"u{int(uid)}", os.path.basename(default_path))


def tenant_prefix() -> str:
    """بادئةُ مفاتيح المخازن المشتركة التي تُكتب بأرقام المحافظ — رقمُ محفظة العضو (يبدأ من 1 في قاعدته) يساوي رقمَ محفظة
    المالك، فبلا بادئةٍ يقرأ كلٌّ منهما علامةَ الآخر. والمالكُ بلا بادئة: مفاتيحُه كما كانت حرفاً."""
    uid = member_uid()
    return "" if not uid else f"u{int(uid)}:"


def member_json(name: str) -> dict:
    """ملفٌّ صغيرٌ في مجلّد العضو (رسومُ الشارت) — يُحذف بحذف المجلّد، فلا يبقى له أثرٌ في مخازن المالك."""
    import json
    try:
        with open(user_path(os.path.join(_data_root(), name)), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_member_json(name: str, data: dict) -> None:
    import json
    p = user_path(os.path.join(_data_root(), name))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, p)
