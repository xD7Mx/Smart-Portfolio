#!/usr/bin/env python3
"""‏D1005: الخادمُ يسحب الشفرةَ برمز المهمّة — فلا يتعطّل النشرُ إن صار المستودعُ خاصّاً.

كان ‎git fetch origin‎ على الخادم (في ‎ops.yml‎ و‎complete.sh‎) بلا مصادقة: يعمل ما دام المستودعُ عامّاً،
ويسقط النشرُ كلُّه لحظةَ يُجعل خاصّاً. والإصلاحُ خطوةٌ قبل التسوية تضع رمزَ المهمّة ترويسةً في متغيّرات
بيئة المهمّة (‎GIT_CONFIG_*‎) — لا في عنوانٍ ولا في ‎.git/config‎ — مخفيّةً من السجلّ، ورمزُ المهمّة قراءةٌ وحدَها.

١ الخطوةُ موجودةٌ قبل التسوية، ورمزُها ‎github.token‎ مخفيٌّ، وصلاحيّةُ مهمّة الخادم ‎contents: read‎ لا كتابة.
٢ لا رمزَ في عنوانٍ ولا كتابةَ للترويسة في إعدادٍ دائم (‎ops.yml‎ و‎scripts/ops‎).
٣ تشغيلٌ فعليّ للخطوة برمزٍ وهميّ: ‎git‎ بعدها يرى الترويسةَ الصحيحة، و‎.git/config‎ خالٍ منها.
"""
import base64, os, pathlib, re, subprocess, sys, tempfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
WF = ROOT / ".github/workflows/ops.yml"
fails = 0


def check(ok, msg):
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails += 1


doc = yaml.safe_load(WF.read_text(encoding="utf-8"))
run = doc["jobs"]["run"]
steps = run["steps"]
names = [s.get("name", "") for s in steps]
i_sync = next((i for i, n in enumerate(names) if "تسويةُ الشجرة" in n), -1)
auth = [(i, s) for i, s in enumerate(steps) if "GIT_CONFIG_KEY_0=http.https://github.com/.extraheader" in (s.get("run") or "")]
a_i, a_s = auth[0] if auth else (-1, {})
perms = run.get("permissions") or {}
check(
    bool(auth) and 0 <= a_i < i_sync
    and (a_s.get("env") or {}).get("T", "").replace(" ", "") == "${{github.token}}"
    and "::add-mask::" in a_s.get("run", "")
    and perms == {"contents": "read"},
    f"١ مصادقةُ السحب قبل التسوية (الخطوة {a_i} < {i_sync})، برمز المهمّة مخفيّاً، والصلاحيّةُ {perms or 'افتراضيّة'}",
)

texts = {WF: WF.read_text(encoding="utf-8")}
for p in (ROOT / "scripts/ops").glob("*.sh"):
    texts[p] = p.read_text(encoding="utf-8")
bad = []
for p, t in texts.items():
    for ln in t.splitlines():
        if re.search(r"x-access-token:[^@\s'\"]*@github", ln) or re.search(r"git\s+config\s+(--global\s+|--local\s+)?http\.[^ ]*extraheader", ln) \
                or re.search(r"git\s+remote\s+set-url\s+origin\s+\S*@", ln):
            bad.append(f"{p.name}: {ln.strip()[:90]}")
check(not bad, "٢ لا رمزَ في عنوانٍ ولا ترويسةَ في إعدادٍ دائم" + (" — " + " | ".join(bad) if bad else ""))

with tempfile.TemporaryDirectory() as td:
    envf = pathlib.Path(td) / "env"
    envf.write_text("")
    r = subprocess.run(["bash", "-c", a_s.get("run", "false")], capture_output=True, text=True,
                       env={**os.environ, "T": "fake-token-d1005", "GITHUB_ENV": str(envf)})
    env = dict(os.environ)
    for k in [k for k in env if k.startswith("GIT_CONFIG_")]:
        env.pop(k)
    for ln in envf.read_text().splitlines():
        if "=" in ln:
            k, v = ln.split("=", 1)
            env[k] = v
    repo = pathlib.Path(td) / "r"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    got = subprocess.run(["git", "-C", str(repo), "config", "--get", "http.https://github.com/.extraheader"],
                         capture_output=True, text=True, env=env).stdout.strip()
    want = "AUTHORIZATION: basic " + base64.b64encode(b"x-access-token:fake-token-d1005").decode()
    cfg = (repo / ".git/config").read_text()
    masked = "::add-mask::" + base64.b64encode(b"x-access-token:fake-token-d1005").decode() in r.stdout
    check(r.returncode == 0 and got == want and "fake-token" not in cfg and "extraheader" not in cfg and masked
          and "fake-token-d1005" not in r.stdout,
          f"٣ الخطوةُ فعلاً: ‎git‎ يرى الترويسة ({'صحيحة' if got == want else repr(got[:40])})، والإعدادُ الدائمُ خالٍ، والقيمةُ مخفيّة")

sys.exit(1 if fails else 0)
