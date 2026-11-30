# -*- coding: utf-8 -*-
"""
🆕 (2026-11-25) สายเทรนด์ไทย v1 (tool/phase12_th_stream) - ทิศทางปีที่ 3-5 · ช่วง 80% · ไม่มีระดับ (stage) · โซเชียลเทียบเฉพาะชุดรายการเดียวกัน
· อ่าน cache Google Trends · ยอดขาย Konvy ต่อ 30 วัน

รัน: pytest main/tool/tests/test_th_stream.py -v
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TOOL_DIR = Path(__file__).resolve().parents[1]
for _p in (TOOL_DIR, TOOL_DIR / "phase12_th_stream", TOOL_DIR / "phase2_three_streams", TOOL_DIR / "phase10_ingest"):
    sys.path.insert(0, str(_p))

import signals as sg  # noqa: E402
import th_gt  # noqa: E402
import th_stream as ts  # noqa: E402


def test_direction():
    assert ts.direction(0.25) == "ขึ้น" and ts.direction(-0.2) == "ลง" and ts.direction(0.05) == "ทรงตัว"


def test_no_stage_in_stream():
    """🆕 (2026-11-27 เจ้าของงานสั่ง) เอาระดับ (stage) ออกจากสายไทยทั้งหมด"""
    import th_pipeline
    assert not hasattr(ts, "stage") and not hasattr(ts, "STAGES") and not hasattr(th_pipeline, "STAGE_EN")


def test_forecast_band_applied(monkeypatch):
    kw = pd.DataFrame({"keyword": ["a"], "thin": [False], "momentum": [np.log(1.5)],
                       **{f"pred_y{h}": [np.log(1.2)] for h in range(1, 6)}})
    monkeypatch.setattr(ts.gs, "predict_keywords", lambda s, m: kw)
    out = ts.forecast_table({}, {}, {h: (-0.1, 0.1) for h in range(1, 6)}).loc["a"]
    assert out["y1_pct"] == 20 and out["y1_low_pct"] == 8 and out["y1_high_pct"] == 32
    assert out["search_growth_12m_pct"] == 50 and out["y3_direction"] == "ขึ้น"


def test_gt_parse_drops_unfinished_month(tmp_path):
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"timeline_data": [
        {"date": "Sep 2026", "values": [{"extracted_value": 10}, {"extracted_value": 5}]},
        {"date": "Oct 2026", "values": [{"extracted_value": 20}, {"extracted_value": 0}]},
        {"date": "Nov 2026", "values": [{"extracted_value": 99}]}]}), encoding="utf-8")
    s = th_gt.parse(f, th_gt.last_full_month_of("2026-11"))
    assert s.tolist() == [15.0, 20.0] and s.index[-1] == pd.Timestamp("2026-10-01")


def test_konvy_units_per_30_days():
    h = pd.DataFrame({"_id": ["1", "1", "2", "3", "3"], "_obs_date": ["2026-10-06", "2026-11-05", "2026-11-05", "2026-10-06", "2026-11-05"],
                      "sold": ["100", "130", "50", None, "40"], "product_name": ["A", "A", "B", "C", "C"], "brand": "x"})
    p = sg.konvy_products(h).set_index("product_id")
    assert p.loc["1", "units_30d"] == 30 and pd.isna(p.loc["2", "units_30d"]) and pd.isna(p.loc["3", "units_30d"])
    assert bool(p.loc["2", "is_new"]) and not bool(p.loc["1", "is_new"])


def test_social_change_only_on_same_list():
    idx = pd.MultiIndex.from_tuples([("2026-11-20", "30|"), ("2026-11-25", "7|views|")], names=["_day", "_key"])
    counts = pd.DataFrame({"glow": [3, 5]}, index=idx)
    cols = {}
    sg._summarise("tiktok_videos", counts, cols)
    assert cols["tiktok_videos"]["glow"] == 5 and "tiktok_videos_change_pct" not in cols   # คนละชุดรายการ = ไม่เทียบ


def test_thai_profile_has_no_llm_and_matches_on_concept():
    sys.path.insert(0, str(TOOL_DIR / "phase3_supply_layer"))
    import extract_trend_highlights as eth
    p = eth.extract_highlight({"stream": "Thai", "Trend Name": "PDRN / salmon DNA", "Trend Name TH": "PDRN / แซลมอน",
                               "Key Benefits": "PDRN / salmon DNA"})
    assert p["trend_type"] == eth.TREND_TYPE_PRODUCT and "PDRN" in p["functional_consequence"]
    assert p["job_to_be_done"] == eth.NO_INFO and p["psychosocial_consequence"] == eth.NO_INFO


def test_thai_evidence_lines_use_numbers_not_llm_text():
    from common import evidence_gate as eg
    row = {"Trend Name": "Skin barrier", "Trend Name TH": "สกินแบริเออร์", "concept_id": "barrier", "Members": "skin barrier, สกินแบริเออร์",
           "Product Categories": ["Skin Care"], "Signals": {"konvy_speed": 309, "fda_last12": 120, "fda_growth_pct": 77}}
    text = "\n".join(eg.trend_evidence_lines(row))
    assert "skin barrier | สกินแบริเออร์" in text and "309" in text and "rising searches" not in text
    assert "stage" not in text.lower()          # 🆕 เจ้าของงานให้เอาระดับออก - ไม่ส่งให้ LLM ด้วย


def test_konvy_signal_off_by_default_and_not_in_evidence():
    """🆕 (2026-11-30 เจ้าของงานสั่ง) สัญญาณ Konvy ปิดในสายไทย (เปิดด้วย TREND_TH_KONVY_SIGNAL=1) - หลักฐาน STEPIC ไม่มีบรรทัด Konvy"""
    from common import evidence_gate as eg
    assert ts.KONVY_SIGNAL is False
    row = {"Trend Name": "Skin barrier", "Trend Name TH": "สกินแบริเออร์", "concept_id": "barrier", "Members": "skin barrier",
           "Product Categories": ["Skin Care"], "Signals": {"fda_last12": 120, "fda_growth_pct": 77}}
    text = "\n".join(eg.trend_evidence_lines(row))
    assert "Konvy" not in text and "120" in text
    with_konvy = {**row, "Signals": {**row["Signals"], "konvy_speed": 309}}
    assert "Konvy shop" in "\n".join(eg.trend_evidence_lines(with_konvy))


def test_short_year_env_override(monkeypatch):
    import importlib
    from common import horizons
    monkeypatch.setenv("TREND_SHORT_YEAR", "1")
    h = importlib.reload(horizons)
    assert h.SHORT_YEAR == 1 and h.SHORT_RANGE == "1" and h.LONG_RANGE == "2-5"
    monkeypatch.delenv("TREND_SHORT_YEAR")
    assert importlib.reload(horizons).SHORT_YEAR == 3


def test_thai_strings_cover_both_languages():
    sys.path.insert(0, str(TOOL_DIR / "phase6_pdf_report"))
    import thai_i18n
    assert set(thai_i18n.THAI_STRINGS["en"]) == set(thai_i18n.THAI_STRINGS["th"])
    rows = thai_i18n.thai_source_rows({"sources": {"thai": {"n_konvy": 200, "n_fda": 230, "fda_end": "2026-08",
                                                            "tiktok_rounds": 2, "lemon8_rounds": 1}}}, "th")
    assert len(rows) == 3 and "2026-08" in rows[1][1]


def test_llm_name_must_keep_concept_word():
    import th_text
    row = {"name_en": "PDRN / salmon DNA", "name_th": "PDRN / แซลมอน", "terms": ["pdrn", "salmon dna"]}
    assert th_text.name_ok("Salmon DNA Skincare", "สกินแคร์แซลมอน DNA", row)
    assert not th_text.name_ok("Glass Skin Revolution", "ผิวกระจก", row)          # ไม่มีคำหลัก + คำโฆษณา
    assert not th_text.name_ok("Top 10 PDRN Picks", "PDRN", row)                # มีตัวเลข


def test_seasonality_and_pattern_guard():
    import th_text
    idx = pd.date_range("2020-11-01", "2025-10-01", freq="MS")
    vals = [200 if d.month == 4 else 100 for d in idx]                          # เมษายนสูงทุกปี
    sf = th_text.seasonal_facts(pd.Series(vals, index=idx, dtype=float))
    assert sf["pattern_strength"] == "clear" and sf["peak_months"][0] == "April"
    facts, sf2 = th_text.pattern_facts({"name": "x", "name_en": "x", "l2": "Hair Care"}, pd.Series(vals, index=idx, dtype=float))
    assert any("Songkran" in e["event"] for e in facts["thai_calendar_in_peak_months"])
    good = {"en": "Searches usually peak in April, likely with Songkran.", "th": "การค้นหามักสูงสุดในเดือนเมษายน น่าจะเพราะสงกรานต์"}
    bad = {"en": "Searches peak in July.", "th": "สูงสุดในเดือนกรกฎาคม"}
    assert th_text.pattern_ok(good, facts, sf2) and not th_text.pattern_ok(bad, facts, sf2)
    flat = th_text.seasonal_facts(pd.Series(100.0, index=idx))
    assert flat["pattern_strength"] == "weak"
    assert th_text.fallback_pattern({}, flat)["en"].startswith("Thai searches for this trend have no clear")


def test_actual_yoy_three_years_matches_kpi_formula():
    sys.path.insert(0, str(TOOL_DIR / "phase6_pdf_report"))
    from charts import actual_yoy
    months = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13)][-60:]
    values = [10.0] * 24 + [20.0] * 12 + [30.0] * 12 + [60.0] * 12
    out = actual_yoy({"months": months, "values": values}, years=3)
    assert [m for m, _ in out] == [months[-25], months[-13], months[-1]]
    assert [v for _, v in out] == [round((21 / 11 - 1) * 100, 1), round((31 / 21 - 1) * 100, 1), round((61 / 31 - 1) * 100, 1)]
    assert actual_yoy({"months": months[:11], "values": values[:11]}) == []
    # 🆕 (2026-11-30) ค่าเริ่มต้น 5 ปี: ประวัติ 60 เดือน = แสดงเท่าที่มี 4 แท่ง ; 72 เดือน = 5 แท่ง
    assert len(actual_yoy({"months": months, "values": values})) == 4
    m72 = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13)][-72:]
    assert len(actual_yoy({"months": m72, "values": [10.0] * 12 + values})) == 5


def test_actual_yoy_skips_bars_on_near_zero_base():
    """🆕 (2026-11-30) ปีฐานที่การค้นหาเป็นศูนย์เกือบทั้งปีไม่แสดงแท่ง (เช่น PDRN เพิ่งมีคนค้น) แต่แท่งล่าสุดแสดงเสมอ"""
    sys.path.insert(0, str(TOOL_DIR / "phase6_pdf_report"))
    from charts import actual_yoy
    months = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13)][-72:]
    values = [0.0] * 36 + [0, 0, 0, 0, 5, 5, 5, 5, 5, 5, 5, 5] + [20.0] * 24        # ปีที่ 4 มีค่าแค่ 8 เดือน
    out = actual_yoy({"months": months, "values": values})
    assert [m for m, _ in out] == [months[-1]]                                       # เหลือแท่งล่าสุด (ฐาน = ปีที่ 5 เต็มปี)
    assert len(actual_yoy({"months": months, "values": [0.0] * 72})) == 1          # ศูนย์ทั้งหมด = แท่งล่าสุดแท่งเดียว


def test_talk_summary_numbers_must_come_from_facts():
    import th_talk
    facts = {"l2": "Hair Care", "fastest_rising_searches": [{"concept": "Dry shampoo", "growth_pct": 110}], "most_posted": [],
             "lemon8_mentions": 292, "tiktok_mentions": 30, "post_titles": []}
    assert th_talk.summary_ok({"en": "Dry shampoo searches grew 110%.", "th": "ดรายแชมพูโต 110%"}, facts)
    assert not th_talk.summary_ok({"en": "Dry shampoo searches grew 250%.", "th": "โต 250%"}, facts)


def test_driver_pages_off_in_real_reports():
    sys.path.insert(0, str(TOOL_DIR / "phase6_pdf_report"))
    import report_data
    assert report_data.SHOW_DRIVER_PAGES is False     # เจ้าของงานสั่งเอาหน้า แรงขับของเทรนด์ + เรื่องที่เกิดคู่กัน ออก (2026-11-25)
