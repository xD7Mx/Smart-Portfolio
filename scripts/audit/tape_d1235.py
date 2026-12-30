#!/usr/bin/env python3
"""حارسُ D1235 — محاكي الوسيط وأرشيفُ أسعاره على القرص (المالك 2026-12-30: «لدي فكرة بانشاء محاكاة واقعية داخلية بحساب يحاكي الوسيط في المختبر»،
و«احفظها على ذاكرة التخزين 60 جيجا للخادم وليس الميموري حتى لا تضيق المساحة»).

  ١ الجمع: شمعةٌ بلا تداولٍ لا تُحفظ، وما خارجَ الجلسة لا يُحفظ، و«كثرت الطلبات» توقف الجمعَ كلَّه بلا ملفٍّ ناقص
  ٢ كلُّ انتهاءٍ يُجلب مرّةً واحدة، وعقودُ الشركات ليلةَ انتهاء الأسبوع وحدَها، والعطلةُ لا يُسأل عنها
  ٣ على القرص لا في الذاكرة: عمليّةٌ مستقلّةٌ لا تستورد التطبيق ولا تدخل حاويتَه، وذاكرتُها مع مئات العقود دون 60 م.ب
  ٤ سكربتُ الخادم: سطرٌ واحدٌ في الجدول والسوقُ مغلق، بقفلٍ ومهلةٍ وسقفِ ذاكرةٍ وسقفٍ للقرص، والمهمّةُ تقبله
  ٥ المحاكي لا يرى ما بعد لحظته، ويشتري بالعرض في الشمعة التالية ويبيع بالطلب، وبعمولة الأمرين
  ٦ ولا يشتري بما لم يُسوَّ من بيعِ يومه، ولا يُنفَّذ أمرٌ في شمعةٍ لا حجمَ فيها يكفيه، والوقفُ لا يُباع بأفضلَ من سعر الشمعة
  ٧ ويقرأ الأرشيفَ كما كُتب
  ٨ والانقلابُ يُباع بعد أن يُرى، والعقدُ يُمسك أكثرَ من جلسةٍ متى طُلب
"""
import datetime as dt
import gzip
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts/ops"), str(ROOT / "scripts/research/saqr_paths")]
import tape_get as T            # noqa: E402

fail = 0


def check(ok, name, extra=""):
    global fail
    fail |= not ok
    print(("PASS" if ok else "FAIL"), name, f"— {extra}" if extra else "")


T.PAUSE = 0.0
at = lambda d, h, m: int(dt.datetime(*d, h, m, tzinfo=T.NY).timestamp())                 # noqa: E731
D29 = (2026, 12, 29)


def said(code, body=None):
    def go(req, timeout=0):
        if code != 200:
            raise urllib.error.HTTPError("u", code, "x", {}, None)
        return io.BytesIO(json.dumps(body).encode())
    return go


# ══ ١ الجمع ══
q = {"open": [1.0, None, 2.0, 3.0], "high": [1.1, None, 2.1, 3.0], "low": [.9, None, 1.9, 3.0], "close": [1.05, None, 2.0, 3.0], "volume": [10, None, None, 5]}
body = {"chart": {"result": [{"timestamp": [at(D29, 9, 30), at(D29, 9, 32), at(D29, 9, 34), at(D29, 16, 12)], "indicators": {"quote": [q]}}]}}
b = T.bars("X", opener=said(200, body))
z = T.split(b)
busy = False
try:
    T.bars("X", opener=said(429))
except T.Busy:
    busy = True
check(len(b) == 3 and z == {"2026-12-29": [(570, 1.0, 1.1, .9, 1.05, 10), (574, 2.0, 2.1, 1.9, 2.0, 0)]} and busy and T.bars("X", opener=said(404)) == [],
      "١ شمعةٌ بلا تداولٍ وما خارجَ الجلسة لا يُحفظان، وعقدٌ لا وجودَ له فارغ، و«كثرت الطلبات» توقف", str(z))

# ══ ٢ كلُّ انتهاءٍ مرّة ══
asked = []


def fake(sym, days=37):
    asked.append(sym)
    p = 100. if re.fullmatch(r"[A-Z]+", sym) else 1.5
    return [(at((2026, 12, d), 9, 30 + 2 * i), p, p + .1, p - .1, p, 50) for d in (28, 29) for i in range(3)]


def cut(after):
    def go(sym, days=37):
        if len(asked) >= after:
            raise T.Busy
        return fake(sym, days)
    return go


