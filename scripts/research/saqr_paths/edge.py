"""الميزةُ فوق العشوائيّ (‏D1029): كلُّ مسارٍ يُقارن بالدخول العشوائيّ على العائلة نفسِها والبنيةِ والخروجِ والسنةِ نفسِها.
الخطُّ الأساسيّ = متوسّطُ كلّ الدخولات العشوائية لجهة المسار (شراء/بيع) — عيّنةٌ ضخمةٌ قليلةُ الضجيج.
يُقبل المسارُ إن: ربح في النصفين، وتفوّق على العشوائيّ في النصفين (‏t ≥ 1 على فروق السنين) وفي 60٪ من السنين على الأقل.
ويُطبَّق المعيارُ نفسُه على المسارات الوهمية — فعددُ ما يمرّ منها هو الحظّ."""
import json, os, sys
import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
ax = json.load(open(f"{H}/p2_axes{os.environ.get('TAG', '')}.json"))
rules = [tuple(r) for r in ax["rules"]]; UNIV = ax["univ"]
NY, SP = 22, 2017 - 2005
put = np.array([r[0].startswith("p_") for r in rules])


def load(tag):
    z = np.load(f"{H}/p2_{tag}{os.environ.get('TAG', '')}.npz")
    return z["SUM"], z["WIN"], z["CNT"]


Sp, Wp, Cp = load("placebo")
Cpb = np.broadcast_to(Cp[:, :, :, None, :], Sp.shape)
base = np.zeros((2,) + Sp.shape[1:], np.float32)
for side in (0, 1):
    m = put if side else ~put
    s = Sp[m].sum(0); c = Cpb[m].sum(0)
    base[side] = np.where(c > 0, s / np.maximum(c, 1), np.nan)
del Cpb


def judge(S, C, min_n=30, min_n_sym=20, edge_min=0.02):
    Cb = np.broadcast_to(C[:, :, :, None, :], S.shape)
    out = {}
    with np.errstate(invalid="ignore", divide="ignore"):
        ym = np.where(Cb > 0, S / np.maximum(Cb, 1), np.nan)
        B = np.where(put[:, None, None, None, None], base[1][None], base[0][None])
        ed = ym - B                                                     # الفرقُ عن العشوائيّ سنةً سنة
        w = np.where(np.isfinite(ed), Cb, 0)
        n_is, n_oos = w[..., :SP].sum(-1), w[..., SP:].sum(-1)
        e_is = np.nansum(ed[..., :SP] * w[..., :SP], -1) / np.maximum(n_is, 1)
        e_oos = np.nansum(ed[..., SP:] * w[..., SP:], -1) / np.maximum(n_oos, 1)
        m_is = np.nansum(S[..., :SP], -1) / np.maximum(Cb[..., :SP].sum(-1), 1)
        m_oos = np.nansum(S[..., SP:], -1) / np.maximum(Cb[..., SP:].sum(-1), 1)
        def tst(a):
            k = np.isfinite(a).sum(-1); mu = np.nanmean(a, -1); sd = np.nanstd(a, -1, ddof=1)
            return np.where((k > 2) & (sd > 0), mu / (sd / np.sqrt(np.maximum(k, 1))), 0.0)
        t_is, t_oos = tst(ed[..., :SP]), tst(ed[..., SP:])
        frac = (ed > 0).sum(-1) / np.maximum(np.isfinite(ed).sum(-1), 1)
    nmin = np.full(len(UNIV), min_n); nmin[4:] = min_n_sym
    nmin = nmin[None, :, None, None]
    acc = ((n_is >= nmin) & (n_oos >= nmin) & (m_is > 0.03) & (m_oos > 0.03) & (e_is > edge_min) & (e_oos > edge_min)
           & (t_is >= 1.0) & (t_oos >= 1.0) & (frac >= 0.6))
    strong = acc & (t_is >= 2.0) & (t_oos >= 2.0) & (frac >= 0.7)
    return dict(acc=acc, strong=strong, e_is=e_is, e_oos=e_oos, m_is=m_is, m_oos=m_oos, t_is=t_is, t_oos=t_oos, frac=frac, n_is=n_is, n_oos=n_oos)


jp = judge(Sp, Cp)
print(f"الوهمية: تمرّ {int(jp['acc'].sum()):,} · قويّة {int(jp['strong'].sum()):,}")
del Sp, Wp
Sr, Wr, Cr = load("real")
jr = judge(Sr, Cr)
print(f"الحقيقية: تمرّ {int(jr['acc'].sum()):,} · قويّة {int(jr['strong'].sum()):,}")
np.savez_compressed(f"{H}/edge_real.npz", **{k: v for k, v in jr.items()})
np.savez_compressed(f"{H}/edge_placebo_counts.npz", acc=jp["acc"], strong=jp["strong"])
