"""إشاراتُ صقر لكلّ يومٍ في التاريخ — خوارزميتُه نفسُها على شموعٍ حتى ذلك اليوم وحده (بلا نظرٍ إلى المستقبل)."""
import sys, os, json, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "backend")); sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("LASTGOOD_PATH", os.path.join(os.path.dirname(__file__), "lg.json"))
from multiprocessing import Pool
from load import bars

OUT = os.path.join(os.path.dirname(__file__), "sig")
WIN, MIN = 400, 260


def run(sym):
    from app.services import saqr_algo as AL
    f = f"{OUT}/{sym}.json"
    if os.path.exists(f):
        return sym, "cached"
    b = bars(sym)
    res = {}
    for i in range(MIN, len(b)):
        a = AL.evaluate(b[max(0, i - WIN + 1):i + 1])
        if a and a["grade"] in ("full", "strong"):
            res[b[i]["date"]] = [a["grade"], a["side"]]
    json.dump(res, open(f, "w"))
    return sym, len(res)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    syms = sorted(os.path.basename(x)[:-5] for x in glob.glob(os.path.join(os.path.dirname(__file__), "data", "*.json")))
    syms = [s for s in syms if s not in ("VIX", "VXN", "RVX")]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p:
        for s, n in p.imap_unordered(run, syms):
            print(s, n, flush=True)
