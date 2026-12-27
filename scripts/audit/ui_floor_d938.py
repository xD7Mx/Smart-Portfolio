#!/usr/bin/env python3
"""حارسُ D938 — مسحُ المرحلة التاسعة (الواجهةُ الحقيقيّة على 15 شاشة × مقاسين × مظهرين): ما قِيس دون أرضيّة الميثاق.

  ١ لا نصَّ دون ‎9.5px‎ في الواجهة (CLAUDE.md: «أصغر خطّ ٩٫٥px») — أصنافُ ‏Tailwind والأنماطُ والمخطّطاتُ و‏CSS؛ وما استُثني باسمه وسببه
  ٢ عدّادُ الإشعارات: أرضيّتُه ‎--badge-neg‎ والأبيضُ عليها ≥ ‎4.5:1‎ — كان ‎--neg-ink‎ وفي الداكن ‎#f87171‎ = ‎2.77:1‎
  ٣ زرُّ البحث في السطر: هدفُ لمسٍ ‎32px‎ على شاشات اللمس — كان ‎26×26‎
  ٤ «تداول» لا يُصاب ⇒ الأحداثُ الجوهريّةُ في صفحة الشركة فارغةٌ لا خطأ ‎500‎ (اكتشافُ نقطة الإفصاحات كان يُطلق الاستثناء)

    python3 scripts/audit/ui_floor_d938.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "frontend" / "src"
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


# ١ أرضيّةُ الخطّ
# مستثنًى باسمه وسببه — لا يُضاف إليه إلا بقرارٍ يُذكر هنا
ALLOW = {
}
PATS = [
    (re.compile(r"text-\[(\d+(?:\.\d+)?)px\]"), "صنف"),
    (re.compile(r"fontSize\s*:\s*(\d+(?:\.\d+)?)\s*[,}]"), "نمط"),
    (re.compile(r"fontSize\s*=\s*\{?\s*(\d+(?:\.\d+)?)\s*\}?"), "خاصّيّة"),
    (re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)px"), "CSS"),
]
low = []
for p in list(F.rglob("*.tsx")) + list(F.rglob("*.ts")) + list(F.rglob("*.css")):
    rel = p.relative_to(F).as_posix()
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        for rx, kind in PATS:
            for m in rx.finditer(line):
                if float(m.group(1)) < 9.5 and not any(rel == a and sel in line for (a, sel) in ALLOW):
                    low.append(f"{rel}:{i} {kind} {m.group(1)}px")
check(not low, "١ لا نصَّ دون ‎9.5px‎ في الواجهة (وما استُثني باسمه وسببه)", " · ".join(low[:8]) or f"مستثنًى {len(ALLOW)}")

# ٢ عدّادُ الإشعارات
def lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


css = (F / "styles" / "globals.css").read_text(encoding="utf-8")
lay = (F / "components" / "common" / "MainLayout.tsx").read_text(encoding="utf-8")
badges = re.findall(r'className="notif-count[^"]*"', lay)
m = re.search(r"--badge-neg:\s*(#[0-9a-fA-F]{6})", css)
cr = (1.05) / (lum(m.group(1)) + .05) if m else 0
check(badges and all("bg-[var(--badge-neg)]" in b for b in badges) and cr >= 4.5,
      "٢ عدّادُ الإشعارات على أحمرٍ مصمَتٍ يحمل الأبيضَ ≥ ‎4.5:1‎ في المظهرين", f"عدّادات {len(badges)} · الأبيضُ عليه {cr:.2f}:1")

# ٣ زرُّ البحث
mm = re.search(r"@media\s*\(pointer:\s*coarse\)\s*\{\s*\.inline-search-btn\s*\{([^}]*)\}", css)
w = re.search(r"width:\s*(\d+)px", mm.group(1)) if mm else None
h = re.search(r"height:\s*(\d+)px", mm.group(1)) if mm else None
check(bool(w and h and int(w.group(1)) >= 32 and int(h.group(1)) >= 32), "٣ زرُّ البحث في السطر هدفُ لمسٍ ‎32px‎ على شاشات اللمس",
      f"{w.group(1) if w else '؟'}×{h.group(1) if h else '؟'}")

# ٤ «تداول» لا يُصاب
HARNESS = r'''
import asyncio, json
from app.services import tadawul_http as TH, tadawul_disclosure as TD, cache
async def boom(*a, **k):
    raise ConnectionError("proxy refused")
TH.fetch = boom
TH.smart_fetch = boom
R = {}
async def main():
    try:
        R["ep"] = await TD._endpoint()
        R["list"] = await TD.list_for("2222")
        from app.services.events_view import for_display
        v = await for_display("2222")
        R["view"] = len((v or {}).get("events") or [])
        R["err"] = None
    except Exception as e:
        R["err"] = f"{type(e).__name__}: {e}"
asyncio.run(main())
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d938_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), JWT_SECRET="d938-test",
           APP_PASSWORD="pw-d938", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", SP_CACHE_WRITE_EVERY="3600")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "٤ السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:200])
else:
    R = json.loads(line[7:])
    check(R["err"] is None and R.get("ep") is None and R.get("list") == [] and R.get("view") == 0,
          "٤ «تداول» لا يُصاب ⇒ الأحداثُ الجوهريّةُ فارغةٌ لا خطأ", R["err"] or f"نقطة {R.get('ep')} · قائمة {R.get('list')} · عرض {R.get('view')}")
# ‏D956 (‏F-63) · ‏D1190: النسبةُ بجانب السعر — كانت في مربّعٍ ضيّقٍ بأرضيّة ‎9.5px‎، ثمّ خرجت من المربّع في التصميم الموحَّد
# فصارت سطراً مقروءاً بخانتين: لا يقلّ حجمُها عن ‎12px‎ ولا يُقتطع عشريُّها لأجل ضلعٍ لم يعد موجوداً.
_hr = (F / "components" / "portfolio" / "HoldingRow.tsx").read_text(encoding="utf-8")
_gc = (F / "styles" / "globals.css").read_text(encoding="utf-8")
_sz = [float(x) for x in re.findall(r"\.hold-price-chg \{[^}]*?font-size:\s*([\d.]+)px", _gc)]
check(bool(_sz) and min(_sz) >= 12 and 'className="hold-price-chg" dir="ltr"' in _hr and 'c.toFixed(2) + "%"' in _hr,
      "٥ ‏D956 · ‏D1190: نسبةُ التغيّر بجانب السعر ‎12px‎ فأكثر، بخانتين، وباتّجاهها", str(_sz))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
