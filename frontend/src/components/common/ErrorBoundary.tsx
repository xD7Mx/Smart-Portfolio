import React from "react";
import { AlertTriangle, RefreshCw, RotateCcw } from "lucide-react";

/* ══ ‏D910 حاجزُ الأخطاء (التدقيق F-31) ══
   قِيس في الشفرة: لا حاجزَ للأخطاء في التطبيق كلِّه، فخطأُ رسمٍ في صفحةٍ واحدة — أو ملفُّ صفحةٍ غاب عن الخادم بعد نشر واجهةٍ جديدة
   والتطبيقُ مفتوحٌ على النسخة القديمة — يُطفئ التطبيقَ كلَّه شاشةً بيضاء حتى يُعاد تحميلُه يدوياً (وفحصُ ‏D657 كلَّ خمس دقائق).
   فالحاجزُ حول الصفحة داخل الإطار (الشريطُ والقائمةُ باقيان، ويُصفَّر بالتنقّل لأنّ حاويةَ الصفحة مفتاحُها مسارُها)، وحول التطبيق كلِّه:
     · ملفُّ صفحةٍ غاب (نسخةٌ أحدث نُشرت) ⇐ إعادةُ تحميلٍ واحدةٌ تلقائياً — لا تتكرّر قبل دقيقتين فلا حلقة — ثمّ بطاقةٌ بزرّ «تحديث التطبيق».
     · خطأُ رسمٍ ⇐ بطاقةٌ تقول ما حدث، بزرّ «أعد المحاولة» (يُعيد رسمَ الصفحة) و«تحديث التطبيق».
   والقراءةُ لا تكتب شيئاً — فلا بيانَ يُخترع عن البيانات. */

const CHUNK_RX = /Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module|Unable to preload CSS|Loading chunk [\w-]+ failed|ChunkLoadError/i;
const KEY = "sp_chunk_reload_at";
const GAP_MS = 120_000;

export function isChunkError(e: unknown): boolean {
  const any = e as { message?: unknown; name?: unknown } | null;
  return CHUNK_RX.test(String(any?.message ?? e ?? "")) || any?.name === "ChunkLoadError";
}

/** إعادةُ تحميلٍ واحدةٌ لملفٍّ غاب — لا تتكرّر قبل دقيقتين، وبلا تخزينٍ متاحٍ لا إعادةَ أصلاً (فلا حلقة). ‏true إن أُعيد. */
export function reloadOnce(): boolean {
  try {
    const last = Number(sessionStorage.getItem(KEY) || 0);
    if (Date.now() - last < GAP_MS) return false;
    sessionStorage.setItem(KEY, String(Date.now()));
  } catch {
    return false;
  }
  window.location.reload();
  return true;
}

type Props = { children: React.ReactNode; scope?: "page" | "app" };
type State = { err: Error | null; reloading: boolean };

export default class ErrorBoundary extends React.Component<Props, State> {
  state: State = { err: null, reloading: false };

  static getDerivedStateFromError(err: Error): Partial<State> {
    return { err };
  }

  componentDidCatch(err: Error, info: React.ErrorInfo) {
    console.error("[sp] تعذّر الرسم:", err, info?.componentStack);
    if (isChunkError(err) && reloadOnce()) this.setState({ reloading: true });
  }

  retry = () => this.setState({ err: null, reloading: false });

  render() {
    const { err, reloading } = this.state;
    if (!err) return this.props.children;
    const chunk = isChunkError(err);
    return (
      <div className={"eb card" + (this.props.scope === "app" ? " eb-app" : "")} role="alert" data-role="error-boundary" data-kind={chunk ? "chunk" : "render"}>
        <span className="eb-ic" aria-hidden><AlertTriangle size={18} /></span>
        <div className="eb-body">
          <b className="eb-title">{chunk ? "صدرت نسخةٌ أحدث من التطبيق" : "تعذّر عرضُ هذه الصفحة"}</b>
          <p className="eb-text">{reloading ? "يُحدَّث التطبيق الآن…" : chunk ? "حدّث التطبيق لتُفتح الصفحة بنسختها الجديدة." : "حدث خطأٌ أثناء عرضها. أعد المحاولة، أو حدّث التطبيق."}</p>
          {!reloading && (
            <div className="eb-btns">
              {!chunk && <button type="button" className="btn-ghost eb-btn" onClick={this.retry} data-role="eb-retry"><RotateCcw size={14} aria-hidden /> أعد المحاولة</button>}
              <button type="button" className="btn-primary eb-btn" onClick={() => window.location.reload()} data-role="eb-reload"><RefreshCw size={14} aria-hidden /> تحديث التطبيق</button>
            </div>
          )}
        </div>
      </div>
    );
  }
}
