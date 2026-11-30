# -*- coding: utf-8 -*-
"""
Phase 3 — ⑬ จับคู่สินค้า (โหมด 1: แบรนด์ที่ขายอยู่บน Konvy จริงอยู่แล้ว; เดิม Watsons) (2026-09-11)
ดู Detail/05 งานที่ยังไม่ได้ทำ/Workflow v2 — แยกสายแล้วรวม.md ส่วน "⑬ จับคู่สินค้า EXFAC"

เจ้าของงานเลือก **โหมด 1** (จาก 2 โหมดที่เสนอ): "แบรนด์ไหนก็ได้ที่ขายอยู่บน Konvy แล้ว" - ผู้ใช้พิมพ์
ชื่อแบรนด์ตอนรัน แทนที่จะแก้ค่าคงที่ในไฟล์แบบ `analysis/run_exfac_trend_match.py` เดิม (ที่ต้อง
COMPANY_NAME/PRODUCT_CATALOG_PATH ก่อนรันทีละบริษัท) — **ไม่ต้องอัปโหลดไฟล์ ไม่ต้อง scrape ใหม่เลย**
เพราะ ⑫ มีข้อมูลสินค้าจริงครบ 10,622 SKU จาก 695 แบรนด์อยู่แล้ว แค่ filter ตาม brand ที่ผู้ใช้เลือก

**ทุก embedding ที่ใช้เป็นของที่คำนวณไว้แล้วจาก ⑫ (`validate_at_scale_nvidia.py`) - ไม่ยิง NVIDIA API
เพิ่มเลยสำหรับฝั่งสินค้า** (โหลด checkpoint .pkl ที่ embed ครบ 10,622 ชิ้นไว้แล้ว) ยิงแค่ 15 ครั้งสำหรับ
เทรนด์ (เหมือนเดิม) แล้วคำนวณ cosine similarity **ใหม่ทั้งหมด** (deterministic, ไม่มีค่า API เลย -
เป็นแค่ numpy dot product ระหว่าง embedding ที่มีอยู่แล้ว) เพื่อได้ full distribution ทั้ง 10,622 ชิ้น
ต่อเทรนด์ (ไม่ใช่แค่ top-15 ที่ ⑫ เซฟไว้) - ใช้หา percentile ที่แบรนด์ที่เลือกอยู่ตรงไหนของทั้งตลาด

โมเดล/มิติต้องตรงกับที่ embed ตอน ⑫ เป๊ะ (nvidia/llama-nemotron-embed-vl-1b-v2, 2048 มิติ, asymmetric
query/passage) - ใช้ไฟล์เดียวกัน (`validate_at_scale_nvidia.py`) import ฟังก์ชันมาโดยตรง ไม่เขียนซ้ำ

🆕 (2026-09-16) ออกผล 2 ไฟล์ต่อแบรนด์ตามที่เจ้าของงานขอ: JSON เดิม + **Excel**
(`phase3_brand_coverage_<แบรนด์>.xlsx` ชีต "สรุป" + "รายเทรนด์") - ข้อมูลชุดเดียวกันเป๊ะ ไม่ได้คำนวณเพิ่ม
ดู `save_coverage_excel()`

🆕 (2026-10-05) เพิ่ม `coverage[เทรนด์]["price_tiers"]` = เทรนด์ -> หมวด L2 หลัก -> 3 ระดับราคาจากราคาสินค้าของแบรนด์เอง
(ดู price_tiers.py) สำหรับรายงาน ⑱ (build_brand_category_report.py) - ใช้ similarity ชุดเดียวกับที่คำนวณอยู่แล้ว ไม่เรียก LLM
เพิ่ม รอบเก่าที่ยังไม่มีคีย์นี้เติมย้อนหลังได้โดยไม่รัน ⑬ ใหม่ทั้งชุด (ไม่แตะเหตุผล LLM เดิม):
    python tool/phase3_supply_layer/run_brand_coverage.py --tiers-only [--brand Mizumi --brand Eucerin]
    (เลือกรอบด้วย TREND_RUN_ID; ไม่ใส่ --brand = ทุกแบรนด์ที่มีไฟล์ ⑬ ในรอบนั้น; embed เทรนด์ใหม่ ~1 เรียก/เทรนด์ ครั้งเดียวใช้ร่วมทุกแบรนด์)
🆕 (2026-10-07) เพิ่ม `coverage[เทรนด์]["category_fit"]` = เทรนด์ -> หมวด L2 ที่เทรนด์แตะ -> ช่วงราคาตลาด -> สินค้า (ดู
category_fit.py) รายงาน ⑰/⑱ ใช้ตัดเกรด - สินค้าที่ดีที่สุดของแบรนด์ในแต่ละหมวดได้เหตุผลจับคู่ (ใช้ของเดิมใน brand_top_matches
ถ้าเป็นชิ้นเดียวกัน ไม่งั้นให้ LLM เขียน) รอบเก่าเติมย้อนหลังได้:
    python tool/phase3_supply_layer/run_brand_coverage.py --category-fit-only [--brand Mizumi] [--no-llm]
🆕 (2026-10-05) Excel มีคอลัมน์ลิงก์สินค้า (JSON เก็บ product_url / market_best_url ตั้งแต่รอบนี้) - Excel ของรอบเก่าสร้างใหม่ได้ด้วย
    python tool/phase3_supply_layer/run_brand_coverage.py --excel-only [--brand Mizumi]   (ไม่คำนวณใหม่ ไม่เรียก API)
🆕 (2026-11-18) Excel แสดงทุกเทรนด์ของรอบ (เจ้าของงานขอ): เทรนด์ที่ไม่อยู่ในรายงาน (ใต้ค่ากลางตลาด / เกิน Top N / จับคู่ไม่ได้) มาจาก ⑫b
(below_line_trends.py) เก็บที่คีย์ "below_line" ของไฟล์ JSON (รายงาน ⑰ / ⑳ อ่านแค่ "coverage" จึงไม่เปลี่ยน) + คอลัมน์ "อยู่ในรายงาน" ใน Excel
รอบที่มีผล ⑬ อยู่แล้วเติมย้อนหลังได้ (รัน below_line_trends.py ก่อน):
    python tool/phase3_supply_layer/run_brand_coverage.py --below-line-only [--brand Kindness]
"""
import difflib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

for _p in Path(__file__).resolve().parents:
    if (_p / "common" / "bootstrap.py").exists():
        sys.path.insert(0, str(_p))
        break
from common.bootstrap import OUTPUTS, prompt_run_config  # noqa: E402
from common.match_quality import result_agreement  # noqa: E402

from validate_at_scale_nvidia import (  # noqa: E402
    MAIN_CATEGORY_LABELS, embed_trend_texts, generate_match_reason, get_embedding, load_checkpoint, load_real_trend_profiles,
)
# 🆕 (2026-11-18) เทรนด์ที่ไม่อยู่ในรายงาน (⑫b) - Excel แสดงทุกเทรนด์ของรอบ รายงาน PDF ใช้ชุดเดิม
from below_line_trends import (  # noqa: E402
    BELOW_LINE_FILE, BELOW_LINE_MAP_FILE, enabled as below_line_enabled, is_current as below_line_is_current, load_below_line, trend_key,
)
from product.euromonitor_mapping import BEAUTY_L1, load_catalog  # noqa: E402
from match_supply import build_trend_matchable_text, cosine_similarity  # noqa: E402
from price_tiers import N_TIERS, TOP_N, price_tier_breakdown  # noqa: E402
from category_fit import category_fit  # noqa: E402
from sales_level import market_sales  # noqa: E402
from unit_price_tiers import market_tiers  # noqa: E402
from trend_category import main_categories  # noqa: E402

TOP_MATCH_TIER = 67  # percentile >= นี้ = แบรนด์มีของเข้าเทรนด์จริง (เทียบชั้นเดียวกับ match_supply.py)
GAP_TIER = 33        # percentile <= นี้ = ยังไม่มีของเข้าเทรนด์นี้เลย (เทียบกับตลาดทั้งหมด)
# 🆕 (2026-09-16) จำนวนสินค้าของแบรนด์ที่เก็บ+ขอเหตุผลต่อเทรนด์ (เดิมเก็บแค่ชิ้นที่ดีที่สุดชิ้นเดียว) -
# ตรงกับ MATCH_REASON_TOP_K ของ ⑫ ค่าใช้จ่าย LLM = จำนวนเทรนด์ x ค่านี้ ต่อการค้น 1 แบรนด์
BRAND_TOP_K = 5


# 🆕 (2026-11-18) Excel แสดงทุกเทรนด์ของรอบ (เจ้าของงานขอ) - คอลัมน์นี้บอกว่าเทรนด์อยู่ในรายงาน PDF ไหม ถ้าไม่อยู่เพราะอะไร
IN_REPORT_COL = "อยู่ในรายงาน"
IN_REPORT_YES = "ใช่"
IN_REPORT_BELOW = "ไม่ (คาดว่าโตต่ำกว่าค่ากลางตลาด)"
IN_REPORT_OVER_N = "ไม่ (เกินจำนวนเทรนด์ของรายงาน)"
IN_REPORT_NO_MATCH = "ไม่ (จับคู่สินค้าไม่ได้)"
NO_MATCH_STATUS = "จับคู่สินค้าไม่ได้"


def below_line_label(trend, growth_line):
    """เทรนด์นอกรายงาน 1 ตัว (จาก ⑫b "trends") -> เหตุผลสั้นที่ไม่อยู่ในรายงาน"""
    if not trend.get("matchable"):
        return IN_REPORT_NO_MATCH
    g = trend.get("growth_short")
    if g is not None and growth_line is not None and g < growth_line:
        return IN_REPORT_BELOW
    return IN_REPORT_OVER_N   # ถึงเส้นแล้วแต่เกิน Top N (หรือ ⑥ รอบเก่าที่ไม่มีคะแนนการเติบโต)


def merge_below_line(brand, coverage_report, below_line, no_close=None, trend_set=None, below_no_close=None):
    """🆕 (2026-11-18) ผล ⑬ ของเทรนด์ในรายงาน + เทรนด์นอกรายงาน (คีย์ "below_line" ในไฟล์ ⑬) -> (coverage รวม, no_close รวม, trend_set รวม, แถวเทรนด์ที่จับคู่ไม่ได้)
    - เทรนด์ในรายงาน: ไม่เปลี่ยนอะไร แค่ติด IN_REPORT_COL = "ใช่"
    - เทรนด์นอกรายงาน: เกรดเทียบในหมวด L2 ด้วยแผนที่ของ ⑫b, อันดับเทรนด์ = ต่อจากเทรนด์ในรายงาน (เรียงตามอันดับรวมของ ⑥) ไม่ชนเลขในรายงาน
    - ตัวที่จับคู่ไม่ได้: [{"อันดับเทรนด์", "สาย", "เทรนด์", "เหตุผล", IN_REPORT_COL}] (แสดงเป็นแถวบอกเหตุผล)
    คีย์ที่อยู่ในรายงานแล้ว (ไฟล์เก่าก่อน ⑪ รันใหม่) ข้าม; below_no_close None = อ่านจากผล ⑫b ของรอบนี้"""
    below_cov = l2_grading(brand, below_line.get("coverage") or {}, map_name=BELOW_LINE_MAP_FILE)
    if below_no_close is None:
        below_no_close = load_no_close_of_run(OUTPUTS / BELOW_LINE_FILE)
    growth_line = below_line.get("growth_line")
    trends = below_line.get("trends") or [{"stream": v.get("stream"), "trend": v.get("trend_name"), "matchable": True,
                                           "overall_rank": v.get("trend_overall_rank")} for v in below_cov.values()]
    trends = sorted(trends, key=lambda t: (t.get("overall_rank") is None, t.get("overall_rank") or 0))
    merged = {k: {**v, IN_REPORT_COL: IN_REPORT_YES} for k, v in coverage_report.items()}
    reported = {(v.get("stream"), v.get("trend_name")) for v in coverage_report.values()}
    rank = max([display_trend_rank(v) or 0 for v in coverage_report.values()] + [0])
    unmatched, added = [], set()
    for t in trends:
        key = trend_key(t["stream"], t["trend"])
        if (t["stream"], t["trend"]) in reported or key in merged:
            continue
        if t.get("matchable") and key not in below_cov:
            continue   # จับคู่ได้แต่ไม่มีผลของแบรนด์ (ไฟล์ ⑬ เก่ากว่า ⑫b) - ไม่แสดงดีกว่าแสดงผิด
        rank += 1
        label = below_line_label(t, growth_line)
        if t.get("matchable"):
            merged[key] = {**below_cov[key], "trend_top_rank": rank, IN_REPORT_COL: label}
            added.add((t["stream"], t["trend"]))
        else:
            unmatched.append({"อันดับเทรนด์": rank, IN_REPORT_COL: label, "สาย": t["stream"], "เทรนด์": t["trend"],
                              "เหตุผล": t.get("reason") or ""})
    no_close = {**(no_close or {}), **{k: v for k, v in (below_no_close or {}).items() if k in added}}
    trend_set = (set(trend_set) | added) if trend_set is not None else None
    return merged, no_close, trend_set, unmatched


