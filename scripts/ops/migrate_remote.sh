#!/usr/bin/env bash
# ══ الطرفُ الجديدُ من النقل إلى Lightsail (D874) — يُشغَّل على الخادم الجديد ══
# يستدعيه ‏migrate.sh من الخادم القديم عبر SSH، ومهمّتا ‏migrate_trust وmigrate_finish من مشغّل GitHub على الجديد نفسِه.
#   trust "<IP> <ssh-ed25519 …>"  ← يقبل مفتاحَ النقل من عنوان القديم وحدَه (بلا تمريرِ منافذ ولا وكيل) — ومفاتيحُ الخادم الأخرى كما هي
#   untrust                       ← يُزيله بعد اطمئنان المالك
#   sha                           ← بصمةُ نسخة القاعدة التي وصلت
#   restore                       ← القاعدةُ تُفرَّغ وتُستعاد من النسخة كما هي (‏--no-owner · --no-privileges كالاستعادة التجريبية D868)
#   counts · hashes · colhashes T ← صفوفُ كلّ جدولٍ وبصمةُ محتواه، وبصمةُ كلّ عمودٍ في جدولٍ واحد — تُقارن بالقديم
#   cron_add                      ← أسطرُ جدول المهامّ من المدخل تُضاف بلا تكرار
#   staging                       ← يعمل التطبيقُ للتجربة: بلا جدولةٍ ولا تلغرام (لا تتكرّر رسائلُ صقر ولا أوامرُه والقديمُ حيّ)
#   live                          ← يعمل كاملاً: يُزال ملفُّ وضع التجربة
set -euo pipefail
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
OVR="$ROOT/docker-compose.override.yml"
DUMP="${SP_DUMP:-$HOME/sp-migrate/db.dump}"
AK="${SP_AUTH_KEYS:-$HOME/.ssh/authorized_keys}"
TAG="sp-migrate"
# نفسُ عدّ النسخ الاحتياطيّ (‏backup.sh) — والحارسُ يُلزم التطابق
COUNT_SQL="SELECT table_name || '|' || (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
HASH_SQL="SELECT table_name || '|' || (xpath('/row/h/text()', query_to_xml(format('select md5(coalesce(string_agg(t::text, chr(10) order by t::text), chr(48))) as h from %I.%I t', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
COL_SQL="SELECT column_name || '|' || (xpath('/row/h/text()', query_to_xml(format('select md5(coalesce(string_agg(v, chr(10) order by v), chr(48))) as h from (select coalesce(%I::text, chr(1)) as v from public.%I) s', column_name, table_name), false, true, '')))[1]::text FROM information_schema.columns WHERE table_schema = 'public' AND table_name = '@T@' ORDER BY 1"

psql_q() { docker exec sp_postgres sh -c 'psql -qAt -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"' sh "$1"; }

db_up() {
  docker compose up -d --no-build db >/dev/null
  for _ in $(seq 1 60); do
    docker exec sp_postgres sh -c 'pg_isready -q -U "$POSTGRES_USER" -d postgres' >/dev/null 2>&1 && return 0
    sleep 2
  done
  echo "✘ قاعدةُ البيانات لم تقم على الخادم الجديد"; return 1
}

health() {
  for _ in $(seq 1 60); do
    if curl -sf -m 5 -o /dev/null http://localhost/api/v1/health; then echo "• التطبيقُ على الخادم الجديد يردّ"; return 0; fi
    sleep 5
  done
  echo "✘ التطبيقُ على الخادم الجديد لم يردّ بعد خمس دقائق"; return 1
}

