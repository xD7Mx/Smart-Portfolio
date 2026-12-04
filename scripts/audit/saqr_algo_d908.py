#!/usr/bin/env python3
"""حارسُ D908 — خوارزميةُ صقر (المالك 2026-12-03: «التداولُ الآليّ يكون تداولاً خوارزمياً قوياً… أوّلاً تحليلٌ أساسيّ ثمّ تحليلٌ فنيّ، ويعتمد على
تحليل الشارت لجميع الأسهم الأمريكي والسعودي وشارتِ العقود أيضاً: مؤشّرُ دحم بالإضافة لستوكاستيك RSI المدمج بالإضافة إلى RSI المدمج مع الدايفرجنس —
وهكذا نتفوّق في (جودة الفرصة) وليس (فرصة الجودة)»).

  ١ كسورُ خطوط ترند RSI على الخادم نسخةُ الرسم بالحرف (‏rsiTrend.ts — تُترجم وتُشغَّل على السلسلة نفسِها)
  ٢ الأصواتُ الثلاثة: دحم بجهة فرصته · ستوكاستيك RSI بالتوقيت (ارتدادٌ وزخم) والأسبوعيُّ المنقلبُ يعاكس · RSI ‏20 بالتباعد وكسر الترند وعبور 50
  ٣ الاتّفاق: اكتمال (3) · قويّة (دحم وآخرُ بلا معارض) · ناقصة · متعارضة — وتعديلُ الجودة بها، والبابُ الآليُّ «اكتمال» أو «قويّة» وحدهما
  ٤ الأساسُ أوّلاً: السعوديُّ لا يُقرأ رسمُه دون حدّ الجودة المالية (وما لا درجةَ له لا يجتاز)، ومصدرٌ غائبٌ كلُّه لا يُسقط المسحَ بل يمنع الدخولَ الآليّ
  ٥ المسحُ يحمل الخوارزميةَ في بند الفرصة ويعدّل بها الجودة، والمتعارضُ تحت العتبة لا يُعرض — والتباعدُ صار شاهداً في صوت RSI (‏D857)
  ٦ شارتُ العقد: قفزةٌ تنقلب تعاكس، والقاعُ يوافق، والقليلُ غيرُ متوفّر — والمتعاكسُ يمنع شراءَه آليّاً
  ٧ الدخولُ الآليُّ في السوقين يمرّ بالبابين (الأساس · الخوارزمية) قبل شواهد صقر، والخروجُ بانقلاب الخوارزمية (مؤشّران يعاكسان) لمراكز صقر وحدها
  ٨ الإقلاع: مسحٌ حديثٌ قبل الخوارزمية يُعاد مرّةً — فلا يرفض الدخولُ الآليُّ كلَّ فرصةٍ حتى إغلاق الغد

    python3 scripts/audit/saqr_algo_d908.py
"""
import asyncio
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d908_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import chart_tech as T  # noqa: E402
from app.services import saqr_algo as AL  # noqa: E402

# ── ١ كسورُ ترند RSI = نسخةُ الرسم ─────────────────────────────────────────────────────────────────
random.seed(908)
series = []
v = 50.0
for i in range(400):
    v = max(5.0, min(95.0, v + random.uniform(-6, 6) + (50 - v) * 0.05))
    series.append(round(v, 3))
series[30] = None
py = T.rsi_breaks(series, 5, 3)
esb = ROOT / "frontend/node_modules/.bin/esbuild"
node = shutil.which("node")
js_out = None
if esb.exists() and node:
    tmp = pathlib.Path(_SB)
    entry = tmp / "entry.ts"
    entry.write_text(f'import {{ rsiTrend }} from "{(ROOT / "frontend/src/lib/rsiTrend.ts").as_posix()}";\n'
                     f'const r = {json.dumps(series)};\nconst o = rsiTrend(r as any, 5, 3);\nconsole.log(JSON.stringify(o.breaks));\n', encoding="utf-8")
    b = subprocess.run([str(esb), str(entry), "--bundle", "--platform=node", "--format=cjs", "--log-level=error", f"--outfile={tmp / 'o.cjs'}"],
                       capture_output=True, text=True, cwd=str(ROOT / "frontend"))
    if b.returncode == 0:
        r = subprocess.run([node, str(tmp / "o.cjs")], capture_output=True, text=True)
        try:
            js_out = sorted(json.loads(r.stdout.strip().splitlines()[-1]), key=lambda x: x["index"])
        except Exception:                                         # noqa: BLE001
            js_out = None
