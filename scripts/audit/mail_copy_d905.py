#!/usr/bin/env python3
"""حارسُ D905 — رسائلُ البريد باحترافية الشركات (المالك 2026-12-03: «تبريرٌ زائدٌ أنّ البريدَ للاستعادة وحدها وهو يصلح للدخول —
كونوا محترفين كالشركات العالمية»، و«صورةُ الإيميل ليست بشعار التطبيق»).

  ١ رأسُ كلّ رسالةٍ شعارُ التطبيق من موقعه (‏PUBLIC_URL/icons/icon-192.png — والملفُّ موجودٌ في الواجهة) واسمُه
  ٢ لا جملةَ تشرح غرضَ البريد («ليصلك عليه رابطُ الاستعادة…»): جملةٌ تقول ما حدث، وزرٌّ يقول ما يفعل
  ٣ مدّةُ الرابط المكتوبةُ هي مدّتُه في الشفرة (‏auth_tokens.TTL): التأكيدُ 48 ساعة، والاستعادةُ ساعةٌ ولمرّةٍ واحدة
  ٤ النصُّ البديل (بلا HTML) يحمل الجملةَ والرابطَ والسطرَ الأخير؛ والقيمُ المُدرجة مُهرَّبة

    python3 scripts/audit/mail_copy_d905.py
"""
import os
import pathlib
import re
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d905_")          # ‏D160: مخزنُ الحالة مؤقّتٌ قبل أيّ استيرادٍ من app
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("PUBLIC_URL", "https://mahfazati.org")
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.core import auth_tokens as AT  # noqa: E402
from app.services import mailer  # noqa: E402

url = "https://mahfazati.org/auth/verify?token=abc<x>"
vs, vt, vh = mailer.verify_message(url)
rs, rt, rh = mailer.reset_message(url.replace("verify", "reset"))
logo = mailer._logo()

check(logo.endswith("/icons/icon-192.png") and (ROOT / "frontend/public/icons/icon-192.png").exists()
      and all(f'<img src="{logo}"' in h and f'alt="{mailer.BRAND}"' in h for h in (vh, rh)) and all(mailer.BRAND in h for h in (vh, rh)),
      "١ رأسُ الرسالتين شعارُ التطبيق من موقعه واسمُه — والأيقونةُ موجودةٌ في الواجهة", logo)

just = re.compile(r"ليصلك|رابطُ الاستعادة إن نسيت|إن نسيت كلمة|للاستعادة فقط|يصل إليه رابط")
check(not any(just.search(x) for x in (vs, vt, vh, rs, rt, rh))
      and "تأكيد البريد الإلكتروني" in vh and "إعادة تعيين كلمة المرور" in rh and "تلقّينا طلباً" in rt and "أكّد أن هذا البريد لك" in vt,
      "٢ لا جملةَ تشرح غرضَ البريد — جملةٌ تقول ما حدث وزرٌّ يقول ما يفعل", f"{vs} · {rs}")

check(AT.TTL["verify"] == 48 * 3600 and "48 ساعة" in vt and AT.TTL["reset"] == 3600 and "خلال ساعة" in rt and "مرةً واحدة" in rt,
      "٣ مدّةُ الرابط المكتوبةُ هي مدّتُه في الشفرة — التأكيدُ 48 ساعة، والاستعادةُ ساعةٌ ولمرّةٍ واحدة", str(AT.TTL))

check(url in vt and "<x>" not in vh and "&lt;x&gt;" in vh and vt.count("\n\n") == 2 and rt.count("\n\n") == 2,
      "٤ النصُّ البديل يحمل الجملةَ والرابطَ والسطرَ الأخير، والقيمُ المُدرجةُ في HTML مُهرَّبة")

sys.exit(fail)
