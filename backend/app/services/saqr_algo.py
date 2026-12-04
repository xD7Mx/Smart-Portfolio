"""خوارزميةُ صقر — جودةُ الفرصة بثلاثة مؤشّراتٍ متّفقة على الرسم (‏D908 · بأمر المالك 2026-12-03).

قال المالك: «التداولُ الآليّ يكون تداولاً خوارزمياً قوياً… أوّلاً تحليلٌ أساسيّ ثمّ تحليلٌ فنيّ، ويعتمد على تحليل الشارت لجميع الأسهم الأمريكي
والسعودي وشارتِ العقود أيضاً: مؤشّرُ دحم، بالإضافة لمؤشّر ستوكاستيك RSI المدمج، بالإضافة إلى مؤشّر RSI المدمج مع الدايفرجنس — وهكذا نتفوّق
في (جودة الفرصة) وليس (فرصة الجودة)»، و«بتصميم تطبيقنا… للسعوديّ وأيضاً للأمريكيّ».

فالخوارزميةُ مراحلُ، كلٌّ منها بابٌ لا يُتجاوز، بحساب الرسم نفسِه الذي يراه المالك في التطبيق (‏chart_tech — ترجمةُ ‏d7m.ts وrsiTrend.ts):
  ١ الأساسُ أوّلاً — السعوديّ: الجودةُ الماليةُ من صفحة الشركة (‏finance_score) لا تقلّ عن ‏FIN_MIN؛ والأمريكيّ: مجالُ صقر الذي اجتاز الأساس
     (‏saqr_universe: لا شطبَ ولا ضيقَ ماليّ ولا خسارةً محترقة ولا دينَ مفرط ولا صندوقَ مرفوع).
  ٢ الرسمُ بثلاثة مؤشّرات — كلٌّ يصوّت لجهة الفرصة (يوافق) أو عليها (يعاكس) أو يحايد، وما لا شموعَ له «غيرُ متوفّر»:
       دحم: الفرصةُ من مناطقه الثلاث بلوحتي الاتجاه والسيولة (‏read · ‏anticipate).
       ستوكاستيك RSI ‏(3·3·14·14): توقيتُ الدخول يومياً — والأسبوعيُّ لا ينقلب ضدّه.
       ‏RSI ‏20 مع التباعد: التباعدُ المنتظم، وكسرُ خطوط ترند RSI، وعبورُ 50، ونطاقُ الاتجاه.
     ⇐ الاتّفاق: «اكتمال» (الثلاثة) · «قويّة» (دحم وآخرُ بلا معارض) · «ناقصة» · «متعارضة» (مؤشّرٌ يعاكس) — ويُعدَّل به رقمُ الجودة.
  ٣ شارتُ العقد (الأمريكيّ): ستوكاستيك RSI وRSI والتباعدُ على سعر العقد نفسِه — لا يُشترى عقدٌ قفز سعرُه إلى تشبّعٍ ينقلب.
  ٤ ثمّ ما كان قبلها: شواهدُ صقر الثمانية وقراءتُه الأخيرة ونسبةُ النجاح وبوّاباتُ المخاطرة — والدخولُ الآليُّ لا يكون إلا باتّفاق «اكتمال» أو «قويّة».
  ٥ الخروج: انقلابُ الخوارزمية على المركز (مؤشّران من الثلاثة يعاكسانه بإغلاقٍ يوميّ) إشارةُ خروج — مع الوقف والهدف والأجل كما كانت.
لا رقمَ إلا من الشموع."""
from __future__ import annotations

from app.services import chart_tech as T

