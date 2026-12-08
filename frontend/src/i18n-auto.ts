/**
 * الترجمة التلقائية للوضع الإنجليزي.
 *
 * الواجهة عربية-أولاً: مئات النصوص مكتوبة عربياً مباشرة في المكوّنات.
 * بدل تفكيك 800 موضع، تعمل هذه الطبقة على DOM المعروض: قاموس مطابقة
 * تامة (مع قواعد أنماط للنصوص الديناميكية) يُطبَّق على عقد النص وسمات
 * placeholder/title/aria-label عند اختيار English، ويُستعاد الأصل عند
 * العودة للعربية. لا يمسّ القيم ولا الحقول ولا البيانات.
 */

export const AR_EN: Record<string, string> = {
  "القيمة العادلة = متوسط تقدير المحللين · درجة الجودة المالية = الصحة المالية":
    "Fair value = analysts' mean target · Safety score = financial health",
  // ── عام/تنقّل ──
  "المحفظة": "Portfolio",
  "المحفظة الذكية": "Smart Portfolio",
  "محفظتي": "My Portfolio",
  "السوق": "Market",
  "الرسم البياني": "Chart",
  "غرفة التداول": "Trading Room",
  "الحوكمة": "Governance",
  "تحليل الذكاء": "AI Analysis",
  "الحاسبات": "Calculators",
  "التقارير": "Reports",
  "الإشعارات": "Notifications",
  "الإعدادات": "Settings",
  "الرئيسي": "Main",
  "عام": "General",
  "حول": "About",
  "الأمان": "Security",
  "التخصيص": "Customization",
  "اللغة": "Language",
  "تيليجرام": "Telegram",
  "النسخ الاحتياطي": "Backup",
  "مصادر البيانات": "Data Sources",
  "الذكاء الاصطناعي": "AI",
  "لوحة التحكم": "Dashboard",
  "الحيازات": "Holdings",
  "المفكرة": "Calendar",
  "الأخبار": "News",
  "آخر الأخبار": "Latest News",
  "التنبيهات": "Alerts",
  "أسواق": "Markets",
  "تداول": "Tadawul",
  "تداول TASI": "Tadawul TASI",
  "نفط برنت": "Brent Crude",
  "دخول": "Sign in",
  "تسجيل الخروج": "Sign out",
  "كلمة المرور": "Password",
  "أدخل كلمة المرور للمتابعة": "Enter your password to continue",
  "إغلاق": "Close",
  "إلغاء": "Cancel",
  "تأكيد": "Confirm",
  "حفظ": "Save",
  "حذف": "Delete",
  "تعديل": "Edit",
  "عرض": "View",
  "إخفاء": "Hide",
  "جاري الفحص...": "Checking...",
  "جارٍ التحميل": "Loading",
  "جارٍ تحميل حالة السوق...": "Loading market status...",
  "حقوق النشر محفوظة لـ D7M ©": "© D7M — All rights reserved",

  // ── المحفظة ──
  "إجمالي الثروة": "Total Wealth",
  "إجمالي المدفوع": "Total Paid-in",
  "إجمالي ما أودعته": "Total deposited",
  "القيمة السوقية": "Market Value",
  "توزيعات الأرباح": "Dividends",
  "توزيعات مستلمة": "Dividends received",
  "السيولة المتاحة": "Available Cash",
  "السيولة النقدية": "Cash",
  "السيولة": "Liquidity",
  "إجمالي السيولة": "Total Cash",
  "عائد كلي": "Total return",
  "عائد المحفظة": "Portfolio Return",
  "أرباح غير محققة": "Unrealized P/L",
  "الأرباح غير المحققة": "Unrealized P/L",
  "الربح / الخسارة": "Profit / Loss",
  "الربح/الخسارة": "P/L",
  "إضافة شركة": "Add Company",
  "إضافة شركة جديدة": "Add New Company",
  "اسم الشركة (عربي)": "Company name (Arabic)",
  "اسم الشركة (إنجليزي)": "Company name (English)",
  "ابحث عن شركة...": "Search companies...",
  "ابحث بالرمز أو الاسم (عربي/إنجليزي)": "Search by symbol or name",
  "(غير مملوكة — عرض التحليل)": "(not held — view analysis)",
  "الشركة": "Company",
  "شركات": "companies",
  "عدد الشركات": "Companies",
  "الرمز": "Symbol",
  "السعر": "Price",
  "القطاع": "Sector",
  "الأسهم": "Shares",
  "عدد الأسهم": "Shares",
  "إجمالي الأسهم": "Total shares",
  "سعر الشراء": "Buy price",
  "متوسط التكلفة": "Avg. cost",
  "متوسط التكلفة للسهم": "Avg. cost / share",
  "إجمالي التكلفة": "Total cost",
  "آخر سعر": "Last price",
  "آخر سعر:": "Last price:",
  "القيمة": "Value",
  "النوع": "Type",
  "المبلغ": "Amount",
  "الحالة": "Status",
  "الإجراءات": "Actions",
  "إجراءات": "Actions",
  "عملية جديدة": "New Transaction",
  "شراء/بيع": "Buy/Sell",
  "سجل العمليات": "Transactions Log",
  "سجل حركة السيولة": "Cash Ledger",
  "إيداع (ضخ)": "Deposit",
  "سحب": "Withdraw",
  "المدفوع: 0": "Paid: 0",
  "تعديل الأسهم/التكلفة": "Edit shares/cost",
  "تحديث بيانات المحفظة": "Refresh portfolio data",
  "توزيع القطاعات": "Sector Allocation",
  "التوافق الشرعي": "Sharia Compliance",
  "التوافق الشرعي غير محدد": "Sharia compliance unspecified",
  "الأهداف الاستثمارية": "Investment Goals",
  "إضافة هدف": "Add Goal",
  "الهدف:": "Goal:",
  "الوصول للمليون": "Road to a Million",
  "الوصول لنقطة الصفر (استرداد رأس المال)": "Break-even (capital recovery)",
  "لاسترداد رأس المال المدفوع بالكامل.": "to fully recover paid-in capital.",
  "حتى الآن — تبقّى": "so far — remaining",
  "أسهم المنحة": "Bonus shares",
  "قيمة أسهم المنحة": "Bonus shares value",
  "أسهم إعادة الاستثمار": "Reinvested shares",
  "قيمة أسهم إعادة الاستثمار": "Reinvested shares value",
  "إعادة استثمار": "Reinvest",
  "إعادة استثمار من التصفية": "Reinvested from exits",
  "أسهم مجانية: 0.00": "Bonus shares: 0.00",
  "أنتج السهم": "This holding produced",
  "حصلت هذه السنة على": "Received this year",
  "منذ التأسيس": "Since inception",
  "مؤشر عائد السهم": "Holding Yield Meter",
  "نمو العائد": "Return Growth",
  "إجمالي النمو الرأسمالي": "Total capital growth",
  "تنبيهات المحفظة والسوق": "Portfolio & market alerts",
  "أنت مسجّل دخول كمالك — لديك صلاحية التعديل الكاملة.": "Signed in as owner — full edit permissions.",
  "أضِف شركات إلى محفظتك لتظهر هنا كأزرار سريعة.": "Add companies to your portfolio to appear here as quick buttons.",
  "أضف شركات إلى محفظتك لتظهر الرقابة الشاملة تلقائياً": "Add companies to your portfolio to enable full oversight automatically",
  "المحفظة متوازنة ✓": "Portfolio balanced ✓",
  "محفظتك:": "Your portfolio:",

  // ── السوق ──
  "متابعة حية لأخبار وبيانات السوق السعودي": "Live Saudi market news and data",
  "أخبار السوق": "Market News",
  "مفكرة السوق": "Market Calendar",
  "نبض السوق": "Market Pulse",
  "مزاج السوق": "Market Mood",
  "السوق مفتوح": "Market open",
  "مغلق (عطلة)": "Closed (holiday)",
  "السوق الموازية": "Nomu (parallel market)",
  "نوماد": "Nomu",
  "الأعلى ارتفاعاً": "Top Gainers",
  "الأعلى انخفاضاً": "Top Losers",
  "الأكثر نشاطاً": "Most Active",
  "خريطة أداء القطاعات": "Sector Performance Map",
  "أقوى القطاعات وأضعفها": "Strongest & Weakest Sectors",
  "توزيع أداء السوق اليوم": "Today's Market Breadth",
  "عرض النطاق — اتساع السوق": "Range View — Market Breadth",
  "السيولة اليومية للسوق": "Daily Market Liquidity",
  "منحنى مؤشر تاسي": "TASI Index Curve",
  "منحنى خام برنت": "Brent Crude Curve",
  "شاشات السوق": "Market Screens",
  "اختر الشاشات التي تظهر أعلى صفحة السوق.": "Choose the screens shown at the top of the Market page.",
  "لم تُحسب بيانات السوق بعد": "Market data not computed yet",
  "لم تُحسب بيانات السوق بعد — تُحدَّث تلقائياً كل ساعة": "Market data not computed yet — refreshes hourly",
  "لم تُحسب السيولة بعد — تُحدَّث مع فحص السوق": "Liquidity not computed yet — updates with the market scan",
  "تعذّر فحص السوق حالياً — حاول مجدداً بعد قليل": "Market scan unavailable right now — try again shortly",
  "لا توجد إعلانات شركات حالياً": "No company announcements right now",
  "عدد الشركات في كل شريحة تغيّر — يُظهر «شكل» اليوم بنظرة.": "Company count per change bucket — today's shape at a glance.",
  "مصدر موثّق": "Trusted source",
  "ابحث عن أي سهم بالسوق — بالرمز أو الاسم...": "Search any listed stock — by symbol or name...",
  "ابحث عن سهم (بالرمز أو الاسم)...": "Search a stock (symbol or name)...",
  "ابحث عن سهم من مربع البحث بالأعلى لعرض شارته.": "Search a stock above to display its chart.",
  "شارت شموع احترافي يعمل للأسهم السعودية والعالمية": "Professional candlestick chart for Saudi and global stocks",
  "حركة السعر": "Price Action",
  "أرقام": "Argaam",

  // ── الذكاء ──
  "مساعد المحفظة الآلي": "Automated portfolio assistant",
  "رؤية الذكاء لشركات محفظتك": "AI View of Your Holdings",
  "رأي الذكاء": "AI Opinion",
  "تقييم الأداء": "Performance Review",
  "تقييم المحفظة": "Portfolio Evaluation",
  "تحليل المخاطر": "Risk Analysis",
  "مستوى المخاطر:": "Risk level:",
  "تركّز قطاعي": "Sector concentration",
  "القيمة العادلة": "Fair Value",
  "السعر العادل": "Fair Value",
  "تحت السعر العادل ≥": "Below fair value ≥",
  "الفرق عن السعر العادل": "Gap vs Fair Value",
  "إجماع أهداف المحلّلين": "Analyst consensus target",
  "التقييم مقابل السعر العادل": "Rating vs Fair Value",
  "تقييم القيمة العادلة": "Fair Value Rating",
  "درجة الجودة المالية": "Governance Score",
  "الفرصة": "Upside",
  "التقييم": "Rating",
  "قوية": "Strong",
  "متوسط": "Average",
  "جيد": "Good",
  "عادل": "Fair",
  "مرتفع": "Elevated",
  "تقييم مبخس": "Undervalued",
  "مبالغ فيه": "Overvalued",
  "غير متاح": "N/A",
  "لا توجد بيانات تحليل كافية بعد": "Not enough analysis data yet",
  "لا توجد بيانات حالياً — يُبنى التقرير تلقائياً عند وجود شركات في المحفظة وتفعيل مفتاح الذكاء":
    "No data yet — the report builds automatically once the portfolio has companies and an AI key is set",

  // ── الحوكمة ──
  "الرقابة الشاملة": "Full Oversight",
  "التقييم العام": "Overall Score",
  "كل قطاعات السوق":
    "All market sectors — tap a sector to view its companies with governance scores and today's change.",

  // ── الشركة ──
  "نظرة عامة": "Overview",
  "التوزيعات": "Dividends",
  "القوائم المالية": "Financials",
  "التحليل الشامل": "Full Analysis",
  "البيانات المالية": "Financial Data",
  "حصة السهم": "Per share",
  "تاريخ الإصدار:": "Issued:",
  "السنوات السابقة": "Previous years",
  "من أصل": "of",

  // ── الحاسبات ──
  "أدوات تُهمّ المستثمر — تقديرات فورية تساعدك على التخطيط": "Investor tools — instant estimates to help you plan",
  "حاسبة متوسط التكلفة": "Average Cost Calculator",
  "حاسبة الاستثمار — العائد والدخل الشهري": "Investment Calculator — return & monthly income",
  "حاسبة النمو المركّب": "Compound Growth Calculator",
  "حاسبة الوصول للهدف — كم أحتاج ضخاً شهرياً؟": "Goal Calculator — required monthly contribution",
  "إضافة عملية شراء": "Add a purchase",
  "العمولات (اختياري)": "Fees (optional)",
  "مبلغ الاستثمار": "Investment amount",
  "المبلغ الأولي": "Initial amount",
  "المبلغ المستهدف": "Target amount",
  "الإضافة الشهرية": "Monthly contribution",
  "الضخ الشهري المطلوب": "Required monthly contribution",
  "العائد السنوي المتوقع %": "Expected annual return %",
  "عائد التوزيعات السنوي %": "Annual dividend yield %",
  "عدد السنوات": "Years",
  "خلال كم سنة": "Over how many years",
  "الدخل الشهري المتوقع": "Expected monthly income",
  "الدخل السنوي (توزيعات)": "Annual income (dividends)",
  "الأرباح المتوقعة من النمو": "Expected growth profit",
  "صافي الأرباح المركّبة": "Net compounded profit",
  "القيمة النهائية": "Final value",
  "القيمة بعد 5 سنة": "Value after 5 years",
  "رأس المال الحالي": "Current capital",
  "إجمالي ما ستضخّه": "Total you will contribute",

  // ── التقارير ──
  "أنشئ تقريراً فورياً عن محفظتك — يُحفظ في الأرشيف ويمكن تحميله كصورة.":
    "Generate an instant portfolio report — saved to the archive and downloadable as an image.",
  "إنشاء تقرير جديد": "Create New Report",
  "اختر نوع الفترة ثم اضغط لإنشاء التقرير — يحسب أرقام محفظتك الحالية ويضيف تحليلاً نصياً.":
    "Pick a period type and tap to generate — computes your current numbers and adds written analysis.",
  "أرشيف التقارير": "Reports Archive",
  "تقرير": "Report",
  "يومي": "Daily",
  "أسبوعي": "Weekly",
  "شهري": "Monthly",
  "سنوي": "Yearly",
  "أسبوع": "Week",
  "شهر": "Month",
  "سنة": "Year",
  "3 أشهر": "3 Months",
  "6 أشهر": "6 Months",
  "5 سنوات": "5 Years",
  "الفترة": "Period",
  "الفترة:": "Period:",
  "تاريخ الإنشاء": "Created",
  "تحميل صورة": "Download image",
  "تقرير أداء المحفظة الاستثمارية": "Investment Portfolio Performance Report",
  "التقرير الشامل": "Comprehensive Report",
  "أداء المحفظة": "Portfolio Performance",
  "تفاصيل المراكز": "Position Details",
  "النسبة المئوية": "Percentage",
  "التفوّق على تاسي": "Outperformance vs TASI",
  "نسبة السيولة النقدية": "Cash Ratio",
  "السابق": "Previous",
  "← الحالي": "→ Current",
  "ر.س · القياس من بداية الفترة": "SAR · measured from period start",

  // ── الإشعارات ──
  "لا توجد إشعارات جديدة": "No new notifications",
  "غير مقروءة": "Unread",

  // ── الإعدادات ──
  "الإعدادات العامة": "General Settings",
  "اسم التطبيق": "App Name",
  "الإصدار": "Version",
  "العملة": "Currency",
  "المظهر (Theme)": "Appearance (Theme)",
  "اختر المظهر — يُحفظ اختيارك تلقائياً.": "Choose a theme — saved automatically.",
  "🌙 داكن": "🌙 Dark",
  "☀️ فاتح": "☀️ Light",
  "لغة الواجهة": "Interface Language",
  "اختر لغة عرض الموقع. اتجاه الصفحة يتغيّر تلقائياً.": "Choose the display language. Page direction switches automatically.",
  "العربية": "العربية",
  "ترتيب الصفحات وظهورها": "Page Order & Visibility",
  "رتّب صفحات القائمة الجانبية بالأسهم، أخفِ ما لا تحتاجه، واختر صفحة البداية 🏠 عند فتح الموقع.":
    "Reorder sidebar pages with the arrows, hide what you don't need, and pick the start page 🏠.",
  "🏠 صفحة البداية الحالية:": "🏠 Current start page:",
  "اجعلها صفحة البداية": "Make start page",
  "تخصيص الأعمدة": "Customize Columns",
  "إعدادات الذكاء الاصطناعي": "AI Settings",
  "المزوّد": "Provider",
  "النموذج": "Model",
  "درجة الحرارة": "Temperature",
  "الحد الأقصى للرموز": "Max tokens",
  "مفتاح API": "API Key",
  "اختبار الاتصال": "Test connection",
  "بوت تيليجرام": "Telegram Bot",
  "اسم البوت": "Bot name",
  "غير مُفعّل": "Not enabled",
  "مصادر البيانات المغذّية للمحفظة": "Data sources feeding the portfolio",
  "المؤشر الأخضر يعني أن المصدر يعمل ويعرض استهلاكه اليومي، الأحمر يعني خطأ، الرمادي يعني غير مُعدّ. يُحدَّث تلقائياً كل 30 ثانية.":
    "Green = source working (with daily usage), red = error, gray = not configured. Auto-refreshes every 30 seconds.",
  "النسخ الاحتياطي والاستعادة": "Backup & Restore",
  "احمِ بيانات محفظتك بنسخ احتياطية منتظمة.": "Protect your portfolio data with regular backups.",
  "إنشاء نسخة احتياطية الآن": "Back up now",
  "استعادة نسخة احتياطية": "Restore a backup",
  "القفل التلقائي بعد الخمول": "Auto-lock after idle",
  "لن يُقفل الحساب تلقائياً — يبقى مفتوحاً حتى تسجّل الخروج يدوياً.": "No auto-lock — stays open until you sign out manually.",
  "بلا قفل مطلقاً": "Never lock",
  "دقيقة واحدة": "1 minute",
  "5 دقائق": "5 minutes",
  "15 دقيقة": "15 minutes",
  "30 دقيقة": "30 minutes",
  "ساعة": "1 hour",
  "منطقة الخطر": "Danger Zone",
  "إعادة ضبط المصنع (فورمات)": "Factory Reset",
  "الرقم التسلسلي": "Serial Number",
  "حول Smart Portfolio": "About Smart Portfolio",
  "Smart Portfolio مساعد استثماري شخصي مدعوم بالذكاء الاصطناعي. يقدّم تحليلاً ودعماً لاتخاذ القرار — وجميع القرارات الاستثمارية تبقى بيدك.":
    "Smart Portfolio is a personal AI-assisted investment companion. It provides analysis and decision support — all investment decisions remain yours.",
  "تحديث الآن": "Refresh now",

  // ── أسماء بيانات شائعة ──
  "البنوك": "Banks",
  "مصرف الراجحي": "Al Rajhi Bank",
  "الراجحي": "Al Rajhi",
  "أرامكو السعودية": "Saudi Aramco",
  "ر.س": "SAR",
  "﷼": "SAR",
  // ‏D961 (المرحلة 11 — العربية والإنجليزية): ما بقي عربياً في الوضع الإنجليزيّ عند مسح الشاشات الخمسَ عشرة — واجهةٌ لا بيانات
  "السوق مغلق": "Market closed",
  "يفتح بعد": "Opens in",
  "تسجيل الدخول": "Sign in",
  "إنشاء حساب": "Create account",
  "لم تصل حركة السوق بعد — تُحدَّث مع فحص السوق": "Market activity not received yet — updates with the market scan",
  "الفرص": "Opportunities",
  "صافي الربح": "Net profit",
  "تكوين المحفظة": "Portfolio composition",
  "مقياس أداء الشركات": "Company performance gauge",
  "الأرباح": "Earnings",
  "التداول الآلي": "Automated trading",
  "عمق السوق": "Market depth",
  "غير متوفّر الآن.": "Not available right now.",
  "إنتاج السهم": "Share yield",
  "توزيعات": "Dividends",
  "حصيلة تصفية": "Liquidation proceeds",
  "ربح التصفية": "Liquidation gain",
  "أسهم منحة": "Bonus shares",
  "قيمة أسهم المنحة · ضمن القيمة السوقية": "Bonus shares value · included in market value",
  "استرداد رأس المال": "Capital recovery",
  "متوافق شرعياً (نقي)": "Shariah-compliant (pure)",
  "تطهير": "Purification",
  "ريال/سهم": "SAR/share",
  "المصدر:": "Source:",
  "المقاصد": "Maqasid",
  "نبذة عن نشاط الشركة": "About the company",
  "فرز السوق": "Market screener",
  "صفقات خاصة": "Special deals",
  "لا توجد بيانات مالية تفصيلية حالياً": "No detailed financial data yet",
  "(قراءة آلية)": "(automated reading)",
  "5 أيام": "5 days",
  "· الملفُّ الشخصيّ": "· Profile",
  "أضف شركات إلى محفظتك لتظهر رؤية الذكاء عنها تلقائياً": "Add companies to your portfolio to see the AI view on them",
  "إضافة كتاب": "Add book",
  "إنشاءُ نسخةٍ واستعادتُها": "Create and restore a backup",
  "احسب التقييم": "Calculate valuation",
  "اختر القطاع": "Choose sector",
  "الأحداث": "Events",
  "الإصدارُ والرقمُ التسلسليّ": "Version and serial number",
  "البيانات": "Data",
  "التطبيق": "App",
  "الحساب": "Account",
  "الحسابات": "Accounts",
  "الربط والتنبيه": "Linking and alerts",
  "السجل": "Log",
  "السوق الأمريكيّ": "US market",
  "السوق السعوديّ": "Saudi market",
  "الشاشات": "Screens",
  "العملةُ وتاريخُ بداية المشروع": "Currency and project start date",
  "القفلُ التلقائيّ والجلساتُ النشطة": "Auto-lock and active sessions",
  "القيمة بعد 15 سنة": "Value after 15 years",
  "الكل": "All",
  "المؤشرات": "Indicators",
  "المالك": "Owner",
  "المسجَّلون والتسجيلُ ونسخُ المحافظ": "Members, sign-up and portfolio copies",
  "المظهرُ والساعة وترتيبُ القائمة": "Appearance, clock and menu order",
  "المكتبة": "Library",
  "تاريخ بداية المشروع": "Project start date",
  "تاسي": "TASI",
  "تقييم اكتتاب — السعر العادل": "IPO valuation — fair price",
  "تكبير": "Zoom",
  "تلقائي": "Auto",
  "توقف مؤقت": "Pause",
  "جارٍ التحميل…": "Loading…",
  "حالةُ البوت واختبارُ الاتّصال": "Bot status and connection test",
  "حالةُ كلّ مصدرٍ يغذّي المحفظة": "Status of every data source",
  "حقوق الملكية بعد الطرح": "Equity after offering",
  "ربع سنوي": "Quarterly",
  "سعر الطرح (اختياري)": "Offer price (optional)",
  "شركة": "Company",
  "صافي الربح (آخر 12 شهراً)": "Net profit (last 12 months)",
  "صناديق المؤشرات المتداولة": "ETFs",
  "عدد الأسهم بعد الطرح": "Shares after offering",
  "عقود الخيارات": "Options contracts",
  "عن التطبيق": "About the app",
  "فرز آلي حسب الحوكمة": "Automatic screening by governance",
  "فرص من زخم السوق": "Opportunities from market momentum",
  "قطاع الشركة": "Company sector",
  "لا توجد تقارير بعد — أنشئ أول تقرير من الأعلى.": "No reports yet — create the first one above.",
  "لا شركات.": "No companies.",
  "لا كتب بعد": "No books yet",
  "لغةُ الواجهة": "Interface language",
  "لوحة المتابعة": "Watch board",
  "منذ بداية العام": "Year to date",
  "نمو السعر السنوي المتوقع %": "Expected annual price growth %",
  "ودجت الشاشة الرئيسية ورمزُ ربطه": "Home-screen widget and its link code",
  "يوم": "Day",
  "— أضف أول كتاب": "— add your first book",
  "الطاقة": "Energy",
  "المواد الأساسية": "Materials",
  "الاتصالات": "Telecommunication Services",
  "إدارة وتطوير العقارات": "Real Estate Management & Development",
  "إنتاج الأغذية": "Food & Beverages",
  "الأدوية": "Pharma, Biotech & Life Science",
  "الإعلام والترفيه": "Media & Entertainment",
  "التأمين": "Insurance",
  "التطبيقات وخدمات التقنية": "Software & Services",
  "الخدمات الاستهلاكية": "Consumer Services",
  "الخدمات التجارية والمهنية": "Commercial & Professional Services",
  "الخدمات المالية": "Financial Services",
  "الرعاية الصحية": "Health Care Equipment & Services",
  "السلع الرأسمالية": "Capital Goods",
  "السلع طويلة الأجل": "Consumer Durables & Apparel",
  "الصناديق العقارية المتداولة": "REITs",
  "المرافق العامة": "Utilities",
  "المنتجات المنزلية والشخصية": "Household & Personal Products",
  "النقل": "Transportation",
  "تجزئة وتوزيع السلع الاستهلاكية": "Consumer Staples Distribution & Retail",
  "تجزئة وتوزيع السلع الكمالية": "Consumer Discretionary Distribution & Retail",
  // ‏D968: العناوينُ والجملُ الثابتة الباقية (قياسُ 2026-12-08: ‏119 نصّاً عربيّاً في الوضع الإنجليزيّ)
  "المؤشرات المالية للمحفظة": "Portfolio financial indicators",
  "عائد التوزيعات": "Dividend yield",
  "اتجاه المحللين": "Analyst trend",
  "العائد المركّب": "Compound return",
  "التصفية": "Liquidation",
  "المنحة": "Bonus shares",
  "مكرر الربحية": "P/E ratio",
  "نسبة التوظيف": "Deployment ratio",
  "عن قمّة 52 أسبوعاً": "below the 52-week high",
  "الوصول إلى": "Reaching",
  "بعائدك المركّب": "at your compound return",
  "الحالة العامة للمحفظة": "Overall portfolio status",
  "تحتاج مراجعة": "Needs review",
  "مستقرة وآمنة": "Stable and safe",
  "مستقرة بشكل عام مع نقاط تحتاج متابعة": "Generally stable, with points to follow up",
  "اتجاه درجة الجودة المالية عبر الزمن": "Financial quality score over time",
  "الأسخى بالتوزيعات": "Most generous dividend payers",
  "التركّز القطاعي": "Sector concentration",
  "سلامة كل شركة في محفظتك": "Health of each company in your portfolio",
  "% من المحفظة": "% of portfolio",
  "يحتاج انتباهك": "Needs your attention",
  "الأحداث الجوهرية": "Material events",
  "لا أحداث جوهرية خلال آخر سنة": "No material events in the last year",
  "التداول مفتوح": "Trading open",
  "قائمتي": "My list",
  "الرسم": "Chart",
  "غير متوفّر": "Not available",
  "صقر": "Saqr",
  "الأمريكيّ": "US",
  "ينفّذ أوامرك": "Executes your orders",
  "عقودُ الخيارات الطويلة": "Long options contracts",
  "· التنفيذُ بأسعار السوق الحقيقية": "· Execution at real market prices",
  "دورةٌ الآن": "Run a cycle now",
  "شغّل التداول الآليّ": "Start auto-trading",
  "صفقات مفتوحة": "Open trades",
  "من": "of",
  "الربح/الخسارة الحالي": "Current P/L",
  "الإشارات": "Signals",
  "الأساس": "Fundamentals",
  "المخاطر": "Risk",
  "المحرّك": "Engine",
  "الوقف": "Stop",
  "جني الربح": "Take profit",
  "المستشار": "Advisor",
  "ينتظر الجلسة": "Awaiting session",
  "يعمل": "Running",
  "يتحفّظ": "Cautious",
  "ساكن": "Idle",
  "رابحة / خاسرة اليوم": "Winning / losing today",
  "المحقَّق اليوم بعد العمولات": "Realized today after fees",
  "هدفُ اليوم": "Today's target",
  "صفقاتُ اليوم": "Today's trades",
  "حالة الأنظمة": "Systems status",
  "الجلسة": "Session",
  "الأسعارُ الحيّة": "Live prices",
  "قراءةُ الأخبار": "News reading",
  "تعمل": "Running",
  "التقويمُ الاقتصاديّ": "Economic calendar",
  "الفرزُ الأساسيّ": "Fundamental screen",
  "التنفيذ": "Execution",
  "بأسعار السوق": "At market prices",
  "آخرُ دورة": "Last cycle",
  "التعرّض": "Exposure",
  "العقود والأسهم": "Contracts and stocks",
  "التكلفة": "Cost",
  "القيمة الحالية": "Current value",
  "العائد": "Return",
  "لا نقاطَ كافية بعد": "Not enough points yet",
  "جلسة السوق": "Market session",
  "نسبة النجاح": "Win rate",
  "رابحة": "Winning",
  "خاسرة": "Losing",
  "منحنى رأس المال": "Equity curve",
  "نحو": "toward",
  "بوّاباتُ الدخول الآن": "Entry gates now",
  "تُقرأ في أوّل دورةٍ من الجلسة.": "Read in the session's first cycle.",
  "حولَ صقر أنظمتُه — كلُّ أيقونةٍ نظامٌ باسمه، وسلكُها إليه حالُه:": "Saqr's systems surround it — each icon is a named system, and its wire shows its state:",
  "لا توجد فرصٌ من زخم السوق الآن.": "No market-momentum opportunities right now.",
  "المحفظة الرئيسية": "Main portfolio",
  "كتاب": "book",
  "· متبقٍّ": "· remaining",
  "المساحة المتبقّية": "Remaining space",
  "MB · حدّ الكتاب الواحد": "MB · per-book limit",
  "حسابي": "My account",
  "عالٍ": "High",
  "منخفض": "Low",
  "التركّز": "concentration",
  "تقلب المراكز": "position volatility",
  "محدودية التنويع": "limited diversification",
  "مخاطر السوق العامة": "general market risk",
  "دقيقة": "minute",
  "لا توجد سيولة نقدية — يقيّد اقتناص الفرص أو الشراء عند التصحيح.": "No cash available — limits seizing opportunities or buying on a correction.",
  "لا توجد مخاطر بنيوية ظاهرة من البيانات الحالية — المحفظة متوازنة نسبياً.": "No structural risks visible in the current data — the portfolio is relatively balanced.",
  "قراءة الكل": "Mark all read",
  "حذف الكل": "Delete all",
  "تنبيه حوكمة المحفظة": "Portfolio governance alert",
  "متابعة": "Follow up",
  "مهم": "Important",
  "غير مصنّف": "Unclassified",
  "متوسّطة": "Medium",
  "منذ أول قياس": "since first measurement",
  "جيّدة عند 70": "Good at 70",
  "متوسّطة عند 45": "Medium at 45",
  "توازن المحفظة": "Portfolio balance",
  "إدارة المخاطر": "Risk management",
  "القرار:": "Decision:",
  "المحفظة في وضع متوسط، تحتاج مراجعة": "The portfolio is in a middling state — needs review",
  "المحفظة في وضع جيد": "The portfolio is in good shape",
  "المحفظة تحتاج إعادة نظر": "The portfolio needs reconsideration",
  "الأداء ضد السوق:": "Performance vs market:",
  "نقطة": "points",
  "استرداد رأس المال:": "Capital recovery:",
  "غير متاحة": "Not available",
  "لا توجد مراكز متراجعة بشكل حاد.": "No positions are down sharply.",
};

