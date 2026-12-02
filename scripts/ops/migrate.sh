#!/usr/bin/env bash
# ══ النقلُ إلى الخادم الجديد على Lightsail (D874) — يُشغَّل على الخادم القديم ══
# المالك 2026-12-02: «ب، لأنّي أثق بأمازون أكثر» · «لنبدأ حبّةً حبّة حتى نكون سليمين بلا أخطاء — لا تعتمد عليّ فلستُ خبيراً».
# فالنقلُ من خادمٍ إلى خادمٍ مباشرةً بمفتاحٍ خاصٍّ بالنقل (لا يمرّ سرٌّ عبر أحد)، على مراحلَ تُقاس كلٌّ منها:
#   prep      ← مفتاحُ النقل (يُنشأ مرّةً هنا) وعنوانُ خروج هذا الخادم وجردُ ما سيُنقل — لا يمسّ التطبيق
#   push      ← نسخةٌ كاملةٌ إلى الجديد وهو في وضع التجربة (لا جدولةَ ولا تلغرام)، والقديمُ يعمل كما هو
#   cutover   ← بأمر المالك: يقف القديم، ثمّ آخرُ نسخة، ثمّ يعمل الجديدُ كاملاً ومعه النسخُ الليليّ. وإن تعثّر شيءٌ قبل
#               أن يعمل الجديد عاد القديمُ كما كان — تلقائيّاً
#   rollback  ← رجوعٌ إلى القديم يدويّاً (والجديدُ يعود إلى وضع التجربة) — وما كُتب على الجديد بعد التحويل لا يعود معه
# ما يُنقل: الشيفرةُ من GitHub نفسِه، وصورُ الحاويات كما تعمل هنا، وكلُّ ما في مجلّد التطبيق خارج GitHub (‏.env والبياناتُ
# والمخازن والمكتبة والإعدادات) — يُجرد من git نفسِه لا من قائمةٍ تُنسى — وقاعدةُ البيانات بنسخةٍ تُطابَق بصمتُها ثمّ صفوفُها.
set -euo pipefail
MODE="${1:-}"
NEW="${SP_NEW_HOST:-54.166.50.98}"
NEW_USER="${SP_NEW_USER:-ubuntu}"
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
RROOT="${SP_REMOTE_ROOT:-Smart-Portfolio}"            # على الجديد — نسبةً إلى مجلّد مستخدمه
KEY="${SP_MIGRATE_KEY:-$HOME/.ssh/sp_migrate}"
KH="${SP_KNOWN_HOSTS:-$HOME/.ssh/known_hosts}"
BR="${SP_BRANCH:-${GITHUB_REF_NAME:-claude/sharp-tesla-dwc2xg}}"
SSHC="ssh -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=$KH -o ConnectTimeout=15 -o ServerAliveInterval=30 ${SP_SSH_EXTRA:-}"
SUDO=""
if [ -z "${SP_TEST:-}" ] && sudo -n true 2>/dev/null; then SUDO="sudo -n"; fi
STEP="البدء"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/spm.XXXXXX")"
# نفسُ عدّ النسخ الاحتياطيّ (‏backup.sh) — والحارسُ يُلزم التطابق
COUNT_SQL="SELECT table_name || '|' || (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
# ‏D874 (المالك: «الأرقامُ ليست ثابتةً لأنّ السوقَ مفتوح — تأكّد أنت من التطابق الكامل»): بصمةُ محتوى كلّ جدولٍ صفّاً صفّاً لا عددُه —
# رقمٌ واحدٌ يختلف في معاملةٍ أو كمّيةٍ أو تكلفةٍ يغيّرها. والطرفان على صورة postgres نفسِها فنصُّ الصفّ واحد
HASH_SQL="SELECT table_name || '|' || (xpath('/row/h/text()', query_to_xml(format('select md5(coalesce(string_agg(t::text, chr(10) order by t::text), chr(48))) as h from %I.%I t', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
# وجدولٌ يختلف يُقرأ عموداً عموداً: أيُّ أعمدته تختلف (آخرُ سعرٍ وقيمةٌ سوقيّةٌ يحدّثها كلُّ خادمٍ من السوق) وأيُّها لا (الكمّيةُ والتكلفة) —
# ‏@T@ اسمُ جدولٍ يُتحقّق من حروفه قبل أن يوضع
COL_SQL="SELECT column_name || '|' || (xpath('/row/h/text()', query_to_xml(format('select md5(coalesce(string_agg(v, chr(10) order by v), chr(48))) as h from (select coalesce(%I::text, chr(1)) as v from public.%I) s', column_name, table_name), false, true, '')))[1]::text FROM information_schema.columns WHERE table_schema = 'public' AND table_name = '@T@' ORDER BY 1"

