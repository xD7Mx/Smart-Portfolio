#!/usr/bin/env python3
"""حارسُ D1113 — بروفةُ ربط الحساب الأساسيّ قبل يومه (المالك 2026-12-22: «لو أعجبتني نتيجةُ اليوم سندخل بالحساب الأساسيّ غداً بدلاً من التجريبيّ ولكن
حافظ عليه من النزيف»): مهمّةُ الربط كاملةً (‏ibkr_setup.sh) ومعها قيامُ البوّابة نفسُه (‏start.sh) بدوكر بديلٍ ومجلّدٍ مؤقّت — بلا شبكةٍ ولا حساب.

  ١ السرّان: غائبان، أو أحدُهما فارغٌ أو فراغٌ وحده ⇒ لا يتغيّر شيء. وكلمةٌ برموزٍ خاصّةٍ أو عربيّةٍ أو بفراغٍ في طرفيها تصل إلى IBC كما هي
  ٢ الدخول: مرفوضٌ، أو بلا موافقة، أو حسابٌ غيرُ المقصود، أو أكثرُ من طريقة موافقة ⇒ يعود التجريبيُّ كما كان، ويُقال السببُ باسمه، ولا يُنتظر ما لا يأتي
  ٣ الأوامر: لا تُفتح في التطبيق إلا بعد الدخول واجتياز الفحص — وما فات منهما لا يفتحها، ولا يطلب موافقةً أخرى
  ٤ الانقطاعُ في منتصف التبديل (خمسةُ مواضع): لا أمرَ يخرج، و‏link وحدها تعيد التجريبيَّ ولا تترك من كلمة الأساسيّ شيئاً
  ٥ السرّ: لا في سطر أمرٍ ولا سجلٍّ ولا ملفٍّ غيرِ ملفَّيه، وملفّاه لصاحبهما وحده
  ٦ كلمةُ المالك (‏word): أربعٌ وعشرون ساعة، وتُغني عن عدد عمليات الامتحان في سؤال الأساسيّ بلا أمرٍ وحده (‏D1158)، ولا تُغني عن أن يكون صقر بلا سهمٍ ولا أمر — ومنه أمرُ النطاق اليوميّ.
    ونطاقٌ اشتُري لا يمنع الربط: لا أمرَ له بعد شرائه، ويُحسم بإغلاق المؤشّر الرسميّ والأساسيُّ مربوط، بلا أن يُقال إنه بِيع
  ٧ البداية (‏us:cash): بنقد الحساب الأساسيّ كما تقوله IBKR، ولا يُطبع — وغيرُ متّصلٍ أو تجريبيٌّ أو بغير الدولار أو خارج الحدّ لا يغيّر شيئاً
"""
import asyncio
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S = Path(tempfile.mkdtemp(prefix="sp_d1113_"))
os.environ["SP_STATE_DIR"] = str(S / "st")
os.environ["LASTGOOD_PATH"] = str(S / "lg.json")
sys.path.insert(0, str(ROOT / "backend"))
bad = 0