/** قواعد الأنماط للنصوص الديناميكية (أرقام متغيّرة داخل الجملة). */
const EN_DAY: Record<string, string> = { "الأحد": "Sunday", "الاثنين": "Monday", "الثلاثاء": "Tuesday", "الأربعاء": "Wednesday", "الخميس": "Thursday", "الجمعة": "Friday", "السبت": "Saturday" };
const EN_MONTH: Record<string, string> = { "يناير": "January", "فبراير": "February", "مارس": "March", "أبريل": "April", "مايو": "May", "يونيو": "June",
  "يوليو": "July", "أغسطس": "August", "سبتمبر": "September", "أكتوبر": "October", "نوفمبر": "November", "ديسمبر": "December" };
const EN_HIJRI: Record<string, string> = { "محرم": "Muharram", "صفر": "Safar", "ربيع الأول": "Rabi al-Awwal", "ربيع الآخر": "Rabi al-Thani",
  "جمادى الأولى": "Jumada al-Ula", "جمادى الآخرة": "Jumada al-Akhirah", "رجب": "Rajab", "شعبان": "Shaban", "رمضان": "Ramadan", "شوال": "Shawwal",
  "ذو القعدة": "Dhu al-Qadah", "ذو الحجة": "Dhu al-Hijjah" };
