"""قراءةٌ وحدها (‏H220 · المالك 2026-12-25: «جرّب الشراء بسعر أفضل على الحساب التجريبي»): هل يُشترى عقدا الليلة دون عرض السوق؟

    zcat YYYY-MM-DD.csv.gz | docker exec -i sp_backend python /app/scripts/ops/pair_ladder.py YYYY-MM-DD

من أرشيف البوّابة دقيقةً بدقيقة (‏BID_ASK: ‏open متوسّطُ الطلب، و‏close متوسّطُ العرض): كم يبعد عرضُ العقدين معاً عن وسطهما، وماذا يكسب أمرٌ يبدأ عند الوسط ويرتفع كلَّ دقيقةٍ إلى العرض **لو لم يبِعه أحدٌ إلا
متى نزل العرضُ إليه** — وهو أسوأ ما يكون. ثمّ أين وقع ما نفّذه الحسابُ التجريبيُّ فعلاً بين الطلب والعرض في دقيقته: أوامرُ الامتحان بحدّها، وما تدرّج سعرُه (‏D1178)."""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime
from statistics import mean
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
BOOKS = {"broker_drill_idx": "الامتحان", "broker_fast": "السريعة", "broker_goal": "الأهداف", "broker_big": "المعتمدة"}


def read(rows, day: str, sym: str) -> dict:
    """{الدقيقة: {الحدّ: (الطلب، العرض)}} لبوتات أوّل أجلٍ بعد اليوم."""
    own, q = day.replace("-", ""), defaultdict(dict)
    rows = [r for r in rows if len(r) > 9 and r[0] == sym and r[3] == "P" and r[4] == "BID_ASK" and r[1] > own]
    exp = min((r[1] for r in rows), default=None)
    for r in rows:
        b, a = float(r[6]), float(r[9])
        if r[1] == exp and 0 < b <= a:
            q[int(r[5]) // 60][float(r[2])] = (b, a)
    return q


def pair(m: dict, k: float, w: int) -> tuple[float, float] | None:
    """(الوسط، العرض) لكلفة عقدَي الصعود: يُباع ‏k ويُشترى ما تحته."""
    if k not in m or k - w not in m:
        return None
    (b1, a1), (b0, a0) = m[k], m[k - w]
    return w - (b1 + a1) / 2 + (b0 + a0) / 2, w - b1 + a0


def climb(q: dict, end: int, w: int, start: int, steps: tuple) -> list[tuple]:
    """لكلّ حدٍّ كلفتُه بين 55 و95٪ من العرض: (فرقُ العرض عن الوسط، ما دفعه السلّمُ فوق عرض أوّل دقيقة، أيُّ درجةٍ نُفّذ عندها)."""
    out = []
    for k in q.get(end - start, {}):
        if (p := pair(q[end - start], k, w)) is None or not .55 * w <= p[0] <= .95 * w:
            continue
        mid, ask = p
        for i, f in enumerate(steps):
            now = pair(q.get(end - start + i + 1, {}), k, w)             # الدقيقةُ التي بعد وضع السعر
            lim = mid + f * (ask - mid)
            if now is None:
                break
            if now[1] <= lim + 1e-9 or i == len(steps) - 1:              # وفي الأخيرة يُشترى بعرضها أيّاً كان
                out.append((ask - mid, now[1] - ask, i))
                break
    return out


def booked(q: dict, day: str) -> None:
    """ما نُفّذ في دفاتر الحساب التجريبيّ: الامتحانُ بحدّه مباشرةً، والخطّتان السريعةُ والمعتمدةُ بسعرٍ متدرّج (‏D1178) — فيُقارَن الاثنان في الليلة نفسِها."""
    for book, name in BOOKS.items():
        try:
            rows = json.load(open(os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr", book + ".json"), encoding="utf-8"))["rows"]
        except (OSError, ValueError, KeyError):
            continue
        for r in rows:
            if r["date"] != day or not r.get("filled_at") or not r.get("px"):
                continue
            t, c = int(datetime.fromisoformat(r["filled_at"]).timestamp()) // 60, r.get("climb")
            how = f"من {c['start']:.2f} إلى {r['cap']:.2f}" if c else f"حدُّه {r['cap']:.2f}"
            for lab, m in (("دقيقته", t), ("قبلها", t - 1)):
                if p := pair(q.get(m, {}), float(r["k"]), int(r.get("w", 1))):
                    mid, ask = p
                    print(f"   {name} {r['k'] * 10:,.0f}: {how} ونُفّذ {r['px']:.2f} · {lab}: الوسطُ {mid:.3f} والعرضُ {ask:.3f} ⇐ {100 * (r['px'] - mid):+.1f}$ عن الوسط و{100 * (r['px'] - ask):+.1f}$ عن العرض")


def main(day: str) -> None:
    rows = list(csv.reader(sys.stdin))
    for sym in ("XSP", "SPY"):
        q = read(rows, day, sym)
        if not q:
            continue
        end = max(m for m in q if datetime.fromtimestamp(m * 60, NY).strftime("%H:%M") <= "15:59" and len(q[m]) > 4) + 1
        print(f"══ {day} · {sym} · الإغلاق {datetime.fromtimestamp(end * 60, NY):%H:%M}")
        for w in (1, 2, 3):
            got = [x for s in range(6, 46) for x in climb(q, end, w, s, (0, .5, 1))]
            if got:
                n = len(got)
                print(f"   عرض {w}: العرضُ فوق الوسط {100 * mean(x[0] for x in got):.1f}$ · سلّمٌ من الوسط في ثلاث دقائق يدفع {100 * mean(x[1] for x in got):+.1f}$ عن العرض الأوّل، ونُفّذ عند الوسط {100 * sum(x[2] == 0 for x in got) / n:.0f}٪ وفي نصف الطريق {100 * sum(x[2] == 1 for x in got) / n:.0f}٪ ({n} محاولة)")
        if sym == "XSP":
            booked(q, day)


if __name__ == "__main__":
    main(sys.argv[1])
