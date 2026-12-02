#!/usr/bin/env bash
# ══ النسخُ الاحتياطيُّ الليليُّ إلى قوقل درايف (D868) ══
# المالك 2026-12-02: «أخاف أن يغلق أمازون أو Hetzner حسابي فجأةً فيضيع مشروعي — ما الحلّ؟ لديّ قوقل درايف».
# الشيفرةُ محفوظةٌ في GitHub؛ وما على الخادم وحدَه يُنسخ هنا كلَّ ليلة: قاعدةُ بيانات المحفظة (معاملاتُ المالك وأرقامُه)،
# وملفّاتُ الحالة والتقارير والمكتبة. يُضغط ويُشفَّر بكلمة سرّ المالك (‏AES-256 · ‏gpg) ويُرفع إلى مجلدٍ في درايفه
# لا يرى التطبيقُ من الدرايف غيرَ ما أنشأه هو (‏rclone · نطاقُ drive.file).
#   · لا يُنسخ ملفُّ المفاتيح (‏.env) ولا تُطبع كلمةُ السرّ ولا رمزُ الدرايف ولا رمزُ البوت — الخطُّ الأحمر الرابع.
#   · ولا يبدأ والخادمُ مختنق: بوّابةُ الذاكرة (‏D716) أوّلاً، ويُعاد المحاولةُ مرّتين بعد عشر دقائق.
#   · ويُحتفظ بآخر سبعة أيام (‏D874)، وبنسخة اليوم الأوّل من كلّ شهرٍ سنةً كاملة (‏backup_keep.py).
#   · وتصل المالكَ رسالةٌ من البوت: نجحت بحجمها، أو تعذّرت وفي أيّ خطوة.
#     bash scripts/ops/backup.sh
set -euo pipefail
umask 077
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
CONF="${SP_BACKUP_CONF:-$HOME/.sp-backup}"
RCLONE="${SP_RCLONE:-$HOME/.local/bin/rclone}"
REMOTE="${SP_BACKUP_REMOTE:-spdrive:نسخ المحفظة الذكية}"
DAY="$(TZ=Asia/Riyadh date +%F)"
NAME="sp-$DAY.tar.gpg"
STEP="البدء"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/spb.XXXXXX")"

# عدُّ صفوف كلّ جدول — يُحفظ مع النسخة فتقارنه الاستعادةُ التجريبية (‏backup_drill.sh)
COUNT_SQL="SELECT table_name || '|' || (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"

dump_db() {
  if [ -n "${SP_TEST_PGURL:-}" ]; then pg_dump -Fc "$SP_TEST_PGURL"
  else docker exec sp_postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc'; fi
}
dump_member() {   # ‏D879: قاعدةُ حسابٍ آخر باسمها — في الخادم نفسِه
  if [ -n "${SP_TEST_PGURL:-}" ]; then pg_dump -Fc "${SP_TEST_PGURL/\/$MAIN_DB\?//$1?}"
  else docker exec sp_postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$1" -Fc' sh "$1"; fi
}
psql_m() {   # ‏D880: استعلامٌ في قاعدة حسابٍ باسمها — لعدّ صفوفها لحظةَ النسخ
  if [ -n "${SP_TEST_PGURL:-}" ]; then psql -qAt "${SP_TEST_PGURL/\/$MAIN_DB\?//$1?}" -c "$2"
  else docker exec sp_postgres sh -c 'psql -qAt -U "$POSTGRES_USER" -d "$1" -c "$2"' sh "$1" "$2"; fi
}
list_dump() {
  if [ -n "${SP_TEST_PGURL:-}" ]; then pg_restore -l "$1"
  else docker exec -i sp_postgres pg_restore -l < "$1"; fi
}
psql_q() {
  if [ -n "${SP_TEST_PGURL:-}" ]; then psql -qAt "$SP_TEST_PGURL" -c "$1"
  else docker exec sp_postgres sh -c 'psql -qAt -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"' sh "$1"; fi
}
envval() {   # قيمةٌ من ملفّ الإعدادات — تُقرأ لتُستعمل، ولا تُطبع
  grep -E "^$1=" "$ROOT/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' \r" || true
}
notify() {   # رسالةٌ من البوت إلى المالك — والرمزُ يُمرَّر إلى curl من مدخله لا في سطر الأمر
  [ -n "${SP_NO_NOTIFY:-}" ] && return 0
  local tok chat
  tok="$(envval TELEGRAM_BOT_TOKEN)"; chat="$(envval TELEGRAM_CHAT_ID)"
  [ -n "$tok" ] && [ -n "$chat" ] || return 0
  printf 'url = "https://api.telegram.org/bot%s/sendMessage"\n' "$tok" \
    | curl -s -m 20 -o /dev/null -K - --data-urlencode "chat_id=$chat" --data-urlencode "text=$1" || true
}
human() { awk -v b="$1" 'BEGIN { split("B KB MB GB", u); i = 1; while (b >= 1024 && i < 4) { b /= 1024; i++ }; f = (i == 1) ? "%d %s" : "%.1f %s"; printf f, b, u[i] }'; }
finish() {
  local rc=$?
  rm -rf "$WORK"
  if [ "$rc" -ne 0 ]; then
    echo "✘ تعذّر النسخ الاحتياطيّ ($DAY) — الخطوة: $STEP"
    notify "⚠️ تعذّر النسخُ الاحتياطيّ الليلة ($DAY) — في خطوة «$STEP». بياناتُك على الخادم سليمة، وسأحاول الليلةَ القادمة."
  fi
  exit "$rc"
}
trap finish EXIT

