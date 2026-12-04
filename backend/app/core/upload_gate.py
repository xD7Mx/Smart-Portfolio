"""‏D916 (التدقيق F-46) — بوّابةُ الهويّة قبل جسم الرفع.

FastAPI يقرأ جسمَ الطلب متعدّدَ الأجزاء (‏multipart) إلى قرص الحاوية **قبل** حلّ التبعيّات — فتوكنُ ‏require_auth يُفحص بعد أن
يُكتب الرفعُ كلُّه: قِيس في ‏D912 أنّ 64 م.ب بلا توكن تُقرأ كاملةً ثمّ يُردّ 401. وكذلك نقاطُ الرفع الأخرى (الصورةُ الشخصيّة ·
كتبُ المكتبة · غلافُها)، و‏nginx يقبل 80M للطلب — فأيُّ زائرٍ بلا حسابٍ يكتب على قرص الخادم ما شاء بطلباتٍ متتالية.

البوّابةُ تفحص التوكن — توقيعَه وأجلَه وإبطالَه وحقبتَه، بلا قاعدة — قبل البايت الأوّل لكلّ رفعٍ متعدّد الأجزاء تحت ‎/api/v1/‎،
وتردّ 401 فوراً إن لم يصحّ. وما بعدها كما كان: تبعيّاتُ كلّ نقطةٍ تقرّر الصلاحية (المالك · العضو · العرض) — البوّابةُ لا تمنح
شيئاً، تمنع المجهولَ وحده. ولا رفعَ عامّاً في التطبيق (المساراتُ العامّة كلُّها ‏GET) فلا تمنع مشروعاً.
"""
from fastapi import HTTPException
from starlette.responses import JSONResponse

_METHODS = frozenset({"POST", "PUT", "PATCH"})


def _header(scope, name: bytes) -> bytes:
    for k, v in scope.get("headers") or ():
        if k == name:
            return v
    return b""


class UploadAuthGate:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (scope.get("type") == "http" and scope.get("method") in _METHODS
                and str(scope.get("path") or "").startswith("/api/v1/")
                and _header(scope, b"content-type").lower().startswith(b"multipart/")):
            from app.core.auth import _decode_and_check_revocation
            auth = _header(scope, b"authorization").decode("latin-1").strip()
            detail = "Not authenticated"
            ok = False
            if auth[:7].lower() == "bearer " and auth[7:].strip():
                try:
                    _decode_and_check_revocation(auth[7:].strip())
                    ok = True
                except HTTPException as e:
                    detail = str(e.detail)
                except Exception:                                    # noqa: BLE001 — توكنٌ مشوّهٌ لا يُسقط الخادم
                    detail = "Invalid or expired session"
            if not ok:
                await JSONResponse({"detail": detail}, status_code=401, headers={"WWW-Authenticate": "Bearer"})(scope, receive, send)
                return
        await self.app(scope, receive, send)
