# -*- coding: utf-8 -*-
"""
เทสร้าน Boots บน Shopee (2026-11-05): ตัวแปลง shopee_boots.csv, ชื่อแบรนด์, การเทียบเฉด, การรวมเข้าตลาด และเปอร์เซ็นไทล์ยอดขายแยกร้าน
ไม่เรียก API; เทสไฟล์จริงข้ามถ้าไม่มี shopee_boots.csv / boots_product.csv
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

TOOL_DIR = Path(__file__).resolve().parent.parent
for p in (TOOL_DIR, TOOL_DIR / "phase3_supply_layer"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from product import build_boots_catalog as bb  # noqa: E402
from product import build_market_catalog as bm  # noqa: E402
from sales_level import market_sales  # noqa: E402


def _raw(rows):
    base = {"product_name": "Thing 30ml สินค้า", "product_name_clean": "Thing", "raw_brand_name": "Acme", "brand_name": "Acme", "sale_price": "฿100",
            "product_id": 11.0, "image_url": "http://x/i.jpg", "Industry": "Beauty and Personal Care", "Category": "Skin Care",
            "Sub_category": "Facial Care", "Segment": "Serum", "Product_Type": "Serum", "Key_Benefits": "a", "Primary_Use_Case": "b",
            "Product_Insights": "c", "Ingredient_Functions": "d", "sold_count": 5, "product_size": 30.0, "size_unit": "ml", "stock": None,
            "product_pieces": 1.0, "raw_product_size": None, "product_url": "http://x/p", "source_platform": "Shopee"}
    return pd.DataFrame([{**base, "product_id": 100.0 + i, **r} for i, r in enumerate(rows)])


# ---------------------------------------------------------------------------
# ชื่อแบรนด์
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,name,want", [
    ("Eucerin", "Yuserin", "Eucerin"),                # brand_name จากชื่อไทยเพี้ยน -> เชื่อ raw
    ("Boots", "Seventeen", "Seventeen"),              # raw ติดชื่อร้าน -> ใช้ brand_name
    ("Boots Vitamin", "BOOTS", "Boots"),              # ทั้งคู่เป็นชื่อร้าน = แบรนด์ Boots เอง
    (None, "BOOTS FLAVOUR", "Boots"),
    (None, "Vaseline", "Vaseline"),
    ("No 7", "NO7", "No7"),
    (None, None, None),
])
def test_pick_brand(raw, name, want):
    assert bb.pick_brand(raw, name) == want


def test_conversion_keeps_blank_stock_as_available_and_drops_rows_without_brand():
    raw = _raw([{"stock": None}, {"stock": 7.0}, {"raw_brand_name": None, "brand_name": None}])
    out = bb.to_catalog_frame(raw)
    assert len(out) == 2 and out["in_stock"].all()
    assert out["retailer"].eq("Boots").all()
    assert out.loc[0, "sale_price_thb"] == 100.0
    assert out.loc[0, "product_id"] == "100"
    assert {"brand", "size_std", "unit_std", "size_flag", "main_image"} <= set(out.columns)


def test_conversion_reports_missing_columns():
    with pytest.raises(KeyError):
        bb.to_catalog_frame(_raw([{}]).drop(columns=["product_name_clean"]))


# ---------------------------------------------------------------------------
# ชื่อที่แสดงในรายงาน
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("clean,brand,want", [
    ("Urissin Dermopure Clinical Amino Foam", "Eucerin", "Eucerin Dermopure Clinical Amino Foam"),   # สะกดเพี้ยนจากชื่อไทย
    ("Serave Invisible Hydrating Fluid", "CeraVe", "CeraVe Invisible Hydrating Fluid"),
    ("Eucerin Sun Serum", "Eucerin", "Eucerin Sun Serum"),                                           # ตรงอยู่แล้ว
    ("EUCERIN Sun Serum", "Eucerin", "EUCERIN Sun Serum"),
    ("Laroche Posay Effaclar Duo", "La Roche Posay", "Laroche Posay Effaclar Duo"),                  # เขียนต่างแต่คีย์เดียวกัน - ห้ามกินคำถัดไป
    ("Lip Tint Oil", "Cathy Doll", "Cathy Doll Lip Tint Oil"),                                       # ไม่มีแบรนด์ในชื่อ = เติมนำหน้า
    (None, "Boots", "Boots"),
])
def test_fix_brand_prefix(clean, brand, want):
    assert bb.fix_brand_prefix(clean, brand) == want


@pytest.mark.parametrize("size,unit,want", [(150.0, "ml", "150ml"), (2.5, "g", "2.5g"), (60.0, "Capsules", "60 Capsules"), (1.0, "pcs", ""), (80.0, "pcs", "80 pcs"), (None, "ml", ""), (0, "g", "")])
def test_size_text(size, unit, want):
    assert bb.size_text(size, unit) == want


def test_display_name_adds_size_and_a_single_shade_code_from_the_original_name():
    assert bb.display_name("Baby Bright 5G 01 มาสคาร่า 5 กรัม", "Baby Bright Mascara", 5.0, "g") == "Baby Bright Mascara 5g #01"
    assert bb.display_name("Tsubaki แชมพู 450 มล.", "Tsubaki Shampoo", 450.0, "ml") == "Tsubaki Shampoo 450ml"
    assert bb.display_name("(เลือกสีเลย!) ลิป 3 กรัม 01 - 10", "Srichand Liquid Lip", 3.0, "g") == "Srichand Liquid Lip 3g"   # รายการเดียวครอบหลายเฉด
    assert bb.display_name("Serum 30ml", "Serum 30ml", 30.0, "ml") == "Serum 30ml"                                             # มีขนาดในชื่อแล้ว


def test_display_name_skips_numbers_outside_colour_cosmetics():
    assert bb.display_name("Colgate 150 g. Pack 2 คอลเกต", "Colgate Toothpaste", 150.0, "g", with_shade=False) == "Colgate Toothpaste 150g"
    out = bb.to_catalog_frame(_raw([{"product_name": "Sensodyne 160ก. แพ็ค 2", "product_name_clean": "Sensodyne Toothpaste", "raw_brand_name": "Sensodyne", "brand_name": "Sensodyne", "product_size": 160.0, "size_unit": "g", "Category": "Oral Care"}]))
    assert out.loc[0, "product_name"] == "Sensodyne Toothpaste 160g"


def test_conversion_builds_english_names_and_keeps_the_original_for_shade_checks():
    raw = _raw([{"product_name": "ยูเซอริน เดอร์โมเพียว โฟม 150 มล.", "product_name_clean": "Urissin Dermopure Foam", "raw_brand_name": "Eucerin", "brand_name": "Yuserin", "product_size": 150.0},
                {"product_name": "Revlon Kiss Balm 2.6g. 025 Fresh Strawberry", "product_name_clean": "Revlon Kiss Balm", "raw_brand_name": "Revlon", "brand_name": "Revlon", "product_size": 2.6, "size_unit": "g", "Category": "Colour Cosmetics"}])
    out = bb.to_catalog_frame(raw)
    assert out.loc[0, "product_name"] == "Eucerin Dermopure Foam 150ml"
    assert out.loc[0, "product_name_raw"].startswith("ยูเซอริน") and out.loc[0, "product_name_clean_raw"] == "Urissin Dermopure Foam"
    assert out.loc[1, "product_name"] == "Revlon Kiss Balm 2.6g #25"


def test_scraped_date_comes_from_the_real_collection_date():
    out = bb.to_catalog_frame(_raw([{"scraped_date": "02/11/2026", "collected_at": "2026-11-05"}]))
    assert out.loc[0, "scraped_date"] == "05/11/2026"


def test_same_named_shades_fall_back_to_the_english_part_of_the_original_name():
    raw = _raw([{"product_name": "Mee Bestie Forever Blush Pink บลัช", "product_name_clean": "Mee Bestie Forever Blush", "raw_brand_name": "Mee", "brand_name": "Mee", "product_size": 3.0, "size_unit": "g"},
                {"product_name": "Mee Bestie Forever Blush Rose บลัช", "product_name_clean": "Mee Bestie Forever Blush", "raw_brand_name": "Mee", "brand_name": "Mee", "product_size": 3.0, "size_unit": "g"}])
    assert bb.to_catalog_frame(raw)["product_name"].tolist() == ["Mee Bestie Forever Blush Pink", "Mee Bestie Forever Blush Rose"]


def test_shade_check_reads_the_original_name_not_the_display_name():
    k = _konvy([{"product_name": "Acme Tint 3g #02 Wine", "product_name_clean": "Acme Tint", "size_std": 3.0, "unit_std": "g"}])
    b = _boots([{"product_name": "Acme Tint 3g", "product_name_raw": "ACME Tint 3g. 02 Wine ทินท์", "product_name_clean": "Acme Tint", "size_std": 3.0, "unit_std": "g"}])
    merged, pairs, _ = bm.add_boots(k, b, aliases={})
    assert len(merged) == 1 and pairs.loc[0, "boots_name"].startswith("ACME Tint 3g. 02")


def test_sales_view_names_the_store():
    sys.path.insert(0, str(TOOL_DIR / "phase6_pdf_report"))
    from brand_data import sales_view
    rule = {"sales_top_pct": 20}
    assert sales_view({"sales_pct": 0.9, "retailer": "Boots"}, rule)["store"] == "Boots"
    assert sales_view({"sales_pct": 0.9}, rule)["store"] is None


# ---------------------------------------------------------------------------
# เลขเฉด / แบบเดียวกัน
# ---------------------------------------------------------------------------

def test_shade_codes_ignore_size_percent_spf_thai_units_and_numbers_in_the_clean_name():
    assert bm.shade_codes("Browit Setting Mascara 2g #03 Dark Chocolate") == {"3"}
    assert bm.shade_codes("Baby Bright 5G 01 สีดำ") == {"1"}
    assert bm.shade_codes("Tsubaki 450 มล. แชมพู") == set()
    assert bm.shade_codes("Glad2Glow 10% Niacinamide SPF50+ 5X 20ml") == set()
    assert bm.shade_codes("Cute Press 1-2-Beautiful Foundation 30g #03", "Cute Press 1-2-Beautiful Foundation") == {"3"}
    assert bm.shade_codes("Serum 450", size=450.0) == set()
    assert bm.shade_codes("MEE Blush 3g ( สินค้าหมดอายุ : 2027.06.28 )") == set()
    assert bm.shade_codes("Banana Boat Lotion SPF50 90ML สปีเอฟ SPF 50+ PA++++ 90 มล.", size=90.0) == set()


@pytest.mark.parametrize("konvy,other,n,want", [
    ("Browit Liner 0.3g #01 Light Sand", "BROWIT Liner 0.3g 06 Red Wine", 8, False),    # เลขเฉดคนละตัว
    ("Browit Liner 0.3g #06 Red Wine", "BROWIT Liner 0.3g 06 Red Wine", 8, True),
    ("Baby Bright Tint 3.5g #07 Ruby", "Baby Bright Tint 3.5g", 4, False),               # รายการเดียวอาจครอบหลายเฉด -> ไม่แน่ใจ
    ("Lifeford Mascara 5g #Black", "Lifeford Mascara 5G. Black", 2, True),               # เฉดเป็นคำ
    ("Lifeford Mascara 5g #Black", "Lifeford Mascara 5G. Brown", 2, False),
    ("Biore Oil 150ml", "Biore Oil 150 ml. สินค้า", 1, True),                             # Konvy มีแบบเดียวไม่มีเฉด
])
def test_same_variant(konvy, other, n, want):
    clean = konvy.split(" #")[0].rsplit(" ", 1)[0]
    assert bm.same_variant(konvy, clean, other, None, n, ("Browit", "BROWIT", "Lifeford", "Baby Bright", "Biore")) is want


# ---------------------------------------------------------------------------
# รวมเข้าตลาด
# ---------------------------------------------------------------------------

def _konvy(rows):
    base = {"brand": "Acme", "product_name": "Acme Serum 30ml", "product_name_clean": "Acme Serum", "size_std": 30.0, "unit_std": "ml", "size_flag": "ok",
            "sale_price_thb": 100.0, "Industry": "Beauty and Personal Care", "retailer": "Konvy", "product_id": "1", "stock": 5, "sold_count": 9}
    return pd.DataFrame([{**base, "product_id": str(i + 1), **r} for i, r in enumerate(rows)])


def _boots(rows):
    base = {"brand": "ACME", "product_name": "ACME Serum 30 ml. เซรั่ม", "product_name_clean": "Acme Serum", "size_std": 30.0, "unit_std": "ml", "size_flag": "ok",
            "sale_price_thb": 110.0, "Industry": "Beauty and Personal Care", "product_id": "900", "stock": None, "sold_count": 3, "is_lens": False,
            "product_url": "http://b/p"}
    return pd.DataFrame([{**base, "product_id": str(900 + i), **r} for i, r in enumerate(rows)])


def test_add_boots_merges_the_same_product_keeps_konvy_row_and_appends_the_rest():
    k = _konvy([{}, {"product_name": "Other 10ml", "product_name_clean": "Other", "size_std": 10.0}])
    b = _boots([{}, {"product_name": "ACME Cream 50g", "product_name_clean": "Acme Cream", "size_std": 50.0, "unit_std": "g"}])
    merged, pairs, s = bm.add_boots(k, b, aliases={})
    assert len(merged) == 3 and merged["retailer"].tolist() == ["Konvy", "Konvy", "Boots"]
    assert merged.loc[0, "also_on"] == "Boots" and merged.loc[0, "boots_price"] == 110.0 and merged.loc[0, "boots_url"] == "http://b/p"
    assert merged.loc[2, "brand"] == "Acme"                         # สะกดตาม Konvy
    assert merged.loc[2, "brand_listing"] == "ACME"
    assert s["boots_duplicates_merged"] == 1 and s["boots_rows_out"] == 1 and s["konvy_rows_also_on_boots"] == 1 and s["rows_out"] == 3
    assert len(pairs) == 1 and pairs.loc[0, "boots_name"] == "Acme Serum 30 ml. เซรั่ม"


def test_add_boots_does_not_filter_on_stock_and_does_not_change_konvy_rows():
    k = _konvy([{}])
    b = _boots([{"product_name": "ACME Cream 50g", "product_name_clean": "Acme Cream", "size_std": 50.0, "stock": None}])
    before = k.copy()
    merged, _, _ = bm.add_boots(k, b, aliases={})
    assert len(merged) == 2
    pd.testing.assert_frame_equal(k, before)
    for col in before.columns:
        assert merged.loc[0, col] == before.loc[0, col]


@pytest.mark.parametrize("change", [
    {"sale_price_thb": 1000.0},                                     # ราคาห่างเกิน 3 เท่า
    {"size_std": 50.0},                                             # ขนาดไม่เท่า
    {"size_flag": "no_size"},                                       # ขนาดใช้ไม่ได้
    {"brand": "Zeta"},                                              # คนละแบรนด์
])
def test_add_boots_keeps_rows_it_is_not_sure_about(change):
    merged, pairs, s = bm.add_boots(_konvy([{}]), _boots([change]), aliases={})
    assert len(merged) == 2 and s["boots_duplicates_merged"] == 0 and len(pairs) == 0


def test_add_boots_picks_the_matching_shade_among_several_konvy_variants():
    k = _konvy([{"product_name": "Acme Tint 3g #01 Rose", "product_name_clean": "Acme Tint", "size_std": 3.0, "unit_std": "g"},
                {"product_name": "Acme Tint 3g #02 Wine", "product_name_clean": "Acme Tint", "size_std": 3.0, "unit_std": "g"}])
    same = {"product_name": "ACME Tint 3g. 02 Wine", "product_name_clean": "Acme Tint", "size_std": 3.0, "unit_std": "g"}
    other = {"product_name": "ACME Tint 3g. 09 Plum", "product_name_clean": "Acme Tint", "size_std": 3.0, "unit_std": "g"}
    merged, pairs, s = bm.add_boots(k, _boots([same, other]), aliases={})
    assert merged["also_on"].tolist()[:2] == [None, "Boots"]
    assert s["boots_duplicates_merged"] == 1 and s["boots_same_key_not_merged"] == 1 and s["boots_rows_out"] == 1
    assert pairs.loc[0, "konvy_name"] == "Acme Tint 3g #02 Wine"


def _named(clean, full=None, **kw):
    return {"product_name_clean": clean, "product_name": full or f"{clean} 30ml", **kw}


def test_spf_written_differently_counts_as_the_same_word_but_different_values_do_not_match():
    brands = ("Banana Boat",)
    a = bm.overlap_tokens("Banana Boat Sport Ultra Lotion SPF50", brands)
    b = bm.overlap_tokens("Banana Boat Sport Ultra Sunscreen Lotion SPF 50+ PA++++", brands)
    assert bm.names_overlap(a, b) is not None
    long_a = bm.overlap_tokens("Banana Boat Ultra Protect Daily Face Sunscreen Lotion SPF30", brands)
    long_b = bm.overlap_tokens("Banana Boat Ultra Protect Daily Face Sunscreen Lotion SPF50", brands)
    assert bm.names_overlap(long_a, long_b) is None


@pytest.mark.parametrize("name,listing,brand,want", [
    ("EUCERIN Sun Dry Touch 50ml", "Eucerin", "Eucerin", "Eucerin Sun Dry Touch 50ml"),
    ("Maybelline Vinyl Ink", "Maybelline", "Maybelline New York", "Maybelline New York Vinyl Ink"),
    ("JULAS HERB Watermelon Gel", "Jula's Herb", "Jula's Herb", "Jula's Herb Watermelon Gel"),
    ("Laroche Posay Effaclar 40ml", "La Roche Posay", "La Roche Posay", "La Roche Posay Effaclar 40ml"),
    ("Acme Serum", "Other", "Zeta", "Acme Serum"),
])
def test_respell_brand_prefix(name, listing, brand, want):
    assert bm.respell_brand_prefix(name, listing, brand) == want


@pytest.mark.parametrize("a,b,same", [
    ("Tros Roll-On Deodorant Fresh & Protect", "TROS Roll-on Fresh & Protect", True),      # ชื่อหนึ่งอยู่ในอีกชื่อครบ
    ("Nivea Extra Bright Double Moisture Lotion", "NIVEA Lotion Extra Bright Double Moisture", True),   # เรียงคำต่างกัน
    ("Dentiste Day Time Toothbrush", "Dentiste Night Time Toothbrush", False),
    ("Olay Regenerist Retinol24 Serum", "Olay Regenerist Collagen-Peptide24 Serum", False),
    ("Sparkle Sonic Toothbrush", "Sparkle Sonic Toothbrush Refill Pro Deep Clean", False),  # ซ้อนกันน้อยเกิน
])
def test_names_overlap(a, b, same):
    brands = ("Tros", "Nivea", "Dentiste", "Olay", "Sparkle")
    assert (bm.names_overlap(bm.overlap_tokens(a, brands), bm.overlap_tokens(b, brands)) is not None) is same


def test_add_boots_second_tier_merges_close_names_only_when_price_and_size_agree():
    k = _konvy([{**_named("Acme Roll-on Fresh Protect"), "product_id": "1"}])
    close = _named("Acme Roll-On Deodorant Fresh & Protect", "ACME โรลออน 30 มล.")
    merged, pairs, s = bm.add_boots(k, _boots([close]), aliases={})
    assert len(merged) == 1 and merged.loc[0, "also_on"] == "Boots"
    assert s["boots_duplicates_by_overlap"] == 1 and pairs.loc[0, "match"] == "overlap"
    # ราคาห่างเกิน 2 เท่า / ขนาดไม่เท่า = ไม่รวม
    for change in ({"sale_price_thb": 250.0}, {"size_std": 50.0}):
        merged, _, s = bm.add_boots(k, _boots([{**close, **change}]), aliases={})
        assert len(merged) == 2 and s["boots_duplicates_by_overlap"] == 0


def test_add_boots_second_tier_respects_shades():
    k = _konvy([{**_named("Acme Long Lasting Tint", "Acme Long Lasting Tint 3g #01 Rose"), "size_std": 3.0, "unit_std": "g"}])
    other = {**_named("Acme Long Lasting Lip Tint", "ACME Lip Tint 3g 09 Plum"), "size_std": 3.0, "unit_std": "g"}
    same = {**_named("Acme Long Lasting Lip Tint", "ACME Lip Tint 3g 01 Rose"), "size_std": 3.0, "unit_std": "g"}
    assert len(bm.add_boots(k, _boots([other]), aliases={})[0]) == 2
    assert len(bm.add_boots(k, _boots([same]), aliases={})[0]) == 1


def test_add_boots_drops_lenses_and_unlabelled_rows_and_avoids_id_clash():
    b = _boots([{"is_lens": True, "product_name_clean": "Lens", "product_name": "Lens"},
                {"Industry": None, "product_name_clean": "No Label", "product_name": "No Label"},
                {"product_id": "1", "product_name": "ACME Cream 50g", "product_name_clean": "Acme Cream", "size_std": 50.0}])
    merged, _, s = bm.add_boots(_konvy([{}]), b, aliases={})
    assert s["boots_lens_dropped"] == 1 and s["boots_unlabelled_dropped"] == 1
    assert merged["product_id"].is_unique and merged.loc[1, "product_id"] == "BOOTS-1"


def test_aliases_map_store_spelling_to_konvy_spelling():
    merged, _, _ = bm.add_boots(_konvy([{"brand": "Glad2Glow", "product_name_clean": "Glad2Glow Serum", "product_name": "Glad2Glow Serum 30ml"}]),
                                _boots([{"brand": "Glad2Glow Official Store", "product_name": "Glad2Glow Serum 30 ml.", "product_name_clean": "Glad2Glow Serum"}]))
    assert len(merged) == 1 and merged.loc[0, "also_on"] == "Boots"


# ---------------------------------------------------------------------------
# ยอดขายแยกร้าน
# ---------------------------------------------------------------------------

def _rows(store, solds):
    return [{"group": "Skin Care", "retailer": store, "sale_price_thb": 100.0, "sold_count": float(s), "stock": 5.0, "review_count": None} for s in solds]


def test_sales_percentile_is_inside_each_store_and_konvy_values_do_not_move():
    konvy = _rows("Konvy", range(100, 1200, 100))
    boots = _rows("Boots", range(1, 12))
    alone = [x["pct"] for x in market_sales(konvy, None)]
    both = market_sales(konvy + boots, None)
    assert [x["pct"] for x in both[:len(konvy)]] == alone
    # ชิ้นบนสุดของ Boots ขายแค่ 11 ชิ้น แต่อยู่อันดับ 1 ในร้านตัวเอง
    assert both[len(konvy) + 10]["pct"] == 1.0
    assert both[len(konvy) + 10]["sold"] == 11


def test_keep_source_categories_writes_the_old_decision_under_the_new_market_size(tmp_path):
    import trend_category as tc
    path = tmp_path / "labels.jsonl"
    profile = {"trend": "T", "stream": "Search", "attribute": "a"}
    other = {"trend": "U", "stream": "Search", "attribute": "b"}
    changed = {"trend": "V", "stream": "Search", "attribute": "c"}
    source = {"Search::T": {"main_category": {"category": "Sun Care", "reason": "r"}}, "Search::U": {"main_category": {"category": "Not A Category"}},
              "Search::V": {"main_category": {"category": "Skin Care"}}}
    profiles = {"Search::T": profile, "Search::U": other, "Search::V": changed, "Search::W": {"trend": "W", "stream": "Search"}}
    texts = {("Search", "T"): "a", ("Search", "U"): "b", ("Search", "V"): "old text"}
    n = tc.keep_source_categories(source, profiles, texts, lambda p: p.get("attribute") or "", 123, path)
    assert n == 1                                    # หมวดไม่ถูกต้อง / ข้อความเทรนด์เปลี่ยน / ไม่มีในรอบต้นทาง = ให้ LLM ตัดสินตามปกติ
    ev = {"pool_size": 1, "n_market": 123, "counts": {}}
    out = tc.decide([("Search::T", profile, ev)], path, use_llm=False)
    assert out["Search::T"]["category"] == "Sun Care" and out["Search::T"]["source"] == "cache"
    assert tc.keep_source_categories(source, profiles, texts, lambda p: p.get("attribute") or "", 123, path) == 0   # ไม่เขียนซ้ำ


def test_rows_without_retailer_behave_as_one_store():
    rows = [{k: v for k, v in r.items() if k != "retailer"} for r in _rows("x", range(1, 12))]
    assert [x["pct"] for x in market_sales(rows, None)] == [x["pct"] for x in market_sales(_rows("Konvy", range(1, 12)), None)]


def test_small_store_group_is_unknown_not_penalised():
    out = market_sales(_rows("Konvy", range(1, 21)) + _rows("Boots", range(1, 4)), None)
    assert all(x["pct"] is None and x["basis"] == "none" for x in out[-3:])
    assert all(x["pct"] is not None for x in out[:20])


def test_blank_stock_with_zero_sales_is_unknown_for_boots():
    boots = _rows("Boots", range(1, 12)) + [{"group": "Skin Care", "retailer": "Boots", "sale_price_thb": 100.0, "sold_count": 0.0, "stock": None, "review_count": None}]
    out = market_sales(boots, None)
    assert out[-1]["pct"] is None and out[-1]["zero"] is False and out[-1]["soldout"] is False


# ---------------------------------------------------------------------------
# ไฟล์จริง
# ---------------------------------------------------------------------------

def test_real_boots_file_converts_with_columns_the_pipeline_reads():
    if not bb.SRC_PATH.exists():
        pytest.skip("ไม่มี shopee_boots.csv")
    raw = pd.read_csv(bb.SRC_PATH, encoding="utf-8-sig", low_memory=False)
    out = bb.to_catalog_frame(raw)
    assert out["product_id"].is_unique and out["brand"].notna().all() and out["sale_price_thb"].notna().all()
    assert out["retailer"].eq("Boots").all() and out["in_stock"].all()
    assert out["size_flag"].notna().all()
    # แบรนด์ลูกค้าไม่ถูกตัวสะกดเพี้ยนจาก brand_name ทับ
    assert "Yuserin" not in set(out["brand"]) and (out["brand"] == "Eucerin").sum() > 0
    assert set(out.loc[out["brand"].astype(str).str.lower().str.startswith("boots"), "brand"]) <= {"Boots"}
