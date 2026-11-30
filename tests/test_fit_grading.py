# -*- coding: utf-8 -*-
"""
Unit test ของเกณฑ์เกรดสินค้า = ความใกล้เทรนด์ล้วน (🆕 2026-10-27: ตัดยอดขาย Konvy ออกจากเกรดและรายงาน - เกณฑ์ใช้กับสินค้านอก Konvy ได้):
brand_data (fit_level / grade_product / best_in_tier / best_in_category / trend_categories / load_config) และ
run_brand_coverage.trend_grade_info - ข้อมูลปลอมทั้งหมด ไม่เรียก API

รัน: pytest main/tests/test_fit_grading.py -v
"""
import sys
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT  # noqa: E402

TOOL = Path(__file__).resolve().parent.parent

from trendlab.reports.brand import brand_data as bd  # noqa: E402

TOP = {"excellent": 1, "good": 5, "average": 20}


def mk(rank, **extra):
    return {"product_name": f"B{rank}", "brand": "Mine", "sale_price_thb": 99.0, "similarity": 0.5, "rank_in_tier": rank,
            "rank_in_market": rank, **extra}


def test_grade_is_the_rank_in_the_group_and_nothing_else():
    # กลุ่ม 1,000 ชิ้น: Excellent <= 10, Good <= 50, Average <= 200 - ยอดขายไม่มีผลแม้ข้อมูลยอดขายอยู่ในสินค้า
    for sales in (None, {"pct": 0.99, "zero": False}, {"pct": 0.01, "zero": True}):
        assert [bd.grade_product(mk(r, sales=sales), 1000, TOP)["level"] for r in (1, 10, 11, 50, 51, 200, 201)] ==             ["excellent", "excellent", "good", "good", "average", "average", "below_average"]


def test_rank_one_of_a_tiny_group_is_always_excellent_and_no_rank_is_below_average():
    assert bd.grade_product(mk(1), 3, TOP)["level"] == "excellent"
    assert bd.fit_level(None, bd.rank_cuts(3, TOP)) == "below_average"


def test_best_in_tier_is_the_best_ranked_product():
    tier = {"label": "mid", "n_total": 1000, "brand_best": mk(30), "brand_products": [mk(80), mk(30)]}
    best = bd.best_in_tier(tier, TOP)
    assert best["raw"]["rank_in_tier"] == 30 and best["level"] == "good"


def test_results_without_brand_products_fall_back_to_brand_best():
    old = {"label": "low", "n_total": 1000, "brand_best": mk(30)}
    assert [p["rank_in_tier"] for p in bd.tier_products(old)] == [30]
    assert bd.best_in_tier(old, TOP)["level"] == "good"
    assert bd.best_in_tier({"label": "x", "n_total": 0}, TOP) is None
    assert bd.best_in_category({"tiers": []}, TOP) == (None, None)


class _Index:
    def pair(self, brand, name):
        return {}


def test_trend_categories_grade_uses_the_best_ranked_product_and_its_reason():
    a, b = mk(30), mk(80)
    a["match_reason"] = "Closest match."
    fit = {"categories": [{"category": "Skin Care", "n_brand": 2, "n_total": 3000,
                           "brand_best": {**a, "tier": "mid", "n_tier": 1000, "price_from": 1, "price_to": 9, "match_reason": "closest"},
                           "tiers": [{"label": "mid", "n_total": 1000, "n_brand": 2, "price_from": 1, "price_to": 9,
                                      "top": [], "brand_best": a, "brand_products": [a, b]}]}]}
    entry = bd.trend_categories(fit, "Mine", _Index(), TOP)[0]
    best = entry["best"]
    assert best["name_full"] == "B30" and best["level"] == "good" and best["reason"] == "Closest match."
    assert "sales" not in best and "base_level" not in best and entry["tiers"][0]["best"]["name_full"] == "B30"


RULE = {"similar_top_pct": 5, "sales_top_pct": 20}


def mks(rank, sales_pct, **extra):
    """สินค้าที่มียอดขายในหมวด (sales_pct 0-1, 1 = ขายดีที่สุด) - None = ไม่มีข้อมูลยอดขาย"""
    return mk(rank, sales_pct=sales_pct, sales_basis="sales" if sales_pct is not None else "none", soldout=0, zero=0, sold=5,
              reviews=1, **extra)