def check(ok, label, detail=""):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + label + (f" — {detail}" if detail != "" else ""))


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ══ دوكر بديل: يقيم البوّابةَ بـstart.sh نفسِه، ويحفظ لكلّ حاويةٍ بيئةَ قيامها، ويكتب كلَّ سطر أمر
BIN, W = S / "bin", S / "app"
BIN.mkdir()
(BIN / "docker").write_text(r'''#!/usr/bin/env python3
import json, os, signal, subprocess, sys
sim, a = os.environ["SIM"], sys.argv[1:]
s = " ".join(a)
open(sim + "/argv", "a").write(s + "\n")
st = json.load(open(sim + "/state.json"))


def die(at):
    if st.get("die") == at:
        os.killpg(os.getpgid(0), signal.SIGKILL)


env = dict(x.split("=", 1) for x in open(".env").read().splitlines() if "=" in x)
gw = json.load(open(sim + "/gw.json")) if os.path.exists(sim + "/gw.json") else {}
live = gw.get("IBKR_MODE") == "live"
case = st.get("live", "ok") if live else "ok"
if a[:2] == ["compose", "up"]:
    die("قبل " + a[-1])
    json.dump(env, open(sim + ("/gw.json" if a[-1] == "ibgw" else "/web.json"), "w"))
    if a[-1] == "ibgw":
        r = subprocess.run(["bash", sim + "/start.sh"], capture_output=True, text=True,
                           env={"PATH": "/usr/local/bin:/usr/bin:/bin", **{k: env[k] for k in ("IBKR_MODE", "IBKR_LIVE_ORDERS", "IBKR_ACCT") if env.get(k)}})
        who = next((x[10:].strip() for x in open(".ibkr/creds") if x.startswith("IBKR_USER=")), "")
        open(sim + "/log", "w").write(r.stdout + r.stderr + f"2026 IBC: Login as {who.upper()} · Trader U1234567\n")
        open(sim + "/ups", "a").write(env.get("IBKR_MODE", "paper") + "\n")
    die("بعد " + a[-1])
elif a[0] == "logs":
    said = {"refused": "IBC: detected dialog entitled: Unrecognized Username or Password",
            "devices": "IBC: could not find second factor device 'IB Key' in the list"}.get(case, "")          # نصُّ نافذة IBC كما تكتبه، لا قيمةُ سرّ
    print(open(sim + "/log").read() + said)
elif a[:2] == ["ps", "-q"]:
    print("abc")
elif a[0] == "exec":
    if "ibkr_ready.py" in s:
        sys.exit(st.get("ready", 0))
    if "/health" in s:
        die("انتظار الموافقة")
        ok = case == "ok"
        d = {"connected": ok, "live": live, "account": ("U1•••67" if live else "DU•••67") if ok else None, "readonly": gw.get("IBKR_LIVE_ORDERS") != "yes" if live else False,
             "err": st["other"] if case == "other" else None if ok else "تنتظر البوّابةُ موافقتك على الدخول في تطبيق IBKR على جوالك"}
        if ok and live and not gw.get("IBKR_ACCT"):
            d["fp"] = "f" * 32
        open(sim + "/looks", "a").write("x")
        print(json.dumps(d, ensure_ascii=False))
    elif "/snapshot" in s:
        print(json.dumps({"account": "DU•••67", "paper": True, "ccy": "USD", "summary": {}}))
    elif "python3 -" in s:
        sys.stdin.read()
        print("CHECK")
        sys.exit(st.get("check", 0))
''')
for n, body in {"free": "echo 'Mem: 2000'", "df": "echo '/dev 10G'", "sleep": ":",
                "cp": 'case "$*" in "-p .env .env.bak"*) grep -q "قبل .env" "$SIM/state.json" && kill -9 0 ;; esac; exec /bin/cp "$@"'}.items():
    (BIN / n).write_text(f"#!/bin/sh\n{body}\n")
for f in BIN.iterdir():
    f.chmod(0o755)
(W / "scripts/ops").mkdir(parents=True)
for f in ("scripts/ops/ibkr_setup.sh", "scripts/ops/ibkr_live_check.py", "docker-compose.yml"):
    shutil.copy(ROOT / f, W / f)
(W / "scripts/ops/mem_gate.sh").write_text("exit 0\n")
gate = (ROOT / "docker/ibgw/start.sh").read_text()
(S / "Jts/ibgateway/1040").mkdir(parents=True)
(S / "Jts/ibgateway/1040/ibgateway.vmoptions").write_text("-Xmx768m\n")
(S / "start.sh").write_text(gate[:gate.index("unset USER_ID PASS")].replace("/run/ibkr/creds", str(W / ".ibkr/creds")).replace("/root/", str(S) + "/"))
PAPER = {"IBKR_PAPER_USER": "demoUser7", "IBKR_PAPER_PASS": "demoPass7!"}
LIVE = {"IBKR_LIVE_USER": "realUser9", "IBKR_LIVE_PASS": "realPass9!"}
BRIDGE = (ROOT / "docker/ibgw/bridge.py").read_text()
OTHER = re.search(r"الحسابُ ليس حسابَ المالك[^\"]*", BRIDGE)[0]
said, argv = [], []