check(js_out is not None and len(py) >= 2 and [(x["index"], x["up"]) for x in py] == [(x["index"], x["up"]) for x in js_out],
      "١ كسورُ خطوط ترند RSI على الخادم هي كسورُ الرسم نفسِه (‏rsiTrend.ts مترجَماً ومشغَّلاً على السلسلة ذاتها)",
      f"خادم {[(x['index'], x['up']) for x in py][:6]} · رسم {[(x['index'], x['up']) for x in (js_out or [])][:6]}")

# ── ٢ الأصوات ─────────────────────────────────────────────────────────────────────────────────────
RD_L = {"setup": "ارتدادٌ من الدعم", "side": "long", "zone": "الدعم", "trend": {"word": "صاعد"}, "liq": {"word": "داخلة"}}
RD_S = {"setup": "رفضٌ من المقاومة", "side": "short", "zone": "المقاومة", "trend": {"word": "هابط"}, "liq": {"word": "خارجة"}}
d7 = [AL.d7m_vote(RD_L, "long")["v"], AL.d7m_vote(RD_S, "long")["v"], AL.d7m_vote({"setup": None}, "long")["v"], AL.d7m_vote(None, "short")["v"]]
F = lambda k, d, k1, d1: {"k": k, "d": d, "k1": k1, "d1": d1}   # noqa: E731
st = {
    "oversold": AL.stoch_vote(F(12, 18, 10, 16), None, "long")["v"],
    "upx": AL.stoch_vote(F(31, 27, 24, 28), None, "long")["v"],
    "ob_turn": AL.stoch_vote(F(88, 92, 95, 93), None, "long")["v"],
    "mid": AL.stoch_vote(F(62, 60, 58, 57), None, "long")["v"],
    "short_ob": AL.stoch_vote(F(91, 88, 93, 89), None, "short")["v"],
    "wk_turn": AL.stoch_vote(F(12, 18, 10, 16), F(90, 93, 95, 94), "long")["v"],
    "mom": AL.stoch_vote(F(72, 65, 66, 63), None, "long", "اختراقُ المقاومة")["v"],
    "mom_x": AL.stoch_vote(F(78, 84, 90, 86), None, "long", "اختراقُ المقاومة")["v"],
    "na": AL.stoch_vote(F(None, None, None, None), None, "long")["v"],
}
check(d7 == ["agree", "oppose", "neutral", "neutral"]
      and st == {"oversold": "agree", "upx": "agree", "ob_turn": "oppose", "mid": "neutral", "short_ob": "agree", "wk_turn": "oppose",
                 "mom": "agree", "mom_x": "oppose", "na": "na"},
      "٢ دحم يوافق بجهة فرصته ويعاكس بعكسها · ستوكاستيك RSI: التشبّعُ والتقاطعُ من القاع يوافقان والتشبّعُ المنقلبُ يعاكس، والأسبوعيُّ المنقلبُ يعاكس، "
      "وللاختراق زخمٌ فوق 50 — وما لا قيمةَ له غيرُ متوفّر", json.dumps({"d7m": d7, **st}, ensure_ascii=False))


def bars_of(closes):
    from datetime import date, timedelta
    out, dd = [], date(2023, 1, 2)
    for i, c in enumerate(closes):
        while dd.weekday() >= 5:
            dd += timedelta(days=1)
        o = closes[i - 1] if i else c
        out.append({"date": dd.isoformat(), "open": o, "high": max(o, c) + 0.5, "low": min(o, c) - 0.5, "close": c, "volume": 1e6})
        dd += timedelta(days=1)
    return out


# تباعدٌ إيجابيّ (عينةُ ‏D857 نفسُها): قاعُ السعر أدنى وقاعُ RSI أعلى
closes = [100 - i * 0.5 for i in range(40)] + [80 + i * 0.8 for i in range(15)] + [92 - i * 1.0 for i in range(18)] + [74 + i * 0.3 for i in range(15)]
DIV = bars_of(closes)
rl, rs = AL.rsi_vote(DIV, "long"), AL.rsi_vote(DIV, "short")
few = AL.rsi_vote(DIV[:20], "long")
check(T.recent_divergence(DIV) and T.recent_divergence(DIV)["kind"] == "bull" and rl["v"] == "agree" and "تباعدٌ إيجابيّ" in rl["say"]
      and rs["v"] == "oppose" and few["v"] == "na",
      "٢ب RSI ‏20: التباعدُ الإيجابيّ يوافق الشراءَ ويعاكس البيع، والقليلُ غيرُ متوفّر", f"{rl['v']}: {rl['say']} · {rs['v']} · {few['v']}")

