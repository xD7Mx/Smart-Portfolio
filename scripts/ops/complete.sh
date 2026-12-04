#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────
# أمرٌ واحدٌ يُكمل الدورةَ ويطبع حكماً — للمالك حين يعود إلى الخادم.
#
#   bash scripts/ops/complete.sh            كلُّ شيءٍ بالترتيب
#   bash scripts/ops/complete.sh --no-sweep بلا مسحةِ التقييم (أسرع)
#
# ولا يبني حزمةً ولا يسلّم شيئاً: البناءُ بإذنٍ صريحٍ وحدَه (بند الميثاق
# الثالث)، وهذا يهيّئ ويقيس ويقول ما بقي.
#
# الترتيبُ معلَنٌ ولكلّ خطوةٍ سببُها:
#   ١· تسويةُ الشجرة كاملةً — لا سحبٌ جزئيٌّ يجعل اللجنةَ تحكم على
#      ملفٍّ قديم (‏D376).
#   ٢· إعادةُ الخادم ليقرأ الشفرةَ الجديدة.
#   ٣· لقطةُ «تداول» تُجلَب صريحةً — عمليةٌ جديدةٌ لا ترث مخزَنَ الخادم
#      (‏D397).
#   ٤· حصادُ القوائم لمن شاخ إيداعُه أو غاب.
#   ٥· مسحةُ التقييم: درجةٌ وسعرٌ عادلٌ لكلّ شركةٍ في الرئيسيّ (273).
#   ٦· سلسلةُ المعلومة حلقةً حلقةً (‏chain_integrity).
#   ٧· لجنةُ كشف الأعطال — بمهمّة ‎audit‎ منفردة لا هنا (‏D716).
#   وكلُّ عملٍ ثقيلٍ خلف بوّابة الذاكرة (‏mem_gate.sh): الخادمُ ‎909‎ م.ب، فلا يبدأ ثقيلٌ قبل أن
#   يُكمل الخادمُ إقلاعَه ويتّسع المتاح (‏D716).
# ─────────────────────────────────────────────────────────────────────────
set -u
cd "$(dirname "$0")/../.." || exit 2
BR="claude/sharp-tesla-dwc2xg"
C="${SP_CONTAINER:-sp_backend}"
SWEEP=1
[ "${1:-}" = "--no-sweep" ] && SWEEP=0

say() { printf '\n══ %s ══\n' "$1"; }

say "١ · تسويةُ الشجرة على $BR"
git fetch origin "$BR" && git checkout FETCH_HEAD -- . && \
  echo "الشجرةُ عند $(git rev-parse --short FETCH_HEAD)" || \
  { echo "✘ تعذّرت التسوية — تُراجَع الشبكةُ أو الصلاحيات"; exit 1; }
# ‏D715: والتسويةُ تامّة — `checkout -- .` يكتب الملفّاتِ ولا يحذف ما حُذف من الفرع، فبقيت على الخادم ملفّاتٌ محذوفة
# (قِيس: ‏investor_calls.py · InvestorCalls.tsx). فيُثبَّت المستودعُ على إيداع الفرع، ويُزال من القرص ما يقول تاريخُ الفرع
# إنه حُذف — وحده: لا يُمسّ ملفٌّ لا تاريخَ له (‏.env · البيانات).
git -c advice.detachedHead=false checkout -q -f --detach FETCH_HEAD 2>/dev/null || true
STALE="$(git ls-files --others --exclude-standard -- frontend/src backend/app scripts 2>/dev/null | while read -r f; do
  git log FETCH_HEAD -1 --format=%h --diff-filter=D -- "$f" 2>/dev/null | grep -q . && echo "$f"; done)"
if [ -n "$STALE" ]; then
  echo "ملفّاتٌ حُذفت من الفرع وبقيت على القرص — تُزال:"; echo "$STALE" | sed 's/^/  /'
  echo "$STALE" | while read -r f; do rm -f -- "$f"; done
fi

say "١ب · أسماءُ «تداول» الرسمية (D520) — قبل الإعادة لتُقرأ عند الإقلاع"
docker exec "$C" python -c "
import asyncio, sys; sys.path.insert(0,'/app')
from app.services.tadawul_sync import sync_official
r = asyncio.run(sync_official())
print({k: (v if k != 'changed' else len(v)) for k, v in r.items()})
for c in (r.get('changed') or [])[:40]: print(' ', c['symbol'], c['from'], '←', c['to'])
" 2>&1 | grep -vE "INFO|DEBUG" | tail -45

say "٢ · إعادةُ الخادم"
# ‏D434: `up -d` يُطبّق إعداد الحاوية إن تغيّر (أمرُ التشغيل بلا --reload)،
# ثمّ الإعادةُ تقرأ الشفرةَ الجديدة — فالخادمُ لا يُعاد إلا هنا.
docker compose up -d --no-deps backend >/dev/null 2>&1 || true
docker restart "$C" >/dev/null 2>&1 && sleep 12 && echo "أُعيد $C" || \
  echo "⚠ تعذّرت إعادةُ $C — يُراجَع اسمُ الحاوية (SP_CONTAINER=…)"
