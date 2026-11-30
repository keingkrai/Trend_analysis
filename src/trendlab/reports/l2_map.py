# -*- coding: utf-8 -*-
"""
⑯/⑰ แผนที่ตลาดระดับหมวด L2 (ฝั่งรายงาน) — อ่าน phase3_l2_market_map.json.gz ของรอบ (⑫ เขียน - src/trendlab/supply/l2_market_map.py)
แล้วจัดอันดับ "ความใกล้เทรนด์" โดยใช้หมวดระดับ 2 อย่างเดียวเป็นกลุ่มเทียบ (🆕 2026-10-21 เจ้าของงานสั่ง):
  อันดับความใกล้เทรนด์ในหมวด -> 4 ระดับตามเกณฑ์ % เดียวกับ ⑰ (config/brand_report.json > fit_top_pct: top 1/5/20% ของหมวด)
🆕 (2026-10-27) ตัดยอดขาย Konvy ออกทั้งหมด -> ⑯ เหลือแถวเดียว 4 ช่อง; 🆕 (2026-10-29) เกรดของ ⑰ เป็นกล่อง 2x2 ความคล้าย x ยอดขายกลับมา
🆕 (2026-11-03) ⑯ หน้าสินค้ารายเทรนด์ = ตาราง 4 แถวความคล้าย (แกน y) x 3 คอลัมน์ยอดขาย (แกน x: ขายดี top 20% / ทั่วไป / ขายน้อย low 20%) ช่องละสินค้า
ที่ใกล้เทรนด์ที่สุด สีช่อง = เกรดตามกฎ 2x2 ของ ⑰ (โค้ดก่อนเปลี่ยนอยู่ใน output/scratch/backups/l2_sales_grid_20261103)
⑯ ใช้ l2_grid() ⑰ ใช้ brand_tier() (สินค้าของแบรนด์ในหมวดเป็น "กลุ่ม" เดียว)
ฟังก์ชันล้วน อ่านไฟล์ได้อย่างเดียว ไม่เรียก API - เส้นตัดอยู่ที่ config จึงปรับได้โดยไม่รัน ⑫ ใหม่
"""
import gzip
from trendlab.core import artifacts  # noqa: E402
import json
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT  # noqa: E402

from trendlab.reports.brand_data import DEFAULT_CONFIG, FIT_LEVELS, GRID_LEVELS, fit_level, load_config, rank_cut, rank_cuts, sales_view

MAP_FILE = artifacts.L2_MARKET_MAP
SALES_FIELDS = ("sales_pct", "sales_basis", "soldout", "zero", "sold", "reviews", "retailer")   # ฟิลด์ยอดขายของสินค้าในแผนที่ ⑫
CONFIG_FILE = PROJECT_ROOT / "config" / "brand_report.json"
SALES_STATES = ("high", "mid", "low")    # คอลัมน์ของตารางหน้าสินค้า ⑯ ซ้าย -> ขวา: ขายดี / ทั่วไป / ขายน้อย


def load_map(run_dir, name=MAP_FILE):
    """ไฟล์แผนที่ของรอบ -> dict หรือ None (ไม่มีไฟล์ = รอบที่ยังไม่ได้รัน ⑫ --l2-map-only)
    🆕 (2026-11-18) name = ไฟล์แผนที่อื่นในโฟลเดอร์รอบ (เช่น ของเทรนด์ใต้ค่ากลางตลาดที่ ⑫b เขียนให้ Excel ⑬)"""
    path = Path(run_dir) / name
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def category_products(data, key, trend_name=None):
    """แผนที่ + คีย์เทรนด์ -> (หมวด, [สินค้าเรียงจากใกล้เทรนด์ที่สุด]) หรือ (None, []) ถ้าเทรนด์นี้ไม่มีในไฟล์
    สินค้า = {"brand", "product_name", "sale_price_thb", "size", "unit_label", "rank" (ในหมวด เริ่ม 1)} + 🆕 (2026-10-29) ยอดขายในหมวดจากแผนที่:
    "sales_pct" (เปอร์เซ็นไทล์ในหมวด 0-1, 1 = ขายดีที่สุด / None = ไม่มีข้อมูล), "sales_basis" ("sales" | "reviews" | "none"), "soldout",
    "zero", "sold", "reviews" - แผนที่รอบเก่าที่ไม่มีคอลัมน์เหล่านี้ = None ทั้งหมด (ไม่มีข้อมูลยอดขาย)"""
    entry = (data or {}).get("trends", {}).get(key)
    if entry is None and trend_name:
        entry = next((e for e in data.get("trends", {}).values() if e.get("trend_name") == trend_name), None)
    if not entry:
        return None, []
    col = {name: i for i, name in enumerate(data["columns"])}
    products = []
    for rank, i in enumerate(entry["order"], 1):
        r = data["products"][i]
        sales = {k: (r[col[k]] if k in col else None) for k in SALES_FIELDS}
        products.append({"brand": r[col["brand"]], "product_name": r[col["product_name"]], "sale_price_thb": r[col["sale_price_thb"]],
                         "size": r[col["size"]], "unit_label": r[col["unit_label"]], "rank": rank, **sales})
    return entry.get("category"), products