/** ‏D968: جزءٌ ملتقَطٌ من جملةٍ (اسمُ قطاعٍ أو مستوى أو إطار) يُترجم بالقاموس إن وُجد — وما ليس فيه (اسمُ شركة) يبقى كما هو. */
const T = (x: string) => AR_EN[x.trim()] ?? x;

export const AR_EN_PATTERNS: [RegExp, string | ((...m: string[]) => string)][] = [
  // ‏D961: الوقتُ والتاريخان (الميلاديّ والهجريّ) في رأس كلّ صفحة
  [/^(\d{1,2}:\d{2}) ص$/, "$1 AM"],
  [/^(\d{1,2}:\d{2}) م$/, "$1 PM"],
  [/^(الأحد|الاثنين|الثلاثاء|الأربعاء|الخميس|الجمعة|السبت)، (\d{1,2}) (يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) (\d{4})$/, "@DATE"],
  [/^(\d{1,2}) (محرم|صفر|ربيع الأول|ربيع الآخر|جمادى الأولى|جمادى الآخرة|رجب|شعبان|رمضان|شوال|ذو القعدة|ذو الحجة) (\d{4}) هـ$/, "@HIJRI"],
  [/^المدفوع: (.+)$/, "Paid: $1"],
  [/^آخر سعر: (.+)$/, "Last price: $1"],
  [/^لا توجد بيانات سعرية تاريخية حالياً[\s\S]*$/, "No historical price data yet — fetched once a day"],
  [/^لا توجد بيانات حالياً — يُبنى تحليل المخاطر[\s\S]*$/, "No data yet — the risk analysis builds automatically"],
  [/^لم تصل بيانات المؤشر بعد[\s\S]*$/, "Index data not received yet — updates automatically"],
  [/^السوق مغلق — آخرُ إغلاقٍ مسجَّل[\s\S]*$/, "Market closed — last recorded close unavailable"],
  [/^منه يُحسب «العائد المركّب» سنوياً[\s\S]*$/, "The compound annual return is computed from it. It changes no figure."],
  [/^السوق مفتوح — يغلق خلال (\d+) س (\d+) د$/, "Market open — closes in $1h $2m"],
  [/^السوق يفتح خلال (\d+) س (\d+) د$/, "Market opens in $1h $2m"],
  [/^مغلق \(عطلة\) — (.+)$/, "Closed (holiday)"],
  [/^(\d+)س$/, "$1h"],
  [/^(\d+) شركة$/, "$1 companies"],
  [/^(\d+) سهم$/, "$1 shares"],
  [/(\d[\d,.]*)\s*ر\.س/g, "$1 SAR"],
  [/^لم تُحسب السيولة بعد/, "Liquidity not computed yet — updates with the market scan"],
  [/^آخر تحديث (.+)$/, "Last updated $1"],
  [/^آخر إغلاق متاح — (.+)$/, "Last available close — $1"],
  [/^آخر بيانات متاحة — (.+)$/, "Last available data — $1"],
  // ‏D968: الجملُ المولَّدة (تنبيهاتُ الحوكمة · قراءةُ المخاطر · الإطار · المساحة) — الجملةُ كلُّها، والملتقَطُ بالقاموس
  [/^محفظتك (.+?) بدرجة (\d+)\/100(?:، بقيادة (.+))?\.$/, (_, l, n, who) =>
    `Your portfolio: ${T(l)} — score ${n}/100` + (who ? `, led by ${who.split(" و").join(" and ")}.` : ".")],
  [/^درجة سلامة مالية (منخفضة|متوسطة) \((\d+)\/100\)$/, (_, l, n) => `${l === "منخفضة" ? "Low" : "Medium"} financial health score (${n}/100)`],
  [/^تركّز مرتفع في قطاع (.+) \(([\d.]+)% من المحفظة\)$/, (_, s, n) => `High concentration in the ${T(s)} sector (${n}% of portfolio)`],
  [/^مستوى المخاطر العام: (.+)\. أبرز عامل هو (.+)\.$/, (_, l, f) => `Overall risk level: ${({ "عالٍ": "High", "متوسط": "Medium", "منخفض": "Low" } as Record<string, string>)[l] ?? T(l)}. The main factor is ${T(f)}.`],
  [/^تركّز مرتفع جداً في (.+) \((\d+)% من المحفظة\) — [\s\S]*$/, "Very high concentration in $1 ($2% of portfolio) — any drop in it hits the portfolio hard."],
  [/^تركّز ملحوظ في (.+) \((\d+)%\) — [\s\S]*$/, "Notable concentration in $1 ($2%) — consider spreading wider."],
  [/^تركّز قطاعي: (\d+)% من المحفظة في قطاع (.+) — [\s\S]*$/, (_, n, s) => `Sector concentration: ${n}% of the portfolio in ${T(s)} — sector risk.`],
  [/^(.+) متراجع (-?\d+)% — راجع [\s\S]*$/, "$1 is down $2% — review your investment thesis."],
  [/^(.+): درجة سلامة مالية ضعيفة — [\s\S]*$/, "$1: weak financial health score — needs closer monitoring."],
  [/^(.+): مقيّم أعلى من قيمته العادلة [\s\S]*$/, "$1: valued above its fair value per analyst estimates."],
  [/^عدد الشركات قليل \((\d+)\) — [\s\S]*$/, "Few companies ($1) — limited diversification raises volatility."],
  [/^لا نبذة متاحة من المصدر[\s\S]*$/, "No description from the source — write one with the edit button"],
  [/^لا يتوفر تاريخ لهذا المؤشر حالياً[\s\S]*$/, "No history for this index yet — fetched once a day when the source is available"],
  [/^لا شموعَ لهذا الرمز على إطار (.+)\.$/, (_, f) => `No candles for this symbol on the ${T(f).toLowerCase()} timeframe.`],
  [/^يفتح بعد (\d+) س (\d+) د$/, "Opens in $1h $2m"],
  [/^(.+): تنبيه حوكمة$/, "$1: governance alert"],
  [/^(.+): مكسب غير محقق قوي$/, "$1: strong unrealized gain"],
  [/^(.+): تراجع ملحوظ$/, "$1: notable decline"],
  [/^مركزك في (.+) \(([^)]+)\) رابح بنسبة (-?[\d.]+)% — [\s\S]*$/, "Your position in $1 ($2) is up $3% — it may deserve a review."],
  [/^مركزك في (.+) \(([^)]+)\) متراجع بنسبة (-?[\d.]+)% — [\s\S]*$/, "Your position in $1 ($2) is down $3% — review your investment thesis."],
  [/^تضم المحفظة (\d+) شركة عبر (\d+) قطاع\.$/, "The portfolio holds $1 companies across $2 sectors."],
  [/^التوزيع الحالي قريب من خطتك المستهدفة بنسبة (\d+)%\.$/, "The current allocation is close to your target plan ($1% match)."],
  [/^هناك انحراف ملحوظ عن خطتك المستهدفة \(تطابق (\d+)%\)\.$/, "There is a notable deviation from your target plan ($1% match)."],
  [/^(\d+) شركة \((\d+)% من المحفظة\) لم تُحدَّد لها نسبة مستهدفة بعد\.$/, "$1 companies ($2% of the portfolio) have no target weight yet."],
  [/^أكبر مركز هو (.+) بوزن (\d+)% من المحفظة( — تركيز مرتفع يستدعي الانتباه)?\.$/, (_, n, w, hi) =>
    `The largest position is ${n} at ${w}% of the portfolio` + (hi ? " — a high concentration that calls for attention." : ".")],
  [/^يوجد (\d+) مركز متراجع بأكثر من 8%\.$/, "$1 positions are down more than 8%."],
  [/^العائد الحقيقي الكلي للمحفظة ([+-]?[\d.]+)% \(متضمناً التوزيعات والمنح\)\.$/, "The portfolio's total real return is $1% (including dividends and bonus shares)."],
  [/^رغم أن الأداء السعري المجرّد ([+-]?[\d.]+)%، أنتج أسلوبك \(توزيعات ومنح\) ([+-]?[\d.]+)% إضافية[\s\S]*$/,
    "Although pure price performance is $1%, your approach (dividends and bonus shares) added $2% as a cushion against market volatility — a real edge."],
  [/^أُضيفت (\d+)\+ نقطة للتقييم[\s\S]*$/, "$1+ points were added to the score for this actual performance against market conditions."],
  [/^خُصمت (\d+) نقطة بأثر محدود فقط[\s\S]*$/, "$1 points deducted with limited effect — a price decline may be a temporary market condition, not a flaw in the approach."],
  [/^بيانات عائد المحفظة الحقيقي الحالية غير منطقية[\s\S]*$/, "The portfolio's current real-return data is implausible (likely an incomplete deposit record), so it is excluded from the score for now."],
  [/^استرددت (\d+)% من رأس مالك المدفوع[\s\S]*?أُضيفت (\d+)\+ نقطة[\s\S]*$/, "You have recovered $1% of your paid-in capital through dividends, bonus shares and reinvestment — $2+ points added."],
  [/^([\d.,]+) سنة$/, "$1 years"],
  [/^تحليل (.+)$/, (_, x) => `Analysis — ${T(x)}`],
  [/^تقرير (.+)$/, "Report $1"],
];