R() { $SSHC "$NEW_USER@$NEW" "$@"; }
RS() { R "bash $RROOT/scripts/ops/migrate_remote.sh $*"; }
psql_q() { docker exec sp_postgres sh -c 'psql -qAt -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"' sh "$1"; }

# ما في مجلّد التطبيق خارج GitHub — مجرودٌ من git نفسِه (المتجاهَلُ وغيرُ المتتبَّع)، بلا ما يُبنى من جديد أو يُعاد.
# مفصولاً بالصفر لا بالسطر: أسماءُ المكتبة عربيةٌ وقد تحمل مسافات، وgit يقتبس غيرَ اللاتينيّ في مخرجه السطريّ فلا يجده rsync
entries() {
  local G=(git -c safe.directory='*' -C "$ROOT" ls-files -z --others --directory --no-empty-directory)
  { $SUDO "${G[@]}" --ignored --exclude-standard; $SUDO "${G[@]}" --exclude-standard; } | sort -zu \
    | { grep -zvE '(^|/)(node_modules|__pycache__|\.pytest_cache|\.mypy_cache|\.venv|venv)(/|$)|^frontend/build/|^logs/|\.pyc$|^\.web_built_tree$' || true; }
}

say() { echo ""; echo "══ $* ══"; }
mask() { sed -E 's#bot[0-9]+:[A-Za-z0-9_-]+#bot***#g; s#://[^/@ ]+@#://***@#g; s#((key|token|password|secret|pass)[A-Za-z_]*[=:] *)[^ &,]+#\1***#Ig; s#[A-Za-z0-9_+/-]{32,}#***#g'; }

reach() {
  STEP="الوصول إلى الخادم الجديد"
  [ -f "$KEY" ] || { echo "✘ لا مفتاحَ نقل — شغّل migrate_prep أوّلاً"; exit 2; }
  R true || { echo "✘ الخادمُ الجديد ($NEW) لا يقبل مفتاحَ النقل بعد — شغّل migrate_trust على الجديد"; exit 2; }
  R "command -v docker >/dev/null && test -d $RROOT/.git" || { echo "✘ الخادمُ الجديد غيرُ مجهَّز — bash boot.sh عليه"; exit 2; }
  echo "• الخادمُ الجديد $NEW يصل ومجهَّز"
}

sync_code() {
  STEP="الشيفرة"
  local here there
  here="$(git -C "$ROOT" rev-parse --short HEAD)"
  there="$(R "git -C $RROOT fetch -q origin '$BR' && git -C $RROOT -c advice.detachedHead=false checkout -q -f --detach FETCH_HEAD && git -C $RROOT rev-parse --short HEAD")"
  echo "• الشيفرة: هنا $here · هناك $there"
  [ "$here" = "$there" ] || echo "  (تختلفان: هذا الخادمُ يُسوّى على الفرع مع كلّ مهمّة — والجديدُ على آخر إيداع)"
}

sync_files() {
  STEP="الملفّات"
  entries > "$WORK/files.0"
  echo "• يُنقل $(tr -cd '\0' < "$WORK/files.0" | wc -c) عنصراً من خارج GitHub — $(cd "$ROOT" && $SUDO xargs -0 -r du -shc < "$WORK/files.0" 2>/dev/null | tail -1 | cut -f1)"
  # بصلاحية المدير طرفاً وطرفاً: ملفّاتٌ يكتبها التطبيقُ من حاويته باسم المدير (‏D871) — والمِلكيّةُ تبقى كما هي
  # ‏--checksum: بالمحتوى لا بالحجم والتاريخ — ملفٌّ تغيّر في الثانية نفسِها بالحجم نفسِه كان يُحسب واحداً فلا يُنقل
  # (قِيس في الحارس مرّةً من ثلاث، وكشفه شرطُ المطابقة الصارم فرفض التحويل — والقراءةُ للمقارنة ثوانٍ على 385 م.ب)
  $SUDO rsync -a -r --checksum --delete --from0 --files-from="$WORK/files.0" -e "$SSHC" --rsync-path="${SP_RSYNC_PATH:-sudo rsync}" \
    "$ROOT/" "$NEW_USER@$NEW:$RROOT/"
  echo "• الملفّاتُ وصلت ($(tr '\0' ' ' < "$WORK/files.0" | cut -c1-200))"
}

