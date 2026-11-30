# -*- coding: utf-8 -*-
"""
Unit test ของ ⑳ ส่งออกให้ LLM (export_llm_data.py, 🆕 2026-10-26): ตารางเทรนด์กลาง / ตารางรวมลูกค้า / brief ต่อลูกค้า / meta + SQLite
และการต่อเข้า main.py (รันครั้งเดียวหลัง ⑰ ของทุกแบรนด์ในรอบ ทั้งโหมด 1/2/3)
ข้อมูลปลอมขนาดเล็กในโฟลเดอร์ชั่วคราว - ไม่เรียก API ไม่แตะโฟลเดอร์ output จริง

รัน: pytest main/tests/test_llm_export.py -v
"""
import csv
import json
import sqlite3
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parent.parent

from trendlab.core import artifacts  # noqa: E402
from trendlab.export import export_llm_data as ex  # noqa: E402
from trendlab import cli as pipeline  # noqa: E402  (โค้ดของ main.py อยู่ที่ src/trendlab/cli.py ตั้งแต่ restructure Phase 7)


def make_ctx():
    growth = [
        {"rank": 1, "name": "Alpha Trend", "key": "Paper::Alpha Trend", "stream": "Paper", "scores": [.9, .8, .7, .6, .5],
         "expected_pct": [10, 20, 30, 40, 50], "cagr_pct": [10, 9, 8, 7, 6], "long_rank": 1, "above_line": True, "past_growth_pct": 60.0,
         "recent_decline": False, "detail_rank": 1, "categories": ["Skin Care"], "keywords": ["a"], "display_name": "Alpha Plain"},
        {"rank": 2, "name": "Beta Trend", "key": "News::Beta Trend", "stream": "News", "scores": [.4, .4, .4, .4, .4],
         "expected_pct": [1, 2, 3, 4, 5], "cagr_pct": [1, 1, 1, 1, 1], "long_rank": 2, "above_line": False, "past_growth_pct": 5.0,
         "recent_decline": True, "detail_rank": None, "categories": [], "keywords": ["b"], "display_name": "Beta Plain"},
    ]
    products = [{"name": f"Rival {i}", "brand": "Rival", "similarity": 0.4 - i / 100, "price_thb": 100.0 + i, "size": 50.0, "unit_label": "ml",
                 "unit_price": 2.0, "is_mini": False, "reason": f"why {i}", "image_url": "http://x"} for i in range(6)]
    detail = {"key": "Paper::Alpha Trend", "name": "Alpha Trend", "display_name": "Alpha Plain", "keywords": ["k1", "k2"],
              "analysis": {"trend_stage": "Growing", "primary_driver": "Structural", "estimated_duration": "Medium-term",
                           "executive_summary": "Summary.", "consumer_intent_signal": "Intent.", "risk_scenario_if_forecast_fails": "Risk."},
              "l2": {"category": "Skin Care"}, "longevity_score": 60, "longevity_band": "durable", "data_quality": "rich", "cluster_size": 5,
              "target": "people", "key_ingredients": "ing", "key_benefits": "ben", "products": products}
    return {"meta": {"run_id": "r1", "topic": "t", "title": "T", "data_as_of": "Aug 2026", "forecast_start": "Sep 2026",
                     "forecast_end": "Aug 2029", "n_products_compared": 100,
                     "sources": {"products": {"collected_from": "2026-10-06", "collected_to": "2026-10-09"}}},
            "growth": {"all": growth, "n_total": 2, "n_detail": 1, "band": {"short": [-21, 26], "long": [-27, 48]},
                       "market_pct": [10, 12, 20, 30, 40], "past_inflated": True},
            "trends": [detail]}


SALES_HIGH = {"pct": 0.96, "basis": "sales", "soldout": False, "zero": False, "sold": 5366, "reviews": 168, "top_pct": 4, "state": "high", "store": "Konvy"}


def make_brand(brand="Acme", level="good", has_product=True, sales=None, similar=None):
    """sales/similar = None -> ผล ⑰ แบบรอบเก่า (เกรดจากความคล้ายล้วน ไม่มีแกนยอดขาย) · ใส่ sales (dict) + similar (bool) = กล่อง 2x2 ปัจจุบัน"""
    graded = {"brand": brand, "name": "Acme Serum", "name_full": "Acme Serum", "price_thb": 500.0, "similarity": 0.31234, "rank_in_tier": 3,
              "n_tier": 1000, "pct": 0.3, "size": 30.0, "unit_label": "ml", "unit_price": 16.66666, "is_mini": False, "category": "Skin Care",
              "level": level, "reason": "matches"}
    if sales is not None:
        graded.update({"sales": sales, "similar": similar})
    row = {"rank": 1, "name": "Alpha Trend", "trend": "Alpha Trend", "display_name": "Alpha Plain", "checked": True, "level": level if has_product else "below_average",
           "quadrant": "defend", "key_categories": ["Skin Care"], "no_key_product": not has_product,
           "graded": graded if has_product else None, "products": [graded] if has_product else [],
           "leader": {"brand": "Rival", "name": "Rival Gel", "price_thb": 400.0, "similarity": 0.4, "is_you": False} if has_product else None,
           "gap_to_leader": 0.0877 if has_product else None}
    counts = {lv: int(lv == row["level"]) for lv in ex.FIT_LEVELS}
    return {"brand": brand, "n_skus": 10, "portfolio": {"top_subcategories": [{"name": "Skin Care", "n": 8}], "price_min": 100.0, "price_median": 300.0, "price_max": 900.0},
            "top_pct": {"excellent": 1, "good": 5, "average": 20}, "momentum_split": 0.6,
            "rows": [row], "counts": counts, "n_checked": 1,
            "overall": {"level": row["level"], "n": 1, "k": 1, "at_or_better": {lv: 1 for lv in ex.FIT_LEVELS}, "next": None},
            "highlights": {"strongest": 1, "opportunity": None, "quick_win": None}, "opportunities": [], "missing_trends": [],
            "reasons_th": {"Alpha Trend": ["เหตุผลไทย"] if has_product else []}}


