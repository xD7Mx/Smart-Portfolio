"""حساباتُ الدخول (D878) — بدل كلمة المرور الواحدة.

المالك 2026-12-02: «المشروعُ خاصّ: لا تسجيلَ جديد، ومتعدّدُ الحسابات — البدايةُ اثنان، وأنا الرئيسيّ».
  · المالكُ (owner) يُنشأ تلقائياً عند أوّل إقلاعٍ بكلمة مروره القائمة نفسِها — فلا يتغيّر عليه شيء.
  · ولا حسابَ يُنشأ من الخارج: لا نقطةَ تسجيل؛ المالكُ وحده يُنشئ الحسابات (المرحلة الثانية).
  · وكلمةُ المرور لا تُخزَّن: ملحٌ وبصمةُ PBKDF2 بالمعاملات نفسِها التي في app/core/auth.py.
"""
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.sql import func

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(40), unique=True, nullable=False, index=True)    # بحروفٍ صغيرة — الدخولُ لا يفرّق بين الحالتين
    display_name = Column(String(80))
    role = Column(String(16), nullable=False, default="member")              # owner | member
    pw_salt = Column(String(64), nullable=False)
    pw_hash = Column(String(128), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    # ‏D879: يرتفع عند تغيير كلمة المرور أو الإيقاف — فتسقط جلساتُ ذلك الحساب وحده فوراً
    token_ver = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login_at = Column(DateTime(timezone=True))
    # ‏D892: البريدُ للدخول والاستعادة — فريدٌ بلا اعتبار الحالة (فهرسٌ على lower(email))، ومؤكَّدٌ متى فُتح رابطُ التأكيد
    email = Column(String(254))
    email_verified_at = Column(DateTime(timezone=True))
