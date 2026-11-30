# -*- coding: utf-8 -*-
"""
Thin orchestrator — รันไปป์ไลน์ v2 ทั้งชุด (①-⑮) ตามลำดับด้วยคำสั่งเดียว

**ไม่แก้โค้ดข้างในสคริปต์ไหนเลย** — แค่เรียกแต่ละสคริปต์ที่มีอยู่แล้ว (proven, ทดสอบผ่านแล้วทุกตัว)
ตามลำดับที่ถูกต้อง ผ่าน subprocess เหมือนรันมือทุกประการ - ดู src/trendlab/README.md ตาราง "①-⑮ ทำอะไร"
สำหรับรายละเอียดว่าแต่ละสคริปต์ทำอะไร/เซฟผลที่ไหน

ถามหัวข้อ + จำนวนปีพยากรณ์ **ครั้งเดียวตอนเริ่ม** แล้วส่งต่อเป็น env var (TREND_TOPIC/TREND_YEARS)
ให้ทุกสคริปต์ย่อยใช้ค่าเดียวกัน (ของเดิมแต่ละสคริปต์ถามเองทุกตัวผ่าน prompt_run_config() -
ตั้ง env ไว้ล่วงหน้าจะข้ามการถามอัตโนมัติ)

**⚠️ ⑦ (SerpAPI) และ ⑩ (รอบค้นพบเพิ่ม) เสียโควตา SerpAPI จริง** - สคริปต์เดิมเช็ค quota เองอยู่แล้ว
ก่อนยิงจริง (หยุดเองถ้าไม่พอ) แต่ควรรู้ไว้ก่อนกด

🆕 (2026-09-11) ย้ายจาก workspace/main.py มาไว้ที่ root ตามโครงสร้างใหม่ /tool + /output + main.py
(เดิม workspace/ = ตอนนี้คือ src/trendlab/, เดิม workspace/outputs/ = ตอนนี้คือ output/ ที่ root)

🆕 (2026-09-12) แต่ละรอบรันเก็บผลแยกโฟลเดอร์ตาม "หัวข้อ_วันเวลา" (`output/runs/<run_id>/`) ไม่เขียนทับรอบเก่า
อีกต่อไป - ตั้ง env TREND_RUN_ID ให้ทุก stage ใช้ค่าเดียวกัน (bootstrap.py เป็นคนอ่านค่านี้ไปคำนวณ OUTPUTS)

🆕 (2026-09-15) เพิ่มเมนูเลือกโหมดตอนเริ่ม ตามที่เจ้าของงานขอ:
  1. รันเทรนด์ทั้งชุด (①-⑮) - พฤติกรรมเดิมทุกประการ ไม่เปลี่ยนอะไรเลย
  2. ค้นหาแบรนด์สินค้าในเทรนด์ (⑬ อย่างเดียว) - ใช้ผล ⑪/⑫ ของรอบที่มีอยู่แล้ว ไม่ต้องรันเทรนด์ใหม่
     (⑬ ไม่เคยผูกกับการรันเทรนด์ใหม่จริงๆ อยู่แล้ว - ใช้ embedding checkpoint ที่แคชไว้ + trend
     profile ของรอบใดรอบหนึ่งที่เลือก) ให้เลือกว่าจะเช็คกับรอบไหน (list โฟลเดอร์ output/ ที่มี
     ⑪ output จริงให้เลือก, default = รอบล่าสุด, รวมชุดข้อมูลเก่าก่อนมีระบบแยกรอบด้วยถ้ามี - ดู
     bootstrap.py's "_legacy_flat" sentinel)
  --topic/--years ยังใช้ได้เหมือนเดิมสำหรับรันอัตโนมัติ (ข้ามเมนูไปโหมด 1 ตรงๆ)

🆕 (2026-09-30) เลิกวาดกราฟสรุปของรอบ (Plot_bump_chart.py / Plot_trend_map.py ใช้ค่าพยากรณ์ z-score และ Z_Delta
ที่เจ้าของงานให้เอาออก) - --skip-plots ยังรับได้แต่ไม่มีผล

🆕 (2026-09-25) ⑯ รายงาน PDF 2 ไฟล์ อังกฤษ + ไทย (เฉพาะเทรนด์ ไม่มีหน้าแบรนด์/⑬) รันท้ายโหมด 1 - ข้ามด้วย
--skip-pdf / สร้างใหม่ทีหลังด้วย `python -m trendlab.reports.trend.build_pdf_report --run <ชื่อรอบ>`

🆕 (2026-11-02) --pptx: ⑯ และ ⑰ สร้าง PowerPoint (.pptx) แก้ไขได้ข้างไฟล์ PDF ทุกไฟล์ (ชื่อเดียวกัน นามสกุล .pptx, อังกฤษ + ไทย) จาก HTML ชุดเดียวกัน
(Chromium อ่านเลย์เอาต์ -> python-pptx, src/trendlab/reports/shared/pptx_export.py) - ไม่บังคับ พังแล้ว PDF ออกตามปกติ ; ตั้ง env TREND_PPTX=1 แทนก็ได้ ;
สร้างทีหลังได้ด้วย `python -m trendlab.reports.trend.build_pdf_report --run <ชื่อรอบ> --pptx` (และ build_brand_report.py / build_category_dive.py /
build_brand_category_report.py / market_report/build_market_report.py ที่มี --pptx เหมือนกัน)

🆕 (2026-10-28) รอบสาย Search: ⑯ มี "ส่วนที่ 2 เจาะรายหมวดของ Google" ต่อท้ายหน้าเทรนด์อยู่ในไฟล์เดียวกัน (ไม่มีขั้นแยก) - เล่มแยกเฉพาะส่วนนี้สร้างเองได้ด้วย
`python -m trendlab.reports.category_dive.build_category_dive --run <ชื่อรอบ>`

🆕 (2026-09-26) ⑰ รายงานแบรนด์ x เทรนด์ PDF (อังกฤษ + ไทย) 1 ไฟล์ต่อแบรนด์ - สร้างต่อจาก ⑬ ของแต่ละแบรนด์ในลูปถามแบรนด์
ทั้งโหมด 1 และโหมด 2 (โหมด 1 ข้ามด้วย --skip-pdf) / สร้างใหม่ทีหลังด้วย
`python -m trendlab.reports.brand.build_brand_report --run <ชื่อรอบ> --brand <แบรนด์>`
🆕 (2026-10-14) ⑱ รวมเข้า ⑰ แล้ว (หน้าสินค้าต่อเทรนด์ของ ⑰ ใช้หน้าตาเดียวกับ ⑱ เดิม) - ไปป์ไลน์ไม่สร้าง ⑱ แยกอีก (สคริปต์ยังสร้างเองได้):
🆕 (2026-10-05) ⑱ รายงานหมวด x ระดับราคา (อังกฤษ + ไทย) ต่อจาก ⑰ ในลูปเดียวกัน - รันลูกค้า 1 ครั้งได้ 2 รายงาน /
`python -m trendlab.reports.brand.build_brand_category_report --run <ชื่อรอบ> --brand <แบรนด์>`

🆕 (2026-10-07) โหมด 3 อัปเดตรอบเดิมด้วย Google Trends ล่าสุด: เลือกรอบที่มีอยู่แล้ว -> สร้างรอบใหม่ (โฟลเดอร์ใหม่ ไม่แตะรอบเดิม)
ที่สำเนาผล ①-⑤ ของรอบเดิม (เทรนด์ + คีย์เวิร์ดเหมือนเดิมทุกตัวอักษร) แล้วรัน ⑦ เป็นต้นไปตามปกติ - หัวข้อ / จำนวนปี / Top N ใช้ของ
รอบเดิม, ⑪ ใช้จุดเด่นเดิม และ ⑫ ใช้เหตุผลจับคู่สินค้าเดิม (env TREND_REFRESH_FROM) รายงานจึงต่างแค่ส่วนที่มาจาก Google Trends
ต่อด้วย ⑬ ⑰ ของแบรนด์ที่รอบเดิมมีผลอยู่ ไม่มีหน้าเทียบกับรอบเดิม (เจ้าของงานเลือก: ได้ไฟล์ชุดใหม่แบบรันปกติ)

🆕 (2026-10-26) ⑳ ส่งออกผลของรอบให้ LLM (brief ต่อลูกค้า + ตารางรวมลูกค้า/เทรนด์ CSV + SQLite) รันอัตโนมัติ **ครั้งเดียว** หลัง ⑰ ของทุกแบรนด์ในรอบ
ทั้งโหมด 1/2/3 (ส่งออกทุกแบรนด์ที่มีผล ⑰ ในโฟลเดอร์รอบ จึงไม่รันต่อแบรนด์) - ข้ามเมื่อไม่ได้รัน ⑰ (ไม่มีแบรนด์ / --skip-pdf) ; ไม่เรียก API ไม่บังคับ /
รันเองด้วย `python -m trendlab.export.export_llm_data --run <ชื่อรอบ>`

🆕 (2026-10-27) ①-⑤ เปลี่ยนจาก 3 สาย Paper / Social / News เป็นสาย Search (Google Trends คำค้นที่กำลังขึ้นรายหมวด,
src/trendlab/streams/search/search_stream.py) ตามที่เจ้าของงานสั่ง - เริ่มจากสิ่งที่คนค้นเพิ่มขึ้นจริงทุกหมวด ไม่ใช้หัวข้อตั้งต้นค้นหา
(หัวข้อยังถามไว้ใช้ตั้งชื่อรอบ) มีจุดหยุดให้ตรวจรายชื่อเทรนด์ก่อน ⑦ (streams_search_candidates.csv) / ⑩ ใช้กับ 3 สายเดิมเท่านั้น
จึงไม่ถามในรอบใหม่ / โหมด 2-3 และการสร้างรายงานใหม่ของรอบเก่ายังใช้ผล 3 สายเดิมของรอบนั้นได้ตามเดิม (common/streams.py)

🆕 (2026-11-30) ถอดโหมด 1 (รันเทรนด์ worldwide ทั้งชุด ①-⑮ + ⑩ รอบค้นพบเพิ่ม) ตามที่เจ้าของงานสั่ง - ต่อไปจะทำเทรนด์แยกรายโซน
--topic / --years / --skip-discovery ถอดตามไปด้วย ; STAGES ยังอยู่เพราะโหมดอัปเดตรอบเดิมใช้ตั้งแต่ ⑦
🆕 (2026-11-30) เรียงเลขโหมดใหม่: 1 เทรนด์ไทย / 2 อัปเดตรอบเดิม / 3 ค้นหาแบรนด์ / 4 เจาะเรื่อง
**หมายเหตุประวัติด้านบนและ docstring ที่ลงวันที่ก่อนหน้านี้ใช้เลขเดิม**: โหมด 2 เดิม = 3 ใหม่ (แบรนด์), 3 เดิม = 2 ใหม่ (อัปเดต),
4 เดิม = 1 ใหม่ (ไทย), 5 เดิม = 4 ใหม่ (เจาะเรื่อง)
(สคริปต์ของแต่ละขั้นยังอยู่ครบ ไม่ได้ลบ - รอบเก่าสร้างรายงานใหม่ / โหมด 2-3 ได้ตามเดิม)

🆕 (2026-11-30 restructure Phase 7) ย้ายจาก main.py มาเป็น trendlab/cli.py + คำสั่งย่อย (main.py เหลือตัวเรียก):

Usage (`trend` = `python -m trendlab` = `python main.py`):
    trend                              # เมนูเลือกโหมด 1-4 (Enter = 1)
    trend thai [--top-n 10]            # โหมด 1 เทรนด์ประเทศไทย (= --thai)
    trend refresh <รอบ>                # โหมด 2 อัปเดตรอบเดิม (= --refresh <รอบ>) ไม่ต้องตอบเมนู/ยืนยัน
    trend brand                        # โหมด 3 ค้นหาแบรนด์ในเทรนด์
    trend focus "กันแดด"               # โหมด 4 เจาะเรื่อง (= --focus) -> Excel + PDF + PowerPoint
    trend runs                         # รายชื่อรอบใน output/runs/
    trend report <ชนิด> [ตัวเลือก]       # สร้าง/ตรวจรายงานของรอบที่มีอยู่ (REPORT_MODULES) เช่น trend report trend --run <รอบ> --pptx
    --pptx                             # + PowerPoint (.pptx) ข้างรายงาน PDF ของ ⑯ ⑰
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from trendlab.core.paths import PACKAGE_DIR, PROJECT_ROOT  # noqa: E402

# 🆕 (2026-11-30) ทุกขั้นรันเป็นโมดูล `python -m trendlab.<...>` (restructure Phase 1) - ใส่ src/ ใน PYTHONPATH ของทุกขั้น
# จึงรันได้แม้ยังไม่ได้ `pip install -e . --no-deps` ; 🆕 Phase 7: โค้ดย้ายจาก main.py มาที่นี่ (main.py เหลือตัวเรียก)
SRC_DIR = PACKAGE_DIR.parent
# 🆕 (2026-10-27) รายชื่อสายที่เดียว (โมดูลเบา ไม่โหลดไปป์ไลน์) - รอบใหม่ = Search, รอบเก่า = Paper/Social/News
from trendlab.common.streams import LEGACY_STREAMS, SEARCH_STREAM, STREAM_FILES as _STREAM_FILES  # noqa: E402
from trendlab.core import artifacts  # noqa: E402
from trendlab.core.paths import RUNS_DIR  # noqa: E402  (รอบจริงอยู่ใต้ output/runs/ ตั้งแต่ restructure Phase 4)
# 🆕 (2026-09-16) จำนวนเทรนด์ที่ใช้ต่อหลังพยากรณ์ (⑪ เป็นต้นไป) คัดด้วย Rank Score ของ ⑥ - ต้องตรงกับ
# src/trendlab/common/bootstrap.py's TOP_N_TRENDS_DEFAULT (ไม่ import มาตรงๆ เพราะ main.py เป็นตัวเรียก subprocess
# บางๆ ไม่โหลดโมดูลหนักของ pipeline)
DEFAULT_TOP_N = 10


def slugify(text, max_len=50):
    """หัวข้อ -> ชื่อโฟลเดอร์ที่ปลอดภัย (ตัดอักขระที่ Windows path ห้ามใช้, เว้นวรรค->_, ตัดความยาว)"""
    text = re.sub(r'[<>:"/\\|?*]', "", text)
    text = re.sub(r"\s+", "_", text.strip())
    return text[:max_len] or "topic"

# (label, โมดูลที่รันด้วย python -m, required?) - required=False แปลว่าพังแล้วไปต่อได้
# (สคริปต์ต่อจากนี้จะเช็ค input file เองแล้ว error ชัดเจนถ้าขั้นก่อนหน้าไม่ผ่านจริง)
STAGES = [
    # 🆕 (2026-10-27) แทน 3 สายเดิม (phase1_paper_stream/paper_stream.py, phase2_three_streams/social/social_stream.py,
    # phase2_three_streams/news/news_stream.py + compare_all_streams.py - สคริปต์ยังอยู่ ไม่ได้ลบ แค่ไม่รันแล้ว)
    ("①-⑤ สาย Search (Google Trends คำค้นกำลังขึ้นรายหมวด - เสีย quota ถ้ายังไม่มี cache เดือนนี้)",
     "trendlab.streams.search.search_stream", True),
    ("⑦ Google Trends จริง (SerpAPI - เสีย quota)", "trendlab.forecast.fetch_trends_worldwide_serpapi", True),
    ("⑧-⑨ ชั้นหมวด + ภาพรวม", "trendlab.forecast.run_category_aggregation", True),
    # 🆕 (2026-09-16) เปลี่ยนเป็นขั้นที่ต้องผ่าน - ⑪ เป็นต้นไปใช้ผลนี้คัด Top N เทรนด์ (ดู bootstrap.select_top_trends)
    ("⑥ รวมคีย์เวิร์ด + Rank Score (ใช้คัด Top N)", "trendlab.forecast.rank_trends", True),
    ("⑪ จับคู่จุดเด่น (LLM)", "trendlab.supply.extract_trend_highlights", True),
    ("⑫ ชั้นอุปทาน (embed 10,622 SKU จริง)", "trendlab.supply.validate_at_scale_nvidia", True),
    # 🆕 (2026-11-18) ⑫b เทรนด์ที่ไม่อยู่ในรายงาน (ใต้ค่ากลางตลาด / จับคู่ไม่ได้) -> Excel ของ ⑬ แสดงทุกเทรนด์ของรอบ (รายงาน PDF ⑯ ⑰ ⑳ ใช้ชุดเดิม)
    # ไม่บังคับ: พัง = Excel มีแค่เทรนด์ในรายงาน; ปิดด้วย TREND_EXCEL_ALL_TRENDS=0
    ("⑫b เทรนด์นอกรายงาน (สำหรับ Excel ⑬ - LLM เทรนด์ละ 1 ครั้งถ้ายังไม่มีจุดเด่น)", "trendlab.supply.below_line_trends", False),
    # 🆕 (2026-11-02) ㉒ ข่าว/เว็บของคำค้นของเทรนด์ที่ ⑪ คัด -> quote อ้างอิงในรายงาน ⑯ เท่านั้น (ไม่กระทบการทำนาย/อันดับ/จับคู่/เกรด - เขียนไฟล์เดียว insight_web_evidence.json)
    # ไม่บังคับ: พัง/โควตาไม่พอ = รายงานไม่มีกล่องข่าว ส่วนอื่นเหมือนเดิม; รอบ 3 สายเดิมข้ามเอง
    ("㉒ ข่าว/เว็บอ้างอิงของคำค้น (ใช้ในรายงาน ⑯ เท่านั้น - เสีย quota ~20-30 search ถ้ายังไม่มี cache)", "trendlab.insight.web_evidence", False),
    ("⑭-⑮ STEPIC → Master Report", "trendlab.insight.run_stepic_report", True),
]
BRAND_STAGE = "trendlab.supply.run_brand_coverage"  # ⑬ - แยกไปด้านล่าง ไม่ใช่ topic เดียวกัน
# 🆕 (2026-09-26) ⑰ รายงานแบรนด์ x เทรนด์ PDF (อังกฤษ + ไทย) 1 ไฟล์ต่อแบรนด์ - รันต่อจาก ⑬ ของแต่ละแบรนด์ในลูปถามแบรนด์
BRAND_REPORT_STAGE = "trendlab.reports.brand.build_brand_report"
# 🆕 (2026-10-14) ⑱ รายงานหมวด x ระดับราคา รวมเข้า ⑰ แล้ว (หน้าสินค้าต่อเทรนด์ของ ⑰ = หน้าเทรนด์ของ ⑱ เดิม) - ไม่รัน ⑱ แยกอีก
# (สคริปต์ phase6_pdf_report/build_brand_category_report.py ยังอยู่ ใช้สร้าง ⑱ แยกเองได้ถ้าต้องการ)
# 🆕 (2026-10-26) ⑳ ส่งออกให้ LLM - รันครั้งเดียวหลัง ⑰ ของทุกแบรนด์ในรอบ (run_llm_export) ไม่บังคับ: พังแล้วผล ⑯ ⑰ ยังอยู่ครบ
LLM_EXPORT_STAGE = ("⑳ ส่งออกให้ LLM (brief ต่อลูกค้า + ตารางรวม)", "trendlab.export.export_llm_data", False)
# 🆕 (2026-09-25) ⑯ รายงาน PDF - ไม่อยู่ใน STAGES เพราะไม่บังคับ (ไม่เกี่ยวกับ ⑬ แบรนด์):
# PDF พังต้องไม่ทำให้รอบรันเป็นชั่วโมงเสีย (ผลทุกขั้นยังอยู่ครบ สร้าง PDF ใหม่ทีหลังได้ด้วยคำสั่งเดี่ยว)
PDF_STAGE = ("⑯ รายงาน PDF (อังกฤษ + ไทย)", "trendlab.reports.trend.build_pdf_report", False)

# 🆕 (2026-10-07) โหมด 3 อัปเดตรอบเดิม - ผล ①-⑤ ที่สำเนาจากรอบเดิม (ไฟล์เปรียบเทียบ 3 สายไม่บังคับ) แล้วเริ่มรันที่ ⑦
HIGHLIGHTS_FILE = artifacts.HIGHLIGHTS
# 🆕 (2026-10-27) รอบหนึ่งมีผล ①-⑤ ได้ 2 แบบ: สาย Search (รอบใหม่) หรือ 3 สายเดิมครบ (รอบเก่า)
LEGACY_STREAM_FILES = tuple(_STREAM_FILES[s] for s in LEGACY_STREAMS)
SEARCH_STREAM_FILES = (_STREAM_FILES[SEARCH_STREAM],)
STREAM_FILES = LEGACY_STREAM_FILES + SEARCH_STREAM_FILES
REFRESH_OPTIONAL_FILES = (artifacts.ALL_STREAMS_COMPARISON, artifacts.SEARCH_CANDIDATES)
REFRESH_FIRST_STAGE = next(i for i, s in enumerate(STAGES) if s[1].endswith(".fetch_trends_worldwide_serpapi"))
REFRESH_ENV = "TREND_REFRESH_FROM"   # ต้องตรงกับ src/trendlab/common/bootstrap.py's REFRESH_ENV
REFRESH_KEY = "_refresh"             # entry ใน _manifest.json ของรอบใหม่ (ขีดล่างนำหน้า = ไม่ใช่ชื่อขั้น)
SOURCE_STREAM_STAGES = ("paper_stream", "social_stream", "news_stream", "search_stream")


def _stream_files_of(run_dir):
    """ไฟล์ผล ①-⑤ ของรอบ: สาย Search ถ้ามี ไม่งั้น 3 สายเดิมถ้ามีครบ ไม่งั้น () (ผล ①-⑤ ไม่ครบ)"""
    for files in (SEARCH_STREAM_FILES, LEGACY_STREAM_FILES):
        if all((run_dir / name).exists() for name in files):
            return files
    return ()

def run_stage(label, module, required, env, extra_args=()):
    """รันขั้นหนึ่งเป็น subprocess `python -m <module>` (module = ชื่อเต็มในแพ็กเกจ เช่น trendlab.supply.run_brand_coverage)"""
    print("\n" + "=" * 70)
    print(f"▶ {label}")
    print(f"  (python -m {module})")
    print("=" * 70)
    result = subprocess.run([sys.executable, "-m", module, *extra_args], cwd=str(PROJECT_ROOT), env=env)
    if result.returncode != 0:
        tag = "❌ พัง (จำเป็น - หยุดที่นี่)" if required else "⚠️ พัง (ไม่บังคับ - ไปต่อ)"
        print(f"\n{tag}: {label} (exit code {result.returncode})")
        if required:
            return False
    else:
        print(f"\n✅ เสร็จ: {label}")
    return True


# 🆕 (2026-11-25) โหมด 4 เทรนด์ประเทศไทย (src/trendlab/streams/thailand) - แทน ①-⑤ ⑦ ⑧-⑨ ⑥ ของสาย worldwide ด้วยสายไทยขั้นเดียว
# ที่เขียนไฟล์ชื่อ/รูปแบบเดิม (ตัวเลขจากโมเดลไทย) แล้วใช้ ⑪ ขึ้นไปชุดเดิม ; ระยะสั้น = ปีที่ 1 (TREND_SHORT_YEAR=1 ดู common/horizons.py)
THAI_TOPIC = "beauty and personal care (Thailand)"
THAI_ENV = {"TREND_SHORT_YEAR": "1"}
THAI_STAGES = [
    ("㉓ รับไฟล์ scrape ใหม่จาก Web_Scraping (ไม่บังคับ)", "trendlab.sources.ingest", False, ["--from-scraper"]),
    ("①-⑥ สายเทรนด์ไทย: Google Trends ไทย + โมเดลไทย + อย. / TikTok + Lemon8 (เสีย quota ~540 ถ้ายังไม่มี cache เดือนนี้)",
     "trendlab.streams.thailand.th_stream", True, ["--fetch"]),
    ("⑪ จุดเด่นเทรนด์ (จากพจนานุกรม ไม่ใช้ LLM)", "trendlab.supply.extract_trend_highlights", True, []),
    ("⑫ ชั้นอุปทาน (embed สินค้าจริง)", "trendlab.supply.validate_at_scale_nvidia", True, []),
    ("⑫b เทรนด์นอกรายงาน (สำหรับ Excel ⑬)", "trendlab.supply.below_line_trends", False, []),
    # 🆕 (2026-11-25 เจ้าของงานขอ) กล่องข่าว/บทความ + หน้ารายการบทความท้ายเล่ม - ค้นข่าวด้วยคำของ concept (อ้างอิงอย่างเดียว ไม่กระทบตัวเลข)
    ("㉒ ข่าว/เว็บอ้างอิง (ใช้ในรายงาน ⑯ เท่านั้น - เสีย quota ~30-45 search ถ้ายังไม่มี cache)", "trendlab.insight.web_evidence", False, []),
    ("⑭-⑮ STEPIC → Master Report", "trendlab.insight.run_stepic_report", True, []),
]


def _is_thai_run(run_id):
    """รอบเทรนด์ไทย = มีผลสายไทยและไม่มีผลสาย Search"""
    run_dir = RUNS_DIR / run_id
    return (run_dir / _STREAM_FILES["Thai"]).exists() and not (run_dir / _STREAM_FILES[SEARCH_STREAM]).exists()


def _pipeline_env(**run_vars):
    """env ของทุกขั้นในรอบ: env ปัจจุบัน + ค่าของรอบ (TREND_RUN_ID / TREND_TOPIC / ...) + ให้ output ไทยไม่พัง"""
    env = os.environ.copy()
    env.update(run_vars)
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env["PYTHONPATH"] = os.pathsep.join([str(SRC_DIR)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    return env


def _print_stage_fix(label, rel_path, run_vars, restart_note):
    """ขั้นจำเป็นพัง - พิมพ์คำสั่งซ่อมเฉพาะขั้นนี้ในรอบเดิม (ตั้ง env ชุดเดียวกับที่ main.py ส่งให้แล้วรันสคริปต์นั้นตรงๆ)"""
    print(f"\n🛑 หยุดไปป์ไลน์ที่ '{label}'")
    print(f"   {restart_note}")
    print(f"   ซ่อมเฉพาะขั้นนี้ในรอบเดิม ({run_vars['TREND_RUN_ID']}) โดยไม่รันขั้นก่อนหน้าซ้ำ — ตั้ง env แล้วรัน:")
    print("   PowerShell:  " + "; ".join(f'$env:{k}="{v}"' for k, v in run_vars.items()) + f'; python -m {rel_path}')
    print("   Bash:        " + " ".join(f'{k}="{v}"' for k, v in run_vars.items()) + f' python -m {rel_path}')


def _get_run_topic(run_dir):
    """🆕 (2026-09-15) อ่านหัวข้อจริงที่ใช้รันรอบนี้ จาก streams_paper.json's "topic"
    field (บันทึกไว้ตั้งแต่ ①-⑤ สาย Paper ขั้นแรกสุด) - เจ้าของงานขอให้เมนูโหมด 2 โชว์ชื่อหัวข้อจริงที่
    กำลังจะเอาไปเทียบด้วย ไม่ใช่แค่ label ทั่วไป ("ข้อมูลเก่า...") หรือชื่อโฟลเดอร์ที่ผ่าน slugify()
    (ตัดวรรค/ตัดความยาว 50 ตัวอักษร) จนบางทีอ่านแล้วไม่รู้เรื่องว่าหัวข้อจริงคืออะไร

    คืน "" ถ้าอ่านไม่ได้ (ไฟล์ไม่มี/parse ไม่ได้/ไม่มีฟิลด์ topic) - ไม่ error ให้ caller ใช้ label เดิม
    แทนถ้าอ่านหัวข้อจริงไม่ได้
    🆕 (2026-10-27) รอบใหม่ไม่มีสาย Paper - อ่านจากผลสาย Search แทน"""
    for name in (artifacts.PAPER_STREAM,) + SEARCH_STREAM_FILES:
        path = run_dir / name
        if not path.exists():
            continue
        try:
            with open(path, encoding="utf-8") as f:
                return (json.load(f).get("topic") or "").strip()
        except (json.JSONDecodeError, OSError):
            return ""
    return ""


def _refreshed_from(run_dir):
    """🆕 (2026-10-07) ชื่อรอบต้นทางถ้ารอบนี้สร้างจากโหมด 3 (อ่านจาก _manifest.json) - ไม่ใช่ = สตริงว่าง"""
    try:
        with open(run_dir / artifacts.MANIFEST, encoding="utf-8") as f:
            entry = json.load(f).get(REFRESH_KEY) or {}
    except (OSError, json.JSONDecodeError):
        return ""
    return entry.get("refreshed_from") or ""


def _list_available_runs(required=(HIGHLIGHTS_FILE,), include_legacy=True):
    """🆕 (2026-09-15) คืนลิสต์ (label, run_id_for_env, mtime) ของรอบที่มีข้อมูลพอจะเช็คแบรนด์ได้จริง
    (มีผล ⑪ trend profile อยู่) เรียงจากอัปเดตล่าสุดไปเก่าสุด - รวม "ข้อมูลเก่าก่อนมีระบบแยกรอบ" (เก็บ
    แบนๆ ที่ output/ ตรงๆ ไม่มี run_id subfolder) เป็นตัวเลือกพิเศษด้วยถ้ามีจริง (ดู bootstrap.py's
    "_legacy_flat" sentinel) - ไม่เช็ค embedding checkpoint ตรงนี้ (เป็น global ข้ามรอบอยู่แล้ว เช็คจริง
    ที่ run_brand_coverage.py เองตอนรัน จะรายงานชัดเจนถ้าไม่ครบ)

    label ของแต่ละตัวเลือกจะพยายามใส่หัวข้อจริง (จาก _get_run_topic()) นำหน้าเสมอ - ตกมาที่ label เดิม
    (เช่น ชื่อโฟลเดอร์) ถ้าอ่านหัวข้อจริงไม่ได้

    🆕 (2026-10-07) required = ไฟล์ที่รอบต้องมีครบ (โหมด 3 ใช้ผล ①-⑤) เวลาที่ใช้เรียงคือของไฟล์แรก / include_legacy=False
    ไม่รวมชุดข้อมูลเก่าที่ output/ ตรงๆ / รอบที่สร้างจากโหมด 3 มีป้าย [อัปเดตจาก <รอบต้นทาง>]"""
    candidates = []

    legacy_files = [RUNS_DIR / name for name in required]
    if include_legacy and all(p.exists() for p in legacy_files):
        topic = _get_run_topic(RUNS_DIR)
        label = topic or "ข้อมูลเก่า (ก่อนมีระบบแยกรอบ)"
        candidates.append((label, "_legacy_flat", legacy_files[0].stat().st_mtime))

    if RUNS_DIR.exists():
        for d in RUNS_DIR.iterdir():
            # 🆕 (2026-09-15) ข้ามโฟลเดอร์พิเศษทุกอันที่ขึ้นต้นด้วย "_" (ไม่ใช่แค่ _checkpoints เดิม) -
            # ตามธรรมเนียมใหม่ที่ตั้งไว้ตอนจัดระเบียบ output/ (ดู output/README.md): ขีดล่างนำหน้า =
            # ไม่ใช่ผลรัน (เช่น _backups/ ที่เก็บรอบไม่สมบูรณ์/ไฟล์สำรองไว้ - ไม่ควรโผล่เป็นตัวเลือกในเมนู)
            if not d.is_dir() or d.name.startswith("_"):
                continue
            files = [d / name for name in required]
            if all(p.exists() for p in files):
                topic = _get_run_topic(d)
                label = f"{topic} ({d.name})" if topic else d.name
                source = _refreshed_from(d)
                if source:
                    label += f" [อัปเดตจาก {source}]"
                candidates.append((label, d.name, files[0].stat().st_mtime))

    candidates.sort(key=lambda c: c[2], reverse=True)
    return candidates


def _choose_run(runs, what):
    """แสดงรอบให้เลือก (Enter = 1 ล่าสุด) คืน (label, run_id) - ใช้ทั้งโหมด 2 และโหมด 3"""
    print(f"\nรอบที่มีให้เลือก ({what}):")
    for i, (label, _run_id, mtime) in enumerate(runs, 1):
        ts = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        print(f"  {i}. {label}  ({ts})")
    choice_raw = input(f"เลือกรอบ [1-{len(runs)}] (Enter = 1, ล่าสุด): ").strip()
    try:
        choice = int(choice_raw) if choice_raw else 1
    except ValueError:
        choice = 1
    choice = max(1, min(choice, len(runs)))
    label, run_id, _mtime = runs[choice - 1]
    return label, run_id


def run_brand_lookup_loop(env, make_pdf=True):
    """ลูปถามชื่อแบรนด์ต่อเนื่อง เรียก ⑬ (run_brand_coverage.py) ทีละแบรนด์ - ใช้ร่วมกันทั้งโหมด 1
    (ท้ายไปป์ไลน์ที่เพิ่งรันจบ) และโหมด 2 (เลือกรอบเก่ามาเช็ค) กันโค้ดซ้ำ - คืนจำนวนแบรนด์ที่รัน
    🆕 (2026-09-26) make_pdf: หลัง ⑬ ของแต่ละแบรนด์ สร้างรายงานแบรนด์ PDF (⑰) ของแบรนด์นั้นต่อทันที
    🆕 (2026-10-05) แล้วต่อด้วยรายงานหมวด x ระดับราคา (⑱) - ได้ 2 รายงานต่อแบรนด์ในรอบเดียว"""
    print("\n" + "-" * 70)
    print("⑬ จับคู่สินค้า (โหมด 1 — แบรนด์บน Konvy) — ทำได้หลายแบรนด์ต่อเนื่อง พิมพ์ว่างเพื่อจบ")
    print("-" * 70)
    n_brands = 0
    while True:
        brand = input("ชื่อแบรนด์ (Enter เพื่อข้าม/จบ): ").strip()
        if not brand:
            return n_brands
        n_brands += 1
        run_brand(env, brand, make_pdf)


def run_brand(env, brand, make_pdf=True):
    """⑬ ของแบรนด์เดียว แล้วต่อ ⑰ ถ้า make_pdf - 🆕 (2026-10-07) แยกจากลูปถามแบรนด์ให้โหมด 3 รันแบรนด์ของรอบเดิมได้เลย"""
    brand_env = env.copy()
    brand_env["TREND_TOPIC"] = brand  # run_brand_coverage.py ใช้ prompt_run_config ตัวเดียวกัน
    run_stage(f"⑬ Brand Coverage — {brand}", BRAND_STAGE, False, brand_env)
    if make_pdf:
        # ถ้า ⑬ พัง (ไม่มีผลของแบรนด์นี้) ⑰ จะแจ้งเองว่าไม่พบผลแล้วจบ - ไม่บังคับ ไม่หยุดลูป
        run_stage(f"⑰ รายงานแบรนด์ PDF — {brand}", BRAND_REPORT_STAGE, False, brand_env,
                  extra_args=["--brand", brand])


def run_llm_export(env, n_brands, make_pdf=True):
    """🆕 (2026-10-26) ⑳ ส่งออกให้ LLM หลัง ⑬ ⑰ ของแบรนด์ทั้งหมดในรอบจบแล้ว - เรียกครั้งเดียวต่อรอบ เพราะ ⑳ ส่งออกทุกแบรนด์ที่มีผล ⑰ ในโฟลเดอร์รอบ
    ข้ามเมื่อไม่ได้รัน ⑰ (n_brands = 0 หรือ make_pdf = False) - ⑳ อ่านผลของ ⑯ ⑰ จึงไม่มีอะไรให้ส่งออกถ้าไม่ได้สร้างรายงาน"""
    if make_pdf and n_brands:
        run_stage(*LLM_EXPORT_STAGE, env)


def run_mode_brand_lookup():
    """🆕 (2026-09-15) โหมด 3 (เดิมโหมด 2) — ค้นหาแบรนด์สินค้าในเทรนด์จากรอบที่มีอยู่แล้ว ไม่ต้องรันเทรนด์ใหม่เลย
    (⑬ ไม่เคยพึ่งการรันเทรนด์ใหม่จริงๆ - ใช้ embedding checkpoint ที่แคชไว้จาก ⑫ + trend profile ของ
    รอบใดรอบหนึ่งที่เลือกจาก ⑪) ต่างจากโหมด 1 ตรงที่ข้ามการรัน STAGES ทั้งหมดไปเลย"""
    print("\n" + "-" * 70)
    print("โหมด 3: ค้นหาแบรนด์สินค้าในเทรนด์ (ใช้ผลรอบที่มีอยู่แล้ว ไม่ต้องรันเทรนด์ใหม่)")
    print("-" * 70)

    runs = _list_available_runs()
    if not runs:
        print("❌ ไม่มีรอบไหนพร้อมเช็คแบรนด์เลย (ต้องมีผล ⑪ อย่างน้อย 1 รอบก่อน)")
        print("   รันโหมด 1 (เทรนด์ประเทศไทย) อย่างน้อย 1 รอบก่อน แล้วค่อยกลับมาโหมดนี้")
        sys.exit(1)

    label, run_id = _choose_run(runs, "⑪ trend profile พร้อมใช้ - เวลาคืออัปเดต ⑪ ล่าสุด")
    print(f"  ▶ ใช้ข้อมูลจาก: {label}")

    env = _pipeline_env(TREND_RUN_ID=run_id, **(THAI_ENV if _is_thai_run(run_id) else {}))

    run_llm_export(env, run_brand_lookup_loop(env))

    print("\n" + "=" * 70)
    print("🏁 จบ - เช็คแบรนด์เสร็จแล้ว")
    print("=" * 70)


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def _refresh_config(run_dir):
    """🆕 (2026-10-07) ค่าของรอบเดิมที่โหมด 3 ใช้ต่อ: หัวข้อ / จำนวนปี / Top N ที่ขอ + เดือนสุดท้ายของข้อมูล Google Trends
    (as_of ของ ⑥, "" ถ้ารอบเดิมยังไม่มีผล ⑥) - อ่านไม่ได้ใช้ค่าเริ่มต้นเดียวกับโหมด 1"""
    manifest = _read_json(run_dir / artifacts.MANIFEST) or {}
    entries = [v for v in manifest.values() if isinstance(v, dict)]
    topic = (_get_run_topic(run_dir) or next((v["topic"] for v in entries if v.get("topic")), "")
             or "beauty and personal care")
    years_raw = ((manifest.get("fetch_trends_worldwide_serpapi") or {}).get("years")
                 or next((v["years"] for v in entries if v.get("years")), ""))
    try:
        years = max(1, int(years_raw))
    except (TypeError, ValueError):
        years = 3
    highlights = _read_json(run_dir / HIGHLIGHTS_FILE) or {}
    top_n = int(highlights.get("requested_top_n") or DEFAULT_TOP_N)
    as_of = (_read_json(run_dir / artifacts.GROWTH_SCORE) or {}).get("as_of") or ""
    return {"topic": topic, "years": years, "top_n": top_n, "as_of": as_of}


def _source_brands(run_dir):
    """แบรนด์ที่รอบเดิมมีผล ⑬ (ช่อง brand ในไฟล์ ไม่ใช่ชื่อไฟล์ที่แทนวรรคด้วย _) เรียงตามชื่อไฟล์"""
    brands = []
    for path in sorted(run_dir.glob(artifacts.BRAND_COVERAGE_GLOB)):
        brand = (_read_json(path) or {}).get("brand")
        if brand and brand not in brands:
            brands.append(brand)
    return brands


def _count_keywords(run_dir):
    """คีย์เวิร์ดไม่ซ้ำในผล ①-⑤ = จำนวน search ของ SerpAPI ที่ ⑦ จะใช้โดยประมาณ (แยกคำแบบเดียวกับ
    fetch_trends_worldwide_serpapi.build_trend_keyword_mapping)"""
    keywords = set()
    for name in STREAM_FILES:
        for row in (_read_json(run_dir / name) or {}).get("keywords") or []:
            keywords.update(k.strip().lower() for k in str(row.get("Search_Keywords", "")).split(",") if k.strip())
    return len(keywords)


def _last_complete_month(today=None):
    """เดือนล่าสุดที่ Google Trends มีข้อมูลครบ ("YYYY-MM") = เดือนก่อนเดือนนี้ (⑦ ตัดเดือนที่ยังเก็บไม่ครบทิ้ง)"""
    prev = (today or date.today()).replace(day=1) - timedelta(days=1)
    return f"{prev.year}-{prev.month:02d}"


def _prepare_refresh_run(source_dir, run_dir, config):
    """🆕 (2026-10-07) สร้างโฟลเดอร์รอบใหม่ + สำเนาผล ①-⑤ ของรอบเดิม + บันทึกที่มาลง _manifest.json (entry _refresh)
    - timestamp ของ entry = เวลาเริ่มอัปเดต: รายงานใช้ timestamp แรกสุดใน manifest เป็นวันที่ของรอบ (report_data._run_date)
    - models_used = โมเดลที่ 3 สายของรอบเดิมใช้ (รวม entry _refresh ของรอบเดิมถ้ารอบเดิมก็เป็นรอบอัปเดต) ให้รายชื่อโมเดล
      ในรายงานครบเหมือนรอบปกติ / evidence_collected = วันที่เก็บหลักฐาน 3 สายจริง
    คืนรายชื่อไฟล์ที่สำเนา - ผล ①-⑤ ไม่ครบ = หยุดก่อนสร้างโฟลเดอร์"""
    stream_files = _stream_files_of(source_dir)   # 🆕 (2026-10-27) สาย Search (รอบใหม่) หรือ 3 สายเดิมครบ (รอบเก่า)
    if not stream_files:
        raise SystemExit(f"❌ รอบ {source_dir.name} ไม่มีผล ①-⑤ ครบ (ต้องมี {SEARCH_STREAM_FILES[0]} หรือ 3 สายเดิมครบ)")
    run_dir.mkdir(parents=True)
    copied = []
    for name in stream_files + REFRESH_OPTIONAL_FILES:
        if (source_dir / name).exists():
            shutil.copyfile(source_dir / name, run_dir / name)
            copied.append(name)

    source_manifest = _read_json(source_dir / artifacts.MANIFEST) or {}
    stream_entries = [source_manifest.get(s) or {} for s in SOURCE_STREAM_STAGES + (REFRESH_KEY,)]
    models = {}
    for entry in stream_entries:
        for model, n in (entry.get("models_used") or {}).items():
            models[model] = models.get(model, 0) + int(n or 0)
    collected = (source_manifest.get(REFRESH_KEY) or {}).get("evidence_collected") or min(
        (e["timestamp"] for e in stream_entries[:len(SOURCE_STREAM_STAGES)] if e.get("timestamp")), default="")

    manifest = {REFRESH_KEY: {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "run_id": run_dir.name, "topic": config["topic"], "years": str(config["years"]),
        "refreshed_from": source_dir.name, "source_data_as_of": config["as_of"],
        "evidence_collected": collected, "copied_files": copied, "models_used": models,
    }}
    with open(run_dir / artifacts.MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    return copied


def run_mode_refresh(args):
    """🆕 (2026-10-07) โหมด 2 (เดิมโหมด 3) — อัปเดตรอบเดิมด้วย Google Trends ล่าสุด: เทรนด์ คีย์เวิร์ด หัวข้อ จำนวนปี Top N จุดเด่น (⑪) และ
    เหตุผลจับคู่สินค้า (⑫) เหมือนรอบเดิม ต่างแค่ข้อมูลการค้นหาที่ ⑦ ดึงใหม่ - ผลลงโฟลเดอร์รอบใหม่ รอบเดิมไม่ถูกแตะ
    ไม่รัน ⑩ (รอบค้นพบเพิ่มเป็นการหาเทรนด์ใหม่ ไม่ใช่การอัปเดต) / --refresh ส่งชื่อรอบมาแล้ว = ไม่ถามเลือกรอบ ไม่ถามยืนยัน
    และไม่ถามแบรนด์เพิ่ม (รันแบรนด์ของรอบเดิมให้อย่างเดียว)"""
    print("\n" + "-" * 70)
    print("โหมด 2: อัปเดตรอบเดิมด้วย Google Trends ล่าสุด (เทรนด์ + คีย์เวิร์ดเดิม ผลลงรอบใหม่)")
    print("-" * 70)

    if args.refresh:
        source_id = args.refresh
    else:
        # 🆕 (2026-10-27) รอบใหม่ (สาย Search) + รอบเก่า (3 สายเดิมครบ) รวมกัน เรียงจากล่าสุด
        runs = sorted(_list_available_runs(required=SEARCH_STREAM_FILES, include_legacy=False)
                      + _list_available_runs(required=LEGACY_STREAM_FILES, include_legacy=False),
                      key=lambda c: c[2], reverse=True)
        if not runs:
            print("❌ ไม่มีรอบไหนมีผล ①-⑤ ครบ (โหมด 2 ใช้กับรอบ worldwide เดิมเท่านั้น)")
            sys.exit(1)
        _label, source_id = _choose_run(runs, "มีผล ①-⑤ ครบ - เวลาคือตอนเก็บหลักฐาน 3 สาย")
    source_dir = RUNS_DIR / source_id
    if not source_dir.is_dir() or source_id.startswith("_"):
        print(f"❌ ไม่มีรอบ {source_id} ใน {RUNS_DIR}")
        sys.exit(1)

    config = _refresh_config(source_dir)
    brands = [] if args.skip_brand else _source_brands(source_dir)
    latest = _last_complete_month()
    print(f"\n  รอบเดิม: {source_id}")
    print(f"  หัวข้อ: {config['topic']!r} | พยากรณ์ {config['years']} ปี | Top {config['top_n']} (ใช้ค่าของรอบเดิม)")
    print(f"  Google Trends ของรอบเดิมถึง: {config['as_of'] or 'ไม่ทราบ'} | เดือนล่าสุดที่ข้อมูลครบตอนนี้: {latest}")
    n_keywords = _count_keywords(source_dir)
    print(f"  ⑦ จะดึง Google Trends ใหม่ประมาณ {n_keywords} คีย์เวิร์ด = ใช้ SerpAPI ประมาณ {n_keywords} search")
    if brands:
        print(f"  แบรนด์ของรอบเดิมที่จะรัน ⑬ ⑰ ต่อ: {', '.join(brands)}")
    if config["as_of"] and config["as_of"] >= latest:
        print("  ⚠️ ยังไม่มีเดือนใหม่ที่ข้อมูลครบหลังรอบเดิม - ผลจะแทบไม่ต่างจากเดิม")
    if not args.refresh:
        ans = input("\nเริ่มอัปเดตเลยไหม (เสีย SerpAPI quota)? [Y/n]: ").strip().lower()
        if ans in ("n", "no"):
            print("  ⏭️ ยกเลิก - ไม่ได้สร้างรอบใหม่")
            return

    run_id = f"{slugify(config['topic'])}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    copied = _prepare_refresh_run(source_dir, RUNS_DIR / run_id, config)
    run_vars = {"TREND_RUN_ID": run_id, "TREND_TOPIC": config["topic"], "TREND_YEARS": str(config["years"]),
                "TREND_TOP_N": str(config["top_n"]), REFRESH_ENV: source_id}
    env = _pipeline_env(**run_vars)
    print(f"\nผลลัพธ์รอบนี้: output/runs/{run_id}/ (สำเนาจากรอบเดิม: {', '.join(copied)})")

    for label, rel_path, required in STAGES[REFRESH_FIRST_STAGE:]:
        ok = run_stage(label, rel_path, required, env)
        if not ok:
            _print_stage_fix(label, rel_path, run_vars,
                             "เลือกโหมด 2 ใหม่ = สร้างรอบอัปเดตใหม่อีกรอบ (ดึง Google Trends ซ้ำ เสีย quota อีกครั้ง)")
            sys.exit(1)

    if not args.skip_pdf:
        run_stage(*PDF_STAGE, env)

    n_brands = len(brands)
    for brand in brands:
        run_brand(env, brand, make_pdf=not args.skip_pdf)
    if not args.skip_brand and not args.refresh:
        n_brands += run_brand_lookup_loop(env, make_pdf=not args.skip_pdf)
    run_llm_export(env, n_brands, make_pdf=not args.skip_pdf)

    print("\n" + "=" * 70)
    print(f"🏁 จบการอัปเดต — ผลทั้งหมดอยู่ที่ {RUNS_DIR / run_id} (รอบเดิม {source_id} ไม่ถูกแตะ)")
    print("=" * 70)


def run_mode_thai(args):
    """🆕 (2026-11-25) โหมด 1 (เดิมโหมด 4) — เทรนด์ประเทศไทย: สายเทรนด์ไทย -> ⑪ ⑫ ⑫b ⑭-⑮ -> ⑯ PDF -> ⑬ ⑰ ต่อแบรนด์ -> ⑳"""
    print("=" * 70)
    print("Trend Pipeline v2 — โหมด 1 เทรนด์ประเทศไทย (concept ความงามไทย + โมเดลไทย)")
    print("=" * 70)
    if args.top_n is not None:
        top_n = max(1, args.top_n)
    else:
        raw = input(f"หน้ารายละเอียดกี่เทรนด์ (Enter = {DEFAULT_TOP_N}): ").strip()
        top_n = max(1, int(raw)) if raw else DEFAULT_TOP_N
    run_id = args.run_id or f"thailand_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir = RUNS_DIR / run_id
    if run_dir.exists() and any(run_dir.iterdir()):
        print(f"❌ มีโฟลเดอร์รอบ {run_id} ที่มีไฟล์อยู่แล้ว - ใช้ชื่อรอบอื่น (ไม่เขียนทับรอบเดิม)")
        sys.exit(1)
    run_vars = {"TREND_RUN_ID": run_id, "TREND_TOPIC": THAI_TOPIC, "TREND_YEARS": "5", "TREND_TOP_N": str(top_n), **THAI_ENV}
    env = _pipeline_env(**run_vars)
    print(f"\nเทรนด์ประเทศไทย | หน้ารายละเอียด Top {top_n} | ระยะสั้น = ปีที่ 1 | ผลลัพธ์: output/runs/{run_id}/")
    for label, rel_path, required, extra in THAI_STAGES:
        if not run_stage(label, rel_path, required, env, extra_args=extra):
            _print_stage_fix(label, rel_path, run_vars, "รัน main.py --thai ใหม่ = เริ่มรอบใหม่ (cache Google Trends ของเดือนนี้ใช้ซ้ำ ไม่เสีย quota)")
            sys.exit(1)
    if not args.skip_pdf:
        run_stage(*PDF_STAGE, env)
    if not args.skip_brand:
        n_brands = run_brand_lookup_loop(env, make_pdf=not args.skip_pdf)
        run_llm_export(env, n_brands, make_pdf=not args.skip_pdf)
    print("\n" + "=" * 70)
    print(f"🏁 จบ — ผลทั้งหมดอยู่ที่ {PROJECT_ROOT / 'output' / run_id}")
    print("=" * 70)


def run_mode_focus(args):
    """🆕 (2026-11-30) โหมด 4 (เดิมโหมด 5) — เจาะเรื่องที่สนใจ (ไทยอย่างเดียว): พิมพ์เรื่องอะไรก็ได้ -> คนไทยพูดถึงอะไร (Lemon8 โพสต์ + คอมเมนต์)
    + เทรนด์ (Google Trends ไทย + โมเดลไทย) + สรุป -> Excel + รายงาน PDF / PowerPoint (src/trendlab/focus)"""
    print("=" * 70)
    print("Trend Pipeline v2 — โหมด 4 เจาะเรื่อง (ประเทศไทย)")
    print("=" * 70)
    topic = (args.focus or "").strip() or input("เรื่องที่อยากเจาะ (พิมพ์อะไรก็ได้ ไทย/อังกฤษ เช่น กันแดด, PDRN, ผมร่วง): ").strip()
    if not topic:
        print("❌ ไม่ได้ใส่เรื่อง")
        sys.exit(1)
    run_id = args.run_id or f"focus_{slugify(topic, 40)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir = RUNS_DIR / run_id
    if run_dir.exists() and any(run_dir.iterdir()):
        print(f"❌ มีโฟลเดอร์รอบ {run_id} ที่มีไฟล์อยู่แล้ว - ใช้ชื่อรอบอื่น (ไม่เขียนทับรอบเดิม)")
        sys.exit(1)
    print(f"\nเรื่อง: {topic} | ผลลัพธ์: output/runs/{run_id}/")
    print("ครั้งแรกของเรื่องในเดือนนี้ ~20-30 นาที (ค้น Lemon8 + ดึงคอมเมนต์) และใช้ SerpAPI ~15 search ; รันซ้ำเดือนเดียวกัน = ใช้ cache")
    extra = [topic, "--run", run_id] + (["--no-report"] if args.skip_pdf else [])
    env = _pipeline_env(TREND_RUN_ID=run_id, TREND_TOPIC=topic)
    if not run_stage("㉔ เจาะเรื่อง: คำค้น → Lemon8 → เทรนด์ → สรุป → รายงาน PDF + PowerPoint", "trendlab.focus.focus", True, env,
                     extra_args=extra):
        print(f"\n🛑 หยุด - รันซ้ำได้ด้วย: python main.py --focus \"{topic}\" (ส่วนที่ดึงแล้วอยู่ใน cache ไม่เสียซ้ำ)")
        sys.exit(1)
    print("\n" + "=" * 70)
    print(f"🏁 จบ — ผลทั้งหมดอยู่ที่ {run_dir}")
    print(f"   {artifacts.FOCUS_XLSX} · {artifacts.FOCUS_REPORT_PDF_TH} / {artifacts.FOCUS_REPORT_PDF}" + ("" if args.skip_pdf else " · .pptx ชื่อเดียวกัน"))
    print("=" * 70)


# 🆕 (2026-11-30 restructure Phase 7) คำสั่ง `trend <คำสั่งย่อย>` - สร้าง/ตรวจรายงานของรอบที่มีอยู่แล้ว (รันโมดูลเดิมผ่าน python -m)
REPORT_MODULES = {
    "trend": ("⑯ รายงานเทรนด์ PDF (อังกฤษ + ไทย)", "trendlab.reports.trend.build_pdf_report"),
    "brand": ("⑰ รายงานแบรนด์ x เทรนด์ PDF", "trendlab.reports.brand.build_brand_report"),
    "tiers": ("⑱ รายงานหมวด x ระดับราคา PDF", "trendlab.reports.brand.build_brand_category_report"),
    "dive": ("เล่มเจาะรายหมวดของ Google", "trendlab.reports.category_dive.build_category_dive"),
    "method": ("เอกสารวิธีคิดคะแนนการเติบโต", "trendlab.reports.trend.build_method_page"),
    "market": ("⑲ รายงานส่วนแบ่งตลาด", "trendlab.market_report.build_market_report"),
    "focus": ("㉔ รายงานเจาะเรื่อง (สร้างใหม่จากผลเดิม)", "trendlab.focus.build_focus_report"),
    "lint": ("ตรวจภาษาของรายงาน", "trendlab.reports.checks.lint_report_language"),
    "export": ("⑳ ส่งออกผลให้ LLM", "trendlab.export.export_llm_data"),
}
_DEFAULTS = {"top_n": None, "skip_brand": False, "skip_pdf": False, "pptx": False, "skip_plots": False, "run_id": None,
             "refresh": None, "thai": False, "focus": None, "command": None}


def _run_kind(name):
    for prefix, kind in (("thailand_", "ไทย"), ("focus_", "เจาะเรื่อง"), ("market_share_", "ส่วนแบ่งตลาด")):
        if name.startswith(prefix):
            return kind
    return "worldwide (เดิม)"


def _run_started(d):
    """เวลาเริ่มรอบ: จากชื่อโฟลเดอร์ (<...>_YYYYMMDD_HHMMSS) > timestamp แรกใน _manifest.json > เวลาแก้โฟลเดอร์
    (ไม่ใช้เวลาแก้อย่างเดียว - การย้าย/เปลี่ยนชื่อไฟล์ทำให้ทุกรอบดูใหม่เท่ากันหมด)"""
    m = re.search(r"(\d{8})_(\d{6})", d.name)
    if m:
        return datetime.strptime("".join(m.groups()), "%Y%m%d%H%M%S")
    stamps = [v.get("timestamp") for v in (_read_json(d / artifacts.MANIFEST) or {}).values() if isinstance(v, dict) and v.get("timestamp")]
    if stamps:
        return datetime.fromisoformat(min(stamps))
    return datetime.fromtimestamp(d.stat().st_mtime)


def list_runs():
    """`trend runs` - รอบใน output/runs/ ใหม่สุดก่อน + รายงานที่มี"""
    runs = sorted((d for d in RUNS_DIR.iterdir() if d.is_dir() and not d.name.startswith("_")),
                  key=_run_started, reverse=True) if RUNS_DIR.exists() else []
    if not runs:
        print(f"ยังไม่มีรอบใน {RUNS_DIR}")
        return
    print(f"รอบใน {RUNS_DIR} ({len(runs)} รอบ, ใหม่สุดก่อน)\n")
    print(f"{'รอบ':58s} {'ประเภท':16s} {'เริ่มรอบ':16s} รายงาน")
    for d in runs:
        has = []
        if (d / artifacts.TREND_REPORT_PDF).exists():
            has.append("⑯")
        n_brand = len(list(d.glob(artifacts.BRAND_COVERAGE_GLOB)))
        if n_brand:
            has.append(f"แบรนด์ {n_brand}")
        if (d / artifacts.FOCUS_REPORT_PDF).exists() or (d / artifacts.FOCUS_XLSX).exists():
            has.append("เจาะเรื่อง")
        if (d / artifacts.MARKET_REPORT_PDF).exists():
            has.append("⑲")
        ts = _run_started(d).strftime("%Y-%m-%d %H:%M")
        print(f"{d.name:58s} {_run_kind(d.name):16s} {ts:16s} {' · '.join(has) or '-'}")


def run_report(kind, extra):
    """`trend report <ชนิด> [ตัวเลือกของสคริปต์นั้น]` - ส่งตัวเลือกต่อให้สคริปต์ตรงๆ (ดู `trend report <ชนิด> --help`)"""
    label, module = REPORT_MODULES[kind]
    print(f"▶ {label}  (python -m {' '.join([module, *extra])})")
    result = subprocess.run([sys.executable, "-m", module, *extra], cwd=str(PROJECT_ROOT), env=_pipeline_env())
    sys.exit(result.returncode)


def _build_parser():
    epilog = (
        "คำสั่งย่อย (ไม่ใส่ = เมนูเลือกโหมด 1-4):\n"
        "  trend thai [--top-n 10]          โหมด 1 เทรนด์ประเทศไทย\n"
        "  trend refresh <รอบ>              โหมด 2 อัปเดตรอบเดิมด้วย Google Trends ล่าสุด\n"
        "  trend brand                      โหมด 3 ค้นหาแบรนด์ในเทรนด์ (เลือกรอบที่มีอยู่)\n"
        "  trend focus \"กันแดด\"             โหมด 4 เจาะเรื่อง (ไทย)\n"
        "  trend runs                       รายชื่อรอบใน output/runs/\n"
        "  trend report <ชนิด> [ตัวเลือก]     สร้าง/ตรวจรายงานของรอบที่มีอยู่: " + " / ".join(REPORT_MODULES) + "\n"
        "                                   เช่น trend report trend --run <รอบ> --pptx · trend report brand --run <รอบ> --brand Mizumi\n"
        "ตัวเลือกแบบเดิม (--thai / --refresh / --focus) ยังใช้ได้")
    parser = argparse.ArgumentParser(prog="trend", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=epilog,
                                     description="Trend Pipeline v2 - โหมด 1 ไทย / 2 อัปเดตรอบเดิม / 3 ค้นหาแบรนด์ / 4 เจาะเรื่อง")

    def run_options(p, top_n=False, run_id=False, brand=True):
        if top_n:
            p.add_argument("--top-n", type=int, default=None,
                           help=f"จำนวนเทรนด์อันดับแรกที่ใช้หลังพยากรณ์ (ไม่ใส่ = ถามตอนรัน, Enter = {DEFAULT_TOP_N})")
        if brand:
            p.add_argument("--skip-brand", action="store_true", help="ข้าม ⑬ (จับคู่แบรนด์) ไปเลย ไม่ถาม")
        p.add_argument("--skip-pdf", action="store_true",
                       help="ไม่สร้างรายงาน PDF (⑯ ⑰ ; ⑳ ส่งออกให้ LLM ก็ข้ามด้วย เพราะใช้ผลของ ⑯ ⑰)")
        # 🆕 (2026-11-02) --pptx: PowerPoint (.pptx) แก้ไขได้ข้างไฟล์ PDF - ตั้ง env TREND_PPTX=1 ให้ทุกขั้น
        p.add_argument("--pptx", action="store_true",
                       help="สร้าง PowerPoint (.pptx) แก้ไขได้ข้างรายงาน PDF ด้วย - ไม่บังคับ พังแล้ว PDF ยังออกตามปกติ ; ไม่ใช้ร่วมกับ --skip-pdf")
        if run_id:
            # 🆕 (2026-09-26) --run-id: ตั้งชื่อรอบเองเพื่อรู้ว่าผลจะลงโฟลเดอร์ไหน
            p.add_argument("--run-id", default=None,
                           help="ชื่อโฟลเดอร์รอบใน output/runs/ (ไม่ใส่ = thailand_<วันเวลา> / focus_<เรื่อง>_<วันเวลา>) - ต้องยังไม่มีหรือว่างอยู่")

    # ตัวเลือกแบบเดิม (ไม่มีคำสั่งย่อย) - คำสั่งเดิมทุกตัวยังใช้ได้
    run_options(parser, top_n=True, run_id=True)
    # 🆕 (2026-09-30) เลิกวาด Plot_bump_chart / Plot_trend_map - รับ flag ไว้ไม่ให้คำสั่งเดิมพัง
    parser.add_argument("--skip-plots", action="store_true", help=argparse.SUPPRESS)
    # 🆕 (2026-10-07) โหมด 2 แบบไม่โต้ตอบ (เช่น ตั้งเวลาอัปเดตรายเดือน)
    parser.add_argument("--refresh", default=None, metavar="RUN",
                        help="โหมด 2 อัปเดตรอบเดิม (ชื่อโฟลเดอร์ใน output/runs/) - เหมือน `trend refresh <รอบ>`")
    parser.add_argument("--thai", action="store_true", help="โหมด 1 เทรนด์ประเทศไทย - เหมือน `trend thai`")
    parser.add_argument("--focus", default=None, metavar="TOPIC", help="โหมด 4 เจาะเรื่อง - เหมือน `trend focus <เรื่อง>`")

    sub = parser.add_subparsers(dest="command", metavar="<คำสั่งย่อย>")
    p = sub.add_parser("thai", help="โหมด 1 เทรนด์ประเทศไทย")
    run_options(p, top_n=True, run_id=True)
    p = sub.add_parser("refresh", help="โหมด 2 อัปเดตรอบเดิมด้วย Google Trends ล่าสุด (ผลลงรอบใหม่)")
    p.add_argument("refresh", metavar="RUN", help="ชื่อรอบใน output/runs/ (ดู `trend runs`)")
    run_options(p)
    sub.add_parser("brand", help="โหมด 3 ค้นหาแบรนด์ในเทรนด์ของรอบที่มีอยู่")
    p = sub.add_parser("focus", help="โหมด 4 เจาะเรื่อง (ไทย) -> Excel + PDF + PowerPoint")
    p.add_argument("focus", metavar="TOPIC", help="เรื่องที่อยากเจาะ เช่น กันแดด, PDRN, ผมร่วง")
    run_options(p, run_id=True, brand=False)
    sub.add_parser("runs", help="รายชื่อรอบใน output/runs/")
    sub.add_parser("menu", help="เมนูเลือกโหมด 1-4 (เหมือนไม่ใส่คำสั่ง)")
    p = sub.add_parser("report", help="สร้าง/ตรวจรายงานของรอบที่มีอยู่ (ส่งตัวเลือกต่อให้สคริปต์)")
    p.add_argument("kind", choices=list(REPORT_MODULES), help=" / ".join(f"{k} = {v[0]}" for k, v in REPORT_MODULES.items()))
    p.add_argument("extra", nargs=argparse.REMAINDER, help="ตัวเลือกของสคริปต์นั้น เช่น --run <รอบ> --brand <แบรนด์> --pptx")
    return parser


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)
    for k, v in _DEFAULTS.items():
        if not hasattr(args, k):
            setattr(args, k, v)

    if args.command == "runs":
        list_runs()
        return
    if args.command == "report":
        run_report(args.kind, args.extra)
        return
    if args.command == "brand":
        run_mode_brand_lookup()
        return
    if args.command == "thai":
        args.thai = True

    if args.pptx and args.skip_pdf:
        print("⚠️ --pptx ไม่มีผลเมื่อใช้ --skip-pdf (PowerPoint สร้างพร้อมรายงาน PDF)")
    elif args.pptx:
        os.environ["TREND_PPTX"] = "1"   # _pipeline_env() คัดลอก os.environ ให้ทุกขั้น - builder อ่านค่านี้ (render.pptx_wanted)
    if args.refresh and args.top_n is not None:
        parser.error("--refresh ใช้หัวข้อ จำนวนปี และ Top N ของรอบเดิม - ใส่ --top-n พร้อมกันไม่ได้")

    if args.refresh:
        run_mode_refresh(args)
        return
    if args.thai:
        run_mode_thai(args)
        return
    if args.focus is not None:
        run_mode_focus(args)
        return

    print("=" * 70)
    print("Trend Pipeline v2")
    print("=" * 70)
    print("เลือกโหมด:")
    print("  1. เทรนด์ประเทศไทย (concept ความงามไทย + โมเดลไทย)")
    print("  2. อัปเดตรอบเดิมด้วย Google Trends ล่าสุด (เทรนด์เดิม ผลลงรอบใหม่)")
    print("  3. ค้นหาแบรนด์สินค้าในเทรนด์ (ใช้ผลรอบที่มีอยู่แล้ว ไม่ต้องรันใหม่)")
    print("  4. เจาะเรื่องที่สนใจ (ไทย): พิมพ์เรื่องอะไรก็ได้ -> คนพูดถึงอะไร + เทรนด์ + สรุป")
    # 🆕 (2026-11-30) ถอดโหมด worldwide ทั้งชุดแล้ว (ต่อไปทำเทรนด์แยกรายโซน) + เรียงเลขโหมดใหม่ตามที่เจ้าของงานสั่ง ; Enter = 1
    mode = input("เลือก [1/2/3/4] (Enter = 1): ").strip() or "1"

    if mode == "1":
        run_mode_thai(args)
    elif mode == "2":
        run_mode_refresh(args)
    elif mode == "3":
        run_mode_brand_lookup()
    elif mode == "4":
        run_mode_focus(args)
    else:
        print(f"❌ ไม่มีโหมด {mode!r} - เลือก 1, 2, 3 หรือ 4")
        sys.exit(1)


if __name__ == "__main__":
    main()