def save_coverage_excel(path, brand, n_brand_skus, n_market_skus, coverage_report, urls=None, l2=None,
                        market_tops=None, trend_set=None, no_close=None, below_line=None, below_no_close=None):
    """🆕 (2026-09-16) เซฟผล ⑬ เป็น Excel คู่กับ JSON ตามที่เจ้าของงานขอ - **ข้อมูลชุดเดียวกันเป๊ะกับ JSON**
    ไม่ได้คำนวณอะไรเพิ่มหรือตัดอะไรทิ้ง แค่จัดเป็นตารางให้เปิดอ่าน/ส่งต่อได้โดยไม่ต้องเปิด JSON

    4 ชีต: "สรุป" (แบรนด์/ขนาดตลาด/จำนวนเทรนด์แต่ละสถานะ), **"Top 5 ต่อเทรนด์"** (1 แถว = 1 สินค้า -
    สินค้าของแบรนด์ 5 อันดับแรกในแต่ละเทรนด์ พร้อมเหตุผลรายชิ้น 🆕 2026-09-16 ตามที่เจ้าของงานขอ),
    🆕 (2026-10-05) **"รายเทรนด์"** = หลายแถวต่อเทรนด์ เรียงตามอันดับเทรนด์ จัดตามกลุ่มราคาแบบรายงาน ⑱: ต่อกลุ่มราคา top 5 ของ
    หมวดหลัก (L2) ในกลุ่มนั้น + สินค้าที่ดีที่สุดของแบรนด์พร้อมอันดับในกลุ่ม (ดู trend_product_rows) และ "สรุปรายเทรนด์" (เดิมชื่อ "รายเทรนด์":
    1 แถว = 1 เทรนด์ ภาพรวมเรียงตามคะแนนมากไปน้อย เหมือนลำดับที่พิมพ์ออกหน้าจอ)
    l2 = product_l2_index(แคตตาล็อก), market_tops = {คีย์เทรนด์: top สินค้าของตลาด} สำหรับผลรอบเก่าที่ JSON ยังไม่มี
    market_top_matches (ใช้ top_matches ของ ⑫ รอบเดียวกัน), trend_set = {(สาย, เทรนด์)} ชุดเทรนด์ของรอบ (⑪) - ชีต "รายเทรนด์"
    แสดงเฉพาะเทรนด์ในชุดนี้ (ผล ⑬ เก่าอาจมีเทรนด์จาก ⑪ ชุดก่อนที่รายงานไม่ได้ใช้แล้ว) ไม่ส่ง = ทุกเทรนด์

    รับผลรอบเก่าที่ยังไม่มี `brand_top_matches` ได้ (ตกลงมาใช้ชิ้นที่ดีที่สุดชิ้นเดียวแทน ไม่ error)

    🆕 (2026-10-05) คอลัมน์ "ลิงก์สินค้า" (กดเปิดหน้าสินค้าบน Konvy ได้) ข้างชื่อสินค้าทุกช่อง - ใช้ product_url ที่เก็บใน JSON
    ถ้ามี ไม่มี (ผลรอบเก่า) ค้นจาก urls = product_url_index(แคตตาล็อก)

    🆕 (2026-11-18) below_line = คีย์ "below_line" ของไฟล์ ⑬ (เทรนด์ที่ไม่อยู่ในรายงาน จาก ⑫b) -> ทุกชีตแสดงทุกเทรนด์ของรอบ พร้อมคอลัมน์
    "อยู่ในรายงาน" (ดู merge_below_line) เทรนด์ในรายงานเรียงก่อนเสมอ ค่าของเทรนด์ในรายงานไม่เปลี่ยน; ไม่ส่ง = แบบเดิม (ไม่มีคอลัมน์นี้)"""
    from openpyxl.styles import Alignment
    from openpyxl.utils import get_column_letter

    grading = fit_grading()   # (เติม sys.path ของ phase6_pdf_report ให้ด้วย - l2_map อยู่ที่นั่น)
    coverage_report = l2_grading(brand, coverage_report)   # 🆕 (2026-10-21) เกรดใน Excel เทียบในหมวด L2 อย่างเดียว (เหมือนรายงาน ⑰) เมื่อรอบนี้มีแผนที่ L2 ของ ⑫
    unmatched = []
    if below_line and (below_line.get("coverage") or below_line.get("trends")):
        coverage_report, no_close, trend_set, unmatched = merge_below_line(brand, coverage_report, below_line, no_close, trend_set,
                                                                           below_no_close)
    all_trends = any(IN_REPORT_COL in v for v in coverage_report.values()) or bool(unmatched)
    # เทรนด์ในรายงานก่อน (ลำดับเดิม: คะแนนมากไปน้อย) แล้วจึงเทรนด์นอกรายงาน
    by_score = sorted(coverage_report.values(),
                      key=lambda v: (v.get(IN_REPORT_COL, IN_REPORT_YES) != IN_REPORT_YES, -(v["brand_best_score"] or -1)))
    urls = urls or {}

    def in_report(r):
        return {IN_REPORT_COL: r.get(IN_REPORT_COL)} if all_trends else {}

    def brand_url(m):
        return m.get("product_url") or urls.get((brand, m.get("product_name")))

    top_rows = []
    for r in by_score:
        if (no_close or {}).get((r.get("stream"), r.get("trend_name"))):   # ไม่ให้เกรด - ไม่แสดงสินค้าของแบรนด์ที่ "ใกล้เทรนด์" ในเทรนด์นี้
            continue
        matches = r.get("brand_top_matches")
        if matches is None:  # ผลรอบเก่า (ก่อน 2026-09-16) - มีแค่ชิ้นที่ดีที่สุดชิ้นเดียว
            matches = [{"rank_in_brand": 1, "product_name": r["brand_best_product"],
                        "category": "", "similarity": r["brand_best_score"],
                        "rank_vs_market": r.get("brand_best_rank_vs_market"),
                        "percentile_vs_market": r.get("brand_best_percentile_vs_market"),
                        "sale_price_thb": None, "sold_count": None,
                        "match_reason": r.get("match_reason", "")}] if r["brand_best_product"] else []
        for m in matches:
            top_rows.append({
                "อันดับเทรนด์": display_trend_rank(r),
                **in_report(r),
                "สาย": r["stream"],
                "เทรนด์": r["trend_name"],
                "อันดับสินค้าในแบรนด์": m["rank_in_brand"],
                "สินค้า": m["product_name"],
                "ลิงก์สินค้า": brand_url(m),
                "หมวด": m.get("category") or "",
                "คะแนนความใกล้เคียง": m["similarity"],
                "อันดับในตลาด": f"{m['rank_vs_market']}/{n_market_skus}" if m.get("rank_vs_market") else None,
                "เปอร์เซ็นไทล์": m.get("percentile_vs_market"),
                "ร้าน": m.get("retailer"),
                "ราคา (฿)": m.get("sale_price_thb"),
                "ขายไปแล้ว": m.get("sold_count"),
                "เหตุผล": m.get("match_reason") or "",
            })
    df_top = pd.DataFrame(top_rows)

    rows = []
    for r in by_score:
        rank_vs_market = r.get("brand_best_rank_vs_market")
        info = trend_grade_info(r.get("category_fit"), grading)
        level, grade_cat, grade_tier = (None, None, None) if info is None else (info["level"], info["category"], info["tier"])
        ag = (no_close or {}).get((r.get("stream"), r.get("trend_name")))
        best = (r.get("brand_top_matches") or [{"product_name": r["brand_best_product"]}])[0]  # ชิ้นอันดับ 1 = brand_best
        rows.append({
            "อันดับเทรนด์": display_trend_rank(r),
            **in_report(r),
            "สาย": r["stream"],
            "เทรนด์": r["trend_name"],
            "สถานะ": r["tier"],
            # 🆕 (2026-10-07) ระดับแบบรายงาน ⑰ (เทรนด์ -> หมวดหลัก -> ช่วงราคาตลาด -> สินค้า)
            "ระดับ (รายงาน)": NO_CLOSE_LEVEL if ag else (NO_SALES_LEVEL if (info or {}).get("no_sales") else (LEVEL_NAMES.get(level) if level else None)),
            "ระดับมาจาก": no_close_reason(ag) if ag else ("— สินค้าของแบรนด์ในหมวดของเทรนด์ไม่มีข้อมูลยอดขาย" if (info or {}).get("no_sales") else
                           ((grade_cat if grade_tier == "all" else f"{grade_cat} · {group_names(r.get('category_fit')).get(grade_tier, grade_tier)}")
                            if grade_cat else ("— ไม่มีสินค้าในหมวดของเทรนด์" if level else None))),
            f"สินค้า {brand} ที่ใกล้เทรนด์สุด": r["brand_best_product"] or "— ไม่มี SKU ไหนใกล้เคียงเลย",
            f"ลิงก์สินค้า {brand}": brand_url(best) if r["brand_best_product"] else None,
            # 🆕 (2026-11-24, เจ้าของงานสั่ง) ยอดของชิ้นที่ใกล้เทรนด์สุด + ร้าน (ยอดเทียบข้ามร้านไม่ได้: Konvy สูงกว่า Boots ราว 10 เท่า)
            "ร้าน": best.get("retailer") if r["brand_best_product"] else None,
            K_SOLD: sold_cell(best) if r["brand_best_product"] else None,
            "คะแนนความใกล้เคียง": r["brand_best_score"],
            "อันดับในตลาด": f"{rank_vs_market}/{n_market_skus}" if rank_vs_market else None,
            "เปอร์เซ็นไทล์": r["brand_best_percentile_vs_market"],
            "SKU ที่เทียบ": r["brand_n_skus_considered"],
            "เหตุผล": r.get("match_reason") or "",
            "สินค้าที่ดีที่สุดในตลาด (ทุกแบรนด์)": r["market_best_product"],
            "ลิงก์สินค้าในตลาด": r.get("market_best_url") or urls.get(r["market_best_product"]),
            "คะแนนของตลาด": r["market_best_score"],
        })
    n_compared = len(rows)
    tier_counts = pd.Series([r["สถานะ"] for r in rows]).value_counts() if rows else None
    for u in unmatched:   # 🆕 (2026-11-18) เทรนด์นอกรายงานที่จับคู่สินค้าไม่ได้ - แถวบอกเหตุผล (ไม่มีสินค้า/เกรด)
        rows.append({"อันดับเทรนด์": u["อันดับเทรนด์"], IN_REPORT_COL: u[IN_REPORT_COL], "สาย": u["สาย"], "เทรนด์": u["เทรนด์"],
                     "สถานะ": NO_MATCH_STATUS, "ระดับมาจาก": f"— {u['เหตุผล']}" if u["เหตุผล"] else None})
    df_trends = pd.DataFrame(rows)
    df_products = pd.DataFrame(trend_product_rows(brand, coverage_report, n_market_skus, urls, l2, market_tops,
                                                  trend_set=trend_set, grading=grading, no_close=no_close, unmatched=unmatched))

    summary = [("แบรนด์", brand),
               ("จำนวน SKU ของแบรนด์นี้", n_brand_skus),
               ("ขนาดตลาดที่เทียบ (SKU)", n_market_skus)]
    if all_trends:   # 🆕 (2026-11-18) ทุกเทรนด์ของรอบ: แยกจำนวนตามว่าอยู่ในรายงานไหม
        labels = [v.get(IN_REPORT_COL) for v in coverage_report.values()] + [u[IN_REPORT_COL] for u in unmatched]
        summary.append(("จำนวนเทรนด์ทั้งหมดของรอบ", len(labels)))
        summary += [(f"เทรนด์ที่{IN_REPORT_COL}: {label}", labels.count(label))
                    for label in (IN_REPORT_YES, IN_REPORT_BELOW, IN_REPORT_OVER_N, IN_REPORT_NO_MATCH) if label in labels]
    summary += [("จำนวนเทรนด์ที่เทียบ", n_compared),
                (f"สินค้าที่แสดงต่อเทรนด์ (สูงสุด {BRAND_TOP_K} อันดับ)", len(df_top))]
    if tier_counts is not None:
        summary += [(f"เทรนด์ที่ '{tier}'", int(n)) for tier, n in tier_counts.items()]
    n_nc = sum(1 for r in by_score if (r.get("stream"), r.get("trend_name")) in (no_close or {}))
    if n_nc:
        summary.append(("เทรนด์ที่ไม่ให้เกรด (ไม่มีสินค้าที่ใกล้พอ)", n_nc))
    df_summary = pd.DataFrame(summary, columns=["หัวข้อ", "ค่า"])

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet, frame in (("สรุป", df_summary), ("Top 5 ต่อเทรนด์", df_top), ("รายเทรนด์", df_products),
                             ("สรุปรายเทรนด์", df_trends)):
            frame.to_excel(writer, sheet_name=sheet, index=False)
            ws = writer.sheets[sheet]
            ws.freeze_panes = "A2"
            for i, col in enumerate(frame.columns, start=1):
                longest = max([len(str(col))] + [len(str(v)) for v in frame[col].tolist()] or [0])
                ws.column_dimensions[get_column_letter(i)].width = min(max(12, longest + 2), 55)
                if col == "เหตุผล":  # ข้อความยาว - ตัดบรรทัดในช่องแทนการลากยาวออกนอกจอ
                    for cell in ws[get_column_letter(i)][1:]:
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
                if col == K_SOLD:   # 🆕 (2026-11-24) คั่นหลักพัน (162280 -> 162,280)
                    for cell in ws[get_column_letter(i)][1:]:
                        if isinstance(cell.value, (int, float)):
                            cell.number_format = "#,##0"
            _link_cells(ws, frame)
            if sheet == "รายเทรนด์":
                _shade_brand_rows(ws, frame, brand)


def fit_grading():
    """🆕 (2026-10-07) เกณฑ์เกรดชุดเดียวกับรายงาน ⑰/⑱ (config/brand_report.json ผ่าน brand_data - ไม่เขียนกติกาซ้ำ)
    -> dict: top_pct, level(rank, n) -> "excellent"/.../"below_average", best_in_category(category), best_in_tier(tier)
    🆕 (2026-10-27) เกรดตามความใกล้เทรนด์ล้วน (ตัดยอดขาย Konvy ออก) ใช้ฟังก์ชันของ brand_data ตัวเดียวกับรายงาน ⑰"""
    report_dir = Path(__file__).resolve().parents[1] / "phase6_pdf_report"
    if str(report_dir) not in sys.path:
        sys.path.insert(0, str(report_dir))
    from brand_data import best_in_category, best_in_tier, fit_level, grade_product, load_config, rank_cuts, sales_view

    cfg = load_config(Path(__file__).resolve().parents[2] / "config" / "brand_report.json")
    top_pct, rule = cfg["fit_top_pct"], cfg.get("fit_sales")   # 🆕 (2026-10-29) เกรด = ช่อง 2x2 ความคล้าย x ยอดขาย (rule = config fit_sales)
    return {"top_pct": top_pct, "rule": rule,
            "level": lambda rank, n: fit_level(rank, rank_cuts(n, top_pct)),
            "grade_product": lambda p, n_tier: grade_product(p, n_tier, top_pct, rule),
            "best_in_category": lambda category: best_in_category(category, top_pct, rule),
            "best_in_tier": lambda tier: best_in_tier(tier, top_pct, rule),
            "sales_view": (lambda p: sales_view(p, rule)) if rule else None}


def l2_grading(brand, coverage_report, map_name=None):
    """🆕 (2026-10-21) ผล ⑬ ของแบรนด์ (dict เทรนด์ -> ผล) -> สำเนาที่ category_fit เป็นแบบหมวด L2 อย่างเดียว (เกรดเทียบในหมวดไม่แยกช่วงราคา - เจ้าของงานสั่งให้ตรงกับรายงาน ⑰)
    ใช้แผนที่ตลาดระดับหมวด L2 ที่ ⑫ เขียนไว้ในโฟลเดอร์รอบ (phase3_l2_market_map.json.gz); ไม่มีไฟล์ = คืนของเดิม (เกรดแบบหมวด x ช่วงราคา) ไม่แตะ JSON
    🆕 (2026-11-18) map_name = ไฟล์แผนที่อื่น (เทรนด์นอกรายงานใช้แผนที่ของ ⑫b)"""
    from l2_map import MAP_FILE, l2_coverage, load_map   # fit_grading เติม sys.path ของ phase6_pdf_report ให้แล้ว

    l2_data = load_map(OUTPUTS, map_name or MAP_FILE)
    if not l2_data:
        return coverage_report
    out = l2_coverage({"brand": brand, "coverage": coverage_report}, l2_data)
    if out.get("_l2_skipped"):
        print(f"  ⚠️ {brand}: เทรนด์ที่ไม่มีในแผนที่ L2 (Excel ใช้เกรดแบบเดิม): {', '.join(out['_l2_skipped'])}")
    return out["coverage"]


