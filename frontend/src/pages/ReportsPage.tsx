import { PageHead } from "../components/common/Seg";
import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { reportsApi, portfoliosApi } from "../services/api";
import PortfolioScopeBadge from "../components/common/PortfolioScopeBadge";
import { FileText, FilePlus, Eye, Trash2, Download } from "lucide-react";
import { useT } from "../i18n";
import { useAuthStore } from "../store/authStore";
import ReportDocument from "../components/reports/ReportDocument";
import ReportViewer from "../components/reports/ReportViewer";

// الكمبيوتر: صفّ متسلسل (أسبوعي ← شهري ← ربع سنوي ← سنوي).
const TYPES = [
  { key: "WEEKLY",    label: "أسبوعي" },
  { key: "MONTHLY",   label: "شهري" },
  { key: "QUARTERLY", label: "ربع سنوي" },
  { key: "ANNUAL",    label: "سنوي" },
];
// الجوال: شبكة 2×2 (RTL) — يمينًا أسبوعي فوق شهري، يسارًا ربع سنوي فوق سنوي.
const TYPES_MOBILE = [
  { key: "WEEKLY",    label: "أسبوعي" },
  { key: "QUARTERLY", label: "ربع سنوي" },
  { key: "MONTHLY",   label: "شهري" },
  { key: "ANNUAL",    label: "سنوي" },
];

/* ══ نوعُ التقرير بالعربية، وتاريخٌ بصيغةٍ واحدةٍ في التطبيق ══ (D333)
   كان الأرشيفُ يعرض `WEEKLY` و`MONTHLY` نصّاً إنجليزياً في شاشةٍ عربيةٍ
   كاملة — والخادمُ يملك الترجمةَ ويستعملها في سطر الفترة وحدَه. وكان
   التاريخُ `en-GB` (‏16/09/2026) في القائمة و`ar-EG…nu-latn` في الورقة:
   قيمةٌ واحدةٌ بصيغتين في الميزة نفسِها. فصارت الترجمةُ والصيغةُ واحدة. */
const TYPE_AR: Record<string, string> = {
  DAILY: "يومي", WEEKLY: "أسبوعي", MONTHLY: "شهري",
  QUARTERLY: "ربع سنوي", ANNUAL: "سنوي",
};
const typeAr = (t?: string | null) => TYPE_AR[String(t || "").toUpperCase()] || t || "—";
const dateAr = (v?: string | null) => {
  if (!v) return "—";
  const d = new Date(v);
  return isNaN(d.getTime()) ? "—"
    : d.toLocaleDateString("ar-EG-u-ca-gregory-nu-latn");
};

function ReportModal({ id, autoDownload = false, onClose }: { id: number; autoDownload?: boolean; onClose: () => void }) {
  const { data } = useQuery({ queryKey: ["report", id], queryFn: () => reportsApi.get(id).then(r => r.data.data) });
  return (
    <ReportViewer data={data} title={`تقرير ${data?.period || ""}`} filename={`تقرير-${data?.period || id}.png`}
      autoDownload={autoDownload} onClose={onClose} render={ref => <ReportDocument ref={ref} data={data} />} />
  );
}

