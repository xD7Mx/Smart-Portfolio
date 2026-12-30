"""‏D1235 (المالك 2026-12-30: «احفظها على ذاكرة التخزين 60 جيجا للخادم وليس الميموري حتى لا تضيق المساحة») — أسعارُ تداول العقود كلَّ دقيقتين، ملفّاً على القرص.

يحتاجها محاكي الوسيط (‏scripts/research/saqr_paths/sim.py): السعرُ الذي تُداول به العقدُ فعلاً لا ثمنٌ محسوب. والمصدرُ (‏Yahoo Finance، بلا مفتاح)
يحفظ دقائقَ العقد خمسةَ أسابيع ويحذفها بعد انتهائه بيومين — فيُجلب كلُّ عقدٍ مرّةً واحدةً ليلةَ انتهائه، وفي ملفّه تاريخُه كلُّه.

    python3 tape_get.py DIR [يومُ الانتهاء …]      بلا يوم: كلُّ انتهاءٍ في آخر ثلاثة أيّامٍ لم يُحفظ

- عمليّةٌ مستقلّةٌ عن التطبيق: عقدٌ واحدٌ في الذاكرة يُكتب ثمّ يُترك، فلا تتجاوز بضعَ عشراتٍ من الميجابايت.
- طلبٌ واحدٌ كلَّ ثانيتين والسوقُ مغلق، ويقف كلُّه عند أوّل «كثرت الطلبات» ليبقى نصيبُ التطبيق من المصدر.
- الملفّ: ‏DIR/YYYY-MM-DD.csv.gz، سطرٌ لكلّ عقدٍ وجلسة: الرمز، الجهة، الدرجة، اليوم، ثمّ شموعُه «دقيقةُ اليوم:الافتتاح:الأعلى:الأدنى:الإغلاق:الحجم» —
  يُكتب باسمٍ مؤقّتٍ ثمّ يُسمّى متى اكتمل. وأسعارُ الأسهم معها في ‏stocks-YYYY-MM-DD.csv.gz.
"""
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
PAUSE, KEEP = 2.0, 37                                                  # ثوانٍ بين الطلبين · وأيّامُ التاريخ في الطلب
DAILY = {"SPY": (1., .011), "QQQ": (1., .015)}                         # لها انتهاءٌ كلَّ يوم: (الدرجة، مدى أسبوعها)
WEEKLY = "NVDA TSLA AAPL AMD META MSFT AMZN GOOGL COIN MSTR MU PLTR AVGO QCOM LRCX NFLX INTC ORCL SMCI HOOD TSM".split()
SIDE = "BABA NIO SOFI UBER SHOP CRM ADBE DIS BA JPM XOM SNOW ARM RIVN LULU COST WMT PYPL".split()      # أسهمُها وحدَها: لجهة السوق
WIDE = .032                                                            # مدى الشركة في أسبوع
NEAR, FAR = 9, 21                                                      # من أيّ بُعدٍ بالأيّام تُؤخذ الدرجات: للصندوقين · وللشركات. وما قبله ناقصٌ فلا يُختبر عليه
_LAST = [0.0]


class Busy(Exception):
    """كثرت الطلبات: يقف الجمعُ كلُّه إلى الليلة القادمة."""