[ -s "$CONF/pass" ] || { STEP="كلمة السرّ"; echo "✘ لا كلمةَ سرٍّ للنسخ في $CONF — شغّل backup_setup أوّلاً"; exit 2; }
command -v gpg >/dev/null || { STEP="أداة التشفير"; echo "✘ gpg غيرُ مثبّت"; exit 2; }

STEP="الذاكرة"
if [ -z "${SP_TEST_PGURL:-}" ]; then
  for i in 1 2 3; do
    bash "$ROOT/scripts/ops/mem_gate.sh" 200 "النسخ الاحتياطي" 300 && break
    [ "$i" -eq 3 ] && exit 1
    sleep 600
  done
fi

STEP="قاعدة البيانات"
dump_db > "$WORK/db.dump"
[ -s "$WORK/db.dump" ] || exit 1
list_dump "$WORK/db.dump" > /dev/null                         # النسخةُ مقروءةٌ لأداة الاستعادة نفسِها
psql_q "$COUNT_SQL" > "$WORK/counts.txt"
TABLES="$(grep -c . "$WORK/counts.txt" || true)"

STEP="قواعد الحسابات"
# ‏D879 (المالك 2026-12-02: «مع دعم النسخ الاحتياطي»): لكلّ حسابٍ آخر قاعدتُه ‎<الأصليّة>_u<رقم>‎ — تُنسخ كلُّها معها في الملفّ
# نفسِه المشفَّر، وكلٌّ منها يُفحص بأداة الاستعادة. فإن تعذّرت واحدةٌ فشلت الليلةُ كلُّها وبُلّغ المالك — لا نسخةَ ناقصةً بصمت.
MAIN_DB="$(psql_q "SELECT current_database()")"
mkdir -p "$WORK/members"
MEMBERS=0
for m in $(psql_q "SELECT datname FROM pg_database WHERE datname ~ ('^' || current_database() || '_u[0-9]+\$') ORDER BY 1"); do
  dump_member "$m" > "$WORK/members/$m.dump"
  [ -s "$WORK/members/$m.dump" ] || exit 1
  list_dump "$WORK/members/$m.dump" > /dev/null
  psql_m "$m" "$COUNT_SQL" > "$WORK/members/$m.counts"            # ‏D880: تقارنه الاستعادةُ التجريبيةُ صفّاً بصفّ
  MEMBERS=$((MEMBERS + 1))
done