const saved = new WeakMap<Node, string>();
const savedAttr = new WeakMap<Element, Record<string, string>>();
let observer: MutationObserver | null = null;
let applying = false;

export function translateString(t: string): string | null {
  const k = t.replace(/\s+/g, " ").trim();
  if (!k || !/[؀-ۿ]/.test(k)) return null;
  const whole = one(k);
  if (whole != null) return whole;
  // ‏D968: فقرةٌ من جملٍ مولَّدة (وصفُ المحفظة) — تُترجم جملةً جملة، ولا تُترجم إلا إن عُرفت كلُّها (لا فقرةَ نصفُها عربيّ)
  const parts = k.split(/(?<=[.!؟])\s+/);
  if (parts.length < 2) return null;
  const out = parts.map(x => (/[؀-ۿ]/.test(x) ? one(x) : x));
  return out.every(x => x != null) ? out.join(" ") : null;
}

function one(k: string): string | null {
  if (AR_EN[k]) return AR_EN[k];
  // ‏D968: الجملةُ نفسُها بنقطتها الختامية أو بدونها
  const k0 = k.replace(/[.。]$/, "");
  if (k0 !== k && AR_EN[k0]) return AR_EN[k0] + ".";
  for (const [re, rep] of AR_EN_PATTERNS) {
    if (!re.test(k)) continue;
    re.lastIndex = 0;
    // ‏D961: التاريخان بأسماء أيّامهما وشهورهما الإنجليزية — لا بنقلٍ حرفيّ
    if (rep === "@DATE") { const m = k.match(re)!; return `${EN_DAY[m[1]]}, ${m[2]} ${EN_MONTH[m[3]]} ${m[4]}`; }
    if (rep === "@HIJRI") { const m = k.match(re)!; return `${m[1]} ${EN_HIJRI[m[2]]} ${m[3]} AH`; }
    return typeof rep === "function" ? k.replace(re, rep as (...m: string[]) => string) : k.replace(re, rep);
  }
  return null;
}