FIN_MIN = 60                  # الأساسُ السعوديّ: «جيّدةٌ» فأعلى في الجودة المالية (والممتازةُ ‏≥ 80 شرطُ الانعكاس المتوقَّع منذ ‏D845)
K_OS, K_OB = 20, 80           # حدّا ستوكاستيك RSI كتريدنق فيو
BREAK_RECENT = 10             # كسرُ خطّ ترند RSI في آخر عشر شموع يُعدّ حاضراً
CROSS_RECENT = 5              # وعبورُ 50 في آخر خمس
CONTRACT_MIN = 34             # أقلُّ شموعٍ يُقرأ بها ستوكاستيك RSI (‏14 + 14 + 3 + 3)
NAMES = {"d7m": "دحم", "stoch": "ستوكاستيك RSI", "rsi": "RSI والتباعد"}
GRADES = {"full": "اكتمال", "strong": "قويّة", "weak": "ناقصة", "against": "متعارضة"}
VOTE_AR = {"agree": "يوافق", "oppose": "يعاكس", "neutral": "محايد", "na": "غيرُ متوفّر"}
ADJ = {"full": 8, "strong": 3, "weak": -5, "against": -12}
AUTO_OK = ("full", "strong")
MOMENTUM = ("اختراقُ المقاومة", "كسرُ الدعم")


def _v(key: str, v: str, say: str) -> dict:
    return {"key": key, "name": NAMES.get(key, key), "v": v, "say": say}


def _cross(k, d, k1, d1) -> int:
    """+1 تقاطعٌ صاعد لـK فوق D في الشمعة الأخيرة · −1 هابط · 0 لا تقاطع."""
    if None in (k, d, k1, d1):
        return 0
    return 1 if k > d and k1 <= d1 else -1 if k < d and k1 >= d1 else 0


# ── ١ دحم ─────────────────────────────────────────────────────────────────────────────────────────
def d7m_vote(rd: dict | None, side: str) -> dict:
    if not rd or not rd.get("setup"):
        return _v("d7m", "neutral", "دحم بلا فرصةٍ مكتملةٍ الآن")
    if rd.get("side", "long") != side:
        return _v("d7m", "oppose", f"دحم يقرأ «{rd['setup']}» — عكسَ الجهة")
    tr, lq = rd.get("trend") or {}, rd.get("liq") or {}
    bits = [rd["setup"] + (f" من {rd['zone']}" if rd.get("zone") and rd["zone"] not in rd["setup"] else "")]
    if tr.get("word"):
        bits.append(f"الاتجاه {tr['word']}")
    if lq.get("word"):
        bits.append(f"السيولة {lq['word']}")
    return _v("d7m", "agree", " · ".join(bits))


# ── ٢ ستوكاستيك RSI ──────────────────────────────────────────────────────────────────────────────
def stoch_vote(D: dict, W: dict | None, side: str, setup: str | None = None) -> dict:
    """توقيتُ الدخول: للارتداد والاستمرار تشبّعٌ بيعيٌّ أو تقاطعٌ صاعدٌ من القاع أو صعودٌ تحت 50 (ومرآتُها للبيع)، وللاختراق زخمٌ فوق 50؛
    ويعاكس: تشبّعٌ شرائيٌّ ينقلب (ومرآتُه)، أو أسبوعيٌّ ينقلب من طرفه ضدّ الجهة."""
    k, d, k1, d1 = D.get("k"), D.get("d"), D.get("k1"), D.get("d1")
    if k is None or d is None:
        return _v("stoch", "na", "ستوكاستيك RSI غيرُ متوفّر — شموعٌ قليلة")
    lng = side == "long"
    x = _cross(k, d, k1, d1)
    W = W or {}
    wk, wd = W.get("k"), W.get("d")
    w_turn = wk is not None and wd is not None and ((lng and wk > 85 and wk < wd) or (not lng and wk < 15 and wk > wd))
    if setup in MOMENTUM:
        agree = (k >= 50 and k >= d) if lng else (k <= 50 and k <= d)
        oppose = (x == -1 and (k1 or 0) > K_OB) if lng else (x == 1 and (k1 if k1 is not None else 100) < K_OS)
        why_a = f"زخمٌ {'صاعد' if lng else 'هابط'}: K ‎{k:.0f} {'فوق' if lng else 'تحت'} D"
    else:
        if lng:
            agree = k < K_OS or (x == 1 and (k1 or 0) < 35) or (k > d and k < 50 and k1 is not None and k > k1)
            oppose = k > K_OB and (k < d or x == -1)
        else:
            agree = k > K_OB or (x == -1 and (k1 or 0) > 65) or (k < d and k > 50 and k1 is not None and k < k1)
            oppose = k < K_OS and (k > d or x == 1)
        why_a = (f"تشبّعٌ {'بيعيّ' if lng else 'شرائيّ'} K ‎{k:.0f}" if (k < K_OS if lng else k > K_OB)
                 else f"تقاطعٌ {'صاعد' if lng else 'هابط'} من ‎{k1:.0f}" if x == (1 if lng else -1) and k1 is not None
                 else f"K ‎{k:.0f} {'يصعد' if lng else 'يهبط'} {'تحت' if lng else 'فوق'} 50")
    if oppose or w_turn:
        why = (f"الأسبوعيّ ‎{wk:.0f} ينقلب من {'القمّة' if lng else 'القاع'}" if w_turn and not oppose
               else f"تشبّعٌ {'شرائيّ' if lng else 'بيعيّ'} ينقلب: K ‎{k:.0f}")
        return _v("stoch", "oppose", why)
    if agree:
        wk_ok = wk is not None and ((wk < K_OB and (wd is None or wk >= wd)) if lng else (wk > K_OS and (wd is None or wk <= wd)))
        return _v("stoch", "agree", why_a + (" · والأسبوعيّ معه" if wk_ok else ""))
    return _v("stoch", "neutral", f"K ‎{k:.0f} — بلا توقيتٍ بعد")


