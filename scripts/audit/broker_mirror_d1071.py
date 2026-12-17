#!/usr/bin/env python3
"""حارسُ D1071 · D1072 — صقرُ الأمريكيّ يتداول في حساب IBKR التجريبيّ: حصّتُه وحصصُ المختبر (المالك 2026-12-16: «أضف حصصَ المختبر وابدأ البناء»).

  ١ شراءُ مسار التدفّق في محفظة صقر يُرسَل أمراً محدَّداً لليوم بعلامة ‏saqr:main وبالكميّة نفسِها — مرّةً واحدة
  ٢ متى نُفّذ: أمرا الخروج مودَعان بإلغاءٍ متبادلٍ يبقيان إلى يوم الانتهاء (الهدفُ ×4 على درجة العقد · والبيعُ بالسوق عند 15:45)
  ٣ متى نُفّذ أحدُهما: المركزُ مغلقٌ عند IBKR بسعره وعمولتيه وربحه — ومحفظةُ صقر كما هي لا تُمسّ
  ٤ ما لم يُنفَّذ في عشر دقائق يُلغى ويُقال؛ وما فات وقتُه (الإشارةُ أقدمُ من خمس دقائق) لا يُرسَل
  ٥ الإيقاف: إعدادُ ‏broker يوقف الإرسال، وخطآن في يومٍ يوقفانه آلياً — والتفعيلُ يُعيده
  ٦ المختبر: حصّتان من 800$ تشتريان الإشارةَ نفسَها بكميّة حصّة صقر (‏D1086)، والمتحرّكُ يُلغي أمرَي الخروج ويبيع بسعر الطلب متى تراجع عن القمّة بعد ×1.5
  ٧ لا يكسر الدورة: مطابقةٌ تتعطّل تُسجَّل ولا تُرفع، وكلُّ ذلك للأمريكيّ وحده
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1071_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings          # noqa: E402
from app.services import broker_ibkr as BK    # noqa: E402
from app.services import broker_mirror as BM  # noqa: E402
from app.services import saqr_trader as T     # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


class Fake:
    def __init__(self):
        self.placed, self.cancelled, self.fills, self.fail_next = [], [], [], 0

    async def place(self, o):
        if self.fail_next:
            self.fail_next -= 1
            return None, "رفضته IBKR"
        self.placed.append(o)
        return {"ref": o["ref"], "id": len(self.placed), "status": "PreSubmitted", "again": False}, None

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        return {"cancelled": 1}, None

    async def snapshot(self):
        return {"paper": True, "account": "DU•••67", "fills": list(self.fills), "orders": [], "history": []}, None


F = Fake()
BK.place, BK.cancel, BK.snapshot = F.place, F.cancel, F.snapshot
settings.IBKR_BRIDGE_TOKEN = "t0k"
T0 = datetime(2026, 12, 17, 15, 40, tzinfo=timezone.utc)


def new_state():
    st = T.load("us")
    st.update(cash=250.0, capital=250.0, positions=[], closed=[], settings={"fwd": True})
    return st


def position(st, opened=T0, ask=0.55, qty=1, expiry="2026-12-17"):
    k = {"contract": "QQQ261217P00627000", "symbol": "QQQ", "type": "put", "strike": 627.0, "expiry": expiry, "ask": ask, "bid": ask - 0.02,
         "price": 632.5, "dte": 0, "stop": 0.0, "take_x": 4.0}
    p = T.buy(st, k, qty, ["حارس"], src="fwd")
    p.update(auto=True, fwd=True, managed=True, opened=opened.isoformat())
    BM.mark_new(p)
    BM.lab_rows(st, p)
    return p


def run(st, now):
    asyncio.run(BM.sync(st, now))


# ١
st = new_state()
p = position(st)
eq0 = (st["cash"], len(st["positions"]))
run(st, T0 + timedelta(seconds=30))
main = [o for o in F.placed if o["ref"].startswith("saqr:main:")]
check(len(main) == 1 and main[0]["side"] == "BUY" and main[0]["kind"] == "LMT" and main[0]["lmt"] == 0.55 and main[0]["qty"] == 1
      and main[0].get("tif", "DAY") == "DAY" and main[0]["ref"] == f"saqr:main:{p['id']}:in" and main[0]["expiry"] == "20261217"
      and main[0]["right"] == "P" and p["bk"]["state"] == "sent",
      "١ شراءُ التدفّق أمرٌ محدَّدٌ لليوم بعلامة saqr:main وبالكميّة نفسِها", str(main[:1]))
run(st, T0 + timedelta(seconds=90))
check(len([o for o in F.placed if o["ref"].startswith("saqr:main:")]) == 1, "١ب لا يُرسَل مرّتين في الدورات التالية")

# ٢
F.fills.append({"ref": f"saqr:main:{p['id']}:in", "qty": 1, "px": 0.56, "fee": 0.65})
run(st, T0 + timedelta(minutes=2))
run(st, T0 + timedelta(minutes=3))
ex = [o for o in F.placed if o["ref"] in (f"saqr:main:{p['id']}:tp", f"saqr:main:{p['id']}:tx")]
tp = next((o for o in ex if o["ref"].endswith(":tp")), {})
tx = next((o for o in ex if o["ref"].endswith(":tx")), {})
check(p["bk"]["fill_px"] == 0.56 and tp.get("kind") == "LMT" and tp.get("lmt") == 2.24 and tp.get("tif") == "GTC" and tp.get("side") == "SELL"
      and tx.get("kind") == "MKT" and tx.get("gat") == "20261217 15:45:00 US/Eastern" and tx.get("tif") == "GTC"
      and tp.get("oca") == tx.get("oca") == f"saqr:main:{p['id']}:x" and p["bk"]["state"] == "exits",
      "٢ متى نُفّذ: الهدفُ ×4 (2.24) والبيعُ عند 15:45 مودَعان بإلغاءٍ متبادلٍ إلى يوم الانتهاء", f"{tp} · {tx}")
check(BM.tick(3.17) == 3.15 and BM.tick(2.237) == 2.24 and BM.tick(12.33) == 12.35, "٢ب السعرُ على درجة العقد (0.01 دون 3$ و0.05 فوقها)")

# ٣
F.fills.append({"ref": f"saqr:main:{p['id']}:tp", "qty": 1, "px": 2.24, "fee": 0.65})
run(st, T0 + timedelta(minutes=30))
check(p["bk"]["state"] == "closed" and p["bk"]["exit_ref"] == "tp" and abs(p["bk"]["pl"] - ((2.24 - 0.56) * 100 - 1.30)) < 0.01
      and (st["cash"], len(st["positions"])) == eq0,
      "٣ خرج عند IBKR بسعره وعمولتيه وربحه — ومحفظةُ صقر كما هي", f"{p['bk'].get('pl')}")

# ٣ب ‏D1088: إغلاقُ المالك في صقر يُغلق نسختَه عند IBKR — وخروجُ صقر بقاعدته تتولّاه الأوامرُ المودَعة
def opened_with_exits(ask=0.98):
    st = new_state()
    p = position(st, ask=ask)
    run(st, T0 + timedelta(seconds=20))
    F.fills.append({"ref": f"saqr:main:{p['id']}:in", "qty": 1, "px": ask, "fee": 0.65})
    run(st, T0 + timedelta(minutes=1))
    run(st, T0 + timedelta(minutes=2))
    return st, p


st, p = opened_with_exits()
c = T.sell(st, p["id"], 0.19, "manual")
n0, k0 = len(F.placed), len(F.cancelled)
_bid0 = BM._bid


async def _bid_now(row, st_):                                         # الطلبُ الآن لا سعرُ الإغلاق في صقر
    return 0.06 if row["contract"] == p["contract"] else await _bid0(row, st_)
BM._bid = _bid_now
run(st, T0 + timedelta(minutes=5))
BM._bid = _bid0
out = [o for o in F.placed[n0:] if o["ref"] == f"saqr:main:{p['id']}:out"]
cx = F.cancelled[k0:]
F.fills.append({"ref": f"saqr:main:{p['id']}:out", "qty": 1, "px": 0.05, "fee": 0.65})
run(st, T0 + timedelta(minutes=6))
st2, p2 = opened_with_exits()
T.sell(st2, p2["id"], 3.92, "take")
n2 = len(F.placed)
run(st2, T0 + timedelta(minutes=5))
check(out and out[0]["side"] == "SELL" and out[0]["kind"] == "LMT" and out[0]["lmt"] == 0.05 and out[0]["qty"] == 1
      and f"saqr:main:{p['id']}:tp" in cx and f"saqr:main:{p['id']}:tx" in cx and c["bk"]["state"] == "closed" and c["bk"]["exit_ref"] == "out"
      and len(F.placed) == n2,
      "٣ب ‏D1088 أغلق المالكُ المركزَ في صقر (0.19) والطلبُ الآن 0.06 ⇐ يُلغى أمرا الخروج عند IBKR ويُباع بسعرٍ محدَّد 0.05 (بالطلب الآن لا بسعرٍ قديم) ثمّ يُغلق بتنفيذه — وخروجُ صقر بقاعدته (×4) لا يُرسل بيعاً ثانياً",
      f"{out[:1]} · {cx} · {c['bk'].get('state')}")

# ٤
st = new_state()
q = position(st, opened=T0)
run(st, T0 + timedelta(seconds=20))
run(st, T0 + timedelta(minutes=11))
check(q["bk"]["state"] == "unfilled" and f"saqr:main:{q['id']}:in" in F.cancelled, "٤ ما لم يُنفَّذ في عشر دقائق يُلغى ويُقال", q["bk"].get("why", ""))
st = new_state()
o = position(st, opened=T0 - timedelta(minutes=7))
n0 = len(F.placed)
run(st, T0)
check(o["bk"]["state"] == "skipped" and len([x for x in F.placed[n0:] if x["ref"].startswith("saqr:main:")]) == 0,
      "٤ب الإشارةُ الأقدمُ من خمس دقائق لا تُرسَل (البوّابةُ كانت منقطعة)", o["bk"].get("why", ""))

# ٥
st = new_state()
st["settings"]["broker"] = False
r = position(st)
run(st, T0 + timedelta(seconds=10))
check(not BM.enabled(st) and "bk" not in r or r["bk"]["state"] in ("new", "skipped"), "٥ إعدادُ broker الموقوفُ لا يُرسل شيئاً")
st = new_state()
F.fail_next = 2
a = position(st); run(st, T0 + timedelta(seconds=10))
b = position(st); run(st, T0 + timedelta(seconds=20))
check(st["bk_meta"].get("paused") is True and a["bk"]["state"] == "error" and b["bk"]["state"] == "skipped" and not BM.enabled(st),
      "٥ب خطآن في يومٍ يوقفان الإرسالَ آلياً ويُقال السبب — وما بعدهما لا يُرسَل", st["bk_meta"].get("why", ""))
T.apply_settings(st, {"broker": True}) if hasattr(T, "apply_settings") else None
check(not st["bk_meta"].get("paused") and BM.enabled(st), "٥ج التفعيلُ يُعيد ما أوقفه الخطأ")

# ٦
st = new_state()
p = position(st, ask=0.40)
labs = st.get("lab") or {}
lt = (labs.get("lab-trail") or {}).get("rows") or []
st98 = new_state()
st98["lab"] = {"lab-trail": {"capital": 250.0, "cash": 250.0, "rows": []}}            # حصّةٌ قديمةٌ لم تشترِ بعد
p98 = position(st98, ask=0.98, qty=2)                                                  # ‏D1086: صفقةُ 2026-12-17 (‏SPY 707P · 2 × 0.98)
l98 = {k: [(r["qty"], r["contract"]) for r in v["rows"]] for k, v in (st98.get("lab") or {}).items()}
check(set(labs) == {"lab-trail", "lab-tight"} and lt and lt[0]["qty"] == 1 and lt[0]["contract"] == p["contract"]
      and l98 == {"lab-trail": [(2, p98["contract"])], "lab-tight": [(2, p98["contract"])]} and st98["lab"]["lab-trail"]["capital"] == 800.0,
      "٦ ‏D1086 حصّتا المختبر (800$) تشتريان عقدَ الإشارة نفسَه بكميّة حصّة صقر — عقدان بـ0.98 كصفقة 2026-12-17 (وكانت بـ250$ لا تشتري شيئاً)",
      str(l98))
run(st, T0 + timedelta(seconds=10))
rid = lt[0]["id"]
F.fills.append({"ref": f"saqr:lab-trail:{rid}:in", "qty": 1, "px": 0.40, "fee": 0.65})
run(st, T0 + timedelta(minutes=1)); run(st, T0 + timedelta(minutes=2))
pos = st["positions"][0]
pos["bid"] = 0.70
run(st, T0 + timedelta(minutes=3))
pos["bid"] = 0.45
run(st, T0 + timedelta(minutes=4))
out = [o for o in F.placed if o["ref"] == f"saqr:lab-trail:{rid}:out"]
check(lt[0]["bk"]["state"] == "closing" and out and out[0]["lmt"] == 0.44 and f"saqr:lab-trail:{rid}:tp" in F.cancelled
      and f"saqr:lab-trail:{rid}:tx" in F.cancelled,
      "٦ب المتحرّك: قمّةٌ 0.70 (≥×1.5) ثمّ 0.45 (≤65٪ منها) ⇒ يُلغى أمرا الخروج ويُباع بسعر الطلب", str(out[:1]))
F.fills.append({"ref": f"saqr:lab-trail:{rid}:out", "qty": 1, "px": 0.44, "fee": 0.65})
run(st, T0 + timedelta(minutes=5))
sm = BM.summary(st)
check(lt[0]["bk"]["state"] == "closed" and sm["labs"]["lab-trail"]["closed"] == 1 and abs(sm["labs"]["lab-trail"]["pl"] - (0.04 * 100 - 1.30)) < 0.01,
      "٦ج نتيجةُ حصّة المختبر من تنفيذات IBKR وحدها", str(sm["labs"]["lab-trail"]))

# ٧
async def boom():
    raise RuntimeError("x")
BK.snapshot = boom
st = new_state(); position(st)
try:
    asyncio.run(asyncio.wait_for(BM.sync(st, T0), 5))
    raised = False
except Exception:
    raised = True
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
check(not raised and (st.get("bk_meta") or {}).get("last_err") and 'await asyncio.wait_for(BM.sync(st, now), 60)' in src
      and "except Exception as e:" in src.split("BM.sync(st, now)")[1][:200],
      "٧ قراءةٌ تتعطّل تُسجَّل ولا تُرفع، والدورةُ تحيط المطابقةَ بمهلةٍ وتلتقط خطأها", "رُفع" if raised else str((st.get("bk_meta") or {}).get("last_err")))
BK.snapshot = F.snapshot
sa = T.load("sa")
check(not BM.enabled({**sa, "market": "sa"}), "٧ب السعوديّ لا يُرسَل منه شيء")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