# ‏D913 (التدقيق F-28) — ‏nginx بعد إعادة الخادم:
#  (أ) يحلّ اسمَ ‎backend‎ مرّةً عند تحميله، و‎`up -d`‎ أعلاه يُعيد إنشاءَ الحاوية إن تغيّر إعدادُها فتأخذ عنواناً جديداً ⇐ ‎502‎
#      حتى يُعاد تحميلُه. فيُعاد تحميلُه بعد كلّ إعادة (كما في backend_deps.sh) — رشيقاً بلا انقطاع.
#  (ب) ملفّا إعداده مربوطان ملفّاً ملفّاً (‏docker-compose.yml)، والتسويةُ أعلاه تستبدل الملفَّ (عقدةٌ جديدة) فتبقى الحاويةُ
#      تقرأ القديم وإعادةُ التحميل لا ترى الجديد — قِيس: ملفٌّ فُتح قبل ‎git checkout‎ بقي على محتواه القديم بلا روابط.
#      فإن اختلف ما تقرؤه الحاويةُ عمّا على القرص: يُختبر الجديدُ (‎nginx -t‎) في حاويةٍ عابرةٍ بمرابطها وشبكتها نفسِها، فإن
#      اجتاز أُعيدت الحاويةُ (ثانيتان) فقرأته، وإلا بقي القديمُ يعمل وقيل ذلك — لا إعادةَ بإعدادٍ لم يجتز.
NGX=sp_nginx
ngx_stale() {
  docker exec "$NGX" cat /etc/nginx/conf.d/default.conf 2>/dev/null | cmp -s - docker/nginx.conf || return 0
  docker exec "$NGX" cat /etc/nginx/sp-app.conf 2>/dev/null | cmp -s - docker/nginx-app.conf || return 0
  return 1
}
if ngx_stale; then
  NIMG="$(docker inspect -f '{{.Config.Image}}' "$NGX" 2>/dev/null)"
  if [ -n "$NIMG" ] && docker run --rm --network "container:$NGX" --volumes-from "$NGX" --entrypoint nginx "$NIMG" -t >/dev/null 2>&1; then
    docker restart "$NGX" >/dev/null 2>&1; sleep 2
    if docker exec "$NGX" nginx -t >/dev/null 2>&1 && ! ngx_stale; then
      echo "أُعيد nginx بإعداده الجديد (تغيّر في الفرع)"
    else
      echo "  ✘ nginx بعد إعادته لا يجتاز الفحص أو لا يقرأ الجديد — يُراجَع فوراً (docker logs $NGX)"
    fi
  else
    echo "  ⚠ إعدادُ nginx الجديد لم يجتز ‎nginx -t‎ في حاويةٍ عابرة — بقي القديمُ يعمل، ويُراجَع"
    docker exec "$NGX" nginx -s reload >/dev/null 2>&1 && echo "أُعيد تحميلُ nginx (بإعداده القديم)" || echo "  ⚠ تعذّر إعادةُ تحميل nginx — يُراجَع إن ردّ 502"
  fi
else
  docker exec "$NGX" nginx -s reload >/dev/null 2>&1 && echo "أُعيد تحميلُ nginx" || echo "  ⚠ تعذّر إعادةُ تحميل nginx — يُراجَع إن ردّ 502"
fi

say "٢ب · الواجهة — هل تغيّرت منذ آخر بناء؟ (D715 · D716)"
# ‏D715: كانت الدورةُ تُعيد الخادمَ وحدَه فلم تُرَ تعديلاتُ الواجهة («لم أجد التحديثات»)، فصارت تبنيها هنا.
# ‏D716: وبناؤها هنا خنق الخادم (‏909 م.ب): اجتمع مع إقلاعه وحصاد القوائم ومسحة التقييم فقتلت النواةُ ‎uvicorn‎ لنفاد الذاكرة.
# فلا بناءَ في هذه الدورة: تُقارَن بصمةُ شجرة الواجهة بآخر بناء ويُعلَن الفرق، وتُبنى بمهمّة ‎web‎ منفردةً خلف بوّابة الذاكرة.
WEB_NOW="$(git rev-parse FETCH_HEAD:frontend 2>/dev/null || true)"
if [ -n "$WEB_NOW" ] && [ "$(cat .web_built_tree 2>/dev/null)" != "$WEB_NOW" ]; then
  echo "⚠ الواجهةُ تغيّرت ($(printf %.8s "$WEB_NOW")) ولم تُبنَ بعد — تُبنى بمهمّة web منفردة (لا هنا: الذاكرةُ لا تتّسع لهما معاً)"
else
  echo "الواجهةُ كما بُنيت آخرَ مرّة — لا تغيير"
fi

# ‏D716: لا عملَ ثقيلٌ حتى يُكمل الخادمُ إقلاعَه — إقلاعُه نفسُه ثقيلٌ (خطواتُه السبع)، ومزاحمتُه تُطيله وتخنق الذاكرة
if ! bash scripts/ops/mem_gate.sh 150 "بقيّة الدورة"; then
  echo "✘ توقّفت الدورةُ هنا حفاظاً على الخادم — تُعاد حين يهدأ"; exit 1
