#!/usr/bin/env python3
"""حارسُ D779 — التداولُ الآليُّ يشتري من «عقود الخيارات» (2026-11-20).

قال المالك: «خلِّ التداولَ الآليَّ يشتري من عقود الخيارات». فالصيدُ الآليُّ يقرأ دفترَ التوصيات القائمة نفسَه الذي يراه المالك في «عقود الخيارات»
(دفترُ ميزانية العقد عند صقر، وإلا أكبرُ دفترٍ دونها)، الأعلى درجةً أوّلاً؛ ولا فحصَ لـ«قائمة صقر» في الخلفية بعد اليوم (لا قارئَ لها)؛ والدفترُ
اليوميُّ يشمل ميزانيةَ صقر وإن لم يفتحها المالك.

    python3 scripts/audit/saqr_d779.py
"""
import asyncio, os, pathlib, sys, tempfile   # noqa: E401
_SB = tempfile.mkdtemp()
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


from app.services import saqr_trader as SQ   # noqa: E402
from app.services import option_picks as OP   # noqa: E402


def rec(sym, typ="call", score=60.0, strike=10.0):
    return {"contract": f"{sym}271217{'C' if typ == 'call' else 'P'}000{int(strike * 1000):05d}", "symbol": sym, "name": sym, "type": typ, "strike": strike,
            "expiry": "2027-12-17", "t": 1, "opened": "2026-11-18", "target": 15.0, "target_label": "قمّة السنة",
            "card": {"score": score, "delta": 0.6, "iv": 40.0, "reasons": [f"سببُ {sym}"]}}


# ١ أيُّ دفتر: ميزانيةُ العقد نفسُها، وإلا أكبرُ دفترٍ دونها، ولا شيءَ إن لم يكن دونها دفتر — والأعلى درجةً أوّلاً
OP.book_save(100, {"open": [rec("AAA", score=50)], "closed": []})
OP.book_save(150, {"open": [rec("LOW", score=40), rec("TOP", score=80), rec("PUT", "put", score=95)], "closed": []})
b150, r150 = SQ.book_for(150)
b200, _ = SQ.book_for(200)
b120, _ = SQ.book_for(120)
b50, r50 = SQ.book_for(50)
check(b150 == 150 and [r["symbol"] for r in r150] == ["PUT", "TOP", "LOW"] and b200 == 150 and b120 == 100 and b50 is None and r50 == [],
      "١ التداولُ الآليُّ يقرأ دفترَ «عقود الخيارات» لميزانية العقد (150 ⇐ 150 · 200 ⇐ 150 · 120 ⇐ 100 · 50 ⇐ لا دفتر) — والأعلى درجةً أوّلاً",
      f"{b150} {b200} {b120} {b50}")

# ٢ الشراء: الأعلى درجةً، والشراءُ وحده يتخطّى البيع، وما في المحفظة لا يُكرَّر — بعرضه الحيّ وبوقف المالك وجنيه، وسببُه من التوصية
Q = {"ask": 1.20}


async def fake_q(c):
    from app.services.options_chain import parse_option
    return {"o": parse_option(c), "t": 1, "dte": 392, "ask": Q["ask"], "bid": Q["ask"] - 0.05, "live": True, "price": 12.0, "name": "X"}
SQ.contract_quote = fake_q
# ‏D832: بابُ صقر الواحد (فرصُ اليوم · «يوافق» كاملةً لحظةَ الشراء · قراءتُه الأخيرة · حدُّ النجاح) يُختبر في saqr_auto_d832 — ويُفتح هنا
# ليبقى هذا الحارسُ على ما وُضع له (الدفترُ والترتيبُ والاتّجاهُ والوقفُ والجني)
from app.services import saqr_council as _CN   # noqa: E402

