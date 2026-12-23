#!/usr/bin/env python3
"""‏D1101 — هل يجوز تبديلُ حساب البوّابة الآن (‏live الأساسيّ · paper التجريبيّ)؟ قراءةٌ وحدها:

    docker exec sp_backend python /app/scripts/ops/ibkr_ready.py live

لا يُبدَّل ولصقر في الحساب الحاليّ سهمٌ أو أمر، ولا إلى الأساسيّ قبل عشر عمليّاتٍ متتاليةٍ بلا خطأ.
‏D1133 (المالك 2026-12-23: «نعم أقبل» — عقدٌ واحدٌ بعد العمليات العشر): والعشرُ عمليّاتُ العقد اليوميّ (‏D1130) لأنّه أوّلُ ما يشتريه الأساسيّ. وامتحانُ مزاد الأسهم
(‏D1100) شرطُ مسار الارتداد وحده (‏saqr_trader.main_dip)، وسهمُه في التجريبيّ لا يمنع الربط.
‏D1113 (المالك 2026-12-22: «لو أعجبتني نتيجةُ اليوم سندخل بالحساب الأساسيّ غداً بدلاً من التجريبيّ»): و‏word يكتب كلمتَه فتُغني عن عدد الصفقات أربعاً
وعشرين ساعة — ويقول ما بلغه الامتحانُ منها. ولا تُغني عن غيره: لا يُبدَّل حسابٌ ولصقر فيه سهمٌ أو أمر."""
import os
import sys
from datetime import datetime, timedelta, timezone

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _word_path() -> str:
    return os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr", "live_word.json")


def worded(now: datetime | None = None) -> bool:
    """كلمةُ المالك سارية؟ — ساعاتُها أربعٌ وعشرون، وما لا يُقرأ ليس كلمة."""
    from app.core.state_file import load_json
    try:
        age = (now or datetime.now(timezone.utc)) - datetime.fromisoformat((load_json(_word_path()) or {})["at"])
    except (KeyError, TypeError, ValueError):
        return False
    return timedelta(0) <= age < timedelta(hours=24)


def word(drill: dict) -> None:
    from app.core.state_file import save_json
    from app.services.broker_drill_idx import NEED
    os.makedirs(os.path.dirname(_word_path()), exist_ok=True)
    save_json(_word_path(), {"at": datetime.now(timezone.utc).isoformat(), "clean": drill.get("clean", 0)})
    n = sum(1 for r in drill.get("rows") or [] if r.get("state") == "done")
    print(f"✔ سُجّلت كلمةُ المالك ليومٍ واحد — وامتحانُ العقد اليوميّ {drill.get('clean', 0)} من {NEED} (حُسم منه {n})")
    if not n:
        print("• لم يُحسم في التجريبيّ عقدٌ يوميٌّ بعد — فالقراءةُ وحدها، ولا تُفتح الأوامرُ قبل أن يُعرف السبب")


def reasons(to: str, st: dict, drill: dict, said: bool = False) -> list[str]:
    from app.services.broker_drill_idx import NEED
    from app.services.broker_mirror import TERMINAL
    # ‏D1113: والنطاقُ اليوميُّ (‏D1105) لا أمرَ خروجٍ له — يحسمه إغلاقُ المؤشّر الرسميّ أيّاً كان الحسابُ المربوط، وإلا مُنع الربطُ كلَّ يومٍ اشترى ليلتَه
    rows = [p for p in (st.get("positions") or []) + (st.get("closed") or [])[:60] + (st.get("bk_left") or [])
            if p.get("bk") and p["bk"].get("state") not in TERMINAL and not (p.get("rng") and p["bk"].get("state") == "held")]
    out = [f"لصقر في الحساب الحاليّ {len(rows)} مركزاً لم يُغلق عند IBKR"] if rows else []
    if st.get("dip_q") or st.get("rng_q"):                        # ‏D1113: وأمرُ النطاق اليوميّ (‏D1105) كأمر الارتداد
        out.append("أمرٌ عند IBKR لم يُسجَّل بعد")
    if to == "live" and not said and not drill.get("done"):
        out.append(f"امتحانُ العقد اليوميّ {drill.get('clean', 0)} من {NEED}")
    return out


def main(to: str) -> int:
    from app.services import broker_drill as BS
    from app.services import broker_drill_idx as BD
    from app.services import saqr_trader as T
    if to == "word":                                              # تُسجَّل، ثمّ يُقال ما بقي مانعاً — قبل أن يُطلب من المالك شيء
        word(BD.load())
        to = "live"
    said = to == "live" and worded()
    why = reasons(to, T.load("us"), BD.load(), said)
    print("✘ " + " · ".join(why) if why else "✔ يجوز التبديل" + (" بكلمة المالك" if said else ""))
    if to == "live" and not (sh := BS.load()).get("done"):        # البوّابةُ لحسابٍ واحد: ما لم يكتمل قبل الربط يقف عند ما بلغه
        print(f"• امتحانُ مزاد الأسهم {sh.get('clean', 0)} من {BS.NEED} — ومسارُ الارتداد في الأساسيّ لا يعمل قبل اكتماله")
    return 1 if why else 0


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
    if arg not in ("live", "paper", "word"):
        print("الوضع: live أو paper أو word")
        sys.exit(2)
    sys.exit(main(arg))
