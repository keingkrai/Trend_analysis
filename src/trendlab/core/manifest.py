# -*- coding: utf-8 -*-
"""_manifest.json ของรอบ: STAGE_IO_MAP (input/output ของแต่ละขั้น) + บันทึกเวลา/โมเดล/hash ตอนสคริปต์จบ (atexit)

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""
import atexit
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from trendlab.core import artifacts
from trendlab.core.run_context import OUTPUTS

# ---------------------------------------------------------------------------
# 🆕 (2026-09-12, audit C5) reproducibility manifest ต่อขั้น - เขียนอัตโนมัติผ่าน atexit ไม่ต้องแก้โค้ด
# เพิ่มในแต่ละสคริปต์ของ 10 ขั้นเลย (ทุกขั้นของ v2 import bootstrap.py อยู่แล้วเป็นบรรทัดแรกๆ)
#
# ทำไมต้องมี: audit ขอ "manifest ต่อขั้น (hash input, โมเดล, เวลา) + ขั้นถัดไปตรวจ manifest ขั้นก่อนหน้า
# ก่อนเริ่ม" ระบบแยก output/runs/<run_id>/ ที่ทำไปแล้ว (2026-09-12, เหตุผลอื่น) แก้ปัญหา "ผลจากคนละรอบปนกัน"
# ไปส่วนหนึ่งแล้ว แต่ยังไม่รู้ **ภายในรอบเดียวกัน** ว่าขั้นไหนใช้โมเดลอะไรจริง (โปรเจกต์นี้มี fallback
# Typhoon/NVIDIA/Gemini/Gemma/DeepSeek เยอะมากเวลา credit หลัก (OpenRouter) หมด - ถ้าไม่บันทึกไว้จะไม่มี
# ทางรู้ย้อนหลังว่ารายงานฉบับหนึ่งมาจากโมเดลอะไรบ้างผสมกัน) และไม่รู้ว่าไฟล์ input ที่ขั้นถัดไปอ่านจริง
# ตรงกับที่ขั้นก่อนหน้าเขียนไว้ล่าสุดหรือเปล่า (เช่น ไฟล์ถูกแก้มือระหว่างดีบัก/มาจากคนละรอบเพราะลืมตั้ง
# TREND_RUN_ID)
#
# STAGE_IO_MAP คือ source of truth เดียวว่า "สคริปต์ไหนอ่าน/เขียนไฟล์อะไรจริง" (ตรวจจาก grep "OUTPUTS /"
# ทั้งโปรเจกต์ 2026-09-12 ไม่ได้เดา) - ต้องแก้ตรงนี้จุดเดียวถ้าขั้นไหนเปลี่ยนไฟล์ input/output จริง
STAGE_IO_MAP = {
    "paper_stream": {"inputs": [], "outputs": [artifacts.PAPER_STREAM]},
    "social_stream": {"inputs": [], "outputs": [artifacts.SOCIAL_STREAM]},
    "news_stream": {"inputs": [], "outputs": [artifacts.NEWS_STREAM]},
    # 🆕 (2026-10-27) สาย Search (Google Trends คำค้นกำลังขึ้นรายหมวด) ใช้แทน 3 สายด้านบนในรอบใหม่ - src/trendlab/streams/search/
    "search_stream": {"inputs": [], "outputs": [artifacts.SEARCH_STREAM, artifacts.SEARCH_CANDIDATES]},
    "fetch_trends_worldwide_serpapi": {
        "inputs": [artifacts.PAPER_STREAM, artifacts.SOCIAL_STREAM,
                   artifacts.NEWS_STREAM, artifacts.SEARCH_STREAM],
        "outputs": [artifacts.FORECAST],
    },
    "run_category_aggregation": {
        "inputs": [artifacts.FORECAST],
        "outputs": [artifacts.CATEGORY_OVERALL],
    },
    "rank_trends": {
        # 🆕 (2026-09-30) + ค่าการค้นหารายเดือนของ ⑦ ใช้คำนวณคะแนนการเติบโต (growth_score.py) แทน Z_Delta
        "inputs": [artifacts.PAPER_STREAM,
                   artifacts.SOCIAL_STREAM, artifacts.NEWS_STREAM,
                   artifacts.SEARCH_STREAM,
                   artifacts.FORECAST_MONTHLY_PATH,
                   artifacts.FORECAST_KEYWORDS_PATH],
        "outputs": [artifacts.RANK_SCORE, artifacts.LONGEVITY,
                    artifacts.GROWTH_SCORE],
    },
    "extract_trend_highlights": {
        # 🆕 (2026-09-16) + ผล ⑥ ใช้คัด Top N เทรนด์ + ผลพยากรณ์ของ ⑦ ใช้ทำสำเนา step5c_..._top{N}.xlsx
        # (ไฟล์สำเนาชื่อเปลี่ยนตาม N จึงไม่ได้ใส่ใน outputs ที่ต้องเป็นชื่อตายตัว)
        "inputs": [artifacts.PAPER_STREAM, artifacts.SOCIAL_STREAM,
                   artifacts.NEWS_STREAM, artifacts.SEARCH_STREAM,
                   artifacts.RANK_SCORE,
                   artifacts.FORECAST_CLUSTERS_PATH],
        "outputs": [artifacts.HIGHLIGHTS],
    },
    "validate_at_scale_nvidia": {
        "inputs": [artifacts.HIGHLIGHTS],
        "outputs": [artifacts.SUPPLY_MATCH],
    },
    "cross_category_discovery": {
        "inputs": [],
        "outputs": [artifacts.CROSS_CATEGORY_DISCOVERY],
    },
    "run_stepic_report": {
        # 🆕 (2026-09-16) + ผล ⑪ ใช้อ่านชุด Top N ที่คัดไว้ (selected_trends) ให้รายงานตรงกับ ⑪-⑫
        "inputs": [artifacts.PAPER_STREAM, artifacts.SOCIAL_STREAM,
                   artifacts.NEWS_STREAM, artifacts.SEARCH_STREAM,
                   artifacts.SUPPLY_MATCH,
                   artifacts.FORECAST, artifacts.LONGEVITY,
                   artifacts.HIGHLIGHTS,
                   # 🆕 (2026-10-01) + คะแนนการเติบโตของ ⑥ ใช้ทำข้อมูลพยากรณ์เข้า STEPIC และภาพรวมตลาด
                   artifacts.GROWTH_SCORE, artifacts.RANK_SCORE],
        "outputs": [artifacts.MASTER_REPORT, artifacts.STEPIC_RAW,
                    artifacts.STEPIC_FINAL, artifacts.MARKET_OVERVIEW,
                    artifacts.TREND_ANALYSIS],
    },
    "build_pdf_report": {
        # 🆕 (2026-09-25) ⑯ รายงาน PDF ภาษาอังกฤษ - อ่านผลของขั้นเทรนด์มาจัดหน้า (ไม่รวมผล ⑬ แบรนด์)
        "inputs": [artifacts.HIGHLIGHTS, artifacts.RANK_SCORE,
                   artifacts.FORECAST, artifacts.LONGEVITY,
                   artifacts.CATEGORY_OVERALL, artifacts.SUPPLY_MATCH,
                   artifacts.STEPIC_FINAL, artifacts.STEPIC_RAW,
                   artifacts.GROWTH_SCORE, artifacts.MARKET_OVERVIEW,
                   artifacts.TREND_ANALYSIS],
        # 🆕 (2026-09-25) + ฉบับภาษาไทย (_TH) - build_pdf_report.py สร้าง 2 ภาษาในรันเดียว
        "outputs": [artifacts.TREND_REPORT_PDF, artifacts.TREND_REPORT_PDF_TH, artifacts.REPORT_CONTEXT,
                    artifacts.REPORT_ENRICHMENT, artifacts.REPORT_ENRICHMENT_TH],
    },
    "build_brand_report": {
        # 🆕 (2026-09-26) ⑰ รายงานแบรนด์ PDF - อ่านผล ⑬ phase3_brand_coverage_<แบรนด์>.json และเขียน
        # phase6_brand_report_<แบรนด์>*.pdf ชื่อเปลี่ยนตามแบรนด์ จึงไม่ได้ใส่ในรายการ (ต้องเป็นชื่อตายตัว)
        "inputs": [artifacts.HIGHLIGHTS, artifacts.RANK_SCORE,
                   artifacts.FORECAST, artifacts.SUPPLY_MATCH],
        "outputs": [],
    },
    "build_brand_category_report": {
        # 🆕 (2026-10-05) ⑱ รายงานหมวด x ระดับราคา PDF - อ่านผล ⑬ (phase3_brand_coverage_<แบรนด์>.json ช่อง price_tiers) และเขียน
        # phase6_brand_category_report_<แบรนด์>*.pdf ชื่อเปลี่ยนตามแบรนด์ จึงไม่ได้ใส่ในรายการ (ต้องเป็นชื่อตายตัว)
        "inputs": [artifacts.HIGHLIGHTS, artifacts.RANK_SCORE,
                   artifacts.FORECAST, artifacts.SUPPLY_MATCH],
        "outputs": [],
    },
}

_MODELS_USED_THIS_STAGE = {}  # {model_name: จำนวนครั้งที่ patch เข้าใช้จริงในขั้นนี้}


def record_model_used(model_name):
    """ให้ use_typhoon()/use_nvidia()/use_gemini()/use_gemma()/use_deepseek()/use_deepseek_nvidia()
    (และ use_typhoon_v2() ใน run_stepic_report.py) เรียกตอน patch จริง เพื่อให้ manifest ของขั้นนี้
    บันทึกไว้ว่า "เผลอใช้โมเดลสำรอง" ตัวไหนบ้าง - ไม่ต้องรอ manifest write ตอนจบ ก็สะสมไว้ในตัวแปรนี้ก่อน"""
    _MODELS_USED_THIS_STAGE[model_name] = _MODELS_USED_THIS_STAGE.get(model_name, 0) + 1


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_stage_manifest():
    """atexit hook - เขียน/อัปเดต entry ของขั้นนี้ใน OUTPUTS/_manifest.json อัตโนมัติตอน interpreter จบ
    (ทั้งจบปกติ, sys.exit(), และ unhandled exception - เทสแล้วว่า atexit ยังทำงานทั้ง 3 กรณี) ไม่ต้องให้
    แต่ละสคริปต์เรียกเอง เพราะทุกขั้นของ v2 import bootstrap.py (โมดูลนี้) อยู่แล้วเป็นบรรทัดแรกๆ

    stage ที่ไม่อยู่ใน STAGE_IO_MAP (สคริปต์ทดลอง/legacy/pytest ฯลฯ) จะไม่ถูกบันทึก - กันไฟล์ manifest
    รกด้วยสคริปต์ที่ไม่ได้อยู่ใน main.py's STAGES จริง"""
    stage = Path(sys.argv[0]).stem
    if stage not in STAGE_IO_MAP:
        return
    io = STAGE_IO_MAP[stage]

    manifest_path = OUTPUTS / artifacts.MANIFEST
    manifest = {}
    if manifest_path.exists():
        try:
            with open(manifest_path, encoding="utf-8") as f:
                manifest = json.load(f)
        except (json.JSONDecodeError, OSError):
            manifest = {}

    # 🆕 (2026-10-27) ไฟล์ผลของสายหลักฐาน: แต่ละรอบมีแค่สายที่รอบนั้นใช้ (รอบใหม่ = Search, รอบเก่า = Paper/Social/News)
    # ไม่มีไฟล์ของสายอื่นไม่ใช่ปัญหา จึงไม่เตือน
    from trendlab.common.streams import STREAM_FILES as _STREAM_FILES
    stream_files = set(_STREAM_FILES.values())
    input_hashes, input_warnings = {}, []
    for fname in io["inputs"]:
        fp = OUTPUTS / fname
        if not fp.exists():
            if fname not in stream_files:
                input_warnings.append(f"{fname}: ไม่เจอไฟล์ (ขั้นก่อนหน้ายังไม่ได้รันในรอบนี้)")
            continue
        try:
            actual_hash = _sha256_file(fp)
        except OSError:
            continue
        input_hashes[fname] = actual_hash
        # เทียบกับ hash ที่ขั้นที่เขียนไฟล์นี้ (หาจาก STAGE_IO_MAP) ประกาศไว้ตอนตัวเองเขียนเสร็จ - ถ้าไม่
        # ตรง แปลว่าไฟล์เปลี่ยนไปหลังจากนั้น (แก้มือ/มาจากคนละรอบ) ไม่ block แค่เตือน (ดูเหตุผลในเอกสาร)
        producer = next((s for s, v in STAGE_IO_MAP.items() if fname in v["outputs"]), None)
        if producer and producer in manifest:
            expected_hash = manifest[producer].get("output_hashes", {}).get(fname)
            if expected_hash and expected_hash != actual_hash:
                input_warnings.append(
                    f"{fname}: hash ไม่ตรงกับตอน '{producer}' เขียนไว้ล่าสุด (ไฟล์เปลี่ยนหลังจากนั้น) "
                    f"expected={expected_hash[:12]} actual={actual_hash[:12]}"
                )

    output_hashes = {}
    for fname in io["outputs"]:
        fp = OUTPUTS / fname
        if fp.exists():
            try:
                output_hashes[fname] = _sha256_file(fp)
            except OSError:
                pass

    manifest[stage] = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "run_id": os.environ.get("TREND_RUN_ID", ""),
        "topic": os.environ.get("TREND_TOPIC", ""),
        "years": os.environ.get("TREND_YEARS", ""),
        "models_used": dict(_MODELS_USED_THIS_STAGE),
        "input_hashes": input_hashes,
        "output_hashes": output_hashes,
        "input_warnings": input_warnings,
    }
    try:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
    except OSError:
        return

    if input_warnings:
        print(f"\n⚠️  [manifest] {stage}: พบปัญหา reproducibility {len(input_warnings)} จุด "
              f"(ดู {manifest_path.name}):")
        for w in input_warnings:
            print(f"   - {w}")


atexit.register(_write_stage_manifest)
