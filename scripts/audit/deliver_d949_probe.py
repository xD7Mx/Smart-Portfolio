#!/usr/bin/env python3
"""كاشفُ تسليم D947 · D948 · D949 على الخادم — قارئٌ فقط: لا نموذجَ ولا كتابةَ ولا توكن.

    docker exec sp_backend python /app/scripts/audit/deliver_d949_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ المكتبة (‏D947): كم كتاباً درسه صقر كلَّه، وكم ينتظر الاستئناف، ومجموعُ المبادئ التي تصل حكمَه
  ٢ عقلُ التطبيق (‏D948): لكم سهمٍ سعوديٍّ سعرٌ عادلٌ ودرجةٌ في المخزن الذي يقرؤه صقر
  ٣ صقر من نفسه (‏D949): صفقاتُه المغلقة في السوقين، وكم منها يحمل حكمَ شواهده، والأوزانُ التي تحرّكت، وفجواتُه اليوم
"""
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


try:
    from app.services import lastgood, library_wisdom as LW
    recs = [lastgood.load(k) or {} for k in lastgood.keys_with_prefix("lib:saqr:")]
    full = sum(1 for r in recs if r.get("v") == LW.SAQR_V and r.get("complete"))
    part = [f"{r.get('title')} {r.get('done', 0)}/{r.get('chunks', '?')}" for r in recs if r.get("v") == LW.SAQR_V and not r.get("complete")]
    old = sum(1 for r in recs if r.get("v") != LW.SAQR_V and r.get("principles"))
    blk, _ = LW.saqr_block()
    say(True, "١ المكتبة", f"كتبٌ دُرست كلُّها {full} · تنتظر الاستئناف {len(part)} ({'، '.join(part[:6]) or '—'}) · بعيّنةٍ قديمة لم تُعَد بعد {old}"
        f" · مبادئُ تصل حكمَه {len(LW.saqr_knowledge())} ({len(blk):,} حرفاً)")
except Exception as e:                                            # noqa: BLE001
    say(False, "١ المكتبة", f"{type(e).__name__}: {e}")
try:
    from app.services.content_engine import fund_store_load
    fs = fund_store_load() or {}
    fv = sum(1 for v in fs.values() if isinstance(v.get("fair_value"), (int, float)))
    sc = sum(1 for v in fs.values() if isinstance(v.get("finance_score"), (int, float)))
    say(fv > 0, "٢ عقلُ التطبيق", f"أسهمٌ بسعرٍ عادل {fv} وبدرجةٍ مالية {sc} من {len(fs)} في المخزن")
except Exception as e:                                            # noqa: BLE001
    say(False, "٢ عقلُ التطبيق", f"{type(e).__name__}: {e}")
try:
    from app.services import saqr_learn as SL, saqr_trader as SQ
    for m, nm in (("sa", "السعوديّ"), ("us", "الأمريكيّ")):
        st = SQ.load(m)
        cl = st.get("closed") or []
        stamped = sum(1 for c in cl if c.get("council0")) + sum(1 for p in st.get("positions") or [] if p.get("council0"))
        les = SL.lessons(m)
        say(True, f"٣ صقر من نفسه — {nm}", f"مغلقة {len(cl)} · تحمل حكمَ شواهدها {stamped} · نسبةُ الفوز {les.get('rate')} · أوزانٌ تحرّكت {les.get('factors') or '—'}")
    g = SL.gaps("sa")
    say(True, "٣ الفجوات اليوم", f"يتابع {len(g['watching'])} · بلا رأيٍ للأبحاث {len(g['no_research'])} · بلا سعرٍ عادل {len(g['no_fair_value'])}")
except Exception as e:                                            # noqa: BLE001
    say(False, "٣ صقر من نفسه", f"{type(e).__name__}: {e}")
print("\nالنتيجة: " + ("عطب ✖" if bad else "سليم ✔"))
sys.exit(1 if bad else 0)