def _grading_fns(grading):
    """grading ที่มีแค่ top_pct + level (เช่นในเทสต์) -> เติมฟังก์ชันเกรดจาก brand_data ด้วยเส้นตัดเดียวกัน"""
    if all(k in grading for k in ("best_in_tier", "best_in_category")):
        return grading
    report_dir = Path(__file__).resolve().parents[1] / "phase6_pdf_report"
    if str(report_dir) not in sys.path:
        sys.path.insert(0, str(report_dir))
    from brand_data import best_in_category, best_in_tier

    top_pct, rule = grading["top_pct"], grading.get("rule")
    return {**grading, "best_in_tier": lambda t: best_in_tier(t, top_pct, rule),
            "best_in_category": lambda c: best_in_category(c, top_pct, rule)}


LEVEL_NAMES = {"excellent": "Excellent", "good": "Good", "average": "Average", "below_average": "Below average"}
LEVEL_ORDER = list(LEVEL_NAMES)
# 🆕 (2026-10-29) ช่องในกราฟ 2x2 ความคล้ายเทรนด์ x ยอดขาย (ทั้งคู่เทียบในหมวด L2 ของเทรนด์) = ที่มาของเกรด
LEVEL_CELLS = {"excellent": "คล้ายเทรนด์ + ขายดี", "good": "ขายดี แต่ไม่คล้ายเทรนด์",
               "average": "คล้ายเทรนด์ แต่ยังขายไม่ดี", "below_average": "ไม่คล้ายเทรนด์ และขายไม่ดี"}
NO_SALES_LEVEL = "ไม่ให้เกรด (ไม่มีข้อมูลยอดขาย)"
K_SALES, K_CELL = "ยอดขายในหมวด (top %)", "ช่อง (ความคล้าย x ยอดขาย)"
# 🆕 (2026-11-24, เจ้าของงานสั่ง) จำนวนที่ขายแล้วสะสมตั้งแต่วางขาย ตามที่หน้าร้านแสดง (ร้านเดียวของสินค้านั้น ไม่ใช่ยอดขายของบริษัท) - ชื่อเดียวกับชีต "Top 5 ต่อเทรนด์"
K_SOLD = "ขายไปแล้ว"
SOLD_OUT_TEXT = "ของหมด (ร้านไม่แสดงยอด)"


def sold_cell(m):
    """สินค้า 1 ชิ้น -> ค่าในคอลัมน์ "ขายไปแล้ว": จำนวนชิ้นสะสม (ช่อง "sold" จากแผนที่ L2 ของ ⑫ หรือ "sold_count" ของผล ⑬) /
    ของหมด -> ข้อความ (Konvy ซ่อนตัวนับตอนของหมดจึงเป็น 0 ซึ่งไม่ได้แปลว่าขายไม่ได้ ดู sales_level.py) / ไม่มีข้อมูล -> None"""
    if m.get("soldout"):
        return SOLD_OUT_TEXT
    sold = m.get("sold") if m.get("sold") is not None else m.get("sold_count")
    return None if sold is None or sold != sold else int(sold)
# 🆕 (2026-10-28) เทรนด์ที่ "ไม่มีสินค้าที่ใกล้พอ" (common/match_quality.py: สินค้า 5 ชิ้นที่ใกล้เทรนด์ที่สุดของทั้งร้านอยู่ในหมวดหลักน้อยกว่า 2 ชิ้น) ไม่ให้เกรด -
# เกรดในหมวดหลักของเทรนด์ที่สินค้าใกล้สุดไม่ได้อยู่ในหมวดนั้นไม่สะท้อนเทรนด์ (เหมือนรายงาน ⑯/⑰) - ข้อมูลดิบใน JSON ไม่ถูกแตะ ธงมาจากผล ⑫ ของรอบเดียวกัน
NO_CLOSE_LEVEL = "ไม่ให้เกรด (ไม่มีสินค้าที่ใกล้พอ)"


def no_close_reason(ag):
    return f"— สินค้าที่ใกล้เทรนด์ที่สุดอยู่ในหมวด {ag['category']} แค่ {ag['in_main']} จาก {ag['top_n']} ชิ้น จึงไม่ให้เกรด"


def load_no_close_of_run(path=None):
    """{(สาย, เทรนด์): category_agreement} เฉพาะเทรนด์ที่ไม่มีสินค้าที่ใกล้พอ จาก ⑫ ของรอบนี้ (top_matches + main_category) - ไม่มีไฟล์ = {}
    🆕 (2026-11-18) path = ไฟล์ผลแบบ ⑫ อื่น (ผลของเทรนด์นอกรายงานใน phase3_below_line_trends.json มี "results" แบบเดียวกัน)"""
    path = Path(path) if path else OUTPUTS / "phase3_scale_validation_nvidia_result.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        results = json.load(f).get("results") or {}
    out = {}
    for key, v in results.items():
        ag = result_agreement(v)
        if ag and not ag["ok"]:
            out[(v.get("stream"), v.get("trend_name") or key.split("::")[-1])] = ag
    return out


def trend_grade_info(fit, grading):
    """category_fit ของ 1 เทรนด์ -> สินค้าของแบรนด์ที่เกรดดีที่สุดในหมวดหลักของเทรนด์ (กติกา ⑰ - ตามความใกล้เทรนด์ล้วน):
    {"level", "category", "tier" (label), "product" (ดิบจาก category_fit)}
    ไม่มีสินค้าในหมวดหลัก -> level "below_average" ที่เหลือเป็น None / ไม่มี category_fit -> None
    🆕 (2026-10-29) เกรดตามช่อง 2x2 ความคล้าย x ยอดขาย (grading["rule"]); มีสินค้าในหมวดแต่ไม่มีข้อมูลยอดขาย -> level None + "no_sales" True"""
    if not fit:
        return None
    bic = _grading_fns(grading)["best_in_category"]
    best, brand_has = None, False
    for c in fit.get("categories") or []:
        brand_has = brand_has or bool(c.get("n_brand"))
        tier, tb = bic(c)
        if tb:
            raw = tb["raw"]
            cand = (LEVEL_ORDER.index(tb["level"]), raw["rank_in_tier"] / tier["n_total"], {
                "level": tb["level"], "category": c["category"], "tier": tier["label"], "product": raw})
            best = min(best, cand, key=lambda x: x[:2]) if best else cand
    if best:
        return best[2]
    if brand_has and grading.get("rule"):   # 🆕 (2026-10-29) มีสินค้าในหมวดแต่ไม่มีข้อมูลยอดขายสักชิ้น = ไม่ให้เกรด (ไม่ใช่ Below average)
        return {"level": None, "no_sales": True, "category": None, "tier": None, "product": None}
    return {"level": "below_average", "category": None, "tier": None, "product": None}


def trend_grade(fit, grading):
    """category_fit ของ 1 เทรนด์ -> (ระดับ, หมวด, ช่วงราคา label) ของสินค้าที่ดีที่สุดของแบรนด์ในหมวดหลักของเทรนด์ ตามกติกา ⑰
    (ดู trend_grade_info) ไม่มีสินค้าในหมวดหลัก -> ("below_average", None, None) /
    ไม่มี category_fit -> (None, None, None)"""
    info = trend_grade_info(fit, grading)
    return (None, None, None) if info is None else (info["level"], info["category"], info["tier"])


PRODUCT_ROW_TYPE_MARKET = "Top 5 ตลาด"
PRODUCT_ROW_TYPE_TIER = "Top 5 กลุ่มราคา"
PRODUCT_ROW_TYPE_CATEGORY = "Top 5 ในหมวด"   # 🆕 (2026-10-21) เกรดเทียบในหมวด L2 อย่างเดียว
# ชื่อกลุ่มราคาแบบเดียวกับรายงาน ⑱ ฉบับไทย (brand_category_i18n: tier_low/mid/high/all)
PRICE_GROUP_NAMES = {"low": "ราคาต่ำ", "mid": "ราคากลาง", "high": "ราคาสูง", "all": "ทุกช่วงราคา"}
# 🆕 (2026-10-12) ช่วงจากราคาต่อปริมาณ (฿ ต่อ ml/g/ชิ้น เทียบภายในชนิดสินค้า) - ไม่มีช่วงบาทเดียว จึงไม่ใส่ตัวเลขช่วงในป้าย
PRICE_GROUP_NAMES_UNIT = {"low": "ราคาต่อปริมาณต่ำ", "mid": "ราคาต่อปริมาณกลาง", "high": "ราคาต่อปริมาณสูง", "all": "ทุกช่วง"}


def group_names(fit):
    """category_fit ของเทรนด์ -> ชื่อกลุ่มราคาที่ใช้ (ช่วงราคาต่อปริมาณหรือราคาขาย) - ผลรุ่นก่อนไม่มี tier_basis = ราคาขาย"""
    return PRICE_GROUP_NAMES_UNIT if (fit or {}).get("tier_basis") == "unit_price" else PRICE_GROUP_NAMES


def price_group_label(tier, unit=False):
    """ระดับราคา 1 ระดับของ price_tiers -> ป้ายแบบในรายงาน ⑱ เช่น "ราคาต่ำ 39-198 บาท" / "ทุกช่วงราคา 199 บาท" / "ทุกช่วงราคา"
    unit=True (ช่วงจากราคาต่อปริมาณ) -> ชื่อกลุ่มล้วน ไม่มีช่วงบาท"""
    names = PRICE_GROUP_NAMES_UNIT if unit else PRICE_GROUP_NAMES
    name = names.get(tier.get("label"), tier.get("label") or "")
    lo, hi = tier.get("price_from"), tier.get("price_to")
    if unit or lo is None:
        return name
    return f"{name} {lo:,} บาท" if lo == hi else f"{name} {lo:,}-{hi:,} บาท"


def fit_product_rows(brand, r, trend, grading, market_col, product):
    """🆕 (2026-10-07) แถวของ 1 เทรนด์จาก category_fit (ข้อมูลชุดเดียวกับ ⑰/⑱): หมวดหลักของเทรนด์ (🆕 2026-10-08 LLM เลือกหมวดเดียว) ->
    ต่อช่วงราคาตลาด -> top 5 ของกลุ่ม + สินค้าที่ดีที่สุดของแบรนด์ในกลุ่มพร้อมอันดับ / % แรก / ระดับ"""
    fit = r["category_fit"]
    unit = fit.get("tier_basis") == "unit_price"
    l2 = fit.get("group_basis") == "l2"   # 🆕 (2026-10-21) กลุ่มเทียบ = ทั้งหมวด L2 (l2_map.l2_category_fit) - ป้ายแทนคำว่ากลุ่ม/กลุ่มราคา
    brand_type, best_type = f"สินค้า {brand}", f"ดีที่สุดของ {brand} ในหมวดนี้" if l2 else f"ดีที่สุดของ {brand} ในกลุ่มนี้"
    top_type = PRODUCT_ROW_TYPE_CATEGORY if l2 else PRODUCT_ROW_TYPE_TIER
    k_group, k_n, k_brand, k_rank, k_pct = (("กลุ่มเทียบ", "สินค้าในหมวด", f"สินค้า {brand} ในหมวด", "อันดับในหมวด", "% แรกในหมวด") if l2
                                            else ("กลุ่มราคา", "สินค้าในกลุ่ม", f"สินค้า {brand} ในกลุ่ม", "อันดับในกลุ่ม", "% แรกในกลุ่ม"))
    rows = []
    for c in fit.get("categories") or []:
        cat = {**trend, "หมวด (L2)": c["category"]}
        for tier in c.get("tiers") or []:
            base = {**cat, k_group: "ทั้งหมวด" if l2 else price_group_label(tier, unit), k_n: tier.get("n_total"),
                    k_brand: tier.get("n_brand")}
            for m in tier.get("top") or []:
                mine = m.get("brand") == brand
                rows.append({**base, "ประเภท": f"{top_type} · {brand_type}" if mine else top_type,
                             k_rank: m.get("rank_in_tier"), market_col: m.get("rank_in_market"), **product(m)})
            fns = _grading_fns(grading)
            tb = fns["best_in_tier"](tier)
            if tb:
                bb, n = tb["raw"], tier.get("n_total") or 1
                rows.append({**base, "ประเภท": best_type, k_rank: bb["rank_in_tier"],
                             k_pct: round(bb["rank_in_tier"] / n * 100, 1),
                             "ระดับ": LEVEL_NAMES[tb["level"]], **({K_CELL: LEVEL_CELLS[tb["level"]]} if fns.get("rule") else {}),
                             market_col: bb.get("rank_in_market"), **product(bb, brand)})
            elif tier.get("n_brand") and fns.get("rule"):   # 🆕 (2026-10-29) มีสินค้าแต่ไม่มีข้อมูลยอดขาย - ไม่ให้เกรด
                rows.append({**base, "ประเภท": best_type, "สินค้า": f"— สินค้า {brand} ในหมวดนี้ไม่มีข้อมูลยอดขาย จึงไม่ให้เกรด"})
            else:
                rows.append({**base, "ประเภท": best_type, "สินค้า": f"— ไม่มีสินค้า {brand} ในหมวดนี้" if l2 else f"— ไม่มีสินค้า {brand} ในกลุ่มนี้"})
    return rows


