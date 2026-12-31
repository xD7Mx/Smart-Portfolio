#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────
# لجنة كشف الأعطال — نقطة التشغيل الواحدة.
#
#   bash scripts/audit/run.sh            الطبقة الساكنة وحدها (لا تحتاج تشغيلاً)
#   SP_TOKEN=... bash scripts/audit/run.sh --live    مع الطبقة الحيّة
#
# ومسحُ السوق يُشغَّل على الخادم حيث البيانات (يحتاج قاعدةً وشبكة):
#   docker exec sp_backend python /app/scripts/audit/market_sweep.py --market
#
# تخرج بـ0 إن نظُف كل شيء، وبـ1 إن وُجدت ملاحظة — فتصلح **بوّابةً قبل بناء
# الحزمة**: لا يُسلَّم ما لم يجتز فحص اللجنة.
# ─────────────────────────────────────────────────────────────────────────
set -u
cd "$(dirname "$0")/../.." || exit 2
fail=0

# ══ وحكمٌ بلا متّهمٍ لا يُقرأ ══ (D377)
# قِيس محليّاً: 992 فحصاً ناجحاً و**صفرُ إخفاق**، ومع ذلك خرجت اللجنةُ
# بـ1 وطبعت «لم يجتز» — أي أن سكربتاً رجع بحالةٍ غيرِ صفريةٍ بلا أن
# يطبع FAIL (‏شبكةٌ محجوبةٌ · تبعيةٌ ناقصة)، فلا يُعرَف مَن هو. فيُسجَّل
# **سطرُ نداءِ** كلِّ ساقطٍ ويُطبع في الخاتمة مع اسم سكربته.
_FAILED_AT=""
_note() {
  fail=1
  _FAILED_AT="${_FAILED_AT} $1"
}

# ══ وبيئةٌ ناقصةٌ تُعلَن قبل أن تُحسَب فحوصاً ساقطة ══ (D375)
# شُغّلت اللجنةُ داخل حاوية الخادم فسقط 550 فحصاً من 977: لا `node` فيها
# ولا مجلَّدُ الواجهة — أي **نقصُ بيئةٍ لا انكسارُ شفرة**، والمخرَجُ يوهم
# أن اللجنةَ انهارت وهي سليمة. فتُقاس البيئةُ أوّلاً ويُقال صريحاً إن
# كانت ناقصةً، ولا يُقرأ العددُ حكماً على الشفرة.
# ══ وشجرةٌ نصفُ محدَّثةٍ تُعلَن قبل أن تُقرأ أحكامُها ══ (D376)
# قِيس على خادم المالك: اللجنةُ أفشلت D332 وشفرةُ الفرع سليمةٌ خضراءُ —
# والسببُ أن أوامري كانت تسحب `scripts/audit` و`backend/app` **ولا
# تسحب `frontend/`** ولا مرّة. فحُكم اللجنةِ صادقٌ على ملفٍّ قديمٍ،
# ويُقرأ خطأً حكماً على الفرع. فيُطبع تخلّفُ كلّ شجرةٍ عن الأصل صريحاً.
if [ -d .git ] && command -v git >/dev/null 2>&1; then
  _HEAD="$(git rev-parse --short HEAD 2>/dev/null || echo '?')"
  _DIRTY=""
  for _d in frontend backend scripts; do
    [ -d "$_d" ] || continue
    if ! git diff --quiet HEAD -- "$_d" 2>/dev/null; then
      _DIRTY="${_DIRTY} ${_d}"
    fi
  done
  echo "• الشجرةُ عند ${_HEAD}${_DIRTY:+ · تختلف عن HEAD في:${_DIRTY}}"
  if [ -n "${_DIRTY}" ]; then
    echo "  ⚠ أحكامُ اللجنةِ على ما في القرص لا على ما في الفرع —"
    echo "    فتُسحَب الشجرةُ كاملةً قبل قراءة النتيجة:"
    echo "        git checkout FETCH_HEAD -- ."
  fi
  echo
fi

# ‏D792: بصمةُ الشجرة عند البدء والنهاية — ملفٌّ يُكتب أثناء اللجنة لا يشمله ما سبقه من فحوصها، فلا يُعدّ حكمُها عليه
# اجتيازاً. قِيس: كاشفُ ‏widget_door_d791.py كُتب أثناء جولةٍ بعد أن مرّ فحصُ «لا سرَّ يُطبَع» (سطرُه مبكّر)، فاجتازت الجولةُ
# ونُشر، وأسقطه الفحصُ نفسُه في الجولة التالية. والبصمةُ: الإيداعُ وحالُ الشجرة وفروقُها وما لم يُتتبَّع من ملفّاتها.
_tree_fp() {
  { git rev-parse HEAD
    git status --porcelain --untracked-files=all -- frontend/src backend/app scripts docs
    git diff HEAD -- frontend/src backend/app scripts docs
    git ls-files -o --exclude-standard -z -- frontend/src backend/app scripts docs | xargs -0 -r cat
  } 2>/dev/null | sha1sum | cut -c1-12
}
_FP0=""
if [ -d .git ] && command -v git >/dev/null 2>&1; then _FP0="$(_tree_fp)"; fi

_ENV_MISS=""
command -v node >/dev/null 2>&1 || _ENV_MISS="${_ENV_MISS} node"
[ -d frontend/src ] || _ENV_MISS="${_ENV_MISS} frontend/src"
if [ -n "${_ENV_MISS}" ]; then
  echo "✖ بيئةٌ ناقصة:${_ENV_MISS}"
  echo "  اللجنةُ تُشغَّل من **جذر المستودع على المضيف**:"
  echo "      cd ~/Smart-Portfolio && bash scripts/audit/run.sh"
  echo "  وداخل الحاوية تُشغَّل كواشفُ البيانات وحدَها (‏market_sweep…)."
  echo "  فعددُ الفحوص أدناه **ناقصٌ بحكم البيئة** ولا يُقرأ حكماً على الشفرة."
  echo
fi

# ══ وفحصُ متصفّحٍ بلا node «لم يُقَس» لا «سقط» ══ (D714)
# قِيس على الخادم (‏audit · run 38604121248): لا `node` على المضيف ولا في صورة الخادم، فكان كلُّ فحص متصفّحٍ
# يُحسب ساقطاً («command not found») — فاللجنةُ في النشر لا تكون نظيفةً أبداً، وضجيجُها يُخفي العطبَ الحقيقيّ إن وقع.
# فيُقال صريحاً لكلٍّ منها «لم يُقَس»، ويُعدّ، ويُذكر العددُ في الحكم؛ وفي بيئة التطوير (وفيها node) تُقاس كلُّها.
_SKIPPED=0
# ‏D882: ما يتركه فحصُ المتصفّح حيّاً بعده يُقتل بوسمه. كان الفحصُ يشغّل خادمَ المعاينة عبر ‏npx ويقتل ‏npx وحده عند
# انتهائه، فيتيتّم حفيداه (‏sh و vite) ويبقيان: قِيس فحصٌ واحد (‏landing_d878) نظيفٌ ترك خادماً حيّاً بـ 469 م.ب،
# ووُجد بعد ربع جولةٍ ثمانيةٌ منها أو أكثر — وفي الجولة نحو ستّين فحصَ متصفّح. والوسمُ في البيئة يرثه كلُّ حفيد.
_reap() {
  local f p
  for f in $(grep -lsz "^SP_AUDIT_TAG=$1\$" /proc/[0-9]*/environ 2>/dev/null); do
    p="${f#/proc/}"; p="${p%/environ}"
    [ "$p" != "$$" ] && kill -KILL "$p" 2>/dev/null
  done
  return 0
}
# ‏D890: الفحوصُ تشغّل ‏vite/bin/vite.js بـ node مباشرةً فيُقتل الخادمُ نفسُه؛ والنمطُ يعرف الصيغتين ومعهما ‏npm run dev
_VITE_RE='node_modules/(\.bin/vite|vite/bin/vite\.js)( |$)'
_vite_n() { pgrep -fc "$_VITE_RE" 2>/dev/null || true; }
_V0="$(_vite_n)"
# ‏D889: خادمُ معاينةٍ لم تُطلقه هذه الجولة (لا يحمل وسمَها) يشاركها كاشَ الاعتماديّات (‏node_modules/.vite) — فإن أعاد تحسينَها
# في منتصف الجولة سقطت فحوصُ المتصفّح بـ «تعذّر جلبُ الوحدة» والشفرةُ سليمة. قِيس 2026-12-03: خادمٌ موازٍ لتصوير تصميمٍ أسقط
# فحصَين (‏Failed to fetch dynamically imported module: PortfolioPage). فيُكشف بعينه ويُقال، لا يُترك سقوطاً يُقرأ عطباً.
_FOREIGN=""
_foreign_vite() {
  local p
  for p in $(pgrep -f "$_VITE_RE" 2>/dev/null); do
    grep -qsz "^SP_AUDIT_TAG=sp-audit-$$-" "/proc/$p/environ" 2>/dev/null || { tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | cut -c1-120; return 0; }
  done
  return 1
}
# ‏D890: خادمٌ موازٍ قائمٌ قبل أن تبدأ الجولةُ يُسقطها في آخرها (‏D889) بعد نحو أربعين دقيقة — فيُقال الآن ولا تبدأ.
# قِيس 2026-12-03: فحصٌ شُغّل وحده قبلها ترك خادمَه حيّاً، فسقطت جولةٌ اجتازت فحوصَها كلَّها (3832) بهذا وحده.
_F0="$(_foreign_vite || true)"
if [ -n "$_F0" ]; then
  echo "FAIL ‏D890 خادمُ معاينةٍ يعمل قبل بدء اللجنة (${_F0}) — أغلقه ثمّ أعِدها؛ جولةٌ تبدأ معه لا تُجتاز (‏D889)"
  exit 1
fi
# ‏D898: قاعدةُ الاختبار مطلوبةٌ (‏SP_PG_PORT) وهي لا تردّ — تُقال الآن ولا تبدأ الجولة. قِيس 2026-12-03 (جولة 110): أُعيد تشغيلُ
# بيئة العمل فتوقّف Postgres، فمضت الجولةُ تُسقط كلَّ فحصٍ حيٍّ برفض الاتّصال — عشراتُ «سقوطٍ» لا تقول شيئاً عن التطبيق.
if [ -n "${SP_PG_PORT:-}" ] && command -v psql >/dev/null 2>&1; then
  if ! psql -h "${SP_PG_HOST:-/tmp}" -p "$SP_PG_PORT" -U sp -d postgres -qAt -c "select 1" >/dev/null 2>&1; then
    echo "FAIL ‏D898 قاعدةُ الاختبار لا تردّ (${SP_PG_HOST:-/tmp}:${SP_PG_PORT}) — شغّلها ثمّ أعِد اللجنة؛ الفحوصُ الحيّةُ بدونها لا تقيس شيئاً"
    exit 1
  fi
fi
_node() {
  if command -v node >/dev/null 2>&1; then
    [ -z "$_FOREIGN" ] && _FOREIGN="$(_foreign_vite || true)"
    local _tag="sp-audit-$$-${RANDOM}${RANDOM}" _rc
    SP_AUDIT_TAG="$_tag" node "$@"; _rc=$?
    _reap "$_tag"
    return $_rc
  fi
  _SKIPPED=$((_SKIPPED + 1))
  echo "… لم يُقَس (لا node في هذه البيئة): $1"
  return 0
}

# ‏D918 (التدقيق F-45): بناءُ الواجهة لفحوصٍ تفتحها مبنيّةً (‏frontend/build) — لم يكن في اللجنة بناءٌ، فكانت ثلاثةٌ منها تقول
# «تعذّر الفحص: لا بناءَ للواجهة» وتخرج بنجاحٍ في كلّ جولةٍ محلّية (قِيس: الجولة 126 — ثلاثُ تخطّياتٍ صامتة). المجلّدُ متجاهَلٌ في
# git وخارج بصمة ‏D792، والبناءُ يحمل وسمَ الجولة (‏D889) — وتعذّرُه عطبٌ لا تخطٍّ.
_build_front() {
  if ! command -v node >/dev/null 2>&1 || [ ! -x frontend/node_modules/.bin/vite ]; then
    _SKIPPED=$((_SKIPPED + 1))
    echo "… لم يُبنَ (لا node أو vite في هذه البيئة): الفحوصُ التي تفتح الواجهةَ مبنيّةً لا تقيس هنا"
    return 0
  fi
  local _tag="sp-audit-$$-${RANDOM}${RANDOM}" _blog
  _blog="$(mktemp -t sp-build-XXXXXX.log)"
  if (cd frontend && SP_AUDIT_TAG="$_tag" ./node_modules/.bin/vite build --outDir build --emptyOutDir >"$_blog" 2>&1) \
     && [ -f frontend/build/index.html ]; then
    _reap "$_tag"
    echo "PASS ‏D918 بُنيت الواجهةُ (‏frontend/build) فتُفتح مبنيّةً في الفحوص التالية — لا تخطّيَ صامتاً"
  else
    _reap "$_tag"
    echo "FAIL ‏D918 تعذّر بناءُ الواجهة — الفحوصُ التي تفتحها مبنيّةً لن تقيس شيئاً"
    tail -5 "$_blog"
    return 1
  fi
}

# ══ اللجنةُ تُحصي نفسَها ══ (البند ٣١)
# يُنسَخ مخرَجُ التشغيلة إلى ملفٍّ ليُحصى في آخرها: فحصٌ سكت وهو يظنّ نفسه
# يعمل لا يُكتشف إلا بعدّ ما نُفِّذ فعلاً ومقارنته بالمُسجَّل.
_AUDIT_LOG="$(mktemp -t sp-audit-XXXXXX.log)"
exec > >(tee "$_AUDIT_LOG") 2>&1
# ‏D1109: ومع ‏SP_LANES=2 تجري الفحوصُ في حاراتٍ ويُطبع كلٌّ في موضعه أدناه — الفحوصُ نفسُها، وكلٌّ مرّةً واحدة (‏lanes.sh). وبلاها بالتسلسل كما كانت
if [ "${SP_LANES:-0}" -ge 2 ] 2>/dev/null && command -v node >/dev/null 2>&1; then . scripts/audit/lanes.sh; fi

python3 scripts/audit/static.py || _note "$LINENO"

# البند ٣٠: لكلّ ميزةٍ في قلب التطبيق غرضٌ مكتوبٌ وفحصٌ للاتّجاه المعاكس —
# يفشل والشيفرةُ تعمل كما كُتبت. سُنَّ بعد عطب جدول التوزيع: كلُّ فحوصه
# سألت عن النقص ولا واحدةٌ سألت عن التجاوز. وقاعدةٌ بلا حارسٍ تُنسى.
python3 scripts/audit/purpose_check.py || _note "$LINENO"

# عمرُ الرقم جزءٌ منه لا حاشيةٌ عنه (‏D380 · D381): يُحرَس طرفاه —
# الخادمُ يحسب العمرَ من أحدثِ فترةٍ ماليةٍ لا من تاريخ الجلب، والشاشةُ
# تعرض ذلك التاريخَ في سطر الدرجة نفسِه بلونِ تحذيرٍ متى شاخ.
python3 scripts/audit/data_age_shown.py || _note "$LINENO"

# الخطُّ الأحمرُ الرابع: لا مفتاحَ سرّيّ في أمرٍ أو مخرَجٍ أو حزمة.
# سُنَّ بعد أن طبع أمري رمزَ بوت تلغرام كاملاً (‏D385) لأن مرشِّحَ الحجب
# كان يُكتب في كلّ أمرٍ على حدة. فالقائمةُ واحدةٌ محروسةٌ الآن.
python3 scripts/audit/no_secret_echo.py || _note "$LINENO"

# رقمٌ واحدٌ باسمٍ واحد (‏D386 · بأمر المالك): سعرُنا العادل من محرّكنا،
# وهدفُ المحللين من ياهو باسمه، والنسبيُّ إلى القطاع باسمه — ولا يلبس
# أحدُهما ثوبَ الآخر في خادمٍ ولا شاشة.
python3 scripts/audit/one_name_one_number.py || _note "$LINENO"
python3 scripts/audit/shown_number_color.py || _note "$LINENO"
python3 scripts/audit/sector_charter.py || _note "$LINENO"
python3 scripts/audit/workflow_parses.py || _note "$LINENO"
python3 scripts/audit/risk_priced_not_silent.py || _note "$LINENO"
python3 scripts/audit/staleness_by_cycle.py || _note "$LINENO"
python3 scripts/audit/deployed_code_is_current.py || _note "$LINENO"
python3 scripts/audit/confidence_calibrated.py || _note "$LINENO"
python3 scripts/audit/holiday_detected.py || _note "$LINENO"
python3 scripts/audit/holiday_frozen_price.py || _note "$LINENO"
python3 scripts/audit/latest_quarter_reaches_engine.py || _note "$LINENO"
python3 scripts/audit/ttm_verified_before_use.py || _note "$LINENO"
python3 scripts/audit/identities_both_ways.py || _note "$LINENO"

# السوقُ الرئيسيُّ وحدَه بمعطياته الرسمية (‏D387 · بأمر المالك):
# 273 شركةً و22 قطاعاً، و«نمو» مستثنىً — فدمجُ سوقٍ موازٍ بالرئيسيّ
# يُرخي المسطرةَ ولا يوسّعها.
python3 scripts/audit/main_market_only.py || _note "$LINENO"

# فحصُ الرتبة — يشغّل المحرّكَ على عشيرةٍ كاملة لكلّ نمطٍ من الأحد عشر
# ويتحقّق أن الدرجةَ تتصاعد مع الجودة وتستعمل المدى، وأن الخطوطَ
# الحمراء تشتعل حين يجب وتصمت حين يجب. فحصٌ سلوكيّ لا قراءةَ نصّ:
# كشف أن «التمويل» كان يُقاس بمسطرة البنوك.
echo
python3 scripts/audit/rank_check.py || _note "$LINENO"

# اختبارُ القبول القطاعيّ — المادة ٥٢ من المواصفة التنفيذية. يثبت أن
# كلّ قطاعٍ من الاثنين والعشرين له نموذجُه الاقتصاديّ، وأن مؤشّراً لا
# يناسب بنيةَ قائمته لم يتسلّل إليه (لا تدفّقَ حرّاً للبنوك ولا جراهام
# للصناديق)، وأن الأوزان ‎40/25/20/15 لم تُمَسّ، وأن الدرجةَ تفرّق بين
# الجيّدة والرديئة في كلّ قطاعٍ لا في بعضها.
# (‏sector_check حُذف مع المحرّك الذي كان يفحصه — والحوكمةُ اليوم
#  يحرسها gov_one_engine و sector_tuning.)

# D146: الحصّةُ والذاكرةُ تعبران إقلاعَ الحاوية. كان العدّادُ في الرام
# فيعود صفراً مع كلّ بناء، وحدُّ المزوّد على عنوان الخادم لا يعرف ذلك —
# فنفدت مئةُ نداءٍ في إعادة جلبِ ما كان محفوظاً.
python3 scripts/audit/state_check.py || _note "$LINENO"