sync_images() {
  STEP="صور الحاويات"
  local img lid rid
  for img in $(for c in sp_postgres sp_backend sp_frontend sp_nginx; do docker inspect -f '{{.Config.Image}}' "$c"; done | sort -u); do
    lid="$(docker image inspect -f '{{.Id}}' "$img")"
    rid="$(R "docker image inspect -f '{{.Id}}' '$img' 2>/dev/null" || true)"
    if [ "$lid" = "$rid" ]; then echo "  = $img (موجودةٌ كما هي)"; continue; fi
    docker save "$img" | gzip -1 | R "gunzip | docker load" | tail -1 | sed 's/^/  /'
    rid="$(R "docker image inspect -f '{{.Id}}' '$img'")"
    [ "$lid" = "$rid" ] || { echo "✘ الصورةُ $img وصلت مختلفة"; exit 1; }
  done
}

sync_db() {
  STEP="قاعدة البيانات"
  docker exec sp_postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$WORK/db.dump"
  [ -s "$WORK/db.dump" ] || { echo "✘ نسخةُ القاعدة فارغة"; exit 1; }
  psql_q "$COUNT_SQL" > "$WORK/old.txt"
  psql_q "$HASH_SQL" > "$WORK/old.h"
  local mine theirs
  mine="$(sha256sum "$WORK/db.dump" | cut -d' ' -f1)"
  R "mkdir -p sp-migrate"
  # ‏--ignore-times: نسختان بالحجم نفسِه وفي الثانية نفسِها يحسبهما rsync واحدةً فلا ينقل — قاسه الحارسُ (‏migrate_d874 ٥ج) وكشفته البصمة
  rsync -a --ignore-times -e "$SSHC" "$WORK/db.dump" "$NEW_USER@$NEW:sp-migrate/db.dump"
  theirs="$(RS sha)"
  [ "$mine" = "$theirs" ] || { echo "✘ نسخةُ القاعدة وصلت ببصمةٍ مختلفة"; exit 1; }
  echo "• نسخةُ القاعدة وصلت ($(du -h "$WORK/db.dump" | cut -f1)) وبصمتُها مطابقة"
  RS restore
}

# صفوفُ كلّ جدولٍ وبصمةُ محتواه هنا وهناك — وفي التحويل يُشترط التطابقُ التامّ في الجداول كلّها (القديمُ واقفٌ فلا يكتب)
compare() {
  STEP="مطابقة الصفوف والمحتوى"
  local strict="$1"
  RS counts > "$WORK/new.txt"
  RS hashes > "$WORK/new.h"
  python3 - "$WORK" "$strict" <<'PY'
import sys
W, strict = sys.argv[1], sys.argv[2] == "1"
def load(n):
    return dict(l.strip().split("|", 1) for l in open(f"{W}/{n}", encoding="utf-8") if "|" in l)
old, new, oh, nh = load("old.txt"), load("new.txt"), load("old.h"), load("new.h")
diff = [(t, old.get(t), new.get(t)) for t in sorted(set(old) | set(new)) if old.get(t) != new.get(t)]
hdiff = [t for t in sorted(set(oh) | set(nh)) if oh.get(t) != nh.get(t)]
print(f"• الجداول: هنا {len(old)} · هناك {len(new)} · متطابقةُ الصفوف {sum(1 for t in old if new.get(t) == old[t])}"
      f" · متطابقةُ المحتوى {sum(1 for t in oh if nh.get(t) == oh[t])}")
for t, a, b in diff[:20]:
    print(f"  ≠ {t}: هنا {a} · هناك {b}")
if hdiff and not diff:
    print("  ≠ المحتوى: " + " · ".join(hdiff[:20]))
if not old or any(t not in new for t in old):
    sys.exit("✘ الصفوفُ لا تتطابق")
if strict and diff:
    sys.exit("✘ الصفوفُ لا تتطابق")
if strict and (hdiff or not oh):
    sys.exit("✘ المحتوى لا يتطابق: " + " · ".join(hdiff[:20]))
PY
}

