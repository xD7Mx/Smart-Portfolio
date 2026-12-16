"""‏D1064 — وسيطُ صقر إلى بوّابة IBKR (الحسابُ التجريبيّ، قراءةٌ فقط).

المالك 2026-12-16: صقرُ الأمريكيّ مرآةٌ لحسابه في IBKR داخل التطبيق. والوسيطُ وحدَه يكلّم البوّابة
(‏127.0.0.1:4002 داخل الحاوية)، وخادمُ التطبيق يكلّم الوسيطَ على الشبكة الداخليّة (‏ibgw:4010):

- لا يقبل إلا حساباً تجريبيّاً (يبدأ بـDU)؛ وما سواه يُقطع اتّصالُه ولا يُعرض منه شيء.
- لا يعرف كلمةَ المرور، ولا يعرض رقمَ الحساب كاملاً (‏mask).
- كلُّ طلبٍ غيرِ ‎/ping‎ برمزٍ مشترك (‏IBKR_BRIDGE_TOKEN)، وبلا رمزٍ يُغلق كلُّ شيء.
- المرحلةُ الأولى قراءةٌ: الاتّصالُ readonly، والوسيطُ لا يقرأ جسمَ طلب ولا يعرف إلا GET.
- لا رقمَ مقدَّراً: ما لا تعطيه IBKR يبقى None («غير متوفّر» في الواجهة).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hmac
import json
import math
import os
import time

GW_HOST, GW_PORT = "127.0.0.1", 4002
CLIENT_ID = 17
LISTEN = ("0.0.0.0", 4010)
RETRY_S, REFUSE_S = 15, 300
WANT = ("NetLiquidation", "TotalCashValue", "BuyingPower", "AvailableFunds", "ExcessLiquidity",
        "GrossPositionValue", "UnrealizedPnL", "RealizedPnL")


def token() -> str:
    return os.environ.get("IBKR_BRIDGE_TOKEN", "")


def mask(acct: str) -> str:
    return (acct[:2] + "•••" + acct[-2:]) if len(acct) > 4 else "•••"


def paper_ok(accts) -> bool:
    return bool(accts) and all(isinstance(a, str) and a.startswith("DU") for a in accts)


def num(x):
    """رقمٌ صالحٌ أو None — ‏IBKR تملأ الغائب بـnan أو بأكبر عدد (‏UNSET_DOUBLE)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and abs(v) < 1e15 else None


def _contract(c) -> dict:
    return {"sym": c.symbol, "sec": c.secType, "right": c.right or None, "strike": num(c.strike) or None,
            "expiry": c.lastTradeDateOrContractMonth or None, "mult": num(c.multiplier) or None,
            "conId": c.conId, "local": c.localSymbol or None, "ccy": c.currency or None}


