#!/usr/bin/env bash
# ══ تجديدُ شهادة https (D875) — من جدول الخادم مرّتين يومياً ══
# ‏certbot لا يجدّد إلا والباقي دون ثلاثين يوماً، فأغلبُ المرّات لا شيء. وإن جدّد أعاد nginx قراءةَ الشهادة بلا انقطاع.
set -euo pipefail
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
SSL="$ROOT/docker/ssl"
echo "== $(date -u '+%F %T') =="
sudo -n certbot renew -q --config-dir "$SSL" --work-dir /var/lib/sp-certbot --logs-dir /var/log/sp-certbot --non-interactive \
  --deploy-hook "docker exec sp_nginx nginx -s reload"
echo "ok"
