#!/usr/bin/env python3
"""حارسُ D585–D588: الطيارُ الآليّ للمحفظة.
  D585 أداةُ D7M على الخادم تطابق نسخةَ الرسم البيانيّ حرفاً (يوميّ · أسبوعيّ · شهريّ).
  D586 المكتبةُ موادُّ دراسية: مبادئُ بأرقام صفحاتٍ موجودة، والمصوَّرُ والطلاسمُ تُقرأ بصرياً بحارس الذاكرة.
  D587 قواعدُ الحماية حتمية: لا شراءَ فوق القيمة ولا عند مقاومة، ولا تعديلَ متوسّطٍ والشهريُّ مكسور، وتخفيفُ التركّز،
       وأفضلُ دخولٍ عند الدعم يخفض المتوسّط، وتصفيةٌ جزئيةٌ عند مقاومةٍ شهرية؛ والنموذجُ لا يملك تغييرَ الإجراء.
  D588 مفتاحُ مستثمر / مضارب يغيّر الحكم بما يقتضيه.

    python3 scripts/audit/autopilot_d587.py
"""
import os, sys, json, tempfile, pathlib, subprocess, random, shutil
from datetime import date, timedelta
_SB = tempfile.mkdtemp(prefix="sp-audit-")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json"); os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0
def check(ok, label, det=""):
    global fail
    if not ok: fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))

# ── D585: التطابقُ مع d7m.ts ──
from app.services import d7m as D
random.seed(7); v = 50.0; bars = []; d = date(2016, 1, 3)
for i in range(2400):
    o = v; v *= 1 + random.gauss(0.0003, 0.018)
    h = max(o, v) * (1 + abs(random.gauss(0, 0.006))); l = min(o, v) * (1 - abs(random.gauss(0, 0.006)))
    if d.weekday() in (4, 5):
        d += timedelta(days=1); continue
    bars.append({"date": d.isoformat(), "open": round(o, 3), "high": round(h, 3), "low": round(l, 3), "close": round(v, 3),
                 "volume": random.randint(100000, 900000)})
    d += timedelta(days=1)
esb = ROOT / "frontend/node_modules/.bin/esbuild"
if esb.exists() and shutil.which("node"):
    json.dump(bars, open(os.path.join(_SB, "bars.json"), "w"))
    subprocess.run([str(esb), str(ROOT / "frontend/src/components/analysis/d7m.ts"), "--format=esm",
                    f"--outfile={_SB}/d7m.mjs", "--log-level=error"], check=True)
    js = (f'import fs from "node:fs"; const D = await import("{_SB}/d7m.mjs"); const bars = JSON.parse(fs.readFileSync("{_SB}/bars.json"));'
          'const o = {}; for (const [k, b] of [["D", bars], ["W", D.resample(bars, "W")], ["M", D.resample(bars, "M")]]) {'
          ' const f = D.autoFib(b, 3, 7); const z = D.zigzag(b, 3, 7);'
          ' o[k] = { n: b.length, piv: z.length, levels: f ? f.lines.map(l => +l.price.toFixed(6)) : null, adx: D.dmi(b, 14, 14).adx[b.length - 1] }; }'
          ' o.liq = D.liquidity(bars, 20, false).state; console.log(JSON.stringify(o));')
    ts = json.loads(subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, check=True).stdout)
    same = True
    for k, b in (("D", bars), ("W", D.resample(bars, "W")), ("M", D.resample(bars, "M"))):
        f = D.auto_fib(b, 3, 7); adx = D.dmi(b)[2][-1]
        same = same and len(b) == ts[k]["n"] and len(D.zigzag(b, 3, 7)) == ts[k]["piv"] \
            and [round(f["levels"][x], 6) for x in D.FIB_LEVELS] == ts[k]["levels"] and abs(adx - ts[k]["adx"]) < 1e-9
    check(same and D.liquidity(bars)["state"] == ts["liq"], "١ D7M على الخادم = نسخةُ الرسم البيانيّ (يوميّ · أسبوعيّ · شهريّ)")
else:
    print("… تعذّر فحصُ التطابق: node/esbuild غيرُ متاح")

