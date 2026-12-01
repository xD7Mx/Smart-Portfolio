#!/usr/bin/env python3
"""حارسُ D864 · D865 — أيقوناتُ أحداث الشركة على الرسم: لونُها وشكلُها، وبطاقتُها عند الضغط.

  · ‏D864 (المالك 2026-12-01): «اجعل منحةَ الأسهم أو التجزئة برتقاليّاً مثل تريدنق فيو، والأيقوناتُ دائرةٌ غيرُ ممتلئة اللون داخليّاً».
      ١ الدائرةُ بحدٍّ ملوّنٍ وحرفٍ بلونه، وداخلُها أرضيةُ الرسم — على الرسم وفي قائمة «الأحداث» معاً.
      ٢ ‏S برتقاليّ برمزٍ خاصٍّ مقروءٍ حرفاً في المظهرين (‏--ev-orange)، و«في حدود التوقّع» به؛ والتخفيضُ وحده أحمرُ كقائمته.
  · ‏D865 (المالك 2026-12-01): «الضغطُ على الأيقونة يتفاعل ويُخرج قائمةً جميلةً من وحي تصميم تطبيقنا بالتفاصيل — ولو كانت عدّةُ أيقوناتٍ
    بجانب بعضها فالضغطُ على واحدةٍ يُظهرها كلَّها مثل تريدنق فيو».
      ٣ الضغطُ يجمع الأيقونةَ وجاراتِها المتلاصقة، ويسبق فتحَ إعدادات المؤشّر.
      ٤ البطاقةُ صفٌّ لكلّ حدث: دائرتُه بلونه، واسمُه وتاريخُه، ووسمُ نتيجته وتفصيلُه — والأرقامُ بإشاراتها معزولةٌ في السطر العربيّ.
      ٥ تظهر وتختفي بانسياب (مع تفضيل تقليل الحركة)، وتُغلق بـEsc وبالضغط خارجها وبتبديل السهم أو الإطار.
(والضغطُ نفسُه في المتصفّح يقيسه ‎corp_card_d865.mjs‎.)

    python3 scripts/audit/corp_icons_d864.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
ov = (ROOT / "frontend/src/lib/chartOverlay.ts").read_text(encoding="utf-8")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
ce = (ROOT / "frontend/src/components/chart/CorpEvents.tsx").read_text(encoding="utf-8")

db = ov[ov.index("private drawBadges("):ov.index("badgeCluster(")]
arc = db[db.index("ctx.arc("):db.index("ctx.fillText(")]
check("ctx.fillStyle = this.bg; ctx.fill();" in arc and "ctx.strokeStyle = b.color" in arc and arc.index("ctx.fillStyle = b.color;") > arc.index("ctx.strokeStyle = b.color")
      and "ctx.fillStyle = b.color; ctx.fill()" not in db,
      "١ الدائرةُ على الرسم بحدٍّ ملوّنٍ وحرفٍ بلونه، وداخلُها أرضيةُ الرسم لا لونُ الحدث")
ic = re.findall(r"^\.ce-(?:row|ic)[^{]*\.ce-ic[^{]*\{[^}]*\}|^\.ce-ic[^{]*\{[^}]*\}", css, flags=re.M)
base = next((r for r in ic if r.startswith(".ce-ic {")), "")
check(base and "background: transparent" in base and "border: 1.5px solid currentColor" in base
      and not any("background: color-mix" in r or "background: var(--field)" in r for r in ic),
      "١ب وأيقوناتُ قائمة «الأحداث» مثلُها: حدٌّ بلون الحدث لا تعبئة", f"{len(ic)} قاعدة")
root = re.search(r":root\s*\{\s*--ev-orange:\s*(#[0-9a-f]{6});\s*\}", css)
light = re.search(r"html\.light\s*\{\s*--ev-orange:\s*(#[0-9a-f]{6});\s*\}", css)


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

okc = root and light and ratio(light.group(1), "#ffffff") >= 4.5 and ratio(root.group(1), "#131722") >= 4.5
check('S: "--ev-orange"' in pc and 'flat: "--ev-orange"' in pc and 'e.k === "reduction" ? "--neg-ink"' in pc
      and 'k === "S" && es.every(e => e.k === "reduction")' in pc and okc
      and '.ce-row[data-k="bonus"] .ce-ic, .ce-row[data-k="split"] .ce-ic { color: var(--ev-orange); }' in css
      and '.ce-ic[data-tone="flat"] { color: var(--ev-orange); }' in css,
      "٢ ‏S برتقاليٌّ برمزه الخاصّ في المظهرين (≥ 4.5:1 حرفاً)، و«في الحدود» به، والتخفيضُ أحمر — على الرسم وفي القائمة",
      f"الفاتح {ratio(light.group(1), '#ffffff'):.2f} · الداكن {ratio(root.group(1), '#131722'):.2f}" if root and light else "الرمزُ غيرُ معرَّف في المظهرين")

oc = pc[pc.index("const onClick = (p: MouseEventParams) => {"):]
oc = oc[:oc.index("chart.subscribeClick(onClick)")]
check("badgeCluster(mx: number, my: number, H: number)" in ov and "const gap = 2 * 8 + 8;" in ov
      and oc.index("badgeCluster(") < oc.index("hoveredSeries") and "return;" in oc[oc.index("badgeCluster("):oc.index("hoveredSeries")],
      "٣ الضغطُ يجمع الأيقونةَ وجاراتِها المتلاصقة ويفتح بطاقتَها قبل إعدادات المؤشّر")
check('data-role="pc-evpop"' in pc and 'data-role="pc-evpop-row"' in pc and "evChip(e," in pc and "ltrNums(sub)" in pc
      and 'style={{ color: e.color }}' in pc and ".sort((a, c) => (a.d < c.d ? 1" in pc and "ltrNums(e.title)" in ce
      and '"فاقت التوقّع"' in pc and '"دون التوقّع"' in pc and '"في حدود التوقّع"' in pc and "تراجعٌ عن الربع المماثل" in pc,
      "٤ البطاقةُ صفٌّ لكلّ حدثٍ — دائرتُه بلونه واسمُه وتاريخُه ووسمُ نتيجته وتفصيلُه — والأحدثُ أوّلاً، والأرقامُ معزولة")
# التحقّقُ من عزل الأرقام على سطرٍ حقيقيّ بالتعبير نفسِه
m = re.search(r"s\.split\(/(.+?)/\)", ce)
parts = re.split(m.group(1).replace("\\-", "\\-"), "صافي ربح 1,250.4 مليون · +12.3٪ عن الربع المماثل") if m else []
check(parts and parts[1::2] == ["1,250.4", "+12.3٪"] and parts[2].startswith(" "),
      "٤ب والرقمُ بإشارته ونسبته وحدةٌ معزولة، والمسافةُ بعده باقيةٌ خارجه", " | ".join(parts[1::2]))
check("@keyframes evPopIn" in css and "@keyframes evPopOut" in css and ".pc-evpop.leaving" in css
      and "@media (prefers-reduced-motion: reduce) { .pc-evpop, .pc-evpop.leaving { animation: none; } }" in css
      and 'e.key === "Escape"' in pc and 'document.addEventListener("pointerdown", down, true)' in pc
      and "useEffect(() => { closePopRef.current(true); }, [symbol, tf, evOn]);" in pc and "min-width: 32px; min-height: 32px" in css[css.index(".pc-evpop-x"):][:300],
      "٥ تظهر وتختفي بانسياب (ومع تقليل الحركة بلا حركة)، وتُغلق بـEsc وبالضغط خارجها وبتبديل السهم أو الإطار، وزرُّ إغلاقها ≥ 32px")
# ‏D866 (المالك 2026-12-01): «أريد الحرفَ وحوله دائرة، والحرفُ والدائرةُ بلونٍ واحد — لونِ حالة الأيقونة» · «أزل العدّادَ الذي يظهر عند طيّ الأسماء»
check("const BADGE_FONT = '-apple-system" in ov and "sans-serif" in ov[ov.index("const BADGE_FONT"):][:160] and "${BADGE_FONT}" in db and "${this.font}" not in db
      and "pc-fold-n" not in pc and ".pc-fold-n" not in css,
      "٦ ‏D866: حرفُ الأيقونة لاتينيٌّ صريحٌ بلون دائرتها، ولا عدّادَ بجانب سهم طيّ المؤشّرات")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