# D147: رقمان باسم «القيمة العادلة» — قيمتُنا المحسوبة، وهدفُ المحلّلين.
# فاختلفت صفحةُ الشركة عن صفحة السوق وعن نصّ الذكاء في رقمٍ يُبنى عليه قرار.
python3 scripts/audit/fv_single_source.py || _note "$LINENO"

# D148: `total_equity` اسمٌ لا وجودَ له في المصدر — فلم يُحسب roic قطُّ،
# وسقط قيدُ إعادة الاستثمار إلى العائد على حقوق الملكية. فحصٌ سلوكيّ:
# يغيّر الرافعةَ ويشترط أن يتغيّر الخصم.
python3 scripts/audit/fv_inputs.py || _note "$LINENO"

# D149: منطقُ بطاقة السلامة هو منطقُ الحوكمة في كلّ قسم. كان التحليلُ
# يستبدل ركنَ الجودة بدرجة المواصفة فتخرج الشركةُ الواحدة بدرجتين
# (‏67 في البطاقة و74 في صفحة الشركة).
python3 scripts/audit/gov_one_engine.py || _note "$LINENO"

# D152: التحسينُ القطاعيّ لا يتسرّب إلى غير أهله — والمسطرةُ العامّة
# بلا قطاعٍ تعطي الرقمَ نفسَه الذي كانت تعطيه قبله.
python3 scripts/audit/sector_tuning.py || _note "$LINENO"

# D157: اتّجاهُ قراءة المؤشّر يوافق وصفَه في المصدر — ثلاثةُ مقاييسِ
# تذبذّبٍ كانت تُقرأ صاعدةً فتُعدّ الشركةُ الأكثرُ تذبذباً أفضلَها.
python3 scripts/audit/panel_direction.py || _note "$LINENO"

# D150: ياهو المزوّد، والمستورَدُ من «إنفستنغ» يملأ الفراغَ ولا يستبدل
# رقماً منه. وغيابُ الملفّ حالةٌ عادية لا انقطاع.
python3 scripts/audit/investing_merge.py || _note "$LINENO"

# الاختبارُ العشوائيّ — مئاتُ الشركات بمدخلاتٍ لم تُصمَّم، بعضُها
# مستحيلٌ عمداً (إيرادٌ صفر · حقوقٌ سالبة · سنةٌ واحدة · بنودٌ ناقصة).
# يسأل: أيسقط المحرّك؟ أيُخرج رقماً خارج المدى؟ أيُدين على بيانٍ ناقص؟
# وهو عدسةُ مهندس اختبار الحدود في المجلس: يُختبَر بالمستحيل قبل الممكن.
echo
python3 scripts/audit/random_check.py 600 || _note "$LINENO"

# فحصُ القيمة العادلة — نصفُ الميزة الآخر. يشغّل النموذجَ ويتحقّق أنه
# يستجيب للربحية والمخاطرة والدَّين استجابةً صحيحة، وأن كلّ مخرَجٍ داخل
# حدّ العقل، وأن سعر الدخول دون القيمة، وأنه يمتنع حين يجب.
echo
python3 scripts/audit/value_check.py || _note "$LINENO"

# فحصُ القرار — السلسلةُ كاملةً من القوائم إلى الكلمة التي تُقرأ.
# القرارُ حصيلةُ الدرجة والقيمة معاً، وأوّلُ عطبٍ في هذا المشروع كان
# من هذا الباب: «شراء» وسعرُ السهم فوق القيمة المعروضة معه.
echo
python3 scripts/audit/decision_check.py || _note "$LINENO"

# D162 · D163: مقياسُ درجة السلامة يبلغ طرفيه بشركةٍ ممكنةِ الوجود،
# ولا تُقرأ خسارةٌ نازفةٌ نقداً «تغطيةً ممتازة». فحصٌ سلوكيّ: يبني
# شركاتٍ بأرقامٍ واقعيةٍ ويطالب الدرجةَ بأن توافق وصفَها.
echo
python3 scripts/audit/score_scale.py || _note "$LINENO"

# D166: القرارُ يخرج من مُنتِجٍ واحد، والشاشاتُ الثلاثُ تعرضه. كانت
# البطاقةُ تُخرج حكماً خاماً لم يمرّ على بوّابات الأمان الستّ فاختلفت عن
# تبويب الأداء في ١٦ من ٣٠ شركةً حقيقية، ورأيُ الذكاء يجتهد بلا علمٍ
# بالقرار. والطبقةُ الحيّة على الخادم:
#   docker exec sp_backend python /app/scripts/audit/one_decision.py --live
echo
python3 scripts/audit/one_decision.py || _note "$LINENO"

# D167: صفٌّ بلا درجةٍ يُفرَز آخِراً ولا يُسقط تبويبَ السوق كلَّه.
# `None < None` ترفع TypeError، فمتى تعذّرت الدرجةُ على شركتين انهار
# المسارُ كلُّه — مقيسٌ على الخادم.
echo
python3 scripts/audit/sort_none.py || _note "$LINENO"

# D168: الحفظةُ لا تُسلسل المخزنَ كلَّه ولا تحجب حلقةَ الأحداث. قِيست
# على الخادم ١٫٢٧٧ ثانيةً للحفظة الواحدة على ملفٍّ ٧٫٨ ميجابايت، ومسحُ
# السوق يحفظ أربعَ مئةِ مرّة. فحصٌ بالزمن: يبني مخزناً ضخماً ويقيس مئةَ
# حفظة — السلوكُ القديم ٩٠٫٦ ms للحفظة، والجديدُ دونَ ٠٫٠٢ ms.
echo
python3 scripts/audit/lastgood_write.py || _note "$LINENO"

# D423: والكتابةُ تدمج ولا تمحو ما كتبه غيرُها. قِيس على الخادم: الحصادُ
# «قُرئت 176» ثمّ صفرُ رمزٍ على القرص تحت market:xbrl، فتعذّرت مسحةُ
# التقييم في 269 ورقةً من 273 وخرج السوقُ كلُّه بلا سعرٍ عادل. فحصٌ
# بعمليتَين بترتيب الخادمِ مع الحاصد: تقرأ، ثمّ يكتب غيرُها، ثمّ تكتب هي.
echo
python3 scripts/audit/lastgood_no_clobber.py || _note "$LINENO"

# D424: تقريرُ المسحة يُسمّي سببَ التعذّر. خرجت «تعذّرت 268 من 273»
# بخطأٍ واحدٍ في سطرٍ واحدٍ مُمسَكٍ في مستوى debug، فلم يظهر سببُه في
# سجلّ الدورة. محرّكٌ يرفع في كلّ ورقة ⇒ التقريرُ يحمل اسمَ الخطأ ونصَّه.
echo
python3 scripts/audit/sweep_names_failure.py || _note "$LINENO"

# D425: تكلفةُ التمويل بأسمائها المنشورة — «finance cost» مفرداً في 11
# ورقةً والخريطةُ تعرف الجمعَ وحدَه. ويقيس الاتّجاهين: ما يُقرأ، وما يشبهه
# اسماً ويخالفه معنىً (مدفوعٌ نقداً · جزءُ الإيجار · صكوكٌ مملوكة) فلا يُقرأ.
echo
python3 scripts/audit/finance_cost_labels.py || _note "$LINENO"

# D428: لا اسمَ يُقرأ بعد حذفه. `_fv` حُذف في D386 وبقي قارئُه فسقط بناءُ
# جدول السوق ستّةَ أيام، ومعه ثلاثةٌ من العائلة نفسِها. صنفٌ لا تكشفه
# الفحوصُ السلوكيةُ إلا إن مرّت بالسطر عينِه — فيُمسَح الخادمُ كلُّه ساكناً.
echo
python3 scripts/audit/undefined_names.py || _note "$LINENO"

# D431: سعرٌ عادلٌ واحدٌ على الشاشات كلِّها — تقديرُ المحرّك. كان النسبيُّ
# إلى القطاع يلبس اسمَه في خمسة ملفّات: «واحدٌ فوق والثاني تحت».
python3 scripts/audit/one_fair_value_shown.py || _note "$LINENO"

# D432: خريطةُ القطاعات تعرض كلَّ درجةٍ حسبها المحرّك لا ما فُتح منها،
# وللسوق الرئيسيّ وحدَه.
python3 scripts/audit/sector_map_all_scores.py || _note "$LINENO"

# D433: لكلّ نمطٍ في المواصفة أركانٌ في مجلس الخبراء — `consumer_cyclical`
# كان غائباً فحُبست درجاتُ خمسَ عشرةَ شركةً قوائمُها كاملة.
python3 scripts/audit/every_archetype_has_pillars.py || _note "$LINENO"

# D434: جدولُ السوق يُقدَّم من المحفوظ لا بتشغيل المحرّك لكلّ صفّ (285.8 ثانية
# بارداً)، والخادمُ في الإنتاج بلا --reload.
python3 scripts/audit/screener_serve_no_engine.py || _note "$LINENO"

# D435: برنت مباشرٌ من مصدرٍ مقيس بطبقاتٍ مرتَّبة، والمؤجَّلُ موسوم، والغيابُ يُقال.
python3 scripts/audit/brent_live.py || _note "$LINENO"

# D436: حصّةُ ياهو — احتياطٌ للمستخدم لا تبلغه المهامُّ الخلفية.
python3 scripts/audit/yahoo_reserve.py || _note "$LINENO"

# D437: صقرُ يدُ التطبيق — يرى خلاصةَ المحرّكَين بأسمائها في التطبيق.
python3 scripts/audit/saqr_sees_engines.py || _note "$LINENO"
python3 scripts/audit/tasi_history_source.py || _note "$LINENO"
python3 scripts/audit/fv_shares_unit.py || _note "$LINENO"
python3 scripts/audit/global_chart_native.py || _note "$LINENO"
python3 scripts/audit/stock_fields_official.py || _note "$LINENO"
python3 scripts/audit/dividends_official.py || _note "$LINENO"
python3 scripts/audit/audit_shares_unit.py || _note "$LINENO"
python3 scripts/audit/sector_method_applied.py || _note "$LINENO"
python3 scripts/audit/finbrief_nonblocking.py || _note "$LINENO"
python3 scripts/audit/engine_cache_key.py || _note "$LINENO"
python3 scripts/audit/fv_publish_plausible.py || _note "$LINENO"
python3 scripts/audit/score_reacts_latest.py || _note "$LINENO"
python3 scripts/audit/stock_page_prewarm.py || _note "$LINENO"
python3 scripts/audit/decision_uses_shown_fv.py || _note "$LINENO"
python3 scripts/audit/sector_weights_applied.py || _note "$LINENO"
python3 scripts/audit/gauge_dot_plain.py || _note "$LINENO"
_node scripts/audit/gauge_knob_d982.mjs || _note "$LINENO"   # ‏D982: مقبضُ الأشرطة قلبٌ أبيضُ في طوقٍ داكنٍ بحدٍّ فاتح — بلا توهّجٍ ولا قصّ، وينتقل بانسياب
python3 scripts/audit/screener_fv_from_store.py || _note "$LINENO"
_node scripts/audit/d7m_logic.mjs || _note "$LINENO"
python3 scripts/audit/saudi_weekly_sunday.py || _note "$LINENO"
python3 scripts/audit/article_in_modal.py || _note "$LINENO"
python3 scripts/audit/tadawul_first_disclosure.py || _note "$LINENO"
python3 scripts/audit/fvm_logic.py || _note "$LINENO"
python3 scripts/audit/fvm_sector_sets.py || _note "$LINENO"
python3 scripts/audit/split_watch_d614.py || _note "$LINENO"
python3 scripts/audit/event_text_d620.py || _note "$LINENO"
python3 scripts/audit/market_blend_d623.py || _note "$LINENO"
python3 scripts/audit/fv_box_d629.py || _note "$LINENO"
python3 scripts/audit/material_events_d633.py || _note "$LINENO"
python3 scripts/audit/engines_v1_d634.py || _note "$LINENO"
python3 scripts/audit/tech_series_d636.py || _note "$LINENO"
python3 scripts/audit/quality_redline_d637.py || _note "$LINENO"
python3 scripts/audit/redline_score_d640.py || _note "$LINENO"
python3 scripts/audit/screener_live_d641.py || _note "$LINENO"
python3 scripts/audit/events_view_d644.py || _note "$LINENO"
python3 scripts/audit/events_dedupe_d651.py || _note "$LINENO"
python3 scripts/audit/chart_everywhere_d652.py || _note "$LINENO"
python3 scripts/audit/stars_lab_d608.py || _note "$LINENO"   # ‏D739: كان خارج اللجنة فسقط صامتاً — صفحةُ السهم ومختبرُ الأبحاث
python3 scripts/audit/tasi_intraday_d661.py || _note "$LINENO"
python3 scripts/audit/research_reports_d662.py || _note "$LINENO"
python3 scripts/audit/arc_reader_d733.py || _note "$LINENO"   # ‏D733: قارئُ الراجحي المالية الجديد — ملفُّ التقرير لا أيقونةُ الاشتراك
python3 scripts/audit/forecasts_all_d664.py || _note "$LINENO"
python3 scripts/audit/calendar_text_d665.py || _note "$LINENO"
python3 scripts/audit/unified_cards_d666.py || _note "$LINENO"
python3 scripts/audit/sharia_not_performance_d669.py || _note "$LINENO"
python3 scripts/audit/tadawul_calendar_d670.py || _note "$LINENO"
python3 scripts/audit/interest_coverage_d671.py || _note "$LINENO"
python3 scripts/audit/confidence_rule_d672.py || _note "$LINENO"
python3 scripts/audit/calendar_race_d673.py || _note "$LINENO"
python3 scripts/audit/stability_d675.py || _note "$LINENO"
python3 scripts/audit/ui_owner_notes_d677.py || _note "$LINENO"
_node scripts/audit/ui_d677.mjs || _note "$LINENO"
python3 scripts/audit/autopilot_sources_d680.py || _note "$LINENO"
python3 scripts/audit/ui_owner_notes_d683.py || _note "$LINENO"
_node scripts/audit/ui_d683.mjs || _note "$LINENO"
python3 scripts/audit/advisor_solutions_d686.py || _note "$LINENO"
python3 scripts/audit/ui_owner_notes_d687.py || _note "$LINENO"
_node scripts/audit/ui_d689.mjs || _note "$LINENO"
# D681 · D690: قرارُ الفرز هو قرارُ الصفحة — لا يمحوه امتناعُ مسحةٍ عابر، ويُقدَّم بسعر اللحظة لا بسعر حسابه
python3 scripts/audit/decision_serving_d690.py || _note "$LINENO"
# D693: تحليلُ الصفحة المخزَّن يتجدّد مع كلّ مسحةٍ تغيّر رقمَ اليوم — لا مع تاريخها وحدَه
python3 scripts/audit/official_key_d693.py || _note "$LINENO"
# D691: مفتاحُ «إظهار الساعة» يعمل — كان مُعلَناً في المخزن غيرَ منفَّذ فيرمي عند النقر
_node scripts/audit/ui_d691.mjs || _note "$LINENO"
# D694: الحوكمةُ تبويبٌ في المحفظة مكانَ المختبر، والمختبرُ تبويبٌ في تحليل الذكاء — والروابطُ القديمة تصل
_node scripts/audit/ui_d694.mjs || _note "$LINENO"
# D695: بطاقاتُ التوزيع النسبي بهويّة التطبيق — شريطُ وزنٍ ينزلق، والفائضُ بأسهمه
_node scripts/audit/ui_d695.mjs || _note "$LINENO"
# D697: المستشارُ الآليّ تبويبٌ ثالثٌ في تحليل الذكاء بجانب المختبر
# ‏D931 (المالك 2026-12-05: «احذف المستشار الآليّ»): تبويبُ المستشار محذوف — يحلّ محلّه ‏ai_tabs_d931.mjs · _node scripts/audit/ui_d697.mjs || _note "$LINENO"
_node scripts/audit/ui_d710.mjs || _note "$LINENO"
_node scripts/audit/ui_d712.mjs || _note "$LINENO"
_node scripts/audit/ui_d713.mjs || _note "$LINENO"
python3 scripts/audit/candles_tv_d713.py || _note "$LINENO"
python3 scripts/audit/committee_env_d714.py || _note "$LINENO"
python3 scripts/audit/deploy_complete_d715.py || _note "$LINENO"
# D716: عملُ النشر لا يخنق الخادم (‏909 م.ب) — لا بناءَ ولا لجنةَ كاملةَ في الدورة، وكلُّ ثقيلٍ خلف بوّابة الذاكرة
python3 scripts/audit/server_load_d716.py || _note "$LINENO"
# D717 · D718 (المالك): مستوياتٌ متّصلة · تاسي وحده شهريّاً لخمس سنواتٍ بفترة التقرير · لا أيقونةَ لمطابقة كشف الوسيط
python3 scripts/audit/owner_notes_d717.py || _note "$LINENO"
# D720 (المالك: «أرقامٌ ظالمة»): درجةُ الجودة المالية جودةُ القوائم — وحدةُ المديونية واحدة، والنموُّ عبر السنوات، والريتُ بمساره
python3 scripts/audit/finance_quality_d720.py || _note "$LINENO"
# D724: الكاشُ لا يحتفظ بالمنتهي في الذاكرة — ذاكرةُ الخادم لا تنمو ما دام قائماً
python3 scripts/audit/cache_purge_d724.py || _note "$LINENO"
# D725: تصحيحُ المركز نقطةُ مطابقةٍ في السجل — لا يمحوه تعديلٌ لاحق، ولا يُرفض بيعُ المصحَّح، ولا يُعدّ خطأً في فحص السلامة
python3 scripts/audit/reconcile_point_d725.py || _note "$LINENO"
python3 scripts/audit/auto_funding_d730.py || _note "$LINENO"   # ‏D730: تقسيمُ الشراء آليّاً بين إعادة الاستثمار والسيولة
_node scripts/audit/auto_funding_ui_d730.mjs || _note "$LINENO"
# D698: تقريرُ الشركة يحمل شموعَ الفترة كتقارير البنوك — ولا رسمَ مختلَقاً بلا شموع
_node scripts/audit/ui_d698.mjs || _note "$LINENO"
_node scripts/audit/ui_d711.mjs || _note "$LINENO"
python3 scripts/audit/fv_evidence_d700.py || _note "$LINENO"
python3 scripts/audit/fv_comprehensive_d701.py || _note "$LINENO"
python3 scripts/audit/finance_score_d703.py || _note "$LINENO"
python3 scripts/audit/capital_events_d674.py || _note "$LINENO"
python3 scripts/audit/tadawul_directory_d704.py || _note "$LINENO"
python3 scripts/audit/fair_target_split_d705.py || _note "$LINENO"
python3 scripts/audit/history_horizons_d706.py || _note "$LINENO"
_node scripts/audit/cards_d666.mjs || _note "$LINENO"
python3 scripts/audit/events_resilience_d656.py || _note "$LINENO"
python3 scripts/audit/disclosure_retry_d659.py || _note "$LINENO"
python3 scripts/audit/build_update_d657.py || _note "$LINENO"
python3 scripts/audit/universe_listed_d645.py || _note "$LINENO"
python3 scripts/audit/sector_tuning_d646.py || _note "$LINENO"
# D696: الأساسُ والمرشَّحُ في الجولة نفسِها (‏candidate_ab)، وكلُّ قياسٍ يُنسب إلى الشيفرة التي قاسها
python3 scripts/audit/candidate_ab_d696.py || _note "$LINENO"
python3 scripts/audit/engine_freeze_selftest.py || _note "$LINENO"
python3 scripts/audit/engine_freeze_d635.py || _note "$LINENO"
python3 scripts/audit/baseline_chain_d648.py || _note "$LINENO"
python3 scripts/audit/engine_ledger_d638.py || _note "$LINENO"
python3 scripts/audit/ledger_fp_d647.py || _note "$LINENO"
python3 scripts/audit/official_value_d649.py || _note "$LINENO"
python3 scripts/audit/close_sweep_d653.py || _note "$LINENO"
python3 scripts/audit/release_path_d654.py || _note "$LINENO"
python3 scripts/audit/report_fair_value_d655.py || _note "$LINENO"
python3 scripts/audit/single_path_d658.py || _note "$LINENO"
python3 scripts/audit/candidate_isolation_d650.py || _note "$LINENO"
python3 scripts/audit/pdf_statements.py || _note "$LINENO"
python3 scripts/audit/mobile_portfolio_d478.py || _note "$LINENO"
python3 scripts/audit/closed_positions_d480.py || _note "$LINENO"
python3 scripts/audit/tx_audit_d481.py || _note "$LINENO"
python3 scripts/audit/tx_invariants_d482.py || _note "$LINENO"
python3 scripts/audit/broker_reconcile_d483.py || _note "$LINENO"
python3 scripts/audit/cash_statement_d484.py || _note "$LINENO"
python3 scripts/audit/stock_page_d485.py || _note "$LINENO"
python3 scripts/audit/etf_nomu_d486.py || _note "$LINENO"
python3 scripts/audit/ebitda_d489.py || _note "$LINENO"
python3 scripts/audit/report_bidi_d479.py || _note "$LINENO"
python3 scripts/audit/health_logic.py || _note "$LINENO"
_node scripts/audit/mobile_walk.mjs || _note "$LINENO"
_node scripts/audit/align_d513.mjs || _note "$LINENO"
python3 scripts/audit/no_notes_d526.py || _note "$LINENO"
python3 scripts/audit/quarter_report_d528.py || _note "$LINENO"
python3 scripts/audit/history_stale_d530.py || _note "$LINENO"
python3 scripts/audit/sharia_icon_d532.py || _note "$LINENO"
python3 scripts/audit/start_page_d534.py || _note "$LINENO"
python3 scripts/audit/portfolio_isolation_d535.py || _note "$LINENO"
python3 scripts/audit/stars_page_d536.py || _note "$LINENO"
python3 scripts/audit/dividends_all_d541.py || _note "$LINENO"
python3 scripts/audit/fv_structure_d545.py || _note "$LINENO"
python3 scripts/audit/company_report_d544.py || _note "$LINENO"
python3 scripts/audit/stars_backtest_d546.py || _note "$LINENO"
python3 scripts/audit/research_model_d547.py || _note "$LINENO"
python3 scripts/audit/app_mind_d548.py || _note "$LINENO"
python3 scripts/audit/xbrl_perkey_d549.py || _note "$LINENO"
python3 scripts/audit/room_chart_d550.py || _note "$LINENO"
python3 scripts/audit/reit_advisor_d554.py || _note "$LINENO"
python3 scripts/audit/file_reader_d557.py || _note "$LINENO"
python3 scripts/audit/no_calls_d576.py || _note "$LINENO"
python3 scripts/audit/reit_interim_d574.py || _note "$LINENO"
python3 scripts/audit/decision_sync_d575.py || _note "$LINENO"
python3 scripts/audit/hist_structure_d577.py || _note "$LINENO"
python3 scripts/audit/sweep_verdicts_d578.py || _note "$LINENO"
python3 scripts/audit/fresh_quarters_d579.py || _note "$LINENO"
python3 scripts/audit/results_ann_d580.py || _note "$LINENO"
python3 scripts/audit/stock_warm_d581.py || _note "$LINENO"
python3 scripts/audit/cache_merge_d582.py || _note "$LINENO"
python3 scripts/audit/opinion_compact_d584.py || _note "$LINENO"
python3 scripts/audit/autopilot_d587.py || _note "$LINENO"
python3 scripts/audit/advisor_d567.py || _note "$LINENO"
python3 scripts/audit/advisor_d568_d569.py || _note "$LINENO"
python3 scripts/audit/advisor_weekly_d571.py || _note "$LINENO"

