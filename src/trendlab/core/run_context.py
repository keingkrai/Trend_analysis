# -*- coding: utf-8 -*-
"""รอบที่กำลังรัน: TREND_RUN_ID -> OUTPUTS (output/runs/<run_id>/), CHECKPOINTS (cache ข้ามรอบ), หัวข้อ/จำนวนปี (prompt_run_config), รอบต้นทางของโหมดอัปเดต (refresh_source_dir)

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""
import atexit
import os
from datetime import datetime

from trendlab.core.paths import CACHE_DIR, PACKAGE_DIR, RUNS_DIR, SCRATCH_DIR  # noqa: E402

# 🆕 (2026-11-30) ตำแหน่งโฟลเดอร์มาจาก trendlab.core.paths ที่เดียว (restructure Phase 1) - PROJECT_ROOT = main/ ,
# TOOL_DIR = แพ็กเกจ src/trendlab/ (ชื่อเดิมคงไว้ให้โค้ดที่ยัง import อยู่)
TOOL_DIR = PACKAGE_DIR
WORKSPACE = TOOL_DIR  # ชื่อเดิม เก็บไว้เผื่อโค้ดเก่าที่ยัง import WORKSPACE อยู่ (ไม่มีใครใช้จริง ณ ตอนนี้)

# 🆕 (2026-11-30 restructure Phase 4) รอบจริงอยู่ใต้ output/runs/ ; รอบ adhoc_* อยู่ใต้ output/scratch/ (ดู core.paths.run_dir)
_OUTPUT_ROOT = RUNS_DIR
_RUN_ID = os.environ.get("TREND_RUN_ID") or f"adhoc_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
# 🆕 (2026-09-15) sentinel พิเศษ "_legacy_flat" - ชี้ OUTPUTS ไปที่ output/ ตรงๆ ไม่มี run_id subfolder
# ใช้กับผลรันจริงที่มีอยู่ก่อนระบบแยกรอบ (2026-09-11) จะมีถึง (เก็บแบนๆ ที่ output/ root) - main.py's
# โหมด 2 (ค้นหาแบรนด์จากรอบที่มีอยู่แล้ว โดยไม่ต้องรันเทรนด์ใหม่) ใช้ค่านี้เวลาผู้ใช้เลือกชุดข้อมูลเก่านี้
# ไม่กระทบพฤติกรรมเดิมเลยถ้าไม่ได้ตั้ง TREND_RUN_ID=_legacy_flat ตรงๆ
if _RUN_ID == "_legacy_flat":
    OUTPUTS = _OUTPUT_ROOT
elif _RUN_ID.startswith("adhoc_"):
    OUTPUTS = SCRATCH_DIR / _RUN_ID   # รันสคริปต์เดี่ยวโดยไม่ตั้ง TREND_RUN_ID - ไม่ปนกับรอบจริง
else:
    OUTPUTS = _OUTPUT_ROOT / _RUN_ID  # ผลลัพธ์เฉพาะรอบนี้ (ดู docstring ด้านบน)
OUTPUTS.mkdir(parents=True, exist_ok=True)

# 🆕 (2026-09-16) โฟลเดอร์ adhoc_* ที่ไม่มีไฟล์เลยตอนจบโปรเซส ให้ลบตัวเองทิ้ง - ทุกครั้งที่สคริปต์เดี่ยวๆ
# หรือชุดเทส import ไฟล์นี้โดยไม่ได้ตั้ง TREND_RUN_ID จะเกิดโฟลเดอร์ว่างเพิ่ม 1 อันทันทีตั้งแต่ตอน import
# (สะสมไป 72 อันแล้วครั้งหนึ่ง ต้องมาไล่ลบมือ) - **ไม่ย้ายไปสร้างตอนเขียนไฟล์จริงแทน** เพราะมีสคริปต์ 25 ไฟล์
# ที่ open(OUTPUTS / "...", "w") ตรงๆ โดยไม่ได้ mkdir เอง ถ้าเอาการสร้างข้างบนออกจะพังตอนเซฟผลท้ายรอบ
# (เสียทั้งรอบรันที่ใช้เวลาเป็นชั่วโมง) - ลบตอนจบจึงปลอดภัยกว่า: ระหว่างรันโฟลเดอร์ยังอยู่ตลอดเหมือนเดิม และ
# os.rmdir() ลบได้เฉพาะโฟลเดอร์ที่ว่างจริงเท่านั้น ถ้ามีผลลัพธ์อยู่ข้างในแม้แต่ไฟล์เดียวจะไม่แตะเลย
if _RUN_ID.startswith("adhoc_"):
    def _remove_run_dir_if_empty(_path=OUTPUTS):
        try:
            os.rmdir(_path)
        except OSError:
            pass  # มีไฟล์ผลลัพธ์อยู่ข้างใน (หรือโดนลบไปแล้ว) - ปล่อยไว้ตามเดิม

    atexit.register(_remove_run_dir_if_empty)

CHECKPOINTS = CACHE_DIR  # cache ข้ามรอบ (ไม่ขึ้นกับหัวข้อ) - แบนๆ เสมอ ไม่แยกตามรอบ
CHECKPOINTS.mkdir(parents=True, exist_ok=True)


def prompt_run_config(default_topic="beauty and personal care trends", default_years=3,
                       ask_years=False):
    """ถาม topic (+ จำนวนปีคาดการณ์ ถ้า ask_years=True) จากผู้ใช้ตอนรันสคริปต์

    ลำดับการหาค่า (ทั้ง topic และ years):
      1. env var  (TREND_TOPIC / TREND_YEARS)  — สำหรับรัน non-interactive / background job
      2. input()  — ถ้ารันแบบ interactive (มี TTY)
      3. default  — ถ้า input ว่าง หรือ EOF/OSError (เช่นรันใน background ที่ stdin ปิด)

    คืน (topic: str, horizon_months: int)  โดย horizon_months = years * 12
    (ask_years=False → horizon_months = default_years*12 เสมอ ไม่ถาม — สาย stream ไม่ได้ใช้ค่านี้)
    """
    topic = (os.getenv("TREND_TOPIC") or "").strip()
    if not topic:
        try:
            topic = input(f"📝 หัวข้อที่ต้องการวิเคราะห์เทรนด์ [{default_topic}]: ").strip()
        except (EOFError, OSError):
            topic = ""
    topic = topic or default_topic

    years = default_years
    if ask_years:
        raw = (os.getenv("TREND_YEARS") or "").strip()
        if not raw:
            try:
                raw = input(f"📅 คาดการณ์ล่วงหน้ากี่ปี [{default_years}]: ").strip()
            except (EOFError, OSError):
                raw = ""
        if raw:
            try:
                years = max(1, int(raw))
            except ValueError:
                print(f"  ⚠️ '{raw}' ไม่ใช่จำนวนเต็ม - ใช้ default {default_years} ปี")

    print(f"  ▶ หัวข้อ: '{topic}'" + (f"  |  คาดการณ์ {years} ปี ({years * 12} เดือน)" if ask_years else ""))
    return topic, years * 12


# 🆕 (2026-10-07) โหมดอัปเดตรอบเดิม (main.py โหมด 3): รอบใหม่ใช้เทรนด์ + คีย์เวิร์ดของรอบต้นทาง (สำเนาผล ①-⑤) ต่างแค่
# Google Trends ที่ดึงใหม่ - main.py ตั้ง env นี้เป็นชื่อโฟลเดอร์รอบต้นทาง ⑪ ใช้จุดเด่นเดิม ⑫ ใช้เหตุผลจับคู่สินค้าเดิม
REFRESH_ENV = "TREND_REFRESH_FROM"


def refresh_source_dir():
    """โฟลเดอร์รอบต้นทางของโหมดอัปเดต - None ถ้าไม่ได้ตั้ง env (รันปกติ) / ตั้งแต่หาโฟลเดอร์ไม่เจอ = หยุด (ถ้าปล่อยผ่าน
    ⑪ จะเรียก LLM สกัดจุดเด่นใหม่ทุกเทรนด์เงียบๆ ผลไม่ใช่ "ต่างแค่ Google Trends" อย่างที่ตั้งใจ)"""
    name = (os.getenv(REFRESH_ENV) or "").strip()
    if not name:
        return None
    path = _OUTPUT_ROOT / name
    if not path.is_dir():
        raise SystemExit(f"❌ {REFRESH_ENV}='{name}' แต่ไม่มีโฟลเดอร์ {path}")
    return path
