#!/usr/bin/env python3
"""حارسُ D857 — RSI السادة بمحرّك الترند ومكتشف التباعد (المالك 2026-12-01: «الـRSI السادة — ليس ستوك RSI — إعدادُه الافتراضيّ 20، وتضيف عليه
محرّكَ الترند حتى نكتشف الدايفرجنس من الرسم ومن الـRSI… حتى تخرج لنا فرصٌ أنضج من صقر»).
  ١ التباعدُ (خادماً): قاعُ RSI أعلى وقاعُ السعر أدنى ⇒ إيجابيّ؛ قمّةُ RSI أدنى وقمّةُ السعر أعلى ⇒ سلبيّ — على محاورَ مكتملة، و‏RSI بطول 20.
  ٢ صقر: التباعدُ شاهدٌ لا بوّابة — ومنذ ‏D908 شاهدٌ في صوت «RSI والتباعد» من الخوارزمية (يعدّل الاتّفاقُ الجودةَ مرّةً واحدة)، ويُحمل في بند الفرصة.
  ٣ الرسم: مؤشّرٌ مستقلٌّ «RSI» (غيرُ Stoch RSI) ظاهرٌ افتراضاً بطول 20 وحدود 70·50·30، وخطوطُ ترنده وتباعداتُه على لوحته وعلى السعر، وإعداداتُه كاملة.

    python3 scripts/audit/rsi_div_d857.py
"""
import os
import pathlib
import re
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d857_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


from app.services import chart_tech as T  # noqa: E402

closes = [100 - i * 0.5 for i in range(40)] + [80 + i * 0.8 for i in range(15)] + [92 - i * 1.0 for i in range(18)] + [74 + i * 0.3 for i in range(15)]
bars = [{"open": c, "high": c + 0.5, "low": c - 0.5, "close": c} for c in closes]
ds = T.rsi_divergences(bars)
up = [{"open": c, "high": c + 0.5, "low": c - 0.5, "close": c} for c in [200 - x for x in closes]]
dn = T.rsi_divergences(up)
check(T.RSI_LEN == 20 and ds and ds[-1]["kind"] == "bull" and ds[-1]["p2"] < ds[-1]["p1"] and ds[-1]["r2"] > ds[-1]["r1"]
      and dn and dn[-1]["kind"] == "bear" and T.recent_divergence(bars) is not None,
      "١ التباعدُ الإيجابيّ والسلبيّ على محاورَ مكتملة — و‏RSI بطول 20")
cs = (ROOT / "backend/app/services/chart_scan.py").read_text(encoding="utf-8")
# ‏D908 (المالك 2026-12-03: «دحم + ستوكاستيك RSI المدمج + RSI المدمج مع الدايفرجنس»): التباعدُ صار شاهداً في صوت «RSI والتباعد» من خوارزمية صقر
# (‏saqr_algo.rsi_vote) — والاتّفاقُ يعدّل الجودة مرّةً واحدة؛ ويبقى في بند الفرصة بجهته
algo = (ROOT / "backend/app/services/saqr_algo.py").read_text(encoding="utf-8")
from app.services import saqr_algo as AL  # noqa: E402
rv = AL.rsi_vote(bars, "long")
check('"rsi_div": r.get("rsi_div")' in cs and "T2.recent_divergence(bars)" in cs and "AL.evaluate(bars" in cs
      and cs.index("T2.recent_divergence(bars)") > cs.index("if not r or not r.get(\"setup\") or r[\"quality\"] < MIN_Q:")
      and "T.recent_divergence(bars)" in algo and rv["v"] == "agree" and "تباعدٌ إيجابيّ" in rv["say"],
      "٢ صقر: التباعدُ شاهدٌ في صوت «RSI والتباعد» من الخوارزمية (‏D908) لا تعديلٌ ثانٍ — ويُحمل في بند الفرصة")
lib = (ROOT / "frontend/src/lib/rsiTrend.ts").read_text(encoding="utf-8")
pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
st = (ROOT / "frontend/src/components/chart/IndSettings.tsx").read_text(encoding="utf-8")
check("len: 20, src: \"close\", upper: 70, middle: 50, lower: 30" in lib and "export function rsiDivergences(" in lib and "export function rsiTrend(" in lib
      and '["rsi", "RSI", "--brand-ink"]' in pc and re.search(r"rsi: true, cvd: (true|false)", pc) is not None and 'const OSC: IndKey[] = ["stochrsi", "rsi", "cvd", "macd"];' in pc
      and "rsiOverlay.current?.set({ segments: segs" in pc and "st.rsiCfg.div && st.rsiCfg.divOnPrice" in pc and "out.RSI = {" in pc
      and 'kind === "rsi" ? (' in st and 'data-role="rsi-trend"' in st and 'data-role="rsi-div"' in st,
      "٣ الرسم: RSI مستقلٌّ ظاهرٌ بطول 20 — ترندُه وتباعداتُه على لوحته وعلى السعر، وإعداداتُه كاملة، ويقرؤه «تحليلُ الرسم»")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
