"""‏D1098 · «مسارُ الارتداد» كما يُنفَّذ في صقر: القاعدةُ المجمَّدة نفسُها (‏rebound_live.py)، والقرارُ عند 15:50، والأمرُ محدَّدٌ في مزاد الإغلاق (‏LOC).

لمَ المزاد (2026-12-21): امتحانُ 2006–2016 بأسعار 15:50–15:55 جاء أضعفَ من قياس الإغلاقات اليومية للسنوات نفسِها، والفرقُ كلُّه في الدقائق الأخيرة: في أيّام
الشراء يواصل المؤشّرُ هبوطَه من 15:50 إلى الإغلاق — سالبٌ في الخلايا الثماني كلِّها (مؤشّران × حالان × عقدان)، وفي العشرين سنةً ‏QQQ −4.3 نقطة أساس في الصاعد
(‏t −3.2) و−14.5 في الهابط (‏t −3.7)، وSPY ‏−3.8 (‏t −3.8) و−7.0 (‏t −2.4). ولذلك سببٌ منشور: الصناديقُ ذاتُ الرافعة تعيد توازنَها آخرَ اليوم في اتّجاه يومه
(‏Cheng & Madhavan 2009)، وآخرُ نصف ساعةٍ يتبع أوّلَها (‏Gao, Han, Li & Zhou 2018). فالشراءُ بسعر الإغلاق أرخص، وبلا فارقٍ بين العرض والطلب.

الأوامر — ولا نظرَ إلى المستقبل: الكميّةُ والحدُّ يُحسبان بسعر 15:50، ثمّ يحكم سعرُ الإغلاق:
  شراءٌ بحدٍّ أعلى من سعر 15:50 بـ5٪ ‏(CAP): يُنفَّذ إن أُغلق عنده أو دونه. والحدُّ سقفٌ للكلفة لا اختيارٌ للسعر؛ بـ2٪ كان يُضيّع يومَ 2020-03-23.
  بيعُ الربح بحدٍّ هو أدنى سعرٍ يربح فيه المركزُ سنتاً بعد العمولتين: يُنفَّذ إن أُغلق عنده أو فوقه.
  بيعٌ بأيّ نتيجة (نزل المؤشّرُ دون متوسّطه منذ الشراء، أو مضت عشرُ جلسات) بحدٍّ أدنى من سعر 15:50 بـ5٪ ‏(FLOOR).
يُشغَّل على الخادم: ‏ibkr_measure rebound_close.py — وصقرُ يطابقه يوماً بيومٍ في ‏scripts/audit/rebound_d1098.py
"""
import math

import numpy as np

import rebound_live as L

CAP, FLOOR = 1.05, 0.95
DAYS = 2                                                            # ‏H145: ‏1 = الدخولُ من أوّل يومٍ دون 25 — أيّامٌ أكثر وربحٌ أقلّ، فسقط


def low(K, i):
    return K.r[i] < L.IN and (DAYS == 1 or K.ry[i] < L.IN)


def even(sh, cost, mn=.35):
    """أدنى سعرٍ (بالسنت) يبقى من بيع الأسهم عنده أكثرُ من كلفتها بعد العمولة."""
    c = math.floor(cost / sh * 100) / 100
    while round(sh * c - L.fee(sh, sh * c, mn), 2) <= round(cost, 2):
        c = round(c + .01, 2)
    return c


def sim(b0, U, a, b, mn=.35, calm=True, panic=True, dep=0.0):
    """كـ‏rebound_live.sim بأوامر المزاد. يعيد (القيمة، الصفقات، الأيّام)؛ والصفقةُ: (يومُ الشراء، يومُ البيع، المؤشّر، الحال، الربح، الكلفة، الجلسات، الدفعات)."""
    cash, pos, E, T, ds = float(b0), None, [], [], [x for x in U[0].d if a <= x < b]
    for y, x in zip(ds[:1] + ds, ds):
        cash += dep if y[:7] != x[:7] else 0.0                        # إيداعٌ أوّلَ كلّ شهر
        if pos:
            K = U[pos["k"]]; i = K.ix.get(x)
            if i is None:
                E.append(cash + pos["sh"] * pos["px"]); continue
            p0, p1 = pos["px"] * K.f0[i], pos["px"] * K.f2[i]; pos["age"] += 1; sh = pos["sh"]                      # سعرُ الصندوق عند القرار، وفي المزاد
            if pos["mode"] == "calm":
                pos["broke"] |= not K.up[i]; want, any_ = K.r[i] > L.OUT, pos["broke"]
            else:
                want, any_ = True, pos["age"] >= L.MAX_AGE
            if want and p1 >= (FLOOR * p0 if any_ else even(sh, pos["cost"], mn)):
                net = sh * p1 - L.fee(sh, sh * p1, mn); cash += net; T.append((pos["in"], x, K.sym, pos["mode"], net - pos["cost"], pos["cost"], pos["age"], pos["n"])); pos = None; E.append(cash); continue
            if not want and pos["n"] < 4 and K.p[i] < pos["last"]:
                q = max(0, min(int((L.CUM[pos["n"]] * pos["plan"] - pos["spent"]) / (p0 * L.SLACK)), int((cash - .5) / (p0 * CAP))))
                if q and p1 <= CAP * p0:
                    c = q * p1; k = L.fee(q, c, mn); cash -= c + k; pos["sh"] += q; pos["cost"] += c + k; pos["spent"] += c
                if not q or p1 <= CAP * p0:
                    pos["n"] += 1; pos["last"] = K.p[i]
            pos["px"] = p1; E.append(cash + pos["sh"] * p1); continue
        for k, K in enumerate(U):
            i, p0 = K.ix.get(x), L.PRICE[K.sym]
            if i is None or i < L.N + 5:
                continue
            if calm and K.up[i] and low(K, i):
                md, q = "calm", max(1, int(L.CUM[0] * cash / (p0 * L.SLACK)))
            elif panic and not K.up[i] and K.r[i] < L.LO:
                md, q = "panic", max(1, int(L.SIZE * cash / (p0 * L.SLACK) + .5))
            else:
                continue
            q = min(q, int((cash - .5) / (p0 * CAP)))
            if q < 1:
                continue
            p1 = p0 * K.f2[i] / K.f0[i]
            if p1 <= CAP * p0:
                c = q * p1; z = L.fee(q, c, mn); pos = {"k": k, "mode": md, "sh": q, "px": p1, "cost": c + z, "spent": c, "n": 1, "plan": cash, "last": K.p[i], "broke": False, "age": 0, "in": x}; cash -= c + z
            break
        E.append(cash + (pos["sh"] * pos["px"] if pos else 0))
    return np.array(E), T, ds


