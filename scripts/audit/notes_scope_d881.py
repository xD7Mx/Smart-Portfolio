#!/usr/bin/env python3
"""حارسُ D881: ملاحظةٌ بنطاقٍ غير صحيح تُرفض برسالةٍ (422) — لا خطأَ خادم (500).

قِيس أثناء بناء حارس D880 (2026-12-02): ‏POST /notes بنطاقٍ غيرِ MARKET وPORTFOLIO ردّ 500؛ لأنّ النطاقَ نصٌّ حرٌّ
عند الباب (‏scope: str) وتعدادٌ في القاعدة (‏Enum(NoteScope))، فلا يُرفض إلا حين تكتب القاعدة. والقراءةُ بنطاقٍ غيرِ صحيح
(‏GET /notes?scope=…) كذلك. والملاحظةُ الفارغةُ بعد قصّ المسافات كانت تُحفظ.

  ١ البنية: النطاقُ عند الباب من التعداد نفسه، في الإضافة والقراءة
  ٢ حيّ على Postgres: الإضافةُ والقراءةُ بنطاقٍ غيرِ صحيح 422، والفارغةُ 422، وملاحظةُ المحفظة بلا شركةٍ 422
    — والصحيحةُ تُحفظ وتُقرأ بنطاقها، ولا 500 في شيءٍ منها

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/notes_scope_d881.py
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
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail and not ok else ""))


ep = (B / "app/api/v1/endpoints/notes.py").read_text(encoding="utf-8")
check("    scope: NoteScope\n" in ep and "scope: Optional[NoteScope] = None" in ep and "scope: str" not in ep
      and "Optional[str] = None" not in ep,
      "١ النطاقُ عند الباب من التعداد نفسه (‏NoteScope) — في الإضافة والقراءة، لا نصٌّ حرٌّ تكتشفه القاعدة")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٢ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d881g"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    work = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://x", timeout=60) as c:
        tok = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-one"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {tok}"}
        st = lambda r: r.status_code
        R["bad_add"] = st(await c.post("/api/v1/notes", json={"content": "نصّ", "scope": "BAD"}, headers=H))
        R["bad_list"] = st(await c.get("/api/v1/notes?scope=BAD", headers=H))
        R["empty"] = st(await c.post("/api/v1/notes", json={"content": "   ", "scope": "MARKET"}, headers=H))
        R["pf_no_company"] = st(await c.post("/api/v1/notes", json={"content": "نصّ", "scope": "PORTFOLIO"}, headers=H))
        r = await c.post("/api/v1/notes", json={"content": "  ملاحظةُ سوقٍ  ", "scope": "MARKET"}, headers=H)
        R["good"] = [st(r), (r.json().get("data") or {}).get("scope"), (r.json().get("data") or {}).get("content")]
        r = await c.get("/api/v1/notes?scope=MARKET", headers=H)
        R["list_market"] = [st(r), [n["content"] for n in r.json()["data"]]]
        r = await c.get("/api/v1/notes?scope=PORTFOLIO", headers=H)
        R["list_pf"] = [st(r), len(r.json()["data"])]
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-one",
               JWT_SECRET="d881-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
               SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"))
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "٢ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        print("  ", R)
        check(R["bad_add"] == 422 and R["bad_list"] == 422,
              "٢ الإضافةُ والقراءةُ بنطاقٍ غيرِ صحيح تُرفضان برسالة (422) — لا خطأَ خادم", f"{R['bad_add']} · {R['bad_list']}")
        check(R["empty"] == 422 and R["pf_no_company"] == 422,
              "٢ والملاحظةُ الفارغةُ وملاحظةُ المحفظة بلا شركةٍ ترفضان (422)", f"{R['empty']} · {R['pf_no_company']}")
        check(R["good"] == [200, "MARKET", "ملاحظةُ سوقٍ"] and R["list_market"] == [200, ["ملاحظةُ سوقٍ"]] and R["list_pf"] == [200, 0],
              "٢ والصحيحةُ تُحفظ مقصوصةً وتُقرأ بنطاقها", f"{R['good']} · {R['list_market']} · {R['list_pf']}")
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    subprocess.run(["rm", "-rf", str(work)])

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
