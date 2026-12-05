#!/usr/bin/env python3
"""حارسُ D934 (الخادم) — «عقلٌ واحدٌ ومحافظُ كثيرة»: العضوُ يقرأ ذكاءَ السوق المحسوبَ مرّةً، وحصّةُ الخادم محميّة.

المالك 2026-12-05: «ما رأيك أن تكون الحساباتُ كلُّها مستفيدةً من حسابي الرئيسيّ لمسح السوق وتحليل الذكاء بدل أن يكون الكلُّ منفرداً؟»

  ١ القائمةُ البيضاء: فرصُ السوق ورأيُ الذكاء في الشركة للعضو (و‏D936: تحليلُ محفظته هو) — وحالةُ المزوّد وتقريرُ المحفظة
    والحوارُ وأوامرُ المستشار للمالك وحده
  ٢ رأيُ اليوم المخزَّن يُقرأ للعضو بلا نداءٍ جديد ولا يُعدّ عليه — المفتاحُ واحدٌ للمالك والأعضاء
  ٣ رأيٌ لم يُكتب بعد يُكتب للعضو بالذكاء حتى الحدّ اليوميّ، وفوقه الرأيُ القاعديّ من الأرقام نفسِها (لا خطأ ولا صمت)
  ٤ المالكُ بلا حدّ
  (في عمليةٍ منفصلة: المحلّلُ والنموذجُ والشواهدُ مُحاكاة — لا شبكةَ ولا حصّة، ومخزنُ الحالة مؤقّت)

    python3 scripts/audit/members_ai_d934.py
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
allow = {p: T.member_allowed(p) for p in (
    "/api/v1/ai/opportunities", "/api/v1/ai/stock-opinion/2222",
    "/api/v1/ai/status", "/api/v1/ai/report", "/api/v1/ai/evaluation", "/api/v1/ai/risk", "/api/v1/ai/portfolio-insight",
    "/api/v1/ai/chat", "/api/v1/ai/robo", "/api/v1/ai/full-report", "/api/v1/ai/portfolio-autopilot", "/api/v1/ai/quota", "/api/v1/ai/run")}

import app.services.analysis as AN, app.services.ai_content as AC, app.services.app_mind as AM, app.services.rule_opinion as RO
import app.services.argaam_evidence as AE
from app.api.v1.endpoints import ai as EP
from app.services import cache
calls = {"ai": 0, "rules": 0}

async def fake_analyze(ysym, name, db=None):
    return {"name": name, "price": 10.0, "change_pct": 0.5, "fundamentals": {}, "technical": {}, "decision": {"label": "احتفاظ", "color": "var(--warn-ink)"}}
async def fake_opinion(symbol, name, analysis, **kw):
    # كالحقيقيّ (‏_generate_obj): المخزَّنُ أوّلاً بلا نداء، وإلا نداءٌ يُخزَّن
    k = AC.opinion_key(symbol, len(kw.get("file_lines") or []))
    hit = cache.get(k)
    if hit is not None:
        return hit
    calls["ai"] += 1
    op = {"verdict": "رأيُ النموذج", "points": [{"t": "نقطة", "tone": "+"}], "sentiment_label": "احتفاظ"}
    cache.set(k, op, 3600)
    return op
def fake_rules(symbol, name, analysis):
    calls["rules"] += 1
    return {"verdict": "رأيٌ قاعديّ", "points": [{"t": "نقطة", "tone": "•"}], "sentiment_label": "احتفاظ"}
async def no_ev(s):
    return {}
AN.analyze_company = fake_analyze
AC.stock_opinion = fake_opinion
RO.build_stock_opinion = fake_rules
AE.argaam_evidence = no_ev
AE.evidence_lines = lambda x: []
AM.dossier = lambda s, a: {}

class R:
    def scalars(self): return self
    def all(self): return []
class DB:
    async def execute(self, q): return R()

who = {"uid": 7}
T.member_uid = lambda: who["uid"]

async def ask(sym):
    out = await EP.get_stock_opinion(sym, "", db=DB())
    return ((out.get("data") or {}) if isinstance(out, dict) else {}).get("verdict")

async def main():
    res = {"allow": allow, "cap": EP.MEMBER_OPINIONS_PER_DAY}
    # ٢ رأيٌ مخزَّنٌ اليوم (كتبه المالك) — يُقرأ للعضو بلا نداء
    cache.set(AC.opinion_key("1120", 0), {"verdict": "رأيُ المالك المخزَّن", "points": [{"t": "ن", "tone": "+"}], "sentiment_label": "احتفاظ"}, 3600)
    a0 = dict(calls)
    res["cached_verdict"] = await ask("1120")
    res["cached_calls"] = calls["ai"] - a0["ai"]
    # ٣ رموزٌ لم تُكتب: الحدُّ ثمّ القاعديّ
    vs = [await ask(f"9{i:03d}") for i in range(EP.MEMBER_OPINIONS_PER_DAY + 3)]
    res["member_ai"], res["member_rules"] = calls["ai"], calls["rules"]
    res["tail"] = vs[-3:]
    res["counter"] = cache.get(f"ai:member-opinions:7:{date.today().isoformat()}")
    # ٤ المالك
    who["uid"] = None
    b = calls["ai"]
    for i in range(3):
        await ask(f"8{i:03d}")
    res["owner_ai"] = calls["ai"] - b
    print("RESULT " + json.dumps(res, ensure_ascii=False))
asyncio.run(main())
'''
work = Path(tempfile.mkdtemp(prefix="sp_d934_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), JWT_SECRET="d934-test-secret",
           APP_PASSWORD="pw-d934", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", SP_CACHE_WRITE_EVERY="3600")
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
    # ‏D936: وتقييمُ محفظته ومخاطرُها ورؤيةُ شركاتها — من محفظته هو بمخزنٍ بمفتاحه (‏members_portfolio_ai_d936.py)
    open_ = ["/api/v1/ai/opportunities", "/api/v1/ai/stock-opinion/2222", "/api/v1/ai/evaluation", "/api/v1/ai/risk", "/api/v1/ai/portfolio-insight"]
    check(all(A[p] for p in open_) and not any(v for p, v in A.items() if p not in open_),
          "١ للعضو فرصُ السوق ورأيُ الشركة وتحليلُ محفظته — وحالةُ المزوّد والتقريرُ والحوارُ والمستشارُ للمالك",
          " · ".join(f"{p.split('/ai/')[1]}={'✓' if v else '✗'}" for p, v in A.items()))
    check(R["cached_verdict"] == "رأيُ المالك المخزَّن" and R["cached_calls"] == 0,
          "٢ رأيُ اليوم المخزَّن يُقرأ للعضو بلا نداءٍ جديد (عقلٌ واحد)", f"{R['cached_verdict']} · نداءات {R['cached_calls']}")
    cap = R["cap"]
    check(R["member_ai"] == cap and R["member_rules"] == 3 and all(v == "رأيٌ قاعديّ" for v in R["tail"]) and R["counter"] == cap,
          f"٣ رأيٌ جديدٌ بالذكاء حتى الحدّ اليوميّ ({cap}) وفوقه الرأيُ القاعديّ من الأرقام نفسِها",
          f"بالذكاء {R['member_ai']} · قاعديّ {R['member_rules']} · العدّاد {R['counter']}")
    check(R["owner_ai"] == 3, "٤ المالكُ بلا حدّ", f"نداءاتُ المالك {R['owner_ai']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
