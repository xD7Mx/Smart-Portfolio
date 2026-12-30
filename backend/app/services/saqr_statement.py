"""‏D1106 — «كشفُ الحساب» لصقر الأمريكيّ: ورقةٌ مؤرَّخةٌ مرقَّمةٌ بصفقات فترةٍ محدّدةٍ أو كاملة، تُحفظ في الأرشيف ولا تتغيّر.

المالك 2026-12-22: «أريد إخراجَ كشف حسابٍ للصفقات عندما أحتاجه بتصميم تطبيقي الخاصّ ومحدّدَ التاريخ أو كاملاً، ليكون العمل مؤرَّخاً وموثَّقاً… عندما أنقل المبلغ
الكبير لبنكٍ جديدٍ لتبريرها بشكلٍ مؤرشفٍ وواضح».

كلُّ رقمٍ فيه من الدفتر نفسِه (‏saqr/ledger.json) لا يُدخَل يدويّاً: يُعاد بناءُ النقد حركةً حركةً من رصيد البداية ويُطابَق بنقد الدفتر، ومتى لم يُطابِق كُتب الفرق.
ولكلّ محفظةٍ كشوفُها وحدَها (‏D1121: لا تُدمج): محفظةُ صقر، ومحفظةُ التجارب، والحسابُ الأساسيّ. وما ليس مالاً حقيقيّاً يُكتب عليه «أموال افتراضية»
في كلّ صفحة. والكشفُ الرسميُّ للحساب الأساسيّ يصدره الوسيط، وهذا سجلُّ التطبيق المفصَّل بجانبه.
"""
from __future__ import annotations

import hashlib
import html as _html
import json
import os
import re
from datetime import date, datetime, time, timedelta, timezone

PATH_AR = {"dip": "الارتداد", "rng": "النطاق اليومي", "fwd": "المضاربة اليومية", "gap": "الفجوة", "trend": "الاتجاه", "vol": "زخم الحجم"}


# ══ الحساب ══

def _ny():
    from app.services.market_session import NY
    return NY


def _t(s) -> datetime:
    t = datetime.fromisoformat(str(s))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _day(s) -> date:
    return _t(s).astimezone(_ny()).date()


def _root(p: dict) -> str:
    return str(p["id"]).split("-")[0]


def title(p: dict) -> str:
    """اسمُ الصفقة على الورقة: النطاقُ بحدّيه وجلسته، والسهمُ برمزه واسمه، والعقدُ بنوعه وسعره وأجله."""
    from app.services.saqr_trader import kind_of
    day = str(p.get("expiry") or "")[:10]
    day = f"{day[8:10]}/{day[5:7]}/{day[:4]}" if len(day) == 10 else ""
    if p.get("rng"):                                              # ‏D1139: عقدان في أمرٍ واحد، أو العقدُ اليوميّ، أو النطاقُ بحدّيه
        s = p.get("sides") or []
        return f"{'عقدان على' if s and s[0].get('w') else 'عقد' if len(s) == 1 else 'نطاق'} {p['symbol']} {p['name']} لجلسة {day}"
    if kind_of(p) == "stock":
        return f"أسهم {p['symbol']}{(' (' + p['name'] + ')') if p.get('name') else ''}"
    return f"عقد {p['symbol']} {'شراء' if p['type'] == 'call' else 'بيع'} {p['strike']:g} ينتهي {day}"


def path_of(p: dict) -> str:
    return next((v for k, v in PATH_AR.items() if p.get(k)), "يدوي" if p.get("src") not in ("saqr", *PATH_AR) else "الاختيار الآلي")


def kind_of_book(st: dict) -> str:
    """صاحبُ الدفتر: الحسابُ الأساسيّ وحده أموالٌ حقيقيّة، ومحفظةُ التجارب قد تكون على تاريخ السوق (‏D1120)."""
    return "live" if st.get("acct") == "live" else "past" if st.get("replay") else "lab" if st.get("market") == "lab" else "sim"


def first_capital(st: dict) -> float:
    return round(float(st["capital"]) - sum(float(f.get("delta") or 0) for f in st.get("fundings") or []), 2)


