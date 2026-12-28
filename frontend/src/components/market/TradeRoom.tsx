/* ══ غرفة التداول — رسمٌ وقوائمُ مراقبة في شاشةٍ واحدة ══ (بأمر المالك 2026-11-14 · D732)
   «أضيف شركات في القائمة المفضّلة، وأضع قوائم — للسوق الأمريكي وللسوق السعودي… وإذا ضغطتُ على الشركة يظهر الشارت
   بخصائصه: ستوكاستيك، RSI، الماكد، CVD… والمؤشّر حقّي». فالرسمُ في الصدر والقوائمُ بجانبه (تحته على الجوال):
   «محفظتي» و«المؤشرات» قائمتان ثابتتان، وقوائمُ المالك تُنشأ وتُحذف ويُضاف إليها من السوقين بحقل بحثٍ واحد،
   والضغطُ على سطرٍ يفتح رسمَه. والقوائمُ من خادم «المراقبة» نفسِه.
   ‏D736 (المالك 2026-11-15): «المستخدم عربيّ — الشركاتُ في اليمين والرسمُ البيانيُّ على اليسار»، والرسمُ هو الاحترافيُّ الجديد
   (‏chart/ProChart) يبقى قائماً حين يتبدّل الرمز — لا يُهدم ويُبنى.
   ‏D782 (المالك 2026-11-21): «المؤشّراتُ لا يظهر أمامها آخرُ سعر مثل قائمتي والسوق الأمريكي… وخلّها قابلةً للتعديل — كلُّ شيءٍ لازم يكون قابلاً
   للتعديل»: فصارت «المؤشرات» قائمةَ مراقبةٍ على الخادم تُزرع مرّةً بالسبعة وتُعرض بأسعارها، يُضاف إليها ويُحذف منها. و«إخفاءُ القوائم كتريدنق
   فيو — جرسُ إعداداتٍ في القائمة نفسِها: أخلّي قائمتين، وأقسمها قسمين»: فترسٌ في صفّ القوائم يُظهر كلَّ قائمةٍ ويُخفيها، ويقسم اللوحةَ قسمين لكلٍّ
   قائمتُه. و«ملتي سكرين كتريدنق فيو — أربعُ شاشات: ربعُ ساعة، ساعة، أربعُ ساعات… بكيفنا»: فشاشةٌ أو اثنتان أو أربع، لكلٍّ إطارُها، والرمزُ
   واحد، و«تحليلُ الرسم» فوقها يقرأ الأطرَ كلَّها معاً.
   ‏D787 (المالك 2026-11-23): «خلِّ فيه خيار ثلاث شاشات… وخيارُ تكبير الأربع مع بعض بجانب تحليل الرسم… واجعل كلَّ شاشةٍ منفصلة — مو شرط نفس
   الشركة: أختار الشركةَ الكبيرة وأختار العقدَ الصغير… في كلّ شاشةٍ بحث: تاسي أو رمزُ شركةٍ أو رمزُ العقد نفسِه». فلكلّ شاشةٍ رمزُها وبحثُها
   (والأولى هي رمزُ الغرفة)، والقائمةُ تفتح في الشاشة المختارة، و«تحليلُ الرسم» يقرأ شاشاتِ الرمز الرئيسيّ وحدها؛ وثلاثُ شاشات: كبيرةٌ
   واثنتان بجانبها؛ و«تكبيرُ الشاشات» يملأ النافذةَ بها ويعود بـEsc. */
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, X, Pencil, Check, Trash2, Layers, Settings2, ChevronUp, ChevronDown, ArrowUpDown, Maximize2, Minimize2, Link2, Circle, CircleDot, Eye, EyeOff } from "lucide-react";
import ProChart from "../chart/ProChart";
import { barsQuery, mainTf } from "../chart/ProChart";   // ‏D859: جلبُ الشموع مسبقاً بمفتاح الرسم نفسِه
import ChartRead, { type ReadFrame } from "../chart/ChartRead";
import { useIsMember } from "../../hooks/useMe";
import CompanyLogo from "../common/CompanyLogo";
import CheckBox from "../common/CheckBox";
import InlineStockSearch from "./InlineStockSearch";
import StockSheet from "./StockSheet";
import LayoutMenu, { type Preset } from "./LayoutMenu";
import { MARKET_NAME } from "../../data/marketCatalog";
import PaneSplitters from "./PaneSplitters";
import SymbolWheel, { type WheelItem } from "./SymbolWheel";
import OptionChain from "./OptionChain";
import EconEvents from "./EconEvents";
import { useLiveQuote } from "../../hooks/useLivePrices";
import LiveQuote, { SessionDot, useLive, useSessions } from "../chart/LiveQuote";
import { isOption, optionSub, optionTitle, parseOption } from "../../lib/options";
import { normalizeSymbol } from "../../lib/symbols";
import { lookupCompany } from "../../data/saudiCompanies";
import { holdingsApi, marketApi, settingsApi } from "../../services/api";
import { invalidateWatchlist } from "../../services/watchlistCache";
import { useAppStore } from "../../store/appStore";
import { useAuthStore } from "../../store/authStore";

/* ‏D782: أسماءُ المؤشّرات للعنوان وحده — والقائمةُ نفسُها على الخادم («المؤشرات») بأسعارها وقابلةٌ للتعديل */
const INDEX_NAMES: Record<string, string> = { ...MARKET_NAME, "^TASI.SR": "تاسي", "^GSPC": "S&P 500", "^IXIC": "ناسداك", "^DJI": "داو جونز", "BZ=F": "برنت", "GC=F": "الذهب",
  "BTC-USD": "بتكوين" };
const PRESETS = ["السوق السعودي", "السوق الأمريكي"];
type Row = { symbol: string; name: string; price?: number | null; change_pct?: number | null };
const isSaudi = (s: string) => /^\d{4}(\.SR)?$/.test(s);
/** مؤشّرٌ أو عقدٌ آجلٌ أو عملةٌ مشفّرة — يُعرض باسمه أوّلاً ورمزُه تحته */
const isIdx = (s: string) => /^\^|=F$|-USD$/.test(s);
/* ‏D1197 (المالك 2026-12-27: «أسعارُ القائمة الجانبية متأخّرةٌ عن الشارت… ليست موحّدةً»): سعرُ كلّ صفٍّ من المخزن الذي يقرؤه الرسمُ والمحفظة —
   السعوديُّ والأمريكيُّ والعقود؛ وما لم يصل بعدُ فمن القائمة نفسِها */
function RowPx({ symbol, price, ch }: { symbol: string; price: any; ch: number | null }) {
  const q = useLiveQuote(symbol, { now: true });
  const p = q?.p ?? price, c = q ? q.c : ch, was = useRef<number | null>(null), [mv, setMv] = useState("");
  useEffect(() => {
    if (p == null) return;
    const a = was.current, n = Number(p);
    was.current = n;
    if (a == null || a === n) return;
    setMv(n > a ? " lq-flash-up" : " lq-flash-dn");
    const t = window.setTimeout(() => setMv(""), 700);
    return () => window.clearTimeout(t);
  }, [p]);
  if (p == null) return null;
  return (
    <span className="text-end shrink-0" data-role="troom-price">
      <span className={"block text-[12.5px] font-bold tabular-nums text-[var(--ink)] troom-px" + mv} dir="ltr">{Number(p).toFixed(2)}</span>
      {c != null && <span className={"block text-[10.5px] font-bold tabular-nums " + (c >= 0 ? "text-[var(--pos-ink)]" : "text-[var(--neg-ink)]")} dir="ltr">
        {(c >= 0 ? "+" : "") + c.toFixed(2)}%</span>}
    </span>
  );
}
const lsGet = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* وضعُ التصفّح الخاصّ */ } };
/* ‏D1208 (المالك 2026-12-28: «عند اختيار العقد زرُّ التكبير يخرج خارج الصفّ فتتوسّع الصفحة يميناً ويساراً»): اسمُ العقد وسعرُه أعرضُ من رمز الشركة وسعرها —
   فالصفُّ يُقاس: إن لم يتّسع سطراً واحداً وُسم ‎data-tight‎، فيصير في الجوال سطرين مرتّبين وفي الحاسوب أيقوناتٍ بلا أسماء — لا زرَّ وحيداً نازلاً ولا خارجاً */
