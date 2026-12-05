#!/usr/bin/env python3
"""حارسُ D936 — «محفظتي» في تحليل الذكاء لكلّ حساب: من محفظته هو، ومخزنُها بمفتاحه، وحصّةُ الخادم محميّة.

كان مفتاحُ تقييم المحفظة ومخاطرِها بالذكاء (‏ai:eval · ‏ai:risk) بصمةَ التكوين وحدها (الرموزُ والكمّيات) — والسردُ يُكتب من النقد
والقيم أيضاً. فحسابٌ نُسخت إليه محفظةُ المالك (‏D880) بالتكوين نفسِه كان سيقرأ سردَ المالك المخزَّن، بنقد المالك وأرقامه.

  ١ القائمة: تقييمُ المحفظة ومخاطرُها ورؤيةُ شركاتها للعضو — وحالةُ المزوّد والتقريرُ والتشغيلُ والحوارُ للمالك
  ٢ التكوينُ نفسُه بمفتاحين: مفتاحُ المالك كما كان حرفاً (بلا بادئة)، ومفتاحُ العضو ‏u<رقمه>:
  ٣ تحليلُ المالك المخزَّن لا يُقرأ للعضو — يُكتب له تحليلُه
  ٤ للعضو تحليلاتٌ جديدةٌ بالذكاء حتى الحدّ اليوميّ، والمخزَّنُ لا يُعدّ، وفوقه لا نداء (فالتقييمُ القاعديُّ يبقى)
  ٥ سطرُ التقييم (مفتاحُه مشتركٌ لأنّ مُدخلاتِه كلَّها فيه) يُعدّ للعضو كذلك — وفوق الحدّ لا نداء
  ٦ المالكُ بلا حدّ
  (في عمليةٍ منفصلة: النموذجُ مُحاكًى — لا شبكةَ ولا حصّة، ومخزنُ الحالة مؤقّت)

    python3 scripts/audit/members_portfolio_ai_d936.py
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
from datetime import date
from app.core import tenancy as T
OPEN = ("/api/v1/ai/evaluation", "/api/v1/ai/risk", "/api/v1/ai/portfolio-insight", "/api/v1/ai/opportunities", "/api/v1/ai/stock-opinion/2222")
SHUT = ("/api/v1/ai/status", "/api/v1/ai/report", "/api/v1/ai/run", "/api/v1/ai/quota", "/api/v1/ai/chat", "/api/v1/ai/full-report",
        "/api/v1/ai/portfolio-autopilot")
allow = {p: T.member_allowed(p) for p in OPEN + SHUT}

import app.services.ai_content as AC
import app.services.usage_tracker as UT
from app.core.config import settings
from app.services import cache
calls = {"n": 0, "keys": []}

async def fake_gen(prompt, key, ttl):
    # كالحقيقيّ: المخزَّنُ أوّلاً بلا نداء، وإلا نداءٌ يُخزَّن — والنصُّ يحمل ما في التوجيه من نقد
    hit = cache.get(key)
    if hit is not None:
        return hit
    calls["n"] += 1
    calls["keys"].append(key)
    cash = "نقد المالك" if "999999" in prompt else "نقد العضو"
    obj = {"summary": cash, "overall_risk_level": "LOW", "risks": [], "overall_score": 70, "source": "AI"}
    cache.set(key, obj, 3600)
    return obj
AC._generate_obj = fake_gen
settings.AI_API_KEY = settings.AI_API_KEY or "probe-not-a-key"
UT.can_call = lambda s: False          # سطرُ التقييم: يبلغ الحدَّ ثمّ يقف قبل الشبكة

who = {"uid": None}
T.member_uid = lambda: who["uid"]

CAP = getattr(AC, "MEMBER_PORTFOLIO_AI_PER_DAY", 6)
H = [{"name": "أرامكو", "symbol": "2222", "qty": 10.0, "avg": 25.0, "mv": 270.0, "pnl": 20.0, "pnl_pct": 8.0, "sector": "الطاقة", "company_id": 1}]

async def main():
    res = {"allow": allow, "cap": CAP}
    # ٢ + ٣ المالكُ أوّلاً بنقده، ثمّ العضوُ بالتكوين نفسِه
    o_risk = await AC.portfolio_risk(H, 999999.0)
    o_eval = await AC.portfolio_evaluation(H, 999999.0)
    who["uid"] = 7
    m_risk = await AC.portfolio_risk(H, 1000.0)
    m_eval = await AC.portfolio_evaluation(H, 1000.0)
    res["keys"] = calls["keys"][:]
    res["o"], res["m"] = [o_risk.get("summary"), o_eval.get("summary")], [m_risk.get("summary"), m_eval.get("summary")]
    # ٤ الحدّ: المخزَّنُ لا يُعدّ، والجديدُ حتى الحدّ ثمّ لا نداء
    ck = f"ai:member-portfolio:7:{date.today().isoformat()}"
    c0 = cache.get(ck)
    again = await AC.portfolio_risk(H, 1000.0)
    res["cached_again"] = (again or {}).get("summary") == "نقد العضو" and cache.get(ck) == c0
    n0 = calls["n"]
    outs = []
    for i in range(CAP + 3):
        h = [{**H[0], "symbol": f"9{i:03d}"}]
        outs.append(await AC.portfolio_risk(h, 1000.0))
    res["new_calls"] = calls["n"] - n0
    res["used_before"] = c0
    res["tail_none"] = all(o is None for o in outs[-3:])
    res["counter"] = cache.get(ck)
    # ٥ سطرُ التقييم فوق الحدّ: لا نداءَ ولا عدّ
    res["line_over"] = await AC.evaluation_narrative(71, 62, 53, 44, None)
    res["counter_after_line"] = cache.get(ck)
    # ٦ المالك
    who["uid"] = None
    b = calls["n"]
    for i in range(CAP + 2):
        await AC.portfolio_risk([{**H[0], "symbol": f"8{i:03d}"}], 5.0)
    res["owner_calls"] = calls["n"] - b
    print("RESULT " + json.dumps(res, ensure_ascii=False))
asyncio.run(main())
'''
work = Path(tempfile.mkdtemp(prefix="sp_d936_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), JWT_SECRET="d936-test-secret",
           APP_PASSWORD="pw-d936", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", SP_CACHE_WRITE_EVERY="3600")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    A = R["allow"]
    opened = [p for p in A if any(p.endswith(s) or ("/stock-opinion/" in p and "stock-opinion" in s) for s in
                                  ("evaluation", "risk", "portfolio-insight", "opportunities", "stock-opinion"))]
    check(all(A[p] for p in opened) and not any(v for p, v in A.items() if p not in opened),
          "١ تقييمُ المحفظة ومخاطرُها ورؤيةُ شركاتها للعضو — وحالةُ المزوّد والتقريرُ والتشغيلُ والحوارُ للمالك",
          " · ".join(f"{p.split('/ai/')[1]}={'✓' if v else '✗'}" for p, v in A.items()))
    K = R["keys"]
    ok2 = len(K) == 4 and K[0].startswith("ai:risk:") and K[1].startswith("ai:eval:") and K[2] == "u7:" + K[0] and K[3] == "u7:" + K[1]
    check(ok2, "٢ التكوينُ نفسُه بمفتاحين: المالكُ كما كان حرفاً، والعضوُ ببادئته", " · ".join(k.split(":2")[0] for k in K))
    check(R["o"] == ["نقد المالك"] * 2 and R["m"] == ["نقد العضو"] * 2,
          "٣ تحليلُ المالك المخزَّن لا يُقرأ للعضو — يُكتب له تحليلُه من محفظته", f"المالك {R['o']} · العضو {R['m']}")
    cap = R["cap"]
    used = int(R["used_before"] or 0)
    check(R["cached_again"] and R["new_calls"] == cap - used and R["tail_none"] and R["counter"] == cap,
          f"٤ للعضو تحليلاتٌ جديدةٌ حتى الحدّ اليوميّ ({cap})، والمخزَّنُ لا يُعدّ، وفوقه لا نداء",
          f"المخزَّن {'لم يُعدّ' if R['cached_again'] else 'عُدّ'} · جديد {R['new_calls']} بعد {used} · العدّاد {R['counter']}")
    check(R["line_over"] is None and R["counter_after_line"] == cap, "٥ سطرُ التقييم فوق الحدّ: لا نداءَ ولا عدّ",
          f"{R['line_over']} · العدّاد {R['counter_after_line']}")
    check(R["owner_calls"] == cap + 2, "٦ المالكُ بلا حدّ", f"نداءاتُ المالك {R['owner_calls']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
