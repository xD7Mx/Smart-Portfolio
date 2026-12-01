#!/usr/bin/env python3
"""حارسُ D856 — علامةُ ✕ بجانب كلّ شركةٍ في القائمة الجانبية (المالك 2026-12-01: «بدل ما أضغط زرَّ التعديل فوق»).
  ١ الزرُّ في القوائم وحدها (لا «محفظتي» — صفوفُها مراكزُ المحفظة لا تُحذف من هنا) ولصاحب الحساب.
  ٢ يُزيل من القائمة التي فيها الصفّ (الأولى أو الثانية) — لا من الأولى دائماً.
  ٣ يظهر عند المرور ودائماً على اللمس، وهدفُ اللمس ≥ 32px، والحركةُ تحترم التقليل.

    python3 scripts/audit/side_remove_d856.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
tr = (ROOT / "frontend/src/components/market/TradeRoom.tsx").read_text(encoding="utf-8")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


check('{!edit && owner && listId !== "mine" && gidOf(listId) != null && (' in tr and 'data-role="troom-x"' in tr,
      "١ ✕ في القوائم وحدها ولصاحب الحساب — لا «محفظتي»")
check("mutationFn: ({ s, g }: { s: string; g: number }) => marketApi.watchRemove(s, g)," in tr
      and "remove.mutate({ s: r.symbol, g: gidOf(listId)! })" in tr and "renderRow(withLive(r), i, false, list2, rows2.length)" in tr
      and "marketApi.watchRemove(s, gid!)" not in tr,
      "٢ الإزالةُ من قائمة الصفّ نفسِها (الأولى أو الثانية)")
x = css.split(".troom-x {")[1].split("}")[0]
check("min-width: 32px" in x and "min-height: 32px" in x and ".troom-row:hover .troom-x" in css and "@media (hover: none) { .troom-x" in css
      and "prefers-reduced-motion: reduce) { .troom-x" in css,
      "٣ يظهر عند المرور ودائماً على اللمس، بهدفٍ ≥ 32px")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
