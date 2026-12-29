#!/usr/bin/env bash
# ‏D1095 (المالك 2026-12-21: «نعم ابدأ» — الخطّةُ المجّانية): أرشيفُ أسعار العقود الحقيقية من بوّابة IBKR كلَّ يومٍ قبل الإغلاق.
#   run    (من المجدول) — يحفظ اليومَ في ~/ibkr_opt/YYYY-MM-DD.csv.gz إن كان في النافذة، ولا يترك ملفّاً فارغاً
#   now    تشغيلٌ فوريٌّ للتجربة خارجَ النافذة
#   setup  يضع السطرين في جدول المستخدم (‏52 دقيقة 19 و20 UTC، و22 دقيقة 20 و21 — فأحدُ كلٍّ منهما 15:52 و16:22 بنيويورك صيفاً وشتاءً، ‏D1210) · remove يزيلهما
#   check  هل يُشترى عقدا ليلة القوّة بالسعر الذي حُسبت به؟ (‏pair_price_check.py — قراءةٌ وحدها، ويطبع الخلاصة)
#   ladder كم يبعد عرضُ العقدين عن وسطهما، وأين نُفّذت أوامرُ الامتحان بينهما؟ (‏pair_ladder.py — قراءةٌ وحدها) · وبكم يُشترى عقدُ الغد (‏binary_ladder.py)
#   list   الأرشيفُ وسطرُ الجدول · pack يجمعه في ملفٍّ واحدٍ للقياس
set -u
MODE="${1:-run}"
DIR="$HOME/ibkr_opt"; REPO="$HOME/Smart-Portfolio"; TAG="# sp-ibkr-opt-archive"
mkdir -p "$DIR"
bars(){ zcat "$1" 2>/dev/null | wc -l; }
own(){ t=$(zcat "$1" 2>/dev/null | sed -n 2p | cut -d, -f6); [ -n "$t" ] && [ "$(TZ=America/New_York date -d "@$t" +%F)" = "$(basename "$1" .csv.gz)" ]; }   # ‏D1210: ملفٌّ شموعُه من يومٍ غير اسمه لا يُقاس
case "$MODE" in
  run|now)
    f="$DIR/$(TZ=America/New_York date +%F)"
    arg=""; [ "$MODE" = now ] && arg="now"
    docker exec -i sp_ibgw python - $arg < "$REPO/scripts/ops/ibkr_opt_archive.py" > "$f.tmp" 2>> "$DIR/log"
    # ‏D1210: المرّةُ الثانيةُ تُكمل الأولى ولا تُنقصها
    if [ -s "$f.tmp" ] && [ "$(bars "$f.tmp")" -ge "$(bars "$f.csv.gz")" ]; then mv "$f.tmp" "$f.csv.gz"; else rm -f "$f.tmp"; fi
    tail -4 "$DIR/log"
    ls -la "$f.csv.gz" 2>/dev/null || echo "لا ملفَّ لليوم (خارجَ النافذة أو تعذّر)" ;;
  setup)
    job="* * 1-5 bash $REPO/scripts/ops/ibkr_opt_archive.sh run >/dev/null 2>&1 $TAG"
    ( crontab -l 2>/dev/null | grep -v -- "$TAG"; echo "52 19,20 $job"; echo "22 20,21 $job" ) | crontab -
    echo "• الجدول:"; crontab -l | grep -- "$TAG" ;;
  remove)
    ( crontab -l 2>/dev/null | grep -v -- "$TAG" ) | crontab -
    echo "• أُزيل السطر"; crontab -l 2>/dev/null | grep -c -- "$TAG" ;;
  list)
    crontab -l 2>/dev/null | grep -- "$TAG" || echo "لا سطرَ في الجدول"
    ls -la "$DIR" | tail -30; tail -6 "$DIR/log" 2>/dev/null ;;
  pack)
    tar czf "$RUNNER_TEMP/ibkr-opt.tgz" -C "$DIR" $(cd "$DIR" && ls *.csv.gz contracts/*.csv.gz 2>/dev/null) && ls -la "$RUNNER_TEMP/ibkr-opt.tgz" ;;
  check)
    for f in $(ls "$DIR"/20??-??-??.csv.gz | tail -4); do own "$f" || continue
      zcat "$f" | docker exec -i sp_backend python /app/scripts/ops/pair_price_check.py "$(basename "$f" .csv.gz)" 2>&1 | grep -v "INFO"
    done ;;
  ladder)
    for f in $(ls "$DIR"/20??-??-??.csv.gz | tail -6); do own "$f" || continue
      zcat "$f" | docker exec -i sp_backend python /app/scripts/ops/pair_ladder.py "$(basename "$f" .csv.gz)" 2>&1 | grep -v "INFO"
      zcat "$f" | docker exec -i sp_backend python /app/scripts/ops/binary_ladder.py "$(basename "$f" .csv.gz)" 2>&1 | grep -v "INFO"   # ‏H253: وعقدُ الغد في دقائق الإغلاق
    done ;;
  *) echo "وضعٌ غيرُ مقبول: [$MODE]"; exit 2 ;;
esac