# ── ٣ RSI ‏20 والتباعد ─────────────────────────────────────────────────────────────────────────────
def rsi_vote(bars: list[dict], side: str, length: int = T.RSI_LEN) -> dict:
    """شواهدُ RSI للجهة وعليها: التباعدُ المنتظم الحاضر، وآخرُ كسرٍ لخطّ ترند RSI، وعبورُ 50 بميلٍ معه، والطرفان (فوق 70 يهبط · تحت 30 يصعد)،
    ونطاقُ الاتجاه (يرتدّ فوق 40 في الصعود · يرتدّ تحت 60 في الهبوط) ⇐ الصافي يوافق أو يعاكس أو يحايد."""
    if len(bars) < length + 3 * T.DIV_PP:
        return _v("rsi", "na", "RSI غيرُ متوفّر — شموعٌ قليلة")
    r = T.rsi([b["close"] for b in bars], length)
    n, last = len(r), r[-1]
    if last is None or r[-4] is None:
        return _v("rsi", "na", "RSI غيرُ متوفّر")
    slope = last - r[-4]
    bull: list[str] = []
    bear: list[str] = []
    dv = T.recent_divergence(bars) if length == T.RSI_LEN else _recent_div(bars, length)
    if dv:
        (bull if dv["kind"] == "bull" else bear).append(f"تباعدٌ {'إيجابيّ' if dv['kind'] == 'bull' else 'سلبيّ'} ‎({dv['r1']:.0f} ← {dv['r2']:.0f})")
    brs = [b for b in T.rsi_breaks(r) if n - 1 - b["index"] <= BREAK_RECENT]
    if brs:
        (bull if brs[-1]["up"] else bear).append("كسرَ RSI خطَّ " + ("مقاومته صعوداً" if brs[-1]["up"] else "دعمه هبوطاً"))
    win = [(r[i - 1], r[i]) for i in range(max(1, n - CROSS_RECENT), n) if r[i - 1] is not None and r[i] is not None]
    if slope > 0 and any(a < 50 <= b for a, b in win):
        bull.append("عبر 50 صعوداً")
    if slope < 0 and any(a > 50 >= b for a, b in win):
        bear.append("عبر 50 هبوطاً")
    if last > 70 and slope < 0:
        bear.append(f"فوق 70 ويهبط ‎({last:.0f})")
    if last < 30 and slope > 0:
        bull.append(f"تحت 30 ويصعد ‎({last:.0f})")
    tail = [x for x in r[-10:] if x is not None]
    if tail and 40 <= last <= 60 and slope > 0 and min(tail) >= 38:
        bull.append("يرتدّ في نطاق الصعود فوق 40")
    if tail and 40 <= last <= 60 and slope < 0 and max(tail) <= 62:
        bear.append("يرتدّ في نطاق الهبوط تحت 60")
    pro, con = (bull, bear) if side == "long" else (bear, bull)
    net = len(pro) - len(con)
    if net > 0:
        return _v("rsi", "agree", f"RSI ‎{last:.0f}: " + " · ".join(pro))
    if net < 0:
        return _v("rsi", "oppose", f"RSI ‎{last:.0f}: " + " · ".join(con))
    return _v("rsi", "neutral", f"RSI ‎{last:.0f}" + (f": {' · '.join(pro + con)}" if pro or con else " — بلا شاهد"))


