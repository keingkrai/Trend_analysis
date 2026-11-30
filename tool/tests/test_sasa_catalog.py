# -*- coding: utf-8 -*-
"""
เทสร้าน Sasa บน Shopee (2026-11-11): กฎเลือกแบรนด์, ตัวแปลง sasa.csv, และการรวมร้านที่ 3 เข้าตลาด (add_sasa / add_store)
ไม่เรียก API
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

TOOL_DIR = Path(__file__).resolve().parent.parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))

from product import build_boots_catalog as bb  # noqa: E402
from product import build_market_catalog as bm  # noqa: E402
from product import build_sasa_catalog as bs  # noqa: E402


def _raw(rows):
    base = {"product_name": "Acme Serum (30ml)", "product_name_clean": "Acme Serum", "raw_brand_name": "Acme", "brand_name": "Acme", "sale_price": "฿100",
            "product_id": 11.0, "image_url": "http://x/i.jpg", "Industry": "Beauty and Personal Care", "Category": "Skin Care",
            "Sub_category": "Facial Care", "Segment": "Serum", "Product_Type": "Serum", "Key_Benefits": "a", "Primary_Use_Case": "b",
            "Product_Insights": "c", "Ingredient_Functions": "d", "sold_count": 5, "product_size": 30.0, "size_unit": "ml", "stock": None,
            "product_pieces": 1.0, "raw_product_size": None, "product_url": "http://x/p", "source_platform": "Shopee"}
    return pd.DataFrame([{**base, "product_id": 100.0 + i, **r} for i, r in enumerate(rows)])


@pytest.mark.parametrize("raw,name,want", [
    ("Lancome(ลังโคม）", "Lancome", "Lancome"),        # raw สกปรก -> เชื่อ brand_name ที่ทำความสะอาดแล้ว (ต่างจาก Boots)
    ("L'Oreal", "L'Oreal Paris", "L'Oreal Paris"),
    (None, "Kate", "Kate"),                           # raw ว่าง (26% ของไฟล์)
    ("Sasatinnie", None, "Sasatinnie"),               # brand_name ว่าง -> raw
    ("Sasatinnie", "Sasatinnie", "Sasatinnie"),       # แบรนด์ของร้านเอง ไม่ใช่ชื่อร้าน
    (None, None, None),
    ("", " ", None),
])
def test_pick_brand(raw, name, want):
    assert bs.pick_brand(raw, name) == want


def test_conversion_is_sasa_keeps_blank_stock_as_available_and_drops_rows_without_brand():
    raw = _raw([{"stock": None}, {"stock": 7.0}, {"raw_brand_name": None, "brand_name": None}])
    out = bs.to_catalog_frame(raw)
    assert len(out) == 2 and out["in_stock"].all()
    assert out["retailer"].eq("Sasa").all()
    assert out.loc[0, "sale_price_thb"] == 100.0 and out.loc[0, "product_id"] == "100"


def test_boots_converter_is_unchanged_by_the_shared_parameters():
    out = bb.to_catalog_frame(_raw([{"raw_brand_name": "Boots", "brand_name": "Seventeen"}]))
    assert out["retailer"].eq("Boots").all() and out.loc[0, "brand"] == "Seventeen"


def test_conversion_reports_missing_columns_with_the_store_name():
    with pytest.raises(KeyError, match="Sasa"):
        bs.to_catalog_frame(_raw([{}]).drop(columns=["product_name_clean"]))


def _market(rows, retailer="Konvy"):
    base = {"brand": "Acme", "product_name": "Acme Serum 30ml", "product_name_clean": "Acme Serum", "size_std": 30.0, "unit_std": "ml", "size_flag": "ok",
            "sale_price_thb": 100.0, "Industry": "Beauty and Personal Care", "retailer": retailer, "product_id": "1", "stock": 5, "sold_count": 9}
    return pd.DataFrame([{**base, "product_id": str(i + 1), **r} for i, r in enumerate(rows)])


def _sasa(rows):
    base = {"brand": "ACME", "product_name": "ACME Serum (30ml)", "product_name_clean": "Acme Serum", "size_std": 30.0, "unit_std": "ml", "size_flag": "ok",
            "sale_price_thb": 160.0, "Industry": "Beauty and Personal Care", "product_id": "900", "stock": None, "sold_count": 0, "is_lens": False,
            "product_url": "http://s/p"}
    return pd.DataFrame([{**base, "product_id": str(900 + i), **r} for i, r in enumerate(rows)])


def test_add_sasa_merges_into_konvy_row_and_uses_sasa_columns():
    k = _market([{}])
    s = _sasa([{}, {"product_name": "ACME Cream (50g)", "product_name_clean": "Acme Cream", "size_std": 50.0, "unit_std": "g"}])
    merged, pairs, summary = bm.add_sasa(k, s, aliases={})
    assert merged["retailer"].tolist() == ["Konvy", "Sasa"] and merged.loc[0, "also_on"] == "Sasa"
    assert merged.loc[0, "sasa_price"] == 160.0 and merged.loc[0, "sasa_url"] == "http://s/p" and merged.loc[0, "sasa_product_id"] == "900"
    assert "boots_price" not in merged.columns
    assert summary["sasa_duplicates_merged"] == 1 and summary["sasa_rows_out"] == 1 and summary["konvy_rows_also_on_sasa"] == 1
    # หัวชื่อถูกสะกดตามแบรนด์ของตลาด (ACME -> Acme) ก่อนเทียบ
    assert pairs.loc[0, "store"] == "Sasa" and pairs.loc[0, "base_store"] == "Konvy" and pairs.loc[0, "sasa_name"] == "Acme Serum (30ml)"


def test_add_sasa_after_boots_keeps_both_names_in_also_on_and_can_match_a_boots_row():
    k = _market([{}, {"product_name": "Zeta Gel 20g", "product_name_clean": "Zeta Gel", "brand": "Zeta", "size_std": 20.0, "unit_std": "g"}])
    boots = pd.DataFrame([{**_sasa([{}]).iloc[0].to_dict(), "product_url": "http://b/p", "product_id": "B1"}])
    merged, _, _ = bm.add_boots(k, boots, aliases={})
    assert merged.loc[0, "also_on"] == "Boots"
    # Sasa has the same Acme serum and a Zeta gel that exists only on Konvy
    s = _sasa([{}, {"brand": "ZETA", "product_name": "Zeta Gel (20g)", "product_name_clean": "Zeta Gel", "size_std": 20.0, "unit_std": "g", "sale_price_thb": 150.0}])
    merged2, pairs, summary = bm.add_sasa(merged, s, aliases={})
    assert len(merged2) == 2 and merged2.loc[0, "also_on"] == "Boots, Sasa" and merged2.loc[1, "also_on"] == "Sasa"
    assert summary["sasa_duplicates_merged"] == 2 and set(pairs["base_store"]) == {"Konvy"}


def test_add_sasa_does_not_filter_on_stock_drops_lenses_and_avoids_id_clash():
    s = _sasa([{"is_lens": True, "product_name_clean": "Lens", "product_name": "Lens"},
               {"product_id": "1", "product_name": "ACME Cream (50g)", "product_name_clean": "Acme Cream", "size_std": 50.0, "stock": None}])
    merged, _, summary = bm.add_sasa(_market([{}]), s, aliases={})
    assert summary["sasa_lens_dropped"] == 1 and len(merged) == 2
    assert merged["product_id"].is_unique and merged.loc[1, "product_id"] == "SASA-1"