def reset():
    shutil.rmtree(W / ".ibkr", ignore_errors=True)
    for f in [*W.glob(".env*"), S / "gw.json", S / "web.json"]:
        f.unlink(missing_ok=True)
    (W / ".ibkr").mkdir(mode=0o700)
    (W / ".ibkr/creds").write_text("IBKR_USER=demoUser7\nIBKR_PASS=demoPass7!\n")
    (W / ".ibkr/creds").chmod(0o600)
    (W / ".env").write_text("X=1\nIBKR_BRIDGE_TOKEN=abc\nCOMPOSE_PROFILES=ibkr\n")


def run(mode, sec=None, **kw):
    (S / "state.json").write_text(json.dumps({"other": OTHER, **kw}, ensure_ascii=False))
    for n in ("argv", "ups", "looks"):
        (S / n).write_text("")
    r = subprocess.run(["bash", "scripts/ops/ibkr_setup.sh", mode], cwd=W, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120, start_new_session=True,
                       env={"PATH": f"{BIN}:{os.environ['PATH']}", "SIM": str(S), "HOME": str(S), "IBGW_WAIT_S": "0", **({**PAPER, **(LIVE if mode in ("live", "live-ask") else {})} if sec is None else sec)})   # كما في ops.yml: سرّا الأساسيّ لـlive وحدها
    o = r.stdout.decode("utf-8", "replace")
    said.append(o)
    argv.append((S / "argv").read_text())
    return r.returncode, o


def env_():
    return dict(x.split("=", 1) for x in (W / ".env").read_text().splitlines() if "=" in x)


def web():
    """ما يعمل به التطبيق: أوامرُ الأساسيّ مفتوحةٌ فيه؟"""
    e = json.loads((S / "web.json").read_text()) if (S / "web.json").exists() else {}
    return e.get("IBKR_MODE") == "live" and e.get("IBKR_LIVE_ORDERS") == "yes"


def paper():
    """التجريبيُّ كما كان: في .env وبيانات الدخول والحاويتين — ولا أثرَ لكلمة الأساسيّ."""
    gw = json.loads((S / "gw.json").read_text()) if (S / "gw.json").exists() else {}
    keep = "".join(p.read_text() for p in (W / ".ibkr").iterdir()) + ((S / "ibc/config.ini").read_text() if (S / "ibc/config.ini").exists() else "")
    return (env_().get("IBKR_MODE", "paper"), gw.get("IBKR_MODE", "paper"), web(), "realUser9" in keep or "realPass9!" in keep) == ("paper", "paper", False, False) \
        and (W / ".ibkr/creds").read_text() == "IBKR_USER=demoUser7\nIBKR_PASS=demoPass7!\n"


def props(raw: bytes) -> dict:
    """‏java.util.Properties.load — كما يقرأ IBC ملفَّه: لاتينيٌّ، و\\ محرفُ هروب، والسطرُ المنتهي بها يتّصل بما بعده (طُوبقت بجافا نفسِها 2026-12-22)."""
    def un(x):
        x = re.sub(r"\\(u[0-9a-fA-F]{4}|.)", lambda m: chr(int(m[1][1:], 16)) if len(m[1]) == 5 else {"t": "\t", "n": "\n", "r": "\r", "f": "\f"}.get(m[1], m[1]), x, flags=re.S)
        return x.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
    out, rows = {}, iter(re.split(r"\r\n|\r|\n", raw.decode("latin-1")))
    for ln in rows:
        ln = ln.lstrip(" \t\f")
        if not ln or ln[0] in "#!":
            continue
        while (len(ln) - len(ln.rstrip("\\"))) % 2:
            ln = ln[:-1] + next(rows, "").lstrip(" \t\f")
        m = re.match(r"((?:\\.|[^\\=: \t\f])*)[ \t\f]*[=:]?[ \t\f]*(.*)", ln, re.S)
        out[un(m[1])] = un(m[2])
    return out


# ١ السرّان
none = []
for sec in ({}, {"IBKR_LIVE_USER": "realUser9"}, {"IBKR_LIVE_PASS": "realPass9!"}, {**LIVE, "IBKR_LIVE_PASS": ""}, {**LIVE, "IBKR_LIVE_USER": " \n"}):
    reset()
    before = env_(), (W / ".ibkr/creds").read_text()
    rc, o = run("live", {**PAPER, **sec})
    none.append(rc == 1 and "غائبان" in o and (env_(), (W / ".ibkr/creds").read_text()) == before and not (S / "ups").read_text())