def _recent_div(bars: list[dict], length: int) -> dict | None:
    n = len(bars)
    live = [d for d in T.rsi_divergences(bars, length) if n - 1 - d["i2"] <= T.DIV_RECENT + T.DIV_PP]
    return live[-1] if live else None


# ── الاتّفاق ──────────────────────────────────────────────────────────────────────────────────────
def grade_of(votes: list[dict]) -> str:
    ag = sum(v["v"] == "agree" for v in votes)
    op = sum(v["v"] == "oppose" for v in votes)
    if ag == 3:
        return "full"
    if op:
        return "against"
    return "strong" if votes[0]["v"] == "agree" and ag >= 2 else "weak"


def evaluate(bars: list[dict], saudi: bool = False, rd: dict | None = None, side: str | None = None) -> dict | None:
    """الخوارزميةُ على شموع سهمٍ يومية ⇐ ‏{side, votes[3], agree, oppose, grade, grade_ar, adj, auto} — أو None إن قلّت الشموع.
    ‏rd قراءةُ دحم إن قُرئت (‏chart_tech.read/anticipate) فلا تُعاد، و‏side جهةٌ بعينها (للمركز القائم)."""
    bars = T.clean(bars)
    D = T.frame(bars)
    if not D:
        return None
    W = T.frame(T.weekly(bars, saudi)) if len(bars) >= 160 else None
    if rd is None:
        rd = T.read(bars, saudi=saudi, longs_only=saudi)
    side = side or (rd or {}).get("side") or "long"
    votes = [d7m_vote(rd, side), stoch_vote(D, W, side, (rd or {}).get("setup")), rsi_vote(bars, side)]
    g = grade_of(votes)
    return {"side": side, "votes": votes, "agree": sum(v["v"] == "agree" for v in votes), "oppose": sum(v["v"] == "oppose" for v in votes),
            "grade": g, "grade_ar": GRADES[g], "adj": ADJ[g], "auto": g in AUTO_OK}


def compact(a: dict | None) -> dict | None:
    """ما يُحفظ مع الفرصة ويُعرض: الدرجةُ وأصواتُ المؤشّرات الثلاثة بسطرها."""
    if not a:
        return None
    return {"grade": a["grade"], "grade_ar": a["grade_ar"], "agree": a["agree"], "oppose": a["oppose"], "auto": a["auto"],
            "votes": [{"key": v["key"], "name": v["name"], "v": v["v"], "say": v["say"]} for v in a["votes"]]}


def line(a: dict | None) -> str:
    """سطرُ الخوارزمية في مبرّر الصفقة وقراراتِ صقر."""
    if not a:
        return "الخوارزمية: غيرُ متوفّرة — لا شموعَ كافية."
    return (f"الخوارزمية «{a['grade_ar']}» ({a['agree']} من 3): "
            + " — ".join(f"{v['name']} {VOTE_AR[v['v']]}: {v['say']}" for v in a["votes"]) + ".")


