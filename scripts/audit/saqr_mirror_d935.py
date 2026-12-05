#!/usr/bin/env python3
"""حارسُ D935 — صقرٌ سعوديٌّ لكلّ حساب يتبع صقرَ المالك («عقلٌ واحد ومحافظُ كثيرة»).

المالك 2026-12-05: «لكلّ حسابٍ صقر — ولكن سعوديٌّ فقط؛ أنا لي الأمريكيّ والسعوديّ كلاهما» و«الحساباتُ كلُّها تستفيد من حسابي الرئيسيّ».

في مجلّدين مؤقّتين (دفترُ المالك ودفاترُ الأعضاء) — لا يمسّ ملفّاً حقيقيّاً، ولا شبكةَ ولا ذكاء:
  ١ القائمة: دفترُ العضو له (‏saqr-mine)، وصقرُ المالك ومفاتيحُه مغلقةٌ عليه
  ٢ عضوٌ بلا دفتر ⇒ «لم يبدأ»؛ والتشغيلُ برأس مالٍ يُنشئ دفترَه في مجلّده
  ٣ شراءٌ آليٌّ للمالك يُنسخ بالنسبة نفسها من الثروة وبالسعر نفسِه — والشراءُ اليدويُّ للمالك لا يُنسخ
  ٤ عضوٌ لا يتّسع نقدُه لسهمٍ واحد ⇒ لا شراء، وسببُه في سجلّه
  ٥ العلاماتُ تتبع مراكزَ المالك بلا طلب سعر، والثروةُ تُقرأ منها
  ٦ بيعٌ آليٌّ للمالك يبيع النسخةَ كلَّها بسعره — ولو أوقف العضوُ صقرَه (لا جديد، والقائمُ يُدار حتى خروجه)
  ٧ أصلٌ اختفى من دفتر المالك (أغلقه بيده) ⇒ تُغلق النسخةُ بسعر إغلاقه
  ٨ دفترُ المالك لا يمسّه النسخ، ولا يرى العضوُ منه شيئاً

    python3 scripts/audit/saqr_mirror_d935.py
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
import json, os, hashlib
from app.core import tenancy as T
from app.services import saqr_trader as SQ, saqr_mirror as MR
R = {}
R["allow"] = {p: T.member_allowed(p) for p in ("/api/v1/market/saqr-mine", "/api/v1/market/saqr-mine/start", "/api/v1/market/saqr-mine/capital",
                                              "/api/v1/market/saqr", "/api/v1/market/saqr/run", "/api/v1/market/saqr/toggle")}
# ٢
R["v0"] = MR.view(7)["started"]
MR.set_capital(7, 10000)            # عضوٌ برأس مال 10,000
MR.set_capital(8, 100)              # وعضوٌ صغيرٌ لا يتّسع لسهم
MR.start(9, None); MR.stop(9)       # وثالثٌ أوقف صقرَه قبل الشراء
R["file7"] = os.path.exists(MR.path(7))
R["members"] = MR.members()
# دفترُ المالك: 1,000 ريال
own = SQ.fresh(1000, True, "sa")
k = {"contract": "2222", "symbol": "2222", "name": "أرامكو", "type": "stock", "ask": 25.0, "bid": 25.0, "stop": 23.5, "target": 28.0, "target_label": "مقاومة"}
pos = SQ.buy(own, k, 8, ["سبب"], src="saqr", px=25.0, kind="stock")         # 200 ريال ≈ 20٪ من الثروة
SQ.save(own)
h0 = hashlib.sha1(open(SQ._path("sa"), "rb").read()).hexdigest()
R["n_buy"] = MR.on_buy(own, pos)
m7 = MR.load(7); p7 = m7["positions"][0] if m7["positions"] else {}
R["m7_qty"], R["m7_px"], R["m7_cash"], R["m7_mirror"] = p7.get("qty"), p7.get("entry_px"), m7["cash"], p7.get("mirror_of") == pos["id"]
R["frac_owner"] = round(pos["cost"] / 1000, 4)
R["frac_member"] = round(p7.get("cost", 0) / 10000, 4)
m8 = MR.load(8); R["m8_pos"] = len(m8["positions"]); R["m8_skip"] = any(l["kind"] == "skip" for l in m8["log"])
m9 = MR.load(9); R["m9_pos"] = len(m9["positions"])
# يدويّ المالك لا يُنسخ
man = SQ.buy(own, {**k, "contract": "1120", "symbol": "1120", "name": "الراجحي"}, 2, ["يدويّ"], src="manual", px=60.0, kind="stock")
R["n_manual"] = MR.on_buy(own, man)
# ٥ العلامات
pos["bid"] = 27.0
MR.sync(own)
m7 = MR.load(7)
R["m7_bid"] = m7["positions"][0].get("bid")
R["m7_eq"] = SQ.equity(m7)
R["m7_eq_expect"] = round(m7["cash"] + 27.0 * m7["positions"][0]["qty"], 2)
# ٦ بيعٌ آليّ بعد أن أوقف العضو صقرَه
MR.stop(7)
c = SQ.sell(own, pos["id"], 27.5, "target", "هدف")
R["n_sell"] = MR.on_sell(c)
m7 = MR.load(7)
R["m7_open"] = len(m7["positions"]); R["m7_closed"] = len(m7["closed"])
R["m7_exit"] = m7["closed"][0].get("exit_px") if m7["closed"] else None
R["m7_pl"] = m7["closed"][0].get("pl") if m7["closed"] else None
# ٧ أصلٌ يُغلق بيد المالك خارج الدورة
MR.start(7)
pos2 = SQ.buy(own, {**k, "contract": "2010", "symbol": "2010", "name": "سابك"}, 4, ["سبب"], src="saqr", px=50.0, kind="stock")
MR.on_buy(own, pos2)
c2 = SQ.sell(own, pos2["id"], 52.0, "manual", "أغلقه المالك")       # لم يمرّ بـ on_sell
MR.sync(own)
m7 = MR.load(7)
R["orphan_open"] = len(m7["positions"]); R["orphan_exit"] = m7["closed"][0].get("exit_px") if m7["closed"] else None
# ٨ دفترُ المالك
R["owner_untouched"] = hashlib.sha1(open(SQ._path("sa"), "rb").read()).hexdigest() == h0
v = MR.view(7)
R["view_keys"] = sorted(v.keys())
R["view_has_owner"] = any("1120" == (p.get("symbol")) for p in v["positions"]) or "signals" in v or "settings" in v
print("RESULT " + json.dumps(R, ensure_ascii=False))
'''
state, data = Path(tempfile.mkdtemp(prefix="sp_d935s_")), Path(tempfile.mkdtemp(prefix="sp_d935d_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(state), SP_DATA_DIR=str(data), LASTGOOD_PATH=str(state / "lg.json"),
           JWT_SECRET="d935-test-secret", APP_PASSWORD="pw-d935", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(state), env=env, capture_output=True, text=True, timeout=180)
    in_data = all(str(p).startswith(str(data)) for p in data.rglob("saqr_sa.json"))
finally:
    subprocess.run(["rm", "-rf", str(state), str(data)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    A = R["allow"]
    check(A["/api/v1/market/saqr-mine"] and A["/api/v1/market/saqr-mine/start"] and A["/api/v1/market/saqr-mine/capital"]
          and not A["/api/v1/market/saqr"] and not A["/api/v1/market/saqr/run"] and not A["/api/v1/market/saqr/toggle"],
          "١ دفترُ العضو له، وصقرُ المالك ومفاتيحُه مغلقةٌ عليه", " · ".join(f"{p.split('/market/')[1]}={'✓' if v else '✗'}" for p, v in A.items()))
    check(R["v0"] is False and R["file7"] and R["members"] == [7, 8, 9] and in_data,
          "٢ عضوٌ بلا دفتر «لم يبدأ»، والتشغيلُ يُنشئ دفترَه في مجلّده", f"أعضاء {R['members']}")
    check(R["n_buy"] == 1 and R["m7_mirror"] and R["m7_px"] == 25.0 and abs(R["frac_member"] - R["frac_owner"]) <= 0.01 and R["m9_pos"] == 0
          and R["n_manual"] == 0,
          "٣ الشراءُ الآليُّ يُنسخ بالنسبة نفسها من الثروة وبالسعر نفسِه — لا لمن أوقف صقرَه، ولا يُنسخ يدويُّ المالك",
          f"نسبةُ المالك {R['frac_owner'] * 100:.1f}٪ · العضو {R['frac_member'] * 100:.1f}٪ ({R['m7_qty']} سهم بـ{R['m7_px']}) · اليدويّ {R['n_manual']}")
    check(R["m8_pos"] == 0 and R["m8_skip"], "٤ عضوٌ لا يتّسع نقدُه لسهم ⇒ لا شراء، وسببُه في سجلّه")
    check(R["m7_bid"] == 27.0 and R["m7_eq"] == R["m7_eq_expect"], "٥ العلاماتُ تتبع مراكزَ المالك والثروةُ تُقرأ منها — بلا طلب سعر",
          f"الطلب {R['m7_bid']} · الثروة {R['m7_eq']}")
    check(R["n_sell"] == 1 and R["m7_open"] == 0 and R["m7_closed"] == 1 and R["m7_exit"] == 27.5 and (R["m7_pl"] or 0) > 0,
          "٦ البيعُ الآليُّ يبيع النسخةَ كلَّها بسعره — ولو أوقف العضوُ صقرَه", f"خروج {R['m7_exit']} · النتيجة {R['m7_pl']}")
    check(R["orphan_open"] == 0 and R["orphan_exit"] == 52.0, "٧ أصلٌ أُغلق بيد المالك ⇒ تُغلق نسختُه بسعر إغلاقه", f"خروج {R['orphan_exit']}")
    check(R["owner_untouched"] and not R["view_has_owner"], "٨ دفترُ المالك لا يمسّه النسخ، ولا يرى العضوُ منه شيئاً", ", ".join(R["view_keys"][:8]) + "…")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
