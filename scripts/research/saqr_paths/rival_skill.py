"""هل السهمُ الذي اختاره المنافسُ أفضلُ من بقيّة الأسهم في اللحظة نفسِها؟ (المالك 2026-12-26: «أكمل البحث عن طريقة اختيار المنافس للأسهم»)

من دقيقة شرائه إلى دقيقة بيعه (أو آخر تداول) تُرتَّب حركةُ السهم بجهة عقده بين كلّ الشركات في الدقائق نفسِها: 50 = كالعشوائيّ، و100 = الأفضل.
ومعها رتبةُ تقلّبه ويومِه وأسبوعِه عند الشراء — وهي ما يصف اختيارَه فعلاً (‏H227).
    python3 rival_skill.py <مجلّدُ شموع خمس الدقائق لشهرٍ كما يعيدها ياهو، ملفٌّ لكلّ رمزٍ ومعها QQQ>
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

B = [("AAPL", -1, "2026-12-14 11:30", "2026-12-15 13:15", "بوت 327.5 بـ1.26 ← 3.00"), ("AMD", -1, "2026-12-15 13:15", "2026-12-18 15:55", "بوت 357.5 طلبه بـ0.95"),
     ("MSTR", 1, "2026-12-21 15:15", "2026-12-24 11:45", "كول 80 بـ1.00 ← 2.26"), ("QCOM", 1, "2026-12-22 13:35", "2026-12-24 12:55", "كول 170 بـ1.40"),
     ("COIN", 1, "2026-12-22 15:35", "2026-12-24 11:45", "كول 100 بـ2.10 ← 4.44"), ("MU", 1, "2026-12-23 09:40", "2026-12-24 12:55", "كول 900 بـ8.20"),
     ("LRCX", 1, "2026-12-23 13:40", "2026-12-24 12:55", "كول 190 بـ1.45"), ("COIN", 1, "2026-12-24 09:30", "2026-12-24 12:55", "كول 101 بـ3.27"),
     ("TSLA", 1, "2026-12-24 11:30", "2026-12-24 11:45", "كول 395 بـ0.70 ← 0.60"), ("MSFT", 1, "2026-12-24 11:50", "2026-12-24 12:55", "كول 465 بـ0.20 ← 0.18")]


def read(f):
    r = json.load(open(f))["chart"]["result"][0]
    t = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    return pd.Series(r["indicators"]["quote"][0]["close"], index=t, dtype=float).dropna()


def main():
    m = pd.DataFrame({n: read(f) for f in glob.glob(os.path.join(sys.argv[1], "*.json")) if (n := os.path.basename(f)[:-5]) != "BTC-USD"}).sort_index().ffill()
    m = m[(m.index.hour * 60 + m.index.minute >= 570) & (m.index.hour < 16)]
    u = [c for c in m if c not in ("SPY", "QQQ")]
    day = m.groupby(m.index.date).last()
    vol, out = day.pct_change().rolling(10, min_periods=5).std().shift(), []
    print(f"{len(u)} شركة حتى {m.index[-1]}")
    for s, d, a, b, t in B:
        at, now = m.loc[:a].iloc[-1], pd.Timestamp(a).date()
        r, v = m.loc[:b].iloc[-1] / at - 1, vol.loc[now]
        rank = lambda k: 100 * (k[u].dropna() < k[s]).mean()          # noqa: E731
        out.append((rank(d * r), rank(d * r / v)))
        print(f"{s} {t}: السهمُ {100 * r[s]:+.1f}٪ والشركاتُ {100 * r[u].mean():+.1f}٪ وQQQ {100 * r['QQQ']:+.1f}٪ | رتبةُ حركته {out[-1][0]:.0f} وبتقلّبه {out[-1][1]:.0f}"
              f" | عند الشراء: تقلّبُه {rank(v):.0f} · يومُه {rank(at / day.loc[:now].iloc[-2]):.0f} · أسبوعُه {rank(at / day.shift(4).loc[now]):.0f}")
    e = np.array(out).mean(0)
    luck = np.random.default_rng(1).uniform(0, 100, (200000, len(out))).mean(1)
    print(f"متوسّطُ الرتبة {e[0]:.0f} وبتقلّبه {e[1]:.0f} — واختيارٌ عشوائيٌّ يبلغهما في {100 * (luck >= e[0]).mean():.0f}٪ و{100 * (luck >= e[1]).mean():.0f}٪ من المرّات")


if __name__ == "__main__":
    main()
