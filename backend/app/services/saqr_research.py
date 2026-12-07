"""‏D944: صقر يتعلّم من «مفكرة السوق» كاملةً — تقاريرُ بيوت الأبحاث (الجزيرة كابيتال · الراجحي المالية · جدوى) وتقريرُنا اليوميّ.

المالك (2026-12-05): «صقر يتعلّم من المكتبة، وأريده أن يستفيد من التقارير الموجودة — التقريرُ اليوميّ لتطبيقنا والجزيرة كابيتال والراجحي
كابيتال وجدوى — فيعرف التقاريرَ الموجودة في مفكرة السوق كاملةً، وبناءً عليها يكون أكثرَ معرفةً واطّلاعاً على الاتجاهات الصحيحة للاقتصاد
والقطاعات المستهدفة، ويكون أنضج».

قسمُ الأبحاث (‏research_desk) يقرأ كلَّ تقريرٍ منشورٍ مرّةً ويحفظ خلاصتَه المنظَّمة (قطاعاتٌ وشركاتٌ بآرائها، ومؤشّراتٌ اقتصادية، ومخاطر).
وهذه الوحدةُ تجمع تلك الخلاصاتِ — حساباً لا نموذجاً، فلا اختلاقَ ولا كلفة — في «قراءة الأبحاث» التي يستعملها صقر في ثلاثة مواضع:
  ١ قراءةُ العالم (‏saqr_mind.world): محاورُ الاقتصاد ونبرةُ السوقين والقطاعاتُ المستهدفة — بالعناوين والتقارير معاً
  ٢ قرارُ السهم (‏saqr_council): شاهدُ «تقارير الأبحاث» — رأيُها في الشركة، وإلّا في قطاعها إن اتّفقت عليه
  ٣ جوابُه في تيليجرام (‏saqr_brief.knowledge)
والعلمُ يُعتمد ولا يُنسب: لا يُذكر اسمُ بيتٍ في كلام صقر (قاعدةُ التقرير اليوميّ: «اعتمدها ولا تذكرها»).
"""
from __future__ import annotations

import re
from datetime import date, timedelta

WINDOW_DAYS = None                   # ‏D946 (المالك: «تعلّمُ صقر غيرُ محدود»): كلُّ ما قُرئ — ولكلّ بيتٍ آخرُ رأيٍ له بتاريخه، فالأحدثُ يَنسخ الأقدم
VIEW = {"إيجابي": 1, "سلبي": -1, "محايد": 0}
_TASH = re.compile("[ً-ْـ]")