# ── ٣ الاتّفاق والباب ─────────────────────────────────────────────────────────────────────────────
V = lambda *vs: [{"key": k, "name": AL.NAMES[k], "v": x, "say": "—"} for k, x in zip(("d7m", "stoch", "rsi"), vs)]   # noqa: E731
g = {name: AL.grade_of(V(*vs)) for name, vs in {
    "3": ("agree", "agree", "agree"), "2": ("agree", "agree", "neutral"), "2na": ("agree", "na", "agree"), "1": ("agree", "neutral", "neutral"),
    "noD7": ("neutral", "agree", "agree"), "opp": ("agree", "agree", "oppose")}.items()}
fake = lambda gr: {"grade": gr, "grade_ar": AL.GRADES[gr], "agree": 2, "oppose": 1 if gr == "against" else 0, "auto": gr in AL.AUTO_OK,   # noqa: E731
                   "votes": V("agree", "agree", "oppose" if gr == "against" else "neutral")}
gates = {gr: AL.gate(fake(gr)) for gr in AL.GRADES}
check(g == {"3": "full", "2": "strong", "2na": "strong", "1": "weak", "noD7": "weak", "opp": "against"}
      and AL.ADJ == {"full": 8, "strong": 3, "weak": -5, "against": -12} and gates["full"] is None and gates["strong"] is None
      and "ناقصة" in gates["weak"] and "يعاكس" in gates["against"] and "غيرُ متوفّرة" in AL.gate(None),
      "٣ الاتّفاق: الثلاثة «اكتمال» · دحم وآخرُ بلا معارض «قويّة» · بلا دحم أو وحده «ناقصة» · معارضٌ واحد «متعارضة» — والدخولُ الآليّ للأوليين وحدهما",
      json.dumps({"g": g, "gates": {k: (v or "")[:30] for k, v in gates.items()}}, ensure_ascii=False))

# ── ٤ الأساسُ أوّلاً + ٥ المسح ─────────────────────────────────────────────────────────────────────
from app.services import chart_scan as CS  # noqa: E402

READ = []
FUND = {"1111": 82.0, "2222": 64.0, "3333": 41.0}               # 4444 بلا درجة


async def fake_rows(m):
    return [{"name": s, "close": 10} for s in ("1111", "2222", "3333", "4444")]


async def fake_uni(m, rows):
    return {r["name"]: r for r in rows}


async def fake_deep(s, m, ses=None):
    READ.append(s)
    rd = {"setup": "ارتدادٌ من الدعم", "side": "long", "quality": 60, "horizon": "شهران", "horizon_n": 2, "entry": [9, 10], "target": 12, "stop": 8.5,
          "rr": 2.0, "zone": "الدعم", "where": "في منطقة الدعم", "close": 10.0, "trend": {"word": "صاعد", "level": "قويّ", "strength": 70, "side": "up"},
          "liq": {"side": "up", "word": "داخلة", "level": "", "strength": 60}, "k": 15, "rsi": 45, "zones": [{"name": "الدعم", "lo": 9, "hi": 10}] * 3,
          "reasons": ["…"]}
    return rd, bars_of([10.0 + 0.01 * (i % 7) for i in range(80)])


GRADE_OF = {"1111": "full", "2222": "against"}


def fake_eval(bars, saudi=False, rd=None, side=None):
    gr = GRADE_OF.get(READ[-1], "strong")
    return {"side": "long", "votes": V("agree", "agree", "oppose" if gr == "against" else "agree"), "agree": 2, "oppose": int(gr == "against"),
            "grade": gr, "grade_ar": AL.GRADES[gr], "adj": AL.ADJ[gr], "auto": gr in AL.AUTO_OK}


async def fake_review(m, items, kept, ai=True):
    return items, []
