#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-22 عن كول ‏MSTR 80 ينتهي 22 يناير: «كيف اكتشفه ولماذا تجاهلته أنت»): ما سجّله راصدُ صقر على ‏MSTR في الأيّام الأخيرة —
ساعةُ كلّ تنبيهٍ وعقدُه ومالُه وسعرُه وأعلى ما بلغه بعده — وهل كان هذا العقدُ بينها. ثمّ يطبع كاشفَ أوامر الاختبار (‏drill_rows_probe). لا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

SYM = "MSTR"


def main():
    H = [a for a in U.history() if a.get("symbol") == SYM]
    print(f"تنبيهاتُ {SYM} المحفوظة: {len(H)} · الحيّةُ منها {sum(1 for a in H if a.get('src', 'live') == 'live')}")
    if H:
        print("الحقول:", sorted(H[-1]))
    for a in sorted(H, key=lambda x: str(x.get("at")))[-40:]:
        e, t = a.get("entry"), [p for _, p in a.get("ticks") or []]
        print(f"  {str(a.get('at'))[:16]} · {a.get('right') or a.get('side') or a.get('type')} {a.get('strike')} ينتهي {a.get('expiry')} · السهم {a.get('S')} · السعر {e} · المال {a.get('premium') or a.get('money') or a.get('prem')} · العقود {a.get('volume') or a.get('vol')}"
              + (f" · أعلى بعده {max(t)} ({(max(t) / e - 1) * 100:+.0f}٪) · آخرُه {t[-1]} ({(t[-1] / e - 1) * 100:+.0f}٪)" if e and t else ""))
    hit = [a for a in H if float(a.get("strike") or 0) == 80 and str(a.get("expiry")).startswith("2027-01-22")]
    print(f"والعقدُ نفسُه (كول 80 ينتهي 22 يناير): {len(hit)} تنبيه")


main()