def trend_product_rows(brand, coverage_report, n_market_skus=None, urls=None, l2=None, market_tops=None, top_n=5,
                       trend_set=None, grading=None, no_close=None, unmatched=None):
    """🆕 (2026-10-05) แถวของชีต "รายเทรนด์" เรียงตามอันดับเทรนด์ - จัดตามกลุ่มราคาแบบเดียวกับรายงาน ⑱ (ข้อมูล price_tiers ชุดเดียวกัน):
    ต่อเทรนด์ -> ต่อกลุ่มราคา (ระดับราคาของแบรนด์ในหมวดหลัก L2 ของเทรนด์) -> top 5 ของ "หมวด ∩ กลุ่มราคา" + สินค้าที่ดีที่สุดของแบรนด์
    ในกลุ่มนั้น พร้อมอันดับในกลุ่ม / ในหมวด / ทั้งตลาด, ราคา, ความคล้าย และลิงก์
    ผล ⑬ รอบเก่าที่ยังไม่มี price_tiers: top 5 ของตลาดทั้งหมด (market_top_matches ใน JSON หรือ market_tops = top_matches ของ ⑫)
    + สินค้าของแบรนด์ 5 อันดับแรก (กลุ่มราคาว่าง) - เติม price_tiers ด้วย --tiers-only แล้วสร้าง Excel ใหม่ได้
    trend_set = {(สาย, เทรนด์)} -> เอาเฉพาะเทรนด์ในชุดนี้ (ชุดเทรนด์ปัจจุบันของรอบ) ไม่ส่ง = ทุกเทรนด์ในผล ⑬
    🆕 (2026-11-18) unmatched = เทรนด์นอกรายงานที่จับคู่สินค้าไม่ได้ (merge_below_line) -> แถวเดียวบอกเหตุผล แทรกตามอันดับเทรนด์;
    entry ที่มี IN_REPORT_COL (เมื่อ Excel แสดงทุกเทรนด์) ได้คอลัมน์ "อยู่ในรายงาน" ด้วย"""
    urls, l2, market_tops = urls or {}, l2 or {}, market_tops or {}
    tier_market = next((v["category_fit"].get("n_market") for v in coverage_report.values() if v.get("category_fit")),
                       next((v["price_tiers"].get("n_market") for v in coverage_report.values() if v.get("price_tiers")), None))
    n_all = tier_market or n_market_skus
    market_col = f"อันดับทั้งตลาด (จาก {n_all:,} SKU)" if n_all else "อันดับทั้งตลาด"
    brand_type, best_type = f"สินค้า {brand}", f"ดีที่สุดของ {brand} ในกลุ่มนี้"
    grading = _grading_fns(grading or fit_grading())

    def product(m, b=None):
        b = b or m.get("brand")
        name = m.get("product_name")
        out = {"แบรนด์": b, "สินค้า": name, "ร้าน": m.get("retailer"), "ราคา (฿)": m.get("sale_price_thb"),
               "คะแนนความใกล้เคียง": m.get("similarity"), "ลิงก์สินค้า": m.get("product_url") or urls.get((b, name))}
        sv = grading.get("sales_view")   # 🆕 (2026-10-29) ยอดขายในหมวด = อยู่ใน top x% ของหมวด (ว่าง = ไม่มีข้อมูลยอดขาย)
        if sv and "sales_pct" in m:
            out[K_SALES] = sv(m)["top_pct"]
        out[K_SOLD] = sold_cell(m)   # 🆕 (2026-11-24, เจ้าของงานสั่ง) จำนวนที่ขายแล้วสะสมในร้าน (ตัวเลขเดียวกับชีต "Top 5 ต่อเทรนด์")
        if m.get("unit_tier") is not None or m.get("unit_price") is not None or m.get("size") is not None:
            # 🆕 (2026-10-12) ช่วงราคาต่อปริมาณ: ขนาดรวม (คูณแพ็กแล้ว) + ฿ ต่อหน่วย + ธงขนาดทดลอง/ซอง
            unit_name = {"ml": "ml", "g": "g", "pcs": "ชิ้น"}.get(m.get("unit_label"), m.get("unit_label") or "")
            size = m.get("size")
            out["ขนาด"] = f"{size:g} {unit_name}".strip() if size else None
            out["฿ ต่อหน่วย"] = None if m.get("unit_price") is None else round(m["unit_price"], 2)
            out["ขนาดทดลอง/ซอง"] = "ใช่" if m.get("is_mini") else None
        return out

    def order(kv):
        rank = display_trend_rank(kv[1])
        return (rank is None, rank or 0, kv[1].get("trend_name") or "")

    rows = []
    pending_unmatched = sorted(unmatched or [], key=lambda u: u["อันดับเทรนด์"])

    def flush_unmatched(before_rank):
        while pending_unmatched and (before_rank is None or pending_unmatched[0]["อันดับเทรนด์"] < before_rank):
            u = pending_unmatched.pop(0)
            rows.append({"อันดับเทรนด์": u["อันดับเทรนด์"], IN_REPORT_COL: u[IN_REPORT_COL], "เทรนด์": u["เทรนด์"],
                         "ประเภท": NO_MATCH_STATUS, "สินค้า": f"— {u['เหตุผล']}" if u["เหตุผล"] else "—"})

    for key, r in sorted(coverage_report.items(), key=order):
        if trend_set is not None and (r.get("stream"), r.get("trend_name")) not in trend_set:
            continue
        flush_unmatched(display_trend_rank(r))
        pt = r.get("price_tiers")
        trend = {"อันดับเทรนด์": display_trend_rank(r), IN_REPORT_COL: r.get(IN_REPORT_COL), "เทรนด์": r["trend_name"],
                 "หมวด (L2)": (pt or {}).get("category") or ""}
        ag = (no_close or {}).get((r.get("stream"), r.get("trend_name")))
        if ag:   # 🆕 (2026-10-28) ไม่มีสินค้าที่ใกล้พอ - แถวเดียวบอกเหตุผล ไม่แสดงสินค้า/เกรด
            rows.append({**trend, "ประเภท": "ไม่ให้เกรด", "สินค้า": no_close_reason(ag)})
            continue
        if r.get("category_fit"):   # 🆕 (2026-10-07) เทรนด์ -> หมวด -> ช่วงราคาตลาด -> สินค้า (แบบ ⑰/⑱)
            rows += fit_product_rows(brand, r, trend, grading or fit_grading(), market_col, product)
            continue
        if pt:
            for tier in pt.get("tiers") or []:
                base = {**trend, "กลุ่มราคา": price_group_label(tier), "สินค้าในกลุ่ม": tier.get("n_market"),
                        "แบรนด์ในกลุ่ม": tier.get("n_brands")}
                for m in tier.get("top") or []:
                    kind = f"{PRODUCT_ROW_TYPE_TIER} · {brand_type}" if m.get("is_you") else PRODUCT_ROW_TYPE_TIER
                    rows.append({**base, "ประเภท": kind, "อันดับในกลุ่ม": m.get("rank_in_tier"), "% แรกในกลุ่ม": None,
                                 "อันดับในหมวด": m.get("rank_in_category"), market_col: m.get("rank_in_market"), **product(m)})
                bb = tier.get("brand_best")
                if bb:
                    rows.append({**base, "ประเภท": best_type, "อันดับในกลุ่ม": bb.get("rank_in_tier"),
                                 "% แรกในกลุ่ม": bb.get("top_pct_in_tier"), "อันดับในหมวด": bb.get("rank_in_category"),
                                 market_col: bb.get("rank_in_market"), **product(bb, brand)})
                else:
                    none = (f"— {brand} ไม่มีสินค้าในหมวดนี้" if tier.get("price_from") is None
                            else f"— ไม่มีสินค้า {brand} ในกลุ่มราคานี้")
                    rows.append({**base, "ประเภท": best_type, "สินค้า": none})
            continue
        # ผลรอบเก่า (ไม่มี price_tiers): top 5 ตลาดทั้งหมด + สินค้าของแบรนด์ - กลุ่มราคาว่าง
        for i, m in enumerate((r.get("market_top_matches") or market_tops.get(key) or [])[:top_n], 1):
            b = m.get("brand")
            kind = f"{PRODUCT_ROW_TYPE_MARKET} · {brand_type}" if b == brand else PRODUCT_ROW_TYPE_MARKET
            rows.append({**trend, "หมวด (L2)": l2.get((b, m.get("product_name"))) or m.get("category") or "",
                         "ประเภท": kind, market_col: m.get("rank_in_market") or i, **product(m)})
        matches = r.get("brand_top_matches") or (
            [{"product_name": r["brand_best_product"], "similarity": r.get("brand_best_score"),
              "rank_vs_market": r.get("brand_best_rank_vs_market")}] if r.get("brand_best_product") else [])
        for m in matches:
            rows.append({**trend, "หมวด (L2)": l2.get((brand, m.get("product_name"))) or m.get("category") or "",
                         "ประเภท": brand_type, market_col: m.get("rank_vs_market"), **product(m, brand)})
        if not matches:
            rows.append({**trend, "ประเภท": brand_type, "สินค้า": "— ไม่มี SKU ไหนใกล้เคียงเลย"})
    flush_unmatched(None)
    columns = ["อันดับเทรนด์", IN_REPORT_COL, "เทรนด์", "หมวด (L2)", "กลุ่มราคา", "สินค้าในกลุ่ม",
               f"สินค้า {brand} ในกลุ่ม", "แบรนด์ในกลุ่ม", "กลุ่มเทียบ", "สินค้าในหมวด", f"สินค้า {brand} ในหมวด",
               "ประเภท", "อันดับในกลุ่ม", "% แรกในกลุ่ม", "% แรกในหมวด", "ระดับ", K_CELL, K_SALES,
               "อันดับในหมวด", market_col, "แบรนด์", "สินค้า", "ร้าน", "ราคา (฿)", K_SOLD, "ขนาด", "฿ ต่อหน่วย", "ขนาดทดลอง/ซอง",
               "คะแนนความใกล้เคียง", "ลิงก์สินค้า"]
    used = [c for c in columns if any(row.get(c) not in (None, "") for row in rows)] or columns
    return [{c: row.get(c) for c in used} for row in rows]


def _shade_brand_rows(ws, frame, brand):
    """แถวสินค้าของแบรนด์ในชีต "รายเทรนด์" ใส่สีพื้นอ่อน ให้แยกจาก top 5 ได้ด้วยตา"""
    from openpyxl.styles import PatternFill

    if "ประเภท" not in frame.columns:
        return
    fill = PatternFill("solid", start_color="FDEBD9", end_color="FDEBD9")
    for r, kind in enumerate(frame["ประเภท"].tolist(), start=2):
        if kind in (f"สินค้า {brand}", f"ดีที่สุดของ {brand} ในกลุ่มนี้"):
            for cell in ws[r]:
                cell.fill = fill


def product_l2_index(df):
    """🆕 (2026-10-05) แคตตาล็อก -> {(แบรนด์, ชื่อสินค้า): หมวด L2 ของ Euromonitor (EM_L2)}"""
    return {(b, n): g for b, n, g in zip(df["brand"], df["product_name"], df["EM_L2"]) if isinstance(g, str) and g}


def product_url_index(df):
    """🆕 (2026-10-05) แคตตาล็อก -> {(แบรนด์, ชื่อสินค้า): ลิงก์, "แบรนด์ - ชื่อสินค้า": ลิงก์} (รูปแบบหลังคือที่ ⑬ เก็บสินค้าเจ้าตลาด)"""
    index = {}
    for b, n, u in zip(df["brand"], df["product_name"], df["product_url"]):
        if isinstance(u, str) and u.startswith("http"):
            index.setdefault((b, n), u)
            index.setdefault(f"{b} - {n}", u)
    return index


def _link_cells(ws, frame):
    """คอลัมน์ที่ชื่อขึ้นต้นด้วย "ลิงก์" -> ทำเป็น hyperlink ที่กดเปิดได้"""
    from openpyxl.utils import get_column_letter

    for i, col in enumerate(frame.columns, start=1):
        if str(col).startswith("ลิงก์"):
            for cell in ws[get_column_letter(i)][1:]:
                if isinstance(cell.value, str) and cell.value.startswith("http"):
                    cell.hyperlink = cell.value
                    cell.style = "Hyperlink"


def resolve_brand(df, wanted):
    """หาแบรนด์ตรงตัว (case-insensitive) ก่อน ไม่เจอค่อยเดาแบรนด์ใกล้เคียงให้ (พิมพ์ผิด/ตัวพิมพ์)"""
    brands = df["brand"].dropna().unique().tolist()
    lower_map = {b.lower(): b for b in brands}
    if wanted.lower() in lower_map:
        return lower_map[wanted.lower()]
    close = difflib.get_close_matches(wanted, brands, n=5, cutoff=0.5)
    if close:
        print(f"  ⚠️ ไม่เจอแบรนด์ '{wanted}' ตรงตัว - แบรนด์ใกล้เคียงที่มี: {close}")
    return None


def load_trend_overall_rank():
    """🆕 (2026-09-15) โหลดอันดับรวมของเทรนด์ (ข้ามทุกสาย) จาก ⑥ (rank_trends.py's
    phase2_rank_score_final_mode_result.json) ถ้ามี - เจ้าของงานถามว่า "เรามีลำดับเทรนด์ 1 2 3 4 ไหม"
    (มี - ⑥ ทำอยู่แล้ว) แล้วขอให้เติมเข้าผล ⑬ ด้วยว่าเทรนด์นี้อยู่อันดับที่เท่าไหร่

    คืน {(stream, trend_name): overall_rank} - คืน dict ว่างถ้าไม่มีไฟล์ (⑥ ไม่ใช่ required stage เลย
    ใน main.py's STAGES อาจไม่เคยรันมาก่อนในบางรอบ) หรือไฟล์อ่านไม่ได้ - ไม่ error เพราะ ⑬ ต้องทำงาน
    ต่อได้แม้ไม่มีอันดับให้โชว์ (แค่ขึ้น "-" แทน)

    ⚠️ ถ้า ⑥ รันกับข้อมูลคนละชุดกับ ⑪/⑫ ที่ ⑬ นี้ใช้อยู่ (ชื่อเทรนด์ไม่ตรงกันเป๊ะ) lookup จะไม่เจอเงียบๆ
    (คืน None ต่อเทรนด์นั้น) ไม่ผิดพลาด แต่ก็ไม่มีอันดับให้เหมือนกัน - ต้องรัน ⑥ ใหม่กับชุดข้อมูลเดียวกัน
    ถึงจะได้อันดับที่ตรงกันจริง"""
    path = OUTPUTS / "phase2_rank_score_final_mode_result.json"
    if not path.exists():
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}
    return {(row.get("Stream"), row.get("Trend Name")): row.get("Overall Rank") for row in data}


def load_trend_top_rank():
    """🆕 (2026-09-16) อันดับภายในชุด Top N (1..N) จาก selected_trends ของ ⑪ - เจ้าของงานตกลงให้แสดงอันดับเป็น
    1-10 แต่อันดับรวมของ ⑥ จัดกับทุกเทรนด์ พอ ⑪ ข้ามเทรนด์ที่จับคู่สินค้าไม่ได้แล้วดึงอันดับถัดไปขึ้นมา เลขจะกระโดด
    (เจอจริงรอบ 082438: 1, 2, 3, 5, ..., 10, 11) จึงใช้เลขนี้แสดงผลแทน - คืน {(stream, trend): top_rank} หรือ {}
    ถ้าเป็นผลรอบเก่าที่ ⑪ ยังไม่มีค่านี้ (แสดงอันดับของ ⑥ แทน ดู display_trend_rank)"""
    path = OUTPUTS / "phase3_trend_highlights_result.json"
    try:
        with open(path, encoding="utf-8") as f:
            selected = json.load(f).get("selected_trends") or []
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}
    return {(s["stream"], s["trend"]): s["top_rank"] for s in selected if s.get("top_rank") is not None}


def display_trend_rank(row):
    """อันดับเทรนด์ที่ใช้แสดงผล: อันดับภายใน Top N ถ้ามี ไม่มี (ผลรอบเก่า) ใช้อันดับรวมของ ⑥"""
    top_rank = row.get("trend_top_rank")
    return top_rank if top_rank is not None else row.get("trend_overall_rank")


