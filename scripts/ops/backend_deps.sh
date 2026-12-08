#!/usr/bin/env bash
# ══ ‏D896: ترقيةُ تبعيّات الخادم — طبقةٌ فوق الصورة العاملة، وفحصٌ قبل التبديل، ورجوعٌ تلقائيّ ══
# الصورةُ نُقلت من الخادم القديم (‏docker save/load) ودورةُ النشر تعيد الحاويةَ ولا تبنيها — فلم يكن لترقية مكتبةٍ طريق.
# وبناؤها كاملةً من جديد يبدّل معها نظامَ التشغيل وكروميوم وتِسِراكت، وهو أوسعُ ممّا تطلبه ترقيةُ مكتبات بايثون.
# فتُبنى طبقةٌ رقيقةٌ فوق الصورة العاملة نفسِها: ‏pip يثبّت ما في requirements.txt (يغيّر ما اختلف وحده) ويُزال ما حُذف منه؛
# ثمّ تُفحص الصورةُ الجديدة قبل أن تمسّ الخادم (‏pip check · استيرادُ التطبيق · حارسُ D896 بلا قاعدة)، ثمّ تُبدَّل ببوّابة
# صحّة — وإن لم يصحّ الخادمُ خلال المهلة عاد إلى صورته السابقة وحدَه. والسابقةُ محفوظةٌ باسمٍ للرجوع (مهمّة ‎deps_rollback‎).
# ولا تُلمس قاعدةُ البيانات ولا ملفٌّ من ملفّات البيانات: الحاويةُ تُعاد بالربط نفسِه.
#     bash scripts/ops/backend_deps.sh            ترقية
#     bash scripts/ops/backend_deps.sh rollback   رجوعٌ إلى آخر صورةٍ محفوظة
set -u
cd "$(dirname "$0")/../.." || exit 2
C="${SP_CONTAINER:-sp_backend}"
REMOVED="aiohttp python-jose ecdsa"     # ما حُذف من requirements.txt ويُزال من الصورة (‏D896: غيرُ مستعمَل · ‏D966: ‏PyJWT بدلَ ‏jose)
# ‏D973 (قِيس على الخادم 2026-12-08): ‏«compose config --images backend» يطبع معه صورةَ ما يعتمد عليه (‏postgres:16-alpine) — فأخذ
# ‏head -1 اسمَ القاعدة، فوُسمت صورةُ الخادم باسم القاعدة وبقي الخادمُ على صورته. فالاسمُ اسمُ صورة حاوية الخادم نفسِها، ولا يُقبل اسمٌ
# تحمله حاويةٌ أخرى
IMG="$(docker inspect -f '{{.Config.Image}}' "$C" 2>/dev/null || true)"
[ -n "$IMG" ] || { echo "✘ تعذّر اسمُ صورة الخادم — لا يُبدَّل شيء"; exit 1; }
for o in $(docker ps -a --format '{{.Names}}'); do
  [ "$o" = "$C" ] && continue
  [ "$(docker inspect -f '{{.Config.Image}}' "$o" 2>/dev/null)" = "$IMG" ] && { echo "✘ اسمُ الصورة $IMG تحمله $o أيضاً — لا يُبدَّل شيء"; exit 1; }
done

retag() {   # ‏D973: اسمٌ تحمله حاويةٌ ويشير إلى صورةٍ تعمل بها حاويةٌ أخرى (اسمُ القاعدة على صورة الخادم) يعود إلى صورة حاويته —
  # وما يشير إلى صورةٍ أحدثَ لا تعمل بها حاويةٌ أخرى يُترك (الواجهةُ تُحفظ بـ‏docker commit في اسمها، والحاويةُ على صورتها الأولى)
  local c o ref id cur others
  others="$(docker ps -a --format '{{.Names}}')"
  for c in $others; do
    ref="$(docker inspect -f '{{.Config.Image}}' "$c")"; id="$(docker inspect -f '{{.Image}}' "$c")"
    cur="$(docker image inspect -f '{{.Id}}' "$ref" 2>/dev/null || true)"
    [ "$cur" = "$id" ] && continue
    for o in $others; do
      [ "$o" = "$c" ] && continue
      if [ "$(docker inspect -f '{{.Image}}' "$o")" = "$cur" ]; then
        docker tag "$id" "$ref" && echo "  ↺ الاسمُ $ref كان على صورة $o — أُعيد إلى صورة $c العاملة (${id:7:12})"; break
      fi
    done
  done
}

