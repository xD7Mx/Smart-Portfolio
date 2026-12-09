#!/usr/bin/env python3
"""حارسُ D983 — أحداثُ رأس المال مفهومة: «تجزئة» بمعاملها الرسميّ، والعمليّةُ الواحدة حدثٌ واحدٌ بمراحله.

المالك 2026-12-08: «أمام التعاونية للتأمين وجدتُ S في 6/9/2026 وأخرى في 30/9/2026 — الكلامُ غيرُ مفهوم. يجب أن يوضّح التجزئةَ باسم تجزئة،
وبجانبها معاملُها الرسميّ مثل تريدنق فيو؛ إذا في توزيع كذا، وإذا في تجزئة كذا».
قِيس على الخادم (‏deliver_corp_events_probe): منحةُ التعاونية (‏8010) سبعةُ إفصاحاتٍ في المخزن — التوصية 04-23 · الدعوة 08-06 (ومعها تصحيحٌ)
· إعلانٌ تكميليّ 08-09 · التصويت 08-30 · نتائجُ الجمعية 09-06 · إيداعُ الكسور 09-30 — فرُسمت «S» مرّتين (النافذتان) وعُدّت في القائمة ثمانياً،
ولا نسبةَ فيها: العنوانُ لا يحملها، ونصُّ الإفصاح يحملها («منح سهم واحد لكل سهمين» · «عدد الأسهم قبل الزيادة 150,000,000 · بعدها 225,000,000»).

  ١ المعاملُ من نصّ الإفصاح: عددُ الأسهم قبل وبعد أوّلاً، ثمّ نسبةُ المنحة، ثمّ القيمةُ الاسمية (عربيٌّ وإنجليزيّ) — وما لا نسبةَ فيه لا يُخمَّن
  ٢ منحةُ التعاونية حدثٌ واحدٌ «تجزئة 3:2» نافذٌ بتاريخ إقرار الجمعية (2026-09-06) بمراحله الخمس بتواريخها، وسطرُه «بمنح سهمٍ مجانيٍّ لكلّ
    سهمين · عددُ الأسهم من 150 مليون إلى 225 مليون» — ومنحةُ 2023 حدثٌ آخر؛ وبلا نسبةٍ مقروءةٍ معاملُه «غير متوفّر» (‏null) لا رقمٌ مختلَق
  ٣ قراءةُ المعامل: رابطُ الإفصاح يُطابَق ولو كان العنوانُ المخزَّن مقطوعاً (200 حرف)، والنتيجةُ في الكاش (لا مخزنَ يُكتب من العرض)، ولا تُعاد
    قراءتُها في الطلب التالي، ولا تتجاوز حدَّها في المرّة
  ٤ الواجهة: المعاملُ بجانب الاسم في القائمة وبطاقة الرسم (أو «المعاملُ غير متوفّر»)، والمراحلُ سطرٌ بتواريخها، والتوزيعُ «كذا ريال للسهم»
  ٥ والرسمُ يضع «S» واحدةً للعمليّة الواحدة (حدثٌ واحدٌ نافذ)
  ٦ والمعاملُ في وحدة العرض — ملفُّ المحرّك المجمَّد (‏capital_events · D635) لا يُمسّ
  ٧–١٠ ممّا قِيس على الخادم بعد النشر: النسبةُ في التوصية وحدَها (الرياض) · عمليّةٌ امتدّت 208 أيّام و«Extra Ordinary» و«تقريباً» (الفرنسيّ)
    · وعددُ الأسهم بصيغةٍ واحدة

    python3 scripts/audit/corp_split_d983.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d983_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ.setdefault("JWT_SECRET", "d983-local-only-0123456789abcdef0123")
os.environ.setdefault("APP_PASSWORD", "pw-d983")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import capital_events as CAP  # noqa: E402
from app.services import corp_events as CE  # noqa: E402
from app.services import capital_ratio as CR  # noqa: E402
from app.services import cache  # noqa: E402

# ١ المعاملُ من النصّ — نصوصُ التعاونية كما جُلبت من الخادم، وصيغٌ أخرى
REC = ("مقدمة | قرر مجلس إدارة الشركة التعاونية للتأمين التوصية للجمعية العامة غير العادية بزيادة رأس مال الشركة بنسبة 50% عن طريق منح أسهم "
       "للمساهمين وذلك برسملة 750 مليون ريال سعودي من الأرباح المبقاة ومنح سهم واحد لكل سهمين يملكها المساهم وقت الاستحقاق.\n"
       "رأس المال قبل الزيادة | 1,500,000,000\nرأس المال بعد الزيادة | 2,250,000,000\nعدد الاسهم الممنوحة لكل سهم | منح سهم واحد مقابل كل سهمين")
EGM = ("• القيمة الأسمية لرأس المال قبل الزيادة: 1,500,000,000ريال سعودي.\n• عدد الأسهم قبل الزيادة: 150,000,000 سهم.\n"
       "• عدد الأسهم بعد الزيادة: 225,000,000 سهم.\n• عدد الأسهم الممنوحة لكل سهم: منح سهم واحد لكل سهمين يملكها المساهم.")
CASES = [(REC, (3, 2)), (EGM, (3, 2)), ("تجزئة القيمة الاسمية للسهم من 10 ريالات إلى 1 ريال", (10, 1)),
         ("منح سهم واحد لكل أربعة أسهم", (5, 4)), ("منح 3 أسهم مجانية لكل 10 أسهم", (13, 10)),
         ("one bonus share for every ten shares held", (11, 10)), ("The par value will change from SAR 10 to SAR 2", (5, 1)),
         ("عدد الأسهم قبل التخفيض: 300,000,000\nعدد الأسهم بعد التخفيض: 200,000,000", (2, 3)),
         ("عدد الاسهم الممنوحة لكل سهم | غير محدد", None), ("رأس المال 1,000,000", None), ("", None)]
got = []
for t, want in CASES:
    r = CR.parse_ratio(t)
    got.append(((r["to"], r["from"]) if r else None) == want)
r2 = CR.parse_ratio(EGM) or {}
check(all(got) and r2.get("how") == "shares" and r2.get("before") == 150_000_000 and r2.get("after") == 225_000_000,
      "١ المعاملُ من نصّ الإفصاح: الأسهمُ قبل وبعد (3:2) · المنحة (5:4 · 13:10 · 11:10) · القيمةُ الاسمية (10:1 · 5:1) · التخفيض (2:3) — ولا تخمين",
      str([i for i, ok in enumerate(got) if not ok] or "كلُّها"))

# ٢ التعاونية كما في المخزن
EV = [("increase", "2023-08-07", "The Company for Cooperative Insurance (TAWUNIYA) invites its shareholders to attend the Extraordinary General Meeting which includes the increase of the company’s capital (First Meeting) via modern te"),
      ("bonus", "2023-09-19", "The Company for Cooperative Insurance (TAWUNIYA) Announces the Deposit of Sums Resulting from Selling Fractional Stocks Following Increase of the Company’s Capital in the Accounts of Eligible Sharehol"),
      ("bonus", "2026-04-23", "The Company for Cooperative Insurance announces the Board of Directors' recommendation to increase Tawuniya’s capital by granting bonus shares."),
      ("bonus", "2026-08-06", "Correction announcement from The Company for Cooperative Insurance (TAWUNIYA) in regards to the invitation of its shareholders to attend the Extraordinary General Meeting which includes the increase o"),
      ("bonus", "2026-08-06", "The Company for Cooperative Insurance (TAWUNIYA) invites its shareholders to attend the Extraordinary General Meeting which includes the increase of the company’s capital (First Meeting) via modern te"),
      ("bonus", "2026-08-09", "A supplementary announcement from The Company for Cooperative Insurance (TAWUNIYA) inviting its shareholders to attend the Extraordinary General Meeting regarding the capital increase (First Meeting) "),
      ("bonus", "2026-08-30", "The Company for Cooperative Insurance announces the start of electronic voting on the items of the Extraordinary General Assembly meeting which includes the increase of the company’s capital (First me"),
      ("bonus", "2026-09-06", "The Company for Cooperative Insurance Announces the Results of the Extraordinary General Assembly Meeting which includes an increase of the company’s capital (First Meeting)."),
      ("bonus", "2026-09-30", "The Company for Cooperative Insurance (TAWUNIYA) Announces the Deposit of Sums Resulting from Selling Fractional Stocks Following Increase of the Company’s Capital in the Accounts of Eligible Sharehol")]
CAP._store = lambda: {"8010": {"h": "2026-12-01", "ev": [{"k": k, "d": d, "t": t} for k, d, t in EV]}}
bare = CE.capital("8010")
STEPS = [("2026-04-23", "توصيةُ مجلس الإدارة"), ("2026-08-06", "دعوةُ الجمعية"), ("2026-08-30", "التصويتُ الإلكترونيّ"), ("2026-09-06", "إقرارُ الجمعية"),
         ("2026-09-30", "إيداعُ مبالغ الكسور")]
b26 = next((e for e in bare if e["d"].startswith("2026")), {})
check(len(bare) == 2 and b26.get("d") == "2026-09-06" and b26.get("done") and b26.get("label") == "تجزئة" and b26.get("letter") == "S"
      and "factor" in b26 and b26["factor"] is None and b26.get("title") == "" and [(s["d"], s["s"]) for s in b26.get("steps") or []] == STEPS,
      "٢ بلا نسبةٍ مقروءة: عمليّةُ 2026 حدثٌ واحدٌ «تجزئة» نافذٌ في 09-06 بمراحله الخمس، ومعاملُه «غير متوفّر» لا رقمٌ مختلَق — ومنحةُ 2023 حدثٌ آخر",
      f"{len(bare)} حدث · {b26.get('d')} · {b26.get('factor')!r}")


# ٣ قراءةُ المعامل من الإفصاح (قائمةٌ وتفاصيلُ مزيّفةٌ بنصوص الخادم)
async def run3():
    from app.services import tadawul_disclosure as TD
    calls = {"list": 0, "detail": 0}

    async def list_for(sym, size=40):
        calls["list"] += 1
        return [{"date": d, "title": t + " (full title continues)", "url": f"https://www.saudiexchange.sa/x/{i}"} for i, (k, d, t) in enumerate(EV)]

    async def detail(url):
        calls["detail"] += 1
        i = int(url.rsplit("/", 1)[1])
        d = EV[i][1]
        return {"title": "", "text": EGM if d == "2026-09-06" else REC if d == "2026-04-23" else "إعلانٌ بلا نسبة."}
    TD.list_for, TD.detail = list_for, detail
    n1 = await CR.fill_ratios("8010")
    c1 = dict(calls)
    n2 = await CR.fill_ratios("8010")
    return n1, c1, n2, dict(calls)
n1, c1, n2, c2 = asyncio.run(run3())
full = CE.capital("8010")
f26 = next((e for e in full if e["d"].startswith("2026")), {})
src_ce = (ROOT / "backend/app/services/corp_events.py").read_text(encoding="utf-8")
check(n1 == 1 and c1["detail"] == 1 and n2 == 0 and c2["detail"] == 1 and f26.get("factor") == "3:2"
      and f26.get("title") == "بمنح سهمٍ مجانيٍّ لكلّ سهمين · عددُ الأسهم من 150 مليون إلى 225 مليون"
      and cache.get("capev:ratio:try:8010") and "lastgood.save" not in src_ce and "CR.fill_ratios(sym)" in src_ce,
      "٣ المعاملُ يُقرأ من الإفصاح (العنوانُ المخزَّن المقطوع يطابق رابطَه) — نتائجُ الجمعية أوّلاً، وما جاورها لا يُقرأ بعد أن عُرفت النسبة — "
      "إلى الكاش وحده، ولا يُعاد في الطلب التالي — "
      "فتصير «تجزئة 3:2» بسطرها", f"قُرئ {n1} · ثمّ {n2} · تفاصيل {c2['detail']} · {f26.get('factor')} · {f26.get('title')}")

# ٤ الواجهة
ce = (ROOT / "frontend/src/components/chart/CorpEvents.tsx").read_text(encoding="utf-8")
pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
check('data-role="ce-factor"' in ce and 'data-role="ce-factor-na"' in ce and "المعاملُ غير متوفّر" in ce and 'data-role="ce-steps"' in ce
      and "perShare(e.amount, sa)" in ce and '"ريال" : "دولار"} للسهم' in ce
      and 'data-role="pc-evpop-factor"' in pc and 'data-role="pc-evpop-steps"' in pc and "evSub(e, sa)" in pc
      and ".ce-factor, .pc-evpop-factor {" in css and "var(--ev-orange)" in css.split(".ce-factor, .pc-evpop-factor {")[1].split("}")[0],
      "٤ الواجهة: المعاملُ بجانب الاسم (أو «المعاملُ غير متوفّر») في القائمة وبطاقة الرسم، والمراحلُ بتواريخها، والتوزيعُ «كذا ريال للسهم»")

# ٥ «S» واحدةٌ للعمليّة على الرسم: حدثٌ نافذٌ واحدٌ في 2026 (‏corpBadges يرسم النافذَ وحدَه)
done26 = [e for e in full if e["d"].startswith("2026") and e["done"] and e["letter"] == "S"]
check(len(done26) == 1 and "!e.done && e.k !== \"earnings\"" in pc, "٥ الرسمُ يضع «S» واحدةً لمنحة 2026 لا اثنتين", f"{[e['d'] for e in done26]}")

# ٧ ‏بنك الرياض 2026 (قِيس على الخادم): النسبةُ في التوصية وحدَها — نتائجُ الجمعية والإيداعُ والتصويتُ بلا نسبة — فتُقرأ في المرّة الأولى
RB = [("bonus", "2026-02-02", "Riyad Bank announces the Board of Directors recommendation to increase capital through granting bonus shares"),
      ("bonus", "2026-03-15", "Riyad Bank invites its shareholders to attend the Extraordinary General Assembly Meeting including the capital increase"),
      ("bonus", "2026-03-31", "Riyad Bank announces the start of electronic voting on the Extraordinary General Assembly Meeting"),
      ("bonus", "2026-04-06", "Riyad Bank announces the results of the Extraordinary General Assembly Meeting including the capital increase"),
      ("bonus", "2026-04-23", "Riyad Bank announces the deposit of sums resulting from selling fractional shares following the capital increase")]
CAP._store = lambda: {"1010": {"h": "2026-12-01", "ev": [{"k": k, "d": d, "t": t} for k, d, t in RB]}}
TXT = {"2026-02-02": "عدد الاسهم الممنوحة لكل سهم | سهم واحد لكل ثلاثة أسهم.", "2026-04-23": "متوسط سعر البيع لكل سهم | 21.56"}


async def run7():
    from app.services import tadawul_disclosure as TD
    seen = []

    async def list_for(sym, size=40):
        return [{"date": d, "title": t, "url": f"https://www.saudiexchange.sa/r/{i}"} for i, (k, d, t) in enumerate(RB)]

    async def detail(url):
        d = RB[int(url.rsplit("/", 1)[1])][1]
        seen.append(d)
        return {"title": "", "text": TXT.get(d, "إعلانٌ بلا نسبة.")}
    TD.list_for, TD.detail = list_for, detail
    await CR.fill_ratios("1010")
    return seen
seen = asyncio.run(run7())
rb = next((e for e in CE.capital("1010")), {})
check(rb.get("factor") == "4:3" and seen[:2] == ["2026-04-06", "2026-02-02"] and "2026-04-23" not in seen and rb.get("d") == "2026-04-06",
      "٧ النسبةُ في التوصية وحدَها (بنك الرياض): نتائجُ الجمعية ثمّ التوصية تُقرآن أوّلاً — لا الإيداعُ ولا التصويت — فتصير «تجزئة 4:3» في المرّة الأولى",
      f"قُرئ {seen} · {rb.get('factor')}")

# ٨ ‏الفرنسيّ 2024 (قِيس): التوصيةُ 05-30 ثمّ الإقرار 12-24 بعد 208 أيّام عمليّةٌ واحدة (المدى بين الإفصاحين المتتاليين)، و«Extra Ordinary» نتائجُ
# جمعيّة؛ والتوصيةُ بعد عمليّةٍ نافذةٍ عمليّةٌ جديدة؛ و«1 سهم لكل 1 سهم مملوك تقريباً» ‏2:1 «تقريباً»
BSF = [("bonus", "2024-05-30", "Banque Saudi Fransi announces the Board of Directors recommendation to increase its capital by granting bonus shares"),
       ("bonus", "2024-10-14", "Banque Saudi Fransi invites its shareholders to attend the Extraordinary General Assembly Meeting"),
       ("bonus", "2024-12-02", "Banque Saudi Fransi invites its shareholders to attend the Extraordinary General Assembly Meeting (Second Meeting)"),
       ("bonus", "2024-12-24", "Banque Saudi Fransi announces the results of the Extra Ordinary General Assembly Meeting which includes the capital increase"),
       ("bonus", "2025-01-13", "Banque Saudi Fransi announces the deposit of sums resulting from selling fractional shares"),
       ("bonus", "2025-04-01", "Banque Saudi Fransi announces the Board of Directors recommendation to increase its capital by granting bonus shares")]
CAP._store = lambda: {"1050": {"h": "2026-12-01", "ev": [{"k": k, "d": d, "t": t} for k, d, t in BSF]}}
e24 = [x for x in CAP.events_of("1050") if x["d"] == "2024-12-24"][0]
cache.set(f"capev:ratio:1050:{CR.ev_key(e24)}", CR.parse_ratio("عدد الاسهم الممنوحة لكل سهم | 1 سهم لكل 1 سهم مملوك تقريباً."), 60)
bs = CE.capital("1050")
b24 = next((e for e in bs if e["d"] == "2024-12-24"), {})
check(len(bs) == 2 and b24.get("done") and b24.get("factor") == "2:1" and "تقريباً" in (b24.get("title") or "")
      and [x["s"] for x in b24.get("steps") or []] == ["توصيةُ مجلس الإدارة", "دعوةُ الجمعية", "إقرارُ الجمعية", "إيداعُ مبالغ الكسور"]
      and bs[1].get("d") == "2025-04-01" and not bs[1].get("done"),
      "٨ عمليّةُ الفرنسيّ 2024 واحدةٌ (المدى بين الإفصاحين المتتاليين) بإقرار «Extra Ordinary» ومعاملِها 2:1 «تقريباً» — والتوصيةُ بعد النافذة عمليّةٌ جديدة",
      f"{[(e['d'], e.get('factor'), e['done']) for e in bs]} · {b24.get('title')}")
check(CE._mil(1_025_000_000) == "1,025 مليون" and CE._mil(1_281_250_000) == "1,281.25 مليون" and CE._mil(150_000_000) == "150 مليون",
      "٩ عددُ الأسهم بصيغةٍ واحدة («1,025 مليون إلى 1,281.25 مليون» لا «1025 مليون إلى 1,281,250,000»)")

# ١٠ بعد نشر ‏D985 (قِيس على الخادم): عنوانُ نتائج العربيّ الوطنيّ في «تداول» مقطوعٌ «…Announces the Results of its»، وإيداعُ كسوره لا يطابق
# نمطَ المحرّك — فيُعرفان نافذَين في العرض؛ ومعاملُ الفرنسيّ الدقيق «56:27» يُعرض «2.074:1»
ANB = [("bonus", "2024-02-07", "The Arab National Bank Announces the Board of Directors' Recommendation to Increase the Capital by Granting Bonus Shares to the Shareholders"),
       ("bonus", "2024-04-28", "The Arab National Bank invites its shareholders to attend the Extraordinary General Assembly Meeting which includes the Capital Increase (First Meeting) by Means of Modern Technology."),
       ("bonus", "2024-05-21", "The Arab National Bank Announces the Results of its \nExtra Ordinary General Assembly Meeting which includes the Capital Increase (first meeting)"),   # كما خُزّن حرفاً (بسطره الجديد)
       ("bonus", "2024-06-03", "The Arab National Bank Announces the Deposit of the Fractions Shares Sale Proceeds Arising out of the Capital Increase into the Eligible Shareholders’ Accounts")]
CAP._store = lambda: {"1080": {"h": "2026-12-01", "ev": [{"k": k, "d": d, "t": t} for k, d, t in ANB]}}
an = CE.capital("1080")
a0 = an[0] if an else {}
an_cut = CE.step_of("The Arab National Bank Announces the Results of its ")
check(an_cut == "إقرارُ الجمعية" and len(an) == 1 and a0.get("done") and a0.get("d") == "2024-05-21" and "إقرارُ الجمعية" in [x["s"] for x in a0.get("steps") or []]
      and "إعلان" not in [x["s"] for x in a0.get("steps") or []]
      and CE.factor_text({"to": 56, "from": 27}) == "2.074:1" and CE.factor_text({"to": 3, "from": 2}) == "3:2" and CE.factor_text({"to": 2, "from": 3}) == "2:3"
      and CE.factor_text({"to": 27, "from": 56}) == "1:2.074",
      "١٠ نتائجُ جمعيّةٍ بعنوانٍ مقطوع («Results of its ⏎ Extra Ordinary…» كما خُزّن، أو مقطوعاً) وإيداعُ كسورٍ خارجَ نمط المحرّك نافذان في العرض، والمعاملُ الدقيقُ غيرُ الصغير عشريّ («2.074:1»)",
      f"{[(e['d'], e['done'], [x['s'] for x in e['steps']]) for e in an]}")

# ٦ ملفُّ المحرّك المجمَّد لا يُمسّ (‏D635 — قِيس في اللجنة 176: كان المعاملُ في capital_events فتغيّرت بصمةُ المحرّك بلا تقرير بوابة)
src_cap = (ROOT / "backend/app/services/capital_events.py").read_text(encoding="utf-8")
check("parse_ratio" not in src_cap and "fill_ratios" not in src_cap and "from app.services.capital_events import events_of, effective"
      in (ROOT / "backend/app/services/capital_ratio.py").read_text(encoding="utf-8"),
      "٦ المعاملُ في وحدة العرض (‏capital_ratio) تقرأ أحداثَ المحرّك ولا تغيّره — ملفُّ المحرّك المجمَّد (‏capital_events) لا يُمسّ")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
