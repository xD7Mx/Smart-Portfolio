#!/usr/bin/env python3
"""كاشفُ D902 الحيّ — يقرأ من «تداول» الآن ما تقرؤه مهمّةُ 15:14 (جدولُ التوزيعات ثمّ الملكيةُ الأجنبية لكلّ شركة)، ثمّ يحسب الجدولين ويطبعهما.

يكتب ما تكتبه المهمّةُ نفسُها في المخزن (‏div:tadawul: · fo:) لا غير، ولا يمسّ القاعدة. يُشغَّل بالاسم صراحةً حين يُراد التحقّقُ قبل أوّل جلسة:

    docker exec sp_backend python /app/scripts/audit/deliver_d902_live.py
"""
import os
import runpy
import sys

os.environ["SP_D902_FETCH"] = "all"
sys.argv = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "deliver_d902_probe.py")]
runpy.run_path(sys.argv[0], run_name="__main__")