# اسمُ القطاع كما تكتبه البيوت ⇐ قطاعُ دليلنا (‏saqr_mind.sa_sectors) — بكلمةٍ دالّةٍ فيه، الأخصُّ أوّلاً
ALIASES: tuple[tuple[str, str], ...] = (
    # ‏D946: قِيس على الخادم (132 من 143 ذكراً طابق) — ما بقي بلا مطابقة ويُصنَّف رسمياً بلا لبس (تصنيفُ «تداول» على GICS)
    ("دفاع", "السلع الرأسمالية"), ("عطور", "تجزئة وتوزيع السلع الكمالية"), ("تجاره الكترونيه", "تجزئة وتوزيع السلع الكمالية"),
    ("سلع معمره", "السلع طويلة الأجل"), ("مواد غذائيه", "تجزئة وتوزيع السلع الاستهلاكية"), ("ما بعد تداول", "الخدمات المالية"),
    # والقياسُ الثاني بعد رفع الحدود (604 من 623 ذكراً طابق)
    ("تنقيب", "الطاقة"), ("معدات خدمات طبيه", "الرعاية الصحية"), ("طب اسنان", "الرعاية الصحية"),
    ("تجزئه سلع اساسيه", "تجزئة وتوزيع السلع الاستهلاكية"), ("سياحي", "الخدمات الاستهلاكية"), ("لياقه", "الخدمات الاستهلاكية"),
    ("تمويل استهلاكي", "الخدمات المالية"),
    # ولا يُطابَق عمداً ما ليس قطاعاً أو يحتمل أكثرَ من قطاع: «الإنفاق العسكري» · «البيانات المالية» · «قطاع التجزئة» · «الإلكترونيات» · «تموين الطائرات»
    # ولا يُطابَق عمداً ما ليس قطاعاً في السوق: «الأسواق المالية» (السوقُ كلُّه) · «السلع الأساسية» (السلع) · «الصحة والتنمية الاجتماعية» (بندُ ميزانية)
    ("صناديق عقاريه", "الصناديق العقارية المتداولة"), ("ريت", "الصناديق العقارية المتداولة"),
    ("صناديق مؤشرات", "صناديق المؤشرات المتداولة"),
    ("تطوير عقار", "إدارة وتطوير العقارات"), ("عقار", "إدارة وتطوير العقارات"),
    ("مصارف", "البنوك"), ("مصرف", "البنوك"), ("بنوك", "البنوك"), ("بنك", "البنوك"),
    ("تامين", "التأمين"),
    ("بتروكيماو", "المواد الأساسية"), ("كيماو", "المواد الأساسية"), ("اسمنت", "المواد الأساسية"), ("تعدين", "المواد الأساسية"),
    ("مواد اساسيه", "المواد الأساسية"), ("مواد بناء", "المواد الأساسية"),
    ("طاقه", "الطاقة"), ("نفط", "الطاقة"), ("تكرير", "الطاقة"),
    ("اتصالات", "الاتصالات"),
    ("تطبيقات", "التطبيقات وخدمات التقنية"), ("تقنيه", "التطبيقات وخدمات التقنية"),
    ("ادويه", "الأدوية"), ("رعايه صحيه", "الرعاية الصحية"), ("صحي", "الرعاية الصحية"),
    ("اغذيه", "إنتاج الأغذية"), ("غذاء", "إنتاج الأغذية"), ("زراع", "إنتاج الأغذية"),
    ("نقل", "النقل"), ("طيران", "النقل"), ("لوجست", "النقل"),
    ("مرافق", "المرافق العامة"), ("كهرباء", "المرافق العامة"), ("مياه", "المرافق العامة"),
    ("اعلام", "الإعلام والترفيه"), ("ترفيه", "الإعلام والترفيه"),
    ("خدمات ماليه", "الخدمات المالية"), ("وساطه", "الخدمات المالية"),
    ("خدمات استهلاكيه", "الخدمات الاستهلاكية"), ("فنادق", "الخدمات الاستهلاكية"), ("سياحه", "الخدمات الاستهلاكية"),
    ("سلع راسماليه", "السلع الرأسمالية"), ("صناعي", "السلع الرأسمالية"),
    ("سلع كماليه", "تجزئة وتوزيع السلع الكمالية"), ("سلع استهلاكيه", "تجزئة وتوزيع السلع الاستهلاكية"),
    ("منتجات منزليه", "المنتجات المنزلية والشخصية"), ("سلع طويله", "السلع طويلة الأجل"),
    ("خدمات تجاريه", "الخدمات التجارية والمهنية"),
)