def test_2x2_grade_is_the_box_of_similarity_by_sales_not_a_sales_adjustment():
    """🆕 (2026-10-29) หมวด 1,000 ชิ้น: คล้าย = อันดับ <= 50 (top 5%), ขายดี = sales_pct >= 0.8 (top 20%)
    ตรงเทรนด์+ขายดี Excellent / ขายดีแต่ไม่ตรง Good / ตรงแต่ขายไม่ดี Average / ไม่ตรงและขายไม่ดี Below average"""
    g = lambda rank, pct: bd.grade_product(mks(rank, pct), 1000, TOP, RULE)
    assert [g(r, p)["level"] for r, p in ((10, 0.95), (100, 0.95), (10, 0.5), (100, 0.5))] == \
        ["excellent", "good", "average", "below_average"]
    assert g(50, 0.5)["similar"] and not g(51, 0.5)["similar"]                             # เส้นตัดความคล้าย = อันดับ 50 พอดี
    assert g(100, 0.80)["level"] == "good" and g(100, 0.79)["level"] == "below_average"   # เส้นตัดยอดขาย = top 20% พอดี
    assert g(100, 0.95)["sales"]["state"] == "high" and g(100, 0.95)["sales"]["top_pct"] == 5
    assert g(11, 0.5)["sim_level"] == "good"                                               # ระดับความคล้ายล้วน (เดิม) ยังคำนวณให้ดู


def test_2x2_product_without_sales_data_is_not_graded_instead_of_guessed():
    g = bd.grade_product(mks(1, None), 1000, TOP, RULE)
    assert g["level"] is None and g["sales"]["state"] == "unknown" and g["similar"] is True
    tier = {"label": "all", "n_total": 1000, "brand_products": [mks(1, None), mks(300, None)]}
    assert bd.best_in_tier(tier, TOP, RULE) is None and bd.best_in_category({"tiers": [tier]}, TOP, RULE) == (None, None)
    assert bd.tier_products(tier)                                                           # ผู้เรียกแยก "ไม่มีสินค้า" ออกจาก "ไม่มีข้อมูลยอดขาย" ได้
    # ไม่ส่ง rule = เกรดตามความคล้ายล้วนแบบเดิม (ไม่ต้องมีข้อมูลยอดขาย)
    assert bd.grade_product(mks(1, None), 1000, TOP)["level"] == "excellent"


def test_2x2_best_product_follows_the_level_order_and_skips_unknown_sales():
    # Good (ขายดีแต่ไม่ตรง) อยู่เหนือ Average (ตรงแต่ขายไม่ดี) ตามที่เจ้าของงานกำหนด; ชิ้นที่ไม่มีข้อมูลยอดขายถูกข้าม
    tier = {"label": "all", "n_total": 1000,
            "brand_products": [mks(5, None), mks(20, 0.5), mks(400, 0.9)]}
    best = bd.best_in_tier(tier, TOP, RULE)
    assert best["level"] == "good" and best["raw"]["rank_in_tier"] == 400
    tier["brand_products"].append(mks(900, 0.99))      # ขายดีกว่าแต่ไกลเทรนด์กว่า - เกรดเท่ากัน ชิ้นที่ใกล้เทรนด์กว่าชนะ
    assert bd.best_in_tier(tier, TOP, RULE)["raw"]["rank_in_tier"] == 400
    tier["brand_products"].append(mks(8, 0.85))
    assert bd.best_in_tier(tier, TOP, RULE)["level"] == "excellent"


def test_trend_categories_with_rule_lists_every_brand_product_with_its_box():
    a, b, c = mks(10, 0.95), mks(100, 0.95), mks(20, None)
    fit = {"categories": [{"category": "Skin Care", "n_brand": 3, "n_total": 1000, "brand_best": a,
                           "tiers": [{"label": "all", "n_total": 1000, "n_brand": 3, "top": [], "brand_best": a,
                                      "brand_products": [a, b, c]}]}]}
    entry = bd.trend_categories(fit, "Mine", _Index(), TOP, RULE)[0]
    assert entry["best"]["level"] == "excellent" and entry["best"]["similar"] is True and entry["best"]["sales"]["state"] == "high"
    assert [(m["name_full"], m["level"]) for m in entry["mine"]] == [("B10", "excellent"), ("B100", "good"), ("B20", None)]
    assert entry["n_all"] == 1000
    only_unknown = {"categories": [{"category": "Skin Care", "n_brand": 1, "n_total": 1000, "brand_best": c,
                                    "tiers": [{"label": "all", "n_total": 1000, "n_brand": 1, "top": [], "brand_best": c,
                                               "brand_products": [c]}]}]}
    e2 = bd.trend_categories(only_unknown, "Mine", _Index(), TOP, RULE)[0]
    assert e2["best"] is None and e2["n_brand"] == 1                      # มีสินค้า แต่ไม่มีข้อมูลยอดขาย


def test_grade_map_data_counts_per_box_and_picks_the_closest_product_of_each():
    from trendlab.reports.shared import grade_map

    def prod(rank, pct):
        g = bd.grade_product(mks(rank, pct), 1000, TOP, RULE)
        return {"name": f"B{rank}", "rank_in_tier": rank, "level": g["level"], "sales": g["sales"]}

    items = [prod(10, 0.95), prod(20, 0.99), prod(100, 0.9), prod(200, 0.1), prod(30, None)]
    m = grade_map.grade_map_data(items, 1000, RULE)
    assert m["similar_cut"] == 50 and m["n_unknown"] == 1 and len(m["dots"]) == 4
    assert {lv: c["n"] for lv, c in m["cells"].items()} == {"excellent": 2, "good": 1, "average": 0, "below_average": 1}
    assert m["cells"]["excellent"]["best"]["rank_in_tier"] == 10 and m["cells"]["average"]["best"] is None
    assert [m["cells"][lv]["letter"] for lv in ("excellent", "good", "average", "below_average")] == ["A", "B", None, "C"]
    assert grade_map.grade_map_data([prod(30, None)], 1000, RULE) is None                   # ไม่มีข้อมูลยอดขายเลย = ไม่มีกราฟ