case "${1:-}" in
  trust)
    IN="${2:-}"
    re='^([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}) (ssh-ed25519 [A-Za-z0-9+/]{68})( [A-Za-z0-9@._-]{1,40})?$'
    [[ "$IN" =~ $re ]] || { echo "✘ صيغةٌ غيرُ مقبولة — «العنوان ssh-ed25519 المفتاح»"; exit 2; }
    IP="${BASH_REMATCH[1]}"; K="${BASH_REMATCH[2]}"
    mkdir -p "$(dirname "$AK")"; chmod 700 "$(dirname "$AK")"; touch "$AK"
    { grep -v " $TAG\$" "$AK" || true; echo "from=\"$IP\",no-agent-forwarding,no-X11-forwarding,no-port-forwarding $K $TAG"; } > "$AK.new"
    chmod 600 "$AK.new"; mv "$AK.new" "$AK"
    echo "• الخادمُ الجديد يقبل مفتاحَ النقل من $IP وحدَه — والمفاتيحُ الأخرى: $(grep -vc " $TAG\$" "$AK" || true)" ;;
  untrust)
    [ -f "$AK" ] || { echo "• لا مفاتيح"; exit 0; }
    { grep -v " $TAG\$" "$AK" || true; } > "$AK.new"; chmod 600 "$AK.new"; mv "$AK.new" "$AK"
    echo "• أُزيل مفتاحُ النقل — الباقي: $(grep -c . "$AK" || true)" ;;
  sha)
    sha256sum "$DUMP" | cut -d' ' -f1 ;;
  restore)
    cd "$ROOT"
    [ -s "$DUMP" ] || { echo "✘ لم تصل نسخةُ القاعدة"; exit 1; }
    [ -s .env ] || { echo "✘ ملفُّ الإعدادات لم يصل"; exit 1; }
    docker compose stop backend >/dev/null 2>&1 || true            # لا اتّصالَ يمسك القاعدةَ وهي تُفرَّغ
    db_up
    docker exec sp_postgres sh -c 'dropdb -U "$POSTGRES_USER" --if-exists --force "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
    docker exec -i sp_postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-privileges' < "$DUMP"
    echo "• استُعيدت القاعدةُ على الخادم الجديد ($(du -h "$DUMP" | cut -f1))" ;;
  counts)
    cd "$ROOT"; psql_q "$COUNT_SQL" ;;
  hashes)
    cd "$ROOT"; psql_q "$HASH_SQL" ;;
  colhashes)
    T="${2:-}"
    [[ "$T" =~ ^[a-z_][a-z0-9_]*$ ]] || { echo "✘ اسمُ جدولٍ غيرُ مقبول"; exit 2; }
    cd "$ROOT"; psql_q "${COL_SQL//@T@/$T}" ;;
  cron_add)
    # أسطرُ جدول القديم من المدخل تُضاف إلى جدول هذا الخادم — بلا تكرار، والموجودُ كما هو
    cur="$(crontab -l 2>/dev/null || true)"          # يُقرأ الجدولُ كاملاً قبل أن يُكتب
    { printf '%s\n' "$cur"; cat; } | awk 'NF && !seen[$0]++' | crontab -
    echo "• جدولُ مهامّ الجديد: $(crontab -l | grep -vc '^#') سطراً" ;;
  staging)
    cd "$ROOT"
    cat > "$OVR" <<'YML'
# ‏D874 — وضعُ التجربة على الخادم الجديد: لا جدولةَ ولا تلغرام حتى يُحوَّل إليه. يُزيله «migrate_remote.sh live» وحده.
services:
  backend:
    environment:
      - SCHEDULER_ENABLED=false
      - TELEGRAM_ENABLED=false
YML
    docker compose up -d --no-build
    health ;;
  live)
    cd "$ROOT"
    rm -f "$OVR"
    docker compose up -d --no-build
    health
    echo "• الجدولة: $(docker exec sp_backend sh -c 'echo ${SCHEDULER_ENABLED:-true}') · تلغرام: $(docker exec sp_backend sh -c 'echo ${TELEGRAM_ENABLED:-false}')" ;;
  *)
    echo "استعمال: migrate_remote.sh trust|untrust|sha|restore|counts|hashes|colhashes|cron_add|staging|live"; exit 2 ;;
esac
