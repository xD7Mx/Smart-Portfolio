#!/usr/bin/env python3
"""حارسُ D875 — https بالاسم mahfazati.org: شهادةٌ موثوقةٌ تتجدّد وحدها، ولا يسقط الموقعُ في أيّ خطوةٍ منها.

المالك 2026-12-02: «نطاقٌ باسمي» ثمّ «سأعتمد نصيحتك» (‏Cloudflare، سجلُّ A إلى خادم Lightsail، والسحابةُ رمادية).
وكانت كلمةُ المرور وتوكنُ الجلسة تسافر مكشوفةً على http.

  ١ خادمُ https يضمّ مواقعَ التطبيق نفسَها حرفاً بحرف (‏docker/nginx-app.conf = جسمُ خادم http) — فلا يختلف ما يُخدَم بالاسم عمّا بالأرقام.
  ٢ ‏nginx.conf: مسارُ التحدّي، وخادمُ الأرقام افتراضيٌّ يبقى على http، وملفُّ https يُضمّ بنمطٍ يقبل الغياب (لا يسقط قبل الشهادة).
  ٣ القالب: http بالاسم → https عدا التحدّي، وwww → الاسمُ المجرّد، وTLS 1.2/1.3، وHSTS سنةً (‏D967) بلا اسمٍ فرعيّ —
    ولا يُوضع إلا بعد أن تنجح تجربةُ التجديد (٥و).
  ٤ ‏nginx -t حقيقيٌّ على الإعداد قبل الشهادة وبعدها (بشهادةٍ ذاتيّةٍ للاختبار).
  ٥ سكربتُ الإعداد بين بدائل: الاسمُ لا يشير إلينا ← لا طلب؛ تجربةُ الاختبار تفشل ← لا طلبَ حقيقيّ؛ ‏nginx -t يرفض أو https لا يردّ ← يُرفع
    ملفُّ https ويعود nginx؛ والنجاحُ يضع سطرَ تجديدٍ واحداً لا يتكرّر — ولا إيميلَ يخرج إلى Let's Encrypt.
  ٦ المفتاحُ الخاصّ والشهادةُ خارج المستودع (‏.gitignore)، والمهمّةُ على الخادم الجديد وحدَه بلا أسرار.

    python3 scripts/audit/https_d875.py
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
ng = (ROOT / "docker/nginx.conf").read_text(encoding="utf-8")
app = (ROOT / "docker/nginx-app.conf").read_text(encoding="utf-8")
tpl = (ROOT / "docker/nginx-https.conf.template").read_text(encoding="utf-8")
dc = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
wf = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
setup = (ROOT / "scripts/ops/https_setup.sh").read_text(encoding="utf-8")
renew = (ROOT / "scripts/ops/https_renew.sh").read_text(encoding="utf-8")
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


# ── ١ مواقعٌ واحدة
lines = ng.split("\n")
start = lines.index("server {")                       # ‏D976: قبله ‏map ‏$sp_hsts (سياقُ http)
end = lines.index("}", start)
http_body = [l for l in lines[start + 1:end] if not re.match(r"\s*(listen |server_name |location /\.well-known/acme-challenge/)", l)
             and not l.strip().startswith("# ‏D875") and "منسوخةٌ حرفيّاً في docker/nginx-app.conf" not in l]
app_body = [l for l in app.split("\n") if not l.startswith("# ")]


def norm(ls):
    return "\n".join(ls).strip("\n")


check(norm(http_body) == norm(app_body) and "location /api/" in app and "location = /api/v1/market/stream" in app,
      "١ مواقعُ التطبيق لخادم https هي جسمُ خادم http حرفاً بحرف", f"{len(app_body)} سطراً")

# ── ٢ nginx.conf
check("listen 80 default_server;" in ng and "location /.well-known/acme-challenge/ { root /var/www/certbot; }" in ng
      and ng.rstrip().endswith("include /etc/nginx/ssl/https.con[f];") and ng.count("server {") == 1,
      "٢ خادمُ الأرقام افتراضيٌّ على http، ومسارُ التحدّي، وملفُّ https بنمطٍ يقبل الغياب")
check("./docker/nginx-app.conf:/etc/nginx/sp-app.conf:ro" in dc and "./docker/certbot-www:/var/www/certbot:ro" in dc
      and "./docker/ssl:/etc/nginx/ssl:ro" in dc,
      "٢ب ‏nginx يُربط بمواقع التطبيق ومجلّد التحدّي والشهادة — للقراءة فقط")

# ── ٣ القالب
check("return 301 https://@DOMAIN@$request_uri;" in tpl and tpl.count("location /.well-known/acme-challenge/ { root /var/www/certbot; }") == 1
      and "server_name www.@DOMAIN@;" in tpl and "ssl_protocols TLSv1.2 TLSv1.3;" in tpl
      and "Strict-Transport-Security" not in "".join(l for l in tpl.splitlines() if not l.lstrip().startswith("#")) and "max-age=604800" not in tpl and "includeSubDomains" not in tpl.split("# ")[0] + "".join(
          l for l in tpl.splitlines() if not l.lstrip().startswith("#"))
      and "include /etc/nginx/sp-app.conf;" in tpl and "/etc/nginx/ssl/live/@DOMAIN@/fullchain.pem" in tpl and "http2 on" not in tpl,
      "٣ القالب: http بالاسم → https عدا التحدّي، وwww → المجرّد، وTLS 1.2/1.3 — و‏HSTS ليس فيه (يُرسل من المواقع)")

# ‏٣ب (‏D967 · ‏D976): ‏HSTS سنةً على https وحده وبلا أسماءٍ فرعيّة، وفي كلّ موضعٍ يعرّف ‏add_header (الموضعُ لا يرث ترويساتِ الخادم —
# فكان في خادم https وحده ولم يُرسل قطّ: قِيس بعد ‏https_setup 2026-12-08 «HSTS: » فارغاً)
import re as _re
mp = _re.search(r'map \$scheme \$sp_hsts \{\s*https\s+"max-age=31536000";\s*default\s+"";\s*\}', ng)
def blocks_ok(txt):
    xf = txt.count('add_header X-Frame-Options "SAMEORIGIN" always;')
    return xf >= 4 and txt.count("add_header Strict-Transport-Security $sp_hsts always;") == xf and "includeSubDomains" not in txt.replace("# ", "")
check(bool(mp) and ng.index("map $scheme") < ng.index("server {") and blocks_ok(app) and blocks_ok(ng),
      "٣ب ‏HSTS سنةً على https وحده (‏map بالبروتوكول)، في كلّ موضعٍ يعرّف ترويساته — بلا أسماءٍ فرعيّة")

# ── ٤ nginx -t حقيقيّ
NGINX = shutil.which("nginx")
if not NGINX or not shutil.which("openssl"):
    print("SKIP ٤ ‏nginx -t — لا nginx أو openssl هنا")
else:
    with tempfile.TemporaryDirectory() as td:
        T = pathlib.Path(td)
        (T / "conf.d").mkdir(); (T / "ssl/live/example.org").mkdir(parents=True); (T / "www").mkdir(); (T / "logs").mkdir()
        sub = lambda s: (s.replace("http://backend:8000", "http://127.0.0.1:8000").replace("http://frontend:3000", "http://127.0.0.1:3000")
                         .replace("/etc/nginx/ssl/", f"{T}/ssl/").replace("/etc/nginx/sp-app.conf", f"{T}/sp-app.conf")
                         .replace("/var/www/certbot", f"{T}/www").replace("listen 80", "listen 18080").replace("listen 443", "listen 18443"))
        (T / "conf.d/default.conf").write_text(sub(ng))
        (T / "sp-app.conf").write_text(sub(app))
        (T / "nginx.conf").write_text(f"pid {T}/nginx.pid; error_log {T}/logs/e.log; events {{}}\n"
                                      f"http {{ access_log off; client_body_temp_path {T}/logs; proxy_temp_path {T}/logs; "
                                      f"fastcgi_temp_path {T}/logs; uwsgi_temp_path {T}/logs; scgi_temp_path {T}/logs; include {T}/conf.d/*.conf; }}\n")
        r0 = subprocess.run([NGINX, "-t", "-p", str(T), "-c", str(T / "nginx.conf")], capture_output=True, text=True)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=example.org",
                        "-keyout", str(T / "ssl/live/example.org/privkey.pem"), "-out", str(T / "ssl/live/example.org/fullchain.pem")],
                       capture_output=True)
        (T / "ssl/https.conf").write_text(sub(tpl.replace("@DOMAIN@", "example.org")))
        r1 = subprocess.run([NGINX, "-t", "-p", str(T), "-c", str(T / "nginx.conf")], capture_output=True, text=True)
        check(r0.returncode == 0 and r1.returncode == 0,
              "٤ ‏nginx -t يقبل الإعدادَ قبل الشهادة (ملفُّ https غائب) وبعدها (بالقالب وشهادةٍ للاختبار)",
              (r0.stderr + r1.stderr).strip().splitlines()[-1][:160] if (r0.returncode or r1.returncode) else "")

# ── ٥ سكربتُ الإعداد بين بدائل
STUBS = {
    "curl": r'''#!/usr/bin/env bash
url="${@: -1}"; echo "curl $*" >> "$LOG"
case "$url" in
  *checkip*) echo "$MYIP" ;;
  *acme-challenge/*) f="$WEB/.well-known/acme-challenge/${url##*/}"; [ -z "${STUB_NO_ACME:-}" ] && [ -f "$f" ] && cat "$f" ;;
  https://*api/v1/health) for a in "$@"; do [ "$a" = "-w" ] && { [ -n "${STUB_HTTPS_DOWN:-}" ] && printf 000 || printf 200; exit 0; }; done ;;
  *) for a in "$@"; do [ "$a" = "-w" ] && { printf 200; exit 0; }; done ;;
esac
exit 0
''',
    "getent": r'''#!/usr/bin/env bash
echo "${STUB_DNS_IP:-$MYIP} STREAM $2"
''',
    "docker": r'''#!/usr/bin/env bash
echo "docker $*" >> "$LOG"
case "$*" in *"nginx -t"*) [ -n "${STUB_NGINX_BAD:-}" ] && [ -f "$SSL/https.conf" ] && { echo "nginx: [emerg] bad"; exit 1; }; echo "syntax is ok" ;; esac
exit 0
''',
    "certbot": r'''#!/usr/bin/env bash
echo "certbot $*" >> "$LOG"
case "$*" in
  --version) echo "certbot 2.9.0" ;;
  renew*--dry-run*) [ -n "${STUB_RENEW_FAIL:-}" ] && exit 1; exit 0 ;;
  *--dry-run*) [ -n "${STUB_DRY_FAIL:-}" ] && exit 1; exit 0 ;;
  *certonly*) mkdir -p "$SSL/live/$DOMAIN"; echo cert > "$SSL/live/$DOMAIN/fullchain.pem"; echo "Successfully received certificate." ;;
esac
''',
    "openssl": "#!/usr/bin/env bash\necho 'notAfter=Mar  2 00:00:00 2027 GMT'\n",
    "crontab": r'''#!/usr/bin/env bash
F="$CRONF"; if [ "$1" = "-l" ]; then [ -f "$F" ] && cat "$F" || exit 1; else t="$(cat)"; printf '%s\n' "$t" > "$F"; fi
''',
}


def world(T):
    stubs = T / "stubs"; stubs.mkdir()
    for n, b in STUBS.items():
        (stubs / n).write_text(b); (stubs / n).chmod(0o755)
    root = T / "Smart-Portfolio"
    (root / "docker").mkdir(parents=True)
    (root / "scripts/ops").mkdir(parents=True)
    shutil.copy(ROOT / "docker/nginx-https.conf.template", root / "docker/")
    (T / "cron").write_text("0 3 * * * other-job\n")
    return {"PATH": f"{stubs}:/usr/bin:/bin", "HOME": str(T), "SP_ROOT": str(root), "SP_TEST": "1", "LOG": str(T / "log"),
            "MYIP": "54.166.50.98", "WEB": str(root / "docker/certbot-www"), "SSL": str(root / "docker/ssl"), "DOMAIN": "mahfazati.org",
            "CRONF": str(T / "cron"), "SP_CB_WORK": str(T / "w"), "SP_CB_LOGS": str(T / "l"), "LANG": "C.UTF-8"}, root


def run(env, **extra):
    r = subprocess.run(["bash", str(ROOT / "scripts/ops/https_setup.sh")], env={**env, **extra}, capture_output=True, text=True, timeout=120)
    log = pathlib.Path(env["LOG"]).read_text() if pathlib.Path(env["LOG"]).exists() else ""
    return r, log


res = {}
for case, extra in (("dns", {"STUB_DNS_IP": "104.21.1.1"}), ("acme", {"STUB_NO_ACME": "1"}), ("dry", {"STUB_DRY_FAIL": "1"}),
                    ("ngx", {"STUB_NGINX_BAD": "1"}), ("down", {"STUB_HTTPS_DOWN": "1"}), ("renew", {"STUB_RENEW_FAIL": "1"}), ("ok", {})):
    with tempfile.TemporaryDirectory() as td:
        T = pathlib.Path(td)
        env, root = world(T)
        r, log = run(env, **extra)
        conf = (root / "docker/ssl/https.conf")
        extra2 = None
        if case == "ok":
            r2, _ = run(env)
            extra2 = (r2.returncode, (T / "cron").read_text())
        res[case] = (r.returncode, log, conf.exists(), conf.read_text() if conf.exists() else "", (T / "cron").read_text(), r.stdout + r.stderr, extra2)

d = res["dns"]
check(d[0] == 2 and "certbot" not in d[1] and "docker" not in d[1] and "السحابةُ رماديّة" in d[5],
      "٥ الاسمُ يشير إلى غير خادمنا (سحابةٌ برتقاليّة أو سجلٌّ خاطئ) ← لا nginx ولا طلبَ شهادة، ويُقال ما يُصلَح")
a, dr = res["acme"], res["dry"]
check(a[0] != 0 and "certonly" not in a[1] and dr[0] != 0 and dr[1].count("certonly") == 1 and "--dry-run" in dr[1] and not dr[2],
      "٥ب مسارُ التحدّي لا يصل ← لا طلب؛ وتجربةُ خادم الاختبار تفشل ← لا طلبَ حقيقيّاً على حدود Let's Encrypt")
n, dn = res["ngx"], res["down"]
check(n[0] != 0 and not n[2] and dn[0] != 0 and not dn[2] and "nginx -s reload" in dn[1] and "الموقعُ على http كما كان" in dn[5],
      "٥ج ‏nginx -t يرفض أو https لا يردّ بعد التفعيل ← يُرفع ملفُّ https ويعود nginx، والموقعُ على http كما كان")
o = res["ok"]
check(o[0] == 0 and o[2] and "server_name mahfazati.org;" in o[3] and "@DOMAIN@" not in o[3]
      and o[4].count("# sp-certbot-renew") == 1 and "other-job" in o[4] and o[6][0] == 0 and o[6][1].count("# sp-certbot-renew") == 1
      and "--register-unsafely-without-email" in o[1] and "@" not in re.sub(r"@DOMAIN@", "", " ".join(l for l in o[1].splitlines() if l.startswith("certbot")))
      and o[1].index("--dry-run") < o[1].rindex("certbot certonly") and "--keep-until-expiring" in o[1],
      "٥د النجاح: ملفُّ https بالاسم، وسطرُ تجديدٍ واحدٌ لا يتكرّر بالإعادة وباقي الجدول كما هو — ولا إيميلَ يخرج", o[5][-200:] if o[0] else "")

# ‏٥و (‏D967): ‏HSTS سنة ⇒ لا يُوضع موقعُ https إلا بعد أن تنجح تجربةُ التجديد نفسِه، وإلا بقي ما كان
rn = res["renew"]
check(rn[0] != 0 and not rn[2] and "certbot renew --dry-run --cert-name mahfazati.org" in rn[1]
      and o[0] == 0 and o[1].index("certbot renew --dry-run") > o[1].rindex("certbot certonly")
      and "--config-dir" in o[1].split("certbot renew --dry-run", 1)[1].splitlines()[0],
      "٥و ‏HSTS سنة: تجربةُ التجديد بعد الشهادة وقبل التفعيل — تفشل ⇒ لا يُوضع ملفُّ https والموقعُ كما كان", rn[5][-160:] if rn[0] == 0 else "")

# ‏٥هـ (‏D877 · قِيس على الخادم): الخادمُ لا يصل نفسَه بعنوانه العامّ — فكلُّ فحصٍ من داخله على 127.0.0.1 بالاسم نفسِه
check(all("--resolve mahfazati.org:80:127.0.0.1" in l or "--resolve mahfazati.org:443:127.0.0.1" in l
          for l in o[1].splitlines() if l.startswith("curl ") and "mahfazati.org" in l)
      and sum(1 for l in o[1].splitlines() if l.startswith("curl ") and "mahfazati.org" in l) >= 4
      and not re.search(r'curl[^\n]*"https?://\$DOMAIN', setup.replace('"${LOCAL80[@]}" "http://$DOMAIN', "").replace('"${LOCAL443[@]}" "https://$DOMAIN', "").replace('"${LOCAL443[@]}" "https://www.$DOMAIN', "")),
      "٥هـ كلُّ فحصٍ من الخادم لنفسه على 127.0.0.1 بالاسم (لا بعنوانه العامّ الذي لا يصله) — والخارجُ تثبته تجربةُ Let's Encrypt")

# ── ٦ الأسرار والمهمّة
cb_setup = re.search(r'CB=\((.*)\)', setup).group(1)
check("docker/ssl/" in gi and "docker/certbot-www/" in gi and '--config-dir "$SSL" --work-dir /var/lib/sp-certbot --logs-dir /var/log/sp-certbot' in renew
      and '--work-dir "${SP_CB_WORK:-/var/lib/sp-certbot}" --logs-dir "${SP_CB_LOGS:-/var/log/sp-certbot}"' in cb_setup
      and '--deploy-hook "docker exec sp_nginx nginx -s reload"' in renew
      and "https_setup)" in wf and 'bash scripts/ops/https_setup.sh ;;' in wf
      and '[ "$H" = new ] || { echo "✘ $T تُشغَّل على الخادم الجديد (host=new)"; exit 2; }\n              bash scripts/ops/https_setup.sh' in wf,
      "٦ الشهادةُ ومفتاحُها خارج المستودع، والتجديدُ بنفس مجلّدات الإعداد ويُعيد nginx، والمهمّةُ على الخادم الجديد وحدَه")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
