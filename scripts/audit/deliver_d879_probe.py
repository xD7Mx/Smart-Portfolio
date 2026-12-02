#!/usr/bin/env python3
"""كاشفُ تسليم D879 على الخادم — قارئٌ فقط: لا يُنشئ حساباً ولا قاعدةً ولا يكتب ملفّاً، ولا يطبع سرّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d879_probe.py

  ١ حسابُ المالك كما هو (نشِطٌ بدوره)، وعمودُ إصدار الجلسات قائم، ولا حسابَ آخرَ بعد (أو ما أنشأه المالكُ وحده)
  ٢ مستخدمُ قاعدة التطبيق يملك إنشاءَ القواعد — وإلا تعذّر كلُّ تسجيل (‏CREATE DATABASE)
  ٣ ضبطُ التسجيل (مفتوحٌ أم مغلق، والحدّ) — وسعةُ اتّصالات Postgres تتّسع لحساباتٍ إضافيّة
  ٤ عبر nginx كما يصل الزائر: «أمفتوحٌ التسجيل؟» يُجيب، ولوحةُ الحسابات والملفُّ خلف الدخول، والحزمةُ تحمل الزرَّ واللوحة
"""
import asyncio
import json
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


def get(u, t=15):
    try:
        r = urllib.request.urlopen(u, timeout=t)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


async def main():
    from sqlalchemy import text
    from app.core.database import MainSessionLocal, engine
    from app.core import users as U
    async with MainSessionLocal() as d:
        cols = {r[0] for r in (await d.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'users'"))).all()}
        rows = (await d.execute(text("SELECT username, role, is_active FROM users ORDER BY id"))).mappings().all()
        can = (await d.execute(text("SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname = current_user"))).scalar()
        mx = (await d.execute(text("SHOW max_connections"))).scalar()
        cur = (await d.execute(text("SELECT count(*) FROM pg_stat_activity"))).scalar()
        dbs = [r[0] for r in (await d.execute(text(
            "SELECT datname FROM pg_database WHERE datname ~ ('^' || current_database() || '_u[0-9]+$') ORDER BY 1"))).all()]
    owner = [r for r in rows if r["role"] == "owner"]
    say("token_ver" in cols and len(owner) == 1 and owner[0]["is_active"],
        "١ حسابُ المالك كما هو، وعمودُ إصدار الجلسات قائم", f"{owner[0]['username'] if owner else '—'} · حساباتٌ أخرى {len(rows) - len(owner)} · قواعدُها {len(dbs)}")
    say(bool(can), "٢ مستخدمُ القاعدة يملك إنشاءَ قواعد الحسابات", "نعم" if can else "لا — كلُّ تسجيلٍ سيتعذّر")
    cfg = U.signup_config()
    say(isinstance(cfg.get("max_members"), int) and 1 <= cfg["max_members"] <= U.HARD_MAX,
        "٣ ضبطُ التسجيل", f"مفتوح={cfg['signup_open']} · الحدّ {cfg['max_members']}")
    say(int(mx) >= 50, "٣ سعةُ الاتّصالات تتّسع", f"المستعمَل {cur} من {mx}")


asyncio.run(main())

base = next((u for u in ("http://sp_nginx", "http://nginx") if get(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٤ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    s, body = get(base + "/api/v1/auth/signup-status")
    try:
        st = json.loads(body).get("data")
    except Exception:                                            # noqa: BLE001
        st = None
    say(s == 200 and isinstance(st, dict) and set(st) == {"open"}, "٤ «أمفتوحٌ التسجيل؟» يُجيب بنعم/لا وحدها — لا عددَ ولا اسم", f"{s} {st}")
    codes = {p: get(base + p)[0] for p in ("/api/v1/auth/accounts", "/api/v1/settings/profile", "/api/v1/auth/me")}
    say(all(c == 401 for c in codes.values()), "٤ لوحةُ الحسابات والملفُّ والهويّةُ خلف الدخول", json.dumps(codes))
    s, ix = get(base + "/")
    js = re.findall(r'src="(/assets/[^"]+\.js)"', ix)
    main_js = get(base + js[0])[1] if js else ""
    say("landing-signup" in main_js and "landing-signin" in main_js, "٤ الحزمةُ المنشورة تحمل زرَّي الدخول والإنشاء", js[0] if js else "لا حزمة")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)
