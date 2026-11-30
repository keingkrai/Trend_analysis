# -*- coding: utf-8 -*-
"""
🆕 (2026-11-18) Excel ของ ⑬ แสดงทุกเทรนด์ของรอบ: ⑫b (below_line_trends.py) ทำจุดเด่น + จับคู่ให้เทรนด์ที่ไม่อยู่ในรายงาน
แล้ว ⑬ ใส่เพิ่มใน Excel พร้อมคอลัมน์ "อยู่ในรายงาน" - เทรนด์ในรายงานไม่เปลี่ยน, ไม่มีข้อมูลนอกรายงาน = Excel แบบเดิม

รัน: pytest tests/test_below_line_trends.py -v
"""
import sys
from pathlib import Path


import numpy as np
import pandas as pd
import pytest

from trendlab.core import artifacts  # noqa: E402
from trendlab.supply import below_line_trends as blt


def _ranked(n):
    return [{"overall_rank": i, "stream": "Search", "trend": f"T{i}", "growth_short": 1 - i / 10, "growth_long": 0.5}
            for i in range(1, n + 1)]


def test_pending_trends_are_every_ranked_trend_outside_the_report_in_rank_order():
    highlights = {"selected_trends": [{"stream": "Search", "trend": "T1"}, {"stream": "Search", "trend": "T3"}]}
    pending = blt.pending_trends(list(reversed(_ranked(5))), highlights)
    assert [p["trend"] for p in pending] == ["T2", "T4", "T5"]
    below = {"report_trends": [["Search", "T3"], ["Search", "T1"]]}
    assert blt.is_current(below, highlights)
    assert not blt.is_current(below, {"selected_trends": [{"stream": "Search", "trend": "T1"}]})   # ⑪ รันใหม่ ชุดเปลี่ยน
    assert not blt.is_current(None, highlights)


def test_decide_trends_reuses_known_profiles_and_keeps_going_after_a_failure():
    calls = []

    def build(item, cluster, reused=None):
        calls.append((item["trend"], reused is not None))
        if reused:
            return {**reused, "trend": item["trend"], "stream": item["stream"]}
        if item["trend"] == "T3":
            raise ValueError("LLM ตอบใช้ไม่ได้")
        return {"trend": item["trend"], "stream": item["stream"], "trend_type": "ช่องทาง" if item["trend"] == "T4" else "สินค้า"}

    def reason(profile):
        return "ช่องทาง" if profile["trend_type"] == "ช่องทาง" else None

    pending = _ranked(5)[1:]   # T2..T5
    clusters = {("Search", t): {} for t in ("T2", "T3", "T4")}   # T5 ไม่มีคลัสเตอร์
    reusable = {("Search", "T2"): {"trend": "T2", "stream": "Search", "trend_type": "สินค้า", "job_to_be_done": "x"}}
    trends, profiles, n_llm = blt.decide_trends(pending, clusters, reusable, build, reason, log=lambda *_: None)
    by = {t["trend"]: t for t in trends}
    assert [t["trend"] for t in trends] == ["T2", "T3", "T4", "T5"]
    assert by["T2"]["matchable"] and by["T2"]["reason"] is None
    assert not by["T3"]["matchable"] and by["T3"]["reason"] == blt.REASON_FAILED
    assert not by["T4"]["matchable"] and by["T4"]["reason"] == "ช่องทาง"
    assert not by["T5"]["matchable"] and by["T5"]["reason"] == blt.REASON_NO_CLUSTER
    assert [p["trend"] for p in profiles] == ["T2"]
    assert n_llm == 1 and ("T2", True) in calls          # T2 ใช้ของเดิม, T4 เรียก LLM สำเร็จ 1 ครั้ง, T3 ล้มเหลว
    assert by["T2"]["overall_rank"] == 2 and by["T2"]["growth_short"] == pytest.approx(0.8)


def test_reusable_below_line_turns_known_unmatchable_trends_into_stubs_but_retries_failures():
    from trendlab.supply.extract_trend_highlights import REASON_CHANNEL, TREND_TYPE_CHANNEL, exclusion_reason_of

    below = {"profiles": [{"trend": "A", "stream": "Search", "trend_type": "สินค้า"}],
             "trends": [{"stream": "Search", "trend": "A", "matchable": True, "reason": None},
                        {"stream": "Search", "trend": "B", "matchable": False, "reason": REASON_CHANNEL},
                        {"stream": "Search", "trend": "C", "matchable": False, "reason": blt.REASON_FAILED}]}
    got = blt.reusable_below_line(below)
    assert set(got) == {("Search", "A"), ("Search", "B")}
    assert got[("Search", "B")]["trend_type"] == TREND_TYPE_CHANNEL
    assert exclusion_reason_of(got[("Search", "B")]) == REASON_CHANNEL
    assert blt.reusable_below_line(None) == {}


