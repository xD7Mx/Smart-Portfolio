#!/usr/bin/env python3
"""كاشفُ راصد العقود (‏D1222) — قراءةٌ فقط، لا يطلب من مصدرٍ ولا يكتب.

    docker exec sp_backend python /app/scripts/audit/radar_d1222_probe.py

  ١ أوقاتُ قراءات اليوم وحصّةُ الشركات فوق افتتاحها، ومتى حُسمت الجهة
  ٢ ما تعرضه اللوحة: العددُ والسيولةُ وما يسعه الرصيد وما ربح بالوقف المتحرّك لكلّ جهة
  ٣ نتيجةُ الوقف المتحرّك لكلّ يومٍ تُوبع: من خرج رابحاً ومن بقي، وبحسب حصّة الشركات وحركةِ السهم نفسِه لحظةَ التنبيه (‏D1228 · H298)
  ٤ حصّةُ المصدر، وذاكرةُ الخادم وعمليّته
"""
import os
import sys
import tempfile
from collections import defaultdict

sys.path.insert(0, "/app")
os.environ.setdefault("LASTGOOD_PATH", os.path.join(tempfile.mkdtemp(), "lastgood.json"))
from app.services import usage_tracker as UT  # noqa: E402
from app.services import uoa as U  # noqa: E402

d = U.load()
x = d.get("side") or {}
print("آخرُ قراءةٍ وصلت:", d.get("at"), "· اليوم", x.get("date"))
print("١ القراءات:", " · ".join(f"{hm} {100 * up / n:.0f}٪" for hm, up, n in x.get("rows") or []) or "لا شيء")
side_ = v0 if (v0 := U.today()["side"]) else {}
print("   كما تقولها اللوحة:", side_.get("to") or "متعادلة", "· تتأكّد عند", side_.get("need"), "٪")
print("   الجهةُ المحسومة:", x.get("hit") or "لم تُحسم", "· سيولةُ العقود:", x.get("lean"))
v = U.today()
for k, nm in (("call", "شراء"), ("put", "بيع")):
    s = v[k]
    print(f"٢ {nm}: {s['n']} تنبيهاً · {s['prem']:,.0f}$ · بلغ الضعف {s['x2']} · خرج رابحاً {s['won'][0]} من {s['won'][1]}")
by = defaultdict(list)
for a in d.get("alerts") or []:
    if a.get("tr") is None or a.get("src", "live") != "live":
        continue
    t = U.trailed(a)
    last = (a["tr"].get("now") or 0) / a["entry"] - 1 if a.get("entry") and a["tr"].get("now") is not None else None
    r = t["pct"] / 100 if t and t["state"] == "out" else last
    if r is not None:
        by[a["date"]].append((a["type"], a["symbol"], a.get("dte"), a.get("up"), r, t["state"] if t else "", a["entry"], a.get("mv")))
for day, L in sorted(by.items())[-6:]:
    print(f"٣ {day}: تُوبع {len(L)}")
    for side, nm in (("call", "شراء"), ("put", "بيع")):
        for lab, f in (("كلّها", lambda z: True), ("ثمنُها حتى 212$", lambda z: 20 <= 100 * z[6] <= 212), ("ومعها 60٪ من الشركات", lambda z, s=side: 20 <= 100 * z[6] <= 212 and z[3] is not None and (z[3] >= 60 if s == "call" else z[3] <= 40)),
                       ("وسهمُها معها ساعةَ التنبيه", lambda z, s=side: 20 <= 100 * z[6] <= 212 and z[7] is not None and (z[7] > 0 if s == "call" else z[7] < 0)), ("وسهمُها ضدّها", lambda z, s=side: 20 <= 100 * z[6] <= 212 and z[7] is not None and (z[7] < 0 if s == "call" else z[7] > 0))):
            w = [z for z in L if z[0] == side and f(z)]
            if w:
                rs = [z[4] for z in w]
                print(f"   {nm} · {lab}: {len(w)} · رابحة {100 * sum(q > 0 for q in rs) / len(rs):.0f}٪ · متوسّط {100 * sum(rs) / len(rs):+.0f}٪ · خرج بوقفٍ رابح {sum(z[5] == 'out' for z in w)}")
print("٤ حصّةُ المصدر:", {k: f"{UT.used(k)} من {UT.limit_for(k)}" for k in ("yahoo", "yahoo_live")}, "· الأكثر:", list(UT.sites("yahoo").items())[:4])
kb = {ln.split(":")[0]: int(ln.split()[1]) // 1024 for ln in open("/proc/meminfo") if ln.split(":")[0] in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree")}
print("   الذاكرةُ المتاحة", kb.get("MemAvailable"), "من", kb.get("MemTotal"), "م.ب · المبادلةُ المشغولة", (kb.get("SwapTotal") or 0) - (kb.get("SwapFree") or 0))
for p in os.listdir("/proc"):
    try:
        if p.isdigit() and b"main:app" in open(f"/proc/{p}/cmdline", "rb").read():
            st = {ln.split(":")[0]: ln.split()[1] for ln in open(f"/proc/{p}/status") if ln.startswith(("VmRSS", "VmSwap"))}
            print("   عمليّةُ الخلفيّة: مقيم", int(st["VmRSS"]) // 1024, "· مبادَل", int(st["VmSwap"]) // 1024, "م.ب")
    except OSError:
        pass
p = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "cache_store.json")
if os.path.exists(p):
    print("   ملفُّ المخزن المؤقّت", os.path.getsize(p) // 1024, "ك.ب")
