# -*- coding: utf-8 -*-
"""โหลด .env ไฟล์เดียวของโปรเจกต์ (TREND_ENV_FILE > main/.env > โฟลเดอร์แม่) + ตั้ง stdout เป็น utf-8 - import ก่อนโมดูลที่อ่านคีย์ API

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""
import os
import sys
from pathlib import Path

from trendlab.core.paths import PROJECT_ROOT

# 🆕 (2026-09-22) PROJECT_ROOT = main/ เสมอ - ทุกอย่างที่ไปป์ไลน์ใช้อยู่ใน main/ แล้ว (.env, config/,
# ส่วนที่ใช้จริงของ trend_final.py/trend_final_v2.py) ไม่ต้องเดินขึ้นไปหา trend_final.py ที่ root อีกต่อไป
# (เดิมเดินขึ้นไปหา - ดู docstring ด้านบน) ต้นฉบับไม่ถูกแก้ ย้ายไปเก็บใน _archive/ แล้ว
def _find_env_file():
    """🆕 (2026-09-26) .env ไฟล์เดียวที่ใช้: TREND_ENV_FILE (backend ของ GI_CH ตั้งให้ตอนเรียกไปป์ไลน์) > .env ของ repo นี้
    > .env ของโฟลเดอร์แม่ - repo นี้วางอยู่ที่ GI_CH/trend_pipeline/ และใช้ .env ของ GI_CH ร่วมกัน จึงไม่ต้องมี .env
    ของตัวเอง ส่วนคนที่ clone ไปใช้เดี่ยวๆ ยังวาง .env ไว้ที่ repo นี้ได้เหมือนเดิม"""
    explicit = os.environ.get("TREND_ENV_FILE")
    if explicit:
        return Path(explicit)
    for candidate in (PROJECT_ROOT / ".env", PROJECT_ROOT.parent / ".env"):
        if candidate.exists():
            return candidate
    return PROJECT_ROOT / ".env"


ENV_FILE = _find_env_file()
from dotenv import load_dotenv  # noqa: E402
load_dotenv(dotenv_path=ENV_FILE)


# SERPAPI_KEY หลายคีย์ไม่ได้จัดการที่นี่ - common/serpapi_keys.py อ่านรายการทั้งหมดจาก ENV_FILE แล้วสลับคีย์เองเมื่อโควตาหมด
# (ตอน merge 2026-10-26 ตัดโค้ด "เลือกคีย์ quota มากสุดแล้วตั้ง SERPAPI_KEY เป็นคีย์เดียว" ของอีกสายพัฒนาออก เพราะจะทับรายการคีย์ที่นั่น)
# .env ของ GI_CH ใช้ชื่อ APIFY_KEY - ไปป์ไลน์อ่าน APIFY_API_KEY (ไม่ตั้งชื่อนี้ใน .env ของ GI_CH เพราะโค้ด HC ของ GI_CH
# อ่าน APIFY_API_KEY ก่อน APIFY_KEY ถ้าตั้งจะไปเปลี่ยนคีย์ที่ GI_CH ใช้)
if not os.environ.get("APIFY_API_KEY") and os.environ.get("APIFY_KEY"):
    os.environ["APIFY_API_KEY"] = os.environ["APIFY_KEY"]

# ตั้ง stdout เป็น utf-8 เพราะ console ไทยบน Windows เป็น cp874 ทำให้ print ภาษาไทย/emoji crash
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
