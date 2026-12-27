import React from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { notificationsApi } from "../services/api";
import { Bell, Check, Trash2, CheckCheck, Eraser } from "lucide-react";
import { useT } from "../i18n";
import CompanyLogo from "../components/common/CompanyLogo";
import Logo from "../components/common/Logo";
import { PageHead } from "../components/common/Seg";
import { useAuthStore } from "../store/authStore";

// Portfolio/market notifications embed the real Tadawul symbol in
// parentheses, e.g. "مركزك في سابك (2010) رابح…" — extract it (never
// guessed) so the bell can show that company's real logo.
function extractSymbol(n: any): string | null {
  const m = /\((\d{4})\)/.exec(`${n.title || ""} ${n.message || ""}`);
  return m ? m[1] : null;
}

const READ_CAP = 20;

export default function NotificationsPage() {
  const t = useT();
  const qc = useQueryClient();
  const { isOwner } = useAuthStore();
  const { data: notifs = [] } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => notificationsApi.list().then(r => (Array.isArray(r.data.data) ? r.data.data : [])),
  });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["notifications"] });
  const readMutation    = useMutation({ mutationFn: notificationsApi.read,       onSuccess: invalidate });
  const deleteMutation  = useMutation({ mutationFn: notificationsApi.delete,     onSuccess: invalidate });
  const readAllMutation = useMutation({ mutationFn: notificationsApi.readAll,    onSuccess: invalidate });
  const delReadMutation = useMutation({ mutationFn: notificationsApi.deleteRead, onSuccess: invalidate });
  const delAllMutation  = useMutation({ mutationFn: notificationsApi.deleteAll,  onSuccess: invalidate });

  const unread  = notifs.filter((n: any) => n.status === "UNREAD");
  const allRead = notifs.filter((n: any) => n.status !== "UNREAD");
  const busy = readAllMutation.isPending || delReadMutation.isPending || delAllMutation.isPending;

  /* الأولويّةُ كلمةٌ ملوّنة: تُقرأ ولا يُعتمد على اللون وحده */
  const PRI: any = { CRITICAL: ["عاجل", "var(--neg-ink)"], HIGH: ["مهم", "var(--warn-ink)"], MEDIUM: ["متابعة", "var(--brand-ink)"], LOW: ["معلومة", "var(--info-ink)"] };
  const when = (d: string) => d ? new Date(d).toLocaleString("ar-SA-u-ca-gregory-nu-latn", { weekday: "long", day: "numeric", month: "long", hour: "numeric", minute: "2-digit" }) : "غير متوفّر";
  const face = (n: any) => { const s = extractSymbol(n); return s ? <CompanyLogo symbol={s} size={38} /> : <Logo size={38} />; };

  return (
    <div className="space-y-4 fade-in">
      <PageHead title={t("notif.title")}>
        {isOwner && notifs.length > 0 && (
          <button type="button" className="ico-b" title="حذف الكل" aria-label="حذف الكل" disabled={busy}
            onClick={() => { if (window.confirm("حذف جميع الإشعارات؟ لا يمكن التراجع.")) delAllMutation.mutate(); }}><Trash2 size={18} /></button>
        )}
      </PageHead>

      <section className="card">
        <header className="card-h"><h2 className="card-title">{t("notif.unread")} {unread.length > 0 && <b className="h-n">{unread.length}</b>}</h2>
          {isOwner && unread.length > 0 && <button type="button" className="link-b" onClick={() => readAllMutation.mutate()} disabled={busy}><CheckCheck size={16} /> قراءة الكل</button>}</header>
        {unread.length === 0 ? <div className="empty-n"><Bell size={24} /> {t("notif.empty")}</div> : (
          <div>
            {unread.map((n: any) => { const [word, ink] = PRI[n.priority] || ["إشعار", "var(--ink-muted)"]; return (
              <article key={n.id} className="row-l nt">
                {face(n)}
                <div>
                  <h3>{n.title}</h3>
                  <p>{n.message}</p>
                  <small><b style={{ color: ink }}>{word}</b><time>{when(n.created_at)}</time></small>
                </div>
                {isOwner && (
                  <span className="row-acts">
                    <button type="button" className="ico-b" onClick={() => readMutation.mutate(n.id)} disabled={readMutation.isPending} title="تعليم كمقروء" aria-label="تعليم كمقروء"><Check size={17} /></button>
                    <button type="button" className="ico-b" onClick={() => deleteMutation.mutate(n.id)} disabled={deleteMutation.isPending} title="حذف" aria-label="حذف"><Trash2 size={16} /></button>
                  </span>
                )}
              </article>
            ); })}
          </div>
        )}
      </section>

      {allRead.length > 0 && (
        <section className="card">
          <header className="card-h"><h2 className="card-title">{t("notif.read")}</h2>
            {isOwner && <button type="button" className="link-b" onClick={() => delReadMutation.mutate()} disabled={busy}><Eraser size={16} /> حذف المقروءة</button>}</header>
          <div>
            {allRead.slice(0, READ_CAP).map((n: any) => (
              <article key={n.id} className="row-l nt nt-read">
                {face(n)}
                <div><h3>{n.title}</h3><small><time>{when(n.created_at)}</time></small></div>
                {isOwner && <span className="row-acts"><button type="button" className="ico-b" onClick={() => deleteMutation.mutate(n.id)} disabled={deleteMutation.isPending} title="حذف" aria-label="حذف"><Trash2 size={16} /></button></span>}
              </article>
            ))}
          </div>
          {/* القصّ كان صامتاً: من له خمسون تنبيهاً مقروءاً يرى عشرين ويظنّ أن الباقي حُذف. العدد يُذكر صراحةً. */}
          {allRead.length > READ_CAP && (
            <p className="m-0 pt-3 text-[13px] text-[var(--ink-muted)] text-center">عُرض أحدث {READ_CAP} من {allRead.length.toLocaleString("en-US")} تنبيهاً مقروءاً</p>
          )}
        </section>
      )}
    </div>
  );
}