now = dt.datetime(2026, 12, 29, 18, 40, tzinfo=T.NY)
with tempfile.TemporaryDirectory() as tmp:
    rc3 = T.main(tmp, [], cut(4), now)
    left = sorted(x for x in os.listdir(tmp) if not x.endswith(".tmp"))
    asked.clear()
    rc = T.main(tmp, [], fake, now)
    first, had = len(asked), sorted(x for x in os.listdir(tmp) if x.endswith(".csv.gz"))
    asked.clear()
    T.main(tmp, [], fake, now)
    again = [x for x in asked if not re.fullmatch(r"[A-Z]+", x)]
    rows = gzip.open(os.path.join(tmp, "2026-12-29.csv.gz"), "rt").read().splitlines()
check(rc3 == 3 and left == [] and rc == 0 and had == ["2026-12-28.csv.gz", "2026-12-29.csv.gz", "stocks-2026-12-28.csv.gz", "stocks-2026-12-29.csv.gz"] and not again and rows[0].startswith("SPY,C,"),
      "٢ كلُّ انتهاءٍ يُجلب مرّةً، والجمعُ المقطوعُ لا يترك ملفّاً يُظنّ كاملاً", f"{first} طلباً ⇐ {had}")
day = lambda *x: dt.date(*x)                                           # noqa: E731
check([T.weekly(d) for d in (day(2026, 12, 31), day(2026, 12, 24), day(2026, 12, 30), day(2027, 1, 7), day(2027, 1, 8), day(2027, 3, 25))] == [True, True, False, False, True, True]
      and day(2026, 4, 3) in T.shut(2026) and day(2027, 1, 1) in T.shut(2027) and day(2021, 12, 31) not in T.shut(2022),
      "٢ب عقودُ الشركات ليلةَ انتهاء الأسبوع — الجمعة، أو الخميسُ قبل جمعةِ عطلة")

fall = {f"2026-12-{d:02d}": [(570, 100. * u, 101. * u, 99. * u, 100. * u, 9)] for d, u in ((1, 2.0), (12, 1.5), (24, 1.1), (31, 1.0))}       # سهمٌ نزل من 200 إلى 100
near, far = T.strikes(fall, day(2026, 12, 31), 5., .032), T.strikes(fall, day(2026, 12, 31), 5., .032, T.FAR)
check(max(near) < 125 and 160 < max(far) < 185 and min(far) == 100, "٢ج درجاتُ كلّ يومٍ من سعره يومَها لا من آخر سعر — ثلاثةُ أسابيع للشركة، فلا يُختار عقدٌ بما وقع بعده", f"{max(near):g} · {max(far):g}")

# ══ ٣ على القرص لا في الذاكرة ══
src = (ROOT / "scripts/ops/tape_get.py").read_text(encoding="utf-8")
sh = (ROOT / "scripts/ops/tape_archive.sh").read_text(encoding="utf-8")
code = f"""
import sys, resource, datetime as dt; sys.dont_write_bytecode = True; sys.path.insert(0, {str(ROOT / 'scripts/ops')!r})
import tape_get as T
T.PAUSE = 0
def fake(sym, days=37):
    p = 100. if sym.isalpha() else 1.5
    t = int(dt.datetime(2026, 12, 31, 9, 30, tzinfo=T.NY).timestamp())
    return [(t - 86400 * d + 120 * i, p, p + .1, p - .1, p + i % 7 / 100, 50) for d in range(26) for i in range(195)]
print(T.fetch(sys.argv[1], dt.date(2026, 12, 31), {{}}, fake), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
"""
with tempfile.TemporaryDirectory() as tmp:
    T_SMALL = code.replace("T.PAUSE = 0", "T.PAUSE = 0; T.WEEKLY = T.WEEKLY[:6]; T.WIDE = .02")
    out = subprocess.run([sys.executable, "-c", T_SMALL, tmp], capture_output=True, text=True, timeout=170)
    m = re.search(r"\((\d+), (\d+)\) (\d+)", out.stdout)
    n, mb = (int(m[1]), int(m[3])) if m else (0, 999)
    disk = sum(f.stat().st_size for f in Path(tmp).iterdir()) / 1e6
check(n >= 60 and mb < 60 and "from app" not in src and "import app" not in src and "docker" not in sh, "٣ الأسعارُ على القرص: عمليّةٌ خارجَ التطبيق، وذاكرتُها لا تكبر بعدد العقود",
      f"{n} عقداً بستّةٍ وعشرين يوماً ⇐ {mb} م.ب ذاكرة و{disk:.1f} م.ب قرص" + (out.stderr[-200:] if not m else ""))

