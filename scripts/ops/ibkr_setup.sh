#!/usr/bin/env bash
# ══ ‏D1064: ربطُ صقر بحساب IBKR التجريبيّ — بناءُ البوّابة ثمّ الدخولُ للقراءة فقط ══
# المالك 2026-12-16: «اعتمد الآلية وابدأ البناء». يضع المالكُ سرَّين في GitHub (‏IBKR_PAPER_USER · IBKR_PAPER_PASS)
# ولا يمرّان في المحادثة ولا في سطر أمر ولا في .env:
#   · بلا سرَّين (أو ‎smoke‎): تُبنى الصورةُ وتُشغَّل حاويةُ فحصٍ بلا دخول — هل تقوم الشاشةُ الوهميّة وIBC والبوّابةُ والوسيط،
#     وكم تأخذ من الذاكرة — ثمّ تُزال. لا يُكتب شيءٌ في الخادم.
#   · بالسرَّين: يُكتبان في ‎.ibkr/creds‎ (المجلّد 700 والملفّ 600، خارج GitHub وخارج النسخ الاحتياطيّ) — والحاويةُ تقرؤه
#     مربوطاً للقراءة. ثمّ رمزُ الوسيط وCOMPOSE_PROFILES=ibkr في .env (بنسخةٍ قبله)، ثمّ تقوم البوّابة، ثمّ فحصُ قراءةٍ:
#     الاتّصال، وأنّ الحسابَ تجريبيّ (DU)، والملخّص وعددُ المراكز والأوامر والتنفيذات — بلا اسمٍ ولا كلمةٍ ولا رقمِ حسابٍ كامل.
#     IBKR_PAPER_USER=… IBKR_PAPER_PASS=… bash scripts/ops/ibkr_setup.sh [smoke|link]
# ‏D1101 (المالك 2026-12-17: «عندما نكون جاهزين نربط الأساسيّ بدل التجريبيّ»): البوّابةُ نفسُها إلى الحساب الأساسيّ — وكلُّ خطوةٍ بقرارٍ منه:
#   · ‏live           يدخل بسرَّي ‏IBKR_LIVE_USER · IBKR_LIVE_PASS (وموافقةٍ على جواله) قراءةً بلا أمر، ويحفظ بصمةَ الحساب فلا يُقبل بعدها غيرُه.
#   · ‏live-orders    يفتح أوامرَ مسار الارتداد على الحساب المحفوظ · ‏live-readonly يعيده قراءةً · ‏link يعود إلى التجريبيّ.
#   ولا يُبدَّل الحسابُ ولصقر فيه سهمٌ أو أمر، ولا إلى الأساسيّ قبل اكتمال امتحان التنفيذ (‏ibkr_ready.py). ولا يُطبع من الأساسيّ رقمٌ واحد.
#   وأوّلُ دخولٍ لم يكتمل (كلمةُ مرورٍ خاطئةٌ أو موافقةٌ فاتت) يُعيد كلَّ شيءٍ إلى التجريبيّ كما كان — فلا تتكرّر محاولةُ دخولٍ فاشلةٍ على حساب المالك.
# ‏D1113 (المالك 2026-12-22: «لو أعجبتني نتيجةُ اليوم سندخل بالحساب الأساسيّ غداً بدلاً من التجريبيّ»): ‏word يسجّل كلمتَه ليومٍ واحدٍ فيُربط قبل اكتمال
#   عشر الصفقات — ولا يُسقط غيرَ عددها. (‏D1158: لم تعد تُغني عنه إلا في ‏live-ask.) وسببُ التوقّف يُقال باسمه، والتطبيقُ لا تُفتح أوامرُه إلا بعد الدخول واجتياز الفحص — فما فات أو انقطع يبقى قراءة.
# ‏D1151 (المالك 2026-12-24: «ما الذي يمنع الأساسيَّ ويجعلك متردّداً»): ‏live-ask يسأل الأساسيَّ نفسَه بلا أمر — هل يقبل عقدَي XSP معاً وكم عمولتُهما — ثمّ يعود
#   إلى التجريبيّ وحده، أجاب أو لم يُجب. والوسيطُ والتطبيقُ مغلقان عن الأوامر طوال ذلك. بموافقةٍ على الجوال، وبإذنٍ من المالك لكلّ مرّة.
# ‏D1158 (المالك 2026-12-24: «لا تنتقل إلى الحساب الحقيقي تلقائياً بعد نجاح الاختبار. نريد مراجعة مستقلة»): ‏live و‏live-orders لا تعملان إلا والامتحانُ مكتملٌ والمراجعةُ
#   مسجَّلةٌ له (‏review — بعد أن يقرأها المالكُ ويقبلها) وكلمتُه في يومها (‏word).
set -u
cd "$(dirname "$0")/../.." || exit 2
MODE="${1:-link}"
case "$MODE" in smoke|link|word|review|live|live-ask|live-orders|live-readonly) ;; *) echo "✘ وضعٌ غيرُ مقبول: [$MODE] — smoke أو link أو word أو review أو live أو live-ask أو live-orders أو live-readonly"; exit 2 ;; esac
ASK=no; [ "$MODE" = live-ask ] && { ASK=ask; MODE=live; }
if [ "$MODE" = word ] || [ "$MODE" = review ]; then docker exec sp_backend python /app/scripts/ops/ibkr_ready.py "$MODE"; exit $?; fi

