# -*- coding: utf-8 -*-
"""
แปลง shopee_boots.csv (ร้าน Boots ทางการบน Shopee, ดึงจริง 2026-11-02..05) เป็น boots_product.csv ที่ pipeline อ่าน
schema ตระกูลเดียวกับ konvy_product.xlsx แล้ว (คอลัมน์ 45 ตัวตรงกัน) ต่างกันแค่ที่ต้องจัดการ 3 อย่าง:

  1. ชื่อแบรนด์: raw_brand_name เชื่อได้กว่า brand_name ที่ LLM ทำความสะอาดจากชื่อไทย (Eucerin -> "Yuserin", Mistine -> "Misstin")
     แต่สินค้าแบรนด์อื่นในร้าน Boots มักติดชื่อร้าน (raw = "Boots" แต่ brand_name = "Seventeen" / "Soap & Glory", หรือ raw = "Boots Vitamin")
     -> ใช้ raw เป็นหลัก ยกเว้น raw ว่างหรือเป็นชื่อร้าน ให้ใช้ brand_name; ทั้งคู่เป็นชื่อร้าน = แบรนด์ Boots เอง; ไม่มีเลย = ตัดแถวทิ้ง
  2. สต็อก: คอลัมน์ stock ของไฟล์นี้คือ "คลังโปรโมชั่น" (Discount stock บนหน้าสินค้า ดู get_sold_wastons/Boots/prepare_for_clean.py)
     ไม่ใช่สต็อกจริง - ค่าว่าง = หน้าสินค้าเขียน "สินค้าพร้อมส่ง" (647 จาก 740 แถว) และเป็นตัวขายดี (80% ของ top 100 ตามมูลค่าขาย)
     -> in_stock = True ทุกแถว (build_market_catalog ไม่กรองสต็อกร้านนี้); ไม่มีข้อมูลว่าชิ้นไหนหมดจริง
  3. ไม่มีรีวิว/คะแนน (review_count, rating_score ว่างทุกแถว) - ไฟล์นี้มีแต่ยอดขาย (sold_count = historical_sold ของ Shopee = ยอดสะสม เหมือน Konvy)
  4. ชื่อสินค้า: ชื่อบน Shopee ยาวและปนไทย (27% ไม่มีคำอังกฤษเกิน 1 คำ) ขณะที่ชื่อ Konvy เป็น "แบรนด์ ชื่อ ขนาด #เฉด" ภาษาอังกฤษ -> product_name ใหม่สร้างจาก
     product_name_clean + ขนาด + เลขเฉด (ของเดิมเก็บใน product_name_raw); ชื่อสะอาดที่ถอดจากชื่อไทยมักสะกดแบรนด์เพี้ยน ("Urissin Dermopure ..." ของ Eucerin)
     จึงแทนหัวชื่อด้วยแบรนด์จริงก่อน (fix_brand_prefix; ของเดิมอยู่ใน product_name_clean_raw) - ชื่อซ้ำกันในแบรนด์ (มักเป็นคนละเฉด) ใช้ส่วนภาษาอังกฤษของชื่อเดิมแทน

ใช้: python tool/product/build_boots_catalog.py            # market/shopee_boots.csv -> market/boots_product.csv
"""
import argparse
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

TOOL_DIR = Path(__file__).resolve().parent.parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))

from product import build_eve_catalog as be  # noqa: E402
from product import build_konvy_catalog as bk  # noqa: E402
from product import size_standardiser as ss  # noqa: E402
from product.build_market_catalog import BOOTS, BOOTS_CSV, norm_brand, shade_codes  # noqa: E402

HERE = Path(__file__).resolve().parent
SRC_PATH = HERE / "market" / "shopee_boots.csv"
CSV_PATH = BOOTS_CSV
RETAILER = BOOTS
SHOP_BRAND = "Boots"
SPELLING = {"no7": "No7"}   # ไฟล์เขียนทั้ง "No 7" / "NO7" - ใช้ชื่อจริงของแบรนด์

REQUIRED = list(bk.REQUIRED) + ["brand_name", "product_name_clean", "product_size", "size_unit", "stock"]