saved = {}
o = (CS.market_rows, CS.universe, CS.deep, CS.review, CS.fin_scores, CS.save, AL.evaluate, CS.pre_score)
CS.market_rows, CS.universe, CS.deep, CS.review, CS.save = fake_rows, fake_uni, fake_deep, fake_review, lambda m, d: saved.update({m: d})
AL.evaluate = fake_eval
CS.pre_score = lambda r, side="long": 10.0
CS.fin_scores = lambda: dict(FUND)
asyncio.run(CS.scan("sa", ai=False))
d1 = saved.get("sa") or {}
read1, items1 = sorted(READ), {x["symbol"]: x for x in d1.get("items") or []}
READ.clear()
saved.clear()
CS.fin_scores = lambda: {}
asyncio.run(CS.scan("sa", ai=False))
d2 = saved.get("sa") or {}
read2 = sorted(READ)
CS.market_rows, CS.universe, CS.deep, CS.review, CS.fin_scores, CS.save, AL.evaluate, CS.pre_score = o
check(read1 == ["1111", "2222"] and d1.get("fund") == {"all": 4, "pass": 2, "min": AL.FIN_MIN, "src": True}
      and read2 == ["1111", "2222", "3333", "4444"] and (d2.get("fund") or {}).get("src") is False,
      "٤ الأساسُ أوّلاً: السعوديُّ لا يُقرأ رسمُه دون حدّ الجودة المالية وما لا درجةَ له لا يجتاز — وغيابُ المصدر كلِّه لا يُسقط المسح",
      f"قُرئ {read1} · {d1.get('fund')} · بلا مصدر {read2}")
i1 = items1.get("1111") or {}
check(i1.get("quality") == 68 and (i1.get("algo") or {}).get("grade") == "full" and i1.get("fund") == 82.0 and "2222" not in items1
      and any("الخوارزمية «اكتمال»" in r for r in i1.get("reasons") or []),
      "٥ المسحُ يحمل الخوارزميةَ والأساسَ في بند الفرصة ويعدّل الجودةَ بالاتّفاق (اكتمال 60 ⇐ 68)، والمتعارضُ تحت العتبة لا يُعرض (60 − 12 = 48)",
      json.dumps({"q": i1.get("quality"), "algo": (i1.get("algo") or {}).get("grade"), "fund": i1.get("fund"), "shown": sorted(items1)}, ensure_ascii=False))
cs = (ROOT / "backend/app/services/chart_scan.py").read_text(encoding="utf-8")
check('r["quality"] + (5 if agree else -5)' not in cs and '"rsi_div": r.get("rsi_div")' in cs and "AL.evaluate(bars" in cs,
      "٥ب التباعدُ (‏D857) صار شاهداً في صوت «RSI والتباعد» — لا تعديلاً ثانياً للجودة يُحسب مرّتين، ويبقى في بند الفرصة بجهته")

# ── ٦ شارتُ العقد ─────────────────────────────────────────────────────────────────────────────────
random.seed(6)
base = [3.0]
for i in range(70):
    base.append(max(0.2, base[-1] * (1 + random.uniform(-0.04, 0.04))))
spike = base + [base[-1] * (1 + 0.09 * j) for j in range(1, 9)] + [base[-1] * 1.72 * (1 - 0.06 * j) for j in range(1, 3)]
bottom = base + [base[-1] * (1 - 0.07 * j) for j in range(1, 9)] + [base[-1] * 0.44 * (1 + 0.03 * j) for j in range(1, 3)]
kv = {"spike": AL.contract_vote(bars_of(spike))["v"], "spike_breakout": AL.contract_vote(bars_of(spike), momentum=True)["v"],
      "bottom": AL.contract_vote(bars_of(bottom))["v"], "few": AL.contract_vote(bars_of(base[:20]))["v"]}
check(kv == {"spike": "oppose", "spike_breakout": "neutral", "bottom": "agree", "few": "na"},
      "٦ شارتُ العقد: مطاردةُ قفزةٍ تعاكس الشراء (إلا لفرصة اختراقٍ يصعد فيها العقدُ بطبعه)، والقاعُ يوافق، والقليلُ «غيرُ متوفّر» لا يُحسب", json.dumps(kv))

