#!/usr/bin/env python3
"""حارسُ D868 — النسخُ الاحتياطيُّ الليليُّ إلى قوقل درايف.

المالك 2026-12-02: «أخاف أن يغلق أمازون أو Hetzner حسابي فجأةً فيضيع مشروعي — ما الحلّ؟ لديّ قوقل درايف».
الشيفرةُ في GitHub، وما على الخادم وحدَه (قاعدةُ بيانات المحفظة وملفّاتُ الحالة والمكتبة) يُنسخ كلَّ ليلة مشفّراً إلى درايف المالك.

  ١ لا سرَّ في مخرَج: ملفُّ المفاتيح (‏.env) لا يُنسخ، وكلمةُ السرّ من ملفٍّ لا من سطر أمر، ورمزُ البوت إلى curl من مدخله،
    والسرّان لا يصلان إلا مهمّةَ الإعداد ولا يُطبعان، ونطاقُ الدرايف ‏drive.file.
  ٢ لا يبدأ والخادمُ مختنق (بوّابةُ الذاكرة)، ويُبلغ المالكَ نجاحاً أو تعذّراً بخطوته.
  ٣ قاعدةُ الإبقاء: ثلاثون يوماً، والأوّلُ من كلّ شهرٍ سنةً، والأحدثُ دائماً، وما ليس نسخةً لا يُمسّ.
  ٤ الدورةُ كاملةً على Postgres حقيقيّ: نسخٌ ← تشفيرٌ ← رفعٌ ← تنظيفٌ ← استعادةٌ تجريبيةٌ تطابق الصفوف؛ وكلمةُ سرٍّ خاطئة لا تفتحها،
    وتعذّرُ القاعدة لا يرفع شيئاً. (أداةُ الرفع هنا بديلٌ محلّيٌّ بالأوامر نفسِها — والحقيقيّةُ يقيسها ‏backup_setup على الخادم.)
  ٥ الاستعادةُ التجريبيةُ لا تلمس القاعدةَ الحيّة: كلُّ إنشاءٍ واستعادةٍ وحذفٍ على ‏sp_drill وحدها.

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/backup_d868.py
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[2]
OPS = ROOT / "scripts/ops"
sys.path.insert(0, str(OPS))
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


bk = (OPS / "backup.sh").read_text(encoding="utf-8")
st = (OPS / "backup_setup.sh").read_text(encoding="utf-8") + (OPS / "backup_cron.sh").read_text(encoding="utf-8")   # ‏D874: الموعدُ في ملفّه
dr = (OPS / "backup_drill.sh").read_text(encoding="utf-8")
wf = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
code = lambda s: "\n".join(l for l in s.splitlines() if not l.lstrip().startswith("#"))   # noqa: E731
# ‏D892: كلُّ سرٍّ في سير العمل مقيَّدٌ بمهمّته «${{ inputs.task == 'X' && secrets.Y || '' }}» — وهذه الأربعةُ وحدها
SECRETS = {("backup_setup", "GDRIVE_TOKEN"), ("backup_setup", "BACKUP_PASSPHRASE"), ("mail_setup", "SES_SMTP_USER"), ("mail_setup", "SES_SMTP_PASSWORD"),
           ("ibkr_setup", "IBKR_PAPER_USER"), ("ibkr_setup", "IBKR_PAPER_PASS"),
           ("ibkr_setup", "IBKR_LIVE_USER"), ("ibkr_setup", "IBKR_LIVE_PASS")}   # ‏D1064: سرّا حساب IBKR التجريبيّ لمهمّة ربطه وحدها
_gated = lambda s: re.findall(r"\$\{\{ inputs\.task == '(\w+)' && (?:\(inputs\.probe_name == 'live' \|\| inputs\.probe_name == 'live-ask'\) && )?secrets\.(\w+) \|\| '' \}\}", s)   # noqa: E731

tarline = bk[bk.index('$SUDO tar -C "$ROOT" -czf -'):bk.index('"${PARTS[@]}" > "$WORK/files.tgz"')]
# ‏D871: ملفّاتُ التطبيق المكتوبةُ باسم المدير تُقرأ بصلاحيته، والمخرَجُ بإعادة توجيه السكربت فيملكه مستخدمُه (لا ملفٌّ للمدير لا يقرؤه gpg)
check('SUDO="sudo -n"' in bk and '-czf -' in tarline and 'if [ -z "${SP_TEST_PGURL:-}" ] && sudo -n true' in bk,
      "١د ملفّاتُ التطبيق المكتوبةُ باسم المدير تُقرأ بصلاحيته، والنسخةُ يملكها مستخدمُ الخادم")
check(all(x in tarline for x in ("--exclude='.env'", "--exclude='storage/cache_store.json*'", "--exclude='storage/perf'"))
      and 'for p in data storage config backend/data' in bk and "--passphrase-file" in bk and "--passphrase " not in code(bk)
      and "-K -" in bk and "bot%s/sendMessage" in bk and not re.search(r"set -[a-z]*x", code(bk) + code(st) + code(dr))
      and "set -euo pipefail" in bk and "umask 077" in bk,
      "١ لا سرَّ في مخرَج: لا ملفَّ مفاتيح في النسخة، وكلمةُ السرّ من ملفّ، ورمزُ البوت إلى curl من مدخله، ولا تتبّعَ أوامر")
leak = [l for l in code(st).splitlines() if re.search(r"(echo|printf).*\$\{?(GDRIVE_TOKEN|BACKUP_PASSPHRASE)", l) and "> \"$CONF/pass\"" not in l]
check(not leak and 'scope = drive.file' in st and 'os.chmod(sys.argv[1], 0o600)' in st and 'chmod 600 "$CONF/pass"' in st
      and "GDRIVE_TOKEN: ${{ inputs.task == 'backup_setup' && secrets.GDRIVE_TOKEN || '' }}" in wf
      and "BACKUP_PASSPHRASE: ${{ inputs.task == 'backup_setup' && secrets.BACKUP_PASSPHRASE || '' }}" in wf
      # ‏D892: وسرّا البريد (‏SES) لمهمّة mail_setup وحدها — فكلُّ سرٍّ في سير العمل مقيَّدٌ بمهمّته، ولا سرَّ غيرُ هذه الأربعة
      and wf.count("secrets.") == len(_gated(wf)) and set(_gated(wf)) == SECRETS,
      "١ب والسرّان لا يصلان إلا مهمّةَ الإعداد، ولا يُطبعان، ويُكتبان 600، ونطاقُ الدرايف ما ينشئه التطبيقُ وحده", f"{len(leak)} سطرَ تسريب")
# ‏D868 (قِيس على الخادم 2026-12-02): rclone الحديث يطبع الرمزَ مرمَّزاً بـbase64 لا نصَّ JSON — فرفض الإعدادُ رمزاً صحيحاً
blk = st[st.index("python3 - \"$CONF/rclone.conf\" <<'PY'"):]
blk = blk[blk.index("\n") + 1:blk.index("\nPY\n")]
import base64, json as _json  # noqa: E401,E402
tj = _json.dumps({"access_token": "a", "token_type": "Bearer", "refresh_token": "r1", "expiry": "2026-12-02T00:00:00Z"})
b64 = base64.urlsafe_b64encode(_json.dumps({"token": tj}).encode()).decode().rstrip("=")
mk = lambda x: f"Paste the following into your remote machine --->\r\n{x}\r\n<---End paste\r\n"   # noqa: E731
got = []
for sample in (tj, mk(tj), mk(b64), "garbage"):
    with tempfile.TemporaryDirectory() as td:
        rr = subprocess.run(["python3", "-c", blk, os.path.join(td, "c.conf")], env={**os.environ, "GDRIVE_TOKEN": sample}, capture_output=True, text=True)
        cf = pathlib.Path(td, "c.conf")
        got.append(rr.returncode == 0 and cf.exists() and '"refresh_token":"r1"' in cf.read_text() and "scope = drive.file" in cf.read_text()
                   and oct(cf.stat().st_mode & 0o777) == "0o600" and "r1" not in rr.stdout + rr.stderr)
check(got == [True, True, True, False], "١ج رمزُ الدرايف يُقرأ بصيغتيه (JSON · base64 الحديثة) ولو نُسخ بعلاماته، ويُكتب 600 بلا طباعة، والعبثُ يُرفض", str(got))
# ‏D872: لا «| grep -q» في آخر أنبوبٍ مع pipefail — تخرج عند أوّل تطابقٍ فيُكسر الأنبوبُ قبلها ويفشل السكربتُ والنسخةُ سليمة
pipes = [l for f in (bk, dr) for l in code(f).splitlines() if re.search(r"\|\s*grep\s+-[a-zA-Z]*q", l)]
check(not pipes, "١هـ لا «| grep -q» في أنبوبٍ مع pipefail (قِيس على الخادم: كسرت أنبوبَ tar فتعذّر نسخٌ سليم)", " · ".join(pipes)[:160])
check('mem_gate.sh" 200' in bk and "trap finish EXIT" in bk and "تعذّر النسخُ الاحتياطيّ الليلة" in bk and "✅ نُسخت المحفظة الذكية" in bk
      and "time(4, 20), ZoneInfo('Asia/Riyadh')" in st and "# sp-backup-d868" in st and "grep -v '# sp-backup-d868'" in st,
      "٢ بوّابةُ الذاكرة أوّلاً، وإبلاغُ المالك نجاحاً أو تعذّراً بخطوته، وموعدٌ واحدٌ 04:20 بتوقيت الرياض لا يتكرّر")

import backup_keep as K  # noqa: E402
today = date(2026, 12, 2)
names = ["sp-2026-12-01.tar.gpg", "sp-2026-11-05.tar.gpg", "sp-2026-10-31.tar.gpg", "sp-2026-10-01.tar.gpg", "sp-2025-12-01.tar.gpg",
         "sp-2025-11-01.tar.gpg", "notes.txt", "sp-2026-13-01.tar.gpg", "sp-2026-11-02.tar.gpg", "sp-2026-11-25.tar.gpg", "sp-2026-11-24.tar.gpg"]
gone = K.to_delete(names, today)
# ‏D874 (المالك 2026-12-02: «تمام» على اقتراح سبعة أيامٍ وشهريّةٍ سنةً): اليومُ السابعُ باقٍ والثامنُ يُحذف
check(K.DAILY_DAYS == 7 and gone == ["sp-2025-11-01.tar.gpg", "sp-2025-12-01.tar.gpg", "sp-2026-10-31.tar.gpg", "sp-2026-11-02.tar.gpg",
                                     "sp-2026-11-05.tar.gpg", "sp-2026-11-24.tar.gpg"] and K.to_delete(["sp-2020-01-05.tar.gpg"], today) == []
      and K.to_delete(["notes.txt"], today) == [],
      "٣ الإبقاء: سبعةُ أيام، والأوّلُ من كلّ شهرٍ سنةً، والأحدثُ ولو قدُم، وما ليس نسخةً لا يُمسّ", " · ".join(gone))

# ‏D880: وقواعدُ الحسابات تُستعاد في مؤقّتةٍ ثانية (‏sp_drill_m · "${DRILL}_m") — قاعدةُ تجربةٍ أيضاً، والحيّةُ لا تُلمس
check(all(("sp_drill" in l or '"$DRILL"' in l or '"${DRILL}_m"' in l) for l in code(dr).splitlines() if re.search(r"\b(createdb|pg_restore|dropdb)\b", l))
      and "POSTGRES_DB" not in code(dr) and "DRILL=sp_drill" in dr,
      "٥ الاستعادةُ التجريبيةُ على قاعدتَي التجربة وحدهما (‏sp_drill · sp_drill_m) — القاعدةُ الحيّة لا تُلمس")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٤ الدورةُ الكاملة على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    T = pathlib.Path(tempfile.mkdtemp(prefix="d868-"))
    root, conf, drive = T / "root", T / "conf", T / "drive" / "نسخ المحفظة الذكية"
    for d in (root / "storage/saqr", root / "storage/perf", root / "data/library", root / "config", root / "scripts", conf, drive):
        d.mkdir(parents=True, exist_ok=True)
    (root / "scripts/ops").symlink_to(OPS)
    (root / "storage/saqr/book.json").write_text("{}")
    (root / "storage/cache_store.json").write_text("cache")
    (root / "storage/perf/l.json").write_text("p")
    (root / "data/lastgood.json").write_text('{"s":1}')               # ‏D873: ‏./data هو ‎/app/data‎ في الحاوية
    (root / "data/layout.json").write_text("{}")
    (root / "config/strategy.json").write_text("{}")
    (root / ".env").write_text("TELEGRAM_BOT_TOKEN=1:SECRET\nTELEGRAM_CHAT_ID=1\n")
    (conf / "pass").write_text("guard-pass-123")
    (conf / "rclone.conf").write_text("")
    for f in ("sp-2025-01-01.tar.gpg", "sp-2026-10-01.tar.gpg", "keep-me.txt"):
        (drive / f).write_text("old")
    shim = T / "rclone"
    shim.write_text('''#!/usr/bin/env python3
import os, shutil, sys
a = [x for x in sys.argv[1:]]
while "--config" in a:
    i = a.index("--config"); del a[i:i + 2]
for f in ("--retries", "--low-level-retries", "--separator", "--format"):
    while f in a:
        i = a.index(f); v = a[i + 1]; del a[i:i + 2]; globals()[f.strip("-").replace("-", "_")] = v
a = [x for x in a if x != "--files-only"]
cmd = a[0]
if cmd == "copyto":
    shutil.copyfile(a[1], a[2])
elif cmd == "lsf":
    for n in sorted(os.listdir(a[1])):
        p = os.path.join(a[1], n)
        if os.path.isfile(p):
            print(f"{os.path.getsize(p)}{globals().get('separator', ';')}{n}" if globals().get("format") == "sp" else n)
elif cmd == "deletefile":
    os.remove(a[1])
elif cmd == "mkdir":
    os.makedirs(a[1], exist_ok=True)
''')
    shim.chmod(0o755)

    def sql(q, db="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", db, "-qAt", "-c", q], capture_output=True, text=True)
    sql("DROP DATABASE IF EXISTS sp_d868g"); sql("CREATE DATABASE sp_d868g")
    sql("CREATE TABLE transactions(id serial primary key, qty numeric); INSERT INTO transactions(qty) SELECT g FROM generate_series(1,41) g;"
        "CREATE TABLE cash(v numeric); INSERT INTO cash VALUES (7)", "sp_d868g")
    # ‏D879: حسابٌ آخر بقاعدته ‎<الأصليّة>_u<رقم>‎ — يجب أن يُنسخ معها، وقاعدةٌ لا تتبع هذا النمط لا تُنسخ
    sql("DROP DATABASE IF EXISTS sp_d868g_u7"); sql("CREATE DATABASE sp_d868g_u7")
    sql("CREATE TABLE holdings(id serial primary key); INSERT INTO holdings DEFAULT VALUES", "sp_d868g_u7")
    sql("DROP DATABASE IF EXISTS sp_d868g_other"); sql("CREATE DATABASE sp_d868g_other")
    env = {**os.environ, "SP_ROOT": str(root), "SP_BACKUP_CONF": str(conf), "SP_RCLONE": str(shim), "SP_BACKUP_REMOTE": str(drive),
           "SP_NO_NOTIFY": "1", "SP_TEST_PGURL": f"postgresql://sp@/sp_d868g?host={host}&port={port}", "TMPDIR": str(T)}
    r = subprocess.run(["bash", str(OPS / "backup.sh")], env=env, capture_output=True, text=True)
    files = sorted(os.listdir(drive))
    day = [f for f in files if re.match(r"sp-\d{4}-\d{2}-\d{2}\.tar\.gpg$", f) and f not in ("sp-2026-10-01.tar.gpg",)]
    ok_run = r.returncode == 0 and "sp-2025-01-01.tar.gpg" not in files and "keep-me.txt" in files and "sp-2026-10-01.tar.gpg" in files and len(day) == 1
    inner = ""
    if day:
        p = subprocess.run(f'gpg --batch --quiet --pinentry-mode loopback --passphrase-file "{conf}/pass" -d "{drive}/{day[0]}" | tar -tvf -',
                           shell=True, capture_output=True, text=True)
        inner = p.stdout
        x = T / "x"; x.mkdir()
        subprocess.run(f'gpg --batch --quiet --pinentry-mode loopback --passphrase-file "{conf}/pass" -d "{drive}/{day[0]}" | tar -C "{x}" -xf -', shell=True)
        listing = subprocess.run(["tar", "-tzf", str(x / "files.tgz")], capture_output=True, text=True).stdout
        bad = subprocess.run(f'gpg --batch --quiet --pinentry-mode loopback --passphrase wrong -d "{drive}/{day[0]}"', shell=True, capture_output=True)
        secret_in = b"SECRET" in (drive / day[0]).read_bytes()
    else:
        listing, bad, secret_in = "", None, True
    check(ok_run and "members/sp_d868g_u7.dump" in inner and "sp_d868g_other" not in inner,
          "٤د وقاعدةُ كلِّ حسابٍ آخر (‏<الأصليّة>_u<رقم>) في النسخة نفسِها — ولا قاعدةَ غيرُها",
          ", ".join(l.split()[-1] for l in inner.splitlines() if "members/" in l))
    check(ok_run and "db.dump" in inner and "counts.txt" in inner and "data/lastgood.json" in listing and "data/layout.json" in listing and "config/strategy.json" in listing and "storage/saqr/book.json" in listing
          and ".env" not in listing and "cache_store" not in listing and "perf/" not in listing and bad is not None and bad.returncode != 0 and not secret_in,
          "٤ نسخٌ فتشفيرٌ فرفعٌ فتنظيف: فيها القاعدةُ والحالةُ لا المفاتيحُ ولا المؤقّت، ولا تُفتح بكلمة سرٍّ خاطئة",
          (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "")
    d = subprocess.run(["bash", str(OPS / "backup_drill.sh")], env={**env, "SP_TEST_PGBASE": f"-h {host} -p {port} -U sp"}, capture_output=True, text=True)
    check(d.returncode == 0 and "2 من 2 جدولاً" in d.stdout and "transactions: 41" in d.stdout and "ليس فيها (صواب)" in d.stdout,
          "٤ب والاستعادةُ التجريبيةُ تطابق صفوفَ كلّ جدولٍ ما عُدَّ لحظةَ النسخ", (d.stdout + d.stderr).strip().splitlines()[-1] if d.stdout else d.stderr[-200:])
    # ‏D880: وقاعدةُ كلّ حسابٍ آخر تُستعاد في مؤقّتةٍ منفصلة وتُطابَق صفوفُها بما عُدَّ لحظةَ النسخ
    check(d.returncode == 0 and "حسابٌ (sp_d868g_u7): يطابق" in d.stdout and "قواعدُ الحسابات الأخرى: 1 من 1 تُستعاد وتطابق" in d.stdout,
          "٤هـ والاستعادةُ التجريبيةُ تستعيد قاعدةَ كلّ حسابٍ آخر وتطابق صفوفَها", d.stdout.strip().splitlines()[-2:] if d.stdout else d.stderr[-200:])
    bad_env = {**env, "SP_TEST_PGURL": f"postgresql://sp@/sp_d868_none?host={host}&port={port}"}
    for f in day:
        (drive / f).unlink()                                       # يُزال ما رُفع لتُرى الحالةُ الثانية وحدَها
    f2 = subprocess.run(["bash", str(OPS / "backup.sh")], env=bad_env, capture_output=True, text=True)
    check(f2.returncode != 0 and "الخطوة: قاعدة البيانات" in f2.stdout and not any(n in day for n in os.listdir(drive)),
          "٤ج وتعذّرُ القاعدة يوقف النسخ بخطوته ولا يرفع شيئاً")
    sql("DROP DATABASE IF EXISTS sp_d868g"); sql("DROP DATABASE IF EXISTS sp_drill")
    sql("DROP DATABASE IF EXISTS sp_d868g_u7"); sql("DROP DATABASE IF EXISTS sp_d868g_other"); sql("DROP DATABASE IF EXISTS sp_drill_m")
    subprocess.run(["rm", "-rf", str(T)])
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
