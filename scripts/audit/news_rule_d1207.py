#!/usr/bin/env python3
"""حارسُ D1207 (المالك 2026-12-28): «ألغِ كلمةَ مصدرٌ موثّق في الأخبار لأنّنا لا نضع إلا أخباراً حقيقية… والمصادرِ الموثوقة، ولا تضع أخباراً
مثل سعر سهم فهذا ليس خبراً، وإنما لو كان هبوطَ سعرٍ قويّاً بسبب كذا فيُعتبر خبراً».

  ١ القاعدةُ على عناوينَ حقيقيةٍ من مخزون الخادم: السعرُ المجرّدُ يسقط، والحركةُ القويّةُ بسببها تبقى، والمؤشّراتُ والمخزوناتُ والقراراتُ أخبار
  ٢ ولا خبرَ من خارج السجلّ المعتمد، ولا عنوانَ يكتبه النموذجُ أو يُصاغ من سعر — في تبويب أخبار السوق وحدَه؛ والمخزونُ الذي يقرؤه صقر يبقى كاملاً
  ٣ والوسامُ أُزيل من الشاشة

    python3 scripts/audit/news_rule_d1207.py
"""
import os
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
tmp = tempfile.mkdtemp()
os.environ["LASTGOOD_PATH"] = f"{tmp}/lg.json"
os.environ["SP_STATE_DIR"] = tmp
sys.path.insert(0, str(ROOT / "backend"))
from app.services.news_fetcher import is_news, is_trusted  # noqa: E402

fail = 0


def check(ok, label, det=""):
    global fail
    fail = fail or int(not ok)
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


DROP = """تاسي: رصد للأسهم التي سجلت أدنى مستوياتها منذ الإدراج
السوق السعودي: أسهم 26 شركة تسجل أدنى مستوياتها منذ الإدراج
تاسي: الأسهم الأنشط من حيث القيمة والكمية وعدد الصفقات الأسبوع الماضي
النفط يغلق مرتفعاً ويسجل مكاسب أسبوعية
النفط يقفز 4% وخام برنت يغلق أعلى 104 دولارات
تراجع أسعار النفط وبرنت يغلق دون 116 دولارًا
النفط يتراجع من أعلى مستوى في 5 أشهر عند الإغلاق
سهم أرامكو يغلق عند 25.30 ريال
سهم الراجحي يرتفع 0.8% إلى 96.50 ريال
ارتفاع سهم سابك 1.2% في تداولات اليوم
سعر سهم أرامكو اليوم
أسعار الذهب اليوم في السعودية
الذهب يتراجع 0.4% مع ارتفاع الدولار
تاسي يغلق منخفضاً 0.3% عند 11,420 نقطة بتداولات 4.2 مليار ريال
مؤشر تاسي يرتفع إلى 11,500 نقطة
السوق السعودي يغلق مرتفعاً عند 11,480 نقطة
الأسهم الأمريكية تغلق على ارتفاع
Saudi Aramco shares close at 25.30 riyals
TASI ends flat at 11,420 points
Oil edges up 0.4% as traders wait""".splitlines()
KEEP = """النفط يغلق منخفضاً بأكثر من 7% وسط آمال انفراجة جيوسياسية
النفط يقفز بنحو 5% عند الإغلاق مع تصاعد مخاطر الإمدادات
سهم سابك يهوي 8% بعد إعلان خسائر الربع الثالث
سهم مصرف الإنماء يهبط بالنسبة الدنيا بسبب توصية خفض رأس المال
تاسي يتراجع 2.4% وسط مخاوف الحرب
معهد البترول: انخفاض مخزونات النفط الأمريكية 5.3 مليون برميل
ارتفاع مخزونات النفط الأمريكية 3 ملايين برميل
تراجع احتياطي النفط الأمريكي لأدنى مستوى منذ 1982
مؤشر ثقة الأعمال ينخفض 1.9% في أكتوبر 2026
الفيدرالي يرفع أسعار الفائدة لأول مرة منذ منتصف 2023
المركزي السعودي يرفع أسعار الريبو العكسي والريبو بـ 25 نقطة أساس
تعليق تداول سهم شركة المعمر لأنظمة المعلومات للإعلان عن حدث جوهري
تاسي: 7.61 مليون عدد المستثمرين الأفراد بنهاية الربع الثالث 2026
فيتش: أسعار النفط تتجه للهبوط إلى 80 دولارًا في 2027
أرامكو: صافي الربح يرتفع 12% إلى 110 مليارات ريال في الربع الثالث
أرباح سابك تتراجع 30% في الربع الثالث
الراجحي يوصي بزيادة رأس المال عن طريق منح أسهم
بلومبرغ: سلة تخطط لطرح أسهمها في السوق السعودي خلال 2027
إم إس سي آي تجري عدة تغييرات على الشركات السعودية في مؤشراتها
استثمارات ساما في الأسهم الأمريكية ترتفع إلى 9.9 مليار دولار
ميتا تخطط لخفض التوظيف في 2027 وسهمها يصعد
لماذا هوت البيتكوين؟
Saudi Aramco signs $5 billion deal with Chinese refiner
SABIC shares plunge 8% after third-quarter loss
Saudi bank profits rise 12% in third quarter""".splitlines()
bad = [h for h in DROP if is_news(h)]
check(not bad, f"١ السعرُ المجرّدُ ليس خبراً ({len(DROP)} عنواناً)", " ‖ ".join(bad))
bad = [h for h in KEEP if not is_news(h)]
check(not bad, f"١ب والخبرُ يبقى — والحركةُ القويّةُ بسببها خبر ({len(KEEP)} عنواناً)", " ‖ ".join(bad))
check(is_trusted("أرقام") and is_trusted("الاقتصادية") and not is_trusted("AI") and not is_trusted("مانكيش نت") and not is_trusted(None) and not is_trusted("أسعار حية"),
      "٢ المعتمدُ من السجلّ وحده")
