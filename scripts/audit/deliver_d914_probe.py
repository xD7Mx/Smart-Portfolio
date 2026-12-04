#!/usr/bin/env python3
"""كاشفُ تسليم D910–D916 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في الملفّات، ولا يستعمل توكناً، ولا يمسّ حساباً.

    docker exec sp_backend python /app/scripts/audit/deliver_d914_probe.py

  ١ ‏D910 الواجهةُ المنشورة: عاملُ الخدمة يخزّن المستندَ السليمَ وحده، والحزمةُ تحمل حاجزَ الأخطاء (مفتاحُ إعادة التحميل الواحدة)
  ٢ ‏D911 الشفرةُ المحمّلة: ما تعذّر حسابُه في الملخّص ‏None لا 0.0
  ٣ ‏D912 عبر nginx كما يصل الزائر: رفعٌ يعلن 100 م.ب بلا توكن يُردّ 401 فوراً — دون انتظار جسمٍ لم يُرسل (القديمُ ينتظره)
  ٣ب ‏D916 والصورةُ الشخصيّة ورفعُ كتابٍ كذلك: 401 فوراً بلا توكن
  ٤ ‏D913 إعدادُ nginx الجديد مطبَّق: رفعٌ يعلن 600 م.ب يردّه nginx نفسُه 413 قبل الخادم (حدُّه 520M لا 2048M)
  ٥ ‏D912 الذاكرةُ الآن وأكبرُ نسخةٍ تُستعاد، وحجمُ المكتبة وآخرُ نسخ التنزيل — قراءة
"""
import inspect
import os
import socket
import sys
import time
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


