#!/usr/bin/env python3
"""حارسُ D917 — التدقيق F-47: الصفحةُ الأولى «/» وأصولُ التطبيق بلا ترويسات الأمان.

قاعدةُ nginx: الموضعُ (‏location) الذي يعرّف ‎add_header‎ واحدةً لا يرث شيئاً من ترويسات الخادم. و‏`location = /` يعرّف
‎Cache-Control‎ (‏index.html بلا تخزين)، وموضعُ الأصول يعرّف ‎Cache-Control "public"‎ — فكانت الصفحةُ الأولى تُخدَم بلا
‎X-Frame-Options‎ (تأطيرُها في موقعٍ آخر ممكن) ولا ‎nosniff‎ ولا ‎COOP‎، والأصولُ بلا ‎nosniff‎ — على http وعلى https معاً.

يُشغَّل nginx نفسُه محلّياً بإعدادَي المستودع (‏http بالأرقام · وhttps بالقالب وشهادةِ اختبار) وخلفهما خادمٌ مصطنع، ويُقاس:
  ١ ‏http: «/» و«/portfolio» وأصلٌ ‏/assets/*.js تحمل الترويساتِ الخمس — وتخزينُ كلٍّ كما كان (‏/ بلا تخزين · الأصلُ public)
  ٢ ‏https بالاسم: كذلك — وHSTS على ردود الواجهة البرمجيّة (من رأس الخادم)
  ٣ ردودُ الواجهة البرمجيّة تحملها كما كانت (لا تراجع)

    python3 scripts/audit/nginx_headers_d917.py
"""
import http.client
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
SEC = ("x-frame-options", "x-content-type-options", "referrer-policy", "permissions-policy", "cross-origin-opener-policy")


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


NGINX = shutil.which("nginx") or ("/usr/sbin/nginx" if os.path.exists("/usr/sbin/nginx") else None)
if not NGINX or not shutil.which("openssl"):
    print("… تعذّر الفحص: nginx أو openssl غيرُ متاح هنا")
    sys.exit(0)


class Stub(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"<!doctype html><title>x</title>" if not self.path.startswith("/api/") else b'{"ok":true}'
        ct = "application/javascript" if self.path.endswith(".js") else ("application/json" if self.path.startswith("/api/") else "text/html")
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


stub = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
threading.Thread(target=stub.serve_forever, daemon=True).start()
UP = f"http://127.0.0.1:{stub.server_address[1]}"
P80, P443 = free_port(), free_port()
ng = (ROOT / "docker/nginx.conf").read_text(encoding="utf-8")
app = (ROOT / "docker/nginx-app.conf").read_text(encoding="utf-8")
tpl = (ROOT / "docker/nginx-https.conf.template").read_text(encoding="utf-8")
T = pathlib.Path(tempfile.mkdtemp(prefix="sp_d917_"))
for d in ("conf.d", "ssl/live/example.org", "www", "logs"):
    (T / d).mkdir(parents=True, exist_ok=True)


def sub(s):
    return (s.replace("http://backend:8000", UP).replace("http://frontend:3000", UP)
            .replace("/etc/nginx/ssl/", f"{T}/ssl/").replace("/etc/nginx/sp-app.conf", f"{T}/sp-app.conf")
            .replace("/var/www/certbot", f"{T}/www").replace("listen 80", f"listen 127.0.0.1:{P80}").replace("listen 443", f"listen 127.0.0.1:{P443}"))


(T / "conf.d/default.conf").write_text(sub(ng), encoding="utf-8")
(T / "sp-app.conf").write_text(sub(app), encoding="utf-8")
subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=example.org",
                "-addext", "subjectAltName=DNS:example.org,DNS:www.example.org",
                "-keyout", str(T / "ssl/live/example.org/privkey.pem"), "-out", str(T / "ssl/live/example.org/fullchain.pem")],
               capture_output=True)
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


def head(path, https=False):
    if https:
        ctx = ssl.create_default_context(cafile=str(T / "ssl/live/example.org/fullchain.pem"))
        c = http.client.HTTPSConnection("127.0.0.1", P443, timeout=10, context=ctx)
        c.sock = ctx.wrap_socket(socket.create_connection(("127.0.0.1", P443), timeout=10), server_hostname="example.org")
    else:
        c = http.client.HTTPConnection("127.0.0.1", P80, timeout=10)
    c.request("GET", path, headers={"Host": "example.org" if https else "127.0.0.1"})
    r = c.getresponse()
    r.read()
    h = {k.lower(): v for k, v in r.getheaders()}
    c.close()
    return r.status, h


try:
    for https, lab in ((False, "١ ‏http بالأرقام"), (True, "٢ ‏https بالاسم")):
        res = {p: head(p, https) for p in ("/", "/portfolio", "/assets/index-abc.js", "/api/v1/health")}
        miss = {p: [k for k in SEC if k not in h] for p, (s, h) in res.items() if p != "/api/v1/health"}
        cache_ok = "no-store" in res["/"][1].get("cache-control", "") and "public" in res["/assets/index-abc.js"][1].get("cache-control", "")
        check(all(s == 200 for s, _ in res.values()) and not any(miss.values()) and cache_ok,
              f"{lab}: «/» و«/portfolio» والأصلُ تحمل ترويساتِ الأمان الخمس، وتخزينُ «/» والأصلِ كما كان",
              "ناقص: " + "؛ ".join(f"{p} {m}" for p, m in miss.items() if m) if any(miss.values()) else "كاملة")
        api = res["/api/v1/health"][1]
        check(all(k in api for k in SEC) and (("strict-transport-security" in api) if https else True),
              f"{lab}: ردودُ الواجهة البرمجيّة تحملها كما كانت" + (" — وHSTS" if https else ""),
              api.get("strict-transport-security", "") if https else "")
finally:
    subprocess.run([NGINX, "-p", str(T), "-c", str(T / "nginx.conf"), "-s", "stop"], capture_output=True)
    stub.shutdown()
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