# ---------------------------------------------------------------------------
# Excel ของ ⑬
# ---------------------------------------------------------------------------

def _entry(name, products, top_rank=None, overall=None, score=0.3, **extra):
    return {"trend_name": name, "stream": "Search", "trend_top_rank": top_rank, "trend_overall_rank": overall, "tier": "t",
            "match_reason": "r", "brand_best_product": products[0] if products else None, "brand_best_score": score,
            "brand_best_rank_vs_market": 40 if products else None, "brand_best_percentile_vs_market": 99,
            "brand_n_skus_considered": 2, "market_best_product": "A - A1", "market_best_score": 0.4,
            "brand_top_matches": [{"rank_in_brand": i + 1, "product_name": p, "similarity": score - i / 100,
                                   "rank_vs_market": 40 + i, "category": "Skincare", "match_reason": f"why {p}"}
                                  for i, p in enumerate(products)], **extra}


def _below_line():
    return {"growth_line": 0.5,
            "trends": [{"overall_rank": 5, "stream": "Search", "trend": "Low", "matchable": True, "growth_short": 0.3},
                       {"overall_rank": 3, "stream": "Search", "trend": "Channel", "matchable": False, "growth_short": 0.7,
                        "reason": "เทรนด์ประเภทช่องทาง"},
                       {"overall_rank": 4, "stream": "Search", "trend": "OverN", "matchable": True, "growth_short": 0.6},
                       {"overall_rank": 1, "stream": "Search", "trend": "Top", "matchable": True, "growth_short": 0.9}],  # อยู่ในรายงานแล้ว = ข้าม
            "coverage": {"Search::Low": _entry("Low", ["Gel"], overall=5, score=0.25, below_line=True),
                         "Search::OverN": _entry("OverN", ["Cream", "Gel"], overall=4, score=0.35, below_line=True),
                         "Search::Top": _entry("Top", ["Cream"], overall=1, below_line=True)}}


def _sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def test_excel_lists_every_trend_with_in_report_column_and_report_trends_first(tmp_path, monkeypatch):
    from trendlab.supply import run_brand_coverage as rbc
    from openpyxl import load_workbook

    monkeypatch.setattr(rbc, "OUTPUTS", tmp_path)   # ไม่มีแผนที่ L2 ในโฟลเดอร์ = เกรดแบบเดิม
    report = {"Search::Top": _entry("Top", ["Cream"], top_rank=1, overall=1, score=0.2),
              "Search::Second": _entry("Second", ["Gel"], top_rank=2, overall=2, score=0.4)}
    path = tmp_path / "cov.xlsx"
    rbc.save_coverage_excel(path, "Zen", 2, 1000, report, urls={}, l2={}, market_tops={}, no_close={},
                            below_line=_below_line(), below_no_close={})
    wb = load_workbook(path)

    per_trend = _sheet(wb, "สรุปรายเทรนด์")
    assert [(r["อันดับเทรนด์"], r["เทรนด์"], r[rbc.IN_REPORT_COL]) for r in per_trend] == [
        (2, "Second", rbc.IN_REPORT_YES), (1, "Top", rbc.IN_REPORT_YES),          # ในรายงานก่อน ลำดับเดิม (คะแนนมากไปน้อย)
        (4, "OverN", rbc.IN_REPORT_OVER_N), (5, "Low", rbc.IN_REPORT_BELOW),      # นอกรายงาน: เลขต่อจากรายงานตามอันดับรวมของ ⑥
        (3, "Channel", rbc.IN_REPORT_NO_MATCH)]                                   # จับคู่ไม่ได้ = แถวบอกเหตุผลท้ายตาราง
    channel = per_trend[-1]
    assert channel["สถานะ"] == rbc.NO_MATCH_STATUS and "ช่องทาง" in channel["ระดับมาจาก"]

    products = _sheet(wb, "รายเทรนด์")
    assert [r["อันดับเทรนด์"] for r in products] == sorted(r["อันดับเทรนด์"] for r in products)   # แทรกตามอันดับ
    assert {r["เทรนด์"]: r[rbc.IN_REPORT_COL] for r in products}["Channel"] == rbc.IN_REPORT_NO_MATCH
    assert any(r["เทรนด์"] == "Low" and r["สินค้า"] == "Gel" for r in products)

    top5 = _sheet(wb, "Top 5 ต่อเทรนด์")
    assert [r["เทรนด์"] for r in top5] == ["Second", "Top", "OverN", "OverN", "Low"]
    assert top5[2]["เหตุผล"] == "why Cream"

    summary = {r["หัวข้อ"]: r["ค่า"] for r in _sheet(wb, "สรุป")}
    assert summary["จำนวนเทรนด์ทั้งหมดของรอบ"] == 5
    assert summary[f"เทรนด์ที่{rbc.IN_REPORT_COL}: {rbc.IN_REPORT_YES}"] == 2
    assert summary[f"เทรนด์ที่{rbc.IN_REPORT_COL}: {rbc.IN_REPORT_NO_MATCH}"] == 1
    assert summary["จำนวนเทรนด์ที่เทียบ"] == 4
    assert report["Search::Top"]["trend_top_rank"] == 1 and rbc.IN_REPORT_COL not in report["Search::Top"]   # ข้อมูลเดิมไม่ถูกแตะ


