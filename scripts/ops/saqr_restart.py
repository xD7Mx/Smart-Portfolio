#!/usr/bin/env python3
"""‏D920 — تجربةُ صقرٍ جديدة بميزانية التجربة الحاليّة نفسِها، بأمر المالك (2026-12-04: «بالنسبة لصقر الأمريكي ابدأ بالميزانية من جديد»).

    docker exec sp_backend python /app/scripts/ops/saqr_restart.py us        (مهمّةُ ‏ops: ‏saqr_restart)

يمرّ بواجهة التطبيق نفسِها (‏POST /market/saqr/capital) — كزرّ «تجربةٌ جديدة» تماماً — فيكتب الدفترَ خادمُ التطبيق وحده تحت قفله:
دورةُ صقرٍ تعمل كلَّ خمس دقائق والسوقُ مفتوح، وعمليّةٌ ثانيةٌ تكتب الملفَّ نفسَه قد تُسبَق فتُمحى كتابتُها. والتوكنُ للمالك قصيرُ العمر
(خمسُ دقائق) يُبطَل بعد الطلب، ولا يُطبع. والدفترُ القديمُ كاملاً في الأرشيف، وأوامرُ المالك كما هي (‏saqr_trader.set_capital).
"""
import asyncio
import os
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)

API = os.environ.get("SP_API", "http://localhost:8000")
OWNER_MAX = {"us": 5000.0, "own": 5000.0, "lab": 5000.0, "sa": 100000.0}   # ‏D1061 (المالك 2026-12-16: «ابدأ محفظةً جديدةً لصقر السعوديّ وبمبلغ 50000») · ‏D1020 (المالك 2026-12-11): رأسُ مالٍ افتراضيٌّ للقياس حتى 5000$ والصفقةُ الواحدة 200$ — «بإمكاني الدخولُ بعقدٍ قيمته 200 دولار… أسمحُ لك»
UA = "sp-ops/saqr-restart (D920, owner request)"   # ترويسةُ HTTP لاتينيّةٌ وحدها — يظهر في «الجلسات» فيُعرف


def _brief(s: dict) -> str:
    st = s.get("settings") or {}
    if s.get("acct") == "live":                                   # ‏D1107: سجلُّ المهمّة عامّ — ولا يُطبع من الحساب الأساسيّ رقم
        return f"محفظةُ الحساب الأساسيّ — أرقامُها في التطبيق وحده · مراكز {len(s.get('positions') or [])} · يعمل {s.get('on')}"
    return (f"رأسُ المال {s.get('capital')} · الآن {s.get('equity')} · النقد {s.get('cash')} {s.get('ccy') or ''} · مراكز {len(s.get('positions') or [])}"
            f" · مغلقة {len(s.get('closed') or [])} · آليّ {st.get('auto')} · حدُّ الصفقة {st.get('per_trade')} · يعمل {s.get('on')}")


async def account_cash(client, headers: dict) -> float:
    """‏D1113 · ‏D1107: نقدُ الحساب الأساسيّ كما تقوله IBKR — فلا يُكتب المبلغُ في مدخل مهمّةٍ يراه كلُّ أحد، ولا يختلف الدفترُ عن الحساب بسنت."""
    r = await client.get("/api/v1/market/saqr/broker", headers=headers)
    r.raise_for_status()
    d = r.json()["data"]
    snap = d.get("snapshot") or {}
    cash = (snap.get("summary") or {}).get("TotalCashValue")
    if not d.get("connected") or snap.get("paper") is not False or snap.get("ccy") != "USD" or cash is None:
        raise SystemExit("✘ لم يصل نقدُ الحساب الأساسيّ بالدولار من IBKR — لم يتغيّر شيء")
    if not 10 <= float(cash) <= OWNER_MAX["us"]:
        raise SystemExit("✘ نقدُ الحساب خارج حدّ البداية (من 10 إلى 5000 دولار) — لم يصل الإيداعُ بعد، أو يُراجَع المبلغ. لم يتغيّر شيء")
    return round(float(cash), 2)