@pytest.fixture
def run(tmp_path):
    (tmp_path / ex.CONTEXT_FILE).write_text(json.dumps(make_ctx()), encoding="utf-8")
    (tmp_path / artifacts.brand_context("Acme")).write_text(json.dumps(make_brand()), encoding="utf-8")
    return tmp_path


@pytest.fixture(autouse=True)
def no_real_customer_map(monkeypatch, tmp_path):
    """เทสต์ต้องไม่อ่าน customer_brands.xlsx จริงในโฟลเดอร์ output (ผลจะขึ้นกับไฟล์ของเครื่องนี้) - ชี้ค่าเริ่มต้นไปไฟล์ที่ไม่มี"""
    monkeypatch.setattr(ex, "DEFAULT_CUSTOMER_MAP", tmp_path / "no_such_customer_brands.xlsx")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------
def test_files_tables_and_glossary_follow_the_column_spec(run):
    out = ex.export(run)["out_dir"]
    for name, (fname, columns, _d) in ex.TABLES.items():
        with open(out / fname, encoding="utf-8-sig") as f:
            assert next(csv.reader(f)) == [c for c, _t, _x in columns]
    con = sqlite3.connect(out / "llm_export.sqlite")
    assert con.execute("select count(*) from trends").fetchone()[0] == 2            # รวมเทรนด์ใต้เส้นตลาด
    assert con.execute("select count(*) from trend_top_products").fetchone()[0] == 5  # เฉพาะเทรนด์ที่มีสินค้า, ตัดที่ 5
    assert con.execute("select count(*) from customer_trends").fetchone()[0] == 1
    assert con.execute("select count(*) from glossary").fetchone()[0] == sum(len(c) for _f, c, _d in ex.TABLES.values())
    assert json.loads((out / "meta.json").read_text(encoding="utf-8"))["tables"].keys() == ex.TABLES.keys()


def test_trend_table_flags_and_forecast_columns(run):
    out = ex.export(run)["out_dir"]
    rows = {r["name"]: r for r in read_csv(out / "trends.csv")}
    a, b = rows["Alpha Trend"], rows["Beta Trend"]
    assert (a["trend_id"], a["above_market_line"], a["in_product_analysis"]) == ("alpha-trend", "1", "1")
    assert (b["above_market_line"], b["in_product_analysis"], b["recent_decline"]) == ("0", "0", "1")
    assert [a[f"expected_pct_y{y}"] for y in ex.YEARS] == ["10", "20", "30", "40", "50"]
    assert a["cagr_pct_short"] == "8" and a["cagr_pct_long"] == "6"
    assert a["keywords"] == "k1; k2" and a["executive_summary"] == "Summary." and b["executive_summary"] == ""


def test_customer_trend_row_matches_the_brand_context(run):
    out = ex.export(run)["out_dir"]
    row = read_csv(out / "customer_trends.csv")[0]
    assert (row["customer"], row["trend_id"], row["fit_level"]) == ("Acme", "alpha-trend", "good")
    assert row["quadrant"] == "defend" and row["has_product_in_category"] == "1"
    assert row["own_similarity"] == "0.3123" and row["own_unit_price_thb"] == "16.67" and row["own_reason_th"] == "เหตุผลไทย"
    assert row["leader_product"] == "Rival Gel" and row["leader_is_customer"] == "0" and row["gap_to_leader"] == "0.0877"
    assert row["expected_pct_short"] == "30" and row["expected_pct_long"] == "50"       # ปี 3 / ปี 5 ของตารางเทรนด์


SALES_COLUMNS = ["own_is_similar", "own_sales_state", "own_sales_top_pct", "own_units_sold", "own_reviews", "own_sales_basis"]


def test_old_style_run_has_empty_sales_axis_and_no_sales_in_brief(run):
    """🆕 (2026-11-12) ผล ⑰ ที่เกรดจากความคล้ายล้วน (ไม่มี rule) -> คอลัมน์แกนยอดขายมีอยู่แต่ว่าง และ brief ไม่มีช่องยอดขาย (ช่องว่างถูกตัดออก)"""
    out = ex.export(run)["out_dir"]
    row = read_csv(out / "customer_trends.csv")[0]
    assert all(row[c] == "" for c in SALES_COLUMNS) and row["graded"] == "1" and row["grade_ord"] == "3"
    fit = json.loads((out / "briefs" / "Acme.json").read_text(encoding="utf-8"))["trends"][0]["fit"]
    assert not [k for k in fit if "sales" in k or "close" in k]


