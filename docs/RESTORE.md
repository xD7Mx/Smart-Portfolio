# استعادةُ المحفظة الذكية من النسخة الاحتياطية (D868)

إن أُغلق حسابُ الخادم أو تعطّل، فالمشروعُ لا يضيع:

- **الشيفرة** في GitHub (هذا المستودع).
- **قاعدة البيانات والملفّات** في قوقل درايف، في مجلد «نسخ المحفظة الذكية»: نسخةٌ كلَّ ليلة باسم `sp-YYYY-MM-DD.tar.gpg`، مشفّرةٌ بكلمة سرّ المالك.
- **ملفّ المفاتيح** (`.env`) لا يُنسخ عمداً، فلا يخرج سرٌّ من الخادم. المفاتيحُ عند المالك في مدير كلمات المرور، أو تُستخرج من جديد من مزوّديها.

## ما يلزم

1. خادمٌ جديدٌ بنظام Ubuntu، عند أيّ شركة، وفيه Docker.
2. كلمةُ سرّ النسخ.
3. أحدثُ ملفٍّ من مجلد الدرايف.

## الخطوات

```bash
# ١ الشيفرة
git clone https://github.com/xD7Mx/Smart-Portfolio.git ~/Smart-Portfolio && cd ~/Smart-Portfolio

# ٢ ملفُّ المفاتيح .env في جذر المستودع — أسماءُ متغيّراته في backend/app/core/config.py
#    (‏DB_NAME · DB_USER · DB_PASSWORD · مفاتيحُ المزوّدين · TELEGRAM_BOT_TOKEN · TELEGRAM_CHAT_ID …)
nano .env

# ٣ فكُّ النسخة (تُطلب كلمةُ السرّ)
gpg -d sp-YYYY-MM-DD.tar.gpg | tar -xf -          # ← manifest.txt · counts.txt · db.dump · files.tgz
tar -xzf files.tgz                                 # ← data/ (مخزنُ الحالة والمكتبة) · storage/ · config/ في أماكنها

# ٤ القاعدةُ أوّلاً، ثمّ استعادةُ البيانات فيها
docker compose up -d db
docker exec -i sp_postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < db.dump

# ٥ الباقي
docker compose up -d
```

بعدها تُقارن أعدادُ الصفوف بما في `counts.txt`: هي ما عُدَّ لحظةَ النسخ.

## التحقّق الدوريّ

- كلَّ ليلةٍ تصل رسالةٌ من البوت: «نُسخت المحفظة الذكية إلى قوقل درايف» بحجمها، أو تنبيهٌ إن تعذّر النسخ.
- مهمّة `backup_drill` في عمليات الخادم تستعيد أحدثَ نسخةٍ في قاعدةٍ مؤقّتةٍ منفصلة، وتقارن صفوفَ كلّ جدول، ثمّ تحذفها. القاعدةُ الحيّة لا تُلمس.