check(all(none), "١ بلا سرَّين، أو وأحدُهما فارغٌ أو فراغٌ وحده: لا يتغيّر شيءٌ ولا تُعاد البوّابة", none)
WORDS = ["=:a$HOME`id`\"b'c", "back\\slash\\n\\u0041", "ends\\", "#hash!bang in ner  space", "100%d%s${X}$(id)\ttab", "كلمة٣سرّ😀", "\n  sides \r\n"]
lost = []
for w in WORDS:
    reset()
    rc, _ = run("live", {**PAPER, "IBKR_LIVE_USER": " realUser9\n", "IBKR_LIVE_PASS": w})
    got = props((S / "ibc/config.ini").read_bytes())
    if (rc, got.get("IbLoginId"), got.get("IbPassword"), got.get("TradingMode"), got.get("ReadOnlyApi")) != (0, "realUser9", w.strip(), "live", "yes"):
        lost.append((w, rc, got.get("IbPassword")))
check(not lost, "١ب وكلمةٌ برموزٍ خاصّةٍ ($ ` \" ' \\ # مسافة) أو عربيّةٍ أو بفراغٍ في طرفيها تصل إلى IBC كما كتبها المالك", lost or f"{len(WORDS)} كلمة")

# ٢ الدخول
back = {}
for case, why, looks in (("refused", "رفضت IBKR", 1), ("approve", "لم تصل الموافقة", 60), ("other", "ليس حساباً واحداً يبدأ بـU", 1), ("devices", "أكثرُ من طريقة موافقة", 1)):
    reset()
    rc, o = run("live", live=case)
    back[case] = rc == 1 and why in o and "كما كانت" in o and paper() and (S / "ups").read_text().split() == ["live", "paper"] and len((S / "looks").read_text()) == looks
check(all(back.values()), "٢ دخولٌ مرفوضٌ أو بلا موافقةٍ أو بحسابٍ غيرِ المقصود أو بأكثر من طريقة موافقة: يعود التجريبيُّ كما كان ويُقال السبب", back)
reset()
first = run("live")
pin = env_().get("IBKR_ACCT")
again = run("live", live="other")
check(first[0] == 0 and pin == "f" * 32 and again[0] == 1 and "الحسابَ المحفوظ" in again[1] and "‏link يعيد التجريبيّ" in again[1] and env_()["IBKR_ACCT"] == pin and not web(),
      "٢ب وبعد حفظ البصمة لا يُقبل حسابٌ غيرُه: لا أمرَ يخرج، والبصمةُ كما هي")

# ٣ الأوامر
opened = run("live-orders")
ok3 = [opened[0] == 0 and "CHECK" in opened[1] and web() and env_()["IBKR_LIVE_ORDERS"] == "yes" and len((S / "ups").read_text().split()) == 1]
shut = run("live-readonly")
ok3.append(shut[0] == 0 and not web() and env_()["IBKR_LIVE_ORDERS"] == "no")
for kw, why in (({"check": 1}, "حتى يُصلَح ما سبق"), ({"live": "approve"}, "لم تصل الموافقة"), ({"live": "refused"}, "رفضت IBKR"), ({"die": "انتظار الموافقة"}, "")):
    rc, o = run("live-orders", **kw)
    ok3.append(rc != 0 and why in o and "✔ فُتحت" not in o and not web() and env_()["IBKR_LIVE_ORDERS"] == "no" and len((S / "ups").read_text().split()) == 1)
check(all(ok3), "٣ أوامرُ التطبيق لا تُفتح إلا بعد الدخول واجتياز الفحص — وما فات منهما أو انقطع يبقى قراءةً بلا موافقةٍ أخرى", ok3)
home = run("link")
check(home[0] == 0 and paper() and env_()["IBKR_LIVE_ORDERS"] == "no", "٣ب والعودةُ إلى التجريبيّ بأمرٍ واحد")