def build_brand_section_markdown(brand, n_skus, n_market, coverage_report, no_close=None):
    """🆕 (2026-09-14) สร้างข้อความ markdown ของอันดับสินค้าแบรนด์ต่อเทรนด์ - แยกออกมาจาก __main__ ให้
    เทสได้ตรงๆ โดยไม่ต้องรัน embedding/similarity ใหม่ (ของแพง/ช้า) ทุกครั้งที่จะเทส

    🆕 (2026-09-16) ออก 2 ตาราง: ภาพรวม 1 แถว/เทรนด์ (ของเดิม) + "Top {BRAND_TOP_K} สินค้าในแต่ละเทรนด์"
    พร้อมเหตุผลรายชิ้น ตามที่เจ้าของงานขอ - ตารางที่ 2 จะไม่ขึ้นเลยถ้าเป็นผลรอบเก่าที่ไม่มี
    `brand_top_matches` (ไม่ error)"""
    lines = [f"\n---\n\n## Brand Coverage — {brand} ({n_skus} SKU)",
             f"> เพิ่มโดย ⑬ (`run_brand_coverage.py`, โหมด 1) - อันดับสินค้า {brand} เทียบกับสินค้า"
             f"**ทั้งตลาด {n_market} SKU จริง** ต่อเทรนด์ (ไม่ใช่ percentile เทียบแค่เทรนด์อื่นกันเอง) "
             f"| \"อันดับเทรนด์\" = อันดับภายในชุด Top N ของรอบนี้ (1 = Rank Score สูงสุด, \"-\" = ไม่มีข้อมูลอันดับ) "
             f"| \"เหตุผล\" มาจาก LLM - อธิบายเฉยๆ ไม่ตัดสิน similarity ยังเป็นตัวจัดอันดับหลัก "
             f"| ดูสินค้า {BRAND_TOP_K} อันดับแรกของแต่ละเทรนด์ในตารางถัดไป\n",
             f"| เทรนด์ | อันดับเทรนด์ | สาย | สินค้าที่ดีที่สุดของแบรนด์ | อันดับใน {n_market} | "
             f"Percentile | สถานะ | เหตุผล |",
             "|---|---|---|---|---|---|---|---|"]
    for key, r in sorted(coverage_report.items(), key=lambda kv: kv[1]["brand_best_score"] or -1,
                          reverse=True):
        product = (r["brand_best_product"] or "-").replace("|", "&#124;")
        rank = f"{r['brand_best_rank_vs_market']}/{n_market}" if r["brand_best_rank_vs_market"] else "-"
        pct = f"{r['brand_best_percentile_vs_market']}th" if r["brand_best_percentile_vs_market"] is not None else "-"
        trend_rank = display_trend_rank(r)
        trend_rank_str = f"#{trend_rank}" if trend_rank is not None else "-"
        reason = (r.get("match_reason") or "-").replace("|", "&#124;")
        status = "ไม่ให้เกรด (ไม่มีสินค้าที่ใกล้พอ)" if (no_close or {}).get((r.get("stream"), r.get("trend_name"))) else r["tier"]
        lines.append(f"| {r['trend_name']} | {trend_rank_str} | {r['stream']} | {product} | {rank} | "
                      f"{pct} | {status} | {reason} |")

    # 🆕 (2026-09-16) ตาราง top 5 สินค้าต่อเทรนด์ พร้อมเหตุผลรายชิ้น ตามที่เจ้าของงานขอ - ตารางแรกข้างบน
    # ยังเป็นภาพรวม 1 แถว/เทรนด์เหมือนเดิม (ใช้ดูสถานะรวมเร็วๆ) ตารางนี้คือรายละเอียดของแต่ละเทรนด์
    # ข้ามทั้งบล็อกถ้าเป็นผลรอบเก่าที่ยังไม่มี brand_top_matches (ไม่ error)
    detail_rows = []
    for key, r in sorted(coverage_report.items(), key=lambda kv: kv[1]["brand_best_score"] or -1,
                          reverse=True):
        for m in (r.get("brand_top_matches") or []):
            price = m.get("sale_price_thb")
            detail_rows.append(
                f"| {r['trend_name']} | {m['rank_in_brand']} | "
                f"{str(m['product_name']).replace('|', '&#124;')} | {m.get('category') or '-'} | "
                f"{m['similarity']} | {m['rank_vs_market']}/{n_market} | "
                f"{'-' if price is None else f'{price:,.0f}'} | "
                f"{(m.get('match_reason') or '-').replace('|', '&#124;')} |")
    if detail_rows:
        lines += ["",
                  f"### Top {BRAND_TOP_K} สินค้า {brand} ในแต่ละเทรนด์",
                  f"> เรียงตามคะแนนความใกล้เคียง (cosine similarity) ภายในเทรนด์ | \"อันดับในตลาด\" = "
                  f"อันดับของสินค้าชิ้นนั้นเทียบสินค้าทั้งตลาด {n_market} SKU | \"เหตุผล\" มาจาก LLM "
                  f"อธิบายรายชิ้น ไม่ได้ตัดสิน (similarity ยังเป็นตัวจัดอันดับ)\n",
                  f"| เทรนด์ | # | สินค้า | หมวด | คะแนน | อันดับในตลาด | ราคา (฿) | เหตุผล |",
                  "|---|---|---|---|---|---|---|---|"] + detail_rows
    return "\n".join(lines) + "\n"


def append_brand_section_to_report(report_path, brand, n_skus, n_market, coverage_report, no_close=None):
    """🆕 (2026-09-14) เจ้าของงานขอ: อันดับสินค้าแบรนด์ต่อเทรนด์ต้องไปโผล่ใน Master Report ด้วย ไม่ใช่แค่
    อยู่ในไฟล์ ⑬ แยกที่ไม่มีใครอ่านต่อ - ⑬ รัน**หลัง** ⑭-⑮ (run_stepic_report.py) เสมอตามลำดับใน main.py
    จึงต่อท้าย (append) เข้าไฟล์รายงานที่มีอยู่แล้วแทนที่จะย้อนไปแก้ trend_final_v2.py (รายงานเขียนเสร็จ
    ไปแล้วตอนนี้ถึงจะมาถึงจุดนี้) - ถ้ารันหลายแบรนด์ต่อกันในรอบเดียว (main.py's loop) แต่ละแบรนด์จะได้
    section แยกของตัวเอง ต่อท้ายไปเรื่อยๆ ตามลำดับที่พิมพ์

    คืน True ถ้าต่อท้ายสำเร็จ, False ถ้าไม่เจอไฟล์รายงาน (ไม่ error - ไฟล์ ⑬ แยกยังเซฟไว้ปกติเสมอ)"""
    if not report_path.exists():
        return False
    section = build_brand_section_markdown(brand, n_skus, n_market, coverage_report, no_close)
    with open(report_path, "a", encoding="utf-8") as f:
        f.write(section)
    return True


def load_market():
    """ตลาดเดียวกับ ⑫: กรอง L1 = Beauty and Personal Care (2026-10-01) - อันดับ/percentile เทียบกับตลาดความงามเท่านั้น
    คืน (df, all_idx, pos_of_idx, all_vecs): all_vecs แถวเรียงตาม all_idx, pos_of_idx = df index -> ตำแหน่งใน all_vecs/sims
    embedding ไม่ครบ -> จบโปรแกรม (ต้องรัน ⑫ ให้จบก่อน)"""
    df = load_catalog()
    print(f"โหลดสินค้าจริงแล้ว: {len(df)} รายการ (กรอง L1 = {BEAUTY_L1}), {df['brand'].nunique()} แบรนด์")

    # 🆕 (2026-09-12, audit m3) load_checkpoint(df) รับ df เพื่อ remap cache (เก็บด้วย content hash
    # กันเรียงแถวใหม่/อัปเดตแล้วจับคู่ผิด) กลับเป็น {df.index: vector} ตาม df ปัจจุบัน - ค่า None แปลว่า
    # สินค้าแถวนั้นยังไม่เคย embed (เนื้อหาไม่ตรงกับ hash ไหนใน cache เลย)
    product_embeddings = load_checkpoint(df)
    n_ready = sum(1 for v in product_embeddings.values() if v is not None)
    if n_ready < len(df):
        print(f"❌ embedding cache ไม่ครบ ({n_ready}/{len(df)}) - รัน "
              f"validate_at_scale_nvidia.py (⑫) ให้จบก่อน")
        sys.exit(1)
    all_idx = list(product_embeddings.keys())
    pos_of_idx = {idx: pos for pos, idx in enumerate(all_idx)}  # df index -> ตำแหน่งใน all_vecs/sims
    all_vecs = np.stack([product_embeddings[i] for i in all_idx])  # (8738, 2048)
    return df, all_idx, pos_of_idx, all_vecs


def embed_trend_profiles(trend_profiles):
    """trend profile จาก ⑪ -> embedding (input_type=query) คืน (vectors, names, streams, profile_by_key) คีย์ "สาย::เทรนด์" """
    print(f"\nกำลัง embed {len(trend_profiles)} trend profile (input_type=query)...")
    # 🆕 (2026-09-12, audit M4) key ผสม "stream::trend" กันชื่อเทรนด์ชนกันข้ามสายทับกันเงียบๆ
    # (แก้เหมือนกับที่แก้ใน validate_at_scale_nvidia.py)
    trend_vectors, trend_names, trend_streams, trend_profile_by_key = {}, {}, {}, {}
    for profile in trend_profiles:
        stream = profile.get("stream", "?")
        key = f"{stream}::{profile['trend']}"
        text = build_trend_matchable_text(profile)
        # 🆕 (2026-09-16) ข้ามเทรนด์ที่ ⑪ ตอบ "ข้อมูลไม่พอ" ครบทุกฟิลด์ (ข้อความ embed ว่าง -> embedding API
        # ตอบ 400) เหมือนที่ทำใน validate_at_scale_nvidia.py (⑫) - ไม่งั้น ⑬ จะพังด้วยสาเหตุเดียวกัน
        if not text.strip():
            print(f"    ⏭️ ข้าม '{profile['trend']}' [{stream}] - ⑪ ตอบ 'ข้อมูลไม่พอ' ทุกฟิลด์ที่ใช้จับคู่")
            continue
        trend_vectors[key] = embed_trend_texts([text])[text]   # 🆕 (2026-11-24) cache ตามเนื้อหาข้อความเหมือน ⑫ (ไม่ยิง NVIDIA ซ้ำทุกแบรนด์)
        trend_names[key] = profile["trend"]
        trend_streams[key] = stream
        trend_profile_by_key[key] = profile  # 🆕 (2026-09-15) เก็บไว้ป้อน generate_match_reason()
    print("เสร็จแล้ว")
    return trend_vectors, trend_names, trend_streams, trend_profile_by_key


def trend_similarities(all_vecs, tvec):
    """cosine similarity ของเทรนด์เทียบสินค้าทุกชิ้น (แถวเรียงตาม all_vecs)"""
    return all_vecs @ tvec / (np.linalg.norm(all_vecs, axis=1) * np.linalg.norm(tvec) + 1e-12)


def build_market_rows(df, all_idx, tier_recs=None):
    """🆕 (2026-10-05) สินค้าทุกชิ้นของตลาดในรูปที่ price_tier_breakdown ต้องการ (เรียงตาม all_idx) - หมวด = EM_Group (L2)
    เหมือน ⑫; sale_price_thb เป็น string มี comma คั่นหลักพัน (เช่น "1,790.00") ราคาอ่านไม่ได้/<= 0 = None"""
    sub = df.loc[all_idx]
    prices = pd.to_numeric(sub["sale_price_thb"].astype(str).str.replace(",", ""), errors="coerce")
    rows = [{"product_name": n, "brand": b, "group": g, "sale_price_thb": None if pd.isna(p) or p <= 0 else float(p)}
            for n, b, g, p in zip(sub["product_name"], sub["brand"], sub["EM_Group"], prices)]
    if tier_recs is not None:   # 🆕 (2026-10-12) ช่วงราคาต่อปริมาณ (unit_price_tiers.market_tiers) - ชุดเดียวกับที่ ⑫ ติดให้สินค้า
        for r, idx in zip(rows, all_idx):
            t = tier_recs[idx]
            r.update({k: t[k] for k in ("unit_tier", "unit_price", "unit_label", "size", "is_mini")})
    # 🆕 (2026-10-19) ยอดขาย Konvy ของสินค้าแต่ละชิ้น (sales_level.market_sales: เปอร์เซ็นไทล์ในกลุ่ม หมวด x ช่วงราคาต่อปริมาณ + ธงของหมด/ขาย 0)
    # ใช้ปรับเกรดสินค้าที่รายงาน ⑰ - ตลาดที่ไม่มีคอลัมน์ sold_count ข้าม (ไม่มีช่อง "sales" ในผล)
    if "sold_count" in sub.columns:
        if "retailer" in sub.columns:   # 🆕 (2026-11-05) เปอร์เซ็นไทล์ยอดขายคิดแยกร้าน (sales_level.market_sales)
            for r, v in zip(rows, sub["retailer"]):
                r["retailer"] = v if isinstance(v, str) else None
        for col in ("sold_count", "stock", "review_count"):
            if col in sub.columns:
                for r, v in zip(rows, sub[col]):
                    r[col] = None if pd.isna(v) else float(v)
        for r, sales in zip(rows, market_sales(rows, "unit_tier" if tier_recs is not None else None)):
            r["sales"] = sales
    return rows


def compute_price_tiers(sims, market_rows, brand):
    """similarity ของเทรนด์ 1 เทรนด์ (เรียงตาม market_rows) -> price_tier_breakdown ของแบรนด์"""
    scored = [{**r, "similarity": float(s)} for r, s in zip(market_rows, sims)]
    return price_tier_breakdown(scored, brand, N_TIERS, TOP_N)


def decide_main_categories(sims_by_key, market_rows, profiles, use_llm=True):
    """🆕 (2026-10-08) หมวดหลักของแต่ละเทรนด์ที่ LLM เลือก (trend_category.py - ใช้คำตัดสินเดิมที่ ⑫ บันทึกไว้ในไฟล์ labels ก่อน
    ไม่มี/ข้อความ profile หรือขนาดตลาดเปลี่ยนจึงถาม LLM) -> {คีย์เทรนด์: {"category", "reason", "source"}}
    sims_by_key = {คีย์: similarity ทั้งตลาด (เรียงตาม market_rows)}, profiles = {คีย์: profile จาก ⑪}"""
    entries = {key: (profiles[key], [{**r, "similarity": float(x)} for r, x in zip(market_rows, sims)])
               for key, sims in sims_by_key.items() if key in profiles}
    return main_categories(entries, MAIN_CATEGORY_LABELS, use_llm=use_llm)


