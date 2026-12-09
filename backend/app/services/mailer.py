"""‏D892 — البريدُ الصادر (‏Amazon SES عبر SMTP) تحت سقوفٍ لا يتجاوزها أحد.

المالك 2026-12-03: «اجعلها من أمازون، ونريد وضعَ حدٍّ لها حتى لا يستغلّها أحدٌ ويرفع التكلفةَ عليّ». فلا رسالةَ تخرج إلا
تحت السقوف كلِّها:
  · للموقع كلِّه: ‏MAIL_DAILY_CAP في اليوم (50) و‏MAIL_MONTHLY_CAP في الشهر (1000) — أسوأُ حالٍ نحو 0.10$ شهرياً بسعر SES
  · للعنوان الواحد: 3 في اليوم، وبين الرسالتين 5 دقائق
والعدّادُ في ملفٍّ بجانب auth.json فلا تُصفّره إعادةُ الخادم، ويُحسب عند المحاولة لا عند النجاح (الحدُّ لا يُخترق بفشلٍ متكرّر).
وبلوغُ سقف الموقع يُبلَّغ به المالكُ على تلغرام مرّةً في اليوم. والإرسالُ مشفَّرٌ (‏STARTTLS على 587 أو TLS على 465)، ولا يُكتب
في السجلّ عنوانٌ ولا سرّ.
"""
from __future__ import annotations

import asyncio
import html as _html
import json
import os
import smtplib
import ssl
import threading
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr
from urllib.parse import urlparse

from loguru import logger

from app.core.auth import _PWD_PATH
from app.core.config import settings

PER_ADDRESS_DAY = 3
PER_ADDRESS_GAP = 300
# ‏D995: تنبيهاتُ السعر لصاحب الحساب على بريده المؤكَّد — عدّادٌ مستقلٌّ (لا تستنزف حصّةَ الاستعادة ولا تحجبها) بلا فاصلٍ بينها،
# وسقفا الموقع اليوميُّ والشهريُّ فوقها كما هما
ALERT_PER_ADDRESS_DAY = 10
# ولا تأخذ التنبيهاتُ ما يُحفظ لرسائل الحساب (الاستعادة والتأكيد): تقف دون السقف اليوميّ بخمس عشرة ودون الشهريّ بمئتين
ALERT_RESERVE_DAY = 15
ALERT_RESERVE_MONTH = 200
_PATH = os.path.join(os.path.dirname(_PWD_PATH), "mail_quota.json")
_LOCK = threading.Lock()
BRAND = "المحفظة الذكية"


def _sender() -> tuple[str, str]:
    """‏D901: المرسِلُ من MAIL_FROM لا يتوقّف على قارئ ملفّ البيئة — قِيس: علامتا تنصيصٍ تصلان حرفيّاً فيصير العنوانُ عربيّاً
    ويرفع formataddr استثناءً فلا تخرج رسالة. فتُنزع العلامتان، والعنوانُ لاتينيٌّ فيه @ وإلا no-reply على نطاق PUBLIC_URL،
    والاسمُ المعروض «المحفظة الذكية» ما لم يُسمَّ غيرُه. ‏(الاسم، العنوان)"""
    raw = (settings.MAIL_FROM or "").strip().strip('"').strip("'").strip()
    name, addr = parseaddr(raw)
    if not addr or addr.count("@") != 1 or not addr.isascii() or " " in addr:
        host = urlparse(settings.PUBLIC_URL or "https://mahfazati.org").hostname or "mahfazati.org"
        addr = f"no-reply@{host}"
    return (name or BRAND), addr


def configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD and settings.MAIL_FROM)


def _load() -> dict:
    try:
        with open(_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d: dict) -> None:
    os.makedirs(os.path.dirname(_PATH), exist_ok=True)
    tmp = _PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, _PATH)


