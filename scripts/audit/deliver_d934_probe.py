#!/usr/bin/env python3
"""كاشفُ تسليم D934–D936 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً، ولا يمسّ حساباً ولا دفتراً.

    docker exec sp_backend python /app/scripts/audit/deliver_d934_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ ‏D934 · ‏D936 القائمةُ المحمّلة: فرصُ السوق ورأيُ الشركة وتحليلُ محفظته للعضو بمخزنٍ بمفتاحه، وما للمالك مغلق؛ والحدّان معلومان
  ٢ ‏D935 صقرُ الأعضاء: دفاترُهم ومجلّدُها، والنسخُ موصولٌ بدورة صقر السعوديّ
  ٣ الواجهةُ المنشورة: «صقري» وتبويبُ «الفرص» للعضو
"""
import inspect
import os
import re
import sys
import urllib.error
import urllib.request

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def get(u, t=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sp-probe"}), timeout=t) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120].encode()


# ١
try:
    from app.core.tenancy import member_allowed
    from app.api.v1.endpoints import ai as AI
    opened = all(member_allowed(p) for p in ("/api/v1/ai/opportunities", "/api/v1/ai/stock-opinion/2222", "/api/v1/market/saqr-mine",
                                             "/api/v1/ai/evaluation", "/api/v1/ai/risk", "/api/v1/ai/portfolio-insight"))
    closed = not any(member_allowed(p) for p in ("/api/v1/ai/status", "/api/v1/ai/run", "/api/v1/ai/report", "/api/v1/market/saqr",
                                                 "/api/v1/market/saqr/run", "/api/v1/library"))
    from app.services import ai_content as AC
    keyed = "_tp()}ai:eval:" in inspect.getsource(AC.portfolio_evaluation) and "_tp()}ai:risk:" in inspect.getsource(AC.portfolio_risk)
    say(opened and closed and keyed and getattr(AI, "MEMBER_OPINIONS_PER_DAY", None) == 15 and getattr(AC, "MEMBER_PORTFOLIO_AI_PER_DAY", None) == 6,
        "١ ‏D934–D936 القائمةُ: فرصُ السوق ورأيُ الشركة وتحليلُ محفظته (بمخزنٍ بمفتاحه) وصقري للعضو — وما للمالك مغلق",
        f"حدُّ الآراء {getattr(AI, 'MEMBER_OPINIONS_PER_DAY', '؟')} · حدُّ تحليل المحفظة {getattr(AC, 'MEMBER_PORTFOLIO_AI_PER_DAY', '؟')}")
except Exception as e:                                           # noqa: BLE001
    say(False, "١ قراءةُ القائمة", f"{type(e).__name__}: {str(e)[:100]}")

# ٢
try:
    from app.services import saqr_mirror as MR, saqr_sa as SA
    src = inspect.getsource(SA)
    hooked = all(f'_mirror("{f}"' in src for f in ("on_buy", "on_sell", "sync"))
    root = MR._root()
    say(hooked and root == "/app/data", "٢ ‏D935 صقرُ الأعضاء موصولٌ بدورة صقر السعوديّ، ودفاترُهم في مجلّداتهم",
        f"الأعضاءُ بدفاتر: {len(MR.members())} · المجلّد {root}")
except Exception as e:                                           # noqa: BLE001
    say(False, "٢ قراءةُ صقر الأعضاء", f"{type(e).__name__}: {str(e)[:100]}")

# ٣
host = next((h for h in ("sp_nginx", "nginx") if get(f"http://{h}/api/v1/health")[0] == 200), None)
if not host:
    say(False, "٣ nginx يُصاب من داخل الخادم")
else:
    _, idx = get(f"http://{host}/")
    seen, todo = set(), [m.decode() for m in re.findall(rb'(/assets/[^"\']+\.js)', idx)]
    need = {b"saqr-mine-start": False, b"ai-tab-opportunities": False, b"/market/saqr-mine": False}
    while todo and len(seen) < 500 and not all(need.values()):
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        _, js = get(f"http://{host}{a}", 30)
        for k in need:
            need[k] = need[k] or k in js
        for m in re.findall(rb'(?:/assets/|\./)([A-Za-z0-9_.\-]+\.js)', js):
            n = "/assets/" + m.decode()
            if n not in seen:
                todo.append(n)
    say(all(need.values()), "٣ الواجهةُ المنشورة: «صقري» وتبويبُ «الفرص» للعضو", f"{ {k.decode(): v for k, v in need.items()} } · أجزاء {len(seen)}")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
