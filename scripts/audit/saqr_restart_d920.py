#!/usr/bin/env python3
"""حارسُ D920 — «بالنسبة لصقر الأمريكي ابدأ بالميزانية من جديد» (المالك 2026-12-04).

كانت «تجربةٌ جديدة» (‏saqr_trader.set_capital) تبني الدفترَ من ‎fresh()‎ بلا إعدادات: فتُمحى أوامرُ المالك معها — التداولُ الآليُّ
يُطفأ، وحدُّ الصفقة والنمطُ وحدُّ النجاح تعود افتراضيّة — ولا يبقى من الدفتر القديم إلا سطرُ ملخّص (الصفقاتُ والسجلُّ والإشاراتُ تُمحى)،
وتجاربُ سابقةٌ تُفقد إن لم يكن في الحاليّة صفقة. ولا طريقَ لتنفيذها على الخادم إلا من شاشة المالك.

  ١ تجربةٌ جديدة بالميزانية نفسِها: رأسُ المال والنقدُ هما الميزانية، والمراكزُ والمغلقةُ فارغة، والتجربةُ السابقةُ ملخّصةٌ في «التجارب»
  ٢ أوامرُ المالك كما هي (آليّ · حدُّ الصفقة · النمط · حدُّ النجاح) وصقرٌ يعمل كما كان
  ٣ الدفترُ القديمُ كاملاً في ‎saqr/archive/‎ — بايتاً ببايت — واسمُه في ملخّص التجربة
  ٤ مهمّةُ الخادم (‏scripts/ops/saqr_restart.py) تمرّ بواجهة التطبيق نفسِها، بتوكنٍ يُبطَل بعدها ولا يُطبع، والسوقُ us أو sa لا غير

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/saqr_restart_d920.py
"""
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


# ٤ (ثابت) مهمّةُ الخادم
ops = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
blk = ops[ops.find("            saqr_restart)"):]
blk = blk[:blk.find('saqr_restart.py "$P" ;;') + 24]
check("- saqr_restart" in ops and 'us|sa|us:cash) ;;' in blk and 'exit 2' in blk and "/app/scripts/ops/saqr_restart.py \"$P\"" in blk,
      "٤ مهمّةُ الخادم ‏saqr_restart: السوقُ us أو sa لا غير (ومعه ‏us:cash بنقد الحساب الأساسيّ — ‏D1113)، وتشغّل ‏scripts/ops/saqr_restart.py")

# ٤ب ‏D1020 (المالك 2026-12-11: رأسُ مالٍ افتراضيٌّ حتى 5000$ والصفقةُ 200$): ميزانيةٌ مسمّاةٌ بعد نقطتين (‏us:5000) — أرقامٌ وحدها في المهمّة، وسقفُها 5000 في السكربت
import asyncio as _aio  # noqa: E402
import importlib.util as _iu  # noqa: E402
_sp = _iu.spec_from_file_location("sr", ROOT / "scripts/ops/saqr_restart.py"); _sr = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sr)
def _rej(v, m="us"):
    try:
        _aio.run(_sr.restart(None, m, v))
    except SystemExit as e:
        return "خارج حدّ المالك" in str(e)
    except Exception:                                             # noqa: BLE001
        return False
    return False
check("us:[0-9]*|sa:[0-9]*)" in blk and "*[!0-9]*" in blk and _sr.OWNER_MAX["us"] == 5000 and _rej(5001) and _rej(5) and not _rej(5000)
      and _sr.OWNER_MAX["sa"] == 100000 and _rej(100001, "sa") and not _rej(50000, "sa"),   # ‏D1061: السعوديُّ بالريال حتى 100,000
      "٤ب ‏D1020 ميزانيةٌ مسمّاة (‏us:5000): أرقامٌ وحدها في مهمّة الخادم، والسكربتُ يرفض ما فوق 5000 أو دون 10 قبل أيّ طلب",
      f"5001 مرفوض {_rej(5001)} · 5 مرفوض {_rej(5)} · السقف {_sr.OWNER_MAX} · السعوديّ 50000 مقبول {not _rej(50000, 'sa')}")

# ٤ج ‏D1023 (المالك 2026-12-11: «حتى تثبت القاعدةُ الرابحة»): مهمّةُ ‏saqr_auto — صيغٌ أربعٌ لا غير، وعبر واجهة التطبيق (‏/saqr/settings) بتوكنٍ قصيرٍ يُبطَل
ba = ops[ops.find("            saqr_auto)"):]
ba = ba[:ba.find('saqr_auto.py "$P" ;;') + 21]
sa_src = (ROOT / "scripts/ops/saqr_auto.py").read_text(encoding="utf-8")
check("- saqr_auto" in ops and "us:on|us:off|sa:on|sa:off) ;;" in ba and "us:fwd|us:fwd-off) ;;" in ba and "us:trend|us:trend-off) ;;" in ba and "us:vol|us:vol-off) ;;" in ba and "us:gap|us:gap-off) ;;" in ba and "us:back|us:back-off) ;;" in ba and 'us:trend=[0-9]*) case "${P#*=}" in *[!0-9]*)' in ba and "exit 2" in ba and '/app/scripts/ops/saqr_auto.py "$P"' in ba
      and '"/api/v1/market/saqr/settings"' in sa_src and "minutes=5" in sa_src and "/api/v1/auth/logout" in sa_src and not re.search(r"print\([^)]*tok\b", sa_src),
      "٤ج ‏D1023 مهمّةُ ‏saqr_auto: إيقافُ الشراء الآليّ أو مسارٍ من المسارات أو تشغيلُه بصيغٍ مسمّاةٍ لا غير، عبر واجهة التطبيق بتوكنٍ قصيرٍ يُبطَل ولا يُطبع")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ١–٣ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
    sys.exit(fail)