# D160 (عودة): لا فحصَ في اللجنة يكتب في بيانات المالك المتتبَّعة. عولج
# في أربعة سكربتاتٍ وتخلّف `rank_check` فعاد يلوّث lastgood.json ويمنع
# بناءَ الحزمة. فالحارسُ يقرأ قائمةَ اللجنة من run.sh نفسِه ويشترط تحويلَ
# مخزن الحالة **قبل** استيراد المحرّك — والمسابرُ اليدويةُ على الخادم
# خارج النطاق، فهي تقرأ المخزنَ الحقيقيَّ عن قصد.
echo
python3 scripts/audit/audit_sandbox.py || _note "$LINENO"

# D170: «نمو» لا تُعرض — الكونُ المعروض ٢٧٣ لا ٤٠٩. وتعريفُ السوق في
# `universe.py` وحدَه: كان الشرطُ منسوخاً نصّاً في ثلاثةِ مواضعَ وغائباً
# عن خمسة بينما `main_market` موجودةٌ ولا تُستعمل.
echo
python3 scripts/audit/main_market.py || _note "$LINENO"

# D171: ميزانُ خبراء الحوكمة مكوّنٌ واحدٌ لا نسختان. كان يُرسَم مرّتين —
# نافذةُ قسم الحوكمة وتبويبُ التقييم — فأُعيد تصميمُ إحداهما وبقيت
# الأخرى، فرأى المالكُ بطاقتين لِميزانٍ واحد.
echo
_node scripts/audit/one_board.mjs || _note "$LINENO"

# D172: نصُّ المالك عربيٌّ رسميّ. كان يُعرض «القاعدة 'hold_decent' تحققت:
# quality=59، safety=63» — معرّفُ قاعدةٍ وأسماءُ متغيّراتٍ داخلية في شاشةٍ
# يقرؤها المالك. فحصٌ سلوكيّ: يشغّل المحرّكَ ويفتّش النصَّ الخارج.
echo
python3 scripts/audit/owner_text.py || _note "$LINENO"

# D174: رقمان لا يحملان اسماً واحداً. «السعر العادل» المعروض هدفُ
# المحلّلين، وبوّابةُ القرار تحكم بتقديرنا المحسوب — فكانت الشاشةُ تقول
# «غير متوفّرة» ويقول القرارُ تحتها «فوق القيمة العادلة».
echo
python3 scripts/audit/two_values.py || _note "$LINENO"

# D181: هلالُ الشرعية أسودُ في المظهر الفاتح رغم صحّة ألوانه في المكوّن —
# `html.light svg { color: inherit }` ترجيحُها أعلى من صنف اللون فابتلعته.
# قِيس: ‎#111 للأحكام الثلاثة في الفاتح، وصحيحٌ في الداكن.
echo
python3 scripts/audit/sharia_ink.py || _note "$LINENO"

# محرّكُ القيمة العادلة — وحدةٌ خلف مفتاحٍ مغلقٍ لا تُعرض في شاشة. فحصُها
# تركيبيّ: يثبت أن الرياضيات والحُرّاس تعمل (سقفُ النموّ · قيدُ إعادة
# الاستثمار · الامتناعُ عند نقص البنود · أرضيةُ الدفترية · وسمُ الشاذّ).
# ولا يثبت شيئاً عن كفاية بيانات ياهو — ذاك قياسٌ حيٌّ على الخادم:
#   docker exec sp_backend python /app/scripts/audit/fair_value_acceptance.py
echo
python3 scripts/audit/fv_synthetic.py || _note "$LINENO"

