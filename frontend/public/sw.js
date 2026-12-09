/* ══════════════════════════════════════════════════════════════════════
   Service Worker — «المحفظة الذكية»

   قاعدة حاكمة واحدة تحكم كل سطر هنا:
   **لا يُخزَّن أي طلب بيانات مالية إطلاقاً.**
   كاش البيانات المالية خطر حقيقي: يعرض سعراً/رصيداً قديماً كأنه حيّ، وهذا
   أسوأ من عدم العرض. لذلك كل ما تحت /api/ يمرّ للشبكة مباشرةً بلا وسيط،
   ولا يُكتب في أي كاش تحت أي ظرف.

   ما يُخزَّن: أصول التطبيق فقط (JS/CSS/خطوط/أيقونات) — وهي مُبصَّمة بالهاش
   من Vite فلا تتعارض نسخة بأخرى.

   الاستراتيجيات:
     • الأصول المُبصَّمة (assets/*)  → Cache-First (لا تتغيّر أبداً لنفس الاسم)
     • مستند HTML                    → Network-First مع رجوع للكاش عند الانقطاع
     • /api/*                        → شبكة فقط، بلا كاش، بلا اعتراض تخزيني
   ══════════════════════════════════════════════════════════════════════ */

const VERSION = "sp-v1";
const SHELL_CACHE = `${VERSION}-shell`;
const ASSET_CACHE = `${VERSION}-assets`;

// الحدّ الأدنى الذي يجعل التطبيق يُقلع بلا شبكة.
const SHELL = ["/", "/index.html", "/manifest.webmanifest"];

// ‏D915 (التدقيق F-19): كاشُ الأصول لا يُقلَّم أبداً — ‏VERSION ثابتٌ فلا يحذف التفعيلُ شيئاً، وكلُّ نشرٍ يضيف ملفّاتٍ بأسماءٍ
// جديدة (بصمةُ البناء) وتبقى القديمةُ إلى الأبد في تخزين الجهاز. فيبقى الأحدثُ وحده (بترتيب الإضافة)، وما حُذف يُجلب من
// الشبكة إن طُلب — لا يتعطّل شيء. والتقليمُ لا يرمي خطأً أبداً.
const ASSET_MAX = 300;
let trimming = null;
function trimAssets() {
  if (trimming) return trimming;
  trimming = caches.open(ASSET_CACHE)
    .then((c) => c.keys().then((keys) =>
      Promise.all(keys.slice(0, Math.max(0, keys.length - ASSET_MAX)).map((k) => c.delete(k)))))
    .catch(() => undefined)
    .then(() => { trimming = null; });
  return trimming;
}

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(SHELL_CACHE)
      .then((c) => c.addAll(SHELL).catch(() => undefined))
      // لا ننتظر إغلاق كل التبويبات: التحديث يُفعَّل فور قبول المستخدم.
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))
      ))
      .then(trimAssets)
      .then(() => self.clients.claim())
  );
});

/** هل هذا طلب بيانات؟ (لا يُخزَّن أبداً) */
function isData(url) {
  return url.pathname.startsWith("/api/");
}

/** هل هذا أصل مُبصَّم بالهاش من البناء؟ */
function isHashedAsset(url) {
  return url.pathname.startsWith("/assets/")
    || /\.(woff2?|ttf|png|svg|jpg|jpeg|webp|ico)$/i.test(url.pathname);
}

self.addEventListener("fetch", (event) => {
  const req = event.request;

  // لا نتدخّل إطلاقاً في: غير GET · نطاقات أخرى · أي طلب بيانات.
  if (req.method !== "GET") return;
  let url;
  try { url = new URL(req.url); } catch { return; }
  if (url.origin !== self.location.origin) return;
  if (isData(url)) return;                    // ← البيانات المالية: شبكة فقط

  // الأصول المُبصَّمة: من الكاش فوراً، وتُخزَّن عند أول جلب.
  if (isHashedAsset(url)) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === "basic") {
          const copy = res.clone();
          caches.open(ASSET_CACHE).then((c) => c.put(req, copy)).then(trimAssets).catch(() => {});
        }
        return res;
      }).catch(() => hit))
    );
    return;
  }

  // التنقّل/المستند: الشبكة أولاً (ليصل أحدث إصدار)، والكاش شبكة أمان
  // عند الانقطاع فقط — فلا يعلق المستخدم على شاشة خطأ المتصفح.
  // ‏D910 (التدقيق F-30): كان يُخزَّن أيُّ ردٍّ قشرةً للتطبيق — وصفحةُ 502/504 أثناء النشر تصير قشرتَه بلا شبكة. فلا يُخزَّن
  // إلا مستندٌ سليم (‏200 · من نطاقنا · ‏text/html)، وخطأُ الخادم (‏5xx) يُقدَّم بدلَه آخرُ قشرةٍ سليمة إن وُجدت
  if (req.mode === "navigate" || req.headers.get("accept")?.includes("text/html")) {
    event.respondWith(
      fetch(req).then((res) => {
        const html = (res.headers.get("content-type") || "").includes("text/html");
        if (res.ok && res.type === "basic" && html) {
          const copy = res.clone();
          caches.open(SHELL_CACHE).then((c) => c.put("/index.html", copy)).catch(() => {});
          return res;
        }
        if (res.status >= 500) return caches.match("/index.html").then((r) => r || res);
        return res;
      }).catch(() => caches.match("/index.html").then((r) => r || Response.error()))
    );
  }
});

// تفعيل فوري بناءً على طلب الواجهة (بعد موافقة المستخدم على التحديث).
self.addEventListener("message", (e) => {
  if (e.data === "SKIP_WAITING") self.skipWaiting();
});

// ‏D995 (المالك 2026-12-09: «يصل للجوال كإشعارٍ منسدلٍ من الأعلى على الآيفون مثل أيّ رسالة»): تنبيهُ السعر يصل مشفّراً من الخادم عبر خدمة
// إشعارات الجهاز فيُعرض إشعاراً منسدلاً؛ ولمسُه يفتح رسمَ الرمز في التطبيق (نافذتُه المفتوحة إن وُجدت).
self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { title: "المحفظة الذكية", body: e.data ? e.data.text() : "" }; }
  const title = d.title || "المحفظة الذكية";
  e.waitUntil(self.registration.showNotification(title, {
    body: d.body || "", tag: d.tag || undefined, renotify: !!d.tag, icon: "/icons/icon-192.png", badge: "/icons/icon-192.png",
    dir: "rtl", lang: "ar", data: { url: d.url || "/" },
  }));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || "/", self.location.origin).href;
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((ws) => {
    for (const w of ws) { if ("focus" in w) { w.navigate ? w.navigate(url).then(() => w.focus()).catch(() => w.focus()) : w.focus(); return; } }
    return self.clients.openWindow ? self.clients.openWindow(url) : undefined;
  }));
});
