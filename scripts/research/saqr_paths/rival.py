"""سجلُّ عقود المنافس من ساعة نشرها (المالك 2026-12-23: «هذه العقود قولي اختارها عشان نحاكي طريقته»).

يُكتب العقدُ هنا حين يصل، بسعر شرائه كما في صورته — قبل أن تُعرف نتيجتُه — ثمّ يُحكم عليه بأسعاره المتداولة:
أعلى ما بلغ، وأدناه، وآخرُه، وما كان يفعله هدفُ ‎+30٪ ووقفُ ‎−38٪ (وقفُه في COIN). ويُحكم على طريقته متى بلغت عشرين (‏H136).

    python rival.py            أسعارُ خمس الدقائق لآخر خمسة أيّام، ثمّ اليوميّةُ لما سبقها
"""
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
TP, SL, NEED = .30, .38, 20
# الرمز · وقتُ الشراء بنيويورك (‏None: وقتُه في صورته غيرُ ظاهر، فمن إغلاق يومه) · السعر (‏None: لم يُذكر، فأوّلُ إغلاق خمس دقائق بعد وقته) · اليوم
BOOK = [
    # «آبل»: صورُه يومَ 14 ديسمبر بـ1.62$ عند 11:30 ثمّ 2.05$ عند 11:48، ويومَ 15 «بعت كل الكمية ابل» بـ3.00$ و«‎+138.14٪» — فثمنُه 1.26$، ووقتُه غيرُ ظاهر
    ("AAPL261218P00327500", None, 1.26, "2026-12-14"),
    # «تفاؤل · AMD PUT 357.5 · طلبته بـ95 ينتهي الجمعة» — كان بـ1.03$ (طلبٌ 0.95$ وعرضٌ 1.10$)، ولم يذكر هل نُفِّذ
    ("AMD261218P00357500", "13:20", 0.95, "2026-12-15"),
    ("MSTR270122C00080000", "15:15", 1.00, "2026-12-21"),                # شارتُه في صورته مؤرَّخٌ 21 ديسمبر، ووصلت 15:17
    ("QCOM261231C00170000", "13:39", 1.40, "2026-12-22"),
    ("COIN261231C00100000", "15:40", 2.10, "2026-12-22"),
    ("MU270115C00900000", "09:44", 8.20, "2026-12-23"),
    ("LRCX261231C00190000", "13:42", 1.45, "2026-12-23"),
    # المالك: «المنافس نزل عقد قبل نص ساعة كوين 101» (08:32) ثمّ «كول 31 ديسمبر» — نُشر قبل الافتتاح بلا سعر، فشراؤه أوّلُ خمس دقائق.
    # السهمُ أغلق 98.23 قبله، وCVD D7M أخضرُ على 30 و60 دقيقة، وبتكوين ‎+4.2٪ في يوم. ورادارُنا التقطه يومَ 23 عند 12:07 بـ2.29$: تداولُه 23 ضعفَ القائم
    # أوّلُ صفقةٍ بعد الافتتاح 3.27$ عند 09:31 (إغلاقُ أمس 2.45$)، وعندها عرضٌ 2.57$ وطلبٌ 3.40$
    ("COIN261231C00101000", "09:31", 3.27, "2026-12-24"),
    # المالك (صورة 8:39 مساءً بالرياض): «وقفي 40 · Tsla call 395 ينتهي اليوم · مخاطرة عالية · طلبات بـ70» — كان بـ0.80$ عند 11:30 (‏−63٪ من أمس)، فالثمنُ طلبُه
    ("TSLA261224C00395000", "11:30", 0.70, "2026-12-24"),
    # «20 سنت بدون وقف · MSFT CALL 465 اليوم» — كان بـ0.22$
    ("MSFT261224C00465000", "11:54", 0.20, "2026-12-24"),
]
# ما أُغلق فعلاً كما كتبه (صورُ المالك 2026-12-24): يترك الرابحَ حتى يتضاعف، ويقطع الخاسرَ بانعكاس الشارت قبل وقفه
SOLD = {
    "AAPL261218P00327500": (3.00, "2026-12-15 13:18", "بعت كل الكمية ابل"),
    "COIN261231C00100000": (4.44, "2026-12-24 11:47", "بعت Coin"),
    "MSTR270122C00080000": (2.26, "2026-12-24 11:48", "بعت Mstr"),
    "TSLA261224C00395000": (0.60, "2026-12-24 11:46", "تسلا وقف بـ60 قبل يوصل 40، مؤشراته عكست"),
    "MSFT261224C00465000": (0.18, "2026-12-24 12:20", "وصل 35 وباع لي تصفية قبل شوي بـ18 — باعه الوسيطُ قسراً قبل إغلاق يوم انتهائه"),   # ثمّ نزل إلى 0.11$ عند 12:45، وبلغ 1.38$ عند 12:58 (صورتُه) وأُغلق على 1.61$ — ‏×8 من شرائه فاتته بالبيع القسريّ
}

