#!/usr/bin/env python3
"""حارسُ D874 — النقلُ إلى Lightsail: يُنقل كلُّ شيءٍ بلا سرٍّ يمرّ عبر أحد، ولا يعمل تطبيقان كاملان معاً، وإن تعثّر التحويلُ عاد القديم.

المالك 2026-12-02: «ب، لأنّي أثق بأمازون أكثر» · «لنبدأ حبّةً حبّة حتى نكون سليمين بلا أخطاء — لا تعتمد عليّ فلستُ خبيراً».

  ١ سيرُ العمل: مُدخَلُ host (‏new افتراضاً · old) يوجّه المهمّةَ إلى مشغّل خادمها، والواجهةُ تُبنى على GitHub كما كانت، وكلُّ مهمّة نقلٍ
    ترفض الخادمَ الآخر، وسرّا النسخ لا يصلان غيرَ backup_setup.
  ٢ التجهيز (‏lightsail_bootstrap.sh): رمزُ تسجيل المشغّل يُلصق مخفيّاً ويمرّ في البيئة لا في سطر الأمر ولا يُطبع — ويُقبل الرمزُ وحده أو
    سطرُ ‎config.sh‎ كاملاً — وذاكرةٌ احتياطيةٌ وسقفٌ لسجلّات الحاويات، ويُعاد بلا ضرر.
  ٣ الثقةُ بين الخادمين: مفتاحُ النقل يُقبل من عنوان القديم وحدَه بلا تمريرِ منافذ، ولا يمسّ مفاتيحَ الخادم الأخرى، ويُرفض كلُّ مدخلٍ
    غيرِ «عنوان + ssh-ed25519»، ويُزال بعد الاطمئنان.
  ٤ ما يُنقل يُجرد من git نفسِه: ‏.env والبياناتُ والمكتبةُ بأسمائها العربية ومسافاتها — بلا node_modules ولا __pycache__ ولا السجلّات.
  ٥ الدورةُ كاملةً بين «خادمين» على هذا الجهاز (‏ssh ودوكر وcrontab بدائلُ تسجّل ما يُطلب منها — وrsync وgit حقيقيّان):
      أ  push: يصل كلُّ شيءٍ ويعمل الجديدُ في وضع التجربة (لا جدولةَ ولا تلغرام)، والقديمُ لا يُوقَف.
      ب  cutover يتعثّر في الاستعادة ← يعود القديمُ وموعدُ نسخه، والجديدُ إلى وضع التجربة.
      ج  cutover وصفوفٌ لا تتطابق ← لا تحويل، ويعود القديم.
      د  cutover سليم ← الجديدُ كاملٌ ومعه النسخُ الليليّ، والقديمُ واقفٌ بلا موعد نسخ.
  ٦ عدُّ الصفوف واحدٌ في النسخ والنقل طرفَيه.

    python3 scripts/audit/migrate_d874.py
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
OPS = ROOT / "scripts/ops"
wf = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
boot = (OPS / "lightsail_bootstrap.sh").read_text(encoding="utf-8")
mig = (OPS / "migrate.sh").read_text(encoding="utf-8")
rem = (OPS / "migrate_remote.sh").read_text(encoding="utf-8")
bk = (OPS / "backup.sh").read_text(encoding="utf-8")
# ‏D892: كلُّ سرٍّ مقيَّدٌ بمهمّته «${{ inputs.task == 'X' && secrets.Y || '' }}» — وهذه الأربعةُ وحدها
SECRETS = {("backup_setup", "GDRIVE_TOKEN"), ("backup_setup", "BACKUP_PASSPHRASE"), ("mail_setup", "SES_SMTP_USER"), ("mail_setup", "SES_SMTP_PASSWORD"),
           ("ibkr_setup", "IBKR_PAPER_USER"), ("ibkr_setup", "IBKR_PAPER_PASS"),
           ("ibkr_setup", "IBKR_LIVE_USER"), ("ibkr_setup", "IBKR_LIVE_PASS")}   # ‏D1064: سرّا حساب IBKR التجريبيّ لمهمّة ربطه وحدها
_gated = re.findall(r"\$\{\{ inputs\.task == '(\w+)' && (?:\(inputs\.probe_name == 'live' \|\| inputs\.probe_name == 'live-ask'\) && )?secrets\.(\w+) \|\| '' \}\}", wf)
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


# ── ١ سيرُ العمل
host = wf[wf.index("      host:"):wf.index("concurrency:")]
# فروعُ النقل وحدها — من أوّلها حتى الفرع الذي يليها (‏D875: أُضيف https_setup بعدها فدخل العدَّ خطأً — قِيس في اللجنة)
_mc = wf.index("            migrate_prep|migrate_push")
mig_case = wf[_mc:wf.index("            migrate_finish)", _mc)]
mig_case += wf[wf.index("            migrate_finish)"):wf.index(";;", wf.index("            migrate_finish)")) + 2]
check("default: new" in host and "- new" in host and "- old" in host
      and """runs-on: ${{ inputs.host == 'old' && fromJSON('["self-hosted","smart-portfolio"]') || fromJSON('["self-hosted","sp-lightsail"]') }}""" in wf
      and "runs-on: ubuntu-latest" in wf[wf.index("  build_web:"):wf.index("  run:")]
      and "H: ${{ inputs.host }}" in wf,
      "١ ‏host يوجّه المهمّةَ إلى مشغّل خادمها (الجديدُ افتراضاً)، والواجهةُ تُبنى على GitHub كما كانت")
check(mig_case.count('[ "$H" = old ] ||') == 1 and mig_case.count('[ "$H" = new ] ||') == 2
      and 'bash scripts/ops/migrate.sh "${T#migrate_}"' in mig_case and 'migrate_remote.sh trust "$P"' in mig_case
      and "migrate_remote.sh untrust" in mig_case
      # ‏D892: كلُّ سرٍّ مقيَّدٌ بمهمّته (النسخُ لـbackup_setup والبريدُ لـmail_setup) — فلا سرَّ يصل مهمّةَ نقل
      and wf.count("secrets.") == len(_gated) and set(_gated) == SECRETS and not any(t.startswith("migrate") for t, _ in _gated),
      "١ب كلُّ مهمّة نقلٍ ترفض الخادمَ الآخر، ولا سرَّ يصلها")

# ── ٢ التجهيز
rn = boot[boot.index("runner() {"):boot.index("\ncase ")]
check("IFS= read -rs RAW < /dev/tty" in rn and 'ACTIONS_RUNNER_INPUT_TOKEN="$TOKEN" ./config.sh' in rn and not re.search(r'--token\s+"?\$', boot)
      and not re.search(r"echo[^\n]*\$(TOKEN|RAW)\b", boot) and "set -x" not in boot and '--labels "$LABEL"' in rn and 'LABEL="sp-lightsail"' in boot
      and 'TOKEN=""' in rn and 'RAW=""' in rn and '[ -f "$RD/.runner" ]' in rn,
      "٢ رمزُ التسجيل يُلصق مخفيّاً ويمرّ في البيئة لا في سطر الأمر ولا يُطبع، ويُمحى بعده — والمشغّلُ المسجَّلُ لا يُعاد")
py = re.search(r"python3 -c '\n(.*?)'\)\"", rn, flags=re.S).group(1)
tok = "AABCDEFGHIJKLMNOPQRSTUVWXY2"


def extract(s):
    return subprocess.run([sys.executable, "-c", py], input=s, capture_output=True, text=True).stdout.strip()


got = [extract(tok), extract(f"  {tok}\n"), extract(f"./config.sh --url https://github.com/xD7Mx/Smart-Portfolio --token {tok}"), extract("")]
check(got == [tok, tok, tok, ""], "٢ب يُقبل الرمزُ وحده أو بمسافاتٍ وسطر، أو سطرُ config.sh كاملاً — والفارغُ لا يُسجِّل شيئاً")
check("fallocate -l 2G /swapfile" in boot and "'/swapfile none swap sw 0 0'" in boot and '"max-size":"20m"' in boot
      and "docker-compose-v2" in boot and "rsync" in boot and "gnupg" in boot and 'if [ -d "$ROOT/.git" ]' in boot
      and "NEEDRESTART_MODE=a" in boot,
      "٢ج ذاكرةٌ احتياطيةٌ 2 ج.ب تبقى بعد إعادة التشغيل، وسقفٌ لسجلّات الحاويات، وأدواتُ النقل والنسخ — ويُعاد بلا ضرر")

# ── ٣ الثقةُ بين الخادمين
KEYB = "AAAAC3NzaC1lZDI1NTE5AAAAI" + "A" * 42 + "x"
assert len(KEYB) == 68
with tempfile.TemporaryDirectory() as h:
    ak = pathlib.Path(h) / ".ssh/authorized_keys"
    ak.parent.mkdir()
    other = f"ssh-rsa AAAAB3Nza{'Q' * 40} LightsailDefaultKeyPair"
    ak.write_text(other + "\n")

    def trust(arg, sub="trust"):
        return subprocess.run(["bash", str(OPS / "migrate_remote.sh"), sub, arg], env={**os.environ, "SP_AUTH_KEYS": str(ak)},
                              capture_output=True, text=True).returncode

    ok1 = trust(f"3.93.68.195 ssh-ed25519 {KEYB} sp-migrate") == 0 and trust(f"3.93.68.195 ssh-ed25519 {KEYB}") == 0
    lines = ak.read_text().splitlines()
    mine = [l for l in lines if l.endswith(" sp-migrate")]
    good = ok1 and lines[0] == other and len(mine) == 1 and mine[0].startswith('from="3.93.68.195",no-agent-forwarding,no-X11-forwarding,no-port-forwarding ssh-ed25519 ')
    before = ak.read_text()
    bad = [f"ssh-ed25519 {KEYB}", f"3.93.68.195 ssh-rsa {KEYB}", f"3.93.68.195 ssh-ed25519 {KEYB}; rm -rf ~", f'3.93.68.195",command="x ssh-ed25519 {KEYB}',
           f"3.93.68.195 ssh-ed25519 {KEYB}\nssh-ed25519 {KEYB} evil", f"3.93.68.195 ssh-ed25519 {KEYB[:-1]}", ""]
    refused = all(trust(b) == 2 for b in bad) and ak.read_text() == before
    un = trust("", "untrust") == 0 and ak.read_text().splitlines() == [other]
check(good and refused and un, "٣ مفتاحُ النقل من عنوان القديم وحدَه بلا تمرير منافذ، ومرّةً واحدة، ومفاتيحُ الخادم الأخرى كما هي — والغريبُ يُرفض والإزالةُ لا تمسّ غيرَه",
      f"قُبل {good} · رُفض {refused} · أُزيل {un}")

# ── ٤ و٥ الدورةُ كاملةً بين «خادمين» على هذا الجهاز
STUB_SSH = r'''#!/usr/bin/env bash
while [ $# -gt 0 ]; do case "$1" in -i|-o|-p|-l|-F) shift 2 ;; -*) shift ;; *) break ;; esac; done
shift   # المضيف
cd "$RHOME" && HOME="$RHOME" STUB_SIDE=remote exec bash -c "$*"
'''
STUB_CRON = r'''#!/usr/bin/env bash
F="$CRONDIR/${STUB_SIDE:-local}"
if [ "$1" = "-l" ]; then [ -f "$F" ] && cat "$F" || exit 1; elif [ "$1" = "-" ]; then t="$(cat)"; printf '%s\n' "$t" > "$F"; else cat "$1" > "$F"; fi
'''
STUB_CURL = r'''#!/usr/bin/env bash
for a in "$@"; do [ "$a" = "-w" ] && { printf 200; exit 0; }; done; exit 0
'''
STUB_DOCKER = r'''#!/usr/bin/env bash
S="${STUB_SIDE:-local}"; echo "$S docker $*" >> "$LOG"
A="$*"
case "$1" in
  inspect) case "$A" in *sp_postgres*) echo postgres:16-alpine ;; *sp_backend*) echo smart-portfolio-backend ;;
           *sp_frontend*) echo smart-portfolio-frontend ;; *sp_nginx*) echo nginx:alpine ;; esac ;;
  image) img="${@: -1}"; if [ "$S" = local ]; then echo "sha256:$img"; elif [ -f "$IMGDIR/${img//[:\/]/_}" ]; then cat "$IMGDIR/${img//[:\/]/_}"; else exit 1; fi ;;
  save) echo "IMG:$2" ;;
  load) read -r l; img="${l#IMG:}"; echo "sha256:$img" > "$IMGDIR/${img//[:\/]/_}"; echo "Loaded image: $img" ;;
  exec)
    case "$A" in
      *pg_dump*) printf 'PGDMP-guard-dump-%s' "$(date +%N)" ;;
      *pg_restore*) [ -n "${STUB_FAIL_RESTORE:-}" ] && exit 1; cat > "$RHOME/restored.dump"; cp "$LOCAL_COUNTS" "$RHOME/counts"; cp "$LOCAL_HASHES" "$RHOME/hashes"; cp "$LOCAL_COLS" "$RHOME/cols" ;;
      *information_schema.columns*) if [ "$S" = local ]; then cat "$LOCAL_COLS"; else cat "$RHOME/cols"; fi ;;
      *md5*) if [ "$S" = local ]; then cat "$LOCAL_HASHES"; elif [ -n "${STUB_HASH_DRIFT:-}" ]; then sed 's/bbb222/bbb223/' "$RHOME/hashes"; else cat "$RHOME/hashes"; fi ;;
      *psql*) if [ "$S" = local ]; then cat "$LOCAL_COUNTS"; elif [ -n "${STUB_DRIFT:-}" ]; then sed 's/|5$/|4/' "$RHOME/counts"; else cat "$RHOME/counts"; fi ;;
      *SCHEDULER_ENABLED*) echo true ;;
      *TELEGRAM_ENABLED*) echo true ;;
    esac ;;
esac
exit 0
'''


def make_world(T):
    stubs, crondir, imgdir = T / "stubs", T / "cron", T / "imgs"
    for d in (stubs, crondir, imgdir):
        d.mkdir()
    for name, body in (("ssh", STUB_SSH), ("crontab", STUB_CRON), ("curl", STUB_CURL), ("docker", STUB_DOCKER)):
        (stubs / name).write_text(body)
        (stubs / name).chmod(0o755)
    lhome, rhome = T / "old", T / "new"
    lhome.mkdir(); rhome.mkdir()
    repo = lhome / "Smart-Portfolio"
    (repo / "scripts").mkdir(parents=True)
    shutil.copytree(OPS, repo / "scripts/ops")
    (repo / ".gitignore").write_text(".env\nnode_modules/\n__pycache__/\nlogs/\nstorage/\ndata/\n")
    (repo / "frontend/src").mkdir(parents=True); (repo / "frontend/src/i.ts").write_text("x")
    (repo / "frontend/node_modules/x").mkdir(parents=True); (repo / "frontend/node_modules/x/y.js").write_text("x")
    (repo / "backend/app/__pycache__").mkdir(parents=True); (repo / "backend/app/m.py").write_text("x"); (repo / "backend/app/__pycache__/m.pyc").write_text("x")
    git = ["git", "-c", "user.email=g@g", "-c", "user.name=g"]
    subprocess.run(git + ["init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run(git + ["-C", str(repo), "add", "-A"], check=True)
    subprocess.run(git + ["-C", str(repo), "commit", "-qm", "i"], check=True)
    (repo / ".env").write_text("TELEGRAM_BOT_TOKEN=1:SECRET\nDB_NAME=sp\n")
    (repo / "data/library/كتاب أول").mkdir(parents=True)
    (repo / "data/library/كتاب أول/الفصل 1.pdf").write_text("pdf")
    (repo / "data/lastgood.json").write_text('{"s":1}')
    (repo / "storage/saqr").mkdir(parents=True); (repo / "storage/saqr/book.json").write_text("{}")
    (repo / "logs").mkdir(); (repo / "logs/a.log").write_text("log")
    subprocess.run(["git", "clone", "-q", "-b", "main", str(repo), str(rhome / "Smart-Portfolio")], check=True)
    (lhome / ".ssh").mkdir(); (lhome / ".ssh/sp_migrate").write_text("k")
    (lhome / ".sp-backup").mkdir(); (lhome / ".sp-backup/pass").write_text("p"); (lhome / ".sp-backup/rclone.conf").write_text("c")
    (lhome / ".local/bin").mkdir(parents=True); (lhome / ".local/bin/rclone").write_text("r")
    (T / "counts").write_text("holdings|5\ntransactions|9\n")
    (T / "hashes").write_text("holdings|aaa111\ntransactions|bbb222\n")
    (T / "cols").write_text("id|i1\nlast_price|p1\nquantity|q1\n")
    (lhome / "sp_backup.sh").write_text("#!/bin/sh\necho local-backup\n")
    (crondir / "local").write_text(f"20 1 * * * bash x/backup.sh # sp-backup-d868\n7 3 * * * {lhome}/sp_backup.sh\n")
    env = {"PATH": f"{stubs}:/usr/bin:/bin", "HOME": str(lhome), "RHOME": str(rhome), "LOG": str(T / "log"), "CRONDIR": str(crondir),
           "IMGDIR": str(imgdir), "LOCAL_COUNTS": str(T / "counts"), "LOCAL_HASHES": str(T / "hashes"), "LOCAL_COLS": str(T / "cols"), "SP_TEST": "1", "SP_BRANCH": "main", "SP_RSYNC_PATH": "rsync",
           "TMPDIR": str(T), "LANG": "C.UTF-8"}
    return env, repo, rhome / "Smart-Portfolio"


def run(env, mode, **extra):
    return subprocess.run(["bash", str(env["HOME"]) + "/Smart-Portfolio/scripts/ops/migrate.sh", mode], env={**env, **extra},
                          capture_output=True, text=True, timeout=300)


have = shutil.which("rsync") and shutil.which("git")
if not have:
    print("SKIP ٤ ٥ الدورةُ الكاملة — rsync أو git غيرُ موجود هنا")
else:
    with tempfile.TemporaryDirectory() as td:
        T = pathlib.Path(td)
        env, old, new = make_world(T)
        lst = run(env, "list").stdout.splitlines()
        check(lst == [".env", "data/", "storage/"],
              "٤ ما يُنقل يُجرد من git: ‏.env والبياناتُ والمخازن — بلا node_modules ولا __pycache__ ولا السجلّات", " · ".join(lst))

        r = run(env, "push")
        log = (T / "log").read_text()
        ovr = new / "docker-compose.override.yml"
        okp = (r.returncode == 0 and (new / ".env").read_text() == (old / ".env").read_text()
               and (new / "data/library/كتاب أول/الفصل 1.pdf").exists() and (new / "storage/saqr/book.json").exists()
               and not (new / "logs").exists() and not (new / "frontend/node_modules").exists()
               and ovr.exists() and "SCHEDULER_ENABLED=false" in ovr.read_text() and "TELEGRAM_ENABLED=false" in ovr.read_text()
               and "remote docker load" in log and "local docker compose stop" not in log
               and "SECRET" not in r.stdout + r.stderr and (T / "new/restored.dump").exists())
        check(okp, "٥أ push: يصل ‏.env والبياناتُ والمكتبةُ بأسمائها والصورُ والقاعدة، ويعمل الجديدُ للتجربة بلا جدولةٍ ولا تلغرام — والقديمُ لا يُوقَف ولا يُطبع سرّ",
              (r.stdout + r.stderr)[-300:] if not okp else "")

        # ‏هـ: المطابقةُ بالمحتوى — قراءةٌ فقط، وتكشف رقماً واحداً وملفّاً واحداً
        (T / "log").write_text("")
        snap = {p: p.read_bytes() for p in new.rglob("*") if p.is_file() and ".git/" not in str(p)}
        v1 = run(env, "verify")
        log1 = (T / "log").read_text()
        untouched = snap == {p: p.read_bytes() for p in new.rglob("*") if p.is_file() and ".git/" not in str(p)}
        (T / "new/hashes").write_text("holdings|aaa999\ntransactions|bbb999\n")
        (T / "new/cols").write_text("id|i1\nlast_price|p2\nquantity|q1\n")
        (new / "data/lastgood.json").write_text('{"s":2}')
        v2 = run(env, "verify")
        oke = (v1.returncode == 0 and "2 جدولاً متطابقاً محتوىً من 2" in v1.stdout and "كلُّ الملفّات متطابقةٌ محتوىً" in v1.stdout
               and untouched and "compose" not in log1 and "load" not in log1 and "save" not in log1
               and v2.returncode == 0 and "≠ transactions" in v2.stdout and "≠ holdings" in v2.stdout and "data/lastgood.json" in v2.stdout
               and "holdings: يختلف في 1 عموداً من 3 ← last_price" in v2.stdout and "transactions: يختلف في 1 عموداً من 3 ← last_price" in v2.stdout
               and "متطابق: id · quantity" in v2.stdout)
        check(oke, "٥هـ verify: بصمةُ محتوى كلّ جدولٍ وكلّ ملفٍّ هنا وهناك — تكشف رقماً واحداً وملفّاً واحداً، وتسمّي العمودَ المختلفَ في كلّ جدولٍ يختلف، ولا تمسّ الطرفين",
              (v1.stdout + v1.stderr + v2.stdout)[-400:] if not oke else "")

        # ‏ب: تعثّرٌ في الاستعادة
        (T / "log").write_text("")
        (old / "data/new-after-push.json").write_text("n")
        r = run(env, "cutover", STUB_FAIL_RESTORE="1")
        log = (T / "log").read_text()
        cron = (T / "cron/local").read_text()
        okb = (r.returncode != 0 and "يعود الخادمُ القديم" in r.stdout and "local docker compose stop backend frontend nginx" in log
               and "local docker compose start" in log and "# sp-backup-d868" in cron and "sp_backup.sh" in cron and ovr.exists()
               and log.index("local docker compose stop backend") < log.index("local docker compose start"))
        check(okb, "٥ب تحويلٌ تعثّر في الاستعادة ← يعود القديمُ وموعدُ نسخه، ويبقى الجديدُ في وضع التجربة",
              (r.stdout + r.stderr)[-300:] if not okb else "")

        # ‏ج: صفوفٌ لا تتطابق
        (T / "log").write_text("")
        r = run(env, "cutover", STUB_DRIFT="1")
        log = (T / "log").read_text()
        okc = (r.returncode != 0 and "الصفوفُ لا تتطابق" in r.stdout + r.stderr and "local docker compose start" in log and ovr.exists()
               and "# sp-backup-d868" in (T / "cron/local").read_text())
        check(okc, "٥ج صفوفٌ لا تتطابق والقديمُ واقف ← لا تحويل، ويعود القديم", (r.stdout + r.stderr)[-300:] if not okc else "")

        # ‏ج٢: العددُ متطابقٌ والمحتوى يختلف
        (T / "log").write_text("")
        r = run(env, "cutover", STUB_HASH_DRIFT="1")
        log = (T / "log").read_text()
        okc2 = (r.returncode != 0 and "المحتوى لا يتطابق: transactions" in r.stdout + r.stderr and "local docker compose start" in log
                and ovr.exists() and "remote docker compose up -d --no-build" in log and "TELEGRAM_ENABLED=false" in ovr.read_text())
        check(okc2, "٥ج٢ العددُ متطابقٌ والمحتوى يختلف في جدولٍ واحد ← لا تحويل، ويعود القديم والجديدُ إلى التجربة",
              (r.stdout + r.stderr)[-300:] if not okc2 else "")

        # ‏د: تحويلٌ سليم
        (T / "log").write_text("")
        r = run(env, "cutover")
        log = (T / "log").read_text()
        rc = (T / "cron/remote").read_text() if (T / "cron/remote").exists() else ""
        okd = (r.returncode == 0 and not ovr.exists() and (new / "data/new-after-push.json").exists()
               and (T / "new/.sp-backup/pass").exists() and (T / "new/.local/bin/rclone").exists() and "# sp-backup-d868" in rc
               and "sp_backup.sh" in rc and (T / "new/sp_backup.sh").exists() and rc.count("sp-backup-d868") == 1
               and (T / "cron/local").read_text().strip() == "" and "sp_backup.sh" in (T / "old/.sp-crontab-before-migrate").read_text()
               and "local docker compose stop db" in log and "local docker compose start" not in log and "✔ حُوِّل" in r.stdout
               and "remote docker compose stop backend" in log and "متطابقةُ المحتوى 2" in r.stdout and "كلُّ الملفّات متطابقةٌ محتوىً" in r.stdout
               and log.index("remote docker compose stop backend") < log.index("remote docker compose up -d --no-build"))
        check(okd, "٥د تحويلٌ سليم ← الجديدُ كاملٌ بآخر البيانات ومعه النسخُ الليليّ وكلُّ مهامّ جدول القديم وملفّاتُها، والقديمُ واقفٌ بجدولٍ فارغٍ محفوظ",
              (r.stdout + r.stderr)[-300:] if not okd else "")

        # ‏و: الرجوعُ بعد التحويل
        (T / "log").write_text("")
        r = run(env, "rollback")
        log = (T / "log").read_text()
        lc = (T / "cron/local").read_text()
        okf = (r.returncode == 0 and ovr.exists() and "local docker compose up -d --no-build" in log
               and "sp_backup.sh" in lc and "# sp-backup-d868" in lc and "# sp-backup-d868" not in (T / "cron/remote").read_text())
        check(okf, "٥و الرجوعُ بعد التحويل ← القديمُ يعمل بجدوله كاملاً كما كان، والجديدُ إلى وضع التجربة بلا موعد نسخ",
              (r.stdout + r.stderr)[-300:] if not okf else "")

# ── ٦ عدٌّ واحد
sqls = [re.search(r'^COUNT_SQL="(.*)"$', s, flags=re.M).group(1) for s in (bk, mig, rem)]
hsql = [re.search(r'^HASH_SQL="(.*)"$', s, flags=re.M).group(1) for s in (mig, rem)]
csql = [re.search(r'^COL_SQL="(.*)"$', s, flags=re.M).group(1) for s in (mig, rem)]
sf = mig[mig.index("sync_files() {"):mig.index("sync_images() {")]
check("rsync -a -r --checksum --delete" in sf,
      "٦ب النقلُ يقارن الملفّاتِ بمحتواها لا بحجمها وتاريخها (ملفٌّ تغيّر في الثانية نفسِها بالحجم نفسِه — قِيس مرّةً من ثلاث)")
check(len(set(sqls)) == 1 and len(set(hsql)) == 1 and "md5(coalesce(string_agg(t::text" in hsql[0] and len(set(csql)) == 1 and "'@T@'" in csql[0]
      and '[[ "$T" =~ ^[a-z_][a-z0-9_]*$ ]]' in rem and '[[ "$t" =~ ^[a-z_][a-z0-9_]*$ ]]' in mig,
      "٦ عدُّ الصفوف واحدٌ في النسخ الاحتياطيّ وطرفَي النقل، وبصمةُ المحتوى والعمودِ واحدةٌ في الطرفين — واسمُ الجدول يُتحقّق من حروفه قبل أن يوضع")
# ‏٧ جدولُ المهامّ يُعرض كاملاً لكن بلا أسرار
mk = re.search(r"^mask\(\) \{ (.*) \}$", mig, flags=re.M).group(1)
sample = "0 3 * * * curl https://api.telegram.org/bot123456:ABCdefGHIjklMNO_pqr/sendMessage?chat_id=5&key=SECRETKEY https://u:p@h/x " + "A" * 40
masked = subprocess.run(["bash", "-c", mk], input=sample, capture_output=True, text=True).stdout
check(masked and "ABCdef" not in masked and "SECRETKEY" not in masked and "u:p@" not in masked and "A" * 40 not in masked and "0 3 * * * curl" in masked,
      "٧ جدولُ المهامّ يُعرض بأوامره ليُنقل كما هو — ورمزُ البوت والمفتاحُ وكلمةُ المرور والسلسلةُ الطويلةُ مقنَّعة", masked.strip()[:120])
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