def test_grade_box_axes_are_exported_when_the_grade_uses_sales(run):
    """🆕 (2026-11-12) เกรดปัจจุบัน = กล่องความใกล้เทรนด์ x ยอดขาย - ตารางต้องมีสองแกนนี้ ไม่งั้นอธิบายเกรดไม่ได้"""
    (run / artifacts.brand_context("Acme")).write_text(json.dumps(make_brand(level="good", sales=SALES_HIGH, similar=False)), encoding="utf-8")
    out = ex.export(run)["out_dir"]
    row = read_csv(out / "customer_trends.csv")[0]
    assert (row["own_is_similar"], row["own_sales_state"], row["own_sales_top_pct"], row["own_units_sold"], row["own_reviews"], row["own_sales_basis"]) \
        == ("0", "high", "4", "5366", "168", "sales")
    assert row["fit_level"] == "good" and row["grade_ord"] == "3" and row["graded"] == "1"
    fit = json.loads((out / "briefs" / "Acme.json").read_text(encoding="utf-8"))["trends"][0]["fit"]
    assert fit["best_product_close_to_trend"] is False and fit["best_product_sales"] == "high" and fit["best_product_sales_top_pct_in_category"] == 4


def test_units_sold_is_empty_when_the_store_hides_the_counter(run):
    """สินค้าขายหมด: ร้านซ่อนตัวนับ (sold = 0, basis = reviews) -> own_units_sold ว่าง ไม่ใช่ 0"""
    hidden = {**SALES_HIGH, "basis": "reviews", "sold": 0, "soldout": True}
    (run / artifacts.brand_context("Acme")).write_text(json.dumps(make_brand(sales=hidden, similar=True, level="excellent")), encoding="utf-8")
    row = read_csv(ex.export(run)["out_dir"] / "customer_trends.csv")[0]
    assert row["own_units_sold"] == "" and row["own_sales_basis"] == "reviews" and row["own_reviews"] == "168" and row["grade_ord"] == "4"


def test_trend_without_sales_data_is_checked_but_not_graded(run):
    """ไม่มีข้อมูลยอดขาย (level None) -> checked = 1, graded = 0, fit_level / grade_ord ว่าง และไม่ถูกนับเป็น below_average"""
    b = make_brand(sales={"state": "unknown", "basis": "none", "pct": None, "top_pct": None}, similar=True)
    b["rows"][0]["level"], b["rows"][0]["no_sales"] = None, True
    (run / artifacts.brand_context("Acme")).write_text(json.dumps(b), encoding="utf-8")
    out = ex.export(run)["out_dir"]
    row = read_csv(out / "customer_trends.csv")[0]
    assert (row["checked"], row["graded"], row["fit_level"], row["grade_ord"], row["own_sales_state"]) == ("1", "0", "", "", "unknown")
    assert read_csv(out / "customers.csv")[0]["n_trends_graded"] == "0"


RULE = {"similar_top_pct": 5, "sales_top_pct": 20}


def grid_brand(brand="Acme", level="good", similar=False, state="high", **kw):
    """ผล ⑰ แบบกล่อง 2x2 ปัจจุบัน (มี rule ระดับแบรนด์ + แกนความคล้าย/ยอดขายในสินค้าที่ให้เกรด)"""
    b = make_brand(brand, level=level, sales={**SALES_HIGH, "state": state}, similar=similar, **kw)
    b["rule"] = dict(RULE)
    return b


def brief_trend(run, brand_ctx, ctx=None):
    """เขียนผล ⑰ (และ ⑯ ถ้าให้มา) แล้วส่งออก -> (brief ทั้งก้อน, entry ของเทรนด์แรก)"""
    (run / artifacts.brand_context("Acme")).write_text(json.dumps(brand_ctx), encoding="utf-8")
    if ctx is not None:
        (run / ex.CONTEXT_FILE).write_text(json.dumps(ctx), encoding="utf-8")
    brief = json.loads((ex.export(run, xlsx=False)["out_dir"] / "briefs" / "Acme.json").read_text(encoding="utf-8"))
    return brief, brief["trends"][0]


def test_brief_notes_describe_the_box_the_grade_really_uses(run):
    """🆕 (2026-11-12) เดิมหมายเหตุบอกว่าเกรดมาจากความคล้ายอย่างเดียว ทั้งที่เป็นกล่องความคล้าย x ยอดขาย -> LLM อ่าน good เป็น "ค่อนข้างตรงเทรนด์" """
    brief, _t = brief_trend(run, grid_brand())
    notes = " ".join(brief["notes"])
    assert "BOX" in notes and "good = sells well but NOT close" in notes and "top 5%" in notes and "top 20%" in notes
    assert "not the customer's own sales" in notes and "what a factory makes" in notes       # ยอดขายเป็นของตลาด / เกรดไม่ใช่กำลังผลิตของโรงงาน
    assert "keywords" in notes and "do not invent one" in notes and "do not re-grade" in notes


def test_brief_notes_of_a_similarity_only_run_do_not_mention_the_box(run):
    brief, _t = brief_trend(run, make_brand())          # ไม่มี rule = รอบเก่า
    notes = " ".join(brief["notes"])
    assert "closeness to the trend only" in notes and "BOX" not in notes and "Sales =" not in notes
    assert "what a factory makes" in notes              # คำเตือนเรื่องความหมายของลูกค้าใช้กับทุกรอบ


