"""‏D949: صقر يتعلّم من نفسه — من نتائج صفقاته، ويسعى إلى ما لم يُحِط به.

المالك (2026-12-05): «التعلّمُ نوعان: نوعٌ أنا أسقيه به من تطبيقي الشامل، والنوعُ الآخر من صقر — يُحيط بما لم يُحِط به في كلّ شيء —
من أجل التداول الخوارزميّ الآليّ».

قِيس قبلها: صقر يزن شواهدَه بأوزانٍ ثابتة (‏W: يوافق +9 · يتحفّظ −7) لا تتغيّر بما جرى، ولا يحفظ في مركزه حكمَ شواهده يومَ الدخول،
فلا يعرف أيُّها صدق وأيُّها خدع؛ ولا يعرف ما ينقصه عن الأسهم التي يتابعها.

فهنا ثلاثة:
  ١ الدفتر: كلُّ مركزٍ يفتحه صقر يحمل حكمَ كلِّ شاهدٍ ودرجتَه يومَ الدخول (‏stamp)
  ٢ الدروس: من صفقاته المغلقة لكلّ شاهد — حين وافق: كم ربح وبكم، مقابل نسبته العامّة — وسجلُّه في السهم نفسه؛ تدخل قراءتَه الأخيرة لكلّ صفقة
     وجوابَه في تيليجرام. ومن الدروس **وزنٌ متكيّف** لكلّ شاهد: يكبر لمن صدق ويصغر لمن خدع — بين نصف الوزن ومرّةٍ ونصف، ولا يتحرّك قبل
     عشر صفقاتٍ للشاهد (عيّنةٌ أصغرُ ضجيجٌ لا علم)
  ٣ الفجوات: ما ينقص صقراً عن الأسهم التي يتابعها اليوم (فرصُه ومراكزُه) — بلا رأيٍ من تقارير الأبحاث، أو بلا سعرٍ عادل — فيُقدَّم في الطابور
     ما يسدّها: تقاريرُ تلك الشركات تُقرأ قبل غيرها
"""
from __future__ import annotations

MIN_N = 10                         # أقلُّ عددٍ لشاهدٍ قبل أن يتحرّك وزنُه — دونه ضجيج
LO, HI = 0.5, 1.5                  # حدّا الوزن المتكيّف — لا يُلغى شاهدٌ ولا يطغى
TTL = 3600


def stamp(pos: dict, bd: dict | None) -> dict:
    """يحفظ في المركز حكمَ كلِّ شاهدٍ ودرجةَ صقر يومَ الدخول — مادّةُ تعلّمه."""
    if pos is not None and isinstance(bd, dict) and bd.get("members"):
        pos["council0"] = [{"role": m["role"], "v": m["v"]} for m in bd["members"]]
        pos["score0"] = bd.get("score")
    return pos


def _won(c: dict) -> bool:
    return isinstance(c.get("pl"), (int, float)) and c["pl"] > 0


def lessons_of(closed: list[dict]) -> dict:
    """الدروسُ من صفقاتٍ مغلقة — لكلّ شاهدٍ حين وافق وحين تحفّظ: العدد والفوز ومتوسّط العائد، والنسبةُ العامّة."""
    done = [c for c in closed or [] if isinstance(c.get("pl"), (int, float))]
    n = len(done)
    wins = sum(1 for c in done if _won(c))
    base = round(wins / n * 100, 1) if n else None
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None   # noqa: E731
    roles: dict[str, dict] = {}
    for c in done:
        for m in c.get("council0") or []:
            r = roles.setdefault(m["role"], {"ok": [], "warn": []})
            if m.get("v") in ("ok", "warn"):
                r[m["v"]].append(c)
    out_roles = {}
    for role, d in roles.items():
        row = {}
        for v in ("ok", "warn"):
            xs = d[v]
            if xs:
                w = sum(1 for c in xs if _won(c))
                row[v] = {"n": len(xs), "wins": w, "rate": round(w / len(xs) * 100, 1),
                          "avg": avg([c["pl_pct"] for c in xs if isinstance(c.get("pl_pct"), (int, float))])}
        out_roles[role] = row
    by_sym: dict[str, dict] = {}
    for c in done:
        s = by_sym.setdefault(str(c.get("symbol")), {"n": 0, "wins": 0, "pl": []})
        s["n"] += 1
        s["wins"] += int(_won(c))
        if isinstance(c.get("pl_pct"), (int, float)):
            s["pl"].append(c["pl_pct"])
    syms = {k: {"n": v["n"], "wins": v["wins"], "avg": avg(v["pl"])} for k, v in by_sym.items()}
    reasons: dict[str, int] = {}
    for c in done:
        k = str(c.get("reason_ar") or c.get("reason") or "؟")
        reasons[k] = reasons.get(k, 0) + 1
    return {"n": n, "wins": wins, "rate": base, "avg": avg([c["pl_pct"] for c in done if isinstance(c.get("pl_pct"), (int, float))]),
            "roles": out_roles, "symbols": syms, "reasons": reasons}


def factors_of(les: dict) -> dict[str, float]:
    """الوزنُ المتكيّف لكلّ شاهد: نسبةُ فوزه حين وافق إلى النسبة العامّة — بين ‏LO و‏HI، ولا يتحرّك قبل ‏MIN_N صفقة."""
    base = les.get("rate")
    out = {}
    if not base:
        return out
    for role, row in (les.get("roles") or {}).items():
        ok = row.get("ok") or {}
        if ok.get("n", 0) >= MIN_N:
            out[role] = round(max(LO, min(HI, ok["rate"] / base)), 2)
    return out