# ‏D1065 (قِيس 2026-12-16): IBC يُسمّي نوافذَ البوّابة باسم الحساب («‏<المعرّف> Trader Workstation Configuration») — والمستودعُ عامّ
# وسجلُّ المهمّة يراه كلُّ أحد، وإقناعُ GitHub للأسرار حرفيٌّ بحالة الحروف فلا يمسك المعرّفَ بحروفٍ كبيرة. فلا يُطبع سطرُ نافذة،
# ويُقنَّع اسمُ المستخدم بلا اعتبارٍ لحالة الحروف، وكلُّ ما يشبه معرّفَ حسابٍ تجريبيّ (‏DU…) — قبل أن يخرج أيُّ سطرٍ من سجلّ IBC
ibc_log() {
  # ‏D1113: واسمُ الحساب المربوط من ملفّه أيضاً — فسرُّ الأساسيّ لا يصل إلا ‏live، وسجلُّ ‏live-orders و‏live-readonly يُقنَّع كذلك
  U="${IBKR_PAPER_USER:-}" L="${IBKR_LIVE_USER:-}" C="$(sed -n 's/^IBKR_USER=//p' .ibkr/creds 2>/dev/null)" python3 -c '
import os, re, sys
names = [x for x in (os.environ.get("U", ""), os.environ.get("L", ""), os.environ.get("C", "").strip()) if x]
keep = re.compile(r"•|✘|IBC:|ogin|rror|xception|java\.runtime\.version")
drop = re.compile(r"IbLoginId|password|jxBrowserKey|^Classpath|^\x22|dialog entitled|config dialog", re.I)
for ln in sys.stdin:
    if drop.search(ln) or not keep.search(ln):
        continue
    for u in names:
        ln = re.sub(re.escape(u), "•••", ln, flags=re.I)
    ln = re.sub(r"\bDU[A-Z0-9]{3,}\b", "DU•••", ln, flags=re.I)
    ln = re.sub(r"\bU\d{4,}\b", "U•••", ln, flags=re.I)
    print(ln.rstrip()[:200])'
}
# ‏D1113: فراغُ الطرفين وسطرُ النهاية من لوحة الجوال عند لصق السرّ — لا من الكلمة
trim() { local s="$1"; s="${s#"${s%%[![:space:]]*}"}"; printf '%s' "${s%"${s##*[![:space:]]}"}"; }
for k in IBKR_PAPER_USER IBKR_PAPER_PASS IBKR_LIVE_USER IBKR_LIVE_PASS; do printf -v "$k" '%s' "$(trim "${!k:-}")"; done
env_get() { sed -nE "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*//p" .env 2>/dev/null | tail -1; }
NOW="$(env_get IBKR_MODE)"; NOW="${NOW:-paper}"
case "$MODE" in
  live*) TO=live ;;
  *) TO=paper
     if [ -z "${IBKR_PAPER_USER:-}" ] || [ -z "${IBKR_PAPER_PASS:-}" ]; then
       [ "$MODE" = link ] && echo "• السرّان غائبان في GitHub (IBKR_PAPER_USER · IBKR_PAPER_PASS) — فحصُ بناءٍ فقط، ولا يُكتب شيء"
       MODE=smoke
     fi ;;
