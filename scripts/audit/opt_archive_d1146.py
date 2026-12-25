#!/usr/bin/env python3
"""‏D1146 — أرشيفُ أسعار العقود اليوميّ لا يضيع بخطوةٍ علقت.

العطب (قِيس 2026-12-23): علق سلّمُ ‏XSPBW بعد أن حُفظت عقودُ SPY وQQQ وIWM، والمخرَجُ لا يُكتب إلا في آخر العمل، فلمّا أُعيدت البوّابةُ بعد ساعةٍ ضاع
يومٌ كامل. فيُشغَّل المسجِّلُ نفسُه أمام بوّابةٍ وهميّة: تعلق فيها خطوة، أو يخطئ فيها صندوق، ويجب أن يخرج ما حُفظ قبلها وبعدها.
وفيه عقدا ليلة القوّة نفسُهما (‏XSP لأجل الغد)، وتُقابل بهما أسعارُنا في ‏pair_price_check."""
import csv
import gzip
import io
import math
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix="sp_optarch_")
os.environ["LASTGOOD_PATH"], os.environ["SP_STATE_DIR"] = os.path.join(TMP, "l.json"), TMP
bad = 0


def ok(name: str, good: bool, note: str = "") -> None:
    global bad
    bad += not good
    print(("PASS " if good else "FAIL ") + name + (f" — {note}" if note and not good else ""))


FAKE = '''
import asyncio, os
from types import SimpleNamespace as N
from datetime import datetime, timedelta, timezone
HANG, FAIL = os.environ.get("HANG", ""), os.environ.get("FAIL", "")
NOW = datetime.now(timezone.utc)
class C:
    def __init__(s, symbol="", *a, tradingClass="", **k):
        s.symbol, s.a, s.conId, s.k = symbol or k.get("symbol", ""), a, 1, k
        s.sec = type(s).__name__
        if a and s.sec == "Option":
            s.exp, s.strike, s.right = a[:3]
class Stock(C): pass
class Index(C): pass
class Option(C): pass
class Contract(C): pass
class Ev:
    def __iadd__(s, f): return s
class IB:
    errorEvent = Ev()
    async def connectAsync(s, *a, **k): pass
    def disconnect(s): pass
    async def qualifyContractsAsync(s, c): return [c]
    async def reqHistoricalDataAsync(s, c, *a):
        if c.symbol == FAIL: raise RuntimeError("x")
        px = 737.0 if c.symbol in ("SPY", "XSP") else 600.0
        if c.sec == "Option": return [N(date=NOW, open=1.0, high=1.1, low=.9, close=1.05)]
        return [N(date=NOW, open=px, high=px + 1, low=px - 1, close=px)]
    async def reqSecDefOptParamsAsync(s, sym, *a):
        d = [(NOW + timedelta(days=i)).strftime("%Y%m%d") for i in range(0, 4)]
        return [N(exchange="SMART", tradingClass=sym, expirations=d, strikes=[float(k) for k in range(560, 760)])]
    async def reqContractDetailsAsync(s, c):
        if HANG == "XSPBW": await asyncio.sleep(3600)
        return []
'''


def run(src: str, env: dict, wait: float = 60) -> tuple[list, str]:
    d = tempfile.mkdtemp(dir=TMP)
    open(os.path.join(d, "ib_async.py"), "w").write(textwrap.dedent(FAKE))
    try:
        r = subprocess.run([sys.executable, "-", "now"], input=src.encode(), capture_output=True, timeout=wait, env={**os.environ, "PYTHONPATH": d, **env})
    except subprocess.TimeoutExpired as e:
        return [], "علق " + (e.stderr or b"").decode()[-200:]
    try:
        return list(csv.reader(io.StringIO(gzip.decompress(r.stdout).decode()))), r.stderr.decode()
    except (OSError, EOFError):
        return [], r.stderr.decode()[-400:]


def count(rows: list, sym: str) -> int:
    return sum(r[0] == sym and len(r) > 4 and r[4] == "BID_ASK" for r in rows)


