#!/usr/bin/env python3
"""كاشفُ تسليمٍ للقراءة وحدها — ‏D1162 إلى D1167 على الخادم: الثوابتُ العاملة، والدفاترُ الأربعة، والبوّابةُ متّصلة، والوظائفُ في جدولها. لا يكتب ولا يرسل أمراً."""
import asyncio
import inspect
import sys

sys.path.insert(0, "/app")
from app.scheduler import scheduler as SC                           # noqa: E402
from app.services import broker_cvd as CV                           # noqa: E402
from app.services import broker_drill_idx as BX                     # noqa: E402
from app.services import broker_fast as FA                          # noqa: E402
from app.services import broker_flow as FL                          # noqa: E402
from app.services import broker_hunt as HU                          # noqa: E402
from app.services import broker_ibkr as BK                          # noqa: E402
from app.services import saqr_spread as SS                          # noqa: E402


async def main():
    has = lambda f, s: s in inspect.getsource(f)                    # noqa: E731
    print("الرادار: يُترك الرابحُ بعد", HU.RUN, "حتى تنعكس شموعُ", HU.FRAME, "دقيقة · ينعكس:", has(HU._one, "_turned("))
    print("الدايفرجنس في CVD:", has(CV.first, "hidden(") or has(CV.step, "hidden("), "· بوتُ التدفّق يُباع", FL.SELL_AT)
    print("أوامرُ الامتحان دفعتان:", has(BX._go, "SS.clash("), "· الخطّةُ السريعة تنتظر:", has(FA._send, "SS.clear("), "· انتظارُ", SS.LOOK_S, "ث ×", SS.LOOKS)
    print("بوتان على عقدٍ واحد:", has(CV.step, "HU.free("), has(FL.step, "HU.free("), "· 700 ⇐", HU.free("SPY", "2026-12-28", 700.0))
    snap, err = await BK.snapshot()
    print("البوّابة:", "متّصلة" if snap else f"لا تردّ ({err})", "· تجريبيّ:", (snap or {}).get("paper"), "· أوامرُ معلّقة:", len((snap or {}).get("orders") or []), "· الأساسيّ:", BK.live())
    d = BX.load()
    print("الامتحان:", d["clean"], "من", BX.NEED, "·", len(d["nights"]), "ليالٍ · ينتظر الحسم:", [(r["k"] * 10, r["exp"]) for r in d["rows"] if r["state"] == "held"])
    print("الدفاتر: الرادار", len(HU.load()["rows"]), "· التدفّق", len(FL.load()["rows"]), "· CVD", len(CV.load()["rows"]) + len(CV.load()["pairs"]), "· السريعة", len(FA.load()["rows"]), "رصيدُها", FA.load()["cash"])
    src = inspect.getsource(SC)
    print("الوظائف:", {k: f'id="{k}"' in src for k in ("flow_put", "cvd_day")})


asyncio.run(main())