# ٣ج ‏D1151: ‏live-ask يسأل الأساسيَّ بلا أمر — الوسيطُ والتطبيقُ مغلقان، ويعود التجريبيُّ وحده: قُبل السؤالُ أو رُفض أو لم يكتمل الدخول أو انقطع
ask = {}
for name, kw, want in (("قُبل", {}, "✔ يقبل الحسابُ"), ("رُفض", {"check": 1}, "✘ في الحساب الأساسيّ ما يمنع"), ("بلا موافقة", {"live": "approve"}, "لم تصل الموافقة"), ("دخولٌ مرفوض", {"live": "refused"}, "رفضت IBKR")):
    reset()
    rc, o = run("live-ask", **kw)
    ask[name] = (rc == 0) == (not kw) and want in o and ("CHECK" in o) == ("live" not in kw) and "✔ فُتحت" not in o and paper() and env_().get("IBKR_LIVE_ORDERS", "no") == "no" and "IBKR_ACCT" not in env_() \
        and (S / "ups").read_text().split() == ["live", "paper"]
reset()
rc, _ = run("live-ask", die="انتظار الموافقة")
ask["انقطع"] = rc < 0 and not web() and env_()["IBKR_LIVE_ORDERS"] == "no" and json.loads((S / "gw.json").read_text())["IBKR_LIVE_ORDERS"] == "ask" and run("link")[0] == 0 and paper()
reset(); run("live")
rc, o = run("live-ask")
ask["والأساسيُّ مربوط"] = rc == 1 and "لم يتغيّر شيء" in o and not (S / "ups").read_text()
bridge = {}
for v in ("no", "ask", "yes"):
    exec(BRIDGE[BRIDGE.index("def orders_on()"):BRIDGE.index("def awake(")], ns := {"os": type("O", (), {"environ": {"IBKR_LIVE_ORDERS": v, "IBKR_ACCT": "f"}}), "live": lambda: True})
    bridge[v] = ns["orders_on"]()
check(all(ask.values()) and bridge == {"no": False, "ask": False, "yes": True}, "٣ج سؤالُ الأساسيّ بلا أمر: يُجاب ويعود التجريبيُّ وحده في كلّ حال، والوسيطُ لا يقبل فيه أمراً", [ask, bridge])

# ٤ الانقطاع
cut = {}
for at in ("قبل .env", "قبل ibgw", "بعد ibgw", "قبل backend", "انتظار الموافقة"):
    reset()
    rc, _ = run("live", die=at)
    safe = rc < 0 and not web() and env_().get("IBKR_LIVE_ORDERS", "no") == "no"
    if at in ("قبل .env", "انتظار الموافقة"):                      # وإعادتُها بعد الانقطاع إلى دخولٍ مرفوض: لا تفتح شيئاً، و‏link تكفي
        safe &= run("live", live="refused")[0] == 1 and not web()
    cut[at] = safe and run("link")[0] == 0 and paper()
reset()
run("live", die="انتظار الموافقة")
cut["تكتمل"] = run("live")[0] == 0 and env_().get("IBKR_ACCT") == "f" * 32
check(all(cut.values()), "٤ انقطاعٌ في منتصف التبديل: لا أمرَ يخرج، و‏link وحدها تعيد التجريبيَّ ولا تترك من كلمة الأساسيّ شيئاً، و‏live تُكمله", cut)

# ٥ السرّ
reset()
run("live")
modes = {p.name: oct(p.stat().st_mode & 0o777) for p in (W / ".ibkr", W / ".ibkr/creds", W / ".env", S / "ibc/config.ini", *W.glob(".env.bak*"))}
holds = sorted(p.name for p in S.rglob("*") if p.is_file() and "realPass9!" in p.read_text(errors="ignore"))
words = [x for x in ("realPass9!", "demoPass7!", "f" * 32, "U1234567", *(w.strip() for w in WORDS))]
leak = [x for x in words if x in "\n".join(argv) or x in "\n".join(said)] + [x for x in ("realuser9", "demouser7") if x in "\n".join(said).lower() + "\n".join(argv).lower()]
check(not leak and holds == ["config.ini", "creds"] and modes.pop(".ibkr") == "0o700" and set(modes.values()) == {"0o600"},
      "٥ السرُّ لا في سطر أمرٍ ولا سجلّ، ولا في غير ملفَّيه — وكلُّها لصاحبها وحده", leak or f"{holds} · {modes}")