fi

say "٣ · لقطةُ «تداول»"
docker exec "$C" python -c "
import asyncio, sys; sys.path.insert(0,'/app')
from app.services import tadawul_market as tm
print(asyncio.run(tm.refresh()))
r,l,a = tm.usable_rows(); print('رموزٌ:', len(r), '· حيّة:', l, '·', a)
" 2>&1 | grep -vE "INFO|DEBUG" | tail -3

say "٤ · حصادُ القوائم (السوقُ الرئيسيّ)"
docker exec "$C" python -c "
import asyncio, sys; sys.path.insert(0,'/app')
from app.data.market_universe import MARKET_UNIVERSE
from app.data.universe import main_market
from app.services import tadawul_xbrl as X
syms = [s for s in sorted(main_market(MARKET_UNIVERSE)) if not s.startswith('9')]
print('يُحصد:', len(syms))
print(asyncio.run(X.refresh(syms, conc=8)))
" 2>&1 | grep -vE "DEBUG" | tail -4

say "٤ب · مستشارُ الريت — صافي الأصول والتوزيعات من إعلانات «تداول» (D554)"
docker exec "$C" python -c "
import asyncio, sys; sys.path.insert(0,'/app')
from app.services.market_screener import get_cached_screener
from app.services.statement_merge import archetype_of
from app.services.reit_advisor import build
from app.services.tadawul_market import row_for
async def m():
    n = 0
    for r in get_cached_screener() or []:
        s = str(r.get('symbol'))
        if archetype_of(s) == 'reit':
            a = await build(s, (row_for(s) or {}).get('price'), force=True)
            n += 1 if a and a.get('nav') else 0
    print('ريتاتٌ بصافي أصولٍ منشور:', n)
asyncio.run(m())
" 2>&1 | grep -vE "DEBUG|INFO" | tail -2

if [ "$SWEEP" = "1" ] && ! bash scripts/ops/mem_gate.sh 250 "مسحة التقييم" 60; then
  SWEEP=0; echo "… المسحةُ مؤجَّلةٌ إلى موعدها الليليّ — الذاكرةُ لا تتّسع لها الآن"
fi
if [ "$SWEEP" = "1" ]; then
  say "٥ · مسحةُ التقييم — درجةٌ وسعرٌ عادلٌ لكلّ شركة"
  docker exec "$C" python -c "
import asyncio, sys; sys.path.insert(0,'/app')
from app.services.market_valuation_sweep import sweep
print(asyncio.run(sweep()))
" 2>&1 | grep -vE "DEBUG" | tail -4
else
  say "٥ · مسحةُ التقييم — مُتخطّاةٌ بطلبك"
fi

say "٦ · سلسلةُ المعلومة حلقةً حلقةً"
# ══ والحلقةُ العاشرةُ تُقاس على الخادم لا «لم تُقَس» ══ (D427)
# حلقةُ الشاشة قراءةٌ ساكنةٌ لملفّات الواجهة، والحاويةُ لا تحملها —
# فخرجت «لم يُقَس» في كلّ دورة، وسلسلةٌ «متّصلةٌ» فيها حلقةٌ لم تُرَ.
# فتُنسخ ملفّاتُ الواجهة من شجرة الخادم — وهي التي تُبنى منها الواجهةُ
# المنشورة — إلى مجلّدٍ مؤقّتٍ في الحاوية، وتُدلّ السلسلةُ عليه.
docker exec "$C" rm -rf /tmp/sp_front >/dev/null 2>&1 || true
tar cf - frontend/src 2>/dev/null \
  | docker exec -i "$C" sh -c 'mkdir -p /tmp/sp_front && tar xf - -C /tmp/sp_front' \
  || echo "⚠ تعذّر نسخُ الواجهة إلى الحاوية — الحلقةُ العاشرةُ لن تُقاس"
docker exec -e SP_FRONT_ROOT=/tmp/sp_front "$C" \
  python /app/scripts/audit/chain_integrity.py 2>&1 | grep -vE "INFO|DEBUG"

say "٧ · لجنةُ كشف الأعطال"
# ‏D716: اللجنةُ الكاملةُ (‏2500 فحص في حاويةٍ ثانية) لا تُشغَّل في دورة النشر — كانت أحدَ ما خنق الخادم. تُشغَّل قبل كلّ دفعٍ
# في بيئة التطوير، وعلى الخادم بمهمّة ‎audit‎ منفردةً خلف بوّابة الذاكرة وبسقفٍ لحاويتها.
echo "اللجنةُ الكاملة تُشغَّل بمهمّة audit منفردة — لا في دورة النشر"

say "الخلاصة"
echo "إن خرجت السلسلةُ متّصلةً واللجنةُ نظيفةً فالمنتَجُ جاهزٌ للمراجعة."
echo "ولا تُبنى حزمةٌ إلا بأمرك الصريح — واسمُها spupdatechanged.tar.gz"
echo "وتُبنى بـ bash scripts/package.sh وحدَه، وتُسلَّم بأمر تركيبها معها."