def test_excel_without_below_line_keeps_the_old_layout(tmp_path, monkeypatch):
    from trendlab.supply import run_brand_coverage as rbc
    from openpyxl import load_workbook

    monkeypatch.setattr(rbc, "OUTPUTS", tmp_path)
    path = tmp_path / "cov.xlsx"
    rbc.save_coverage_excel(path, "Zen", 2, 1000, {"Search::Top": _entry("Top", ["Cream"], top_rank=1)}, urls={}, l2={},
                            market_tops={}, no_close={})
    wb = load_workbook(path)
    for name in ("Top 5 ต่อเทรนด์", "รายเทรนด์", "สรุปรายเทรนด์"):
        assert rbc.IN_REPORT_COL not in [c.value for c in wb[name][1]]
    summary = {r["หัวข้อ"]: r["ค่า"] for r in _sheet(wb, "สรุป")}
    assert "จำนวนเทรนด์ทั้งหมดของรอบ" not in summary and summary["จำนวนเทรนด์ที่เทียบ"] == 1


def test_below_line_no_close_flags_apply_only_to_trends_shown(tmp_path, monkeypatch):
    from trendlab.supply import run_brand_coverage as rbc

    monkeypatch.setattr(rbc, "OUTPUTS", tmp_path)
    ag = {"category": "Skin Care", "top_n": 5, "in_main": 0, "min_required": 2, "ok": False}
    merged, no_close, trend_set, unmatched = rbc.merge_below_line(
        "Zen", {"Search::Top": _entry("Top", ["Cream"], top_rank=1)}, _below_line(), no_close={}, trend_set={("Search", "Top")},
        below_no_close={("Search", "Low"): ag, ("Search", "Top"): ag})
    assert no_close == {("Search", "Low"): ag}                 # "Top" อยู่ในรายงาน - ธงของ ⑫b ไม่ทับ
    assert trend_set == {("Search", "Top"), ("Search", "Low"), ("Search", "OverN")}
    assert [u["เทรนด์"] for u in unmatched] == ["Channel"]
    assert merged["Search::Low"]["trend_top_rank"] == 4 and merged["Search::OverN"]["trend_top_rank"] == 3


def test_load_previous_reasons_includes_below_line_trends(tmp_path):
    import json
    from trendlab.supply import run_brand_coverage as rbc

    data = {"coverage": {"Search::A": {"brand_top_matches": [{"product_name": "P1", "match_reason": "r1"}]}},
            "below_line": {"coverage": {"Search::B": {"brand_top_matches": [{"product_name": "P2", "match_reason": "r2"}]}}}}
    path = tmp_path / artifacts.brand_coverage("X")
    path.write_text(json.dumps(data), encoding="utf-8")
    assert rbc.load_previous_reasons(path) == {"Search::A": {"P1": "r1"}, "Search::B": {"P2": "r2"}}