esac
if [ "$MODE" = live ] && { [ -z "${IBKR_LIVE_USER:-}" ] || [ -z "${IBKR_LIVE_PASS:-}" ]; }; then
  echo "✘ سرّا الحساب الأساسيّ غائبان في GitHub (IBKR_LIVE_USER · IBKR_LIVE_PASS) — لم يتغيّر شيء"; exit 1
fi
if [ "$ASK" = ask ] && [ "$NOW" != paper ]; then
  echo "✘ الحسابُ الأساسيُّ مربوطٌ الآن — وlive-orders يسأله قبل أن يفتح أوامرَه. لم يتغيّر شيء"; exit 1
fi
if { [ "$MODE" = live-orders ] || [ "$MODE" = live-readonly ]; } && [ "$NOW" != live ]; then
  echo "✘ الحسابُ الأساسيُّ غيرُ مربوط — لم يتغيّر شيء"; exit 1
fi
if [ "$MODE" = live-orders ] && [ -z "$(env_get IBKR_ACCT)" ]; then
  echo "✘ بصمةُ الحساب الأساسيّ لم تُحفظ بعد — أعد live أوّلاً"; exit 1
fi
# ‏D1158: ولا تُفتح أوامرُ الأساسيّ بعد ربطه إلا بالامتحان مكتملاً، والمراجعةِ المستقلّة، وكلمةِ المالك في يومها
if [ "$MODE" = live-orders ]; then
  docker exec sp_backend python /app/scripts/ops/ibkr_ready.py orders || { echo "✘ لا تُفتح أوامرُ الحساب الأساسيّ — لم يتغيّر شيء"; exit 1; }
fi
if [ "$MODE" != smoke ] && [ "$TO" != "$NOW" ]; then
  WHAT="$TO"; [ "$ASK" = ask ] && WHAT=ask
  docker exec sp_backend python /app/scripts/ops/ibkr_ready.py "$WHAT" || { echo "✘ لا يُبدَّل الحسابُ الآن — لم يتغيّر شيء"; exit 1; }
fi

echo "• الموارد قبل البناء:"; free -m | sed -n 1,3p; df -h / | tail -1
docker compose version 2>/dev/null | head -1
bash scripts/ops/mem_gate.sh 350 "بناء بوّابة IBKR" 60 || exit 1

echo "• بناءُ الصورة sp_ibgw:local (المثبّتُ الرسميّ من IBKR · IBC المثبَّت · الوسيط):"
docker build -t sp_ibgw:local docker/ibgw > /tmp/ibgw_build.log 2>&1   # بانٍ تقليديّ على الخادم (لا buildx) — قِيس 2026-12-16
rc=$?
grep -E "^Step [0-9]+/|[0-9a-f]{64}  /tmp/|^IB Gateway [0-9]+$|ERROR|rror:" /tmp/ibgw_build.log | cut -c1-160 | tail -30
if [ "$rc" != 0 ]; then echo "✘ تعذّر البناء (‏$rc) — آخرُ السجلّ:"; tail -30 /tmp/ibgw_build.log; exit 1; fi
docker image ls sp_ibgw:local --format '• الصورة: {{.Repository}}:{{.Tag}} · {{.Size}}'

