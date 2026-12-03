/* ══ ‏D888: تنقّلُ الإعدادات بأقسامٍ مجمَّعة ══
   المالك 2026-12-03: «أعد تصميمَ تبويبات الإعدادات القديمة — الشكلُ الحاليّ بدائيّ ولا يناسب ما وصلنا إليه من احترافية».
   كانت شريطَ أيقوناتٍ صغيرة (أحدَ عشرَ زرّاً، اسمُ كلٍّ منها بخطٍّ دقيق) يتكدّس على الحاسوب ويتمرّر على الجوّال فلا يُرى إلا أوّلُه.
   فصارت أقساماً مجمَّعةً بمعناها — الحساب · التطبيق · الربط والتنبيه · البيانات · عن التطبيق — لكلّ قسمٍ رمزٌ في مربّعٍ بلون
   مجموعته، واسمٌ، وسطرٌ يقول ما فيه. على الحاسوب لوحةٌ جانبيّةٌ ثابتةٌ والمحتوى بجانبها؛ وعلى الجوّال قائمةٌ تفتح القسمَ صفحةً
   بزرّ رجوع (كإعدادات الآيفون). وبطاقةُ صاحب الحساب في رأسها مدخلُ ملفّه الشخصيّ. */
import { ChevronLeft, ChevronRight, type LucideIcon } from "lucide-react";
import { AvatarImg } from "../common/Avatar";

export type SectionDef = { id: string; label: string; Icon: LucideIcon };
type Tone = "brand" | "info" | "pos" | "warn" | "muted";

/** المجموعاتُ بمعناها — وما لا يظهر لصاحب الجلسة من أقسامها لا تظهر مجموعتُه إن خلت */
export const SETTINGS_GROUPS: { id: string; label: string; tone: Tone; items: string[] }[] = [
  { id: "account", label: "الحساب", tone: "brand", items: ["security", "accounts"] },
  { id: "app", label: "التطبيق", tone: "info", items: ["general", "customize", "language"] },
  { id: "links", label: "الربط والتنبيه", tone: "pos", items: ["integrations", "telegram", "widget"] },
  { id: "data", label: "البيانات", tone: "warn", items: ["backup"] },
  { id: "info", label: "عن التطبيق", tone: "muted", items: ["about"] },
];

/** سطرٌ واحدٌ يقول ما في القسم — من محتواه نفسِه لا وعدٌ بما ليس فيه */
export const SECTION_BLURB: Record<string, string> = {
  profile: "اسمُ العرض والصورة وكلمةُ المرور",
  security: "القفلُ التلقائيّ والجلساتُ النشطة",
  accounts: "المسجَّلون والتسجيلُ ونسخُ المحافظ",
  general: "العملةُ وتاريخُ بداية المشروع",
  customize: "المظهرُ والساعة وترتيبُ القائمة",
  language: "لغةُ الواجهة",
  integrations: "حالةُ كلّ مصدرٍ يغذّي المحفظة",
  telegram: "حالةُ البوت واختبارُ الاتّصال",
  widget: "ودجت الشاشة الرئيسية ورمزُ ربطه",
  backup: "إنشاءُ نسخةٍ واستعادتُها",
  about: "الإصدارُ والرقمُ التسلسليّ",
};

export const toneOf = (id: string): Tone =>
  id === "profile" ? "brand" : (SETTINGS_GROUPS.find(g => g.items.includes(id))?.tone || "muted");

/** بطاقةُ صاحب الحساب — مدخلُ ملفّه الشخصيّ */
function MeCard({ name, username, owner, hasAvatar, active, onPick }: {
  name: string; username: string; owner: boolean; hasAvatar: boolean; active: boolean; onPick: () => void;
}) {
  const shown = name || username || "حسابي";
  return (
    <button type="button" className="set-me" aria-pressed={active} data-sec="profile" data-role="set-me" data-tone="brand" onClick={onPick}>
      <span className="set-me-av" aria-hidden="true">
        {hasAvatar ? <AvatarImg iconSize={20} /> : <span className="set-me-ini">{shown.trim().charAt(0)}</span>}
      </span>
      <span className="set-txt">
        <b className="set-label">{shown}</b>
        <span className="set-blurb">
          {username && <span dir="ltr" className="set-un">@{username}</span>}
          {username && " · "}{owner ? "المالك" : "حسابٌ مستقلّ"} · الملفُّ الشخصيّ
        </span>
      </span>
      <ChevronLeft className="set-chev" size={16} aria-hidden="true" />
    </button>
  );
}

export default function SettingsNav({ sections, active, onPick, me }: {
  sections: SectionDef[]; active: string | null; onPick: (id: string) => void;
  me: { name: string; username: string; owner: boolean; hasAvatar: boolean };
}) {
  const byId = new Map(sections.map(s => [s.id, s]));
  return (
    <nav className="set-nav" aria-label="أقسام الإعدادات" data-role="set-nav">
      {byId.has("profile") && (
        <MeCard {...me} active={active === "profile"} onPick={() => onPick("profile")} />
      )}
      {SETTINGS_GROUPS.map(g => {
        const items = g.items.map(id => byId.get(id)).filter(Boolean) as SectionDef[];
        if (!items.length) return null;
        return (
          <div key={g.id} className="set-group" role="group" aria-labelledby={`set-g-${g.id}`} data-tone={g.tone}>
            <h3 className="set-gcap" id={`set-g-${g.id}`}>{g.label}</h3>
            <div className="set-list">
              {items.map(({ id, label, Icon }) => (
                <button key={id} type="button" className="set-item" aria-pressed={active === id} data-sec={id} onClick={() => onPick(id)}>
                  <span className="set-tile" aria-hidden="true"><Icon size={17} /></span>
                  <span className="set-txt">
                    <b className="set-label">{label}</b>
                    <span className="set-blurb">{SECTION_BLURB[id] || ""}</span>
                  </span>
                  <ChevronLeft className="set-chev" size={16} aria-hidden="true" />
                </button>
              ))}
            </div>
          </div>
        );
      })}
    </nav>
  );
}

/** رأسُ القسم المفتوح: رمزُه واسمُه وما فيه — وعلى الجوّال زرُّ الرجوع إلى القائمة */
export function SectionHead({ def, onBack }: { def: SectionDef; onBack?: () => void }) {
  const { id, label, Icon } = def;
  return (
    <header className="set-head" data-tone={toneOf(id)} data-role="set-head">
      {onBack && (
        <button type="button" className="set-back" onClick={onBack} data-role="set-back">
          <ChevronRight size={18} aria-hidden="true" /> الإعدادات
        </button>
      )}
      <div className="set-head-row">
        <span className="set-tile set-tile-lg" aria-hidden="true"><Icon size={20} /></span>
        <div className="set-txt">
          <h1 className="set-head-title">{label}</h1>
          <p className="set-head-blurb">{SECTION_BLURB[id] || ""}</p>
        </div>
      </div>
    </header>
  );
}
