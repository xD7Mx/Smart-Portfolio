#!/usr/bin/env bash
# ══ ‏D1064: تشغيلُ البوّابة — الشاشةُ الوهميّة، ثمّ الوسيط، ثمّ IBC يدخل ويُبقيها حيّة ══
# بياناتُ الدخول من ملفٍّ مربوطٍ للقراءة (‎/run/ibkr/creds‎ ← ‎.ibkr/creds‎ على الخادم، 600) لا من متغيّرات البيئة:
# فلا تظهر في ‎docker inspect‎ ولا يرثها الوسيط. وتُقرأ سطراً سطراً بلا ‎source‎ — قيمةٌ لا تُنفَّذ.
set -u
MODE="${IBKR_MODE:-paper}"
if [ "$MODE" != paper ]; then
  echo "✘ هذه الحاوية للحساب التجريبيّ وحده — IBKR_MODE=$MODE مرفوض"; exit 64
fi
RO="${IBKR_READONLY:-yes}"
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
[ -n "$USER_ID" ] && echo "• بياناتُ الدخول موجودة (الاسمُ والكلمة لا يُطبعان)" || echo "• لا بياناتِ دخول — تقف البوّابةُ عند نافذة الدخول (فحصُ بناءٍ فقط)"

GW_VER="$(ls /root/Jts/ibgateway | grep -E '^[0-9]+$' | head -1)"
GW_DIR="/root/Jts/ibgateway/$GW_VER"
XMX="${IBGW_XMX:-512m}"
case "$XMX" in ""|*[!0-9mg]*) XMX=512m ;; esac
sed -i "s/^-Xmx.*/-Xmx${XMX}/" "$GW_DIR/ibgateway.vmoptions"
echo "• البوّابة ${GW_VER} · ذاكرةُ جافا ${XMX} · وضعُ API: $([ "$RO" = yes ] && echo 'قراءةٌ فقط' || echo 'قراءةٌ وأوامر')"

# ‏D1070: والأوامرُ مفعّلة (‏IBKR_READONLY=no) — لا اشتراكَ بيانات في الحساب التجريبيّ، فنافذةُ «تداولٌ بلا بيانات» وتحذيراتُ الاحتياط
# تُقبل آلياً وإلا علِق الأمرُ عندها بلا أحدٍ يضغط؛ والسقوفُ في الوسيط (‏bridge.py) لا في هذه النوافذ
BLIND=$([ "$RO" = no ] && echo yes || echo no)
mkdir -p /root/ibc/logs
( umask 077
  cat > /root/ibc/config.ini <<INI
IbLoginId=${USER_ID}
IbPassword=${PASS}
TradingMode=paper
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
AutoRestartTime=11:45 PM
ColdRestartTime=07:05
CommandServerPort=0
StoreSettingsOnServer=no
MinimizeMainWindow=no
DismissPasswordExpiryWarning=yes
ReloginAfterSecondFactorAuthenticationTimeout=no
SuppressInfoMessages=yes
INI
)
unset USER_ID PASS

rm -f /tmp/.X1-lock
Xvfb :1 -screen 0 1024x768x16 -nolisten tcp >/dev/null 2>&1 &
export DISPLAY=:1

( while :; do python3 /opt/bridge/bridge.py; echo "• أُعيد تشغيلُ الوسيط"; sleep 5; done ) &

exec /opt/ibc/scripts/ibcstart.sh "$GW_VER" --gateway --mode=paper \
  --tws-path=/root/Jts --tws-settings-path=/root/Jts \
  --ibc-path=/opt/ibc --ibc-ini=/root/ibc/config.ini
