"""‏H064 — هل تتّسع قاعدةُ الارتداد لصناديق القطاعات؟ القاعدةُ نفسُها بلا تعديلٍ على 14 مؤشّراً لم تُنظر قبل تثبيتها، ثمّ محفظةً تختار من أيّها جاء بالإشارة.

  edge   الحركةُ على المؤشّر وحده بعد 0.1٪ كلفةً، لكلّ حقبة
  port   محفظةٌ بأسهمٍ صحيحةٍ من الصناديق الثلاثيّة وعمولة IBKR المتدرّجة — إحدى عشرة تشكيلةً: مركزٌ واحدٌ أو مركزان أو ثلاثة

النتيجة: الأفضليّةُ موجودةٌ في السوق الصاعد (+0.29٪ ليومِ الدخول، ‏t 5.1) ومعدومةٌ في الهابط (+0.09٪، ‏t 0.9). ولا تشكيلةَ تغلب QQQ ثمّ SPY بمركزٍ واحدٍ من
200$ أو 867$؛ ومن 5,000$ تساويها «كلُّ القطاعات» (+20.6 مقابل +20.5٪ في السنة) بأعمق هبوطٍ −65٪ مقابل −34٪.
البياناتُ (ياهو، خارج المستودع): ‏data/daily/<الرمز>.json
    python sectors.py [edge|port]
"""
import sys

import numpy as np

import rebound_daily as R

SEC = "XLK XLF XLV XLY XLI XLE XLB XLU XLP IYR SOX MDY DIA XHB".split()
# سعرُ الصندوق الثلاثيّ لكلّ مؤشّرٍ (‏2026-12-21) — به يُعرف كم سهماً صحيحاً يكفي النقد
PX = dict(QQQ=54.19, SPY=123.24, SOX=44.24, XLK=100.9, XLF=147.7, XLV=147.0, XLY=38.84, XLI=70.0, XLU=36.7, IYR=10.16, XHB=22.3, MDY=55.55, DIA=56.6, XLE=94.7)


def edge() -> None:
    for md in ("calm", "panic"):
        print("==", {"calm": "سوقٌ صاعد", "panic": "سوقٌ هابط"}[md])
        by: dict = {}
        for s in SEC:
            P, out = R.prep(s), []
            for a, b in R.ERAS:
                r, _, e, z = R.edge(P, a, b, md, cost=1e-3)
                out.append(f"{len(r):4d} {np.mean(np.array(r) > 0) * 100 if r else 0:3.0f}% {np.mean(r) * 100 if r else 0:+.2f}% t{R.t(r):+.1f} (بلا {np.mean(z) * 100 if z else 0:+.2f}%)")
                if (a, b) == R.ERAS[-1]:
                    for x, v in zip(e, r):
                        by.setdefault(x, []).append(v)
            print(f"{s:5s}", " | ".join(out))
        v = np.array([np.mean(x) for x in by.values()])
        print("معاً بمتوسّط اليوم", len(v), f"{v.mean() * 100:+.2f}% t {R.t(v):+.1f}", " · ".join(
            f"{a[:4]}: {np.mean([np.mean(by[x]) for x in by if a <= x < b]) * 100:+.2f}% t {R.t([np.mean(by[x]) for x in by if a <= x < b]):+.1f}" for a, b in R.ERAS[:3]))