# ‏D908 (المالك 2026-12-03: «تداولٌ خوارزميّ… الأساسُ أوّلاً ثمّ دحم وستوكاستيك RSI وRSI مع الدايفرجنس»): الدخولُ الآليُّ صار يمرّ ببابي الأساس
# والخوارزمية قبل حكم صقر — ففرصُ هذا الحارس تحمل اتّفاقاً «قويّاً» وأساساً مجتازاً، وشارتُ العقد محايدٌ بلا شبكة (يحرسها ‏saqr_algo_d908)
from app.services import saqr_algo as _AL   # noqa: E402
ALGO_OK = {"algo": {"grade": "strong", "grade_ar": "قويّة", "agree": 2, "oppose": 0, "auto": True,
                    "votes": [{"key": "d7m", "name": "دحم", "v": "agree", "say": "ارتدادٌ من الدعم"},
                              {"key": "stoch", "name": "ستوكاستيك RSI", "v": "agree", "say": "تقاطعٌ صاعد من 22"},
                              {"key": "rsi", "name": "RSI والتباعد", "v": "neutral", "say": "RSI 48"}]}, "fund": 80.0}


async def _kv(contract, momentum=False):
    return {"key": "contract", "name": "شارتُ العقد", "v": "neutral", "say": "سعرُ العقد في منتصف مداه — يوميّ", "frame": "يوميّ"}
_AL.contract_chart = _kv
_CN.opportunities = lambda m, **k: {s: {"symbol": s, "side": ("short" if s in ("PUT",) else "long"), "tr": {}, "close": 10.0, **ALGO_OK} for s in ("AAA", "LOW", "TOP", "PUT")}


async def _ctx(market):
    return {}


async def _ok(market, cands, ctx=None):
    bd = {"verdict": "يوافق", "score": 82, "veto": False, "oks": 6, "warns": 0, "members": [], "veto_why": []}
    return {c["symbol"]: {"bd": bd, "lk": {"decision": "شراء" if c["side"] == "long" else "بيع", "confidence": "متوسطة", "link": "قراءةٌ تربط الشواهد."},
                          "why": None} for c in cands}
_CN.context, _CN.confirm = _ctx, _ok
st = SQ.fresh(capital=1000)
SQ.apply_settings(st, {"auto": True, "sides": "calls", "per_trade": 150, "opt_stop": 40, "take_x": 2})
p1 = asyncio.run(SQ._hunt(st, SQ._now()))
held1 = sorted(p["symbol"] for p in st["positions"])              # ‏D977: الدورةُ الواحدة تملأ المقاعد — ‏TOP ثمّ ‏LOW معاً
p2 = asyncio.run(SQ._hunt(st, SQ._now()))
st2 = SQ.fresh(capital=1000)
SQ.apply_settings(st2, {"auto": True, "sides": "both", "per_trade": 150})
p3 = asyncio.run(SQ._hunt(st2, SQ._now()))
check(p1 and p1["symbol"] == "TOP" and p1["entry_px"] == 1.2 and p1["stop"] == round(1.2 * 0.6, 4) and p1["take_x"] == 2 and "من «عقود الخيارات»" in p1["why"][0]
      and "سببُ TOP" in p1["why"] and held1 == ["LOW", "TOP"] and p2 is None and len(st["positions"]) == 2 and p3 and p3["symbol"] == "PUT",
      "٢ يشتري الأعلى درجةً (‏TOP) أوّلاً ثمّ ‏LOW في الدورة نفسِها (‏D977)، و«الشراءُ وحده» يتخطّى البيعَ الأعلى، ولا يكرّر سهماً في المحفظة "
      "— بعرضه الحيّ ووقف المالك وجنيه، وسببُه من التوصية نفسِها",
      f"{p1 and p1['symbol']} · {held1} · {p2 and p2['symbol']} · {p3 and p3['symbol']}")

# ٣ لا فحصَ للقائمة في الخلفية، والدفترُ اليوميُّ يشمل ميزانيةَ صقر
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
job = sch[sch.index("async def job_option_book("):sch.index("async def job_saqr_cycle(")]
check("SL.kick(" not in src and "SL.kick_track(" not in src and 'SQ.cfg(SQ.load(SQ.trial())).get("per_trade")' in job and "set(OP.book_budgets() or [150])" in job,
      "٣ لا فحصَ لـ«قائمة صقر» في الخلفية (لا قارئَ لها — حِملٌ بلا فائدة)، ودفترُ «عقود الخيارات» اليوميُّ يشمل ميزانيةَ العقد عند صقر")

print("\nالنتيجة:", "نظيف ✔" if not fail else "فشل ✘")
sys.exit(fail)