function walk(root: Node) {
  // TreeWalker لا يُرجِع الجذر نفسه — لو أُضيفت عقدة نص مباشرة تُعالج هنا
  if (root.nodeType === Node.TEXT_NODE) {
    const tr = translateString(root.textContent || "");
    if (tr != null && tr !== root.textContent) {
      if (!saved.has(root)) saved.set(root, root.textContent || "");
      root.textContent = tr;
    }
    return;
  }
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n: Node | null;
  while ((n = tw.nextNode())) {
    const tr = translateString(n.textContent || "");
    if (tr != null && tr !== n.textContent) {
      if (!saved.has(n)) saved.set(n, n.textContent || "");
      n.textContent = tr;
    }
  }
  const attrs = ["placeholder", "title", "aria-label"];
  const els = root instanceof Element ? [root, ...root.querySelectorAll("[placeholder],[title],[aria-label]")] : [...(root as Document | DocumentFragment).querySelectorAll?.("[placeholder],[title],[aria-label]") ?? []];
  for (const el of els) {
    for (const a of attrs) {
      const v = el.getAttribute?.(a);
      if (!v) continue;
      const tr = translateString(v);
      if (tr != null && tr !== v) {
        const rec = savedAttr.get(el) || {};
        if (!(a in rec)) { rec[a] = v; savedAttr.set(el, rec); }
        el.setAttribute(a, tr);
      }
    }
  }
}

export function enableAutoEnglish() {
  if (observer) return;
  applying = true; walk(document.body); applying = false;
  observer = new MutationObserver(muts => {
    if (applying) return;
    applying = true;
    for (const m of muts) {
      if (m.type === "characterData" && m.target) {
        const tr = translateString(m.target.textContent || "");
        if (tr != null && tr !== m.target.textContent) {
          if (!saved.has(m.target)) saved.set(m.target, m.target.textContent || "");
          m.target.textContent = tr;
        }
      }
      m.addedNodes?.forEach(n => walk(n));
    }
    applying = false;
  });
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });
}

export function disableAutoEnglish() {
  observer?.disconnect(); observer = null;
  // استعادة الأصل العربي للعقد التي ما زالت حية
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n: Node | null;
  while ((n = tw.nextNode())) {
    const orig = saved.get(n);
    if (orig != null) n.textContent = orig;
  }
  document.querySelectorAll("[placeholder],[title],[aria-label]").forEach(el => {
    const rec = savedAttr.get(el);
    if (rec) for (const a of Object.keys(rec)) el.setAttribute(a, rec[a]);
  });
}