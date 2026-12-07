#!/usr/bin/env python3
"""حارسُ D944 — صقر يتعلّم من «مفكرة السوق» كاملةً: تقاريرُ بيوت الأبحاث وتقريرُنا اليوميّ.

المالك (2026-12-05): «أريده أن يتعلّم من المكتبة ويستفيد من التقارير الموجودة — التقريرُ اليوميّ لتطبيقنا والجزيرة كابيتال والراجحي كابيتال
وجدوى — فيعرف التقاريرَ الموجودة في مفكرة السوق كاملةً، وبناءً عليها يكون أكثرَ معرفةً واطّلاعاً على الاتجاهات الصحيحة للاقتصاد والقطاعات
المستهدفة، ويكون أنضج».

قِيس قبلها: قسمُ الأبحاث يقرأ التقاريرَ ويحفظ خلاصاتها، لكنّ «قراءة العالم» عند صقر (محاورُ الاقتصاد والقطاعات) تُبنى من عناوين 36 ساعةً وحدها،
وقرارُ السهم لا يرى رأيَ التقارير في الشركة ولا قطاعها.

  ١ اسمُ القطاع كما تكتبه البيوت يُطابَق قطاعَ دليلنا، وما لا يُعرف لا يُخمَّن
  ٢ الخلاصة: آخرُ رأيٍ لكلّ بيتٍ في القطاع والشركة (لا يطغى تقريرٌ يوميٌّ بتكراره) في نافذة ثلاثة أسابيع، ومتوسّطُ المستهدف، والتقريرُ اليوميّ
  ٣ شاهدُ «تقارير الأبحاث»: رأيٌ إيجابيٌّ في الشركة ⇒ يوافق الشراء، وسلبيٌّ ⇒ يتحفّظ، واتّفاقُ بيتين على القطاع بلا مخالف ⇒ يوافق، والتباينُ ⇒ غير متوفّر
  ٤ قراءةُ العالم تُكتب بالعناوين والتقارير معاً — والتقاريرُ في رأس النموذج، وأرقامُها مقبولة، واسمُ البيت لا يرد في كلام صقر
  ٥ مجلسُ صقر السعوديّ يحمل الشاهد، والأمريكيُّ لا (التقاريرُ سعودية)، وجوابُ تيليجرام يعرفها

    python3 scripts/audit/saqr_research_d944.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


HARNESS = r'''
import asyncio, json
from datetime import date, timedelta
R = {}
from app.services import saqr_research as SR
R["map"] = {n: SR.sector_key(n) for n in ("البنوك", "قطاع البتروكيماويات", "الإسمنت", "قطاع الصناديق العقارية", "المصارف", "الاتصالات", "شيءٌ غريب")}
R["map2"] = {n: SR.sector_key(n) for n in ("الصناعات الدفاعية والعسكرية", "التجزئة / العطور", "قطاع التجزئة والتجارة الإلكترونية", "السلع المعمرة والملابس",
                                           "تجزئة المواد الغذائية", "خدمات ما بعد التداول", "الأسواق المالية", "السلع الأساسية", "الصحة والتنمية الاجتماعية",
                                           "التنقيب والإنتاج", "المعدات والخدمات الطبية", "طب الأسنان", "تجزئة السلع الأساسية", "القطاع السياحي",
                                           "قطاع اللياقة البدنية", "قطاع التمويل الاستهلاكي", "قطاع التجزئة", "الإنفاق العسكري")}
# ‏D955: الرابطُ المقلوبُ في نصّ PDF (‏«األعالم» · «اإلتصاالت») كما قِيس على الخادم 2026-12-07
R["map3"] = {n: SR.sector_key(n) for n in ("األعالم", "اإلتصاالت", "قطاع اإلعالم والترفيه", "األغذية والمشروبات", "البنوك", "الاتصالات")}
T = date(2026, 12, 5)
d = lambda k: (T - timedelta(days=k)).isoformat()
notes = [
  {"source": "الجزيرة كابيتال", "date": d(1), "sectors": [{"name": "البنوك", "view": "إيجابي", "note": "نموُّ الإقراض 12%"}],
   "companies": [{"symbol": "1120", "name": "الراجحي", "view": "إيجابي", "target": 110.0, "note": "هوامش"}],
   "macro": ["الجزيرة كابيتال: الناتجُ غيرُ النفطيّ ينمو 4.5%"], "risks": ["تذبذبُ النفط"]},
  {"source": "الجزيرة كابيتال", "date": d(3), "sectors": [{"name": "البنوك", "view": "سلبي", "note": "قديم"}], "companies": [], "macro": [], "risks": []},
  {"source": "جدوى للاستثمار", "date": d(5), "sectors": [{"name": "المصارف", "view": "إيجابي", "note": "سيولة"},
                                                          {"name": "قطاع البتروكيماويات", "view": "سلبي", "note": "هوامش ضعيفة"}],
   "companies": [{"symbol": "1120", "name": "الراجحي", "view": "إيجابي", "target": 100.0, "note": ""},
                 {"symbol": "2010", "name": "سابك", "view": "سلبي", "target": None, "note": ""}], "macro": ["التضخّم 2.1%"], "risks": []},
  {"source": "الراجحي المالية", "date": d(6), "sectors": [{"name": "الاتصالات", "view": "إيجابي", "note": ""},
                                                           {"name": "قطاع البتروكيماويات", "view": "إيجابي", "note": ""}], "companies": [], "macro": [], "risks": []},
  {"source": "الراجحي المالية", "date": d(40), "sectors": [{"name": "البنوك", "view": "سلبي", "note": "خارجُ النافذة"}], "companies": [], "macro": [], "risks": []},
  {"source": "الراجحي المالية", "date": (T + timedelta(days=2)).isoformat(), "sectors": [{"name": "البنوك", "view": "سلبي", "note": "مستقبل"}],
   "companies": [], "macro": [], "risks": []},
]
report = {"date": d(0), "headline": "تاسي يرتفع بدعم البنوك", "watch": [{"text": "بياناتُ التضخّم الأمريكية"}], "market": {"saqr": {"themes": [{"name": "الفائدة"}]}}}
D = SR.digest(notes, T, report, days=21)              # ‏D944 يختبر منطقَ النافذة؛ والافتراضيُّ بلا نافذة (‏D946)
b, pc, ra = D["sectors"].get("البنوك", {}), D["sectors"].get("المواد الأساسية", {}), D["companies"].get("1120", {})
R["dig"] = {"n": D["n"], "banks": [b.get("pos"), b.get("neg"), b.get("n")], "petro": [pc.get("pos"), pc.get("neg")], "rajhi": [ra.get("pos"), ra.get("target")],
            "pos": D["pos"], "neg": D["neg"], "daily": (D.get("daily") or {}).get("headline"), "macro": len(D["macro"])}
txt = SR.text_block(D)
R["text"] = {"has_banks": "البنوك: إيجابي" in txt, "no_house": not any(h in txt for h in ("الجزيرة كابيتال", "جدوى للاستثمار", "الراجحي المالية")),
             "daily": "تقريرُنا اليوميّ" in txt}
mv = lambda side, sym, sec, price=None: SR.member(side, SR.for_symbol(D, sym, sec), price)["v"]
R["member"] = {"co_pos_long": mv("long", "1120", "البنوك", 95.0), "co_neg_long": mv("long", "2010", "المواد الأساسية"),
               "co_neg_short": mv("short", "2010", "المواد الأساسية"), "sec_agree": mv("long", "1180", "البنوك"),
               "sec_mixed": mv("long", "2020", "المواد الأساسية"), "single": mv("long", "7010", "الاتصالات"), "none": mv("long", "4001", "التأمين")}
# ٤ قراءةُ العالم
from app.services import saqr_mind as SM, research_desk as RD, cache
seen = {}
async def fake_heads(*a, **k): return [("أوبك تُبقي الإنتاج", "رويترز")]
async def fake_facts(): return {"brent": {"px": 70.1, "chg": 0.4}}
async def fake_gemini(parts, **k):
    seen["prompt"] = parts[0]["text"]
    return {"themes": [{"name": "الإقراض", "dir": "إيجابي", "strength": 2, "why": "الجزيرة كابيتال: نموُّ الإقراض 12% يسند البنوك", "sa": ["البنوك"], "us": []}],
            "tone_sa": "إيجابي", "why_sa": "التقاريرُ ترجّح البنوك", "tone_us": "محايد", "why_us": ""}
SM._headlines, SM.facts, RD._gemini = fake_heads, fake_facts, fake_gemini
SR.current = lambda today=None: D
w = asyncio.run(SM.world(force=True)) or {}
p = seen.get("prompt", "")
th = (w.get("themes") or [{}])[0]
R["world"] = {"prompt_research": "خلاصةُ تقارير الأبحاث" in p and "البنوك: إيجابي" in p, "theme": bool(th.get("name")),
              "num_kept": "12" in (th.get("why") or ""), "no_house": "الجزيرة" not in (th.get("why") or ""), "research": w.get("research")}
# ٥ المجلس وتيليجرام
from app.services import saqr_council as SC
ev = {"side": "long", "market": "sa", "ccy": "ريال", "price": 95.0, "research": SR.for_symbol(D, "1120", "البنوك")}
R["judge_sa"] = next((m["role"] for m in SC.judge(ev)["members"] if m["role"] == "تقارير الأبحاث"), None)   # ‏D948: ولها تاليٌ «محرّكات التطبيق»
R["judge_us"] = "تقارير الأبحاث" in [m["role"] for m in SC.judge({**ev, "market": "us", "ccy": "$"})["members"]]
from app.services import saqr_brief as SB
R["brief"] = "قراءة تقارير الأبحاث" in SB.knowledge()
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d944_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           JWT_SECRET="d944-test", APP_PASSWORD="pw-d944", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    m = R["map"]
    check(m["البنوك"] == "البنوك" and m["المصارف"] == "البنوك" and m["قطاع البتروكيماويات"] == "المواد الأساسية" and m["الإسمنت"] == "المواد الأساسية"
          and m["قطاع الصناديق العقارية"] == "الصناديق العقارية المتداولة" and m["الاتصالات"] == "الاتصالات" and m["شيءٌ غريب"] is None,
          "١ اسمُ القطاع عند البيوت ⇒ قطاعُ دليلنا، وما لا يُعرف لا يُخمَّن", json.dumps(m, ensure_ascii=False))
    m2 = R["map2"]
    check(m2 == {"الصناعات الدفاعية والعسكرية": "السلع الرأسمالية", "التجزئة / العطور": "تجزئة وتوزيع السلع الكمالية",
                 "قطاع التجزئة والتجارة الإلكترونية": "تجزئة وتوزيع السلع الكمالية", "السلع المعمرة والملابس": "السلع طويلة الأجل",
                 "تجزئة المواد الغذائية": "تجزئة وتوزيع السلع الاستهلاكية", "خدمات ما بعد التداول": "الخدمات المالية",
                 "الأسواق المالية": None, "السلع الأساسية": None, "الصحة والتنمية الاجتماعية": None,
                 "التنقيب والإنتاج": "الطاقة", "المعدات والخدمات الطبية": "الرعاية الصحية", "طب الأسنان": "الرعاية الصحية",
                 "تجزئة السلع الأساسية": "تجزئة وتوزيع السلع الاستهلاكية", "القطاع السياحي": "الخدمات الاستهلاكية",
                 "قطاع اللياقة البدنية": "الخدمات الاستهلاكية", "قطاع التمويل الاستهلاكي": "الخدمات المالية", "قطاع التجزئة": None, "الإنفاق العسكري": None},
          "١ب ما قِيس على الخادم بلا مطابقة: يُصنَّف رسمياً بلا لبس، وما ليس قطاعاً لا يُطابَق", json.dumps(m2, ensure_ascii=False))
    m3 = R["map3"]
    check(m3 == {"األعالم": "الإعلام والترفيه", "اإلتصاالت": "الاتصالات", "قطاع اإلعالم والترفيه": "الإعلام والترفيه",
                 "األغذية والمشروبات": "إنتاج الأغذية", "البنوك": "البنوك", "الاتصالات": "الاتصالات"},
          "١ج ‏D955: نصُّ PDF ذو الرابط المقلوب («األعالم» · «اإلتصاالت») يُطابَق قطاعَه، والسليمُ كما هو", json.dumps(m3, ensure_ascii=False))
    g = R["dig"]
    check(g["n"] == 4 and g["banks"] == [2, 0, 2] and g["petro"] == [1, 1] and g["rajhi"] == [2, 105.0] and g["pos"][:1] == ["البنوك"]
          and g["daily"] and g["macro"] == 2 and R["text"]["has_banks"] and R["text"]["no_house"] and R["text"]["daily"],
          "٢ آخرُ رأيٍ لكلّ بيت في ثلاثة أسابيع (لا قديمَ ولا مستقبل)، ومتوسّطُ المستهدف، والتقريرُ اليوميّ — والنصُّ بلا أسماء البيوت",
          json.dumps({**g, **R["text"]}, ensure_ascii=False))
    mb = R["member"]
    check(mb == {"co_pos_long": "ok", "co_neg_long": "warn", "co_neg_short": "ok", "sec_agree": "ok", "sec_mixed": "na", "single": "na", "none": "na"},
          "٣ شاهدُ التقارير: الشركةُ أوّلاً، ثمّ اتّفاقُ بيتين على القطاع بلا مخالف، والتباينُ والبيتُ الواحد «غير متوفّر»", json.dumps(mb))
    w = R["world"]
    check(w["prompt_research"] and w["theme"] and w["num_kept"] and w["no_house"] and (w["research"] or {}).get("n") == 4
          and (w["research"] or {}).get("pos", [])[:1] == ["البنوك"],
          "٤ قراءةُ العالم بالعناوين والتقارير معاً — أرقامُ التقارير مقبولة، واسمُ البيت لا يرد في كلام صقر", json.dumps(w, ensure_ascii=False))
    check(R["judge_sa"] == "تقارير الأبحاث" and R["judge_us"] is False and R["brief"],
          "٥ المجلسُ السعوديُّ يحمل شاهدَ التقارير والأمريكيُّ لا، وجوابُ تيليجرام يعرفها",
          f"شاهدُ السعوديّ «{R['judge_sa']}» · الأمريكيّ {R['judge_us']} · تيليجرام {R['brief']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
