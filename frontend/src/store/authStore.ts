import { create } from "zustand";
import { switchIdentity } from "../lib/identity";

const TOKEN_KEY = "sp_token";

interface AuthState {
  isOwner: boolean;
  login: (token: string) => void;
  logout: () => void;
}

/** Reactive owner-session state — the site is public read-only, this is
 * the single source of truth the whole UI uses to decide whether to show
 * write controls (add/edit/delete buttons, forms) at all, not just rely
 * on the backend silently rejecting them. */
export const useAuthStore = create<AuthState>((set) => ({
  isOwner: !!localStorage.getItem(TOKEN_KEY),
  /* ‏D883: الداخلُ لا يرث ذاكرةَ من سبقه ولا ما حفظه الجهازُ له (‏lib/identity) — قبل أن تُرسم شاشتُه */
  login: (token: string) => {
    localStorage.setItem(TOKEN_KEY, token);
    switchIdentity(token);
    set({ isOwner: true });
  },
  logout: () => {
    localStorage.removeItem(TOKEN_KEY);
    set({ isOwner: false });
    switchIdentity(null);
  },
}));

/* ‏D879 عرضُ المالك لحسابٍ آخر: توكنُ قراءةٍ قصيرُ العمر في هذه النافذة وحدها (‏sessionStorage) — يغلب توكنَ المالك ما دام
   قائماً، ولا يمسّه: إنهاءُ العرض (أو انتهاءُ أجله) يعيد المالكَ إلى حسابه كما كان. */
const VIEW_KEY = "sp_view_token";
const VIEW_USER = "sp_view_user";
export const getViewToken = (): string | null => { try { return sessionStorage.getItem(VIEW_KEY); } catch { return null; } };
export const getViewUser = (): string | null => { try { return sessionStorage.getItem(VIEW_USER); } catch { return null; } };
export function startView(token: string, username: string) {
  try { sessionStorage.setItem(VIEW_KEY, token); sessionStorage.setItem(VIEW_USER, username); } catch { /* */ }
}
export function endView() {
  try { sessionStorage.removeItem(VIEW_KEY); sessionStorage.removeItem(VIEW_USER); } catch { /* */ }
}

export const getToken = () => getViewToken() || localStorage.getItem(TOKEN_KEY);