def test_brief_notes_define_every_label_a_reader_has_to_interpret(run):
    """🆕 (2026-11-12) LLM ที่อ่านเฉพาะ brief (ไม่มี meta.json) สับสน market leader / stage / action_group / quick win / similarity - ต้องนิยามใน brief เอง"""
    b = grid_brand()
    b["strong_levels"] = ["excellent", "good"]
    notes = " ".join(brief_trend(run, b)[0]["notes"])
    assert "market_leader = the product of the same category that is CLOSEST to the trend" in notes and "not the best seller" in notes
    assert "Similarity = cosine similarity" in notes and "RANK in its category" in notes and "Do not read 0.26 as '26% match'" in notes
    assert "stage (Growing, Peaking ...) is the life-cycle label" in notes
    assert "graded excellent or good" in notes and "defend = high growth and ready; build = high growth and not ready" in notes
    assert "can be in it" in notes and "an excellent trend can have a smaller gap and still not be the quick win" in notes
    assert "quick_win_closest_to_market_leader = among the other trends below excellent" in notes
    assert "strongest_trend = where the best product is graded best (a tie goes to the product closest to its trend)" in notes and "growth_opportunity_not_ready = the fastest-growing build trend" in notes
    assert "year-3 growth score" in notes


def test_action_group_note_follows_the_short_year_of_the_pipeline(run, monkeypatch):
    monkeypatch.setattr(ex, "SHORT_YEAR", 2)
    assert "year-2 growth score" in " ".join(brief_trend(run, grid_brand())[0]["notes"])


def test_brief_does_not_point_to_files_the_reader_may_not_have(run):
    brief, _t = brief_trend(run, grid_brand())
    assert "meta.json" not in " ".join(brief["notes"])


def test_action_group_note_follows_the_strong_levels_of_the_run(run):
    b = grid_brand()
    b["strong_levels"] = ["excellent"]
    assert "graded excellent)" in " ".join(brief_trend(run, b)[0]["notes"])


def test_forecast_note_quotes_the_error_band_of_the_run(run):
    notes = " ".join(brief_trend(run, grid_brand())[0]["notes"])
    assert "between 21% below and 26% above the forecast at year 3 and between 27% below and 48% above the forecast at year 5 in 80% of cases" in notes   # band ของ make_ctx
    assert "rank correlation about 0.5 at year 1, about 0.4 at year 5" in notes


def test_forecast_note_without_a_band_still_warns_about_year_4_5(run):
    ctx = make_ctx()
    ctx["growth"]["band"] = {}
    notes = " ".join(brief_trend(run, grid_brand(), ctx)[0]["notes"])
    assert "do not present year-4/5 percentages as promises" in notes and "of the forecast at year" not in notes


def test_inflated_past_growth_is_flagged_only_when_the_run_says_so(run):
    notes = " ".join(brief_trend(run, grid_brand())[0]["notes"])               # make_ctx: past_inflated = True
    assert "inflated for EVERY trend by a jump in the Google Trends data from August 2025" in notes and "never quote it as a growth rate" in notes
    ctx = make_ctx()
    ctx["growth"]["past_inflated"] = False
    notes = " ".join(brief_trend(run, grid_brand(), ctx)[0]["notes"])
    assert "inflated" not in notes
    meta = json.loads((run / ex.EXPORT_DIR / "meta.json").read_text(encoding="utf-8"))
    assert meta["past_growth_inflated"] is False


def test_band_text_formats_a_low_high_pair_and_rejects_anything_else():
    assert ex._band_text([-17, 28]) == "17% below and 28% above" and ex._band_text([5, 20.4]) == "5% above and 20% above"
    assert ex._band_text(None) is None and ex._band_text([1]) is None and ex._band_text(["a", "b"]) is None and ex._band_text([True, 5]) is None


@pytest.mark.parametrize("level,similar,state,expected", [
    ("excellent", True, "high", "Close to the trend (top 5% of its category by similarity) and sells well (top 20% by sales in its shop)."),
    ("good", False, "high", "Sells well (top 20% by sales in its shop) but is NOT among the closest products to the trend."),
    ("average", True, "low", "Close to the trend but does NOT sell as well as the best sellers of its category."),
    ("below_average", False, "low", "Neither among the closest products to the trend nor among the best sellers of its category."),
])
def test_fit_meaning_spells_out_each_box(run, level, similar, state, expected):
    _b, t = brief_trend(run, grid_brand(level=level, similar=similar, state=state))
    assert t["fit"]["meaning"] == expected and t["fit"]["level"] == level


def test_fit_meaning_for_a_trend_without_product_or_without_sales_data(run):
    _b, t = brief_trend(run, grid_brand(has_product=False))
    assert t["fit"]["meaning"] == "The customer has no product in this trend's main category."
    b = grid_brand(state="unknown")
    b["rows"][0]["level"], b["rows"][0]["no_sales"] = None, True
    _b, t = brief_trend(run, b)
    assert "not graded" in t["fit"]["meaning"] and "not a low grade" in t["fit"]["meaning"] and "level" not in t["fit"]


