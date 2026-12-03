import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { registerSW } from "./registerSW";

import { applyOfficialNames } from "./data/saudiCompanies";
import { marketApi } from "./services/api";
import { getToken } from "./store/authStore";
import { bootIdentity } from "./lib/identity";

/* ‏D883: الجلسةُ القائمةُ تُوسَم صاحبةً لما في الجهاز — ووسمٌ لغيرها يُعيده إلى أصله قبل أوّل رسم */
try { bootIdentity(localStorage.getItem("sp_token")); } catch { /* وضعُ التصفّح الخاصّ */ }

/* أسماءُ «تداول» الرسمية تُطبَّق قبل الرسم (D520) — ومهلةٌ قصيرةٌ فلا
   ينتظر التطبيقُ خادماً بطيئاً؛ تعذّرُها يُبقي الدليلَ كما هو.
   ‏D878: وللجلسة وحدها — الزائرُ لا يُرسل للخادم شيئاً (كان يُرَدّ 401)، ومن دخل من الواجهة تُجلب له بعد الدخول (App). */
const names = getToken() ? Promise.race([
  marketApi.officialNames().then(r => applyOfficialNames(r.data?.data)).catch(() => 0),
  new Promise(res => setTimeout(res, 1500)),
]) : Promise.resolve(0);

const root = ReactDOM.createRoot(document.getElementById("root") as HTMLElement);
names.finally(() => root.render(<React.StrictMode><App /></React.StrictMode>));

// Service Worker: كاش أصول التطبيق فقط — لا يُخزَّن أي طلب بيانات مالية.
registerSW();
