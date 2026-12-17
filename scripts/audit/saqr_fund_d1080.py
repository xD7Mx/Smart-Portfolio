#!/usr/bin/env python3
"""حارسُ D1080 — «ارفعه إلى ألف» (المالك 2026-12-17، عن محفظة صقر الأمريكيّ التجريبيّة بعد أن بلغت 195.35$).

لا طريقَ لقيمة المحفظة على الخادم إلا من شاشة المالك («قيمةُ المحفظة» — ‏D769)، و«تجربةٌ جديدة» (‏saqr_restart) تؤرشف التجربةَ
ومراكزَها القائمة فيضيع من سجلّ المسارات ما لم يُغلق بعد. فمهمّةٌ تجعل القيمةَ ما سمّاه المالك بتمويلٍ يُضاف إلى النقد:

  ١ القيمةُ الآن هي المسمّاة (195.35 ⇐ 1,000) والفرقُ تمويلٌ في النقد ورأسِ المال ومسجَّلٌ في «التمويل»
  ٢ صافي الربح والمراكزُ القائمةُ والمغلقةُ والأوامرُ كما هي، والتجربةُ نفسُها (لا أرشيف)
  ٣ حدُّ المالك قبل أيّ طلب: ‎10…5000$‎ للأمريكيّ و‎10…100,000‎ ر.س للسعوديّ، والسوقُ وأرقامٌ وحدها في مهمّة الخادم
  ٤ عبر واجهة التطبيق، والتوكنُ قصيرٌ يُبطَل بعدها ولا يُطبع

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/saqr_fund_d1080.py
"""
import asyncio
import importlib.util
import json
import os
import re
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


# ٣ (ثابت)
ops = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
blk = ops[ops.find("            saqr_fund)"):]
blk = blk[:blk.find('saqr_fund.py "$P" ;;') + 21]
sys.path.insert(0, str(B))
_sp = importlib.util.spec_from_file_location("sf", ROOT / "scripts/ops/saqr_fund.py")
SF = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(SF)


def _rej(v, m="us"):
    try:
        asyncio.run(SF.fund(None, m, v))
    except SystemExit as e:
        return "خارج حدّ المالك" in str(e)
    except Exception:                                             # noqa: BLE001
        return False
    return False


check("- saqr_fund" in ops and "us:[0-9]*|sa:[0-9]*)" in blk and "*[!0-9]*" in blk and "exit 2" in blk and '/app/scripts/ops/saqr_fund.py "$P"' in blk
      and _rej(5001) and _rej(5) and not _rej(5000) and _rej(100001, "sa") and not _rej(50000, "sa"),
      "٣ مهمّةُ ‏saqr_fund: السوقُ وأرقامٌ وحدها، والسكربتُ يرفض ما فوق 5000$ أو 100,000 ر.س أو دون 10 قبل أيّ طلب",
      f"5001 {_rej(5001)} · 5 {_rej(5)} · 5000 {not _rej(5000)} · السعوديّ 100001 {_rej(100001, 'sa')}")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ١ · ٢ · ٤ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
    sys.exit(fail)
dbn = "sp_d1080sf"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


