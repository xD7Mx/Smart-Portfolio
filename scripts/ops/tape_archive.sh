#!/usr/bin/env bash
# ‏D1235 (المالك 2026-12-30: «احفظها على ذاكرة التخزين 60 جيجا للخادم وليس الميموري حتى لا تضيق المساحة»): أسعارُ تداول العقود كلَّ دقيقتين على القرص، لمحاكي الوسيط.
#   run    (من المجدول) — عقودُ آخر الانتهاءات إلى ~/ibkr_opt/tape/YYYY-MM-DD.csv.gz، عمليّةٌ مستقلّةٌ عن التطبيق بعقدٍ واحدٍ في الذاكرة · now الشيءُ نفسُه الآن في الخلفية
#   setup  يضع السطرَ في جدول المستخدم (22:40 UTC من الإثنين إلى الجمعة: بعد الإغلاق وبعد أعمال ليلته) · remove يزيله
#   list   آخرُ الملفّات وحجمُها وما بقي في القرص وسطرُ الجدول
set -u
MODE="${1:-run}"
REPO="${SP_REPO:-$HOME/Smart-Portfolio}"; DIR="$HOME/ibkr_opt/tape"; TAG="# sp-tape-archive"
MOST_MB=12000; FREE_MB=8000                                            # حدُّ الأرشيف على القرص · وما يبقى فيه خالياً دائماً
mkdir -p "$DIR"
case "$MODE" in
  now)
    # ‏D1134: مُشغِّلُ GitHub يقتل عند انتهاء المهمّة كلَّ عمليّةٍ تحمل علامتَه — فبدونها تبقى
    RUNNER_TRACKING_ID= nohup bash "$REPO/scripts/ops/tape_archive.sh" run > /dev/null 2>&1 < /dev/null &
    echo "• بدأ في الخلفية — والحالُ بـlist" ;;
  run)
    exec 9> "$DIR/.lock"; flock -n 9 || { echo "تعمل الآن"; exit 0; }
    used=$(du -sm "$DIR" | cut -f1); free=$(df -Pm "$DIR" | awk 'NR==2 {print $4}')
    if [ "$used" -ge "$MOST_MB" ] || [ "$free" -le "$FREE_MB" ]; then echo "✘ القرص: الأرشيف ${used} م.ب والخالي ${free} م.ب — لم يُجمع $(date -u +%F)" | tee -a "$DIR/log"; exit 4; fi
    ( ulimit -v 400000; nice -n 15 timeout 5400 python3 "$REPO/scripts/ops/tape_get.py" "$DIR" ) >> "$DIR/log" 2>&1
    echo "• انتهى $(date -u +'%F %H:%M') UTC (رمز $?)" >> "$DIR/log"
    tail -6 "$DIR/log" ;;
  setup)
    line="40 22 * * 1-5 bash $REPO/scripts/ops/tape_archive.sh run >/dev/null 2>&1 $TAG"
    ( crontab -l 2>/dev/null | grep -v -- "$TAG"; echo "$line" ) | crontab -
    echo "• الجدول:"; crontab -l | grep -- "$TAG" ;;
  remove)
    ( crontab -l 2>/dev/null | grep -v -- "$TAG" ) | crontab -
    crontab -l 2>/dev/null | grep -- "$TAG" || echo "• أُزيل السطر" ;;
  list)
    crontab -l 2>/dev/null | grep -- "$TAG" || echo "لا سطرَ في الجدول"
    ls -la "$DIR" | tail -15; echo "الأرشيف $(du -sm "$DIR" | cut -f1) م.ب · خالي القرص $(df -Pm "$DIR" | awk 'NR==2 {print $4}') م.ب"; tail -6 "$DIR/log" 2>/dev/null || echo "لم تعمل بعد" ;;
  *) echo "وضعٌ غيرُ مقبول: [$MODE]"; exit 2 ;;
esac