def gate(a: dict | None) -> str | None:
    """بابُ الدخول الآليّ: «اكتمال» أو «قويّة» وحدهما — وإلا سببُ الرفض بجملة."""
    if not a:
        return "الخوارزمية غيرُ متوفّرة — لا دخولَ آليّاً بلا رسم"
    if a["auto"]:
        return None
    if a["grade"] == "against":
        bad = [v for v in a["votes"] if v["v"] == "oppose"]
        return f"الخوارزمية «متعارضة»: {bad[0]['name']} يعاكس — {bad[0]['say']}" if bad else "الخوارزمية «متعارضة»"
    return f"الخوارزمية «{a['grade_ar']}» ({a['agree']}/3) — جودةُ الفرصة لا تكفي لدخولٍ آليّ"


def fund_gate(v) -> str | None:
    """بابُ الأساس للدخول الآليّ في السعوديّ: الجودةُ الماليةُ من صفحة الشركة لا تقلّ عن ‏FIN_MIN — وما لا درجةَ له لا يُعدّ مجتازاً."""
    if not isinstance(v, (int, float)):
        return "الجودةُ الماليةُ غيرُ متوفّرة — لا دخولَ آليّاً قبل التحليل الأساسيّ"
    if v < FIN_MIN:
        return f"الجودةُ الماليةُ {v:.0f}/100 دون حدّ الخوارزمية {FIN_MIN} — الأساسُ أوّلاً"
    return None


def flipped(a: dict | None) -> str | None:
    """إشارةُ خروجٍ لمركزٍ قائم: مؤشّران من الثلاثة يعاكسان جهتَه — وإلا None."""
    if not a or a["oppose"] < 2:
        return None
    return " · ".join(f"{v['name']}: {v['say']}" for v in a["votes"] if v["v"] == "oppose")


# ── ٣ شارتُ العقد ─────────────────────────────────────────────────────────────────────────────────
def contract_vote(bars: list[dict], frame: str = "يوميّ", momentum: bool = False) -> dict:
    """العقدُ يُشترى دائماً (شراءُ خيار شراءٍ أو خيار بيع) فقراءتُه قراءةُ شراءٍ على سعره نفسِه:
      يعاكس: مطاردةُ قفزة (صعد 50٪ فأكثر عن قاع عشرين شمعة وما زال في أعلى مداه — إلا لفرصة اختراقٍ يصعد فيها العقدُ بطبعه) · بعيدٌ فوق متوسّط 20
             (‏×1.35) · تشبّعٌ شرائيٌّ ينقلب · تباعدٌ سلبيّ.
      يوافق (في نصف مداه الأدنى وحده): تباعدٌ إيجابيّ · ثلثُ مداه الأدنى وستوكاستيك RSI يتّجه صعوداً · تشبّعٌ بيعيّ.
    (قِيس على عيّنة: ستوكاستيك RSI وحده يهبط إلى قاعه بعد شمعتين من انقلاب القفزة، وتباعدٌ إيجابيٌّ قبلها يبقى «حاضراً» بعد أن أدّى —
    فيُقرأ موضعُ السعر من مداه معهما لا وحدهما.)
    وما قلّت شموعُه «غيرُ متوفّر» لا يُحسب له ولا عليه."""
    bars = T.clean(bars)
    na = lambda why: {"key": "contract", "name": "شارتُ العقد", "v": "na", "say": f"شارتُ العقد غيرُ متوفّر — {why}", "frame": frame}   # noqa: E731
    if len(bars) < CONTRACT_MIN:
        return na(f"{len(bars)} شمعة")
    c = [b["close"] for b in bars]
    i = len(c) - 1
    k, d = T.stoch_rsi(c)
    kk, dd = k[i], d[i]
    x = _cross(kk, dd, k[i - 1], d[i - 1])
    e20 = T.ema(c, 20)[i]
    hi, lo = max(c[-20:]), min(c[-20:])
    pos = (c[i] - lo) / (hi - lo) if hi > lo else 0.5
    run = c[i] / lo - 1 if lo > 0 else 0.0
    dv = _recent_div(bars, 14)
    if kk is None and dv is None and hi <= lo:
        return na("سعرُه بلا حركةٍ كافية")
    why_no = (f"تباعدٌ سلبيٌّ على سعر العقد ‎({dv['r1']:.0f} ← {dv['r2']:.0f})" if dv and dv["kind"] == "bear"
              else f"مطاردةُ قفزة: صعد سعرُ العقد ‎{run * 100:.0f}٪ عن قاعه في عشرين شمعة وهو في أعلى مداه" if run >= 0.5 and pos > 0.6 and not momentum
              else f"سعرُ العقد بعيدٌ فوق متوسّط 20 ‎(×{c[i] / e20:.2f})" if e20 and c[i] > e20 * 1.35
              else f"سعرُ العقد في تشبّعٍ شرائيٍّ ينقلب (K ‎{kk:.0f})" if kk is not None and dd is not None and kk > 85 and (kk < dd or x == -1)
              else None)
    if why_no:
        return {"key": "contract", "name": "شارتُ العقد", "v": "oppose", "say": f"{why_no} — {frame}", "frame": frame}
    rising = kk is not None and dd is not None and (x == 1 or kk > dd)
    why_ok = None if pos > 0.5 else (
        f"تباعدٌ إيجابيٌّ على سعر العقد ‎({dv['r1']:.0f} ← {dv['r2']:.0f})" if dv and dv["kind"] == "bull"
        else f"سعرُ العقد في ثلث مداه الأدنى ويتّجه صعوداً (K ‎{kk:.0f})" if pos <= 0.35 and rising
        else f"سعرُ العقد في تشبّعٍ بيعيّ (K ‎{kk:.0f})" if kk is not None and kk < 20
        else None)
    if why_ok:
        return {"key": "contract", "name": "شارتُ العقد", "v": "agree", "say": f"{why_ok} — {frame}", "frame": frame}
    return {"key": "contract", "name": "شارتُ العقد", "v": "neutral", "frame": frame,
            "say": f"سعرُ العقد في {'أعلى' if pos > 0.66 else 'منتصف' if pos > 0.33 else 'أدنى'} مداه" + (f" (K ‎{kk:.0f})" if kk is not None else "") + f" — {frame}"}


