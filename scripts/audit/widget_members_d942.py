#!/usr/bin/env python3
"""حارسُ D942 — ويدجتُ الآيفون لكلّ حساب، والأقسامُ مفعّلةٌ كاملةً افتراضيّاً للحسابات الأخرى.

المالك (2026-12-05): «ضع للحسابات الأخرى قسمَ ويدجت الآيفون بعد إعادة تصميمه وترتيبه … واجعل الأقسامَ مفعّلةً كاملةً بشكلٍ افتراضيّ
للحسابات الأخرى والمستخدمُ يرى ما يريده ويُبقيه، وبنفس لغة الترتيب: اسمٌ طويل، اسمٌ قصير…».

  ١ القائمة: رمزُ الويدجت للعضو (‏/widget/token)، وما سواه من الويدجت المحميّ ليس له
  ٢ رمزُ العضو يحمل رقمَه (‏spw_u<رقمه>_)، ورمزُ المالك لا يُشبهه أبداً
  ٣ النقطةُ العامّة: رمزُ عضوٍ نشِط ⇒ قاعدتُه؛ عضوٌ موقوفٌ أو محذوف ⇒ ‎401‎؛ رمزُ المالك ⇒ قاعدةُ المالك
  ٤ الواجهة: قسمُ «ويدجت الآيفون» في إعدادات العضو، وأزرارُ الرمز لكلّ حساب، وزرُّ «صقر» في ويدجت العضو يفتح قسمَه
  ٥ الافتراضيُّ لحسابٍ بلا ترتيبٍ محفوظ: كلُّ الأقسام ظاهرةٌ بترتيب ‏D886؛ وترتيبُ عضوٍ محفوظٌ يُخفي «الإشعارات» وحدها (الافتراضيُّ
    القديم) يُظهرها مرّةً واحدة، وما يُخفيه بعدها يبقى مخفيّاً، وترتيبُ المالك لا يُمسّ

    python3 scripts/audit/widget_members_d942.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B, F = ROOT / "backend", ROOT / "frontend" / "src"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


HARNESS = r'''
import asyncio, json, os
from app.core import tenancy as T
from app.core import database as D
from app.api.v1.endpoints import widget as W, settings as S
R = {"allow": {p: T.member_allowed(p) for p in ("/api/v1/widget/token", "/api/v1/widget/summary", "/api/v1/widget/watchlist")}}
R["pattern"] = bool(getattr(W, "_MEMBER_TOK", None))
async def main():
    from app.core import users as U
    states = {7: (True, 1), 8: (False, 1)}
    async def fake_state(uid): return states.get(int(uid))
    U.member_state = fake_state
    out = {}
    for tok in ("spw_u7_abc", "spw_u8_abc", "spw_u9_abc", "spw_ownerabc", None):
        D.set_db_route(None)
        try:
            await W._route(tok)
            out[str(tok)] = D.db_route()
        except Exception as e:
            out[str(tok)] = getattr(e, "status_code", type(e).__name__)
    R["route"] = out
    # رمزُ المالك لا يُشبه رمزَ العضو (ألفُ رمز)
    import secrets
    # ‏D971: الدالّةُ التي يولّد بها الخادمُ نفسُها (كان الحارسُ يولّد بلا حلقتها فيسقط ~1.5٪ من المرّات)، وعشرةُ آلاف رمز
    R["owner_like"] = sum(1 for _ in range(10000) if W._MEMBER_TOK.match(W.new_token(None)))
    R["member_ok"] = all(W._MEMBER_TOK.match(W.new_token(7)).group(1) == "7" for _ in range(200))
    # ٥ ترتيبُ العضو المحفوظ
    T.member_uid = lambda: 7
    p = T.user_path(S._LAYOUT_PATH)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({"pageOrder": ["portfolio"], "hiddenPages": ["notifications"]}, open(p, "w"))
    a = (await S.get_layout())["data"]
    json.dump({**a, "hiddenPages": ["notifications"]}, open(p, "w"))     # أخفاها العضوُ بنفسه بعدها
    b = (await S.get_layout())["data"]
    T.member_uid = lambda: None
    po = T.user_path(S._LAYOUT_PATH)
    os.makedirs(os.path.dirname(po), exist_ok=True)
    json.dump({"pageOrder": ["portfolio"], "hiddenPages": ["notifications"]}, open(po, "w"))
    c = (await S.get_layout())["data"]
    R["layout"] = {"first": a.get("hiddenPages"), "after_choice": b.get("hiddenPages"), "owner": c.get("hiddenPages"), "owner_mark": "_d942" in c}
asyncio.run(main())
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d942_"))
(work / "data").mkdir()
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), SP_DATA_DIR=str(work / "data"), LASTGOOD_PATH=str(work / "lg.json"),
           JWT_SECRET="d942-test", APP_PASSWORD="pw-d942", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    A = R["allow"]
    check(A["/api/v1/widget/token"] and not A["/api/v1/widget/summary"] and not A["/api/v1/widget/watchlist"],
          "١ رمزُ الويدجت للعضو، وما سواه من الويدجت المحميّ ليس له", " · ".join(f"{k.split('/widget/')[1]}={'✓' if v else '✗'}" for k, v in A.items()))
    check(R["pattern"] and R["owner_like"] == 0 and R["member_ok"], "٢ رمزُ العضو يحمل رقمَه، ورمزُ المالك لا يُشبهه", f"عشرةُ آلاف رمزٍ للمالك: {R['owner_like']} يُشبه")
    r = R["route"]
    check(r.get("spw_u7_abc") == 7 and r.get("spw_u8_abc") == 401 and r.get("spw_u9_abc") == 401 and r.get("spw_ownerabc") is None and r.get("None") is None,
          "٣ رمزُ عضوٍ نشِط ⇒ قاعدتُه · موقوفٌ أو محذوف ⇒ ‎401‎ · رمزُ المالك ⇒ قاعدةُ المالك", json.dumps(r))
    L = R["layout"]
    check(L["first"] == [] and L["after_choice"] == ["notifications"] and L["owner"] == ["notifications"] and not L["owner_mark"],
          "٥ ترتيبُ العضو القديم يُظهر الأقسامَ مرّةً، واختيارُه بعدها يبقى، وترتيبُ المالك لا يُمسّ", json.dumps(L, ensure_ascii=False))

sp = (F / "pages" / "SettingsPage.tsx").read_text(encoding="utf-8")
wc = (F / "components" / "settings" / "WidgetCard.tsx").read_text(encoding="utf-8")
ws = (F / "lib" / "widgetScript.ts").read_text(encoding="utf-8")
ms = re.search(r"const MEMBER_SECTIONS = new Set\(\[([^\]]*)\]\)", sp)
check(bool(ms) and '"widget"' in ms.group(1) and "isOwner &&" not in wc and 'room: "/watchlist?tab=saqr"' in wc and "opts?.room" in ws,
      "٤ قسمُ «ويدجت الآيفون» في إعدادات العضو، وأزرارُ الرمز لكلّ حساب، وزرُّ «صقر» يفتح قسمَه")
st = (F / "store" / "appStore.ts").read_text(encoding="utf-8")
m = re.search(r"const userLayoutDefaults = \(\) => \(\{(.*?)\}\);", st, re.S)
order = re.search(r'export const DEFAULT_PAGE_ORDER = \[([^\]]*)\]', st)
check(bool(m) and re.search(r"hiddenPages:\s*\[\]", m.group(1)) is not None and bool(order)
      and [x.strip().strip('"') for x in order.group(1).split(",")][:5] == ["portfolio", "market", "watchlist", "reports", "ai"],
      "٥ الافتراضيُّ لحسابٍ بلا ترتيبٍ محفوظ: كلُّ الأقسام ظاهرةٌ بترتيب ‏D886 (طويلٌ فقصير)")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
