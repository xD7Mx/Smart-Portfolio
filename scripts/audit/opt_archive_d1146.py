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
P_NY = ZoneInfo("America/New_York")
bad = 0


def ok(name: str, good: bool, note: str = "") -> None:
    global bad
    bad += not good
    print(("PASS " if good else "FAIL ") + name + (f" — {note}" if note and not good else ""))


FAKE = '''
import asyncio, os
from types import SimpleNamespace as N
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
HANG, FAIL = os.environ.get("HANG", ""), os.environ.get("FAIL", "")
NOW = datetime.now(timezone.utc) - timedelta(days=int(os.environ.get("PAST", "0")))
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
        o = []
        for i in (0, 1) if os.environ.get("BIN") else ():
            e = (NOW.astimezone(ZoneInfo("America/New_York")) + timedelta(days=i)).strftime("%Y%m%d")
            for k in range(728, 746):
                for r in "CP":
                    x = Contract("XSPBW")
                    x.lastTradeDateOrContractMonth, x.strike, x.right = e, float(k), r
                    if e.startswith(c.k["lastTradeDateOrContractMonth"]): o.append(N(contract=x))
        return o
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
    short = fast.replace("SIDE = 240 ", "SIDE = 1 ").replace("BINS = 600 ", "BINS = 1 ")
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

    # ‏D1210: عطلةُ 25 ديسمبر حُفظت باسمها شموعُ يومٍ قبلها، ومرّةُ 15:52 بلا دقيقة التنفيذ
    rows, log = run(fast, {"PAST": "1"})
    ok("‏D1210 ١٠ يومٌ شموعُه من جلسةٍ سابقةٍ لا يُحفظ", not rows and "لا جلسةَ اليوم" in log, log[-300:])
    rows, log = run(fast, {"BIN": "1"})
    b = [x for x in rows if x[0] == "XSPBW"]
    ok("‏D1210 ١٥ وعقودُ الغد التي نشتريها تُحفظ أوّلاً، فما قُطع وقتُه لا يُضيعها", len(b) == 2 * 2 * 18 and all(x[1] > day and x[3] == "C" for x in b[:18]) and [float(x[2]) for x in b[:3]] == [733.0, 732.0, 734.0]
       and all(x[1] == day for x in b[36:]) and "BINS = 600 " in src, str([x[1:4] for x in b[:4]]))
    ns: dict = {}
    exec(src[src.index("def due("):src.index("async def traded(")], ns)
    at = lambda h, m, d=28: ns["due"](datetime(2026, 12, d, h, m))              # noqa: E731
    ok("‏D1210 ١١ ومرّتان: قبل الإغلاق وبعده، لا بينهما ولا في عطلة الأسبوع", [at(15, 52), at(16, 22), at(16, 5), at(14, 52), at(17, 22), at(15, 52, 26)] == [True, True, False, False, False, False])
    sh = os.path.join(ROOT, "scripts/ops/ibkr_opt_archive.sh")
    home, box = tempfile.mkdtemp(dir=TMP), tempfile.mkdtemp(dir=TMP)
    os.makedirs(os.path.join(home, "Smart-Portfolio/scripts/ops")); open(os.path.join(home, "Smart-Portfolio/scripts/ops/ibkr_opt_archive.py"), "w").close()
    for name, body in (("docker", 'cat "$FEED" 2>/dev/null; [ "$2" = -i ] && [ "$3" = sp_backend ] && { cat > /dev/null; echo "قُرئ $6"; }; true'), ("crontab", '[ "$1" = - ] && cat > "$HOME/tab" || cat "$HOME/tab" 2>/dev/null; true')):
        open(os.path.join(box, name), "w").write("#!/bin/bash\n" + body + "\n"); os.chmod(os.path.join(box, name), 0o755)

    def shell(mode: str, feed: str = "") -> str:
        return subprocess.run(["bash", sh, mode], capture_output=True, text=True, timeout=30, env={**os.environ, "HOME": home, "PATH": box + ":" + os.environ["PATH"], "FEED": feed}).stdout

    def pack(n: int, when: datetime) -> str:
        f = os.path.join(box, f"{n}.gz")
        open(f, "wb").write(gzip.compress(("sym,exp,strike,right,what,t,o,h,l,c\n" + f"SPY,20261229,738,P,BID_ASK,{int(when.timestamp())},1,1,1,1\n" * n).encode()))
        return f
    ny = datetime.now(ZoneInfo("America/New_York"))
    kept = os.path.join(home, "ibkr_opt", ny.strftime("%Y-%m-%d") + ".csv.gz")
    size = lambda: gzip.open(kept).read().count(b"SPY")                          # noqa: E731
    seen = []
    for n in (50, 80, 9):
        shell("now", pack(n, ny)); seen.append(size())
    ok("‏D1210 ١٢ والمرّةُ الثانيةُ تُكمل الملفَّ ولا تُنقصه", seen == [50, 80, 80], str(seen))
    os.replace(pack(7, datetime(2026, 12, 24, 12, 0, tzinfo=P_NY)), os.path.join(home, "ibkr_opt", "2026-12-25.csv.gz"))
    said = shell("ladder") + shell("check")
    ok("‏D1210 ١٣ وملفُّ عطلةٍ شموعُه من يومٍ قبلها لا يُقاس، ويومُه يُقاس", "2026-12-25" not in said and said.count(ny.strftime("%Y-%m-%d")) == 3, said[-300:])      # السلّمان والمقابلة
    tab = shell("setup") and shell("setup") and open(os.path.join(home, "tab")).read()
    ok("‏D1210 ١٤ والجدولُ سطران لا يتكرّران", re.findall(r"^(\d+ [\d,]+) \* \* 1-5 ", tab, re.M) == ["52 19,20", "22 20,21"], tab)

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
    # عقدُ الغد في دقائق الإغلاق (‏binary_ladder): سوقٌ عرضُه سنتٌ فوق وسط SPY يُقال بمقداره، والأغلى بأربعةٍ كذلك، ومؤشّرُ XSP غيرُ سعر SPY
    import contextlib
    import io

    import binary_ladder as N
    m0, x0 = int(datetime(2026, 12, 22, 15, 50, tzinfo=P.NY).timestamp()), 742.4

    def eve(up: float) -> str:
        q = [["XSP", "", "", "", "TRADES", str(m0 + 300 * i), str(x0), "0", "0", str(x0)] for i in range(2)]
        for i in range(12):
            for k in range(724, 745):
                p = put(k)
                q += [["SPY", "20261223", str(k), r, "BID_ASK", str(m0 + 60 * i), f"{z - .005}", "0", "0", f"{z + .005}"] for r, z in (("P", p), ("C", p + f - k))]
            for k in range(729, 747):
                h = f / x0
                z = 1 - (put((k + 1) * h) - put((k - 1) * h)) / (2 * h)
                q += [["XSPBW", "20261223", str(k), "C", "BID_ASK", str(m0 + 60 * i), f"{z - .01}", "0", "0", f"{z + up}"], ["XSPBW", "20261222", str(k), "C", "BID_ASK", str(m0 + 60 * i), "0.01", "0", "0", "0.99"]]
        old, out = sys.stdin, io.StringIO()
        sys.stdin = io.StringIO("\n".join(",".join(r) for r in q))
        try:
            with contextlib.redirect_stdout(out):
                N.main("2026-12-22")
        finally:
            sys.stdin = old
        return out.getvalue()
    said = {up: re.search(r"العرضُ فوق وسط SPY بالمتوسّط ([+-][0-9.]+) سنت", eve(up)) for up in (.01, .04)}
    ok("‏H253 ١٠ وعقدُ الغد يُقابل عرضُه بوسط SPY في دقيقته، ولا يختلط بعقد اليوم", all(said.values()) and abs(float(said[.01].group(1)) - 1) < .35 and abs(float(said[.04].group(1)) - 4) < .35,
       str({k: v and v.group(1) for k, v in said.items()}))
    ops = open(os.path.join(ROOT, ".github/workflows/ops.yml"), encoding="utf-8").read()
    took = next((m.group(1).split("|") for m in re.finditer(r"([a-z|]+)\) bash scripts/ops/ibkr_opt_archive\.sh", ops)), [])
    writes = r"\bopen\(.*,\s*(?:mode=)?[\"'](?:[wax]b?\+?|r\+b?|rb\+)[\"']|save_json|json\.dump\(|write_(?:text|bytes)|os\.(?:remove|replace|rename|unlink)"
    wrote = [f for f in ("pair_price_check.py", "pair_ladder.py", "binary_ladder.py") if re.search(writes, open(os.path.join(ROOT, "scripts/ops", f), encoding="utf-8").read())]
    assert re.search(writes, 'json.dump(x, open(os.path.join(d, "a.json"), "w", encoding="utf-8"))') and not re.search(writes, 'json.load(open(os.path.join(d, r["w"]), encoding="utf-8"))')
    ok("‏D1146 ٨ والمهمّةُ تقبل ‏check و‏ladder وتقرأ وحدَها", {"setup", "remove", "now", "list", "pack", "check", "ladder"} == set(took) and not wrote, str((took, wrote)))


main()
print("النتيجة: " + ("نظيف ✔" if not bad else f"{bad} عطب ✘"))
sys.exit(1 if bad else 0)
