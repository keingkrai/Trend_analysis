# -*- coding: utf-8 -*-
"""ชื่อไฟล์ผลลัพธ์ในโฟลเดอร์รอบ (`output/<run_id>/`) ทั้งหมด - ที่เดียว (2026-11-30, restructure Phase 2)

โค้ดทุกไฟล์อ้างชื่อไฟล์ผลลัพธ์ผ่านค่าที่นี่ (`from trendlab.core import artifacts` -> `artifacts.HIGHLIGHTS`)
แทนการพิมพ์ชื่อไฟล์ตรงๆ - ชื่อยังเหมือนเดิมทุกตัวอักษร (รอบเก่า 31 รอบอ่านได้ตามเดิม) ; Phase 5 จะเปลี่ยนชื่อที่นี่ที่เดียว
แล้วแปลงรอบเก่าด้วยสคริปต์ - `tests/test_artifacts.py` กันไม่ให้ชื่อไฟล์ถูกพิมพ์ตรงๆ ในโค้ดอีก

ไม่อยู่ที่นี่: ข้อมูลนำเข้า (data/product/ -> core/paths.py) และ cache ข้ามรอบ (output/_checkpoints/)
"""

MANIFEST = "_manifest.json"                                  # ทุกขั้นบันทึกเวลา/โมเดล/hash ของรอบ

# --- ①-⑤ สายที่มาของเทรนด์ ------------------------------------------------------------------------
SEARCH_STREAM = "phase2_search_stream_result.json"           # สาย Search (รอบ worldwide)
SEARCH_CANDIDATES = "phase2_search_candidates.csv"           # จุดตรวจรายชื่อเทรนด์ก่อน ⑦
TREND_ORIGIN_XLSX = "phase2_trend_origin.xlsx"               # Excel ที่มาของเทรนด์ (คำค้น -> ความต้องการ -> คีย์เวิร์ด)
TH_STREAM = "phase2_th_stream_result.json"                   # สายเทรนด์ไทย (โหมด 1)
TH_TALK = "phase2_th_talk.json"                              # TikTok / Lemon8 ของสายไทย
TH_TRENDS_XLSX = "phase2_th_trends.xlsx"                     # Excel เทรนด์ไทย
PAPER_STREAM = "phase1_paper_stream_result.json"             # สายเดิม (legacy) - รอบเก่ายังอ่าน
SOCIAL_STREAM = "phase2_social_stream_result.json"           # สายเดิม (legacy)
NEWS_STREAM = "phase2_news_stream_result.json"               # สายเดิม (legacy)
NEWS_INTL_STREAM = "phase2_news_intl_stream_result.json"     # legacy
NEWS_TH_STREAM = "phase2_news_th_stream_result.json"         # legacy
ALL_STREAMS_COMPARISON = "phase2_all_streams_comparison.json"
ALL_STREAMS_COMPARISON_MOCKUP = "phase2_all_streams_comparison_MOCKUP.json"   # legacy
PAPER_VS_BASELINE = "phase1_vs_baseline_comparison.json"     # legacy
SOCIAL_VS_OTHERS = "phase2_social_vs_others_comparison.json" # legacy
LLM_ANALYSIS_DEEPSEEK = "phase2_paper_social_llm_analysis_deepseek.json"     # legacy
CROSS_CATEGORY_DISCOVERY = "phase2_cross_category_discovery_result.json"     # ⑩ (legacy)

# --- ⑦ ⑧-⑨ ⑥ พยากรณ์ -----------------------------------------------------------------------------
FORECAST_DIR = "serpapi_forecast_run"                        # โฟลเดอร์ย่อยของ ⑦
FORECAST_MONTHLY = "step5a_monthly_trends.xlsx"              # ข้อมูล Google Trends รายเดือน (ใน FORECAST_DIR)
FORECAST_KEYWORDS = "step5b_df_keyword_processed.xlsx"       # คีย์เวิร์ดหลังประมวลผล (ใน FORECAST_DIR)
FORECAST_CLUSTERS = "step5c_df_cluster_forecast.xlsx"        # ผลพยากรณ์รายเทรนด์ (ใน FORECAST_DIR)
FORECAST_CLUSTERS_TOP_GLOB = "step5c_df_cluster_forecast_top*.xlsx"


