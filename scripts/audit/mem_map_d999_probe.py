#!/usr/bin/env python3
"""كاشفُ ذاكرة الخلفيّة (D999) — قارئٌ فقط: لا يكتب ولا يحذف ولا يمسّ العمليّة.

    docker exec sp_backend python /app/scripts/audit/mem_map_d999_probe.py

  ١ عمليّةُ uvicorn: المقيمُ والمبادَلُ والمجهول (‏smaps_rollup) وعددُ الخيوط ومدّةُ تشغيلها
  ٢ مخزنُ الذاكرة المؤقّتة على القرص (‏cache_store.json): حجمُه وعددُ مفاتيحه وأثقلُ أصنافها بالبايتات
  ٣ أكبرُ ملفّات الحالة في ‎/app/storage‎ (حجمٌ واسمٌ لا محتوى)
"""
import json
import os
import time

STORE = os.environ.get("SP_STATE_DIR", "/app/storage")


def kb(path: str, keys: tuple[str, ...]) -> dict:
    out = {}
    try:
        with open(path) as fh:
            for line in fh:
                k = line.split(":")[0]
                if k in keys:
                    out[k] = int(line.split()[1]) // 1024
    except OSError:
        pass
    return out


pid = None
for d in os.listdir("/proc"):
    if d.isdigit():
        try:
            cmd = open(f"/proc/{d}/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if "uvicorn" in cmd and "main:app" in cmd:
            pid = d
            break
if pid:
    st = kb(f"/proc/{pid}/status", ("VmRSS", "VmSwap", "VmHWM", "Threads"))
    try:
        st["Threads"] = int(next(l.split()[1] for l in open(f"/proc/{pid}/status") if l.startswith("Threads")))
    except (OSError, StopIteration):
        pass
    roll = kb(f"/proc/{pid}/smaps_rollup", ("Rss", "Anonymous", "Swap", "Private_Dirty"))
    try:
        ticks = int(open(f"/proc/{pid}/stat").read().split()[21])
        up = float(open("/proc/uptime").read().split()[0]) - ticks / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError):
        up = -1
    print(f"١ uvicorn pid {pid}: مقيم {st.get('VmRSS')} م.ب · مبادَل {st.get('VmSwap')} · ذروةُ المقيم {st.get('VmHWM')}"
          f" · مجهول {roll.get('Anonymous')} · خيوط {st.get('Threads')} · يعمل منذ {up / 3600:.1f} ساعة")
else:
    print("١ لم تُعرف عمليّةُ uvicorn")

p = os.path.join(STORE, "cache_store.json")
try:
    raw = json.load(open(p, encoding="utf-8"))
    now = time.time()
    by: dict[str, list[int]] = {}
    live = 0
    for k, v in (raw.items() if isinstance(raw, dict) else []):
        b = len(json.dumps(v, ensure_ascii=False, default=str))
        pre = ":".join(str(k).split(":")[:2])
        s = by.setdefault(pre, [0, 0])
        s[0] += 1
        s[1] += b
        try:
            live += float(v[0]) > now
        except (TypeError, ValueError, IndexError, KeyError):
            pass
    print(f"٢ cache_store.json: {os.path.getsize(p) // 1024} ك.ب · {len(raw)} مفتاحاً (حيٌّ {live})")
    for pre, (n, b) in sorted(by.items(), key=lambda x: -x[1][1])[:15]:
        print(f"   {b // 1024:7d} ك.ب  {n:6d}  {pre}")
except (OSError, ValueError) as e:
    print(f"٢ cache_store.json غيرُ مقروء: {type(e).__name__}")

files = []
for root, _dirs, names in os.walk(STORE):
    for n in names:
        fp = os.path.join(root, n)
        try:
            files.append((os.path.getsize(fp), os.path.relpath(fp, STORE)))
        except OSError:
            pass
print(f"٣ ملفّاتُ الحالة: {len(files)} ملفّاً · {sum(s for s, _ in files) // (1024 * 1024)} م.ب")
for s, n in sorted(files, reverse=True)[:12]:
    print(f"   {s // 1024:8d} ك.ب  {n}")