def flows(st: dict) -> list[dict]:
    """كلُّ ما حرّك النقدَ منذ البداية: الرصيدُ الأوّل، والإيداعُ والسحب، ودفعاتُ الشراء، والبيع — بالترتيب، ومعها الرصيدُ بعد كلّ حركة."""
    out = [{"at": st["started"], "kind": "in", "amt": first_capital(st), "text": "رصيد البداية"}]
    out += [{"at": f["at"], "kind": "in" if f["delta"] > 0 else "out", "amt": round(float(f["delta"]), 2), "text": "إيداع" if f["delta"] > 0 else "سحب"}
            for f in st.get("fundings") or [] if f.get("delta")]
    fam: dict[str, list[dict]] = {}
    for p in [*(st.get("positions") or []), *(st.get("closed") or [])]:
        fam.setdefault(_root(p), []).append(p)
    for rows in fam.values():
        cost, head = round(sum(float(p["cost"]) for p in rows), 2), min(rows, key=lambda p: str(p["opened"]))
        legs = max((p.get("legs") or [] for p in rows), key=len)
        if len(legs) > 1:                                         # دفعاتُ الارتداد: كلٌّ في وقتها — وكسرُ السنت على آخرها
            pay = [round(float(g["qty"]) * float(g["px"]) + float(g.get("fee") or 0), 2) for g in legs]
            pay[-1] = round(cost - sum(pay[:-1]), 2)
            out += [{"at": g["at"], "kind": "buy", "amt": -x, "text": f"شراء {title(head)} (الدفعة {i + 1})", "id": _root(head)} for i, (g, x) in enumerate(zip(legs, pay))]
        else:
            out.append({"at": head["opened"], "kind": "buy", "amt": -cost, "text": f"شراء {title(head)}", "id": _root(head)})
        out += [{"at": p["closed"], "kind": "sell", "amt": round(float(p["proceeds"]), 2), "text": f"{'حسم' if p.get('reason') == 'settled' else 'بيع'} {title(p)}", "id": _root(p)}
                for p in rows if p.get("closed")]
    order = {"in": 0, "sell": 1, "buy": 2, "out": 3}
    out.sort(key=lambda x: (_t(x["at"]), order[x["kind"]]))
    bal = 0.0
    for x in out:
        bal = round(bal + x["amt"], 2)
        x["bal"] = bal
    return out


def _at(pts: list, when: datetime) -> tuple[str, float] | None:
    """آخرُ قيمةٍ محفوظةٍ للمحفظة عند وقتٍ أو قبله."""
    got = [p for p in pts if _t(p[0]) <= when]
    return (got[-1][0], float(got[-1][1])) if got else None


def _span(st: dict, a: datetime, b: datetime, eq_now: float | None) -> dict:
    """أرقامُ فترةٍ ‏(a، b]: القيمةُ أوّلَها وآخرَها، وما أُودع وسُحب، وصافي الصفقات المغلقة، والعائدُ مركَّباً بين التمويلات."""
    pts, cap0, born = st.get("equity") or [], first_capital(st), _t(st["started"])
    first = a < born                                              # تبدأ قبل الدفتر: رصيدُ البداية إيداعُها الأوّل
    v0 = 0.0 if first else (_at(pts, a) or (None, cap0))[1]
    v1 = eq_now if eq_now is not None else (_at(pts, b) or (None, v0))[1]
    fl = sorted((f for f in st.get("fundings") or [] if f.get("delta") and a < _t(f["at"]) <= b), key=lambda f: _t(f["at"]))
    dep = round((cap0 if first else 0.0) + sum(f["delta"] for f in fl if f["delta"] > 0), 2)
    wd = round(-sum(f["delta"] for f in fl if f["delta"] < 0), 2)
    done = [c for c in st.get("closed") or [] if a < _t(c["closed"]) <= b]
    net = round(sum(float(c["pl"]) for c in done), 2)
    g, base = 1.0, cap0 if first else v0
    for f in fl:
        eb = float(f["eq"]) if f.get("eq") is not None else (_at(pts, _t(f["at"])) or (None, base))[1]
        g, base = g * (eb / base if base > 0 else 1.0), eb + float(f["delta"])
    pct = round((g * v1 / base - 1) * 100, 2) if base > 0 else None
    return {"open": round(v0, 2), "in": dep, "out": wd, "net": net, "float": round(v1 - v0 - dep + wd - net, 2), "close": round(v1, 2), "pct": pct,
            "fees": round(sum(float(c.get("fee_in") or 0) + float(c.get("fee_out") or 0) for c in done), 2), "n": len(done), "won": sum(1 for c in done if c["pl"] > 0)}


