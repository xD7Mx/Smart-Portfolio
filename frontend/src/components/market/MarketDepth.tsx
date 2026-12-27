/* عمقُ السوق — أفضلُ طلبٍ وعرضٍ بكمّيتيهما (D272 · D292).
 *
 * ══ لا حاشيةَ على الشاشة ══
 * كان في الترويسة وسمٌ («مستوى 1 · تداول» / «آخر إغلاق») وفي الأسفل
 * جملةٌ تشرح أن المستوى واحدٌ ولماذا. وقال المالك — وقد قالها قبلاً —
 * «لا فوت نوت ولا هيد نوت لكلّ ميزة». والتطبيقُ سجلٌّ رسميّ: الرقمُ
 * يُعرض ولا يُعتذَر عنه ولا يُشرَح. فبقي الطلبُ والعرضُ والكفّتان
 * والفارقُ وعددُ الصفقات — أرقامٌ وحدَها. والشرحُ مكانُه هذا التعليق.
 */
import { useQuery } from "@tanstack/react-query";

import { marketApi } from "../../services/api";
import FlashPrice from "../common/FlashPrice";
import { useLiveQuote, useLiveStreamOn } from "../../hooks/useLivePrices";

const fmt = (n: number, d = 2) =>
  n.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const qty = (n: number) => n.toLocaleString("en-US", { maximumFractionDigits: 0 });

type Level = { price: number; quantity: number };

export default function MarketDepth({ symbol }: { symbol: string }) {
  /* العمقُ يُسأل، والسعرُ يُدفَع: الطرفان (طلبٌ وعرض) في مسار العمق،
     والسعرُ الأخيرُ من المجرى — فيتحرّك بلا انتظار (D290). And while the
     stream is on, the poll slows down: لا سؤالَ عمّا يُدفَع. */
  const streamOn = useLiveStreamOn();
  const { data } = useQuery({
    queryKey: ["depth", symbol],
    queryFn: () => marketApi.depth(symbol).then(r => r.data.data),
    refetchInterval: streamOn ? 15_000 : 5_000,
    staleTime: 2_000,
  });

  const bids: Level[] = data?.bids ?? [];
  const asks: Level[] = data?.asks ?? [];
  const total = (bids[0]?.quantity ?? 0) + (asks[0]?.quantity ?? 0);
  const bidShare = total > 0 ? ((bids[0]?.quantity ?? 0) / total) * 100 : null;

  return (
    <div className="card">
      <h2 className="card-title mb-3">عمق السوق</h2>

      {!data?.available ? (
        <p className="empty-n">غير متوفّر الآن.</p>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2">
            <Side label="عرض (بيع)" level={asks[0]} tone="neg" />
            <Side label="طلب (شراء)" level={bids[0]} tone="pos" />
          </div>

          {bidShare != null && (
            /* شريطُ الكفّتين: الكمّيتان نسبةً إلى مجموعهما — شكلٌ يُقرأ
               قبل الرقم، وهو ما يفعله تطبيق التداول. */
            <div className="breadth mt-3"
                 dir="rtl" aria-hidden>
              <i style={{ width: `${bidShare}%`, background: "var(--pos-ink)" }} />
              <i style={{ width: `${100 - bidShare}%`, background: "var(--neg-ink)" }} />
            </div>
          )}

          <div className="mt-3 flex items-center justify-between gap-2 text-[13px] text-[var(--ink-muted)]">
            {data.spread != null && (
              <span className="tabular-nums">الفارق {fmt(data.spread)} ﷼</span>
            )}
            {data.trades != null && (
              <span className="tabular-nums">{qty(data.trades)} صفقة</span>
            )}
          </div>
        </>
      )}
    </div>
  );
}

function Side({ label, level, tone }: { label: string; level?: Level; tone: "pos" | "neg" }) {
  const ink = tone === "pos" ? "var(--pos-ink)" : "var(--neg-ink)";
  return (
    <div>
      <div className="text-[13px] font-semibold text-[var(--ink-muted)]">{label}</div>
      {level ? (
        <>
          <FlashPrice value={level.price}
                      className="block text-[21px] font-black tabular-nums"
                      style={{ color: ink }}>
            {fmt(level.price)}
          </FlashPrice>
          <div className="text-[13px] text-[var(--ink-muted)] tabular-nums">
            {qty(level.quantity)} سهم
          </div>
        </>
      ) : (
        /* الجهلُ ليس صفراً: طرفٌ بلا سعرٍ يُقال «—» ولا يُرسَم رقماً. */
        <span className="text-[15px] font-bold text-[var(--ink-muted)]">—</span>
      )}
    </div>
  );
}
