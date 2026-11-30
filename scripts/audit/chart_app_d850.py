#!/usr/bin/env python3
"""حارسُ D850 — تطبيقُ الرسم المستقلّ (المالك 2026-11-30): «اختصارٌ ينزل لي على الآيفون… فقط يظهر لي الرسمُ البيانيّ كتريدينج فيو… مؤشّراتُنا
وقوائمُنا الخاصة… تطبيقٌ منبثقٌ يخصّ الرسمَ وحده، خارج التطبيق بشكلٍ منفصل».
  ١ مسارُ «/chart-app» خارج إطار التطبيق وخلف الجلسة نفسِها، والدخولُ يعود إليه، ولا يصير صفحةَ البداية للتطبيق الأمّ.
  ٢ له بيانُ تطبيقٍ مستقلٌّ (اسمٌ وأيقونةٌ وبدايةٌ خاصّة) وأيقوناتٌ بمقاساتها، والصفحةُ تبدّل البيانَ والأيقونةَ والاسمَ وتُعيدها عند المغادرة.
  ٣ المحتوى غرفةُ التداول نفسُها (فالمؤشّراتُ والقوائمُ والرسمُ محفوظةٌ ومتزامنة)، والرسمُ قبل القوائم على الجوال، وحوافُّ الآيفون محترمة.

    python3 scripts/audit/chart_app_d850.py
"""
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
F = ROOT / "frontend"
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


app = (F / "src/App.tsx").read_text(encoding="utf-8")
check('<Route path="/chart-app" element={<ChartAppGate />} />' in app
      and app.index('<Route path="/chart-app"') < app.index("<Route element={<AuthGate />}>")
      and '<Navigate to="/login" state={{ from: "/chart-app" }} replace />' in app
      and 'path.startsWith("/chart-app")) return;' in app,
      "١ «/chart-app» خارج إطار التطبيق وخلف الجلسة، والدخولُ يعود إليه، ولا يصير صفحةَ البداية")
man = json.loads((F / "public/chart.webmanifest").read_text(encoding="utf-8"))


def png_size(p):
    b = p.read_bytes()
    return struct.unpack(">II", b[16:24]) if b[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


sizes = {p.name: png_size(p) for p in (F / "public/icons/chart").glob("*.png")}
check(man.get("start_url") == "/chart-app" and man.get("display") == "standalone" and man.get("short_name") == "الرسم"
      and man.get("id") == "/chart-app" and man.get("lang") == "ar" and man.get("dir") == "rtl"
      and sizes.get("icon-192.png") == (192, 192) and sizes.get("icon-512.png") == (512, 512) and sizes.get("apple-touch-icon.png") == (180, 180),
      "٢ بيانُ تطبيقٍ مستقلٌّ باسمه وبدايته، وأيقوناتُه بمقاساتها")
pg = (F / "src/pages/ChartAppPage.tsx").read_text(encoding="utf-8")
check('set(\'link[rel="manifest"]\', "href", "/chart.webmanifest?v=1")' in pg and "apple-touch-icon" in pg and 'apple-mobile-web-app-title"]\', "content", "الرسم")' in pg
      and "undo.forEach(f => f())" in pg,
      "٢ الصفحةُ تبدّل البيانَ والأيقونةَ والاسمَ وتُعيدها عند المغادرة")
css = (F / "src/styles/globals.css").read_text(encoding="utf-8")
check('import("../components/market/TradeRoom")' in pg and "<TradeRoom />" in pg and "MainLayout" not in pg
      and "@media (max-width: 1023px) { .chartapp .troom-chart { order: -1; } }" in css and "env(safe-area-inset-top)" in css.split(".chartapp {")[1].split("}")[0],
      "٣ المحتوى غرفةُ التداول نفسُها، والرسمُ قبل القوائم على الجوال، وحوافُّ الآيفون محترمة")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)
