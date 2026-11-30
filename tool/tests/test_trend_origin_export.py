# -*- coding: utf-8 -*-
"""Excel ที่มา + รายละเอียดของแต่ละเทรนด์ (export_trend_origin.py, 🆕 2026-11-17) - รอบสังเคราะห์เล็กๆ ไม่เรียก API

รัน: pytest tool/tests/test_trend_origin_export.py -v
"""
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "phase9_search_stream"))

import pandas as pd

import export_trend_origin as ex

MONTHS_HIST = [f"{2021 + (9 + i) // 12}-{(9 + i) % 12 + 1:02d}" for i in range(60)]
MONTHS_FC = [f"{2026 + (9 + i) // 12}-{(9 + i) % 12 + 1:02d}" for i in range(60)]


def _dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def _cluster(name, base=60.0):
    levels = [base + 10 * y for y in range(1, 6)]
    return {"trend": name, "n_keywords": 2, "n_scored": 1,
            **{f"score_y{y}": 0.5 + 0.05 * y for y in range(1, 6)}, **{f"grade_y{y}": 3 for y in range(1, 6)},
            "forecast": {"base": base, "levels": levels, "change_pct": [round(((v + 1) / (base + 1) - 1) * 100, 1) for v in levels],
                         "low": [v * 0.9 for v in levels], "high": [v * 1.2 for v in levels],
                         "monthly": {"months": MONTHS_FC, "values": [50.0] * 60}},
            "history": {"months": MONTHS_HIST, "values": [40.0] * 60}}


def make_run(tmp_path, with_work=True):
    run = tmp_path / "run1"
    stream_trends = [
        {"Cluster ID": "S1", "Rank": 1, "Trend Name": "Sun Trend", "Cluster Size": 2, "Target": "people", "Key Benefits": "sun",
         "Outlook": "o", "Analysis (Thai)": "ก", "Link Path Ids": [1], "Product Categories": ["Sun Care"],
         "Source Themes": [{"category": "Beauty & Fitness", "theme": "Sun", "need": "กันแดด", "evidence": ["best sunscreen"]}]},
        {"Cluster ID": "S2", "Rank": 2, "Trend Name": "Weather Trend", "Cluster Size": 1, "Link Path Ids": [2], "Product Categories": ["Skin Care"],
         "Source Themes": [{"category": "News", "theme": "Weather", "need": "ปกป้องผิว", "evidence": ["ที ลม ฟ้า"]}]}]
    _dump(run / ex.STREAM_FILE, {
        "trends": stream_trends,
        "keywords": [{"Trend Name": "Sun Trend", "Search_Keywords": "best sunscreen, teeth whitening", "Product_Search_Keywords": "face sunscreen"},
                     {"Trend Name": "Weather Trend", "Search_Keywords": "weather skin care", "Product_Search_Keywords": ""}],
        "search_meta": {"n_queries": 3, "n_categories": 2, "n_lists": 4, "n_themes": 2, "n_linked": 2, "n_trends": 2, "places": ["TH", "WW"]}})
    if with_work:
        _dump(run / ex.WORK_DIR / "themes" / "Beauty_Fitness.json", {
            "themes": [{"name": "Sun", "name_th": "กันแดด", "about": "sunscreen searches", "ids": [1, 2]}],
            "queries": [{"query_norm": "best sunscreen", "query": "best sunscreen", "geos": "TH,WW", "max_value": 300, "value": "+300%"},
                        {"query_norm": "sunscreen kids", "query": "sunscreen kids", "geos": "WW", "max_value": 5400, "value": "Breakout"}]})
        _dump(run / ex.WORK_DIR / "themes" / "News.json", {
            "themes": [{"name": "Weather", "name_th": "อากาศ", "about": "weather alerts", "ids": [1]}],
            "queries": [{"query_norm": "ทีลมฟ้า", "query": "ที ลม ฟ้า", "geos": "TH", "max_value": 100, "value": "+100%"}]})
        _dump(run / ex.WORK_DIR / "links" / "Beauty_Fitness.json", [
            {"theme": "Sun", "path": 1, "cats": ["Sun Care"], "need": "กันแดด", "reason": "ค้นกันแดดโดยตรง", "evidence": ["best sunscreen"]}])
        _dump(run / ex.WORK_DIR / "links" / "News.json", [
            {"theme": "Weather", "path": 2, "cats": ["Skin Care"], "need": "ปกป้องผิว", "reason": "อากาศ", "evidence": ["ทีลมฟ้า"]}])
    _dump(run / ex.GROWTH_FILE, {
        "method": {"grade_floors": [0.8, 0.5, 0.2]},
        "clusters": [_cluster("Sun Trend"), _cluster("Weather Trend")],
        "keywords": [{"keyword": "best sunscreen", "thin": False, "last12_mean": 60.0, "prev12_mean": 30.0, "recent_mean": 65.0,
                      "year_ago_mean": 35.0, **{f"pred_y{y}": math.log(1.5) for y in range(1, 6)}, "score_y3": 0.8, "score_y5": 0.9,
                      "cluster_name": "Sun Trend"},
                     {"keyword": "teeth whitening", "thin": True, "last12_mean": 2.0, "prev12_mean": 1.0, "recent_mean": 2.0,
                      "year_ago_mean": 1.0, **{f"pred_y{y}": 0.1 for y in range(1, 6)}, "cluster_name": "Sun Trend"}]})
    _dump(run / ex.CONTEXT_FILE, {
        "meta": {"run_id": "run1", "topic": "beauty", "data_as_of": "Sep 2026"},
        "growth": {"all": [
            {"rank": 2, "name": "Sun Trend", "long_rank": 1, "above_line": True, "detail_rank": 1, "past_growth_pct": 50.0,
             "expected_pct": [14.7, 40.3, 79.4, 98.9, 127.1], "scores": [0.8, 0.8, 0.88, 0.9, 0.95], "cagr_pct": [14.7, 18.45, 21.5, 18.8, 17.8]},
            {"rank": 1, "name": "Weather Trend", "long_rank": 2, "above_line": False, "detail_rank": None, "past_growth_pct": 10.0,
             "expected_pct": [1, 2, 3, 4, 5], "scores": [0.4] * 5, "cagr_pct": [1, 1, 1, 1, 1]}]},
        "trends": [{"name": "Sun Trend", "l2": {"category": "Sun Care"}, "no_close_product": False,
                    "text_th": {"headline": "หัวข้อ", "trend": "คำอธิบาย", "insight": "ข้อสังเกต"},
                    "products": [{"name_full": "KA Sunscreen 50g", "brand": "KA", "store": "Konvy", "category": "Sun Care", "similarity": 0.355,
                                  "price_thb": 229.0, "unit_price": 4.58333, "unit_label": "g", "reason": "ใกล้", "product_url": "https://shop/ka"}]}]})
    return run


