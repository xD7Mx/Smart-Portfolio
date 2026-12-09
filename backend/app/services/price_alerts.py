"""تنبيهاتُ السعر على الرسم (‏D995 · بأمر المالك 2026-12-09).

قال المالك: «المؤشّرُ أريد في نهايته مثل تريدنق فيو أن يكون زائداً… أضع تنبيهاً أو مربّعاً نصّياً على الشارت أكتب فيه ملاحظاتي أو فكرتي.
وأمّا الزائدُ الذي يكون في الجانب فهذا يكون تنبيهَ السعر — السعرُ المستهدف، الوقف — أضع جرسَ إشعار… أنّ السهمَ وصل إلى هذا… لا أريد
التليجرام، أريده نظيفاً… أو يظهر في نفس التطبيق كنافذةٍ منبثقةٍ بعلامة إكس، وفي الوقت نفسِه يصل للجوال كإشعارٍ منسدلٍ من الأعلى».

  · التنبيهُ لكلّ حسابٍ في ملفّه (‏alerts.json في مجلّده — كرسوم الشارت): رمزٌ وسعرٌ ووسمٌ (هدف · وقف · تنبيه) وملاحظة، واتّجاهُه يُعرف
    عند إنشائه من السعر الحيّ: فوقه ⇒ «يصعد إليه»، وتحته ⇒ «يهبط إليه».
  · الفاحصُ كلَّ دقيقة (المالكُ ثمّ كلُّ حساب): السعرُ الحيُّ نفسُه الذي في الرسم (‏live_quote) — فإن بلغه انطلق مرّةً واحدة: إشعارٌ في
    جرس التطبيق (تقرؤه النافذةُ المنبثقة)، وإشعارٌ للجوال (‏web_push)، وبريدٌ إن شاء صاحبُه — ولا تلغرام.
  · لا يُختلق سعر: بلا سعرٍ حيٍّ لا يُحكم، ويبقى التنبيهُ قائماً.
"""
from __future__ import annotations

import asyncio
import re
import secrets
from datetime import datetime, timezone

from loguru import logger

from app.core.tenancy import member_json, save_member_json

FILE = "alerts.json"
LABELS = {"target": "هدف", "stop": "وقف", "alert": "تنبيه"}
PREFS = {"push": True, "email": True}            # النافذةُ داخل التطبيق دائماً — والجوالُ والبريدُ يختارهما صاحبُهما
# ‏D998 (المالك 2026-12-09: «مثل تريدنق فيو… التسمية على اليمين أو الوسط أو اليسار، أعلى الخطّ أو أسفله، ولونُ التنبيه من إعدادات الشارت»):
# موضعُ اسم الخطّ ولونُه لكلّ تنبيه، ولونُ التنبيهات الافتراضيّ في تفضيلات الحساب — على الخادم فيتّفق الجوالُ والكمبيوتر
HALIGN = ("right", "center", "left")
VALIGN = ("above", "on", "below")


def clean_color(c) -> str:
    c = (c or "").strip().lower()
    return c if re.fullmatch(r"#[0-9a-f]{6}", c) else ""
MAX_ACTIVE = 60                                  # لكلّ حساب — حدٌّ يمنع الإغراق
_lock = asyncio.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load() -> dict:
    d = member_json(FILE)
    items = d.get("items") if isinstance(d.get("items"), list) else []
    raw = d.get("prefs") or {}
    prefs = {**PREFS, **{k: bool(v) for k, v in raw.items() if k in PREFS}, "color": clean_color(raw.get("color"))}
    return {"items": items, "prefs": prefs}


def _save(d: dict) -> None:
    save_member_json(FILE, {"items": d["items"][-400:], "prefs": d["prefs"]})


def norm_symbol(s: str) -> str:
    s = (s or "").strip().upper()
    return f"{s}.SR" if s.isdigit() and len(s) == 4 else s


async def _price(symbol: str) -> float | None:
    from app.services.live_quote import live
    try:
        q = await live(symbol) or {}
        p = q.get("price")
        return float(p) if p is not None and float(p) > 0 else None
    except Exception as e:                                       # noqa: BLE001
        logger.debug(f"alerts: live {symbol} failed: {e}")
        return None


def public(it: dict) -> dict:
    return {k: it.get(k) for k in ("id", "symbol", "price", "label", "note", "dir", "status", "created", "base",
                                    "triggered_at", "triggered_price", "ha", "va", "color")}