def sales_band(p, rule):
    """ยอดขายของสินค้า (sales_pct = เปอร์เซ็นไทล์ในหมวด 0-1, 1 = ขายดีที่สุด) -> "high" (top sales_top_pct%) / "low" (low sales_low_pct%) / "mid" (ที่เหลือ)
    หรือ None เมื่อไม่มีข้อมูลยอดขาย; ซ้อนกัน (ตั้งค่าแปลก) = high ก่อน"""
    state = sales_view(p, rule)["state"]
    if state == "unknown":
        return None
    if state == "high":
        return "high"
    return "low" if p["sales_pct"] * 100 <= rule["sales_low_pct"] + 1e-9 else "mid"


def l2_grid(products, cfg=None, make_product=None, brand=None):
    """🆕 (2026-11-03, เจ้าของงานสั่ง) สินค้าของหมวด (category_products) -> ตาราง 4 แถว x 3 คอลัมน์:
    แถว (แกน y) = ความคล้ายเทรนด์ในหมวด 4 ช่วง (fit_top_pct: top 1 / 5 / 20% / ที่เหลือ) - ไม่ใช้ชื่อเกรดเป็นหัวแถว เพราะเกรดคือผลของการไขว้สองแกน
    คอลัมน์ (แกน x) = ยอดขายในหมวด 3 ช่วง (fit_sales: ขายดี = top sales_top_pct% / ทั่วไป / ขายน้อย = low sales_low_pct%)
    ช่อง = สินค้าที่ใกล้เทรนด์ที่สุดในช่อง + "grade" = เกรดตามกฎ 2x2 ของ ⑰ (แถวคล้าย = ช่วงที่อยู่ใน top similar_top_pct% ทั้งช่วง x ขายดี)
    {"n", "cuts" (fit_top_pct), "sales" {"high_pct", "low_pct", "mid_pct", "similar_pct"}, "n_no_sales" (ไม่แสดงในตาราง),
     "rows": [{"level", "similar", "cells": [{"state" high|mid|low, "grade", "product", "brand_n", "brand_product"}]}],
     "take": {"n_close", "close_pct", "close_high", "close_low"}, "brand": {"n", "n_no_sales", "boxes"} | None}   (เปอร์เซ็นต์เป็นจำนวนเต็ม)
    สินค้าไม่มีข้อมูลยอดขายไม่เข้าตาราง (ไม่เดา) make_product(dict) -> dict ของสินค้าสำหรับเทมเพลต (report_data._product เติมรูป/ชื่อเต็ม)
    🆕 (2026-11-03) brand = ชื่อแบรนด์ลูกค้า (⑰): ช่องมีสินค้าของแบรนด์ตามความคล้ายx ยอดขายด้วย - "brand_n" จำนวนชิ้นของแบรนด์ในช่อง,
    "brand_product" = ชิ้นของแบรนด์ที่ใกล้เทรนด์ที่สุดในช่อง (ไม่มี = None; ช่องนั้นหน้าเทมเพลตแสดง "product" ของตลาดแทน) - ไม่ส่ง brand = ไม่มีทั้งสองช่อง"""
    cfg = cfg or load_config(CONFIG_FILE)
    top_pct = cfg["fit_top_pct"]
    rule = {**DEFAULT_CONFIG["fit_sales"], **cfg.get("fit_sales", {}), "sales_low_pct": cfg.get("sales_low_pct", DEFAULT_CONFIG["sales_low_pct"])}
    n = len(products)
    cuts = rank_cuts(n, top_pct) if n else {}
    similar_cut = rank_cut(n, rule["similar_top_pct"]) if n else 0
    # แถวคล้าย = ทั้งช่วงอยู่ใน top similar_top_pct% (อันดับสุดท้ายของช่วง <= เส้นตัด) - ช่วง "ที่เหลือ" ไม่มีเส้นตัดจึงไม่ใช่
    similar_rows = {lv: bool(n) and lv != FIT_LEVELS[-1] and cuts[lv] <= similar_cut for lv in FIT_LEVELS}
    cells = {(lv, st): {"state": st, "grade": GRID_LEVELS[(similar_rows[lv], st == "high")], "product": None,
                        **({"brand_n": 0, "brand_product": None} if brand else {})}
             for lv in FIT_LEVELS for st in SALES_STATES}

    def item(p, lv, band, grade):
        base = {k: p[k] for k in ("brand", "product_name", "sale_price_thb", "size", "unit_label")}
        out = make_product({**base, "category": ""}) if make_product else dict(base)
        sv = sales_view(p, rule)
        out.update(rank=p["rank"], level=lv, state=band, grade=grade, sales={**sv, "bottom_pct": max(1, int(round(p["sales_pct"] * 100)))})
        return out

    n_no_sales = n_close = close_high = close_low = n_brand = n_brand_no_sales = 0
    for p in products:
        band = sales_band(p, rule)
        mine = bool(brand) and p["brand"] == brand
        if p["rank"] <= similar_cut:
            n_close += 1
            close_high += band == "high"
            close_low += band == "low"
        if band is None:
            n_no_sales += 1
            n_brand_no_sales += mine
            continue
        lv = fit_level(p["rank"], cuts)
        c = cells[(lv, band)]
        if c["product"] is None:   # สินค้าเรียงจากใกล้เทรนด์ที่สุด - ชิ้นแรกของช่องคือตัวแทนของช่อง
            c["product"] = item(p, lv, band, c["grade"])
        if mine:
            n_brand += 1
            c["brand_n"] += 1
            if c["brand_product"] is None:
                c["brand_product"] = item(p, lv, band, c["grade"])
    out = {"n": n, "cuts": dict(top_pct), "n_no_sales": n_no_sales,
           "sales": {"high_pct": rule["sales_top_pct"], "low_pct": rule["sales_low_pct"],
                     "mid_pct": max(0, 100 - rule["sales_top_pct"] - rule["sales_low_pct"]), "similar_pct": rule["similar_top_pct"]},
           "rows": [{"level": lv, "similar": similar_rows[lv], "cells": [cells[(lv, st)] for st in SALES_STATES]} for lv in FIT_LEVELS],
           "take": {"n_close": n_close, "close_pct": rule["similar_top_pct"], "close_high": close_high, "close_low": close_low},
           "brand": None}
    if brand:
        out["brand"] = {"n": n_brand, "n_no_sales": n_brand_no_sales, "boxes": sum(1 for c in cells.values() if c["brand_n"])}
    return out


