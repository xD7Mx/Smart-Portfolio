"""المنظومةُ محفظةً واحدة (‏D1029): كلُّ مسارٍ مقبولٍ يرشّح في يومه، ويختار صقرٌ أعلاها درجةً لكلّ رمز، ثمّ ثلاثةً في اليوم على الأكثر
ضمن النقد وحدّ الصفقة — 2005–2026 برأس مال 5,000$ و1,500$ للصفقة (إعادةُ استثمارٍ بالنسبة نفسها)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths2 as p

H = os.path.dirname(os.path.abspath(__file__))
tier = json.load(open(f"{H}/tier1.json"))
ETF_ONLY = "--etf" in sys.argv
if ETF_ONLY:
    tier = [t for t in tier if t["univ"] in ("idx", "sect")]
for t in tier:
    t["score"] = t["t_oos"] * t["e_oos"]
mk = p.market()
cands = []                                                                  # (يوم, رمز, درجة, عائد, أيام, مسار)
for f in sorted(os.listdir(f"{H}/data")):
    sym = f[:-5]
    if sym in p.SKIP:
        continue
    try:
        s = p.load_sym(sym, mk)
    except Exception:
        continue
    if len(s["c"]) < 300:
        continue
    mine = [t for t in tier if t["univ"] in ("all", s["grp"])]
    if not mine:
        continue
    sg = p.signals(s); EX = p.structs(s)
    for t in mine:
        side = 1 if t["sig"].startswith("p_") else 0
        si = p.MONEY.index(t["money"]) * len(p.DTES) + p.DTES.index(t["dte"]); ei = p.EXITS.index(t["exit"])
        for i in p.gate(sg[(t["sig"], t["flt"])]):
            r = EX[side, si, i, ei]
            if np.isfinite(r):
                cands.append((s["d"][i], sym, t["score"], float(r), int(t["dte"]), f"{t['sig']}|{t['flt']}|{t['univ']}|{t['money']}|{t['dte']}|{t['exit']}"))
print("ترشيحات:", len(cands))
FR = float(os.environ.get("FR", "0.3"))
from collections import defaultdict
pr = defaultdict(list)
for c in cands:
    if c[0] < "2017-01-01":
        pr[c[5]].append(c[3])                                              # النموُّ يُقاس على النصف الأوّل وحده — لا تسرّبَ من الثاني
g = {k: float(np.mean(np.log1p(FR * np.array(v)))) for k, v in pr.items() if len(v) >= 20}
cands = [c[:2] + (g[c[5]],) + c[3:] for c in cands if g.get(c[5], -1) > 0]
print("مساراتٌ نموُّها موجبٌ بحجم", FR, ":", sum(1 for v in g.values() if v > 0), "من", len(g))
by = {}
for c in cands:
    k = (c[0], c[1])
    if k not in by or c[2] > by[k][2]:
        by[k] = c                                                          # أعلى مسارٍ درجةً لكلّ رمزٍ ويوم
days = sorted({c[0] for c in by.values()})
import datetime
cash, eq0 = 5000.0, 5000.0
openp = []                                                                  # (يومُ الخروج, رمز, مبلغ, عائد)
yr_pl, trades, held_syms, curve = {}, [], set(), []
PER, MAXDAY = FR, 3                                                       # 1,500 من 5,000 = 30٪ من رأس المال
allc = sorted(by.values(), key=lambda c: (c[0], -c[2]))
from itertools import groupby
for day, grp in groupby(allc, key=lambda c: c[0]):
    d0 = datetime.date.fromisoformat(day)
    for q in [q for q in openp if q[0] <= d0]:
        cash += q[2] * (1 + q[3]); openp.remove(q); held_syms.discard(q[1])
        yr_pl.setdefault(day[:4], 0.0); yr_pl[day[:4]] += q[2] * q[3]
    eq = cash + sum(q[2] for q in openp)
    curve.append((day, eq))
    n = 0
    for c in grp:
        if n >= MAXDAY or c[1] in held_syms:
            continue
        amt = min(eq * PER, cash)
        if amt < eq * PER * 0.5:
            break
        hold = c[4] if "hold" in c[5] else max(5, c[4] // 2)              # تقديرُ مدّة الاحتفاظ لحجز النقد
        cash -= amt; openp.append((d0 + datetime.timedelta(days=hold), c[1], amt, c[3])); held_syms.add(c[1]); n += 1
        trades.append(c)
for q in openp:
    cash += q[2] * (1 + q[3])
eq = cash
rets = np.array([c[3] for c in trades])
print(f"{'الصناديق وحدها' if ETF_ONLY else 'كلُّ المسارات'}: صفقات {len(trades):,} (‏{len(trades) / 21.9:.0f} في السنة) · متوسّط {rets.mean():+.1%} · وسيط {np.median(rets):+.1%} · فوز {(rets > 0).mean():.0%}")
print(f"رأسُ المال 5,000$ ⇒ {eq:,.0f}$ بعد 22 سنة (حجمُ الصفقة {FR:.0%})")
oos = [c for c in trades if c[0] >= "2017-01-01"]; ro = np.array([c[3] for c in oos])
print(f"النصفُ الثاني وحده (لم يُختر عليه): صفقات {len(oos)} · متوسّط {ro.mean():+.1%} · وسيط {np.median(ro):+.1%} · فوز {(ro > 0).mean():.0%}")
yrs = {}
for c in trades:
    yrs.setdefault(c[0][:4], []).append(c[3])
ye = {}
for d_, e_ in curve:
    ye[d_[:4]] = e_
print("رأسُ المال آخرَ كلّ سنة:", " ".join(f"{y}:{v:,.0f}" for y, v in sorted(ye.items())))
print("السنوات:", " ".join(f"{y}:{np.mean(v):+.0%}({len(v)})" for y, v in sorted(yrs.items())))
