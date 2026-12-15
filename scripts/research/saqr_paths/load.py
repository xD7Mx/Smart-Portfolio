import json, datetime, os
D = os.path.join(os.path.dirname(__file__), "data")

def bars(sym):
    d = json.load(open(f"{D}/{sym}.json"))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]; adj = (d["indicators"].get("adjclose") or [{}])[0].get("adjclose")
    out = []
    for i, t in enumerate(d["timestamp"]):
        o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
        if None in (o, h, l, c) or c <= 0:
            continue
        f = (adj[i] / c) if adj and adj[i] else 1.0
        out.append({"date": datetime.datetime.fromtimestamp(t, datetime.UTC).date().isoformat(), "open": o * f, "high": h * f, "low": l * f, "close": c * f, "volume": v or 0})
    return out
