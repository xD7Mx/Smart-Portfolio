#!/usr/bin/env python3
"""حارسُ D893: حدُّ محاولات الدخول لا يُتجاوز بتزوير X-Forwarded-For — وكلمةُ مرور المالك 8 أحرفٍ على الأقلّ،
ومنفذا الخادم والواجهة لا يُفتحان للخارج.

قِيس في تدقيق الجاهزية (2026-12-03): ‏client_ip كان يأخذ **أوّلَ** ما في X-Forwarded-For، وهو ما يكتبه العميلُ نفسُه،
وnginx يُلحق بها (‏$proxy_add_x_forwarded_for) ولا يستبدلها. فطلبٌ يغيّر الترويسةَ في كلّ مرّةٍ يُحسب «عميلاً جديداً»
فلا يبلغ حدَّ المحاولات (5 في 5 دقائق) أبداً: تُجرَّب كلماتُ المرور بلا حدّ — وتغييرُ كلمة مرور المالك كان يقبل 4 أحرف.
ومنفذا 8000 و3000 كانا مفتوحَين على كلّ الواجهات في ‏docker-compose، فإن لم يحجبهما جدارُ الخادم وُصل إلى الخادم
مباشرةً بلا تشفيرٍ ولا nginx.

  ١ ‏client_ip: من عنوانٍ عامٍّ مباشرةً تُهمل الترويسات — ومن وسيطنا (عنوانٌ داخليّ) يُؤخذ X-Real-IP، وإلا آخرُ XFF
  ٢ الدخولُ حيّاً (‏ASGI): خمسُ محاولاتٍ فاشلةٍ بترويسةٍ تتبدّل كلَّ مرّة — السادسةُ 429، من وراء nginx ومن عنوانٍ مباشر
  ٣ ‏endpoints/auth لا يقرأ الترويسةَ بنفسه — يمرّ على ‏core.auth.client_ip
  ٤ تغييرُ كلمة مرور المالك يرفض ما دون ‏MIN_PASSWORD (8)
  ٥ ‏docker-compose: الخادمُ والواجهةُ وقاعدةُ البيانات مربوطةٌ بـ 127.0.0.1 وحده

    python3 scripts/audit/client_ip_d893.py
"""
import asyncio
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


work = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = str(work / "lg.json")
os.environ["SP_STATE_DIR"] = str(work)
os.environ["JWT_SECRET"] = "d893-test"
os.environ.setdefault("DATABASE_URL", "postgresql://sp@/sp_d893x?host=/tmp&port=1")
sys.path.insert(0, str(B))
from starlette.requests import Request  # noqa: E402
from app.core import auth as CA  # noqa: E402


def req(peer: str, headers: dict) -> Request:
    return Request({"type": "http", "method": "POST", "path": "/", "headers":
                    [(k.lower().encode(), v.encode()) for k, v in headers.items()], "client": (peer, 40000)})


# ١
cases = [
    ("203.0.113.9", {"x-forwarded-for": "1.1.1.1"}, "203.0.113.9", "عنوانٌ عامٌّ مباشرةً بترويسةٍ مزوّرة"),
    ("203.0.113.9", {"x-real-ip": "1.1.1.1"}, "203.0.113.9", "عنوانٌ عامٌّ مباشرةً بـ X-Real-IP مزوّر"),
    ("172.18.0.5", {"x-forwarded-for": "6.6.6.6, 198.51.100.7", "x-real-ip": "198.51.100.7"}, "198.51.100.7", "من nginx: X-Real-IP"),
    ("172.18.0.5", {"x-forwarded-for": "6.6.6.6, 198.51.100.7"}, "198.51.100.7", "من nginx بلا X-Real-IP: آخرُ XFF"),
    ("127.0.0.1", {}, "127.0.0.1", "الجهازُ نفسُه بلا ترويسات"),
]
wrong = [f"{why}: {CA.client_ip(req(p, h))} بدل {want}" for p, h, want, why in cases if CA.client_ip(req(p, h)) != want]
check(not wrong, "١ ‏client_ip لا يصدّق الترويسةَ إلا من وسيطنا — ومن العنوان العامّ يُحسب على عنوانه هو",
      " | ".join(wrong) or f"{len(cases)} حالات")

# ٢ الدخولُ حيّاً على موجِّه الدخول وحده — والحسابُ يُرفض دائماً (لا قاعدة)
import httpx  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from app.api.v1.endpoints import auth as EA  # noqa: E402


async def _never(*a, **k):
    return None
EA._users.authenticate = _never
app = FastAPI()
app.include_router(EA.router, prefix="/auth")


async def burst(peer: str, hdr) -> list[int]:
    CA._login_attempts.clear()
    out = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=(peer, 40000)), base_url="http://t") as c:
        for i in range(6):
            r = await c.post("/auth/login", json={"username": "d7m", "password": f"guess-{i}"}, headers=hdr(i))
            out.append(r.status_code)
    return out

behind = asyncio.run(burst("172.18.0.5", lambda i: {"x-forwarded-for": f"10.9.{i}.{i}, 198.51.100.7", "x-real-ip": "198.51.100.7"}))
direct = asyncio.run(burst("203.0.113.9", lambda i: {"x-forwarded-for": f"9.9.9.{i}", "x-real-ip": f"8.8.8.{i}"}))
check(behind[:5] == [401] * 5 and behind[5] == 429 and direct[:5] == [401] * 5 and direct[5] == 429,
      "٢ خمسُ محاولاتٍ فاشلةٍ بترويسةٍ تتبدّل كلَّ مرّة — والسادسةُ 429 (من وراء nginx ومن عنوانٍ مباشر)",
      f"وراء nginx {behind} · مباشر {direct}")

# ٣
ep = (B / "app/api/v1/endpoints/auth.py").read_text(encoding="utf-8")
body = ep[ep.index("def _client_ip"):ep.index("@router.post(\"/login\")")]
check(not re.search(r'headers\.get\(\s*["\']x-forwarded-for', body, re.I) and "client_ip(request)" in body,
      "٣ ‏endpoints/auth لا يقرأ X-Forwarded-For بنفسه — يمرّ على ‏core.auth.client_ip")

# ٤
own = ep[ep.index("async def change_password"):ep.index("# ══ ‏D879 التسجيلُ المفتوح")]
owner_part = own[own.index("oid = None"):]
check("len(data.new_password) < _users.MIN_PASSWORD" in owner_part and "< 4" not in owner_part,
      "٤ تغييرُ كلمة مرور المالك يرفض ما دون ‏MIN_PASSWORD — لا أربعةَ أحرف")

# ٥
dc = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
ports = re.findall(r'^\s+-\s+"([^"]+)"', dc, re.M)
pub = [p for p in ports if re.fullmatch(r"(\d+:)?\d+(:\d+)?", p) and p.split(":")[0] not in ("80", "443")
       and not p.startswith("127.0.0.1:")]
binds = {p.split(":")[-1] for p in ports if p.startswith("127.0.0.1:")}
check(not pub and {"5432", "8000", "3000"} <= binds,
      "٥ الخادمُ (8000) والواجهةُ (3000) وقاعدةُ البيانات مربوطةٌ بـ 127.0.0.1 — والمفتوحُ للخارج 80 و443 وحدهما",
      f"مفتوحٌ للخارج: {pub}" if pub else "")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
