#!/usr/bin/env bash
# ══ إعدادُ النسخ الاحتياطيّ إلى قوقل درايف — مرّةً واحدة (D868) ══
# يُشغَّل من مهمّة ‏backup_setup وحدها، والسرّان يصلانه من أسرار GitHub (‏GDRIVE_TOKEN · BACKUP_PASSPHRASE) في البيئة —
# لا في سطر أمرٍ ولا في سجلّ: يُكتبان في ملفّين لا يقرؤهما إلا مستخدمُ الخادم (‏600)، ولا يُطبع منهما حرف.
#   ١ أداةُ الرفع (‏rclone) في ‎~/.local/bin‎ إن غابت — بلا صلاحيات مدير.
#   ٢ إعدادُ الدرايف بنطاق ‏drive.file: لا يرى التطبيقُ من درايف المالك إلا ما أنشأه هو.
#   ٣ موعدٌ ليليّ في جدول مستخدم الخادم: 04:20 بتوقيت الرياض — بين مهامّ التطبيق الليلية لا فوقها.
#   ٤ ثمّ نسخةٌ الآن، فاستعادةٌ تجريبيةٌ منها.
set -euo pipefail
umask 077
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
CONF="${SP_BACKUP_CONF:-$HOME/.sp-backup}"
BIN="$HOME/.local/bin"
mkdir -p "$CONF" "$BIN"
chmod 700 "$CONF"

[ -n "${GDRIVE_TOKEN:-}" ] || { echo "✘ ينقص سرُّ GDRIVE_TOKEN في إعدادات GitHub"; exit 2; }
[ -n "${BACKUP_PASSPHRASE:-}" ] || { echo "✘ ينقص سرُّ BACKUP_PASSPHRASE في إعدادات GitHub"; exit 2; }
[ "${#BACKUP_PASSPHRASE}" -ge 10 ] || { echo "✘ كلمةُ سرّ النسخ أقصرُ من عشرة أحرف — اختر أطول"; exit 2; }
command -v gpg >/dev/null || { echo "✘ gpg غيرُ مثبّت على الخادم"; exit 2; }

# ١ أداةُ الرفع
if [ ! -x "$BIN/rclone" ]; then
  case "$(uname -m)" in x86_64) A=amd64 ;; aarch64|arm64) A=arm64 ;; *) echo "✘ معماريةٌ غيرُ معروفة: $(uname -m)"; exit 2 ;; esac
  T="$(mktemp -d)"
  curl -fsSL -m 180 -o "$T/r.zip" "https://downloads.rclone.org/rclone-current-linux-$A.zip" \
    || curl -fsSL -m 180 -o "$T/r.zip" "https://github.com/rclone/rclone/releases/download/v1.68.2/rclone-v1.68.2-linux-$A.zip"
  python3 - "$T/r.zip" "$BIN/rclone" <<'PY'
import shutil, sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
m = next(n for n in z.namelist() if n.endswith("/rclone"))
with z.open(m) as src, open(sys.argv[2], "wb") as dst:              # تدفّقاً لا دفعةً — الخادمُ ضيّقُ الذاكرة
    shutil.copyfileobj(src, dst, 1 << 20)
PY
  chmod 700 "$BIN/rclone"; rm -rf "$T"
fi
echo "• أداةُ الرفع: $("$BIN/rclone" version | head -1)"

# ٢ إعدادُ الدرايف — الرمزُ يُنظَّف ممّا قد يُنسخ معه (سطورُ العلامات والمسافات) ويُتحقّق أنه رمزٌ صالح، ثمّ يُكتب ولا يُطبع
python3 - "$CONF/rclone.conf" <<'PY'
import base64, json, os, re, sys
raw = os.environ["GDRIVE_TOKEN"]


def as_json(s):
    try:
        return json.loads(s)
    except Exception:                                              # noqa: BLE001
        return None


# ‏rclone authorize يطبع الرمزَ بإحدى صيغتين: نصَّ JSON بين { و}، أو (في إصداراته الحديثة) سطراً مرمَّزاً بـbase64 فيه {"token": "…"}
tok = None
i, j = raw.find("{"), raw.rfind("}")
if i >= 0 and j > i:
    tok = as_json(raw[i:j + 1])
if tok is None:
    for blob in sorted(re.findall(r"[A-Za-z0-9_+/=-]{40,}", raw), key=len, reverse=True):
        pad = blob + "=" * (-len(blob) % 4)
        for dec in (base64.urlsafe_b64decode, base64.b64decode):
            try:
                tok = as_json(dec(pad).decode("utf-8"))
            except Exception:                                      # noqa: BLE001
                tok = None
            if tok is not None:
                break
        if tok is not None:
            break
if isinstance(tok, dict) and "refresh_token" not in tok and "token" in tok:
    tok = as_json(tok["token"]) if isinstance(tok["token"], str) else tok["token"]
if not isinstance(tok, dict) or not tok.get("refresh_token"):
    sys.exit("✘ رمزُ الدرايف غيرُ مقروء — أعد الخطوة ٣ (rclone authorize … | clip) وضعه في GDRIVE_TOKEN من جديد")
with open(sys.argv[1], "w", encoding="utf-8") as f:
    f.write("[spdrive]\ntype = drive\nscope = drive.file\ntoken = " + json.dumps(tok, separators=(",", ":")) + "\n")
os.chmod(sys.argv[1], 0o600)
print("• إعدادُ الدرايف كُتب (نطاقُه drive.file — ما ينشئه التطبيقُ وحده)")
PY
printf '%s' "$BACKUP_PASSPHRASE" > "$CONF/pass"
chmod 600 "$CONF/pass"
"$BIN/rclone" --config "$CONF/rclone.conf" mkdir "spdrive:نسخ المحفظة الذكية"
echo "• المجلدُ في الدرايف جاهز: «نسخ المحفظة الذكية»"

# ٣ الموعدُ الليليّ: 04:20 بتوقيت الرياض بساعة الخادم المحلّية أيّاً كانت منطقتُه
HM="$(python3 -c "
from datetime import datetime, time, date
from zoneinfo import ZoneInfo
t = datetime.combine(date.today(), time(4, 20), ZoneInfo('Asia/Riyadh')).astimezone()
print(t.minute, t.hour)")"
LINE="$HM * * * bash $ROOT/scripts/ops/backup.sh >> $CONF/backup.log 2>&1 # sp-backup-d868"
( crontab -l 2>/dev/null | grep -v '# sp-backup-d868' || true; echo "$LINE" ) | crontab -
echo "• الموعدُ الليليّ: $(crontab -l | grep -c 'sp-backup-d868') سطرٌ في جدول الخادم — الدقيقة والساعة بتوقيته المحلّيّ ($(date +%Z)): $HM"

# ٤ نسخةٌ الآن، ثمّ استعادةٌ تجريبيةٌ منها
bash "$ROOT/scripts/ops/backup.sh"
bash "$ROOT/scripts/ops/backup_drill.sh"