# ── D587/D590/D591: حكمٌ واحد، و«اشترِ» قناعةٌ مكتملة ──
from app.services.autopilot import rules, goal_eta, judge
W_sup = {"where": "داخل منطقة الدعم", "support": [23.0, 24.0], "resistance": [30, 31], "state": "صاعد"}
W_res = {"where": "داخل منطقة المقاومة", "support": [20, 21], "resistance": [29.5, 30.5], "state": "صاعد"}
M_ok = {"where": "بين الدعم والمقاومة", "support": [18, 19], "resistance": [33, 34], "state": "صاعد"}
M_res = {"where": "داخل منطقة المقاومة", "support": [18, 19], "resistance": [29, 31], "state": "صاعد"}
M_down = {"where": "تحت الدعم", "support": [18, 19], "resistance": [33, 34], "state": "هابط"}
base = {"quantity": 1000, "current_weight": 8, "target_weight": 10, "need": 5000, "fair_value_conf": "متوسطة", "quality": 75}
good = {**base, "price": 23.5, "avg_cost": 26, "fair_value": 30, "decision": "شراء", "weekly": W_sup, "monthly": M_ok, "daily_liquidity": "تجميع خفي"}
r = rules(good)
check(r["action"] == "اشترِ الآن" and len(r["conviction"]) == 5 and any("يخفض متوسطك" in w for w in r["why"]),
      "٢ القناعةُ مكتملةُ الشروط الخمسة ⇒ اشترِ الآن، بالهدف ووقف الخسارة وأثر المتوسّط", str(r))
r = rules({**good, "daily_liquidity": "جفاف سيولة"})
check(r["action"] == "انتظر" and any("السيولة" in w for w in r["why"]), "٣ شرطٌ واحدٌ ناقص (السيولة) ⇒ انتظر ويُسمّى الناقص", str(r))
r = rules({**good, "price": 26.5})
check(r["action"] == "انتظر" and any("الدعم" in w for w in r["why"]), "٣ب خارجَ الدعم الأسبوعي ⇒ انتظر", str(r))
r = rules({**good, "price": 31, "fair_value": 28, "weekly": W_res, "monthly": M_res})
check(r["action"] == "صفِّ جزئياً", "٤ مقاومةٌ شهريةٌ والسعرُ فوق قيمته الموثوقة ⇒ تصفيةٌ جزئية", str(r))
r = rules({**good, "current_weight": 18})
check(r["action"] == "خفّف", "٥ التركّز فوق الهدف ⇒ خفّف", str(r))
bad = {**good, "decision": "انتظار", "weekly": {**W_sup, "state": "هابط"}, "monthly": M_down,
       "last_result": {"as_of": "2026-06-30", "net_income_q": -5e6}}
r = rules(bad)
check(not r["action"].startswith("اشترِ") and any("خاسر" in b for b in r["blocks"]),
      "٦ (قضيةُ المالك) نتائجُ خاسرةٌ ومسارٌ هابطٌ في الدعم ⇒ لا شراء", str(r["action"]))
r = rules({**good, "fair_value": 25, "fair_value_conf": "منخفضة", "quality": 60})
check(r["action"] == "انتظر" and any("هامش أمان" in w for w in r["why"]), "٧ قيمةٌ عادلةٌ غيرُ موثوقةٍ وجودةٌ دون 70 ⇒ لا قناعة", str(r))
r = rules({**good, "fair_value": 28, "fair_value_conf": "منخفضة", "quality": 82})
check(r["action"] == "اشترِ الآن", "٧ب قيمةٌ غيرُ موثوقةٍ وجودةٌ عالية ⇒ الجودةُ هامشُ الأمان", str(r))
import itertools
Ws = [W_sup, W_res, {**W_sup, "state": "هابط"}, {"where": "بين الدعم والمقاومة", "support": [22, 23], "resistance": [30, 31], "state": "ضعيف"}]
Ms = [M_ok, M_res, M_down]
viol = n = 0
for w, m, dec, liq, ni, conf, pr, ql in itertools.product(Ws, Ms, ["شراء", "انتظار", "تجنب"], ["محايد", "جفاف سيولة", "تجميع خفي", "تصريف بيعي"],
                                                           [5e6, -5e6], ["متوسطة", "منخفضة"], [22.5, 23.5, 27, 31], [60, 80]):
    pos = {**base, "price": pr, "avg_cost": 26, "fair_value": 28, "fair_value_conf": conf, "decision": dec, "weekly": w, "monthly": m,
           "daily_liquidity": liq, "last_result": {"as_of": "2026-06-30", "net_income_q": ni}, "quality": ql}
    r = rules(pos); n += 1
    if r["action"] == "اشترِ الآن" and (len(r["conviction"]) != 5 or not judge(pos)["can_buy"] or m["state"] == "هابط"
                                         or liq in ("جفاف سيولة", "تصريف بيعي") or ni < 0 or dec != "شراء"):
        viol += 1
