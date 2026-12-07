#!/usr/bin/env python3
"""حارسُ D957 (‏F-60) — حكمُ «مقاصد» «مختلطة» لا يُفشل تحديثَ درجات الشركات كلِّها.

قِيس قبلها: ‎maqasid.rating‎ يعيد ‎MIXED‎، و‎scores.refresh_company_scores‎ يكتبه في ‎sharia_status‎ — ونوعُ العمود في القاعدة
(‏shariastatus) بلا ‎MIXED‎، والحفظُ دفعةٌ واحدةٌ لكلّ الشركات ⇒ شركةٌ مختلطةٌ واحدةٌ تُسقط تحديثَ الدرجات كلِّه
(على الخادم 2026-12-05: لا مختلطةَ اليوم — الخطرُ كامن).

  ١ القيمُ: ما يعيده «مقاصد» يُكتب إن كان من قيم النوع وحدها، و«مختلطة» وغيرُ المعروف لا يُكتبان
  ٢ التحديثُ يكتب عبر الحارس لا الحكمَ الخامَ
  ٣ على Postgres حقيقيّ بنوع العمود نفسِه: كتابةُ ‎MIXED‎ تُسقط الدفعة (السببُ الجذريّ قائمٌ في القاعدة)، وبالحارس تنجح الدفعةُ
    ويبقى حكمُ المختلطة السابقُ كما هو

    python3 scripts/audit/sharia_enum_d957.py
"""
import asyncio
import inspect
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("JWT_SECRET", "d957-local-only-0123456789abcdef")
os.environ.setdefault("APP_PASSWORD", "pw-d957")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.models.portfolio import ShariaStatus  # noqa: E402
from app.services import scores as S  # noqa: E402

V = [x.value for x in ShariaStatus]
f = S.sharia_value
got = {k: f({"status": k}) for k in ("COMPLIANT", "NON_COMPLIANT", "MIXED", "شيء")} | {"None": f(None), "empty": f({})}
check(got == {"COMPLIANT": "COMPLIANT", "NON_COMPLIANT": "NON_COMPLIANT", "MIXED": None, "شيء": None, "None": None, "empty": None}
      and "MIXED" not in V,
      "١ حكمُ «مقاصد» يُكتب إن كان من قيم النوع وحدها — «مختلطة» وغيرُ المعروف لا", str(got))
src = inspect.getsource(S.refresh_company_scores)
check("sharia_value(r)" in src and 'c.sharia_status = r["status"]' not in src,
      "٢ تحديثُ الدرجات يكتب الحكمَ عبر الحارس لا خاماً")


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
                        st = f(r) if guarded else r["status"]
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
