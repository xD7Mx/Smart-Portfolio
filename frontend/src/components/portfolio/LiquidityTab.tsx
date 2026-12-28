/* ══ إدارة السيولة — أوامرُ شراءٍ آليّة ══ (بأمر المالك 2026-11-14 · D731)

   «ما عجبني التصميم الحالي، عيد التصميم… أبغاها أوتوماتيكية: هو يعرف الشركات في الحيازات وأوزانها المستهدفة،
   ويعرف كم الرصيد… بالإمكان تخصيص بعض الأشياء، لكن أوامر الشراء يفترض أنها أوتوماتيكية».

   كانت خطّةً تُكتب باليد: قيمةُ دفعة، ونسبةٌ لكلّ شركة، وخمسةُ مربّعاتٍ تؤشَّر، ثمّ بطاقةُ أوامر بعدد دفعاتٍ يُكتب.
   فصارت تُشتقّ: الأوامرُ من حاجة كلّ شركةٍ إلى هدفها (‏allocMath.buildOrders) على الرصيد الحاضر، والتخصيصُ أربعة:
   الميزانية (كلُّ السيولة · مبلغ · دفعةٌ من N)، والسعر (آخر إغلاقٍ حتى يُكتب غيرُه)، واستبعادُ شركة، والعمولة.
   والتخصيصُ تفضيلُ جهازٍ لا بيانُ محفظة: يُحفظ هنا ولا يمسّ رقماً في الخادم. والتنفيذُ يُسجَّل من الأمر نفسِه
   في نافذة المعاملة (العددُ والسعرُ معبّآن) فيُقسَم تمويلُه آليّاً هناك (‏D730). */
import Seg from "../common/Seg";
import { Link } from "react-router-dom";
import React, { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Copy, Check, RotateCcw, EyeOff, Eye, PenLine, Scale } from "lucide-react";
import { allocationApi } from "../../services/api";
import { NumInput } from "../common/UI";
import CompanyLogo from "../common/CompanyLogo";
import LivePrice, { useLivePriceValue } from "../common/LivePrice";
import { buildOrders, repriceRows, priceOverride } from "../../lib/allocMath";

const n0 = (n: number | null | undefined) =>
  n == null || !isFinite(Number(n)) ? "—" : Number(n).toLocaleString("en-US", { maximumFractionDigits: 0 });
