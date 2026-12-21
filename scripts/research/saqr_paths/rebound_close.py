"""‏D1098 · القاعدةُ المجمَّدة نفسُها (‏rebound_live.py) بسؤالٍ واحد: هل يختلف التنفيذُ في مزاد الإغلاق عن التنفيذ قبله بخمس دقائق؟

لمَ يُسأل (2026-12-21): امتحانُ 2006–2016 بأسعار 15:50 أضعفُ من قياس الإغلاقات اليومية للسنوات نفسِها، والفرقُ كلُّه في الدقائق الأخيرة — ولها سببٌ منشور:
الصناديقُ ذاتُ الرافعة تعيد توازنَها آخرَ اليوم في اتّجاه يومها (‏Cheng & Madhavan 2009)، وآخرُ نصف ساعةٍ يتبع أوّلَها (‏Gao, Han, Li & Zhou 2018). فمن يشتري يومَ
الهبوط ويبيع يومَ الصعود يربح من الانتظار إلى المزاد. الإشارةُ في الحالين من سعر 15:50، والمزادُ آخرُ شمعةٍ في اليوم. يُشغَّل على الخادم: ‏ibkr_measure rebound_close.py
"""
import numpy as np

import rebound_live as L


def at_close(K):
    """نسخةٌ من المؤشّر ينفَّذ فيها بسعر الإغلاق: حركةُ الصندوق إلى التنفيذ هي حركتُه إلى الإغلاق."""
    import copy
    N = copy.copy(K); N.f1 = K.f2.copy(); return N


def last_minutes(K, md, a, b):
    """ما فعلته الدقائقُ العشر الأخيرة على المؤشّر في أيّام الإشارة (شراءً) — نقاطُ أساس."""
    R = [K.c[i] / K.p[i] - 1 for i in range(L.N + 5, len(K.d)) if a <= K.d[i] < b and ((K.up[i] and K.r[i] < L.IN and K.ry[i] < L.IN) if md == "calm" else (not K.up[i] and K.r[i] < L.LO))]
    return f"{len(R)} يوماً · {np.mean(R) * 1e4:+.1f} نقطة أساس (t {L.tstat(R):+.1f})" if len(R) > 5 else f"{len(R)} يوماً"


if __name__ == "__main__":
    U = [L.Index("QQQ", "TQQQ"), L.Index("SPY", "UPRO")]; V = [at_close(K) for K in U]
    eras = [e for e in (("2006–2016", "2000", "2016-12-28"), ("2017–2026", "2016-12-28", "2099"), ("العشرون سنةً كلُّها", "2000", "2099")) if sum(e[1] <= d < e[2] for d in U[0].d[L.N + 5:]) >= 60]
    for K in U:
        for nm, a, b in eras:
            print(f"{K.sym} {nm}: من 15:50 إلى الإغلاق في أيّام الشراء — صاعد {last_minutes(K, 'calm', a, b)} · هابط {last_minutes(K, 'panic', a, b)}")
    for nm, a, b in eras:
        print(f"── {nm}")
        for b0 in (200, 866.7, 1000):
            for tag, W in (("التنفيذُ 15:55", U), ("التنفيذُ في المزاد", V)):
                L.say(tag, b0, L.sim(b0, W, a, b))
        for tag, W in (("الصاعدُ وحده 15:55", U), ("الصاعدُ وحده · المزاد", V)):
            L.say(tag, 200, L.sim(200, W, a, b, panic=False)); L.say(tag, 866.7, L.sim(866.7, W, a, b, panic=False))
        for tag, W in (("الهابطُ وحده 15:55", U), ("الهابطُ وحده · المزاد", V)):
            L.say(tag, 866.7, L.sim(866.7, W, a, b, calm=False))