def _norm(t: str) -> str:
    """توحيدُ الكتابة للمطابقة: بلا تشكيل، والهمزاتُ ألفاً والتاءُ المربوطة هاءً، وبلا «قطاع» ولا «ال» في أوّل الكلمة
    (‏«الصناديق العقارية» = «صناديق عقارية» — قِيس: بـ«ال» طابقت «عقار» فذهبت إلى التطوير العقاريّ)."""
    t = _TASH.sub("", str(t or ""))
    t = re.sub("[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    # و«وال» كذلك (‏«المعدات والخدمات الطبية» — قِيس: بقيت «والخدمات» فلم تُطابَق)
    words = [re.sub(r"^(?:وال|ال|لل)(?=...)", "", w) for w in re.split(r"[\s،,/\-]+", t) if w]
    return " ".join(w for w in words if w != "قطاع")


def sector_key(name: str) -> str | None:
    """قطاعُ دليلنا لاسمٍ كتبه بيتُ أبحاث — أو None إن لم يُعرف (لا تخمين)."""
    n = _norm(name)
    if not n:
        return None
    try:
        from app.services.saqr_mind import sa_sectors
        own = {_norm(s): s for s in sa_sectors()}
    except Exception:                                             # noqa: BLE001
        own = {}
    if n in own:
        return own[n]
    for key, sec in ALIASES:
        if key in n:
            return sec
    # ‏D955: نصُّ ملفّات PDF عند بعض البيوت يفكّ رابطةَ «لا» مقلوبةً (‏«األعالم» = الإعلام · «اإلتصاالت» = الاتصالات) — قِيس على الخادم
    # 2026-12-07: 233 من 5356 ذكراً لم تُطابَق بها؛ فيُرمَّم أوّلُ الكلمة («اإل» ← «الإ») وتُقارَن الصيغتان بعد توحيد «لا» و«ال» في الطرفين
    n2 = _canon(_norm(_LIG.sub(r"ال\1", str(name or ""))))
    if n2 != n:
        own2 = {_canon(k): v for k, v in own.items()}
        if n2 in own2:
            return own2[n2]
        for key, sec in ALIASES:
            if _canon(key) in n2:
                return sec
    return None


_LIG = re.compile(r"(?<!\S)ا([أإآا])ل")


def _canon(t: str) -> str:
    """«لا» و«ال» صيغةٌ واحدةٌ للمقارنة وحدها — فلا يفرّق الرابطُ المقلوبُ بين الاسم وصورته."""
    return t.replace("لا", "ال")


def digest(notes: list[dict], today: date, report: dict | None = None, days: int | None = WINDOW_DAYS) -> dict:
    """خلاصةُ التقارير المقروءة (‏days=None: كلُّها) — لكلّ قطاعٍ وشركة: آخرُ رأيٍ لكلّ بيت (فتقريرٌ يوميٌّ مكرَّر لا يطغى بتكراره)."""
    floor = (today - timedelta(days=days)).isoformat() if days is not None else ""
    sel = sorted((n for n in notes or [] if str(n.get("date") or "") >= floor and str(n.get("date") or "") <= today.isoformat()),
                 key=lambda n: str(n.get("date") or ""), reverse=True)
    sec_by: dict[str, dict[str, dict]] = {}
    co_by: dict[str, dict[str, dict]] = {}
    macro: list[dict] = []
    risks: list[dict] = []
    seen_m, seen_r = set(), set()
    for n in sel:
        house, d = str(n.get("source") or ""), str(n.get("date") or "")
        for s in n.get("sectors") or []:
            k = sector_key(s.get("name") or "")
            v = str(s.get("view") or "")
            if k and v in VIEW and house not in sec_by.setdefault(k, {}):
                sec_by[k][house] = {"date": d, "view": v, "note": str(s.get("note") or "")}
        for c in n.get("companies") or []:
            sym, v = c.get("symbol"), str(c.get("view") or "")
            if sym and v in VIEW and house not in co_by.setdefault(sym, {}):
                co_by[sym][house] = {"date": d, "view": v, "target": c.get("target"), "note": str(c.get("note") or ""),
                                     "name": str(c.get("name") or "")}
        for m in n.get("macro") or []:
            key = _norm(m)[:60]
            if key and key not in seen_m:
                seen_m.add(key)
                macro.append({"date": d, "text": str(m)})
        for r in n.get("risks") or []:
            key = _norm(r)[:60]
            if key and key not in seen_r:
                seen_r.add(key)
                risks.append({"date": d, "text": str(r)})

    def agg(by: dict[str, dict]) -> dict:
        vs = list(by.values())
        pos, neg = sum(1 for x in vs if x["view"] == "إيجابي"), sum(1 for x in vs if x["view"] == "سلبي")
        latest = max(vs, key=lambda x: x["date"]) if vs else {}
        tg = [x["target"] for x in vs if isinstance(x.get("target"), (int, float))]
        return {"pos": pos, "neg": neg, "neu": len(vs) - pos - neg, "n": len(vs), "net": pos - neg, "last": latest.get("date"),
                "note": latest.get("note") or "", **({"target": round(sum(tg) / len(tg), 2)} if tg else {})}
    sectors = {k: agg(v) for k, v in sec_by.items() if v}
    companies = {k: {**agg(v), "name": next((x["name"] for x in v.values() if x.get("name")), "")} for k, v in co_by.items() if v}
    out = {"days": days, "n": len(sel), "from": sel[-1].get("date") if sel else None, "to": sel[0].get("date") if sel else None,
           "sectors": sectors, "companies": companies, "macro": macro, "risks": risks,
           "pos": sorted((k for k, a in sectors.items() if a["net"] > 0), key=lambda k: -sectors[k]["net"]),
           "neg": sorted((k for k, a in sectors.items() if a["net"] < 0), key=lambda k: sectors[k]["net"])}
    if isinstance(report, dict):
        sq = ((report.get("market") or {}).get("saqr") or {})
        out["daily"] = {"date": report.get("date"), "headline": str(report.get("headline") or ""),
                        "watch": [str(w.get("text") or "") for w in (report.get("watch") or []) if isinstance(w, dict)],
                        "themes": [t.get("name") if isinstance(t, dict) else str(t) for t in (sq.get("themes") or [])]}
    return out


def _main_report() -> dict | None:
    from app.services import research_desk as RD
    for pid in (1, "all", RD.MARKET):
        try:
            r = RD.load_report(pid)
        except Exception:                                         # noqa: BLE001
            r = None
        if r:
            return r
    return None


def current(today: date | None = None) -> dict:
    """قراءةُ الأبحاث الآن — من خلاصات قسم الأبحاث المحفوظة وآخرِ تقريرٍ يوميّ (لا نداءَ لنموذج)؛ مخبّأةٌ ربعَ ساعة."""
    from app.services import cache
    hit = cache.get("saqr:research")
    if hit is not None:
        return hit
    from app.services import research_desk as RD
    try:
        notes = RD.knowledge().get("notes") or []
    except Exception:                                             # noqa: BLE001
        notes = []
    out = digest(notes, today or date.today(), _main_report())
    cache.set("saqr:research", out, 900)
    return out


def _clean(t: str) -> str:
    """لا اسمَ بيتٍ ولا مصدرٍ في كلام صقر — يعتمد ولا ينسب."""
    from app.services.research_desk import _HOUSES
    return " ".join(_HOUSES.sub("", str(t or "")).split())


def text_block(d: dict, sec_limit: int | None = None) -> str:
    """القراءةُ نصّاً لنموذج صقر — اتجاهُ القطاعات بعدد البيوت، والمؤشّراتُ والمخاطر، وتقريرُنا اليوميّ."""
    if not d or not (d.get("n") or d.get("daily")):
        return "- لا تقاريرَ مقروءةً في النافذة"
    rows = []
    secs = sorted(d.get("sectors", {}).items(), key=lambda kv: (-kv[1]["n"], -abs(kv[1]["net"])))[:sec_limit]
    if secs:
        rows.append(f"اتجاهُ القطاعات في {d['n']} تقريراً ({d.get('from')} — {d.get('to')}) — لكلّ بيتٍ آخرُ رأيه، وتاريخُ أحدثِها بين القوسين:")
        for k, a in secs:
            tone = "إيجابي" if a["net"] > 0 else "سلبي" if a["net"] < 0 else "متباين/محايد"
            rows.append(f"- {k}: {tone} (إيجابي {a['pos']} · سلبي {a['neg']} · محايد {a['neu']} · {a.get('last')})"
                        + (f" — {_clean(a['note'])}" if a.get("note") else ""))
        cos = sorted(sorted(d.get("companies", {}).items(), key=lambda kv: str(kv[1].get("last") or ""), reverse=True), key=lambda kv: -kv[1]["n"])
        if cos:
            rows.append("رأيُها في الشركات (لكلّ بيتٍ آخرُ رأيه):")
            for sym, a in cos:
                tone = "إيجابي" if a["net"] > 0 else "سلبي" if a["net"] < 0 else "محايد"
                rows.append(f"- {a.get('name') or sym} ({sym}): {tone} · {a.get('last')}" + (f" · المستهدف {a['target']}" if a.get("target") else ""))
    if d.get("macro"):
        rows.append("مؤشّراتٌ اقتصادية وردت فيها:")
        rows += [f"- [{m['date']}] {_clean(m['text'])}" for m in d["macro"]]
    if d.get("risks"):
        rows.append("مخاطرُ ذكرتها:")
        rows += [f"- [{r['date']}] {_clean(r['text'])}" for r in d["risks"]]
    dl = d.get("daily") or {}
    if dl.get("headline"):
        rows.append(f"تقريرُنا اليوميّ ({dl.get('date')}): {_clean(dl['headline'])}")
        rows += [f"- يُتابَع: {_clean(w)}" for w in dl.get("watch") or [] if w]
    return "\n".join(rows) or "- لا تقاريرَ مقروءةً في النافذة"


def for_symbol(d: dict | None, sym: str, sector: str | None) -> dict:
    """ما تقوله التقاريرُ عن سهمٍ سعوديّ: رأيُها في الشركة، وفي قطاعها."""
    d = d or {}
    return {"co": (d.get("companies") or {}).get(str(sym).replace(".SR", "")), "sector": sector,
            "sec": (d.get("sectors") or {}).get(sector) if sector else None, "days": d.get("days")}


def member(side: str, rv: dict | None, price: float | None = None) -> dict:
    """شاهدُ «تقارير الأبحاث» في مجلس صقر — رأيُ البيوت في الشركة أوّلاً؛ وإلّا اتّفاقُ بيتين فأكثر على قطاعها بلا مخالف."""
    from app.services.saqr_council import _m
    rv = rv or {}
    co, sec, days = rv.get("co"), rv.get("sec"), rv.get("days")
    span = f"خلال {days} يوماً" if days else "في كلّ ما قُرئ"
    long_ = side == "long"
    role = "تقارير الأبحاث"
    if co and co.get("n"):
        up = (co["target"] / price - 1) * 100 if co.get("target") and price else None
        say = (f"رأيُ تقارير الأبحاث في الشركة {span}: إيجابي {co['pos']} · سلبي {co['neg']} · محايد {co['neu']} (أحدثُها {co.get('last')})"
               + (f" — متوسّطُ المستهدف {co['target']:,.2f} ({up:+.0f}٪)" if up is not None else ""))
        good = co["net"] > 0 and (up is None or up >= 0)
        bad = co["net"] < 0 or (up is not None and up <= -5)
        v = ("ok" if good else "warn" if bad else "na") if long_ else ("ok" if bad else "warn" if good else "na")
        return _m(role, v, say)
    if sec and sec.get("n"):
        say = (f"رأيُ تقارير الأبحاث في قطاع {rv.get('sector')} {span}: إيجابي {sec['pos']} · سلبي {sec['neg']} · محايد {sec['neu']} (أحدثُها {sec.get('last')})")
        agree_pos = sec["pos"] >= 2 and sec["neg"] == 0
        agree_neg = sec["neg"] >= 2 and sec["pos"] == 0
        v = ("ok" if agree_pos else "warn" if agree_neg else "na") if long_ else ("ok" if agree_neg else "warn" if agree_pos else "na")
        return _m(role, v, say)
    return _m(role, "na", f"لا رأيَ لتقارير الأبحاث في الشركة ولا في قطاعها {span}")


def brief(d: dict | None = None) -> dict:
    """للجواب في تيليجرام: القطاعاتُ المستهدفة والمتحفَّظ عليها، والمؤشّراتُ، وتقريرُنا اليوميّ — بلا أسماء البيوت."""
    d = d or current()
    return {"ما قرأه": f"{d.get('n', 0)} تقريراً ({d.get('from')} — {d.get('to')})",
            "قطاعات مستهدفة": d.get("pos", []), "قطاعات متحفَّظ عليها": d.get("neg", []),
            "رأيها في الشركات": {s: {"الرأي": "إيجابي" if a["net"] > 0 else "سلبي" if a["net"] < 0 else "محايد", "أحدثه": a.get("last"),
                                    **({"المستهدف": a["target"]} if a.get("target") else {})} for s, a in (d.get("companies") or {}).items()},
            "مؤشرات اقتصادية": [f"[{m['date']}] {_clean(m['text'])}" for m in (d.get("macro") or [])],
            "مخاطر": [f"[{r['date']}] {_clean(r['text'])}" for r in (d.get("risks") or [])],
            "التقرير اليومي": {k: v for k, v in (d.get("daily") or {}).items() if k in ("date", "headline", "watch")}}