# ══ ٤ السكربت ══
yml = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    fakebin = Path(tmp) / "bin"
    fakebin.mkdir()
    (fakebin / "crontab").write_text(f'#!/bin/bash\nif [ "$1" = -l ]; then cat {tmp}/cron 2>/dev/null; else cat > {tmp}/cron.n; mv {tmp}/cron.n {tmp}/cron; fi\n')
    (fakebin / "df").write_text('#!/bin/bash\necho "h"; echo "d 60000 55000 ${FREE:-30000} 50% /"\n')
    (fakebin / "python3").write_text('#!/bin/bash\necho "ran $(ulimit -v)"\n')
    for f in fakebin.iterdir():
        f.chmod(0o755)
    (Path(tmp) / "cron").write_text("1 2 * * * other\n")
    go = lambda a, **e: subprocess.run(["bash", str(ROOT / "scripts/ops/tape_archive.sh"), a], env={"HOME": tmp, "PATH": f"{fakebin}:/usr/bin:/bin", "SP_REPO": str(ROOT), **e},       # noqa: E731
                                       capture_output=True, text=True, timeout=60)
    go("setup")
    go("setup")
    two = (Path(tmp) / "cron").read_text()
    ran, full, lst = go("run"), go("run", FREE="7000"), go("list")
    go("remove")
    none, wrong = (Path(tmp) / "cron").read_text(), go("xx").returncode
line = [x for x in two.splitlines() if "tape_archive.sh run" in x]
hh = int(line[0].split()[1]) if line else 0
check(len(line) == 1 and "1 2 * * * other" in two and none.strip() == "1 2 * * * other" and wrong == 2 and 22 <= hh <= 23 and "ran 400000" in ran.stdout and full.returncode == 4 and "ran" not in full.stdout
      and "خالي القرص" in lst.stdout and all(x in sh for x in ("flock -n", "timeout", "nice -n")) and re.search(r"tape-setup\|tape-remove\|tape-now\|tape-list\)", yml) and "scripts/ops/tape_archive.sh" in yml,
      "٤ سطرٌ واحدٌ بعد الإغلاق، بسقف ذاكرةٍ، ولا يجمع إن ضاق القرص، ويُزال وحدَه", f"الساعة {hh} UTC · والقرصُ ضيّق ⇐ {full.stdout.strip()[:60]}")

# ══ ٥ · ٦ · ٧ المحاكي على أرشيفٍ مصنوع ══
import numpy as np              # noqa: E402
import sim as S                 # noqa: E402

NAME = "SPY261230C00100000"
with tempfile.TemporaryDirectory() as tmp:
    def put(name, rows):
        with gzip.open(os.path.join(tmp, name), "wt", encoding="utf-8") as f:
            f.writelines(rows)
    stock = [(570 + 2 * i, 100., 100.1, 99.9, 100. + i / 100, 1000) for i in range(195)]
    opt = [(570 + 2 * i, 1.0, 1.0, 1.0, 1.0, 500) for i in range(195)]
    opt[31] = (632, 1.10, 1.12, 1.08, 1.12, 500)                       # الشمعةُ التالية للقرار ارتفعت
    opt[40] = (650, 1.60, 1.62, 1.55, 1.60, 500)
    opt[41] = (652, 1.10, 1.12, 1.00, 1.02, 500)                       # ثمّ فُتحت دون ما حُفظ
    put("stocks-2026-12-28.csv.gz", [T.line("SPY", "S", "", "2026-12-28", stock)])
    put("stocks-2026-12-29.csv.gz", [T.line("SPY", "S", "", "2026-12-29", stock)])
    put("2026-12-30.csv.gz", [T.line("SPY", "C", "100", "2026-12-29", opt), T.line("SPY", "C", "101", "2026-12-29", [(*x[:5], 5) for x in opt])])
    B = S.Book(tmp)
d = dt.date(2026, 12, 29)
g = B.px[NAME][d]
check(g.shape == (195, 5) and g[31, 1] == 1.12 and g[40, 3] == 1.60 and B.days == [dt.date(2026, 12, 28), d] and B.size(d) == 195 and sorted(x[3] for x in B.of["SPY"]) == [100., 101.], "٧ الأرشيفُ يُقرأ كما كُتب")

