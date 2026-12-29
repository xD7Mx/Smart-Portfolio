"""قراءةٌ وحدها (‏D1205 · ‏H253): بكم يُشترى «عقدُ الغد» في دقائق الإغلاق — وهل يصدق فيه السعرُ الذي قيست به الخطّة؟

    zcat YYYY-MM-DD.csv.gz | docker exec -i sp_backend python /app/scripts/ops/binary_ladder.py YYYY-MM-DD

من أرشيف البوّابة دقيقةً بدقيقة (‏BID_ASK: ‏open متوسّطُ الطلب، و‏close متوسّطُ العرض) لكولات ‏XSPBW لأوّل أجلٍ بعد اليوم. فالقياسُ على الماضي دفع
سنتاً ونصفاً فوق وسطٍ محسوبٍ من عروض SPY، ولم يُقَس العرضُ الفعليُّ في دقيقة الشراء. فيُطبع هنا: ما بين الطلب والعرض قبل الإغلاق وبعده، والعرضُ أمام
وسط SPY في الدقيقة نفسِها وأمام ثمننا المحسوب، وما يُدفع لو بُدئ من الوسط ورُفع إلى العرض في ثلاث دقائق.
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime
from statistics import mean, median
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
LO, HI = .75, .97                                                # ما تشتريه الخطّةُ من الدرجات: عقدٌ وسطُه بينهما


def read(rows, day: str) -> tuple[str | None, dict, dict, dict]:
    """(أجلُ الغد، {الدقيقة: {الحدّ: (الطلب، العرض)}} لعقده، ومثلُه لعقود SPY بجهتها، وسعرُ XSP عند فتح كلّ شمعة)."""
    own, b, s, x = day.replace("-", ""), defaultdict(dict), defaultdict(dict), {}
    rows = [r for r in rows if len(r) > 9]
    exp = min((r[1] for r in rows if r[0] == "XSPBW" and r[4] == "BID_ASK" and r[1] > own), default=None)
    for r in rows:
        m = int(r[5]) // 60 if r[5].isdigit() else None
        if r[0] == "XSP" and r[4] == "TRADES" and m:
            x[m] = float(r[6])
        elif r[4] == "BID_ASK" and r[1] == exp and m and 0 <= (bid := float(r[6])) <= (ask := float(r[9])) and ask > 0:
            if r[0] == "XSPBW" and r[3] == "C":
                b[m][float(r[2])] = (bid, ask)
            elif r[0] == "SPY":
                s[m][float(r[2]), r[3]] = (bid, ask)
    return exp, b, s, x


def implied(s: dict, k: float, px: float) -> float | None:
    """وسطُ عقدٍ يدفع دولاراً كما تقوله عروضُ SPY في الدقيقة نفسِها: فرقُ وسطَي بوتين حول الحدّ — الطريقةُ التي قيست بها الخطّة (‏binary_night.py)."""
    mid = {kr: (v[0] + v[1]) / 2 for kr, v in s.items()}
    both = [q for q, r in mid if r == "P" and (q, "C") in mid]
    if not both or not px:
        return None
    at = min(both, key=lambda q: abs(mid[q, "C"] - mid[q, "P"]))
    f = (at + mid[at, "C"] - mid[at, "P"]) / px                    # نسبةُ SPY إلى المؤشّر من تساوي الكول والبوت
    puts = sorted((q, v) for (q, r), v in mid.items() if r == "P")

    def put(z: float) -> float | None:
        for (a, va), (c, vc) in zip(puts, puts[1:]):
            if a <= z <= c:
                return va + (vc - va) * (z - a) / (c - a)
        return None
    lo, hi = put((k - 1) * f), put((k + 1) * f)
    return None if lo is None or hi is None else 1 - (hi - lo) / (2 * f)


def said(day: str) -> tuple[float, float] | None:
    """سعرُ المؤشّر وتقلّبُ يومه كما قرأهما الامتحانُ في دقيقة الشراء."""
    try:
        rows = json.load(open(os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr", "broker_drill_idx.json"), encoding="utf-8"))["rows"]
    except (OSError, ValueError, KeyError):
        return None
    return next(((r["spx"] / 10, r["vol"]) for r in rows if r["date"] == day and r.get("spx") and r.get("vol")), None)


def bought(b: dict, day: str) -> None:
    try:
        rows = json.load(open(os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr", "broker_buy.json"), encoding="utf-8"))["rows"]
    except (OSError, ValueError, KeyError):
        return
    for r in rows:
        if r["date"] == day and r.get("filled_at") and r.get("px"):
            t = int(datetime.fromisoformat(r["filled_at"]).timestamp()) // 60
            if q := b.get(t, {}).get(float(r["k"])):
                print(f"   اشترى التجريبيُّ {r['k']:g} بـ{r['px']:.2f} · في دقيقته الطلبُ {q[0]:.2f} والعرضُ {q[1]:.2f}")


def main(day: str | None = None) -> None:
    rows = list(csv.reader(sys.stdin))
    if day is None:                                               # من ‏ibkr_binary_close.py: الجلسةُ جلسةُ آخر شمعةٍ للمؤشّر
        t = max((int(r[5]) for r in rows if len(r) > 9 and r[0] == "XSP" and r[4] == "TRADES"), default=None)
        if t is None:
            print("لم تصل قراءة")
            return
        day = datetime.fromtimestamp(t, NY).strftime("%Y-%m-%d")
    exp, b, s, x = read(rows, day)
    at = lambda m: datetime.fromtimestamp(m * 60, NY).strftime("%H:%M")      # noqa: E731
    days = [m for m in b if datetime.fromtimestamp(m * 60, NY).strftime("%Y-%m-%d") == day]
    if not days:
        print(f"══ {day} · عقدُ الغد: لا عرضَ له في الأرشيف")
        return
    print(f"══ {day} · عقدُ الغد لأجل {exp}")
    near = lambda m: {k: q for k, q in b[m].items() if LO <= (q[0] + q[1]) / 2 <= HI}      # noqa: E731
    for lab, lo, hi in (("14:00–15:49", "14:00", "15:49"), ("15:50–15:54", "15:50", "15:54"), ("15:55–15:59", "15:55", "15:59"), ("16:00–16:14", "16:00", "16:14")):
        w = [q[1] - q[0] for m in days if lo <= at(m) <= hi for q in near(m).values()]
        print(f"   {lab}: " + (f"{len(w)} قراءةً · بين الطلب والعرض {100 * median(w):.1f} سنت (والعُشرُ الأوسعُ {100 * sorted(w)[int(.9 * (len(w) - 1))]:.1f})" if w else "لا عرض"))
    go = next((m for m in sorted(days) if at(m) == "15:55"), None)
    if go is None:
        return
    seen, over, ours = said(day), [], []
    for k, (bid, ask) in sorted(near(go).items()):
        fair = implied(s.get(go, {}), k, x.get(go) or (seen or (0,))[0])
        est = None
        if seen:
            sys.path[:0] = [p for p in ("/app",) if p not in sys.path]
            from app.services.saqr_replay import ask as price
            est = price(seen[0], k, seen[1], "C")
        over += [ask - fair] if fair is not None else []
        ours += [ask - est] if est is not None else []
        print(f"   {k:g} عند 15:55: الطلبُ {bid:.2f} والعرضُ {ask:.2f}" + (f" · وسطُ SPY {fair:.3f} ⇐ العرضُ فوقه {100 * (ask - fair):+.1f} سنت" if fair is not None else "")
              + (f" · ثمنُنا المحسوب {est:.2f} ⇐ {100 * (ask - est):+.1f}" if est is not None else ""))
    if over:
        print(f"   العرضُ فوق وسط SPY بالمتوسّط {100 * mean(over):+.1f} سنت (والخطّةُ قيست بسنتٍ ونصف)")
    if ours:
        print(f"   والعرضُ عن ثمننا المحسوب بالمتوسّط {100 * mean(ours):+.1f} سنت")
    steps = []
    for m in (go - 1, go, go + 1):                                # ثلاثُ بداياتٍ متقاربة: حدٌّ من الوسط، ثمّ نصفُ الطريق، ثمّ العرض
        for k, (bid, ask) in near(m).items() if m in b else ():
            for i, f in enumerate((0, .5, 1)):
                q = b.get(m + i + 1, {}).get(k)
                if not q:
                    break
                if q[1] <= (bid + ask) / 2 + f * (ask - bid) / 2 + 1e-9 or i == 2:
                    steps.append((q[1] - ask, i))
                    break
    if steps:
        print(f"   ولو بُدئ من الوسط ورُفع إلى العرض في ثلاث دقائق: يُدفع {100 * mean(v for v, _ in steps):+.1f} سنت عن عرض أوّل دقيقة ({sum(i < 2 for _, i in steps)} من {len(steps)} نُفّذت قبل العرض)")
    bought(b, day)


if __name__ == "__main__":
    main(*sys.argv[1:2])
