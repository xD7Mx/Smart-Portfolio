#!/usr/bin/env python3
"""حارسُ D957 (‏F-60) — حكمُ «مقاصد» «مختلطة» لا يُفشل تحديثَ درجات الشركات كلِّها.

قِيس قبلها: ‎maqasid.rating‎ يعيد ‎MIXED‎، و‎scores.refresh_company_scores‎ يكتبه في ‎sharia_status‎ — ونوعُ العمود في القاعدة
(‏shariastatus) بلا ‎MIXED‎، والحفظُ دفعةٌ واحدةٌ لكلّ الشركات ⇒ شركةٌ مختلطةٌ واحدةٌ تُسقط تحديثَ الدرجات كلِّه
(على الخادم 2026-12-05: لا مختلطةَ اليوم — الخطرُ كامن).

  ١ القيمُ: حارسُ النموذج (‏Company.sharia_status) يكتب ما كان من قيم النوع وحده، و«مختلطة» وغيرُ المعروف يُبقيان الحكمَ السابق
  ٢ والإصلاحُ في النموذج لا في ‏scores.py (ملفُّ محرّكٍ مجمَّد — ‏D635 · ‏D669): لا يُمسّ
  ٣ على Postgres حقيقيّ بنوع العمود نفسِه: كتابةُ ‎MIXED‎ تُسقط الدفعة (السببُ الجذريّ قائمٌ في القاعدة)، وبالحارس تنجح الدفعةُ
    ويبقى حكمُ المختلطة السابقُ كما هو

    python3 scripts/audit/sharia_enum_d957.py
"""
import asyncio
import inspect
import os
import sys
from pathlib import Path

import tempfile
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d957_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
os.environ.setdefault("JWT_SECRET", "d957-local-only-0123456789abcdef")
os.environ.setdefault("APP_PASSWORD", "pw-d957")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.models.portfolio import ShariaStatus, Company  # noqa: E402

V = [x.value for x in ShariaStatus]


def f(r):
    """ما يُحفظ فعلاً حين يكتب التحديثُ حكمَ «مقاصد» فوق حكمٍ سابق ‎COMPLIANT‎ — عبر حارس النموذج نفسِه."""
    c = Company(symbol="X")
    c.sharia_status = "COMPLIANT"
    st = (r or {}).get("status")
    if st:
        c.sharia_status = st
    v = c.sharia_status
    return v.value if isinstance(v, ShariaStatus) else v


got = {k: f({"status": k}) for k in ("COMPLIANT", "NON_COMPLIANT", "MIXED", "شيء")} | {"None": f(None)}
check(got == {"COMPLIANT": "COMPLIANT", "NON_COMPLIANT": "NON_COMPLIANT", "MIXED": "COMPLIANT", "شيء": "COMPLIANT", "None": "COMPLIANT"}
      and "MIXED" not in V,
      "١ حارسُ النموذج يكتب ما كان من قيم النوع وحده — «مختلطة» وغيرُ المعروف يُبقيان الحكمَ السابق", str(got))
import subprocess as _sp  # noqa: E402
_diff = _sp.run(["git", "-C", str(ROOT), "diff", "--quiet", "ce9afee", "--", "backend/app/services/scores.py"]).returncode
check(_diff == 0 and "sharia_value" not in (ROOT / "backend/app/services/scores.py").read_text(encoding="utf-8"),
      "٢ والإصلاحُ في النموذج — ملفُّ المحرّك المجمَّد ‏scores.py لم يُمسّ")


async def _pg():
    host, port = os.environ.get("SP_PG_HOST", "/var/tmp/sppg"), os.environ.get("SP_PG_PORT", "55432")
    try:
        import asyncpg
    except Exception as e:                                        # noqa: BLE001
        return {"skip": f"asyncpg {type(e).__name__}"}
    try:
        admin = await asyncpg.connect(host=host, port=int(port), user="sp", database="postgres", timeout=5)
    except Exception as e:                                        # noqa: BLE001
        return {"skip": f"لا Postgres محلّيّ ({type(e).__name__})"}
    db = f"d957_{os.getpid()}"
    await admin.execute(f"create database {db}")
    out = {}
    try:
        c = await asyncpg.connect(host=host, port=int(port), user="sp", database=db, timeout=5)
        await c.execute("create type shariastatus as enum (" + ",".join(f"'{v}'" for v in V) + ")")
        await c.execute("create table companies (symbol text primary key, sharia_status shariastatus, finance_score int)")
        await c.execute("insert into companies values ('1120','COMPLIANT',null),('2222','COMPLIANT',null),('4190','UNKNOWN',null)")
        rated = {"1120": {"status": "COMPLIANT"}, "2222": {"status": "MIXED"}, "4190": {"status": "NON_COMPLIANT"}}

        async def batch(guarded: bool):
            try:
                async with c.transaction():
                    for sym, r in rated.items():
                        st = (f(r) if f(r) != "COMPLIANT" or r["status"] == "COMPLIANT" else None) if guarded else r["status"]
                        await c.execute("update companies set finance_score = 70 where symbol = $1", sym)
                        if st:
                            await c.execute("update companies set sharia_status = $1 where symbol = $2", st, sym)
                return "ok"
            except Exception as e:                                # noqa: BLE001
                return type(e).__name__

        out["raw"] = await batch(False)
        out["raw_scores"] = await c.fetchval("select count(*) from companies where finance_score = 70")
        out["guarded"] = await batch(True)
        rows = {r["symbol"]: (r["sharia_status"], r["finance_score"]) for r in await c.fetch("select * from companies")}
        out["rows"] = rows
        await c.close()
    finally:
        await admin.execute(f"drop database if exists {db} with (force)")
        await admin.close()
    return out


R = asyncio.run(_pg())
if "skip" in R:
    print(f"… ٣ تعذّر Postgres الحقيقيّ هنا — {R['skip']} (يُكتفى بـ١ و٢)")
else:
    check(R["raw"] != "ok" and R["raw_scores"] == 0 and R["guarded"] == "ok"
          and R["rows"] == {"1120": ("COMPLIANT", 70), "2222": ("COMPLIANT", 70), "4190": ("NON_COMPLIANT", 70)},
          "٣ على Postgres بنوع العمود نفسِه: ‎MIXED‎ الخامُ يُسقط الدفعةَ كلَّها، وبالحارس تُحفظ الدرجاتُ كلُّها ويبقى حكمُ المختلطة السابق",
          str(R))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
