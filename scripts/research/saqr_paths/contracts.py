"""‏D1128 — أرشيفُ العقود الحقيقيّة: كولٌ وبوتٌ للشركات والصناديق، سعرُ الطلب وسعرُ العرض كلَّ يوم منذ 2019.

المالك 2026-12-23: «اجعل لدينا اسعار عقود يومية حقيقية للشركات والصناديق المهم انها الاوبشن الكول والبوت بمسبار كبير نحمله لدينا في
الارشيف ايضا ليكون لدينا قوة ضاربة ارشيف نتائج قوية ثم ارشيف عقود كول وبوت حقيقية حتى لاناخذ وقت كبير في البحث لاحقا».

المصدر: ‏post-no-preference/options على DoltHub (‏CC BY-SA 4.0 — يُنسب إليه وبالرخصة نفسِها). لكلّ شركةٍ ويوم نحو ثلاثة آجال (أسبوعان
وأربعةٌ وثمانية) ونحو عشرين سعرَ تنفيذٍ للجهتين. الأسعارُ كما هي في المصدر بالسنت، بلا تعديلٍ ولا تقدير.

    import contracts; q = contracts.load(["AMD", "SPY"], "2024-01-01")      ⇐ مصفوفات: s (رقمُ الرمز في q["syms"]) · d · e · k · c · b · a
    python contracts.py            ملخَّصُ الأرشيف وفحصُ سلامته
    python contracts.py update     يضيف الأيّامَ الجديدة من المصدر
    python contracts.py fetch DIR  (على الخادم كلَّ يوم) يحفظ كلَّ يومٍ جديدٍ في ملفٍّ وحدَه ‏YYYY-MM-DD.csv.gz
    python contracts.py merge DIR  يضمّ ملفّاتِ الأيّام تلك إلى الأرشيف

كلُّ شهرٍ في ملفّ: رأسٌ بالرموز والأعداد وبصمةِ المحتوى، ثمّ الأعمدةُ مضغوطةً (نحو بايتين لكلّ سعرين).
"""
import concurrent.futures as cf
import csv
import datetime as dt
import gzip
import json
import lzma
import os
import sys
import time
import urllib.parse
import urllib.request
import zlib

try:
    import numpy as np
except ImportError:                                                  # على الخادم: الجلبُ والحفظُ بمكتبة بايثون وحدها
    np = None

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "contracts")
MAGIC = b"SPOC1\n"
EPOCH = dt.date(1970, 1, 1)
API = "https://www.dolthub.com/api/v1alpha1/post-no-preference/options/master?q="


def num(x):                                                          # ‏"2024-01-05" ⇐ رقمُ اليوم
    return (dt.date.fromisoformat(x) - EPOCH).days if isinstance(x, str) else int(x)


def iso(n):
    return (EPOCH + dt.timedelta(days=int(n))).isoformat()