if [ "$MODE" = smoke ]; then
  docker rm -f sp_ibgw_smoke >/dev/null 2>&1
  docker run -d --name sp_ibgw_smoke --memory 900m -e IBKR_MODE=paper -e IBKR_BRIDGE_TOKEN=smoke sp_ibgw:local >/dev/null \
    || { echo "✘ تعذّر تشغيلُ حاوية الفحص"; exit 1; }
  sleep 100
  echo "• سجلُّ حاوية الفحص (بلا دخول):"
  docker logs sp_ibgw_smoke 2>&1 | ibc_log | head -40
  echo "• الموارد:"; docker stats --no-stream --format '  {{.Name}} · ذاكرة {{.MemUsage}} · معالج {{.CPUPerc}}' sp_ibgw_smoke
  docker exec sp_ibgw_smoke ps -eo rss,comm --sort=-rss | head -6
  echo "• الوسيط /ping: $(docker exec sp_ibgw_smoke curl -fsS -m 5 http://127.0.0.1:4010/ping 2>&1)"
  echo "• الوسيط /health: $(docker exec sp_ibgw_smoke curl -fsS -m 5 -H 'X-Bridge-Token: smoke' http://127.0.0.1:4010/health 2>&1)"
  echo "• الوسيط بلا رمز: $(docker exec sp_ibgw_smoke curl -sS -m 5 http://127.0.0.1:4010/health 2>&1)"
  docker rm -f sp_ibgw_smoke >/dev/null 2>&1
  free -m | sed -n 2p
  echo "✔ فحصُ البناء انتهى — أُزيلت حاويةُ الفحص ولم يُكتب شيءٌ في الخادم"
  exit 0
fi

grep -qE "^  ibgw:" docker-compose.yml || { echo "✘ خدمةُ ibgw ليست في docker-compose.yml بعد — الربطُ بعد نشرها"; exit 1; }
# ‏D1069 (قِيس 2026-12-16): إعادةُ الربط والبوّابةُ تعمل تستبدلها — فذاكرتُها الحاليّة (~370 م.ب) تعود قبل أن تقوم الجديدة؛ وكان الحدُّ
# 700 لكلّ مرّة فرُفضت إعادةُ الربط مرّتين والمتاحُ 676 و685 م.ب. فالـ700 لأوّل تشغيلٍ وحده، و350 لاستبدال بوّابةٍ قائمة
NEED=700
if docker ps -q -f name='^sp_ibgw$' | grep -q .; then NEED=350; fi
bash scripts/ops/mem_gate.sh "$NEED" "بوّابة IBKR" 60 || exit 1

OLD="$(cat .ibkr/creds 2>/dev/null)"
case "$MODE" in link|live)
  ( umask 077; mkdir -p .ibkr; chmod 700 .ibkr
    if [ "$MODE" = live ]; then
      printf 'IBKR_USER=%s\nIBKR_PASS=%s\n' "$IBKR_LIVE_USER" "$IBKR_LIVE_PASS" > .ibkr/creds          # ولا نسخةَ تبقى من بيانات الأساسيّ بعد العودة إلى التجريبيّ
    else
      # ‏D1113: ولا تُنسخ إلا بياناتُ التجريبيّ — فتبديلٌ انقطع في منتصفه يترك كلمةَ الأساسيّ في الملفّ والوضعُ ما زال تجريبيّاً
      [ -f .ibkr/creds ] && [ "$NOW" = paper ] && [ "$(head -n 1 .ibkr/creds)" = "IBKR_USER=$IBKR_PAPER_USER" ] && cp -p .ibkr/creds ".ibkr/creds.bak-$(date -u +%Y%m%d%H%M)"
      printf 'IBKR_USER=%s\nIBKR_PASS=%s\n' "$IBKR_PAPER_USER" "$IBKR_PAPER_PASS" > .ibkr/creds
    fi
    chmod 600 .ibkr/creds ) || { echo "✘ تعذّرت كتابةُ بيانات الدخول"; exit 1; }
  echo "• بياناتُ الدخول في .ibkr/creds (600) — لا تُطبع" ;;