async def list_alerts(symbol: str | None = None) -> dict:
    d = _load()
    sym = norm_symbol(symbol) if symbol else None
    items = [public(x) for x in d["items"] if not sym or x.get("symbol") == sym]
    items.sort(key=lambda x: (x["status"] != "active", x.get("created") or ""), reverse=False)
    return {"items": items, "prefs": d["prefs"]}


async def create(symbol: str, price: float, label: str = "alert", note: str = "", ha: str = "right", va: str = "above",
                 color: str = "") -> dict:
    sym = norm_symbol(symbol)
    if not sym or not (price and price > 0):
        raise ValueError("رمزٌ وسعرٌ موجبٌ مطلوبان")
    lab = label if label in LABELS else "alert"
    cur = await _price(sym)
    async with _lock:
        d = _load()
        if sum(1 for x in d["items"] if x.get("status") == "active") >= MAX_ACTIVE:
            raise ValueError(f"بلغت التنبيهاتُ القائمة حدَّها ({MAX_ACTIVE}) — احذف ما لا تحتاجه")
        it = {"id": secrets.token_hex(6), "symbol": sym, "price": round(float(price), 6), "label": lab,
              "note": (note or "").strip()[:200], "dir": "up" if cur is None or float(price) >= cur else "down",
              "base": cur, "status": "active", "created": _now(),
              "ha": ha if ha in HALIGN else "right", "va": va if va in VALIGN else "above", "color": clean_color(color)}
        d["items"].append(it)
        _save(d)
    return public(it)


async def update(aid: str, price: float | None = None, label: str | None = None, note: str | None = None,
                 status: str | None = None, ha: str | None = None, va: str | None = None, color: str | None = None) -> dict:
    async with _lock:
        d = _load()
        it = next((x for x in d["items"] if x.get("id") == aid), None)
        if not it:
            raise KeyError(aid)
        if price is not None:
            if not price > 0:
                raise ValueError("سعرٌ موجبٌ مطلوب")
            it["price"] = round(float(price), 6)
        if label is not None and label in LABELS:
            it["label"] = label
        if note is not None:
            it["note"] = note.strip()[:200]
        if ha in HALIGN:
            it["ha"] = ha
        if va in VALIGN:
            it["va"] = va
        if color is not None:
            it["color"] = clean_color(color)
        if status == "active" and it.get("status") != "active":
            it.update(status="active", triggered_at=None, triggered_price=None)
        _save(d)
        rearm = price is not None or status == "active"
    if rearm:                                                    # سعرٌ جديدٌ أو إعادةُ تفعيل ⇒ يُعاد حسابُ الاتّجاه من السعر الحيّ
        cur = await _price(it["symbol"])
        async with _lock:
            d = _load()
            x = next((y for y in d["items"] if y.get("id") == aid), None)
            if x:
                x["dir"] = "up" if cur is None or x["price"] >= cur else "down"
                x["base"] = cur
                _save(d)
                it = x
    return public(it)


async def delete(aid: str) -> bool:
    async with _lock:
        d = _load()
        n = len(d["items"])
        d["items"] = [x for x in d["items"] if x.get("id") != aid]
        _save(d)
        return len(d["items"]) != n


async def set_prefs(**kw) -> dict:
    async with _lock:
        d = _load()
        for k, v in kw.items():
            if k in PREFS and v is not None:
                d["prefs"][k] = bool(v)
            elif k == "color" and v is not None:
                d["prefs"]["color"] = clean_color(v)
        _save(d)
        return d["prefs"]


def crossed(it: dict, px: float) -> bool:
    return px >= it["price"] if it.get("dir") == "up" else px <= it["price"]


def _fmt(v: float) -> str:
    return f"{v:,.2f}" if v >= 1 else f"{v:,.4f}"


def message(it: dict, px: float) -> tuple[str, str]:
    """عنوانٌ وسطرٌ بالعربية الرسمية — يقرؤهما الجرسُ والنافذةُ والجوالُ والبريد."""
    code = it["symbol"].replace(".SR", "")
    lab = LABELS.get(it.get("label"), "تنبيه")
    verb = "صعد إلى" if it.get("dir") == "up" else "هبط إلى"
    title = f"{lab} {code}: {_fmt(it['price'])}"
    body = f"{code} {verb} {_fmt(px)} — بلغ {lab} {_fmt(it['price'])}" + (f" · {it['note']}" if it.get("note") else "")
    return title, body