# الملفّاتُ بمحتواها (‏--checksum) — في التحويل لا يُقبل ملفٌّ واحدٌ يختلف
files_diff() {
  entries > "$WORK/files.0"
  $SUDO rsync -a -r --delete --from0 --files-from="$WORK/files.0" --dry-run --checksum --itemize-changes -e "$SSHC" \
    --rsync-path="${SP_RSYNC_PATH:-sudo rsync}" "$ROOT/" "$NEW_USER@$NEW:$RROOT/" > "$WORK/changes.txt"
  python3 - "$WORK/changes.txt" "${1:-0}" <<'PY'
import collections, sys
rows = [l.rstrip("\n") for l in open(sys.argv[1], encoding="utf-8", errors="replace")]
# «<f» يُرسَل إلى خادمٍ آخر و«>f» يُستقبل محلّيّاً — قِيس: الدفعُ إلى الجديد يطبع «<f» فلم يُعدّ الملفُّ المختلف
newer = [l.split(" ", 1)[1] for l in rows if l.startswith(("<f", ">f"))]         # هنا يختلف أو ليس هناك
gone = [l.split(" ", 1)[1].strip() for l in rows if l.startswith("*deleting")]   # هناك وليس هنا
by = collections.Counter(p.split("/")[0] for p in newer + gone)
if not newer and not gone:
    print("  ✔ كلُّ الملفّات متطابقةٌ محتوىً")
for top, n in sorted(by.items()):
    print(f"  ≠ {top}: {n} ملفّاً")
for p in newer[:12]:
    print(f"    هنا مختلفٌ أو أحدث: {p}")
for p in gone[:8]:
    print(f"    هناك فقط: {p}")
if sys.argv[2] == "1" and (newer or gone):
    sys.exit("✘ الملفّاتُ لا تتطابق")
PY
}

finish() {
  local rc=$?
  if [ "$rc" -ne 0 ] && [ "${ARMED:-0}" = 1 ]; then
    echo ""
    echo "✘ تعثّر التحويل في خطوة «$STEP» — يعود الخادمُ القديم كما كان، والجديدُ في وضع التجربة"
    # والجديدُ إلى وضع التجربة — فلا يعمل تطبيقان كاملان معاً (جدولتان وبوتان على رمزٍ واحد)
    RS staging >/dev/null 2>&1 || echo "  ⚠ تعذّر إرجاعُ الجديد إلى وضع التجربة — يُوقَف من مشغّله"
    (cd "$ROOT" && docker compose start) || true
    if [ -f "$WORK/cron.before" ]; then crontab "$WORK/cron.before" || true; fi
    curl -s -o /dev/null -m 30 -w "  القديم → %{http_code}\n" http://localhost/api/v1/health || true
  fi
  rm -rf "$WORK"
  exit "$rc"
}
trap finish EXIT