def _months(a: date, b: date) -> list[tuple[date, date]]:
    out, x = [], a
    while x <= b:
        nxt = date(x.year + x.month // 12, x.month % 12 + 1, 1)
        out.append((x, min(b, nxt - timedelta(days=1))))
        x = nxt
    return out


def build(st: dict, start: date | None = None, end: date | None = None, now: datetime | None = None, name: str = "") -> dict:
    """بياناتُ الكشف: دالّةٌ صافيةٌ من الدفتر — الفترةُ أيّامٌ بتوقيت نيويورك، وبلا تاريخٍ فهي من البداية إلى الآن."""
    from app.services import saqr_trader as T
    NY = _ny()
    now = now or datetime.now(timezone.utc)
    born, today = _day(st["started"]), now.astimezone(NY).date()
    a, b = max(start or born, born), min(end or today, today)
    if b < a:
        raise ValueError("نهايةُ الفترة قبل بدايتها")
    lo = datetime.combine(a, time.min, NY) - timedelta(microseconds=1)
    hi = now if b == today else datetime.combine(b, time.max, NY)
    live = b == today
    s = _span(st, lo, hi, T.equity(st) if live else None)
    F = flows(st)
    inside = [x for x in F if lo < _t(x["at"]) <= hi]
    before = [x for x in F if _t(x["at"]) <= lo]
    rows = sorted((c for c in st.get("closed") or [] if lo < _t(c["closed"]) <= hi), key=lambda c: _t(c["closed"]))
    trades = [{"no": i + 1, "title": title(c), "path": path_of(c), "qty": c["qty"], "opened": c["opened"], "px": c["entry_px"], "closed": c["closed"], "exit": c["exit_px"], "cost": c["cost"],
               "proceeds": c["proceeds"], "fees": round(float(c.get("fee_in") or 0) + float(c.get("fee_out") or 0), 2), "pl": c["pl"], "pct": c.get("pl_pct"), "why": c.get("reason_ar") or "",
               "ibkr": bool(c.get("bk"))} for i, c in enumerate(rows)]
    held = [p for p in [*(st.get("positions") or []), *(st.get("closed") or [])] if _t(p["opened"]) <= hi and not (p.get("closed") and _t(p["closed"]) <= hi)]
    openp = [{"title": title(p), "path": path_of(p), "qty": p["qty"], "opened": p["opened"], "px": p["entry_px"], "cost": p["cost"], "value": T.mark_of(p) if live else None} for p in held]
    best = max(trades, key=lambda x: x["pl"], default=None)
    worst = min(trades, key=lambda x: x["pl"], default=None)
    months = []
    if (b.year, b.month) != (a.year, a.month):
        for x, y in _months(a, b):
            m = _span(st, datetime.combine(x, time.min, NY) - timedelta(microseconds=1), now if y == today else datetime.combine(y, time.max, NY), T.equity(st) if y == today else None)
            months.append({"month": x.isoformat()[:7], **m})
    fund = [(_t(f["at"]), float(f["delta"])) for f in st.get("fundings") or [] if f.get("delta")]
    cap0 = first_capital(st)
    curve = [[t, v, round(cap0 + sum(d for w, d in fund if w <= _t(t)), 2)] for t, v in st.get("equity") or [] if lo < _t(t) <= hi]
    if live:
        curve.append([now.isoformat(timespec="seconds"), T.equity(st), round(float(st["capital"]), 2)])
    cash = F[-1]["bal"] if F else 0.0
    d = {"account": {"kind": kind_of_book(st), "name": " ".join(name.split())[:80], "ccy": st.get("ccy", "USD"), "started": born.isoformat()},
         "period": {"from": a.isoformat(), "to": b.isoformat(), "full": a == born and live}, "sum": s, "best": best and {k: best[k] for k in ("title", "pl", "pct")},
         "worst": worst and {k: worst[k] for k in ("title", "pl", "pct")}, "months": months, "trades": trades, "cash0": before[-1]["bal"] if before else 0.0, "cash": inside, "open": openp, "curve": curve,
         "check": {"ledger": round(float(st["cash"]), 2), "replayed": cash, "diff": round(float(st["cash"]) - cash, 2)}}
    d["sha"] = hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return d


# ══ الورقة ══

KIND_AR = {"live": "الحساب الأساسي", "sim": "محفظة صقر", "lab": "محفظة التجارب", "past": "محفظة التجارب على تاريخ السوق"}


def _e(v) -> str:
    return _html.escape(str(v if v is not None else ""))


def _x(v) -> str:
    """نصٌّ عربيٌّ فيه أرقامٌ ورموزٌ لاتينيّة: كلُّ مقطعٍ لاتينيٍّ معزولٌ باتّجاهه."""
    return re.sub(r"(S&amp;P 500|[A-Z0-9][A-Z0-9.,/%-]*)", r'<bdi class="n">\1</bdi>', _e(v))


def _n(v, sign: bool = False) -> str:
    if v is None:
        return '<span class="mu">غير متوفّر</span>'
    v = round(float(v), 2) + 0.0
    return f'<bdi class="n">{"+" if sign and v > 0 else "−" if v < 0 else ""}{abs(v):,.2f}</bdi>'


def _p(v, sign: bool = True) -> str:
    return '<span class="mu">غير متوفّر</span>' if v is None else f'<bdi class="n">{"+" if sign and v > 0 else "−" if v < 0 else ""}{abs(v):,.1f}%</bdi>'


def _cls(v) -> str:
    return "" if not v else "pos" if v > 0 else "neg"


def _dt(s, clock: bool = False) -> str:
    t = _t(s).astimezone(_ny())
    return f'<bdi class="n">{t:%d/%m/%Y}{f" {t:%H:%M}" if clock else ""}</bdi>'


def _d(s: str) -> str:
    return f'<bdi class="n">{s[8:10]}/{s[5:7]}/{s[:4]}</bdi>'


def _qty(q) -> str:
    return f'<bdi class="n">{float(q):,.4f}'.rstrip("0").rstrip(".") + "</bdi>"


def _curve(c: list) -> str:
    """مسارُ قيمة المحفظة، وخطُّ ما أُودع متقطّعاً معه — الأقدمُ يساراً والأحدثُ يميناً كرسوم التطبيق."""
    if len(c) < 3:
        return ""
    t0, t1 = _t(c[0][0]).timestamp(), _t(c[-1][0]).timestamp()
    lo, hi = min(min(x[1], x[2]) for x in c), max(max(x[1], x[2]) for x in c)
    pad = (hi - lo) * .08 or 1
    lo, hi, w, h = lo - pad, hi + pad, 706, 150
    X = lambda t: (_t(t).timestamp() - t0) / max(t1 - t0, 1) * w       # noqa: E731
    Y = lambda v: h - (v - lo) / (hi - lo) * h                         # noqa: E731
    line = " ".join(f"{X(t):.1f},{Y(v):.1f}" for t, v, _ in c)
    step, last = [], None
    for t, _, k in c:
        if last is not None and k != last:
            step.append(f"{X(t):.1f},{Y(last):.1f}")
        step.append(f"{X(t):.1f},{Y(k):.1f}")
        last = k
    marks = "".join(f'<text x="5" y="{Y(v) - 4:.1f}" class="ax">{v:,.0f}</text><line x1="0" x2="{w}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gr"/>' for v in (lo + (hi - lo) * .1, (lo + hi) / 2, hi - (hi - lo) * .1))
    return (f'<section><h2>مسار المحفظة</h2><svg viewBox="0 0 {w} {h}" class="cv" direction="ltr">'
            f'<polygon points="{X(c[0][0]):.1f},{h} {line} {X(c[-1][0]):.1f},{h}" class="ar"/><polyline points="{line}" class="ln"/><polyline points="{" ".join(step)}" class="dp"/>{marks}</svg>'
            f'<div class="lg"><span><i class="a"></i>قيمة المحفظة</span><span><i class="b"></i>صافي ما أُودع</span><span class="mu">من {_dt(c[0][0])} إلى {_dt(c[-1][0])}</span></div></section>')


def _table(head: list[str], rows: list[list[str]], cls: str = "") -> str:
    return f'<table class="{cls}"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{"".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)}</tbody></table>'


def _css() -> str:
    from app.services.saqr_report import GOLD, GOLD_L, GREEN, INK, LINE, MUTED, NAVY, NAVY_2, PAPER, RED, ZEBRA, _fonts
    return _fonts() + f"""
@page{{size:A4;margin:14mm 12mm 16mm;background:{PAPER};
  @bottom-right{{content:"صفحة " counter(page) " من " counter(pages);font:9.5px 'Thmanyah Serif Display',sans-serif;color:{MUTED}}}
  @bottom-left{{content:var(--foot);font:9.5px 'Thmanyah Serif Display',sans-serif;color:{MUTED}}}}}
*{{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
html,body{{margin:0;background:{PAPER}}}
body{{color:{INK};font-family:'Thmanyah Serif Display','Segoe UI',sans-serif;font-size:11px;line-height:1.55;direction:rtl;text-align:right}}
.n{{font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate;white-space:nowrap}} .mu{{color:{MUTED}}} .pos{{color:{GREEN}}} .neg{{color:{RED}}}
header{{background:linear-gradient(135deg,{NAVY},{NAVY_2});color:#fff;border-bottom:4px solid {GOLD};border-radius:10px 10px 0 0;padding:20px 24px 18px;display:flex;justify-content:space-between;align-items:flex-end}}
header h1{{font-size:21px;font-weight:500;margin:0;line-height:1.35}} header p{{margin:2px 0 0;color:{GOLD_L};font-size:11.5px}} header .no{{text-align:left}} header .no b{{font-size:15px;font-weight:500}}
.id{{display:grid;grid-template-columns:repeat(4,1fr);background:#fff;border:1px solid {LINE};border-top:0;border-radius:0 0 10px 10px;margin-bottom:16px}}
.id div{{padding:9px 14px;border-inline-start:1px solid {LINE}}} .id div:first-child{{border:0}} .id div>span{{display:block;color:{MUTED};font-size:9.5px}} .id b{{font-weight:500;font-size:11.5px}}
section{{margin:0 0 16px}} h2{{font-size:13px;font-weight:500;color:{NAVY};margin:0 0 7px;border-inline-start:3px solid {GOLD};padding-inline-start:8px;break-after:avoid}}
.two{{display:grid;grid-template-columns:1.25fr 1fr;gap:14px;break-inside:avoid}}
.eq{{background:#fff;border:1px solid {LINE};border-radius:8px;padding:4px 14px}} .eq div{{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid {LINE}}} .eq div:last-child{{border:0;font-weight:500;font-size:13px;color:{NAVY}}}
.kp{{display:grid;grid-template-columns:1fr 1fr;gap:8px}} .kp div{{background:#fff;border:1px solid {LINE};border-radius:8px;padding:7px 11px}} .kp div>span{{display:block;font-size:9.5px;color:{MUTED}}} .kp b{{font-size:14px;font-weight:500}}
table{{width:100%;border-collapse:collapse;font-size:10px}} thead{{display:table-header-group}} thead tr{{background:#efe7cf;color:{NAVY};border-bottom:2px solid {GOLD}}}
th{{font-weight:500;text-align:right;padding:6px 7px}} td{{padding:5px 7px;border-bottom:1px solid {LINE};vertical-align:top}} tbody tr{{break-inside:avoid}} tbody tr{{background:#fff}} tbody tr:nth-child(even){{background:{ZEBRA}}}
td small{{display:block;color:{MUTED};font-size:9.5px}}
.cv{{width:100%;height:auto;background:#fff;border:1px solid {LINE};border-radius:8px;display:block}} .ln{{fill:none;stroke:{NAVY_2};stroke-width:1.8;stroke-linejoin:round}} .ar{{fill:{NAVY_2};opacity:.08}} .dp{{fill:none;stroke:{GOLD};stroke-width:1.4;stroke-dasharray:5 4}} .gr{{stroke:{LINE};stroke-width:.7}} .ax{{font-size:9.5px;fill:{MUTED}}}
.lg{{display:flex;gap:16px;font-size:9.5px;margin-top:5px}} .lg i{{display:inline-block;width:16px;height:0;border-top:2px solid {NAVY_2};margin-inline-end:5px;vertical-align:middle}} .lg i.b{{border-top:2px dashed {GOLD}}} .lg .mu{{margin-inline-start:auto}}
.is{{background:#fff;border:1px solid {LINE};border-radius:8px;padding:10px 14px;break-inside:avoid}} .is div{{display:flex;gap:10px;padding:3px 0}} .is span{{color:{MUTED};min-width:92px}} .is .h{{direction:ltr;font:9.5px ui-monospace,monospace;word-break:break-all;text-align:right}}
.wm{{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none;z-index:9}} .wm span{{font-size:64px;color:{RED};opacity:.07;transform:rotate(-28deg);white-space:nowrap}}
"""


def render(d: dict, no: str, issued: datetime) -> str:
    """ورقةُ الكشف: الملخّصُ ثمّ المسارُ ثمّ الأشهرُ ثمّ الصفقاتُ والمراكزُ وحركةُ النقد وتنفيذاتُ الوسيط — وبيانُ إصدارها."""
    from zoneinfo import ZoneInfo
    s, a, cur, c = d["sum"], d["account"], _e(d["account"]["ccy"]), d["check"]
    paper = a["kind"] != "live"                                   # أموالٌ افتراضيّة
    ryd = issued.astimezone(ZoneInfo("Asia/Riyadh"))
    eq = [("رصيد أول الفترة", _n(s["open"])), ("الإيداعات", _n(s["in"], True) if s["in"] else _n(0)), ("السحوبات", _n(-s["out"]) if s["out"] else _n(0)),
          ("صافي الصفقات المغلقة", f'<span class="{_cls(s["net"])}">{_n(s["net"], True)}</span>'), ("التغيّر في المراكز المفتوحة", f'<span class="{_cls(s["float"])}">{_n(s["float"], True)}</span>'),
          (f"رصيد آخر الفترة ({cur})", _n(s["close"]))]
    kp = [("عائد الفترة", f'<span class="{_cls(s["pct"])}">{_p(s["pct"])}</span>'), ("الصفقات المغلقة", f'<bdi class="n">{s["n"]}</bdi>'),
          ("الرابحة منها", f'<bdi class="n">{s["won"]} ({s["won"] / s["n"] * 100:.0f}%)</bdi>' if s["n"] else "لا توجد"), ("العمولات المدفوعة", _n(s["fees"])),
          ("أعلى ربح", f'<span class="{_cls(d["best"]["pl"])}">{_n(d["best"]["pl"], True)}</span>' if d["best"] else "لا توجد"), ("أدنى نتيجة", f'<span class="{_cls(d["worst"]["pl"])}">{_n(d["worst"]["pl"], True)}</span>' if d["worst"] else "لا توجد")]
    months = "" if not d["months"] else "<section><h2>ملخص الأشهر</h2>" + _table(["الشهر", "أول الشهر", "الإيداعات", "السحوبات", "صافي المغلقة", "آخر الشهر", "العائد", "الصفقات"], [
        [f'<bdi class="n">{m["month"][5:]}/{m["month"][:4]}</bdi>', _n(m["open"]), _n(m["in"]), _n(m["out"]), f'<span class="{_cls(m["net"])}">{_n(m["net"], True)}</span>', _n(m["close"]),
         f'<span class="{_cls(m["pct"])}">{_p(m["pct"])}</span>', f'<bdi class="n">{m["n"]}</bdi>'] for m in d["months"]]) + "</section>"
    trades = _table(["#", "الصفقة", "الكمية", "الشراء", "البيع", "الكلفة", "العائد منها", "العمولات", "النتيجة"], [
        [f'<bdi class="n">{x["no"]}</bdi>', f'{_x(x["title"])}<small>{_e(x["path"])}{" · نُفّذت لدى الوسيط" if x["ibkr"] else ""}</small>', _qty(x["qty"]), f'{_n(x["px"])}<small>{_dt(x["opened"], True)}</small>',
         f'{_n(x["exit"])}<small>{_dt(x["closed"], True)}</small>', _n(x["cost"]), _n(x["proceeds"]), _n(x["fees"]), f'<span class="{_cls(x["pl"])}">{_n(x["pl"], True)}<small class="{_cls(x["pl"])}">{_p(x["pct"])}</small></span>']
        for x in d["trades"]]) if d["trades"] else '<p class="mu">لا توجد صفقات مغلقة في هذه الفترة.</p>'
    openp = "" if not d["open"] else "<section><h2>المراكز المفتوحة آخر الفترة</h2>" + _table(["المركز", "الكمية", "الشراء", "الكلفة", "القيمة"], [
        [f'{_x(x["title"])}<small>{_e(x["path"])}</small>', _qty(x["qty"]), f'{_n(x["px"])}<small>{_dt(x["opened"], True)}</small>', _n(x["cost"]), _n(x["value"])] for x in d["open"]]) + "</section>"
    cash = _table(["التاريخ", "الحركة", "مدين", "دائن", "الرصيد"], ([[_d(d["period"]["from"]), "رصيد منقول", "", "", _n(d["cash0"])]] if d["cash0"] else []) + [
        [_dt(x["at"], True), _x(x["text"]), _n(-x["amt"]) if x["amt"] < 0 else "", _n(x["amt"]) if x["amt"] > 0 else "", _n(x["bal"])] for x in d["cash"]])
    info = [("المحفظة", KIND_AR[a["kind"]]), ("الأموال", "افتراضية" if paper else "حقيقية"), ("الفترة", f'{_d(d["period"]["from"])} — {_d(d["period"]["to"])}'), ("العملة", "الدولار الأمريكي" if cur == "USD" else cur)]
    issue = [("المصدر", "دفتر صقر في تطبيق المحفظة الذكية، بأسعار التنفيذ وعمولاته." if not paper else "دفتر صقر في تطبيق المحفظة الذكية، والمبالغ فيه افتراضية."),
             ("مطابقة النقد", "تمّت المطابقة: الرصيد المحسوب من الحركات هو رصيد الدفتر." if abs(c["diff"]) < 0.005 else f'الفرق {_n(c["diff"], True)} بين الرصيد المحسوب من الحركات ورصيد الدفتر.'),
             ("الأوقات", "بتوقيت نيويورك، وتاريخ الإصدار بتوقيت الرياض."), *([("كشف الوسيط", "كشف الحساب الرسمي يصدره الوسيط، وهذا سجل التطبيق المفصل بجانبه.")] if not paper else []),
             ("رمز التحقق", f'<bdi class="h">{d["sha"]}</bdi>')]
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>كشف حساب التداول {_e(no)}</title><style>:root{{--foot:"كشف حساب التداول {_e(no)}"}}{_css()}</style></head><body>
{'<div class="wm"><span>أموال افتراضية</span></div>' if paper else ''}
<header><div><h1>كشف حساب التداول</h1><p>المحفظة الذكية · صقر الأمريكي{f" · {_e(a['name'])}" if a["name"] else ""}</p></div><div class="no"><b><bdi class="n">{_e(no)}</bdi></b><p>صدر في <bdi class="n">{ryd:%d/%m/%Y %H:%M}</bdi></p></div></header>
<div class="id">{"".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in info)}</div>
<section><h2>ملخص الفترة</h2><div class="two"><div class="eq">{"".join(f"<div><span>{k}</span>{v}</div>" for k, v in eq)}</div><div class="kp">{"".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in kp)}</div></div></section>
{_curve(d["curve"])}{months}<section><h2>الصفقات المغلقة</h2>{trades}</section>{openp}<section><h2>حركة النقد</h2>{cash}</section>
<section><h2>بيان الإصدار</h2><div class="is">{"".join(f"<div><span>{k}</span><b style='font-weight:400'>{v}</b></div>" for k, v in issue)}</div></section>
</body></html>"""


# ══ الأرشيف ══ — رقمٌ لا يُعاد، وورقةٌ لا تتغيّر بعد إصدارها: الملفُّ وبياناتُه وسطرُه في السجلّ

def _dir() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr", "statements")
    os.makedirs(d, exist_ok=True)
    return d


def _reg() -> str:
    return os.path.join(_dir(), "register.json")


def register() -> list[dict]:
    from app.core.state_file import load_json
    return load_json(_reg(), list, list)


def rows_of(market: str) -> list[dict]:
    """كشوفُ محفظةٍ واحدة، الأحدثُ أوّلاً — وما في الشاشة منها وحده."""
    return [{k: r.get(k) for k in ("no", "from", "to", "full", "issued", "kind", "name", "n", "net", "close")} for r in register() if r.get("book") == market]


def find(no: str) -> dict | None:
    return next((r for r in register() if r["no"] == no), None)


def file_of(no: str) -> str | None:
    p = os.path.join(_dir(), f"{no}.pdf")
    return p if find(no) and os.path.exists(p) else None


def _next(rows: list[dict], year: int) -> str:
    n = max((int(r["no"].rsplit("-", 1)[1]) for r in rows if r["no"].startswith(f"SQ-{year}-")), default=0)
    return f"SQ-{year}-{n + 1:04d}"


_ISSUE = None


async def issue(market: str = "us", start: date | None = None, end: date | None = None, name: str = "") -> dict:
    """يُصدر كشفاً للفترة ويحفظه: بياناتُه تُقرأ من الدفتر لحظةَ الطلب، ويُطبع، ثمّ يُكتب ملفُّه وبياناتُه وسطرُه — والكشفُ نفسُه لا يصدر مرّتين."""
    import asyncio
    from app.core.state_file import save_json
    from app.services import research_paper as RP
    from app.services import saqr_trader as T
    from app.services.saqr_report import to_pdf
    global _ISSUE
    if _ISSUE is None:
        _ISSUE = asyncio.Lock()
    async with _ISSUE:
        st, now = T.load(market), datetime.now(timezone.utc)
        d = build(st, start, end, now, name)
        rows = register()
        same = next((r for r in rows if r["sha"] == d["sha"]), None)
        if same and file_of(same["no"]):
            return {**same, "again": True}
        no = _next(rows, now.astimezone(_ny()).year)
        if RP._PDF_LOCK is None:
            RP._PDF_LOCK = asyncio.Lock()
        async with RP._PDF_LOCK:                                  # طابعٌ واحدٌ في آن — ذاكرةُ الخادم ضيّقة
            pdf = await to_pdf(render(d, no, now))
        if not pdf:
            raise RuntimeError("تعذّرت طباعةُ الكشف")
        base = os.path.join(_dir(), no)
        with open(base + ".tmp", "wb") as f:
            f.write(pdf)
            f.flush()
            os.fsync(f.fileno())
        os.replace(base + ".tmp", base + ".pdf")
        save_json(base + ".json", d)
        row = {"no": no, "sha": d["sha"], "from": d["period"]["from"], "to": d["period"]["to"], "full": d["period"]["full"], "issued": now.isoformat(timespec="seconds"), "book": market, "kind": d["account"]["kind"],
               "name": d["account"]["name"], "n": d["sum"]["n"], "net": d["sum"]["net"], "close": d["sum"]["close"], "size": len(pdf)}
        save_json(_reg(), [row, *rows])
        return row
