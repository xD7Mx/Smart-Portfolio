#!/usr/bin/env python3
"""كاشفُ أحداث رأس المال على الخادم — قارئٌ فقط: يقرأ مخزنَ الإفصاحات ويجلب نصوصَها ولا يكتب شيئاً.

    docker exec sp_backend python /app/scripts/audit/deliver_corp_events_probe.py

المالك 2026-12-08: «أمام التعاونية للتأمين وجدتُ S في 6/9/2026 وأخرى في 30/9/2026 — غيرُ مفهوم؛ يجب أن يُسمّى (تجزئة) وبجانبه
معاملُها الرسميّ كتريدنق فيو». يقيس: أحداثَ التعاونية (‏8010) المخزّنة بنوعها وتاريخها وعنوانها وحالِ تنفيذها، وما يعرضه التطبيقُ منها،
ونصَّ كلِّ إفصاحٍ حيث تُذكر النسبة (سهمٌ لكلّ كذا · القيمةُ الاسمية · عددُ الأسهم قبل وبعد) — ثمّ عيّنةً من شركاتٍ أخرى لمعايرة القراءة.
"""
import asyncio
import re
import sys

sys.path.insert(0, "/app")
from app.services import capital_events as CE  # noqa: E402
from app.services import corp_events as CV  # noqa: E402
from app.services.tadawul_disclosure import list_for, detail  # noqa: E402

KEY = re.compile(r"لكل|لكلّ|تجزئة|القيمة الاسمية|عدد الأسهم|رأس ?المال|منحة|سهم واحد|سهمين|أسهم مجانية|"
                 r"for every|split|nominal|par value|number of shares|bonus", re.I)


def lines_of(text: str, n: int = 14) -> list[str]:
    out = []
    for ln in re.split(r"\n+", text or ""):
        ln = re.sub(r"\s+", " ", ln).strip()
        if ln and KEY.search(ln):
            out.append(ln[:260])
        if len(out) >= n:
            break
    return out


async def show(sym: str, deep: bool = True) -> None:
    ev = CE.events_of(sym)
    print(f"\n══ {sym}: {len(ev)} حدثاً في المخزن")
    for e in ev:
        print(f"  · {e['d']} [{e['k']}] نافذ={CE.effective(e.get('t'))} — {e.get('t')}")
    print("  ما يعرضه التطبيق:")
    for e in CV.capital(sym):
        print(f"    {e['d']} {e['letter']} {e['label']} done={e['done']} title={e.get('title')!r}")
    if not deep:
        return
    rows = await list_for(sym, 80)
    by = {}
    for r in rows:
        by.setdefault((r.get("date"), r.get("title")), r.get("url"))
    for e in ev:
        if e["k"] not in ("bonus", "split", "reduction", "increase"):
            continue
        url = by.get((e["d"], e.get("t")))
        if not url:
            print(f"  ⟶ {e['d']}: لا رابطَ مطابقٌ في قائمة الإفصاحات الحالية")
            continue
        d = await detail(url)
        if not d:
            print(f"  ⟶ {e['d']}: تعذّر جلبُ النصّ")
            continue
        print(f"  ⟶ {e['d']} «{d.get('title')}»")
        for ln in lines_of(d.get("text") or ""):
            print(f"      {ln}")


async def shown(sym: str) -> None:
    """‏D983: ما تُرجعه نقطةُ «/market/corp-events» نفسُها — بعد قراءة المعامل من الإفصاح (كما يحدث عند فتح الرسم)."""
    r = await CV.for_symbol(f"{sym}.SR")
    for e in r.get("events") or []:
        if e.get("letter") == "S":
            print(f"  ⇐ النقطة: {e['d']} {e['label']} {e.get('factor')!r} — {e.get('title')!r} · مراحل: "
                  + " · ".join(f"{x['s']} {x['d']}" for x in e.get("steps") or []))


async def main() -> None:
    await show("8010")
    await shown("8010")
    for s in ("1010", "1050", "1080"):                             # ‏D983: معايرةُ القراءة على نصوص شركاتٍ أخرى
        await show(s)
    store = CE._store()
    sample = []
    for s, v in sorted(store.items()):
        if not isinstance(v, dict):                                 # مفاتيحُ وصفيّةٌ في المخزن (قِيس: نصٌّ لا قاموس)
            continue
        ks = [e for e in (v or {}).get("ev") or [] if e.get("k") in ("bonus", "reduction") and str(e.get("d")) >= "2024-01-01"]
        if ks and s != "8010":
            sample.append(s)
    print(f"\n══ شركاتٌ أخرى بمنحةٍ أو تخفيضٍ منذ 2024: {len(sample)} — {sample[:40]}")
    for s in sample[:5]:
        await show(s, deep=False)
        await shown(s)


asyncio.run(main())