# D182: صفُّ المجموع في جدول التوزيع — مجموعٌ مستهدفٌ يكتبه المالك، ومعدّلُ
# عائد توزيعاتٍ مرجّحٌ بالأوزان. والشركةُ بلا عائدٍ معلوم تخرج من البسط
# والمقام معاً: عدُّها صفراً يخفض المعدّل برقمٍ لا مصدرَ له.
echo
_node scripts/audit/alloc_totals.mjs || _note "$LINENO"
_node scripts/audit/alloc_price_d729.mjs || _note "$LINENO"   # ‏D729: سعرٌ يكتبه المالك في التوزيع النسبي
_node scripts/audit/liquidity_orders_d731.mjs || _note "$LINENO"   # ‏D731: إدارة السيولة أوامرُ آليّة
_node scripts/audit/trade_room_d732.mjs || _note "$LINENO"   # ‏D732: غرفة التداول — رسمٌ وقوائمُ مراقبة، وستوكاستيك وCVD
python3 scripts/audit/chart_bars_d735.py || _note "$LINENO"   # ‏D735: شموعُ الرسم نظيفة — لا تكرارَ ولا شمعةَ عطلة، وأيُّ إطارٍ مخصَّص
_node scripts/audit/pro_chart_d736.mjs || _note "$LINENO"   # ‏D736: الرسمُ الاحترافيّ — شموعٌ مقروءة ولوحاتٌ حقيقية وأدواتُ رسم، والقوائمُ يمينَ الشاشة
python3 scripts/audit/research_desk_d745.py || _note "$LINENO"   # ‏D745: قسمُ الأبحاث — مصادرُ موثّقة وتوصياتٌ بدليلين وتقريرٌ يوميٌّ إلى تلغرام
python3 scripts/audit/research_paper_d746.py || _note "$LINENO"   # ‏D746: ورقةُ التقرير اليوميّ على هيئة بيوت الأبحاث — مؤرّخةٌ وبلا مصادر
python3 scripts/audit/d7m_report_d756.py || _note "$LINENO"   # ‏D756: مؤشّرُ دحم في التقرير مطابقٌ للرسم، وتقريرٌ واحدٌ يُرسَل، وصفحاتُ A4 لا تفيض، وأدواتُ الرسم
python3 scripts/audit/option_picks_d759.py || _note "$LINENO"   # ‏D759: مُنتقي عقود الخيارات طويلة الأجل — المسارُ والأخبارُ والعقدُ ضمن الميزانية
_node scripts/audit/option_picks_d759.mjs || _note "$LINENO"   # ‏D759: تبويبُ «عقود الخيارات» في المختبر — الخانةُ والصفقاتُ بمبرّراتها
python3 scripts/audit/live_options_d761.py || _note "$LINENO"   # ‏D761: حالةُ السوق والسعرُ الحيّ واليونانياتُ والتحليلُ الذكيّ والأحداثُ الاقتصادية
python3 scripts/audit/session_clock_d1265.py || _note "$LINENO"   # ‏D1265: حالُ السوق على الساعة لا على مصدرٍ متأخّرٍ ربعَ ساعة، ومعها ما بقي
_node scripts/audit/live_options_d761.mjs || _note "$LINENO"   # ‏D761: شارةُ السوق والسعرُ المتحرّك وسلسلةُ إنتراكتف بروكرز والتحليلُ الذكيّ والبحث
python3 scripts/audit/saqr_d763.py || _note "$LINENO"   # ‏D763: صقر — دفترُه وقواعدُ دخوله وخروجه وبوّاباتُه وأوامرُ المالك، والتقريرُ في مفكرة السوق
python3 scripts/audit/saqr_d764.py || _note "$LINENO"   # ‏D764: صقر للسوقين — دفترٌ لكلٍّ وعمولاتُه، والسهمُ بدل العقد، والسعوديّ بالنتائج وتاسي والأحداث، والشعار
python3 scripts/audit/saqr_d766.py || _note "$LINENO"   # ‏D766: صقر يغطّي كلَّ ورقةٍ لها عقودُ خيارات، والأساسُ قبل الفنّ
python3 scripts/audit/saqr_d767.py || _note "$LINENO"   # ‏D767: صقرُ التداول بلا تلغرام، وأوامرُ المالك، وبلا IBKR، والسعوديُّ بنبض سوقه
python3 scripts/audit/saqr_d768.py || _note "$LINENO"   # ‏D768: صقرٌ الأمريكيّ وحشٌ شرسٌ بأمر المالك (100$ للصفقة · هدفُ اليوم)، وكلُّ صفقةٍ بوقتها
python3 scripts/audit/saqr_d769.py || _note "$LINENO"   # ‏D769: صقرٌ موحَّد — المحفظةُ داخله، والإغلاقُ بسعر السوق، وقيمةُ المحفظة الآن، واختر عقداً بنفسك
python3 scripts/audit/saqr_d771.py || _note "$LINENO"   # ‏D771: صقرٌ سكرتيرٌ ومنفّذ — قائمةُ العقود الطويلة، وأوامرُ المالك، والتداولُ الآليُّ بأمره
python3 scripts/audit/saqr_d774.py || _note "$LINENO"   # ‏D774: قائمةُ صقر تبدأ بالسائل وتنمو في الجلسة، ولكلّ سهمٍ سببُ امتناعه
python3 scripts/audit/saqr_d775.py || _note "$LINENO"   # ‏D775: ميزانيةُ العقد بيد المالك كلَّ يوم — والقائمةُ تُعرض بها فوراً
python3 scripts/audit/saqr_d776.py || _note "$LINENO"   # ‏D776: فريقُ صقر — ستّةُ خبراء ونسبةُ نجاحٍ يختار المالكُ حدَّها وسجلٌّ يقيس الفعليّ
python3 scripts/audit/saqr_d777.py || _note "$LINENO"   # ‏D777: تذكرةُ الأمر كإنتراكتف بروكرز بالعربية، و«عقودُ الخيارات» داخل صقر
python3 scripts/audit/saqr_d779.py || _note "$LINENO"   # ‏D779: التداولُ الآليُّ يشتري من «عقود الخيارات»
python3 scripts/audit/saqr_d780.py || _note "$LINENO"   # ‏D780: «أغلق الآن» و«أغلق بسعرٍ محدَّد» للمركز القائم
python3 scripts/audit/chart_d781.py || _note "$LINENO"   # ‏D781: «+» للقائمة، وطيُّ أسماء المؤشّرات، والضغطُ على المؤشّر يفتح إعداداته
python3 scripts/audit/chart_d782.py || _note "$LINENO"   # ‏D782: «تحليلُ الرسم» المحروس، والأحداثُ بالعربية وللسوقين، والسعرُ كلَّ ثانيتين، و«المؤشرات» على الخادم
_node scripts/audit/pulse_d782.mjs || _note "$LINENO"   # ‏D782: حسابُ لوحتي قوّة الاتجاه والسيولة على مساراتٍ معلومة
_node scripts/audit/chart_d782.mjs || _note "$LINENO"   # ‏D782: اللوحتان، وزرُّ التحليل، والأحداثُ السعوديّة، والإطاراتُ الثلاثة، والشاشاتُ الأربع، وترسُ القوائم
python3 scripts/audit/chart_d783.py || _note "$LINENO"   # ‏D783: ترسُ القوائم وترتيبُها، والترندُ بلونيه، والفيبو أربعَ عشرة، والأرقامُ عمودٌ واحد
_node scripts/audit/chart_d783.mjs || _note "$LINENO"   # ‏D783: التسميةُ والحذفُ والترتيبُ من الترس، وترتيبُ العناصر بانزلاق، والترندُ في الإعدادات، وأربعَ عشرةَ مستوىً
python3 scripts/audit/chart_d784.py || _note "$LINENO"   # ‏D784: «مختصر» ستّة، ومحرّكُ الرسم ومسحُه اليوميّ، وصقرٌ السعوديّ ودفترُ العقود يختاران بالرسم
_node scripts/audit/chart_d784.mjs || _note "$LINENO"   # ‏D784: مطابقةُ حساب الخادم للواجهة، ونافذةُ Stoch RSI، وتبويبُ «الفرص» للسوقين
python3 scripts/audit/chart_d786.py || _note "$LINENO"   # ‏D786: مجلسُ صقر — سبعةُ أعضاء (المسارُ القديمُ نفسُه · الرسم · تتابعُ الأرباع · الأخبار · الأحداث · الحيتان · المحلّلون) و«الرابط» المحروس
_node scripts/audit/chart_d786.mjs || _note "$LINENO"   # ‏D786: المجلسُ على بطاقة الفرصة و«لماذا» و«الرابط» والمستبعَد وشارةُ «عقود الخيارات» — تباينٌ ولمسٌ وحركة
python3 scripts/audit/chart_d787.py || _note "$LINENO"   # ‏D787: دليلُ «تداول» الحيُّ للبحث («حديد وطني» 1325)، والشعارُ السعوديُّ من خادمنا، والفرصُ بلا مرشّح المدّة، وصقرٌ بلا شرح
_node scripts/audit/chart_d787.mjs || _note "$LINENO"   # ‏D787: الشاشاتُ الثلاث وبحثُ كلّ شاشةٍ والتكبير، والرمزُ المنسوخ، ودليلُ العقود في السلسلة، وأنوارُ صقر
python3 scripts/audit/chart_d788.py || _note "$LINENO"   # ‏D788: فراغُ الرسم، والأخبارُ العالمية رأسُ صفحتها، ومبدّلُ محفظة التقرير، وعقلُ صقر الواحد و«نظرتُنا» منه
_node scripts/audit/chart_d788.mjs || _note "$LINENO"   # ‏D788: مبدّلُ «محفظة التقرير» — بلا محفظة · كلّ المحافظ · محفظةٌ بعينها
python3 scripts/audit/us_stocks_d789.py || _note "$LINENO"   # ‏D789: السهمُ الأمريكيّ — السعرُ بالدولار والمالُ كلُّه بالريال بسعر صرف العملية، والسعوديُّ بتّاً بتّاً كما كان
_node scripts/audit/us_stocks_d789.mjs || _note "$LINENO"   # ‏D789: الحيازاتُ ونافذةُ المعاملة و«إضافة شركة» للسهم الأمريكيّ
_node scripts/audit/troom_wide_d790.mjs || _note "$LINENO"   # ‏D790: «تكبيرُ الشاشات» معتمٌ في المظهرين، يملأ النافذة، وعمودا الثلاث متساويان
python3 scripts/audit/widget_d791.py || _note "$LINENO"   # ‏D791: ملخّصُ ويدجت الآيفون برمزٍ مستقلّ مُجزَّأ — وأرقامُه أرقامُ المقياس الموحّد، والرئيسيةُ على قاعدةٍ جديدة غيرُ مؤرشفة
_node scripts/audit/widget_d791.mjs || _note "$LINENO"   # ‏D791: بطاقةُ «ويدجت الآيفون» في الإعدادات، وسكربتُ Scriptable المنسوخ يُشغَّل في محاكيه
python3 scripts/audit/tadawul_preopen_d793.py || _note "$LINENO"   # ‏D793: قبل أوّل صفقةٍ في اليوم السعرُ هو الإغلاقُ السابق — لقطةُ ما قبل الافتتاح لا تفقد السعر
_node scripts/audit/troom_d794.mjs || _note "$LINENO"   # ‏D794–D799: الصفُّ الخارجيّ والتكبيرُ كأوّلِ مرّة، والإطاراتُ المفضّلة، والموازينُ بلا أرقام، ولوحةُ الألوان، والفيبو ثابتةٌ على الشموع
_node scripts/audit/troom_d801.mjs || _note "$LINENO"   # ‏D801–D805: أيقونةُ الشاشة المختارة، و«الشاشات» بجانب الإطارات، وعقودُ «أبل» من البحث، والفواصلُ تُسحب، والمفضّلة، ولا مِهماز
_node scripts/audit/troom_d810.mjs || _note "$LINENO"   # ‏D810–D813: النقرتان تكبّران المؤشّرَ وحده، و«ثلاث شاشات» وحدها و«إنشاء لوحة جديدة»، والمؤشّراتُ والسلعُ في بحث كلّ شاشة، وإخفاءُ خطّ ستوكاستيك يُطبَّق
python3 scripts/audit/perf_d814.py || _note "$LINENO"   # ‏D814: أسعارُ المجموعة بنداءٍ واحدٍ ومهلة، والمسحُ بقراءاتٍ متوازية وأزمنةِ مراحل
_node scripts/audit/perf_d814.mjs || _note "$LINENO"   # ‏D814: كلُّ صفحةٍ تُنزَّل حين تُفتح، والإطاراتُ المفضّلةُ تُجلب سلفاً فيُرسم التبديلُ فوراً
_node scripts/audit/report_d815.mjs || _note "$LINENO"   # ‏D815 · D817: التقريرُ على الجوال كالحاسوب، والعنوانُ في تحليل السوق، والإجراءاتُ بعرض الصفحة بلا قصّ
python3 scripts/audit/research_desk_d816.py || _note "$LINENO"   # ‏D816: التقريرُ كاملٌ بالتطبيق وحده حين يغيب تقريرا البيتين
python3 scripts/audit/volume_profile_d818.py || _note "$LINENO"   # ‏D818: الفوليوم بروفايل للسوقين — جدارُ الحجم يُسقط العقد، والهدفُ عقدةُ الحجم، ووقفُ السعوديّ تحت قاعدته، و«الحجم» شاهدُ صقر
_node scripts/audit/volume_profile_d818.mjs || _note "$LINENO"   # ‏D818: السلسلةُ تُعلِّم أسعارَ التنفيذ على البروفايل بمفتاحٍ ووسومٍ مقروءةٍ في المظهرين
python3 scripts/audit/saqr_bot_d819.py || _note "$LINENO"   # ‏D819: صقرٌ على تلغرام بستّة أبوابٍ والتقريرِ اليوميّ، وسؤالُه يُجاب من عمله بأرقامه
_node scripts/audit/ui_d823_d824.mjs || _note "$LINENO"   # ‏D823 · D824: سهمُ حفظ التقرير يهبط ولا يدور، وانتظارُ تحليل الرسم صفٌّ واحدٌ بعدّادٍ مرتّب
python3 scripts/audit/report_pdf_d825.py || _note "$LINENO"   # ‏D825: ملفُّ التقرير يُطبع مرّةً ويُعَدّ عند فتح الورقة — لا متصفّحَ في كلّ ضغطة
_node scripts/audit/chart_cache_d826.mjs || _note "$LINENO"   # ‏D826: الإطاراتُ تبقى في ذاكرة المتصفّح نصفَ ساعة وتُجلب عند الاقتراب منها
python3 scripts/audit/report_d827_d830.py || _note "$LINENO"   # ‏D827 · D829 · D830: الملفُّ المطبوعُ بلا قصّ، والترويسةُ «قسم الأبحاث» وحدَه، والملفُّ يُعرض في قارئ المتصفّح بلا تحذير
_node scripts/audit/reader_d828.mjs || _note "$LINENO"   # ‏D828: قارئُ التقرير على الجوال بملء الشاشة — إصبعان ونقرتان وأزرارُ تكبير
_node scripts/audit/saqr_dial_d831.mjs || _note "$LINENO"   # ‏D831 · D836 · D837: قرصُ صقر — الأسماءُ على أقواسٍ بين دائرته وأيقوناتها، والأيقوناتُ بنفسجيّةٌ تصلها أسلاكٌ من تحته والحالُ في السلك، والفونيكسُ 62٪ من القرص يتوهّج ويرفرف ولا يغطّي اسماً
python3 scripts/audit/opp_advice_d838.py || _note "$LINENO"   # ‏D838: التحليلُ من الفرصة بآجال مدّتها، وسببُ «لا عقد» بالأعداد
_node scripts/audit/opp_advice_d838.mjs || _note "$LINENO"   # ‏D838: دليلُ السلسلة لا يرشّح عقداً لا يُتداول، و«الميزانية» بلا دولار
_node scripts/audit/pos_chart_d839.mjs || _note "$LINENO"   # ‏D839: رسمُ العقد أو سهمه داخل بطاقة المركز، والأسبابُ تحت «لماذا» — والبطاقةُ لا تكبر
python3 scripts/audit/saqr_decision_d840.py || _note "$LINENO"   # ‏D840: قرارٌ واحد — «مناسب» في العقود والتحليل الذكيّ ما يشتريه صقر وحده
python3 scripts/audit/perf_d843.py || _note "$LINENO"   # ‏D843: رقيبُ الحلقة يسمّي ما يحبس الخادم، ولسانُ الأخبار خفيف، ولا حفظَ لما لم يتغيّر
python3 scripts/audit/liquidity_d847.py || _note "$LINENO"   # ‏D847: الدفعةُ إجماليُّ الخطّة ÷ N، والشركةُ رابطٌ إلى صفحتها
python3 scripts/audit/screens_sync_d849.py || _note "$LINENO"   # ‏D849: تقسيمُ الشاشات واحدٌ بين الأجهزة، وزرُّه في الصفّ الأوّل
python3 scripts/audit/corp_events_d848.py || _note "$LINENO"   # ‏D848: أحداثُ الشركة في الصفّ الأوّل وعلى شموع الرسم
python3 scripts/audit/corp_split_d983.py || _note "$LINENO"   # ‏D983: «تجزئة» بمعاملها الرسميّ من نصّ الإفصاح، والعمليّةُ الواحدة حدثٌ واحدٌ بمراحله
python3 scripts/audit/chart_app_d850.py || _note "$LINENO"   # ‏D850: تطبيقُ الرسم المستقلّ للشاشة الرئيسية
python3 scripts/audit/advisor_tabs_d851.py || _note "$LINENO"   # ‏D851: المستشارُ الآليّ — القرارُ أوّلاً والباقي في تبويبات
python3 scripts/audit/price_sync_d852.py || _note "$LINENO"   # ‏D852: رقمٌ واحدٌ في الرسم والقائمة، وتاسي من «تداول»
python3 scripts/audit/corp_events_d854.py || _note "$LINENO"   # ‏D854: أيقوناتُ الأحداث في حافّة الرسم السفلى، ومفتاحُها، وقسمُها في «الأحداث»
python3 scripts/audit/earnings_tone_d855.py || _note "$LINENO"   # ‏D855: أيقونةُ الأرباح بلون نتيجتها
python3 scripts/audit/side_remove_d856.py || _note "$LINENO"   # ‏D856: ✕ بجانب كلّ شركةٍ في القوائم
python3 scripts/audit/rsi_div_d857.py || _note "$LINENO"   # ‏D857: RSI السادة بترنده وتباعده، وصقر يقرأ التباعد
python3 scripts/audit/mobile_room_d858.py || _note "$LINENO"   # ‏D858–D861: الشاشاتُ في صفّها على الجوال · جلبُ الشموع مسبقاً · بيانُ تطبيق الرسم · لا «جفاف سيولة»
python3 scripts/audit/report_tasi_d863.py || _note "$LINENO"   # ‏D863: تاسي في تقارير المحفظة هو رسمُ قسم الأبحاث بعينه
python3 scripts/audit/corp_icons_d864.py || _note "$LINENO"   # ‏D864 · D865: أيقوناتُ الأحداث دوائرُ بحدٍّ والتجزئةُ برتقاليّة، وبطاقتُها عند الضغط
_node scripts/audit/corp_card_d865.mjs || _note "$LINENO"   # ‏D865: الضغطُ على أيقونةٍ يُظهرها وجاراتِها في بطاقة
python3 scripts/audit/backup_d868.py || _note "$LINENO"   # ‏D868: النسخُ الليليّ المشفّر إلى قوقل درايف — بلا سرّ، ويُستعاد
python3 scripts/audit/server_cleanup_d870.py || _note "$LINENO"   # ‏D870: تنظيفُ الخادم يسمّي ما يحذفه وينسخه أوّلاً ولا يمسّ التطبيقَ الرئيسيّ
python3 scripts/audit/migrate_d874.py || _note "$LINENO"   # ‏D874: النقلُ إلى Lightsail — بلا سرٍّ يمرّ، ولا تطبيقان كاملان معاً، وإن تعثّر التحويلُ عاد القديم
python3 scripts/audit/https_d875.py || _note "$LINENO"   # ‏D875: https بالاسم — شهادةٌ تتجدّد وحدها، ولا يسقط الموقعُ في أيّ خطوة
python3 scripts/audit/accounts_d878.py || _note "$LINENO"   # ‏D878: واجهةُ الزائر لا تكشف المالك، ولا تسجيلَ جديد، والحساباتُ بأدوارها
_node scripts/audit/landing_d878.mjs || _note "$LINENO"   # ‏D878: الواجهةُ في المتصفّح — المظهران، والزاوية، واللوحة، وتقليلُ الحركة
python3 scripts/audit/accounts_d879.py || _note "$LINENO"   # ‏D879: قاعدةٌ لكلّ حساب — لا يرى أحدٌ أرقامَ المالك ولا يكتبها، والتسجيلُ بحدّ، ولوحةُ المالك
_node scripts/audit/accounts_ui_d879.mjs || _note "$LINENO"   # ‏D879: الحسابُ الآخر لا يرى ما للمالك، ولوحةُ المالك في المظهرين، وشريطُ العرض
python3 scripts/audit/accounts_copy_d880.py || _note "$LINENO"   # ‏D880: نسخُ محفظةٍ إلى حساب — المالكُ يُقرأ ولا يُمسّ، والنسخُ ذرّيّ، والخاملُ بلا ذاكرة
python3 scripts/audit/notes_scope_d881.py || _note "$LINENO"   # ‏D881: ملاحظةٌ بنطاقٍ غير صحيح تُرفض برسالةٍ (422) لا خطأَ خادم (500)، والفارغةُ لا تُحفظ
_node scripts/audit/identity_d883.mjs || _note "$LINENO"   # ‏D883: الداخلُ الجديد لا يرث ذاكرةَ من خرج ولا محفوظاتِه ولا ترتيبَه — ‏D886 · D885 · D887 في الواجهة
python3 scripts/audit/accounts_d885.py || _note "$LINENO"   # ‏D885: التقريرُ اليوميّ لغير المالك تقريرُ السوق وحده — ‏D887 التقاريرُ من قاعدته · D884 الفيواب · D886 الترتيب
_node scripts/audit/settings_nav_d888.mjs || _note "$LINENO"   # ‏D888: الإعداداتُ بأقسامٍ مجمَّعة — لوحةٌ على الحاسوب وقائمةٌ تفتح صفحةً على الجوّال، بالتباين والحركة
_node scripts/audit/vite_stop_d890.mjs || _note "$LINENO"   # ‏D890: فحصُ المتصفّح يُغلق خادمَ معاينته كلَّه وإن شُغّل وحده — لا ‏npx يتيّم حفيدَيه، والنمطُ يعرف الصيغتين، ولا تبدأ جولةٌ وخادمٌ موازٍ يعمل
python3 scripts/audit/stock_warm_d891.py || _note "$LINENO"   # ‏D891: تجهيزُ صفحات الأسهم للسعوديّة وحدها — لا يُلصق ‏.SR برمزٍ أمريكيٍّ ولا بمؤشّرٍ ولا بعقد خيار فيُستنزف ياهو
python3 scripts/audit/client_ip_d893.py || _note "$LINENO"   # ‏D893: حدُّ محاولات الدخول لا يُتجاوز بتزوير X-Forwarded-For، وكلمةُ مرور المالك 8 أحرف، ومنفذا الخادم والواجهة على 127.0.0.1
python3 scripts/audit/finance_core_d894.py || _note "$LINENO"   # ‏D894: حساباتُ المحفظة الأساسيّة تطابق حساباً يدوياً مستقلّاً — من الواجهة البرمجيّة إلى الرقم، والمرفوضُ لا يُحفظ، وحذفُ البيع يعيد المركز والنقد
python3 scripts/audit/safe_fixes_d894.py || _note "$LINENO"   # ‏D894: الاستعادةُ بنسخة أمانٍ قبلها، وبلا نصّ استثناءٍ خام، والوثائقُ مغلقة، ومجرى الأسعار بسقف، والترحيلُ مشروط
python3 scripts/audit/email_auth_d892.py || _note "$LINENO"   # ‏D892 · D899: التسجيلُ بالبريد وتأكيدُه والاستعادةُ برابطٍ إليه تحت سقوفٍ لا تُتجاوز — والخطأُ في كلمة المرور الحاليّة 400 لا 401
_node scripts/audit/email_ui_d892.mjs || _note "$LINENO"   # ‏D892: «نسيت كلمة المرور؟» والتسجيلُ بالبريد وصفحةُ الرابط — في المتصفّح
python3 scripts/audit/committee_preflight_d898.py || _note "$LINENO"   # ‏D898: لا تبدأ اللجنةُ وقاعدةُ الاختبار لا تردّ — تُقال في الثانية الأولى لا بعد أربعين دقيقة
python3 scripts/audit/lanes_d1109.py || _note "$LINENO"   # ‏D1109: الحاراتُ لا تُسقط فحصاً ولا تُخفي سقوطاً ولا تخلط مخرَجاً
python3 scripts/audit/deps_d896.py || _note "$LINENO"   # ‏D896: مكتباتُ الخادم فوق حدّ الإصلاح والمثبَّتُ هو المشحون، ورفعُ الكتاب لا يحجز اتّصالةَ القاعدة، وطريقُ الترقية بحفظٍ وفحصٍ ورجوع
python3 scripts/audit/deps_d966.py || _note "$LINENO"   # ‏D966: ‏curl_cffi و‏cryptography و‏protobuf فوق حدّ الإصلاح، و‏PyJWT بدلَ ‏jose (ولا ‏ecdsa)، والجلبُ بانتحال البصمة باقٍ
python3 scripts/audit/deps_image_d973.py || _note "$LINENO"   # ‏D973: ترقيةُ التبعيّات تسِم صورةَ الخادم باسمها، ولا اسمَ يشير إلى غير صورة حاويته
python3 scripts/audit/schema_ledger_d969.py || _note "$LINENO"   # ‏D969: دفترُ المخطّط — كلُّ خطوةِ ترحيلٍ بنتيجتها لكلّ قاعدة، ورقمُ إصدار، ولا يمسّ بيانات المالك
_node scripts/audit/widget_saqr_d900.mjs || _note "$LINENO"   # ‏D900: زرُّ صقر في الويدجت المتوسّط والكبير، ورسائلُه تذكر الخادمَ الذي يقرؤه، وخطؤه رسالةٌ عربية، و«لم يتّصل» في البطاقة
python3 scripts/audit/report_d902.py || _note "$LINENO"   # ‏D902: التقريرُ اليوميّ — أفضلُ أسهم التوزيعات المنتظمة والتملّكُ الأجنبيّ (بالقيمة وبالنسبة) مكانَ ثلاثة جداول، والأخبارُ عشرٌ وعشر، والطباعةُ تسعها
python3 scripts/audit/report_d904.py || _note "$LINENO"   # ‏D904: جدولا التقرير على أساسٍ واحدٍ للأسهم — القيمةُ بالأسهم المصدرة اليوم، والتوزيعاتُ لا تُجمع على أساسين (منحةٌ أو تجزئةٌ داخل سنتها)
python3 scripts/audit/mail_copy_d905.py || _note "$LINENO"   # ‏D905: رسائلُ البريد بشعار التطبيق وبلا تبريرٍ لغرضه، ومدّةُ الرابط المكتوبةُ هي مدّتُه في الشفرة
_node scripts/audit/profile_email_d905.mjs || _note "$LINENO"   # ‏D905: الملفُّ الشخصيّ — X حمراءُ أعلى يسار الصورة، ومسحٌ داخل خانة الاسم، والبريدُ بحاله وزرِّ «تغيير»
python3 scripts/audit/widget_logo_d906.py || _note "$LINENO"   # ‏D906: شعاراتُ الويدجت صورٌ يقرؤها Scriptable — الخادمُ يرسم الـSVG بالمتصفّح دفعةً، ونقطةُ القائمة تحمل حالةَ السوق
_node scripts/audit/widget_look_d906.mjs || _note "$LINENO"   # ‏D906: الويدجت كتريدنق فيو — أسودُ تامّ وألوانٌ مشبعة وشعارٌ دائريّ وصقرٌ وحالةُ السوق في الرأس
python3 scripts/audit/saqr_algo_d908.py || _note "$LINENO"   # ‏D908: خوارزميةُ صقر — الأساسُ أوّلاً ثمّ دحم وستوكاستيك RSI وRSI مع التباعد على الرسم، وشارتُ العقد، والخروجُ بانقلابها
_node scripts/audit/opps_card_d907.mjs || _note "$LINENO"   # ‏D907: بطاقةُ الفرصة أنيقةٌ نظيفة — ما يُقرَّر به على سطحها وصفُّ الخوارزمية، والباقي تحت «التفاصيل»
python3 scripts/audit/saqr_sa_d909.py || _note "$LINENO"   # ‏D909: تاسي الهابطُ نصفُ الحجم والصاعدُ وحده لا بوّابة (‏D809)، و«انقلب» بعد الدخول وحده
python3 scripts/audit/saqr_active_d977.py || _note "$LINENO"   # ‏D977: صقر الأمريكيّ يملأ مقاعدَ ميزانيته بالفرص القويّة — لا خمول
python3 scripts/audit/saqr_budget_d979.py || _note "$LINENO"   # ‏D979: الميزانيةُ المناسبة لفرص اليوم — مقاسةٌ من السوق، والعائدُ من سجلّ صقر بعد ثلاثين صفقة
_node scripts/audit/tab_wheel_d980.mjs || _note "$LINENO"   # ‏D980 · D981: «المحفظة والمتابعة» تبويبٌ واحد، وأسطوانةُ الرموز و«إخفاء الشريط» في الرسم المكبَّر
_node scripts/audit/dock_d986.mjs || _note "$LINENO"   # ‏D986: التكبيرُ في الجوال كبسولتان كتريدنق فيو، والأسطوانةُ تتبع الإصبعَ نفسَه (لمسٌ حقيقيّ)
_node scripts/audit/chart_auto_d994.mjs || _note "$LINENO"   # ‏D994: «تلقائي» مطفأٌ افتراضياً في الغرفة — الفأرةُ تحرّك الأسعارَ بالسحب كالإصبع
_node scripts/audit/chart_plus_d995.mjs || _note "$LINENO"   # ‏D995: زائدُ المؤشّر — تنبيهُ سعرٍ (هدف · وقف) أو ملاحظةٌ على الرسم، والنافذةُ المنبثقةُ بعلامة X
python3 scripts/audit/price_alerts_d995.py || _note "$LINENO"   # ‏D995: الفاحصُ كلَّ دقيقة لكلّ حساب، وإشعارُ الجوال مشفّراً (‏RFC 8291) بلا تلغرام، والبريدُ المؤكَّد وحدَه
_node scripts/audit/room_rows_d996.mjs || _note "$LINENO"   # ‏D996: صفُّ الشركة أعلى الرسم دائماً وشريطُ أدواته أسفلَ الشاشة في التكبير، وأحداثُ الشركة مطويّةٌ بسهم
_node scripts/audit/chart_lines_d998.mjs || _note "$LINENO"   # ‏D998: زائدٌ رماديٌّ وخطٌّ أو تنبيهٌ يُسحب ويُسمّى ويُلوَّن
python3 scripts/audit/alert_lines_d998.py || _note "$LINENO"   # ‏D998: موضعُ النصّ ولونُه مصفّيان ومحفوظان
python3 scripts/audit/stale_off_ram_d999.py || _note "$LINENO"   # ‏D999 · ‏D1224: نسخُ الشموع الاحتياطيّة وتاريخُ الأسعار اليوميّ على القرص لا في الذاكرة
python3 scripts/audit/last_seen_d1003.py || _note "$LINENO"   # ‏D1003: آخرُ ظهورٍ لكلّ حسابٍ من جلساته
python3 scripts/audit/private_fetch_d1005.py || _note "$LINENO"   # ‏D1005: الخادمُ يسحب برمز المهمّة — النشرُ لا يتعطّل إن صار المستودعُ خاصّاً
python3 scripts/audit/card_tech_d1007.py || _note "$LINENO"   # ‏D1007: سطرُ الرسم الفنيّ المختصر على بطاقات الفرص والعقود
python3 scripts/audit/ema_defaults_d1009.py || _note "$LINENO"   # ‏D1009: متوسّطُ 50 برتقاليّ، و20 و50 يعملان افتراضاً
python3 scripts/audit/saqr_funnel_d1013.py || _note "$LINENO"   # ‏D1013: صقر الأمريكيّ يشتقّ العقودَ من فرص اليوم حين يقصر الدفتر
python3 scripts/audit/uoa_d1014.py || _note "$LINENO"   # ‏D1014: الصفقاتُ غير الاعتيادية — الذروةُ والمحقَّقُ بقاعدةٍ معلنة
_node scripts/audit/uoa_ui_d1014.mjs || _note "$LINENO"   # ‏D1014: تبويبُ الصفقات غير الاعتيادية — اللوحةُ والتقسيمُ والقائمة في المظهرين
python3 scripts/audit/presession_d1018.py || _note "$LINENO"   # ‏D1018: خطّةُ ما قبل الافتتاح — الفجوةُ والتدفّقُ وفرصةُ صقر
python3 scripts/audit/fwd_d1024.py || _note "$LINENO"   # ‏D1024: الاختبارُ الأماميّ — الصفقاتُ غيرُ الاعتيادية باتّجاه السوق بدفتر صقر
python3 scripts/audit/trend_d1025.py || _note "$LINENO"   # ‏D1025: قاعدةُ الاتّجاه المقيسةُ على 22 سنة
python3 scripts/audit/vol_d1032.py || _note "$LINENO"   # ‏D1032: مسارُ زخم الحجم
python3 scripts/audit/sa_hi52_d1060.py || _note "$LINENO"   # ‏D1060: مسارُ القمّة السنوية لصقر السعوديّ — الإشارةُ والخروجُ والدورةُ والواجهة
python3 scripts/audit/ibkr_d1064.py || _note "$LINENO"   # ‏D1064: ربطُ صقر بحساب IBKR التجريبيّ — البوّابةُ والوسيطُ للقراءة فقط، وتجريبيٌّ وحده، والسرّان خارج GitHub
python3 scripts/audit/link_d1113.py || _note "$LINENO"   # ‏D1113: بروفةُ ربط الحساب الأساسيّ كاملةً بدوكر بديل — كلُّ وقفةٍ تعود إلى التجريبيّ أو تبقى قراءة، والسرُّ لا يظهر
python3 scripts/audit/broker_mirror_d1071.py || _note "$LINENO"   # ‏D1071 · ‏D1072: مسارُ التدفّق وحصصُ المختبر في حساب IBKR التجريبيّ — إرسالٌ وتنفيذٌ وأمرا خروجٍ مودَعان وإيقاف
python3 scripts/audit/saqr_method_d1073.py || _note "$LINENO"   # ‏D1073: منهجيّةُ صقر وسجلُّ فرضيّاتها — المعتمَدُ بقراره، والمختبرُ بفرضيّته، ولا مرفوضَ يجري
python3 scripts/audit/contracts_d1128.py || _note "$LINENO"   # ‏D1128: أرشيفُ العقود الحقيقيّة — بلا فقد، وأشهرُه متّصلة، وتحديثُه اليوميُّ كاملٌ أو لا يُحفظ
python3 scripts/audit/tape_d1235.py || _note "$LINENO"   # ‏D1235: محاكي الوسيط وأرشيفُ أسعاره على القرص — بلا ذاكرةٍ ولا نظرٍ إلى المستقبل
python3 scripts/audit/opt_archive_d1146.py || _note "$LINENO"   # ‏D1146: خطوةٌ علقت في مسجِّل أسعار العقود لا تُضيع يومَها، وعقدا ليلة القوّة فيه يُقابَلان بحسابنا
python3 scripts/audit/saqr_review_d1074.py || _note "$LINENO"   # ‏D1074: هدفُ اليوم لا يمسّ مراكزَ المسارات، وعقدُ اليوم يُباع ولو غابت سلسلتُه
python3 scripts/audit/gap_d1077.py || _note "$LINENO"   # ‏D1077: مسارُ الفجوة — فجوةٌ هابطة 1٪ ⇐ عقدُ شراءٍ لأجل اليوم فوق الافتتاح بـ1٪، ×4 وإلا 15:45
python3 scripts/audit/oi_d1078.py || _note "$LINENO"   # ‏D1078: لقطةُ العقود القائمة اليوميّة — صغيرةٌ مضغوطة، ولقياس حوائط جاما لاحقاً
python3 scripts/audit/paths_d1079.py || _note "$LINENO"   # ‏D1079: أفضلُ بدايةٍ لكلّ مسار — يتدرّج حتى رأس ماله أو ينتظره بالرقم نفسِه
python3 scripts/audit/flow_d1030.py || _note "$LINENO"   # ‏D1030: التدفّقُ غيرُ الاعتياديّ مسارٌ ثانٍ بجانب قاعدة الاتّجاه
python3 scripts/audit/journey_d1026.py || _note "$LINENO"   # ‏D1026: «الصفقات» — ترشيحٌ ثمّ دخولٌ ثمّ خروج
_node scripts/audit/journey_ui_d1026.mjs || _note "$LINENO"   # ‏D1026: بطاقاتُ الصفقات في المظهرين على الحاسوب والجوال
_node scripts/audit/saqr_tabs_d1036.mjs || _note "$LINENO"   # ‏D1036 · ‏D1038: ثلاثةُ تبويبات (المحفظة · الصفقات · الإعدادات) والفينيكسُ فوقها
_node scripts/audit/saqr_broker_d1066.mjs || _note "$LINENO"   # ‏D1066: حسابُ IBKR التجريبيّ أوّلَ «المحفظة» — مرآةٌ للقراءة، ولا بطاقةَ بلا ربط
_node scripts/audit/books_ui_d1107.mjs || _note "$LINENO"   # ‏D1107: محفظتا صقر الأمريكيّ — المبدّلُ متى وُجدت التجاربُ وحدها، وأمرُ كلّ محفظةٍ إلى دفترها، وبدءُ الأساسيّ بنقد الحساب
_node scripts/audit/saqr_paths_d1079.mjs || _note "$LINENO"   # ‏D1079: المساراتُ قائمةٌ مطويّةٌ افتراضاً بحال رأس مال كلٍّ منها
_node scripts/audit/saqr_us_d1104.mjs || _note "$LINENO"   # ‏D1104: صقرُ الأمريكيّ — تبويباتٌ ثلاثة، والفونيكسُ قلبٌ نابضٌ داخل دائرته، والصفقاتُ لوحةٌ واضحة، والأهدافُ من 30٪ بلا سقف
_node scripts/audit/last_seen_ui_d1003.mjs || _note "$LINENO"   # ‏D1003: «متّصلٌ الآن» و«آخرُ ظهورٍ قبل …» في لوحة الحسابات
_node scripts/audit/troom_company_d1004.mjs || _note "$LINENO"   # ‏D1004: الشركةُ تفتح نافذتها، والبحثُ بعد السعر بلا إضافةٍ للقائمة
_node scripts/audit/error_boundary_d910.mjs || _note "$LINENO"   # ‏D910: لا شاشةَ بيضاء — حاجزُ أخطاءٍ للصفحة والتطبيق، وتعافٍ من ملفٍّ غاب بعد نشرٍ جديد، وعاملُ خدمةٍ لا يخزّن صفحةَ خطأ
python3 scripts/audit/no_fabrication_d911.py || _note "$LINENO"   # ‏D911: ما تعذّر حسابُه في ملخّص المحفظة «غيرُ متوفّر» لا صفرٌ مختلَق
python3 scripts/audit/restore_upload_d912.py || _note "$LINENO"   # ‏D912: رفعُ الاستعادة بعد الهويّة وبسقفٍ وبذاكرةٍ مقيسة — لا قراءةَ قبل التوكن ولا 2 ج.ب على خادمٍ ذاكرتُه 2 ج.ب
python3 scripts/audit/nginx_reload_d913.py || _note "$LINENO"   # ‏D913: دورةُ النشر تُعيد تحميلَ nginx بعد إعادة الخادم، وتُطبّق إعدادَه إن تغيّر (بعد ‎nginx -t‎ في حاويةٍ عابرة)
python3 scripts/audit/backend_tests_d914.py || _note "$LINENO"   # ‏D914: اختباراتُ الخادم (حسابُ المال وإعادةُ البناء والنسخ) تجتاز بأرقامها، والفشلُ يُقال لا يُعلّق
_node scripts/audit/sw_trim_d915.mjs || _note "$LINENO"   # ‏D915: كاشُ الأصول في الجهاز يُقلَّم إلى الأحدث — لا تراكمَ لكلّ نسخةٍ منشورة
python3 scripts/audit/upload_gate_d916.py || _note "$LINENO"   # ‏D916: الهويّةُ قبل جسم كلّ رفعٍ متعدّد الأجزاء — المجهولُ 401 قبل البايت الأوّل
python3 scripts/audit/nginx_headers_d917.py || _note "$LINENO"   # ‏D917: «/» والأصولُ بترويسات الأمان — nginx لا يورّثها لموضعٍ عرّف ترويسته
python3 scripts/audit/committee_build_d918.py || _note "$LINENO"   # ‏D918: الفحوصُ التي تفتح الواجهةَ مبنيّةً تأتي بعد بنائها — لا تخطّيَ صامتاً
python3 scripts/audit/saqr_restart_d920.py || _note "$LINENO"   # ‏D920: تجربةُ صقرٍ جديدة تُبقي أوامرَ المالك والدفترَ القديمَ كاملاً في الأرشيف
python3 scripts/audit/saqr_fund_d1080.py || _note "$LINENO"   # ‏D1080: قيمةُ محفظة صقر بأمر المالك — تمويلٌ في النقد، وصافي الربح والمراكزُ والأوامرُ كما هي
python3 scripts/audit/saqr_curve_d1082.py || _note "$LINENO"   # ‏D1082: التمويلُ لا يظهر ربحاً في منحنى صقر
python3 scripts/audit/fwd_gap_d1084.py || _note "$LINENO"   # ‏D1084: يومُ الفجوة الصاعدة لا عقودَ بيعٍ للتدفّق (H029)
python3 scripts/audit/saqr_twr_d1085.py || _note "$LINENO"   # ‏D1085: عائدُ صقر على رأس المال الموجود — السحبُ والإيداعُ لا ربحٌ ولا خسارة
python3 scripts/audit/fwd_day_d1089.py || _note "$LINENO"   # ‏D1089: تعظيمُ القيمة — حدُّ اليوم 3٪ فوق 200$ وتتقاسمه صفقاتُ اليوم
python3 scripts/audit/fwd_rally_d1093.py || _note "$LINENO"   # ‏D1093: لا عقودَ بيعٍ بعد يومين صعد فيهما SPY ‏2٪ (H043)
python3 scripts/audit/fwd_pivot_d1094.py || _note "$LINENO"   # ‏D1094: لا عقودَ بيعٍ وSPY فوق محور اليوم (H046)
python3 scripts/audit/measure_d1095.py || _note "$LINENO"   # ‏D1095: القياسُ العادل — كلفةٌ بالدولار وتقلّبٌ لكلّ أجلٍ وتفكيكُ الفضل (H048 · H049)
python3 scripts/audit/skill_pair_d1096.py || _note "$LINENO"   # ‏D1096: مهارةُ الجهة من زوجٍ بخروجٍ واحد، وعلى الأصل وحده بدلالته (H052)
python3 scripts/audit/ui_wait_d1097.py || _note "$LINENO"   # ‏D1097: فحوصُ الواجهة تنتظر عناصرَها لا مهلةً ثابتةً وحدها (كـD1081)
python3 scripts/audit/rebound_d1098.py || _note "$LINENO"   # ‏D1098 · D1099: مسارُ الارتداد كالقاعدة المقيسة يوماً بيوم، وأوامرُ المالك على مراكز المسارات تُنفَّذ (H054 · H055)
python3 scripts/audit/shares_d1098.py || _note "$LINENO"   # ‏D1098 · D1100 · D1102: أسهمُ المسار في حساب IBKR — المحفظةُ هي الحساب، وحدودُ الوسيط على الأسهم، وامتحانُ التنفيذ، وزرُّ الإيقاف
python3 scripts/audit/range_d1105.py || _note "$LINENO"   # ‏D1105 · D1116 · D1117 · D1118: النطاقُ اليوميّ ومرحلةُ الانطلاق بعقدٍ واحد — قرارُه وأوامرُه وتسجيلُه وحسمُه وحدودُ خسارته، ولا يعمل على الحساب الأساسيّ (H070 · H071)
python3 scripts/audit/drill_d1130.py || _note "$LINENO"   # ‏D1130: امتحانُ ليلة القوّة على الحساب التجريبيّ — خمسةُ أوامرَ كلَّ ليلة
python3 scripts/audit/spread_d1137.py || _note "$LINENO"   # ‏D1137: عقدا XSP في أمرٍ واحد — ما يقبله الوسيطُ وما يرسله، وقراءةُ الكلفة والمركز والحسم
python3 scripts/audit/pair_d1139.py || _note "$LINENO"   # ‏D1139: مسارُ ليلة القوّة بعقدَي XSP معاً — حجمُه وأمرُه ومركزُه وحسمُه، وبلا وسيطٍ وعلى تاريخ السوق
python3 scripts/audit/tired_d1147.py || _note "$LINENO"   # ‏D1147: ليلةُ القوّة تتوقّف متى خسرت آخرُ ستّين أمراً حُسمت، ولا شراءَ قبل قراءتها
python3 scripts/audit/holiday_d1148.py || _note "$LINENO"   # ‏D1148: لا شراءَ لليلة القوّة قبل عطلةٍ طويلة، ولا سعرَ شراءٍ لها في الواجهة
python3 scripts/audit/together_d1149.py || _note "$LINENO"   # ‏D1149: ليلةُ القوّة تعمل بالنقد الباقي ومركزُ الارتداد قائم، ولا يُشترى بثمنِ ما بيع اليوم
python3 scripts/audit/statement_d1106.py || _note "$LINENO"   # ‏D1106: كشفُ الحساب — أرقامُه من الدفتر ورقمُه لا يُعاد ولا يتغيّر بعد صدوره، وللمالك وحده برابطٍ موقَّع
python3 scripts/audit/hunt_d1131.py || _note "$LINENO"   # ‏D1131: صيدُ العقود الرخيصة على الحساب التجريبيّ — صيغةُ الرادار المجمَّدة بعقدٍ واحدٍ في اليوم، وهدفُه ووقفُه ومفاتيحُ المالك
python3 scripts/audit/fast_d1154.py || _note "$LINENO"   # ‏D1154: الخطّةُ السريعة على الحساب التجريبيّ — جدولُها وليالٍ متتابعةٌ على حسابٍ وهميّ، ومالُ الدفتر مالُ الحساب
python3 scripts/audit/exam_d1158.py || _note "$LINENO"   # ‏D1158: امتحانُ التنفيذ ثلاثون عمليةً في خمس ليالٍ — سجلُّ كلّ أمر، وكشفُ النظريّ بالفعليّ، وبوّابةُ الأساسيّ بالثلاثة معاً
python3 scripts/audit/flow_put_d1156.py || _note "$LINENO"   # ‏D1156: بوتُ التدفّق المؤكَّد — دالّةُ الخادم وملفُّ القياس على الشموع نفسِها، وعقدٌ واحدٌ في اليوم
python3 scripts/audit/plans_d1169.py || _note "$LINENO"   # ‏D1169: مقارنةُ خطط الحساب التجريبيّ من 250$ — دفترٌ بلا رصيدٍ يُعاد بأوقاته وأسعاره، وما لا يكفيه الرصيدُ لا يُحسب ربحُه، وقراءةٌ فقط
python3 scripts/audit/plans_d1170.py || _note "$LINENO"   # ‏D1170: خططُ محفظة صقر بقرار حساب الوسيط نفسِه وسعر السوق — دفاترُها وحدَها، وبلا وسيطٍ ولا أمر
python3 scripts/audit/goal_d1171.py || _note "$LINENO"   # ‏D1171 · ‏D1172: خطّةُ الأهداف على حسابٍ وهميّ شهراً بعد شهر — تقف عند هدفها ولا تكبر بعد خسارة، وحدُّ الأمر يبلغ سعرَ السوق
python3 scripts/audit/big_d1174.py || _note "$LINENO"   # ‏D1174: القاعدةُ الأكبر — حجمُها المقيس، ومالُ الليلة محجوزٌ إلى الغد، ودفترُها مع سائر الدفاتر في حسابٍ واحد
python3 scripts/audit/buy_d1205.py || _note "$LINENO"   # ‏D1205: خطّةُ عقد الغد — شراءٌ بلا بيع عقد، ودفترُها يساوي الحساب، ولا يتقاطع عقدُها مع عقود غيرها
python3 scripts/audit/single_d1227.py || _note "$LINENO"   # ‏D1227: امتحانُ العقد المفرد الذي يقبله الحسابُ الأساسيّ — بطريق خطّته، ولا يمسّ امتحانَ الثلاثين ولا دفترَ خطّة
python3 scripts/audit/ended_d1211.py || _note "$LINENO"   # ‏D1211: عقدٌ انتهى رابحاً لا يظهر خسارةً في حساب الوسيط — ما دفعه من الإغلاق الرسميّ، وما لم يُعرف «غير متوفّر»
python3 scripts/audit/rehearsal_d1213.py || _note "$LINENO"   # ‏D1213: بروفةُ دقائق الإغلاق بالدفاتر كلِّها معاً — لا أمرَ يمنع غيرَه حتى الإغلاق، والحدُّ يلحق بالمؤشّر، والامتحانُ كما هو
python3 scripts/audit/power_d1183.py || _note "$LINENO"   # ‏D1183: أمرُ النهار في الخطّة المعتمدة — أسبوعٌ بلا ليلة إشارة كما قيس، ومالٌ واحد، ولا أمران متقاطعان
python3 scripts/audit/opt_tape_d1217.py || _note "$LINENO"   # ‏D1217: سجلُّ أسعار العقود القصيرة داخل الجلسة — ما قُرئ حرفاً، بلا طلبٍ زائد، وعطلُه لا يُسقط المسح
python3 scripts/audit/day_d1232.py || _note "$LINENO"   # ‏D1232: المضاربةُ اليومية — جهةُ السوق من أدواتها، وعقدٌ واحدٌ في اليوم، وربحُه يُحمى، ويُباع في يومه، وصفقتُه واحدةٌ في محفظة صقر والتجريبيّ
python3 scripts/audit/lots_d1233.py || _note "$LINENO"   # ‏D1233: عددُ العقود — تلقائيٌّ بما يسعه الرصيد أو بعدد المالك، والتنفيذُ الجزئيُّ لا يترك عقداً بلا بيع
python3 scripts/audit/risk_d1236.py || _note "$LINENO"   # ‏D1236: إدارةُ المخاطر — تلقائيّةٌ وتُعدَّل: نصيبُ الصفقة ووقفُها ومتحرّكُها وهدفُها كما في كشف المالك، والأهدافُ الثلاثة
python3 scripts/audit/guard_d1261.py || _note "$LINENO"   # ‏D1261: إدارةُ المخاطر للمحفظة كلِّها بمفتاحٍ واحد — حجمُ كلّ مسارٍ ووقفُه وهدفُه، ولا يمسّ ما ضبطه المالكُ بنفسه
python3 scripts/audit/stops_d1238.py || _note "$LINENO"   # ‏D1238 · ‏D1239: وقفا صفقة اليوم محفوظان لدى الوسيط، والمفتوحُ يتبع إعداداتِ الخروج — و‏D1242: نصفُ الربح يُحفظ من 20٪
python3 scripts/audit/owner_orders_d1267.py || _note "$LINENO"   # ‏D1267: الوقفُ المعروض سعرُ أمره لدى الوسيط ويتبع السعر، وأوامرُ المالك على صفقة المضاربة تقوم لديه من ساعتها
python3 scripts/audit/legs_d1240.py || _note "$LINENO"   # ‏D1240: لكلّ عقدٍ هدفُه، وما بلغه يُباع وحدَه
python3 scripts/audit/orders_d1247.py || _note "$LINENO"   # ‏D1247: امتحانُ أوامر المضاربة اليومية لدى الوسيط يجتاز على وسيطٍ سليم ويكشف المعيب
python3 scripts/audit/refusal_d1249.py || _note "$LINENO"   # ‏D1249 · ‏D1252: ردُّ الوسيط سعرَ الشراء يُقرأ من فوره ولا يُنهي اليوم، والوقفُ يُرفع في أمره نفسِه — فإلغاءُ أمرٍ يُلغي مجموعتَه كلَّها
python3 scripts/audit/feed_d1253.py || _note "$LINENO"   # ‏D1253: صفقةُ اليوم بسعر الوسيط المباشر متى فُعّل اشتراكُه، وبالمحسوب كما كانت ما لم يُفعَّل
python3 scripts/audit/joined_d1254.py || _note "$LINENO"   # ‏D1254 · ‏D1255: الخروجُ مع الشراء نفسِه متى أثبته الاختبارُ الحقيقيّ، وما باعه الوسيطُ والخادمُ متوقّف تُقيَّد نتيجتُه
python3 scripts/audit/carry_d1257.py || _note "$LINENO"   # ‏D1257: ثمنُ العقد المحسوب يحمل كلفةَ التمويل حتى التسوية فلا تُعدّ هبوطاً في السهم
python3 scripts/audit/lag_d1258.py || _note "$LINENO"   # ‏D1258: نتيجةُ التجريبيّ هي ما كان سيقع في السوق — صقر يقرأ بتأخّر الوسيط نفسِه
python3 scripts/audit/path_record_d1259.py || _note "$LINENO"   # ‏D1259: لكلّ مسارٍ سجلُّه ونسبةُ فوزه أمامه في «الإعدادات»، والسجلُّ والأرشيفُ فيها لا في «الصفقات»
python3 scripts/audit/radar_d1222.py || _note "$LINENO"   # ‏D1222: راصدُ العقود كلَّ عشر دقائق — جهةُ السوق من اتفاق الشركات، والمناسبُ للرصيد، والوقفُ المتحرّك بطلب السوق
python3 scripts/audit/firm_d1218.py || _note "$LINENO"   # ‏D1218: عقدُ الشركات بعد تراجعٍ في سوقٍ صاعد — القرارُ كما قيس، والخروجُ قبل انتهائه، والفارقُ 3٪ فأقلّ. ‏D1220: وخطّتُه بهدف 50٪ على التجريبيّ وحدَه بكلمة المالك. ‏D1221: و‎+10٪ موقوفةٌ بفوارق السوق الفعليّة
python3 scripts/audit/pick_d1215.py || _note "$LINENO"   # ‏D1215 · ‏D1216: العقدُ المرشّح يُكتب قبل جلسته ولا يُعدَّل ويُحكم عليه بإغلاقها، ومسارُ الجاهزية ليس في التطبيق
python3 scripts/audit/gate_d1185.py || _note "$LINENO"   # ‏D1185: لا تشتري خطّةٌ لم تبلغ 80٪ في اختبارها — سجلُّ كلّ خطّةٍ من فرضيّتها، والموقوفةُ لا تكتب أمراً ولا تُعرض، وما اشتُري يُتابَع
python3 scripts/audit/climb_d1178.py || _note "$LINENO"   # ‏D1178: الشراءُ بسعرٍ أفضل على التجريبيّ — أمرٌ واحدٌ يُرفع سعرُه إلى حدّه قبل الإغلاق، ولا يُشترى مرّتين
python3 scripts/audit/log_mask_d1173.py || _note "$LINENO"   # ‏D1173: رقمُ حساب الوسيط محجوبٌ من سجلّ كلّ مهمّة — وتُشغَّل المصفاةُ نفسُها على مخرَجٍ مصنوع
python3 scripts/audit/cvd_d1160.py || _note "$LINENO"   # ‏D1160: مسارُ CVD D7M — لونُ الخادم لونُ القياس على الشموع نفسِها، ولكلّ لونٍ عقدُه، ودفترٌ وحدَه لا يُربك الامتحانَ ولا محفظةَ صقر
python3 scripts/audit/prev_close_d1157.py || _note "$LINENO"   # ‏D1157: إغلاقُ أمس من السعر وتغيّره — لا من حقلٍ يتأخّر جلسةً فيمنع القرار
python3 scripts/audit/live_quota_d1110.py || _note "$LINENO"   # ‏D1110: شاشةُ صقر المفتوحة لا تستنفد حصّةَ السعر قبل قرار 23:50، والوسيطُ لا يُعدّ متّصلاً قبل تحميل أوامره
python3 scripts/audit/live_d1101.py || _note "$LINENO"   # ‏D1101: الحسابُ الأساسيّ بالبوّابة نفسِها — قراءةٌ أوّلاً، وأسهمُ المسار من النقد المسوّى وحدها، ولا مبلغَ في سجلّ مهمّة
python3 scripts/audit/safety_d1122.py || _note "$LINENO"   # ‏D1122: مفتاحا الأمان — فكُّ الربط حين يدخل المالكُ حسابَه، ووقفُ الأوامر الآليّة
python3 scripts/audit/last_close_d1126.py || _note "$LINENO"   # ‏D1126: إغلاقُ آخر جلسةٍ الذي يُفرغه ياهو ليلاً يُقرأ من الردّ نفسِه
python3 scripts/audit/replay_d1120.py || _note "$LINENO"   # ‏D1120: محفظةُ التجارب على تاريخ السوق — بقواعد صقر نفسِها، بلا نظرٍ إلى ما بعد اليوم، وكلُّ صفقةٍ موسومة
python3 scripts/audit/books_d1107.py || _note "$LINENO"   # ‏D1107: الحسابُ الأساسيُّ محميّاً بجانب محفظة التجارب — لا أمرَ من دفترٍ إلى حسابٍ غيرِ حسابه، ولا أمرَ من التجارب من أيّ طريق
python3 scripts/audit/lab_day_d1114.py || _note "$LINENO"   # ‏D1114: محفظةُ التجارب تبدأ قبل ربط الأساسيّ، والراصدُ فيها باتّجاه اليوم نفسِه، ولا أمرَ منها إلى IBKR
python3 scripts/audit/money_d1112.py || _note "$LINENO"   # ‏D1112: المالُ الحقيقيّ — أمرٌ واحدٌ بعد أيّ انقطاع، والتنفيذُ على أجزاء، والقفل، والسعرُ الفاسد، وإشعارُ المالك
python3 scripts/audit/nginx_unbuffered_d921.py || _note "$LINENO"   # ‏D921: nginx لا يخزّن جسمَ الرفع قبل بوّابة الهويّة — المجهولُ 401 في الحال
python3 scripts/audit/backup_stream_d922.py || _note "$LINENO"   # ‏D922: تنزيلُ النسخة يتدفّق بالصيغة نفسِها — لا يُبنى كلُّه في الذاكرة ولا يُوقف الخادم
python3 scripts/audit/state_files_d923.py || _note "$LINENO"   # ‏D923: ملفُّ حالةٍ لا يُقرأ يُنقل جانباً ولا يُكتب فوقه — دفاترُ صقر والخيارات وأوامرُ المستشار
_node scripts/audit/lost_reply_d924.mjs || _note "$LINENO"   # ‏D924: حفظٌ انقطع ردُّه يُقال «ربما سُجّلت — راجعها» لا «حاول مرة أخرى»، وتُحدَّث الأرقام
_node scripts/audit/riyadh_date_d925.mjs || _note "$LINENO"   # ‏D925: «اليوم» في نماذج الإدخال بتقويم الرياض — لا أمسَ بعد منتصف الليل
python3 scripts/audit/warmup_day_d926.py || _note "$LINENO"   # ‏D926/D928: تسخينُ كاشات الذكاء في الدقيقة الأولى من يوم الكاش (00:01 — العمليةُ بتوقيت الرياض)
python3 scripts/audit/project_start_d927.py || _note "$LINENO"   # ‏D927: «المستقبل» في تاريخ بداية المشروع بتقويم الرياض
_node scripts/audit/silent_refusal_d927.mjs || _note "$LINENO"   # ‏D927: رفضُ الخادم يُقال — تاريخُ البداية ومبدّلُ المحافظ
_node scripts/audit/troom_touch_cvd_d929.mjs || _note "$LINENO"   # ‏D929: غرفةُ التداول — ‏CVD ليس افتراضاً، وإصبعُ الجوال العموديُّ يحرّك الأسعارَ داخل الرسم
python3 scripts/audit/perf_net_d930.py || _note "$LINENO"   # ‏D930: تاريخُ المحفظة يحمل صافيَ الربح لكلّ لقطة (السوقيةُ + النقد − الضخّ)
_node scripts/audit/perf_net_ui_d930.mjs || _note "$LINENO"   # ‏D930: بطاقةُ أداء المحفظة على صافي الربح لا فارق القيمة
_node scripts/audit/dash_main_d1188.mjs || _note "$LINENO"   # ‏D1188: لوحةُ التحكّم ▸ الرئيسي بهويّة التطبيق — الأرقامُ أرقامُ الخادم، والترتيبُ يُحفظ، والتباينُ في المظهرين
_node scripts/audit/opt_row_d1208.mjs || _note "$LINENO"   # ‏D1208: صفُّ الرسم مع العقد لا يفيض — لا زرَّ خارج الشاشة ولا وحيداً نازلاً
_node scripts/audit/radar_ui_d1222.mjs || _note "$LINENO"   # ‏D1222 · ‏D1232: لوحةُ «جهة السوق» بأصناف «نبض السوق» وأحوالُها
_node scripts/audit/day_ui_d1232.mjs || _note "$LINENO"   # ‏D1232: محفظةُ صقر الأبسط — القلبُ بجهة السوق وأحوالُه، وبطاقةُ الصفقة المشتراة وحدَها، والأرشيفُ مطويّ
_node scripts/audit/scroll_end_d1263.mjs || _note "$LINENO"   # ‏D1263: آخرُ الصفحة لا يقفل الشاشة — السحبةُ بعده لا تحرّك المستند، والصفُّ المرفوعُ لا يعلق
_node scripts/audit/pulse_buttons_d1264.mjs || _note "$LINENO"   # ‏D1264: زرّا البحث ودليل الشركات في «نبض السوق» — لا قفزةَ في الفتح والإغلاق، والدليلُ ورقةٌ مقروءةٌ فوق الصفحة
_node scripts/audit/deal_card_d1215.mjs || _note "$LINENO"   # ‏D1215 · ‏D1232: بطاقةُ الصفقة — العقدُ والدخولُ والخروج — في المحفظة والصفقات، ولا بطاقةَ قبل الشراء
_node scripts/audit/co_head_d1212.mjs || _note "$LINENO"   # ‏D1212: صفحةُ الشركة — مسافةُ الشارة، وتُفتح على حركة السعر، ورأسُ الرسم من اليمين في سطرين
_node scripts/audit/one_price_d1197.mjs || _note "$LINENO"   # ‏D1197: رقمُ القائمة الجانبية هو رقمُ الرسم في كلّ لحظة — سعوديٌّ وأمريكيٌّ وعقد
_node scripts/audit/date_strip_d1199.mjs || _note "$LINENO"   # ‏D1199: سطرُ تاريخٍ ثانٍ تحت الشموع متى كان تحتها مؤشّر
_node scripts/audit/search_names_d1198.mjs || _note "$LINENO"   # ‏D1198: من كتب الاسمَ كما يسمعه («ميدغيلف») يجد شركتَه
_node scripts/audit/identity_d1190.mjs || _note "$LINENO"   # ‏D1189/D1190/D1191: ألوانُ الداكن طبيعيةٌ بلا وهج، وكلُّ تبويبات القائمة بهويّةٍ واحدة، والسعران في إدارة السيولة
python3 scripts/audit/news_rule_d1207.py || _note "$LINENO"   # ‏D1207: الخبرُ حدثٌ من وسيلةٍ معتمدة — لا سعرٌ مجرّد، ولا عنوانٌ يكتبه النموذج
python3 scripts/audit/fair_value_d1191.py || _note "$LINENO"   # ‏D1191: السعرُ العادلُ في إدارة السيولة رقمُ السوق نفسُه، والغائبُ «غير متوفّر»، ولا يغيّر نصيبَ شركة
python3 scripts/audit/stale_hide_d1203.py || _note "$LINENO"   # ‏D1203: لا درجةَ ولا سعرَ عادلاً على قوائمَ أقدمَ من تسعة أشهر — من موضعٍ واحد، والعمرُ من أحدث مصدر
python3 scripts/audit/goals_delete_d1204.py || _note "$LINENO"   # ‏D1204: الأساسيّان اثنان، وكلُّ هدفٍ يُحذف ويُعدَّل اسمُه، والمحادثةُ تتبع اللوحة
python3 scripts/audit/not_zero_d1193.py || _note "$LINENO"   # ‏D1192 · D1193: ما لم يُحسب أو لم يصل بعدُ «غير متوفّر» لا صفر — درجةُ الشركة المخزونة وبطاقةُ الثروة
_node scripts/audit/ai_tabs_d931.mjs || _note "$LINENO"   # ‏D931: المستشارُ الآليّ محذوف — تحليلُ الذكاء «محفظتي» (القرارُ أوّلاً) و«الفرص»
python3 scripts/audit/mem_trim_d932.py || _note "$LINENO"   # ‏D932: ساحتا ‏glibc، والخادمُ يقلّم ذاكرتَه كلَّ عشر دقائق — نحو نصفِ الذاكرة متاحاً
python3 scripts/audit/accounts_cap_d933.py || _note "$LINENO"   # ‏D933: حدُّ الحسابات الأعلى خمسة — والمحفوظُ فوقه يُقرأ خمسة بلا كتابة
python3 scripts/audit/members_ai_d934.py || _note "$LINENO"   # ‏D934: عقلٌ واحد — العضوُ يقرأ ذكاءَ السوق المحسوبَ مرّةً، وحدٌّ يوميٌّ لما يُكتب له
_node scripts/audit/members_ai_ui_d934.mjs || _note "$LINENO"   # ‏D934: «تحليل الذكاء» للعضو بـ«الفرص» وحدها، ورأيُ الشركة لكلّ حساب
python3 scripts/audit/saqr_mirror_d935.py || _note "$LINENO"   # ‏D935: صقرٌ سعوديٌّ لكلّ حساب يتبع صقرَ المالك بالنسبة نفسها من الثروة
_node scripts/audit/saqr_mirror_ui_d935.mjs || _note "$LINENO"   # ‏D935: «التداول الآلي» في غرفة التداول للعضو — والمختبرُ للمالك
python3 scripts/audit/members_portfolio_ai_d936.py || _note "$LINENO"   # ‏D936: «محفظتي» لكلّ حسابٍ من محفظته — مخزنُ التحليل بمفتاح الحساب وحدٌّ يوميٌّ للعضو
python3 scripts/audit/db_pool_hold_d937.py || _note "$LINENO"   # ‏D937: طلبٌ محميٌّ لا يحجز اتّصالاً بالقاعدة وهو ينتظر مصدراً خارجيّاً (ولا نموذجَ الذكاء)
python3 scripts/audit/ui_floor_d938.py || _note "$LINENO"   # ‏D938: أرضيّةُ الخطّ ‎9.5px‎ · عدّادُ الإشعارات في الداكن · هدفُ لمس البحث · صفحةُ الشركة بلا «تداول»
python3 scripts/audit/latin_digits_d939.py || _note "$LINENO"   # ‏D939: لا رقمَ هنديّاً في نصٍّ يراه المستخدم
_node scripts/audit/a11y_names_d940.mjs || _note "$LINENO"   # ‏D940: لا عنصرَ تحكّمٍ بلا اسمٍ ولا حقلَ بلا تسمية
python3 scripts/audit/widget_members_d942.py || _note "$LINENO"   # ‏D942: ويدجتُ الآيفون لكلّ حساب، والأقسامُ مفعّلةٌ افتراضيّاً للعضو
python3 scripts/audit/copy_style_d943.py || _note "$LINENO"   # ‏D943: دليلُ الصياغة من صميم المشروع — لا عاميّةَ ولا ضميرَ تملّكٍ لصقر، واسمُ القسم واحد
python3 scripts/audit/repo_hygiene_d988.py || _note "$LINENO"   # ‏D988: مكتباتُ الواجهة لا تدخل المستودع أبداً، ولو رابطاً
python3 scripts/audit/saqr_research_d944.py || _note "$LINENO"   # ‏D944: صقر يتعلّم من مفكرة السوق كاملةً — قراءةُ العالم وشاهدُ القرار وجوابُ تيليجرام
python3 scripts/audit/perf_legend_d945.py || _note "$LINENO"   # ‏D945: مفتاحُ «أداء المحفظة» — «صافي الربح» و«رأس المال»
python3 scripts/audit/saqr_unlimited_d946.py || _note "$LINENO"   # ‏D946: تعلّمُ صقر من مفكرة السوق غيرُ محدود — حفظاً وقراءةً واستخلاصاً وعرضاً
python3 scripts/audit/saqr_appmind_d948.py || _note "$LINENO"   # ‏D948: صقر يقرأ عقلَ التطبيق — السعرُ العادل والدرجة والمكرّر ونموذجُ الأبحاث
python3 scripts/audit/saqr_learn_d949.py || _note "$LINENO"   # ‏D949: صقر يتعلّم من صفقاته (وزنٌ متكيّفٌ وسجلٌّ في قراءته) ويسدّ فجواته
python3 scripts/audit/sharia_enum_d957.py || _note "$LINENO"   # ‏D957 (‏F-60): حكمُ «مقاصد» «مختلطة» لا يُفشل تحديثَ درجات الشركات كلِّها
python3 scripts/audit/tx_idem_d958.py || _note "$LINENO"   # ‏D958 (‏F-14 · ‏F-53): لا عمليةَ تُسجَّل مرّتين بإعادة الحفظ، ولا تحريرَ يكتب فوق أحدثَ منه
python3 scripts/audit/chaos_api_d959.py || _note "$LINENO"   # ‏D959 (المرحلة 13): مدخلاتٌ تالفةٌ في كلّ نقاط كتابة المال — لا ‎500‎ ولا أثرَ في الأرقام
python3 scripts/audit/metrics_parallel_d960.py || _note "$LINENO"   # ‏D960 (المرحلة 12): مؤشّراتُ المحفظة تجلب الشركاتِ معاً لا تتابعاً، ومصدرٌ يفشل لا يُسقطها
_node scripts/audit/english_d961.mjs || _note "$LINENO"   # ‏D961 (المرحلة 11): الرأسُ والتاريخان والقطاعاتُ والإعداداتُ بالإنجليزية، ولا جملةَ نصفُها عربيّ
_node scripts/audit/english_d968.mjs || _note "$LINENO"   # ‏D968: الجملُ المولَّدة في الوضع الإنجليزيّ (الحوكمة · المخاطر · التنبيهات · «صقر») كاملةً — واسمُ الشركة وحده يبقى
python3 scripts/audit/probe_gate_d867.py || _note "$LINENO"   # ‏D867: لا كاشفَ على الخادم والذاكرةُ ضيّقة
python3 scripts/audit/one_price_d1197.py || _note "$LINENO"   # ‏D1197: الخادمُ يعطي القائمةَ والرسمَ والمحفظةَ صفّاً واحداً، ونداءٌ واحدٌ للجميع
python3 scripts/audit/one_price_d844.py || _note "$LINENO"   # ‏D844: سعرٌ واحدٌ من «تداول» في الرسم والقائمة واللسان والمحفظة
python3 scripts/audit/report_d846.py || _note "$LINENO"   # ‏D846: التقريرُ — نسقٌ واحدٌ للترويسة، ونظرتنا بلا صقر، واختياراتُ صقر، وإغلاقُ اليوم، ونظرةُ المركز قرارُ التطبيق
python3 scripts/audit/saqr_opps_d845.py || _note "$LINENO"   # ‏D845: صقر يتنبّأ بالانعكاس للشركة الممتازة ماليّاً، وحدُّ النجاح 90٪ مرفوعٌ بأمر المالك
python3 scripts/audit/saqr_auto_d832.py || _note "$LINENO"   # ‏D832: بابُ صقر الواحد للدخول الآليّ في السوقين — الفرص · «يوافق» كاملةً · قراءتُه الأخيرة · حدُّ النجاح
python3 scripts/audit/saqr_library_d833.py || _note "$LINENO"   # ‏D833: صقرٌ يدرس مكتبةَ المالك بعين المتداول ويزن بها أحكامَه — داخلياً لا يخرج
python3 scripts/audit/research_desk_d806.py || _note "$LINENO"   # ‏D806: لا تقريرَ يومياً بلا أخبار — النماذجُ الاحتياطية، وإعادةُ ما فشل، ومصدرٌ مستقلٌّ موثوق، ولا إرسالَ قبل الكتابة
python3 scripts/audit/saqr_d807.py || _note "$LINENO"   # ‏D807–D809: صقرٌ واحد، والسهمُ الصاعدُ يُشترى في السوق الهابط، وقرصُ صقر بأسمائه
python3 scripts/audit/chart_d797.py || _note "$LINENO"   # ‏D797: «تحليلُ الرسم» حين يزدحم النموذج — انتظارٌ قصير واحتياطيّان مقيسان وسببٌ مسمّى
python3 scripts/audit/widget_d800.py || _note "$LINENO"   # ‏D800: قائمةُ المراقبة في الويدجت برمزه وحده — بترتيبها وأسعار الغرفة، وما لا سعرَ له لا صفر
_node scripts/audit/widget_d800.mjs || _note "$LINENO"   # ‏D800: الويدجت عمودان كتريدنق فيو في محاكي Scriptable، وقيمُ القوائم في الإعدادات
_node scripts/audit/chart_colors_d772.mjs || _note "$LINENO"   # ‏D772: الرسمُ كتريدنق فيو — لوحةٌ سوداءُ وألوانٌ مشبعة، وألوانُ الشموع بيد المالك، وأرقامُ الفيبو على خطوطها
_node scripts/audit/saqr_d763.mjs || _note "$LINENO"   # ‏D763: المفكرةُ بالتقرير، وتبويباتُ المختبر الثلاثة، والمحفظةُ ولوحةُ صقر في المظهرين
python3 scripts/audit/research_archive_d749.py || _note "$LINENO"   # ‏D749: أرشيفُ التقارير لجميع الجلسات — كلُّ جلسةٍ بأرقامها هي
python3 scripts/audit/robo_orders_d750.py || _note "$LINENO"   # ‏D750: أوامرُ المستشار الآليّ — بأرقامها وبوّاباتها واعتماد المالك
# ‏D931 (المالك 2026-12-05: «احذف المستشار الآليّ»): تبويبُ المستشار محذوف — يحلّ محلّه ‏ai_tabs_d931.mjs · _node scripts/audit/robo_d750.mjs || _note "$LINENO"   # ‏D750: أوامرُ المستشار في بطاقته — الاعتمادُ والإيقافُ والحدود
python3 scripts/audit/options_chain_d747.py || _note "$LINENO"   # ‏D747: البحثُ في السوق الأمريكي كلِّه وسلسلةُ عقود الخيارات
_node scripts/audit/options_d747.mjs || _note "$LINENO"   # ‏D747: الخياراتُ في غرفة التداول — الآجالُ بأيامها وفتحُ رسم العقد وإضافتُه

