#!/usr/bin/env bash
# ══ تجهيزُ الخادم الجديد على Lightsail (D874) ══
# المالك 2026-12-02: «ب، لأنّي أثق بأمازون أكثر» — خادمٌ بذاكرة 2 ج.ب ومعالجَين بدل 909 م.ب (‏D867: الذاكرةُ نفدت فتعذّرت الشموع).
# يُشغّله المالكُ مرّتين من نافذة «Connect using SSH» في صفحة الخادم، وكلُّ مرّةٍ سطرٌ واحد:
#   bash boot.sh          ← الأساس: ذاكرةٌ احتياطية، ودوكر، والشيفرةُ من GitHub — لا بياناتٌ ولا أسرار
#   bash boot.sh runner   ← ربطُ الخادم بـGitHub باسم sp-lightsail: يُلصق رمزُ التسجيل فلا يظهر على الشاشة ولا يُحفظ في ملفّ
# ويُعاد بلا ضرر: ما اكتمل يُتخطّى. والبياناتُ تصله لاحقاً من الخادم القديم مباشرةً (‏scripts/ops/migrate.sh) لا عبر أحد.
set -euo pipefail
REPO_URL="https://github.com/xD7Mx/Smart-Portfolio"
BRANCH="${SP_BRANCH:-claude/sharp-tesla-dwc2xg}"
ROOT="$HOME/Smart-Portfolio"
LABEL="sp-lightsail"
APT=(sudo env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a apt-get -y -q -o Dpkg::Options::=--force-confold)

base() {
  . /etc/os-release
  echo "• النظام: ${PRETTY_NAME:-?} · الذاكرة $(free -m | awk '/^Mem:/{print $2}') م.ب · القرص $(df -h / | awk 'NR==2{print $2}')"
  [ "${ID:-}" = ubuntu ] || { echo "✘ هذا السكربتُ لأوبونتو"; exit 2; }

  # ١ ذاكرةٌ احتياطيةٌ على القرص (‏swap) 2 ج.ب — صمّامُ أمانٍ وقتَ الذروة، لا بديلٌ عن الذاكرة
  if ! swapon --show=NAME --noheadings | grep -q .; then
    sudo fallocate -l 2G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile >/dev/null
    sudo swapon /swapfile
  fi
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  echo "• الذاكرةُ الاحتياطية: $(swapon --show=SIZE --noheadings | head -1)"

  # ٢ الأدوات: دوكر وأداةُ تشغيل الحاويات معاً، وgit، وrsync للنقل، وgpg للنسخ الاحتياطيّ
  echo "• تثبيتُ الأدوات (دقيقتان تقريباً)…"
  "${APT[@]}" update >/dev/null
  "${APT[@]}" install docker.io docker-compose-v2 git rsync gnupg unzip curl ca-certificates python3 >/dev/null
  # سجلّاتُ الحاويات لا تكبر بلا حدّ: ثلاثةُ ملفّاتٍ بعشرين م.ب لكلّ حاوية
  if [ ! -s /etc/docker/daemon.json ]; then
    echo '{"log-driver":"json-file","log-opts":{"max-size":"20m","max-file":"3"}}' | sudo tee /etc/docker/daemon.json >/dev/null
    sudo systemctl restart docker
  fi
  sudo systemctl enable --now docker >/dev/null 2>&1
  sudo usermod -aG docker "$USER"
  echo "• $(sudo docker --version) · $(sudo docker compose version | head -1)"

  # ٣ الشيفرةُ من GitHub (المستودعُ عامّ — لا يحتاج كلمةَ سرّ)
  if [ -d "$ROOT/.git" ]; then
    git -C "$ROOT" fetch -q origin "$BRANCH"
    git -C "$ROOT" -c advice.detachedHead=false checkout -q -f --detach FETCH_HEAD
  else
    git clone -q --branch "$BRANCH" "$REPO_URL.git" "$ROOT"
  fi
  echo "• الشيفرة: $ROOT عند $(git -C "$ROOT" rev-parse --short HEAD)"
  echo ""
  echo "✔ الأساسُ جاهز. الخطوةُ التالية: bash boot.sh runner"
}

runner() {
  local RD="$HOME/actions-runner" A V RAW TOKEN
  if [ -f "$RD/.runner" ]; then
    echo "• الخادمُ مربوطٌ بـGitHub من قبل:"
    systemctl is-active "actions.runner.*" 2>/dev/null | head -1 || true
    return 0
  fi
  command -v docker >/dev/null || { echo "✘ شغّل الأساسَ أوّلاً: bash boot.sh"; exit 2; }
  case "$(uname -m)" in x86_64) A=x64 ;; aarch64|arm64) A=arm64 ;; *) echo "✘ معماريةٌ غيرُ معروفة: $(uname -m)"; exit 2 ;; esac
  V="$(curl -fsSL -m 30 https://api.github.com/repos/actions/runner/releases/latest \
        | python3 -c 'import json, sys; print(json.load(sys.stdin)["tag_name"].lstrip("v"))')"
  echo "• تنزيلُ مشغّل GitHub ‏$V…"
  mkdir -p "$RD"
  cd "$RD"
  curl -fsSL -m 300 -o runner.tgz "https://github.com/actions/runner/releases/download/v$V/actions-runner-linux-$A-$V.tar.gz"
  tar xzf runner.tgz
  rm -f runner.tgz
  sudo ./bin/installdependencies.sh >/dev/null

  echo ""
  echo "الصق رمزَ التسجيل من صفحة GitHub ثمّ اضغط Enter."
  echo "(لن يظهر شيءٌ وأنت تلصق — وهذا مقصود)"
  IFS= read -rs RAW < /dev/tty || true
  echo ""
  # يُقبل الرمزُ وحده، أو سطرُ ‎./config.sh … --token …‎ كاملاً كما تعرضه الصفحة
  TOKEN="$(printf '%s' "$RAW" | python3 -c '
import re, sys
s = sys.stdin.read()
m = re.search(r"--token\s+([A-Za-z0-9]{20,})", s) or re.search(r"\b([A-Z0-9]{20,})\b", s)
print(m.group(1) if m else "")')"
  RAW=""
  [ -n "$TOKEN" ] || { echo "✘ لم يصل رمز — أعد: bash boot.sh runner"; exit 2; }
  # الرمزُ في بيئة الأمر لا في سطره: لا يظهر في قائمة العمليّات ولا في سجلّ الأوامر
  ACTIONS_RUNNER_INPUT_TOKEN="$TOKEN" ./config.sh --unattended --url "$REPO_URL" --name "$LABEL" --labels "$LABEL" --replace >/dev/null
  TOKEN=""
  sudo ./svc.sh install "$USER" >/dev/null
  sudo ./svc.sh start >/dev/null
  echo "✔ الخادمُ مربوطٌ بـGitHub باسم $LABEL ويعمل في الخلفية — ويعود وحده بعد أيّ إعادة تشغيل"
}

case "${1:-base}" in
  base) base ;;
  runner) runner ;;
  *) echo "استعمال: bash boot.sh   ثمّ   bash boot.sh runner"; exit 2 ;;
esac
