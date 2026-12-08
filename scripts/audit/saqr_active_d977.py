#!/usr/bin/env python3
"""حارسُ D977 — صقر الأمريكيّ يملأ مقاعدَ ميزانيته بالفرص القويّة بدلَ الخمول.

المالك 2026-12-08: «حدّدتُ 150 يعرض لي واحدة، 300 اثنتين، 450 ثلاثاً… الخمولُ يسكن صقر — أريده نشاطاً متفاعلاً بالفرص القويّة».
قِيس على الخادم (deliver_saqr_us_probe): مسحُ الرسم 27 فرصةً، منها 21 «اكتمال/قويّة»؛ والموافَقُ عليها كاملاً 5؛ ودفترُ العقود توصيةٌ واحدة
(تُراجَع مرّةً في اليوم) وليست منها — فلا شراء. وكانت الدورةُ تشتري واحدةً ثمّ تقف.

  ١ الفرصُ الواسعة: «يوافق» تدخل كما كانت، و«يوافق بتحفّظ» تدخل متى اكتملت الخوارزمية («اكتمال/قويّة»)؛ والنقضُ والقراءةُ المعاكسة
    والتحفّظُ بخوارزميةٍ ناقصة لا تدخل — والصارمُ (بلا wide) كما كان
  ٢ حدُّ اليوم يتّسع للمقاعد: ميزانيةٌ لعشرة مقاعد لا يحبسها حدُّ الوضع (3)
  ٣ دورةٌ واحدة تملأ المقاعدَ الشاغرة كلَّها (150$ للصفقة و450$ ⇒ ثلاثُ صفقات) — لا واحدةً ثمّ تقف — ولا يتجاوز النقدَ ولا المقاعد
  ٤ والدفترُ يُجدَّد في الجلسة إن قلّت توصياتُه عن المقاعد (مرّةً في الساعة على الأكثر)، ودفترُ العقود يأخذ الفرصَ الواسعة

    python3 scripts/audit/saqr_active_d977.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d977_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ.setdefault("JWT_SECRET", "d977-local-only-0123456789abcdef0123")
os.environ.setdefault("APP_PASSWORD", "pw-d977")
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

AUTO = {"auto": True, "grade": "full", "grade_ar": "اكتمال", "agree": 3}
HALF = {"auto": False, "grade": "medium", "grade_ar": "متوسّطة", "agree": 2}


def item(sym, verdict, algo, veto=False, link="شراء", side="long"):
    return {"symbol": sym, "side": side, "council": {"verdict": verdict, "veto": veto}, "link": {"decision": link} if link else {},
            "algo": algo, "tr": {}, "setup": "x", "close": 10}


ITEMS = [item("FULL", "يوافق", AUTO), item("RES", "يوافق بتحفّظ", AUTO), item("RESHALF", "يوافق بتحفّظ", HALF),
         item("VETO", "يوافق بتحفّظ", AUTO, veto=True), item("OPP", "يوافق بتحفّظ", AUTO, link="بيع"), item("NO", "لا يوافق", AUTO)]
CS.fresh = lambda m: {"items": ITEMS}
strict, wide = set(CN.opportunities("us")), set(CN.opportunities("us", wide=True))
check(strict == {"FULL"} and wide == {"FULL", "RES"},
      "١ الواسعة: «يوافق» و«يوافق بتحفّظ» مع اكتمال الخوارزمية — لا النقضُ ولا المعاكسةُ ولا التحفّظُ بخوارزميةٍ ناقصة، والصارمُ كما كان",
      f"صارم {sorted(strict)} · واسع {sorted(wide)}")

st = T.fresh(450.0, market="us")
st["settings"] = {**(st.get("settings") or {}), "per_trade": 150, "auto": True}
pf = T.profile(st)
cap450 = T.day_cap(st, pf)
st10 = T.fresh(1500.0, market="us")
st10["settings"] = {**(st10.get("settings") or {}), "per_trade": 150}
cap1500 = T.day_cap(st10, T.profile(st10))
check(cap450 == max(int(pf["max_new"]), 3) and cap1500 == 10, "٢ حدُّ اليوم يتّسع لمقاعد الميزانية", f"450$ ⇒ {cap450} · 1500$ ⇒ {cap1500}")

# ٣ دورةٌ تملأ المقاعد
SYMS = ["AAA", "BBB", "CCC", "DDD", "EEE"]
CS.fresh = lambda m: {"items": [item(s, "يوافق بتحفّظ", AUTO) for s in SYMS]}
recs = [{"symbol": s, "type": "call", "contract": f"{s}270115C00010000", "strike": 10, "expiry": "2027-01-15", "t": 1,
         "card": {"score": 80 - i, "iv": 0.4, "delta": 0.5, "reasons": []}, "opened": "2026-12-08"} for i, s in enumerate(SYMS)]
T.book_for = lambda b: (150, list(recs))
refresh = {"n": 0}


async def op_run(b):
    refresh["n"] += 1
T.OP.run = op_run


async def quote(c):
    return {"live": True, "ask": 1.2, "bid": 1.1, "price": 10.0, "dte": 38}
T.contract_quote = quote
TEAM.odds = lambda *a, **k: {"p30": 55}


async def cchart(c, momentum=False):
    return {"v": "ok", "name": "رسمُ العقد", "say": "سليم"}
AL.contract_chart = cchart
AL.gate = lambda a: None
AL.line = lambda a: "الخوارزمية «اكتمال»"


async def ctx(m):
    return {}
CN.context = ctx


async def confirm(m, cands, c):
    return {x["symbol"]: {"bd": {"verdict": "يوافق", "score": 70, "oks": 5, "warns": 1}, "lk": {"decision": "شراء", "confidence": "عالية", "link": "—"}}
            for x in cands}
CN.confirm = confirm
CN.compact = lambda bd: bd
CN.lines = lambda bd: []
T.cooling = lambda st, s, now: False
st["day"] = {"new": 0}
now = datetime.now(timezone.utc)
asyncio.run(T._hunt(st, now))
n_pos = len(st["positions"])
check(n_pos == 3 and st["cash"] >= 0 and (st.get("hunt_meta") or {}).get("bought") == 3 and len({p["symbol"] for p in st["positions"]}) == 3,
      "٣ دورةٌ واحدة تملأ المقاعدَ الشاغرة كلَّها (450$ بـ150$ للصفقة ⇒ ثلاث) بلا تجاوزٍ للنقد ولا تكرارٍ للسهم",
      f"مراكز {n_pos} · نقد {st['cash']} · {st.get('hunt_meta')}")

# ٤ تجديدُ الدفتر حين يقلّ عن المقاعد — مرّةً في الساعة
st2 = T.fresh(450.0, market="us")
st2["settings"] = {**(st2.get("settings") or {}), "per_trade": 150, "auto": True}
st2["day"] = {"new": 0}
T.book_for = lambda b: (150, [])
refresh["n"] = 0
asyncio.run(T._hunt(st2, now))
asyncio.run(T._hunt(st2, now))
src_op = (ROOT / "backend/app/services/option_picks.py").read_text(encoding="utf-8")
check(refresh["n"] == 1 and st2.get("book_refresh") and 'CN.opportunities("us", wide=True)' in src_op,
      "٤ الدفترُ يُجدَّد في الجلسة حين يقلّ عن المقاعد (مرّةً في الساعة)، ودفترُ العقود يأخذ الفرصَ الواسعة", f"تجديدات {refresh['n']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