def _take(to: str, kind: str = "auth") -> tuple[bool, str]:
    """يحجز مقعداً تحت السقوف كلِّها — أو يقول أيُّها بلغ. ‏(نعم/لا، السبب)"""
    now = time.time()
    day, month = datetime.now(timezone.utc).strftime("%Y-%m-%d"), datetime.now(timezone.utc).strftime("%Y-%m")
    with _LOCK:
        d = _load()
        if d.get("day") != day:
            d.update(day=day, day_n=0, addr={}, alert_addr={}, alerted="")
        if d.get("month") != month:
            d.update(month=month, month_n=0)
        if int(d.get("day_n") or 0) >= int(settings.MAIL_DAILY_CAP):
            return False, "day"
        if int(d.get("month_n") or 0) >= int(settings.MAIL_MONTHLY_CAP):
            return False, "month"
        if kind == "alert" and (int(d.get("day_n") or 0) >= int(settings.MAIL_DAILY_CAP) - ALERT_RESERVE_DAY
                                or int(d.get("month_n") or 0) >= int(settings.MAIL_MONTHLY_CAP) - ALERT_RESERVE_MONTH):
            return False, "reserve"
        bucket = "alert_addr" if kind == "alert" else "addr"
        cap, gap = (ALERT_PER_ADDRESS_DAY, 0) if kind == "alert" else (PER_ADDRESS_DAY, PER_ADDRESS_GAP)
        sent = [t for t in (d.get(bucket) or {}).get(to, []) if now - t < 86400]
        if len(sent) >= cap or (gap and sent and now - max(sent) < gap):
            return False, "address"
        d[bucket] = {**(d.get(bucket) or {}), to: sent + [now]}
        d["day_n"] = int(d.get("day_n") or 0) + 1
        d["month_n"] = int(d.get("month_n") or 0) + 1
        _save(d)
        return True, ""


def usage() -> dict:
    with _LOCK:
        d = _load()
    return {"day": int(d.get("day_n") or 0), "month": int(d.get("month_n") or 0),
            "day_cap": int(settings.MAIL_DAILY_CAP), "month_cap": int(settings.MAIL_MONTHLY_CAP)}


def _alert_once(which: str) -> None:
    """بلوغُ سقف الموقع يُبلَّغ به المالكُ مرّةً في اليوم — والإرسالُ متوقّفٌ حتى يتجدّد السقف."""
    with _LOCK:
        d = _load()
        if d.get("alerted") == which:
            return
        d["alerted"] = which
        _save(d)
    cap = settings.MAIL_DAILY_CAP if which == "day" else settings.MAIL_MONTHLY_CAP
    span = "اليوميّ" if which == "day" else "الشهريّ"

    async def _go():
        try:
            from app.services.saqr_bot import bot
            await bot.send(f"✉️ بلغ البريدُ الصادرُ سقفَه {span} ({cap}) — توقّف الإرسالُ حتى يتجدّد، حمايةً للتكلفة.",
                           keyboard=False)
        except Exception:                                         # noqa: BLE001
            pass
    try:
        asyncio.get_running_loop().create_task(_go())
    except RuntimeError:
        pass


def _smtp_send(msg: EmailMessage) -> None:
    host, port = settings.SMTP_HOST, int(settings.SMTP_PORT or 587)
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=20, context=ctx) as s:
            s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.send_message(msg)
        return
    with smtplib.SMTP(host, port, timeout=20) as s:
        s.ehlo()
        s.starttls(context=ctx)                                   # لا إرسالَ بلا تشفير
        s.ehlo()
        s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        s.send_message(msg)


async def send(to: str, subject: str, text: str, html: str, kind: str = "auth") -> bool:
    """رسالةٌ واحدةٌ تحت السقوف — ‏True إن سُلّمت لخادم البريد. لا يرفع استثناءً ولا يكتب العنوان في السجلّ."""
    to = (to or "").strip().lower()
    if not configured() or "@" not in to:
        return False
    ok, why = _take(to) if kind == "auth" else _take(to, kind)   # رسائلُ الحساب بالاستدعاء نفسِه كما كانت
    if not ok:
        if why in ("day", "month"):
            _alert_once(why)
        logger.info(f"البريد: لم يُرسَل — بلغ السقف ({why})")
        return False
    try:                                                          # ‏D901: البناءُ داخل الحماية — «لا يرفع استثناءً» كما وُعد
        name, addr = _sender()
        msg = EmailMessage()
        msg["From"] = formataddr((name, addr))
        msg["To"] = to
        msg["Subject"] = subject
        msg["Message-ID"] = make_msgid(domain=addr.split("@")[-1])
        msg.set_content(text)
        msg.add_alternative(html, subtype="html")
        await asyncio.to_thread(_smtp_send, msg)
        return True
    except Exception as e:                                        # noqa: BLE001
        logger.warning(f"البريد: تعذّر الإرسال ({type(e).__name__})")
        return False


