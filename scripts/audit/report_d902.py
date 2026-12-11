#!/usr/bin/env python3
"""حارسُ D902 — التقريرُ اليوميّ بأمر المالك (2026-12-03): «جداولُ كثيرةٌ لا أستفيد منها — أعطِ بدلاً منها مساحةً أطول للأخبار المحلية والعالمية،
واستبدل جدولين غيرَ مهمّين بأفضل أسهم التوزيعات المنتظمة حتى تاريخ اليوم وبالتملّك الأجنبيّ بالقيمة وبالنسبة حتى تاريخ إصدار التقرير — من
«تداول» الرسمية».

  ١ الانتظام: الربعيُّ أربعةٌ بفواصل 60–125 يوماً والنصفيُّ ثلاثةٌ بفواصل 150–215 وآخرُها لم يشخ؛ والخفضُ فوق العُشر والانقطاعُ يُسقطان؛
    والعائدُ مجموعُ سنةٍ (أربعةٌ أو اثنان) ÷ الإغلاق، والقادمُ المعلَنُ يُحسب ويوسَم، والأحقّيةُ الواحدةُ توزيعٌ واحد.
  ٢ الترتيب: أعلى العوائد بين المنتظمين — بلا صناديق ولا سهمٍ بلا سعرٍ ولا عائدٍ غيرِ معقول — وعشرةٌ على الأكثر.
  ٣ قطعةُ «تداول» كما أعادتها حرفاً: الفعليةُ والحدُّ والاستراتيجيون وتاريخُ التحديث.
  ٤ التملّك: القيمةُ = النسبةُ × القيمةِ السوقية، والترتيبان، والقراءةُ الأقدمُ من أسبوعٍ تغيب، والتغطيةُ دون أربعة أخماسٍ لا جدول.
  ٥ صفحةُ الشركة تُقرأ مرّةً للتوزيعات والملكية معاً (ذاكرةُ ربع ساعة)، والقراءةُ اليومية تُحفظ بتاريخها ولا يُكتب ما لم يُقرأ.
  ٦ المسحةُ اليومية تقرأ الملكيةَ من الصفحة نفسِها لكلّ شركةٍ غيرِ صندوق، والتقريرُ يحسب القسمين ويعيد قراءةَ المرشّحين.
  ٧ الورقة: القسمان في مكانَي الجداول الثلاثة المحذوفة، والأخبارُ عشرٌ وعشر، والقديمُ لا يدّعي غيابهما، والفارغُ «غيرُ متوفّر».
  ٨ قسمُ الأبحاث يكتب عشراً وعشراً (النموذجُ والبديلُ معاً)، ومتّسعُ ردّه يكفي.
  ٩ الطباعةُ الحقيقية بأقصى المحتوى: الصفحتان الأولى والثانية تسعان الورقةَ بلا قصّ.

    python3 scripts/audit/report_d902.py
"""
import os, pathlib, re, shutil, subprocess, sys, tempfile, time   # noqa: E401
_SB = tempfile.mkdtemp(prefix="sp_d902_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import asyncio  # noqa: E402
from datetime import date, timedelta  # noqa: E402
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import lastgood, report_stats as RS, research_paper as RP, tadawul_ownership as TO  # noqa: E402

T = date(2026, 12, 3)


def drows(spec):
    return [{"eligibility": (T - timedelta(days=d)).isoformat(), "amount": a, "paid": None, "announced": None, "method": None} for d, a in spec]


# ── ١ الانتظام
Q = drows([(380, .55), (290, .55), (200, .55), (110, .55), (20, .55)])
g = RS.regularity(Q, T)
cases = {"خفضٌ 15%": drows([(290, .6), (200, .6), (110, .51), (20, .51)]), "انقطاعُ ربع": drows([(380, .5), (290, .5), (90, .5), (0, .5)]),
         "شائخ": drows([(400, .5), (310, .5), (220, .5), (130, .5)]), "سنويٌّ خفّض": drows([(1100, 1), (730, 1), (365, .8)]),
         "نصفيٌّ خفّض": drows([(380, 1.0), (200, .8), (20, .7)])}
semi = RS.regularity(drows([(560, .5), (380, 1.0), (200, .5), (20, 1.0)]), T)
# ‏D902 (قِيس على الخادم): المرحليُّ في أغسطس والنهائيُّ بعد الجمعية في أبريل — فاصلاهما 122 و243 يوماً، وهما منتظمان
asym = RS.regularity([{"eligibility": d, "amount": a} for d, a in (("2025-04-20", 1.0), ("2025-08-20", .5), ("2026-04-20", 1.0), ("2026-08-20", .5))], T)
annual = RS.regularity(drows([(1100, 1), (730, 1), (365, 1.1), (10, 1.1)]), T)
up = RS.regularity(drows([(250, .3), (160, .3), (70, .3), (-15, .3)]), T)
dup = RS.regularity(drows([(290, .5), (200, .5), (110, .5), (20, .4), (20, .1)]), T)
check(g and g["freq"] == 4 and abs(g["annual"] - 2.2) < 1e-9 and not g["upcoming"] and all(RS.regularity(v, T) is None for v in cases.values())
      and semi and semi["freq"] == 2 and abs(semi["annual"] - 1.5) < 1e-9 and up and up["upcoming"] and abs(up["annual"] - 1.2) < 1e-9
      and dup and abs(dup["last"] - .5) < 1e-9 and asym and asym["freq"] == 2 and abs(asym["annual"] - 1.5) < 1e-9
      and annual and annual["freq"] == 1 and abs(annual["annual"] - 1.1) < 1e-9,
      "١ الانتظام بالسنة: ربعيٌّ ونصفيٌّ — ولو تباعد المرحليُّ والنهائيّ (122 · 243 يوماً) ويُقارن كلٌّ بنظيره — وسنويٌّ ثلاثَ سنوات؛ والخفضُ فوق العُشر "
      "والانقطاعُ والشائخُ خارجه، والقادمُ يُحسب ويوسَم",
      f"ربعيّ {g and g['annual']} · نصفيّ {semi and semi['annual']} · متباعد {asym and asym['annual']} · سنويّ {annual and annual['annual']} · "
      f"قادم {up and up['upcoming']} · المرفوضة {[k for k, v in cases.items() if RS.regularity(v, T)]}")

# ── ٢ الترتيب
tables = {"7010": Q, "2222": drows([(290, .33), (200, .33), (110, .33), (20, .33)]), "4190": drows([(290, .3), (200, .3), (110, .3), (20, .3)]),
          "4330": drows([(290, .2), (200, .2), (110, .2), (20, .2)]), "9999": drows([(290, 5), (200, 5), (110, 5), (20, 5)]),
          "1111": cases["خفضٌ 15%"], "4555": drows([(290, .1), (200, .1), (110, .1), (20, .1)])}
prices = {"7010": 42.3, "2222": 25.9, "4190": 25.5, "4330": 9.0, "9999": 20.0, "1111": 10.0, "4555": None, "1120": 64.0}
secs = {"4330": "الصناديق العقارية المتداولة"}
rd = RS.regular_dividends(prices, {"7010": "اس تي سي"}, secs, T, lambda s: tables.get(s) or [])
ys = [(r["symbol"], r["yield"]) for r in rd["rows"]]
check([s for s, _ in ys] == ["7010", "2222", "4190"] and ys[0][1] == round(2.2 / 42.3 * 100, 2) and rd["rows"][0]["name"] == "اس تي سي"
      and rd["rows"][0]["freq_ar"] == "ربعي" and rd["regular"] == 3 and rd["scanned"] == 5
      and len(RS.regular_dividends({str(i): 20.0 for i in range(30)}, {}, {}, T, lambda s: Q)["rows"]) == 10,
      "٢ الترتيبُ بعائد سنةٍ على الإغلاق بين المنتظمين — بلا ريت ولا سهمٍ بلا سعرٍ ولا عائدٍ غيرِ معقول (100%) ولا من خفّض — وعشرةٌ على الأكثر", str(ys))

# ── ٣ قطعةُ «تداول» كما أعادتها حرفاً (‏ownership_html_d708 — قِيست على الخادم)
FOREIGN = ('<div class="foreign_ownership"> <div class="total_foreign_ownership"> <ul> <li> <h2>Total Foreign ownership*</h2> '
           '<div class="max_actual"> <div class="max_limit"> <span>Maximum Limit (%)</span> <strong>49.00</strong> </div> '
           '<div class="actual"> <span>Actual (%)</span> <strong> 14.06 </strong> </div> </div> </li> <li> '
           '<h2>Foreign strategic investors ownership</h2> <div class="max_actual"> <div class="max_limit"> <span>Actual (%)</span> '
           '<strong> 0.00 </strong> </div> </div> </li> </ul> <div class="last_update"> Last updated on : 2026-12-02 </div> </div> </div>'
           '<script type="text/javascript"> var fr= [ { name: \'Total Foreign Ownership- Maximum Limit (%) \', y: 49.0 }, '
           '{ name: \'Total Foreign Ownership- Actual (%)\', y: 14.06 }, { name: \'Foreign Strategic Investors Ownership\', y: 0.0 }, ]; '
           'companyprofile.foreignGraph(fr); </script>')
fs = TO.foreign_summary(TO.parse_response("foreign", FOREIGN))
check(fs == {"actual": 14.06, "limit": 49.0, "strategic": 0.0, "at": "2026-12-02"} and TO.foreign_summary([]) is None,
      "٣ قطعةُ «تداول» كما أعادتها: الفعليةُ 14.06 والحدُّ 49 والاستراتيجيون 0 وتاريخُ التحديث — وبلا فعليةٍ لا قراءة", str(fs))

# ── ٤ التملّك
rd_ = lambda pct, days: {"actual": pct, "at": (T - timedelta(days=days)).isoformat()}   # noqa: E731
reads = {"1120": rd_(14.04, 1), "2222": rd_(0.72, 1), "1180": rd_(18.59, 1), "8313": rd_(42.6, 1), "4190": rd_(22.53, 1),
         "7010": rd_(9.92, 9), "4330": rd_(30.0, 1), "2010": rd_(7.07, 2)}
caps = {"1120": 366.9e9, "2222": 6326e9, "1180": 224.9e9, "4190": 17.0e9, "7010": 200e9, "2010": 142e9}
fo = RS.foreign_ownership(caps, {"1120": "الراجحي"}, {"4330": "الصناديق العقارية المتداولة"}, reads, T, universe=7)
bv = [(x["symbol"], round(x["value"] / 1e9, 2)) for x in fo["by_value"]]
bp = [(x["symbol"], x["pct"]) for x in fo["by_pct"]]
low = RS.foreign_ownership(caps, {}, {"4330": "الصناديق العقارية المتداولة"}, reads, T, universe=50)
check(bv[:3] == [("1120", 51.51), ("2222", 45.55), ("1180", 41.81)] and bp[0] == ("8313", 42.6) and "7010" not in dict(bp) and "4330" not in dict(bp)
      and "8313" not in dict(bv) and fo["count"] == 6 and fo["with_value"] == 5 and abs(fo["total"] - sum(caps[s] * reads[s]["actual"] / 100 for s in
      ("1120", "2222", "1180", "4190", "2010"))) < 1 and fo["as_of"] == (T - timedelta(days=1)).isoformat() and fo["by_value"][0]["name"] == "الراجحي"
      and low["by_value"] == [] and low["by_pct"] == [] and low["total"] is None and low["count"] == 6,
      "٤ القيمةُ = النسبةُ × القيمةِ السوقية (الراجحي 51.51 · أرامكو 45.55 · الأهلي 41.81 مليار)، والنسبةُ ترتيبٌ ثانٍ (رسن 42.6%)، والأقدمُ من أسبوعٍ "
      "والصناديقُ تغيب، وبلا قيمةٍ سوقيةٍ يبقى في النسبة وحدها — والتغطيةُ دون أربعة أخماسٍ لا جدولَ ولا إجماليّ",
      f"{bv[:3]} · {bp[:2]} · تغطية {fo['count']}/{fo['universe']}")

# ── ٥ الصفحةُ مرّة، والقراءةُ تُحفظ بتاريخها
from app.services import tadawul_http as TH, tadawul_market as TM  # noqa: E402
PAGE = ('<html><head><base href="https://www.saudiexchange.sa/wps/portal/saudiexchange/hidden/company-profile-main/!ut/p/z1/04_abc/">'
        '</head><body><a href="p0/IZ7_5A602H80O0HTC060SG6UT81216=CZ6_5A602H80O0HTC060SG6UT81CH7=NJforeginOwnerShip=/">x</a>'
        '<table id="companyDividends"></table></body></html>')
calls: list = []


async def fake_fetch(url, params=None, referer=None, timeout=45):
    calls.append(url)
    if "NJforeginOwnerShip" in url:
        return 200, (FOREIGN if (params or {}).get("symbol") == "1120" else "<div>لا بيانات</div>")
    return 200, PAGE
TH.fetch = fake_fetch
TM.row_for = lambda s: {"company_url": f"/wps/portal/saudiexchange/hidden/company-profile-main?companySymbol={s}"}
TO._PAGES.clear()
p1 = asyncio.run(TO.company_page("1120"))
p2 = asyncio.run(TO.company_page("1120.SR"))
n_after_two = len(calls)
TO._PAGES["1120"] = (time.monotonic() - TO.PAGE_TTL - 1, p1)
asyncio.run(TO.company_page("1120"))
n_after_expiry = len(calls)
r1 = asyncio.run(TO.refresh_foreign("1120"))
n_after_foreign = len(calls)
saved = lastgood.load("fo:1120") or {}
r2 = asyncio.run(TO.refresh_foreign("2222"))
for i in range(TO.PAGE_MAX + 5):
    asyncio.run(TO.company_page(f"{3000 + i}"))
check(p1 == p2 == PAGE and n_after_two == 1 and n_after_expiry == 2 and n_after_foreign == 3 and r1.get("ok")
      and saved.get("actual") == 14.06 and saved.get("at") == "2026-12-02" and saved.get("read") == date.today().isoformat()
      and not r2.get("ok") and lastgood.load("fo:2222") is None and len(TO._PAGES) <= TO.PAGE_MAX,
      "٥ الصفحةُ تُقرأ مرّةً في ربع ساعة (ثمّ تُجدَّد) وللملكية نداءٌ واحدٌ فوقها، والقراءةُ تُحفظ بتاريخ «تداول» ويوم القراءة — وما لا فعليةَ فيه لا يُكتب، "
      "والذاكرةُ لا تتجاوز حدَّها", f"طلبات {n_after_two}/{n_after_expiry}/{n_after_foreign} · {saved}")

# ── ٦ القراءةُ اليومية والتقرير
from app.services import tadawul_dividends as TD  # noqa: E402
_seq: list = []
_r0, _f0 = TD.read, TO.refresh_foreign


async def _rd(sym):
    _seq.append(("div", sym))
    return {"ok": True} if sym != "2222" else None


async def _fo(sym):
    _seq.append(("fo", sym))
    if sym == "7010":
        raise RuntimeError("انقطاع")
    return {"ok": True}
TD.read, TO.refresh_foreign = _rd, _fo
from app.data.market_universe import MARKET_UNIVERSE as _U  # noqa: E402
_rep = asyncio.run(RS.refresh_all())
TD.read, TO.refresh_foreign = _r0, _f0
_fund_syms = {s for s, v in _U.items() if (v or {}).get("sector") in RS.FUND_SECTORS}
_pos: dict = {}
for _i, _k in enumerate(_seq):
    _pos.setdefault(_k, _i)
_order_ok = bool(_pos) and all(("div", s_) in _pos and _pos[("div", s_)] < i_ for (k_, s_), i_ in _pos.items() if k_ == "fo")
sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
sw = (ROOT / "backend/app/services/market_valuation_sweep.py").read_text(encoding="utf-8")
check(_rep["companies"] > 200 and _rep["foreign"] == _rep["companies"] - 1 and _rep["dividends"] == _rep["companies"] - 1
      and not ({s for _, s in _seq} & _fund_syms) and _order_ok
      and 'CronTrigger(day_of_week="sun,mon,tue,wed,thu", hour=15, minute=14)' in sch and "job_report_stats" in sch
      and "refresh_foreign" not in sw,
      "٦ القراءةُ اليومية بعد الإغلاق (15:14) وقبل الكتابة (15:40): لكلّ شركةٍ غيرِ صندوقٍ جدولُ توزيعاتها ثمّ ملكيتُها من الصفحة نفسِها، وتعذُّرُ "
      "شركةٍ لا يُسقط الباقي — ومسحةُ التقييم (محرّكٌ مجمَّد) لا تُمسّ", str(_rep))
from app.services import tadawul_dividends as TD  # noqa: E402
refreshed: list = []


async def fake_read(sym):
    refreshed.append(sym)
    return {"ok": True}
TD.read = fake_read
for s, rows in tables.items():
    lastgood.save(f"div:tadawul:{s}", {"rows": rows})
for s, rec in (reads | {"9999": rd_(1.0, 1), "1111": rd_(2.0, 1)}).items():
    lastgood.save(f"fo:{s}", {**rec, "read": T.isoformat()})
rows_ = {s: {"price": p} for s, p in prices.items() if p} | {s: {"price": 50.0} for s in ("1180", "8313", "2010")}
fund = {s: {"shares": caps[s] / (rows_[s]["price"]), "verified": True} for s in caps if s in rows_}
out = asyncio.run(RP.report_tables(rows_, {}, secs, fund, T))
gsrc = (ROOT / "backend/app/services/research_paper.py").read_text(encoding="utf-8")
gat = gsrc[gsrc.index("async def gather("):gsrc.index("# ── أرشيفُ الجلسات الماضية")]
check(sorted(refreshed) == ["2222", "4190", "7010"] and [r["symbol"] for r in out["dividends"]["rows"]] == ["7010", "2222", "4190"]
      and out["foreign"]["by_value"] and "await report_tables(rows, names, sectors, fund, today)" in gat and "**stats" in gat,
      "٦ب التقريرُ يحسب القسمين عند كتابته، ويعيد قراءةَ جداول المرشّحين وحدهم قبل الترتيب (ما أُعلن اليومَ يدخل)",
      f"أُعيدت {sorted(refreshed)}")

# ── ٧ الورقة
bars, d, px = [], date(2025, 11, 1), 11000.0
while d <= T:
    if d.weekday() not in (4, 5):
        bars.append({"date": d.isoformat(), "open": px, "high": px + 60, "low": px - 50, "close": px + 15 * (1 if d.day % 3 else -2), "volume": 2e8})
        px = bars[-1]["close"]
    d += timedelta(days=1)
t = RP.technicals(bars)
SECT = ["المواد الأساسية", "إنتاج الأغذية", "التأمين", "السلع الرأسمالية", "إدارة وتطوير العقارات", "تجزئة وتوزيع السلع الكمالية", "الرعاية الصحية",
        "البنوك", "الخدمات الاستهلاكية", "التطبيقات وخدمات التقنية", "الخدمات المالية", "النقل", "الخدمات التجارية والمهنية", "الطاقة",
        "المرافق العامة", "تجزئة وتوزيع السلع الاستهلاكية", "الاتصالات", "الإعلام والترفيه", "الأدوية", "السلع طويلة الأجل", "المنتجات المنزلية والشخصية"]
mrows = {str(2000 + i): {"price": 20 + i, "prev_close": 20 + i - (i % 5 - 2) * .3, "change_pct": (i % 5 - 2) * 1.1, "turnover": 4e7 + i * 1e6} for i in range(84)}
mnames = {s: f"شركة الاختبار للصناعة والتجارة {i}" for i, s in enumerate(mrows)}
msecs = {s: SECT[i % len(SECT)] for i, s in enumerate(mrows)}
mfund = {s: {"shares": 1e8 + i * 1e7, "verified": True, "ni": 5e7, "eq": 9e8} for i, s in enumerate(mrows)}
tb = RP.market_tables(mrows, mnames, msecs, mfund, {})
LONG = "شركة الاختبار الوطنية للصناعة والتجارة والاستثمار والتطوير العقاري المحدودة"
q = lambda n, nm: [{"name": f"{nm} {i}", "close": 1000 + i, "d1": .4, "mtd": 1.2, "ytd": 8.5} for i in range(n)]   # noqa: E731
# ‏D954: أسماءُ المؤشّرات والعملات الحقيقية — فيختار الجدولُ الموحّدُ المهمَّ منها
_GN = [nm for _, nm in RP.GLOBAL]
_FN = [nm for _, nm in RP.FX]
DV = {"rows": [{"symbol": str(7000 + i), "name": f"الشركة السعودية للاتصالات {i}", "freq_ar": "ربعي", "last": .55, "eligibility": "2026-11-13",
                "upcoming": i == 0, "yield": 6.1 - i * .2} for i in range(10)], "regular": 31, "scanned": 240, "as_of": T.isoformat()}
FO = {"by_value": [{"symbol": str(1100 + i), "name": f"مصرف الراجحي {i}", "pct": 14.04, "value": 51.51e9 - i * 4e9} for i in range(10)],
      "by_pct": [{"symbol": str(8300 + i), "name": f"شركة رسن لتقنية المعلومات {i}", "pct": 42.6 - i * 2, "value": 1.2e9} for i in range(10)],
      "total": 289.4e9, "with_value": 241, "count": 250, "universe": 255, "as_of": "2026-12-02"}
news = lambda n, w: [{"text": f"{w} {i}: أعلنت الشركةُ عن نتائجَ ربعيةٍ بارتفاع صافي الربح 12.5% إلى 1,240 مليون ريال مقارنةً بالربع المماثل، "
                       f"وأوصى مجلسُ الإدارة بتوزيع 0.75 ريال للسهم عن النصف الثاني."} for i in range(n)]   # noqa: E731
m = {"date": T.isoformat(), "tasi": {"close": t["close"], "high": t["high"], "low": t["low"], "pct": t["chg_pct"], "chg": t["chg"]},
     "mt30": {"close": 1450.2, "high": 1460.1, "low": 1440.3, "pct": .4}, "tech": t,
     "breadth": {"up": 120, "down": 110, "unch": 20, "value": 5.1e9, "volume": 2.3e8, "trades": 410000}, **tb,
     "intraday": [{"t": f"{10 + i // 12:02d}:{(i % 12) * 5:02d}", "c": 11000 + i, "v": 1e6} for i in range(61)],
     "daily": [{"d": b["date"], "o": b["open"], "h": b["high"], "l": b["low"], "c": b["close"], "v": b["volume"]} for b in bars[-260:]],
     "global": [{**x, "name": _GN[i]} for i, x in enumerate(q(15, "مؤشّرٌ دوليّ"))], "commodities": q(10, "سلعة"),
     "fx": [{**x, "name": _FN[i]} for i, x in enumerate(q(11, "عملة"))], "rates": q(3, "عائد"),
     "actions": [{"date": "2026-12-0" + str(1 + i % 7), "company": LONG, "type": "أحقية أرباح نقدية — الربع الثالث"} for i in range(18)],
     "dividends": DV, "foreign": FO}
st = {}
for i in range(25):
    st = RP.history_append(st, (T - timedelta(days=i)).isoformat(), {"value": 5e9, "volume": 2e8, "trades": 4e5, "src": "app"})
av = RP.averages(st, T.isoformat())
rep = {"date": T.isoformat(), "portfolio_name": "محفظتي", "headline": "تاسي يرتفع بدعم البنوك والمواد الأساسية", "market": m, "averages": av,
       "analysis": RP.market_analysis(m, av), "regional": {"rows": [{"market": nm, "close": 9000 + i, "d1": .2, "mtd": 1.0, "ytd": 5.0}
                                                                   for i, nm in enumerate(("دبي", "أبو ظبي", "قطر", "الكويت (السوق الأول)", "مصر", "عُمان", "البحرين", "الأردن"))],
                                    "date": T.isoformat()},
       "saibor": [], "positions": [], "portfolio": [], "picks": [], "local": news(12, "محليّ"), "global": news(12, "عالميّ"), "watch": []}
html = RP.render(rep, "all")
pgs = html.split('<section class="page">')[1:]
p1, p2 = (pgs + ["", ""])[:2]
old = RP.render({**rep, "market": {k: v for k, v in m.items() if k not in ("dividends", "foreign")}}, "market")
empty = RP.render({**rep, "market": {**m, "dividends": {"rows": []}, "foreign": {"by_value": [], "by_pct": [], "count": 40, "universe": 255}}}, "market")
check("أفضل أسهم التوزيعات المنتظمة" in p1 and p1.count("الشركة السعودية للاتصالات") == 10 and "قادمة" in p1 and "6.10" in p1
      and '<div class="band">الأعلى بقيمة التملّك الأجنبي</div>' in p2 and p2.count("مصرف الراجحي") == 10 and p2.count("شركة رسن لتقنية المعلومات") == 10 and "289.40" in p2
      and p2.index("الأسواق العالمية") < p2.index("التملّك الأجنبي")
      and not any(x in html for x in ("معدّل القيم", "الإحصاءات المجمّعة للسوق", "أسعار الفائدة"))
      and p1.count("محليّ ") == 10 and p2.count("عالميّ ") == 10
      and "أفضل أسهم التوزيعات المنتظمة" not in old and "التملّك الأجنبي" not in old
      and empty.count("غيرُ متوفّرٍ اليوم") == 2 and "قُرئت ملكيةُ 40 من 255 شركة" in empty,
      "٧ الورقة: «أفضل أسهم التوزيعات المنتظمة» في الأولى مكانَ «معدّل القيم» و«الإحصاءات المجمّعة»، و«التملّك الأجنبي» بجدوليه وإجماليِّه تحت الأسواق العالمية "
      "مكانَ «أسعار الفائدة»؛ والأخبارُ عشرٌ وعشر؛ والتقريرُ القديمُ بلا القسمين لا يدّعي غيابهما، والفارغُ «غيرُ متوفّرٍ اليوم» بعدد ما قُرئ",
      f"أولى: توزيعات {p1.count('الشركة السعودية للاتصالات')} · أخبار {p1.count('محليّ ')} · ثانية: ملكية {p2.count('مصرف الراجحي')}/{p2.count('شركة رسن')} · "
      f"عالمية {p2.count('عالميّ ')}")
# ‏D953 (المالك 2026-12-06: «لا حاجةَ لوضع الإضافات الجديدة بالخطّ العريض تمييزاً عن البقية، وعنوانُ الجدول غيرُ مصفوفٍ بشكلٍ صحيح كبقيّة
# الجداول»): القسمان كأقرانهما — لكلّ جدولٍ شريطُ عنوانه يليه الجدولُ مباشرةً ورأسُه «الشركة»، ولا خطَّ عريضاً في صفوفهما، والإجماليُّ صفٌّ أخير
_dv = re.search(r'<div class="band">أفضل أسهم التوزيعات المنتظمة</div>(<div class="tw">.*?</table></div>)', p1, re.S)
_fo_html = p2[p2.index('data-k="foreign"'):p2.index('data-k="foreign"') + 20000].split('</table></div>', 2)
_sec = (_dv.group(1) if _dv else "") + "".join(x + "</table></div>" for x in _fo_html[:2])
_bands = re.findall(r'<div class="band">([^<]+)</div><div class="tw"><table class=""><thead><tr><th>([^<]+)</th>', "".join(_fo_html[:2]))
check(bool(_dv) and "<b" not in _sec and "<strong" not in _sec and 'class="fsum"' not in p2 and 'class="fgap"' not in p2
      and _bands == [("الأعلى بقيمة التملّك الأجنبي", "الشركة"), ("الأعلى بنسبة التملّك الأجنبي", "الشركة")]
      and "<td>إجمالي السوق — 241 شركة</td>" in _fo_html[0],
      "٧ج ‏D953: القسمان الجديدان كبقيّة الجداول — شريطُ عنوانٍ لكلّ جدولٍ يليه مباشرةً ورأسُه «الشركة»، بلا خطٍّ عريضٍ في الصفوف، والإجماليُّ صفٌّ أخير",
      f"أشرطة: {_bands} · عريض: {'<b' in _sec}")
# ‏D954 (المالك 2026-12-07: «جدولُ العملات المشفّرة والأسواق الدولية والإقليمية — اختصرها في جدولٍ واحد، المهمّ فقط»): جدولٌ واحدٌ بشريطه
# ورأسِه كأقرانه، بالمهمّ وحده بترتيبه (تاسي · الخليج · كبرى المؤشّرات · الدولار واليورو وكبرى المشفّرة)، ولا جدولَ إقليميّاً ولا عملاتٍ منفصلاً
_bands2 = re.findall(r'<div class="band">([^<]+)</div>', p2)
_one = re.search(r'<div class="band">الأسواق العالمية والإقليمية والعملات</div><div class="tw"><table class=""><thead><tr><th>السوق / العملة</th>.*?<tbody>(.*?)</tbody>', p2, re.S)
_names = re.findall(r"<tr><td>([^<]+)</td>", _one.group(1)) if _one else []
_want = ["السعودية (تاسي)", "دبي", "أبو ظبي", "قطر", "الكويت (السوق الأول)", "إس آند بي 500 (أمريكا)", "ناسداك (أمريكا)", "داو جونز (أمريكا)",
         "داكس (ألمانيا)", "نيكاي 225 (اليابان)", "شنغهاي المركّب (الصين)", "مؤشر الدولار", "اليورو", "بيتكوين", "إيثيريوم"]
check(_names == _want and not any(b.startswith(("الأسواق الإقليمية", "العملات والعملات المشفّرة")) or b == "الأسواق العالمية" for b in _bands2),
      "٧د ‏D954: الأسواقُ الإقليميةُ والعالميةُ والعملاتُ جدولٌ واحدٌ بالمهمّ وحده بترتيبه — لا ثلاثةُ جداولَ بأربعةٍ وثلاثين صفّاً",
      f"صفوف {len(_names)} · أشرطة الثانية: {_bands2}")
body = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
check(not re.search(r"[٠-٩]", body) and not any(x in body for x in ("«تداول»", "المصدر", "None", "nan")),
      "٧ب ولا رقمَ هنديّاً ولا اسمَ مصدرٍ ولا «None» في القسمين الجديدين")

# ── ٨ قسمُ الأبحاث
from app.services import research_desk as RD  # noqa: E402
v = RD.validate({"local": [{"text": f"خبرٌ {i}", "src": [1]} for i in range(12)], "global": [{"text": f"عالميّ {i}", "src": [1]} for i in range(12)]}, 3, set())
nt = RD.notes_text([{"key": "x", "local_news": [f"محليّ رقم {i}" for i in range(14)], "global_news": [f"عالميّ رقم {i}" for i in range(14)]}], m)
rdsrc = (ROOT / "backend/app/services/research_desk.py").read_text(encoding="utf-8")
check(len(v["local"]) == 10 and len(v["global"]) == 10 and len(nt["local"]) == 10 and len(nt["global"]) == 10
      and "الأخبارُ المحلية عشرٌ على الأكثر، والعالميةُ عشر" in RD.COMPOSE_PROMPT and "max_tokens=7000" in rdsrc,
      "٨ قسمُ الأبحاث يكتب عشرةَ أخبارٍ محليةٍ وعشرةً عالمية (النموذجُ وبديلُه) — ومتّسعُ الردّ 7000",
      f"{len(v['local'])}/{len(v['global'])} · بديل {len(nt['local'])}/{len(nt['global'])}")

# ── ٩ الطباعةُ الحقيقية بأقصى المحتوى
from app.services import saqr_report as SR  # noqa: E402
for c in ("/opt/pw-browsers/chromium-1194/chrome-linux/chrome",):
    if not os.environ.get("CHROME_BIN") and os.path.exists(c):
        os.environ["CHROME_BIN"] = c
if not (SR.chrome_path() and shutil.which("pdftotext")):
    print("… تعذّرت الطباعةُ الحقيقية هنا (لا متصفّحَ أو لا pdftotext) — تُقاس في بيئة التطوير")
else:
    probe = ('<script>window.addEventListener("load",function(){setTimeout(function(){var out=[];document.querySelectorAll(".page").forEach(function(p,i){'
             'if(i>1)return;var lim=p.querySelector(".pf").getBoundingClientRect().top,b=0;'
             'p.querySelectorAll(".pb tr,.pb li,.pb p,.pb h3,.pb svg").forEach(function(r){var q=r.getBoundingClientRect();if(q.height)b=Math.max(b,q.bottom)});'
             'out.push("f"+(i+1)+"="+(p.getAttribute("data-fit")||"1")+" g"+(i+1)+"="+Math.round(lim-b))});'
             'var d=document.createElement("div");d.style.cssText="position:fixed;top:0;left:0;font-size:9px;background:#fff";'
             'd.textContent="PROBE "+out.join(" ");document.body.appendChild(d)},500)})</script>')
    pdf = asyncio.run(SR.to_pdf(html.replace("</body>", probe + "</body>")))
    pf = os.path.join(_SB, "p.pdf")
    open(pf, "wb").write(pdf or b"")
    txt = subprocess.run(["pdftotext", "-raw", "-f", "1", "-l", "1", pf, "-"], capture_output=True, text=True).stdout
    line = next((ln for ln in txt.splitlines() if "PROBE" in ln), "")
    kv = dict(x.split("=") for x in line.split()[1:] if "=" in x)
    f1, f2, g1, g2 = float(kv.get("f1", 0)), float(kv.get("f2", 0)), int(kv.get("g1", -999)), int(kv.get("g2", -999))
    check(f1 >= 0.85 and f2 >= 0.75 and g1 >= 0 and g2 >= 0,
          "٩ الطباعةُ الحقيقية بأقصى المحتوى (عشرةُ أخبارٍ وعشرة، وإحدى وعشرون قطاعاً، وثمانيةَ عشرَ إجراءً بأسماءٍ طويلة، والقسمان): الأولى والثانية "
          "تسعان الورقةَ بلا قصّ — والأولى لا تُصغَّر دون 0.85 والثانيةُ دون 0.75", line.strip() or "لا قياس")

# ‏D1006 (المالك 2026-12-11: «أزل جملةَ كما في تاريخ كذا — اجعل العنوانَ بلا إضافات»): لا عنوانَ في التقرير يحمل «كما في» ولا تاريخاً ملحَقاً —
# ولا حين تكون الإقليميّةُ من يومٍ سابق، ولا الملكيّةُ الأجنبيّةُ فارغةً بتاريخها
_older = RP.render({**rep, "regional": {**rep["regional"], "date": (T - timedelta(days=3)).isoformat()}}, "all")
_bands_all = re.findall(r'<div class="band">([^<]*)</div>', _older + empty)
check(_bands_all and not any("كما في" in b for b in _bands_all) and "كما في" not in _older and "كما في" not in empty
      and "الأسواق العالمية والإقليمية والعملات" in _bands_all and "التملّك الأجنبي" in _bands_all,
      "١٠ ‏D1006: عناوينُ التقرير أسماءُ أقسامها وحدها — لا «كما في …» ولا «الإقليمية كما في …» (والإقليميّةُ من يومٍ سابق، والملكيّةُ فارغةٌ بتاريخها)",
      "; ".join(b for b in _bands_all if "كما في" in b)[:200] or f"{len(_bands_all)} عنواناً نظيفاً")

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)