# ٦ كلمةُ المالك
R = mod("sp_ready11", "scripts/ops/ibkr_ready.py")
(S / "st/saqr").mkdir(parents=True)
flat, midway = {}, {"clean": 1, "rows": [{"state": "done", "px": 0.7123}, {"state": "done", "px": 0.7}, {"state": "held"}]}   # ‏D1133: العشرُ عمليّاتُ العقد اليوميّ
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    R.word(midway)
    free = R.main("word")
at, now = Path(R._word_path()), datetime.now(timezone.utc)
live_ = [R.worded(), R.worded(now + timedelta(hours=23, minutes=59)), R.worded(now + timedelta(hours=24, minutes=1)), R.worded(now - timedelta(hours=1))]
at.write_text('{"at": "?"}')
live_.append(R.worded())
at.unlink(missing_ok=True)
live_.append(R.worded())
held = {"positions": [{"bk": {"state": "held"}}]}
night = {"positions": [{"rng": True, "bk": {"state": "held"}}]}   # نطاقُ الليلة: يحسمه إغلاقُ المؤشّر الرسميّ بلا أمر
hard = [bool(R.reasons("ask", x, midway, True)) for x in (flat, held, {"dip_q": {"side": "BUY"}}, {"rng_q": {"qty": 1}}, {"bk_left": held["positions"]}, night)]
soft = [bool(R.reasons("live", flat, midway, True, True)), bool(R.reasons("live", flat, {"done": True}, True, True)), bool(R.reasons("paper", {"rng_q": {"qty": 1}}, {}))]
check(live_ == [True, True, False, False, False, False] and hard == [False, True, True, True, True, False] and soft == [True, False, True] and "1 من 30" in buf.getvalue() and "حُسم منه 2" in buf.getvalue()
      and "لم يُحسم في التجريبيّ" in buf.getvalue() and free == 1 and "يجوز التبديل" not in buf.getvalue() and "المراجعةُ المستقلّة" in buf.getvalue() and "71" not in buf.getvalue(), "٦ كلمةُ المالك ليومٍ واحد، ولا تفتح الأساسيَّ وحدها (‏D1158) — وتُغني عن عدد العمليّات في سؤاله بلا أمر، لا عن سهمٍ أو أمرٍ لم ينته", f"{live_} · {hard}")
from app.core.config import settings         # noqa: E402
from app.services import broker_ibkr as BK   # noqa: E402
from app.services import broker_mirror as BM  # noqa: E402
from app.services import saqr_range as RG    # noqa: E402

settings.IBKR_BRIDGE_TOKEN, settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = "t0k", "live", "no"
END = datetime(2026, 12, 23, 21, 0, tzinfo=timezone.utc)
leg2 = [{"right": "C", "k": 731.0, "px": 0.62}, {"right": "P", "k": 738.0, "px": 0.61}]
st = {"market": "us", "cash": 500.0, "positions": [{"id": "r1", "contract": "XSPBW", "symbol": "S&P 500", "name": "بين 7,310 و7,380", "type": "range", "kind": "option", "expiry": "2026-12-23", "rng": True, "auto": True, "managed": True,
      "sides": leg2, "qty": 1, "mult": 100, "entry_px": 1.23, "cost": 125.0, "fee_in": 2.0, "bid": 1.2, "opened": "2026-12-22T21:05:00+00:00", "close": END.isoformat(), "bk": {"sleeve": "main", "state": "held", "fill_qty": 1, "fill_px": 1.23}}],
      "closed": [], "log": []}
asked = []


async def account():
    return {"paper": False, "ccy": "USD", "account": "U1•••67", "summary": {"TotalCashValue": 200.0, "SettledCash": 200.0, "GrossPositionValue": 0.0}, "positions": [], "orders": [], "fills": []}, None


async def order(*a, **k):
    asked.append(a)
    return None, "ممنوع"


async def official(day, end, now):
    return 7350.0
