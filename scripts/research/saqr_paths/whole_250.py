"""‏H278 — النمطُ كلُّه في رصيدٍ واحدٍ من 250$: عقدُ الغد ليلةَ الإشارة وبعد الهبوط الثالث، ومعه الارتدادُ بالأسهم في المال الباقي — بعمولة الأسهم في التجريبيّ (0.35$) والأساسيّ (2.29$ للأمر).

    BARS=<مجلّد الشموع> PYTHONPATH=<duckdb>:. python whole_250.py <e.db> <مجلّد المصفوفات>

كلُّ ثالث جلسةٍ بداية، ثلاثةَ أشهرٍ ثمّ سنة، يوماً بيومٍ كما وقع. مالُ العقد لا يعود قبل إغلاق الغد، وثمنُ بيع الأسهم يُنفق من مساء الغد، والعقدُ أوّلاً ثمّ الأسهم. ومخرَجُه في ‏H278.
المصدر: ‏Philipp D. Dubach، Historic Options Dataset (رخصة MIT) لثمن العقد، وإغلاقاتُ Yahoo للارتداد.
"""
import sys

sys.argv = ["x", *sys.argv[1:3], "none"]
import numpy as np                              # noqa: E402

import rebound_daily as R                       # noqa: E402
import steady_nights as S                       # noqa: E402

BN, SIG, DIP, FEE = S.BN, S.SIG, S.DIP, S.FEE
P = {z: (S.guess(z), *S.one(z)) for z in (-1.0, -.75)}
U = [(R.prep("QQQ"), 54.0), (R.prep("SPY"), 123.0)]
IX = [{x: i for i, x in enumerate(p["d"])} for p, _ in U]
days = [str(x) for x in S.D.d]


def life(i0, T, con=True, dip=True, reb=True, mn=.35, once=False, big=False):
    """يومٌ بيوم من 250$. ‏con عقدُ الغد · ‏dip وليالي الهبوط الثالث · ‏reb الارتداد · ‏mn أدنى عمولة أمر الأسهم · ‏once دفعةٌ واحدة بكامل المتاح · ‏big بحجم الخادم لا بعقدٍ واحد"""
    cash, due, pos, E, G, H, on = 250., 0., None, [], [], [], []
    for i in range(i0, i0 + T):
        x, free = days[i], cash                                   # ما وصل اليومَ لا يُنفق مساءه
        bought, had = False, due > 0 or due == -1
        got = max(due, 0.)
        due = 0.
        if pos:
            p, pr = U[pos["k"]]
            j = IX[pos["k"]].get(x)
            if j is not None:
                pos["v"] *= 1 + p["r3"][j]
                pos["age"] += 1
        hold, sale = pos is not None, 0.
        if pos and j is not None:
            c, m, r = p["c"][j], p["m"][j], p["r"][j]
            net = pos["v"] * (1 - 2e-4) - max(R.fee(pos["v"] / pr, pos["v"], .35), mn)
            if pos["md"] == "calm":
                pos["broke"] |= c < m
                out = r > 70 and (pos["broke"] or net > pos["cost"])
            else:
                out = net > pos["cost"] or pos["age"] >= 10
            if out:
                sale = net
                H.append(net / pos["cost"] - 1)
                pos = None
        z = -1.0 if SIG[i] else -.75 if dip and DIP[i] else None
        if con and z and np.isfinite(P[z][0][i] + P[z][1][i]):
            e, c1 = P[z][0][i], P[z][1][i]
            cap = min(BN.TOP, round(e + BN.ROOM, 2))
            q = 1
            if big and z == -1.0:
                from app.services.broker_big import share
                w = cash + got + (pos["v"] if pos else 0)
                q = max(1, min(int((.5 if S.ROSE[i] else 1) * share(w) * w / (100 * e + FEE) + 1e-9), int(free / (100 * cap + FEE) + 1e-9), 6))
            if cap >= e and free >= q * (100 * cap + FEE) and c1 <= 100 * cap + 1e-6:
                free -= q * (c1 + FEE)
                cash -= q * (c1 + FEE)
                due = 100. * q * BN.WIN[z][i] or -1
                G.append((z, 100. * q * BN.WIN[z][i] - q * (c1 + FEE)))
                bought = True
        if reb and pos and pos["md"] == "calm" and not once and pos["n"] < 4 and IX[pos["k"]].get(x) is not None and U[pos["k"]][0]["c"][IX[pos["k"]][x]] < pos["last"]:
            p, pr = U[pos["k"]]
            q = max(0, min(int((R.CUM[pos["n"]] * pos["plan"] - pos["spent"]) / (pr * 1.002)), int((free - .5 - mn) / (pr * 1.002))))
            if q:
                v = q * pr
                k = max(R.fee(q, v, .35), mn)
                cash -= v + k
                pos["v"] += v * (1 - 2e-4)
                pos["cost"] += v + k
                pos["spent"] += v
                bought = True
            pos["n"] += 1
            pos["last"] = p["c"][IX[pos["k"]][x]]
        elif reb and not pos and not hold:
            for k, (p, pr) in enumerate(U):
                j = IX[k].get(x)
                if j is None or j < 210:
                    continue
                c, m, r = p["c"][j], p["m"][j], p["r"][j]
                if c > m and r < 25 and p["r"][j - 1] < 25:
                    q, md = max(1, int((1 if once else R.CUM[0]) * free / (pr * 1.002))), "calm"
                elif c <= m and r < 10:
                    q, md = max(1, round((1 if once else .5) * free / (pr * 1.002))), "panic"
                else:
                    continue
                q = min(q, int((free - .5 - mn) / (pr * 1.002)))
                if q < 1:
                    continue
                v = q * pr
                f = max(R.fee(q, v, .35), mn)
                pos = dict(k=k, md=md, v=v * (1 - 2e-4), cost=v + f, n=1, plan=free, spent=v, last=c, broke=False, age=0)
                cash -= v + f
                bought = True
                break
        cash += got + sale
        E.append(cash + max(due, 0.) + (pos["v"] if pos else 0))
        on.append(bought or had or hold or pos is not None)
    return E, G, H, np.mean(on)


