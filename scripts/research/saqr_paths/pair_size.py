"""‏D1139 — حجمُ ليلة القوّة بعقدَي XSP: محفظةُ التجارب بدوالّ الخادم نفسِها (‏saqr_replay) من 18 بدايةً منذ آب 2024، بحصصٍ وعروضٍ مختلفة، وبالعقد اليوميّ للمقارنة.

    python pair_size.py 200
    python pair_size.py 866.7
    python pair_size.py 866.7 down         # ‏D1143 · ‏H133: الحصصُ نفسُها وحدٌّ أقربُ إلى السعر — ومعه رقمٌ آخرُ لعلاوةٍ أقلَّ من المحسوب (‏0.92)

أسعارُ العقود محسوبةٌ من VIX1D، فالمقارنةُ بين الحجوم لا نتيجةٌ موعودة. نتيجةُ 2026-12-23: ‏20٪ من المحفظة و30٪ ليلةَ أقوى الأيّام وحتى ثلاث نقاط — 200$ صارت 4.3 أمثالَها في الوسط
و866$ ثلاثةَ أمثالها (أدناها 1.7)، و‏30٪ و45٪ أنفدت 200$ في بدايةٍ منها، فرُدّت (وكان الحدُّ يومئذٍ ‎−0.8/−0.7)."""
import copy
import datetime as dt
import json
import os
import statistics as S
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="sp_pair_size_")
os.environ["LASTGOOD_PATH"] = os.path.join(TMP, "l.json")
os.environ["SP_STATE_DIR"] = TMP
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "backend"))
from app.services import saqr_range as RG, saqr_replay as RP, saqr_spread as SS, saqr_trader as T  # noqa: E402

SIZES = {"العقد اليوميّ": (False, None, (1,)), "20/30٪ حتى 3": (True, (.2, .3), (3, 2, 1)), "15/25٪ حتى 3": (True, (.15, .25), (3, 2, 1)), "20/30٪ نقطة": (True, (.2, .3), (1,)), "30/45٪ حتى 3": (True, (.3, .45), (3, 2, 1))}


def closes(s: str) -> dict:
    r = json.load(open(os.path.join(HERE, "data", "daily", s.strip("^") + ".json")))["chart"]["result"][0]
    return {dt.datetime.fromtimestamp(t, dt.timezone(dt.timedelta(hours=-5))).date().isoformat(): round(float(c), 4) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}


def go(data: dict, cap: float, start: str, size: tuple, near: tuple = (.5, .4)) -> tuple:
    RG.PAIR, SS.WIDTHS, (SS.DOWN, SS.HOT_DOWN) = size[0], size[2], near
    SS.SHARE, SS.HOT_SHARE = size[1] or (.2, .3)
    st = T.fresh(cap, True, "lab")
    st["settings"] = dict(T.LAB_START)
    RP.walk(st, copy.deepcopy(data), start)
    e, pk, m = [x[1] for x in st["equity"]], 0.0, 0.0
    for x in e:
        pk = max(pk, x)
        m = min(m, x / pk - 1)
    r = [x["pl"] > 0 for x in st["closed"] if x.get("rng")]
    return e[-1] / cap, sum(r), len(r), m, min(e)


def main() -> None:
    cap = float(sys.argv[1]) if len(sys.argv) > 1 else 200.0
    data = {s: closes(s) for s in RP.SYMS}
    end = min(max(x) for x in data.values())
    data = {s: {d: v for d, v in x.items() if "2023-06-01" <= d <= end} for s, x in data.items()}
    starts = [d for d in sorted(data["^GSPC"]) if d in data["^VIX1D"] and d >= "2024-08-01"][::21][:18]
    print(f"{cap:g}$ حتى {end} من {len(starts)} بداية")
    if "down" in sys.argv:
        real, thin = RP.ask, float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
        RP.ask = lambda px, k, vol, right, w=0: round(w - (w - real(px, k, vol, right, w)) * thin, 2) if w else real(px, k, vol, right)
    for nm, size in ({f"−{a}/−{b}": (True, (.2, .3), (3, 2, 1), (a, b)) for a, b in ((.8, .7), (.5, .4), (.4, .3))} if "down" in sys.argv else SIZES).items():
        o = [go(data, cap, s, size[:3], *size[3:]) for s in starts]
        g = [x[0] for x in o]
        print(f"{nm}: صارت ×{S.median(g):.2f} في الوسط (أدناها {min(g):.2f} وأعلاها {max(g):.2f}) · نجح {100 * sum(x[1] for x in o) / sum(x[2] for x in o):.0f}% · أعمقُ نزولٍ {100 * S.median(x[3] for x in o):.0f}% وأسوؤه {100 * min(x[3] for x in o):.0f}% · نفدت {sum(x[4] < 100 for x in o)}", flush=True)


if __name__ == "__main__":
    main()