class Link:
    """اتّصالٌ دائمٌ بالبوّابة يُعاد كلّما انقطع — ويرفض أيَّ حسابٍ غيرِ تجريبيّ."""

    def __init__(self, ib=None):
        if ib is None:
            from ib_async import IB
            ib = IB()
        self.ib = ib
        self.accts: list[str] = []
        self.since: float | None = None
        self.err = ""
        self.refused = False
        self.pnl = None

    def connected(self) -> bool:
        return bool(self.ib.isConnected()) and paper_ok(self.accts)

    async def connect_once(self) -> None:
        try:
            await self.ib.connectAsync(GW_HOST, GW_PORT, clientId=CLIENT_ID, timeout=20, readonly=True)
        except Exception as e:  # البوّابةُ لم تُكمل دخولَها بعد، أو انقطعت
            self.since, self.err = None, f"تعذّر الاتّصالُ بالبوّابة ({type(e).__name__})"
            return
        self.accts = list(self.ib.managedAccounts())
        if not paper_ok(self.accts):
            self.refused, self.since = True, None
            self.err = "الحسابُ ليس تجريبيّاً (لا يبدأ بـDU) — قُطع الاتّصال ولا يُعرض منه شيء"
            self.ib.disconnect()
            return
        self.refused, self.since, self.err = False, time.time(), ""
        try:   # ‏D1067: ربحُ اليوم كما تحسبه IBKR — اشتراكٌ يتحدّث وحده ما دام الاتّصال
            self.pnl = self.ib.reqPnL(self.accts[0])
        except Exception:
            self.pnl = None

    async def keep(self) -> None:
        while True:
            if not self.ib.isConnected():
                self.since = None
                await self.connect_once()
            await asyncio.sleep(REFUSE_S if self.refused else RETRY_S)

    def health(self) -> dict:
        return {"connected": self.connected(), "paper": paper_ok(self.accts),
                "account": mask(self.accts[0]) if self.accts else None,
                "since": dt.datetime.fromtimestamp(self.since, dt.timezone.utc).isoformat() if self.since else None,
                "readonly": os.environ.get("IBKR_READONLY", "yes") != "no", "err": self.err or None}

    async def snapshot(self) -> dict | None:
        if not self.connected():
            return None
        ib, acct = self.ib, self.accts[0]
        summ = await asyncio.wait_for(ib.accountSummaryAsync(acct), 15)
        summary = {t: None for t in WANT}
        ccy = None
        for v in summ:
            if v.tag in WANT and v.account == acct:
                summary[v.tag] = num(v.value)
                ccy = ccy or v.currency
        positions = [{**_contract(p.contract), "qty": num(p.position), "avg": num(p.averageCost),
                      "px": num(p.marketPrice), "mv": num(p.marketValue), "upnl": num(p.unrealizedPNL),
                      "rpnl": num(p.realizedPNL)} for p in ib.portfolio(acct)]
        orders = [{**_contract(t.contract), "id": t.order.orderId, "perm": t.order.permId,
                   "ref": t.order.orderRef or None, "side": t.order.action, "qty": num(t.order.totalQuantity),
                   "type": t.order.orderType, "lmt": num(t.order.lmtPrice), "status": t.orderStatus.status,
                   "filled": num(t.orderStatus.filled)} for t in ib.openTrades()]
        fills = await asyncio.wait_for(ib.reqExecutionsAsync(), 15)
        fl = []
        for f in fills:
            e, cr = f.execution, f.commissionReport
            fl.append({**_contract(f.contract), "t": e.time.isoformat() if e.time else None, "side": e.side,
                       "qty": num(e.shares), "px": num(e.price), "ref": e.orderRef or None, "exec": e.execId,
                       "fee": num(cr.commission) if cr else None})
        pn = self.pnl
        pnl = {"daily": num(getattr(pn, "dailyPnL", None)), "unreal": num(getattr(pn, "unrealizedPnL", None)),
               "real": num(getattr(pn, "realizedPnL", None))}
        # ‏D1067: سجلُّ الأوامر — المنفّذةُ والملغاةُ كما في تبويب الأوامر في IBKR (أحدثُها أوّلاً، عشرون على الأكثر)
        try:
            done = await asyncio.wait_for(ib.reqCompletedOrdersAsync(False), 15)
        except asyncio.TimeoutError:
            done = []
        hist = []
        for t in done:
            last = t.log[-1].time if getattr(t, "log", None) else None
            hist.append({**_contract(t.contract), "side": t.order.action, "qty": num(t.order.totalQuantity),
                         "type": t.order.orderType, "lmt": num(t.order.lmtPrice), "status": t.orderStatus.status,
                         "filled": num(t.orderStatus.filled), "avg": num(t.orderStatus.avgFillPrice) or None,
                         "ref": t.order.orderRef or None, "t": last.isoformat() if last else None})
        hist.sort(key=lambda h: h["t"] or "", reverse=True)
        return {"account": mask(acct), "paper": True, "ccy": ccy, "at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "summary": summary, "pnl": pnl, "positions": positions, "orders": orders, "fills": fl, "history": hist[:20]}


def _reply(code: int, body: dict) -> bytes:
    data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
    head = (f"HTTP/1.1 {code} {'OK' if code == 200 else 'ERR'}\r\nContent-Type: application/json; charset=utf-8\r\n"
            f"Content-Length: {len(data)}\r\nConnection: close\r\n\r\n")
    return head.encode("ascii") + data


async def route(link: Link, method: str, path: str, hdr: dict) -> tuple[int, dict]:
    if path == "/ping":
        return 200, {"ok": True}
    tok = token()
    if not tok or not hmac.compare_digest(hdr.get("x-bridge-token", ""), tok):
        return 401, {"error": "رمزُ الوسيط مفقودٌ أو غيرُ مطابق"}
    if method != "GET":
        return 405, {"error": "الوسيطُ للقراءة فقط"}
    if path == "/health":
        return 200, link.health()
    if path == "/snapshot":
        if not link.connected():
            return 503, {"error": "البوّابةُ غيرُ متّصلة", **link.health()}
        try:
            return 200, await link.snapshot()
        except asyncio.TimeoutError:
            return 504, {"error": "لم تردّ البوّابةُ في وقتها"}
    return 404, {"error": "لا مسارَ بهذا الاسم"}


async def handle(link: Link, reader, writer) -> None:
    try:
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 10)
        lines = head.decode("latin-1").split("\r\n")
        method, path = lines[0].split(" ")[:2]
        hdr = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                hdr[k.strip().lower()] = v.strip()
        code, body = await route(link, method, path.split("?")[0], hdr)
    except Exception as e:
        code, body = 400, {"error": f"طلبٌ غيرُ مفهوم ({type(e).__name__})"}
    try:
        writer.write(_reply(code, body))
        await writer.drain()
    finally:
        writer.close()


async def main() -> None:
    link = Link()
    asyncio.ensure_future(link.keep())
    server = await asyncio.start_server(lambda r, w: handle(link, r, w), *LISTEN)
    print("• الوسيطُ يستمع على", LISTEN[1], "· الرمز:", "موجود" if token() else "غائب — كلُّ طلبٍ يُرفض")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