# ── ٧ الدخولُ والخروج في السوقين ──────────────────────────────────────────────────────────────────
sq = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
sa = (ROOT / "backend/app/services/saqr_sa.py").read_text(encoding="utf-8")
hunt_us = sq[sq.index("async def _hunt("):sq.index("async def contract_quote(")]
hunt_sa = sa[sa.index("async def _hunt("):sa.index("def _reg_view(")]
check('AL.gate(x.get("algo"))' in hunt_us and "await AL.contract_chart(" in hunt_us and 'kv["v"] == "oppose"' in hunt_us
      and hunt_us.index('AL.gate(x.get("algo"))') < hunt_us.index("CN.confirm(") and hunt_us.index("AL.contract_chart(") < hunt_us.index("CN.confirm(")
      and 'AL.fund_gate(x.get("fund")) or AL.gate(x.get("algo"))' in hunt_sa and hunt_sa.index("AL.fund_gate(") < hunt_sa.index("CN.collect(")
      and "AL.line(" in hunt_us and "AL.line(" in hunt_sa,
      "٧ الدخولُ الآليّ: الأمريكيُّ بالخوارزمية ثمّ شارتِ العقد قبل حكم صقر، والسعوديُّ بالأساس ثمّ الخوارزمية قبل شواهده — وسطرُها في مبرّر الصفقة")
# الخروج: مركزٌ لصقر ينقلب عليه مؤشّران ⇐ «انقلبت الخوارزمية»؛ وأوامرُ المالك لا تُمسّ
from app.services import saqr_trader as SQ  # noqa: E402

FLIP = {"grade": "against", "grade_ar": "متعارضة", "agree": 0, "oppose": 2, "auto": False,
        "votes": V("neutral", "oppose", "oppose")}


async def of_sym(sym, market, side=None):
    return FLIP if side == "long" else {**FLIP, "oppose": 1, "votes": V("neutral", "oppose", "neutral")}
o2 = AL.of_symbol
AL.of_symbol = of_sym
e_long = asyncio.run(SQ.algo_exit({"symbol": "AAPL", "type": "call", "kind": "option"}, "us"))
e_put = asyncio.run(SQ.algo_exit({"symbol": "AAPL", "type": "put", "kind": "option"}, "us"))
AL.of_symbol = o2
rv_us = sq[sq.index("async def _review("):sq.index("async def algo_exit(")]
rv_sa = sa[sa.index("async def _review("):sa.index("def vp_exits(")]
check(e_long and e_long[0] == "algo" and "من 3" in e_long[1] and e_put is None and SQ.REASON_AR.get("algo") == "انقلبت الخوارزمية"
      and 'not p.get("owner") and not p.get("managed")' in rv_us and "await algo_exit(p, \"us\")" in rv_us
      and 'not p.get("owner") and not p.get("managed")' in rv_sa and "await SQ.algo_exit(p, \"sa\")" in rv_sa,
      "٧ب الخروج: مؤشّران يعاكسان مركزَ صقر ⇐ «انقلبت الخوارزمية» (والواحدُ لا يكفي)، في السوقين — وأوامرُ المالك ومراكزُه المُدارة بقواعدها هو",
      f"{e_long} · {e_put}")

# ── ٨ الإقلاع: مسحٌ قبل الخوارزمية يُعاد مرّةً ─────────────────────────────────────────────────────
import datetime as _dt  # noqa: E402

from app.scheduler import scheduler as SCH  # noqa: E402

now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
CNC = {"verdict": "يوافق", "veto": False}
CS.save("sa", {"market": "sa", "at": now_iso, "read": 120, "found": 1, "items": [{"symbol": "2222", "quality": 70, "council": CNC}]})
CS.save("us", {"market": "us", "at": now_iso, "read": 150, "found": 1, "items": [{"symbol": "NVDA", "quality": 70, "council": CNC,
                                                                                 "algo": {"grade": "full"}}]})
RUNS = []


async def rec_scan(m):
    RUNS.append(m)
o_job = SCH.job_chart_scan
SCH.job_chart_scan = rec_scan
asyncio.run(SCH.job_chart_scan_boot())
SCH.job_chart_scan = o_job
check(RUNS == ["sa"],
      "٨ الإقلاع: مسحٌ حديثٌ قبل الخوارزمية (فرصُه بلا أصواتها) يُعاد مرّةً فلا يرفض الدخولُ الآليُّ كلَّ فرصةٍ حتى إغلاق الغد — ومسحٌ بها لا يُعاد",
      f"أُعيد {RUNS}")

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