BK.snapshot, BK.place, RG.close_of = account, order, official


async def gateway(path, timeout=6.0):
    return {"connected": True, "live": True, "paper": False, "account": "U1•••67", "readonly": False}, None
real_get, BK._get = BK._get, gateway
shown = [asyncio.run(BK.health())["readonly"]]
settings.IBKR_LIVE_ORDERS = "yes"
shown.append(asyncio.run(BK.health())["readonly"])
settings.IBKR_LIVE_ORDERS, BK._get = "no", real_get
check(shown == [True, False], "٣ج وتبويبُ «الوسيط» يقول «قراءةٌ فقط» ما دام التطبيقُ مقفلاً ولو كانت البوّابةُ مفتوحة", shown)


async def night_through():
    for m in (0, 5, 10):
        await BM.sync(st, END - timedelta(hours=5) + timedelta(minutes=m))
    still = len(st["positions"]), st["positions"][0]["bk"]["state"] if st["positions"] else None
    await RG.settle(st, END + timedelta(minutes=20))
    return still
try:
    still = asyncio.run(night_through())
    row = (st["closed"] or [{}])[0]
    ended = still == (1, "held") and not st["positions"] and row.get("reason") == "settled" and row.get("bk", {}).get("state") == "closed" and not asked and not any("خارج صقر" in str(x) for x in st["log"])
    note = f"{still} · {row.get('reason')} · {row.get('pl')}"
except Exception as e:                       # noqa: BLE001
    ended, note = False, f"{type(e).__name__}: {e}"
check(ended, "٦ج نطاقٌ تجريبيٌّ مفتوحٌ والأساسيُّ مربوط: لا أمرَ ولا بلاغَ بيع، ويُحسم بإغلاق المؤشّر الرسميّ", note)
ops = (ROOT / ".github/workflows/ops.yml").read_text()
line = next(x for x in ops.splitlines() if "live-readonly) ;;" in x)
check("|word|" in line and line.split(")")[0] and "us|sa|us:cash) ;;" in ops and "$P" not in re.search(r"IBKR_LIVE_USER:.*", ops)[0], "٦ب والمهمّتان تقبلانهما، والسرّان لا يصلان إلا ‏live")

# ٧ البداية
Q = mod("sp_restart11", "scripts/ops/saqr_restart.py")


class Resp:
    def __init__(self, d):
        self.d, self.status_code, self.text = d, 200, ""

    def raise_for_status(self): ...

    def json(self):
        return {"data": self.d}


def begin(have=(), **kw):
    snap = {"paper": False, "ccy": "USD", "summary": {"TotalCashValue": 199.37}, **kw}
    sent = []

    class C:
        async def get(self, url, headers=None, params=None):
            return Resp({"connected": kw.get("on", True), "snapshot": snap if kw.get("on", True) else None} if "broker" in url else {"capital": 1000.0, "positions": list(have)})

        async def post(self, url, headers=None, json=None, params=None):
            if json:
                sent.append(json)
            return Resp({"capital": (json or {}).get("amount"), "positions": []})
    try:
        res = asyncio.run(Q.restart(C(), "us", "cash"))
        return sent[-1]["amount"], res["amount"]
    except SystemExit as e:
        return "✘" if not sent and "لم يتغيّر شيء" in str(e) and not re.search(r"\d+\.\d", str(e)) else f"؟ {e}"


got = [begin(), begin(on=False), begin(paper=True), begin(ccy="SAR"), begin(summary={}), begin(summary={"TotalCashValue": 0.0}), begin(summary={"TotalCashValue": 60000.0}), begin([{"legs": [1]}])]
src = (ROOT / "scripts/ops/saqr_restart.py").read_text()
check(got == [(199.37, 199.37)] + ["✘"] * 7 and "'النقد الموجود في الحساب' if amount == 'cash'" in src, "٧ البدايةُ بنقد الحساب الأساسيّ كما تقوله IBKR — وما لا يُقرأ منه أو لا يصلح لا يغيّر شيئاً", got)

shutil.rmtree(S, ignore_errors=True)
print("\nالنتيجة:", "عطب ✖" if bad else "نظيف ✔")
sys.exit(1 if bad else 0)
