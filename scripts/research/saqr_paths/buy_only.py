"""‏H152 — ليلةُ القوّة بشراء كولٍ واحدٍ على XSP للغد بدل العقدين: أيربح حسابٌ لا يُسمح فيه ببيع عقد؟  python buy_only.py"""
import sys, io, contextlib
sys.path.insert(0, "."); sys.argv = ["x"]
import numpy as np
with contextlib.redirect_stdout(io.StringIO()): import put_spread as Q
F, D, n = Q.F, Q.D, Q.n
yr = np.array([int(a[:4]) for a in D.d]); sig = D.sig & Q.ok
Ks = np.asarray(Q.Ks); C = Q.P + F - Ks[None, :]; pay = np.maximum(Q.E[:, None] - Ks[None, :], 0)
s0 = np.asarray(Q.s0 if hasattr(Q, "s0") else Q.s).reshape(-1)
idx = np.arange(n)
print("شراءُ كولٍ واحدٍ (XSP، أجلُ الغد) ليالي القوّة — ثمنُه من نموذج الأسعار نفسِه وعمولةُ 2.29$ وفارقُ 1.2 سنت")
for lab, lo, hi in (("2002–2012", 2002, 2013), ("2013–2019", 2013, 2020), ("2020–2026", 2020, 2027)):
    for z in (-1.0, -.5, 0., .5, 1.0):
        k = np.array([np.abs(Ks - F * np.exp(z * s)).argmin() for s in s0])
        c = C[idx, k] * 100 + 1.2 + 2.29; p = pay[idx, k] * 100 - c
        m = sig & (yr >= lo) & (yr < hi) & np.isfinite(p); q = p[m]; r = q / c[m]
        print(f"{lab} z{z:+.1f}: {m.sum()} ليلة · وسيطُ الثمن {np.median(c[m]):.0f}$ · نجح {100*(q>0).mean():.0f}% · متوسّط {q.mean():+.1f}$ (t {q.mean()/q.std()*len(q)**.5:+.1f}) · من الثمن {100*r.mean():+.1f}%")
