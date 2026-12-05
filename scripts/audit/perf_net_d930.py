#!/usr/bin/env python3
"""حارسُ D930 (الخادم) — أداءُ المحفظة الشهريّ على صافي الربح بالتعريف الموحّد، لا «السوقية − تكلفة المراكز».

المالك 2026-12-05: «في بطاقة أداء المحفظة آخرُ ثلاثة أشهرٍ أحمر مع أنّ الإجماليّ — وهو صافي الربح — لا يزال موجباً».
كانت ‏/portfolio/history ترسل السوقيةَ والتكلفةَ والنقدَ وحدها، والبطاقةُ تكتب «السوقية − التكلفة»: لا نقدَ ولا ربحَ محقَّقاً
ولا توزيعات — فيحمرّ شهرٌ صافي ربحه موجب. صافي الربح (‏CLAUDE.md) = (السوقيةُ + النقد) − صافي المساهمات.

قاعدةٌ مُحاكاة (لا خادمَ ولا قاعدةَ حقيقيّة — لا يمسّ بيانات المالك):
  ١ كلُّ لقطةٍ تحمل صافيَ الضخّ حتى يومها (بتقويم الرياض) وصافيَ ربحها: (السوقيةُ + النقد) − الضخّ
  ٢ شهرٌ سوقيتُه دون تكلفته وصافي ربحه موجب يُعاد موجباً (وهو ما احمرّ عند المالك)
  ٣ إيداعُ الواحدة والنصف فجراً بالرياض (‏22:30 عالميّاً من اليوم السابق) يُحسب في يومه بالرياض لا في لقطة اليوم السابق
  ٤ وضعُ التوحيد: كلُّ لقطةٍ تُقاس بضخّ محفظتها هي لا بضخّ المحافظ كلِّها
  ٥ بلا سجلّ ضخٍّ لا مرجع: ‏None لا صفرٌ يُقرأ «لا ربح»

    python3 scripts/audit/perf_net_d930.py
"""
import asyncio
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
# مخزنُ الحالة في مجلّدٍ مؤقّت قبل أيّ استيرادٍ من ‏app (‏audit_sandbox — لا فحصَ يكتب في بيانات المالك)
import tempfile as _tf
_SANDBOX = _tf.mkdtemp(prefix="sp-d930-")
os.environ["LASTGOOD_PATH"] = os.path.join(_SANDBOX, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SANDBOX
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("JWT_SECRET", "d930-test-secret")
os.environ.setdefault("APP_PASSWORD", "pw-d930")
os.environ.setdefault("SCHEDULER_ENABLED", "false")
os.environ.setdefault("TELEGRAM_ENABLED", "false")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


try:
    from app.api.v1.endpoints import portfolio as EP
    from app.models.portfolio import PortfolioSnapshot
    from app.models.transaction import CashLedger, CashLedgerKind
except Exception as e:                                           # noqa: BLE001
    check(False, "استيرادُ نقطة التاريخ", f"{type(e).__name__}: {str(e)[:160]}")
    sys.exit(1)

UTC = timezone.utc
DEP, WD = CashLedgerKind.DEPOSIT, CashLedgerKind.WITHDRAW


def snap(pid, d, mv, inv, cash):
    return NS(portfolio_id=pid, snapshot_date=d, market_value=mv, invested_amount=inv, cash_balance=cash,
              unrealized_profit=mv - inv, governance_score=None, evaluation_score=None)


def flow(pid, kind, amount, at):
    return NS(portfolio_id=pid, kind=kind, amount=amount, created_at=at)


class Res:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return list(self._rows)


class FakeDB:
    """يجيب عن ‏select(PortfolioSnapshot) و‏select(CashLedger) وحدهما — والترتيبُ تنازليٌّ كالاستعلام الحقيقيّ."""
    def __init__(self, snaps, ledger):
        self.snaps, self.ledger = snaps, ledger

    async def execute(self, stmt):
        ent = stmt.column_descriptions[0].get("entity")
        if ent is PortfolioSnapshot:
            return Res(sorted(self.snaps, key=lambda s: s.snapshot_date, reverse=True))
        if ent is CashLedger:
            return Res(self.ledger)
        return Res([])


def run(snaps, ledger):
    out = asyncio.run(EP.get_portfolio_history(days=365, db=FakeDB(snaps, ledger)))
    data = out.get("data") if isinstance(out, dict) else None
    return {r["date"]: r for r in (data or [])}


# المحفظة ١: إيداعُ ‎100,000‎ أوّلَ سبتمبر، و‎10,000‎ فجرَ ‎2026-10-15‎ بالرياض (‏22:30 عالميّاً من ‎10-14‎)، وسحبُ ‎2,000‎ في نوفمبر
L1 = [flow(1, DEP, 100000, datetime(2026, 9, 1, 9, 0, tzinfo=UTC)),
      flow(1, DEP, 10000, datetime(2026, 10, 14, 22, 30, tzinfo=UTC)),
      flow(1, WD, 2000, datetime(2026, 11, 10, 9, 0, tzinfo=UTC))]
S1 = [snap(1, date(2026, 9, 30), 90000, 95000, 12000),        # السوقيةُ دون التكلفة بـ5,000 — وصافي الربح +2,000
      snap(1, date(2026, 10, 14), 96000, 100000, 3000),       # لقطةُ ‎10-14‎ لا تعرف إيداعَ فجر الغد: 99,000 − 100,000 = −1,000
      snap(1, date(2026, 10, 31), 99000, 104000, 12500),      # +1,500
      snap(1, date(2026, 11, 30), 97500, 104000, 11000)]      # 108,500 − 108,000 = +500
R = run(S1, L1)
want = {"2026-09-30": (100000, 2000), "2026-10-14": (100000, -1000), "2026-10-31": (110000, 1500), "2026-11-30": (108000, 500)}
got = {d: (R.get(d, {}).get("contributed"), R.get(d, {}).get("net_profit")) for d in want}
check(all(k in R.get("2026-09-30", {}) for k in ("contributed", "net_profit")) and
      all(got[d][0] == w[0] and got[d][1] == w[1] for d, w in want.items()),
      "١ كلُّ لقطةٍ تحمل صافيَ الضخّ حتى يومها وصافيَ ربحها (السوقيةُ + النقد − الضخّ)", str(got))

sep = R.get("2026-09-30", {})
check(sep.get("market_value", 0) < sep.get("invested_amount", 0) and (sep.get("net_profit") or 0) > 0,
      "٢ شهرٌ سوقيتُه دون تكلفته وصافي ربحه موجب يُعاد موجباً",
      f"السوقية − التكلفة = {sep.get('market_value', 0) - sep.get('invested_amount', 0):+,.0f} · صافي الربح {sep.get('net_profit')}")

check(R.get("2026-10-14", {}).get("contributed") == 100000,
      "٣ إيداعُ فجر ‎10-15‎ بالرياض لا يدخل لقطةَ ‎10-14‎ (وبالتقويم العالميّ يدخلها فيُختلق −10,000)",
      f"الضخّ حتى ‎2026-10-14‎ = {R.get('2026-10-14', {}).get('contributed')}")

# ٤ وضعُ التوحيد: المحفظة ٢ أُودع فيها ‎50,000‎ ولها لقطتها في اليوم نفسه
L2 = L1 + [flow(2, DEP, 50000, datetime(2026, 9, 2, 9, 0, tzinfo=UTC))]
S2 = S1 + [snap(2, date(2026, 9, 30), 30000, 30000, 21000)]   # 51,000 − 50,000 = +1,000
out = asyncio.run(EP.get_portfolio_history(days=365, db=FakeDB(S2, L2)))
rows = [r for r in (out.get("data") or []) if r["date"] == "2026-09-30"] if isinstance(out, dict) else []
nps = sorted(r.get("net_profit") for r in rows if r.get("net_profit") is not None)
check(nps == [1000, 2000], "٤ وضعُ التوحيد: كلُّ لقطةٍ تُقاس بضخّ محفظتها هي", f"صافي ربح لقطتي ‎2026-09-30‎: {nps}")

# ٥ بلا سجلّ ضخّ
R0 = run(S1, [])
r0 = R0.get("2026-09-30", {})
check("net_profit" in r0 and r0.get("net_profit") is None and r0.get("contributed") is None,
      "٥ بلا سجلّ ضخٍّ: ‏None لا صفر", str({k: r0.get(k, "غائب") for k in ("contributed", "net_profit")}))

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
