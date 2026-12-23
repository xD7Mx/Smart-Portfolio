#!/usr/bin/env bash
# ‏D1128 (المالك 2026-12-23: «اجعل لدينا اسعار عقود يومية حقيقية للشركات والصناديق … نحمله لدينا في الارشيف»): أيّامُ العقود الجديدةُ تُضاف وحدها.
#   run    (من المجدول) — يحفظ كلَّ يومٍ لم يُحفظ في ~/ibkr_opt/contracts/YYYY-MM-DD.csv.gz، كاملاً أو لا يُحفظ · now الشيءُ نفسُه الآن في الخلفية
#   setup  يضع السطرَ في جدول المستخدم (10:20 UTC من الثلاثاء إلى السبت: السوقُ مغلقٌ ولا عملَ على الخادم) · remove يزيله
#   list   آخرُ الأيّام وسطرُ الجدول
# المصدرُ عامٌّ بلا مفتاح (‏DoltHub · ‏CC BY-SA 4.0)، والأسماءُ من الأرشيف نفسِه في المستودع؛ ويضمّها إلى الأرشيف: contracts.py merge
set -u
MODE="${1:-run}"
REPO="${SP_REPO:-$HOME/Smart-Portfolio}"; DIR="$HOME/ibkr_opt/contracts"; TAG="# sp-contracts-archive"
mkdir -p "$DIR"
case "$MODE" in
  now)
    # ‏D1134: مُشغِّلُ GitHub يقتل عند انتهاء المهمّة كلَّ عمليّةٍ تحمل علامتَه — فبدونها تبقى (قُتلت الجولةُ الأولى 2026-12-23 قبل أن تكتب سطراً)
    RUNNER_TRACKING_ID= nohup bash "$REPO/scripts/ops/contracts_archive.sh" run > /dev/null 2>&1 < /dev/null &
    echo "• بدأ في الخلفية (نحو نصف ساعةٍ لليوم) — والحالُ بـlist" ;;
  run)
    exec 9> "$DIR/.lock"; flock -n 9 || { echo "تعمل الآن"; exit 0; }
    nice -n 15 timeout 5400 python3 "$REPO/scripts/research/saqr_paths/contracts.py" fetch "$DIR" >> "$DIR/log" 2>&1
    echo "• انتهى $(date -u +'%F %H:%M') UTC (رمز $?)" >> "$DIR/log"
    tail -6 "$DIR/log" ;;
  setup)
    line="20 10 * * 2-6 bash $REPO/scripts/ops/contracts_archive.sh run >/dev/null 2>&1 $TAG"
    ( crontab -l 2>/dev/null | grep -v -- "$TAG"; echo "$line" ) | crontab -
    echo "• الجدول:"; crontab -l | grep -- "$TAG" ;;
  remove)
    ( crontab -l 2>/dev/null | grep -v -- "$TAG" ) | crontab -
    crontab -l 2>/dev/null | grep -- "$TAG" || echo "• أُزيل السطر" ;;
  list)
    crontab -l 2>/dev/null | grep -- "$TAG" || echo "لا سطرَ في الجدول"
    ls -la "$DIR" | tail -15; du -sh "$DIR" | cut -f1; tail -6 "$DIR/log" 2>/dev/null || echo "لم تعمل بعد" ;;
  *) echo "وضعٌ غيرُ مقبول: [$MODE]"; exit 2 ;;
esac