def _planes(a):                                                      # أعدادٌ صغيرةٌ موقَّعة ⇐ طبقاتُ بايتات
    z = ((a << 1) ^ (a >> 63)).astype(np.uint64)
    w = max(1, (int(z.max(initial=0)).bit_length() + 7) // 8)
    return w, lzma.compress(b"".join(((z >> np.uint64(8 * i)) & np.uint64(255)).astype(np.uint8).tobytes() for i in range(w)), preset=6)


def _unplanes(w, raw):
    b = np.frombuffer(lzma.decompress(raw), np.uint8).reshape(w, -1).astype(np.uint64)
    z = np.zeros(b.shape[1], np.uint64)
    for i in range(w):
        z |= b[i] << np.uint64(8 * i)
    return (z >> np.uint64(1)).astype(np.int64) ^ -(z & np.uint64(1)).astype(np.int64)


def _crc(cols):
    c = 0
    for x in cols:
        c = zlib.crc32(np.ascontiguousarray(x, np.int64).tobytes(), c)
    return c


def _back(x, starts):                                                # مجموعٌ تراكميٌّ يبدأ من جديدٍ عند كلّ بداية
    q = np.cumsum(x)
    i = np.where(starts)[0]
    return q - np.repeat(np.where(i > 0, q[np.maximum(i - 1, 0)], 0), np.diff(np.r_[i, len(x)]))


def encode(syms, s, d, e, k, c, b, a):
    """صفوفُ شهرٍ واحد: ‏s رقمُ الرمز · d وe بالأيّام · k وb وa بالسنت · c واحدٌ للكول — بلا تكرار."""
    s, d, e, k, c, b, a = (np.asarray(x, np.int64) for x in (s, d, e, k, c, b, a))
    o = np.lexsort((k, e, d, s))
    s, d, e, k, c, b, a = (x[o] for x in (s, d, e, k, c, b, a))
    new = np.r_[True, (np.diff(s) != 0) | (np.diff(d) != 0) | (np.diff(e) != 0) | (np.diff(k) != 0)] if len(s) else np.zeros(0, bool)
    r, n = np.cumsum(new) - 1, int(new.sum())
    S, D, X, K = s[new], d[new], (e - d)[new], k[new]
    m, has = np.zeros((4, n), np.int64), np.zeros((2, n), bool)
    for q, side in enumerate((1, 0)):
        z = c == side
        if len(np.unique(r[z])) != z.sum():
            raise ValueError("عقدٌ مكرَّرٌ في اليوم نفسِه")
        m[2 * q, r[z]], m[2 * q + 1, r[z]], has[q, r[z]] = b[z], a[z], True
    g = np.r_[True, (np.diff(S) != 0) | (np.diff(D) != 0) | (np.diff(X) != 0)]
    gi, G = np.cumsum(g) - 1, int(g.sum())
    cm, pm, both = m[0] + m[1], m[2] + m[3], has.all(0)
    j = np.lexsort((np.where(both, np.abs(cm - pm), 1 << 40), gi))
    j = j[np.r_[True, np.diff(gi[j]) != 0]]
    F = np.where(both[j], 2 * K[j] + cm[j] - pm[j], 2 * K[j])        # ضِعفُ السعر الأساسيّ من تعادل الكول والبوت
    call = 2 * K >= F[gi]                                            # الجهةُ الخارجةُ من السعر أوّلاً، ثمّ الأخرى بفرقها عن التعادل
    ob, oa, ib, ia = (np.where(call, m[x], m[y]) for x, y in ((0, 2), (1, 3), (2, 0), (3, 1)))
    ho, hi = np.where(call, has[0], has[1]), np.where(call, has[1], has[0])
    ob, oa, ib, ia = ob * ho, oa * ho, ib * hi, ia * hi
    st = g | np.r_[True, call[1:] != call[:-1]]
    db = np.where(st, ob, ob - np.r_[0, ob[:-1]])
    pred = np.where(ho, (ob + oa + np.abs(2 * K - F[gi])) // 2, 0)
    dk = np.where(g, K, np.r_[0, np.diff(K)])
    gs = S[g]
    dg = np.where(np.r_[True, np.diff(gs) != 0], D[g] - D.min(), np.r_[0, np.diff(D[g])])
    cols = [np.bincount(gs, minlength=len(syms)), dg, X[g], np.diff(np.r_[np.where(g)[0], n]), F, dk // 50, dk % 50, ho + 2 * hi, db, oa - ob, np.where(hi, (ib + ia) // 2 - pred, 0), ia - ib]
    z = [_planes(np.asarray(x, np.int64)) for x in cols]
    h = {"v": 1, "syms": list(syms), "base": int(D.min()), "last": int(D.max()), "days": len(np.unique(D)), "rows": int(len(s)), "calls": int((c == 1).sum()), "crc": _crc(_canon(s, d, e, k, c, b, a)), "cols": [[w, len(x)] for w, x in z]}
    h = json.dumps(h, ensure_ascii=False).encode()
    return MAGIC + len(h).to_bytes(4, "big") + h + b"".join(x for _, x in z)


def _canon(s, d, e, k, c, b, a):
    o = np.lexsort((c, k, e, d, s))
    return [x[o] for x in (s, d, e, k, c, b, a)]


def head(raw):
    if raw[:6] != MAGIC:
        raise ValueError("ليس ملفّاً من أرشيف العقود")
    n = int.from_bytes(raw[6:10], "big")
    return json.loads(raw[10:10 + n]), 10 + n


def decode(raw, check=True):
    h, p = head(raw)
    v = []
    for w, n in h["cols"]:
        v.append(_unplanes(w, raw[p:p + n]))
        p += n
    gc, dg, X, gn, F, k1, k2, hs, db, os_, ri, is_ = v
    gs = np.repeat(np.arange(len(gc)), gc)
    D = h["base"] + _back(dg, np.r_[True, np.diff(gs) != 0])
    gi = np.repeat(np.arange(len(gn)), gn)
    g = np.r_[True, np.diff(gi) != 0]
    K = _back(k1 * 50 + k2, g)
    call = 2 * K >= F[gi]
    ob = _back(db, g | np.r_[True, call[1:] != call[:-1]])
    oa = ob + os_
    ho, hi = (hs & 1) > 0, (hs & 2) > 0
    pred = np.where(ho, (ob + oa + np.abs(2 * K - F[gi])) // 2, 0)
    ib = (2 * (ri + pred) + (is_ & 1) - is_) // 2
    ia = ib + is_
    s, d, e = gs[gi], D[gi], (D + X)[gi]
    out = [np.concatenate([x[ho], x[hi]]) for x in (s, d, e, K)] + [np.concatenate([call[ho], ~call[hi]]).astype(np.int64), np.concatenate([ob[ho], ib[hi]]), np.concatenate([oa[ho], ia[hi]])]
    out = _canon(*out)
    if check and (_crc(out) != h["crc"] or len(out[0]) != h["rows"]):
        raise ValueError("بصمةُ المحتوى لا تطابق")
    return h, out


def files():
    return sorted(f for f in os.listdir(DIR) if f.endswith(".spoc")) if os.path.isdir(DIR) else []


def _one(a):
    f, want, lo, hi = a
    with open(os.path.join(DIR, f), "rb") as g:
        h, (s, d, e, k, c, b, x) = decode(g.read())
    z = (d >= lo) & (d <= hi)
    if want is not None:
        z &= np.isin(s, [i for i, y in enumerate(h["syms"]) if y in want])
    return h["syms"], [y[z].astype(np.int32) for y in (s, d, e, k, c, b, x)]


def load(syms=None, since="2019-01-01", until="2099-12-31", workers=None):
    """كلُّ ما يطابق الطلبَ في الذاكرة خلال ثوانٍ: الأسعارُ بالدولار، والأيّامُ أرقامٌ (‏iso تعيدها تاريخاً)."""
    lo, hi = num(since), num(until)
    fs = [f for f in files() if f[:7] >= iso(lo)[:7] and f[:7] <= iso(hi)[:7]]
    job = [(f, set(syms) if syms is not None else None, lo, hi) for f in fs]
    n = workers or min(4, os.cpu_count() or 1)
    if n == 1:                                                       # داخلَ عمليّةٍ فرعيّة: بلا عمليّاتٍ تحتها
        got = [_one(x) for x in job]
    else:
        with cf.ProcessPoolExecutor(n) as ex:
            got = list(ex.map(_one, job))
    names = sorted({x for y, _ in got for x in y} if syms is None else set(syms))
    at = {x: i for i, x in enumerate(names)}
    q = [np.concatenate([(np.array([at.get(x, -1) for x in y], np.int32)[v[0]] if len(y) else v[0]) if i == 0 else v[i] for y, v in got]) for i in range(7)] if got else [np.zeros(0, np.int32)] * 7
    return {"syms": names, "s": q[0], "d": q[1], "e": q[2], "k": q[3] / 100, "c": q[4] == 1, "b": q[5] / 100, "a": q[6] / 100}


def write_month(month, syms, rows, keep=True):
    """يكتب شهراً؛ وما كان فيه من أيّامٍ أخرى يبقى (‏rows: صفوفٌ من s·d·e·k·c·b·a بالسنت، وs رمزٌ نصّيّ)."""
    os.makedirs(DIR, exist_ok=True)
    p = os.path.join(DIR, month + ".spoc")
    s, rest = np.asarray(rows[0]).astype(str), [np.asarray(x, np.int64) for x in rows[1:]]
    if keep and os.path.exists(p):
        with open(p, "rb") as g:
            h, old = decode(g.read())
        z = ~np.isin(old[1], np.unique(rest[0]))
        s = np.r_[np.array(h["syms"])[old[0][z]], s]
        rest = [np.r_[x[z], y] for x, y in zip(old[1:], rest)]
    names = sorted(set(s))
    raw = encode(names, np.searchsorted(names, s), *rest)
    _, back = decode(raw)                                            # لا يُكتب إلا ما عاد كما كان
    if _crc(back) != _crc(_canon(np.searchsorted(names, s), *rest)):
        raise ValueError("لم يعد المحتوى كما كان")
    with open(p + ".tmp", "wb") as g:
        g.write(raw)
    os.replace(p + ".tmp", p)
    return len(raw)


def ask(sql):
    for i in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(API + urllib.parse.quote(sql), headers={"User-Agent": "option-archive"}), timeout=120)
            j = json.loads(r.read())
            if j.get("query_execution_status") in ("Success", "RowLimit"):
                return j["rows"], j["query_execution_status"] == "RowLimit"
            err = j.get("query_execution_message", "")
        except Exception as ex:                                      # noqa: BLE001
            err = f"{type(ex).__name__} {ex}"
        time.sleep(10 * (i + 1))
    raise RuntimeError(err[:200])


def day_rows(day, syms, step=7, pause=1.5):
    """عقودُ يومٍ واحدٍ من المصدر؛ الدفعةُ التي تبلغ حدَّ الألف تُقسم."""
    todo, out = [syms[i:i + step] for i in range(0, len(syms), step)], []
    while todo:
        g = todo.pop(0)
        names = ",".join("'" + x.replace("'", "") + "'" for x in g)
        r, full = ask(f"SELECT act_symbol,expiration,strike,call_put,bid,ask FROM option_chain WHERE date='{day}' AND act_symbol IN ({names}) LIMIT 1000")
        time.sleep(pause)
        if (full or len(r) >= 1000) and len(g) > 1:
            todo = [g[:len(g) // 2], g[len(g) // 2:]] + todo
            continue
        out += r
    c = lambda x: int(round(float(x) * 100))
    return [(x["act_symbol"], num(day), num(x["expiration"][:10]), c(x["strike"]), int(x["call_put"] == "Call"), c(x["bid"] or 0), c(x["ask"] or 0)) for x in out if float(x["ask"] or 0) > 0]


def add(rows):
    by = {}
    for r in rows:
        by.setdefault(iso(r[1])[:7], {})[r[:5]] = r
    for m, v in sorted(by.items()):
        n = write_month(m, None, list(zip(*v.values())))
        print(f"• {m}: {len(v)} سعراً ⇐ {n / 1024:.0f} ك.ب")


def today():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def have_day(day):
    return bool(ask(f"SELECT date FROM option_chain WHERE date='{day}' AND act_symbol='SPY' LIMIT 1")[0])


def new_days(last):
    """الأيّامُ التي نشرها المصدرُ بعد هذا اليوم — يُسأل عن كلٍّ وحدَه، فالسؤالُ عنها جميعاً يمسح الجدولَ كلَّه."""
    return [x for x in (iso(n) for n in range(last + 1, num(today()) + 1)) if dt.date.fromisoformat(x).weekday() < 5 and have_day(x)]


def fetch(out):
    """ما بعد آخر يومٍ في الأرشيف وفي المجلّد: يومٌ في ملفّ، ولا يُكتب الملفُّ إلا كاملاً."""
    os.makedirs(out, exist_ok=True)
    names, last = set(), 0
    for f in files()[-3:]:
        with open(os.path.join(DIR, f), "rb") as g:
            h, _ = head(g.read())
        names, last = names | set(h["syms"]), max(last, h["last"])
    done = sorted(f[:10] for f in os.listdir(out) if f.endswith(".csv.gz"))
    last = max([last] + [num(x) for x in done])
    days = new_days(last)
    print(f"• آخرُ يومٍ محفوظ {iso(last)} · الشركاتُ والصناديق {len(names)} · أيّامٌ جديدة {len(days)}", flush=True)
    for x in days:
        r, p = day_rows(x, sorted(names)), os.path.join(out, x + ".csv.gz")
        if len({y[0] for y in r}) < .7 * len(names):
            print(f"✘ {x}: وصل {len({y[0] for y in r})} من {len(names)} — لم يُحفظ، ويُعاد غداً", flush=True)
            break
        with gzip.open(p + ".tmp", "wt") as g:
            csv.writer(g).writerows([(y[0], x, iso(y[2]), *y[3:]) for y in sorted(set(r))])
        os.replace(p + ".tmp", p)
        print(f"✔ {x}: {len(r)} سعراً لـ{len({y[0] for y in r})} شركةً وصندوقاً", flush=True)


def merge(src):
    """ملفّاتُ الأيّام (من الخادم) إلى أشهرها؛ واليومُ المكرَّرُ يحلّ محلَّ نفسِه."""
    rows = []
    for f in sorted(os.listdir(src)):
        if f.endswith(".csv.gz"):
            with gzip.open(os.path.join(src, f), "rt") as g:
                rows += [(r[0], num(r[1]), num(r[2]), int(r[3]), int(r[4]), int(r[5]), int(r[6])) for r in csv.reader(g)]
    add(rows)


def summary():
    f = files()
    tot, first, last, rows, calls, names, days = 0, None, None, 0, 0, set(), 0
    for x in f:
        with open(os.path.join(DIR, x), "rb") as g:
            raw = g.read()
        h, _ = decode(raw)
        tot, rows, calls, days = tot + len(raw), rows + h["rows"], calls + h["calls"], days + h["days"]
        names |= set(h["syms"])
        first, last = first or h["base"], h["last"]
    print(f"الأشهر {len(f)} · من {iso(first)} إلى {iso(last)} · الأيّام {days} · الشركاتُ والصناديق {len(names)} · الأسعار {rows:,} (كول {calls:,} · بوت {rows - calls:,}) · الحجم {tot / 1e6:.1f} م.ب · السلامة ✔") if f else print("الأرشيفُ فارغ")
    return names, last


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "fetch":
        fetch(sys.argv[2])
        sys.exit(0)
    if mode == "merge":
        merge(sys.argv[2])
    elif mode == "update":
        names, last = summary()
        for x in new_days(last):
            add(day_rows(x, sorted(names)))
    summary()
