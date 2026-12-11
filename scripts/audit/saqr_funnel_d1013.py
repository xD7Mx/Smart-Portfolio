#!/usr/bin/env python3
"""حارسُ D1013 — صقر الأمريكيّ لا يجمد حين يقصر دفترُ العقود: يشتقّ العقودَ من فرص اليوم الموافَق عليها نفسِها.

المالك 2026-12-11: «لماذا صقرٌ الأمريكيُّ لا يجعلني أربح… ليس العجزَ والكسلَ والخمولَ الذي هو فيه الآن».
قِيس على الخادم (orcl_d1013_probe): دفترُ ميزانية ‎200$‎ عقدٌ واحد (‏NIO بيعٌ لعام 2027 منذ 23 نوفمبر)، والإشارةُ الوحيدة «ليس في فرص اليوم
بموافقة صقر»، و36 فرصةً في المسح — ولا مركزَ ولا صفقةَ مغلقةً منذ 4 ديسمبر. فالدخولُ تقاطعُ الدفتر مع الفرص، والتقاطعُ فارغ.

  ١ الحالُ نفسُها: الدفترُ توصيةٌ واحدةٌ خارج الفرص وثلاثُ فرصٍ موافَقٌ عليها ⇒ يشتري من الفرص (أفضلُ عقدٍ حيٍّ ضمن الميزانية) ويملأ المقاعد
  ٢ والبواباتُ قائمة: فرصةٌ بخوارزميةٍ ناقصة لا تُفحص سلسلتُها، وفرصةٌ بلا عقدٍ صالحٍ تُكتب بسببها، وحكمُ صقر لحظةَ الشراء يمنع
  ٣ ومبرّرُ الصفقة يقول من أين جاءت، و«قراراتُ صقر» تعدّ ما اشتُقّ من الفرص

    python3 scripts/audit/saqr_funnel_d1013.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1013_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ.setdefault("JWT_SECRET", "d1013-local-only-0123456789abcdef012")
os.environ.setdefault("APP_PASSWORD", "pw-d1013")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import saqr_council as CN  # noqa: E402
from app.services import chart_scan as CS  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
from app.services import saqr_algo as AL  # noqa: E402
from app.services import saqr_team as TEAM  # noqa: E402
from app.services import option_advisor as AD  # noqa: E402

AUTO = {"auto": True, "grade": "full", "grade_ar": "اكتمال", "agree": 3}
HALF = {"auto": False, "grade": "weak", "grade_ar": "ناقصة", "agree": 1}


def item(sym, algo, score, side="long"):
    return {"symbol": sym, "name": sym, "side": side, "council": {"verdict": "يوافق", "veto": False, "score": score}, "link": {"decision": "شراء"},
            "algo": algo, "tr": {}, "setup": "ارتدادٌ من الدعم", "close": 50, "quality": 70}


def wire(items, book, bf, verdict="يوافق"):
    CS.fresh = lambda m, days=4: {"items": items}
    T.book_for = lambda b: (150, list(book))

    async def op_run(b):
        return None
    T.OP.run = op_run

    async def quote(c):
        return {"live": True, "ask": 1.2, "bid": 1.1, "price": 50.0, "dte": 30}
    T.contract_quote = quote
    TEAM.odds = lambda *a, **k: {"p30": 55}

    async def cchart(c, momentum=False):
        return {"v": "ok", "name": "رسمُ العقد", "say": "سليم"}
    AL.contract_chart = cchart
    AL.gate = lambda a: None if (a or {}).get("auto") else "الخوارزمية ناقصة"
    AL.line = lambda a: "الخوارزمية «اكتمال»"

    async def ctx(m):
        return {}
    CN.context = ctx

    async def adctx(s):
        return {}
    AD._context = adctx

    async def confirm(m, cands, c):
        return {x["symbol"]: {"bd": {"verdict": verdict, "score": 72, "oks": 5, "warns": 1}, "lk": {"decision": "شراء", "confidence": "عالية", "link": "—"}}
                if verdict == "يوافق" else {"why": "صقر يتحفّظ لحظةَ الشراء"} for x in cands}
    CN.confirm = confirm
    CN.compact = lambda bd: bd
    CN.lines = lambda bd: []
    T.cooling = lambda st, s, now: False
    T.best_for = bf


async def bf_ok(sym, call, budget, tr, ctx, pf=None):
    if sym == "NOK":
        return None, "لا عقدَ يستوفي قواعد صقر ضمن 150 دولار — أرخصُ عقدٍ صالح 310"
    return {"contract": f"{sym}270115C00050000", "type": "call" if call else "put", "strike": 50, "expiry": "2027-01-15", "t": 1, "score": 77,
            "iv": 0.42, "delta": 0.52, "target": 60, "target_label": "المقاومة", "name": sym, "pros": ["عرضٌ وطلبٌ حيّان"]}, ""

BOOK = [{"symbol": "NIO", "type": "put", "contract": "NIO271217P00003000", "strike": 3, "expiry": "2027-12-17", "t": 1,
         "card": {"score": 60, "iv": 0.6, "delta": -0.3, "reasons": []}, "opened": "2026-11-23"}]
now = datetime.now(timezone.utc)

# ١ الحالُ المقيسةُ على الخادم
st = T.fresh(450.0, market="us")
st["settings"] = {**(st.get("settings") or {}), "per_trade": 150, "auto": True}
st["day"] = {"new": 0}
wire([item("AAA", AUTO, 80), item("BBB", AUTO, 75), item("CCC", AUTO, 70)], BOOK, bf_ok)
asyncio.run(T._hunt(st, now))
pos = st["positions"]
meta = st.get("hunt_meta") or {}
check(len(pos) == 3 and {p["symbol"] for p in pos} == {"AAA", "BBB", "CCC"} and all(p["contract"].endswith("C00050000") for p in pos)
      and st["cash"] >= 0 and meta.get("from_opps", 0) >= 3 and "NIO" not in {p["symbol"] for p in pos},
      "١ دفترٌ بتوصيةٍ واحدةٍ خارج الفرص وثلاثُ فرصٍ موافَقٌ عليها ⇒ يشتري من الفرص ويملأ المقاعدَ الثلاثة بلا تجاوزٍ للنقد",
      f"مراكز {[p['symbol'] for p in pos]} · نقد {st['cash']} · {meta}")

# ٢ البواباتُ قائمة
st2 = T.fresh(450.0, market="us")
st2["settings"] = {**(st2.get("settings") or {}), "per_trade": 150, "auto": True}
st2["day"] = {"new": 0}
seen = []


async def bf_spy(sym, call, budget, tr, ctx, pf=None):
    seen.append(sym)
    return await bf_ok(sym, call, budget, tr, ctx, pf)
wire([item("HALF", HALF, 90), item("NOK", AUTO, 85), item("GOOD", AUTO, 60)], BOOK, bf_spy)
asyncio.run(T._hunt(st2, now))
sig = {s.get("sym"): s.get("why") for s in st2.get("signals") or []}
st3 = T.fresh(450.0, market="us")
st3["settings"] = {**(st3.get("settings") or {}), "per_trade": 150, "auto": True}
st3["day"] = {"new": 0}
wire([item("AAA", AUTO, 80)], BOOK, bf_ok, verdict="لا")
asyncio.run(T._hunt(st3, now))
check("HALF" not in seen and "ناقصة" in (sig.get("HALF") or "") and "أرخصُ عقدٍ صالح" in (sig.get("NOK") or "")
      and [p["symbol"] for p in st2["positions"]] == ["GOOD"] and not st3["positions"],
      "٢ البواباتُ قائمة: الخوارزميةُ الناقصةُ لا تُفحص سلسلتُها، والفرصةُ بلا عقدٍ صالحٍ تُكتب بسببها، وتحفّظُ صقر لحظةَ الشراء يمنع",
      f"فُحص {seen} · مراكز {[p['symbol'] for p in st2['positions']]} · الثالثة {len(st3['positions'])} · {sig}")

# ٣ المبرّرُ يقول المصدر
w0 = (pos[0].get("why") or [""])[0] if pos else ""
logs = " ".join(str(l.get("text")) for l in st.get("log") or [] if l.get("kind") == "buy")
check("من فرص اليوم مباشرةً" in w0 and "شراءٌ آليٌّ من فرص اليوم" in logs,
      "٣ مبرّرُ الصفقة وسجلُّها يقولان إنها من فرص اليوم مباشرةً (أفضلُ عقدٍ حيٍّ ضمن الميزانية)", w0[:90])

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)
