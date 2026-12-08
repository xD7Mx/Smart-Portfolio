#!/usr/bin/env bash
# ══ https بالاسم (D875) — شهادةُ Let's Encrypt مجّانيّةٌ تتجدّد وحدها ══
# المالك 2026-12-02: «نطاقٌ باسمي» ثمّ «سأعتمد نصيحتك» — اشترى mahfazati.org من Cloudflare، وسجلُّه A إلى هذا الخادم.
# وكان التطبيقُ على http بالأرقام: كلمةُ المرور وتوكنُ الجلسة يسافران مكشوفَين (‏docker/nginx-tls.conf.example).
# يُشغَّل على الخادم الجديد (مهمّة https_setup) — ويُعاد بلا ضرر:
#   ١ الاسمُ (وwww) يشيران إلى هذا الخادم نفسِه — وإلا قيل ما يُصلَح في Cloudflare ولم يُطلب شيء
#   ٢ nginx بإعداده الجديد (مجلّدُ التحدّي ومواقعُ التطبيق) — ويُثبت أنّ مسارَ التحدّي يصل من الخارج قبل أيّ طلب
#   ٣ الشهادة: تجربةٌ على خادم الاختبار أوّلاً (لا تُستهلك حدودُ Let's Encrypt بخطأ)، ثمّ الحقيقيّة — بلا إيميل (لا يخرج شيءٌ عن المالك)
#   ٣ب تجربةُ التجديد نفسِه (‏D967 · ‏HSTS سنة) — وإلا لا يُوضع شيء
#   ٤ موقعُ https من القالب — ولا يُفعَّل إلا إن قبله `nginx -t`، وإن لم يردّ https بعده حُذف وعاد كلُّ شيءٍ كما كان
#   ٥ التجديدُ التلقائيّ في جدول الخادم (‏https_renew.sh) — والعنوانُ بالأرقام يبقى يعمل على http احتياطاً
set -euo pipefail
DOMAIN="${SP_DOMAIN:-mahfazati.org}"
ROOT="${SP_ROOT:-$HOME/Smart-Portfolio}"
SSL="$ROOT/docker/ssl"
WEB="$ROOT/docker/certbot-www"
SUDO="sudo -n"
[ -n "${SP_TEST:-}" ] && SUDO=""
CB=(--config-dir "$SSL" --work-dir "${SP_CB_WORK:-/var/lib/sp-certbot}" --logs-dir "${SP_CB_LOGS:-/var/log/sp-certbot}" --non-interactive)
STEP="البدء"
ENABLED=0

finish() {
  local rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "✘ تعذّر https في خطوة «$STEP» — الموقعُ على http كما كان"
    if [ "$ENABLED" = 1 ]; then                                # فُعِّل ولم يُثبت نفسَه: يُرفع ويعود nginx إلى ما قبله
      $SUDO rm -f "$SSL/https.conf"
      docker exec sp_nginx nginx -s reload >/dev/null 2>&1 || true
    fi
  fi
  exit "$rc"
}
trap finish EXIT

STEP="الاسم"
MYIP="$(curl -s -m 10 https://checkip.amazonaws.com | tr -d '[:space:]')"
for h in "$DOMAIN" "www.$DOMAIN"; do
  got="$(getent ahostsv4 "$h" | awk 'NR==1{print $1}' || true)"
  if [ "$got" != "$MYIP" ]; then
    echo "✘ $h يشير إلى «${got:-لا شيء}» لا إلى هذا الخادم ($MYIP)"
    echo "  في Cloudflare ← DNS: سجلُّ A للاسم @ إلى $MYIP، وCNAME لـwww إلى $DOMAIN — والسحابةُ رماديّة (DNS only). وقد يتأخّر الانتشارُ دقائق"
    exit 2
  fi
done
echo "• $DOMAIN وwww.$DOMAIN يشيران إلى هذا الخادم ($MYIP)"

STEP="إعداد nginx"
mkdir -p "$WEB/.well-known/acme-challenge"
$SUDO mkdir -p "$SSL"
(cd "$ROOT" && docker compose up -d --no-deps nginx) 2>&1 | tail -2
for _ in $(seq 1 15); do docker exec sp_nginx nginx -t >/dev/null 2>&1 && break; sleep 2; done
# ‏D877 (قِيس على الخادم 2026-12-02): الخادمُ لا يصل نفسَه بعنوانه العامّ (‏http://mahfazati.org من داخله لا يردّ) — فتُفحص كلُّ
# الطرق من داخله على 127.0.0.1 بالاسم نفسِه (‏Host · --resolve)، والوصولُ من الخارج يثبته Let's Encrypt نفسُه في تجربة خادم الاختبار
LOCAL80=(--resolve "$DOMAIN:80:127.0.0.1" --resolve "www.$DOMAIN:80:127.0.0.1")
LOCAL443=(--resolve "$DOMAIN:443:127.0.0.1" --resolve "www.$DOMAIN:443:127.0.0.1")
PING="sp-$(date +%s)"
echo "$PING" > "$WEB/.well-known/acme-challenge/$PING"
got=""
for _ in $(seq 1 10); do
  got="$(curl -s -m 5 "${LOCAL80[@]}" "http://$DOMAIN/.well-known/acme-challenge/$PING" || true)"
  [ "$got" = "$PING" ] && break
  sleep 2
