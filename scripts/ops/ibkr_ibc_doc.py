"""‏D1101 — ما تقوله وثائقُ IBC نفسُها (المثبَّتةُ في حاوية البوّابة) عن انتهاء مهلة الموافقة على الجوال: أيُعاد الطلبُ أم تنتظر نافذةُ الدخول؟

يُسأل قبل ربط الحساب الأساسيّ، لأنّ كلَّ دخولٍ إليه طلبُ موافقةٍ على جوال المالك. قراءةٌ وحدها من نموذج الإعداد الموزَّع مع IBC
(‏/opt/ibc) — لا من ملفّ الدخول (‏/root/ibc) الذي فيه بياناتُه.
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_ibc_doc.py          مهلةُ الموافقة على الجوال
    docker exec -i sp_ibgw python - weekly < scripts/ops/ibkr_ibc_doc.py   الإعادةُ اليوميّة والدخولُ الأسبوعيّ
"""
import re
import sys

KEYS = re.compile(r"cold.?restart|auto.?restart|read.?only login|readonlylogin" if len(sys.argv) > 1 else r"second.?factor|2fa|relogin", re.I)
for path in ("/opt/ibc/config.ini", "/opt/ibc/scripts/ibcstart.sh"):
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError as e:
        print(f"✘ {path}: {type(e).__name__}")
        continue
    hits = [i for i, x in enumerate(lines) if KEYS.search(x)]
    show = sorted({j for i in hits for j in range(max(0, i - 3), min(len(lines), i + 12))})
    print(f"══ {path}: {len(lines)} سطراً، {len(hits)} موضعاً")
    last = None
    for j in show:
        if last is not None and j != last + 1:
            print("   …")
        print(f"{j + 1:5} {lines[j][:200]}")
        last = j
