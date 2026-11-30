# -*- coding: utf-8 -*-
"""ตำแหน่งโฟลเดอร์ของโปรเจกต์ - ที่เดียวที่คำนวณ path จากตำแหน่งไฟล์ (2026-11-30, restructure Phase 1)

โค้ดทุกไฟล์ใช้ค่าจากที่นี่แทนการนับ `Path(__file__).parents[N]` เอง จึงย้ายไฟล์ได้โดย path ไม่เพี้ยน

    main/                      PROJECT_ROOT  (ตั้งทับได้ด้วย env TREND_PROJECT_ROOT)
    ├─ config/                 CONFIG_DIR
    ├─ data/                   DATA_DIR      (ตั้งทับได้ด้วย env TREND_DATA_DIR - ใช้กับ inbox/history ของ ingest)
    │  └─ product/             PRODUCT_DIR   แค็ตตาล็อกสินค้า, Euromonitor, FDA (เดิม tool/product/)
    ├─ output/                 OUTPUT_ROOT   ผลรันแต่ละรอบ
    │  └─ _checkpoints/        CHECKPOINTS_DIR  cache ข้ามรอบ
    └─ src/trendlab/           PACKAGE_DIR
"""
import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(os.environ.get("TREND_PROJECT_ROOT") or PACKAGE_DIR.parents[1])
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
PRODUCT_DIR = DATA_DIR / "product"
OUTPUT_ROOT = PROJECT_ROOT / "output"
CHECKPOINTS_DIR = OUTPUT_ROOT / "_checkpoints"