HARNESS = r'''
import asyncio, json, os, sys
async def main():
    from app.core.database import init_db
    await init_db()
    import httpx
    from main import app
    from app.services import saqr_trader as SQ
    sys.path.insert(0, os.environ["SP_OPS"])
    import saqr_fund as F
    st = SQ.fresh(250.0, True, "us")
    st["cash"] = 195.35
    st["settings"] = {"fwd": True, "gap": True, "per_trade": 1500, "auto": False}
    st["positions"] = [{"id": "p-q", "symbol": "QQQ", "contract": "QQQ261216P00627000", "kind": "option", "type": "put", "qty": 1, "entry_px": 0.55,
                        "cost": 55.65, "stop": 0, "peak": 0.55, "opened": SQ._iso(), "auto": True, "fwd": True, "bid": 0.0, "ask": 0.0, "S": 630.0,
                        "strike": 627.0, "expiry": "2026-12-16"}]
    st["closed"] = [{"id": "c1", "symbol": "SPY", "contract": "SPY", "kind": "stock", "type": "stock", "qty": 1, "entry_px": 100.0, "cost": 100.0,
                     "exit_px": 101.0, "proceeds": 101.0, "fee_out": 0.0, "pl": 1.0, "pl_pct": 1.0, "opened": "2026-12-01T15:00:00+00:00",
                     "closed": "2026-12-02T15:00:00+00:00", "reason": "time", "reason_ar": "الأجل", "note": "", "auto": True, "name": "SPY"}]
    st["capital"] = 250.0 - 1.0
    SQ.save(st)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        res = await F.fund(c, "us", 1000.0)
    ok, msg = F.verdict(res)
    new = SQ.load("us")
    arch = os.path.join(os.path.dirname(SQ._path("us")), "archive")
    from app.core import auth as A
    b, a = res["before"], res["after"]
    print("RESULT " + json.dumps({"ok": ok, "b_eq": b["equity"], "a_eq": a["equity"], "b_pl": b["pl"], "a_pl": a["pl"], "cash": new["cash"],
        "capital": new["capital"], "fund": (new.get("fundings") or [None])[-1], "pos": len(new["positions"]), "closed": len(new["closed"]),
        "settings": new.get("settings"), "runs": len(new.get("runs") or []), "arch": os.path.isdir(arch) and bool(os.listdir(arch)),
        "revoked": len(getattr(A, "_revoked_jti", {}) or {})}, ensure_ascii=False, default=str))
asyncio.run(main())
'''
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp(prefix="sp_d1080_"))
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d1080sf", JWT_SECRET="d1080sf-test-secret",
           PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           BACKUP_DIR=str(work / "b"), SP_OPS=str(ROOT / "scripts/ops"))
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
finally:
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "١ · ٢ · ٤ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
f = R["fund"] or {}
check(abs(R["a_eq"] - 1000) < 0.01 and abs(R["cash"] - 1000) < 0.01 and abs(f.get("delta", 0) - (1000 - R["b_eq"])) < 0.01
      and abs(R["capital"] - (249 + 1000 - R["b_eq"])) < 0.01,
      "١ القيمةُ الآن 1,000 والفرقُ تمويلٌ في النقد ورأسِ المال ومسجَّلٌ في «التمويل»",
      f"قبل {R['b_eq']} · بعد {R['a_eq']} · النقد {R['cash']} · رأس المال {R['capital']} · التمويل {f}")
check(R["ok"] and abs(R["a_pl"] - R["b_pl"]) < 0.01 and R["pos"] == 1 and R["closed"] == 1 and R["runs"] == 0 and not R["arch"]
      and {k: (R["settings"] or {}).get(k) for k in ("fwd", "gap", "per_trade", "auto")} == {"fwd": True, "gap": True, "per_trade": 1500, "auto": False},
      "٢ صافي الربح والمركزُ القائمُ والمغلقةُ والأوامرُ كما هي، والتجربةُ نفسُها بلا أرشيف",
      f"حكمُ المهمّة {R['ok']} · صافي الربح {R['b_pl']} ⇐ {R['a_pl']} · مراكز {R['pos']} · مغلقة {R['closed']} · تجارب {R['runs']} · أرشيف {R['arch']} · الأوامر {R['settings']}")
src = (ROOT / "scripts/ops/saqr_fund.py").read_text(encoding="utf-8")
check(R["revoked"] >= 1 and '"/api/v1/market/saqr/settings"' in src and '"equity_to"' in src and "/api/v1/auth/logout" in src
      and "minutes=5" in src and not re.search(r"print\([^)]*tok\b", src),
      "٤ المهمّةُ عبر واجهة التطبيق (‏equity_to كبطاقة «قيمةُ المحفظة»)، والتوكنُ قصيرٌ يُبطَل بعدها ولا يُطبع", f"مُبطَلات {R['revoked']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
