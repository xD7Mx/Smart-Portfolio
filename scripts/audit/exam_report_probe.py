#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1158): سجلُّ امتحان التنفيذ أمراً أمراً — المحسوبُ والعرضُ والطلبُ مع الإرسال (لحظيّان أم متأخّران) والحدُّ والمنفَّذُ ووقتُه والعمولةُ والتسويةُ والنتيجة، والمرفوضُ وما لم يُنفَّذ —
ثمّ النظريُّ في مقابل الفعليّ وتوزيعُ الانحراف. لا يكتب شيئاً ولا يُرسل أمراً، ويمتنع عن أيّ رقمٍ متى كانت البوّابةُ على غير الحساب التجريبيّ."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import broker_drill_idx as BX    # noqa: E402
from app.services import broker_exam as EX         # noqa: E402
from app.services import broker_ibkr as BK         # noqa: E402

NA = "غير متوفّر"
STATE = {"retry": "لم يصل بعد", "sent": "في السوق", "held": "نُفّذ وبانتظار الحسم", "done": "حُسم", "lost": "ليس في الحساب"}
MISS = {"price": "لم يُنفَّذ: السوقُ فوق الحدّ", "refused": "رُفض", "unknown": "لا يُعرف مصيرُه"}


def quote(r: dict) -> str:
    """العرضُ والطلبُ الصافيان للعقدين مع الإرسال — ومتأخّرُهما يُقال متأخّراً، ولا يُسمّى سعرَ لحظته."""
    q, late = r.get("quote"), r.get("after") or ({"bid": r["bid"], "ask": r["ask"]} if r.get("ask") is not None else None)
    said = f"العرضُ {q['ask']} والطلبُ {q['bid']} عند {q['at'][11:19]}Z ({'لحظيّان' if EX.live(r) else 'متأخّران ربعَ ساعة — ليسا سعرَ لحظة التنفيذ' if not q['live'] else 'بعيدان عن الإرسال'})" if q else f"العرضُ والطلبُ اللحظيّان {NA}"
    return said + (f" · وقال البيانُ المتأخّرُ لاحقاً: {late['ask']} و{late['bid']}" if late else "")


def of(r: dict) -> str:
    v = lambda k, u="": f"{r[k]}{u}" if r.get(k) is not None else NA      # noqa: E731
    t = lambda k: r[k][11:19] + "Z" if r.get(k) else NA                          # noqa: E731
    say = "أوقفه المالك" if r.get("halted") else MISS.get(r.get("miss", "price")) if r["state"] == "missed" else STATE.get(r["state"], r["state"])
    return (f"  {r['date']} · {r['k'] * 10:,.0f} لجلسة {r['exp']} · {'ليلة قوّة' if r.get('strong') else 'ليلة أخرى' if 'strong' in r else NA} · المحسوب {EX.est(r)} · {quote(r)} · الحدّ {r['cap']} · حدُّ المسار {v('rule')}"
            f" · المنفَّذ {v('px')} · أُرسل {t('sent_at')} ونُفّذ {t('filled_at')} · العمولة {v('fee', '$')}{' (مفروضة)' if r.get('fee_est') else ''} · التسوية {v('official')} · النتيجة {v('pl', '$')} · {say}"
            + (f" ({r['err']})" if r.get("err") else "") + (f" · محاولاتٌ رُفضت {len(r['log'])}: {r['log'][-1]['err']}" if r.get("log") else ""))


async def main():
    h = await BK.health()
    if h.get("paper") is not True:
        print("البوّابةُ ليست على الحساب التجريبيّ أو لا اتّصال — لا يُقرأ رقم")
        return
    d = BX.load()
    print(f"امتحانُ التنفيذ: {d['clean']} من {BX.NEED} في {len(d['nights'])} من {BX.NIGHTS} ليالٍ" + (f" · اكتمل {d['done'][:16]}" if d["done"] else ""), "· " + d["why"] if d["why"] else "")
    for r in d["rows"]:
        print(of(r))
    print(f"أحداثُ السجلّ {len(d['events'])}:", *(f"\n  {e['date']} · {({'reset': 'صُفّر العدّاد', 'none': 'بلا أمر'}).get(e['kind'], 'انتظار')} · {e['text']}" + (f" (كان {e['clean']} في {e['nights']} ليالٍ)" if "clean" in e else "") for e in d["events"]))
    x = EX.report(d["rows"])
    print(f"الأوامر: أُرسل {x['sent']} · نُفّذ {x['filled']} · فوق الحدّ {x['price']} · رُفض {x['refused']} · لا يُعرف {x['unknown']} · ليس في الحساب {x['lost']} · أوقفه المالك {x['halted']} · محاولاتٌ رُفضت {x['tries']}")
    for k, nm in (("all", "كلُّ ما حُسم"), ("strong", "ليالي القوّة منه")):
        a = x[k]
        print(f"{nm}: {a['n']} أمراً، نُفّذ منها {a['filled']} وربح {a['won']} · النظريّ {a['theory']}$ · الفعليّ {a['actual']}$")
    print(f"الفرقُ: السعر {x['gap']['price']}$ · العمولة {x['gap']['fee']}$ · ما لم يُنفَّذ {x['gap']['unfilled']}$ · خارج المقابلة {x['dark']}")
    print(f"العرضُ والطلبُ مع الإرسال: لحظيّان لـ{x['live']} · متأخّران لـ{x['late']} · غيرُ متوفّرَين لـ{x['sent'] - x['live'] - x['late']}")
    for k, nm in (("dev", "انحرافُ الثمن عن المحسوب بالدولار لكلّ أمر"), ("mid", "بُعدُه عن وسط العرض والطلب"), ("wide", "ما بين العرض والطلب"), ("fees", "العمولة"), ("secs", "ثواني التنفيذ")):
        print(f"{nm}:", x[k] or NA)
    print(f"نُفّذ فوق المحسوب {x['over']} · وبحدّ المسار أو أدنى {x['rule']} · ما ينقص السجلّ: {x['gaps'] or 'لا شيء'}")
    for b in x["by"]:
        print(f"  ليلة {b['date']}: أُرسل {b['sent']} · نُفّذ {b['took']} · فوق الحدّ {b['price']} · رُفض {b['refused']} · لا يُعرف {b['unknown']} · الانحراف {b['dev'] or NA} · العمولات {b['fee']}$ · "
              + (f"حُسم {b['n']}: النظريّ {b['theory']}$ · الفعليّ {b['actual']}$" if b["n"] else "بانتظار الحسم"))
    n = x["nightly"]
    print(f"الليالي المحسومة (وهي العيّنةُ المستقلّة لا الأوامر) {n['n']} · الرابحةُ منها {n['won']} · نتيجةُ الليلة {n['actual'] or NA} · متوسّطُ انحراف الليلة {n['dev'] or NA}")


asyncio.run(main())
