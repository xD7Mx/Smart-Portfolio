# shellcheck shell=bash
# ══ ‏D1109: الحارات ══ (يستدعيه run.sh وحدَه، ومع SP_LANES=2 أو أكثر وحدها — وبلاها تبقى اللجنةُ بالتسلسل كما كانت)
# قِيس 2026-12-23 (الجولة 294): 68 دقيقة؛ 95 فحصَ متصفّحٍ أخذت منها 3137 ثانيةً وكلٌّ ينتظر أكثرَ ممّا يعمل، وفحوصُ بايثون 1003. فتجري فحوصُ المتصفّح
# في حارتين وفحوصُ بايثون في ثالثةٍ بترتيبها، ويُطبع مخرَجُ كلّ فحصٍ وحالتُه في موضعه من run.sh كما لو جرى فيه:
#   - الفحوصُ نفسُها، وكلٌّ يجري مرّةً واحدة: السقوطُ سقوطٌ — لا يُعاد ولا يُخفى، وفحصٌ انقطعت حارتُه ‏FAIL لا سكوت.
#   - لا يلتقي فحصان على منفذ (قفلٌ لكلّ منفذٍ مكتوبٍ في الملفّ)، ولكلّ حارةٍ كاشُ اعتماديّاتها (‏SP_VITE_CACHE) فلا يُفسد خادمٌ على خادم (‏D889).
#   - وما يقيس زمناً ضيّقاً أو يعدّ العمليّات (‏_SOLO) يجري قبلها وحدَه بلا جار، والبناءُ (‏_build_front) قبل الجميع.
_SOLO=" options_d747.mjs ui_d683.mjs vite_stop_d890.mjs "
_LN="$SP_LANES"; unset SP_LANES                 # لا يرثها فحصٌ يشغّل مقطعاً من run.sh
_LD="$(mktemp -d -t sp-lanes-XXXXXX)"
_LNV="frontend/node_modules/.vite"
eval "$(declare -f _node | sed '1s/^_node /_node_now /')"
eval "$(declare -f _build_front | sed '1s/^_build_front /_build_now /')"

_key() { printf '%s' "$*" | sha1sum | cut -c1-16; }

_one() {   # $1 python3|_node · $2 الملفّ — يجري هنا، ومخرَجُه وحالتُه في ملفَّين
  local k p fd rc
  k="$(_key "$1 $2")"
  (
    for p in $(grep -ohE "(PORT *(=|[|][|]) *|--port[\"', ]+)[0-9]{4,5}" "$2" | grep -oE "[0-9]{4,5}$" | sort -un); do
      exec {fd}> "$_LD/port-$p"
      flock "$fd"
    done
    date +%s > "$_LD/$k.t0"
    if [ "$1" = python3 ]; then command python3 "$2"; else _node_now "$2"; fi
    rc=$?
    [ -z "$_FOREIGN" ] || printf '%s\n' "$_FOREIGN" > "$_LD/foreign"
    exit "$rc"
  ) > "$_LD/$k.out" 2>&1
  rc=$?
  date +%s > "$_LD/$k.t1"
  echo "$rc" > "$_LD/$k.tmp" && mv "$_LD/$k.tmp" "$_LD/$k.rc"
}

_lane() {   # $1 القائمة: يأخذ التاليَ منها حتى تفرغ
  local n line
  while :; do
    n="$( { flock 9; n=$(($(cat "$1.n" 2>/dev/null || echo 0) + 1)); echo "$n" > "$1.n"; echo "$n"; } 9> "$1.lock")"
    line="$(sed -n "${n}p" "$1")"
    [ -n "$line" ] || return 0
    _one ${line}
  done
}

_play() {   # يطبع ما جرى في الحارة في موضعه ويعيد حالتَه — وما ليس فيها يجري الآن (‏_HIT=0)
  local k rc
  k="$(_key "$*")"
  _HIT=0
  [ -e "$_LD/$k.job" ] || return 0
  _HIT=1
  until [ -e "$_LD/$k.rc" ]; do
    if ! kill -0 "$_POOL" 2>/dev/null && [ ! -e "$_LD/$k.rc" ]; then
      cat "$_LD/$k.out" 2>/dev/null
      echo "FAIL ‏D1109 انقطعت حارةُ الفحص قبل أن ينتهي: $*"
      rm -f "$_LD/$k.job"
      return 1
    fi
    sleep 0.2
  done
  cat "$_LD/$k.out"
  rc="$(cat "$_LD/$k.rc")"
  mv "$_LD/$k.job" "$_LD/$k.done"
  return "$rc"
}
python3() { _play python3 "$@"; local r=$?; [ "$_HIT" = 1 ] && return "$r"; command python3 "$@"; }
_node() { _play _node "$@"; local r=$?; [ "$_HIT" = 1 ] && return "$r"; _node_now "$@"; }
_build_front() { cat "$_LD/build.out"; return "$(cat "$_LD/build.rc")"; }