def bars(sym: str, days: int = KEEP, opener=urllib.request.urlopen, now: float | None = None) -> list[tuple]:
    """شموعُ الدقيقتين التي فيها تداول: ‏(الوقت، الافتتاح، الأعلى، الأدنى، الإغلاق، الحجم)."""
    time.sleep(max(0.0, PAUSE - (time.monotonic() - _LAST[0])))
    t = int(now or time.time())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=2m&period1={t - days * 86400}&period2={t}"
    try:
        with opener(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r:
            x = (json.load(r)["chart"]["result"] or [None])[0]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Busy from None
        return []
    except (OSError, ValueError, KeyError):
        return []
    finally:
        _LAST[0] = time.monotonic()
    if not x or not x.get("timestamp"):
        return []
    q = x["indicators"]["quote"][0]
    return [(t, *(round(v, 4) for v in p), int(n or 0)) for t, *p, n in zip(x["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]) if None not in p]


def split(rows: list[tuple]) -> dict:
    """الشموعُ على الجلسات بتوقيت نيويورك — وما خارجَ الجلسة لا يُحفظ."""
    out: dict = {}
    for t, *p in rows:
        z = dt.datetime.fromtimestamp(t, NY)
        m = z.hour * 60 + z.minute
        if 570 <= m < 960:
            out.setdefault(z.date().isoformat(), []).append((m, *p))
    return out


def step(px: float) -> float:
    return 1. if px < 60 else 2.5 if px < 200 else 5. if px < 700 else 10.


def strikes(D: dict, end: dt.date, gap: float, wide: float, near: int = NEAR) -> list[float]:
    """الدرجاتُ التي قاربها السعرُ في الأيّام الأخيرة قبل الانتهاء، بمدىً يضيق كلّما قرب."""
    lo, hi = 1e12, 0.
    for d, b in D.items():
        left = (end - dt.date.fromisoformat(d)).days
        if 0 <= left <= near:
            r = wide * max(left * 5 / 7, .6) ** .5
            lo, hi = min(lo, min(x[3] for x in b) * (1 - r)), max(hi, max(x[2] for x in b) * (1 + r))
    k, out = -(-lo // gap) * gap, []
    while k <= hi + 1e-9:
        out.append(k)
        k += gap
    return out


def line(sym: str, side: str, k: str, d: str, b: list) -> str:
    return f"{sym},{side},{k},{d}," + " ".join(":".join(f"{v:g}" if isinstance(v, float) else str(v) for v in x) for x in b) + "\n"


def shut(y: int) -> set:
    """جُمَعُ العطل الأمريكيّة: رأسُ السنة والجمعةُ العظيمة وما وافق جمعةً من غيرهما."""
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    q = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * q) // 451
    easter = dt.date(y, (h + q - 7 * m + 114) // 31, (h + q - 7 * m + 114) % 31 + 1)
    out = {easter - dt.timedelta(2)}
    for mo, da in ((1, 1), (6, 19), (7, 4), (12, 25)):
        d = dt.date(y, mo, da)
        if mo == 1 and d.weekday() == 5:                               # رأسُ السنة يومَ سبتٍ لا يُعوَّض بالجمعة
            continue
        out.add(d - dt.timedelta(1) if d.weekday() == 5 else d)
    return {d for d in out if d.weekday() == 4}


def weekly(d: dt.date) -> bool:
    """انتهاءُ الأسبوع للشركات: الجمعة، أو الخميسُ إن كانت جمعتُه عطلة."""
    f = d + dt.timedelta(1)
    return d.weekday() == 4 or (d.weekday() == 3 and f in shut(f.year))


def fetch(folder: str, end: dt.date, stocks: dict, get=bars) -> tuple[int, int]:
    """يحفظ عقودَ هذا الانتهاء: ‏(كم عقداً تُداول، كم سُئل عنه). والأسهمُ تُقرأ مرّةً وتبقى في ‏stocks."""
    want = [(s, g, w) for s, (g, w) in DAILY.items()] + ([(s, None, WIDE) for s in WEEKLY] if weekly(end) else [])
    path, n, asked = os.path.join(folder, f"{end}.csv.gz"), 0, 0
    with gzip.open(path + ".tmp", "wt", encoding="utf-8", compresslevel=9) as f:
        for s, gap, wide in want:
            if s not in stocks:
                stocks[s] = split(get(s))
            D = stocks[s]
            if not D:
                continue
            for k in strikes(D, end, gap or step(D[max(D)][-1][4]), wide, NEAR if gap else FAR):
                for p in "CP":
                    asked += 1
                    got = split(get(f"{s}{end:%y%m%d}{p}{round(k * 1000):08d}"))
                    n += bool(got)
                    f.writelines(line(s, p, f"{k:g}", d, got[d]) for d in sorted(got))
    if n:
        os.replace(path + ".tmp", path)
    return n, asked


def main(folder: str, days: list[str], get=bars, now: dt.datetime | None = None) -> int:
    os.makedirs(folder, exist_ok=True)
    z = now or dt.datetime.now(NY)
    t = z.date() if z.hour >= 17 else z.date() - dt.timedelta(1)
    ends = [dt.date.fromisoformat(d) for d in days] or [x for i in (2, 1, 0) if (x := t - dt.timedelta(i)).weekday() < 5 and x not in shut(x.year)]
    stocks: dict = {}
    try:
        for e in ends:
            if days or not os.path.exists(os.path.join(folder, f"{e}.csv.gz")):
                n, asked = fetch(folder, e, stocks, get)
                print(f"• انتهاء {e}: حُفظ {n} عقداً من {asked}", flush=True)
        for s in (*DAILY, *WEEKLY, *SIDE):
            if s not in stocks:
                stocks[s] = split(get(s, 5))
        for d in sorted(x for x in stocks.get("SPY") or {} if x <= t.isoformat())[-3:]:
            path = os.path.join(folder, f"stocks-{d}.csv.gz")
            if os.path.exists(path):
                continue
            with gzip.open(path + ".tmp", "wt", encoding="utf-8", compresslevel=9) as f:
                f.writelines(line(s, "S", "", d, D[d]) for s, D in stocks.items() if d in D)
            os.replace(path + ".tmp", path)
    except Busy:
        print("✘ كثرت الطلباتُ عند المصدر — يُكمل الليلةَ القادمة", flush=True)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