def _trends(run):
    return json.loads((run / ex.STREAM_FILE).read_text(encoding="utf-8"))["trends"]


def test_collect_themes_uses_one_based_ids_and_matches_cluster_size(tmp_path):
    run = make_run(tmp_path)
    themes, warnings = ex.collect_themes(run, _trends(run))
    assert warnings == []
    sun = themes["Sun Trend"][0]
    assert [q["query_norm"] for q in sun["queries"]] == ["sunscreen kids", "best sunscreen"]     # ids 1-based, เรียงตามที่ Google รายงานว่าขึ้นมากสุดก่อน
    assert sun["theme_th"] == "กันแดด" and sun["need"] == "กันแดด" and sun["reason"] == "ค้นกันแดดโดยตรง"
    assert ex.theme_stats(sun) == {"n": 2, "th": 1, "ww": 2, "breakout": 1, "evidence": 1}


def test_evidence_matches_ignoring_spaces_and_case(tmp_path):
    run = make_run(tmp_path)
    themes, _ = ex.collect_themes(run, _trends(run))
    weather = themes["Weather Trend"][0]
    assert ex.theme_stats(weather)["evidence"] == 1       # หลักฐาน 'ที ลม ฟ้า' (มีช่องว่าง) = คำค้น 'ทีลมฟ้า'
    assert ex._is_evidence({"query": "Best  Sunscreen"}, ["best sunscreen"])