def forecast_clusters_top(n):
    """⑪ สำเนาผลพยากรณ์เฉพาะ Top N เทรนด์ (ใน FORECAST_DIR)"""
    return FORECAST_CLUSTERS.replace(".xlsx", f"_top{n}.xlsx")


FORECAST_MONTHLY_PATH = f"{FORECAST_DIR}/{FORECAST_MONTHLY}"
FORECAST_KEYWORDS_PATH = f"{FORECAST_DIR}/{FORECAST_KEYWORDS}"
FORECAST_CLUSTERS_PATH = f"{FORECAST_DIR}/{FORECAST_CLUSTERS}"
FORECAST = "phase2_paper_social_z_delta_result.json"         # ⑦ ผลพยากรณ์ (ชื่อเดิมมาจากยุค z-score)
LONGEVITY = "phase2_longevity_cross_source_result.json"      # ⑦ Longevity
CATEGORY_OVERALL = "phase2_category_overall_result.json"     # ⑧-⑨
GROWTH_SCORE = "phase2_growth_score_result.json"             # ⑥ คะแนนการเติบโต
RANK_SCORE = "phase2_rank_score_final_mode_result.json"      # ⑥ Rank Score (ใช้คัด Top N)

# --- ⑪ ⑫ ⑬ ชั้นอุปทาน ---------------------------------------------------------------------------
HIGHLIGHTS = "phase3_trend_highlights_result.json"           # ⑪ จุดเด่น + Top N
SUPPLY_MATCH = "phase3_scale_validation_nvidia_result.json"  # ⑫ จับคู่สินค้า
SUPPLY_MATCH_800 = "phase3_scale_validation_800_result.json"             # legacy
SUPPLY_MATCH_WATSONS10K = "phase3_scale_validation_watsons10k_result.json"  # legacy
L2_MARKET_MAP = "phase3_l2_market_map.json.gz"               # ⑫ ความคล้าย x ยอดขาย ในหมวด L2
L2_MARKET_MAP_BELOW_LINE = "phase3_l2_market_map_below_line.json.gz"     # ⑫b
BELOW_LINE_TRENDS = "phase3_below_line_trends.json"          # ⑫b เทรนด์นอกรายงาน
TREND_CATEGORIES_XLSX = "phase3_trend_categories.xlsx"       # Excel เทรนด์ x หมวดสินค้า

BRAND_COVERAGE_PREFIX = "phase3_brand_coverage_"             # ⑬ ต่อแบรนด์
BRAND_COVERAGE_GLOB = BRAND_COVERAGE_PREFIX + "*.json"


def brand_coverage(key):
    """⑬ ผลของแบรนด์ (key = ชื่อแบรนด์ที่แปลงเป็นชื่อไฟล์แล้ว)"""
    return f"{BRAND_COVERAGE_PREFIX}{key}.json"


# --- ⑭-⑮ ㉒ ---------------------------------------------------------------------------------------
STEPIC_RAW = "phase4_stepic_raw_analysis.json"
STEPIC_FINAL = "phase4_stepic_final_insight.json"
TREND_ANALYSIS = "phase4_trend_analysis.json"
MARKET_OVERVIEW = "phase4_market_overview.json"
MASTER_REPORT = "phase4_master_trend_report.md"
WEB_EVIDENCE = "phase4_web_evidence.json"                    # ㉒ ข่าว/เว็บอ้างอิง