function useTightRow(key: string) {
  const [box, setBox] = useState<HTMLDivElement | null>(null);
  useLayoutEffect(() => {
    if (!box) return;
    const fit = () => {
      box.removeAttribute("data-tight");
      const at = [...box.querySelectorAll<HTMLElement>("button, .lq")].filter(e => e.offsetWidth > 0 && !e.closest(".troom-addmenu, .troom-laymenu, .ee-panel")).map(e => e.getBoundingClientRect());
      const mid = at.map(b => b.top + b.height / 2), o = box.getBoundingClientRect();
      if (at.some(b => b.left < o.left - 1 || b.right > o.right + 1) || (mid.length && Math.max(...mid) - Math.min(...mid) > 22)) box.setAttribute("data-tight", "1");
    };
    fit();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(fit) : null;
    ro?.observe(box);
    const mo = new MutationObserver(fit);                       // وصولُ السعر يزيد عرضَ ما في الصفّ لا الصفَّ نفسَه
    mo.observe(box, { childList: true, subtree: true, characterData: true });
    return () => { ro?.disconnect(); mo.disconnect(); };
  }, [box, key]);
  return setBox;
}
/* ‏D783: رفعُ العنصر وإنزالُه ينزلق إلى مكانه (‏FLIP) لا يقفز — والحركةُ المخفّضةُ تُحترم */
function useFlip(ref: React.RefObject<HTMLDivElement>) {
  const last = useRef(new Map<string, number>());
  useLayoutEffect(() => {
    const box = ref.current;
    if (!box) return;
    const els = [...box.querySelectorAll<HTMLElement>("[data-sym]")];
    const now = new Map(els.map(el => [el.dataset.sym as string, el.offsetTop]));
    const calm = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!calm) for (const el of els) {
      const was = last.current.get(el.dataset.sym as string), is = now.get(el.dataset.sym as string);
      if (was != null && is != null && Math.abs(was - is) > 1 && typeof el.animate === "function")
        el.animate([{ transform: `translateY(${was - is}px)` }, { transform: "none" }], { duration: 240, easing: "cubic-bezier(.2,.7,.2,1)" });
    }
    last.current = now;
  });
}
const lsList = (k: string): string[] => { try { const v = JSON.parse(lsGet(k) || "[]"); return Array.isArray(v) ? v.map(String) : []; } catch { return []; } };
const pct = (v?: number | null) => v == null || !isFinite(Number(v)) ? null : Number(v);
/* ‏D747: لأيّ سهمٍ أو صندوقٍ أمريكيّ سلسلةُ خيارات — والمؤشّرُ إلى مؤشّر خياراته (‏S&P 500 ⇐ SPX · ناسداك ⇐ NDX) */
const OPT_INDEX: Record<string, string> = { "^GSPC": "^SPX", "^SPX": "^SPX", "^IXIC": "^NDX", "^NDX": "^NDX", "^RUT": "^RUT", "^VIX": "^VIX" };
/* ‏D803: النصيبُ الأصليّ لكلّ ترتيب — ‏a للعمود الأوّل (يميناً) و‏b للصفّ الأوّل (أو للعليا من الاثنتين في «كبيرةٍ وبجانبها اثنتان») */
const SIZE0: Record<string, { a: number; b: number }> = { "2": { a: 0.5, b: 0.5 }, "3t": { a: 0.5, b: 0.58 }, "4": { a: 0.5, b: 0.5 } };
const chainOf = (s: string): string | null => {
  const o = parseOption(s);
  if (o) return o.root;
  if (OPT_INDEX[s]) return OPT_INDEX[s];
  return /^[A-Z][A-Z.\-]{0,6}$/.test(s) && !isSaudi(s) && !/-USD$/.test(s) ? s : null;
};

