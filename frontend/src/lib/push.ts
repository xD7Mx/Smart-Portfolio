/* ‏D995: إشعارُ الجوال (‏Web Push) — الاشتراكُ بلمسةٍ من صاحب الجهاز داخل التطبيق المثبَّت.
   الآيفون لا يتيحه إلّا للتطبيق المضاف إلى الشاشة الرئيسية (iOS 16.4+)، فيُقال ذلك صراحةً بدل زرٍّ لا يعمل. */
import { marketApi } from "../services/api";

export type PushState = "on" | "off" | "denied" | "unsupported" | "needs-install";

const isIOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const standalone = () => window.matchMedia?.("(display-mode: standalone)").matches || (navigator as any).standalone === true;
export const pushSupported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

function keyBytes(b64: string): Uint8Array {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, c => c.charCodeAt(0));
}

export async function pushState(): Promise<PushState> {
  if (!pushSupported()) return isIOS() && !standalone() ? "needs-install" : "unsupported";
  if (Notification.permission === "denied") return "denied";
  try {
    const reg = await navigator.serviceWorker.getRegistration();
    const sub = reg ? await reg.pushManager.getSubscription() : null;
    return sub ? "on" : "off";
  } catch { return "off"; }
}

/** يُستدعى من لمسة المستخدم نفسِها (يطلبه iOS) — يسأل الإذن ثمّ يشترك ويُبلغ الخادم */
export async function enablePush(key: string): Promise<PushState> {
  if (!pushSupported()) return isIOS() && !standalone() ? "needs-install" : "unsupported";
  const perm = await Notification.requestPermission();
  if (perm !== "granted") return perm === "denied" ? "denied" : "off";
  const reg = await navigator.serviceWorker.ready;
  const sub = (await reg.pushManager.getSubscription())
    || await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) as unknown as BufferSource });
  await marketApi.pushSubscribe(sub.toJSON());
  return "on";
}

export const PUSH_TEXT: Record<PushState, string> = {
  on: "مفعَّلٌ على هذا الجهاز",
  off: "غيرُ مفعَّلٍ على هذا الجهاز",
  denied: "رفض الجهازُ الإشعارات — فعِّلها من إعداداته",
  unsupported: "هذا المتصفّح لا يدعم إشعاراتِ الجوال",
  "needs-install": "للآيفون: افتح التطبيقَ من الشاشة الرئيسية ثمّ فعِّلها منه",
};
