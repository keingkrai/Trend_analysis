# -*- coding: utf-8 -*-
"""ตำแหน่งโฟลเดอร์และไฟล์ข้อมูลนำเข้าของโปรเจกต์ - ที่เดียว (restructure Phase 1 + 4, 2026-11-30)

โค้ดทุกไฟล์ใช้ค่าจากที่นี่แทนการนับ `Path(__file__).parents[N]` หรือพิมพ์ "output" / "_checkpoints" เอง
(ชื่อไฟล์ผลลัพธ์ในโฟลเดอร์รอบอยู่ที่ core/artifacts.py)

    main/                          PROJECT_ROOT   (ตั้งทับได้ด้วย env TREND_PROJECT_ROOT)
    ├─ config/                     CONFIG_DIR
    ├─ data/                       DATA_DIR
    │  ├─ reference/               REFERENCE_DIR  Euromonitor, ใบจดแจ้ง อย., ตารางหมวดสินค้า (ข้อมูลอ้างอิง ไม่ได้ scrape เอง)
    │  ├─ catalogs/                CATALOG_DIR    แค็ตตาล็อกสินค้าจากร้าน (Konvy + ร้านเดิม) - เดิม tool/product/market/
    │  ├─ inbox/  history/         ㉓ ingest (ตั้งทับได้ด้วย env TREND_DATA_DIR - ดู sources/ingest.py)
    ├─ output/                     OUTPUT_ROOT
    │  ├─ runs/<run_id>/           RUNS_DIR       ผลรันจริงแต่ละรอบ (เดิม output/<run_id>/)
    │  ├─ cache/                   CACHE_DIR      cache ข้ามรอบ เช่น embedding สินค้า (เดิม output/_checkpoints/) ห้ามลบ
    │  └─ scratch/                 SCRATCH_DIR    รอบ adhoc / ทดลอง / สำรอง / ไฟล์ตรวจทาน (ไม่ใช่ผลรันจริง)
    └─ src/trendlab/               PACKAGE_DIR
"""
import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(os.environ.get("TREND_PROJECT_ROOT") or PACKAGE_DIR.parents[1])
CONFIG_DIR = PROJECT_ROOT / "config"

# --- ข้อมูลนำเข้า ----------------------------------------------------------------------------------
DATA_DIR = PROJECT_ROOT / "data"
REFERENCE_DIR = DATA_DIR / "reference"
CATALOG_DIR = DATA_DIR / "catalogs"

EUROMONITOR_XLSX = REFERENCE_DIR / "euromonitor.xlsx"                    # Euromonitor Thailand Beauty and Personal Care
EUROMONITOR_CATEGORY_MAP_CSV = REFERENCE_DIR / "euromonitor_category_map.csv"   # สินค้า -> หมวด Euromonitor
EUROMONITOR_LLM_LABELS = REFERENCE_DIR / "euromonitor_llm_labels.jsonl"  # หมวดที่ LLM จัดให้ (classify_products_llm)
FDA_XLSX = REFERENCE_DIR / "FDA.xlsx"                                    # ใบจดแจ้งเครื่องสำอาง อย.
TAXONOMY_CSV = REFERENCE_DIR / "product_category.csv"                    # ตารางหมวดสินค้า L1-L4 (อยู่ใน git)

KONVY_XLSX = CATALOG_DIR / "konvy_product.xlsx"                          # ไฟล์ scrape Konvy ดิบ
KONVY_CSV = CATALOG_DIR / "konvy_product.csv"                            # แค็ตตาล็อก Konvy ที่ทำความสะอาดแล้ว
MARKET_CSV = CATALOG_DIR / "market_product.csv"                          # ตลาดเปรียบเทียบ (Konvy ล้วนตั้งแต่ 2026-11-24)
MARKET_PAIRS_CSV = CATALOG_DIR / "market_product_pairs.csv"
MARKET_SUMMARY_JSON = CATALOG_DIR / "market_product_summary.json"
WATSONS_CSV = CATALOG_DIR / "watsons_product.csv"                        # แค็ตตาล็อก Watsons เดิม (อยู่ใน git)

# --- ผลลัพธ์ -----------------------------------------------------------------------------------------
OUTPUT_ROOT = PROJECT_ROOT / "output"
RUNS_DIR = OUTPUT_ROOT / "runs"
CACHE_DIR = OUTPUT_ROOT / "cache"
CHECKPOINTS_DIR = CACHE_DIR        # ชื่อเดิม (output/_checkpoints/)
SCRATCH_DIR = OUTPUT_ROOT / "scratch"
REVIEW_DIR = SCRATCH_DIR / "review"            # ไฟล์ให้คนตรวจ เช่น พจนานุกรม concept (เดิม output/_review/)
EXPERIMENTS_DIR = SCRATCH_DIR / "experiments"  # งานทดลอง (เดิม output/_experiments/)

# --- โปรเจกต์ข้างเคียง --------------------------------------------------------------------------------
# Web_Scraping (ตัว scrape Konvy / Lemon8 / TikTok) - ค่าเริ่มต้น = โฟลเดอร์ Web_Scraping ข้าง Trend/ ; ตั้งทับด้วย env TREND_WEB_SCRAPING_DIR
WEB_SCRAPING_DIR = Path(os.environ.get("TREND_WEB_SCRAPING_DIR") or PROJECT_ROOT.parent.parent / "Web_Scraping")


def run_dir(run_id):
    """โฟลเดอร์ของรอบ: รอบ adhoc_* (รันสคริปต์เดี่ยวโดยไม่ตั้ง TREND_RUN_ID) อยู่ใน scratch/ ; รอบอื่นอยู่ใน runs/
    ("_legacy_flat" = runs/ ตรงๆ - sentinel ของชุดข้อมูลก่อนมีระบบแยกรอบ)"""
    if run_id == "_legacy_flat":
        return RUNS_DIR
    if run_id.startswith("adhoc_"):
        return SCRATCH_DIR / run_id
    return RUNS_DIR / run_id