def test_fit_meaning_of_a_similarity_only_run_gives_the_top_percent(run):
    _b, t = brief_trend(run, make_brand())
    assert t["fit"]["meaning"] == "Graded by closeness to the trend alone: the best product is in the top 0.3% of its category by similarity."


def test_template_summary_is_left_out_of_the_brief_but_kept_in_the_table(run):
    sentence = "Search interest in Alpha Trend is expected to change +30% by year 3 and +50% by year 5 compared with the last 12 months (above market median in year 3)."
    ctx = make_ctx()
    ctx["trends"][0]["analysis"]["executive_summary"] = sentence
    _b, t = brief_trend(run, make_brand(), ctx)
    assert "what_it_is" not in t and t["forecast"]["search_change_pct_vs_last_12m"] == {ex.SY: 30, ex.LY: 50}
    assert read_csv(run / ex.EXPORT_DIR / "trends.csv")[0]["executive_summary"] == sentence          # ตารางคงข้อมูลเดิมครบ
    _b, t = brief_trend(run, make_brand(), make_ctx())
    assert t["what_it_is"] == "Summary."                                                              # ข้อความจริงยังอยู่


def test_is_template_summary_only_matches_the_number_sentence():
    assert ex.is_template_summary("Search interest in X is expected to change -12% by year 3 and +5% by year 5 compared with the last 12 months (below).")
    assert not ex.is_template_summary("A moisturiser trend driven by dry-skin searches.") and not ex.is_template_summary(None) and not ex.is_template_summary("")


def test_brief_lists_the_keywords_and_marks_a_missing_product_reason(run):
    b = make_brand()
    b["rows"][0]["graded"]["reason"] = ""
    brief, t = brief_trend(run, b)
    assert t["keywords"] == "k1; k2"
    assert t["best_product"]["why_it_matches"] == ex.REASON_UNAVAILABLE and "why_it_matches_th" in t["best_product"]
    _b, t = brief_trend(run, make_brand())
    assert t["best_product"]["why_it_matches"] == "matches"


def test_every_table_row_carries_the_run_id(run):
    out = ex.export(run)["out_dir"]
    for name, (fname, columns, _d) in ex.TABLES.items():
        assert columns[0][0] == "run_id"
        rows = read_csv(out / fname)
        assert rows and {r["run_id"] for r in rows} == {"r1"}, name


def test_grade_ord_orders_the_levels():
    assert [ex.grade_ord(lv) for lv in ex.FIT_LEVELS] == [4, 3, 2, 1] and ex.grade_ord(None) is None and ex.grade_ord("nonsense") is None


def test_customer_row_translates_highlights_and_counts(run):
    out = ex.export(run)["out_dir"]
    c = read_csv(out / "customers.csv")[0]
    assert (c["customer"], c["overall_level"], c["n_good"], c["n_excellent"]) == ("Acme", "good", "1", "0")
    assert c["strongest_trend_id"] == "alpha-trend" and c["opportunity_trend_id"] == "" and c["portfolio_categories"] == "Skin Care:8"


def test_brief_is_self_contained_and_has_no_empty_values(run):
    out = ex.export(run)["out_dir"]
    brief = json.loads((out / "briefs" / "Acme.json").read_text(encoding="utf-8"))
    assert brief["customer"] == "Acme" and brief["summary"]["overall_level"] == "good" and brief["notes"]

    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                assert x is not None and x != "" and x != {} and x != []
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(brief)
    t = brief["trends"][0]
    assert t["trend"] == "Alpha Plain" and t["best_product"]["name"] == "Acme Serum" and t["market_leader"]["product"] == "Rival Gel"
    assert t["forecast"]["search_change_pct_vs_last_12m"] == {ex.SY: 30, ex.LY: 50}
    assert "sales" not in t["best_product"] and set(t["fit"]) == {"level", "meaning", "action_group", "category", "has_product_in_category"}
    assert "closest_market_products" not in t
    assert brief["market_median_search_change_pct"]["year_5"] == 40


def test_trend_without_customer_product_lists_closest_market_products(run):
    (run / artifacts.brand_context("Acme")).write_text(json.dumps(make_brand(has_product=False)), encoding="utf-8")
    out = ex.export(run)["out_dir"]
    t = json.loads((out / "briefs" / "Acme.json").read_text(encoding="utf-8"))["trends"][0]
    assert t["fit"]["level"] == "below_average" and t["fit"]["has_product_in_category"] is False
    assert "best_product" not in t and "market_leader" not in t
    assert [p["product"] for p in t["closest_market_products"]] == ["Rival 0", "Rival 1", "Rival 2"]


def test_overall_meaning_for_the_lowest_level_counts_average_or_better():
    text = ex.overall_meaning({"level": "below_average", "n": 8, "k": 8, "at_or_better": {"excellent": 0, "good": 0, "average": 1, "below_average": 8}})
    assert text.startswith("only 1 of 8") and "average or better" in text
    assert "3 of 5 checked trends reach good or better" in ex.overall_meaning({"level": "good", "n": 5, "k": 3, "at_or_better": {}})
    assert ex.overall_meaning(None) is None


def test_run_without_brand_results_exports_trend_tables_only(tmp_path):
    (tmp_path / ex.CONTEXT_FILE).write_text(json.dumps(make_ctx()), encoding="utf-8")
    result = ex.export(tmp_path)
    assert result["customers"] == [] and result["n_trends"] == 2
    assert read_csv(result["out_dir"] / "customers.csv") == [] and list((result["out_dir"] / "briefs").glob("*.json")) == []


