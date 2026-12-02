#!/usr/bin/env bash
# ══ موعدُ النسخ الليليّ في جدول مستخدم الخادم — 04:20 بتوقيت الرياض (D868 · D874) ══
# كان جزءاً من ‏backup_setup.sh؛ وفُصل حين احتاجه النقلُ إلى الخادم الجديد (‏D874): يُنقل إعدادُ الدرايف كما هو، ويُعاد الموعدُ هناك
# ويُزال من القديم — فلا تنسخ آلتان الليلةَ نفسَها. سطرٌ واحدٌ بعلامته، لا يتكرّر مهما أُعيد.
#     bash scripts/ops/backup_cron.sh           ← يضع الموعد
#     bash scripts/ops/backup_cron.sh remove    ← يزيله (والباقي من الجدول كما هو)
set -euo pipefail
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
CONF="${SP_BACKUP_CONF:-$HOME/.sp-backup}"
KEEP="$(crontab -l 2>/dev/null | grep -v '# sp-backup-d868' || true)"
if [ "${1:-}" = remove ]; then
  printf '%s\n' "$KEEP" | sed '/^$/d' | crontab -
  echo "• أُزيل موعدُ النسخ الليليّ من جدول هذا الخادم"
  exit 0
fi
# الدقيقةُ والساعةُ بتوقيت الخادم المحلّيّ أيّاً كانت منطقتُه
HM="$(python3 -c "
from datetime import datetime, time, date
from zoneinfo import ZoneInfo
t = datetime.combine(date.today(), time(4, 20), ZoneInfo('Asia/Riyadh')).astimezone()
print(t.minute, t.hour)")"
LINE="$HM * * * bash $ROOT/scripts/ops/backup.sh >> $CONF/backup.log 2>&1 # sp-backup-d868"
{ printf '%s\n' "$KEEP" | sed '/^$/d'; echo "$LINE"; } | crontab -
echo "• الموعدُ الليليّ: $(crontab -l | grep -c 'sp-backup-d868') سطرٌ في جدول الخادم — الدقيقة والساعة بتوقيته المحلّيّ ($(date +%Z)): $HM"