def _text(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    return str(v).strip()


def _is_shop_name(name):
    """ชื่อที่ขึ้นต้นด้วยชื่อร้าน: Boots / BOOTS / Boots Vitamin / BOOTS FLAVOUR"""
    return norm_brand(name).startswith("boots")


def pick_brand(raw, name):
    """raw_brand_name + brand_name ของแถว -> ชื่อแบรนด์ หรือ None เมื่อไม่มีข้อมูลเลย (เหตุผลดู docstring ข้อ 1)"""
    raw, name = _text(raw), _text(name)
    if not raw and not name:
        return None
    if raw and not _is_shop_name(raw):
        picked = raw
    elif name and not _is_shop_name(name):
        picked = name
    else:
        picked = SHOP_BRAND
    return SPELLING.get(norm_brand(picked), picked)


def fix_brand_prefix(clean, brand):
    """ชื่อสะอาด + แบรนด์ -> ชื่อที่ขึ้นต้นด้วยแบรนด์จริง: ตรงอยู่แล้ว (ไม่สนตัวพิมพ์/เว้นวรรค) คงเดิม; หัวชื่อคล้ายแบรนด์ = สะกดเพี้ยน แทนที่; ไม่คล้าย = เติมนำหน้า"""
    words = _text(clean).split()
    if not words:
        return brand
    key = norm_brand(brand)
    n = max(1, len(brand.split()))
    heads = [norm_brand(" ".join(words[:k])) for k in range(1, min(n + 1, len(words)) + 1)]
    if key in heads:
        return " ".join(words)
    ratios = [SequenceMatcher(None, h, key).ratio() for h in heads[:n]]
    best = max(range(len(ratios)), key=ratios.__getitem__)
    if ratios[best] >= 0.55:
        return " ".join([brand] + words[best + 1:])
    return " ".join([brand] + words)


def size_text(size, unit):
    """150.0, "ml" -> "150ml"; 60.0, "Capsules" -> "60 Capsules"; ไม่มีขนาดหรือ 1 ชิ้น -> "" (ไม่บอกอะไร)"""
    try:
        value = float(size)
    except (TypeError, ValueError):
        return ""
    unit = _text(unit)
    if value != value or value <= 0 or not unit or (value == 1 and unit.lower().startswith(("pc", "piece"))):
        return ""
    return f"{value:g}{unit.lower()}" if len(unit) <= 2 else f"{value:g} {unit}"


def display_name(raw_name, clean, size, unit, with_shade=True):
    """ชื่อที่แสดงในรายงาน (ชื่อสะอาดที่แก้แบรนด์แล้ว) = ชื่อสะอาด + ขนาด + เลขเฉด เมื่อชื่อเดิมระบุเลขเดียวและชื่อสะอาดยังไม่มี
    with_shade=False: หมวดอื่นนอกเครื่องสำอาง เลขในชื่อมักเป็นจำนวนแพ็ก/รหัสสูตร ("Pack 2", "Nia-C10") ไม่ใช่เฉด"""
    parts = [clean]
    text = size_text(size, unit)
    if text and norm_brand(text) not in norm_brand(clean):
        parts.append(text)
    try:
        codes = shade_codes(raw_name, clean, float(size))
    except (TypeError, ValueError):
        codes = shade_codes(raw_name, clean)
    if with_shade and len(codes) == 1:
        code = next(iter(codes))
        parts.append(f"#{code.zfill(2)}")
    return " ".join(parts)


def english_lead(raw_name):
    """ชื่อเดิมส่วนภาษาอังกฤษก่อนตัวอักษรไทยตัวแรก ตัดเครื่องหมายท้าย"""
    return re.split(r"[฀-๿]", _text(raw_name), maxsplit=1)[0].strip(" -–|,/(.")


def to_catalog_frame(raw, retailer=RETAILER, pick=pick_brand):
    """DataFrame ดิบจาก shopee_boots.csv -> DataFrame schema ที่ pipeline อ่าน (คอลัมน์ของไฟล์ครบ + alias ชื่อเดิม + size_std/... + retailer)
    แถวซ้ำ product_id ตัดเหลือแถวแรก, แถวที่ไม่มีแบรนด์เลยตัดทิ้ง; ไม่แก้ raw
    🆕 (2026-11-11) retailer / pick = ชื่อร้านและกฎเลือกแบรนด์ - build_sasa_catalog.py ใช้ฟังก์ชันนี้ต่อ (ไฟล์ Shopee schema เดียวกัน)"""
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise KeyError(f"{retailer}: ไฟล์ขาดคอลัมน์ที่ pipeline ต้องใช้: {missing}")
    base = raw.copy()
    base["raw_brand_name"] = [pick(r, n) for r, n in zip(base["raw_brand_name"], base["brand_name"])]
    base = base[base["raw_brand_name"].notna()].reset_index(drop=True)
    base["product_id"] = [be._id_text(v) for v in base["product_id"]]
    out = bk.to_catalog_frame(base)
    out = ss.add_size_columns(out)
    out["in_stock"] = True
    out["is_lens"] = [be.is_contact_lens(n, c) for n, c in zip(out["product_name"], out["Category"])]
    out["retailer"] = retailer
    # scraped_date ของไฟล์นี้คือวันดึงรายการสินค้า (02/11 ทุกแถว) แต่รายละเอียดดึงจนถึง 05/11 (collected_at) - รายงานอ่าน scraped_date เป็นช่วงวันเก็บข้อมูล
    if "collected_at" in out.columns:
        dates = pd.to_datetime(out["collected_at"], errors="coerce").dt.strftime("%d/%m/%Y")
        out["scraped_date"] = dates.where(dates.notna(), out.get("scraped_date"))
    # ชื่อที่แสดงในรายงาน - ทำหลังคำนวณขนาด/เลนส์ เพราะ 2 อย่างนั้นอ่านจากชื่อเดิม
    out["product_name_raw"], out["product_name_clean_raw"] = out["product_name"], out["product_name_clean"]
    out["product_name_clean"] = [fix_brand_prefix(c, b) for c, b in zip(out["product_name_clean_raw"], out["brand"])]
    names = [display_name(r, c, s, u, with_shade=cat == "Colour Cosmetics" or "#" in str(r))
             for r, c, s, u, cat in zip(out["product_name_raw"], out["product_name_clean"], out["product_size"], out["size_unit"], out["Category"])]
    out["product_name"] = names
    same = out.duplicated(subset=["brand", "product_name"], keep=False)
    for i in out.index[same]:
        lead = english_lead(out.at[i, "product_name_raw"])
        if len(re.findall(r"[A-Za-z]{2,}", lead)) >= 3:
            out.at[i, "product_name"] = lead
    return out


def main():
    ap = argparse.ArgumentParser(description="แปลง shopee_boots.csv -> boots_product.csv (schema ที่ pipeline อ่าน)")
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
