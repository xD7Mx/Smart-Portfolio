#!/usr/bin/env python3
"""حارسُ D921 — التدقيق F-46 (طبقةُ nginx): رفعٌ مجهولٌ يُخزَّن كلُّه على قرص nginx قبل أن يصل بوّابةَ الهويّة.

بوّابةُ ‏D916 تردّ رفعاً بلا توكنٍ 401 قبل البايت الأوّل — لكنّ ‏`location /api/` كان يخزّن جسمَ الطلب كلَّه (‏proxy_request_buffering
افتراضاً on، وحتى 80M) قبل أن يمرّره: قِيس على الخادم بكاشف التسليم — 50 م.ب معلنةٌ بلا توكن إلى ‏settings/avatar و‏library/upload ⇐
لا ردّ في 12 ثانية (nginx ينتظر الجسم)، بينما ‏/api/v1/backups/ (بلا تخزين) ⇐ 401 في الحال.

يُشغَّل nginx نفسُه محلّياً بإعداد المستودع، وخلفه خادمٌ يردّ 401 فورَ الرأس دون أن يقرأ الجسم (كبوّابة ‏D916):
  ١ ‏http: رفعٌ يعلن 50 م.ب ولا يُرسل إلا رأسَه إلى ‏/api/v1/settings/avatar و‏/api/v1/library/upload ⇒ 401 في أقلَّ من ثانيتين
  ٢ ‏https بالقالب: كذلك
  ٣ والطلباتُ العاديّة كما كانت: ‏GET و‏POST بجسمٍ صغيرٍ يصلان التطبيقَ كاملين (200)

    python3 scripts/audit/nginx_unbuffered_d921.py
"""
import os
import pathlib
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


NGINX = shutil.which("nginx") or ("/usr/sbin/nginx" if os.path.exists("/usr/sbin/nginx") else None)
if not NGINX or not shutil.which("openssl"):
    print("… تعذّر الفحص: nginx أو openssl غيرُ متاح هنا")
    sys.exit(0)


class Gate(BaseHTTPRequestHandler):
    """كبوّابة ‏D916: رفعٌ متعدّدُ الأجزاء بلا توكن ⇐ 401 فوراً بلا قراءة الجسم؛ وما سواه يُقرأ ويُردّ 200."""
    protocol_version = "HTTP/1.1"

    def _reply(self, code, body=b"{}"):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.headers.get("Content-Type", "").startswith("multipart/") and not self.headers.get("Authorization"):
            self._reply(401, b'{"detail":"Not authenticated"}')
            self.close_connection = True
            return
        n = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(n)
        self._reply(200, b'{"ok":true}')

    def do_GET(self):
        self._reply(200, b'{"ok":true}')

    def log_message(self, *a):
        pass


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


up = ThreadingHTTPServer(("127.0.0.1", 0), Gate)
threading.Thread(target=up.serve_forever, daemon=True).start()
UP = f"http://127.0.0.1:{up.server_address[1]}"
P80, P443 = free_port(), free_port()
ng = (ROOT / "docker/nginx.conf").read_text(encoding="utf-8")
app = (ROOT / "docker/nginx-app.conf").read_text(encoding="utf-8")
tpl = (ROOT / "docker/nginx-https.conf.template").read_text(encoding="utf-8")
T = pathlib.Path(tempfile.mkdtemp(prefix="sp_d921_"))
for d in ("conf.d", "ssl/live/example.org", "www", "logs"):
    (T / d).mkdir(parents=True, exist_ok=True)


def sub(s):
    return (s.replace("http://backend:8000", UP).replace("http://frontend:3000", UP)
            .replace("/etc/nginx/ssl/", f"{T}/ssl/").replace("/etc/nginx/sp-app.conf", f"{T}/sp-app.conf")
            .replace("/var/www/certbot", f"{T}/www").replace("listen 80", f"listen 127.0.0.1:{P80}").replace("listen 443", f"listen 127.0.0.1:{P443}"))


(T / "conf.d/default.conf").write_text(sub(ng), encoding="utf-8")
(T / "sp-app.conf").write_text(sub(app), encoding="utf-8")
subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=example.org",
                "-addext", "subjectAltName=DNS:example.org", "-keyout", str(T / "ssl/live/example.org/privkey.pem"),
                "-out", str(T / "ssl/live/example.org/fullchain.pem")], capture_output=True)
(T / "ssl/https.conf").write_text(sub(tpl.replace("@DOMAIN@", "example.org")), encoding="utf-8")
(T / "nginx.conf").write_text(
    f"pid {T}/nginx.pid; error_log {T}/logs/e.log; daemon on; events {{}}\n"
    f"http {{ access_log off; client_body_temp_path {T}/logs; proxy_temp_path {T}/logs; fastcgi_temp_path {T}/logs; "
    f"uwsgi_temp_path {T}/logs; scgi_temp_path {T}/logs; include {T}/conf.d/*.conf; }}\n", encoding="utf-8")
st = subprocess.run([NGINX, "-p", str(T), "-c", str(T / "nginx.conf")], capture_output=True, text=True)
if st.returncode != 0:
    check(False, "nginx يعمل بإعداد المستودع", (st.stderr.strip().splitlines() or ["?"])[-1][:200])
    sys.exit(1)
time.sleep(0.5)


def raw(path, https=False, declared=50 * 1024 * 1024, body=b"--b\r\n", ctype="multipart/form-data; boundary=b", timeout=6.0):
    t0 = time.monotonic()
    s = socket.create_connection(("127.0.0.1", P443 if https else P80), timeout=timeout)
    if https:
        ctx = ssl.create_default_context(cafile=str(T / "ssl/live/example.org/fullchain.pem"))
        s = ctx.wrap_socket(s, server_hostname="example.org")
    try:
        host = "example.org" if https else "127.0.0.1"
        s.sendall((f"POST {path} HTTP/1.1\r\nHost: {host}\r\nContent-Type: {ctype}\r\nContent-Length: {declared}\r\nConnection: close\r\n\r\n").encode() + body)
        s.settimeout(timeout)
        line = s.recv(200).split(b"\r\n", 1)[0].decode("latin-1", "replace")
    except (socket.timeout, TimeoutError):
        line = "لا ردّ"
    finally:
        s.close()
    return line, time.monotonic() - t0


try:
    for https, lab in ((False, "١ ‏http"), (True, "٢ ‏https بالقالب")):
        res = {p: raw(p, https) for p in ("/api/v1/settings/avatar", "/api/v1/library/upload")}
        check(all(" 401" in l and dt < 2 for l, dt in res.values()),
              f"{lab}: رفعٌ يعلن 50 م.ب بلا توكن ⇒ 401 فوراً — nginx لا يخزّن الجسمَ قبل البوّابة",
              " · ".join(f"{p.split('/api/v1/')[1]}: {l or '—'} بعد {dt:.1f} ث" for p, (l, dt) in res.items()))
    small = b'{"x":1}'
    l1, _ = raw("/api/v1/notes", declared=len(small), body=small, ctype="application/json")
    check(" 200" in l1, "٣ والطلباتُ العاديّة كما كانت: جسمٌ صغيرٌ يصل التطبيقَ كاملاً", l1)
finally:
    subprocess.run([NGINX, "-p", str(T), "-c", str(T / "nginx.conf"), "-s", "stop"], capture_output=True)
    up.shutdown()
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
