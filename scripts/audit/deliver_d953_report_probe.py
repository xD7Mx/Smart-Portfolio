#!/usr/bin/env python3
"""كاشفُ تسليم D953 على الخادم — قارئٌ فقط: يقرأ آخرَ تقريرٍ يوميٍّ محفوظ ويرسمه في الذاكرة، لا يعيد إرسالَه ولا يكتبه ولا يجلب شيئاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d953_report_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ آخرُ تقريرٍ محفوظ: تاريخُه، والأخبارُ المحليةُ والعالمية (عشرٌ على الأكثر لكلٍّ — D902)
  ٢ القسمان الجديدان في الورقة المرسومة بالكود المنشور: «أفضل أسهم التوزيعات المنتظمة» و«التملّك الأجنبي» — أو «غيرُ متوفّر» صريحاً
  ٣ ‏D953: كبقيّة الجداول — شريطُ عنوانٍ لكلّ جدولٍ يليه الجدولُ مباشرةً ورأسُه «الشركة»، ولا خطَّ عريضاً في صفوفهما
"""
import os
import re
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
    from app.services import research_desk as RD, research_paper as RP
    rdir = os.path.join(RD._dir(), "reports")
    files = sorted((f for f in os.listdir(rdir) if f.endswith(".json")), reverse=True) if os.path.isdir(rdir) else []
    say(bool(files), "١ تقريرٌ يوميٌّ محفوظ", files[0] if files else "لا تقارير")
    if files:
        day, pid = files[0][:-5].split("_", 1)
        r = RD.load_report(pid, day) or {}
        nl, ng = len(r.get("local") or []), len(r.get("global") or [])
        say(r.get("date") == day and 0 < nl and 0 < ng, "١ب الأخبار", f"محلية {nl} · عالمية {ng} (يُعرض منها عشرٌ لكلٍّ على الأكثر)")
        html = RP.render(r, "market")
        m = r.get("market") or {}
        dv = re.search(r'<div class="band">أفضل أسهم التوزيعات المنتظمة</div>(.*?</table></div>|<p class="empty">[^<]*</p>)', html, re.S)
        i = html.find('data-k="foreign"')
        fo = html[i:i + 30000].split("</table></div>", 2) if i >= 0 else []
        fo_sec = "".join(x + "</table></div>" for x in fo[:2]) if fo else ""
        say(("dividends" not in m or bool(dv)) and ("foreign" not in m or i >= 0), "٢ القسمان في الورقة",
            f"توزيعات {'حاضر' if dv else ('ليس في هذا التقرير' if 'dividends' not in m else 'غائب')}"
            f" · تملّكٌ أجنبيّ {'حاضر' if i >= 0 else ('ليس في هذا التقرير' if 'foreign' not in m else 'غائب')}")
        bands = re.findall(r'<div class="band">([^<]+)</div><div class="tw"><table class=""><thead><tr><th>([^<]+)</th>', fo_sec)
        sec = (dv.group(1) if dv else "") + fo_sec
        empty_fo = 'class="empty"' in (fo[0] if fo else "")
        say("<b" not in sec and 'class="fsum"' not in html and (empty_fo or i < 0 or (len(bands) >= 1 and all(h == "الشركة" for _, h in bands))),
            "٣ ‏D953: القسمان كبقيّة الجداول — شريطٌ لكلّ جدولٍ ورأسُه «الشركة»، بلا خطٍّ عريض", f"أشرطة: {[b for b, _ in bands]}")
except Exception as e:                                            # noqa: BLE001
    say(False, "الكاشفُ يعمل", f"{type(e).__name__}: {e}")
print("\nالنتيجة: " + ("عطب ✖" if bad else "سليم ✔"))
sys.exit(1 if bad else 0)