def test_collect_themes_warns_when_rebuilt_size_differs(tmp_path):
    run = make_run(tmp_path)
    trends = _trends(run)
    trends[0]["Cluster Size"] = 5
    _, warnings = ex.collect_themes(run, trends)
    assert len(warnings) == 1 and "Sun Trend" in warnings[0] and "5" in warnings[0]


def test_missing_work_files_exit_with_message(tmp_path):
    run = make_run(tmp_path, with_work=False)
    with pytest.raises(SystemExit):
        ex.collect_themes(run, _trends(run))
    with pytest.raises(SystemExit):
        ex.build(run)


def test_keyword_rows_convert_log_to_percent_and_mark_thin(tmp_path):
    run = make_run(tmp_path)
    order = _trends(run)[:1]
    growth = json.loads((run / ex.GROWTH_FILE).read_text(encoding="utf-8"))
    rows = ex.keyword_rows(order, {"Sun Trend": {"rank": 2}}, growth["keywords"],
                           {"Sun Trend": {"Search_Keywords": "best sunscreen, teeth whitening, never scored"}})
    by = {r["คีย์เวิร์ด"]: r for r in rows}
    assert by["best sunscreen"]["คาดปี 1 (%)"] == 50.0 and by["best sunscreen"]["ใช้ให้คะแนน"] == "ใช่"
    assert by["teeth whitening"]["ใช้ให้คะแนน"] == "ไม่" and by["teeth whitening"]["ข้อมูลน้อยเกินไป"] == "ใช่"
    assert by["never scored"]["ใช้ให้คะแนน"] == "ไม่" and by["never scored"]["คาดปี 1 (%)"] is None


def test_forecast_rows_band_uses_same_plus_one_formula_as_report(tmp_path):
    run = make_run(tmp_path)
    cl = {c["trend"]: c for c in json.loads((run / ex.GROWTH_FILE).read_text(encoding="utf-8"))["clusters"]}
    g_by = {"Sun Trend": {"rank": 2, "expected_pct": [14.7, 40.3, 79.4, 98.9, 127.1], "cagr_pct": [14.7, 18.45, 21.5, 18.8, 17.8]}}
    rows = ex.forecast_rows(_trends(run)[:1], g_by, cl)
    y1 = rows[0]
    assert len(rows) == 5 and y1["ช่วงเดือนที่พยากรณ์"] == "2026-10 ถึง 2027-09"
    assert y1["คาดโตสะสมเทียบ 12 เดือนล่าสุด (%)"] == 14.7                     # ใช้ตัวเลขเดียวกับรายงาน
    assert y1["ช่วง 80% ต่ำสุด (%)"] == round(100 * ((70 * 0.9 + 1) / 61 - 1), 1)
    assert y1["ช่วง 80% สูงสุด (%)"] == round(100 * ((70 * 1.2 + 1) / 61 - 1), 1)
    assert y1["คะแนน (0-1)"] == 0.55 and y1["ระดับ (1-4)"] == 3


def test_monthly_frame_has_history_then_forecast_one_column_per_trend(tmp_path):
    run = make_run(tmp_path)
    cl = {c["trend"]: c for c in json.loads((run / ex.GROWTH_FILE).read_text(encoding="utf-8"))["clusters"]}
    g_by = {"Sun Trend": {"rank": 2}, "Weather Trend": {"rank": 1}}
    frame = ex.monthly_frame(_trends(run), g_by, cl)
    assert list(frame.columns) == ["เดือน", "ช่วง", "2. Sun Trend", "1. Weather Trend"]
    assert len(frame) == 120 and frame["ช่วง"].tolist() == ["จริง"] * 60 + ["พยากรณ์"] * 60
    assert frame["เดือน"].is_monotonic_increasing


def test_verdict_kind_colours():
    assert ex._verdict_kind("ตรง") == "ok" and ex._verdict_kind("ไม่ตรง") == "bad"
    assert ex._verdict_kind("อนุมานทางอ้อม") == "mid" and ex._verdict_kind("ตรงบางส่วน") == "mid" and ex._verdict_kind("") is None