esac

[ -f .env ] || { echo "✘ لا ملفَّ .env في جذر التطبيق"; exit 1; }
BK=".env.bak-$(date -u +%Y%m%d%H%M)"
cp -p .env "$BK" && chmod 600 "$BK" || { echo "✘ تعذّرت النسخةُ قبل التعديل"; exit 1; }
write_env() { python3 - "$@" <<'PY'
import os, re, secrets, sys
lines = open(".env", encoding="utf-8").read().splitlines()
cur = {}
for ln in lines:
    m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=(.*)$", ln)
    if m:
        cur[m.group(1)] = m.group(2).strip()
prof = [p for p in cur.get("COMPOSE_PROFILES", "").split(",") if p.strip()]
keys = {"COMPOSE_PROFILES": ",".join(prof + ([] if "ibkr" in prof else ["ibkr"])),
        "IBKR_BRIDGE_TOKEN": cur.get("IBKR_BRIDGE_TOKEN") or secrets.token_hex(24),
        **dict(a.split("=", 1) for a in sys.argv[1:])}
out, seen = [], set()
for ln in lines:
    m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=", ln)
    if m and m.group(1) in keys:
        out.append(f"{m.group(1)}={keys[m.group(1)]}"); seen.add(m.group(1))
    else:
        out.append(ln)
out += [f"{k}={v}" for k, v in keys.items() if k not in seen]
open(".env", "w", encoding="utf-8").write("\n".join(out) + "\n")
os.chmod(".env", 0o600)
print("• كُتبت في .env: COMPOSE_PROFILES · IBKR_BRIDGE_TOKEN (الرمزُ لا يُطبع)", *[f"· {k}" for k in keys if k.startswith("IBKR_") and k != "IBKR_BRIDGE_TOKEN"])
PY
}
write_env "IBKR_MODE=$TO" "IBKR_LIVE_ORDERS=$([ "$MODE" = live-orders ] && echo yes || echo "$ASK")" || { echo "✘ تعذّرت الكتابة — .env كما كان"; cp -p "$BK" .env; exit 1; }
echo "• نسخةُ .env قبل التعديل: $BK"
[ "$TO" = live ] && echo "• افتح تطبيق IBKR على جوالك الآن ووافق على الدخول — تنتظر البوّابةُ عشر دقائق"

app_up() { docker compose up -d --no-deps --force-recreate backend 2>&1 | tail -1; docker exec sp_nginx nginx -s reload >/dev/null 2>&1 || true; }
docker compose up -d --no-deps --force-recreate ibgw 2>&1 | tail -2
# ‏D1113: بابُ الأوامر يُفتح في البوّابة أوّلاً، وفي التطبيق بعد الدخول والفحص وحدهما — فما فات أو انقطع قبلهما يبقى قراءة
if [ "$MODE" = live-orders ] || [ "$ASK" = ask ]; then write_env "IBKR_LIVE_ORDERS=no" >/dev/null || { echo "✘ تعذّرت الكتابة في .env"; exit 1; }; fi
[ "$MODE" = live-orders ] || app_up
ok=0 WHY=""
for _ in $(seq 1 "$([ "$TO" = live ] && echo 60 || echo 36)"); do
  h="$(docker exec sp_ibgw sh -c 'curl -fsS -m 5 -H "X-Bridge-Token: $IBKR_BRIDGE_TOKEN" http://127.0.0.1:4010/health' 2>/dev/null)"
  case "$h" in *'"connected": true'*) ok=1; break ;; esac
  # ‏D1113: دخل حسابٌ غيرُ المقصود (أكثرُ من حسابٍ للاسم نفسِه، أو غيرُ المحفوظ) — لا يُنتظر عشرَ دقائق
  if [ "$TO" = live ] && [[ "$h" == *"الحسابُ ليس حسابَ المالك"* ]]; then WHY="الحسابُ الذي دخلت به البوّابةُ ليس حساباً واحداً يبدأ بـU، أو ليس الحسابَ المحفوظ"; break; fi
  # ‏D1101: دخولٌ مرفوضٌ لا يُعاد — تكرارُه يقفل حسابَ المالك
  if [ "$TO" = live ] && docker logs sp_ibgw 2>&1 | grep -qiE 'unrecognized username|invalid (username|user name|password)|login (has )?failed|too many failed'; then
    WHY="رفضت IBKR اسمَ المستخدم أو كلمةَ المرور"; break
  fi
  if [ "$TO" = live ] && docker logs sp_ibgw 2>&1 | grep -qiE 'could not (find|select) second factor device'; then
    WHY="للحساب أكثرُ من طريقة موافقة — تُترك منها طريقةُ تطبيق IBKR على الجوال وحدها"; break
  fi
  sleep "${IBGW_WAIT_S:-10}"