case "$MODE" in
  prep)
    say "مفتاحُ النقل"
    mkdir -p "$(dirname "$KEY")"; chmod 700 "$(dirname "$KEY")"
    [ -f "$KEY" ] || ssh-keygen -q -t ed25519 -N '' -C sp-migrate -f "$KEY"
    echo "العامّ (يُعطى للخادم الجديد): $(cut -d' ' -f1,2 "$KEY.pub")"
    echo "عنوانُ خروج هذا الخادم: $(curl -s -m 10 https://checkip.amazonaws.com || echo غير معروف)"
    say "ما سيُنقل من خارج GitHub"
    (cd "$ROOT" && entries | $SUDO xargs -0 -r du -sh 2>/dev/null) || true
    echo "القاعدة: $(psql_q 'select pg_size_pretty(pg_database_size(current_database()))')"
    echo "الصور:"; for c in sp_postgres sp_backend sp_frontend sp_nginx; do
      i="$(docker inspect -f '{{.Config.Image}}' "$c" 2>/dev/null || echo '?')"
      echo "  $c → $i $(docker image inspect -f '{{.Size}}' "$i" 2>/dev/null | awk '{printf "%.0f م.ب", $1/1048576}')"
    done
    say "خارج مجلّد التطبيق"
    echo "النسخُ الاحتياطيّ: $(ls "$HOME/.sp-backup" 2>/dev/null | tr '\n' ' ') · rclone: $([ -x "$HOME/.local/bin/rclone" ] && echo موجود || echo غائب)"
    # الأوامرُ كاملةً لتُنقل كما هي — وما يشبه سرّاً يُقنَّع (رمزُ بوت · ‎user:pass@‎ · ‎key=‎ · سلسلةٌ طويلة)
    echo "جدولُ المهامّ:"
    crontab -l 2>/dev/null | grep -v '^#' | grep . | mask | sed 's/^/  /' || true
    echo "إعدادُ دوكر: $(cat /etc/docker/daemon.json 2>/dev/null | tr -d '\n' || echo لا يوجد)"
    echo "rsync: $(command -v rsync || echo غائب) · $(docker compose version | head -1)"
    say "الخادمُ الجديد"
    if R true 2>/dev/null; then echo "يقبل مفتاحَ النقل ✔"; else echo "لا يقبله بعد — يُوثَق بمهمّة migrate_trust على الجديد"; fi ;;
  push)
    reach
    say "نسخةٌ كاملةٌ إلى الجديد — وضعُ التجربة (القديمُ يعمل كما هو)"
    sync_code
    sync_files
    sync_images
    sync_db
    compare 0
    STEP="التشغيل للتجربة"
    RS staging
    echo "• من هنا: $(curl -s -o /dev/null -m 20 -w '%{http_code}' "http://$NEW/api/v1/health") ← http://$NEW"
    echo ""
    echo "✔ الخادمُ الجديد يعمل للتجربة على http://$NEW — بلا جدولةٍ ولا تلغرام. القديمُ لم يُمسّ." ;;
  cutover)
    reach
    R "test -f $RROOT/docker-compose.override.yml" || { echo "✘ الجديدُ ليس في وضع التجربة — migrate_push أوّلاً"; exit 2; }
    say "التحويل"
    crontab -l > "$WORK/cron.before" 2>/dev/null || : > "$WORK/cron.before"
    ARMED=1
    STEP="إيقاف القديم"
    bash "$ROOT/scripts/ops/backup_cron.sh" remove
    (cd "$ROOT" && docker compose stop backend frontend nginx)
    echo "• القديمُ واقف (والقاعدةُ تعمل للنسخة الأخيرة)"
    # وخادمُ الجديد (وضعُ التجربة) يقف قبل نقل الملفّات — لا يكتب فيها بعدها، فتُطابَق بايتاً بايتاً
    R "cd $RROOT && docker compose stop backend" >/dev/null 2>&1 || true
    sync_code
    sync_files
    sync_images
    sync_db
    compare 1
    STEP="مطابقة الملفّات"
    files_diff 1
    STEP="تشغيل الجديد كاملاً"
    RS live
    ARMED=0                                                   # الجديدُ يعمل كاملاً — ما بعده لا يُرجع القديم
    say "النسخُ الليليّ على الجديد"
    if [ -d "$HOME/.sp-backup" ]; then
      R "mkdir -p .local/bin .sp-backup && chmod 700 .sp-backup"
      rsync -a -e "$SSHC" "$HOME/.sp-backup/" "$NEW_USER@$NEW:.sp-backup/" \
        && rsync -a -e "$SSHC" "$HOME/.local/bin/rclone" "$NEW_USER@$NEW:.local/bin/rclone" \
        && R "bash $RROOT/scripts/ops/backup_cron.sh" \
        || echo "⚠ لم يكتمل إعدادُ النسخ الليليّ على الجديد — يُعاد بمهمّة backup_setup عليه"
    fi
    say "مهامُّ الجدول الأخرى"
    # كلُّ ما في جدول القديم ينتقل كما هو (المسارُ نفسُه: المستخدمُ ubuntu في الخادمين) ومعه ما يستدعيه من مجلّد المستخدم —
    # ويُفرَّغ جدولُ القديم بعد حفظه، فلا يعمل على آلةٍ واقفة؛ والرجوعُ يعيده من المحفوظ
    cp "$WORK/cron.before" "$HOME/.sp-crontab-before-migrate"
    REST="$(grep -v '# sp-backup-d868' "$WORK/cron.before" | grep -v '^[[:space:]]*$' || true)"
    if [ -n "$REST" ]; then
      for f in $(printf '%s\n' "$REST" | grep -v '^#' | grep -oE "$HOME/[A-Za-z0-9._-]+" | sort -u); do
        if [ -f "$f" ]; then rsync -a -e "$SSHC" "$f" "$NEW_USER@$NEW:$(basename "$f")" && echo "  نُقل: ~/$(basename "$f")"; fi
      done
      printf '%s\n' "$REST" | RS cron_add || echo "⚠ لم تُنقل مهامُّ الجدول — تُضاف يدويّاً"
    fi
    printf '' | crontab -
    echo "• جدولُ القديم فارغ (محفوظٌ في ~/.sp-crontab-before-migrate)"
    (cd "$ROOT" && docker compose stop db) || true
    echo ""
    echo "✔ حُوِّل التطبيقُ إلى الخادم الجديد: http://$NEW — والقديمُ واقفٌ بحاوياته وبياناته كما هي (يُشغَّل بـmigrate_rollback)" ;;
  rollback)
    say "الرجوعُ إلى القديم"
    if R true 2>/dev/null; then
      RS staging || true
      R "bash $RROOT/scripts/ops/backup_cron.sh remove" || true
    else
      echo "⚠ الجديدُ لا يصل — أوقف تطبيقَه من مشغّله (‏health) قبل الاعتماد على القديم"
    fi
    (cd "$ROOT" && docker compose up -d --no-build)
    if [ -s "$HOME/.sp-crontab-before-migrate" ]; then
      crontab "$HOME/.sp-crontab-before-migrate"; echo "• عاد جدولُ مهامّ القديم كما كان"
    else
      bash "$ROOT/scripts/ops/backup_cron.sh"
    fi
    curl -s -o /dev/null -m 60 -w "• القديم → %{http_code}\n" http://localhost/api/v1/health || true
    echo "✔ القديمُ يعمل — وما كُتب على الجديد بعد التحويل لم يعد معه" ;;
  verify)
    # قراءةٌ فقط في الطرفين: لا يُنقل شيءٌ ولا يُشغَّل شيءٌ ولا يُوقَف
    reach
    say "قاعدةُ البيانات — بصمةُ محتوى كلّ جدولٍ هنا وهناك"
    psql_q "$COUNT_SQL" > "$WORK/old.txt"
    psql_q "$HASH_SQL" > "$WORK/old.h"
    RS counts > "$WORK/new.txt"
    RS hashes > "$WORK/new.h"
    python3 - "$WORK" <<'PY'