STEP="الملفّات"
PARTS=()
# ‏D873 (قِيس على الخادم): الحاويةُ تربط ‏./data بـ‎/app/data‎ — فيه مخزنُ الحالة (‏lastgood.json) وتخطيطُ الصفحات والمكتبة — و‏./config
for p in data storage config backend/data; do [ -e "$ROOT/$p" ] && PARTS+=("$p"); done
# ‏cache_store ذاكرةٌ مؤقّتةٌ تُعاد من مصادرها، وperf سجلُّ قياس، وlogos شعاراتٌ تُجلب من جديد — والباقي حالةٌ لا تُستعاد إلا من هنا
# ‏D871 (قِيس على الخادم): ملفّاتٌ يكتبها التطبيقُ من حاويته باسم المدير (‏usage_counts.json …) لا يقرؤها مستخدمُ الخادم — فتُقرأ
# بصلاحية المدير (‏sudo بلا كلمة سرّ)، والمخرَجُ يكتبه هذا السكربتُ نفسُه بإعادة التوجيه فيملكه هو
SUDO=""
if [ -z "${SP_TEST_PGURL:-}" ] && sudo -n true 2>/dev/null; then SUDO="sudo -n"; fi
$SUDO tar -C "$ROOT" -czf - --exclude='storage/cache_store.json*' --exclude='storage/perf' --exclude='storage/logos' \
  --exclude='*.tmp' --exclude='*.lock' --exclude='.env' --exclude='*.env' "${PARTS[@]}" > "$WORK/files.tgz"

STEP="التشفير"
{
  echo "date=$DAY"
  echo "commit=$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo -)"
  echo "db_bytes=$(stat -c %s "$WORK/db.dump")"
  echo "files_bytes=$(stat -c %s "$WORK/files.tgz")"
  echo "tables=$TABLES"
  echo "members=$MEMBERS"
} > "$WORK/manifest.txt"
tar -C "$WORK" -cf - manifest.txt counts.txt db.dump files.tgz members \
  | gpg --batch --yes --quiet --pinentry-mode loopback --passphrase-file "$CONF/pass" \
        --symmetric --cipher-algo AES256 -o "$WORK/$NAME"
# فكُّ ما شُفِّر قبل رفعه — نسخةٌ لا تُفتح ليست نسخة
# ‏D872 (قِيس على الخادم): «… | tar -tf - | grep -q» مع pipefail يفشل حين تخرج grep عند أوّل تطابقٍ فيُكسر أنبوبُ tar — فالقائمةُ إلى ملفّ
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$CONF/pass" -d "$WORK/$NAME" | tar -tf - > "$WORK/inner.txt"
grep -qx db.dump "$WORK/inner.txt"
SIZE="$(stat -c %s "$WORK/$NAME")"

STEP="الرفع إلى قوقل درايف"
"$RCLONE" --config "$CONF/rclone.conf" copyto "$WORK/$NAME" "$REMOTE/$NAME" --retries 3 --low-level-retries 5
UP="$("$RCLONE" --config "$CONF/rclone.conf" lsf "$REMOTE" --files-only --format sp --separator '|' | awk -F'|' -v n="$NAME" '$2 == n { print $1 }')"
[ "$UP" = "$SIZE" ] || { echo "✘ الحجمُ في الدرايف ($UP) لا يطابق المحلّيّ ($SIZE)"; exit 1; }

STEP="تنظيف القديم"
"$RCLONE" --config "$CONF/rclone.conf" lsf "$REMOTE" --files-only \
  | python3 "$ROOT/scripts/ops/backup_keep.py" "$DAY" \
  | while IFS= read -r old; do
      [[ "$old" =~ ^sp-[0-9]{4}-[0-9]{2}-[0-9]{2}\.tar\.gpg$ ]] || continue
      "$RCLONE" --config "$CONF/rclone.conf" deletefile "$REMOTE/$old" && echo "  حُذفت نسخةٌ قديمة: $old"
    done
KEPT="$("$RCLONE" --config "$CONF/rclone.conf" lsf "$REMOTE" --files-only | grep -cE '^sp-[0-9]{4}-[0-9]{2}-[0-9]{2}\.tar\.gpg$' || true)"

STEP="الإبلاغ"
echo "✔ $NAME · $(human "$SIZE") · قاعدةُ البيانات $(human "$(stat -c %s "$WORK/db.dump")") بـ$TABLES جدولاً · وقواعدُ الحسابات $MEMBERS · الملفّات $(human "$(stat -c %s "$WORK/files.tgz")") · في الدرايف $KEPT نسخة"
notify "✅ نُسخت المحفظة الذكية إلى قوقل درايف — $DAY · الحجم $(human "$SIZE") · في المجلد $KEPT نسخة"
