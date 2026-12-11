#!/usr/bin/env python3
"""حارسُ D884–D887: طلباتُ المالك 2026-12-03 بعد أن جرّب حساباً جديداً.

  ‏D885 «التقريرُ اليوميّ اجعله يظهر على جميع الحسابات إن لم تكن هناك مشكلة» — والمشكلةُ أنّ تقاريرَ المكتب تُكتب لمحافظ المالك:
       مراكزُه ونصٌّ كتبه النموذجُ وهو يراها، ورقمُ محفظة العضو يطابق رقمَ محفظته. فلغير المالك تقريرُ السوق وحده:
    ١ البنية: «research-desk» في قائمة العضو، وكتابةُ التقرير للمالك وحده، والعضوُ يُعطى ‏RD.MARKET أيّاً كان ما يطلب
    ٢ تقريرُ السوق يُكتب بلا مراكز (لا تُقرأ أصلاً) ولا اسمِ محفظة، وما ذكر فيه النموذجُ «محفظتنا/مراكزنا» يُسقط
    ٣ العضو: الخلاصةُ والورقةُ والملفُّ من تقرير السوق — لا شيءَ من تقرير المالك (ولو طلب محفظةَ المالك برقمها)، والمالكُ كما كان؛
      وإن لم يُكتب تقريرُ السوق لآخر جلسةٍ (حسابٌ جديد) فيُكتب مرّةً في الخلفية
  ‏D887 «أضف قسمَ التقارير لبقيّة الحسابات» — تقاريرُ المحفظة من قاعدته وحدها:
    ٤ حيّ على Postgres: العضوُ يُنشئ تقريرَه ويراه، والمالكُ لا يراه ولا يرى العضوُ تقاريرَ المالك؛ والذكاءُ والمكتبةُ مغلقان له
  ‏D884 «اجعل الفيواب مطفأً في المؤشّر افتراضاً» · ‏D886 «القائمةُ الجانبية: طويلٌ ثمّ قصير»:
    ٥ الافتراضُ والترحيلُ مرّةً، والترتيبُ الافتراضيُّ وإعادتُه بلا حفظٍ على الخادم

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/accounts_d885.py
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
F = ROOT / "frontend/src"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail and not ok else ""))


ten = (B / "app/core/tenancy.py").read_text(encoding="utf-8")
ep = (B / "app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
rd = (B / "app/services/research_desk.py").read_text(encoding="utf-8")
grp = re.search(r"MEMBER_GROUPS = frozenset\(\{([\s\S]*?)\}\)", ten).group(1)
mkt = re.search(r"MEMBER_MARKET = frozenset\(\{([\s\S]*?)\}\)", ten).group(1)
check('"research-desk"' in mkt and '"reports"' in grp and '"ai"' not in grp and '"library"' not in grp
      and '@router.post("/research-desk/run", dependencies=[Depends(require_owner)])' in ep
      and "if _member_desk():\n        return RD.MARKET, _market_only(RD.load_report(RD.MARKET, day)), True" in ep,
      "١ التقريرُ اليوميّ في قائمة العضو، وكتابتُه للمالك وحده، والعضوُ يُعطى تقريرَ السوق وحده أيّاً كان ما يطلب — والتقاريرُ له، لا الذكاءُ ولا المكتبة")
check("ps = [] if market_only else await _positions(db)" in rd and "portfolio=_MO_NOTE if market_only else _fmt_positions(ps)" in rd
      and "v = _market_only_clean(v, market)" in rd and "picks = [] if market_only else" in rd,
      "١ تقريرُ السوق: لا تُقرأ المراكز، والنموذجُ يُعطى «لا محفظة» مكانها، وما ذكر «محفظتنا» يُسقط، ولا اختيارات")

work = Path(tempfile.mkdtemp())
# مخزنُ الحالة مؤقّتٌ قبل استيراد المحرّك (‏audit_sandbox — بالصيغة التي يقرؤها: إسنادٌ صريحٌ لا ‏update)
os.environ["LASTGOOD_PATH"] = str(work / "lg.json")
os.environ["SP_STATE_DIR"] = str(work)
os.environ["JWT_SECRET"] = "d885-test"
os.environ.setdefault("DATABASE_URL", "postgresql://sp@/sp_d885x?host=/tmp&port=1")
sys.path.insert(0, str(B))
from datetime import date  # noqa: E402
from app.services import research_desk as RD  # noqa: E402
from app.services import research_paper as RP  # noqa: E402
from app.core.database import set_db_route  # noqa: E402

# ٢ تقريرُ السوق يُكتب بلا مراكز ولا محفظة
MK = {"date": "2026-12-02", "tasi": {"close": 11000.5, "pct": 0.42}, "breadth": {"value": 5.2e9, "up": 120, "down": 90}, "tech": {"view": "احتفاظ"}}
seen = {"pos": 0, "prompt": ""}


async def _gem(parts, max_tokens, temperature=0.1, deadline=None):
    seen["prompt"] = parts[0]["text"]
    return {"headline": "السوقُ يرتفع ومحفظتنا تستفيد", "local": [{"text": "أرامكو ترفع التوزيع", "src": [1]},
                                                              {"text": "خبرٌ يدعم مراكزنا في البنوك", "src": [1]}],
            "global": [{"text": "الفيدرالي يثبّت الفائدة", "src": [1]}], "portfolio": [{"symbol": "1120", "text": "س", "src": [1]}],
            "watch": [{"text": "اجتماع أوبك", "src": [1]}]}


async def _nopos(db):
    seen["pos"] += 1
    raise RuntimeError("لا تُقرأ المراكز")


async def _empty(*a, **k):
    return []


async def _reg(*a, **k):
    return {}, []
RD._gemini, RD._positions, RD.wire_sources, RD.watch_self, RD.regional_self = _gem, _nopos, _empty, _empty, _reg
RD.recent_sources = lambda notes, today, *a, **k: [{"key": "h1", "local_news": ["أرامكو ترفع التوزيع"], "global_news": [], "risks": []}]
RD.knowledge = lambda: {"notes": []}
RD.latest_tables = lambda notes, today, upto=None: ({}, [])
RP.market_analysis, RP.tech_commentary, RP.averages = (lambda m, a: {}), (lambda m: ([], [], "")), (lambda st, d: {})   # حسابُ السوق ليس موضعَ الفحص
RP.pdf_warm = lambda *a, **k: False
mr = asyncio.run(RD.compose_for(None, RD.MARKET, "السوق", dict(MK), date(2026, 12, 2), market_only=True))
pr = seen["prompt"]
check(seen["pos"] == 0 and mr["positions"] == [] and mr["portfolio"] == [] and mr["picks"] == [] and mr.get("market_only")
      and "محفظتنا" not in pr and "لمحفظة «" not in pr and "مراكزَنا" not in pr and RD._MO_NOTE[:30] in pr,
      "٢ تقريرُ السوق: لا تُقرأ المراكزُ أصلاً، ولا يرى النموذجُ «محفظتنا» ولا اسمَ محفظة — بل «لا محفظة»",
      f"{seen['pos']} · {[k for k in ('محفظتنا', 'لمحفظة «', 'مراكزَنا') if k in pr]}")
check("محفظتنا" not in mr["headline"] and mr["headline"].startswith("تاسي يغلق") and [x["text"] for x in mr["local"]] == ["أرامكو ترفع التوزيع"],
      "٢ وما كتبه النموذجُ عن «محفظتنا/مراكزنا» يُسقط: العنوانُ من أرقام الجلسة، والخبرُ المنسوبُ إلى مراكزنا يُحذف",
      f"{mr['headline']} · {mr['local']}")

# ٣ العضوُ لا يرى من تقرير المالك شيئاً — ولو طلب محفظتَه برقمها
SECRET = {"pname": "محفظةُ المالك السرّيّة", "head": "عنوانٌ يذكر مراكزَ المالك", "pos": "شركةٌ يملكها المالكُ وحده"}
owner_rep = {"date": "2026-12-02", "portfolio_id": 1, "portfolio_name": SECRET["pname"], "market": dict(MK), "headline": SECRET["head"],
             "local": [{"text": "خبرُ السوق", "src": [1]}], "global": [], "positions": [{"symbol": "9999", "name": SECRET["pos"], "view": "احتفاظ"}],
             "portfolio": [{"symbol": "9999", "text": SECRET["pos"]}], "picks": []}
RD.save_report(owner_rep)
from app.api.v1.endpoints import market as EP  # noqa: E402
calls = []


async def _fake_market(day=None, market=None):
    calls.append(day)
    RD.save_report({**mr, "date": day})
    return mr
o_cm = RD.compose_market
RD.compose_market = _fake_market


async def _member_flow():
    set_db_route(5)
    v1 = (await EP.research_desk_view(None, "1"))["data"]            # لا تقريرَ للسوق بعد ⇒ يُكتب في الخلفية
    await asyncio.sleep(0.2)
    v2 = (await EP.research_desk_view(None, "1"))["data"]
    paper = (await EP.research_desk_paper(None, "all", "1"))["data"]
    link = (await EP.research_desk_pdf_link(None, "1"))["data"]
    set_db_route(None)
    own = (await EP.research_desk_paper(None, "all", "1"))["data"]
    return v1, v2, paper, link, own
v1, v2, paper, link, own = asyncio.run(_member_flow())
RD.compose_market = o_cm
html = paper.get("html") or ""
leak = [k for k, s in SECRET.items() if s in html or s in json.dumps(v2, ensure_ascii=False)]
check(calls == ["2026-12-02"] and v1["report"] is None and v2["report"] and v2["report"]["headline"] == mr["headline"]
      and v2["market_only"] and v2["dates"] == [{"date": "2026-12-02", "label": v2["dates"][0]["label"]}],
      "٣ حسابٌ جديدٌ بلا تقرير سوقٍ لآخر جلسة: يُكتب له مرّةً في الخلفية ثمّ يظهر — بتاريخ جلسة المالك نفسِها", f"{calls} · {v2.get('report')}")
check(not leak and html and paper.get("market_only") and "k=market" in link["path"] and "mo=1" in link["path"],
      "٣ والعضوُ لا يرى من تقرير المالك شيئاً ولو طلب محفظتَه برقمها: لا اسمَ محفظته ولا عنوانَه ولا مراكزَه — والملفُّ من تقرير السوق",
      f"{leak} · {link.get('path', '')[:60]}")
check(SECRET["head"] in (own.get("html") or "") and not own.get("market_only"), "٣ والمالكُ يرى تقريرَه كما كان")

# ٤ حيّ: التقاريرُ للعضو من قاعدته، والذكاءُ والمكتبةُ مغلقان
port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٤ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d885g"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    for d in (dbn, f"{dbn}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    w2 = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-one"})).json()["data"]["access_token"]
        H = lambda t: {"Authorization": f"Bearer {t}"}
        R["own_gen"] = (await c.post("/api/v1/reports/generate?report_type=WEEKLY", headers=H(own))).status_code
        mem = (await c.post("/api/v1/auth/signup", json={"email": "friend9@example.com", "password": "secret-88"},
                            headers={"X-Forwarded-For": "6.6.6.6"})).json()["data"]["access_token"]
        R["mem_list0"] = len((await c.get("/api/v1/reports", headers=H(mem))).json()["data"])
        R["mem_gen"] = (await c.post("/api/v1/reports/generate?report_type=MONTHLY", headers=H(mem))).status_code
        ml = (await c.get("/api/v1/reports", headers=H(mem))).json()["data"]
        ol = (await c.get("/api/v1/reports", headers=H(own))).json()["data"]
        R["mem_list"] = [x["type"] for x in ml]
        R["own_list"] = [x["type"] for x in ol]
        R["mem_get"] = (await c.get(f"/api/v1/reports/{ml[0]['id']}", headers=H(mem))).status_code if ml else None
        R["desk"] = (await c.get("/api/v1/market/research-desk", headers=H(mem))).status_code
        R["desk_run"] = (await c.post("/api/v1/market/research-desk/run", headers=H(mem))).status_code
        R["ai"] = (await c.get("/api/v1/ai/report", headers=H(mem))).status_code
        R["lib"] = (await c.get("/api/v1/library", headers=H(mem))).status_code
    print("RESULT " + json.dumps(R, ensure_ascii=False))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-one",
               JWT_SECRET="d885-live", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
               SP_STATE_DIR=str(w2), LASTGOOD_PATH=str(w2 / "lg.json"))
    pr2 = subprocess.run([sys.executable, "-c", script], cwd=str(w2), env=env, capture_output=True, text=True, timeout=600)
    line = next((x for x in pr2.stdout.splitlines() if x.startswith("RESULT ")), None)
    if not line:
        check(False, "٤ السيناريو الحيّ يعمل", (pr2.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        print("  ", R)
        check(R["own_gen"] == 200 and R["mem_list0"] == 0 and R["mem_gen"] == 200 and R["mem_list"] == ["MONTHLY"]
              and R["own_list"] == ["WEEKLY"] and R["mem_get"] == 200,
              "٤ ‏D887: العضوُ يُنشئ تقريرَه من قاعدته ويفتحه — ولا يرى تقريرَ المالك، ولا يرى المالكُ تقريرَه", json.dumps(R, ensure_ascii=False))
        check(R["desk"] == 200 and R["desk_run"] == 403 and R["ai"] == 403 and R["lib"] == 403,
              "٤ والتقريرُ اليوميّ يُقرأ له (200) ولا يكتبه (403)، وتحليلُ الذكاء والمكتبةُ مغلقان له",
              f"{R['desk']} · {R['desk_run']} · {R['ai']} · {R['lib']}")
    for d in (dbn, f"{dbn}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    subprocess.run(["rm", "-rf", str(w2)])

# ٥ ‏D884 · D886
d7 = (F / "components/analysis/d7m.ts").read_text(encoding="utf-8")
pc = (F / "components/chart/ProChart.tsx").read_text(encoding="utf-8")
check(re.search(r"\bvwap: false, vwapAnchor:", d7) is not None and re.search(r"fibV: [6-9],", d7)   # ‏D1009: الترحيلُ يمتدّ (7)
      and "if ((Number(sv.fibV) || 1) < 6) m.vwap = false;" in pc and re.search(r"return \{ \.\.\.m, fibV: [6-9] \};", pc),
      "٥ ‏D884: الفيوابُ مطفأٌ افتراضاً، والإعداداتُ المحفوظةُ تُرحَّل مرّةً (وما يختاره المالكُ بعدها يبقى)")
ap = (F / "store/appStore.ts").read_text(encoding="utf-8")
order = re.search(r"export const DEFAULT_PAGE_ORDER = (\[[^\]]*\]);", ap)
reset = re.search(r"resetUserLayout: \(\) => \{([^}]*)\}", ap)
check(order is not None and json.loads(order.group(1)) == ["portfolio", "market", "watchlist", "reports", "ai", "library", "calculators",
                                                            "notifications", "settings"]
      and reset is not None and "_pushLayout" not in reset.group(1) and "...userLayoutDefaults()," in ap,
      "٥ ‏D886: الترتيبُ الافتراضيُّ طويلٌ ثمّ قصير (المحفظةُ أوّلاً والإعداداتُ آخراً)، والحالةُ الأولى منه، وإعادتُه لا تُحفظ على الخادم")

subprocess.run(["rm", "-rf", str(work)])
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