const n2 = (n: number | null | undefined) =>
  n == null || !isFinite(Number(n)) ? "—" : Number(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

type Mode = "all" | "amount" | "tranches";
type Prefs = { mode: Mode; amount: string; n: number; fee: string; excluded: number[] };
const KEY = "sp.liq.v2";
const DEF: Prefs = { mode: "all", amount: "", n: 2, fee: "0", excluded: [] };
const loadPrefs = (): Prefs => {
  try { return { ...DEF, ...(JSON.parse(localStorage.getItem(KEY) || "{}") || {}) }; } catch { return DEF; }
};
const latin = (v: string) => v.replace(/[٠-٩]/g, d => String(d.charCodeAt(0) - 0x0660))
  .replace(/[۰-۹]/g, d => String(d.charCodeAt(0) - 0x06F0)).replace(/[٫,]/g, ".").replace(/[^\d.]/g, "");

export default function LiquidityTab({ onRecord }: {
  onRecord?: (company: { id: number; name_ar: string; symbol: string }, shares: number, price: number) => void;
}) {
  const { data: alloc, isLoading, isError } = useQuery({
    queryKey: ["allocation"],
    queryFn: () => allocationApi.get().then(r => r.data.data),
  });
  const [prefs, setPrefs] = useState<Prefs>(loadPrefs);
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch { /* وضعُ التصفّح الخاصّ */ } }, [prefs]);
  const set = (p: Partial<Prefs>) => setPrefs(s => ({ ...s, ...p }));
  const [prices, setPrices] = useState<Record<number, string>>({});
  const [copied, setCopied] = useState(false);

  const cash = Number(alloc?.available_cash) || 0;
  const pool = Number(alloc?.reinvestment_pool) || 0;
  const priced = useMemo(() => repriceRows<any>(alloc?.items ?? [], prices, Number(alloc?.investable) || 0),
                         [alloc, prices]);
  const excluded = useMemo(() => new Set(prefs.excluded), [prefs.excluded]);
  const amountNum = Number(prefs.amount) || 0;
  /* ‏D847 (المالك 2026-11-30: «الدفعات: يقسم الإجماليَّ على 5 أو 4 أو 3 أو 2 أو كلّها — حسبتها بالحاسبة فطلع الرقمُ أقلَّ بكثير»):
     كانت الدفعةُ السيولةَ كلَّها مقسومةً على N، والإجماليُّ الذي يُوظَّف فعلاً (ما تحتاجه الشركاتُ لتبلغ أوزانها) أقلُّ منها — فالدفعةُ
     الآن إجماليُّ الخطّة كاملةً (ما تُوظّفه «كل السيولة») مقسوماً على N */
  const fullPlan = useMemo(() => buildOrders(priced.rows, { investable: priced.investable, budget: cash,
    feePct: Number(prefs.fee) || 0, excluded }), [priced, cash, prefs.fee, excluded]);
  const planTotal = fullPlan.spent + fullPlan.fees;
  const budget = prefs.mode === "all" ? cash
    : prefs.mode === "amount" ? Math.min(cash, amountNum)
    : planTotal / Math.max(1, prefs.n);
  const plan = useMemo(() => buildOrders(priced.rows, { investable: priced.investable, budget,
    feePct: Number(prefs.fee) || 0, excluded }), [priced, budget, prefs.fee, excluded]);
  const byId = new Map(plan.orders.map(o => [o.company_id, o]));
  const rows = priced.rows.filter((r: any) => Number(r.target_weight) > 0);
  const active = plan.orders.filter(o => o.shares > 0);

  const copy = async () => {
    const lines = rows.map((r: any) => {
      const o = byId.get(r.company_id);
      return o && o.shares > 0 ? `شراء ${o.shares.toLocaleString("en-US")} سهم ${r.symbol} ${r.name} بسعر ${n2(o.px)} = ${n2(o.cost)}` : null;
    }).filter(Boolean);
    try { await navigator.clipboard.writeText(lines.join("\n")); setCopied(true); setTimeout(() => setCopied(false), 1600); } catch { /* لا حافظة */ }
  };
  const pxField = (r: any) => (
    <span className="inline-flex items-center gap-0.5">
      <input data-role="liq-price" className={"input tabular-nums text-center" + (r.repriced ? " alloc-px-on" : "")}
        style={{ width: 74, padding: "5px 6px" }} type="text" inputMode="decimal" lang="en" dir="ltr"
        aria-label={`سعر ${r.name}`} title={r.repriced ? `سعرٌ مكتوب · آخر إغلاق ${Number(r.last_price)}` : "آخر إغلاق — اكتب سعرَ أمرك"}
        value={prices[r.company_id] ?? (Number(r.last_price) > 0 ? String(Number(r.last_price)) : "")}
        onChange={e => setPrices(s => ({ ...s, [r.company_id]: latin(e.target.value) }))}
        onBlur={() => setPrices(s => { if (priceOverride(s[r.company_id]) != null) return s; const o = { ...s }; delete o[r.company_id]; return o; })}
        onKeyDown={e => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} />
      {r.repriced && (
        <button type="button" className="alloc-px-reset" title={`عودة إلى آخر إغلاق ${Number(r.last_price)}`} aria-label="عودة إلى آخر إغلاق"
          onClick={() => setPrices(s => { const o = { ...s }; delete o[r.company_id]; return o; })}><RotateCcw size={13} /></button>
      )}
    </span>
  );

  if (isLoading) return <div className="card"><div className="h-40 skeleton rounded-xl" /></div>;
  if (isError || !alloc) return <div className="card text-sm text-[var(--neg-ink)]">تعذّر جلبُ الحيازات والرصيد.</div>;

  const toggle = (id: number) => set({ excluded: excluded.has(id) ? prefs.excluded.filter(x => x !== id) : [...prefs.excluded, id] });
  const scale = Math.max(1, ...rows.map((r: any) => Math.max(Number(r.current_weight) || 0, Number(r.target_weight) || 0,
                                                          byId.get(r.company_id)?.weightAfter || 0)));

  const now = plan.spent + plan.fees, rest = Math.max(0, cash - now), nowPct = cash > 0 ? Math.min(100, now / cash * 100) : 0;

  return (
    <div className="lm" data-role="liq">
      {/* المحصّلةُ أوّلاً: ما يُوظَّف الآن من المتاح، وما يبقى */}
      <section className="hero" data-role="liq-stats">
        <header className="hero-h">
          <h2>إدارة السيولة</h2>
          <div className="hero-a">
            {priced.count > 0 && (
              <button type="button" className="hero-b hero-t" onClick={() => setPrices({})}
                title="أسعارٌ مكتوبةٌ بدل آخر إغلاق — اضغط للعودة إليه">بسعرٍ مكتوب <span dir="ltr">{priced.count}</span> <RotateCcw size={13} /></button>
            )}
            <button type="button" className="hero-b" data-role="liq-copy" disabled={!active.length} onClick={copy}
              title="نسخ الأوامر" aria-label="نسخ الأوامر">{copied ? <Check size={17} /> : <Copy size={17} />}</button>
          </div>
        </header>
        <div>
          <small>تُوظَّف الآن</small>
          <b className="hero-n" dir="ltr">{n0(now)}</b>
        </div>
        <div className="hero-bar" title={`يُوظَّف ${nowPct.toFixed(0)}% من السيولة المتاحة`}><i style={{ width: `${nowPct}%` }} /></div>
        <dl className="hero-s">
          {([["السيولة المتاحة", cash], ["منها إعادة استثمار", pool], ["تبقى نقداً", rest]] as [string, number][]).map(([l, v]) => (
            <div key={l}><dt>{l}</dt><dd><span dir="ltr">{n0(v)}</span></dd></div>
          ))}
        </dl>
      </section>

      {/* التخصيص: الميزانيةُ والعمولة — وما سواهما يُحسب */}
      <section className="card lm-set" data-role="liq-controls">
        <Seg className="seg inline-flex lm-mode" role="tablist" aria-label="الميزانية">
          {([["all", "كل السيولة"], ["amount", "مبلغ"], ["tranches", "دفعات"]] as [Mode, string][]).map(([m, l]) => (
            <button key={m} type="button" role="tab" aria-selected={prefs.mode === m}
              className={"seg-btn" + (prefs.mode === m ? " on" : "")} onClick={() => set({ mode: m })}>{l}</button>
          ))}
        </Seg>
        <label className="lm-fee">
          العمولة %
          <NumInput className="input tabular-nums" style={{ width: 68, padding: "6px 8px" }} value={prefs.fee}
            aria-label="العمولة %" onChange={(v: string) => set({ fee: v })} />
        </label>
        {prefs.mode === "amount" && (
          <div className="lm-more liq-in">
            <NumInput className="input tabular-nums" style={{ width: 140, padding: "7px 10px" }} value={prefs.amount}
              placeholder={n0(cash)} aria-label="المبلغ" onChange={(v: string) => set({ amount: v })} />
            {amountNum > cash && <span style={{ color: "var(--warn-ink)" }}>أكثر من المتاح — يُكتفى بـ<span dir="ltr">{n0(cash)}</span></span>}
          </div>
        )}
        {prefs.mode === "tranches" && (
          <div className="lm-more liq-in">
            <Seg className="seg inline-flex" role="tablist" aria-label="عدد الدفعات">
              {[5, 4, 3, 2].map(k => (
                <button key={k} type="button" role="tab" aria-selected={prefs.n === k} className={"seg-btn" + (prefs.n === k ? " on" : "")}
                  onClick={() => set({ n: k })} data-role="liq-n" data-n={k}>على <span dir="ltr">{k}</span></button>
              ))}
            </Seg>
            {planTotal > 0 && (
              <span data-role="liq-tranche">
                الإجماليّ <b dir="ltr">{n0(planTotal)}</b> ÷ <span dir="ltr">{prefs.n}</span> = الدفعة <b dir="ltr">{n0(planTotal / Math.max(1, prefs.n))}</b>
              </span>
            )}
          </div>
        )}
      </section>

      <section className="card lm-list">
        {!rows.length ? (
          <div className="empty-n"><Scale size={26} /> لا أوزانَ مستهدفة بعد.</div>
        ) : (
          <div data-role="liq-orders">
            {rows.map((r: any, i: number) => {
              const o = byId.get(r.company_id);
              const off = excluded.has(r.company_id);
              const sh = o?.shares || 0, buy = sh > 0 && !off;
              const cw = Number(r.current_weight) || 0, tw = Number(r.target_weight) || 0, aw = o?.weightAfter ?? cw;
              const rq = sh > 0 && o!.px > 0 ? Math.min(sh, Math.floor((Number(r.reinvest_share) || 0) / o!.px + 1e-9)) : 0;
              return (
                <article key={r.company_id} data-role="liq-order" data-off={off ? "1" : undefined} className="lm-row card-rise"
                  style={{ animationDelay: `${Math.min(i, 12) * 26}ms` }}>
                  {/* ‏D847: الشركةُ تفتح صفحتَها */}
                  <Link to={`/portfolio/${r.company_id}`} className="lm-co" data-role="liq-co" aria-label={`افتح صفحة ${r.name}`}>
                    <CompanyLogo symbol={r.symbol} size={38} />
                    <span><b>{r.name}</b><small dir="ltr">{r.symbol}</small></span>
                  </Link>
                  <div className="lm-buy" data-role="liq-shares" data-buy={buy ? "1" : undefined}>
                    <small>{off ? "مستبعدة" : sh > 0 ? "اشترِ" : "عند هدفها"}</small>
                    <b><span dir="ltr">{off ? "—" : n0(sh)}</span>{buy && <em> سهم</em>}</b>
                    <small data-role="liq-amt">{buy ? <span dir="ltr">{n2(o!.cost)}</span> : null}</small>
                  </div>
                  <FairPrices r={r} field={pxField(r)} />
                  {/* الوزنُ: الحاليُّ مملوءٌ، وبعد التنفيذ امتدادُه، والهدفُ علامة — بمقياسٍ واحدٍ للصفوف كلّها */}
                  <div className="lm-w" data-role="liq-bar" title={`الحالي ${cw}% · بعد التنفيذ ${aw.toFixed(2)}% · الهدف ${tw}%`}>
                    <p>
                      <span>الوزن <b dir="ltr">{cw.toFixed(1)}%</b>{buy && <> ← <b data-t="up" dir="ltr">{aw.toFixed(1)}%</b></>}</span>
                      <span>الهدف <b data-t="goal" dir="ltr">{tw}%</b></span>
                    </p>
                    <div className="lm-bar">
                      {buy && <i data-k="after" style={{ width: `${Math.min(100, aw / scale * 100)}%` }} />}
                      <i style={{ width: `${Math.min(100, cw / scale * 100)}%` }} />
                      <u style={{ insetInlineStart: `calc(${Math.min(100, tw / scale * 100)}% - 1.5px)` }} />
                    </div>
                  </div>
                  {rq > 0 && !off && <p className="lm-re">منها <b dir="ltr">{n0(rq)}</b> من إعادة الاستثمار</p>}
                  <div className="lm-acts">
                    {buy && onRecord && (
                      <button type="button" data-role="liq-record" title="سجّل التنفيذ" aria-label={`سجّل تنفيذ ${r.name}`}
                        onClick={() => onRecord({ id: r.company_id, name_ar: r.name, symbol: r.symbol }, sh, o!.px)}><PenLine size={16} /></button>
                    )}
                    <button type="button" data-role="liq-toggle" title={off ? "أعدها إلى الأوامر" : "استبعدها من هذه الأوامر"}
                      aria-label={off ? `أعد ${r.name}` : `استبعد ${r.name}`} onClick={() => toggle(r.company_id)}>
                      {off ? <Eye size={16} /> : <EyeOff size={16} />}
                    </button>
                  </div>
                </article>
              );
            })}
            <div className="lm-total" data-role="liq-total">
              <b>المجموع</b>
              <span><b dir="ltr">{n0(active.reduce((a, o) => a + o.shares, 0))}</b> سهم في <b dir="ltr">{active.length}</b> أمر</span>
              {plan.fees > 0 && <span>العمولة <b dir="ltr">{n2(plan.fees)}</b></span>}
              <strong className="ms-auto"><span dir="ltr">{n2(now)}</span></strong>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

/* ══ السعرُ الحاليّ والتكلفةُ والعادل وسعرُ الأمر ══ (‏D1191 · المالك 2026-12-27: «أضف في بطاقة إدارة السيولة السعر الحالي والسعر العادل»)
   الحاليُّ حيٌّ من المجرى نفسِه الذي يُغذّي الحيازات (وآخرُ إغلاقٍ قبل وصوله)، والعادلُ كما في السوق وصفحة الشركة،
   والفرقُ بينهما من هذين الرقمين الظاهرين — وما لا قيمةَ عادلةَ له يُقال عنه «غير متوفّر». */
const MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"];
function FairPrices({ r, field }: { r: any; field: React.ReactNode }) {
  const px = useLivePriceValue(r.symbol, Number(r.last_price) > 0 ? Number(r.last_price) : null);
  const fair = Number(r.fair_value) > 0 ? Number(r.fair_value) : null;
  const gap = fair && px ? (fair - px) / px * 100 : null;
  // ‏D1202 (المالك 2026-12-27: «إظهار تاريخ السعر العادل ودرجة الثقة به في إدارة السيولة»): القوائمُ التي بُني عليها، والأقدمُ من تسعة أشهرٍ بلون التنبيه
  const b = fair != null ? r.fair_basis : null, mo = b?.asof ? MONTHS[Number(b.asof.slice(5, 7)) - 1] : null;
  return (
    <dl className="lm-px" data-role="liq-px">
      <div><dt>السعر الحالي</dt><dd data-role="liq-now"><LivePrice symbol={r.symbol} fallback={Number(r.last_price) > 0 ? Number(r.last_price) : null} /></dd></div>
      {/* ‏D1206 (المالك 2026-12-28: «أضف سعر التكلفة في بطاقة إدارة السيولة»): رقمُ بطاقة الحيازة نفسُه واسمُه */}
      <div><dt>متوسط التكلفة</dt><dd data-role="liq-cost">{Number(r.average_cost) > 0 ? <span dir="ltr">{n2(Number(r.average_cost))}</span> : <i>غير متوفّر</i>}</dd></div>
      <div><dt>السعر العادل</dt>
        <dd data-role="liq-fair">{fair == null ? <i>غير متوفّر</i> : <><span dir="ltr">{n2(fair)}</span>
          {gap != null && <em data-t={gap >= 0 ? "up" : "down"} dir="ltr">{gap >= 0 ? "+" : ""}{gap.toFixed(1)}%</em>}</>}</dd></div>
      <div><dt>سعر الأمر</dt><dd>{field}</dd></div>
      {b && <div className="lm-src" data-role="liq-basis" data-old={b.old ? "1" : undefined}>
        <dt>{b.old ? "قوائم السعر العادل قديمة:" : "قوائم السعر العادل:"}</dt><dd>{mo ? <>{mo} <span dir="ltr">{b.asof.slice(0, 4)}</span></> : "بلا تاريخ"}</dd>
        {b.conf && <><dt>الثقة:</dt><dd>{b.conf}</dd></>}
      </div>}
    </dl>
  );
}