health() {   # ينتظر حتى يصحّ الخادم (فحصُ الحاوية وردُّه هو) أو تنقضي المهلة — 0 إن صحّ
  local n=0 st=""
  while [ "$n" -lt "${1:-48}" ]; do
    st="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$C" 2>/dev/null || echo غائبة)"
    # ‏D975: ‏Docker يفحص كلَّ ‏30ث وبلا مهلةِ إقلاع، فيعلن «unhealthy» قبل أن يكتمل الإقلاعُ (~4 د بالتسخين) ولا يعود «healthy» إلا
    # في الفحص التالي — فالمعيارُ ردُّ الخادم نفسِه مباشرةً ومن وراء nginx، وحالُ Docker تُطبع عند الفشل وحده
    if curl -fsS -m 10 -o /dev/null http://127.0.0.1:8000/api/v1/health \
       && curl -fsS -m 10 -o /dev/null http://localhost/api/v1/health; then return 0; fi     # مباشرةً ومن وراء nginx
    sleep 5; n=$((n + 1))
  done
  echo "  حالُ $C بعد المهلة: $st"; return 1
}

swap_to() {   # يضع الصورةَ تحت اسم الخادم ويعيد إنشاء الحاوية منها (الربطُ والمنافذ كما في docker-compose.yml)
  # ‏--force-recreate: إعادةُ الإنشاء مضمونةٌ ولو لم ترَ compose فرقاً في الإعداد (الاسمُ نفسُه والصورةُ تحته تبدّلت)
  docker tag "$1" "$IMG" && docker compose up -d --no-deps --force-recreate backend 2>&1 | tail -2
  # ‏nginx يحلّ اسمَ ‎backend‎ مرّةً عند تحميل إعداده (‏proxy_pass ثابت) — والحاويةُ المعادُ إنشاؤها قد تأخذ عنواناً آخر فيردّ 502.
  # فيُعاد تحميلُه بلطف (لا قطعَ للاتّصالات القائمة) ليحلّ الاسمَ من جديد.
  docker exec sp_nginx nginx -s reload >/dev/null 2>&1 || echo "  ⚠ تعذّر إعادةُ تحميل nginx — يُراجَع إن ردّ 502"
}

errors() {    # أسطرُ الخطأ وحدها من سجلّ الخادم — وما يشبه سرّاً مُقنَّع
  docker logs --since 6m "$C" 2>&1 | grep -E "Traceback|Error|❌" \
    | sed -E 's#bot[0-9]+:[A-Za-z0-9_-]+#bot***#g; s#://[^/@ ]+@#://***@#g; s#((key|token|password|secret|pass)[A-Za-z_]*[=:] *)[^ &,]+#\1***#Ig' \
    | cut -c1-170 | tail -15
}

if [ "${1:-}" = retag ]; then retag; echo "✔ أسماءُ الصور تطابق ما تعمل به الحاويات"; exit 0; fi

if [ "${1:-}" = inspect ]; then   # ‏D973: قراءةٌ فقط — أيُّ صورةٍ تشغّل كلَّ حاوية، وما يُرجعه اسمُ الصورة، والأوسمةُ المحفوظة
  echo "IMG المحسوب: $IMG"
  echo "compose config --images backend: $(docker compose config --images backend 2>&1 | tr '\n' ' ')"
  for c in $(docker ps -a --format '{{.Names}}'); do
    echo "  $c ← $(docker inspect -f '{{.Config.Image}} {{printf "%.19s" .Image}} {{.State.Status}}' "$c")"
  done
  docker images --format '  {{.Repository}}:{{.Tag}} {{printf "%.19s" .ID}} {{.CreatedSince}}' | grep -Ev '<none>' | head -20
  echo "  في الحاوية العاملة:"; docker exec "$C" pip list 2>/dev/null | grep -Ei '^(pyjwt|python-jose|curl.cffi|protobuf) ' | sed 's/^/    /'
  exit 0