def test_rerun_removes_briefs_of_brands_that_disappeared(run):
    out = ex.export(run)["out_dir"]
    (run / artifacts.brand_context("Acme")).rename(run / artifacts.brand_context("Other"))
    (run / artifacts.brand_context("Other")).write_text(json.dumps(make_brand("Other")), encoding="utf-8")
    ex.export(run)
    assert sorted(p.name for p in (out / "briefs").glob("*.json")) == ["Other.json"]


def test_thresholds_that_differ_between_brands_are_reported(run):
    other = make_brand("Other")
    other["top_pct"] = {"excellent": 2, "good": 5, "average": 20}
    (run / artifacts.brand_context("Other")).write_text(json.dumps(other), encoding="utf-8")
    assert any("thresholds differ" in w for w in ex.export(run)["warnings"])


def test_row_with_a_column_outside_the_spec_is_rejected():
    with pytest.raises(ValueError):
        ex._matrix(ex.CUSTOMER_COLUMNS, [{"customer": "x", "surprise": 1}])


def test_slug_is_ascii_and_unique():
    taken = set()
    assert [ex._slug(n, taken) for n in ("A & B", "A  B", "ครีม")] == ["a-b", "a-b-2", "trend"]


# ---------------------------------------------------------------------------
# 🆕 (2026-11-12) สมุด Excel (xlsx_book.py) · ชีตความครบของลูกค้า · เตือนผล ⑰ ที่เก่ากว่าไฟล์ต้นทาง
# ---------------------------------------------------------------------------
import os  # noqa: E402
import time  # noqa: E402

from openpyxl import Workbook, load_workbook  # noqa: E402

from trendlab.export import xlsx_book  # noqa: E402

MAP_HEADER = ["No.", "Customer name (as in customer.csv)", "Customer type", "Group / owner company", "Brands seen in your ERP product names",
              "Other brands of the company / group", "Basis", "How sure", "On Konvy?", "Konvy brands matched (customer's own brands)",
              "Konvy brands matched (other group brands)", "ERP products (unique names)"]
SHEETS = ["README", "customers", "customer_trends", "matrix", "customer_coverage", "trends", "trend_top_products", "glossary"]


