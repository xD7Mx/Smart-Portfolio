#!/usr/bin/env python3
"""كاشفُ تسليم D944 على الخادم — قارئٌ فقط: لا نموذجَ ولا كتابةَ ولا توكن.

    docker exec sp_backend python /app/scripts/audit/deliver_d944_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ المحمَّل: صقر يقرأ مفكرةَ السوق في قراءة العالم وفي قرار السهم السعوديّ وفي جواب تيليجرام
  ٢ الأبحاثُ المقروءة فعلاً: خلاصاتٌ في كلّ ما قُرئ بجهاتها، وتقريرُنا اليوميّ
  ٣ أسماءُ القطاعات عند البيوت: ما طابق دليلَنا وما لم يطابق (فيُضاف اسمُه إن كان قطاعاً)
  ٤ ما يراه صقر الآن: القطاعاتُ المستهدفة والمتحفَّظ عليها، وعددُ الشركات ذات الرأي
"""
import inspect
import sys
from collections import Counter
from datetime import date, timedelta

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


try:
    from app.services import saqr_research as SR, saqr_mind as SM, saqr_council as SC, saqr_brief as SB, research_desk as RD
    ok = ("SR.text_block" in inspect.getsource(SM.world) and "SR.member" in inspect.getsource(SC.judge)
          and "SR.for_symbol" in inspect.getsource(SC.collect) and "SR.brief" in inspect.getsource(SB.knowledge))
    say(ok, "١ المحمَّل: قراءةُ العالم وقرارُ السهم وجوابُ تيليجرام تقرأ مفكرةَ السوق")
    notes = RD.knowledge().get("notes") or []
    today = date.today()
    floor = (today - timedelta(days=SR.WINDOW_DAYS)).isoformat() if SR.WINDOW_DAYS else ""
    win = [n for n in notes if floor <= str(n.get("date") or "") <= today.isoformat()]
    by = Counter(str(n.get("source") or "؟") for n in win)
    d = SR.current()
    dl = d.get("daily") or {}
    oldest = min((str(n.get("date") or "") for n in win), default="—")
    say(bool(win), "٢ خلاصاتُ الأبحاث التي يقرؤها صقر", f"{len(win)} من {len(notes)} محفوظة · أقدمُها {oldest} · " + " · ".join(f"{k} {v}" for k, v in by.most_common())
        + f" · تقريرُنا اليوميّ {dl.get('date') or 'غير متوفّر'}")
    names = Counter(s.get("name") for n in win for s in (n.get("sectors") or []) if s.get("name"))
    miss = [k for k in names if SR.sector_key(k) is None]
    hit = sum(v for k, v in names.items() if SR.sector_key(k))
    say(True, "٣ أسماءُ القطاعات", f"طابق {hit} من {sum(names.values())} ذكراً · بلا مطابقة: " + ("، ".join(sorted(miss)[:20]) or "لا شيء"))
    say(True, "٤ ما يراه صقر الآن", f"مستهدفة: {'، '.join(d.get('pos', [])[:6]) or '—'} · متحفَّظ عليها: {'، '.join(d.get('neg', [])[:6]) or '—'}"
        f" · شركاتٌ لها رأي {len(d.get('companies') or {})} · مؤشّراتٌ {len(d.get('macro') or [])}")
except Exception as e:                                            # noqa: BLE001
    say(False, "الكاشفُ يعمل", f"{type(e).__name__}: {e}")
print("\nالنتيجة: " + ("عطب ✖" if bad else "سليم ✔"))
sys.exit(1 if bad else 0)
