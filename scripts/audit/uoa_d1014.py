#!/usr/bin/env python3
"""حارسُ D1014 — الصفقاتُ غيرُ الاعتيادية: رصدٌ ومتابعةٌ بمقياسين صادقين (الذروةُ والمحقَّقُ بقاعدةٍ معلنة).

المالك 2026-12-11 (بلوحة منافسٍ تعدّ «وصلت 40٪ · 100٪ · أعلى ربح 6,844٪»): «وجدتُها بسيطةً جدّاً ونحن لدينا كلُّ القوّة».

  ١ شرطُ التنبيه: حجمٌ ≥500 وفوق ضعفَي الاهتمام المفتوح، ومالٌ ≥50 ألفاً، وعرضٌ ≥5 سنتات — وما دونه لا يُنبَّه
  ٢ عقدُ ORCL ‎102C‎ بأرقامه المقيسة على الخادم (1.51 ← 3.05 ← 0.36 ← 0.04): الذروةُ ‎+102٪‎ تُعدّ «وصل 100٪» كلوحة المنافس، والقاعدةُ
    المعلنةُ تحسمه ‎+50٪‎ أوّلَ ما يُبلغ — وعقدٌ لم تُرصد قفزتُه يُحسم يومَ انتهائه بخسارته الحقيقية
  ٣ دورتان حقيقيتان على سلسلةٍ مزيّفة: الأولى ترصد ولا تكرّر، والثانيةُ تحدّث الذروةَ وتحسم بالقاعدة، وما انقضى أجلُه يُغلق «منتهية»
  ٤ لوحةُ النتائج: مستوياتُ الذروة، ونسبةُ النجاح ومتوسّطُ المحقَّق بالقاعدة — للكلّ وللشراء والبيع وللشركات والصناديق

    python3 scripts/audit/uoa_d1014.py
"""
import asyncio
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

# ٢
a = {"contract": "ORCL261211C00102000", "symbol": "ORCL", "type": "call", "entry": 1.51, "peak": 1.51, "status": "مستمرة", "expiry": "2026-12-11"}
for bid, last, exp in ((1.68, 1.68, False), (3.0, 3.05, False), (0.36, 0.36, False), (0.03, 0.04, True)):
    U.step(a, bid, last, exp)
b = {"contract": "Y", "symbol": "ORCL", "type": "call", "entry": 1.51, "peak": 1.51, "status": "مستمرة", "expiry": "2026-12-11"}
for bid, last, exp in ((1.68, 1.68, False), (0.36, 0.36, False), (0.03, 0.04, True)):
    U.step(b, bid, last, exp)
check(a["peak_pct"] >= 100 and a["rule_pct"] == 50.0 and "جنيٌ" in a["rule_why"] and a["status"] == "منتهية"
      and b["rule_pct"] == -76.2 and "وقفٌ" in b["rule_why"],
      "٢ ORCL ‎102C‎ بأرقامه المقيسة: الذروةُ ‎≥+100٪‎ (كلوحة المنافس) والقاعدةُ تحسمه ‎+50٪‎ أوّلَ ما يُبلغ؛ وبلا قفزةٍ مرصودةٍ يُحسم بوقفه بسعر العيّنة (‎−76٪‎) لا بـ‎−35٪‎",
      f"ذروة {a['peak_pct']}٪ · قاعدة {a['rule_pct']}٪ ({a['rule_why']}) · الثاني {b['rule_pct']}٪ ({b['rule_why']})")

# ٣ دورتان على سلسلةٍ مزيّفة
from app.services import options_chain as OC  # noqa: E402
STATE = {"bid": 1.6, "today": None}


async def fake_chain(sym, t=None):
    if t is None:
        return {"price": 99.0, "expirations": [{"date": "2099-12-31", "t": 1, "dte": 3}]}
    return {"price": 99.0, "calls": [{"contract": f"{sym}C", "strike": 100, "volume": 4826, "oi": 900, "last": STATE["bid"], "ask": 1.7, "bid": STATE["bid"]}],
            "puts": []}
OC.chain = fake_chain
asyncio.run(U.run(["ORCL", "NVDA"]))
n1 = len(U.load()["alerts"])
asyncio.run(U.run(["ORCL", "NVDA"]))
n2 = len(U.load()["alerts"])
STATE["bid"] = 2.6
asyncio.run(U.run(["ORCL", "NVDA"]))
al = U.load()["alerts"]
d = U.load()
d["alerts"].append({"contract": "OLDC", "symbol": "ZZZ", "type": "put", "entry": 1.0, "peak": 1.2, "peak_pct": 20.0, "cur": 0.1, "status": "مستمرة",
                    "expiry": "2020-01-17", "t": 9, "date": "2020-01-10", "at": "2020-01-10T15:00:00+00:00"})
U.save(d)
asyncio.run(U.run(["ORCL"]))
old = next(x for x in U.load()["alerts"] if x["contract"] == "OLDC")
check(n1 == 2 and n2 == 2 and all(x["rule_pct"] == 50.0 and x["peak_pct"] >= 50 for x in al) and old["status"] == "منتهية" and old["rule_pct"] == -90.0 and "وقفٌ" in old["rule_why"],
      "٣ دورتان حقيقيتان: الأولى ترصد ولا تكرّر في اليوم، والثالثةُ تحدّث الذروةَ وتحسم بالقاعدة، وما انقضى أجلُه يُغلق «منتهية» بآخر عيّنة",
      f"رصد {n1} ثمّ {n2} · {[ (x['contract'], x['peak_pct'], x['rule_pct']) for x in al]} · القديم {old['status']} {old['rule_pct']}")

# ٤ لوحةُ النتائج
s = U.stats(U.load()["alerts"] + [a, b])
check(s["all"]["n"] == 5 and s["all"]["peak"]["100"] == 1 and s["all"]["peak"]["40"] == 3 and s["all"]["rule_n"] == 5 and s["all"]["rule_win"] == 60.0
      and s["put"]["n"] == 1 and s["etf"]["n"] == 0 and s["company"]["n"] == 5 and s["all"]["max_peak"] >= 100,
      "٤ لوحةُ النتائج: مستوياتُ الذروة (كالمنافس) ونسبةُ النجاح ومتوسّطُ المحقَّق بالقاعدة — للكلّ وللشراء والبيع وللشركات والصناديق",
      str({k: s["all"][k] for k in ("n", "peak", "rule_n", "rule_win", "rule_avg", "max_peak")}))

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)
