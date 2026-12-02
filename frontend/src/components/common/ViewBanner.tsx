import { Eye, LogOut } from "lucide-react";
import { endView, getViewToken, getViewUser } from "../../store/authStore";

/* ‏D879 (المالك 2026-12-02: «أرى حسابَهم») — شريطٌ ثابتٌ أعلى المحتوى ما دام المالكُ يعرض حساباً آخر: اسمُه، وأنّ العرضَ
   قراءةٌ فقط، وزرُّ العودة. لا يظهر لصاحب الحساب أبداً — فهو في نافذة المالك وحدها. */
export default function ViewBanner() {
  const tok = getViewToken();
  if (!tok) return null;
  const user = getViewUser() || "";
  return (
    <div className="view-banner" role="status" data-role="view-banner">
      <span className="view-banner-txt"><Eye size={16} aria-hidden /> تعرض حساب <b dir="ltr">{user}</b> — قراءةٌ فقط</span>
      <button type="button" className="view-banner-exit"
              onClick={() => { endView(); window.location.assign("/settings?section=accounts"); }}>
        <LogOut size={15} aria-hidden /> إنهاء العرض
      </button>
    </div>
  );
}