def test_grade_map_svg_keeps_every_dot_inside_its_own_box():
    from trendlab.reports.shared import grade_map
    from trendlab.reports.brand.brand_grid_i18n import GRID_STRINGS

    def prod(rank, pct):
        g = bd.grade_product(mks(rank, pct), 1000, TOP, RULE)
        return {"name": f"B{rank}", "rank_in_tier": rank, "level": g["level"], "sales": g["sales"]}

    items = [prod(r, p) for r, p in ((1, 1.0), (50, 0.8), (51, 0.79), (1000, 0.0), (60, 0.9), (30, 0.1), (31, 0.12))]
    m = grade_map.grade_map_data(items, 1000, RULE)
    geo = grade_map.BIG
    for d in m["dots"]:
        pos = grade_map._xy(d, m, geo)
        x0, x1, y0, y1 = pos["box"]
        col, row = grade_map.LEVEL_QUADRANT[d["level"]]
        assert x0 <= pos["x"] <= x1 and y0 <= pos["y"] <= y1
        assert (pos["x"] > geo.gl + geo.cw) == (col == 1) and (pos["y"] < geo.hdr + geo.row_h) == (row == 0)
    L = {**GRID_STRINGS["en"], "excellent": "Excellent", "good": "Good", "average": "Average", "below_average": "Below average"}
    svg = grade_map.render_svg(m, L)
    assert svg.startswith("<svg") and svg.count("<circle") == len(m["dots"]) and "Excellent" in svg and "Below average" in svg


def test_grid_strings_exist_in_both_languages_with_the_same_keys():
    from trendlab.reports.brand.brand_grid_i18n import GRID_STRINGS

    assert set(GRID_STRINGS["en"]) == set(GRID_STRINGS["th"])
    for lang in ("en", "th"):
        for lv in bd.FIT_LEVELS:
            assert GRID_STRINGS[lang]["lvd_" + lv] and GRID_STRINGS[lang]["cell_" + lv]
        assert "{ps}" in GRID_STRINGS[lang]["m_fit"] and "{ss}" in GRID_STRINGS[lang]["m_fit"]


def test_config_has_no_sales_cutoffs_any_more():
    assert "sales" not in bd.load_config(None)
    cfg_file = PROJECT_ROOT / "config" / "brand_report.json"
    cfg = bd.load_config(cfg_file)
    assert "sales" not in cfg and cfg["fit_top_pct"] == TOP
    assert cfg["fit_sales"] == RULE and bd.DEFAULT_CONFIG["fit_sales"] == RULE        # 🆕 (2026-10-29) เกณฑ์ช่อง 2x2 อยู่ที่ config (ไม่ใช่ยอดขายปรับเกรด)


def test_excel_trend_grade_says_no_sales_data_instead_of_below_average():
    from trendlab.supply import run_brand_coverage as rbc

    c = mks(20, None)
    fit = {"categories": [{"category": "Skin Care", "n_brand": 1, "tiers": [{"label": "all", "n_total": 1000, "n_brand": 1, "top": [],
                                                                            "brand_products": [c]}]}]}
    grading = {"top_pct": TOP, "rule": RULE, "level": lambda rank, n: bd.fit_level(rank, bd.rank_cuts(n, TOP))}
    info = rbc.trend_grade_info(fit, grading)
    assert info["level"] is None and info["no_sales"] is True
    empty = {"categories": [{"category": "Skin Care", "n_brand": 0, "tiers": [{"label": "all", "n_total": 1000, "n_brand": 0, "top": []}]}]}
    assert rbc.trend_grade_info(empty, grading)["level"] == "below_average"               # ไม่มีสินค้าเลย = Below average เหมือนเดิม


def test_trend_grade_info_matches_brand_data_and_old_results_still_grade():
    from trendlab.supply import run_brand_coverage as rbc
    a, b = mk(30), mk(80)
    fit = {"categories": [{"category": "Skin Care", "tiers": [{"label": "mid", "n_total": 1000, "brand_best": a,
                                                              "brand_products": [a, b]}]}]}
    grading = {"top_pct": TOP, "level": lambda rank, n: bd.fit_level(rank, bd.rank_cuts(n, TOP))}   # grading แบบมีแค่ top_pct
    info = rbc.trend_grade_info(fit, grading)
    assert info["level"] == "good" and info["tier"] == "mid" and set(info) == {"level", "category", "tier", "product"}
    assert rbc.trend_grade(fit, grading) == ("good", "Skin Care", "mid")
    assert rbc.trend_grade({"categories": []}, grading) == ("below_average", None, None)
