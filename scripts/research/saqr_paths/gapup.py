"""يومُ الفجوة الصاعدة (المالك 2026-12-17 بعد صورة المنافس «كلُّها دخلناها مع الافتتاح» ومحفظتُنا حمراء: افتتح SPY ‏+1.26٪ وQQQ ‏+1.85٪
وصعدا بعدها، ومسارُ التدفّق اشترى عقدَ بيعٍ لأجل اليوم لأنّ الاتّجاهَ البطيء «هابط»).
على 22 سنة بهيكل ‏flow22 نفسِه (بلاك-شولز بتقلّب مؤشّر الخوف × ‏IVM، فارقٌ 3٪ لكلّ جهةٍ وعمولة، دخولٌ بعد الافتتاح وستُّ ساعاتٍ باقية،
الهدفُ ×4 وإلا الإغلاق):

  أ) مسارُ التدفّق (بيعٌ والسوقُ هابط) مقسوماً بفجوة اليوم — هل يُترك يومُ الفجوة الصاعدة؟ والقاعدةُ بلا تلك الأيّام في النصفين
  ب) عقدُ شراءٍ لأجل اليوم عند الافتتاح يومَ فجوةٍ صاعدة (‏≥ 0.5٪ · ≥ 1٪) — مقابل الشراء نفسِه في كلّ الأيّام، وبحسب الاتّجاه البطيء

    IVM=1.6 python3 scripts/research/saqr_paths/gapup.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars        # noqa: E402
from paths import bs         # noqa: E402
import paths2 as p2          # noqa: E402

COST = 0.03
T0, TEND = 6.0 / 8760, 0.25 / 8760
IVM = float(os.environ.get("IVM", "1.6"))
vix, reg, a200, vsp = p2.market()
vx = {d: v / 100 for d, v in vix.items()}
vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}
rows = []        # (يوم, رمز, نوع, بُعد, اتّجاهُ الأمس, فجوةُ اليوم, عائدُ ×4)
for sym in ("SPY", "QQQ", "IWM"):
    b = bars(sym)
    for j in range(253, len(b)):
        dp, d = b[j - 1]["date"], b[j]["date"]
        iv = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
        if not iv:
            continue
        iv *= IVM
        S0, H, L, C = b[j]["open"], b[j]["high"], b[j]["low"], b[j]["close"]
        gap = S0 / b[j - 1]["close"] - 1
        for call in (False, True):
            for m in (0.0, 0.005, 0.01):
                K = S0 * (1 + m) if call else S0 * (1 - m)
                p0 = float(bs(S0, K, T0, iv, call))
                if p0 <= S0 * 0.0002:
                    continue
                ph = float(bs(H if call else L, K, T0 / 2, iv, call))
                end = float(bs(C, K, TEND, iv, call))
                r = ((4 * p0 if ph >= 4 * p0 else end) * (1 - COST)) / (p0 * (1 + COST)) - 1
                rows.append((d, sym, "call" if call else "put", m, reg.get(dp, ""), gap, r))
print(f"صفقاتٌ مرشّحة: {len(rows)} · ‏IVM={IVM}")


def stat(name, xs):
    if len(xs) < 30:
        print(f"  {name:52s} n={len(xs)} — عيّنةٌ صغيرة"); return
    v = np.array([x[6] for x in xs])
    h1 = np.array([x[6] for x in xs if x[0] < "2016"]); h2 = np.array([x[6] for x in xs if x[0] >= "2016"])
    f = lambda a: f"{a.mean() * 100:+6.1f}%" if len(a) >= 15 else "   —  "
    print(f"  {name:52s} n={len(v):6d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · ×4 {(v > 1).mean() * 100:3.0f}% · النصفان {f(h1)} / {f(h2)}")


P = [r for r in rows if r[2] == "put" and r[3] == 0.0]
Cl = [r for r in rows if r[2] == "call"]
print("\n══ أ) مسارُ التدفّق (بيعٌ عند السعر والسوقُ هابط) بحسب فجوة اليوم")
dn = [r for r in P if r[4] == "down"]
stat("القاعدةُ كما هي", dn)
stat("   فجوةٌ صاعدة ≥ +1٪ (يومُ اليوم)", [r for r in dn if r[5] >= 0.01])
stat("   فجوةٌ صاعدة +0.5…+1٪", [r for r in dn if 0.005 <= r[5] < 0.01])
stat("   فجوةٌ −0.5…+0.5٪", [r for r in dn if -0.005 < r[5] < 0.005])
stat("   فجوةٌ هابطة ≤ −0.5٪", [r for r in dn if r[5] <= -0.005])
stat("القاعدةُ بلا فجوةٍ صاعدة ≥ +1٪", [r for r in dn if r[5] < 0.01])
stat("القاعدةُ بلا فجوةٍ صاعدة ≥ +0.5٪", [r for r in dn if r[5] < 0.005])
stat("كلُّ الأيّام (عشوائيّ)", P)

print("\n══ ب) شراءٌ لأجل اليوم عند الافتتاح يومَ فجوةٍ صاعدة")
for m in (0.0, 0.005, 0.01):
    C0 = [r for r in Cl if r[3] == m]
    print(f" · فوق الافتتاح بـ{m * 100:.1f}٪")
    stat("   كلُّ الأيّام (عشوائيّ)", C0)
    stat("   فجوةٌ ≥ +0.5٪", [r for r in C0 if r[5] >= 0.005])
    stat("   فجوةٌ ≥ +1٪", [r for r in C0 if r[5] >= 0.01])
    stat("   فجوةٌ ≥ +1٪ والاتّجاهُ هابط (يومُ اليوم)", [r for r in C0 if r[5] >= 0.01 and r[4] == "down"])
    stat("   فجوةٌ ≥ +1٪ والاتّجاهُ صاعد", [r for r in C0 if r[5] >= 0.01 and r[4] == "up"])