fi

if [ "${1:-}" = rollback ]; then
  PREV="$(docker images --format '{{.Repository}}:{{.Tag}}' sp-backend-prev | sort -r | head -1)"
  [ -n "$PREV" ] || { echo "✘ لا صورةَ سابقةً محفوظة — لا رجوع"; exit 1; }
  echo "↩ رجوعٌ إلى $PREV"
  swap_to "$PREV"
  if health 120; then echo "✔ الخادمُ يعمل بالصورة السابقة $PREV"; exit 0; fi
  echo "✘ لم يصحّ بعد الرجوع — يُراجَع فوراً (مهمّة health)"; errors; exit 1
fi

retag
CUR="$(docker inspect -f '{{.Image}}' "$C" 2>/dev/null || true)"
[ -n "$CUR" ] || { echo "✘ لا حاويةَ $C — لا شيءَ يُرقّى"; exit 1; }
bash scripts/ops/mem_gate.sh 300 "ترقية تبعيّات الخادم" 60 || exit 1

STAMP="$(date -u +%Y%m%d%H%M)"
PREV="sp-backend-prev:$STAMP"
NEXT="sp-backend-next:$STAMP"
docker tag "$CUR" "$PREV" || { echo "✘ تعذّر حفظُ الصورة العاملة — لا يُبدَّل شيء"; exit 1; }
echo "• الصورةُ العاملة محفوظةٌ للرجوع: $PREV"
BEFORE="$(mktemp)"; AFTER="$(mktemp)"; LOG="$(mktemp)"; CTX="$(mktemp -d)"
trap 'rm -rf "$BEFORE" "$AFTER" "$LOG" "$CTX"' EXIT
docker run --rm --network none --entrypoint pip "$PREV" list --format=freeze 2>/dev/null | sort > "$BEFORE"

echo "— ١ البناء: طبقةٌ فوق الصورة العاملة نفسِها (نظامُ التشغيل وكروميوم وتِسِراكت كما هي)"
cp backend/requirements.txt "$CTX/requirements.txt"
printf 'FROM %s\nCOPY requirements.txt /tmp/sp-requirements.txt\nRUN pip install --no-cache-dir -r /tmp/sp-requirements.txt\nRUN pip uninstall -y %s\n' \
  "$PREV" "$REMOVED" > "$CTX/Dockerfile"
# ‏D897: بلا خياراتِ ‏buildx (كـ‏--progress) — دوكر الخادم بالبنّاء القديم وحده، فرفضها (قِيس: تشغيلة 47108232121)
if ! docker build -t "$NEXT" "$CTX" > "$LOG" 2>&1; then
  echo "✘ تعذّر بناءُ الطبقة — الخادمُ كما هو"; tail -25 "$LOG"; exit 1
fi

