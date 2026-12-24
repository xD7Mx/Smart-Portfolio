#!/usr/bin/env python3
"""‏D1101 — هل يجوز تبديلُ حساب البوّابة الآن (‏live الأساسيّ · paper التجريبيّ)؟ قراءةٌ وحدها:

    docker exec sp_backend python /app/scripts/ops/ibkr_ready.py live

لا يُبدَّل ولصقر في الحساب الحاليّ سهمٌ أو أمر. ‏D1158 (المالك 2026-12-24: «لا تنتقل إلى الحساب الحقيقي تلقائياً بعد نجاح الاختبار. نريد مراجعة مستقلة لمخاطر التراجع وحجم العقد
بالنسبة إلى رأس المال»): ولا إلى الأساسيّ (‏live) ولا إلى أوامره (‏orders) إلا بثلاثةٍ معاً — امتحانُ العقد اليوميّ مكتملاً (‏D1130: ثلاثون عمليةً في خمس ليالٍ)، ومراجعةٌ مستقلّةٌ مسجَّلةٌ بعد
اكتماله (‏review)، وكلمةُ المالك في يومها (‏word). ولا يُغني أحدُها عن الآخر، ومراجعةُ امتحانٍ لا تصلح لغيره.
وكانت الكلمةُ وحدها تُغني عن العدد (‏D1113) — وبقي ذلك لسؤال الأساسيّ بلا أمرٍ (‏ask · ‏D1151) وحده، فهو يعود إلى التجريبيّ من نفسه.
وامتحانُ مزاد الأسهم (‏D1100) شرطُ مسار الارتداد وحده (‏saqr_trader.main_dip)، وسهمُه في التجريبيّ لا يمنع الربط."""
import os
import sys
from datetime import datetime, timedelta, timezone

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _word_path(name: str = "live_word") -> str:
    return os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr", f"{name}.json")


def worded(now: datetime | None = None) -> bool:
    """كلمةُ المالك سارية؟ — ساعاتُها أربعٌ وعشرون، وما لا يُقرأ ليس كلمة."""
    from app.core.state_file import load_json
    try:
        age = (now or datetime.now(timezone.utc)) - datetime.fromisoformat((load_json(_word_path()) or {})["at"])
    except (KeyError, TypeError, ValueError):
        return False
    return timedelta(0) <= age < timedelta(hours=24)


def reviewed(drill: dict) -> bool:
    """أُسجّلت مراجعةٌ لهذا الامتحان نفسِه بعد اكتماله؟"""
    from app.core.state_file import load_json
    return bool(drill.get("done")) and (load_json(_word_path("live_review")) or {}).get("done") == drill["done"]


def _write(name: str, d: dict) -> None:
    from app.core.state_file import save_json
    os.makedirs(os.path.dirname(_word_path()), exist_ok=True)
    save_json(_word_path(name), {"at": datetime.now(timezone.utc).isoformat(), **d})


def exam(drill: dict) -> str:
    from app.services.broker_drill_idx import NEED, NIGHTS
    return f"امتحانُ العقد اليوميّ {drill.get('clean', 0)} من {NEED} في {len(drill.get('nights') or [])} من {NIGHTS} ليالٍ"


def word(drill: dict) -> None:
    _write("live_word", {"clean": drill.get("clean", 0)})
    n = sum(1 for r in drill.get("rows") or [] if r.get("state") == "done")
    print(f"✔ سُجّلت كلمةُ المالك ليومٍ واحد — و{exam(drill)} (حُسم منه {n})")
    if not n:
        print("• لم يُحسم في التجريبيّ عقدٌ يوميٌّ بعد — فالقراءةُ وحدها، ولا تُفتح الأوامرُ قبل أن يُعرف السبب")


def review(drill: dict) -> int:
    """تُسجَّل بعد أن يقرأ المالكُ المراجعةَ ويقبلها — ولا تُسجَّل لامتحانٍ لم يكتمل."""
    if not drill.get("done"):
        print(f"✘ لا مراجعةَ قبل اكتمال الامتحان — {exam(drill)}")
        return 1
    _write("live_review", {"done": drill["done"]})
    print("✔ سُجّلت المراجعةُ المستقلّة لهذا الامتحان — ولا يُفتح الحسابُ الأساسيُّ إلا بكلمة المالك في يومها")
    return 0


def reasons(to: str, st: dict, drill: dict, said: bool = False, seen: bool = False) -> list[str]:
    from app.services.broker_mirror import TERMINAL
    out = []
    if to != "orders":                                            # والأوامرُ تُفتح في الحساب المربوط نفسِه — لا تبديلَ فيها
        # ‏D1113: والنطاقُ اليوميُّ (‏D1105) لا أمرَ خروجٍ له — يحسمه إغلاقُ المؤشّر الرسميّ أيّاً كان الحسابُ المربوط، وإلا مُنع الربطُ كلَّ يومٍ اشترى فيه
        rows = [p for p in (st.get("positions") or []) + (st.get("closed") or [])[:60] + (st.get("bk_left") or [])
                if p.get("bk") and p["bk"].get("state") not in TERMINAL and not (p.get("rng") and p["bk"].get("state") == "held")]
        out = [f"لصقر في الحساب الحاليّ {len(rows)} مركزاً لم يُغلق عند IBKR"] if rows else []
        if st.get("dip_q") or st.get("rng_q"):                    # ‏D1113: وأمرُ النطاق اليوميّ (‏D1105) كأمر الارتداد
            out.append("أمرٌ عند IBKR لم يُسجَّل بعد")
    if to == "ask" and not said and not drill.get("done"):
        out.append(exam(drill))
    if to in ("live", "orders"):                                  # ‏D1158: الثلاثةُ معاً
        if not drill.get("done"):
            out.append(exam(drill))
        if not seen:
            out.append("المراجعةُ المستقلّةُ لمخاطر التراجع وحجم العقد لم تُسجَّل")
        if not said:
            out.append("كلمةُ المالك لم تُسجَّل اليوم")
    return out


def main(to: str) -> int:
    from app.services import broker_drill as BS
    from app.services import broker_drill_idx as BD
    from app.services import saqr_trader as T
    drill = BD.load()
    if to == "review":
        return review(drill)
    if to == "word":                                              # تُسجَّل، ثمّ يُقال ما بقي مانعاً — قبل أن يُطلب من المالك شيء
        word(drill)
        to = "live"
    said = to in ("live", "ask", "orders") and worded()
    why = reasons(to, T.load("us"), drill, said, reviewed(drill))
    print("✘ " + " · ".join(why) if why else "✔ " + ("تُفتح الأوامر" if to == "orders" else "يجوز التبديل") + (" بكلمة المالك" if said else ""))
    if to == "live" and not (sh := BS.load()).get("done"):        # البوّابةُ لحسابٍ واحد: ما لم يكتمل قبل الربط يقف عند ما بلغه
        print(f"• امتحانُ مزاد الأسهم {sh.get('clean', 0)} من {BS.NEED} — ومسارُ الارتداد في الأساسيّ لا يعمل قبل اكتماله")
    return 1 if why else 0


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
    if arg not in ("live", "paper", "word", "review", "ask", "orders"):
        print("الوضع: live أو paper أو word أو review أو ask أو orders")
        sys.exit(2)
    sys.exit(main(arg))
