#!/usr/bin/env python3
"""أيُّ النسخ الاحتياطية القديمة تُحذف من الدرايف (‏D868) — يقرأ أسماءَ الملفّات من مدخله ويطبع ما يُحذف وحده.

القاعدة: يُحتفظ بآخر سبعة أيام (‏D874 · المالك 2026-12-02: «تمام» على اقتراح سبعة أيامٍ وشهريّةٍ سنةً)، وبنسخة اليوم الأوّل من كلّ شهرٍ سنةً كاملة، وبالأحدث دائماً ولو قدُم (فلا يفرغ المجلدُ أبداً).
ولا يُلمس ملفٌّ لا يطابق اسمُه نمطَ النسخ (‏sp-YYYY-MM-DD.tar.gpg) — ما وضعه المالكُ في المجلد بيده يبقى.

    rclone lsf … | python3 scripts/ops/backup_keep.py 2026-12-02
"""
import re
import sys
from datetime import date

PAT = re.compile(r"^sp-(\d{4}-\d{2}-\d{2})\.tar\.gpg$")
DAILY_DAYS = 7
MONTHLY_DAYS = 365


def to_delete(names, today: date) -> list[str]:
    dated = []
    for n in names:
        n = n.strip()
        m = PAT.match(n)
        if not m:
            continue
        try:
            dated.append((date.fromisoformat(m.group(1)), n))
        except ValueError:
            continue
    if not dated:
        return []
    newest = max(dated)[1]
    out = []
    for d, n in dated:
        age = (today - d).days
        if n == newest or age <= DAILY_DAYS or (d.day == 1 and age <= MONTHLY_DAYS):
            continue
        out.append(n)
    return sorted(out)


if __name__ == "__main__":
    gone = to_delete(sys.stdin.read().splitlines(), date.fromisoformat(sys.argv[1]))
    if gone:
        print("\n".join(gone))
