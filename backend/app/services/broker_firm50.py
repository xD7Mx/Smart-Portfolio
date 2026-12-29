"""‏D1220 — عقدُ الشركات بهدف ‎+50٪ على الحساب التجريبيّ وحدَه، بجانب خطّته بهدف ‎+10٪ (‏D1218).

المالك 2026-12-29: «الربح هو ما اقصده استهدف عقودا بهذا الشكل سعر مناسب وربح قوي»، ثمّ «شغّل هدف 50%» — وقد عُرض عليه أنّ نجاحَه نحو 6 من 10 دون معياره (85٪).

كما قيس (‏H291) بلا رقمٍ زائد: الليلةُ والشركاتُ والأجلُ والفارقُ كلُّها من ‏broker_firm، ويختلف اثنان:
- الدرجةُ عند السعر لا دونه بحركة يوم، وأمرُ جني الربح عند ‎+50٪. وإلا فبيعٌ قبل إغلاق الجلسة الثالثة بخمس دقائق أو في آخر جلسةٍ من عمره.
- قِيس فنجح 59 إلى 72٪ في أربعة عهودٍ وربح فيها كلِّها: رابحُه نحو ‎+90$ وخاسرُه نحو ‏−112$ من عقدٍ ثمنُه 158$، ونحو 15 صفقةً في السنة.
- ‏D1229: وبالفارق المسجَّل بين العرض والطلب 57 إلى 67٪ بلا ربحٍ يثبت ⇐ «أوقف خطة الشركة» (المالك 2026-12-29): موقوفةٌ في البوّابة قبل أن تشتري شيئاً.
- دفترُه وحدَه من 250$، ولا مكانَ له في محفظة صقر ولا في الحساب الأساسيّ. ومرورُه من البوّابة بكلمة المالك وحدَها (‏plan_gate.OWNER_OK).
- ولا يُزاحم خطّةَ ‎+10٪: تشتري قبله، ولا يختار أحدُهما عقداً للآخر عليه أمرٌ قائم.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime

from app.services import broker_firm as FM
from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK

KEY, START = "firm50", FM.START
KIND = FM.Shape(KEY, 0.0, 1.50)
_BUSY = asyncio.Lock()


def _path() -> str:
    return os.path.join(os.path.dirname(FM._path()), "broker_firm50.json")


def load() -> dict:
    return FM.load(_path())


def save(d: dict) -> None:
    FM.save(d, _path())


def halted() -> list[str]:
    return HU.halted(load)


def held() -> set[str]:
    return {r["contract"] for r in HU._live_rows(load())}


def view() -> dict | None:
    return FM.board(load()) if BK.configured() and not BK.live() else None


async def step(now: datetime | None = None) -> None:
    """بعد خطّة ‎+10٪ في كلّ دورة: يُتابَع ما اشتُري، وآخرَ الجلسة يُقرَّر لها مرّة — من القراءة نفسِها."""
    await FM.turn(KIND, load, save, _BUSY, FM.held, now)