E_, M_, A_ = ((ROOT / f"backend/app/{p}.py").read_text(encoding="utf-8") for p in ("services/content_engine", "api/v1/endpoints/market", "services/ai_content"))
ref = E_[E_.index("async def refresh_news"):E_.index("_EVENT_MAP")]
check("is_news(" not in ref and "is_trusted(" not in ref and "real_news(" not in ref and "ai_content" not in ref,
      "٢ب والمخزونُ كاملٌ لا يُصفّى عند الحفظ (يقرؤه صقر) — ولا تُطلب عناوينُ من النموذج")
users = sorted(str(p.relative_to(ROOT / "backend/app")) for p in (ROOT / "backend/app").rglob("*.py")
               if re.search(r"\b(real_news|is_news|is_trusted)\b", p.read_text(encoding="utf-8")))
check(users == ["api/v1/endpoints/market.py", "services/news_fetcher.py"], "٢هـ والقاعدةُ في العرض وحده — لا يستعملها صقر ولا موجزٌ ولا راصد (المالك: «لا أريدك أن تحذف أخبار الأمريكي إن كان يستفيد منها صقر»)", " · ".join(users))
serve = M_[M_.index('@router.get("/news")'):M_.index('@router.get("/events-market")')] + M_[M_.index('@router.get("/economic-news")'):M_.index('@router.get("/feedstock")')]
check(serve.count("real_news(") >= 2 and "if not portfolio_only:" in serve and "market_news(await" not in serve and "_fallback_price_ticker" not in M_ and '"أسعار حية"' not in M_,
      "٢ج والعرضُ يمرّ بالقاعدة نفسِها في تبويب أخبار السوق — ولا سعرَ يُصاغ خبراً حين تخلو القائمة")
check(not re.search(r"async def (market|economic)_news", A_), "٢د ولا دالّةَ تكتب عناوينَ أخبارٍ بالنموذج")
L = (ROOT / "frontend/src/components/common/NewsList.tsx").read_text(encoding="utf-8")
hits = [str(p.relative_to(ROOT)) for p in (ROOT / "frontend/src").rglob("*.ts*") if re.search(r"مصدر[ٌُ]? موث", p.read_text(encoding="utf-8"))]
check(not hits and "ShieldCheck" not in L, "٣ ولا وسامَ «مصدر موثّق» في الشاشات", " · ".join(hits))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