def edge(K, md, a, b):
    """الإشارةُ من سعر 15:50 والتنفيذُ بالإغلاق، على المؤشّر نفسِه بلا رافعةٍ ولا عمولة — ومعها حركةُ أيّام الحال نفسِها بلا إشارة."""
    R, H, i, n = [], [], L.N + 5, len(K.d)
    while i < n - 1:
        sig = (K.up[i] and low(K, i)) if md == "calm" else (not K.up[i] and K.r[i] < L.LO)
        if sig and a <= K.d[i] < b:
            j = i + 1
            while j < n - 1 and not (K.c[j] > K.c[i] or j - i >= L.MAX_AGE if md == "panic" else K.r[j] > L.OUT):
                j += 1
            R.append(K.c[j] / K.c[i] - 1); H.append(j - i); i = j
        i += 1
    if len(R) < 6:
        return f"{len(R)} صفقة"
    h = max(1, int(round(np.mean(H)))); z = np.array([K.c[k + h] / K.c[k] - 1 for k in range(L.N + 5, n - h) if a <= K.d[k] < b and K.up[k] == (md == "calm")])
    return f"{len(R)} صفقة · نجاح {np.mean(np.array(R) > 0) * 100:.0f}% · متوسّط {np.mean(R) * 100:+.2f}% · t {L.tstat(R):+.1f} · أسوأ {min(R) * 100:+.0f}% · {np.mean(H):.1f} جلسة · وبلا إشارة {z.mean() * 100:+.2f}%"


def last_minutes(K, md, a, b):
    R = [K.c[i] / K.p[i] - 1 for i in range(L.N + 5, len(K.d)) if a <= K.d[i] < b and ((K.up[i] and low(K, i)) if md == "calm" else (not K.up[i] and K.r[i] < L.LO))]
    return f"{len(R)} يوماً {np.mean(R) * 1e4:+.1f} نقطة أساس (t {L.tstat(R):+.1f})" if len(R) > 5 else f"{len(R)} يوماً"


if __name__ == "__main__":
    U = [L.Index("QQQ", "TQQQ"), L.Index("SPY", "UPRO")]
    eras = [e for e in (("2006–2016", "2000", "2016-12-28"), ("2017–2026", "2016-12-28", "2099"), ("العشرون سنةً كلُّها", "2000", "2099")) if sum(e[1] <= d < e[2] for d in U[0].d[L.N + 5:]) >= 60]
    if len(eras) == 2:
        eras = eras[:1]                                               # لا شموعَ قبل 2016 في المجلّد
    for K in U:
        for nm, a, b in eras:
            print(f"══ {K.sym} {nm} · من 15:50 إلى الإغلاق في أيّام الشراء: صاعد {last_minutes(K, 'calm', a, b)} · هابط {last_minutes(K, 'panic', a, b)}")
            for md, mn in (("calm", "صاعد"), ("panic", "هابط")):
                print(f"   {mn}: {edge(K, md, a, b)}")
    for nm, a, b in eras:
        print(f"── {nm}")
        for b0 in (200, 400, 866.7, 1000, 5000):
            y = L.say("المزاد", b0, sim(b0, U, a, b))
            if b0 in (200, 1000):
                print("      سنةً بسنة (العائد والرابحةُ من الصفقات):", y)
        for b0 in (200, 1000):
            L.say("QQQ وحده", b0, sim(b0, U[:1], a, b)); L.say("الصاعدُ وحده", b0, sim(b0, U, a, b, panic=False)); L.say("الهابطُ وحده", b0, sim(b0, U, a, b, calm=False))
            L.say("1$ أدنى للعمولة", b0, sim(b0, U, a, b, mn=1.0)); L.say("بلا مزاد (15:55)", b0, L.sim(b0, U, a, b))
        for dep in (50, 100, 200, 500):                               # المالك 2026-12-21: «الهدفُ مالٌ لا محدود» — وما يصنعه إيداعٌ شهريٌّ مع القاعدة نفسِها
            E, T, ds = sim(200, U, a, b, dep=dep); put = 200 + dep * (len({x[:7] for x in ds}) - 1)
            print(f"      200$ ومعها {dep}$ كلَّ شهر: أُودع {put:,.0f}$ ⇐ {E[-1]:,.0f}$ (×{E[-1] / put:.1f})")