c = S.Clock(B, d)
c.k = 31
hid = c.last(NAME) == 1.0 and len(c.bars("SPY")) == 31 and len(c.bars(NAME)) == 31 and c.hm == "10:32" and c.close("SPY") == stock[-1][4]
old = S.Clock(B, dt.date(2026, 12, 28))
old.day = dt.date(2026, 12, 20)
check((S.NEAR, S.FAR) == (T.NEAR, T.FAR) and [*S.Clock.alive(old, "SPY", 1, 0, 40)] == [] and len([*c.alive("SPY", 1, 0, 40)]) == 2, "٥ب ولا يُعرض على الفكرة عقدٌ أبعدُ ممّا جُمعت درجاتُه كلُّها")
desk = S.Desk(250., 2.29)
t = desk.play(c, NAME, 1.15, 1, (((.30, .10, 0.), (.50, .25, 0.)), None, None, "15:50"))
want = 1.11                                                            # أوّلُ تداولٍ في الشمعة التالية 1.10 ونصفُ فارقٍ إلى السنت الأعلى
sold = 1.08                                                            # حُفظ 25٪ ⇐ 1.41، وفُتحت الشمعةُ عند 1.10 فبِيع بأوّل طلبٍ بعدها
check(hid and t and t["px"] == want and t["in"] == "10:34" and t["sold"] <= 1.10 and abs(t["sold"] - sold) < .011 and t["why"] == "حُفظ الربح"
      and abs(t["net"] - round((t["sold"] - want) * 100 - 4.58, 2)) < .011,
      "٥ القرارُ لا يرى الشمعةَ التالية ويشتري فيها بالعرض، والبيعُ بالطلب، وبعمولة الأمرين", f"{t and {k: t[k] for k in ('in', 'px', 'out', 'sold', 'why', 'net')}}")

spent = desk.cash
c.k = 60
late = desk.play(c, NAME, 1.6, 1, (None, None, None, "15:50"))         # بقي 134$ نقداً مسوّىً، وثمنُ البيع لم يُسوَّ
thin = S.Desk(250., 2.29)
c.k = 31
none = thin.play(c, "SPY261230C00101000", 1.15, 1, (None, None, None, "15:50"))
poor = S.Desk(100., 2.29)
c.k = 31
over = poor.play(c, NAME, 1.15, 1, (None, None, None, "15:50"))
low = S.Desk(250., 2.29).play(c, NAME, 1.05, 1, (None, None, None, "15:50"))
desk2 = S.Desk(130., 2.29)
c.k = 5
one = desk2.play(c, NAME, 1.05, 1, (None, None, None, "10:00"))
c.k = 60
two = desk2.play(c, NAME, 1.05, 1, (None, None, None, "15:50"))        # نقدُه خرج، وثمنُ بيعه يُسوَّى غداً
desk2.dawn()
check(none is None and thin.missed == 1 and over is None and one and two is None and desk2.cash > 100 and (low is None or low["px"] <= 1.05),
      "٦ لا يُشترى بثمنِ بيعٍ لم يُسوَّ، ولا في شمعةٍ بلا حجمٍ يكفيه، ولا فوق حدّ الأمر", f"نقدٌ بعد الشراء {spent:.2f}")

# ══ ٨ الانقلابُ والإمساكُ أكثرَ من جلسة ══
with tempfile.TemporaryDirectory() as tmp:
    bar = lambda x: [(570 + 2 * i, x, x, x, x, 500) for i in range(195)]                      # noqa: E731
    slide = bar(1.0)
    slide[80:] = [(570 + 2 * i, .80, .80, .80, .80, 500) for i in range(80, 195)]             # هبط في الشمعة 80، والانقلابُ يُرى بعد إغلاقها
    for x, o in (("2026-12-28", slide), ("2026-12-29", bar(1.5))):
        with gzip.open(os.path.join(tmp, f"stocks-{x}.csv.gz"), "wt", encoding="utf-8") as f:
            f.write(T.line("SPY", "S", "", x, stock))
    with gzip.open(os.path.join(tmp, "2026-12-30.csv.gz"), "wt", encoding="utf-8") as f:
        f.writelines([T.line("SPY", "C", "100", "2026-12-28", slide), T.line("SPY", "C", "100", "2026-12-29", bar(1.5))])
    B2 = S.Book(tmp)
c2, d1, d2, seen = S.Clock(B2, dt.date(2026, 12, 28)), S.Desk(250.), S.Desk(250.), []
c2.k = 31
turn = d1.play(c2, NAME, 1.1, 1, (None, None, None, "15:50"), lambda k: seen.append(k) or k > 80)
held = d2.play(c2, NAME, 1.1, 1, (None, .40, None, "15:50"), None, 2)
cash = d2.cash
d2.dawn(dt.date(2026, 12, 29))
same = d2.cash == cash
d2.dawn(dt.date(2026, 12, 30))
check(turn["why"] == "انقلب" and turn["out"] == "12:14" and turn["sold"] == .79 and held["why"] == "الهدف" and held["left"] == dt.date(2026, 12, 29) and held["sold"] == 1.41 and same and d2.cash > cash + 130,
      "٨ الانقلابُ يُباع بعد أن يُرى لا قبله، والعقدُ يُمسك إلى الجلسة التالية ولا يُسوَّى ثمنُه قبل ليلتها", f"{turn['out']} بـ{turn['sold']} · {held['left']} بـ{held['sold']}")
sys.exit(int(fail))