def make_customer_map(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Customers"
    ws.append(MAP_HEADER)
    ws.append([1, "Acme Thailand", "Brand owner", "Acme", "Acme", None, "ERP", "High", "Yes", "ACME (12)", None, 10])                  # แบรนด์ตัวเองประเมินแล้ว
    ws.append([2, "Acme Retail", "Retailer", "Acme", "Foo", None, "ERP", "Low", "Group brands only", None, "Foo (3); Acme (12)", 5])  # แบรนด์อื่นในกลุ่มประเมินแล้ว
    ws.append([3, "Soon Co", "Brand owner", "Soon", "Soon", None, "ERP", "Medium", "Yes", "Soon (5) ?", None, 7])                   # พร้อมประเมินแต่ยังไม่ได้ทำ
    ws.append([4, "Other Group", "Brand owner", "OG", "Bar", None, "ERP", "Medium", "Group brands only", None, "Bar (3)", 2])      # มีแต่แบรนด์อื่นในกลุ่ม
    ws.append([5, "Nobody", "Unclear", "-", "-", None, "ERP", "Low", "No", None, None, 1])                                           # ไม่มีแบรนด์ใน Konvy
    ws.append([None, None, None])                                                                                                    # แถวว่างต้องถูกข้าม
    wb.save(path)
    return path


def sheet_rows(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def test_workbook_sheets_follow_the_spec_and_match_the_csv(run, tmp_path):
    out = ex.export(run, customer_map=make_customer_map(tmp_path / "map.xlsx"))["out_dir"]
    wb = load_workbook(out / ex.XLSX_FILE)
    assert wb.sheetnames == SHEETS
    for name, (fname, columns, _d) in ex.TABLES.items():
        rows = list(wb[name].iter_rows(values_only=True))
        assert list(rows[0]) == [c for c, _t, _x in columns]
        assert len(rows) - 1 == len(read_csv(out / fname)) >= 1
    ct = sheet_rows(wb, "customer_trends")[0]
    assert ct["customer"] == "Acme" and ct["fit_level"] == "good" and ct["grade_ord"] == 3 and ct["checked"] == 1       # ตัวเลขเป็นตัวเลขจริง ไม่ใช่ข้อความ
    assert isinstance(ct["own_similarity"], float) and ct["own_reason_th"] == "เหตุผลไทย"
    assert sheet_rows(wb, "trends")[0]["expected_pct_y3"] == 30
    assert {r["table_name"] for r in sheet_rows(wb, "glossary")} == set(ex.TABLES) | {"customer_coverage"}


def test_workbook_has_no_formulas(run, tmp_path):
    out = ex.export(run, customer_map=make_customer_map(tmp_path / "map.xlsx"))["out_dir"]
    for ws in load_workbook(out / ex.XLSX_FILE):
        for row in ws.iter_rows(values_only=True):
            assert not [v for v in row if isinstance(v, str) and v.startswith("=")], ws.title


def test_matrix_sheet_colours_the_grade_and_marks_missing_results(run):
    other = make_brand("Other", level="average")
    other["rows"][0]["checked"], other["rows"][0]["level"] = False, None          # ไม่ได้เช็กเทรนด์นี้
    third = make_brand("Third")
    third["rows"][0]["level"] = None                                               # เช็กแล้วแต่ไม่มีข้อมูลยอดขาย = ไม่ได้เกรด
    (run / artifacts.brand_context("Other")).write_text(json.dumps(other), encoding="utf-8")
    (run / artifacts.brand_context("Third")).write_text(json.dumps(third), encoding="utf-8")
    ws = load_workbook(ex.export(run)["out_dir"] / ex.XLSX_FILE)["matrix"]
    assert [c.value for c in ws[1]][:3] == ["Customer", "Overall level", "Alpha Plain"]
    assert ws["A2"].value.startswith("Trend rank") and ws["C2"].value == 1 and ws["C3"].value == 30          # แถวบริบทของเทรนด์: อันดับ + พยากรณ์ปี 3
    assert (ws["A4"].value, ws["C4"].value) == ("Acme", "good") and ws["C4"].fill.fgColor.rgb.endswith(xlsx_book.LEVEL_FILL["good"])
    assert (ws["A5"].value, ws["C5"].value) == ("Other", "no result") and ws["C5"].fill.fgColor.rgb.endswith(xlsx_book.NO_GRADE_FILL)
    assert (ws["A6"].value, ws["C6"].value) == ("Third", "not graded") and ws["C6"].fill.fgColor.rgb.endswith(xlsx_book.NO_GRADE_FILL)
    assert ws.freeze_panes == "C4"                                                  # แช่หัวตาราง + แถวบริบท + ชื่อลูกค้า/เกรดรวม


def test_run_without_customer_map_skips_the_coverage_sheet_and_says_so(run):
    out = ex.export(run)["out_dir"]
    wb = load_workbook(out / ex.XLSX_FILE)
    assert "customer_coverage" not in wb.sheetnames
    assert "not found" in " ".join(str(v) for row in wb["README"].iter_rows(values_only=True) for v in row if v)


def test_coverage_status_of_every_customer_in_the_list(run, tmp_path):
    (run / artifacts.brand_context("Zed")).write_text(json.dumps(make_brand("Zed", level="excellent")), encoding="utf-8")   # แบรนด์ที่ประเมินแล้วแต่ไม่อยู่ในไฟล์แมป
    out = ex.export(run, customer_map=make_customer_map(tmp_path / "map.xlsx"))["out_dir"]
    wb = load_workbook(out / ex.XLSX_FILE)
    rows = {r["customer_name"]: r for r in sheet_rows(wb, "customer_coverage")}
    assert len(rows) == 5                                                                                  # แถวว่างไม่นับ
    assert [rows[n]["status"] for n in ("Acme Thailand", "Acme Retail", "Soon Co", "Other Group", "Nobody")] == list(xlsx_book.STATUS_ORDER)
    assert (rows["Acme Thailand"]["graded_brand"], rows["Acme Thailand"]["overall_level"]) == ("Acme", "good")      # ACME (12) จับคู่ Acme โดยไม่สนตัวพิมพ์
    assert rows["Acme Retail"]["graded_brand"] == "Acme" and rows["Soon Co"]["graded_brand"] is None
    assert [r["status"] for r in sheet_rows(wb, "customer_coverage")] == list(xlsx_book.STATUS_ORDER)           # เรียงตามสถานะ
    readme = " ".join(str(v) for row in wb["README"].iter_rows(values_only=True) for v in row if v)
    assert "Zed" in readme and "graded in this run but not a brand of any customer" in readme


def test_brand_names_drop_counts_and_question_marks():
    assert xlsx_book.brand_names("MISTINE (31); NARS (Luxe) (7); Vsense (6) ?") == ["MISTINE", "NARS (Luxe)", "Vsense"]
    assert xlsx_book.brand_names(None) == [] and xlsx_book.brand_names("") == []


def test_customer_map_with_a_missing_column_gives_a_clear_error(tmp_path):
    wb = Workbook()
    wb.active.title = "Customers"
    wb.active.append(["No.", "Customer name"])
    wb.save(tmp_path / "bad.xlsx")
    with pytest.raises(ValueError, match="no column starting with"):
        xlsx_book.read_customer_map(tmp_path / "bad.xlsx")


def test_no_xlsx_flag_skips_and_removes_an_old_workbook(run):
    out = ex.export(run)["out_dir"]
    assert (out / ex.XLSX_FILE).exists()
    result = ex.export(run, xlsx=False)
    assert result["xlsx"] is None and not (out / ex.XLSX_FILE).exists()
    assert ex.XLSX_FILE not in json.loads((out / "meta.json").read_text(encoding="utf-8"))["files"]


def test_brand_result_older_than_its_sources_is_reported(run):
    ctx_file, brand_file, cov = run / ex.CONTEXT_FILE, run / artifacts.brand_context("Acme"), run / artifacts.brand_coverage("Acme")
    now = time.time()
    os.utime(ctx_file, (now - 7200, now - 7200))
    os.utime(brand_file, (now - 3600, now - 3600))
    assert ex.export(run)["warnings"] == []                                         # ⑰ ใหม่กว่า ⑯ = ปกติ
    os.utime(ctx_file, (now, now))                                                  # ⑯ สร้างใหม่หลังจาก ⑰
    assert any(w.startswith("Acme:") and f"older than {artifacts.REPORT_CONTEXT}" in w for w in ex.export(run)["warnings"])
    os.utime(ctx_file, (now - 7200, now - 7200))
    cov.write_text("{}", encoding="utf-8")                                          # ⑬ รันใหม่หลังจาก ⑰ (กรณี run 110828: Excel ใหม่กว่าผล ⑰)
    os.utime(cov, (now, now))
    result = ex.export(run)
    assert any(artifacts.brand_coverage("Acme") in w for w in result["warnings"])
    out = result["out_dir"]
    assert result["warnings"] == json.loads((out / "meta.json").read_text(encoding="utf-8"))["warnings"]
    readme = [row for row in load_workbook(out / ex.XLSX_FILE)["README"].iter_rows(values_only=True) if row[0] == "WARNING"]
    assert len(readme) == 1 and "rerun step 17" in readme[0][1]
    os.utime(brand_file, (now + 10, now + 10))                                      # รัน ⑰ ใหม่แล้ว -> เตือนหายไป
    assert ex.export(run)["warnings"] == []


# ---------------------------------------------------------------------------
# main.py: ⑳ รันครั้งเดียวหลัง ⑰ ของทุกแบรนด์ในรอบ (โหมด 2/3 ; โหมด 1 ถอดแล้ว 2026-11-30) - จำลอง run_stage กับ input ไม่รันสคริปต์จริง
# ---------------------------------------------------------------------------
@pytest.fixture
def calls(monkeypatch, tmp_path):
    """บันทึกทุกขั้นที่ main.py สั่งรัน เป็น (ชื่อสคริปต์ย่อ, TREND_RUN_ID, ข้อโต้แย้งเพิ่ม)"""
    log = []

    def fake_run_stage(label, rel_path, required, env, base=None, extra_args=()):
        log.append((rel_path.rsplit(".", 1)[-1], env.get("TREND_RUN_ID"), tuple(extra_args)))
        return True

    monkeypatch.setattr(pipeline, "run_stage", fake_run_stage)
    monkeypatch.setattr(pipeline, "RUNS_DIR", tmp_path)
    return log


def answers(monkeypatch, *typed):
    it = iter(typed)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(it))


def stages(log):
    return [name for name, _run, _extra in log]


def test_run_llm_export_only_when_a_brand_report_was_built(calls):
    env = {"TREND_RUN_ID": "r1"}
    pipeline.run_llm_export(env, 0)
    pipeline.run_llm_export(env, 3, make_pdf=False)
    assert calls == []
    pipeline.run_llm_export(env, 2)
    assert calls == [("export_llm_data", "r1", ())]


def test_mode_2_exports_once_after_all_brands(calls, monkeypatch):
    monkeypatch.setattr(pipeline, "_list_available_runs", lambda *a, **k: [("label", "run_a")])
    monkeypatch.setattr(pipeline, "_choose_run", lambda runs, what: ("label", "run_a"))
    answers(monkeypatch, "Eucerin", "Mizumi", "")
    pipeline.run_mode_brand_lookup()
    assert stages(calls) == ["run_brand_coverage", "build_brand_report", "run_brand_coverage", "build_brand_report", "export_llm_data"]
    assert calls[-1][1] == "run_a" and calls[1][2] == ("--brand", "Eucerin")


def test_mode_2_without_brands_does_not_export(calls, monkeypatch):
    monkeypatch.setattr(pipeline, "_list_available_runs", lambda *a, **k: [("label", "run_a")])
    monkeypatch.setattr(pipeline, "_choose_run", lambda runs, what: ("label", "run_a"))
    answers(monkeypatch, "")
    pipeline.run_mode_brand_lookup()
    assert calls == []


def test_mode_3_exports_once_after_the_source_brands(calls, monkeypatch, tmp_path):
    from test_refresh_mode import _source_run
    _source_run(tmp_path, name="src_run", brands=("Mizumi", "Eucerin Pro"))
    monkeypatch.setattr(pipeline, "_last_complete_month", lambda today=None: "2026-09")
    args = pipeline.argparse.Namespace(refresh="src_run", skip_pdf=False, skip_brand=False)
    pipeline.run_mode_refresh(args)
    names = stages(calls)
    assert names.count("export_llm_data") == 1 and names[-1] == "export_llm_data"
    assert names[-5:-1] == ["run_brand_coverage", "build_brand_report", "run_brand_coverage", "build_brand_report"]
    assert calls[-1][1] != "src_run" and calls[-1][1] == calls[-2][1]       # ส่งออกที่รอบใหม่ ไม่ใช่รอบเดิม


def test_mode_3_skip_pdf_does_not_export(calls, monkeypatch, tmp_path):
    from test_refresh_mode import _source_run
    _source_run(tmp_path, name="src_run")
    monkeypatch.setattr(pipeline, "_last_complete_month", lambda today=None: "2026-09")
    pipeline.run_mode_refresh(pipeline.argparse.Namespace(refresh="src_run", skip_pdf=True, skip_brand=False))
    assert "export_llm_data" not in stages(calls) and "build_brand_report" not in stages(calls)
