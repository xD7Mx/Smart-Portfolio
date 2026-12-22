#!/usr/bin/env python3
"""‏D1101 — متى رُبط الحسابُ الأساسيّ لا يخرج من مهامّ الخادم مبلغ: المستودعُ عامٌّ وسجلُّ المهمّة يراه كلُّ أحد. يمرّ به مخرَجُ كلِّ مهمّة (‏ops.yml).

يُحجب كلُّ عددٍ بكسرٍ أو بفواصل آلاف، وكلُّ عددٍ معه $ أو «دولار» أو «سهم»، وكلُّ عددٍ صحيحٍ من ثلاث خاناتٍ فأكثر. وتبقى النِّسبُ والتواريخُ والأوقاتُ والعدُّ الصغير والرموز."""
import re
import sys

UNIT = r"\s*(?:\$|USD|دولار|سهم|أسهم)"
KEEP = (r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?"        # يومٌ أو لحظة
        r"|\d{1,2}:\d{2}(?::\d{2})?(?![\d.])"                                                         # ساعة
        r"|(?!USD)[A-Za-z_][A-Za-z0-9_]*(?:-[A-Za-z0-9_]+)*"                                          # رمزٌ أو معرّف
        r"|(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}(?![0-9A-Za-z])"                                           # بصمةُ إيداع
        r"|\d[\d,]*(?:\.\d+)?\s*[%٪]")
RX = re.compile(rf"(?P<keep>{KEEP})|(?P<pre>(?:\$|USD)\s*[-−+]?)?(?P<num>\d[\d,]*(?:\.\d+)?)(?P<unit>{UNIT})?")


def mask(line: str) -> str:
    def f(m):
        if m["keep"]:
            return m["keep"]
        n = m["num"]
        if m["pre"] or m["unit"] or "." in n or "," in n.rstrip(",") or len(n.rstrip(",")) >= 3:
            return (m["pre"] or "") + "•••" + ("," if n.endswith(",") else "") + (m["unit"] or "")
        return m[0]
    return RX.sub(f, line)


if __name__ == "__main__":
    for ln in sys.stdin:
        sys.stdout.write(mask(ln))
        sys.stdout.flush()
