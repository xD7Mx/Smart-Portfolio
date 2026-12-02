#!/usr/bin/env bash
# ══ الاستعادةُ التجريبية من قوقل درايف (D868) ══ — النسخةُ لا تُعدّ نسخةً حتى تُستعاد.
# يُنزل أحدثَ نسخةٍ من الدرايف، ويفكّ تشفيرها بكلمة سرّ المالك، ويستعيد قاعدةَ البيانات في قاعدةٍ **مؤقّتةٍ منفصلة**
# (‏sp_drill) ويقارن صفوفَ كلّ جدولٍ بما عُدَّ لحظةَ النسخ، ويتحقّق أنّ ملفّاتِ الحالة فيها — ثمّ يحذف المؤقّتةَ.
# قاعدةُ البيانات الحيّة لا تُلمس: لا كتابةَ فيها ولا قراءةَ منها هنا.
#     bash scripts/ops/backup_drill.sh
set -euo pipefail
umask 077
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
CONF="${SP_BACKUP_CONF:-$HOME/.sp-backup}"
RCLONE="${SP_RCLONE:-$HOME/.local/bin/rclone}"
REMOTE="${SP_BACKUP_REMOTE:-spdrive:نسخ المحفظة الذكية}"
DRILL=sp_drill
WORK="$(mktemp -d "${TMPDIR:-/tmp}/spd.XXXXXX")"
COUNT_SQL="SELECT table_name || '|' || (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"

drop_drill() {
  if [ -n "${SP_TEST_PGBASE:-}" ]; then dropdb $SP_TEST_PGBASE --if-exists "$DRILL" 2>/dev/null || true; dropdb $SP_TEST_PGBASE --if-exists "${DRILL}_m" 2>/dev/null || true
  else docker exec sp_postgres sh -c 'dropdb -U "$POSTGRES_USER" --if-exists sp_drill; dropdb -U "$POSTGRES_USER" --if-exists sp_drill_m' 2>/dev/null || true; fi
}
trap 'drop_drill; rm -rf "$WORK"' EXIT

LATEST="$("$RCLONE" --config "$CONF/rclone.conf" lsf "$REMOTE" --files-only | grep -E '^sp-[0-9]{4}-[0-9]{2}-[0-9]{2}\.tar\.gpg$' | sort | tail -1 || true)"
[ -n "$LATEST" ] || { echo "✘ لا نسخةَ في الدرايف بعد"; exit 1; }
echo "• أحدثُ نسخة: $LATEST"
"$RCLONE" --config "$CONF/rclone.conf" copyto "$REMOTE/$LATEST" "$WORK/b.gpg"
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$CONF/pass" -d "$WORK/b.gpg" | tar -C "$WORK" -xf -
echo "• فُكّ تشفيرُها:"; sed 's/^/    /' "$WORK/manifest.txt"

n_files="$(tar -tzf "$WORK/files.tgz" | grep -c . || true)"
has_state="$(tar -tzf "$WORK/files.tgz" | grep -cE '(^|/)lastgood\.json$' || true)"
has_env="$(tar -tzf "$WORK/files.tgz" | grep -cE '(^|/)\.env$' || true)"
echo "• الملفّات: $n_files ملفّاً · مخزنُ الحالة (lastgood) $([ "$has_state" -gt 0 ] && echo حاضر || echo غائب) · ملفُّ المفاتيح $([ "$has_env" -eq 0 ] && echo 'ليس فيها (صواب)' || echo 'فيها ✘')"

drop_drill
if [ -n "${SP_TEST_PGBASE:-}" ]; then
  createdb $SP_TEST_PGBASE "$DRILL"
  pg_restore $SP_TEST_PGBASE -d "$DRILL" --no-owner --no-privileges "$WORK/db.dump"
  psql $SP_TEST_PGBASE -d "$DRILL" -qAt -c "$COUNT_SQL" > "$WORK/drill.txt"
else
  docker exec sp_postgres sh -c 'createdb -U "$POSTGRES_USER" sp_drill'
  docker exec -i sp_postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d sp_drill --no-owner --no-privileges' < "$WORK/db.dump"
  docker exec sp_postgres sh -c 'psql -qAt -U "$POSTGRES_USER" -d sp_drill -c "$1"' sh "$COUNT_SQL" > "$WORK/drill.txt"
fi
same="$(comm -12 <(sort "$WORK/counts.txt") <(sort "$WORK/drill.txt") | grep -c . || true)"
total="$(grep -c . "$WORK/counts.txt" || true)"
echo "• قاعدةُ البيانات المستعادة: $same من $total جدولاً تطابق صفوفُه ما عُدَّ لحظةَ النسخ"
diff <(sort "$WORK/counts.txt") <(sort "$WORK/drill.txt") | sed -n 's/^[<>] /    يختلف: /p' | head -10 || true
for t in transactions holdings cash portfolio_snapshots; do
  v="$(grep -E "^$t\|" "$WORK/drill.txt" | cut -d'|' -f2 || true)"
  [ -n "$v" ] && echo "    $t: $v صفّاً"
done
# ‏D880 قواعدُ الحسابات الأخرى: كلٌّ منها تُستعاد في قاعدةٍ مؤقّتةٍ منفصلة (‏sp_drill_m) وتُقارن صفوفُها بما عُدَّ لحظةَ النسخ
m_total=0; m_ok=0
for d in "$WORK"/members/*.dump; do
  [ -e "$d" ] || continue
  m="$(basename "$d" .dump)"; m_total=$((m_total + 1))
  if [ -n "${SP_TEST_PGBASE:-}" ]; then
    dropdb $SP_TEST_PGBASE --if-exists "${DRILL}_m" 2>/dev/null || true
    createdb $SP_TEST_PGBASE "${DRILL}_m"
    pg_restore $SP_TEST_PGBASE -d "${DRILL}_m" --no-owner --no-privileges "$d"
    psql $SP_TEST_PGBASE -d "${DRILL}_m" -qAt -c "$COUNT_SQL" > "$WORK/m.txt"
  else
    docker exec sp_postgres sh -c 'dropdb -U "$POSTGRES_USER" --if-exists sp_drill_m; createdb -U "$POSTGRES_USER" sp_drill_m'
    docker exec -i sp_postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d sp_drill_m --no-owner --no-privileges' < "$d"
    docker exec sp_postgres sh -c 'psql -qAt -U "$POSTGRES_USER" -d sp_drill_m -c "$1"' sh "$COUNT_SQL" > "$WORK/m.txt"
  fi
  if [ -s "$WORK/members/$m.counts" ] && diff -q <(sort "$WORK/members/$m.counts") <(sort "$WORK/m.txt") > /dev/null; then
    m_ok=$((m_ok + 1)); echo "    حسابٌ ($m): يطابق — $(grep -c . "$WORK/m.txt") جدولاً"
  else
    echo "    حسابٌ ($m): لا يطابق ✘"
  fi
done
[ "$m_total" -gt 0 ] && echo "• قواعدُ الحسابات الأخرى: $m_ok من $m_total تُستعاد وتطابق" || echo "• لا قواعدَ حساباتٍ أخرى في هذه النسخة"

[ "$same" -eq "$total" ] && [ "$total" -gt 0 ] && [ "$has_env" -eq 0 ] && [ "$has_state" -gt 0 ] && [ "$m_ok" -eq "$m_total" ] \
  && echo "✔ الاستعادةُ التجريبية نجحت — النسخةُ تُفتح وتُستعاد كاملة" \
  || { echo "✘ الاستعادةُ التجريبية لم تطابق"; exit 1; }