export default function TradeRoom() {
  const member = useIsMember();   // ‏D879: «تحليلُ الرسم» بالذكاء للمالك وحده
  const qc = useQueryClient();
  const { theme } = useAppStore();
  const owner = useAuthStore((s: any) => s.isOwner);
  const [list, setListState] = useState<string>(() => { try { return localStorage.getItem("sp_room_list") || "mine"; } catch { return "mine"; } });
  const setList = (v: string) => { setListState(v); try { localStorage.setItem("sp_room_list", v); } catch { /* خاصّ */ } };
  /* ‏D993: رابطُ الويدجت ‏/watchlist?s=2222&z=1 — يُقرأ مرّةً بلا أثرٍ جانبيّ (مهيِّئُ الحالة قد يُستدعى مرّتين)، ثمّ يُحفظ الرمزُ ويُزال
     من العنوان في أثرٍ بعد الرسم فلا يتكرّر عند التحديث؛ و‏z=1 يفتح الرسمَ مكبَّراً */
  const deep = useMemo(() => {
    try {
      const q = new URLSearchParams(window.location.search), s = (q.get("s") || "").trim().toUpperCase();
      if (!s || !/^[\^A-Z0-9.\-=]{1,24}$/.test(s)) return { s: null as string | null, z: false };
      return { s: /^\d{4}$/.test(s) ? `${s}.SR` : s, z: q.get("z") === "1" };
    } catch { return { s: null as string | null, z: false }; }
  }, []);
  useEffect(() => {
    if (!deep.s) return;
    try {
      localStorage.setItem("sp_room_symbol", deep.s);
      const q = new URLSearchParams(window.location.search); q.delete("s"); q.delete("z");
      window.history.replaceState(window.history.state, "", window.location.pathname + (q.toString() ? `?${q}` : "") + window.location.hash);
    } catch { /* خاصّ */ }
  }, [deep]);
  const [sym, setSymState] = useState<string | null>(() => { if (deep.s) return deep.s; try { return localStorage.getItem("sp_room_symbol"); } catch { return null; } });
  const chartRef = useRef<HTMLDivElement>(null);
  /* ‏D787: لكلّ شاشةٍ رمزُها — الأولى رمزُ الغرفة، وما بعدها يتبعها حتى يُختار لها رمز؛ والقائمةُ تفتح في الشاشة المختارة */
  const [panes, setPanesState] = useState<(string | null)[]>(() => {
    try { const v = JSON.parse(lsGet("sp_room_panes") || "[]"); return Array.from({ length: 4 }, (_, i) => (Array.isArray(v) && typeof v[i] === "string" ? v[i] : null)); }
    catch { return [null, null, null, null]; }
  });
  const setPane = (k: number, v: string | null) => setPanesState(p => { const n = p.map((x, i) => (i === k ? v : x)); lsSet("sp_room_panes", JSON.stringify(n)); return n; });
  const [active, setActive] = useState(0);
  const activeRef = useRef(0);
  activeRef.current = active;
  const multiRef = useRef(false);
  const setMain = (s: string) => {
    setSymState(s); try { localStorage.setItem("sp_room_symbol", s); } catch { /* خاصّ */ }
  };
  const pick = (s: string) => {
    if (multiRef.current && activeRef.current > 0) setPane(activeRef.current, s);
    else setMain(s);
    // على الجوال القائمةُ تحت الرسم — يُعاد إليه بانسياب
    if (window.innerWidth < 1024) chartRef.current?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  };
  const [editing, setEditing] = useState(false);
  const [chainFor, setChainFor] = useState<string | null>(null);
  /* ‏D1004 (المالك 2026-12-11: «اجعل الضغطَ على الشركة يفتح صفحتها»): نافذةُ الشركة نفسُها في السوق والمحفظة — تُفتح فوق الغرفة فلا يُغادرها */
  const [sheet, setSheet] = useState<string | null>(null);
  const [naming, setNaming] = useState<string | null>(null);
  /* ‏D782: القوائمُ المخفيّة، والقسمُ الثاني، وعددُ الشاشات — اختياراتُ عرضٍ تُحفظ في المتصفّح */
  const [hidden, setHiddenState] = useState<string[]>(() => lsList("sp_room_hidden"));
  const setHidden = (v: string[]) => { setHiddenState(v); lsSet("sp_room_hidden", JSON.stringify(v)); };
  const [list2, setList2State] = useState<string>(() => lsGet("sp_room_list2") || "");
  const setList2 = (v: string) => { setList2State(v); lsSet("sp_room_list2", v); };
  const [gear, setGear] = useState(false);
  const gearRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!gear) return;
    const away = (e: Event) => { if (gearRef.current && !gearRef.current.contains(e.target as Node)) setGear(false); };
    document.addEventListener("pointerdown", away);
    return () => document.removeEventListener("pointerdown", away);
  }, [gear]);
  const [layoutN, setLayoutState] = useState<number>(() => { const v = Number(lsGet("sp_room_layout")); return v === 2 || v === 3 || v === 4 ? v : 1; });
  const setLayout = (n: number) => { setLayoutState(n); lsSet("sp_room_layout", String(n)); if (active >= n) setActive(0); };
  multiRef.current = layoutN > 1;
  /* ‏D803 (المالك 2026-11-24): «الثلاثُ: واحدةٌ بالعرض فوق واثنتان تحت بجانب بعض» و«أمدّد واحدةً وأنقص — مرونة»: ترتيبُ الثلاث، ونصيبُ
     العمود الأوّل (‏a) والصفّ الأوّل (‏b) لكلّ ترتيبٍ على حدة — يُسحب الفاصلُ فيتغيّر، ويُحفظ */
  /* ‏D811 (المالك): «احذف الخيارَ الذي تكون الكبيرةُ فيه على اليمين — ثلاث شاشات: الكبيرةُ فوق والصغيرتان تحت بجانب بعض» — ترتيبٌ واحد */
  const [sizes, setSizesState] = useState<Record<string, { a: number; b: number }>>(() => {
    try { const v = JSON.parse(lsGet("sp_room_sizes") || "{}"); return v && typeof v === "object" ? v : {}; } catch { return {}; }
  });
  const lkey = layoutN === 3 ? "3t" : String(layoutN);
  const okR = (v: unknown, d: number) => (typeof v === "number" && v >= 0.25 && v <= 0.75 ? v : d);
  const sz = { a: okR(sizes[lkey]?.a, (SIZE0[lkey] || SIZE0["2"]).a), b: okR(sizes[lkey]?.b, (SIZE0[lkey] || SIZE0["2"]).b) };
  const sizesRef = useRef(sizes);
  sizesRef.current = sizes;
  const setSize = (part: { a?: number; b?: number }) => setSizesState(o => ({ ...o, [lkey]: { ...sz, ...(o[lkey] || {}), ...part } }));
  const saveSizes = () => lsSet("sp_room_sizes", JSON.stringify(sizesRef.current));
  const resetSize = () => setSizesState(o => { const n = { ...o }; delete n[lkey]; lsSet("sp_room_sizes", JSON.stringify(n)); return n; });
  const shareOf = (k: number) => layoutN === 2 ? 1 : layoutN === 4 ? (k < 2 ? sz.b : 1 - sz.b) : (k === 0 ? sz.b : 1 - sz.b);
  /* ‏D804 (المالك 2026-11-24): «أحفظ إعداداً مخصّصاً — ثلاثُ شاشاتٍ لشركاتٍ معيّنة — ثابتاً في المفضّلة، مع زرّ مسح»: عددُ الشاشات وترتيبُها
     ورمزُ كلٍّ وإطارُه ونصيبُه؛ والتطبيقُ يعيد بناءَ الشاشات (‏epoch) لتقرأ إطاراتِها */
  const [presets, setPresetsState] = useState<Preset[]>(() => {
    try { const v = JSON.parse(lsGet("sp_room_presets") || "[]"); return Array.isArray(v) ? v.filter((x: any) => x && x.id && x.n >= 1 && x.n <= 4) : []; } catch { return []; }
  });
  const setPresets = (v: Preset[]) => { setPresetsState(v); lsSet("sp_room_presets", JSON.stringify(v)); };
  /* ‏D849 (المالك 2026-11-30: «تقسيمُ الشاشات يُحفظ في الجوال، والكمبيوترُ لا يحفظ ما في الجوال — منفصلان»): كان كلُّه في ذاكرة المتصفّح وحدها.
     فالإعداداتُ المحفوظةُ والتقسيمُ الحاليُّ (العددُ ورموزُ الشاشات ونِسَبُها) تُحفظ في الخادم (مخزنُ التخطيط نفسُه، دمجاً) ويقرؤها كلُّ جهازٍ عند
     فتح الغرفة — والأحدثُ يغلب بختمه الزمنيّ */
  const screensReady = useRef(false);
  useEffect(() => {
    let off = false;
    settingsApi.getLayout().then(r => {
      const rs = r.data?.data?.roomScreens;
      const mine = Number(lsGet("sp_room_screens_ts") || 0);
      if (!off && rs && Number(rs.ts) > mine) {
        if (Array.isArray(rs.presets)) { setPresetsState(rs.presets.filter((x: any) => x && x.id && x.n >= 1 && x.n <= 4)); lsSet("sp_room_presets", JSON.stringify(rs.presets)); }
        if ([1, 2, 3, 4].includes(Number(rs.layout))) { setLayoutState(Number(rs.layout)); lsSet("sp_room_layout", String(rs.layout)); }
        if (Array.isArray(rs.panes)) { const n = [0, 1, 2, 3].map(k => (typeof rs.panes[k] === "string" ? rs.panes[k] : null)); setPanesState(n); lsSet("sp_room_panes", JSON.stringify(n)); }
        if (rs.sizes && typeof rs.sizes === "object") { setSizesState(rs.sizes); lsSet("sp_room_sizes", JSON.stringify(rs.sizes)); }
        lsSet("sp_room_screens_ts", String(rs.ts));
        setEpoch(e => e + 1);
      }
    }).catch(() => { /* بلا خادم: ذاكرةُ الجهاز كما كانت */ }).finally(() => { screensReady.current = true; });
    return () => { off = true; };
  }, []);
  const [epoch, setEpoch] = useState(0);
  /* ‏D849: كلُّ تغييرٍ في التقسيم يُحفظ في الخادم بعد لحظة (لا مع كلّ سحبةٍ للفاصل) — فيجده الجهازُ الآخر */
  useEffect(() => {
    if (!screensReady.current) return;
    const t = window.setTimeout(() => {
      const ts = Date.now();
      lsSet("sp_room_screens_ts", String(ts));
      settingsApi.saveLayout({ roomScreens: { ts, presets, layout: layoutN, panes, sizes } } as any).catch(() => { /* المالكُ وحده يحفظ */ });
    }, 1500);
    return () => window.clearTimeout(t);
  }, [presets, layoutN, panes, sizes]);
  /* ‏D787: «تكبيرُ الشاشات» — تملأ النافذةَ وتعود بـEsc */
  const [wide, setWide] = useState(false);
  useEffect(() => { if (deep.z) setWide(true); }, [deep]);   // ‏D993: رابطُ الويدجت بـ‏z=1 يفتح الرسمَ مكبَّراً
  /* ‏D981 (المالك 2026-12-08: «عند ضغط التكبير في الجوال يتّسع على كامل الشاشة، أو زرٌّ لإخفاء القائمة العليا التي لا علاقة لها بالرسم»):
     الشريطُ يُخفى بزرّه في التكبير فيبقى الرسمُ وحده — وزرّا «إظهار الشريط» و«تصغير» عائمان في زاويته؛ والاختيارُ يُحفظ. وعلى اللمس يُطلب
     ملءُ الشاشة من المتصفّح حيث يُتاح (أندرويد) — وسفاري الآيفون لا يتيحه لغير الفيديو، فيكفي فيه إخفاءُ الشريط (وتطبيقُ الشاشة الرئيسية بلا شريط متصفّح) */
  const [bare, setBare] = useState(() => lsGet("sp_room_bare") === "1");
  const setBareP = (v: boolean) => { setBare(v); lsSet("sp_room_bare", v ? "1" : "0"); };
  const toggleWide = () => setWide(w => {
    const nw = !w;
    const coarse = typeof matchMedia !== "undefined" && matchMedia("(pointer: coarse)").matches;
    try {
      if (nw && coarse && !document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => { /* غيرُ متاح: يكفي التكبير */ });
      if (!nw && document.fullscreenElement) document.exitFullscreen?.().catch(() => { /* */ });
    } catch { /* */ }
    return nw;
  });
  useEffect(() => {
    if (!wide) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape" && !document.querySelector(".d7m-modal")) setWide(false); };
    window.addEventListener("keydown", k);
    document.documentElement.classList.add("troom-wide-on");
    return () => {
      window.removeEventListener("keydown", k); document.documentElement.classList.remove("troom-wide-on");
      try { if (document.fullscreenElement) document.exitFullscreen?.().catch(() => { /* */ }); } catch { /* */ }
    };
  }, [wide]);
  /* ‏D986 (المالك 2026-12-09: «وضعُ التكبير لا يعطي مساحةً للجوال… ترتيبُ تريدنق فيو بالأسفل أجمل، ويكتفي بالرمز بجانب الشعار»):
     في التكبير على الجوال وشاشةٍ واحدة تصير الأدواتُ كبسولتين أسفلَ الشاشة — [الشعار والرمز] و[الإطارات · المؤشّرات · الرسم · ⋯] —
     ويُطوى الصفُّ العلويّ (يُستدعى من «⋯») وزرُّ التصغير مستديرٌ في الزاوية العليا؛ فيأخذ الرسمُ ما بينهما كاملاً */
  const [phone, setPhone] = useState(() => typeof matchMedia !== "undefined" && matchMedia("(max-width: 767px)").matches);
  useEffect(() => {
    if (typeof matchMedia === "undefined") return;
    const m = matchMedia("(max-width: 767px)");
    const f = () => setPhone(m.matches);
    m.addEventListener?.("change", f);
    return () => m.removeEventListener?.("change", f);
  }, []);
  /* ‏D996 (المالك 2026-12-09، يعكس ‏D991: «خلِّ تفاصيلَ الأيقونة والرمز والبقيّة بأعلى الشارت، والرسمُ بالأسفل في وضع التكبير؛ وفي الوضع العاديّ
     صفّان: صفُّ الشركة بالأعلى بنفس الترتيب ثمّ صفُّ الرسم — على الجوال والكمبيوتر»): الصفُّ الخارجيُّ (الشعارُ والرمزُ والسعرُ والأيقونات) سطرٌ
     واحدٌ أعلى الرسم دائماً؛ وفي التكبير يهبط شريطُ أدوات الرسم إلى أسفل الرسم (‏toolsBottom)، وفي الجوال المكبَّر صفُّ الشركة كبسولةُ
     الأسطوانة أعلى الشاشة */
  const dock = wide && phone && layoutN === 1;
  const dockRef = useRef<HTMLDivElement | null>(null);
  /* ‏D794 (المالك 2026-11-24): «زرُّ التكبير مو عاجبني — التجربةُ الأولى قبل تقسيم الشاشات كانت روعة: يملأ المتصفّحَ كاملاً على الكمبيوتر والجوال،
     وأصل إلى زرّ التصغير بلا صعوبة. والآن إذا كبّرتُها يختفي زرُّ التصغير وألفّ الماوس حتى أنزل الصفحةَ ثمّ أضغطه… وزرُّ تقسيم الشاشة لازم يكون
     خارج الشاشات — في صفٍّ خارجيٍّ أساسيّ مع الأحداث وتحليل الرسم والتكبير والتصغير». فالصفُّ الخارجيُّ واحدٌ في الشاشة الواحدة والمتعدّدة: الهويّةُ
     والأحداثُ وتحليلُ الرسم ومبدّلُ الشاشات والتكبيرُ والسعرُ الحيّ؛ والتكبيرُ للشاشة الواحدة أيضاً، والصفُّ ثابتٌ أعلى النافذة المكبَّرة لا يُمرَّر
     معها — فزرُّ التصغير في مكانه دائماً. والرسمُ الواحدُ المكبَّر يملأ ما تحت الصفّ (يُقاس ويُعايَر كالمتعدّد). */
  const oneRef = useRef<HTMLDivElement | null>(null);
  const [fillH, setFillH] = useState(() => Math.max(300, window.innerHeight - 330));
  const oneTries = useRef(0);
  useEffect(() => {
    if (!wide || layoutN !== 1) { oneTries.current = 0; return; }
    let t = 0;
    const measure = (delay: number) => {
      window.clearTimeout(t);
      t = window.setTimeout(() => {
        const box = oneRef.current, panel = chartRef.current;
        if (!box || !panel || oneTries.current >= 10) return;
        let top = 0;
        for (let e: HTMLElement | null = box; e && e !== panel; e = e.offsetParent as HTMLElement | null) top += e.offsetTop;
        // ‏D996: صفُّ الشركة في التكبير أعلى الرسم داخلَ التدفّق (لا ثابتاً أسفلَ الشاشة كما في ‏D986) — فموضعُ الرسم يحسبه، ولا يُطرح ارتفاعُه ثانيةً
        const gap = panel.clientHeight - (top + box.offsetHeight);
        if (Math.abs(gap) <= 2) return;
        oneTries.current += 1;
        setFillH(v => Math.max(240, Math.round(v + gap)));
      }, delay);
    };
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => measure(90)) : null;
    if (ro && oneRef.current) ro.observe(oneRef.current);
    measure(oneTries.current ? 120 : 320);
    const onResize = () => { oneTries.current = 0; measure(200); };
    window.addEventListener("resize", onResize);
    return () => { window.clearTimeout(t); ro?.disconnect(); window.removeEventListener("resize", onResize); };
  }, [wide, layoutN, fillH, bare, dock]);
  /* ‏D790 (المالك 2026-11-24: «التكبير لا يعمل بشكل صحيح — فيه أخطاء وبقايا صفحة ظاهرة»): ارتفاعُ الشاشات المكبَّرة كان يُحسب من
     موضعٍ مخمَّن لأعلى الشبكة (104) وهو في الحقيقة ~67 — فتنتهي الشاشاتُ قبل قاع النافذة بـ81–87px ويظهر ما تحتها. فيُقاس الفراغُ بعد
     الرسم ويُطرح من الموضع: مجموعُ الارتفاع يتبعه واحداً بواحد (حتى حدودِ اللوحة الدنيا والعليا)، فخطوةٌ واحدةٌ تملأ — وعدّادٌ يمنع الدوران. */
  const gridRef = useRef<HTMLDivElement | null>(null);
  const [wideTop, setWideTop] = useState(104);
  const fitTries = useRef(0);
  useEffect(() => {
    if (!wide) { setWideTop(104); fitTries.current = 0; return; }
    let t = 0;
    const measure = (delay: number) => {
      window.clearTimeout(t);
      t = window.setTimeout(() => {
        const g = gridRef.current, panel = chartRef.current;
        if (!g || !panel || window.innerWidth < 1024 || fitTries.current >= 10) return;  // الجوالُ شاشاتٌ متتاليةٌ تُمرَّر
        // هندسةُ التخطيط لا المستطيلُ المرسوم: حركةُ الظهور تُصغّر المستطيلَ لحظةً (‏scale) فيُقرأ فراغٌ أكبر من الحقيقة
        let top = 0;
        for (let e: HTMLElement | null = g; e && e !== panel; e = e.offsetParent as HTMLElement | null) top += e.offsetTop;
        const gap = panel.clientHeight - (top + g.offsetHeight);
        if (Math.abs(gap) <= 2) return;
        fitTries.current += 1;
        setWideTop(v => Math.max(-400, Math.round(v - gap)));               // معاملُ معايرةٍ لا موضع — قد يكون سالباً (أربعُ شاشات)
      }, delay);
    };
    // ما يصل بعد الرسم (شريطا الاتجاه والسيولة لكلّ شاشة) يغيّر ارتفاعَها — فتُعاد المعايرةُ كلّما تغيّر حجمُ الشبكة
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => measure(90)) : null;
    if (ro && gridRef.current) ro.observe(gridRef.current);
    measure(fitTries.current ? 120 : 320);                                     // الأوّلُ بعد حركة الظهور (‏.22 ث)
    const onResize = () => { fitTries.current = 0; measure(200); };
    window.addEventListener("resize", onResize);
    return () => { window.clearTimeout(t); ro?.disconnect(); window.removeEventListener("resize", onResize); };
  }, [wide, layoutN, wideTop, bare]);
  const snaps = useRef(new Map<number, () => ReadFrame | null>());
  const rowsBox = useRef<HTMLDivElement>(null), rowsBox2 = useRef<HTMLDivElement>(null);
  useFlip(rowsBox); useFlip(rowsBox2);

  /* ‏D762: أيقونةُ حالة السوق بجانب كلّ شركةٍ في القائمة — السعوديّةُ بحالة «تداول» والأمريكيّةُ بحالة نيويورك */
  const { data: ses } = useSessions();
  const dotFor = (s: string) => /-USD$/.test(s) ? <SessionDot always /> : isSaudi(s) || /TASI/i.test(s) ? <SessionDot s={ses?.sa} />
    : chainOf(s) || /^\^(GSPC|IXIC|DJI|RUT|VIX)$/.test(s) ? <SessionDot s={ses?.us} /> : null;
  /* ‏D852 (المالك 2026-12-01: «الرقمُ على الرسم لا يطابق القائمةَ الجانبية»): كانت «محفظتي» تُقرأ مرّةً عند الفتح ولا تتجدّد، والقوائمُ كلَّ دقيقة،
     والرسمُ كلَّ ثانيتين — فيتباعد الرقمان. فالقائمةُ بإيقاع الجلسة: خمسُ ثوانٍ والسوقُ السعوديُّ مفتوح، وخمسَ عشرةَ للأمريكيّ، ودقيقةٌ خارجهما */
  const ACT = ["open", "preclose", "pre", "auction", "preopen"];
  const listEvery = () => (typeof document !== "undefined" && document.visibilityState === "hidden" ? false as const
    : ACT.includes(ses?.sa?.state || "") ? 5_000 : ACT.includes(ses?.us?.state || "") ? 15_000 : 60_000);
  const { data: holdings = [] } = useQuery({
    queryKey: ["holdings"],
    queryFn: () => holdingsApi.list().then(r => (Array.isArray(r.data?.data) ? r.data.data : [])),
    refetchInterval: listEvery,
  });
  const { data: groups = [] } = useQuery<any[]>({
    queryKey: ["watchlist-groups"],
    queryFn: () => marketApi.watchGroups().then(r => (Array.isArray(r.data.data) ? r.data.data : [])),
  });
  const gid = list.startsWith("g") ? Number(list.slice(1)) : null;
  const group = groups.find((g: any) => g.id === gid);
  useEffect(() => {
    /* ‏D782: «المؤشرات» الثابتةُ القديمة (‏idx) صارت قائمةً على الخادم — فمن كانت مفتوحتَه تُفتح له القائمةُ الجديدة */
    if (list === "idx" && groups.length) { const ig = groups.find((g: any) => g.name === "المؤشرات"); setList(ig ? `g${ig.id}` : "mine"); return; }
    if (gid != null && groups.length && !group) setList("mine");
  }, [list, gid, groups, group]);
  /* ‏D783 (المالك): «أرفع وأنزل وأرتّب — أرامكو تحت، والراجحي فوق»: ترتيبُ «محفظتي» بيد المالك يُحفظ في المتصفّح (شركاتُ المحفظة ليست قائمةً
     على الخادم)، وترتيبُ القوائم الأخرى على الخادم */
  const [mineOrder, setMineOrderState] = useState<string[]>(() => lsList("sp_room_mine_order"));
  const setMineOrder = (v: string[]) => { setMineOrderState(v); lsSet("sp_room_mine_order", JSON.stringify(v)); };
  const mineRows: Row[] = useMemo(() => {
    const base: Row[] = holdings.filter((h: any) => h.company?.symbol).map((h: any) => ({
      symbol: h.company.symbol, name: h.company.name_ar || h.company.name || h.company.company_name,
      price: Number(h.last_price) || null, change_pct: pct(h.change_pct) }));
    if (!mineOrder.length) return base;
    const at = new Map(mineOrder.map((s, i) => [s, i])), was = new Map(base.map((r, i) => [r.symbol, i]));
    const key = (r: Row) => at.has(r.symbol) ? at.get(r.symbol)! : mineOrder.length + was.get(r.symbol)!;
    return [...base].sort((a, b) => key(a) - key(b));
  }, [holdings, mineOrder]);
  const { data: wrows = [], isFetching } = useQuery<Row[]>({
    queryKey: ["watchlist", gid],
    queryFn: () => marketApi.watchlist(gid!).then(r => (Array.isArray(r.data.data) ? r.data.data : [])),
    enabled: gid != null && !!group, refetchInterval: listEvery,
  });
  const rows: Row[] = list === "mine" ? mineRows : wrows;
  /* القسمُ الثاني (‏D782): قائمتُه بأسعارها كالأوّل */
  const gid2 = list2.startsWith("g") ? Number(list2.slice(1)) : null;
  const group2 = groups.find((g: any) => g.id === gid2);
  const { data: wrows2 = [] } = useQuery<Row[]>({
    queryKey: ["watchlist", gid2],
    queryFn: () => marketApi.watchlist(gid2!).then(r => (Array.isArray(r.data.data) ? r.data.data : [])),
    enabled: gid2 != null && !!group2, refetchInterval: listEvery,
  });
  const rows2: Row[] = list2 === "mine" ? mineRows : gid2 != null && group2 ? wrows2 : [];

  const symbol = sym || rows[0]?.symbol || "^TASI.SR";
  const label = INDEX_NAMES[symbol] || (isIdx(symbol) ? [...rows, ...rows2].find(r => r.symbol === symbol)?.name : undefined);
  const nm = isOption(symbol) ? optionTitle(parseOption(symbol)!) : label || [...rows, ...rows2].find(r => r.symbol === symbol)?.name || "";
  const market: "us" | "sa" = isSaudi(symbol) || /TASI/i.test(symbol) ? "sa" : "us";
  /* السعرُ الحيُّ وحالةُ السوق للرمز المفتوح — النداءُ نفسُه الذي يقرؤه الرسم (مفتاحٌ واحد)، فالأيقونةُ بجانب الاسم تتبع الجلسةَ لحظةً بلحظة */
  const { data: live } = useLive(symbol);
  /* ‏D859: شموعُ الشركة تُجلب قبل اختيارها — عند المرور واللمس فوراً، وفي وقت الفراغ لأوّل اثني عشر صفّاً من القائمة المفتوحة (واحداً بعد واحد،
     وما في الذاكرة حديثاً لا يُعاد) — فالتنقّلُ من شركةٍ إلى شركة يرسم من الذاكرة لا من الشبكة */
  const prefetchBars = (s: string) => { if (s) qc.prefetchQuery({ ...barsQuery(s, mainTf()), staleTime: 60_000, gcTime: 30 * 60_000 }).catch(() => {}); };
  const warmKey = rows.slice(0, 12).map(r => r.symbol).join(",");
  useEffect(() => {
    const syms = warmKey ? warmKey.split(",").filter(s => s && s !== symbol) : [];
    if (!syms.length) return;
    let stop = false, t = 0;
    const idle = (cb: () => void) => ((window as any).requestIdleCallback ? (window as any).requestIdleCallback(cb, { timeout: 3000 }) : window.setTimeout(cb, 400));
    const next = () => {
      if (stop || document.visibilityState === "hidden") return;
      const s = syms.shift();
      if (!s) return;
      qc.prefetchQuery({ ...barsQuery(s, mainTf()), staleTime: 5 * 60_000, gcTime: 30 * 60_000 }).catch(() => {})
        .finally(() => { t = window.setTimeout(() => idle(next), 250); });
    };
    t = window.setTimeout(() => idle(next), 1800);           // بعد أن يستقرّ رسمُ الشركة المفتوحة
    return () => { stop = true; window.clearTimeout(t); };
  }, [warmKey]);   // eslint-disable-line react-hooks/exhaustive-deps
  /* ‏D852: صفُّ الشركة المفتوحة في الرسم يقرأ السعرَ الحيَّ نفسَه الذي يقرؤه الرسم — رقمٌ واحدٌ لا رقمان */
  const withLive = (r: Row): Row => (r.symbol === symbol && live?.price != null
    ? { ...r, price: live.price, change_pct: live.change_pct ?? r.change_pct } : r);
  const headDot = /-USD$/.test(symbol) ? <SessionDot always /> : live?.session ? <SessionDot s={live.session} /> : dotFor(symbol);

  const add = useMutation({
    mutationFn: (a: { s: string; name?: string }) => marketApi.watchAdd(a.s, a.name, gid!),
    onSuccess: () => invalidateWatchlist(qc),
  });
  /* ‏D781 (المالك): «علامةُ زائدٍ في الرسم: ما يظهر عليه — سهمٌ أو عقد — يُضاف إلى القائمة المفتوحة الآن» — وإن كانت المفتوحةُ «محفظتي» أو
     «المؤشرات» (لا يُضاف إليهما) فقائمةٌ صغيرةٌ بقوائمك تختار منها */
  const [addMenu, setAddMenu] = useState(false);
  const [addedTo, setAddedTo] = useState<string | null>(null);
  const inList = gid != null && wrows.some(r => r.symbol === symbol);
  const nameOf = (s: string) => (isOption(s) ? optionTitle(parseOption(s)!) : [...rows, ...rows2].find(r => r.symbol === s)?.name || INDEX_NAMES[s] || undefined);
  const addTo = useMutation({
    mutationFn: (g: number) => marketApi.watchAdd(symbol, nameOf(symbol), g),
    onSuccess: (_r, g) => { invalidateWatchlist(qc); setAddMenu(false); setAddedTo(groups.find((x: any) => x.id === g)?.name || "القائمة"); },
  });
  useEffect(() => { setAddMenu(false); setAddedTo(null); }, [symbol]);
  useEffect(() => { if (!addedTo) return; const t = setTimeout(() => setAddedTo(null), 2600); return () => clearTimeout(t); }, [addedTo]);
  /* ‏D856: الإزالةُ من القائمة التي فيها الصفّ (الأولى أو الثانية) — لا من الأولى دائماً */
  const remove = useMutation({
    mutationFn: ({ s, g }: { s: string; g: number }) => marketApi.watchRemove(s, g),
    onSuccess: () => invalidateWatchlist(qc),
  });
  const gidOf = (listId: string) => (listId.startsWith("g") ? Number(listId.slice(1)) : null);
  const create = useMutation({
    mutationFn: (name: string) => marketApi.watchGroupCreate({ name }),
    onSuccess: (r: any) => {
      setNaming(null);
      qc.invalidateQueries({ queryKey: ["watchlist-groups"] }).then(() => {
        const id = r?.data?.data?.id; if (id) setList(`g${id}`);
      });
    },
  });
  const dropGroup = useMutation({
    mutationFn: (id: number) => marketApi.watchGroupRemove(id),
    onSuccess: () => { setList("mine"); setEditing(false); qc.invalidateQueries({ queryKey: ["watchlist-groups"] }); invalidateWatchlist(qc); },
  });
  const missingPresets = PRESETS.filter(p => !groups.some((g: any) => g.name === p));

  const allTabs: [string, string][] = [["mine", "محفظتي"], ...groups.map((g: any) => [`g${g.id}`, g.name] as [string, string])];
  const shownTabs = allTabs.filter(([id]) => !hidden.includes(id));
  const tabs = shownTabs.length ? shownTabs : allTabs;
  /* القائمةُ المفتوحةُ أُخفيت ⇒ أوّلُ الظاهرة؛ والقسمُ الثاني لقائمةٍ حُذفت يُطوى */
  useEffect(() => { if (groups.length && hidden.includes(list) && tabs.length) setList(tabs[0][0]); }, [hidden, list, tabs, groups.length]);
  useEffect(() => { if (list2 && list2 !== "mine" && groups.length && !group2) setList2(""); }, [list2, groups.length, group2]);
  const toggleHidden = (id: string, show: boolean) => {
    const nx = show ? hidden.filter(x => x !== id) : [...hidden, id];
    if (allTabs.filter(([t]) => !nx.includes(t)).length === 0) return;        // قائمةٌ واحدةٌ تبقى ظاهرةً على الأقلّ
    setHidden(nx);
  };

  /* ‏D783: رفعُ عنصرٍ وإنزالُه — «محفظتي» في المتصفّح، والقوائمُ على الخادم (ترتيبُ D683 نفسُه) بانسيابٍ فوريّ ثمّ الحفظ */
  const move = (listId: string, symbol: string, dir: -1 | 1) => {
    const cur = (listId === "mine" ? mineRows : listId === list ? wrows : wrows2).map(r => r.symbol);
    const i = cur.indexOf(symbol), j = i + dir;
    if (i < 0 || j < 0 || j >= cur.length) return;
    const nx = [...cur];
    [nx[i], nx[j]] = [nx[j], nx[i]];
    if (listId === "mine") { setMineOrder(nx); return; }
    const g = Number(listId.slice(1));
    qc.setQueryData<Row[]>(["watchlist", g], old => (old ? nx.map(x => old.find(r => r.symbol === x)).filter(Boolean) as Row[] : old));
    marketApi.watchOrder(nx, g).catch(() => invalidateWatchlist(qc));
  };
  /* ‏D783: ترتيبُ القوائم نفسِها، وتسميتُها، وحذفُها — من ترس القوائم */
  const moveGroup = (id: number, dir: -1 | 1) => {
    const ids = groups.map((g: any) => g.id as number), i = ids.indexOf(id), j = i + dir;
    if (i < 0 || j < 0 || j >= ids.length) return;
    [ids[i], ids[j]] = [ids[j], ids[i]];
    qc.setQueryData<any[]>(["watchlist-groups"], old => (old ? ids.map(x => old.find((g: any) => g.id === x)).filter(Boolean) : old));
    marketApi.watchGroupsOrder(ids).finally(() => qc.invalidateQueries({ queryKey: ["watchlist-groups"] }));
  };
  const [renaming, setRenaming] = useState<{ id: number; v: string } | null>(null);
  const rename = useMutation({
    mutationFn: (a: { id: number; name: string }) => marketApi.watchGroupUpdate(a.id, { name: a.name }),
    onSuccess: () => { setRenaming(null); qc.invalidateQueries({ queryKey: ["watchlist-groups"] }); },
  });

  const renderRow = (r: Row, i: number, edit: boolean, listId: string = list, n: number = rows.length) => {
    const ch = pct(r.change_pct);
    const on = r.symbol === symbol;
    const o = parseOption(r.symbol);
    const byName = isSaudi(r.symbol) || isIdx(r.symbol);
    return (
      <div key={r.symbol} className={"troom-row card-rise" + (on ? " on" : "")} style={{ animationDelay: `${Math.min(i, 14) * 18}ms` }} data-sym={r.symbol}>
        <button type="button" className="troom-pick" onClick={() => pick(r.symbol)} aria-pressed={on} data-role="troom-row" title={r.name}
          onPointerEnter={() => prefetchBars(r.symbol)} onTouchStart={() => prefetchBars(r.symbol)} onFocus={() => prefetchBars(r.symbol)}>
          <CompanyLogo symbol={r.symbol} size={24} />
          <span className="min-w-0 flex-1 text-start">
            {o ? (<>
              <span className="troom-nm"><span className="text-[12.5px] font-bold text-[var(--ink)] truncate">{optionTitle(o)}</span>{dotFor(r.symbol)}</span>
              <span className="block text-[10px] text-[var(--ink-muted)] truncate tabular-nums">{optionSub(o)}</span>
            </>) : (<>
              <span className="troom-nm"><span className="text-[12.5px] font-bold text-[var(--ink)] truncate">{byName ? r.name : r.symbol}</span>{dotFor(r.symbol)}</span>
              <span className="block text-[10px] text-[var(--ink-muted)] truncate tabular-nums" dir={isSaudi(r.symbol) ? undefined : "ltr"} style={{ textAlign: "right" }}>
                {isIdx(r.symbol) ? r.symbol : isSaudi(r.symbol) ? r.symbol.replace(".SR", "") : (r.name !== r.symbol ? r.name : "")}
              </span>
            </>)}
          </span>
          {!edit && <RowPx symbol={r.symbol} price={r.price} ch={ch} />}
        </button>
        {/* ‏D856 (المالك 2026-12-01: «علامةُ إكس بجانب كلّ شركة إذا بغيتُ أحذفها — بدل زرّ التعديل»): تظهر عند المرور على الكمبيوتر، ودائماً
            على اللمس — في القوائم وحدها؛ و«محفظتي» صفوفُها مراكزُ المحفظة فلا تُحذف من هنا */}
        {!edit && owner && listId !== "mine" && gidOf(listId) != null && (
          <button type="button" className="btn-ghost troom-x" aria-label={`إزالة ${r.name || r.symbol} من القائمة`} title="إزالة من القائمة"
            disabled={remove.isPending} onClick={() => remove.mutate({ s: r.symbol, g: gidOf(listId)! })} data-role="troom-x"><X size={14} /></button>
        )}
        {edit && (
          <span className="troom-ord" data-role="troom-ord">
            <button type="button" className="btn-ghost troom-icon" aria-label={`ارفع ${r.name || r.symbol}`} title="ارفع" disabled={i === 0}
              onClick={() => move(listId, r.symbol, -1)} data-role="troom-up"><ChevronUp size={15} /></button>
            <button type="button" className="btn-ghost troom-icon" aria-label={`أنزل ${r.name || r.symbol}`} title="أنزل" disabled={i === n - 1}
              onClick={() => move(listId, r.symbol, 1)} data-role="troom-down"><ChevronDown size={15} /></button>
            {listId !== "mine" && (
              <button type="button" className="btn-ghost troom-icon troom-danger" aria-label={`إزالة ${r.symbol}`} title="إزالة"
                onClick={() => { const g = gidOf(listId); if (g != null) remove.mutate({ s: r.symbol, g }); }} data-role="troom-remove"><X size={14} /></button>
            )}
          </span>
        )}
      </div>
    );
  };

  /* ‏D787: رمزُ الشاشة واسمُها ورأسُها — شعارُه ورمزُه واسمُه وبحثُه (تاسي · رمزُ شركةٍ في السوقين · رمزُ عقدٍ بصيغتيه) */
  const paneSym = (k: number) => (k === 0 ? symbol : panes[k] || symbol);
  const paneName = (ps: string) => {
    if (isOption(ps)) return optionTitle(parseOption(ps)!);
    if (INDEX_NAMES[ps]) return INDEX_NAMES[ps];
    const r = [...rows, ...rows2].find(x => x.symbol === ps || x.symbol === ps.replace(".SR", ""));
    if (r?.name) return r.name;
    return isSaudi(ps) ? lookupCompany(ps.replace(".SR", ""))?.name_ar || "" : "";
  };
  const setPaneSymbol = (k: number, raw: string) => {
    const s = normalizeSymbol(raw) || raw.toUpperCase();
    setActive(k);
    if (k === 0) setMain(s); else setPane(k, s === symbol ? null : s);
  };
  /* ‏D801 (المالك 2026-11-24): «الإطارُ الأزرقُ حول الشاشة المختارة مقصوصٌ من جهة — وبدلَه شيءٌ أجمل: أيقونةٌ بجانب الشركة، وألغِ «تتبع الأولى»».
     كان ظلّاً داخلياً (‏inset box-shadow) يُرسم تحت محتوى الشاشة فيغطّيه الرسمُ ورأسُه إلا حيث لا محتوى. فصار للشاشة المختارة أيقونةٌ بجانب
     شركتها ورأسٌ بلونٍ خفيف؛ والأيقونةُ في غيرها تختارها بضغطة، والضغطُ في أيّ مكانٍ من الشاشة يختارها كما كان. */
  const paneHead = (k: number, ps: string, own: boolean) => {
    const on = k === active;
    return (
      <div className={"troom-phead" + (on ? " on" : "")} data-role="troom-phead">
        <button type="button" className={"troom-sel" + (on ? " on" : "")} aria-pressed={on} onClick={() => setActive(k)} data-role="troom-sel"
          title={on ? "الشاشةُ المختارة — القائمةُ والبحثُ يفتحان فيها" : "اخترْ هذه الشاشة"} aria-label={on ? "الشاشةُ المختارة" : "اخترْ هذه الشاشة"}>
          {on ? <CircleDot size={15} /> : <Circle size={15} />}
        </button>
        <CompanyLogo symbol={ps} size={18} />
        <b className="tabular-nums" dir="ltr">{isOption(ps) ? optionTitle(parseOption(ps)!) : INDEX_NAMES[ps] || ps.replace(".SR", "")}</b>
        {!isOption(ps) && !INDEX_NAMES[ps] && <span className="troom-pname">{paneName(ps)}</span>}
        <span className="troom-pgrow" />
        {k > 0 && own && (
          <button type="button" className="btn-ghost troom-picon" onClick={() => setPane(k, null)} title="اربطها بالشاشة الأولى" aria-label="اربطها بالشاشة الأولى"
            data-role="troom-plink"><Link2 size={13} /></button>
        )}
        <span data-role="troom-psearch"><InlineStockSearch global onPick={s => setPaneSymbol(k, s)} onChain={u => { setActive(k); setChainFor(u); }} /></span>
      </div>
    );
  };
  /* ‏D804: اسمٌ مقترحٌ للتخصيص من رموز شاشاته */
  const shortSym = (s: string) => { const o = parseOption(s); return o ? optionTitle(o) : INDEX_NAMES[s] || s.replace(".SR", ""); };
  const suggestName = () => {
    const ss = Array.from({ length: layoutN }, (_, k) => shortSym(paneSym(k)));
    return `${["", "شاشة", "شاشتان", "ثلاث", "أربع"][layoutN]} · ${[...new Set(ss)].join(" · ")}`.slice(0, 60);
  };
  const tfKey = (k: number) => (k ? `sp_chart_tf_s${k}` : "sp_chart_tf");
  const savePreset = (name: string) => {
    const p: Preset = { id: Date.now().toString(36), name, n: layoutN, syms: [symbol, ...panes.slice(1, 4)], tfs: [0, 1, 2, 3].map(k => lsGet(tfKey(k))),
      a: sz.a, b: sz.b };
    setPresets([...presets, p].slice(-12));
  };
  const applyPreset = (p: Preset) => {
    const lk = p.n === 3 ? "3t" : String(p.n);
    p.tfs.forEach((t, k) => { if (t) lsSet(tfKey(k), t); });
    if (p.syms[0]) setMain(p.syms[0]);
    setPanesState(() => { const n = [0, 1, 2, 3].map(k => (k === 0 ? null : (p.syms[k] as string | null) || null)); lsSet("sp_room_panes", JSON.stringify(n)); return n; });
    setSizesState(o => { const n = { ...o, [lk]: { a: okR(p.a, 0.5), b: okR(p.b, 0.5) } }; lsSet("sp_room_sizes", JSON.stringify(n)); return n; });
    setLayout(p.n); setActive(0); setEpoch(e => e + 1);
  };
  const layoutCtl = (
    <LayoutMenu n={layoutN} onPick={setLayout} presets={presets} onApply={applyPreset}
      onDelete={id => setPresets(presets.filter(x => x.id !== id))} onSave={savePreset} suggest={suggestName} />
  );

  const wlabel = (s: string, name?: string | null) => isOption(s) ? optionTitle(parseOption(s)!) : isIdx(s) ? (name || INDEX_NAMES[s] || s) : s.replace(".SR", "");
  const wheelItems: WheelItem[] = useMemo(() => rows.map(r => ({
    s: r.symbol, label: wlabel(r.symbol, r.name), sub: isOption(r.symbol) || isIdx(r.symbol) ? undefined : r.name,
  // eslint-disable-next-line react-hooks/exhaustive-deps
  })), [rows]);
  /* اختيارُ الأسطوانة يبدّل رمزَ الشاشة المختارة كـ«pick» — بلا تمريرٍ إلى الرسم (هو يملأ الشاشةَ في التكبير) */
  const pickWheel = (s: string) => { if (multiRef.current && activeRef.current > 0) setPane(activeRef.current, s); else setMain(s); };
  /* ‏D1015: في الجوال غيرِ المكبَّر كبسولةُ الأسطوانة مكانَ الشعار والرمز — النقرُ يفتحها والسحبُ يبدّل الشركة كالتكبير */
  const samek = (a: string) => a.replace(/\.SR$/i, "").toUpperCase();
  const canWheel = rows.some(r => samek(r.symbol) !== samek(symbol));
  const isCo = !isOption(symbol) && !symbol.startsWith("^") && /^[A-Z0-9.]+$/.test(symbol) && !label;
  const coLabel = `صفحةُ ${nm || symbol.replace(".SR", "")}`;
  const pillMode = phone && !wide && canWheel;
  const identityNode = (
          <span className="troom-ident flex items-center gap-1.5 min-w-0" data-role="troom-ident">
            {pillMode ? (
              <SymbolWheel dock items={wheelItems} current={symbol} currentLabel={wlabel(symbol, nm)} onPick={pickWheel}
                logo={(s, n) => <CompanyLogo symbol={s} size={n} />} badge={headDot} onInfo={isCo ? () => setSheet(symbol) : undefined} infoLabel={coLabel} />
            ) : (() => {
              const inner = (<>
                {/* ‏D1045 (المالك 2026-12-15: «تعدّل على واجهة الجوال وتنسى الكمبيوتر»): حالةُ السوق حلقةٌ حول الشعار كالكبسولة (‏D1040) — لا نقطةً بجانب الاسم */}
                <span className="troom-logo"><CompanyLogo symbol={symbol} size={26} />{!dock && <span className="swh-badge troom-ring" data-role="troom-sdot">{headDot}</span>}</span>
                {isOption(symbol) ? (() => { const o = parseOption(symbol)!; return (<>
                  <span className="troom-code text-[14px] font-bold text-[var(--ink)] tabular-nums whitespace-nowrap">{optionTitle(o)}</span>
                  <span className="troom-osub troom-nm tabular-nums">{optionSub(o)}</span>
                </>); })() : (<>
                  <span className="troom-code text-[14px] font-bold text-[var(--ink)] tabular-nums" dir="ltr">{label || symbol.replace(".SR", "")}</span>
                  {!label && <span className="troom-nm text-[12px] text-[var(--ink-muted)] truncate max-w-[40vw] lg:max-w-[180px]">{nm}</span>}
                </>)}
              </>);
              /* ‏D1004: الشركةُ (لا العقدُ ولا المؤشّرُ ولا السلعة) زرٌّ يفتح نافذتها */
              const isCompany = !isOption(symbol) && !symbol.startsWith("^") && /^[A-Z0-9.]+$/.test(symbol) && !label;
              return isCompany ? (
                <button type="button" className="troom-colink" onClick={() => setSheet(symbol)} data-role="troom-company"
                  title={`صفحةُ ${nm || symbol.replace(".SR", "")}`} aria-label={`صفحةُ ${nm || symbol.replace(".SR", "")}`}>{inner}</button>
              ) : inner;
            })()}
            {/* ‏D782 (المالك): «حالةُ السوق أيقونةٌ بجانب الشركات» — بجانب الاسم؛ وفي الكبسولة (‏D1015) شارةٌ على شعارها */}
            {/* ‏D1002 (المالك 2026-12-11: «ضع السعرَ ونسبةَ التغيّر بجانب الشركة لا آخرَ الصفّ، وفي الجوال نسبةَ التغيّر بجانب السعر») */}
            <LiveQuote symbol={symbol} live={live} badge={false} />
            {/* ‏D1004 (المالك: «ضع علامةَ البحث للبحث المباشر بعد السعر بدون شرط الإضافة للقائمة»): ما يُختار يُفتح في الرسم ولا يُضاف لقائمة */}
            <span className="troom-qsearch" data-role="troom-qsearch"><InlineStockSearch global onPick={s => pick(s)} onChain={u => setChainFor(u)} /></span>
            {owner && (inList ? (
              <span className="troom-inlist" data-role="troom-inlist" title={`في «${group?.name || "القائمة"}»`} aria-label="في القائمة"><Check size={14} /></span>
            ) : (
              <span className="troom-addw">
                <button type="button" className="btn-ghost troom-plus" data-role="troom-add" disabled={addTo.isPending}
                  title={gid != null ? `أضِفه إلى «${group?.name || "القائمة"}»` : "أضِفه إلى قائمة"} aria-label={gid != null ? `أضِفه إلى «${group?.name || "القائمة"}»` : "أضِفه إلى قائمة"}
                  aria-expanded={gid == null ? addMenu : undefined} onClick={() => (gid != null ? addTo.mutate(gid) : setAddMenu(v => !v))}><Plus size={15} /></button>
                {addMenu && gid == null && (
                  <span className="troom-addmenu" role="menu" data-role="troom-add-menu">
                    {groups.length ? groups.map((g: any) => (
                      <button key={g.id} type="button" role="menuitem" className="troom-additem" onClick={() => addTo.mutate(g.id)}>{g.name}</button>
                    )) : <span className="troom-addnone">لا قوائمَ لك بعد — أنشئ قائمةً من «+» في القوائم</span>}
                  </span>
                )}
                {addedTo && <span className="troom-added" role="status" data-role="troom-added">أُضيف إلى «{addedTo}»</span>}
              </span>
            ))}
            {chainOf(symbol) && (
              <button type="button" className="btn-ghost troom-oc" onClick={() => setChainFor(chainOf(symbol))} data-role="troom-options"
                title="عقود الخيارات" aria-label={`عقود خيارات ${chainOf(symbol)}`}>
                <Layers size={13} className="inline-block align-[-2px] me-1" /><span className="tb-lbl">عقود الخيارات</span>
              </button>
            )}
            {/* ‏D761 · D782: الأحداثُ وأثرُها — للسهم الأمريكيّ بقراءة السوق الأمريكي، وللسعوديّ بقراءة السوق السعودي وأحداثِ الشركة */}
            {(chainOf(symbol) || market === "sa") && (
              <EconEvents compact market={market} symbol={market === "sa" && isSaudi(symbol) ? symbol : undefined} name={market === "sa" ? nm : undefined}
                company={!isOption(symbol) && !symbol.startsWith("^") && (isSaudi(symbol) || !!chainOf(symbol)) ? symbol : undefined} />
            )}
          </span>
  );

  /* ‏D794: الصفُّ الخارجيُّ الأساسيّ — واحدٌ للشاشة الواحدة والمتعدّدة؛ وفي الجوال (‏D991) سطرٌ واحدٌ أسفلَ الرسم، وفي تكبيره الكبسولةُ السفلى */
  const mheadRef = useTightRow(`${symbol}|${wide ? 1 : 0}|${dock ? 1 : 0}`);
  const mheadNode = (
        <div ref={mheadRef} className="troom-mhead" data-role="troom-mhead">
          {identityNode}
          {/* ‏D787: «تحليلُ الرسم» يقرأ شاشاتِ الرمز الرئيسيّ وحدها — لا يخلط إطاراً من شركةٍ بإطارٍ من أخرى */}
          {!member && <ChartRead symbol={symbol} name={nm} market={market}
            frames={() => [...snaps.current.entries()].filter(([k]) => k < layoutN && paneSym(k) === symbol).sort((a, b) => a[0] - b[0])
              .map(([, f]) => f()).filter(Boolean) as ReadFrame[]} />}
          {/* ‏D849 (المالك 2026-11-30): «تقسيمُ الشاشات في الصفّ الأوّل لا داخل الرسم — بعد تحليل الرسم وقبل التكبير» */}
          <span className="troom-layctl" data-role="troom-layctl">{layoutCtl}</span>
          {wide && !dock && (
            <button type="button" className="btn-ghost troom-wide-btn" onClick={() => setBareP(true)} data-role="troom-bare"
              title="إخفاءُ الشريط — الرسمُ وحده" aria-label="إخفاءُ الشريط"><EyeOff size={15} /><span className="tb-lbl">إخفاء الشريط</span></button>
          )}
          <button type="button" className={"btn-ghost troom-wide-btn" + (wide ? " on" : "")} onClick={toggleWide} aria-pressed={wide}
            data-role="troom-wide" title={wide ? "تصغير (Esc)" : "تكبير — يملأ النافذة"} aria-label={wide ? "تصغير" : "تكبير"}>
            {wide ? <Minimize2 size={15} /> : <Maximize2 size={15} />}<span className="tb-lbl">{wide ? "تصغير" : "تكبير"}</span>
          </button>
        </div>
  );
  return (
    <div className="troom" data-role="troom">
      <aside className="troom-list card" data-role="troom-list">
        <div className="troom-tabrow">
        <div className="troom-tabs" role="tablist" aria-label="القوائم">
          {tabs.map(([id, name]) => (
            <button key={id} type="button" role="tab" aria-selected={list === id} data-role="troom-tab"
              className={"seg-btn chip" + (list === id ? " on" : "")} onClick={() => { setList(id); setEditing(false); }}>{name}</button>
          ))}
          {owner && (
            <button type="button" className="seg-btn chip troom-new" title="قائمة جديدة" aria-label="قائمة جديدة" data-role="troom-new"
              onClick={() => setNaming(n => n == null ? "" : null)}><Plus size={14} /></button>
          )}
        </div>
          <div ref={gearRef} className="troom-gearw">
            <button type="button" className={"seg-btn chip troom-gear" + (gear ? " on" : "")} title="إعداداتُ القوائم" aria-label="إعداداتُ القوائم"
              aria-expanded={gear} data-role="troom-gear" onClick={() => setGear(g => !g)}><Settings2 size={14} /></button>
            {gear && (
              <div className="troom-gearmenu" role="dialog" aria-label="إعداداتُ القوائم" data-role="troom-gear-menu">
                <span className="troom-gcap">القوائم — إظهارٌ وترتيبٌ وتسميةٌ وحذف</span>
                {allTabs.map(([id, name]) => {
                  const g = id === "mine" ? null : groups.find((x: any) => `g${x.id}` === id);
                  const gi = g ? groups.indexOf(g) : -1;
                  const gFirst = gi <= 0, gLast = gi === groups.length - 1, gOnly = groups.length === 1;
                  return (
                    <div key={id} className="troom-grow" data-role="troom-glist" data-list={id}>
                      {g && renaming?.id === g.id ? (
                        <span className="troom-rename">
                          <input className="input" autoFocus value={renaming.v} aria-label="الاسمُ الجديد" data-role="troom-rename-input"
                            onChange={e => setRenaming({ id: g.id, v: e.target.value })}
                            onKeyDown={e => { if (e.key === "Enter" && renaming.v.trim()) rename.mutate({ id: g.id, name: renaming.v.trim() }); if (e.key === "Escape") setRenaming(null); }} />
                          <button type="button" className="btn-ghost troom-icon" aria-label="احفظ الاسم" title="احفظ" disabled={!renaming.v.trim() || rename.isPending}
                            onClick={() => rename.mutate({ id: g.id, name: renaming.v.trim() })} data-role="troom-rename-save"><Check size={15} /></button>
                        </span>
                      ) : (
                        <CheckBox checked={!hidden.includes(id)} onChange={v => toggleHidden(id, v)} label={name} className="troom-gitem" />
                      )}
                      {g && owner && renaming?.id !== g.id && (
                        <span className="troom-gacts">
                          <button type="button" className="btn-ghost troom-icon" aria-label={`ارفع قائمة ${name}`} title="ارفع" disabled={gFirst}
                            onClick={() => moveGroup(g.id, -1)} data-role="troom-gup"><ChevronUp size={15} /></button>
                          <button type="button" className="btn-ghost troom-icon" aria-label={`أنزل قائمة ${name}`} title="أنزل" disabled={gLast}
                            onClick={() => moveGroup(g.id, 1)} data-role="troom-gdown"><ChevronDown size={15} /></button>
                          <button type="button" className="btn-ghost troom-icon" aria-label={`أعِد تسمية ${name}`} title="إعادةُ تسمية"
                            onClick={() => setRenaming({ id: g.id, v: name })} data-role="troom-grename"><Pencil size={13} /></button>
                          <button type="button" className="btn-ghost troom-icon troom-danger" aria-label={`احذف قائمة ${name}`} title="حذفُ القائمة"
                            disabled={gOnly}
                            onClick={() => { if (window.confirm(`حذفُ قائمة «${name}» وما فيها؟`)) dropGroup.mutate(g.id); }} data-role="troom-gdel"><Trash2 size={13} /></button>
                        </span>
                      )}
                    </div>
                  );
                })}
                {owner && (
                  <button type="button" className="troom-gorder" data-role="troom-gorder" onClick={() => { setEditing(true); setGear(false); }}>
                    <ArrowUpDown size={14} /> رتّب عناصرَ «{allTabs.find(([id]) => id === list)?.[1] || ""}»</button>
                )}
                <span className="troom-gcap">القسمُ الثاني</span>
                <div className="troom-gsplit" data-role="troom-split">
                  <button type="button" className={"seg-btn chip" + (!list2 ? " on" : "")} aria-pressed={!list2} onClick={() => setList2("")}>بلا</button>
                  {allTabs.filter(([id]) => id !== list).map(([id, name]) => (
                    <button key={id} type="button" className={"seg-btn chip" + (list2 === id ? " on" : "")} aria-pressed={list2 === id}
                      onClick={() => setList2(id)} data-list={id}>{name}</button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {naming != null && (
          <div className="troom-naming" data-role="troom-naming">
            <input className="input" autoFocus placeholder="اسمُ القائمة" value={naming} aria-label="اسم القائمة"
              onChange={e => setNaming(e.target.value)}
              onKeyDown={e => { if (e.key === "Enter" && naming.trim()) create.mutate(naming.trim()); if (e.key === "Escape") setNaming(null); }} />
            <button type="button" className="btn-primary troom-icon" disabled={!naming.trim() || create.isPending}
              onClick={() => create.mutate(naming.trim())} title="إنشاء" aria-label="إنشاء"><Check size={15} /></button>
            {missingPresets.map(p => (
              <button key={p} type="button" className="seg-btn chip" onClick={() => create.mutate(p)} data-role="troom-preset">{p}</button>
            ))}
          </div>
        )}

        {((gid != null && group) || (list === "mine" && owner)) && (
          <div className="troom-bar">
            {/* ‏D761: الاختيارُ يُضيف إلى القائمة ويفتح رسمَه — وعقدُ الخيار المنسوخ من المختبر يُفتح عقداً باسمه */}
            {owner && gid != null && <InlineStockSearch onPick={s => { add.mutate({ s, name: isOption(s) ? optionTitle(parseOption(s)!) : undefined }); pick(s); }} global
              onChain={u => setChainFor(u)} />}
            <span className="text-[11px] text-[var(--ink-muted)] tabular-nums ms-auto">{rows.length}</span>
            {owner && (
              <button type="button" className={"btn-ghost troom-icon" + (editing ? " on" : "")} title={editing ? "تمّ" : "تحرير القائمة"}
                aria-label="تحرير القائمة" onClick={() => setEditing(e => !e)} data-role="troom-edit">
                {editing ? <Check size={15} /> : <Pencil size={14} />}
              </button>
            )}
            {owner && editing && group && !group.is_default && (
              <button type="button" className="btn-ghost troom-icon troom-danger" title={`حذف قائمة «${group.name}»`} aria-label="حذف القائمة"
                onClick={() => { if (window.confirm(`حذفُ قائمة «${group.name}» وما فيها؟`)) dropGroup.mutate(group.id); }}>
                <Trash2 size={14} />
              </button>
            )}
          </div>
        )}

        <div ref={rowsBox} className="troom-rows" data-role="troom-rows">
          {rows.map((r, i) => renderRow(withLive(r), i, editing && owner))}
          {!rows.length && (
            <div className="text-[12px] text-[var(--ink-muted)] text-center py-6">
              {gid != null ? (isFetching ? "…" : "القائمةُ فارغة.") : "لا شركات."}
            </div>
          )}
        </div>
        {list2 && list2 !== list && (
          <div className="troom-sec2" data-role="troom-sec2">
            <div className="troom-sec2-head">
              <b>{allTabs.find(([id]) => id === list2)?.[1] || ""}</b>
              <button type="button" className="btn-ghost troom-icon" title="إغلاقُ القسم الثاني" aria-label="إغلاقُ القسم الثاني" onClick={() => setList2("")}
                data-role="troom-sec2-close"><X size={14} /></button>
            </div>
            <div ref={rowsBox2} className="troom-rows" data-role="troom-rows2">
              {rows2.map((r, i) => renderRow(withLive(r), i, false, list2, rows2.length))}
              {!rows2.length && <div className="text-[12px] text-[var(--ink-muted)] text-center py-4">القائمةُ فارغة.</div>}
            </div>
          </div>
        )}
      </aside>

      <section ref={chartRef} className={"troom-chart card" + (wide ? " troom-wide" : "") + (wide && bare && !dock ? " troom-bare" : "") + (dock ? " troom-docked" : "")}
        data-role="troom-chart" data-wide={wide ? "1" : "0"} data-bare={wide && bare && !dock ? "1" : "0"} data-dock={dock ? "1" : "0"}>
        {dock && (
          <div ref={dockRef} className="troom-dock" data-role="troom-dock">
            <SymbolWheel dock items={wheelItems} current={paneSym(active)} currentLabel={wlabel(paneSym(active), nameOf(paneSym(active)))} onPick={pickWheel}
              logo={(s, n) => <CompanyLogo symbol={s} size={n} />} badge={headDot} onInfo={isCo ? () => setSheet(symbol) : undefined} infoLabel={coLabel} />
            {mheadNode}
          </div>
        )}
        {wide && bare && !dock && (
          <div className="troom-float" data-role="troom-float">
            <button type="button" className="btn-ghost troom-icon" onClick={() => setBareP(false)} data-role="troom-unbare"
              title="إظهارُ الشريط" aria-label="إظهارُ الشريط"><Eye size={15} /></button>
            <button type="button" className="btn-ghost troom-icon" onClick={toggleWide} data-role="troom-float-out"
              title="تصغير (Esc)" aria-label="تصغير"><Minimize2 size={15} /></button>
          </div>
        )}
        {/* ‏D981: أسطوانةُ الرموز — تمريرٌ عموديٌّ يبدّل الشركةَ دون الخروج من التكبير */}
        {wide && !dock && rows.length > 1 && <SymbolWheel items={wheelItems} current={paneSym(active)} currentLabel={wlabel(paneSym(active), nameOf(paneSym(active)))} onPick={pickWheel} />}
        {!dock && mheadNode}
        {layoutN === 1 ? (
          <div ref={oneRef} className="troom-one" data-role="troom-one">
            <ProChart key={`one-${epoch}`} symbol={symbol} theme={theme === "light" ? "light" : "dark"} embedded snaps={snaps} fillH={wide ? fillH : null}
              slim={dock} toolsBottom={wide} />
          </div>
        ) : (
          <div ref={gridRef} className={`troom-grid g${layoutN}`} data-role="troom-grid"
            style={{ ["--fa" as string]: `${sz.a}fr`, ["--fb" as string]: `${1 - sz.a}fr` } as React.CSSProperties}>
            {Array.from({ length: layoutN }, (_, k) => {
              const ps = paneSym(k);
              return (
                <div key={k} className={"troom-pane" + (k === active ? " on" : "")} data-role="troom-pane" data-k={k} data-symbol={ps}
                  onPointerDownCapture={() => { if (k !== active) setActive(k); }}>
                  {paneHead(k, ps, k === 0 || !!panes[k])}
                  <ProChart key={`${k}-${epoch}`} symbol={ps} theme={theme === "light" ? "light" : "dark"} slot={k} mini embedded share={shareOf(k)}
                    fit={{ top: wide ? wideTop : 250, head: 34 }} snaps={snaps} />
                </div>
              );
            })}
            <PaneSplitters grid={gridRef} n={layoutN} a={sz.a} b={sz.b} onChange={setSize} onCommit={() => { saveSizes(); fitTries.current = 0; }} onReset={() => { resetSize(); fitTries.current = 0; }} />
          </div>
        )}
        {sheet && <StockSheet symbol={sheet} onClose={() => setSheet(null)} />}
        {chainFor && (
          <OptionChain underlying={chainFor} onClose={() => setChainFor(null)}
            onPick={c => { setChainFor(null); pick(c); }}
            onAdd={owner && gid != null && group ? (c, name) => add.mutate({ s: c, name }) : undefined} />
        )}
      </section>
    </div>
  );
}