def compute_category_fit(sims, market_rows, brand, decision, tier_key=None):
    """🆕 (2026-10-07) similarity ของเทรนด์ 1 เทรนด์ (เรียงตาม market_rows) -> category_fit ของแบรนด์ (ยังไม่มีเหตุผลสินค้า)
    decision = หมวดหลักของเทรนด์ (decide_main_categories) - เก็บเหตุผลที่เลือกหมวดไว้ใน fit["category_reason"]"""
    fit = category_fit([{**r, "similarity": float(s)} for r, s in zip(market_rows, sims)], brand, decision["category"],
                       tier_key=tier_key)
    if fit:
        fit["category_reason"] = decision.get("reason", "")
    return fit


def load_previous_reasons(path):
    """🆕 (2026-10-19) เหตุผลจับคู่ที่ ⑬ เคยเขียนไว้ในไฟล์เดิมของแบรนด์นี้ -> {คีย์เทรนด์: {ชื่อสินค้า: เหตุผล}} (จาก brand_top_matches และ
    สินค้าที่ดีที่สุดต่อหมวดใน category_fit) - เปลี่ยนชุดเทรนด์ (เช่น ปีระยะสั้นเปลี่ยนเป็นปีที่ 3) แล้วรันซ้ำ จะได้ไม่ต้องให้ LLM เขียนซ้ำของเทรนด์เดิม
    (⑪ ใช้จุดเด่นเดิม ข้อความจับคู่จึงเหมือนเดิม) เรียก LLM เฉพาะเทรนด์/สินค้าที่ยังไม่เคยมีเหตุผล - ไม่มีไฟล์/อ่านไม่ได้ = {}
    🆕 (2026-11-18) รวมเทรนด์ที่ไม่อยู่ในรายงาน (below_line.coverage) ด้วย - เทรนด์ย้ายข้ามเส้นก็ไม่ต้องเขียนซ้ำ"""
    path = Path(path)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    entries = {**((data.get("below_line") or {}).get("coverage") or {}), **(data.get("coverage") or {})}
    for key, entry in entries.items():
        reasons = {m["product_name"]: m["match_reason"] for m in entry.get("brand_top_matches") or []
                   if m.get("product_name") and m.get("match_reason")}
        for c in ((entry.get("category_fit") or {}).get("categories") or []):
            best = c.get("brand_best") or {}
            if best.get("product_name") and best.get("match_reason"):
                reasons.setdefault(best["product_name"], best["match_reason"])
        if reasons:
            out[key] = reasons
    return out


def attach_fit_reasons(fit, brand_top, brand_rows, profile, use_llm=True, known_reasons=None, grading=None):
    """🆕 (2026-10-07) เหตุผลจับคู่ของสินค้าที่ดีที่สุดของแบรนด์ในแต่ละหมวด: ใช้ของเดิมใน brand_top_matches (ชิ้นเดียวกัน = ชื่อตรงกัน)
    ไม่มี -> ให้ LLM เขียน (generate_match_reason แบบเดียวกับ ⑫/⑬) เมื่อ use_llm ไม่งั้นเว้นว่าง
    brand_rows: {ชื่อสินค้า: แถวใน df} ของแบรนด์ - คืนจำนวนที่ให้ LLM เขียน
    🆕 (2026-10-19) known_reasons = เหตุผลเดิมของเทรนด์นี้จากไฟล์ ⑬ รอบก่อน (load_previous_reasons) - ใช้ก่อนเรียก LLM"""
    known = {**(known_reasons or {}), **{m["product_name"]: m.get("match_reason") for m in brand_top or [] if m.get("match_reason")}}
    n_llm = 0
    for c in (fit or {}).get("categories", []):
        best = c.get("brand_best")
        if not best:
            continue
        reason = known.get(best["product_name"])
        if not reason and use_llm and profile is not None and best["product_name"] in brand_rows:
            reason = generate_match_reason(profile, brand_rows[best["product_name"]])
            known[best["product_name"]] = reason
            n_llm += 1
        best["match_reason"] = reason or ""
        # ชิ้นที่ให้เกรดอาจไม่ใช่ชิ้นที่ใกล้เทรนด์ที่สุด (เกรดดีที่สุดในหมวด) -> เขียนเหตุผลที่ตัวสินค้าในกลุ่มนั้นด้วย (⑰ อ่านจาก
        # match_reason ของชิ้นที่ให้เกรดก่อน ไม่มีค่อยใช้ของ brand_best เมื่อเป็นชิ้นเดียวกัน)
        grading = grading or fit_grading()
        tier, tb = grading["best_in_category"](c)
        raw = tb["raw"] if tb else None
        if raw and raw["product_name"] != best["product_name"]:
            reason = known.get(raw["product_name"])
            if not reason and use_llm and profile is not None and raw["product_name"] in brand_rows:
                reason = generate_match_reason(profile, brand_rows[raw["product_name"]])
                known[raw["product_name"]] = reason
                n_llm += 1
            raw["match_reason"] = reason or ""
    return n_llm


def brand_trend_entry(ident, sims, market, brand, brand_idx, profile, decision, brand_rows, reuse=None, grading=None,
                      fit_reasons=True):
    """🆕 (2026-11-18) ผล ⑬ ของ 1 เทรนด์ x 1 แบรนด์ (ย้ายออกจาก __main__ ให้เทรนด์ที่ไม่อยู่ในรายงานใช้ตัวเดียวกัน - คำนวณเหมือนเดิมทุกอย่าง)
    ident = ช่องระบุเทรนด์ที่ขึ้นต้น entry (trend_name / stream / trend_overall_rank / trend_top_rank ...), sims = similarity ทั้งตลาด (เรียงตาม all_idx)
    market = {"df", "all_idx", "pos_of_idx", "market_rows", "tier_key"}, decision = หมวดหลักของเทรนด์ (decide_main_categories)
    reuse = {ชื่อสินค้า: เหตุผลเดิม} (ไม่เรียก LLM ซ้ำ), fit_reasons=False = ไม่ให้ LLM เขียนเหตุผลของสินค้าที่ให้เกรดต่อหมวด (ใช้แค่ที่มี - ⑰ เท่านั้นที่อ่าน)
    คืน (entry, จำนวนสินค้าที่ใช้เหตุผลเดิม, จำนวนเหตุผลที่ LLM เขียนให้สินค้าต่อหมวด)"""
    df, all_idx, pos_of_idx = market["df"], market["all_idx"], market["pos_of_idx"]
    reuse = reuse or {}
    order = np.argsort(-sims)  # มากไปน้อย
    n_total = len(all_idx)
    rank_of_pos = np.empty(n_total, dtype=int)
    rank_of_pos[order] = np.arange(n_total)  # rank_of_pos[pos] = 0 คือดีที่สุดในตลาด

    brand_scores = [(idx, float(sims[pos_of_idx[idx]])) for idx in brand_idx if idx in pos_of_idx]
    brand_scores.sort(key=lambda x: x[1], reverse=True)

    if brand_scores:
        best_idx, best_score = brand_scores[0]
        best_rank = int(rank_of_pos[pos_of_idx[best_idx]]) + 1  # 1 = ดีที่สุดในตลาดทั้งหมด
        best_percentile = round((n_total - (best_rank - 1)) / n_total * 100)
        # percentile หยาบเกินไปตอนอยู่ใน top 1% (rank 1 กับ rank 100 ปัดเป็น "100th" เหมือนกัน) - ให้ rank ตัวเลขจริงคู่กันเสมอ
    else:
        best_idx, best_score, best_percentile, best_rank = None, None, None, None

    market_best_score = float(sims[order[0]])
    market_best_row = df.loc[all_idx[order[0]]]
    # 🆕 (2026-10-05) top 5 ของตลาดในเทรนด์นี้ (ชีต "รายเทรนด์" ของ Excel ใช้) - หมวด = L2 ของ Euromonitor
    market_top = []
    for pos in order[:5]:
        mrow = df.loc[all_idx[pos]]
        url = mrow.get("product_url")
        market_top.append({"rank_in_market": len(market_top) + 1, "product_name": mrow["product_name"],
                           "brand": mrow["brand"], "category": mrow.get("EM_L2") or "",
                           "retailer": mrow.get("retailer") if isinstance(mrow.get("retailer"), str) else None,
                           "similarity": round(float(sims[pos]), 4), "sale_price_thb": _row_price(mrow),
                           "product_url": url if isinstance(url, str) else None})

    tier = ("ตามทัน/มีของเข้าเทรนด์" if best_percentile is not None and best_percentile >= TOP_MATCH_TIER
            else "Gap - ยังไม่มีของเข้าเทรนด์นี้" if best_percentile is None or best_percentile <= GAP_TIER
            else "กลางๆ - มีของบ้างแต่ไม่โดดเด่น")

    # 🆕 (2026-09-16) top 5 สินค้าของแบรนด์ต่อเทรนด์ พร้อมเหตุผล LLM รายชิ้น (อธิบายเฉยๆ ไม่ตัดสิน - similarity ยังเป็นตัวจัดอันดับ)
    brand_top, n_reused = [], 0
    for rank_in_brand, (idx, score) in enumerate(brand_scores[:BRAND_TOP_K], start=1):
        row = df.loc[idx]
        rank_vs_market = int(rank_of_pos[pos_of_idx[idx]]) + 1
        sold = row.get("sold_count")
        category = next((str(c) for c in (row.get("EM_L2"), row.get("Category"), row.get("category"))
                         if c is not None and not pd.isna(c) and str(c).strip()), "")
        brand_top.append({
            "rank_in_brand": rank_in_brand,
            "product_name": row["product_name"],
            "retailer": row.get("retailer") if isinstance(row.get("retailer"), str) else None,
            "category": category,
            "similarity": round(float(score), 4),
            "rank_vs_market": rank_vs_market,
            "percentile_vs_market": round((n_total - (rank_vs_market - 1)) / n_total * 100),
            "sale_price_thb": _row_price(row),
            "sold_count": None if pd.isna(sold) else float(sold),
            "product_url": row.get("product_url") if isinstance(row.get("product_url"), str) else None,
            "match_reason": reuse.get(row["product_name"]) or generate_match_reason(profile, row),
        })
        n_reused += row["product_name"] in reuse
    # เหตุผลระดับเทรนด์ = ของสินค้าอันดับ 1 (ไม่ต้องยิง LLM ซ้ำ) - คีย์เดิมที่ Master Report ใช้อยู่
    match_reason = brand_top[0]["match_reason"] if brand_top else ""
    fit = compute_category_fit(sims, market["market_rows"], brand, decision, market["tier_key"])
    n_fit_llm = attach_fit_reasons(fit, brand_top, brand_rows, profile, use_llm=fit_reasons, known_reasons=reuse, grading=grading)

    entry = {
        **ident,
        # top 5 สินค้าของแบรนด์ในเทรนด์นี้ (ชีต "Top 5 ต่อเทรนด์") - brand_best_* = ชิ้นอันดับ 1 (Master Report/ผลรอบเก่าอ้างถึง)
        "brand_top_matches": brand_top,
        "brand_best_product": (df.loc[best_idx, "product_name"] if best_idx is not None else None),
        "brand_best_score": round(best_score, 4) if best_score is not None else None,
        "match_reason": match_reason,
        "brand_best_rank_vs_market": best_rank,  # 1 = อันดับ 1 ของทั้งตลาด (ตัวเลขจริง แม่นกว่า percentile)
        "brand_best_percentile_vs_market": best_percentile,
        "brand_n_skus_considered": len(brand_scores),
        "tier": tier,
        "market_best_product": f"{market_best_row['brand']} - {market_best_row['product_name']}",
        "market_best_score": round(market_best_score, 4),
        "market_best_url": (market_best_row.get("product_url")
                            if isinstance(market_best_row.get("product_url"), str) else None),
        "market_top_matches": market_top,
        # 🆕 (2026-10-05) เทรนด์ -> หมวด L2 หลัก -> ระดับราคาของแบรนด์ (สำหรับรายงาน ⑱ ดู price_tiers.py)
        "price_tiers": compute_price_tiers(sims, market["market_rows"], brand),
        # 🆕 (2026-10-07) เทรนด์ -> หมวดหลัก (LLM เลือก 2026-10-08) -> ช่วงราคาตลาด -> สินค้า (เกรดใน ⑰/⑱ ดู category_fit.py)
        "category_fit": fit,
    }
    return entry, n_reused, n_fit_llm