async def restart(client, market: str, amount: float | str | None = None, replay: str | None = None) -> dict:
    """يقرأ الحالَ ثمّ يبدأ تجربةً جديدة برأس مال التجربة الحاليّة — أو بميزانيةٍ سمّاها المالك (‏D1020: ‎10…5000$‎) — ويعيد (قبل، بعد).
    ‏client: ‏httpx.AsyncClient إلى واجهة التطبيق."""
    cap = OWNER_MAX.get(market, 5000.0)
    if amount is not None and amount != "cash" and not (10 <= amount <= cap):
        raise SystemExit(f"✘ الميزانيةُ المسمّاة خارج حدّ المالك (10…{cap:.0f}): {amount} — لم يتغيّر شيء")
    from app.core.auth import create_access_token
    tok = create_access_token(minutes=5)
    H = {"Authorization": f"Bearer {tok}", "User-Agent": UA}
    try:
        r0 = await client.get("/api/v1/market/saqr", params={"market": market}, headers=H)
        new_lab = market == "lab" and r0.status_code == 404       # ‏D1114: أوّلُ بدءٍ لمحفظة التجارب — لا «قبل» لها
        if new_lab and amount is None:
            raise SystemExit("✘ أوّلُ بدءٍ لمحفظة التجارب يلزمه مبلغ: lab:200 — لم يتغيّر شيء")
        if not new_lab:
            r0.raise_for_status()
        before = {} if new_lab else r0.json()["data"]
        if amount == "cash":
            # أسهمُ الارتداد لا تُترك في حسابٍ بلا دفتر — إلا محفظةَ التجريبيّ والمربوطُ الأساسيّ: لا يُباع من أحدهما ما اشتُري في الآخر، فتنتقل كاملةً (‏D1107)
            if any(p.get("legs") for p in before.get("positions") or []) and not (before.get("stopped") and before.get("acct") == "paper"):
                raise SystemExit("✘ لصقر أسهمٌ لم تُبع بعد — لم يتغيّر شيء")
            amount = await account_cash(client, H)
        amount = float(amount if amount is not None else (before.get("capital") or 0))
        if not (10 <= amount <= 1_000_000):
            raise SystemExit(f"✘ رأسُ مال التجربة الحاليّة غيرُ صالح ({amount}) — لم يتغيّر شيء")
        r1 = await client.post("/api/v1/market/saqr/capital", json={"amount": amount, "confirm": True, "market": market, "force": True, **({"replay": replay} if replay else {})}, headers=H)   # ‏D1055: بأمر المالك ولو كانت مراكزُ قائمة — تُحفظ في الأرشيف
        if r1.status_code != 200:
            raise SystemExit(f"✘ رُفض الطلب ({r1.status_code}): {(r1.json() or {}).get('detail')} — لم يتغيّر شيء")
        after = r1.json()["data"]
        return {"before": before, "after": after, "amount": amount}
    finally:
        try:
            await client.post("/api/v1/auth/logout", headers=H)          # التوكنُ يُبطَل فوراً — لا يبقى صالحاً بعد المهمّة
        except Exception:                                             # noqa: BLE001
            pass


async def main(market: str, amount: float | str | None = None, replay: str | None = None) -> int:
    import httpx
    async with httpx.AsyncClient(base_url=API, timeout=60) as c:
        res = await restart(c, market, amount, replay)
    b, a = res["before"], res["after"]
    print(f"قبل: {_brief(b) if b else 'لا محفظةَ تجارب'}")
    print(f"بعد: {_brief(a)}")
    runs, live = a.get("runs") or [], a.get("acct") == "live"
    if runs and not live and b.get("acct") != "live":             # ولا ما كانت عليه محفظةُ الحساب الأساسيّ
        print(f"التجربةُ السابقة محفوظة: {runs[0]}")
    if market == "us" and a.get("has_own") and not b.get("has_own"):   # ‏D1133
        print("ومحفظةُ صقر كاملةً بسجلّها مستقلّةٌ عن حساب الوسيط")
    if a.get("replay"):
        print(f"على تاريخ السوق من {a['replay']['from']} إلى {a['replay']['to']}: صفقات {a.get('n_closed')} · نسبة الفوز {a.get('win_rate')}% · القيمة {a.get('equity')}")
    ok = (float(a.get("capital") or 0) == res["amount"] and (not (a.get("positions") or []) or bool(replay)) and bool(a.get("replay")) == bool(replay)
          and (not b or (live and b.get("acct") != "live") or (a.get("settings") or {}) == (b.get("settings") or {})))   # ‏D1133: وللأساسيّ أوامرُه وحدَه، لا أوامرُ ما قبله
    print(("✔ بدأت محفظةُ الحساب الأساسيّ بمبلغها" if live else f"✔ بدأت تجربةٌ جديدة بميزانية {'النقد الموجود في الحساب' if amount == 'cash' else format(res['amount'], '.0f')}" if amount is not None else "✔ بدأت تجربةٌ جديدة بالميزانية نفسِها")
          + "، وأوامرُ المالك كما هي، والدفترُ السابق في الأرشيف" if ok else "✘ الحالُ بعدها لا يطابق المتوقَّع — يُراجَع")
    return 0 if ok else 1


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lower()
    arg, _, past = arg.rpartition(":") if arg.startswith("lab:") and arg.count(":") == 2 else (arg, "", "")   # ‏D1120: ‏lab:200:2026-01-02 على تاريخ السوق منذ هذا اليوم
    m, _, amt = arg.partition(":")                 # ‏D1020: «us» بالميزانية نفسِها، أو «us:1000» بميزانيةٍ جديدة · ‏D1113: ‏us:cash بنقد الحساب الأساسيّ · ‏D1107: وlab محفظةُ التجارب
    if m not in ("us", "sa", "lab", "own") or (amt and not amt.isdigit() and arg != "us:cash"):
        print("السوق: us أو sa أو lab أو own (محفظة صقر متى انفصلت عن الحساب) — وميزانيةٌ اختياريةٌ بعد نقطتين: us:1000 أو lab:200 أو us:cash")
        sys.exit(2)
    sys.exit(asyncio.run(main(m, "cash" if amt == "cash" else float(amt) if amt else None, past or None)))