def lessons(market: str) -> dict:
    """دروسُ صقر في سوقٍ — من دفتره الحاليّ ومن أرشيف تجاربه السابقة فيه؛ مخبّأةٌ ساعة."""
    from app.services import cache
    ck = f"saqr:learn:{market}"
    hit = cache.get(ck)
    if hit is not None:
        return hit
    closed: list[dict] = []
    try:
        from app.services import saqr_trader as SQ
        st = SQ.load(SQ.trial() if market == "us" else market)    # ‏D1107: الدروسُ من محفظة التجارب متى وُجدت — وهي تصل إلى تقاريرَ يقرؤها غيرُ المالك
        closed = list(st.get("closed") or [])
    except Exception:                                             # noqa: BLE001
        pass
    les = lessons_of(closed)
    les["factors"] = factors_of(les)
    cache.set(ck, les, TTL)
    return les


def factors(market: str) -> dict[str, float]:
    try:
        return lessons(market).get("factors") or {}
    except Exception:                                             # noqa: BLE001
        return {}


def text(les: dict, sym: str | None = None) -> list[str]:
    """الدروسُ أسطراً لقراءة صقر — بأرقام دفتره وحده."""
    if not les or not les.get("n"):
        return []
    rows = [f"سجلُّك: {les['n']} صفقةً مغلقة، ربحتَ {les['wins']} ({les['rate']}٪)" + (f" ومتوسّطُ العائد {les['avg']:+.1f}٪" if les.get("avg") is not None else "")]
    for role, row in sorted((les.get("roles") or {}).items(), key=lambda kv: -((kv[1].get("ok") or {}).get("n") or 0)):
        ok, wa = row.get("ok"), row.get("warn")
        parts = []
        if ok:
            parts.append(f"حين وافق ربحتَ {ok['wins']} من {ok['n']} ({ok['rate']}٪)" + (f" بمتوسّط {ok['avg']:+.1f}٪" if ok.get("avg") is not None else ""))
        if wa:
            parts.append(f"وحين تحفّظ {wa['wins']} من {wa['n']} ({wa['rate']}٪)")
        if parts:
            f = (les.get("factors") or {}).get(role)
            rows.append(f"«{role}»: " + "، ".join(parts) + (f" — وزنُه الآن ×{f:g}" if f is not None else ""))
    if sym:
        s = (les.get("symbols") or {}).get(str(sym))
        if s:
            rows.append(f"وفي هذا السهم نفسه: {s['n']} صفقةً، ربحتَ {s['wins']}" + (f" بمتوسّط {s['avg']:+.1f}٪" if s.get("avg") is not None else ""))
    return rows


def gaps(market: str = "sa") -> dict:
    """ما ينقص صقراً عن الأسهم التي يتابعها اليوم (فرصُه ومراكزُه): بلا رأيٍ من تقارير الأبحاث، أو بلا سعرٍ عادل."""
    syms: set[str] = set()
    try:
        from app.services import saqr_council as CN
        syms |= set(CN.opportunities(market).keys())
    except Exception:                                             # noqa: BLE001
        pass
    try:
        from app.services import saqr_trader as SQ
        syms |= {str(p.get("symbol")) for p in SQ.load(SQ.trial() if market == "us" else market).get("positions") or [] if p.get("symbol")}
    except Exception:                                             # noqa: BLE001
        pass
    syms = {s.replace(".SR", "") for s in syms if s}
    no_research, no_fv = [], []
    if market == "sa":
        try:
            from app.services import saqr_research as SR
            cos = SR.current().get("companies") or {}
        except Exception:                                         # noqa: BLE001
            cos = {}
        try:
            from app.services.content_engine import fund_store_load
            fs = fund_store_load() or {}
        except Exception:                                         # noqa: BLE001
            fs = {}
        no_research = sorted(s for s in syms if s not in cos)
        no_fv = sorted(s for s in syms if not isinstance((fs.get(s) or {}).get("fair_value"), (int, float)))
    return {"watching": sorted(syms), "no_research": no_research, "no_fair_value": no_fv}


def prioritize(items: list[dict], want: set[str]) -> list[dict]:
    """طابورُ القراءة: تقاريرُ الشركات التي يجهلها صقر أوّلاً — ثمّ الترتيبُ كما هو."""
    if not want:
        return items
    first = [it for it in items if str(it.get("company") or "") in want]
    return first + [it for it in items if str(it.get("company") or "") not in want]


def brief() -> dict:
    """لجواب تيليجرام: ما تعلّمه صقر من صفقاته، وما ينقصه."""
    out = {}
    for m, name in (("sa", "السوق السعودي"), ("us", "السوق الأمريكي")):
        rows = text(lessons(m))
        if rows:
            out[f"دروسي من صفقاتي — {name}"] = rows
    g = gaps("sa")
    if g["watching"]:
        out["ما أتابعه ولا أعرفه بعد"] = {"بلا رأيٍ من تقارير الأبحاث": g["no_research"], "بلا سعرٍ عادل": g["no_fair_value"]}
    return out