ERA = (("2016–10/2022", (S.DD >= 16800) & (S.DD < S.CUT)), ("11/2022–2025", (S.DD >= S.CUT) & (S.DD < 20454)))
last = np.where(S.HAVE)[0][-1]
WAYS = (("ليلةُ الإشارة وحدها، عقد", dict(dip=False, reb=False)), ("ومعها الهبوطُ الثالث", dict(reb=False)), ("ومعهما الارتداد، عمولةُ أسهمه 0.35$", dict()), ("ومعهما الارتداد، عمولةُ أسهمه 2.29$", dict(mn=2.29)),
        ("والارتدادُ دفعةً واحدة، 2.29$", dict(mn=2.29, once=True)), ("والارتدادُ دفعةً واحدة، 0.35$", dict(once=True)), ("الارتدادُ وحده، 0.35$", dict(con=False)), ("الارتدادُ وحده، 2.29$", dict(con=False, mn=2.29)), ("حجمُ الخادم، والهبوطُ الثالث", dict(reb=False, big=True)))
for T, lab in ((63, "ثلاثة أشهر"), (252, "سنة")):
    for nm, kw in WAYS:
        for en, e in ERA:
            ix = [i for i in np.where(e)[0][::3] if i + T <= last]
            A = [life(i, T, **kw) for i in ix]
            Q = np.array([a[0] for a in A])
            g = {z: np.array([x for a in A for k, x in a[1] if k == z]) for z in (-1.0, -.75)}
            h = np.array([x for a in A for x in a[2]])
            print(f"{lab} · {en} · {nm}: وسيط {np.median(Q[:, -1]):.0f}$ · العُشرُ الأدنى {np.quantile(Q[:, -1], .1):.0f}$ · دون النصف {100 * (Q.min(1) < 125).mean():.0f}٪ · دون البداية {100 * (Q[:, -1] < 250).mean():.0f}٪ · أيّامٌ فيها شراءٌ أو مركز {100 * np.mean([a[3] for a in A]):.0f}٪ · "
                  + " · ".join(f"{k} {len(v) / len(A):.0f} نجح {100 * (v > 0).mean():.0f}٪ {v.mean():+.1f}$" for k, v in (("إشارة", g[-1.0]), ("هبوط", g[-.75])) if len(v)) + (f" · ارتداد {len(h) / len(A):.0f} نجح {100 * (h > 0).mean():.0f}٪ {100 * h.mean():+.1f}٪" if len(h) else ""), flush=True)
