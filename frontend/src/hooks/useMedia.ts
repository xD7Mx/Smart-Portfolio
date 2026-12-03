import { useEffect, useState } from "react";

/** هل يطابق العرضُ استعلامَ الوسائط الآن — ويتبعه إن تغيّر (تدويرُ الجهاز، تغييرُ حجم النافذة) */
export function useMedia(query: string): boolean {
  const get = () => typeof window !== "undefined" && !!window.matchMedia?.(query).matches;
  const [on, setOn] = useState(get);
  useEffect(() => {
    const m = window.matchMedia?.(query);
    if (!m) return;
    const f = () => setOn(m.matches);
    f();
    m.addEventListener?.("change", f);
    return () => m.removeEventListener?.("change", f);
  }, [query]);
  return on;
}