done
if [ "$TO" = live ]; then echo "• حالُ الوسيط: $([ "$ok" = 1 ] && echo متّصل || echo 'غيرُ متّصل')"; else echo "• حالُ الوسيط: ${h:-لا ردّ}"; fi
echo "• خادمُ التطبيق يصل إلى الوسيط: $(docker exec sp_backend curl -fsS -m 5 http://ibgw:4010/ping 2>&1)"
docker logs sp_ibgw 2>&1 | ibc_log | tail -20
paper_back() {
  cp -p "$BK" .env
  # ‏D1113: من سرَّي التجريبيّ نفسِهما — فقد يكون في الملفّ كلمةُ الأساسيّ من تبديلٍ سابقٍ انقطع
  if [ -n "$IBKR_PAPER_USER" ] && [ -n "$IBKR_PAPER_PASS" ]; then ( umask 077; printf 'IBKR_USER=%s\nIBKR_PASS=%s\n' "$IBKR_PAPER_USER" "$IBKR_PAPER_PASS" > .ibkr/creds )
  elif [ -n "$OLD" ]; then ( umask 077; printf '%s\n' "$OLD" > .ibkr/creds ); else rm -f .ibkr/creds; fi
  docker compose up -d --no-deps --force-recreate ibgw 2>&1 | tail -2
  app_up
}
if [ "$ok" != 1 ] && [ "$MODE" = live ] && [ "$NOW" = paper ]; then
  paper_back
  echo "✘ لم يكتمل الدخولُ إلى الحساب الأساسيّ: ${WHY:-لم تصل الموافقةُ من تطبيق IBKR على الجوال خلال عشر دقائق} — عادت البوّابةُ إلى الحساب التجريبيّ كما كانت"
  exit 1
fi
if [ "$ok" != 1 ] && [ "$TO" = live ]; then
  [ "$MODE" = live-orders ] && { app_up; echo "✘ لم تُفتح أوامرُ الحساب الأساسيّ — لا أمرَ يخرج منه"; }
  echo "✘ لم يكتمل الدخولُ إلى الحساب الأساسيّ: ${WHY:-لم تصل الموافقةُ من تطبيق IBKR على الجوال خلال عشر دقائق} — يُعاد $MODE بعد إصلاحه، أو ‏link يعيد التجريبيّ"
  exit 1
fi
if [ "$ok" != 1 ]; then
  echo "✘ لم تتّصل البوّابة بعد 6 دقائق — تُراجَع بياناتُ الدخول (اسمُ مستخدم الحساب التجريبيّ وكلمتُه) أو السجلّ أعلاه"
  exit 1