def test_build_end_to_end_order_sheets_and_highlight(tmp_path):
    run = make_run(tmp_path)
    path, sizes, warnings = ex.build(run, use_audit=False)
    assert warnings == [] and path.name == ex.OUTPUT_FILE
    assert list(sizes) == [ex.SHEET_README, ex.SHEET_SUMMARY, ex.SHEET_THEMES, ex.SHEET_QUERIES, ex.SHEET_KEYWORDS, ex.SHEET_FORECAST,
                           ex.SHEET_MONTHLY, ex.SHEET_TEXT, ex.SHEET_PRODUCTS]      # ไม่มีไฟล์ข่าว/ผลตรวจ = ไม่มีชีตนั้น
    summary = pd.read_excel(path, sheet_name=ex.SHEET_SUMMARY)
    assert summary["เทรนด์"].tolist() == ["Weather Trend", "Sun Trend"]       # เรียงตามอันดับในรายงาน ไม่ใช่รหัสต้นน้ำ
    sun = summary[summary["เทรนด์"] == "Sun Trend"].iloc[0]
    assert sun["รหัสต้นน้ำ"] == "S1" and sun["คำค้นต้นทาง (คำ)"] == 2 and sun["ในนั้นเป็น Breakout (คำ)"] == 1
    assert sun["คาดโตสะสมปี 3 (%)"] == 79.4 and sun["เหนือเส้นตลาดปี 3"] == "ใช่" and sun["มีหน้ารายละเอียดในรายงาน ⑯"] == "ใช่"
    assert sun["หมวดสินค้าหลักที่เทียบ (L2)"] == "Sun Care" and sun["ทางโยงสู่ความงาม"] == "ความงามตรงๆ"
    assert "คำตัดสินชื่อเทรนด์ (AI ตรวจ)" not in summary.columns
    queries = pd.read_excel(path, sheet_name=ex.SHEET_QUERIES)
    assert len(queries) == 3 and queries["AI ยกเป็นหลักฐาน"].fillna("").tolist().count("ใช่") == 2
    from openpyxl import load_workbook
    ws = load_workbook(path)[ex.SHEET_QUERIES]
    flagged = [r for r in ws.iter_rows(min_row=2) if r[9].value == "ใช่"]
    assert flagged and all(c.fill.fgColor.rgb.endswith(ex.EVIDENCE_FILL) for c in flagged[0])
    assert ws.freeze_panes == "D2" and ws.auto_filter.ref == ws.dimensions


def test_build_with_audit_adds_sheet_and_summary_column(tmp_path):
    run = make_run(tmp_path)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(["#", "เทรนด์", "ใช้เกรดลูกค้า (เหนือเส้นตลาด)", "คำตัดสิน", "เหตุผล", "ข้อเสนอ"])
    ws.append([1, "Sun Trend", "ใช่", "ตรง", "คำค้นตรง", "เก็บ"])
    ws.append([2, "Weather Trend", "ไม่", "อนุมานทางอ้อม", "พยากรณ์อากาศ", "เก็บ + หมายเหตุ"])
    note = wb.create_sheet("วิธีอ่าน")
    note.append(["ตรวจเทรนด์ของรอบ run1 (2 เทรนด์) เมื่อ 2026-11-12"])
    audit_file = tmp_path / "trend_name_audit.xlsx"
    wb.save(audit_file)
    path, sizes, _ = ex.build(run, audit_path=audit_file)
    assert sizes[ex.SHEET_AUDIT] == 2
    summary = pd.read_excel(path, sheet_name=ex.SHEET_SUMMARY).set_index("เทรนด์")
    assert summary.loc["Sun Trend", "คำตัดสินชื่อเทรนด์ (AI ตรวจ)"] == "ตรง"
    readme = pd.read_excel(path, sheet_name=ex.SHEET_README)
    assert any("2026-11-12" in str(v) for v in readme["ค่า"])


def test_find_audit_requires_matching_run_id(tmp_path):
    from openpyxl import Workbook
    folder = tmp_path / "_experiments" / "trend_name_audit_20261112"
    folder.mkdir(parents=True)
    wb = Workbook()
    wb.active.append(["#"])
    wb.create_sheet("วิธีอ่าน").append(["ตรวจเทรนด์ของรอบ run1 เมื่อ 2026-11-12"])
    wb.save(folder / "trend_name_audit.xlsx")
    assert ex.find_audit(tmp_path, "run1") == folder / "trend_name_audit.xlsx"
    assert ex.find_audit(tmp_path, "other_run") is None