def below_line_context(market, all_vecs, log=print):
    """🆕 (2026-11-18) ผล ⑫b (below_line_trends.py) ของรอบนี้ -> ข้อมูลสำหรับทำผล ⑬ ของเทรนด์ที่ไม่อยู่ในรายงาน:
    {"growth_line", "trends" (ทุกเทรนด์ที่ไม่อยู่ในรายงาน รวมตัวที่จับคู่ไม่ได้), "profiles", "sims", "decisions"} (คีย์ "สาย::เทรนด์")
    None = ปิดอยู่ (TREND_EXCEL_ALL_TRENDS=0) / ไม่มีไฟล์ / ไฟล์เก่ากว่าผล ⑪ / เทียบคนละตลาด - Excel มีแค่เทรนด์ในรายงานเหมือนเดิม
    เวกเตอร์เทรนด์จาก cache ตามข้อความ (ตัวเดียวกับที่ ⑫b ใช้) หมวดหลักจากไฟล์ labels ร่วม -> ตรงกับผล ⑫b เสมอ"""
    if not below_line_enabled():
        return None
    below = load_below_line(OUTPUTS)
    if below is None:
        return None
    if below.get("matched") is False:
        log(f"  ⚠️ {BELOW_LINE_FILE} มีจุดเด่นแต่ยังจับคู่สินค้าไม่เสร็จ - ไม่ใส่เทรนด์นอกรายงานใน Excel (รัน below_line_trends.py ใหม่)")
        return None
    try:
        highlights = json.loads((OUTPUTS / "phase3_trend_highlights_result.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        highlights = None
    if not below_line_is_current(below, highlights):
        log(f"  ⚠️ {BELOW_LINE_FILE} เขียนจากชุดเทรนด์ในรายงานคนละชุดกับ ⑪ ปัจจุบัน - ไม่ใส่เทรนด์นอกรายงานใน Excel (รัน below_line_trends.py ใหม่)")
        return None
    if below.get("n_products_total") != len(market["df"]):
        log(f"  ⚠️ {BELOW_LINE_FILE} เทียบตลาด {below.get('n_products_total')} SKU แต่ตอนนี้ {len(market['df'])} SKU - ไม่ใส่เทรนด์นอกรายงานใน Excel")
        return None
    profiles = {trend_key(p.get("stream", "?"), p["trend"]): p for p in below.get("profiles") or []}
    texts = {k: build_trend_matchable_text(p) for k, p in profiles.items()}
    vectors = embed_trend_texts(list(texts.values())) if texts else {}
    sims = {k: trend_similarities(all_vecs, vectors[texts[k]]) for k in profiles}
    decisions = decide_main_categories(sims, market["market_rows"], profiles) if profiles else {}
    return {"growth_line": below.get("growth_line"), "trends": below.get("trends") or [], "profiles": profiles,
            "sims": sims, "decisions": decisions}


def below_line_coverage(ctx, market, brand, brand_idx, brand_rows, previous_reasons=None, grading=None, log=print):
    """🆕 (2026-11-18) ผล ⑬ ของแบรนด์กับเทรนด์ที่ไม่อยู่ในรายงาน (below_line_context) -> ({คีย์: entry}, จำนวนเหตุผลที่ใช้ของเดิม)
    entry แบบเดียวกับเทรนด์ในรายงาน + "below_line": True (trend_top_rank = None - อันดับใน Excel ต่อท้ายเทรนด์ในรายงาน)
    เหตุผล LLM แค่สินค้า top 5 ของแบรนด์ (ชีต "Top 5 ต่อเทรนด์") ไม่เขียนเหตุผลของสินค้าที่ให้เกรดต่อหมวด (⑰ ไม่ได้ใช้เทรนด์ชุดนี้)"""
    ranks = {trend_key(t["stream"], t["trend"]): t.get("overall_rank") for t in ctx["trends"]}
    out, n_reused = {}, 0
    for n_done, (key, profile) in enumerate(ctx["profiles"].items(), start=1):
        ident = {"trend_name": profile["trend"], "stream": profile.get("stream", "?"), "trend_overall_rank": ranks.get(key),
                 "trend_top_rank": None, "below_line": True}
        reuse = (previous_reasons or {}).get(key, {})
        entry, n_r, _ = brand_trend_entry(ident, ctx["sims"][key], market, brand, brand_idx, profile, ctx["decisions"][key], brand_rows,
                                          reuse, grading, fit_reasons=False)
        out[key] = entry
        n_reused += n_r
        log(f"  [นอกรายงาน {n_done}/{len(ctx['profiles'])}] #{ranks.get(key)} {profile['trend']} - อธิบาย {len(entry['brand_top_matches'])} ชิ้น"
            + (f" (ใช้เหตุผลเดิม {n_r})" if n_r else ""))
    return out, n_reused


def below_line_block(ctx, coverage):
    """ผลที่เก็บในไฟล์ ⑬ ของแบรนด์ (คีย์ "below_line") - trends เก็บทุกตัวที่ไม่อยู่ในรายงาน (Excel แสดงตัวที่จับคู่ไม่ได้พร้อมเหตุผลด้วย)"""
    return {"_note": "เทรนด์ที่ไม่อยู่ในรายงาน (⑫b) - ใช้ใน Excel ของ ⑬ เท่านั้น รายงาน ⑰ / ⑳ ไม่อ่านส่วนนี้",
            "growth_line": ctx.get("growth_line"), "trends": ctx["trends"], "coverage": coverage}


def run_below_line_only(wanted_brands):
    """🆕 (2026-11-18) เติมเทรนด์ที่ไม่อยู่ในรายงานลงไฟล์ ⑬ ที่มีอยู่แล้ว (คีย์ "below_line" - ไม่แตะผลของเทรนด์ในรายงาน) แล้วสร้าง Excel ใหม่
    ต้องรัน below_line_trends.py (⑫b) ของรอบนี้ก่อน; LLM เฉพาะเหตุผลของสินค้า top 5 ของแบรนด์ที่ยังไม่มี (รันซ้ำใช้ของเดิม)"""
    paths = coverage_paths(wanted_brands)
    df, all_idx, pos_of_idx, all_vecs = load_market()
    n_run = market_size_of_run()
    if n_run and n_run != len(df):
        raise SystemExit(f"❌ ตลาดตอนนี้ {len(df):,} SKU แต่ ⑫ ของรอบนี้เทียบ {n_run:,} SKU - ไม่เติม (เทรนด์นอกรายงานจะเทียบคนละตลาด)")
    tier_recs, tier_key, _ = market_tiers(df)
    market = {"df": df, "all_idx": all_idx, "pos_of_idx": pos_of_idx, "market_rows": build_market_rows(df, all_idx, tier_recs),
              "tier_key": tier_key}
    ctx = below_line_context(market, all_vecs)
    if ctx is None:
        raise SystemExit(f"❌ ไม่มีผล ⑫b ที่ใช้ได้ของรอบนี้ ({BELOW_LINE_FILE}) - รัน below_line_trends.py ก่อน")
    grading = fit_grading()
    excel = excel_inputs()
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        brand = data["brand"]
        brand_idx = df.index[df["brand"] == brand].tolist()
        if len(brand_idx) != data.get("n_skus"):
            print(f"  ⚠️ {brand}: ตอนนี้มี {len(brand_idx)} SKU แต่ผล ⑬ เดิมเทียบ {data.get('n_skus')} SKU - เทรนด์นอกรายงานใช้สินค้าชุดปัจจุบัน")
        print(f"\n{brand} ({len(brand_idx)} SKU) - เทรนด์นอกรายงาน {len(ctx['profiles'])} เทรนด์ที่จับคู่ได้")
        coverage, n_reused = below_line_coverage(ctx, market, brand, brand_idx, brand_rows_by_name(df, brand), load_previous_reasons(path),
                                                 grading)
        data["below_line"] = below_line_block(ctx, coverage)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        write_excel_from_data(path, data, excel)
        print(f"✅ {brand}: เติมเทรนด์นอกรายงาน {len(coverage)} เทรนด์ (ใช้เหตุผลเดิม {n_reused}) -> {path.name} + Excel")


def run_l2_reasons_only(wanted_brands, use_llm=True):
    """🆕 (2026-10-21) เกรดเทียบในหมวด L2 อย่างเดียว (l2_map.l2_category_fit) ทำให้สินค้าที่ให้เกรดของบางเทรนด์เป็นชิ้นที่ไม่เคยมีเหตุผลจับคู่ (⑬ เขียนให้เฉพาะชิ้นที่ให้
    เกรดแบบหมวด x ช่วงราคา) -> ให้ LLM เขียนเฉพาะชิ้นเหล่านั้น เก็บที่ entry["l2_reasons"] = {ชื่อสินค้า: เหตุผล} ในไฟล์ ⑬ (ไม่แตะอย่างอื่น - รายงาน ⑰ อ่านผ่าน
    l2_coverage) ไม่ embed ไม่เรียก API ฝั่งสินค้า; --no-llm = ไม่เขียน"""
    grading = fit_grading()   # เติม sys.path ของ phase6_pdf_report
    from l2_map import l2_coverage, load_map

    l2_data = load_map(OUTPUTS)
    if not l2_data:
        raise SystemExit("❌ ไม่มีแผนที่ตลาดระดับหมวด L2 ของรอบนี้ (phase3_l2_market_map.json.gz) - รัน validate_at_scale_nvidia.py --l2-map-only ก่อน")
    df = load_catalog()
    profiles = {f"{p.get('stream', '?')}::{p['trend']}": p for p in load_real_trend_profiles()}
    for path in coverage_paths(wanted_brands):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        brand, rows, n_llm = data["brand"], brand_rows_by_name(df, data["brand"]), 0
        converted = l2_coverage(data, l2_data)["coverage"]
        for key, entry in data["coverage"].items():
            fit = converted[key].get("category_fit")
            if not fit or fit.get("group_basis") != "l2":
                continue
            for c in fit.get("categories") or []:
                tier, tb = grading["best_in_category"](c)
                name = tb["raw"]["product_name"] if tb else None
                if not name or tb["raw"].get("match_reason") or (entry.get("l2_reasons") or {}).get(name):
                    continue
                if use_llm and profiles.get(key) is not None and name in rows:
                    entry.setdefault("l2_reasons", {})[name] = generate_match_reason(profiles[key], rows[name]) or ""
                    n_llm += 1
                    print(f"  {brand} · {entry.get('trend_name')}: {name[:60]}")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ {brand}: LLM เขียนเหตุผลของสินค้าที่ให้เกรดแบบหมวด L2 เพิ่ม {n_llm} ชิ้น -> {path.name}")


def brand_rows_by_name(df, brand):
    """{ชื่อสินค้า: แถวใน df} ของแบรนด์ (ชื่อซ้ำ -> แถวแรก) ไว้ป้อน generate_match_reason"""
    sub = df[df["brand"] == brand]
    return {name: sub.loc[idx] for idx, name in reversed(list(zip(sub.index, sub["product_name"])))}


def run_category_fit_only(wanted_brands, use_llm=True):
    """🆕 (2026-10-07) เติม category_fit ลงไฟล์ ⑬ ที่มีอยู่แล้ว (ไม่แตะอันดับ/เหตุผลเดิม) - embed เทรนด์อย่างเดียว (ฝั่งสินค้าใช้
    checkpoint) + LLM เฉพาะสินค้าที่ดีที่สุดของหมวดที่ยังไม่มีเหตุผล (--no-llm = เว้นว่าง) wanted_brands ว่าง = ทุกแบรนด์ในรอบ"""
    paths = coverage_paths(wanted_brands)
    df, all_idx, _, all_vecs = load_market()
    tier_recs, tier_key, tier_meta = market_tiers(df)   # 🆕 (2026-10-12) config/market_tiers.json: price / unit_price
    print(f"ช่วงราคา: {tier_meta['tier_basis']} {tier_meta['tier_config']}")
    market_rows = build_market_rows(df, all_idx, tier_recs)
    trend_vectors, _, _, profiles = embed_trend_profiles(load_real_trend_profiles())
    sims_by_key = {key: trend_similarities(all_vecs, tvec) for key, tvec in trend_vectors.items()}
    decisions = decide_main_categories(sims_by_key, market_rows, profiles, use_llm=use_llm)
    for key, d in decisions.items():
        print(f"  หมวดหลัก {key.split('::', 1)[-1][:45]}: {d['category']} ({d['source']})")
    grading = fit_grading()
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        brand, n_added, n_llm = data["brand"], 0, 0
        rows = brand_rows_by_name(df, brand)
        for key, entry in data["coverage"].items():
            if key not in sims_by_key:
                print(f"  ⚠️ {brand}: เทรนด์ '{key}' ไม่อยู่ในผล ⑪ ปัจจุบัน - ข้าม (ไม่เติม category_fit)")
                continue
            fit = compute_category_fit(sims_by_key[key], market_rows, brand, decisions[key], tier_key)
            n_llm += attach_fit_reasons(fit, entry.get("brand_top_matches"), rows, profiles.get(key), use_llm, grading=grading)
            entry["category_fit"] = fit
            n_added += 1
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ {brand}: เติม category_fit {n_added}/{len(data['coverage'])} เทรนด์ (LLM เขียนเหตุผลเพิ่ม {n_llm}) -> {path.name}")


def _row_price(row):
    """ราคาขายของแถวสินค้า - sale_price_thb เป็น string มี comma คั่นหลักพัน (เช่น "1,790.00") เหมือน ⑫ อ่านไม่ได้ = None"""
    price = row.get("sale_price_thb")
    try:
        return None if pd.isna(price) else float(str(price).replace(",", ""))
    except (ValueError, TypeError):
        return None


def coverage_paths(wanted_brands):
    """ไฟล์ผล ⑬ ของรอบนี้ (OUTPUTS) เฉพาะแบรนด์ที่ขอ (ไม่สนตัวพิมพ์) - ว่าง = ทุกแบรนด์ ไม่พบเลย -> จบโปรแกรม"""
    wanted = {b.lower() for b in wanted_brands}
    paths = []
    for path in sorted(OUTPUTS.glob("phase3_brand_coverage_*.json")):
        with open(path, encoding="utf-8") as f:
            if not wanted or str(json.load(f).get("brand", "")).lower() in wanted:
                paths.append(path)
    if not paths:
        print(f"❌ ไม่พบไฟล์ ⑬ ของแบรนด์ที่ขอในรอบนี้ ({OUTPUTS})")
        sys.exit(1)
    return paths


def market_size_of_run(xlsx_path=None):
    """จำนวน SKU ของตลาดที่ ⑬ ของรอบนี้เทียบ (ไม่ได้เก็บใน JSON): ⑫ ของรอบเดียวกันใช้ตลาดชุดเดียวกัน (n_products_total) -
    ไม่มีไฟล์ ⑫ ใช้ค่าในชีต "สรุป" ของ Excel เดิม"""
    path = OUTPUTS / "phase3_scale_validation_nvidia_result.json"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            n = json.load(f).get("n_products_total")
        if n:
            return int(n)
    if xlsx_path and Path(xlsx_path).exists():
        summary = pd.read_excel(xlsx_path, sheet_name="สรุป")
        hit = summary.loc[summary["หัวข้อ"] == "ขนาดตลาดที่เทียบ (SKU)", "ค่า"]
        if not hit.empty:
            return int(hit.iloc[0])
    return None


def load_market_tops_of_run(top_n=5):
    """top N สินค้าของตลาดต่อเทรนด์จาก ⑫ ของรอบนี้ (top_matches) - ใช้กับผล ⑬ รอบเก่าที่ยังไม่มี market_top_matches"""
    path = OUTPUTS / "phase3_scale_validation_nvidia_result.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        results = json.load(f).get("results") or {}
    return {k: (v.get("top_matches") or [])[:top_n] for k, v in results.items()}


def run_excel_only(wanted_brands):
    """🆕 (2026-10-05) สร้าง Excel ของ ⑬ ใหม่จาก JSON เดิม (ได้คอลัมน์ลิงก์สินค้า) - ไม่คำนวณใหม่ ไม่เรียก API ไม่แก้ JSON
    ลิงก์ค้นจากแคตตาล็อกเต็ม (ไม่กรองหมวด) เพราะผลรอบเก่าเทียบกับตลาด 10,622 SKU ที่มีสินค้านอกหมวดความงามด้วย"""
    paths = coverage_paths(wanted_brands)
    excel = excel_inputs()
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        write_excel_from_data(path, data, excel)


def excel_inputs():
    """ข้อมูลระดับรอบที่ใช้สร้าง Excel ของ ⑬ จากไฟล์ JSON (ลิงก์/หมวดของสินค้า, top สินค้าของตลาดจาก ⑫, เทรนด์ที่ไม่ให้เกรด, อันดับเทรนด์ของ ⑪)"""
    catalog = load_catalog(beauty_only=False)
    return {"urls": product_url_index(catalog), "l2": product_l2_index(catalog), "market_tops": load_market_tops_of_run(),
            "no_close": load_no_close_of_run(),   # 🆕 (2026-10-28) เทรนด์ที่ไม่ให้เกรด
            "top_rank": load_trend_top_rank()}   # อันดับเทรนด์ปัจจุบันของ ⑪ (รายงานใช้เลขนี้) - แสดงใน Excel ให้ตรงกัน ไม่แก้ JSON


def write_excel_from_data(path, data, excel):
    """ไฟล์ ⑬ ของแบรนด์ (อ่านแล้ว) -> สร้าง Excel คู่กันใหม่ (ไม่คำนวณใหม่ ไม่เรียก API ไม่แก้ JSON) - 🆕 (2026-11-18) รวมเทรนด์นอกรายงาน (below_line) ถ้ามี"""
    top_rank = excel["top_rank"]
    coverage = {k: ({**v, "trend_top_rank": top_rank[(v.get("stream"), v.get("trend_name"))]}
                    if (v.get("stream"), v.get("trend_name")) in top_rank else v)
                for k, v in data["coverage"].items()}
    xlsx_path = Path(path).with_suffix(".xlsx")
    n_market = market_size_of_run(xlsx_path)
    save_coverage_excel(xlsx_path, data["brand"], data.get("n_skus"), n_market, coverage, urls=excel["urls"], l2=excel["l2"],
                        market_tops=excel["market_tops"], trend_set=set(top_rank) or None, no_close=excel["no_close"],
                        below_line=data.get("below_line") if below_line_enabled() else None)
    extra = [v["trend_name"] for v in data["coverage"].values() if (v.get("stream"), v.get("trend_name")) not in top_rank]
    if top_rank and extra:
        print(f"  ℹ️ {data['brand']}: {len(extra)} เทรนด์ในผล ⑬ ไม่อยู่ในชุดเทรนด์ของรอบนี้ (⑪) - ไม่ใส่ในชีต \"รายเทรนด์\" "
              f"(ยังอยู่ในชีตอื่น): {', '.join(extra)}")
    print(f"✅ {data['brand']}: สร้าง Excel ใหม่ (ตลาด {n_market} SKU) -> {xlsx_path.name}")


def run_tiers_only(wanted_brands):
    """🆕 (2026-10-05) เติม price_tiers ลงไฟล์ ⑬ ที่มีอยู่แล้ว (ไม่เรียก LLM ไม่แตะเหตุผล/อันดับเดิม) - ต้องใช้ API ฝั่ง embedding
    เทรนด์เท่านั้น (ฝั่งสินค้าใช้ checkpoint) wanted_brands ว่าง = ทุกแบรนด์ที่มีไฟล์ในรอบนั้น"""
    paths = coverage_paths(wanted_brands)

    df, all_idx, _, all_vecs = load_market()
    market_rows = build_market_rows(df, all_idx)
    trend_vectors, _, _, _ = embed_trend_profiles(load_real_trend_profiles())
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        brand, n_added = data["brand"], 0
        for key, entry in data["coverage"].items():
            if key not in trend_vectors:
                print(f"  ⚠️ {brand}: เทรนด์ '{key}' ไม่อยู่ในผล ⑪ ปัจจุบัน - ข้าม (ไม่เติม price_tiers)")
                continue
            entry["price_tiers"] = compute_price_tiers(trend_similarities(all_vecs, trend_vectors[key]), market_rows, brand)
            n_added += 1
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ {brand}: เติม price_tiers {n_added}/{len(data['coverage'])} เทรนด์ -> {path.name}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="⑬ Brand Coverage (โหมด 1)")
    parser.add_argument("--tiers-only", action="store_true",
                        help="เติม price_tiers (เทรนด์ -> หมวด -> ระดับราคา สำหรับรายงาน ⑱) ลงไฟล์ ⑬ ที่มีอยู่แล้ว - ไม่เรียก LLM")
    parser.add_argument("--excel-only", action="store_true",
                        help="สร้าง Excel ของไฟล์ ⑬ ที่มีอยู่แล้วใหม่ (เพิ่มคอลัมน์ลิงก์สินค้า) - ไม่คำนวณใหม่ ไม่เรียก API")
    parser.add_argument("--category-fit-only", action="store_true",
                        help="🆕 เติม category_fit (เทรนด์ -> หมวด -> ช่วงราคาตลาด -> สินค้า สำหรับเกรดใน ⑰/⑱) ลงไฟล์ ⑬ ที่มีอยู่แล้ว")
    parser.add_argument("--l2-reasons-only", action="store_true",
                        help="🆕 (2026-10-21) ให้ LLM เขียนเหตุผลจับคู่ของสินค้าที่ให้เกรดแบบเทียบในหมวด L2 อย่างเดียว (เฉพาะชิ้นที่ยังไม่มีเหตุผล) เก็บที่ l2_reasons ในไฟล์ ⑬")
    parser.add_argument("--no-llm", action="store_true",
                        help="ใช้กับ --category-fit-only: ไม่ให้ LLM เขียนเหตุผลของสินค้าที่ยังไม่มี (เว้นว่าง)")
    parser.add_argument("--below-line-only", action="store_true",
                        help="🆕 (2026-11-18) เติมเทรนด์ที่ไม่อยู่ในรายงาน (ผล ⑫b below_line_trends.py) ลงไฟล์ ⑬ ที่มีอยู่แล้ว แล้วสร้าง Excel ใหม่ - "
                             "ไม่แตะผลของเทรนด์ในรายงาน; LLM เฉพาะเหตุผลสินค้า top 5 ของแบรนด์ที่ยังไม่มี")
    parser.add_argument("--brand", action="append", default=[],
                        help="ใช้กับ --tiers-only / --excel-only / --category-fit-only / --below-line-only: แบรนด์ที่จะทำ (ซ้ำได้)")
    cli = parser.parse_args()
    if cli.below_line_only:
        run_below_line_only(cli.brand)
        sys.exit(0)
    if cli.category_fit_only:
        run_category_fit_only(cli.brand, use_llm=not cli.no_llm)
        sys.exit(0)
    if cli.l2_reasons_only:
        run_l2_reasons_only(cli.brand, use_llm=not cli.no_llm)
        sys.exit(0)
    if cli.tiers_only:
        run_tiers_only(cli.brand)
        sys.exit(0)
    if cli.excel_only:
        run_excel_only(cli.brand)
        sys.exit(0)

    print("=" * 70)
    print("Phase 3 ⑬ (โหมด 1) — Brand Coverage: แบรนด์บน Konvy vs Top N เทรนด์ของรอบนี้ (จาก ⑪)")
    print("=" * 70)

    df, all_idx, pos_of_idx, all_vecs = load_market()

    brand_wanted, _ = prompt_run_config(default_topic="Eucerin", default_years=3, ask_years=False)
    # prompt_run_config ถามแบบ "หัวข้อ" ทั่วไป - ใช้ค่าที่ได้เป็นชื่อแบรนด์ตรงๆ (ไม่เกี่ยวกับปี)
    brand = resolve_brand(df, brand_wanted)
    if brand is None:
        print(f"❌ ไม่เจอแบรนด์ '{brand_wanted}' บน Konvy เลย (ดูรายชื่อใกล้เคียงด้านบน) - ลองใหม่")
        sys.exit(1)

    brand_idx = df.index[df["brand"] == brand].tolist()
    print(f"✅ พบแบรนด์ '{brand}': {len(brand_idx)} SKU")

    trend_vectors, trend_names, trend_streams, trend_profile_by_key = embed_trend_profiles(load_real_trend_profiles())

    rank_lookup = load_trend_overall_rank()  # 🆕 (2026-09-15) อันดับรวมเทรนด์จาก ⑥ ถ้ามี
    top_rank_lookup = load_trend_top_rank()  # 🆕 (2026-09-16) อันดับภายใน Top N (1..N) จาก ⑪ - ใช้แสดงผล

    print(f"\nกำลังคำนวณ cosine similarity เต็มตลาด ({len(df)} SKU) ต่อเทรนด์ (deterministic, ไม่ยิง API)... "
          f"แล้วให้เหตุผลรายชิ้น (LLM) กับสินค้า {brand} สูงสุด {BRAND_TOP_K} อันดับแรกของแต่ละเทรนด์ "
          f"(~{len(trend_vectors) * min(BRAND_TOP_K, max(len(brand_idx), 1))} เรียก)...")
    tier_recs, tier_key, _ = market_tiers(df)     # 🆕 (2026-10-12) ช่วงราคาตาม config/market_tiers.json
    market_rows = build_market_rows(df, all_idx, tier_recs)  # price_tiers ต่อเทรนด์ (2026-10-05)
    brand_rows = brand_rows_by_name(df, brand)    # category_fit: เหตุผลของสินค้าที่ดีที่สุดต่อหมวด (2026-10-07)

    grading_cfg = fit_grading()
    sims_by_key = {key: trend_similarities(all_vecs, tvec) for key, tvec in trend_vectors.items()}
    decisions = decide_main_categories(sims_by_key, market_rows, trend_profile_by_key)   # 🆕 (2026-10-08) หมวดหลักที่ LLM เลือก
    # 🆕 (2026-10-19) เหตุผลที่เคยเขียนไว้ในไฟล์เดิมของแบรนด์นี้ (สำรองไฟล์เดิมก่อนรันซ้ำ) - ใช้ซ้ำ เรียก LLM เฉพาะเทรนด์/สินค้าใหม่
    previous_reasons = load_previous_reasons(OUTPUTS / f"phase3_brand_coverage_{brand.replace(' ', '_')}.json")
    n_reused = 0

    market = {"df": df, "all_idx": all_idx, "pos_of_idx": pos_of_idx, "market_rows": market_rows, "tier_key": tier_key}
    coverage_report = {}
    for n_done, key in enumerate(trend_vectors, start=1):
        reuse = previous_reasons.get(key, {})
        ident = {
            "trend_name": trend_names[key],
            "stream": trend_streams[key],
            # 🆕 (2026-09-15) อันดับรวมของเทรนด์นี้ข้ามทุกสาย (จาก ⑥) - None ถ้า ⑥ ยังไม่เคยรัน หรือ
            # รันกับข้อมูลคนละชุด (ชื่อเทรนด์ไม่ตรงกัน) ดู load_trend_overall_rank() docstring
            "trend_overall_rank": rank_lookup.get((trend_streams[key], trend_names[key])),
            # 🆕 (2026-09-16) อันดับภายในชุด Top N (1..N) ที่ใช้แสดงผล - None ถ้าผล ⑪ เป็นรอบเก่า ดู load_trend_top_rank()
            "trend_top_rank": top_rank_lookup.get((trend_streams[key], trend_names[key])),
        }
        entry, n_r, n_fit_llm = brand_trend_entry(ident, sims_by_key[key], market, brand, brand_idx, trend_profile_by_key[key],
                                                  decisions[key], brand_rows, reuse, grading_cfg)
        n_reused += n_r
        print(f"  [{n_done}/{len(trend_vectors)}] {trend_names[key]} - อธิบาย {len(entry['brand_top_matches'])} ชิ้น"
              + (f" (ใช้เหตุผลเดิม {n_r})" if reuse else "")
              + (f" + สินค้าที่ดีที่สุดต่อหมวด {n_fit_llm} ชิ้น" if n_fit_llm else ""))
        coverage_report[key] = entry

    # 🆕 (2026-11-18) เทรนด์ที่ไม่อยู่ในรายงาน (⑫b) - เก็บแยกคีย์ "below_line" (รายงาน ⑰ / ⑳ อ่านแค่ "coverage") ใช้ใน Excel เท่านั้น
    below_ctx = below_line_context(market, all_vecs)
    below_line = None
    if below_ctx:
        print(f"\nเทรนด์ที่ไม่อยู่ในรายงาน (Excel เท่านั้น): จับคู่ได้ {len(below_ctx['profiles'])}/{len(below_ctx['trends'])} เทรนด์")
        below_cov, _ = below_line_coverage(below_ctx, market, brand, brand_idx, brand_rows, previous_reasons, grading_cfg)
        below_line = below_line_block(below_ctx, below_cov)

    out_path = OUTPUTS / f"phase3_brand_coverage_{brand.replace(' ', '_')}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "_note": "⑬ โหมด 1 - แบรนด์บน Konvy vs Top N เทรนด์ของรอบนี้ (embedding เดิมจาก ⑫ ทั้งหมด ไม่ยิง"
                    " API สินค้าเพิ่ม)",
            "brand": brand, "n_skus": len(brand_idx), "coverage": coverage_report,
            **({"below_line": below_line} if below_line else {}),
        }, f, ensure_ascii=False, indent=2)

    # 🆕 (2026-09-16) ไฟล์ Excel คู่กับ JSON (ชื่อเดียวกัน คนละนามสกุล) - ข้อมูลชุดเดียวกัน ดู save_coverage_excel()
    xlsx_path = out_path.with_suffix(".xlsx")
    no_close = load_no_close_of_run()   # 🆕 (2026-10-28) เทรนด์ที่ไม่ให้เกรด (ไม่มีสินค้าที่ใกล้พอ) - ดู common/match_quality.py
    if no_close:
        print(f"  ℹ️ เทรนด์ที่ไม่ให้เกรด (ไม่มีสินค้าที่ใกล้พอ): {', '.join(t for _, t in no_close)}")
    save_coverage_excel(xlsx_path, brand, len(brand_idx), len(all_idx), coverage_report, urls=product_url_index(df),
                        l2=product_l2_index(df), no_close=no_close, below_line=below_line)

    report_path = OUTPUTS / "phase4_master_trend_report.md"
    if append_brand_section_to_report(report_path, brand, len(brand_idx), len(all_idx), coverage_report, no_close):
        print(f"✅ ต่อท้ายอันดับ {brand} เข้า {report_path.name} แล้ว")
    else:
        print(f"  ⏭️  ไม่เจอ {report_path.name} ในรอบนี้ - ข้ามการต่อท้ายรายงาน (ไฟล์ ⑬ แยกยังเซฟไว้ปกติ)")

    print("\n" + "=" * 70)
    print(f"ผล Brand Coverage: {brand} ({len(brand_idx)} SKU) เทียบ {len(coverage_report)} เทรนด์")
    print("=" * 70)
    for key, r in sorted(coverage_report.items(), key=lambda kv: kv[1]["brand_best_score"] or -1, reverse=True):
        rank_str = f" (อันดับเทรนด์ #{display_trend_rank(r)})" if display_trend_rank(r) is not None else ""
        print(f"\n🎯 [{r['stream']}] {r['trend_name']}{rank_str}  -> {r['tier']}")
        if r["brand_best_product"]:
            print(f"   {brand} ดีที่สุด: {r['brand_best_product']} (score={r['brand_best_score']}, "
                  f"อันดับ {r['brand_best_rank_vs_market']}/{len(all_idx)} ของทั้งตลาด "
                  f"~{r['brand_best_percentile_vs_market']}th percentile)")
            if r.get("match_reason"):
                print(f"   เหตุผล: {r['match_reason']}")
        else:
            print(f"   {brand}: ไม่มี SKU ไหนใกล้เคียงเลย")
        print(f"   ตลาดดีที่สุด (ทุกแบรนด์): {r['market_best_product']} (score={r['market_best_score']})")

    if below_line:
        print(f"\nℹ️ Excel มีเทรนด์ที่ไม่อยู่ในรายงานด้วย {len(below_line['trends'])} เทรนด์ (จับคู่ได้ {len(below_line['coverage'])})")
    print(f"\n✅ Saved -> {out_path}")
    print(f"✅ Saved (Excel) -> {xlsx_path}")