fi
if [ "$ASK" = ask ]; then
  echo "• سؤالُ الحساب الأساسيّ — لا أمرَ يُرسَل:"
  docker exec -i sp_ibgw python3 - < scripts/ops/ibkr_live_check.py; rc=$?
  paper_back
  [ "$rc" = 0 ] && echo "✔ يقبل الحسابُ الأساسيُّ أوامرَ صقر" || echo "✘ في الحساب الأساسيّ ما يمنع أوامرَ صقر — سببُه أعلاه"
  echo "• عادت البوّابةُ إلى الحساب التجريبيّ كما كانت"
  exit "$rc"
fi
if [ "$TO" = live ]; then
  # أوّلُ دخول: بصمةُ الحساب تُحفظ فلا يُقبل بعدها غيرُه — ولا يُطبع منه رقمٌ ولا بصمة
  F="$(printf '%s' "$h" | python3 -c 'import json, sys; print(json.load(sys.stdin).get("fp") or "")')"
  if [ -n "$F" ]; then
    cp -p .env "$BK" && write_env "IBKR_ACCT=$F" >/dev/null || { echo "✘ تعذّر حفظُ بصمة الحساب"; exit 1; }
    echo "• حُفظت بصمةُ الحساب الأساسيّ"
  fi
  RO="$(printf '%s' "$h" | python3 -c 'import json, sys; print("نعم" if json.load(sys.stdin).get("readonly") else "لا")')"
  echo "✔ متّصلٌ بالحساب الأساسيّ · البوّابةُ قراءةٌ فقط: $RO — وأرقامُه في تبويب «الوسيط» وحده"
  free -m | sed -n 2p
  # الصلاحيةُ وخطّةُ العمولة تُسألان بلا أمر («ماذا لو») — قبل أوّل إشارةٍ لا عندها
  if [ "$MODE" = live-orders ]; then
    if ! docker exec -i sp_ibgw python3 - < scripts/ops/ibkr_live_check.py; then
      app_up                                                      # عمولةٌ أعلى ممّا حُسب أو صلاحيةٌ ناقصة ⇐ التطبيقُ قراءةٌ كما كُتب، بلا دخولٍ جديدٍ ولا موافقةٍ أخرى
      echo "✘ لم تُفتح أوامرُ الحساب الأساسيّ حتى يُصلَح ما سبق، ثمّ يُعاد live-orders — والقراءةُ كما هي"
      exit 1
    fi
    write_env "IBKR_LIVE_ORDERS=yes" >/dev/null || { echo "✘ تعذّرت كتابةُ فتح الأوامر — بقي الحسابُ قراءة"; exit 1; }
    app_up
    echo "✔ فُتحت على الحساب الأساسيّ أوامرُ العقد اليوميّ ومسار الارتداد وحدهما"
  fi
  exit 0
fi
docker exec sp_ibgw sh -c 'curl -fsS -m 30 -H "X-Bridge-Token: $IBKR_BRIDGE_TOKEN" http://127.0.0.1:4010/snapshot' | python3 -c '
import json, sys
d = json.load(sys.stdin)
s = d.get("summary") or {}
f = lambda v: "غير متوفّر" if v is None else f"{v:,.2f}"
print("✔ متّصلٌ بالحساب التجريبيّ", d.get("account"), "· تجريبيّ:", "نعم" if d.get("paper") else "لا", "· العملة:", d.get("ccy"))
print("  صافي السيولة", f(s.get("NetLiquidation")), "· النقد", f(s.get("TotalCashValue")), "· القوّة الشرائيّة", f(s.get("BuyingPower")))
print("  المراكز", len(d.get("positions") or []), "· الأوامرُ المعلّقة", len(d.get("orders") or []), "· تنفيذاتُ اليوم", len(d.get("fills") or []))
'
docker stats --no-stream --format '• ذاكرةُ البوّابة: {{.MemUsage}} · معالج {{.CPUPerc}}' sp_ibgw
free -m | sed -n 2p