done
if [ "$got" != "$PING" ]; then
  echo "✘ مسارُ التحدّي لا يُخدَم من nginx — الربطُ والملفّ:"
  docker inspect -f '{{range .Mounts}}  {{.Destination}}{{println}}{{end}}' sp_nginx 2>/dev/null | grep -E "certbot|ssl|sp-app" || true
  docker exec sp_nginx ls -la /var/www/certbot/.well-known/acme-challenge/ 2>&1 | head -5 || true
  rm -f "$WEB/.well-known/acme-challenge/$PING"
  exit 1
fi
rm -f "$WEB/.well-known/acme-challenge/$PING"
echo "• مسارُ التحدّي يُخدَم من nginx — والوصولُ من الخارج تثبته تجربةُ Let's Encrypt"

STEP="الشهادة"
if ! command -v certbot >/dev/null; then
  $SUDO env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a apt-get install -y -q certbot >/dev/null
fi
echo "• $(certbot --version 2>&1 | head -1)"
REQ=(certonly --webroot -w "$WEB" -d "$DOMAIN" -d "www.$DOMAIN" "${CB[@]}" --agree-tos --register-unsafely-without-email --keep-until-expiring)
$SUDO certbot "${REQ[@]}" --dry-run >/dev/null                      # خادمُ الاختبار أوّلاً — خطأٌ هنا لا يُحتسب على الحدود
echo "• التجربةُ على خادم الاختبار نجحت"
$SUDO certbot "${REQ[@]}" 2>&1 | grep -E "Successfully|Certificate not yet due|Congratulations" | head -2 || true
$SUDO test -s "$SSL/live/$DOMAIN/fullchain.pem" || { echo "✘ لا شهادةَ بعد الطلب"; exit 1; }
echo "• الشهادة: $($SUDO openssl x509 -enddate -noout -in "$SSL/live/$DOMAIN/fullchain.pem" | cut -d= -f2)"

STEP="إثبات التجديد"
# ‏D967: ‏HSTS سنة — فشهادةٌ لا تتجدّد تُغلق الموقعَ على زوّاره سنةً بلا تجاوز. فلا يُوضع موقعُ https إلا بعد أن يجتاز التجديدُ نفسُه
# تجربةَ خادم الاختبار بالإعداد المحفوظ (مسارُ التحدّي والمجلّدات) — وإلا بقي ما كان
$SUDO certbot renew --dry-run --cert-name "$DOMAIN" "${CB[@]}" >/dev/null
echo "• تجربةُ التجديد نجحت — الشهادةُ تتجدّد وحدها قبل انقضائها"

STEP="تفعيل https"
sed "s/@DOMAIN@/$DOMAIN/g" "$ROOT/docker/nginx-https.conf.template" | $SUDO tee "$SSL/https.conf" >/dev/null
ENABLED=1
docker exec sp_nginx nginx -t 2>&1 | tail -1
docker exec sp_nginx nginx -s reload
sleep 3

STEP="التحقّق"
h="$(curl -s -o /dev/null -m 20 -w '%{http_code}' "${LOCAL443[@]}" "https://$DOMAIN/api/v1/health" || true)"
[ "$h" = 200 ] || { echo "✘ https://$DOMAIN لم يردّ ($h)"; exit 1; }
ENABLED=0                                                           # ثبت — لا رجوع
echo "• https://$DOMAIN → $h"
echo "• HSTS: $(curl -s -I -m 20 "${LOCAL443[@]}" "https://$DOMAIN/" | tr -d '\r' | grep -i '^strict-transport-security' | cut -d' ' -f2- || true)"
echo "• http://$DOMAIN → $(curl -s -o /dev/null -m 20 -w '%{http_code} %{redirect_url}' "${LOCAL80[@]}" "http://$DOMAIN/" || true)"
echo "• https://www.$DOMAIN → $(curl -s -o /dev/null -m 20 -w '%{http_code} %{redirect_url}' "${LOCAL443[@]}" "https://www.$DOMAIN/" || true)"
echo "• العنوانُ بالأرقام (احتياط) → $(curl -s -o /dev/null -m 20 -w '%{http_code}' http://localhost/api/v1/health || true)"

STEP="التجديد التلقائيّ"
# مرّتين يومياً في دقيقةٍ غير مستديرة (‏certbot لا يجدّد إلا والباقي دون ثلاثين يوماً) — سطرٌ واحدٌ بعلامته لا يتكرّر
LINE="17 3,15 * * * bash $ROOT/scripts/ops/https_renew.sh >> $HOME/.sp-certbot.log 2>&1 # sp-certbot-renew"
KEEP="$(crontab -l 2>/dev/null | grep -v '# sp-certbot-renew' || true)"
{ printf '%s\n' "$KEEP" | sed '/^$/d'; echo "$LINE"; } | crontab -
echo "• التجديدُ التلقائيّ: $(crontab -l | grep -c 'sp-certbot-renew') سطرٌ في جدول الخادم"
echo ""
echo "✔ https://$DOMAIN يعمل بشهادةٍ موثوقةٍ تتجدّد وحدها"
