#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — هل يُدرَك ارتدادُ الفجوة السعوديّة بعد الافتتاح؟ (المالك 2026-12-17: «هل بالإمكان إيجادُ فرصٍ أسبوعيّةٍ أو أقلّ»
و«الماضي هو دليلُ وإثباتُ المستقبل»).

على 17 سنة (380 سهماً، 2010–2026) الفجوةُ ≤ −3٪ من الافتتاح إلى الإغلاق ‏+0.67٪ للصفقة بعد الكلفة (‏+0.72/+0.59 في النصفين) مقابل ‏−0.57٪
لكلّ الأيّام — لكنّ صقراً لا يشتري بسعر الافتتاح نفسِه. فيُقاس هنا الدخولُ بعده بشموع الساعة (سنتان ونصف) وربعِ الساعة (ستون يوماً):

  الدخولُ: الافتتاح · 10:15 (ربعُ الساعة) · 11:00 · 12:00 — والخروجُ: الإغلاق · 14:00
  مقابل الدخول نفسِه في كلّ الأيّام، في النصفين، وبكلفة 0.255٪ لكلّ جهة، للسائلة (وسيطُ قيمة التداول 60 جلسة ≥ 5 ملايين).
لا يكتب شيئاً.
"""
import asyncio
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
import numpy as np                                   # noqa: E402

COST = 0.00255
RY = timezone(timedelta(hours=3))


async def _chart(c, sym: str, q: str) -> dict | None:
    for host in ("query1", "query2"):
        try:
            r = await c.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?{q}")
            res = (r.json().get("chart", {}).get("result") or [None])[0] if r.status_code == 200 else None
            if res:
                return res
        except Exception:                                  # noqa: BLE001
            continue
    return None


def _rows(res: dict, gran: str) -> list:
    if not res or (res.get("meta") or {}).get("dataGranularity") != gran:
        return []
    q = (res.get("indicators", {}).get("quote") or [{}])[0]
    out = []
    for i, t in enumerate(res.get("timestamp") or []):
        o, c, v = ((q.get(k) or [None] * (i + 1))[i] for k in ("open", "close", "volume"))
        if o is None or c is None:
            continue
        out.append((datetime.fromtimestamp(t, RY), float(o), float(c), float(v or 0)))
    return out


async def main() -> None:
    import httpx
    from app.services import tadawul_market as TM
    from app.services.usage_tracker import can_call, record
    rows, _, _ = TM.usable_rows()
    syms = sorted(rows or {})
    ev_h = defaultdict(list)          # (الدخول، الخروج) ⇐ [(التاريخ، العائد)]
    all_h = defaultdict(list)
    ev_q, all_q = defaultdict(list), defaultdict(list)
    n_ok = n_q = 0
    since60 = (datetime.now(RY) - timedelta(days=58)).date().isoformat()
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}) as c:
        for s in syms:
            if not can_call("yahoo"):
                print("الحصّةُ نفدت — يتوقّف الجلب"); break
            record("yahoo")
            d = _rows(await _chart(c, f"{s}.SR", f"period1={int(time.time()) - 4 * 365 * 86400}&period2={int(time.time())}&interval=1d"), "1d")
            if len(d) < 120:
                continue
            record("yahoo")
            h = _rows(await _chart(c, f"{s}.SR", "range=730d&interval=60m"), "1h")
            if not h:
                continue
            n_ok += 1
            day = {x[0].date().isoformat(): x for x in d}
            dates = [x[0].date().isoformat() for x in d]
            val = np.array([x[2] * x[3] for x in d])
            liq = {}
            for i in range(60, len(d)):
                liq[dates[i]] = np.median(val[i - 60:i]) >= 5e6
            prev = {dates[i]: d[i - 1][2] for i in range(1, len(d))}
            byday = defaultdict(dict)
            for t, o, cl, _v in h:
                byday[t.date().isoformat()][t.hour] = (o, cl)
            gaps_recent = False
            for ds, bars in byday.items():
                if ds not in day or ds not in prev or not liq.get(ds):
                    continue
                O, C = day[ds][1], day[ds][2]
                g = O / prev[ds] - 1
                if g <= -0.095:
                    continue
                px = {"الافتتاح": O, "11:00": (bars.get(10) or (None, None))[1], "12:00": (bars.get(11) or (None, None))[1]}
                out = {"الإغلاق": C, "14:00": (bars.get(14) or (None, None))[0]}
                for en, pe in px.items():
                    for ex, pz in out.items():
                        if pe and pz:
                            r = pz / pe - 1 - 2 * COST
                            all_h[(en, ex)].append((ds, r))
                            if g <= -0.03:
                                ev_h[(en, ex)].append((ds, r))
                if g <= -0.03 and ds >= since60:
                    gaps_recent = True
            if gaps_recent or n_q < 60:                   # ربعُ الساعة لِما فيه فجوةٌ حديثة، ولستّين سهماً أساساً للمقارنة
                n_q += 1
                record("yahoo")
                q15 = _rows(await _chart(c, f"{s}.SR", "range=60d&interval=15m"), "15m")
                qd = defaultdict(dict)
                for t, o, cl, _v in q15:
                    qd[t.date().isoformat()][(t.hour, t.minute)] = (o, cl)
                for ds, bars in qd.items():
                    if ds not in day or ds not in prev or not liq.get(ds) or (10, 15) not in bars:
                        continue
                    O, C = day[ds][1], day[ds][2]
                    g = O / prev[ds] - 1
                    if g <= -0.095:
                        continue
                    for en, pe in (("الافتتاح", O), ("10:15", bars[(10, 15)][0]), ("10:30", (bars.get((10, 30)) or (None,))[0])):
                        if pe:
                            r = C / pe - 1 - 2 * COST
                            all_q[en].append(r)
                            if g <= -0.03:
                                ev_q[en].append(r)

    print(f"أسهم بشموع الساعة {n_ok} من {len(syms)}")

    def line(name, xs):
        if len(xs) < 20:
            return f"   {name:34s} ن={len(xs)} — عيّنةٌ صغيرة"
        xs = sorted(xs)
        a = np.array([r for _, r in xs]); mid = len(a) // 2
        return f"   {name:34s} ن={a.size:6d} · {a.mean()*100:+6.2f}٪ · النصفان {a[:mid].mean()*100:+5.2f}/{a[mid:].mean()*100:+5.2f} · رابحة {np.mean(a>0)*100:3.0f}٪"
    print("══ شموعُ الساعة (فجوةٌ ≤ −3٪ مقابل كلّ الأيّام) — الكلفةُ في الجهتين")
    for k in sorted(all_h):
        print(line(f"فجوة · {k[0]} ⇐ {k[1]}", ev_h[k]))
        print(line(f"كلُّ الأيّام · {k[0]} ⇐ {k[1]}", all_h[k]))
    print("══ ربعُ الساعة (ستون يوماً) · إلى الإغلاق")
    for en in ("الافتتاح", "10:15", "10:30"):
        e, a = np.array(ev_q[en]), np.array(all_q[en])
        f = lambda x: f"{x.mean()*100:+5.2f}٪ (ن={x.size}، رابحة {np.mean(x>0)*100:.0f}٪)" if x.size else "—"
        print(f"   الدخولُ {en:8s}: فجوة {f(e)} · كلُّ الأيّام {f(a)}")


asyncio.run(main())
