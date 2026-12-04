#!/usr/bin/env python3
"""كاشفُ تسليم D905–D908 على الخادم — قارئٌ: لا يكتب في القاعدة ولا في مخزن صقر، ولا يرسل بريداً.
(طلبُ شعارٍ صورةً يرسمه التطبيقُ ويخبّئه كما يطلبه أيُّ زائر — هذا وحده.)

    docker exec sp_backend python /app/scripts/audit/deliver_d908_probe.py

  ١ ‏D908 الأساسُ أوّلاً: كم شركةً سعوديةً لها جودةٌ ماليةٌ وكم تجتاز حدَّ الخوارزمية (60) والممتازة (80)
  ٢ ‏D908 المسحُ الأخير لكلّ سوق: هل يحمل الخوارزمية، وتوزيعُ درجاتها، وما يصلح للدخول الآليّ، وبابُ الأساس في سطره — وأعلى خمس فرص
  ٣ ‏D906 الشعارُ صورة: ‏/market/logo/{رمز}?fmt=png ‏image/png ‏96×96 لسهمٍ سعوديٍّ وأمريكيّ
  ٤ ‏D905 رأسُ الرسالة: شعارُ التطبيق من موقعه يُجلب صورةً (‏PUBLIC_URL/icons/icon-192.png)
  ٥ حالُ صقر في السوقين: يعمل؟ آليّ؟ مراكزُه وقراراتُه (وما رفضته الخوارزمية) — قراءة
"""
import asyncio
import io
import sys
import urllib.request
from collections import Counter

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def get(url: str, timeout: float = 60.0) -> tuple[int, str, bytes]:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "sp-probe"}), timeout=timeout) as r:
            return r.status, r.headers.get("content-type", ""), r.read()
    except Exception as e:                                        # noqa: BLE001
        return getattr(e, "code", 0) or 0, type(e).__name__, b""


async def main():
    from app.services import chart_scan as CS
    from app.services import saqr_algo as AL

    # ١ الأساس
    fins = CS.fin_scores()
    n60 = sum(v >= AL.FIN_MIN for v in fins.values())
    n80 = sum(v >= CS.FIN_EXCELLENT for v in fins.values())
    say(bool(fins), "١ الجودةُ الماليةُ للشركات السعودية من الفرز", f"لها درجة {len(fins)} · ≥ {AL.FIN_MIN}: {n60} · ≥ {CS.FIN_EXCELLENT}: {n80}")

    # ٢ المسح
    for m in ("sa", "us"):
        d = CS.load(m) or {}
        items = d.get("items") or []
        grades = Counter((x.get("algo") or {}).get("grade") or "—" for x in items)
        auto = [x for x in items if (x.get("algo") or {}).get("auto")]
        with_algo = sum(1 for x in items if x.get("algo"))
        job = CS._JOB.get(m) or {}
        say(bool(d) and (not items or with_algo == len(items)),
            f"٢ {m}: المسحُ الأخير يحمل الخوارزمية في كلّ فرصة",
            f"عند {d.get('at')} · قرأ {d.get('read')} · فرص {len(items)} · بالخوارزمية {with_algo} · الدرجات {dict(grades)} · "
            f"للدخول الآليّ {len(auto)} · الأساس {d.get('fund')} · يعمل الآن: {job.get('on')} {job.get('msg') or ''}")
        for x in items[:5]:
            a = x.get("algo") or {}
            print(f"    {x.get('symbol')} {x.get('setup')} · جودة {x.get('quality')} · {a.get('grade_ar', '—')} {a.get('agree', '')}/3"
                  + (f" · أساس {x['fund']:.0f}" if isinstance(x.get("fund"), (int, float)) else "")
                  + " · " + " | ".join(f"{v['name']}: {v['v']}" for v in a.get("votes") or []))

    # ٣ الشعارُ صورة
    try:
        from PIL import Image
    except Exception:                                             # noqa: BLE001
        Image = None
    for sym in ("2222.SR", "AAPL"):
        st, ct, body = get(f"http://localhost:8000/api/v1/market/logo/{sym}?fmt=png", 90)
        size = None
        if Image and body:
            try:
                size = Image.open(io.BytesIO(body)).size
            except Exception:                                     # noqa: BLE001
                size = None
        say(st == 200 and ct.startswith("image/png") and size == (96, 96), f"٣ شعارُ {sym} صورةٌ يقرؤها Scriptable", f"{st} · {ct} · {size} · {len(body)} بايت")

    # ٤ رأسُ الرسالة
    from app.services import mailer
    logo = mailer._logo()
    _s, _t, html = mailer.verify_message("https://example.invalid/verify?token=x")
    st, ct, body = get(logo, 30)
    say(f'<img src="{logo}"' in html and st == 200 and ct.startswith("image/png") and len(body) > 500,
        "٤ رأسُ الرسالة شعارُ التطبيق من موقعه — يُجلب صورةً", f"{logo} · {st} · {ct} · {len(body)} بايت")

    # ٥ حالُ صقر في السوقين (قراءة)
    from app.services import saqr_trader as SQ
    for m in ("us", "sa"):
        try:
            st = SQ.load(m)
        except Exception as e:                                    # noqa: BLE001
            print(f"    {m}: تعذّرت قراءةُ الدفتر — {type(e).__name__}")
            continue
        c = SQ.cfg(st)
        sig = st.get("signals") or []
        algo_no = sum(1 for x in sig if "الخوارزمية" in str(x.get("why") or "") and x.get("verdict") == "refused")
        print(f"    {m}: يعمل {st.get('on')} · آليّ {c.get('auto')} · مراكز {len(st.get('positions') or [])} · قراراتٌ {len(sig)} "
              f"(رفضتها الخوارزمية {algo_no}) · آخرُ صيد {(st.get('hunt_meta') or st.get('scan_meta') or {}).get('at')}")
        print(f"       بدأ {st.get('started')} · دورات {st.get('cycles')} · آخرُ دورة {st.get('last_cycle')} · آخرُ فحص {st.get('last_check')} · "
              f"آخرُ مسح {st.get('last_scan')} · الجلسة {(st.get('session') or {}).get('label')}")
        print(f"       البوّابات: {st.get('gates')}")
        reg = st.get("regime") or {}
        print(f"       السوقُ العامّ: {reg.get('verdict')} · إغلاق {reg.get('close')} · 50={reg.get('sma50')} · 200={reg.get('sma200')} · اليوم {reg.get('chg')}")
        for x in (st.get("log") or [])[:6]:
            print(f"       سجلّ {x.get('at')} [{x.get('kind')}] {str(x.get('text'))[:140]}")

    print(f"\nالخلاصة: {'سليم ✔' if not bad else f'{bad} ملاحظة ✘'}")


asyncio.run(main())