_lanes_end() {   # آخرَ اللجنة: ما جرى ولم يُطبع عطبٌ في الحارات نفسِها، وما رأته من خادمٍ غريبٍ يُقال (‏D889)
  local left
  left="$(ls "$_LD" | grep -c '\.job$')"
  [ -s "$_LD/foreign" ] && _FOREIGN="$(head -1 "$_LD/foreign")"
  if [ "$left" != 0 ]; then
    echo "FAIL ‏D1109 $left فحصاً في الحارات لم يُطبع في موضعه من run.sh"
    return 1
  fi
  echo "PASS ‏D1109 كلُّ فحصٍ جرى في حارةٍ طُبع في موضعه مرّةً واحدة ($(ls "$_LD" | grep -c '\.done$') في ${_LN} حارات متصفّحٍ وحارةِ بايثون)"
}
_lanes_kill() {   # خروجٌ قبل الأوان لا يترك حارةً تعمل (مجموعتُها كلُّها)، ولا يبقى ما نُسخ لها
  local i
  [ -n "${_POOL:-}" ] && kill -0 "$_POOL" 2>/dev/null && kill -TERM -- "-$_POOL" 2>/dev/null
  if [ -n "${SP_LANES_TIMES:-}" ]; then _lanes_times > "$SP_LANES_TIMES"; fi
  for i in $(seq 1 "$_LN"); do rm -rf "$_LNV-lane$i"; done
  rm -rf "$_LD"
}
_lanes_times() {   # مدّةُ كلّ فحصٍ بالثواني، الأطولُ أوّلاً — لمن يريد توزيعها
  local k f
  while read -r k f; do
    k="$(_key "$k $f")"
    [ -s "$_LD/$k.t1" ] && [ -s "$_LD/$k.t0" ] && echo "$(($(cat "$_LD/$k.t1") - $(cat "$_LD/$k.t0"))) ${f##*/}"
  done < "$_LD/all" | sort -rn
}
trap _lanes_kill EXIT

_build_now > "$_LD/build.out" 2>&1; echo "$?" > "$_LD/build.rc"
grep -oE '^(python3|_node) scripts/audit/[A-Za-z0-9_]+\.(py|mjs) \|\| _note' scripts/audit/run.sh | sed 's/ || _note$//' | awk '!s[$0]++' > "$_LD/all"
: > "$_LD/solo"; : > "$_LD/py"; : > "$_LD/web"
while read -r _k _f; do
  : > "$_LD/$(_key "$_k $_f").job"
  case "$_SOLO" in *" ${_f##*/} "*) echo "$_k $_f" >> "$_LD/solo"; continue ;; esac
  if [ "$_k" = python3 ]; then echo "$_k $_f" >> "$_LD/py"; else echo "$_k $_f" >> "$_LD/web"; fi
done < "$_LD/all"
set -m                                          # الحاراتُ مجموعةُ عمليّاتٍ واحدة — فتُوقَف معاً
(
  while read -r _k _f; do _one "$_k" "$_f"; done < "$_LD/solo"
  for _i in $(seq 1 "$_LN"); do
    (
      rm -rf "$_LNV-lane$_i"
      [ -d "$_LNV" ] && cp -r "$_LNV" "$_LNV-lane$_i"
      export SP_VITE_CACHE="$PWD/$_LNV-lane$_i"
      _lane "$_LD/web"
    ) &
  done
  ( _lane "$_LD/py" ) &
  wait
) < /dev/null > "$_LD/pool.log" 2>&1 &
_POOL=$!
set +m
echo "• ‏D1109: $(wc -l < "$_LD/web") فحصَ متصفّحٍ في ${_LN} حارات، و$(wc -l < "$_LD/py") فحصَ بايثون في حارة، بعد $(wc -l < "$_LD/solo") تجري وحدَها — والمخرَجُ في موضعه"
