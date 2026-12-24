/* ══ ‏D1168: شعارُ الوسيط Interactive Brokers ══ (المالك 2026-12-24: «ضع أيقونة الوسيط IBKR الأصلية الأحمر والأسود»)
   الشراعُ والدائرةُ بأحمره، وثنيتُه بالأسود، مرسومٌ على قياس الشعار الأصليّ (فرقُ المساحة 1.7٪ كلُّه في تنعيم الحوافّ). وحولَه حدٌّ أبيضُ
   رفيع: فأرضيّتُه زجاجُ البطاقة البنفسجية كزرّ «تحديث» (المالك في اليوم نفسه)، ولولاه لضاع الأحمرُ والأسودُ فوقها.
   مرسومٌ في التطبيق نفسِه: لا يُطلب من موقعٍ خارجيّ ولا يغيب بانقطاع. وألوانُه رموزُه في ‏globals.css. */
import { useId } from "react";

const SAIL = "M88 0 31 65.5V122L49 86Z", FOLD = "M49 86 31 122V128H88Z";
export default function IbkrMark({ size = 42 }: { size?: number }) {
  const id = useId();
  return (
    <svg className="ibk" viewBox="23 -10 81 146" height={size} width={(size * 81) / 146} role="img" aria-label="Interactive Brokers" data-role="ibkr-mark">
      <defs><linearGradient id={id} gradientUnits="userSpaceOnUse" x1="31" y1="0" x2="88" y2="0"><stop offset="0" className="ibk-a" /><stop offset="1" className="ibk-b" /></linearGradient></defs>
      <g className="ibk-line"><path d={SAIL} /><path d={FOLD} /><circle cx="79.9" cy="80.8" r="17" /></g>
      <path d={SAIL} className="ibk-r" />
      <path d={FOLD} fill={`url(#${id})`} />
      <circle cx="79.9" cy="80.8" r="17" className="ibk-r" />
    </svg>
  );
}