def grid_products(grid):
    """ตารางจาก l2_grid -> สินค้าทุกชิ้นที่แสดง (ตลาด + ของแบรนด์) ให้โค้ดโหลดรูป/แปลงชื่อวนทีเดียว"""
    out = []
    for r in (grid or {}).get("rows") or []:
        for c in r["cells"]:
            out += [x for x in (c.get("product"), c.get("brand_product")) if x]
    return out


def brand_tier(products, brand):
    """สินค้าของหมวด + ชื่อแบรนด์ -> "กลุ่ม" หน้าตาเดียวกับ tiers[] ของ ⑬ category_fit ที่ brand_data.best_in_tier ใช้:
    {"n_total" (สินค้าทั้งหมวด), "n_brand", "top": [], "brand_products": [สินค้าของแบรนด์ทุกชิ้น + rank_in_tier = อันดับในหมวด]} - ไม่มีสินค้าของแบรนด์ = None"""
    mine = [{"brand": p["brand"], "product_name": p["product_name"], "sale_price_thb": p["sale_price_thb"], "size": p["size"],
             "unit_label": p["unit_label"], "rank_in_tier": p["rank"], "rank_in_market": None,
             **{k: p.get(k) for k in SALES_FIELDS}}
            for p in products if p["brand"] == brand]
    return {"n_total": len(products), "n_brand": len(mine), "top": [], "brand_products": mine} if mine else None