def req(u, t=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sp-probe"}), timeout=t) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


host = next((h for h in ("sp_nginx", "nginx") if req(f"http://{h}/api/v1/health")[0] == 200), None)
say(bool(host), "nginx يُصاب من داخل الخادم", host or "لا")

# ١ ‏D910
if host:
    st, sw = req(f"http://{host}/sw.js")
    st2, idx = req(f"http://{host}/")
    import re
    mains = re.findall(r'src="(/assets/[^"]+\.js)"', idx)
    has_eb = False
    for m in mains[:3]:
        s3, js = req(f"http://{host}{m}", 30)
        has_eb = has_eb or ("sp_chunk_reload_at" in js)
    say(st == 200 and 'res.ok && res.type === "basic" && html' in sw and "res.status >= 500" in sw and has_eb,
        "١ ‏D910 الواجهةُ المنشورة: عاملُ الخدمة يخزّن المستندَ السليمَ وحده، والحزمةُ تحمل حاجزَ الأخطاء",
        f"sw {st} · الحزمة {mains[:1]} · الحاجز {'نعم' if has_eb else 'لا'}")

# ٢ ‏D911
from app.api.v1.endpoints import portfolio as PF  # noqa: E402
src = inspect.getsource(PF)
import re as _re  # noqa: E402
say(bool(_re.search(r"def _pv\(prod\b", src)) and "return None if prod is None" in src, "٢ ‏D911 الشفرةُ المحمّلة: ما تعذّر حسابُه ‏None لا 0.0")


def raw_post(declared: int, timeout: float = 12.0, path: str = "/api/v1/backups/restore") -> tuple[str, float]:
    """طلبٌ يعلن حجماً ولا يُرسل إلا رأسَه — ويُقاس متى جاء الردّ."""
    t0 = time.monotonic()
    s = socket.create_connection((host, 80), timeout=timeout)
    try:
        head = (f"POST {path} HTTP/1.1\r\nHost: {host}\r\nContent-Type: multipart/form-data; boundary=pb\r\n"
                f"Content-Length: {declared}\r\nConnection: close\r\n\r\n").encode()
        s.sendall(head + b"--pb\r\nContent-Disposition: form-data; name=\"file\"; filename=\"p.json\"\r\n\r\n{")
        s.settimeout(timeout)
        line = s.recv(200).split(b"\r\n", 1)[0].decode("latin-1", "replace")
    except socket.timeout:
        line = "لا ردّ (انتظر الجسم)"
    except Exception as e:                                       # noqa: BLE001
        line = f"خطأ {type(e).__name__}"
    finally:
        s.close()
    return line, time.monotonic() - t0


if host:
    # ٣ ‏D912: بلا توكن ⇒ 401 فوراً
    line, dt = raw_post(100 * 1024 * 1024)
    say(" 401" in line and dt < 5, "٣ ‏D912 رفعٌ يعلن 100 م.ب بلا توكن ⇒ 401 فوراً، لا يُقرأ قبل الهويّة", f"{line} · بعد {dt:.1f} ث")
    # ٣ب ‏D916: كلُّ نقطة رفعٍ أخرى كذلك — الصورةُ الشخصيّة ورفعُ كتابٍ يعلنان 50 م.ب بلا توكن ⇒ 401 فوراً
    for pth in ("/api/v1/settings/avatar", "/api/v1/library/upload"):
        line, dt = raw_post(50 * 1024 * 1024, path=pth)
        say(" 401" in line and dt < 5, f"٣ب ‏D916 ‏{pth.split('/api/v1/')[1]}: 50 م.ب بلا توكن ⇒ 401 فوراً، قبل قراءة الجسم", f"{line} · بعد {dt:.1f} ث")
    # ٤ ‏D913: nginx الجديد يردّ 600 م.ب بنفسه
    line, dt = raw_post(600 * 1024 * 1024)
    say(" 413" in line and dt < 5, "٤ ‏D913 إعدادُ nginx الجديد مطبَّق: 600 م.ب يردّها nginx نفسُه 413 (حدُّه 520M)", f"{line} · بعد {dt:.1f} ث")

# ٥ ‏D912 قراءة
from app.services import backup_service as BS  # noqa: E402
avail = BS.mem_available() if hasattr(BS, "mem_available") else None
cap = getattr(BS, "RESTORE_MAX_BYTES", None)
if avail is not None and cap:
    room = max(0, int((avail - BS.RESTORE_MEM_RESERVE - (64 << 20)) / BS.RESTORE_MEM_FACTOR))
    print(f"    الذاكرةُ المتاحةُ الآن {avail >> 20} م.ب ⇒ أكبرُ نسخةٍ تُقرأ الآن نحو {min(room, cap) >> 20} م.ب (السقف {cap >> 20})")
say(bool(cap) and cap == 512 * 1024 * 1024, "٥ ‏D912 السقفُ في الشفرة المحمّلة 512 م.ب", str(cap and cap >> 20))
try:
    from app.services.library_service import LIBRARY_DIR
    files = [f for f in LIBRARY_DIR.glob("*") if f.is_file() and not f.name.endswith(".tmp")]
    tot = sum(f.stat().st_size for f in files)
    print(f"    المكتبة: {len(files)} ملفّاً · {tot / 1048576:.1f} م.ب ⇒ نسخةُ تنزيلٍ نحو {tot * 4 / 3 / 1048576:.1f} م.ب + الجداول")
except Exception as e:                                           # noqa: BLE001
    print(f"    المكتبة: تعذّرت القراءة ({type(e).__name__})")
try:
    import asyncio
    from sqlalchemy import select
    from app.core.database import MainSessionLocal
    from app.models.market import Backup

    async def _last():
        async with MainSessionLocal() as db:
            rows = (await db.execute(select(Backup).order_by(Backup.created_at.desc()).limit(6))).scalars().all()
            return [(b.backup_type, round((b.file_size or 0) / 1048576, 2), b.created_at.isoformat()[:16] if b.created_at else "") for b in rows]
    print(f"    آخرُ النسخ (النوع، م.ب، الوقت): {asyncio.run(_last())}")
except Exception as e:                                           # noqa: BLE001
    print(f"    آخرُ النسخ: تعذّرت القراءة ({type(e).__name__})")
print(f"    ‏/tmp في الحاوية: {os.statvfs('/tmp').f_bavail * os.statvfs('/tmp').f_frsize >> 20} م.ب حرّة")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)