def public_url() -> str:
    return (settings.PUBLIC_URL or "https://mahfazati.org").rstrip("/")


def alert_html(title: str, body: str, url: str) -> str:
    """‏D995: رسالةُ تنبيه السعر بقالب الرسائل نفسِه — العنوانُ وسطرُه وزرٌّ يفتح الرسم."""
    return _layout(title, body, "افتح الرسم", url, "وصلك هذا لأنّك وضعتَ تنبيهَ سعرٍ على الرسم؛ وتُدار التنبيهاتُ من الرسم نفسِه.")


def link(path: str, token: str) -> str:
    return f"{(settings.PUBLIC_URL or 'https://mahfazati.org').rstrip('/')}{path}?token={token}"


def _logo() -> str:
    """‏D905: شعارُ التطبيق من موقعه نفسِه (أيقونةُ التثبيت) — رأسُ الرسالة كما تبدأ رسائلُ الشركات بشعارها."""
    return f"{(settings.PUBLIC_URL or 'https://mahfazati.org').rstrip('/')}/icons/icon-192.png"


def _layout(title: str, lead: str, button: str, url: str, foot: str) -> str:
    e = _html.escape
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head>
<body style="margin:0;padding:24px;background:#f4f6f8;font-family:Tahoma,Arial,sans-serif;direction:rtl;text-align:right">
<table role="presentation" width="100%" style="max-width:520px;margin:0 auto;background:#ffffff;border-radius:14px;border:1px solid #e3e7ec">
<tr><td style="padding:28px 26px">
<table role="presentation" style="margin-bottom:18px"><tr>
<td style="vertical-align:middle"><img src="{e(_logo())}" width="40" height="40" alt="{e(BRAND)}" style="display:block;border:0;border-radius:10px"></td>
<td style="vertical-align:middle;padding-right:10px;font-size:15px;font-weight:700;color:#121821">{e(BRAND)}</td>
</tr></table>
<h1 style="margin:0 0 12px;font-size:20px;color:#121821">{e(title)}</h1>
<p style="margin:0 0 22px;font-size:15px;line-height:1.8;color:#2c3540">{e(lead)}</p>
<a href="{e(url)}" style="display:inline-block;padding:12px 22px;border-radius:10px;background:#1f6feb;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none">{e(button)}</a>
<p style="margin:22px 0 0;font-size:13px;line-height:1.7;color:#5b6573">{e(foot)}</p>
<p style="margin:14px 0 0;font-size:12px;color:#5b6573;direction:ltr;text-align:left;word-break:break-all">{e(url)}</p>
</td></tr></table></body></html>"""


# ‏D905 (المالك 2026-12-03: «تبريرٌ زائدٌ أنّ البريدَ للاستعادة وحدها وهو يصلح للدخول — كونوا محترفين كالشركات العالمية»):
# جملةٌ تقول ما حدث، وزرٌّ يقول ما يفعل، وسطرٌ بمدّة الرابط وما يفعله من لم يطلبها — بلا شرحٍ لغرض البريد.
def reset_message(url: str) -> tuple[str, str, str]:
    subject = f"إعادة تعيين كلمة المرور — {BRAND}"
    lead = "تلقّينا طلباً لإعادة تعيين كلمة مرور حسابك."
    foot = "ينتهي الرابط خلال ساعة ويُستخدم مرةً واحدة. إن لم تطلب ذلك فتجاهل هذه الرسالة، ولن تتغيّر كلمة مرورك."
    text = f"{lead}\n\n{url}\n\n{foot}"
    return subject, text, _layout("إعادة تعيين كلمة المرور", lead, "إعادة تعيين كلمة المرور", url, foot)


def verify_message(url: str) -> tuple[str, str, str]:
    subject = f"تأكيد البريد الإلكتروني — {BRAND}"
    lead = "لإكمال إعداد حسابك، أكّد أن هذا البريد لك."
    foot = "ينتهي الرابط خلال 48 ساعة. إن لم تطلب ذلك فتجاهل هذه الرسالة."
    text = f"{lead}\n\n{url}\n\n{foot}"
    return subject, text, _layout("تأكيد البريد الإلكتروني", lead, "تأكيد البريد الإلكتروني", url, foot)