dbn = "sp_d920sr"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


HARNESS = r'''
import asyncio, io, json, os, sys, contextlib
async def main():
    from app.core.database import init_db
    await init_db()
    import httpx
    from main import app
    from app.services import saqr_trader as SQ
    sys.path.insert(0, os.environ["SP_OPS"])
    import saqr_restart as R
    old = SQ.fresh(100.0, True, "us")
    old["cash"] = 2.0
    old["settings"] = {"auto": True, "per_trade": 150, "mode": "attack", "min_win": 0}
    old["positions"] = [{"id": "p-NIO", "symbol": "NIO", "contract": "NIO260116P00005000", "kind": "option", "type": "put", "qty": 1,
                         "entry_px": 0.98, "cost": 98.65, "stop": 0.6, "peak": 0.98, "opened": SQ._iso(), "auto": True, "name": "NIO"}]
    def _c(i, sym, pl):
        return {"id": f"c{i}", "symbol": sym, "contract": sym, "kind": "stock", "type": "stock", "qty": 1, "entry_px": 100.0, "cost": 100.0,
                "exit_px": 100.0 + pl, "proceeds": 100.0 + pl, "fee_out": 0.0, "pl": pl, "pl_pct": pl, "opened": "2026-12-01T15:00:00+00:00",
                "closed": "2026-12-02T15:00:00+00:00", "reason": "stop", "reason_ar": "بلغ الوقف", "note": "", "auto": True, "name": sym}
    old["closed"] = [_c(1, "AAPL", 12.5), _c(2, "MSFT", -8.0)]
    old["runs"] = [{"started": "2026-11-01T00:00:00+00:00", "ended": "2026-11-20T00:00:00+00:00", "capital": 150, "equity": 140, "trades": 3}]
    SQ.log(old, "info", "سطرٌ قديمٌ يجب أن يبقى في الأرشيف")
    SQ.save(old)
    raw_old = open(SQ._path("us"), "rb").read()
    out = io.StringIO()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        R.API = "http://x"
        res = await R.restart(c, "us")
        tok_used = None
    new = SQ.load("us")
    arch_dir = os.path.join(os.path.dirname(SQ._path("us")), "archive")
    files = sorted(os.listdir(arch_dir)) if os.path.isdir(arch_dir) else []
    same = bool(files) and open(os.path.join(arch_dir, files[-1]), "rb").read() == raw_old
    # التوكنُ أُبطل: نُعيد بناءَ ما أرسلته المهمّة؟ لا نراه — فنقيس الإبطال بسجلّ المُبطَلات بعد المهمّة
    from app.core import auth as A
    revoked = len(getattr(A, "_revoked_jti", {}) or {})
    print("RESULT " + json.dumps({"amount": res["amount"], "capital": new["capital"], "cash": new["cash"], "goal": new["goal"],
        "positions": len(new["positions"]), "closed": len(new["closed"]), "settings": new.get("settings"), "on": new.get("on"),
        "runs": new.get("runs"), "archives": files, "same": same, "revoked": revoked,
        "log0": (new.get("log") or [{}])[0].get("text")}, ensure_ascii=False, default=str))
asyncio.run(main())
'''
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp(prefix="sp_d920_"))
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d920sr", JWT_SECRET="d920sr-test-secret",
           PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           BACKUP_DIR=str(work / "b"), SP_OPS=str(ROOT / "scripts/ops"))
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
finally:
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "١–٣ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
runs = R["runs"] or []
check(R["amount"] == 100 and R["capital"] == 100 and R["cash"] == 100 and R["goal"] == 10000 and R["positions"] == 0 and R["closed"] == 0
      and runs and runs[0].get("capital") == 100 and runs[0].get("trades") == 2 and len(runs) == 2,
      "١ تجربةٌ جديدة بالميزانية نفسِها (100): النقدُ 100 والمراكزُ والمغلقةُ فارغة، والسابقةُ ملخّصةٌ فوق ما قبلها",
      f"رأس المال {R['capital']} · النقد {R['cash']} · التجارب {len(runs)}")
st = R["settings"] or {}
check(st.get("auto") is True and st.get("per_trade") == 150 and st.get("mode") == "attack" and st.get("min_win") == 0 and R["on"] is True,
      "٢ أوامرُ المالك كما هي: آليّ · حدُّ الصفقة 150 · هجوميّ · حدُّ النجاح — وصقرٌ يعمل", json.dumps(st, ensure_ascii=False))
check(R["same"] and runs and runs[0].get("archive") == (R["archives"] or [None])[-1] and "الأرشيف" in (R["log0"] or ""),
      "٣ الدفترُ القديمُ كاملاً في الأرشيف بايتاً ببايت، واسمُه في ملخّص التجربة وفي السجلّ", f"{R['archives']}")
src = (ROOT / "scripts/ops/saqr_restart.py").read_text(encoding="utf-8")
check(R["revoked"] >= 1 and "/api/v1/auth/logout" in src and not re.search(r"print\([^)]*tok\b", src) and "minutes=5" in src,
      "٤ المهمّةُ عبر واجهة التطبيق، والتوكنُ قصيرٌ يُبطَل بعدها ولا يُطبع", f"مُبطَلات {R['revoked']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