def main() -> None:
    src = open(os.path.join(ROOT, "scripts/ops/ibkr_opt_archive.py"), encoding="utf-8").read()
    fast = src.replace("await asyncio.sleep(0.6)", "await asyncio.sleep(0)").replace("await asyncio.sleep(0.4)", "await asyncio.sleep(0)")
    assert fast != src
    short = fast.replace("SIDE = 240 ", "SIDE = 1 ")
    ok("‏D1146 ١ لكلّ خطوةٍ وقتٌ لا تتجاوزه", short != fast and "STEP = 600 " in fast)
    rows, log = run(fast, {})
    ok("‏D1146 ٢ يومٌ سليم: الصناديقُ الثلاثةُ وعقدا XSP لأجل الغد", all(count(rows, s) > 5 for s in ("SPY", "QQQ", "IWM", "XSP")) and "✔" in log, log[-300:])
    day = datetime.now(ZoneInfo("America/New_York")).strftime("%Y%m%d")
    x = [r for r in rows if r[0] == "XSP" and r[4] == "BID_ASK"]
    ok("‏D1146 ٣ وعقودُ XSP بوتاتٌ لأوّل أجلٍ بعد اليوم وحدها، بدرجة نقطةٍ متّصلة", {r[3] for r in x} == {"P"} and len({r[1] for r in x}) == 1 and x[0][1] > day
       and sorted(float(r[2]) for r in x) == [float(k) for k in range(int(min(float(r[2]) for r in x)), int(max(float(r[2]) for r in x)) + 1)], str(x[:2]))
    rows, log = run(short, {"HANG": "XSPBW"}, 30)
    ok("‏D1146 ٤ وخطوةٌ علقت لا تُضيع ما قبلها — وهو ما ضاع في 2026-12-23", all(count(rows, s) > 5 for s in ("SPY", "QQQ", "IWM", "XSP")) and "XSPBW: تجاوز" in log, log[-300:])
    rows, log = run(fast, {"FAIL": "QQQ"})
    ok("‏D1146 ٥ وصندوقٌ أخطأ لا يُسقط ما بعده", count(rows, "SPY") > 5 and count(rows, "IWM") > 5 and not count(rows, "QQQ") and "✘ QQQ" in log, log[-300:])

    # ‏pair_price_check: سوقٌ سُعّر بمعادلتنا نفسِها يجب أن يُقال عنه «لا فرق»، وسوقٌ أغلى بخمسة سنتاتٍ يُقال بمقداره
    sys.path[:0] = [os.path.join(ROOT, "backend"), os.path.join(ROOT, "scripts/ops")]
    import pair_price_check as P
    f, v = 737.6, 11.87
    s0, n = P.RP.CURVE * v / 100 / math.sqrt(252), lambda z: .5 * (1 + math.erf(z / 2 ** .5))

    def put(k: float) -> float:
        s = s0 * max(1 + P.RP.SLOPE * max(-2.5, min(2.5, math.log(k / f) / s0)), .3)
        d = math.log(f / k) / s + s / 2
        return k * n(s - d) - f * n(-d)
    t = str(int(datetime(2026, 12, 22, 15, 40, tzinfo=P.NY).timestamp()))

    def market(thin: float) -> list[dict]:
        q = []
        for k in range(724, 745):
            p = put(k) * thin
            q += [["SPY", "20261223", str(k), r, "BID_ASK", t, f"{z - .005}", "0", "0", f"{z + .005}"] for r, z in (("P", p), ("C", p + f - k))]
        return [r for r in P.pairs(P.read(q, "2026-12-22")["15:40"]["20261223"], v) if -1.3 <= r["x"] <= -.2]
    a, b = market(1.0), market(.8)
    ok("‏D1146 ٦ سعرُ الزوج من عقود السوق يطابق حسابنا حين يُسعَّر به", len(a) >= 4 and all(abs(r["mid"] - r["ours"]) < .004 and abs(r["pay"] - r["mid"] - .01) < 1e-6 for r in a), str(a[:2]))
    ok("‏D1146 ٧ وسوقٌ يدفع أقلَّ للبائع يظهر أغلى علينا", all(r["mid"] - r["ours"] > .02 for r in b if r["x"] > -.8), str(b[:2]))
    # ‏D1153: عقدا الصباح (أجلُ اليوم نفسِه) — سوقٌ سُعّر بحسابنا لا فرقَ فيه، والأرخصُ يظهر، وأجلُ اليوم لا يدخل مقارنةَ آخر الجلسة
    t11, sm = str(int(datetime(2026, 12, 22, 11, 0, tzinfo=P.NY).timestamp())), v / 100 / math.sqrt(252) * .655

    def dawn(thin: float, at: str) -> dict:
        q = []
        for k in range(724, 745):
            p = P._put(f, k, sm * max(.3, 1 + P.SKEW * max(-2.5, min(2.5, math.log(k / f) / sm)))) * thin
            q += [["SPY", "20261222", str(k), r, "BID_ASK", at, f"{z - .005}", "0", "0", f"{z + .005}"] for r, z in (("P", p), ("C", p + f - k))]
        return P.read(q, "2026-12-22")
    c, e = (P.morning(dawn(x, t11)["11:00"]["20261222"], v, "11:00") for x in (1.0, .8))
    ok("‏D1153 ٩ وعقدا الصباح يُقابلان بحسابنا عند البُعدين، ولا يختلط أجلُ اليوم بأجل الغد", [r["z"] for r in c] == [-.5, -.8] and all(abs(r["mid"] - r["ours"]) < .004 and abs(r["mid"] - r["pay"] - .01) < 1e-6 for r in c)
       and all(r["ours"] - r["mid"] > .02 for r in e) and dawn(1.0, t) == {}, str(c)[:200])
    ops = open(os.path.join(ROOT, ".github/workflows/ops.yml"), encoding="utf-8").read()
    took = next((m.group(1).split("|") for m in re.finditer(r"([a-z|]+)\) bash scripts/ops/ibkr_opt_archive\.sh", ops)), [])
    writes = r"\bopen\(.*,\s*(?:mode=)?[\"'](?:[wax]b?\+?|r\+b?|rb\+)[\"']|save_json|json\.dump\(|write_(?:text|bytes)|os\.(?:remove|replace|rename|unlink)"
    wrote = [f for f in ("pair_price_check.py", "pair_ladder.py") if re.search(writes, open(os.path.join(ROOT, "scripts/ops", f), encoding="utf-8").read())]
    assert re.search(writes, 'json.dump(x, open(os.path.join(d, "a.json"), "w", encoding="utf-8"))') and not re.search(writes, 'json.load(open(os.path.join(d, r["w"]), encoding="utf-8"))')
    ok("‏D1146 ٨ والمهمّةُ تقبل ‏check و‏ladder وتقرأ وحدَها", {"setup", "remove", "now", "list", "pack", "check", "ladder"} == set(took) and not wrote, str((took, wrote)))


main()
print("النتيجة: " + ("نظيف ✔" if not bad else f"{bad} عطب ✘"))
sys.exit(1 if bad else 0)
