# ══ ‏D1064: بوّابةُ IBKR للحساب التجريبيّ ══
# المالك 2026-12-16: «اعتمد الآلية وابدأ البناء» — صقرُ الأمريكيّ مرآةٌ لحسابه التجريبيّ في IBKR.
# ثلاثةُ أجزاءٍ في حاويةٍ واحدة، ومنفذُ البوّابة (4002) لا يخرج منها:
#   ١. ‏IB Gateway من مثبّت IBKR الرسميّ (القناةُ المستقرّة) — لا صورةٌ جاهزةٌ لطرفٍ ثالث تمرّ بها كلمةُ المرور.
#   ٢. ‏IBC (مفتوحُ المصدر، ‏IbcAlpha/IBC) يدخل بالحساب التجريبيّ ويُبقي البوّابةَ حيّةً ويُعيدها يوميّاً.
#   ٣. وسيطُ صقر (‏bridge.py) — الشيءُ الوحيدُ الذي يصل إليه خادمُ التطبيق، برمزٍ مشترك وعلى الشبكة الداخليّة وحدها.
# والمرحلةُ الأولى قراءةٌ فقط: ‏ReadOnlyApi=yes في IBC، واتّصالُ الوسيط readonly، ولا مسارَ فيه لأمر.
FROM python:3.12-slim-bookworm

ARG IBC_VERSION=3.24.2
ENV DEBIAN_FRONTEND=noninteractive \
    TZ=America/New_York \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# الشاشةُ الوهميّة ومكتباتُ واجهة جافا التي تطلبها البوّابة دون شاشة
RUN apt-get update && apt-get install -y --no-install-recommends \
      xvfb libxtst6 libxrender1 libxi6 libxext6 libfontconfig1 libfreetype6 fontconfig \
      unzip curl ca-certificates tini procps tzdata \
    && rm -rf /var/lib/apt/lists/*

# ‏IB Gateway: المثبّتُ يضعه في ‎/root/ibgateway‎ (قِيس 2026-12-16)، وIBC يبحث عنه في ‎~/Jts/ibgateway/<الإصدار>‎ — فرابطٌ إليه
# بالإصدار المقروء من اسم ملفّ الإقلاع. وتُطبع بصمةُ المثبّت في سجلّ البناء
RUN curl -fsSL -o /tmp/ibgw.sh \
      https://download2.interactivebrokers.com/installers/ibgateway/stable-standalone/ibgateway-stable-standalone-linux-x64.sh \
 && sha256sum /tmp/ibgw.sh \
 && chmod +x /tmp/ibgw.sh && /tmp/ibgw.sh -q -dir /root/ibgateway \
 && rm -f /tmp/ibgw.sh \
 && V="$(ls /root/ibgateway/jars | sed -nE 's/^(jts4launch|twslaunch)-([0-9]+)\.jar$/\2/p' | head -1)" \
 && { [ -n "$V" ] || { ls /root/ibgateway /root/ibgateway/jars; exit 1; }; } \
 && mkdir -p /root/Jts/ibgateway && ln -s /root/ibgateway "/root/Jts/ibgateway/$V" \
 && echo "IB Gateway $V"

# ‏IBC بإصدارٍ مثبّتٍ وبصمةٍ مثبّتة (قِيست على الخادم 2026-12-16) — ملفٌّ غيرُه يوقف البناء
RUN curl -fsSL -o /tmp/ibc.zip \
      "https://github.com/IbcAlpha/IBC/releases/download/${IBC_VERSION}/IBCLinux-${IBC_VERSION}.zip" \
 && echo "cc097ca1dfa75413a5fbe02e4743050af15f3308eb6a97c769b3cff9850c80c5  /tmp/ibc.zip" | sha256sum -c - \
 && mkdir -p /opt/ibc && unzip -q /tmp/ibc.zip -d /opt/ibc && rm -f /tmp/ibc.zip \
 && chmod +x /opt/ibc/*.sh /opt/ibc/scripts/*.sh

COPY requirements.txt /opt/bridge/requirements.txt
RUN pip install --no-cache-dir -r /opt/bridge/requirements.txt

COPY start.sh bridge.py /opt/bridge/
RUN chmod +x /opt/bridge/start.sh

EXPOSE 4010
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s --retries=3 \
  CMD curl -fsS -m 4 http://127.0.0.1:4010/ping >/dev/null || exit 1
ENTRYPOINT ["/usr/bin/tini", "--", "/opt/bridge/start.sh"]
