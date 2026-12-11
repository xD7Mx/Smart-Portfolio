#!/usr/bin/env python3
"""حارسُ D1014 — الصفقاتُ غيرُ الاعتيادية: رصدٌ ومتابعةٌ بمقياسين صادقين (الذروةُ والمحقَّقُ بقاعدةٍ معلنة).

المالك 2026-12-11 (بلوحة منافسٍ تعدّ «وصلت 40٪ · 100٪ · أعلى ربح 6,844٪»): «وجدتُها بسيطةً جدّاً ونحن لدينا كلُّ القوّة».

  ١ شرطُ التنبيه: حجمٌ ≥500 وفوق ضعفَي الاهتمام المفتوح، ومالٌ ≥50 ألفاً، وعرضٌ ≥5 سنتات — وما دونه لا يُنبَّه
  ٢ (‏D1016 — المسارُ اليوميّ) عقدُ ORCL ‎102C‎ بأرقامه المقيسة على الخادم (1.51 ← 3.05 ← 0.36 ← 0.04): الذروةُ ‎+102٪‎ تُعدّ «وصل 100٪» كلوحة المنافس، والقاعدةُ
    المعلنةُ تحسمه ‎+50٪‎ أوّلَ ما يُبلغ — وعقدٌ لم تُرصد قفزتُه يُحسم يومَ انتهائه بخسارته الحقيقية
  ٣ دورتان حقيقيتان على سلسلةٍ مزيّفة: الأولى ترصد ولا تكرّر، والثانيةُ تحدّث الذروةَ وتحسم بالقاعدة، وما انقضى أجلُه يُغلق «منتهية»
  ٤ لوحةُ النتائج: مستوياتُ الذروة، ونسبةُ النجاح ومتوسّطُ المحقَّق بالقاعدة — للكلّ وللشراء والبيع وللشركات والصناديق

    python3 scripts/audit/uoa_d1014.py
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1014_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import uoa as U  # noqa: E402

# ١
rows = [{"contract": "X1", "strike": 100, "volume": 4826, "oi": 900, "last": 1.68, "ask": 1.7, "bid": 1.6},     # ORCL 10 ديسمبر تقريباً
        {"contract": "X2", "strike": 101, "volume": 400, "oi": 10, "last": 5.0, "ask": 5.0},                    # حجمٌ دون 500
        {"contract": "X3", "strike": 102, "volume": 5000, "oi": 3000, "last": 2.0, "ask": 2.0},                 # دون ضعفَي الاهتمام
        {"contract": "X4", "strike": 103, "volume": 9000, "oi": 10, "last": 0.03, "ask": 0.03},                 # يانصيبٌ بثلاثة سنتات
        {"contract": "X5", "strike": 104, "volume": 600, "oi": 100, "last": 0.5, "ask": 0.5}]                   # مالٌ 30 ألفاً
got = [u["contract"] for u in U.unusual(rows, "C")]
check(got == ["X1"], "١ شرطُ التنبيه: الحجمُ ≥500 وفوق ضعفَي الاهتمام، والمالُ ≥50 ألفاً، والعرضُ ≥5 سنتات — وما دونه لا يُنبَّه", str(got))

# ٢ (‏D1016) المسارُ اليوميّ والمحاكاة — فارقُ ‎3٪‎ لكلّ جهة، والوقفُ أوّلاً إن بلغ اليومُ الحدّين
E = 1.51
cost = lambda px: round((px * 0.97 / (E * 1.03) - 1) * 100, 1)   # noqa: E731
r_orcl = U.sim(E, [["2026-12-10", 3.05, 0.36, 0.36], ["2026-12-11", 0.05, 0.03, 0.04]], 0.5, -0.35, True)
r_tp = U.sim(E, [["d1", 2.4, 1.6, 2.0], ["d2", 2.1, 0.3, 0.4]], 0.5, -0.35, True)
r_gap = U.sim(E, [["d1", 0.5, 0.2, 0.3]], 0.5, -0.35, True)
r_exp = U.sim(E, [["d1", 1.6, 1.2, 1.4]], 0.5, -0.35, True)
r_open = U.sim(E, [["d1", 1.6, 1.2, 1.4]], 0.5, -0.35, False)
a = U.refresh({"contract": "ORCL261211C00102000", "symbol": "ORCL", "type": "call", "entry": E, "expiry": "2026-12-11", "status": "مستمرة",
               "path": [["2026-12-10", 3.05, 0.36, 0.36], ["2026-12-11", 0.05, 0.03, 0.04]]})
check(r_orcl == (cost(E * 0.65), "وقف", True) and r_tp == (cost(E * 1.5), "جني", True) and r_gap == (cost(0.35), "وقف", True)
      and r_exp == (cost(1.4), "الانتهاء", True) and r_open[2] is False and a["peak_pct"] >= 100 and a["rule_pct"] == cost(E * 0.65) and "وقف" in a["rule_why"],
      "٢ المسارُ اليوميّ: ORCL ذروتُه ‎≥+100٪‎ (كلوحة المنافس) ويومُ الحدّين يُحسب وقفاً (الأسوأ)؛ والجنيُ بحدّه، والفجوةُ دون الوقف بمنتصف يومها، "
      "والانتهاءُ بإغلاقه، والقائمُ غيرُ محسوم — وكلُّها بعد فارق ‎3٪‎ لكلّ جهة",
      f"{r_orcl} · {r_tp} · {r_gap} · {r_exp} · {r_open} · ذروة {a['peak_pct']}")

# ٣ (‏D1016) من الماضي: اليومُ الذي فاق حجمُه ضعفَي كلِّ ما تداول قبله — والتمهيدُ لا يُنبَّه فيه
def B(d, v, c, h=None, lo=None):
    return {"time": d, "volume": v, "close": c, "high": h if h is not None else c, "low": lo if lo is not None else c}
bars = [B("2026-11-02", 3000, 1.0), B("2026-11-03", 100, 1.0), B("2026-11-04", 100, 1.0), B("2026-11-05", 100, 1.0),
        B("2026-11-06", 6000, 1.0), B("2026-11-09", 50000, 1.2), B("2026-11-10", 800, 2.0, 2.5, 1.5)]
h1 = U.hist_alerts("NVDA", "NVDA261218C00130000", "call", 130, "2026-12-18", bars)
h0 = U.hist_alerts("NVDA", "N0", "call", 130, "2026-12-18", bars[:6][:5])            # 6000 ≤ 2 × 3300 — لا تنبيه
hs = U.hist_alerts("NVDA", "N1", "call", 130, "2026-12-18", [B("2026-11-02", 9000, 1.0)] + bars[1:4])   # قفزةٌ في التمهيد — لا تنبيه
check(len(h1) == 1 and h1[0]["date"] == "2026-11-09" and h1[0]["entry"] == 1.2 and h1[0]["oi"] == 9300 and h1[0]["src"] == "hist"
      and h1[0]["path"] == [["2026-11-10", 2.5, 1.5, 2.0]] and h1[0]["peak_pct"] >= 100 and not h0 and not hs,
      "٣ من الماضي: يُرصد اليومُ الذي فاق حجمُه ضعفَي كلِّ ما تداول قبله (والاهتمامُ لا يزيد عليه — شرطٌ أشدّ)، والدخولُ إغلاقُه والمسارُ ما بعده؛ "
      "وما دون الضعفين أو في شموع التمهيد لا يُنبَّه",
      str([(x["date"], x["entry"], x["oi"], x["path"]) for x in h1]) + f" · {h0} · {hs}")

# ٤ الحيّ على سلسلةٍ مزيّفة: طلبٌ واحدٌ للرمز (الأقربُ من الطلب الأوّل نفسِه)، ولا تكرار، والعيّنةُ تبني شمعةَ اليوم، والمنتهي يُحسم
from app.services import options_chain as OC  # noqa: E402
STATE = {"bid": 1.6, "calls": 0}


async def fake_chain(sym, t=None):
    STATE["calls"] += 1
    return {"price": 99.0, "expiry": 1, "expirations": [{"date": "2099-12-31", "t": 1, "dte": 3}],
            "calls": [{"contract": f"{sym}C", "strike": 100, "volume": 4826, "oi": 900, "last": STATE["bid"], "ask": 1.7, "bid": STATE["bid"]}], "puts": []}
OC.chain = fake_chain
asyncio.run(U.run(["ORCL", "NVDA"]))
c1, n1 = STATE["calls"], len(U.load()["alerts"])
asyncio.run(U.run(["ORCL", "NVDA"]))
n2 = len(U.load()["alerts"])
STATE["bid"] = 2.6
asyncio.run(U.run(["ORCL", "NVDA"]))
al = U.load()["alerts"]
d = U.load()
d["alerts"].append({"contract": "OLDC", "symbol": "ZZZ", "type": "put", "entry": 1.0, "status": "مستمرة", "src": "live", "path": [["2020-01-13", 1.2, 0.8, 0.9]],
                    "expiry": "2020-01-17", "t": 9, "date": "2020-01-10", "at": "2020-01-10T15:00:00+00:00", "dte": 7})
U.save(d)
asyncio.run(U.run(["ORCL"]))
old = next(x for x in U.load()["alerts"] if x["contract"] == "OLDC")
o = next(x for x in al if x["contract"] == "ORCLC")
check(c1 == 2 and n1 == 2 and n2 == 2 and o["path"][-1][1] == 2.6 and o["peak_pct"] >= 50 and old["status"] == "منتهية" and old["rule_pct"] == round((0.9 * 0.97 / 1.03 - 1) * 100, 1),
      "٤ الحيّ: طلبٌ واحدٌ لكلّ رمزٍ حين يكون الأقربُ هو الأجل (لا يُطلب ثانيةً — ‏D1016 حصّةُ المصدر)، ولا تكرار، والعيّنةُ تبني شمعةَ اليوم، وما انقضى أجلُه يُحسم بآخر إغلاق",
      f"طلبات {c1} · {n1}/{n2} · شمعة {o['path']} · ذروة {o['peak_pct']} · القديم {old['status']} {old['rule_pct']}")

# ٥ لوحةُ النتائج ومحاكاةُ الأهداف — والأقسامُ (شراء · بيع · شركات · صناديق · الآجال · حيّ · من الماضي)
st = U.stats(al + h1 + [a])
g = {(x["tp"], x["sl"]): x for x in st["all"]["grid"]}
check(set(st) >= {"all", "call", "put", "company", "etf", "dte1", "dte14", "dte60", "live", "hist"} and st["hist"]["n"] == 1 and st["live"]["n"] == 3
      and len(st["all"]["grid"]) == 12 and g[(50, -35)]["n"] >= 1 and st["all"]["peak"]["100"] >= 2,
      "٥ لوحةُ النتائج: مستوياتُ الذروة والمحقَّقُ ومحاكاةُ الأهداف (‏+30/40/50/100 × بلا وقف/−35/−50) لكلّ قسم — والحيُّ ومن الماضي منفصلان",
      str({k: st[k]["n"] for k in st}))

# ٦ (‏D1016) الملءُ من الماضي: بحصّةٍ تتوقّف عندها ويُكمل الليلةَ التالية من حيث وقف
async def fake_chain2(sym, t=None):
    return {"price": 100, "expiry": 1, "expirations": [{"date": "2026-12-18", "t": 1, "dte": 7}, {"date": "2026-12-24", "t": 2, "dte": 13}],
            "calls": [{"contract": f"{sym}{t or 1}C", "strike": 130, "oi": 9000}], "puts": [{"contract": f"{sym}{t or 1}P", "strike": 120, "oi": 100}]}


async def fake_bars(c):
    return bars
OC.chain = fake_chain2
U._bars = fake_bars
import app.services.usage_tracker as UT  # noqa: E402
UT.can_call = lambda p: True
r1 = asyncio.run(U.backfill(budget=4, symbols=["AAA", "BBB", "CCC"]))
r2 = asyncio.run(U.backfill(budget=4, symbols=["AAA", "BBB", "CCC"]))
r3 = asyncio.run(U.backfill(budget=4, symbols=["AAA", "BBB", "CCC"]))
hist = [x for x in U.load()["alerts"] if x.get("src") == "hist"]
check(r1["done"] == 1 and r2["done"] == 2 and r3["done"] == 3 and len(hist) == 6 and len({(x["contract"], x["date"]) for x in hist}) == 6
      and all(x["contract"].endswith("C") for x in hist) and U.view()["bf"]["done"] == 3,
      "٦ الملءُ من الماضي: أعلى العقود اهتماماً (الاهتمامُ ≥500)، بحصّةٍ يقف عندها ويُكمل من حيث وقف، بلا تكرار — والتقدّمُ في اللوحة",
      f"{r1} · {r2} · {r3} · {len(hist)}")

# ٧ (‏D1016) ليلاً: عيّناتُ الحيّ بعد يوم التنبيه تُستبدل بشموع المصدر — قفزةٌ بين عيّنتين تُحسب
d = U.load()
d["alerts"] = [{"contract": "LIVE1", "symbol": "AMD", "type": "call", "entry": 1.0, "status": "مستمرة", "src": "live", "expiry": "2099-01-01", "date": "2026-11-05",
                "at": "2026-11-05T15:00:00+00:00", "dte": 5, "path": [["2026-11-05", 1.1, 0.95, 1.0], ["2026-11-06", 1.2, 1.1, 1.1]]}]
U.save(d)
asyncio.run(U.settle())
lv = U.load()["alerts"][0]
check(lv["path"][0] == ["2026-11-05", 1.1, 0.95, 1.0] and ["2026-11-09", 1.2, 1.2, 1.2] in lv["path"] and ["2026-11-10", 2.5, 1.5, 2.0] in lv["path"]
      and lv["peak_pct"] >= 150 and lv["rule_pct"] is not None and "جني" in lv["rule_why"],
      "٧ ليلاً: يومُ التنبيه يبقى من العيّنات وما بعده من شموع المصدر اليومية — فالقفزةُ (‏2.5) التي فاتت العيّناتِ تُحسب جنياً",
      str(lv["path"][-3:]) + f" · {lv['rule_why']}")

# ٨ (‏D1017) المسحُ الواسع: أنشطُ الرموز بطلبٍ واحدٍ لكلّ رمز، ومحجَّمٌ بما بقي من حصّة اليوم (‏75٪) — والماضي يكمل للأربعين ثمّ للواسع أخفّ
WIDE = [f"W{i:03d}" for i in range(60)] + ["AAPL"]
STATE["calls"] = 0
OC.chain = fake_chain


async def fake_wide(n=400):
    return WIDE
U.wide_list = fake_wide
UT.used = lambda p: 7500 - 25          # الحدّ ‎10,000‎ × ‎75٪‎ = ‎7,500‎ ⇒ يتّسع لخمسةٍ وعشرين طلباً
UT.limit_for = lambda p: 10_000
d = U.load(); d["alerts"] = []; U.save(d)
rw = asyncio.run(U.run(wide=True))
wa = [x for x in U.load()["alerts"] if x.get("scope") == "wide"]
UT.used = lambda p: 0
d = U.load(); d["bf"] = {"done": [], "found": 0, "calls": 0}; U.save(d)
seen_exp = []


async def fake_chain3(sym, t=None):
    seen_exp.append(sym)
    return await fake_chain2(sym, t)
OC.chain = fake_chain3
U.CORE[:] = ["C1", "C2"]
rb = asyncio.run(U.backfill(budget=10_000))
order = list(dict.fromkeys(seen_exp))
check(rw.get("calls") == 25 and len(wa) == 25 and all(x["contract"].startswith("W") for x in wa) and U.view()["scope"]["wide"] == 25
      and order[:2] == ["C1", "C2"] and len(order) == 63 and rb["done"] == 63,
      "٨ ‏D1017 المسحُ الواسع: طلبٌ واحدٌ لكلّ رمزٍ محجَّمٌ بما بقي من ‎75٪‎ من حصّة اليوم (25 طلباً لا 61)، والماضي يبدأ بالأربعين ثمّ يكمل الواسع",
      f"{rw} · واسع {len(wa)} · ترتيب {order[:3]}… {len(order)} · {rb}")

sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
check('id="uoa_night_boot"' in sch and 'add_job(job_uoa_night, CronTrigger(hour=1, minute=20)' in sch and '.get("state") == "open":\n            return\n        from app.services import uoa' in sch,
      "٩ ‏D1016 الماضي يُملأ ليلاً وبعد الإقلاع أيضاً (لا ينتظر ليلة)، ولا يعمل والجلسةُ مفتوحة — حصّتُها للرصد الحيّ")

# ١٠ (‏D1022) محاكاةُ الأهداف بلا انحياز: «بلا وقف» لا يُحسب فيه المحسومُ وحده (ما بلغ الهدفَ فقط) — بل الكلُّ والقائمُ بسعره الآن
win_one = {"entry": 1.0, "expiry": "2099-01-01", "path": [["d1", 1.6, 1.0, 1.5]]}            # بلغ +50٪
lose_open = {"entry": 1.0, "expiry": "2099-01-01", "path": [["d1", 1.1, 0.2, 0.3]]}           # هبط 70٪ ولم يُغلق بلا وقف
gx = {(c["tp"], c["sl"]): c for c in U.stats([dict(win_one, type="call", symbol="A"), dict(lose_open, type="call", symbol="B")])["all"]["grid"]}
c = gx[(50, None)]
check(c["n"] == 1 and c["win"] == 100.0 and c["n_all"] == 2 and c["win_all"] == 50.0 and c["avg_all"] < 0,
      "١٠ ‏D1022 محاكاةُ الأهداف على الكلّ: بلا وقفٍ لا يُعطى فوزاً 100٪ لأنّ خاسرَه لم يُغلق — القائمُ يُحسب بسعره الآن (‏50٪ فوزاً ومتوسّطٌ سالب)",
      json.dumps(c, ensure_ascii=False))

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)