# وقبلها في يونيو، ولا يُعرف متى باعها: «مرة مرة خطير خذيته بـ70 سنت» ‏QQQ 712 كول ينتهي 26 يونيو (صورتُه بعد 14:00)، و«متفائل 716 من 40 سنت خطير» —
# وأغلق QQQ يومَها 705.88، فمن احتفظ بهما خسر ثمنَهما كلَّه. فصورُه لا تُظهر كلَّ خسارة، ولا يُحسب النجاحُ إلا ممّا سُجّل قبل نتيجته.


def bars(sym, interval, span):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval={interval}&range={span}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
        x = json.load(r)["chart"]["result"][0]
    q = x["indicators"]["quote"][0]
    return [(dt.datetime.fromtimestamp(t, NY), h, lo, c) for t, h, lo, c in zip(x.get("timestamp") or [], q.get("high", []), q.get("low", []), q.get("close", [])) if None not in (h, lo, c)]


def judge(path, px):
    """(النتيجة بالهدف والوقف، وأعلى، وأدنى، وآخر). ودقيقةٌ بلغت الاثنين تُعدّ وقفاً."""
    end = next(((-SL if lo <= px * (1 - SL) else TP) for _, h, lo, _ in path if lo <= px * (1 - SL) or h >= px * (1 + TP)), None)
    return end, max(h for _, h, _, _ in path) / px - 1, min(lo for _, _, lo, _ in path) / px - 1, path[-1][3] / px - 1


def main():
    done, last = [], []
    real = [SOLD[s][0] / px - 1 for s, _, px, _ in BOOK if s in SOLD and px]
    print(f"ما أغلقه هو: {len(real)} · رابحٌ {sum(r > 0 for r in real)} · متوسّطُ العقد {sum(real) / len(real):+.0%} — " + " · ".join(f"{s[:4]} {px:.2f}→{SOLD[s][0]:.2f} ({SOLD[s][0] / px - 1:+.0%})" for s, _, px, _ in BOOK if s in SOLD and px))
    for sym, at, px, day in BOOK:
        try:
            m = bars(sym, "5m", "5d")
            t0 = dt.datetime.fromisoformat(f"{day}T{at or '16:00'}").replace(tzinfo=NY)
            path = [b for b in m if b[0] >= t0]
            if not path or m[0][0].date() > t0.date():                # خرج يومُه من الأيّام الخمسة
                time.sleep(1.2)
                path = [b for b in bars(sym, "1d", "6mo") if b[0].date() > t0.date()]
        except (urllib.error.URLError, KeyError, TypeError, IndexError) as e:
            print(f"{sym}: لا سعر ({e})")
            continue
        time.sleep(1.2)
        if not path:
            print(f"{sym}: لا تداول بعد شرائه")
            continue
        if px is None:
            px, path = path[0][3], path[1:] or path
        end, hi, lo, now = judge(path, px)
        done += [end] if end is not None else []
        last.append(now)
        print(f"{day} {sym} بـ{px:.2f}: أعلى {hi:+.0%} · أدنى {lo:+.0%} · آخر {now:+.0%} · بالهدف والوقف: {'قائم' if end is None else f'{end:+.0%}'} · حتى {path[-1][0]:%m-%d %H:%M}")
    if last:
        print(f"العقود {len(last)} · رابحةٌ الآن {sum(x > 0 for x in last)} · محسومةٌ {len(done)} ربح منها {sum(x > 0 for x in done)} · " + ("يُحكم عليها" if len(done) >= NEED else f"يلزم للحكم {NEED - len(done)} أخرى"))


if __name__ == "__main__":
    sys.exit(main())