def sim(PR: dict, b0: float, U: list, a: str, b: str, slots: int = 1, lo: int = 10, mx: int = 10):
    """‏U = [(الاسم، أحوالُه: ‏c صاعد · p هابط)] — و‏slots مراكزُ معاً، لكلٍّ نصيبُه من قيمة المحفظة."""
    ds = [x for x in PR["QQQ"]["d"] if a <= x < b]
    ix = {s: {x: i for i, x in enumerate(PR[s]["d"])} for s, _ in U}
    cash, pos, E, T = float(b0), [], [], []
    for x in ds:
        for p in pos:
            i = ix[p["s"]].get(x)
            if i is not None:
                p["v"] *= 1 + PR[p["s"]]["r3"][i]
                p["age"] += 1
        eq = cash + sum(p["v"] for p in pos)
        E.append(eq)
        gone = set()
        for p in list(pos):
            P, pr, i = PR[p["s"]], PX[p["s"]], ix[p["s"]].get(x)
            if i is None:
                continue
            c, m, r = P["c"][i], P["m"][i], P["r"][i]
            net = p["v"] * (1 - 2e-4) - R.fee(p["v"] / pr, p["v"], .35)
            if p["md"] == "calm":
                p["broke"] |= c < m
                out = r > 70 and (p["broke"] or net > p["cost"])
            else:
                out = net > p["cost"] or p["age"] >= mx
            if out:
                cash += net
                T.append(net / p["cost"] - 1)
                pos.remove(p)
                gone.add(p["s"])
            elif p["md"] == "calm" and p["n"] < len(R.CUM) and c < p["last"]:
                q = max(0, min(int((R.CUM[p["n"]] * p["plan"] - p["spent"]) / (pr * 1.002)), int((cash - .5) / (pr * 1.002))))
                if q:
                    v = q * pr
                    k = R.fee(q, v, .35)
                    cash -= v + k
                    p["v"] += v * (1 - 2e-4)
                    p["cost"] += v + k
                    p["spent"] += v
                p["n"] += 1
                p["last"] = c
        if slots == 1 and gone:
            continue
        for s, mds in U:
            if len(pos) >= slots:
                break
            if s in gone or any(p["s"] == s for p in pos):
                continue
            P, pr, i = PR[s], PX[s], ix[s].get(x)
            if i is None or i < 210:
                continue
            c, m, r = P["c"][i], P["m"][i], P["r"][i]
            plan = min(cash, eq / slots)
            if c > m and r < 25 and P["r"][i - 1] < 25 and "c" in mds:
                q, md = max(1, int(R.CUM[0] * plan / (pr * 1.002))), "calm"
            elif c <= m and r < lo and "p" in mds:
                q, md = max(1, round(.5 * plan / (pr * 1.002))), "panic"
            else:
                continue
            q = min(q, int((cash - .5) / (pr * 1.002)))
            if q < 1:
                continue
            v = q * pr
            f = R.fee(q, v, .35)
            pos.append(dict(s=s, md=md, v=v * (1 - 2e-4), cost=v + f, n=1, plan=plan, spent=v, last=c, broke=False, age=0))
            cash -= v + f
    return np.array(E), np.array(T)


def port() -> None:
    PR = {s: R.prep(s) for s in PX}
    base = [("QQQ", "cp"), ("SPY", "cp")]
    rest = [(s, "c") for s in "SOX XLK XLY XLV XLI XLE XLF MDY DIA XLU IYR XHB".split()]
    V = {"القاعدة": (base, 1), "+أشباه الموصلات": (base + [("SOX", "cp")], 1), "أشباهُ الموصلات أوّلاً": ([("SOX", "cp")] + base, 1), "+أشباهُ الموصلات صاعداً": (base + [("SOX", "c")], 1),
         "+التقنية": (base + [("XLK", "cp")], 1), "+ثلاثةُ قطاعات": (base + [("SOX", "c"), ("XLK", "c"), ("XLY", "c")], 1), "+كلُّ القطاعات": (base + rest, 1),
         "+كلُّ القطاعات · مركزان": (base + rest, 2), "+كلُّ القطاعات · ثلاثة": (base + rest, 3), "القاعدة · مركزان": (base, 2), "+أشباهُ الموصلات · مركزان": (base + [("SOX", "cp")], 2)}
    for a, b in R.ERAS:
        print("==", a[:4], b[:4])
        for b0 in (200, 867, 5000):
            for nm, (U, k) in V.items():
                E, T = sim(PR, b0, U, a, b, k)
                print(f"  {nm:28s} {b0:5,.0f} ⇐ {E[-1]:11,.0f} ({(E[-1] / b0) ** (252 / len(E)) * 100 - 100:+.1f}%/سنة) · أعمقُ هبوط {((E / np.maximum.accumulate(E)) - 1).min() * 100:.0f}% · نجاح {np.mean(T > 0) * 100:.0f}% من {len(T)}")


if __name__ == "__main__":
    {"edge": edge, "port": port}[sys.argv[1] if len(sys.argv) > 1 else "edge"]()
