"""‏H199 · ‏D1174 · ‏D1176 — القاعدةُ الأكبر كما تعمل في الخادم (‏broker_big): حدُّ ‎−0.75 و85٪ من الرصيد، ومالُ الليلة لا يعود إلا بعد إغلاق الغد.

    python big_rule.py <مجلّد المصفوفات> [المبلغ 250]

قياسُ ‏real_start.py الأوّل أعاد مالَ الليلة قبل شراء التالية؛ وفي الحساب يُحسم العقدان بعد الإغلاق، فليلتا إشارةٍ متتابعتان لا يكفي الثانيةَ إلا ما بقي. وهنا الحجمُ بالسعر المحسوب
كما يحسبه الخادم (‏saqr_replay.ask)، والتنفيذُ بعرض السوق الحقيقيّ لـSPY متى كان عند حدّ الأمر (‏saqr_spread.market) أو دونه. كلُّ جلسةٍ بداية.
وبعد حجز المال نزلت الصيغةُ الأولى (‎−1) من ‎+3.4 إلى ‎+2.1٪، وبقيت ‎−0.75 على ‎+3.4٪ وفاقتها في العهدين ومن كلّ مبلغٍ من 250 إلى 1,000$ (ومن 200$ تكاد تستويان)."""
import math
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SP_STATE_DIR", tempfile.mkdtemp())
os.environ.setdefault("LASTGOOD_PATH", os.path.join(os.environ["SP_STATE_DIR"], "lastgood.json"))
OUT, B0 = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 250.0
sys.argv = ["x", OUT]
import numpy as np  # noqa: E402

import real_ladder as L  # noqa: E402
import real_shapes as R  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))
from app.services import saqr_range as RG  # noqa: E402
from app.services import saqr_replay as RP  # noqa: E402
from app.services import saqr_spread as SS  # noqa: E402

F, W = 733.0, (3, 2, 1)
LEG = {z: L.legs(z) for z in (-.5, -.75, -1.0)}
EST = {z: {w: np.full(R.n, np.nan) for w in W} for z in LEG}
for i in np.where(L.night)[0]:
    vol = R.G.u[i] * 100 * math.sqrt(252)
    if 4 < vol < 100:
        for z in LEG:
            k = math.floor(F * math.exp(z * RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9)
            for w in W:
                EST[z][w][i] = RP.ask(F, k, vol, "C", w)


def life(z, f, s, H, lock, server):
    """رصيدٌ واحد: (مسارُه، نتائجُ أوامره، كم ليلةَ إشارةٍ لم يكفِها النقد)."""
    c, v = LEG[z]
    cash, back, cost, p, got, miss = B0, 0.0, 0.0, [B0], [], 0
    for i in range(s, s + H):
        free, now = cash, back
        worth = cash + now
        cash, back = cash + now, 0.0                              # يُحسم ما اشتُري أمس بعد إغلاق اليوم
        if not lock:
            free = cash
        if L.night[i]:
            done = False
            for w in W:
                ck, vk, e = c[w][i], v[w][i], EST[z][w][i]
                if not np.isfinite(ck + vk + e):
                    continue
                cap = min(w - .01, round(e + SS.REACH * w, 2))
                one = (100 * (e + .02 * w) if server else ck) + SS.FEE
                q = min(int(f * worth / one + 1e-9), int(free / ((100 * cap if server else ck) + SS.FEE) + 1e-9), 6)
                if not q and w == 1 and free >= (100 * cap if server else ck / .98) + SS.FEE:
                    q = 1
                if q:
                    if not server or ck <= 100 * cap + 1e-6:
                        cash -= q * (ck + SS.FEE)
                        back = q * vk
                        got.append(q * (vk - ck - SS.FEE))
                    done = True
                    break
            miss += not done
        p.append(cash + back)
    return p, got, miss


RULES = [("القاعدةُ المعتادة: ‎−0.5 وخُمس", -.5, .2), ("القاعدةُ الأكبر: ‎−0.75 و85٪", -.75, .85), ("‎−0.75 وثلاثةُ أرباع", -.75, .75), ("‎−0.75 و97٪", -.75, .97), ("‎−0.75 و60٪", -.75, .6), ("صيغتُها الأولى: ‎−1 وثلاثةُ أرباع", -1.0, .75), ("‎−0.75 ونصف", -.75, .5), ("‎−1 ونصف", -1.0, .5), ("‎−1 وكلُّه", -1.0, .97)]
if __name__ == "__main__":
    last = np.where(np.isfinite(L.sg))[0][-1] - 64
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        print(f"══ {lab} · {len(S)} بداية من {B0:.0f}$ · ليالي الإشارة {L.night[S].sum()}، منها بعد ليلة إشارةٍ مباشرةً {(L.night[S] & L.night[S - 1]).sum()}")
        for nm, z, f in RULES:
            for how, lock, server in (("كما قيس أوّلاً", False, False), ("والمالُ محجوزٌ إلى الغد", True, False), ("وبحجم الخادم وحدّ أمره", True, True)):
                A = [life(z, f, s, 63, lock, server) for s in S]
                P, t, m = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]]), np.mean([a[2] for a in A])
                e = P[:, 63]
                print(f"  {nm} · {how}: نجح {100 * (t > 0).mean():.0f}٪ · أوامرُ ثلاثة أشهر {len(t) / len(S):.1f} وفاته {m:.1f} · شهر {np.median(P[:, 21]):.0f}$ · ثلاثة {np.median(e):.0f}$ (المتوسّط {e.mean():.0f}) · "
                      f"الأسبوع {100 * ((np.median(e) / B0) ** (5 / 63) - 1):+.1f}٪ · رابحٌ {100 * (e > B0 + .01).mean():.0f}٪ · ضعفُه {100 * (P.max(1) >= 2 * B0).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < .5 * B0).mean():.0f}٪")
