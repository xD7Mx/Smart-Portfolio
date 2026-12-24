#!/usr/bin/env bash
# ══ ‏D1064: تشغيلُ البوّابة — الشاشةُ الوهميّة، ثمّ الوسيط، ثمّ IBC يدخل ويُبقيها حيّة ══
# بياناتُ الدخول من ملفٍّ مربوطٍ للقراءة (‎/run/ibkr/creds‎ ← ‎.ibkr/creds‎ على الخادم، 600) لا من متغيّرات البيئة:
# فلا تظهر في ‎docker inspect‎ ولا يرثها الوسيط. وتُقرأ سطراً سطراً بلا ‎source‎ — قيمةٌ لا تُنفَّذ.
set -u
# ‏D1101: الوضعُ تجريبيٌّ أو أساسيٌّ بالحاوية نفسِها — والأساسيُّ قراءةٌ فقط ما لم يُكتب ‏IBKR_LIVE_ORDERS=yes وبصمةُ الحساب معاً (بقرار المالك)
MODE="${IBKR_MODE:-paper}"
case "$MODE" in
  paper) RO="${IBKR_READONLY:-yes}" ;;
  # ‏D1151: ‏ask — سؤالُ «ماذا لو» لا تجيبه بوّابةُ قراءة، فتُفتح له البوّابةُ دقائقَ والوسيطُ مغلق: لا يقبل أمراً إلا بـyes (‏bridge.py ‏orders_on)
  live)  RO=yes; case "${IBKR_LIVE_ORDERS:-no}" in yes) [ -n "${IBKR_ACCT:-}" ] && RO=no ;; ask) RO=no ;; esac ;;
  *) echo "✘ وضعٌ غيرُ معروف — IBKR_MODE=$MODE مرفوض"; exit 64 ;;
esac
case "$RO" in yes|no) ;; *) RO=yes ;; esac

USER_ID=""; PASS=""
if [ -r /run/ibkr/creds ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      IBKR_USER=*) USER_ID="${line#IBKR_USER=}" ;;
      IBKR_PASS=*) PASS="${line#IBKR_PASS=}" ;;
    esac
  done < /run/ibkr/creds
fi
# ‏D1113: ملفُّ IBC بصيغة خصائص جافا — الشرطةُ المائلةُ فيها محرفُ هروب (وفي آخر الكلمة تبتلع السطرَ الذي بعدها)، والحرفُ غيرُ اللاتينيّ يُكتب برقمه.
# وفراغُ الطرفين من لوحة الجوال لا من الكلمة. وتمرّ بالمدخل القياسيّ لا بسطر أمر
prop() { python3 -c 'import re, sys
s = sys.stdin.buffer.read().decode("utf-8", "replace").strip().replace("\\", "\\\\")
print(re.sub(r"[^\x00-\x7f]", lambda m: "".join("\\u%04x" % int.from_bytes(m[0].encode("utf-16-be")[i:i + 2], "big") for i in range(0, len(m[0].encode("utf-16-be")), 2)), s))'; }
USER_ID="$(printf '%s' "$USER_ID" | prop)"
PASS="$(printf '%s' "$PASS" | prop)"
[ -n "$USER_ID" ] && echo "• بياناتُ الدخول موجودة (الاسمُ والكلمة لا يُطبعان)" || echo "• لا بياناتِ دخول — تقف البوّابةُ عند نافذة الدخول (فحصُ بناءٍ فقط)"

GW_VER="$(ls /root/Jts/ibgateway | grep -E '^[0-9]+$' | head -1)"
GW_DIR="/root/Jts/ibgateway/$GW_VER"
XMX="${IBGW_XMX:-512m}"
case "$XMX" in ""|*[!0-9mg]*) XMX=512m ;; esac
sed -i "s/^-Xmx.*/-Xmx${XMX}/" "$GW_DIR/ibgateway.vmoptions"
echo "• البوّابة ${GW_VER} · الحساب $([ "$MODE" = live ] && echo 'الأساسيّ' || echo 'التجريبيّ') · ذاكرةُ جافا ${XMX} · وضعُ API: $([ "$RO" = yes ] && echo 'قراءةٌ فقط' || echo 'قراءةٌ وأوامر')"

# ‏D1070: والأوامرُ مفعّلة (‏IBKR_READONLY=no) — لا اشتراكَ بيانات في الحساب التجريبيّ، فنافذةُ «تداولٌ بلا بيانات» وتحذيراتُ الاحتياط
# تُقبل آلياً وإلا علِق الأمرُ عندها بلا أحدٍ يضغط؛ والسقوفُ في الوسيط (‏bridge.py) لا في هذه النوافذ
BLIND=$([ "$RO" = no ] && echo yes || echo no)
# ‏D1108: والإعادةُ الليليّة 9:30 م بتوقيت نيويورك — بعد الإغلاق بساعاتٍ وقبل إعادة خوادم IBKR (23:45–01:45): كانت 11:45 م فتعود
# البوّابةُ إلى خادمٍ يُعاد هو نفسُه، فلا تجيب حتى يعيدها الحارسُ بدخولٍ جديد — وهو في الأساسيّ طلبُ موافقةٍ على جوال المالك
# ‏D1113: ولو كان للحساب أكثرُ من طريقة موافقة عرضت البوّابةُ قائمةً وانتظرت من يختار — فتُختار طريقةُ تطبيق IBKR على الجوال
mkdir -p /root/ibc/logs
( umask 077
  cat > /root/ibc/config.ini <<INI
IbLoginId=${USER_ID}
IbPassword=${PASS}
TradingMode=${MODE}
FIX=no
AcceptNonBrokerageAccountWarning=yes
LoginDialogDisplayTimeout=60
ExistingSessionDetectedAction=primary
ReadOnlyLogin=no
ReadOnlyApi=${RO}
OverrideTwsApiPort=4002
AcceptIncomingConnectionAction=reject
AllowBlindTrading=${BLIND}
BypassOrderPrecautions=${BLIND}
AutoRestartTime=09:30 PM
ColdRestartTime=07:05
CommandServerPort=0
StoreSettingsOnServer=no
MinimizeMainWindow=no
DismissPasswordExpiryWarning=yes
ReloginAfterSecondFactorAuthenticationTimeout=no
SecondFactorDevice=$([ "$MODE" = live ] && echo 'IB Key')
SuppressInfoMessages=yes
INI
)
unset USER_ID PASS

rm -f /tmp/.X1-lock
Xvfb :1 -screen 0 1024x768x16 -nolisten tcp >/dev/null 2>&1 &
export DISPLAY=:1

( while :; do python3 /opt/bridge/bridge.py; echo "• أُعيد تشغيلُ الوسيط"; sleep 5; done ) &

# ‏D1122: وما دام المالكُ فكّ الربطَ ليدخل حسابَه بنفسه فلا دخولَ من هنا، في الوضعين
python3 /opt/bridge/bridge.py hold-gate
# ‏D1101: كلُّ دخولٍ إلى الأساسيّ طلبُ موافقةٍ على جوال المالك — فخروجٌ يتكرّر لا يكرّر الطلب ليلاً (‏bridge.login_gate)
if [ "$MODE" = live ]; then python3 /opt/bridge/bridge.py login-gate; fi

exec /opt/ibc/scripts/ibcstart.sh "$GW_VER" --gateway --mode="$MODE" \
  --tws-path=/root/Jts --tws-settings-path=/root/Jts \
  --ibc-path=/opt/ibc --ibc-ini=/root/ibc/config.ini
