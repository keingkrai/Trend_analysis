# -*- coding: utf-8 -*-
"""
แปลง sasa.csv (ร้าน Sasa บน Shopee - ส่งจากฮ่องกง, ดึงจริง 2026-11-05..10) เป็น sasa_product.csv ที่ pipeline อ่าน
ไฟล์เป็น schema เดียวกับ shopee_boots.csv (45 คอลัมน์ตรงกัน) จึงใช้ตัวแปลงของ Boots (build_boots_catalog.to_catalog_frame) ต่อ ต่างกัน 2 อย่าง:

  1. ชื่อแบรนด์: ชื่อสินค้า Sasa เป็นภาษาอังกฤษเกือบหมด (ไทยปนแค่ 6%) LLM จึงทำความสะอาดชื่อแบรนด์ได้ดี (brand_name มี 98.5% ของแถว)
     ขณะที่ raw_brand_name ว่าง 26% และสกปรก ("Lancome(ลังโคม）", "ฺBiotherm", "SK ll", "ABOUT_TONE.") - กลับกับ Boots ที่ชื่อไทยทำให้ brand_name เพี้ยน
     -> ใช้ brand_name ก่อน, ว่างค่อยใช้ raw, ไม่มีเลย = ตัดแถวทิ้ง; แบรนด์ของร้านเอง (Sasatinnie) ไม่ใช่ชื่อร้าน ไม่ต้องแยก
     ชื่อที่สะกดต่างจาก Konvy (L'Oreal Paris / Lancome / Kerastase ...) ไปจับคู่ตอนรวมตลาด (add_store ใช้ config/brand_aliases.json + การสะกดของ Konvy)
  2. สต็อก: เหมือน Boots - คอลัมน์ stock คือคลังโปรโมชั่น ไม่ใช่สต็อกจริง ค่าว่าง = หน้าสินค้าเขียน "สินค้าพร้อมส่ง" (24% ของแถว แต่มี 76% ของยอดขายรวม)
     -> in_stock = True ทุกแถว ไม่กรองสต็อก
  ที่ตรงกับ Boots: ไม่มีรีวิว/คะแนน, sold_count = historical_sold ของ Shopee (ยอดสะสม), ราคา "฿984" อ่านได้ 100%

ใช้: python tool/product/build_sasa_catalog.py            # market/sasa.csv -> market/sasa_product.csv
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

TOOL_DIR = Path(__file__).resolve().parent.parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))

from product import build_boots_catalog as bb  # noqa: E402
from product import size_standardiser as ss  # noqa: E402
from product.build_market_catalog import SASA, SASA_CSV  # noqa: E402

HERE = Path(__file__).resolve().parent
SRC_PATH = HERE / "market" / "sasa.csv"
CSV_PATH = SASA_CSV
RETAILER = SASA


def pick_brand(raw, name):
    """raw_brand_name + brand_name ของแถว -> ชื่อแบรนด์ หรือ None เมื่อไม่มีข้อมูลเลย (เหตุผลดู docstring ข้อ 1)"""
    return bb._text(name) or bb._text(raw) or None


def to_catalog_frame(raw):
    """DataFrame ดิบจาก sasa.csv -> DataFrame schema ที่ pipeline อ่าน (ตัวแปลงเดียวกับ Boots; retailer = Sasa, เลือกแบรนด์ด้วย pick_brand ของไฟล์นี้)"""
    return bb.to_catalog_frame(raw, retailer=RETAILER, pick=pick_brand)


def main():
    ap = argparse.ArgumentParser(description="แปลง sasa.csv -> sasa_product.csv (schema ที่ pipeline อ่าน)")
    ap.add_argument("--src", type=Path, default=SRC_PATH)
    ap.add_argument("--out", type=Path, default=CSV_PATH)
    args = ap.parse_args()
    raw = pd.read_csv(args.src, encoding="utf-8-sig", low_memory=False)
    out = to_catalog_frame(raw)
    out.to_csv(args.out, index=False, encoding="utf-8-sig")
    print(f"อ่าน {len(raw)} แถว -> บันทึก {args.out.name}: {len(out)} แถว (ตัดแถวไม่มีแบรนด์ {len(raw) - len(out)})")
    print(f"  แบรนด์ {out['brand'].nunique()} | ขนาดใช้ได้ {out['size_flag'].isin(ss.USABLE_FLAGS).mean() * 100:.1f}% | เลนส์/น้ำยาเลนส์ {int(out['is_lens'].sum())}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
