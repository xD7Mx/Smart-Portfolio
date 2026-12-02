#!/usr/bin/env python3
"""حارسُ D478: ملاحظاتُ المالك على الجوّال — المحفظةُ والتوزيعُ النسبيّ وحقلُ الدخول.

    python3 scripts/audit/mobile_portfolio_d478.py
"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = open(os.path.join(ROOT, "frontend/src/pages/PortfolioPage.tsx"), encoding="utf-8").read()
L = open(os.path.join(ROOT, "frontend/src/pages/LoginPage.tsx"), encoding="utf-8").read()
fail = 0
def check(ok, label):
    global fail
    if not ok: fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}")

check(">مركز مغلق<" not in P and "!(h.total_shares > 0)" not in P,
      "١ «الشركاتُ بالمحفظة لا أريدها مركزاً مغلقاً» — كلُّ شركةٍ ببطاقتها الكاملة على الجوّال")
# ‏D695: بطاقاتُ الجوال صارت بنمط التطبيق (‏data-role="alloc-cards") — والنسبةُ الحاليةُ في شريط الوزن «الحالي X٪»
i = P.find('data-role="alloc-cards"')
mob = P[i:i + 6000] if i >= 0 else ""
check("const cw = Number(it.current_weight)" in mob and "الحالي <b" in mob and "{cw}%" in mob,
      "٢ «التوزيعُ النسبيّ لا يُظهر نسبةَ الامتلاك الحالية» — تظهر في بطاقة الجوّال")
check("onClick={e =>" in L and "el.focus()" in L and "const el = pwRef.current" in L and "ref={pwRef}" in L,
      "٣ «لا يظهر كيبورد الجوال» — لمسةٌ على بطاقة الدخول تركّز الحقل (سفاري لا يفتح اللوحةَ للتركيز التلقائيّ)")
# ‏D878: صارت شاشةُ الدخول واجهةَ زائرٍ تُفتح لوحتُها بزرّ — فلا تركيزَ تلقائيَّ إطلاقاً (أقوى من «للحاسوب وحده»):
# اللوحةُ تُظهَر بـflushSync وتُركَّز في لمسة الزرّ نفسِها، فتظهر لوحةُ المفاتيح على الآيفون
check("el.blur()" in L and "autoFocus" not in L and re.search(r"flushSync\(\(\) => (\{[^}]*)?setOpen\(true\)", L) is not None
      and "el?.focus({ preventScroll: true })" in L,
      "٤ «باقي تطبيق PWA لا تخرج لوحة المفاتيح» — لا تركيزَ تلقائيّ، واللمسةُ (زرُّ الدخول أو اللوحة) تُحدث تركيزاً جديداً")
print(f"{'FAIL' if fail else 'PASS'} D478 — ملاحظاتُ الجوّال")
sys.exit(fail)
