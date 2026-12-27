"""تنزيلُ ملفّات ‏FINRA اليوميّة للتداول خارج المنصّات (‏Reg SHO، مجّانيّةٌ منذ 2018-08) والاحتفاظُ بأسهمنا وحدَها.

الملفُّ: https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt — ‏ShortVolume وTotalVolume لكلّ رمز.
    python3 finra_get.py <مجلّد الرموز json> <مجلّد شموع الساعة> <المخرج csv.gz>
"""
import concurrent.futures as cf
import glob
import gzip
import json
import os
import subprocess
import sys
import time

A, B, OUT = sys.argv[1:4]
want = {os.path.basename(f)[:-5] for d in (A, B) for f in glob.glob(os.path.join(d, "*.json"))}
cal = json.load(open(os.path.join(A, "SPY.json")))["chart"]["result"][0]["timestamp"]
days = sorted({time.strftime("%Y%m%d", time.gmtime(t)) for t in cal if t >= 1533081600})
done = set()
if os.path.exists(OUT):
    with gzip.open(OUT, "rt") as f:
        done = {x[:8] for x in f}
stop, bad = [], []


def one(d):
    """ملفُّ يومٍ بأداة ‏curl كما هي؛ وأوّلُ رفضٍ (‏403 متتابعٌ أو 429 أو 503) يوقف التنزيل."""
    if stop:
        return d, None
    r = subprocess.run(["curl", "-sS", "-m", "30", "-w", "\n%{http_code}", f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d}.txt"], capture_output=True)
    t, code = r.stdout.decode("ascii", "replace").rsplit("\n", 1)
    if code != "200":
        bad.append(code)
        if code in ("429", "503") or len(bad) > 8:
            stop.append(code)
        return d, []
    time.sleep(.2)
    k = []
    for x in t.splitlines()[1:]:
        p = x.split("|")
        if len(p) >= 5 and p[1] in want:
            k.append(f"{p[0]},{p[1]},{float(p[2]):.0f},{float(p[4]):.0f}\n")
    return d, k


t0, miss = time.time(), []
with gzip.open(OUT, "at") as f, cf.ThreadPoolExecutor(3) as ex:
    for i, (d, k) in enumerate(ex.map(one, [d for d in days if d not in done])):
        if k:
            f.writelines(k)
        else:
            miss.append(d)
        if i % 300 == 0:
            print(d, i, f"{time.time() - t0:.0f}s", flush=True)
print("أيّامٌ", len(days), "بلا ملفّ", len(miss), miss[:12], "توقّف" if stop else "")