echo "— ٢ فحصُ الصورة الجديدة قبل أن تمسّ الخادم"
docker run --rm --network none --entrypoint pip "$NEXT" check || { echo "✘ تبعيّاتٌ متعارضة — الخادمُ كما هو"; exit 1; }
docker run --rm --network none --entrypoint pip "$NEXT" list --format=freeze 2>/dev/null | sort > "$AFTER"
echo "  ما تغيّر:"; diff "$BEFORE" "$AFTER" | grep -E '^[<>]' | sed 's/^</    قبل /; s/^>/    بعد /'
MASK=()
for f in .env backend/.env; do [ -f "$f" ] && MASK+=(-v "/dev/null:/repo/$f:ro"); done
if ! docker run --rm --network none --memory 384m -e PYTHONDONTWRITEBYTECODE=1 -e SP_STATE_DIR=/tmp/st \
    -e LASTGOOD_PATH=/tmp/st/lg.json -e JWT_SECRET=deps-smoke-0123456789abcdef0123456789 \
    -e DATABASE_URL='postgresql://x@/x?host=/tmp' -e SCHEDULER_ENABLED=false -e TELEGRAM_ENABLED=false \
    -v "$PWD":/repo:ro "${MASK[@]}" -v "$PWD/backend":/app:ro -w /repo --entrypoint bash "$NEXT" -c \
    'mkdir -p /tmp/st && cd /app && python -c "from main import app; print(\"  التطبيقُ يُستورد:\", len(app.routes), \"مساراً\")" \
     && cd /repo && python scripts/audit/deps_d896.py'; then
  echo "✘ الصورةُ الجديدة لم تجتز الفحص — الخادمُ كما هو"; exit 1
fi

echo "— ٣ التبديل ببوّابة صحّة"
swap_to "$NEXT"
RUN_ID="$(docker inspect -f '{{.Image}}' "$C" 2>/dev/null)"; NEXT_ID="$(docker image inspect -f '{{.Id}}' "$NEXT")"
[ "$RUN_ID" = "$NEXT_ID" ] || echo "  ✘ الحاويةُ أُعيدت بصورةٍ غير الجديدة (${RUN_ID:7:12} ≠ ${NEXT_ID:7:12})"
if [ "$RUN_ID" = "$NEXT_ID" ] && health 120; then
  echo "✔ الخادمُ يعمل بالتبعيّات الجديدة — والسابقةُ محفوظة: $PREV (رجوعٌ بمهمّة deps_rollback)"
else
  echo "✘ لم يصحّ الخادمُ بالصورة الجديدة — رجوعٌ تلقائيٌّ إلى $PREV"; errors
  # ‏D974: ما يكفي لمعرفة السبب قبل الرجوع — آخرُ فحوص الصحّة، وآخرُ سطور السجلّ مُقنَّعة، والعمليّاتُ في الحاوية
  echo "  آخرُ فحوص الصحّة:"; docker inspect -f '{{range .State.Health.Log}}{{.ExitCode}} {{printf "%.160s" .Output}}{{println}}{{end}}' "$C" 2>/dev/null | tail -3 | sed 's/^/    /'
  echo "  آخرُ السجلّ:"; docker logs --tail 40 "$C" 2>&1 \
    | sed -E 's#bot[0-9]+:[A-Za-z0-9_-]+#bot***#g; s#://[^/@ ]+@#://***@#g; s#((key|token|password|secret|pass)[A-Za-z_]*[=:] *)[^ &,]+#\1***#Ig' \
    | cut -c1-170 | sed 's/^/    /'
  echo "  العمليّات:"; docker top "$C" -o pid,etime,rss,args 2>/dev/null | cut -c1-150 | sed 's/^/    /'
  echo "  الردّ مباشرةً: $(curl -s -o /dev/null -m 10 -w '%{http_code} %{time_total}s' http://127.0.0.1:8000/api/v1/health || echo لا ردّ)"
  swap_to "$PREV"
  if health 120; then echo "↩ عاد الخادمُ إلى صورته السابقة ويعمل"; else echo "✘ لم يصحّ بعد الرجوع — يُراجَع فوراً (مهمّة health)"; fi
  exit 1
fi
# يُبقى أحدثُ صورتين سابقتين (طبقاتُهما مشتركةٌ مع العاملة فلا تكلّفان قرصاً يُذكر)، ويُزال اسمُ «التالية» بعد أن صارت العاملة
docker images --format '{{.Repository}}:{{.Tag}}' sp-backend-prev | sort -r | tail -n +3 | xargs -r docker rmi >/dev/null 2>&1 || true
docker rmi "$NEXT" >/dev/null 2>&1 || true
