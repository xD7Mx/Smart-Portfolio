#!/usr/bin/env python3
"""حارسُ D906 (الخادم) — شعاراتُ الويدجت صورٌ يقرؤها Scriptable (المالك 2026-12-04 بصورتين: «تريدنق فيو بأيقوناتٍ… وحقُّنا دون المستوى»).
السبب المقيس: شعاراتُ الشركات عندنا رسومُ SVG (خريطةُ تريدنق فيو في الدليل وبحثُها)، وScriptable لا يقرأ SVG فيرسم دائرةً برقم الرمز.

  ١ رسمُ SVG صورةً بالمتصفّح نفسِه الذي يطبع التقرير: دفعةٌ واحدةٌ (لقطةٌ واحدة) تُقصّ مربّعاتها — ‏96×96 بأرضيةٍ شفّافة،
    والدائرةُ دائرةٌ (زواياها شفّافة)، والرسمُ الفارغُ لا يُعدّ شعاراً
  ٢ ‏png_logos: الرسمُ يُرسم، والصورةُ الأصليةُ يُوحَّد مقاسُها بنسبتها، والغائبُ لا شيء — ثمّ الذاكرةُ: الطلبُ الثاني بلا مصدرٍ ولا متصفّح،
    والغيابُ يُحفظ يوماً، وفشلُ الرسم لا يُحفظ غياباً
  ٣ ‏/market/logo/{رمز}?fmt=png صورةٌ ‏image/png (والغائبُ 404)، وبلا ‏fmt كما كان
  ٤ نقطةُ الويدجت ترسم شعاراتِ ما ستعرضه قبل الردّ بمهلة، وتحمل حالةَ السوق السعوديّ من مصدرها (‏market_state)

    python3 scripts/audit/widget_logo_d906.py
"""
import io
import os
import pathlib
import sys
import tempfile
import time