check(viol == 0, f"٨ «اشترِ» قناعةٌ لا هلوسة: {n} حالةً — لا شراءَ ينقصه شرط", f"مخالفات {viol}")
g = goal_eta(500_000, 1_000_000, 15.0)
check(g["status"] == "على المسار" and abs(g["years"] - 4.96) < 0.05, "٩ زمنُ الوصول للهدف بالعائد المركّب الفعليّ", str(g))
check(goal_eta(500_000, 1_000_000, None)["status"] == "غير متوفّر", "١٠ بلا عائدٍ مركّب ⇒ «غير متوفّر» لا تخمين")

src = (ROOT / "backend/app/services/autopilot.py").read_text()
check('"action": allowed[s]' in src and '"protections": base["protections"]' in src and "_rules_trader" not in src,
      "١١ الإجراءُ والحماياتُ من القواعد بأسماء شركاتها لا من النموذج")
lw = (ROOT / "backend/app/services/library_wisdom.py").read_text()
check("digest_visual" in lw and "MIN_FREE_MB" in lw and "_upload(path" in lw and "_forget(fname)" in lw and "pg in valid_pages" in lw,
      "١٢ المكتبة: مبادئُ بصفحاتٍ موجودة، والمصوَّرُ يُقرأ بصرياً قطعاً بحارس الذاكرة ويُحذف بعده")
fe = (ROOT / "frontend/src/components/governance/AutopilotCard.tsx").read_text()
gp = (ROOT / "frontend/src/pages/GovernancePage.tsx").read_text()
_ai = (ROOT / "frontend/src/pages/AIPage.tsx").read_text()
# ‏D931 (المالك 2026-12-05): «احذف المستشار الآليّ» — لا يُعرض في «تحليل الذكاء» ولا الحوكمة، ومكوّنُه باقٍ على قاعدته (D591)
check("AutopilotCard" not in _ai and "<AutopilotCard />" not in gp and "\"trader\"" not in fe and "setMode" not in fe,
      "١٣ المستشارُ برأيٍ واحدٍ بلا مفتاح (D591)، ولا يُعرض في «تحليل الذكاء» ولا الحوكمة بعد حذفه (‏D931)")
sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text()
check('id="autopilot_close"' not in sch and "async def job_autopilot" in sch and 'id="library_wisdom_dawn"' in sch,
      "١٤ رأيُ الطيار لا يُحسب بعد الإغلاق بعد حذف المستشار (‏D931 — الدالّةُ باقية)، والمكتبةُ تُدرَس فجراً")
# ── D589: الحوار ──
from app.services.autopilot import mentioned, _ask_rules
pos = [{"symbol": "2270", "name": "الشركة السعودية لمنتجات الألبان والأغذية"}, {"symbol": "4340", "name": "صندوق الراجحي ريت"},
       {"symbol": "1120", "name": "مصرف الراجحي"}, {"symbol": "4190", "name": "جرير للتسويق"}, {"symbol": "4164", "name": "النهدي الطبية"}]
cases = {"سدافكو افكر بالخروج منها لانها في مسار هابط وراس مالي قرض": ["2270"], "هل اضخ في الراجحي ريت؟": ["4340"],
         "مصرف الراجحي هابط": ["1120"], "الأمل كبير في السوق": []}
bad = {q: mentioned(q, pos) for q, want in cases.items() if mentioned(q, pos) != want}
check(not bad, "١٥ الحوار: الاسمُ المختصر يُفهم، و«مسارٌ هابط» ليست شركة «مسار»، و«الراجحي ريت» ليست المصرف", str(bad))
r = _ask_rules([{"symbol": "2270", "name": "سدافكو", "monthly": {"state": "هابط", "where": "داخل منطقة الدعم"}, "weekly": {"state": "ضعيف"},
                 "كلفة_الخروج": {"ربح_أو_خسارة_تُثبَّت": -18000.0, "النسبة٪": -21.8}, "قرار_الطيار": {"action": "اشترِ الآن", "why": ["دعم"]},
                 "بدائل_من_قطاعها": [{"name": "المراعي", "quality": 80, "monthly": {"state": "صاعد"}, "balanced": True}]}], "investor")
check("يثبّت خسارة 18,000" in r and "المراعي" in r and "الشهري هابط" in r, "١٦ ردُّ الأرقام: المسار وكلفةُ الخروج والبديلُ المتوازن", r)
check('balanced = M.get("state") in ("صاعد", "ضعيف")' in src, "١٦ب «متوازن» بمسارٍ شهريٍّ معلوم — «غير متوفّر» ليس توازناً")
ep = (ROOT / "backend/app/api/v1/endpoints/ai.py").read_text()
check('"/portfolio-autopilot/ask"' in ep and "AutopilotChat" in fe, "١٧ مربعُ الحوار في البطاقة ومساره")
sys.exit(fail)
