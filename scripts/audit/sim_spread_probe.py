#!/usr/bin/env python3
"""كاشفُ فارق السعر (‏D1235) — قراءةٌ فقط: كم الفارقُ بين الطلب والعرض فعلاً في سجلّ الجلسات، ليُقاس عليه ما يفترضه محاكي الوسيط ‏(sim.half).

    docker exec sp_backend python /app/scripts/audit/sim_spread_probe.py
"""
import os
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, "/app")
from app.services import opt_tape as OT  # noqa: E402

BINS = (.3, .6, 1., 1.5, 2.6)
W, W2, ds = defaultdict(list), defaultdict(list), OT.days()
for d in ds:
    for r in OT.read(d):
        if r.get("s") == OT.SIDE or not r.get("k"):
            continue
        left = (date.fromisoformat(r["e"][:10]) - date.fromisoformat(d)).days
        kind = r["s"] if r["s"] in ("SPY", "QQQ", "IWM") else "شركة"
        for k in r["k"]:
            for bid, ask, vol in ((k[1], k[2], k[3]), (k[4], k[5], k[6])):
                if bid and ask and ask > bid > 0 and (vol or 0) >= 500 and BINS[0] <= ask < BINS[-1] and left <= 11:
                    i = next(i for i in range(4) if ask < BINS[i + 1])
                    W[kind, i].append((ask - bid) / 2)
                    W2[r["s"]].append((ask - bid) / 2 / ask)
q = lambda x, p: sorted(x)[min(len(x) - 1, int(p * len(x)))]                             # noqa: E731
print("أيّامُ السجلّ:", len(ds), ds[-3:])
for (kind, i), v in sorted(W.items()):
    print(f"{kind} {BINS[i]:.1f}–{BINS[i + 1]:.1f}$: {len(v)} قراءة · نصفُ الفارق وسيطُه {q(v, .5):.3f}$ · ثلاثةُ أرباعها دون {q(v, .75):.3f}$")
print("الشركات، نصفُ الفارق من الثمن:", " · ".join(f"{s} {100 * q(v, .5):.1f}٪ ({len(v)})" for s, v in sorted(W2.items(), key=lambda x: q(x[1], .5)) if len(v) >= 10))
print("النتيجة: سليم ✔" if W else "النتيجة: لا قراءةَ في السجلّ")