# D198: درجةُ الحوكمة تُقرأ من المحرّك، والعمودُ المخزَّن يملأ الفراغَ ولا
# يغلبه. كان المخزَّنُ أوّلاً فيُعرض رقمٌ قديمٌ في الفرز وخريطة القطاعات
# بينما تحسب صفحةُ الشركة حيّاً.
echo
python3 scripts/audit/score_source.py || _note "$LINENO"

# D201: ما امتنع التطبيقُ عن الحكم عليه لا يُرشَّح «فرصة». كان مرشِّحُ الفرص
# يشترط وجودَ الدرجة وحدَها، وفيها شقٌّ فنّيٌّ يُحسب من السعر — فتظهر شركةٌ
# تقول صفحتُها «بيانات غير كافية» (رآها المالك في غازكو 2080).
echo
python3 scripts/audit/evaluable_gate.py || _note "$LINENO"

# D211: الشاشةُ تُرسَم فعلاً لا تُترجَم فحسب. ركّب المالكُ حزمةً فرأى شاشةً
# سوداء، والبناءُ كان قد نجح: `vite build` يترجم بلا فحصِ أنواع، وفحصُ
# الخطّافات لا يرى اسماً بلا تعريف. حارسان:
#   · أسماءٌ مستعملةٌ بلا تعريف (‏tsc: TS2304/TS2552)
#   · وصفحاتُ التطبيق الخمس تُفتح في متصفّحٍ حقيقيّ ويُشترط رسمُها بلا خطأ
# D212: القيمةُ النسبيةُ إلى القطاع تمتنع حيث يجب. خطرُها ليس في حسابها
# بل في صمتها: رقمٌ مقبولُ الشكل حيث كان الواجبَ الامتناع. وأخصُّ ما يُفحص
# استبعادُ الشركة من وسيط قطاعها — بدونه تُسحَب النتيجةُ نحو السعر الحاليّ
# فيصير كلُّ سهمٍ «عادلاً»، وهو عيبٌ صامتٌ لا يظهر بالنظر.
echo
python3 scripts/audit/relative_value_check.py || _note "$LINENO"

