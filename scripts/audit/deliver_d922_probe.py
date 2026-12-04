#!/usr/bin/env python3
"""كاشفُ تسليم D917–D924 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً، ولا يمسّ حساباً.

    docker exec sp_backend python /app/scripts/audit/deliver_d922_probe.py      (مهمّةُ ‏ops: ‏probe)

  ١ ‏D917 المستندُ ‏«/» والأصولُ عبر nginx تحمل ترويساتِ الأمان (‏http، و‏https إن كان)
  ٢ ‏D919 والمستندُ يحمل سياسةَ المحتوى: لا سكربتَ إلا من الموقع وبصمةِ سكربته الوحيد، ولا تأطيرَ من خارجه
  ٣ ‏D920 دفترُ صقر الأمريكيّ: التجربةُ السابقةُ في الأرشيف كاملةً واسمُها في ملخّصها، وأوامرُ المالك في الجديدة
  ٤ ‏D921 رفعٌ مجهولٌ يعلن 50 م.ب إلى الصورة الشخصيّة ورفعِ الكتب ⇒ 401 فوراً — nginx لا يخزّن الجسمَ قبل البوّابة
  ٥ ‏D922 الشفرةُ المحمّلة: تنزيلُ النسخة يتدفّق (‏build_download) — وحجمُ المكتبة وما كان سيكلّفه الطريقُ القديم
  ٦ ‏D923 الشفرةُ المحمّلة: ملفّاتُ الحالة تمرّ بالقارئ الآمن، ولا ملفَّ حالةٍ منقولٌ جانباً (وإن وُجد قيل)
  ٧ ‏D924 الواجهةُ المنشورة تحمل رسالةَ الانقطاع وسببَ الحذف المرفوض
"""
import glob
import inspect
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0
DOMAIN = os.environ.get("SP_DOMAIN", "mahfazati.org")


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def get(u, t=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sp-probe"}), timeout=t) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, b""
    except Exception as e:                                       # noqa: BLE001
        return 0, {}, str(e)[:120].encode()


def get_tls(host, path, t=20):
    """‏https إلى nginx باسم الموقع (‏SNI) — كما يصل الزائر؛ والشهادةُ يُتحقَّق منها لاسم الموقع."""
    try:
        ctx = ssl.create_default_context()
        s = socket.create_connection((host, 443), timeout=t)
        s = ctx.wrap_socket(s, server_hostname=DOMAIN)
        s.sendall(f"GET {path} HTTP/1.1\r\nHost: {DOMAIN}\r\nUser-Agent: sp-probe\r\nConnection: close\r\n\r\n".encode())
        data = b""
        while b"\r\n\r\n" not in data and len(data) < 65536:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
        s.close()
        head = data.split(b"\r\n\r\n", 1)[0].decode("latin-1", "replace").split("\r\n")
        code = int(head[0].split()[1]) if head and len(head[0].split()) > 1 else 0
        hdrs = {}
        for line in head[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()
        return code, hdrs
    except Exception as e:                                       # noqa: BLE001
        return 0, {"_err": f"{type(e).__name__}: {str(e)[:80]}"}


SEC = ("x-frame-options", "x-content-type-options", "referrer-policy", "permissions-policy", "cross-origin-opener-policy")

host = next((h for h in ("sp_nginx", "nginx") if get(f"http://{h}/api/v1/health")[0] == 200), None)
say(bool(host), "nginx يُصاب من داخل الخادم", host or "لا")

idx = b""
if host:
    # ١ و٢ ‏D917 · ‏D919
    st, h, idx = get(f"http://{host}/")
    mains = re.findall(rb'src="(/assets/[^"]+\.js)"', idx)
    sa, ha, _ = get(f"http://{host}{mains[0].decode()}") if mains else (0, {}, b"")
    miss = [k for k in SEC if k not in h]
    say(st == 200 and not miss and ha.get("x-content-type-options") == "nosniff",
        "١ ‏D917 ‏http: المستندُ ‏«/» يحمل ترويساتِ الأمان الخمس، والأصولُ ‏nosniff", f"«/» {st} · ناقص: {miss or 'لا'} · الأصل {sa} {ha.get('x-content-type-options')}")
    csp = h.get("content-security-policy", "")
    say("script-src 'self' 'sha256-" in csp and "frame-ancestors 'self'" in csp and "object-src 'none'" in csp,
        "٢ ‏D919 ‏http: المستندُ يحمل سياسةَ المحتوى (سكربتُ الموقع وبصمتُه وحدهما · لا تأطيرَ من خارجه)", csp[:90] or "لا سياسة")
    tc, th = get_tls(host, "/")
    if tc:
        miss = [k for k in SEC if k not in th]
        say(tc == 200 and not miss and "frame-ancestors 'self'" in th.get("content-security-policy", ""),
            "١–٢ ‏https كما يصل الزائر: الترويساتُ الخمس وسياسةُ المحتوى على المستندِ", f"{tc} · ناقص: {miss or 'لا'}")
    else:
        print(f"    ‏https: لم يُصب من داخل الخادم ({th.get('_err', '؟')}) — يُحكم بـ‏http وحده")

# ٣ ‏D920
try:
    from app.services import saqr_trader as SQ
    p = SQ._path("us")
    arch = sorted(glob.glob(os.path.join(os.path.dirname(p), "archive", "ledger-*.json")))
    with open(p, encoding="utf-8") as f:
        led = json.load(f)
    runs = led.get("runs") or []
    names = {os.path.basename(a) for a in arch}
    linked = bool(runs) and runs[0].get("archive") in names
    st_ = led.get("settings") or {}
    say(bool(arch) and linked, "٣ ‏D920 صقرُ الأمريكيّ: التجربةُ السابقةُ كاملةً في الأرشيف واسمُها في ملخّصها",
        f"أرشيف {len(arch)} · آخرُه {os.path.basename(arch[-1]) if arch else '—'} · رأسُ المال {led.get('capital')} · النقد {led.get('cash')}"
        f" · مراكز {len(led.get('positions') or [])} · آليّ {st_.get('auto')} · حدُّ الصفقة {st_.get('per_trade')}")
except Exception as e:                                           # noqa: BLE001
    say(False, "٣ ‏D920 قراءةُ دفتر صقر", f"{type(e).__name__}: {str(e)[:100]}")


def raw_post(path, declared=50 * 1024 * 1024, timeout=12.0):
    t0 = time.monotonic()
    s = socket.create_connection((host, 80), timeout=timeout)
    try:
        s.sendall((f"POST {path} HTTP/1.1\r\nHost: {host}\r\nContent-Type: multipart/form-data; boundary=pb\r\n"
                   f"Content-Length: {declared}\r\nConnection: close\r\n\r\n").encode() + b"--pb\r\n")
        s.settimeout(timeout)
        line = s.recv(200).split(b"\r\n", 1)[0].decode("latin-1", "replace")
    except socket.timeout:
        line = "لا ردّ (nginx ينتظر الجسم)"
    except Exception as e:                                       # noqa: BLE001
        line = f"خطأ {type(e).__name__}"
    finally:
        s.close()
    return line, time.monotonic() - t0


if host:
    # ٤ ‏D921
    for pth in ("/api/v1/settings/avatar", "/api/v1/library/upload"):
        line, dt = raw_post(pth)
        say(" 401" in line and dt < 3, f"٤ ‏D921 ‏{pth.split('/api/v1/')[1]}: 50 م.ب مجهولةٌ ⇒ 401 فوراً — nginx لا يخزّن الجسمَ قبل البوّابة",
            f"{line} · بعد {dt:.1f} ث")

# ٥ ‏D922
try:
    from app.services import backup_service as BS
    from app.api.v1.endpoints import backup as BK
    src = inspect.getsource(BK.download_backup)
    say(hasattr(BS, "build_download") and "build_download(db)" in src and "Content-Length" in src,
        "٥ ‏D922 الشفرةُ المحمّلة: تنزيلُ النسخة يتدفّق بطولٍ معلوم، لا يُبنى كلُّه في الذاكرة")
    from app.services.library_service import LIBRARY_DIR
    files = [f for f in LIBRARY_DIR.glob("*") if f.is_file() and not f.name.endswith(".tmp")]
    tot = sum(f.stat().st_size for f in files)
    print(f"    المكتبة: {len(files)} ملفّاً · {tot / 1048576:.1f} م.ب ⇒ نسخةٌ نحو {tot * 4 / 3 / 1048576:.0f} م.ب؛ "
          f"والطريقُ القديم كان يزيد الذاكرةَ نحو {tot * 5.7 / 1048576:.0f} م.ب (قِيس 468 لـ82)")
except Exception as e:                                           # noqa: BLE001
    say(False, "٥ ‏D922 الشفرةُ المحمّلة", f"{type(e).__name__}: {str(e)[:100]}")

# ٦ ‏D923
try:
    from app.core import state_file as SF  # noqa: F401
    from app.services import option_picks as OP, robo_orders as RO
    ok = all("load_json" in inspect.getsource(fn) for fn in (SQ.load, OP.book_save, RO.save))
    root = os.environ.get("SP_STATE_DIR", "/app/storage")
    q = sorted(glob.glob(os.path.join(root, "**", "*.unreadable-*"), recursive=True))
    say(ok, "٦ ‏D923 الشفرةُ المحمّلة: دفاترُ صقر والخيارات وأوامرُ المستشار تمرّ بالقارئ الآمن",
        f"ملفّاتٌ منقولةٌ جانباً: {len(q)}" + (f" — {', '.join(os.path.relpath(x, root) for x in q[:3])}" if q else ""))
except Exception as e:                                           # noqa: BLE001
    say(False, "٦ ‏D923 الشفرةُ المحمّلة", f"{type(e).__name__}: {str(e)[:100]}")

# ٧ ‏D924: الحزمةُ المنشورة — رسالةُ الانقطاع وسطرُ سبب الحذف في أحد أجزائها
if host and idx:
    seen, todo, found = set(), [m.decode() for m in re.findall(rb'(/assets/[^"\']+\.js)', idx)], {"save-error": False, "delete-error": False, "lost": False}
    while todo and len(seen) < 400 and not all(found.values()):
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        _, _, js = get(f"http://{host}{a}", 30)
        for k in ("save-error", "delete-error"):
            found[k] = found[k] or (k.encode() in js)
        found["lost"] = found["lost"] or ("ربما سُجّلت".encode() in js) or (b"\\u0631\\u0628\\u0645\\u0627" in js)
        for m in re.findall(rb'(?:/assets/|\./)([A-Za-z0-9_.\-]+\.js)', js):
            n = "/assets/" + m.decode()
            if n not in seen:
                todo.append(n)
    say(all(found.values()), "٧ ‏D924 الواجهةُ المنشورة: «ربما سُجّلت» عند الانقطاع، وسببُ الحذف المرفوض يُقال", f"{found} · أجزاء {len(seen)}")

print(f"\nالنتيجة: {'سليم ✔' if not bad else f'{bad} ✘'}")
sys.exit(1 if bad else 0)