async def contract_chart(contract: str, momentum: bool = False) -> dict:
    """شارتُ العقد من مصدر الرسم نفسِه: اليوميُّ إن كفى، وإلا الساعةُ (عمرُ العقد قصير) — مخبّأٌ ساعة."""
    import asyncio

    from app.services import cache
    from app.services.market_data import market_service as M
    ck = f"saqr:algo:k:{contract}:{int(momentum)}"
    hit = cache.get(ck)
    if hit is not None:
        return hit
    out = None
    for tf, word in (("1d", "يوميّ"), ("1h", "ساعة")):
        try:
            bars = await asyncio.wait_for(M.get_bars(contract, tf), 20) or []
        except Exception:                                         # noqa: BLE001
            bars = []
        out = contract_vote(bars, word, momentum)
        if out["v"] != "na":
            break
    cache.set(ck, out, 3600)
    return out


async def of_symbol(sym: str, market: str, side: str | None = None) -> dict | None:
    """الخوارزميةُ لسهمٍ بعينه الآن (لمراجعة المراكز): شموعُه اليومية من مصدر المسح نفسِه — مخبّأةٌ ستّ ساعات."""
    import asyncio

    from app.services import cache
    from app.services import chart_scan as CS
    ck = f"saqr:algo:{market}:{sym}:{side or ''}"
    hit = cache.get(ck)
    if hit is not None:
        return hit or None
    try:
        bars = await asyncio.wait_for(CS.daily(sym.replace(".SR", ""), market), 30)
    except Exception:                                             # noqa: BLE001
        bars = []
    a = evaluate(bars, saudi=market == "sa", side=side) if len(bars) >= 60 else None
    cache.set(ck, compact(a) or {}, 6 * 3600)
    return compact(a)
