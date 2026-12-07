#!/usr/bin/env python3
"""حارسُ المرحلة الثالثة عشرة (كسرُ التطبيق) — كلُّ نقطةِ كتابةٍ في المال تُدفع بمدخلاتٍ تالفة: لا ‎500‎، ولا أثرَ في الأرقام.

على الواجهة البرمجيّة الحقيقيّة وقاعدةِ Postgres مؤقّتة بمحفظةٍ صغيرة. لكلّ مسار ‏POST/PATCH/PUT/DELETE في أقسام المال
(المحافظ · الشركات · المراكز · العمليات · الأقساط · النقد · التوزيعات · المنح · الأهداف · الملاحظات · التوزيع النسبيّ · السيولة)
تُرسل: ‏JSON تالف · جسمٌ فارغ · ‏null · قيمٌ ‏null في كلّ حقل · نصٌّ في الأرقام · أرقامٌ سالبةٌ وضخمة · تاريخٌ مستحيل · ومعرّفٌ غيرُ موجود
وغيرُ رقميّ في المسار. وما يمسح أو يستعيد (النسخ والاستعادة وإعادة الضبط) خارجَ هذا المسح عمداً، وله حرّاسه.

  ١ لا ردَّ ‎5xx‎ لأيّ مدخلٍ تالف — الخطأ يُقال (‏4xx) لا ينهار
  ٢ ولا تتغيّر أرقامُ المحفظة بعد المسح كلِّه: النقدُ وعددُ العمليات والمراكزُ وكمّياتُها وتكلفتُها كما كانت

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/chaos_api_d959.py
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


port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP المسحُ الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    sys.exit(0)
dbn = "sp_d959chaos"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp())
script = r'''
import asyncio, json, re, httpx
SECTIONS = ("/portfolios", "/portfolio", "/companies", "/holdings", "/transactions", "/installments", "/cash", "/dividends",
            "/bonus", "/goals", "/notes", "/allocation", "/liquidity")
SKIP = re.compile(r"restore|reset|factory|import|wipe|purge|backup|copy|sync|refresh|recompute|rebuild|fetch|scan|ai|upload|logo|avatar")
async def main():
    from app.core.database import init_db
    await init_db()
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 95.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    from main import app
    routes = []
    for r in app.routes:
        p = getattr(r, "path", "")
        for m in (getattr(r, "methods", None) or ()):
            if m in ("POST", "PATCH", "PUT", "DELETE") and p.startswith("/api/v1") and any(p[7:].startswith(s) for s in SECTIONS) and not SKIP.search(p):
                routes.append((m, p))
    R = {"routes": len(routes), "errors": [], "sent": 0}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d959chaos"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        await c.post("/api/v1/cash/deposit", json={"amount": 50000, "date": "2026-01-02"}, headers=H)
        await c.post("/api/v1/companies", json={"symbol": "1120", "name_ar": "الراجحي"}, headers=H)
        cid = (await c.get("/api/v1/companies", headers=H)).json()["data"][0]["id"]
        await c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": "BUY", "shares": 100, "price_per_share": 80,
                                                   "transaction_date": "2026-02-01"}, headers=H)
        async def state():
            cash = (await c.get("/api/v1/cash", headers=H)).json()["data"].get("available_cash")
            t = (await c.get("/api/v1/transactions", headers=H)).json()["data"]
            t = t.get("items", t) if isinstance(t, dict) else t
            h = (await c.get("/api/v1/holdings", headers=H)).json()["data"]
            h = h.get("holdings", h) if isinstance(h, dict) else h
            return {"cash": cash, "n_tx": len(t), "h": sorted([str(x.get("quantity")), str(x.get("invested_amount"))] for x in h)}
        before = await state()
        BAD = [("raw", b"{bad json"), ("raw", b""), ("json", None), ("json", []), ("json", "x"),
               ("json", {"company_id": None, "amount": None, "shares": None, "price_per_share": None, "date": None, "transaction_date": None}),
               ("json", {"company_id": "abc", "amount": "مئة", "shares": "x", "price_per_share": "y", "transaction_type": 5}),
               ("json", {"company_id": cid, "amount": -1e18, "shares": -5, "price_per_share": -1, "transaction_type": "BUY",
                         "transaction_date": "2026-02-30", "date": "2026-13-45"}),
               ("json", {"company_id": cid, "amount": 1e308, "shares": 1e308, "price_per_share": 1e308, "transaction_type": "SELL",
                         "transaction_date": "9999-99-99"}),
               ("json", {"quantity": -5, "average_cost": -1}), ("json", {"quantity": 1e300, "average_cost": 1e300}),
               ("json", {"company_id": 999999999, "amount": 10, "shares": 1, "price_per_share": 1, "transaction_type": "BUY",
                         "transaction_date": "2026-03-01"})]
        for m, p in routes:
            paths = {re.sub(r"\{[^}]+\}", "999999", p), re.sub(r"\{[^}]+\}", "abc", p), re.sub(r"\{[^}]+\}", str(cid), p)}
            for pp in paths:
                if m == "DELETE" and pp.endswith("/" + str(cid)) or (m == "DELETE" and ("/" + str(cid) + "/") in pp):
                    continue                              # الحذفُ بمعرّفٍ حقيقيّ حذفٌ صحيح لا مدخلٌ تالف
                for kind, body in BAD:
                    kw = {"content": body, "headers": dict(H, **{"Content-Type": "application/json"})} if kind == "raw" else {"json": body, "headers": H}
                    if m == "DELETE":
                        kw = {"headers": H}
                    try:
                        r = await c.request(m, pp, **kw)
                        code = r.status_code
                    except Exception as e:
                        code = "EXC " + type(e).__name__
                    R["sent"] += 1
                    if not isinstance(code, int) or code >= 500:
                        R["errors"].append([m, pp, kind, str(body)[:60], code])
                    if m == "DELETE":
                        break
        R["before"], R["after"] = before, await state()
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d959chaos",
           JWT_SECRET="d959chaos-test-0123456789abcdef", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"))
pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=1500)
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
if not line:
    check(False, "المسحُ الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
errs = R["errors"]
check(R["routes"] >= 20 and R["sent"] > 200 and not errs,
      "١ لا ردَّ ‎5xx‎ لأيّ مدخلٍ تالف في نقاط كتابة المال",
      f"مسارات {R['routes']} · طلبات {R['sent']} · انهيارات {len(errs)}" + ("" if not errs else " — " + json.dumps(errs[:8], ensure_ascii=False)))
check(R["before"] == R["after"], "٢ وأرقامُ المحفظة كما كانت بعد المسح كلِّه (النقد · عددُ العمليات · المراكز)",
      f"{R['before']} ⇒ {R['after']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