async def _email_of_current() -> str | None:
    """بريدُ صاحب الحساب الجاري — مؤكَّداً وحدَه."""
    from sqlalchemy import text
    from app.core.database import MainSessionLocal
    from app.core.tenancy import member_uid
    uid = member_uid()
    async with MainSessionLocal() as s:
        if uid:
            r = (await s.execute(text("SELECT email, email_verified_at FROM users WHERE id = :i"), {"i": int(uid)})).first()
        else:
            r = (await s.execute(text("SELECT email, email_verified_at FROM users WHERE role = 'owner' ORDER BY id LIMIT 1"))).first()
    return (r[0] or "").strip().lower() if r and r[0] and r[1] else None


async def _deliver(it: dict, px: float, prefs: dict) -> dict:
    """إشعارُ الجرس دائماً، ثمّ الجوالُ والبريدُ بحسب اختيار صاحبه — وفشلُ قناةٍ لا يمنع غيرَها."""
    from app.core.database import AsyncSessionLocal
    from app.models.market import Notification, NotificationPriority
    title, body = message(it, px)
    url = f"/watchlist?s={it['symbol'].replace('.SR', '')}&z=1"
    out = {"inapp": False, "push": 0, "email": False}
    try:
        async with AsyncSessionLocal() as db:
            db.add(Notification(category="price_alert", priority=NotificationPriority.HIGH, title=title, message=body,
                                channel="IN_APP", extra_data={"alert_id": it["id"], "symbol": it["symbol"], "price": it["price"],
                                                              "hit": px, "label": it.get("label"), "url": url}))
            await db.commit()
        out["inapp"] = True
    except Exception as e:                                       # noqa: BLE001
        logger.warning(f"alerts: notification row failed: {type(e).__name__}")
    if prefs.get("push"):
        try:
            from app.services import web_push
            out["push"] = await web_push.send_current({"title": title, "body": body, "url": url, "tag": f"alert-{it['id']}"})
        except Exception as e:                                   # noqa: BLE001
            logger.warning(f"alerts: push failed: {type(e).__name__}")
    if prefs.get("email"):
        try:
            to = await _email_of_current()
            if to:
                from app.services import mailer
                link = f"{mailer.public_url()}{url}"
                html = mailer.alert_html(title, body, link)
                out["email"] = await mailer.send(to, f"{title} — {mailer.BRAND}", f"{body}\n{link}", html, kind="alert")
        except Exception as e:                                   # noqa: BLE001
            logger.warning(f"alerts: email failed: {type(e).__name__}")
    return out


async def check_current(prices: dict | None = None) -> list[dict]:
    """يفحص تنبيهاتِ الحساب الجاري (المالك أو العضو الذي وُجّهت إليه الجلسة) — ويعيد ما انطلق منها."""
    d = _load()
    active = [x for x in d["items"] if x.get("status") == "active"]
    if not active:
        return []
    prices = prices if prices is not None else {}
    for sym in {x["symbol"] for x in active}:
        if sym not in prices:
            prices[sym] = await _price(sym)
    fired: list[dict] = []
    async with _lock:
        d = _load()
        for it in d["items"]:
            px = prices.get(it.get("symbol"))
            if it.get("status") != "active" or px is None or not crossed(it, px):
                continue
            it.update(status="triggered", triggered_at=_now(), triggered_price=px)
            fired.append(dict(it))
        if fired:
            _save(d)
    for it in fired:
        res = await _deliver(it, it["triggered_price"], d["prefs"])
        logger.info(f"🔔 تنبيه {it['symbol']} {it.get('label')} {it['price']} ⇐ {it['triggered_price']} · {res}")
    return fired


async def check_all() -> int:
    """كلَّ دقيقة: المالكُ ثمّ كلُّ حسابٍ نشِط في قاعدته — والسعرُ الواحدُ يُقرأ مرّةً للجميع في الدورة."""
    from app.core.database import run_for_members
    prices: dict = {}
    n = len(await check_current(prices))
    box = {"n": 0}

    async def one():
        box["n"] += len(await check_current(prices))
    await run_for_members(one, "price_alerts")
    return n + box["n"]