# --- ⑯ ⑰ รายงาน ------------------------------------------------------------------------------------
REPORT_FILE_PREFIX = "phase6_"                               # ทุกไฟล์ของรายงาน ⑯ ⑰ ขึ้นต้นด้วยค่านี้
REPORT_PDF_GLOB = REPORT_FILE_PREFIX + "*.pdf"
REPORT_CONTEXT = "phase6_report_context.json"
REPORT_ENRICHMENT = "phase6_report_enrichment.json"
REPORT_ENRICHMENT_TH = "phase6_report_enrichment_TH.json"
TREND_REPORT_PDF = "phase6_trend_report.pdf"
TREND_REPORT_PDF_TH = "phase6_trend_report_TH.pdf"
CATEGORY_DIVE_CONTEXT = "phase6_category_dive_context.json"
CATEGORY_DIVE_PDF = "phase6_category_dive.pdf"
CATEGORY_DIVE_PDF_TH = "phase6_category_dive_TH.pdf"
GROWTH_METHOD_PDF = "phase6_growth_method.pdf"
GROWTH_METHOD_PDF_TH = "phase6_growth_method_TH.pdf"
DISPLAY_NAMES = "phase6_display_names.json"
SOURCE_LINKS = "phase6_source_links.json"

BRAND_CONTEXT_PREFIX = "phase6_brand_context_"
BRAND_CONTEXT_GLOB = BRAND_CONTEXT_PREFIX + "*.json"
BRAND_ENRICHMENT_PREFIX = "phase6_brand_enrichment_"
BRAND_ENRICHMENT_TH_GLOB = BRAND_ENRICHMENT_PREFIX + "*_TH.json"
BRAND_REPORT_PREFIX = "phase6_brand_report_"
BRAND_CATEGORY_CONTEXT_PREFIX = "phase6_brand_category_context_"
BRAND_CATEGORY_REPORT_PREFIX = "phase6_brand_category_report_"


def brand_context(key):
    """⑰ ข้อมูลรายงานแบรนด์"""
    return f"{BRAND_CONTEXT_PREFIX}{key}.json"


def brand_enrichment_th(key):
    """⑰ ข้อความภาษาไทยของรายงานแบรนด์"""
    return f"{BRAND_ENRICHMENT_PREFIX}{key}_TH.json"


def brand_report_pdf(key, suffix=""):
    """⑰ PDF รายงานแบรนด์ (suffix = "" อังกฤษ / "_TH" ไทย)"""
    return f"{BRAND_REPORT_PREFIX}{key}{suffix}.pdf"


def brand_category_context(key):
    """⑱ ข้อมูลรายงานหมวด x ระดับราคา (เลิกสร้างในไปป์ไลน์แล้ว สคริปต์ยังสร้างเองได้)"""
    return f"{BRAND_CATEGORY_CONTEXT_PREFIX}{key}.json"


def brand_category_report_pdf(key, suffix=""):
    """⑱ PDF รายงานหมวด x ระดับราคา"""
    return f"{BRAND_CATEGORY_REPORT_PREFIX}{key}{suffix}.pdf"


# --- ⑲ รายงานส่วนแบ่งตลาด (รอบ market_share_*) ---------------------------------------------------
MARKET_REPORT_CONTEXT = "phase7_market_report_context.json"
MARKET_REPORT_PDF = "phase7_market_report.pdf"
MARKET_REPORT_PDF_TH = "phase7_market_report_TH.pdf"
MARKET_FACTS = "phase7_market_facts.json"
MARKET_QUESTIONS = "phase7_market_questions.json"
MARKET_EVIDENCE = "phase7_market_evidence.json"
MARKET_FINDINGS = "phase7_market_findings.json"

# --- ㉔ โหมดเจาะเรื่อง (รอบ focus_*) ------------------------------------------------------------------
FOCUS_RESULT = "focus_result.json"
FOCUS_XLSX = "focus.xlsx"
FOCUS_REPORT_PDF = "focus_report.pdf"
FOCUS_REPORT_PDF_TH = "focus_report_TH.pdf"
