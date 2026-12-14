"""خطُّ الأساس: دخولٌ في كلّ يومٍ صاعدٍ بلا إشارة صقر (كلّ خمسة أيامٍ للسهم) — هل الإشارةُ تضيف شيئاً فوق اتّجاه السوق؟"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import deep
from deep import data, reg, rep, run
# نُبدّل الإشاراتِ بإشاراتٍ «كلُّ يومٍ خامسٍ صاعد» شراءً
for s in list(data):
    b, sig, iv = data[s]
    fake = {x["date"]: ["full", "long"] for k, x in enumerate(b) if k >= 260 and k % 5 == 0 and reg.get(x["date"]) == "up"}
    data[s] = (b, fake, iv)
for uni in ("etf", "stocks"):
    for dte, mny, hold in ((45, 0.0, 40), (90, 0.05, 40), (180, 0.10, 40), (45, 0.0, 20)):
        rep(f"[أساس بلا إشارة · {uni} · شراءٌ في صاعد · {dte}ي · داخلَ المال {int(mny*100)}٪ · احتفاظ {hold}]", run(dte, mny, hold, None, None, "calls_with", uni))
