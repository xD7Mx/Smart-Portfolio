#!/usr/bin/env python3
"""كاشفُ «هل يُعتمد عليهما؟» — سجلُّ التحقّق (‏D638) يحاكم السعرَ العادل بما حدث فعلاً. قارئٌ فقط: لا كتابةَ ولا نموذجَ ولا توكن.

    docker exec sp_backend python /app/scripts/audit/deliver_ledger_truth_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ السجلّ: أوّلُ يومٍ وآخرُه، وعددُ الصفوف والشركات
  ٢ لكلّ أفقٍ مضى (90 · 180 · 365 يوماً): إصابةُ الاتجاه، وارتباطُ الرتبة بين الصعود المقدَّر والعائد المحقَّق، ونسبةُ الفجوة التي أُغلقت —
     كلّاً وبالثقة، ومع رقم «إنفستنق برو» على الشركات والأيّام نفسِها إن وُجد
"""
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from app.services import engine_ledger as EL   # noqa: E402

rows = EL.load()
days = sorted({r["d"] for r in rows})
print(f"١ السجلّ: {len(rows):,} صفّاً · {len({r['s'] for r in rows})} شركة · من {days[0] if days else '—'} إلى {days[-1] if days else '—'} ({len(days)} يومَ تداول)")
res = EL.outcomes(rows)
if not res:
    print("٢ لم يمضِ بعدُ أوّلُ أفق (90 يوماً) على أوّل يومٍ في السجلّ — الحكمُ بالزمن لم يحِن.")
fmt = lambda s: (f"العدد {s['n']} · إصابةُ الاتجاه {round(s['hit'] * 100) if s.get('hit') is not None else '—'}٪ · "   # noqa: E731
                 f"ارتباطُ الرتبة {s.get('rank_corr')} · الفجوةُ المغلقة {s.get('gap_closed')}")
for h, r in res.items():
    print(f"٢ بعد {h} يوماً — الكلّ: {fmt(r['all'])}")
    for c, s in (r.get("by_conf") or {}).items():
        print(f"     ثقةٌ {c}: {fmt(s)}")
    ch = r.get("challenge")
    if ch:
        print(f"     التحدّي على الشركات نفسِها — رقمُنا: {fmt(ch['ours'])} · إنفستنق برو: {fmt(ch['investing_pro'])}")
