import React from "react";
import { Pencil, ShoppingCart, SlidersHorizontal, Trash2, TrendingDown, TrendingUp } from "lucide-react";
import { lookupCompany } from "../../data/saudiCompanies";
import CompanyLogo from "../common/CompanyLogo";
import { ShariaBadge } from "../common/UI";
import LivePrice, { LiveValue } from "../common/LivePrice";

/* ══ ‏D1190 صفُّ الحيازة على الجوال ══ (المالك 2026-12-27: «كان أسلوب HTML البدائي والبطاقات طاغية… أريده احترافياً بهويّةٍ موحّدة»)
   كان خمسَ خاناتٍ بتسمياتٍ ‎10px‎ حول مربّعٍ مُؤطَّر، وتحتها خطٌّ وأزرار. فصار: الشركةُ يميناً وسعرُ لحظتها يساراً،
   ثمّ أرقامُها في شبكةٍ واحدةٍ بلا إطار، ثمّ أزرارُها. والبنيةُ ثابتةٌ في كلّ الصفوف: الغائبُ «—» في موضعه لا حذفَ خانة. */
const fmt = (n: number) => (n ?? 0).toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
const fmt2 = (n: number) => (n ?? 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

type Cols = Record<string, boolean>;
export type HoldingActions = { trade: () => void; shares: () => void; edit: () => void; remove: () => void };

export function RowActions({ on, name }: { on: HoldingActions; name?: string }) {
  return (
    <div className="row-acts">
      <button type="button" onClick={on.trade} title="شراء/بيع" aria-label={name ? `شراء أو بيع ${name}` : undefined}><ShoppingCart size={16} /></button>
      <button type="button" onClick={on.shares} title="تعديل الأسهم/التكلفة" aria-label={name ? `تعديل أسهم ${name} وتكلفتها` : undefined}><SlidersHorizontal size={16} /></button>
      <button type="button" onClick={on.edit} title="تعديل" aria-label={name ? `تعديل ${name}` : undefined}><Pencil size={16} /></button>
      <button type="button" onClick={on.remove} title="حذف" aria-label={name ? `حذف ${name}` : undefined} data-t="down"><Trash2 size={16} /></button>
    </div>
  );
}

export function FxLegacy() {
  return (
    <span className="tag-a" data-role="hold-fx-legacy"
      title="عملياتٌ بالدولار سُجّلت قبل دعم العملة بلا سعر صرف، فأرقامُها كما سُجّلت — أكمِل سعرَ صرف كلٍّ منها من «تحرير» العملية في صفحة الشركة">سعرُ الصرف ناقص</span>
  );
}

export default function HoldingRow({ h, cols, usd, drag, onOpen, actions }: {
  h: any; cols: Cols; usd: boolean; drag: any; onOpen: () => void; actions?: HoldingActions;
}) {
  const cost = h.total_cost || 0, pnl = (h.current_value || 0) - cost, pct = cost ? pnl / cost * 100 : 0;
  const avg = usd && h.average_cost_native != null ? "$" + fmt2(h.average_cost_native) : fmt2(h.total_shares ? cost / h.total_shares : 0);
  const paid = h.total_dividends_received || 0, paidPct = cost ? paid / cost * 100 : 0;
  const name = lookupCompany(h.company?.symbol)?.name_ar || h.company?.name_ar || h.company?.name;
  /* لونُ السعر من تغيّر اليوم لا من الربح الكلّيّ؛ والتعادلُ وغيابُ القياس بلا لون */
  const c: number | null = h.change_pct ?? null, day = !c ? undefined : c > 0 ? "up" : "down";
  return (
    <article className="hc" data-role="hold-card" data-n={cols.dividends ? 3 : 2} {...drag}>
      <button type="button" className="hc-co" onClick={onOpen}>
        <CompanyLogo symbol={h.company?.symbol} color={h.company?.color} size={42} logoUrl={h.company?.logo_url} />
        <span>
          <b>{name}</b>
          <small><i dir="ltr">{h.company?.symbol}</i>{cols.sector && h.company?.sector && <> · {h.company.sector}</>} <ShariaBadge status={h.company?.sharia_status} size={14} /></small>
          {h.fx_legacy && <FxLegacy />}
        </span>
      </button>
      {cols.lastPrice && (
        <div className="hc-px" data-day={day}>
          <small>{usd ? "آخر سعر $" : "آخر سعر"}</small>
          <LivePrice symbol={h.company?.symbol || h.symbol} fallback={h.last_price} className="hold-price-val" />
          <span className="hold-price-chg" dir="ltr">{c == null ? "—" : (c > 0 ? "+" : "") + c.toFixed(2) + "%"}
            {day === "up" ? <TrendingUp size={12} /> : day === "down" ? <TrendingDown size={12} /> : null}</span>
        </div>
      )}
      <dl className="hc-g">
        {cols.marketValue && <div><dt>القيمة السوقية</dt><dd><LiveValue symbol={h.company?.symbol || h.symbol} fx={usd ? Number(h.fx_rate) || 1 : 1} shares={h.total_shares} fallback={h.current_value} /></dd></div>}
        {cols.pnl && <div data-k="pnl"><dt>الربح غير المحقّق</dt><dd data-t={pnl >= 0 ? "up" : "down"}><span dir="ltr">{pnl >= 0 ? "+" : ""}{fmt(pnl)}</span> <em dir="ltr">{pct.toFixed(2)}%</em></dd></div>}
        {cols.shares && <div data-w="s"><dt>عدد الأسهم</dt><dd><span dir="ltr">{h.total_shares?.toLocaleString("en-US") ?? "—"}</span></dd></div>}
        {cols.avgCost && <div data-w="s"><dt>متوسط التكلفة</dt><dd><span dir="ltr">{avg}</span></dd></div>}
        {cols.dividends && <div data-w="s"><dt>عائد التوزيعات</dt><dd data-t={paid > 0 ? "up" : undefined}>{paid > 0 ? <><span dir="ltr">+{fmt(paid)}</span> <em dir="ltr">{paidPct.toFixed(2)}%</em></> : "—"}</dd></div>}
      </dl>
      {actions && <RowActions on={actions} name={name} />}
    </article>
  );
}
