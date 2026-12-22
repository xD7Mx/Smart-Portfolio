#!/usr/bin/env python3
"""‏D1101 — هل يجوز تبديلُ حساب البوّابة الآن (‏live الأساسيّ · paper التجريبيّ)؟ قراءةٌ وحدها:

    docker exec sp_backend python /app/scripts/ops/ibkr_ready.py live

لا يُبدَّل ولصقر في الحساب الحاليّ سهمٌ أو أمر، ولا إلى الأساسيّ قبل عشر صفقاتٍ متتاليةٍ بلا خطأ (‏D1100)."""
import sys

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def reasons(to: str, st: dict, drill: dict) -> list[str]:
    from app.services.broker_drill import NEED
    from app.services.broker_mirror import TERMINAL
    rows = [p for p in (st.get("positions") or []) + (st.get("closed") or [])[:60] + (st.get("bk_left") or []) if p.get("bk") and p["bk"].get("state") not in TERMINAL]
    out = [f"لصقر في الحساب الحاليّ {len(rows)} مركزاً لم يُغلق عند IBKR"] if rows else []
    if st.get("dip_q"):
        out.append("أمرٌ في مزاد الإغلاق لم يُسجَّل بعد")
    if drill.get("hold") and to == "live":
        out.append("سهمُ امتحان التنفيذ لم يُبع بعد")
    if to == "live" and not drill.get("done"):
        out.append(f"امتحانُ التنفيذ {drill.get('clean', 0)} من {NEED}")
    return out


def main(to: str) -> int:
    from app.services import broker_drill as BD
    from app.services import saqr_trader as T
    why = reasons(to, T.load("us"), BD.load())
    print("✘ " + " · ".join(why) if why else "✔ يجوز التبديل")
    return 1 if why else 0


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
    if arg not in ("live", "paper"):
        print("الوضع: live أو paper")
        sys.exit(2)
    sys.exit(main(arg))
