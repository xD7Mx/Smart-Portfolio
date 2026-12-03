"""شعاراتُ الرموز غير السعودية بهويّتها الرسمية (‏D743 · المالك 2026-11-15: «الرموزُ لا تظهر صورُها الحقيقية… QQQ يظهر بأيقونته،
وجميعُ شركات السوق الأمريكيّ تظهر بأيقونتها… لا مشوّهةً بدون أيقونات»).

كانت الواجهةُ تطلب شعارَ السهم الأمريكيّ بلاحقة السوق السعوديّ (‏QQQ.SR) فيفشل كلُّ مصدرٍ ويُرسم حرف. وقِيس على الخادم
(‏logo_sources_door): بحثُ رموز تريدنق فيو يسلّم لكلّ رمزٍ هويّةَ شعاره (‏logoid) وملفُّها على خادم شعاراته يعمل للأسهم والصناديق
(‏invesco لـQQQ) والمؤشّرات (‏s-and-p-500) والمعادن والنفط والعملات المشفّرة — 14 من 14. فالسلسلة: تريدنق فيو ← parqet ← FMP،
ويُحفظ ما نجح على القرص ثلاثين يوماً (والفشلُ يوماً) فلا يُطلب الشعارُ مرّتين.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import re
import tempfile
import time

import httpx

_H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"}
_OK_TTL, _MISS_TTL = 30 * 86400, 86400
_ALIAS = {"^GSPC": "SPX", "^IXIC": "IXIC", "^DJI": "DJI", "^NDX": "NDX", "^RUT": "RUT", "^VIX": "VIX", "^FTSE": "UKX",
          "^GDAXI": "DAX", "^N225": "NI225", "BZ=F": "BRN1!", "^TASI.SR": "TASI"}


def tv_text(symbol: str) -> str:
    """رمزُ ياهو ← نصُّ بحث تريدنق فيو: المؤشّراتُ بأسمائها هناك، والعقودُ الآجلةُ بالمستمرّ «1!»، والمشفّرةُ والعملاتُ بلا فاصل."""
    s = str(symbol or "").upper().strip()
    if s in _ALIAS:
        return _ALIAS[s]
    if s.endswith("=F"):
        return s[:-2] + "1!"
    if s.endswith("=X"):
        return s[:-2]
    if re.match(r"^[A-Z0-9]+-(USD|USDT|EUR)$", s):
        return s.replace("-", "")
    return s.lstrip("^")


def _dir() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "logos")
    os.makedirs(d, exist_ok=True)
    return d


def _key(symbol: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", symbol.upper())[:40]


def _cached(symbol: str):
    base = os.path.join(_dir(), _key(symbol))
    try:
        meta = json.load(open(base + ".json", encoding="utf-8"))
    except Exception:                                             # noqa: BLE001
        return None
    if time.time() - meta.get("at", 0) > (_OK_TTL if meta.get("type") else _MISS_TTL):
        return None
    if not meta.get("type"):
        return ("miss", None)
    try:
        return (meta["type"], open(base + ".bin", "rb").read())
    except Exception:                                             # noqa: BLE001
        return None


def _store(symbol: str, ctype: str | None, data: bytes | None) -> None:
    base = os.path.join(_dir(), _key(symbol))
    try:
        if ctype and data:
            open(base + ".bin", "wb").write(data)
        json.dump({"type": ctype, "at": time.time()}, open(base + ".json", "w", encoding="utf-8"))
    except Exception:                                             # noqa: BLE001
        pass


async def _tv_logoid(c: httpx.AsyncClient, text: str, exchange: str = "") -> str | None:
    r = await c.get("https://symbol-search.tradingview.com/symbol_search/v3/",
                    params={"text": text, "hl": "0", "exchange": exchange, "lang": "en", "search_type": "", "domain": "production"})
    if r.status_code != 200:
        return None
    js = r.json()
    items = js.get("symbols", []) if isinstance(js, dict) else js or []
    plain = text.replace("1!", "")
    ranked = sorted(items[:10], key=lambda it: 0 if re.sub(r"<[^>]+>", "", str(it.get("symbol", ""))).upper() in (text, plain) else 1)
    for it in ranked:
        lid = it.get("logoid") or it.get("base-currency-logoid") or (it.get("logo") or {}).get("logoid")
        if lid:
            return lid
    return None


def _sa_logo_by_name(sym: str) -> str | None:
    """شعارُ الشركة السعودية من الدليل: برمزها، أو باسمها الرسميّ إن كان شعارُها في الدليل على رمزٍ آخر (نُقلت بين السوقين)."""
    try:
        from app.data.saudi_directory import SAUDI_DIRECTORY
    except Exception:                                             # noqa: BLE001
        return None
    row = SAUDI_DIRECTORY.get(sym) or {}
    if row.get("logo"):
        return row["logo"]
    nm = (row.get("name") or "").strip()
    if not nm:
        return None
    for s2, v in SAUDI_DIRECTORY.items():
        if s2 != sym and v.get("logo") and (v.get("name") or "").strip() == nm:
            return v["logo"]
    return None


async def fetch_logo(symbol: str) -> tuple[str, bytes] | None:
    """(النوع، البايتات) أو None — من الذاكرة أوّلاً."""
    s = str(symbol or "").upper().strip()
    # ‏D787: للسعوديّ مفتاحُ ذاكرةٍ جديد — قِيس على الخادم أنّ ما خُبّئ قبله لـ1325 و6022 و4328 صورةٌ واحدةٌ بحجمٍ واحد (826 بايتاً): شعارٌ عامٌّ
    # من بحثٍ بلا سوق، يبقى ثلاثين يوماً ويحجب شعارَ الاسم في الدليل
    ck = f"SA2_{s.split('.')[0]}" if re.match(r"^\d{4}(?:\.SR)?$", s) else symbol
    hit = _cached(ck)
    if hit:
        return None if hit[0] == "miss" else hit
    found = None
    # ‏D787: السهمُ السعوديّ (‏1325.SR) يُبحث في «تداول» برمزه؛ وإن لم يُعرف شعارُه فشعارُ الاسم نفسِه في الدليل (المنقولُ بين السوقين:
    # «حديد وطني» شعارُه في الدليل على رمزه القديم 9513 في «نمو» وصار 1325 في الرئيسية)
    sa = re.match(r"^(\d{4})(?:\.SR)?$", s)
    async with httpx.AsyncClient(timeout=10, headers=_H, follow_redirects=True) as c:
        if sa:
            for url in [u for u in (_sa_logo_by_name(sa.group(1)),) if u]:
                try:
                    r = await c.get(url)
                    if r.status_code == 200 and b"<svg" in r.content[:400]:
                        found = ("image/svg+xml", r.content)
                except Exception:                                 # noqa: BLE001
                    pass
        try:
            lid = None if found else await _tv_logoid(c, sa.group(1) if sa else tv_text(s), "TADAWUL" if sa else "")
            if lid and re.match(r"^[A-Za-z0-9/_.-]+$", lid):
                r = await c.get(f"https://s3-symbol-logo.tradingview.com/{lid}.svg")
                if r.status_code == 200 and b"<svg" in r.content[:400]:
                    found = ("image/svg+xml", r.content)
        except Exception:                                         # noqa: BLE001
            found = None
        for url in ([] if found else [f"https://assets.parqet.com/logos/symbol/{sa.group(1) + '.SR' if sa else s}?format=png&size=96",
                                       f"https://financialmodelingprep.com/image-stock/{s}.png"]):
            try:
                r = await c.get(url)
                if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/") and len(r.content) > 200:
                    found = (r.headers["content-type"].split(";")[0], r.content)
                    break
            except Exception:                                     # noqa: BLE001
                continue
    _store(ck, found[0] if found else None, found[1] if found else None)
    return found


# ══ ‏D906: الشعارُ صورةً لا رسماً — لويدجت الآيفون ══════════════════════════════════════════════════════════════
# المالك (2026-12-04) بصورتين: ويدجت تريدنق فيو «بأيقوناتٍ وترتيبٍ جميل»، وويدجتُنا دوائرُ فيها رقمُ الرمز الأوّل. السبب: شعاراتُ
# الشركات عندنا رسومُ SVG (خريطةُ تريدنق فيو في الدليل وبحثُها) — وتطبيقُ Scriptable لا يقرأ SVG فيرسم البديل. فالخادمُ يرسمها صوراً
# (‏PNG ‏96×96 بأرضيةٍ شفّافة) **دفعةً واحدة**: صفحةٌ واحدةٌ بشبكة الشعارات يصوّرها المتصفّحُ نفسُه الذي يطبع التقرير مرّةً، ثمّ
# تُقصّ مربّعاتها — متصفّحٌ واحدٌ لا متصفّحٌ لكلّ شعار (الذاكرةُ 2 ج.ب · ‏D867) — ويُحفظ كلُّ شعارٍ ثلاثين يوماً (والغائبُ يوماً).
# والشعارُ الذي جاء صورةً أصلاً (‏parqet · FMP) يُوحَّد مقاسُه بـPillow ولا يمرّ بالمتصفّح.
PNG_PX = 96
_RASTER = asyncio.Lock()


def _png_key(symbol: str) -> str:
    s = str(symbol or "").upper().strip()
    return "PNG_" + (f"SA2_{s.split('.')[0]}" if re.match(r"^\d{4}(?:\.SR)?$", s) else _key(s))


def _png_cached(symbol: str):
    base = os.path.join(_dir(), _png_key(symbol))
    try:
        meta = json.load(open(base + ".json", encoding="utf-8"))
    except Exception:                                             # noqa: BLE001
        return None
    if time.time() - meta.get("at", 0) > (_OK_TTL if meta.get("ok") else _MISS_TTL):
        return None
    if not meta.get("ok"):
        return "miss"
    try:
        return open(base + ".png", "rb").read()
    except Exception:                                             # noqa: BLE001
        return None


def _png_store(symbol: str, data: bytes | None) -> None:
    base = os.path.join(_dir(), _png_key(symbol))
    try:
        if data:
            open(base + ".png", "wb").write(data)
        json.dump({"ok": bool(data), "at": time.time()}, open(base + ".json", "w", encoding="utf-8"))
    except Exception:                                             # noqa: BLE001
        pass


def _fit(img) -> bytes:
    """صورةٌ ← PNG مربّعٌ ‏PNG_PX بأرضيةٍ شفّافة والشعارُ في وسطه بنسبته."""
    from PIL import Image
    img = img.convert("RGBA")
    img.thumbnail((PNG_PX, PNG_PX), Image.LANCZOS)
    out = Image.new("RGBA", (PNG_PX, PNG_PX), (0, 0, 0, 0))
    out.paste(img, ((PNG_PX - img.width) // 2, (PNG_PX - img.height) // 2), img)
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _raster_bytes(data: bytes) -> bytes | None:
    try:
        from PIL import Image
        return _fit(Image.open(io.BytesIO(data)))
    except Exception:                                             # noqa: BLE001
        return None


async def rasterize_svgs(svgs: dict[str, bytes], timeout: float = 45.0) -> dict[str, bytes]:
    """رسومُ SVG ← صورٌ PNG بلقطةٍ واحدةٍ من المتصفّح (شبكةٌ ثمانيةُ أعمدة)، ثمّ قصُّ كلِّ مربّع. لا متصفّحَ ← لا شيء."""
    if not svgs:
        return {}
    from app.services.saqr_report import chrome_path
    exe = chrome_path()
    if not exe:
        return {}
    keys = list(svgs)
    cols = min(len(keys), 8)
    rows = (len(keys) + cols - 1) // cols
    cells = "".join(f'<img src="data:image/svg+xml;base64,{base64.b64encode(svgs[k]).decode()}">' for k in keys)
    html = ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;background:transparent;overflow:hidden}"
            f".g{{display:grid;grid-template-columns:repeat({cols},{PNG_PX}px);grid-auto-rows:{PNG_PX}px}}"
            f".g img{{width:{PNG_PX}px;height:{PNG_PX}px;display:block;object-fit:contain}}</style></head>"
            f"<body><div class='g'>{cells}</div></body></html>")
    out: dict[str, bytes] = {}
    async with _RASTER:
        with tempfile.TemporaryDirectory() as d:
            src, shot = os.path.join(d, "g.html"), os.path.join(d, "g.png")
            open(src, "w", encoding="utf-8").write(html)
            cmd = [exe, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=1",
                   "--default-background-color=00000000", f"--window-size={cols * PNG_PX},{rows * PNG_PX}",
                   "--virtual-time-budget=4000", f"--screenshot={shot}", f"file://{src}"]
            try:
                proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                await asyncio.wait_for(proc.wait(), timeout=timeout)
            except Exception:                                     # noqa: BLE001
                try:
                    proc.kill()
                except Exception:                                 # noqa: BLE001
                    pass
                return {}
            if not os.path.exists(shot):
                return {}
            from PIL import Image
            grid = Image.open(shot).convert("RGBA")
            for i, k in enumerate(keys):
                x, y = (i % cols) * PNG_PX, (i // cols) * PNG_PX
                tile = grid.crop((x, y, x + PNG_PX, y + PNG_PX))
                if tile.getbbox():                                # مربّعٌ فارغٌ تماماً رسمٌ لم يُقرأ — لا يُحفظ شعاراً
                    out[k] = _fit(tile)
    return out


async def png_logos(symbols: list[str]) -> dict[str, bytes | None]:
    """لكلّ رمزٍ صورتُه PNG أو None — من الذاكرة أوّلاً، ثمّ المصدرُ نفسُه (‏fetch_logo) ورسمُ ما كان SVG دفعةً واحدة."""
    out: dict[str, bytes | None] = {}
    todo: list[str] = []
    for s in dict.fromkeys(str(x or "").strip() for x in symbols if x):
        hit = _png_cached(s)
        if hit is None:
            todo.append(s)
        else:
            out[s] = None if hit == "miss" else hit
    if not todo:
        return out
    got = await asyncio.gather(*(fetch_logo(s) for s in todo), return_exceptions=True)
    svgs: dict[str, bytes] = {}
    for s, g in zip(todo, got):
        if isinstance(g, BaseException) or not g:
            out[s] = None
            _png_store(s, None)
        elif "svg" in g[0]:
            svgs[s] = g[1]
        else:
            out[s] = _raster_bytes(g[1])
            _png_store(s, out[s])
    if svgs:
        drawn = await rasterize_svgs(svgs)
        for s in svgs:
            out[s] = drawn.get(s)
            if out[s]:
                _png_store(s, out[s])                             # فشلُ الرسم لا يُحفظ غياباً — يُعاد في الطلب التالي
    return out