def test_brand_trend_entry_ranks_brand_products_against_the_whole_market(monkeypatch):
    """ตัวคำนวณต่อเทรนด์ที่ย้ายออกจาก __main__: อันดับ/เปอร์เซ็นไทล์เทียบทั้งตลาด, top 5 ของตลาด, เหตุผลเดิมไม่เรียก LLM ซ้ำ"""
    from trendlab.supply import run_brand_coverage as rbc

    calls = []
    monkeypatch.setattr(rbc, "generate_match_reason", lambda profile, row: calls.append(row["product_name"]) or f"new {row['product_name']}")
    df = pd.DataFrame({"product_name": [f"P{i}" for i in range(6)], "brand": ["A", "Zen", "A", "Zen", "B", "B"],
                       "EM_L2": ["Skin"] * 6, "sale_price_thb": ["100"] * 6, "sold_count": [1.0] * 6,
                       "product_url": [None] * 6})
    sims = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4])
    market = {"df": df, "all_idx": list(df.index), "pos_of_idx": {i: i for i in df.index},
              "market_rows": [{"product_name": n, "brand": b, "group": "Skin", "sale_price_thb": 100.0}
                              for n, b in zip(df["product_name"], df["brand"])], "tier_key": None}
    entry, n_reused, _ = rbc.brand_trend_entry({"trend_name": "T", "stream": "Search"}, sims, market, "Zen", [1, 3], {"trend": "T"},
                                               {"category": "Skin", "reason": "r"}, {}, reuse={"P1": "old"}, fit_reasons=False)
    assert entry["trend_name"] == "T" and entry["brand_best_product"] == "P1"
    assert entry["brand_best_rank_vs_market"] == 2 and entry["brand_best_percentile_vs_market"] == round(5 / 6 * 100)
    assert [m["rank_vs_market"] for m in entry["brand_top_matches"]] == [2, 4]
    assert [m["match_reason"] for m in entry["brand_top_matches"]] == ["old", "new P3"] and calls == ["P3"] and n_reused == 1
    assert entry["market_best_product"] == "A - P0" and len(entry["market_top_matches"]) == 5
    assert entry["tier"] == "ตามทัน/มีของเข้าเทรนด์"


# ---------------------------------------------------------------------------
# 🆕 (2026-11-18) หมวดหลักของเทรนด์เลือกด้วยความคล้ายล้วน (ค่าเริ่มต้น) - LLM เป็นตัวเลือก (TREND_CATEGORY_METHOD=llm)
# ---------------------------------------------------------------------------

def _scored(groups):
    """สินค้าเรียงจากใกล้เทรนด์ที่สุด: groups = ["Deodorants", "Bath and Shower", ...]"""
    return [{"group": g, "brand": "B", "product_name": f"P{i}", "similarity": 1 - i / 1000} for i, g in enumerate(groups)]


def test_similarity_picks_the_category_holding_most_of_the_closest_products(monkeypatch):
    from trendlab.supply import trend_category as tc

    monkeypatch.delenv(tc.METHOD_ENV, raising=False)
    assert tc.category_method() == "similarity"
    scored = _scored(["Deodorants"] * 4 + ["Bath and Shower"] * 2 + ["Beauty and Personal Care"] * 5 + ["Skin Care"] * 89)
    out = tc.main_categories({"t": ({"trend": "Post-Workout"}, scored)}, labels_path=None, pool_fraction=0.11)
    # pool = 11 ชิ้นแรก: ถังชุด/เซ็ตทั่วไปมี 5 แต่ไม่นับ -> Deodorants 4
    assert out["t"]["category"] == "Deodorants" and out["t"]["source"] == "similarity"
    assert "4 จาก 11" in out["t"]["reason"]


def test_similarity_tie_goes_to_the_category_with_the_closer_product():
    from trendlab.supply import trend_category as tc

    ev = tc.build_evidence(_scored(["Hair Care", "Skin Care", "Skin Care", "Hair Care"]), 4)
    assert tc.by_similarity(ev)["category"] == "Hair Care"       # 2-2 เท่ากัน, Hair Care มีชิ้นอันดับ 1
    assert tc.by_similarity(tc.build_evidence(_scored(["Beauty and Personal Care"] * 3), 3)) is None


def test_llm_method_still_available_through_env(monkeypatch, tmp_path):
    from trendlab.supply import trend_category as tc

    monkeypatch.setenv(tc.METHOD_ENV, "llm")
    assert tc.category_method() == "llm"
    out = tc.main_categories({"t": ({"trend": "T"}, _scored(["Skin Care"] * 10))}, tmp_path / "labels.jsonl", pool_fraction=0.5, use_llm=False)
    assert out["t"]["source"] == "embedding_fallback"               # วิธีเดิม: ไม่มีคำตัดสินเก่า + ไม่เรียก LLM -> หมวดอันดับ 1 ของ embedding
