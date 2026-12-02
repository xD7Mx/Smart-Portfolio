#!/usr/bin/env python3
"""كاشفُ تسليم D878 على الخادم — قارئٌ فقط: لا يكتب في قاعدةٍ ولا قرص، ولا يطبع سرّاً ولا بصمةَ كلمة مرور.

    docker exec sp_backend python /app/scripts/audit/deliver_d878_probe.py

  ١ حسابُ المالك أُنشئ مرّةً واحدة (اسمُه ودورُه ونشاطُه) — وكلمةُ مروره هي القائمةُ نفسُها: بصمتُه تطابق ملفَّ التغيير
    (‏auth.json) إن وُجد، وإلا تتحقّق بكلمة البيئة. يُطبع «نعم/لا» وحده.
  ٢ الزائرُ لا يقرأ عن المالك شيئاً: الملفُّ والصورةُ و‏/auth/me ⇒ 401 بلا توكن — عبر nginx نفسِه كما يصل الزائر.
  ٣ الصفحةُ المنشورة: ‏noindex بلا وصف، و‏robots.txt يمنع، وبيانُ التطبيق بلا وصف، والحزمةُ تحمل واجهةَ الزائر.
"""
import asyncio
import json
import os
import re
import secrets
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
    from app.core.database import AsyncSessionLocal
    from app.core import auth as A
    async with AsyncSessionLocal() as d:
        rows = (await d.execute(text("SELECT id, username, role, is_active, pw_salt, pw_hash FROM users ORDER BY id"))).mappings().all()
    say(len(rows) == 1 and rows[0]["role"] == "owner" and rows[0]["is_active"],
        "١ حسابٌ واحدٌ للمالك، نشِط", ", ".join(f"{r['username']}/{r['role']}" for r in rows))
    if rows:
        r = rows[0]
        ov = A._load_override()
        if ov:
            same = secrets.compare_digest(ov["hash"], r["pw_hash"]) and ov["salt"] == r["pw_salt"]
            say(same, "١ كلمةُ مروره هي القائمةُ نفسُها (مطابقةٌ لملفّ التغيير auth.json)", "نعم" if same else "لا")
        else:
            same = secrets.compare_digest(A._hash_password(A.settings.APP_PASSWORD, r["pw_salt"]), r["pw_hash"])
            say(same, "١ كلمةُ مروره هي القائمةُ نفسُها (كلمةُ البيئة)", "نعم" if same else "لا")


asyncio.run(main())

base = next((u for u in ("http://sp_nginx", "http://nginx") if get(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٢ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    codes = {p: get(base + p)[0] for p in ("/api/v1/settings/profile", "/api/v1/settings/avatar", "/api/v1/auth/me")}
    say(all(c == 401 for c in codes.values()), "٢ الزائرُ لا يقرأ اسمَ المالك ولا صورتَه ولا هويّتَه", json.dumps(codes))
    s, ix = get(base + "/")
    say(s == 200 and 'name="robots" content="noindex' in ix and 'name="description"' not in ix,
        "٣ الصفحةُ: لا فهرسةَ ولا وصف", str(s))
    s, rb = get(base + "/robots.txt")
    say(s == 200 and re.search(r"(?m)^Disallow: /\s*$", rb) is not None, "٣ ‏robots.txt يمنع الزحف", str(s))
    s, mf = get(base + "/manifest.webmanifest?v=5")
    try:
        man = json.loads(mf)
    except Exception:                                            # noqa: BLE001
        man = {}
    say(s == 200 and man.get("name") and "description" not in man, "٣ بيانُ التطبيق بلا وصف", str(s))
    js = re.findall(r'src="(/assets/[^"]+\.js)"', ix)
    body = get(base + js[0])[1] if js else ""
    say("landing-signin" in body and "sp_last_user" in body, "٣ الحزمةُ المنشورة تحمل واجهةَ الزائر", js[0] if js else "لا حزمة")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)
