#!/usr/bin/env bash
# ══ ‏D892: البريدُ الصادر (‏Amazon SES · SMTP) — من سرَّي GitHub إلى .env الخادم، بلا طباعة سرّ ══
# المالك 2026-12-03: «اجعلها من أمازون». ينشئ المالكُ «SMTP credentials» في SES ويضعهما سرَّين في GitHub
# (‏SES_SMTP_USER · SES_SMTP_PASSWORD) — ولا يمرّان في المحادثة. وهنا يُكتبان في .env (بنسخةٍ قبلها، والملفُّ 600) ومعهما
# المضيفُ والمرسِل، ثمّ يُعاد إنشاءُ الخادم ليقرأها (‏env_file لا يُقرأ بإعادة التشغيل)، ثمّ يُتحقّق من الدخول إلى SES بلا إرسال.
# والسقوفُ (50 في اليوم · 1000 في الشهر) في الشفرة — ‏services/mailer.py.
#     SES_SMTP_USER=… SES_SMTP_PASSWORD=… bash scripts/ops/mail_setup.sh [region]
set -u
cd "$(dirname "$0")/../.." || exit 2
REGION="${1:-us-east-1}"
case "$REGION" in ""|*[!a-z0-9-]*) echo "✘ منطقةٌ غيرُ مقبولة: [$REGION]"; exit 2 ;; esac
if [ -z "${SES_SMTP_USER:-}" ] || [ -z "${SES_SMTP_PASSWORD:-}" ]; then
  echo "✘ السرّان غائبان في GitHub (SES_SMTP_USER · SES_SMTP_PASSWORD) — لا يُكتب شيء"; exit 1
fi
[ -f .env ] || { echo "✘ لا ملفَّ .env في جذر التطبيق"; exit 1; }
BK=".env.bak-$(date -u +%Y%m%d%H%M)"
cp -p .env "$BK" && chmod 600 "$BK" || { echo "✘ تعذّرت النسخةُ قبل التعديل — لا يُكتب شيء"; exit 1; }
SMTP_HOST="email-smtp.${REGION}.amazonaws.com" python3 - <<'PY' || { echo "✘ تعذّرت الكتابة — .env كما كان"; cp -p "$BK" .env; exit 1; }
import os, re
keys = {"SMTP_HOST": os.environ["SMTP_HOST"], "SMTP_PORT": "587", "SMTP_USER": os.environ["SES_SMTP_USER"],
        "SMTP_PASSWORD": os.environ["SES_SMTP_PASSWORD"], "MAIL_FROM": "no-reply@mahfazati.org",   # ‏D901: عنوانٌ مجرّد — والاسمُ من الشفرة
        "PUBLIC_URL": "https://mahfazati.org"}
out, seen = [], set()
for line in open(".env", encoding="utf-8").read().splitlines():
    m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=", line)
    if m and m.group(1) in keys:
        out.append(f"{m.group(1)}={keys[m.group(1)]}")
        seen.add(m.group(1))
    else:
        out.append(line)
out += [f"{k}={v}" for k, v in keys.items() if k not in seen]
open(".env", "w", encoding="utf-8").write("\n".join(out) + "\n")
os.chmod(".env", 0o600)
print("• كُتبت في .env:", " · ".join(keys))
PY
echo "• نسخةُ .env قبل التعديل: $BK"
docker compose up -d --no-deps --force-recreate backend 2>&1 | tail -2
docker exec sp_nginx nginx -s reload >/dev/null 2>&1 || echo "  ⚠ تعذّر إعادةُ تحميل nginx — يُراجَع إن ردّ 502"
ok=0
for _ in $(seq 1 48); do
  curl -fsS -m 10 -o /dev/null http://127.0.0.1:8000/api/v1/health && { ok=1; break; }
  sleep 5
done
[ "$ok" = 1 ] || { echo "✘ لم يصحّ الخادمُ بعد إعادة إنشائه — يُراجَع (مهمّة health)"; exit 1; }
docker exec -i sp_backend python - <<'PY'
import smtplib, ssl
from app.core.config import settings as s
from app.services import mailer
print("• البريدُ الصادر مهيّأ:", "نعم" if mailer.configured() else "لا", "· السقوف:", s.MAIL_DAILY_CAP, "في اليوم ·", s.MAIL_MONTHLY_CAP, "في الشهر")
name, addr = mailer._sender()                                     # ‏D901: المرسِلُ كما سيخرج — لا كما كُتب
print("• المرسِل:", addr, "· باسم:", name)
if addr != "no-reply@mahfazati.org":
    print("✘ المرسِلُ ليس no-reply@mahfazati.org — يُراجَع MAIL_FROM في .env"); raise SystemExit(1)
try:
    with smtplib.SMTP(s.SMTP_HOST, int(s.SMTP_PORT), timeout=20) as c:
        c.ehlo(); c.starttls(context=ssl.create_default_context()); c.ehlo(); c.login(s.SMTP_USER, s.SMTP_PASSWORD)
    print("✔ الدخولُ إلى خادم بريد أمازون سليم — ولم تُرسَل رسالة")
except Exception as e:
    print(f"✘ تعذّر الدخولُ إلى خادم البريد: {type(e).__name__} — تُراجَع بيانات SMTP في GitHub أو منطقةُ SES")
    raise SystemExit(1)
PY
