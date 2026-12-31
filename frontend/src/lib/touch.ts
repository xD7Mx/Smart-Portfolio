/* ‏D1263: الصفُّ المرفوعُ يمنع تمريرَ الصفحة ما دام مرفوعاً، ونهايتُه كانت تصل العنصرَ وحدَه — فإن أُعيد رسمُه أو ضاع حدثُه
   بقي المنعُ وتجمّدت الشاشة. فرفعُ آخر إصبعٍ عن الشاشة يُنهي الرفعَ أيّاً كان مصيرُ العنصر، بعد مهلةٍ يسبقها الإفلاتُ المعتاد. */
export function onLastFingerUp(end: () => void): () => void {
  let t: ReturnType<typeof setTimeout> | undefined;
  const up = (e: TouchEvent) => { if (!e.touches.length) { clearTimeout(t); t = setTimeout(end, 120); } };
  window.addEventListener("touchend", up, true);
  window.addEventListener("touchcancel", up, true);
  return () => { clearTimeout(t); window.removeEventListener("touchend", up, true); window.removeEventListener("touchcancel", up, true); };
}
