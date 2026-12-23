import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { WIDGET_RELEASE, WIDGET_TEMPLATE, WIDGET_VERSION } from "./src/lib/widgetScript";

// ‏D950: كلُّ بناءٍ ينشر آخرَ قالبٍ لسكربت ويدجت الآيفون ونسختَه — فيحدّث الويدجتُ نفسَه بضغطة (‏.txt و‏.json لا تُخبَّأ أسبوعاً كالـ‏.js)
const widgetUpdate = {
  name: "widget-update",
  generateBundle(this: { emitFile: (f: { type: "asset"; fileName: string; source: string }) => void }) {
    this.emitFile({ type: "asset", fileName: "widget/template.txt", source: WIDGET_TEMPLATE });
    this.emitFile({ type: "asset", fileName: "widget/version.json", source: JSON.stringify({ v: WIDGET_VERSION, ...WIDGET_RELEASE }) });
  },
};

export default defineConfig({
  // ‏D1109: خادما معاينةٍ معاً في لجنة الفحص لكلٍّ كاشُ اعتماديّاته — ولا أثرَ له في البناء المنشور
  cacheDir: (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env.SP_VITE_CACHE || "node_modules/.vite",
  plugins: [react(), widgetUpdate],
  build: {
    outDir: "build",
    rollupOptions: {
      output: {
        // Split the heaviest stable libraries into their own long-cached
        // chunks so app-code updates don't re-download ~1MB every release.
        manualChunks: {
          react: ["react", "react-dom", "react-router-dom"],
          charts: ["recharts"],
          vendor: ["axios", "@tanstack/react-query", "lucide-react", "html-to-image"],
        },
      },
    },
  },
  server: {
    port: 3000,
    // خادمُ التطوير وحده: تُهيَّأ الصفحاتُ عند تشغيله لا عند أوّل فتح — ولا أثرَ له في البناء المنشور
    warmup: { clientFiles: ["./src/main.tsx", "./src/pages/*.tsx"] },
  },
});
