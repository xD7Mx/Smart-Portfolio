#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1083): حالُ الوسيط كما يراها هو — متّصلٌ؟ ومنذ متى لا تجيب البوّابة (‏stale_since)، وآخرُ خطأ — قبل أيّ إعادة."""
import asyncio
import json
import sys

sys.path.insert(0, "/app")
from app.services import broker_ibkr as BK          # noqa: E402

print(json.dumps(asyncio.run(BK.health()), ensure_ascii=False))