def l2_category_fit(fit, products, brand, reasons=None):
    """🆕 (2026-10-21) category_fit ของ ⑬ (เทรนด์ -> หมวด -> ช่วงราคา -> สินค้า) -> แบบหมวด L2 อย่างเดียว (เจ้าของงานสั่งให้เกรดทั้ง ⑰ และ Excel ของ ⑬ เทียบในหมวด
    ไม่แยกช่วงราคา): แต่ละหมวดมี "ช่วงราคา" เดียว label "all" = ทั้งหมวด -> ฟังก์ชันเกรดเดิมทุกตัว (brand_data.best_in_category / grade_product / trend_categories
    และ Excel ของ ⑬) ใช้ต่อได้โดยไม่แก้: n_total = สินค้าทั้งหมวด, top = 5 อันดับแรกของหมวด, brand_products = สินค้าของแบรนด์ทุกชิ้นในหมวด
    (rank_in_tier = อันดับในหมวด) - ช่องอื่น (similarity / ขนาด / ฿ต่อหน่วย / อันดับทั้งตลาด / เหตุผลจับคู่) ยืมจากสินค้า
    ชิ้นเดียวกันใน category_fit เดิม (top 5 ของหมวดและสินค้าของแบรนด์ทุกชิ้นอยู่ในรายการของช่วงราคาใดช่วงหนึ่งเสมอ) ผลมีธง "group_basis": "l2"
    products = category_products() ของเทรนด์นั้น; ไม่แตะ fit เดิม"""
    categories = []
    for c in fit.get("categories") or []:
        look = {}
        for m in [c.get("brand_best") or {}] + [x for t in c.get("tiers") or [] for x in (t.get("brand_products") or []) + (t.get("top") or [])]:
            if m.get("product_name"):
                look.setdefault((m.get("brand"), m["product_name"]), m)

        def merged(p, look=look):
            base = dict(look.get((p["brand"], p["product_name"])) or {"brand": p["brand"], "product_name": p["product_name"],
                                                                     "sale_price_thb": p["sale_price_thb"], "similarity": None})
            for k in ("n_tier", "tier", "price_from", "price_to"):   # ช่องของ brand_best ระดับหมวดเดิม (ไม่ใช่ของสินค้า)
                base.pop(k, None)
            base.update(rank_in_tier=p["rank"], **{k: p.get(k) for k in SALES_FIELDS})   # 🆕 (2026-10-29) ยอดขายในหมวด (เกรด 2x2)
            if not base.get("match_reason") and (reasons or {}).get(p["product_name"]):   # เหตุผลที่ ⑬ --l2-reasons-only เขียนให้สินค้าที่ให้เกรดแบบหมวด L2
                base["match_reason"] = reasons[p["product_name"]]
            return base

        n = len(products)
        mine = [merged(p) for p in products if p["brand"] == brand]
        tier = {"label": "all", "price_from": None, "price_to": None, "n_total": n, "n_brand": len(mine),
                "top": [merged(p) for p in products[:5]], "brand_products": mine, "brand_best": mine[0] if mine else None}
        categories.append({"category": c["category"], "n_total": n, "n_brand": len(mine), "tiers": [tier] if n else [],
                           "brand_best": {**mine[0], "n_tier": n, "tier": "all", "price_from": None, "price_to": None} if mine else None})
    return {**fit, "categories": categories, "group_basis": "l2"}


def l2_coverage(coverage, l2_data):
    """ผล ⑬ ของ 1 แบรนด์ (dict จากไฟล์ phase3_brand_coverage_<แบรนด์>.json) -> สำเนาที่ category_fit ของทุกเทรนด์เป็นแบบหมวด L2 อย่างเดียว (l2_category_fit)
    เทรนด์ที่ไม่มีในแผนที่ / หมวดไม่ตรงกับหมวดหลักของ ⑬ คง category_fit เดิมไว้ (รายชื่ออยู่ใน "_l2_skipped" ให้ผู้เรียกเตือน) - ไม่แตะ coverage เดิม
    ไม่มีแผนที่ (None) = คืนของเดิม"""
    if not l2_data:
        return coverage
    brand = coverage.get("brand") or ""
    out, skipped = {}, []
    for key, c in (coverage.get("coverage") or {}).items():
        fit = c.get("category_fit")
        if fit and fit.get("categories"):
            cat, products = category_products(l2_data, key, c.get("trend_name"))
            if products and cat == fit.get("main_category"):
                c = {**c, "category_fit": l2_category_fit(fit, products, brand, c.get("l2_reasons"))}
            else:
                skipped.append(c.get("trend_name") or key)
        out[key] = c
    return {**coverage, "coverage": out, "_l2_skipped": skipped}