_SB = tempfile.mkdtemp(prefix="sp_d906_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
if not os.environ.get("CHROME_BIN"):
    for _c in ("/opt/pw-browsers/chromium-1194/chrome-linux/chrome",):
        if os.path.exists(_c):
            os.environ["CHROME_BIN"] = _c
import asyncio  # noqa: E402
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from PIL import Image  # noqa: E402
from app.services import symbol_logo as SL  # noqa: E402
from app.services.saqr_report import chrome_path  # noqa: E402

if not chrome_path():
    print("… لا متصفّحَ في هذه البيئة — لا حكمَ على الرسم")
    sys.exit(0)

SQ = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18"><path fill="#1A3D8E" d="M0 0h18v18H0z"/><path fill="#fff" d="M4 8h10v2H4z"/></svg>'
CI = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18"><circle cx="9" cy="9" r="9" fill="#E4002B"/></svg>'
EMPTY = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18"></svg>'
im = lambda b: Image.open(io.BytesIO(b))  # noqa: E731

# ── ١ الرسمُ دفعةً واحدة
calls = {"chrome": 0}
_exec = asyncio.create_subprocess_exec


async def _count(*a, **k):
    calls["chrome"] += 1
    return await _exec(*a, **k)
asyncio.create_subprocess_exec = _count
t0 = time.time()
out = asyncio.run(SL.rasterize_svgs({"SQ": SQ, "CI": CI, "EMPTY": EMPTY}))
dt = time.time() - t0
sq, ci = (im(out["SQ"]) if "SQ" in out else None), (im(out["CI"]) if "CI" in out else None)
check(calls["chrome"] == 1 and sq and ci and sq.size == (96, 96) and ci.size == (96, 96) and sq.mode == "RGBA"
      and sq.getpixel((48, 46))[:3] == (255, 255, 255) and sq.getpixel((2, 2))[:3] == (26, 61, 142)
      and ci.getpixel((48, 48))[:3] == (228, 0, 43) and ci.getpixel((1, 1))[3] == 0 and "EMPTY" not in out,
      "١ رسومُ SVG صورٌ ‏96×96 بلقطةٍ واحدةٍ من المتصفّح، والدائرةُ بزوايا شفّافة، والرسمُ الفارغُ ليس شعاراً",
      f"متصفّح ×{calls['chrome']} · {dt:.1f}ث · {sorted(out)}")

# ── ٢ png_logos والذاكرة
_buf = io.BytesIO()
Image.new("RGB", (200, 100), (10, 120, 200)).save(_buf, "PNG")
WIDE = _buf.getvalue()
src = {"2222.SR": ("image/svg+xml", CI), "AAPL": ("image/png", WIDE), "XXXX": None}
fetched: list = []


async def fake_fetch(s):
    fetched.append(s)
    return src.get(s)
SL.fetch_logo = fake_fetch
calls["chrome"] = 0
r1 = asyncio.run(SL.png_logos(["2222.SR", "AAPL", "XXXX", "2222.SR"]))
n1, c1 = len(fetched), calls["chrome"]
r2 = asyncio.run(SL.png_logos(["2222.SR", "AAPL", "XXXX"]))
aapl = im(r1["AAPL"]) if r1.get("AAPL") else None
check(r1.get("2222.SR") and im(r1["2222.SR"]).size == (96, 96) and aapl and aapl.size == (96, 96)
      and aapl.getpixel((48, 48))[:3] == (10, 120, 200) and aapl.getpixel((48, 5))[3] == 0 and r1.get("XXXX") is None
      and n1 == 3 and c1 == 1 and len(fetched) == 3 and calls["chrome"] == 1 and r2 == r1,
      "٢ الرسمُ يُرسم والصورةُ يُوحَّد مقاسُها بنسبتها والغائبُ لا شيء — والطلبُ الثاني من الذاكرة بلا مصدرٍ ولا متصفّح",
      f"جلب {n1}→{len(fetched)} · متصفّح {c1}→{calls['chrome']}")
SL.rasterize_svgs = lambda svgs, timeout=45.0: asyncio.sleep(0, result={})   # متصفّحٌ تعذّر
src["1120.SR"] = ("image/svg+xml", SQ)
r3 = asyncio.run(SL.png_logos(["1120.SR"]))
check(r3.get("1120.SR") is None and SL._png_cached("1120.SR") is None and SL._png_cached("XXXX") == "miss",
      "٢ب فشلُ الرسم لا يُحفظ غياباً (يُعاد في الطلب التالي)، والغائبُ حقّاً يُحفظ غيابُه")

# ── ٣ النقطة
from app.api.v1.endpoints import market as MK  # noqa: E402
from fastapi import HTTPException  # noqa: E402


async def fake_png(symbols):
    return {s: (b"\x89PNG-fake" if s == "2222.SR" else None) for s in symbols}
SL.png_logos = fake_png
resp = asyncio.run(MK.symbol_logo("2222.SR", fmt="png"))
try:
    asyncio.run(MK.symbol_logo("XXXX", fmt="png"))
    miss = None
except HTTPException as e:
    miss = e.status_code
check(resp.media_type == "image/png" and resp.body == b"\x89PNG-fake" and miss == 404
      and "max-age" in resp.headers.get("cache-control", ""),
      "٣ ‏/market/logo/{رمز}?fmt=png صورةٌ ‏image/png مخزّنةٌ أسبوعاً، والغائبُ 404", f"{resp.media_type} · {miss}")

# ── ٤ نقطةُ الويدجت
w = (ROOT / "backend/app/api/v1/endpoints/widget.py").read_text(encoding="utf-8")
wl = w[w.index("async def widget_watchlist("):]
check("await asyncio.wait_for(png_logos(" in wl and "timeout=12" in wl and "from app.services.market_state import market_state" in wl
      and '"market": market' in wl and ".endswith(\".SR\")" in wl,
      "٤ نقطةُ القائمة ترسم شعاراتِ ما ستعرضه قبل الردّ بمهلة، وتحمل حالةَ السوق السعوديّ من مصدرها")

sys.exit(fail)
