#!/usr/bin/env python3
"""حارسُ D923 — التدقيق F-49: قراءةٌ فاشلةٌ لملفّ حالةٍ تكتب فوقه حالةً فارغة.

كانت ‏saqr_trader.load و‏option_picks.book_* و‏robo_orders.load/save تبتلع كلَّ خطأ قراءةٍ وتعود بحالةٍ فارغة، فيكتبها الحفظُ
التالي فوق الملفّ: دفترُ صقرٍ تالفٌ أو خطأُ قرصٍ عابرٌ ⇒ الدفترُ كلُّه (الصفقاتُ والسجلُّ وأوامرُ المالك) يُستبدل بدفترٍ جديدٍ بصمت؛
وفي الملفّات المشتركة يُكتب مدخلُ واحدٍ فوق الجميع (أوامرُ المحافظ الأخرى، ودفاترُ الميزانيّات الأخرى).

  ١ دفترُ صقرٍ تالف ⇒ يُنقل جانباً بايتاً ببايت ويبدأ دفترٌ جديد — والحفظُ بعده لا يمسّ المنقول
  ٢ خطأُ قراءةٍ عابرٌ في دفتر صقر ⇒ يُرفع ولا يُعاد دفترٌ فارغ، والملفُّ كما هو
  ٣ دفترٌ بياناتُه لا تُفهم (رأسُ مالٍ نصّيّ) ⇒ يُنقل جانباً لا يُمحى
  ٤ دفترُ الخيارات: خطأٌ عابرٌ أثناء حفظ ميزانيّة ⇒ يُرفع، ودفترُ الميزانيّة الأخرى باقٍ · والتالفُ يُنقل جانباً
  ٥ أوامرُ المستشار: خطأٌ عابرٌ أثناء حفظ محفظة ⇒ يُرفع، وأوامرُ المحفظة الأخرى باقية · والتالفُ يُنقل جانباً
  ٦ الحفظُ ذرّيٌّ ومثبَّتٌ على القرص (‏fsync ثمّ ‏os.replace)، والقراءةُ والكتابةُ العاديّتان كما كانتا

    python3 scripts/audit/state_files_d923.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


HARNESS = r'''
import builtins, errno, glob, json, os
R = {}
real_open = builtins.open
BLOCK = set()


def flaky(path, mode="r", *a, **k):
    if str(path) in BLOCK and "w" not in mode and "a" not in mode:
        raise OSError(errno.EIO, "Input/output error")
    return real_open(path, mode, *a, **k)


builtins.open = flaky


def quarantined(path):
    return sorted(glob.glob(path + ".unreadable-*"))


def raises(fn):
    try:
        fn()
        return None
    except OSError as e:
        return e.errno


from app.services import saqr_trader as SQ
from app.services import option_picks as OP
from app.services import robo_orders as RO

# ١ دفترُ صقرٍ تالف
p = SQ._path("us")
bad = b'{"capital": 150, "positions": [{"symbol": "NIO"'
real_open(p, "wb").write(bad)
st = SQ.load("us")
q = quarantined(p)
SQ.save(st)
R["corrupt"] = {"fresh": st["capital"] == SQ.fresh(market="us")["capital"] and not st["positions"],
                "q": len(q), "same": bool(q) and real_open(q[0], "rb").read() == bad,
                "after_save": bool(q) and os.path.exists(q[0]) and real_open(q[0], "rb").read() == bad}
for f in q:
    os.remove(f)

# ٢ خطأُ قراءةٍ عابر
good = SQ.fresh(150.0, True, "us")
good["settings"] = {"auto": True, "per_trade": 150}
good["closed"] = [{"id": "c1", "symbol": "AAPL", "pl": 12.5}]
SQ.save(good)
raw = real_open(p, "rb").read()
BLOCK.add(p)
R["transient"] = {"raised": raises(lambda: SQ.load("us")), "unchanged": real_open(p, "rb").read() == raw, "q": len(quarantined(p))}
BLOCK.discard(p)
back = SQ.load("us")
R["roundtrip"] = back["capital"] == 150.0 and back["settings"].get("per_trade") == 150 and back["closed"][0]["symbol"] == "AAPL"

# ٣ بياناتٌ لا تُفهم
weird = json.dumps({"capital": "abc", "on": True}).encode()
real_open(p, "wb").write(weird)
st3 = SQ.load("us")
q3 = quarantined(p)
R["weird"] = {"fresh": not st3["positions"] and isinstance(st3["capital"], float), "q": len(q3),
              "same": bool(q3) and real_open(q3[0], "rb").read() == weird}

# ٤ دفترُ الخيارات
bp = OP._book_path()
OP.book_save(500, {"open": [{"id": "keep-500"}], "closed": []})
OP.book_save(200, {"open": [{"id": "x-200"}], "closed": []})
rawb = real_open(bp, "rb").read()
BLOCK.add(bp)
err = raises(lambda: OP.book_save(200, {"open": [], "closed": []}))
BLOCK.discard(bp)
keep = OP.book_load(500)["open"]
R["book"] = {"raised": err, "unchanged": real_open(bp, "rb").read() == rawb, "keep": keep[:1] == [{"id": "keep-500"}],
             "budgets": OP.book_budgets()}
real_open(bp, "wb").write(b"{broken")
R["book"]["corrupt_budgets"] = OP.book_budgets()
R["book"]["corrupt_q"] = len(quarantined(bp))

# ٥ أوامرُ المستشار
rp = RO._path()
RO.save({"paused": False, "orders": [{"id": "keep-p1"}], "stops": {}}, pid=1)
RO.save({"paused": False, "orders": [{"id": "x-p2"}], "stops": {}}, pid=2)
rawr = real_open(rp, "rb").read()
BLOCK.add(rp)
err = raises(lambda: RO.save({"paused": True, "orders": [], "stops": {}}, pid=2))
BLOCK.discard(rp)
R["robo"] = {"raised": err, "unchanged": real_open(rp, "rb").read() == rawr, "keep": RO.load(1)["orders"][:1] == [{"id": "keep-p1"}]}
real_open(rp, "wb").write(b"[1, 2")
R["robo"]["corrupt_empty"] = RO.load(2)["orders"] == []
R["robo"]["corrupt_q"] = len(quarantined(rp))
print("RESULT " + json.dumps(R, ensure_ascii=False))
'''

work = Path(tempfile.mkdtemp(prefix="sp_d923_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           LASTGOOD_PATH=str(work / "lg.json"), JWT_SECRET="d923-test-secret", APP_PASSWORD="pw-d923")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=300)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "١–٥ السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
EIO = 5
C = R["corrupt"]
check(C["fresh"] and C["q"] == 1 and C["same"] and C["after_save"],
      "١ دفترُ صقرٍ تالف ⇒ يُنقل جانباً بايتاً ببايت ويبدأ دفترٌ جديد، والحفظُ بعده لا يمسّه", json.dumps(C))
T = R["transient"]
check(T["raised"] == EIO and T["unchanged"] and T["q"] == 0 and R["roundtrip"],
      "٢ خطأُ قراءةٍ عابرٌ ⇒ يُرفع لا دفترٌ فارغ، والملفُّ كما هو · والقراءةُ والكتابةُ العاديّتان كما كانتا", json.dumps({**T, "roundtrip": R["roundtrip"]}))
W = R["weird"]
check(W["fresh"] and W["q"] == 1 and W["same"], "٣ دفترٌ بياناتُه لا تُفهم ⇒ يُنقل جانباً لا يُمحى", json.dumps(W))
K = R["book"]
check(K["raised"] == EIO and K["unchanged"] and K["keep"] and K["budgets"] == [200, 500] and K["corrupt_budgets"] == [] and K["corrupt_q"] == 1,
      "٤ دفترُ الخيارات: خطأٌ عابرٌ أثناء الحفظ ⇒ يُرفع ودفترُ الميزانيّة الأخرى باقٍ · والتالفُ يُنقل جانباً", json.dumps(K))
O = R["robo"]
check(O["raised"] == EIO and O["unchanged"] and O["keep"] and O["corrupt_empty"] and O["corrupt_q"] == 1,
      "٥ أوامرُ المستشار: خطأٌ عابرٌ أثناء الحفظ ⇒ يُرفع وأوامرُ المحفظة الأخرى باقية · والتالفُ يُنقل جانباً", json.dumps(O))
sf = (B / "app/core/state_file.py").read_text(encoding="utf-8") if (B / "app/core/state_file.py").exists() else ""
srcs = {n: (B / f"app/services/{n}.py").read_text(encoding="utf-8") for n in ("saqr_trader", "option_picks", "robo_orders")}
legacy = [n for n, s in srcs.items() if "json.dump(" in s and "open(tmp" in s]
check("os.fsync(" in sf and "os.replace(tmp, path)" in sf and not legacy,
      "٦ الحفظُ ذرّيٌّ ومثبَّتٌ على القرص (‏fsync ثمّ ‏os.replace) في الثلاثة", "بقي حفظٌ قديم: " + ", ".join(legacy) if legacy else "")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