export default function ReportsPage() {
  const t = useT();
  const qc = useQueryClient();
  const { isOwner } = useAuthStore();
  const [viewId, setViewId] = useState<number | null>(null);
  const [downloadId, setDownloadId] = useState<number | null>(null);
  const { data: reports = [] } = useQuery({
    queryKey: ["reports"],
    queryFn: () => reportsApi.list().then(r => (Array.isArray(r.data.data) ? r.data.data : [])),
  });
  /* ══ وتعذُّرٌ يُعلَن لا يُبتلع ══ (D333)
     كان الزرُّ يُضغَط فيرجع بلا تقرير وبلا كلمة: لا `onError` في الإنشاء
     ولا في الحذف. فعطبُ الخادم يبدو للمالك «زرّاً لا يعمل» — وهو صنفُ
     الصمت الذي أُسجّله في كل مرّة. */
  const [failure, setFailure] = useState<string | null>(null);
  const why = (e: any) =>
    String(e?.response?.data?.detail || e?.response?.data?.message
           || e?.message || e).slice(0, 160);
  const genMutation = useMutation({
    mutationFn: (type: string) => reportsApi.generate(type).then(r => r.data),
    onSuccess: (r: any) => {
      setFailure(null);
      qc.invalidateQueries({ queryKey: ["reports"] });
      if (r?.data?.id) setViewId(r.data.id);
      else setFailure("أُنشئ التقريرُ ولم يُعَد معرِّفُه — افتحه من الأرشيف.");
    },
    onError: (e: any) => setFailure(`تعذّر إنشاءُ التقرير: ${why(e)}`),
  });
  const delMutation = useMutation({
    mutationFn: (id: number) => reportsApi.remove(id).then(r => r.data),
    onSuccess: () => { setFailure(null); qc.invalidateQueries({ queryKey: ["reports"] }); },
    onError: (e: any) => setFailure(`تعذّر حذفُ التقرير: ${why(e)}`),
  });

  return (
    <div className="space-y-5 fade-in">
      <PageHead title={t("reports.title")}><PortfolioScopeBadge /></PageHead>

      {/* Generate card — the button the report is created from */}
      {isOwner && (
      <div className="card">
        <h2 className="card-title mb-3">إنشاء تقرير جديد</h2>
        {/* Mobile: 2×2 grid (two right, two left) to fill the space nicely;
            desktop: wrap row. */}
        {/* الجوال: شبكة 2×2 · الكمبيوتر: صفّ متسلسل */}
        <div className="grid grid-cols-2 gap-2.5 sm:hidden">
          {TYPES_MOBILE.map(item => (
            <button key={item.key} className="rp-new" disabled={genMutation.isPending}
              onClick={() => genMutation.mutate(item.key)}>
              <FilePlus size={18} /> <span>تقرير {item.label}</span>
            </button>
          ))}
        </div>
        <div className="hidden sm:grid grid-cols-4 gap-2.5">
          {TYPES.map(item => (
            <button key={item.key} className="rp-new" disabled={genMutation.isPending}
              onClick={() => genMutation.mutate(item.key)}>
              <FilePlus size={18} /> <span>تقرير {item.label}</span>
            </button>
          ))}
        </div>
        {genMutation.isPending && <p className="text-[12.5px] text-[var(--ink-muted)] mt-2">جارٍ إنشاء التقرير...</p>}
        {failure && (
          <p className="text-[12.5px] mt-2" style={{ color: "var(--neg-ink)" }}>{failure}</p>
        )}
      </div>
      )}

      <div className="card !p-0">
        <div className="px-4 pt-4 pb-2 md:px-5"><h2 className="card-title">أرشيف التقارير</h2></div>
        {reports.length === 0 ? (
          <div className="empty-n"><FileText size={28} /> لا توجد تقارير حالياً.</div>
        ) : (
          <>
            {/* Mobile: one clear card per report — no horizontal scroll. */}
            <div className="md:hidden px-4 pb-3">
              {reports.map((r: any) => (
                <div key={r.id} className="row-l">
                  <div className="flex items-baseline justify-between gap-2 mb-3">
                    <b className="text-[15px] font-extrabold text-[var(--ink)]">{r.period ?? typeAr(r.type)}</b>
                    <span className="shrink-0 text-[13px] text-[var(--ink-muted)]">{dateAr(r.generated_at)}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button onClick={() => setViewId(r.id)} className="btn-ghost flex-1 justify-center !py-2 text-[12.5px]">
                      <Eye size={14} /> عرض
                    </button>
                    <button onClick={() => setDownloadId(r.id)} className="btn-ghost flex-1 justify-center !py-2 text-[12.5px]">
                      <Download size={14} /> تحميل
                    </button>
                    {isOwner && (
                      <button onClick={() => {
                        /* التقرير لقطةُ لحظةٍ بأسعارها وأرقامها؛ إعادة إنشائه
                           تُنتج تقريراً آخر لا نفسه. فحذفه فقدانٌ دائم. */
                        if (confirm(`حذف تقرير «${r.period ?? r.type}» نهائياً؟ لا يمكن استعادته — وإعادة الإنشاء تُنتج تقريراً بأرقام اليوم لا بأرقامه.`)) delMutation.mutate(r.id);
                      }} disabled={delMutation.isPending}
                        className="btn-ghost !px-3 !py-2 text-[var(--neg-ink)] hover:!text-[var(--neg-ink)]">
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {/* Desktop: compact table. */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-[var(--hairline)]">
                    <th className="th text-start">النوع</th>
                    <th className="th text-start">الفترة</th>
                    <th className="th text-start">تاريخ الإنشاء</th>
                    <th className="th text-start">الإجراءات</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map((r: any) => (
                    <tr key={r.id} className="hover:bg-[var(--field)] transition-colors">
                      <td className="td"><span className="tag-b">{typeAr(r.type)}</span></td>
                      <td className="td text-[var(--ink-muted)]">{r.period ?? "—"}</td>
                      <td className="td text-[var(--ink-muted)]">{dateAr(r.generated_at)}</td>
                      <td className="td">
                        <div className="flex items-center gap-1">
                          <button onClick={() => setViewId(r.id)} title="عرض" className="p-1.5 rounded-lg text-[var(--ink-muted)] hover:text-[var(--brand-ink)] transition-all">
                            <Eye size={15} />
                          </button>
                          <button onClick={() => setDownloadId(r.id)} title="تحميل صورة" className="p-1.5 rounded-lg text-[var(--ink-muted)] hover:text-[var(--pos-ink)] transition-all">
                            <Download size={15} />
                          </button>
                          {isOwner && (
                            <button onClick={() => {
                              /* نفس تأكيد بطاقة الجوّال — وهذا جدولُ الكمبيوتر. */
                              if (confirm(`حذف تقرير «${r.period ?? r.type}» نهائياً؟ لا يمكن استعادته — وإعادة الإنشاء تُنتج تقريراً بأرقام اليوم لا بأرقامه.`)) delMutation.mutate(r.id);
                            }} title="حذف" disabled={delMutation.isPending} className="p-1.5 rounded-lg text-[var(--ink-muted)] hover:text-[var(--neg-ink)] transition-all">
                              <Trash2 size={15} />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {viewId != null && <ReportModal id={viewId} onClose={() => setViewId(null)} />}
      {downloadId != null && <ReportModal id={downloadId} autoDownload onClose={() => setDownloadId(null)} />}
    </div>
  );
}