import sys
W = sys.argv[1]
def load(n):
    return dict(l.strip().split("|", 1) for l in open(f"{W}/{n}", encoding="utf-8") if "|" in l)
oc, nc, oh, nh = load("old.txt"), load("new.txt"), load("old.h"), load("new.h")
tables = sorted(set(oh) | set(nh))
same = [t for t in tables if oh.get(t) is not None and nh.get(t) == oh.get(t)]
for t in tables:
    if t in same:
        print(f"  ✔ {t} · {oc.get(t)} صفّاً — المحتوى متطابق")
    else:
        print(f"  ≠ {t} · هنا {oc.get(t)} صفّاً · هناك {nc.get(t)} صفّاً — المحتوى يختلف")
print(f"• {len(same)} جدولاً متطابقاً محتوىً من {len(tables)}")
with open(f"{W}/diff_tables", "w", encoding="utf-8") as f:
    f.write("".join(t + "\n" for t in tables if t not in same))
PY
    # الجدولُ المختلفُ عموداً عموداً — أيُّ أعمدته تختلف وأيُّها متطابق
    while IFS= read -r t; do
      [[ "$t" =~ ^[a-z_][a-z0-9_]*$ ]] || continue
      psql_q "${COL_SQL//@T@/$t}" > "$WORK/c.old"
      RS colhashes "$t" < /dev/null > "$WORK/c.new"            # ‏ssh يقرأ مدخلَه — فلا يبتلع بقيّةَ قائمة الجداول
      python3 - "$WORK/c.old" "$WORK/c.new" "$t" <<'PY'
import sys
def load(p):
    return dict(l.strip().split("|", 1) for l in open(p, encoding="utf-8") if "|" in l)
o, n, t = load(sys.argv[1]), load(sys.argv[2]), sys.argv[3]
d = [c for c in sorted(set(o) | set(n)) if o.get(c) != n.get(c)]
s = [c for c in sorted(o) if n.get(c) == o[c]]
print(f"  {t}: يختلف في {len(d)} عموداً من {len(set(o) | set(n))} ← " + (" · ".join(d) or "لا شيء"))
print(f"    متطابق: " + " · ".join(s))
PY
    done < "$WORK/diff_tables"
    say "الملفّات — ما يختلف بين الخادمين (بالمحتوى لا بالتاريخ)"
    files_diff 0
    ;;
  list)
    entries | tr '\0' '\n' ;;
  *)
    echo "استعمال: migrate.sh prep|push|verify|cutover|rollback"; exit 2 ;;
esac