# D213: القيمةُ النسبيةُ تملأ الفراغَ ولا تستبدل رأيَ محلّل — ولا تُدسّ في
# خانة «القيمة العادلة» فيُظنّ مضاعفُ القطاع رأيَ بيوت الخبرة.
echo
# ‏D431: أُحيل «rel_vs_target.py» — كان يحرس عرضَ القيمة النسبية في كلّ شاشة
# (‏D212 · D230 · D232–D234)، ونقض المالكُ ذلك: «رقمٌ واحدٌ للسعر العادل».
# ويحرس العكسَ الآن one_fair_value_shown.py و user_walk.mjs.

# D230: والتغطيةُ تعني كلَّ شاشةٍ تعرض تقييماً — لا الفرزَ وحدَه. رأى المالكُ
# «غير متاح» في تحليل الذكاء على شركةٍ قيمتُها النسبيةُ محسوبةٌ في يدنا.
echo
# ‏D431: أُحيل «rel_everywhere.py» — كان يحرس عرضَ القيمة النسبية في كلّ شاشة
# (‏D212 · D230 · D232–D234)، ونقض المالكُ ذلك: «رقمٌ واحدٌ للسعر العادل».
# ويحرس العكسَ الآن one_fair_value_shown.py و user_walk.mjs.

# D231: حاسبةُ الاكتتاب تقيس بالمسطرة نفسِها — أداةٌ جديدةٌ تُغري بنسخ
# الحساب، وقد تكرّر في هذا التطبيق رقمانِ لقياسٍ واحد أكثرَ من غيره.
echo
python3 scripts/audit/ipo_value.py || _note "$LINENO"

