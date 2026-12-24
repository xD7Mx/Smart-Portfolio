"""
Core application settings loaded from environment variables.
All sensitive values come from .env — never hardcoded.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Smart Portfolio"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "production"
    SECRET_KEY: str = "change_this"
    DEBUG: bool = False
    # وسم النسخة: A للأساسية، B للنسخة الثانية… يظهر في الرقم التسلسلي بتبويب «حول».
    SP_COPY: str = "A"

    # Database
    DATABASE_URL: str = "postgresql://sp_user:password@db:5432/smart_portfolio"

    # AI
    AI_PROVIDER: str = "gemini"
    # "gemini-flash-latest" (the rolling alias, chosen previously to survive
    # model retirements) silently started pointing at "gemini-3.5-flash" —
    # a newer preview model whose free tier is only 20 requests/DAY, not the
    # ~1,500/day a stable Flash release gets. Every AI feature quietly fell
    # back to its rule-based text almost all day, every day, with no visible
    # error (confirmed live: the key itself is valid — a real call returns
    # RESOURCE_EXHAUSTED quota 20/day for that specific model, not an auth
    # error). "gemini-2.5-flash" then also 404'd live ("no longer available
    # to new users" — this account is new). "gemini-3.1-flash-lite" is the
    # current stable (non-preview, non-"-latest") Lite release, confirmed
    # present in this project's real /v1beta/models listing — Lite tiers
    # get a materially higher free-tier RPD than the full-size model of the
    # same generation. Re-verify against aistudio.google.com's rate-limits
    # page occasionally, since even a stable name can eventually retire —
    # just not get silently swapped for a stingier one overnight like the
    # rolling "-latest" alias does.
    AI_MODEL: str = "gemini-3.1-flash-lite"
    # ‏D797: نماذجُ احتياطيةٌ مفصولةٌ بفواصل لما يُنتظر بالثانية (تحليلُ الرسم) — قِيس 2026-11-24: الأساسيُّ يردّ «503 high demand» مرّتين في دقيقة.
    # والأسماءُ تُقاس قبل أن تُكتب هنا (scripts/audit/ai_models_door.py) — لا تُخمَّن. قِيس على الخادم 2026-11-24: ‏gemini-3-flash-preview
    # ‏200 في 0.7 و0.6 ثانية، و‏gemini-flash-lite-latest ‏200 في 0.6 و0.5؛ و‏gemini-2.5-flash(-lite) ‏404 (متقاعد) و‏gemini-flash-latest ‏503 ثمّ انقطاع.
    AI_MODEL_FALLBACKS: str = "gemini-3-flash-preview,gemini-flash-lite-latest"
    AI_API_KEY: Optional[str] = None
    AI_TEMPERATURE: float = 0.3
    AI_MAX_TOKENS: int = 4096
    AI_MEMORY_ENABLED: bool = True
    AI_ANALYSIS_SCHEDULE: str = "daily"

    # Market Data
    PRIMARY_MARKET_PROVIDER: str = "yahoo_finance"
    SECONDARY_MARKET_PROVIDER: str = "sahmak"
    YAHOO_FINANCE_ENABLED: bool = True
    SAHMAK_API_KEY: Optional[str] = None
    SAHMAK_BASE_URL: str = "https://app.sahmk.sa/api/v1"
    # ══ «سهمك» موقوف (بأمر المالك · D510) ══ «نعتمد على تداول ثم أرقام، لا
    # نحتاجه». كان يُنادى من مسارات احتياطٍ منسيّة (مزوّدُ السعر، الفترات
    # المالية، الشعار، الشرعية) فبلغ نصفَ حصّته اليومية. مفتاحٌ واحدٌ يُطفئه كلَّه.
    SAHMAK_ENABLED: bool = False

    # Per-provider daily request caps (free-tier safe; override in .env)
    # Sahmak/Gemini caps mirror a real vendor-enforced free-tier quota — Yahoo
    # doesn't have one (it's an unofficial, undocumented endpoint with no
    # published daily limit), so this is a self-imposed safety valve, not a
    # real vendor cap. Yahoo's actual risk is unofficial-endpoint request-rate
    # blocking, which this count does nothing to prevent by itself; that's
    # instead managed by keeping the market-wide movers scan at an hourly
    # cadence during trading hours (see scheduler.py) rather than a tight
    # 15-min interval, which would risk that block for the whole site.
    # ‎100,000 كان سقفاً اسمياً لا يحدّ شيئاً — وياهو ردّ ‎429 فعلاً قبل
    # بلوغه بكثير. و‎5000 بأمر المالك: يتّسع لمسحٍ كاملٍ للسوق مرّاتٍ في
    # اليوم ويبقى حدّاً يُبلَغ فيُنبَّه، لا رقماً زخرفياً.
    YAHOO_DAILY_LIMIT: int = 5_000
    SAHMAK_DAILY_LIMIT: int = 90     # free plan is 100/day — 10 kept as safety buffer
    GEMINI_DAILY_LIMIT: int = 1450  # free tier is 1500/day — 50 kept as safety buffer
    MARKET_UPDATE_INTERVAL_MINUTES: int = 15
    DAILY_API_LIMIT: int = 500

    # Telegram
    TELEGRAM_ENABLED: bool = False
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None
    TELEGRAM_BOT_USERNAME: Optional[str] = None

    # Portfolio
    DEFAULT_CURRENCY: str = "SAR"
    DEFAULT_INSTALLMENTS: int = 5
    PORTFOLIO_MODE: str = "BUILD"

    # Backup
    BACKUP_ENABLED: bool = True
    BACKUP_FREQUENCY: str = "daily"
    BACKUP_RETENTION_DAYS: int = 30
    BACKUP_LOCATION: str = "/app/backups"

    # Security
    JWT_SECRET: str = "change_this_jwt_secret"
    # صلاحية الجلسة. الافتراضي ٣٠ يوماً لا يوماً واحداً: إجبار المالك على إدخال
    # كلمته كل صباح لا يمنع مهاجماً (التوكن المسروق يُستعمل خلال دقائق لا أيام)،
    # وإنما يُعوّده على كتابتها مراراً — فتُكتب بسرعةٍ وفي أماكن غير آمنة. وما
    # يُسقط الجلسة حقاً متاحٌ وفوري: تغيير كلمة المرور أو «إنهاء كل الجلسات».
    # قابلة للضبط من .env عبر JWT_EXPIRE_MINUTES.
    JWT_EXPIRE_MINUTES: int = 43200
    APP_PASSWORD: str = "change_this_password"
    # ‏D878: اسمُ دخول المالك عند إنشاء حسابه أوّل مرّة (لا يُغيّر حساباً قائماً)
    OWNER_USERNAME: str = "d7m"

    # ‏D892: البريدُ الصادر (‏Amazon SES · SMTP) — يُكتب في .env بمهمّة mail_setup من أسرار GitHub ولا يُكتب في المستودع،
    # وسقوفُه تحمي التكلفة (المالك: «نريد وضعَ حدٍّ لها حتى لا يستغلّها أحد») — ‏services/mailer.py
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    MAIL_FROM: Optional[str] = None
    PUBLIC_URL: str = "https://mahfazati.org"
    MAIL_DAILY_CAP: int = 50
    MAIL_MONTHLY_CAP: int = 1000

    # ‏D1064: وسيطُ بوّابة IBKR للحساب التجريبيّ (‏docker/ibgw) — يُكتب رمزُه في .env بمهمّة ibkr_setup، وبلا رمزٍ «غير مربوط»
    IBKR_BRIDGE_URL: str = "http://ibgw:4010"
    IBKR_BRIDGE_TOKEN: Optional[str] = None
    IBKR_MODE: str = "paper"                    # ‏D1101: ‏live متى رُبط الحسابُ الأساسيّ (تكتبه المهمّةُ نفسُها)
    IBKR_LIVE_QUOTES: str = "no"                # ‏D1159: ‏yes متى وُجد اشتراكُ أسعار العقود اللحظيّة على الحساب — وبلاه لا تُعدّ قراءةٌ لحظيّةً ولو قالها النوعُ (قيمتُه الأولى في المكتبة 1)
    IBKR_LIVE_ORDERS: str = "no"                # ‏D1101: ‏yes متى فتح المالكُ أوامرَه عليه — وإلا فهو للقراءة
    COMPOSE_PROFILES: Optional[str] = None   # ‏D1064: يُقرأ من .env نفسِه (‏ibkr) — مفتاحٌ معروفٌ لا زائد

    # Scheduler
    SCHEDULER_ENABLED: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
