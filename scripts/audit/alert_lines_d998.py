#!/usr/bin/env python3
"""حارسُ D998 (الخادم) — المالك 2026-12-09: «التسميةُ على اليمين أو الوسط أو اليسار، أعلى الخطّ أو أسفله، ولونُ التنبيه من إعدادات الشارت،
وما أضعه في الكمبيوتر يظهر في الجوال».

  ١ التنبيهُ يحمل موضعَ اسمه (أفقياً وعمودياً) ولونَه، والقيمُ الغريبةُ تُردّ إلى الافتراض لا تُحفظ
  ٢ التعديلُ يغيّر السعرَ والاسمَ والموضعَ واللونَ ويُعيد حسابَ الاتّجاه من السعر الحيّ
  ٣ لونُ التنبيهات في تفضيلات الحساب على الخادم (‏#rrggbb وحده)، و«تلقائي» يمحوه
    python3 scripts/audit/alert_lines_d998.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:400] if detail else ''}")


work = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = os.path.join(str(work), "lastgood.json")   # المخزنُ المؤقّت قبل استيراد المحرّك (‏audit_sandbox)
os.environ["SP_STATE_DIR"] = str(work)
os.chdir(work)
sys.path.insert(0, str(B))
from app.services import price_alerts as PA                                          # noqa: E402


async def fake_price(sym):
    return 100.0


PA._price = fake_price


async def main():
    a = await PA.create("2222", 105, "target", "مقاومة", "left", "below", "#F23645")
    b = await PA.create("2222", 95, "stop", "", "sideways", "upside", "red; x")
    check(a["ha"] == "left" and a["va"] == "below" and a["color"] == "#f23645" and a["note"] == "مقاومة" and a["dir"] == "up"
          and b["ha"] == "right" and b["va"] == "above" and b["color"] == "" and b["dir"] == "down",
          "١ التنبيهُ يحمل موضعَ اسمه ولونَه، والقيمُ الغريبةُ تُردّ إلى الافتراض", f"{a} · {b}")
    u = await PA.update(a["id"], price=97, note="دعم", ha="center", va="on", color="#2962ff")
    u2 = await PA.update(a["id"], ha="diagonal", color="nope")
    check(u["price"] == 97 and u["note"] == "دعم" and u["ha"] == "center" and u["va"] == "on" and u["color"] == "#2962ff" and u["dir"] == "down"
          and u2["ha"] == "center" and u2["color"] == "",
          "٢ التعديلُ يغيّر السعرَ والاسمَ والموضعَ واللون ويُعيد حسابَ الاتّجاه؛ والموضعُ الغريبُ لا يُحفظ واللونُ الغريبُ يمحى", f"{u} · {u2}")
    p1 = await PA.set_prefs(color="#FF9800")
    lst = await PA.list_alerts("2222")
    p2 = await PA.set_prefs(color="")
    p3 = await PA.set_prefs(color="javascript:alert(1)")
    check(p1["color"] == "#ff9800" and lst["prefs"]["color"] == "#ff9800" and p2["color"] == "" and p3["color"] == "" and p1["push"] is True,
          "٣ لونُ التنبيهات في تفضيلات الحساب على الخادم (‏#rrggbb وحده)، و«تلقائي» يمحوه", f"{p1} · {p2} · {p3}")


asyncio.run(main())
src = (B / "app/api/v1/endpoints/alerts.py").read_text(encoding="utf-8")
check("data.ha, data.va, data.color" in src and "color=data.color" in src, "٤ نقاطُ الخادم تمرّر الموضعَ واللونَ إلى الخدمة")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(1 if fail else 0)