# D233: محرّكٌ رئيسيٌّ يُغذّى مُدخَلُه. نداءٌ يعود من الكاش لا يمرّ بحافظ
# التقييم، فيبقى المضاعفُ في اليد ولا يصل المخزن — وميزةٌ مُدخَلُها متروكٌ
# للحظّ ليست رئيسية.
echo
python3 scripts/audit/relval_feed.py || _note "$LINENO"

# D235: اسمٌ واحدٌ للتقييم النسبيّ في كلّ شاشة. كان يُسمّى بأربعة أسماءٍ
# بحسب الشاشة والتلميح — وتعدُّدُ الاسم يجعل الأرقامَ تُقرأ أرقاماً مختلفة.
echo
# ‏D431: أُحيل «one_relval_name.mjs» — كان يحرس عرضَ القيمة النسبية في كلّ شاشة
# (‏D212 · D230 · D232–D234)، ونقض المالكُ ذلك: «رقمٌ واحدٌ للسعر العادل».
# ويحرس العكسَ الآن one_fair_value_shown.py و user_walk.mjs.

# D236: صفُّ الفرز لا يعيش في كوكبٍ آخر — سعرُه سعرُ صفحة السهم، وكلُّ ما
# اشتُقّ منه يُعاد حسابُه. وعمودٌ عمودٌ على بياناتٍ حقيقيةٍ على الخادم:
#   docker exec sp_backend python /app/scripts/audit/screener_columns.py
echo
python3 scripts/audit/screener_price_fresh.py || _note "$LINENO"

# D240: مُنتِجٌ واحدٌ للسعر العادل — مائدةٌ واحدةٌ ومدخلاتٌ واحدة. كان
# لكلٍّ من الفرز والصفحة حسابُه، فخرج رقمان لمعنًى واحد في ‎28 شركةً
# من ‎40 (قِيس على الخادم بمسبار الأعمدة).
echo
python3 scripts/audit/one_fair_price.py || _note "$LINENO"

# D264: محرّكان واسمٌ واحد — «السعر العادل» يحمل الأقوى ويقول أيُّهما،
# ومحرّكُ خصم التدفّقات يقرأ قوائمَنا من الباب الواحد لا من مصدرٍ رابع.
echo
python3 scripts/audit/dcf_serve.py || _note "$LINENO"

# D263: قوائمُ XBRL الرسمية المدقَّقة تتقدّم المزوّد في الباب الواحد،
# وبندٌ لا يُخمَّن. والقراءةُ على الخادم:
#   docker exec sp_backend python /app/scripts/audit/xbrl_probe.py 2010
echo
python3 scripts/audit/tadawul_xbrl.py || _note "$LINENO"

# D270: هيكلُ الملكية بالمتصفّح — أربعةُ بنودٍ مرسومةٍ بجافاسكربت لا يبلغها
# انتحالُ البصمة. الروابطُ تُكتشَف بأسمائها لا تُحفَظ، وما لم يُفهَم يغيب.
# والقياسُ على الخادم حيث يُفتح «أرقام» فعلاً:
#   docker exec sp_backend python /app/scripts/audit/ownership_probe.py 1010
#   docker exec sp_backend python /app/scripts/audit/ownership_probe.py --market 15 --apply
echo
python3 scripts/audit/ownership.py || _note "$LINENO"
python3 scripts/audit/ownership_html_d708.py || _note "$LINENO"
python3 scripts/audit/no_justification_d709.py || _note "$LINENO"

# D271: خطوةٌ واحدةٌ لا تُسقط كلَّ الشاشات — قاعدةٌ متأخّرةٌ أو جدولةٌ
# متعثّرةٌ تُعلَن ولا تَقتل، والحالُ تُقاس في `/api/health` لا تُكتَب.
echo
python3 scripts/audit/boot_survives.py || _note "$LINENO"

# D272 · D273: عمقُ السوق يصل الشاشةَ (جُمع ولم يُعرَض)، والصفقاتُ الخاصة
# بُنيت بعد سهوٍ عنها. وأسماءُ حقول الصفقات تُقاس على الخادم:
#   docker exec sp_backend python /app/scripts/audit/deals_probe.py
echo
python3 scripts/audit/deals_and_depth.py || _note "$LINENO"

# D278: الخلاصةُ الماليةُ بجيمناي ثمّ بمحلّلٍ قاعديّ — وكلُّ رقمٍ في سطر
# النموذج يُطابَق بما قِيس، وما لم يُطابِق يُرَدُّ السطرُ كلُّه.
echo
python3 scripts/audit/financial_brief.py || _note "$LINENO"

# D280: تغطيةٌ جادّةٌ لكلّ شركة — لا امتناعَ بالتصميم، ودفعةُ القوائم
# تكفي لتغطيةٍ في أيّامٍ لا أسابيع، والباقي يُطبع في السجلّ كلَّ ليلة.
echo
python3 scripts/audit/coverage_serious.py || _note "$LINENO"

# D283: حاكمٌ واحدٌ لطور السوق — «قبل الافتتاح» يومَ السبت كان ساعةً
# ثانيةً لا تعرف اليوم. رآه المالك في بطاقة نبض السوق.
echo
python3 scripts/audit/market_phase_one.py || _note "$LINENO"

# D287: طريقةُ الجلب مسجَّلةٌ في `docs/FETCH_METHOD.md`، والسجلُّ يُحرَس:
# خريطتُه صادقةٌ، وبلاغاتُه مسجَّلة، والميثاقُ يُحيل إليه.
echo
python3 scripts/audit/fetch_method_doc.py || _note "$LINENO"

# D297: أمرُ التركيب يُنقَل حرفياً عن السكربت، ولا يُكتب من الذاكرة —
# كلُّ مسارٍ فيه موجودٌ، والتشكيلُ يُنادى حيث هو.
echo
python3 scripts/audit/install_command.py || _note "$LINENO"

# D289: لحظيةٌ في المصدر لا في الشاشة — طزاجةٌ عند الطلب بنداءٍ واحدٍ في
# الطريق، ولا إيقاظَ والسوقُ مغلق، ولا حبسَ للشاشة في انتظار الشبكة.
echo
python3 scripts/audit/live_now.py || _note "$LINENO"

# D290: دفعٌ لا سؤال — مجرى أحداثٍ يدفع كلَّ سعرٍ يتغيّر، بمضخّةٍ واحدةٍ
# تتوقّف وحدَها، ولا نداءَ والسوقُ مغلق، ولا دفعةَ إلا للمتغيّر.
echo
python3 scripts/audit/live_stream.py || _note "$LINENO"

# D260: اللحظيةُ زمنٌ لا لون — ميزانيةُ طزاجةٍ مقيسةٌ لكلّ حلقةٍ في
# سلسلة التأخير، وعلاقةُ الحلقات ببعضها (عمرٌ مقبولٌ ≥ دورةِ تجديد).
echo
python3 scripts/audit/live_prices.py || _note "$LINENO"

# D258: الجدولةُ تُقلع — مُطلِقٌ لا يُبنى يُسقط التطبيقَ كلَّه لا نفسَه.
echo
python3 scripts/audit/scheduler_boot.py || _note "$LINENO"

# D257: بيتا قطاعيةٌ مقيسةٌ من سوقنا لا مستورَدةٌ من جدولٍ أجنبيّ — منزوعةُ
# الرافعة بهامادا، بوسيطِ قطاعٍ لا متوسّطه. وبناؤها على الخادم:
#   docker exec sp_backend python /app/scripts/audit/sector_betas_probe.py
echo
python3 scripts/audit/sector_betas.py || _note "$LINENO"

# D255: ثلاثُ طبقاتٍ بترتيبٍ واحدٍ معلَن — تداول ثمّ أرقام ثمّ ياهو، ومسحُ
# السوق يُبنى من لقطة «تداول» فلا نداءَ لياهو إلا لمن غاب عنها.
echo
python3 scripts/audit/source_layers.py || _note "$LINENO"

# D256: دليلُ الشركات — هويّةٌ من مصدرها، ورابطُ «أرقام» لمن له معرِّفٌ وحدَه.
echo
python3 scripts/audit/company_directory.py || _note "$LINENO"

# D253: الربعيُّ من مصدرٍ يُرسَم في الخادم، والرمزُ يُقرأ من معرِّف الرابط
# لا من اسمٍ مقارَب — مطابقةُ الأسماء تُدخل أرباحَ شركةٍ في ملفّ أخرى.
echo
python3 scripts/audit/argaam_results.py || _note "$LINENO"

# D252: لسانُ «تاسي» يقول رقمَ السوق الآن — من خدمة المؤشّر نفسِها بدل
# قراءةٍ متأخّرةٍ عند المزوّد ومخزَّنةٍ ربعَ ساعةٍ فوق تأخيرها.
echo
python3 scripts/audit/tasi_live.py || _note "$LINENO"

# D251: لقطةُ السوق من مُصدِره — المكرّرُ ومضاعفُ الدفترية وحدّا العام
# منشورةً في «تداول» لا مشتقّةً عندنا من سعرٍ ومقياسٍ من ياهو.
echo
python3 scripts/audit/tadawul_source.py || _note "$LINENO"

# D250: مَعبرٌ واحدٌ إلى «تداول» — الحجبُ كان ببصمة TLS لا بالرؤوس،
# فعُبر بانتحال بصمة كروم فانفتحت صفحاتُ السوق والدليل والصكوك.
echo
python3 scripts/audit/tadawul_gateway.py || _note "$LINENO"

# D249: المعدَّلُ الخالي من المخاطر يُقرأ من صكٍّ سياديٍّ عشريٍّ بتاريخه، لا
# «يُملأ يدوياً». والجلبُ نفسُه لا يُجرَّب في حارسٍ (المضيفُ محجوبٌ عن
# التطوير، والشبكةُ تُنتج تقلُّباً لا قياساً) — البنيةُ تُثبَّت بمسبار الخادم:
#   docker exec sp_backend python /app/scripts/audit/risk_free_probe.py
echo
python3 scripts/audit/risk_free.py || _note "$LINENO"

# D244: سلسلةُ مصادرَ واحدةٌ لحقول العرض — كان كلُّ مسارٍ يكتب سلسلتَه،
# فاختلف مضاعفُ الدفترية وعائدُ التوزيعات في مسبار الأعمدة.
echo
python3 scripts/audit/one_display_fields.py || _note "$LINENO"

# D241: كلُّ ورقةٍ في السوق لها اسمٌ عربيٌّ وقطاعٌ مصنَّف. ثلاثةُ رموزٍ
# كانت بلا صفٍّ في الدليل — تُعرض بالإنجليزية ويمتنع عنها السعرُ العادل
# صامتاً لأن قطاعَها غيرُ مصنّف.
echo
python3 scripts/audit/directory_coverage.py || _note "$LINENO"

# D242: الكونُ ينمو مع السوق ولا يفقد أحداً — مزامنةٌ أسبوعيةٌ مع «تداول»:
# الجديدُ يُضاف، والغائبُ يُوسَم موقوفاً ولا يُحذف، وقائمةٌ قصيرةٌ تُرفَض.
# والبنيةُ تُثبَّت بمسبارٍ على الخادم قبل الاعتماد:
#   docker exec sp_backend python /app/scripts/audit/tadawul_sync_probe.py
echo
python3 scripts/audit/directory_sync.py || _note "$LINENO"

# D243: الفرزُ يُفتح بسرعة — يُقاس بالزمن. الإنعاشُ كان يجري مع كلّ طلبٍ
# على ‎270 صفّاً بتشغيلِ محرّكِ حوكمةٍ لكلّ صفّ.
echo
python3 scripts/audit/screener_speed.py || _note "$LINENO"

# D237: من حمل لقبَ «السعر العادل» حكَم به القرار — وإلا عادت صورةُ D174:
# رقمٌ معروضٌ وقرارٌ يناقضه لأنه يحكم برقمٍ آخر.
echo
python3 scripts/audit/decision_fv_gate.py || _note "$LINENO"

# D238: لكلّ مظهرٍ لوحُه، ومقاييسُ الداكن بدرجات الفاتح (أمرٌ مخصّص).
# ومحاذاةُ أعمدة الفرز تُقاس بالهندسة في user_walk.
echo
_node scripts/audit/theme_colors.mjs || _note "$LINENO"

# D214: عند تعارض مصدرَي الشرعية يُؤخذ الأشدّ ويُعلَن التعارض. رأى المالكُ
# «المملكة» مختلطةً وهي غيرُ متوافقةٍ عند أرقام — والأولويةُ صُمّمت للتغطية
# فاستُعملت للترجيح، فخرج حكمٌ أخفُّ من أحد مصدرَيه في أخطرِ ما يُعرض.
echo
python3 scripts/audit/sharia_conflict.py || _note "$LINENO"

# D214: وموضعُ البطاقة نفسُه حكمٌ — تحت الهيكلة في صفحة الشركة، ومعدومةٌ في
# صفحة السهم حيث يكفي الهلال. حارسٌ على الترتيب لا على وجود النصّ.
echo
python3 scripts/audit/sharia_place.py || _note "$LINENO"

# D218: شواهدُ «أرقام» بيّنةٌ لا حَكَم. القرارُ يخرج من محرّك القواعد وحدَه
# (‏D166)، فمصدرٌ جديدٌ لا يصير حكماً ثانياً — ولا يُخفى حين يخالف: الخلافُ
# يُعلَن بوصفه واقعة.
echo
python3 scripts/audit/argaam_evidence_check.py || _note "$LINENO"

# D222: صقرٌ لا ينفي شركةً في يده. سأل المالكُ عن «العثيم» فنفى وجودَه في
# محفظته وفي السوق، والسهمُ ظاهرٌ خلف النافذة. واختيارُ صفوف السوق كان
# مطابقةً نصّيةً خاماً تشترط الاسمَ كاملاً — فلم تصل الشركةُ إليه أصلاً.
echo
python3 scripts/audit/saqr_entity.py || _note "$LINENO"

# D223: عائدُ التوزيعات رقمٌ واحد. رأى المالكُ ‎2.44٪ في الفرز و‎2.56٪ في
# صفحة السهم — تعريفان تحت اسمٍ واحد: رقمُ المزوّد مقابل توزيعِ ١٢ شهراً ÷
# السعر. الآن سلسلةٌ واحدةٌ يقرأ منها الطرفان، والمصدرُ يعود مع الرقم.
echo
python3 scripts/audit/one_dividend_yield.py || _note "$LINENO"

# D224: رقمٌ واحدٌ باسمٍ واحد. كان `finance_score` يُعرض «درجة السلامة»
# و«درجة الجودة المالية» و«درجة الحوكمة» في ثماني شاشات — ومن رأى ثلاثة
# أسماءٍ ظنّها ثلاثة مقاييس.
echo
_node scripts/audit/one_score_name.mjs || _note "$LINENO"

# D225: إجراءاتُ «أرقام» تدخل ركنَ التخفيف — والمنحةُ ليست تخفيفاً. عدُّ كلّ
# ازديادٍ في عدد الأسهم تخفيفاً يُنتج حكماً خاطئاً بثقةٍ عالية: المنحةُ
# والتجزئةُ يأخذ فيهما كلُّ مساهمٍ بنسبته فحصّتُه كما هي.
echo
python3 scripts/audit/dilution_actions.py || _note "$LINENO"

# D226: الجدولُ لا يخالف صفحةَ السهم لأنه أقدمُ منها. الحقولُ المشتقّةُ
# تُنعَش عند التقديم — ما يكلّف شبكةً يُخزَّن، وما يُقرأ من مخزنٍ يُحسب
# عند الطلب. وتعذّرُ الإنعاش لا يُفرّغ عموداً كان مملوءاً.
echo
python3 scripts/audit/screener_live_fields.py || _note "$LINENO"

# D226 (طرفٌ إلى طرف): ما يخرج من النقطة لا ما تعيده الدالّة. تكرّر العطبُ
# عبر حزمٍ لأنّي كنتُ أقيس دالّةً في معزل — والدالّةُ قد تصحّ والنقطةُ لا
# تستدعيها. فيُسأل خادمٌ حقيقيٌّ عبر HTTP ويُقارَن الصفُّ بما تحسبه الصفحة.
echo
python3 scripts/audit/screener_endpoint_e2e.py || _note "$LINENO"

# D229: الغيابُ يُخزَّن كما يُخزَّن الحضور. قال إسنادُ العدّاد إنّ هيكلةَ
# الملكية ابتلعت ‎599 نداءً في يوم — لبيانٍ يتغيّر ربعياً. والسبب: غيابُ
# البيان عند المزوّد لا يُخزَّن، فيُعاد السؤالُ في كلّ تحليلٍ أبداً.
echo
python3 scripts/audit/absent_is_cached.py || _note "$LINENO"

# D215: أطوارُ الجلسة بحدودها الحقيقية (‏تداول: مستمرٌّ حتى 15:00 ثمّ مزادٌ
# وسعرُ إغلاقٍ حتى 15:20). كانت 14:30/15:00 في الخادم والواجهة معاً، فقال
# التطبيقُ «مغلق» والسوقُ يعمل.
echo
python3 scripts/audit/market_hours.py || _note "$LINENO"

echo
python3 scripts/audit/ts_undefined.py || _note "$LINENO"
echo
_node scripts/audit/render_smoke.mjs || _note "$LINENO"
_node scripts/audit/lab_render.mjs || _note "$LINENO"
_node scripts/audit/latin_digits_d615.mjs || _note "$LINENO"
_node scripts/audit/motion_d616.mjs || _note "$LINENO"
_node scripts/audit/selects_d617.mjs || _note "$LINENO"
_node scripts/audit/event_card_d620.mjs || _note "$LINENO"

# ‏D918: الفحوصُ الثلاثة التالية تفتح الواجهةَ مبنيّةً — فتُبنى هنا مرّةً (كانت تتخطّى نفسَها بصمتٍ في كلّ جولة)
echo
_build_front || _note "$LINENO"
_node scripts/audit/widget_update_d950.mjs || _note "$LINENO"   # ‏D963: بعد البناء — يقارن القالبَ المنشور به · ‏D950: الويدجت يحدّث نفسَه بضغطة حين تصدر نسخةٌ جديدة

# D301: الفوريةُ تُقاس على شاشةٍ حقيقية — لا بالشيفرة ولا بالوعد. يُخدَم
# بناءُ الواجهة ومجرًى يدفع، ويُلتقَط نصُّ الرقم فيُحسَب تغيّرُه وفجواته.
echo
_node scripts/audit/live_screen.mjs || _note "$LINENO"

# D324: وتبويبُ «صفقات خاصة» كذلك يُفتح في متصفّحٍ حقيقيّ — شعارُ كلّ
# صفٍّ مرسومٌ، وأيقونةُ البحث تتمدّد وتفرز بالرمز وبالاسم الدارج.
echo
_node scripts/audit/deals_screen.mjs || _note "$LINENO"

# D333: وقسمُ التقارير يُفتح ببياناتٍ ناقصةٍ قصداً — الغائبُ شرطةٌ لا صفر،
# والنوعُ بالعربية، وحبرُ الورقة من لوحها لا من مظهر التطبيق.
echo
_node scripts/audit/reports_screen.mjs || _note "$LINENO"
# ‏D919: سياسةُ المحتوى لا تكسر صفحةً — كلُّ المسارات في متصفّحٍ تحت السياسة نفسِها على البناء المنشور
_node scripts/audit/csp_d919.mjs || _note "$LINENO"

# D332: وهويّةُ التصميم — لا مبدِّلَ مكتوباً باليد ينافس `seg`.
echo
python3 scripts/audit/design_identity.py || _note "$LINENO"

# D216: لا عنوانَ بطاقةٍ بلا مضمون. رأى المالكُ «ميزان خبراء الحوكمة» فوق
# فراغٍ حين امتنع المحرّك، وكشف الحارسُ حالةً ثانيةً في «تحليل المخاطر»:
# شرطُها كان `!risk` و`[]` قيمةٌ صادقةٌ في جافاسكربت.
echo
_node scripts/audit/empty_sections.mjs || _note "$LINENO"

# أمرُ المالك + البند ٣٢: حارسٌ يتقمّص المستخدم. لا يفحص وحدةً بل **رحلة**:
# يفتح الشاشاتِ ببياناتٍ تُشبه الواقع ويسأل ما يسأله المالك — خطأٌ يُطفئ
# الصفحة · قيمةٌ معطوبةٌ تُقرأ · عنوانٌ فوق فراغ · زرٌّ بلا اسم · حكمان
# لورقةٍ واحدة. فلا يكون المالكُ هو جهازَ الاختبار.
echo
_node scripts/audit/user_walk.mjs || _note "$LINENO"

# البند ٣١: عددُ الفحوص المنفَّذة يُقارَن بالمُسجَّل قبل الحكم بالنظافة.
# يُشغَّل بعد الجميع، ومخرَجُه لا يدخل الإحصاءَ (يُقرأ الملفُّ قبل كتابته).
echo
python3 scripts/audit/check_census.py "$_AUDIT_LOG" || _note "$LINENO"

if [ "${1:-}" = "--live" ]; then
  echo
  if [ -z "${SP_TOKEN:-}" ]; then
    echo "⚠ الطبقة الحيّة تحتاج SP_TOKEN (وSP_URL إن لم يكن على 8098)."
    fail=1
  else
    _node scripts/audit/browser.mjs || _note "$LINENO"
    echo
    # B-FADED (D014): نصٌّ يذوب في أرضيته. يُقاس بالتركيب لا بقراءة الرمز
    # — الشفافيةُ والتدرّجُ كلاهما أسقط صياغتين سابقتين لهذا المسح.
    _node scripts/audit/faded.mjs || _note "$LINENO"
    echo
    # B-FRAMES (D016): تشوّهُ إطار. وُلد من حلقة «رأي الذكاء» التي اختلّت
    # حين رُفع سلّم الاستدارة العامّ — تشوّهٌ أحدثه تعديلٌ في موضعٍ آخر.
    _node scripts/audit/frames.mjs || _note "$LINENO"
  fi
fi

# ‏D889: لا خادمَ معاينةٍ من خارج الجولة يعمل أثناءها — يشاركها كاشَ الاعتماديّات فيُسقط فحوصَها بلا عطبٍ في الشفرة
if [ -n "${_LD:-}" ]; then _lanes_end || _note "$LINENO"; fi   # ‏D1109
if [ -n "$_FOREIGN" ]; then
  echo "FAIL ‏D889 خادمُ معاينةٍ من خارج اللجنة عمل أثناءها (${_FOREIGN}) — يشاركها كاشَ الاعتماديّات؛ تُعاد الجولةُ بلا خادمٍ موازٍ"
  _note "$LINENO"
else
  echo "PASS ‏D889 لا خادمَ معاينةٍ من خارج اللجنة عمل أثناءها — كاشُ الاعتماديّات لها وحدها"
fi

# ‏D882: لا خادمَ معاينةٍ يتيمٌ بعد اللجنة — كلُّ فحصِ متصفّحٍ يُغلق ما شغّله (يُعدّ ما بقي حيّاً ويُقارن بما قبل البدء)
_V1="$(_vite_n)"
if [ "${_V1:-0}" -gt "${_V0:-0}" ]; then
  echo "FAIL ‏D882 بقي بعد اللجنة $(( ${_V1:-0} - ${_V0:-0} )) خادمَ معاينةٍ حيّاً — فحصُ متصفّحٍ لم يُغلق ما شغّله"
  _note "$LINENO"
else
  echo "PASS ‏D882 لا خادمَ معاينةٍ يتيمٌ بعد اللجنة — ما شغّلته فحوصُ المتصفّح أُغلق كلُّه (${_V1:-0} بعدها · ${_V0:-0} قبلها)"
fi

if [ -n "${_FP0}" ]; then
  _FP1="$(_tree_fp)"
  if [ "${_FP0}" != "${_FP1}" ]; then
    echo
    echo "FAIL ‏D792 الشجرةُ تغيّرت أثناء اللجنة (${_FP0} ← ${_FP1}) — ما كُتب بعد بدئها لم تشمله فحوصٌ سبقته؛ تُعاد على شجرةٍ ثابتة."
    _note "$LINENO"
  else
    echo "PASS ‏D792 الشجرةُ ثابتةٌ من بدء اللجنة إلى نهايتها (${_FP0}) — الحكمُ على ما فُحص كلُّه"
  fi
fi
echo
if [ "$fail" = "0" ] && [ "${_SKIPPED}" -gt 0 ]; then
  echo "✔ اجتاز فيما قِيس — و${_SKIPPED} فحصَ متصفّحٍ لم يُقَس هنا (لا node): تُقاس في بيئة التطوير قبل كلّ تسليم."
elif [ "$fail" = "0" ]; then
  echo "✔ اجتاز فحص اللجنة."
else
  echo "✖ لم يجتز — راجع الملاحظات أعلاه قبل التسليم."
  if [ -n "${_FAILED_AT}" ]; then
    echo "  والساقطُ بعينه (سطرُ النداء في run.sh ← السكربت):"
    for _ln in ${_FAILED_AT}; do
      _cmd="$(sed -n "${_ln}p" scripts/audit/run.sh \
              | sed 's/[[:space:]]*||.*//; s/^[[:space:]]*//')"
      echo "    سطر ${_ln}: ${_cmd:-?}"
    done
    echo "  وصفرُ FAIL مع سقوطٍ هنا يعني حالةَ خروجٍ لا ملاحظةَ سلوك —"
    echo "  فيُقرأ سببُه في مخرَج ذلك السكربت (شبكةٌ · تبعيةٌ · بيئة)."
  fi
fi
exit "$fail"
