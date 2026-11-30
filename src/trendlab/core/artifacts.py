# -*- coding: utf-8 -*-
"""ชื่อไฟล์ผลลัพธ์ในโฟลเดอร์รอบ (`output/runs/<run_id>/`) ทั้งหมด - ที่เดียว (restructure Phase 2 + 5, 2026-11-30)

โค้ดทุกไฟล์อ้างชื่อไฟล์ผลลัพธ์ผ่านค่าที่นี่ (`from trendlab.core import artifacts` -> `artifacts.HIGHLIGHTS`)
`tests/test_artifacts.py` กันไม่ให้ชื่อไฟล์ถูกพิมพ์ตรงๆ ในโค้ด

🆕 Phase 5: ชื่อใหม่ขึ้นต้นด้วยขั้นที่สร้าง (ไม่ใช้เลข phase แล้ว) เรียงตามชื่อแล้วจับกลุ่มตามขั้นเอง:
    streams_   ①-⑤ / สายเทรนด์ไทย          forecast_  ⑦ ⑧-⑨ ⑥            supply_   ⑪ ⑫ ⑬
    insight_   ⑭-⑮ ㉒                       report_    ⑯ ⑰ ⑱              market_   ⑲            focus_  ㉔
ชื่อเดิม (phase1_... / phase6_...) อยู่ในคอมเมนต์ท้ายบรรทัด ; รอบเก่าแปลงชื่อด้วย `python scripts/migrate_runs.py`
ไม่อยู่ที่นี่: ข้อมูลนำเข้า (data/ -> core/paths.py) และ cache ข้ามรอบ (output/cache/)
"""

MANIFEST = "_manifest.json"                                  # ทุกขั้นบันทึกเวลา/โมเดล/hash ของรอบ (ชื่อไม่เปลี่ยน)

# --- ①-⑤ สายที่มาของเทรนด์ ------------------------------------------------------------------------
SEARCH_STREAM = "streams_search.json"                        # phase2_search_stream_result.json - สาย Search (รอบ worldwide)
SEARCH_CANDIDATES = "streams_search_candidates.csv"          # phase2_search_candidates.csv - จุดตรวจรายชื่อเทรนด์ก่อน ⑦
TREND_ORIGIN_XLSX = "streams_trend_origin.xlsx"              # phase2_trend_origin.xlsx - ที่มาของเทรนด์ (คำค้น -> ความต้องการ -> คีย์เวิร์ด)
TH_STREAM = "streams_thailand.json"                          # phase2_th_stream_result.json - สายเทรนด์ไทย (โหมด 1)
TH_TALK = "streams_thailand_talk.json"                       # phase2_th_talk.json - TikTok / Lemon8 ของสายไทย
TH_TRENDS_XLSX = "streams_thailand_trends.xlsx"              # phase2_th_trends.xlsx
PAPER_STREAM = "streams_paper.json"                          # phase1_paper_stream_result.json - สายเดิม (legacy) รอบเก่ายังอ่าน
SOCIAL_STREAM = "streams_social.json"                        # phase2_social_stream_result.json - legacy
NEWS_STREAM = "streams_news.json"                            # phase2_news_stream_result.json - legacy
NEWS_INTL_STREAM = "streams_news_intl.json"                  # phase2_news_intl_stream_result.json - legacy
NEWS_TH_STREAM = "streams_news_th.json"                      # phase2_news_th_stream_result.json - legacy
ALL_STREAMS_COMPARISON = "streams_comparison.json"           # phase2_all_streams_comparison.json
ALL_STREAMS_COMPARISON_MOCKUP = "streams_comparison_MOCKUP.json"         # phase2_all_streams_comparison_MOCKUP.json - legacy
PAPER_VS_BASELINE = "streams_paper_vs_baseline.json"         # phase1_vs_baseline_comparison.json - legacy
SOCIAL_VS_OTHERS = "streams_social_vs_others.json"           # phase2_social_vs_others_comparison.json - legacy
LLM_ANALYSIS_DEEPSEEK = "streams_llm_analysis_deepseek.json" # phase2_paper_social_llm_analysis_deepseek.json - legacy
CROSS_CATEGORY_DISCOVERY = "streams_cross_category_discovery.json"       # phase2_cross_category_discovery_result.json - ⑩ (legacy)

# --- ⑦ ⑧-⑨ ⑥ พยากรณ์ -----------------------------------------------------------------------------
FORECAST_DIR = "forecast_google_trends"                      # serpapi_forecast_run/ - โฟลเดอร์ย่อยของ ⑦
# ชื่อไฟล์ใน FORECAST_DIR ไม่เปลี่ยน: เขียนโดย common/trend_final_v2_subset.py ที่ต้องตรงต้นฉบับทุกตัวอักษร
FORECAST_MONTHLY = "step5a_monthly_trends.xlsx"              # ข้อมูล Google Trends รายเดือน
FORECAST_KEYWORDS = "step5b_df_keyword_processed.xlsx"       # คีย์เวิร์ดหลังประมวลผล
FORECAST_CLUSTERS = "step5c_df_cluster_forecast.xlsx"        # ผลพยากรณ์รายเทรนด์
FORECAST_CLUSTERS_TOP_GLOB = "step5c_df_cluster_forecast_top*.xlsx"


def forecast_clusters_top(n):
    """⑪ สำเนาผลพยากรณ์เฉพาะ Top N เทรนด์ (ใน FORECAST_DIR)"""
    return FORECAST_CLUSTERS.replace(".xlsx", f"_top{n}.xlsx")


FORECAST_MONTHLY_PATH = f"{FORECAST_DIR}/{FORECAST_MONTHLY}"
FORECAST_KEYWORDS_PATH = f"{FORECAST_DIR}/{FORECAST_KEYWORDS}"
FORECAST_CLUSTERS_PATH = f"{FORECAST_DIR}/{FORECAST_CLUSTERS}"
FORECAST = "forecast.json"                                   # phase2_paper_social_z_delta_result.json - ⑦ ผลพยากรณ์
LONGEVITY = "forecast_longevity.json"                        # phase2_longevity_cross_source_result.json
CATEGORY_OVERALL = "forecast_categories.json"                # phase2_category_overall_result.json - ⑧-⑨
GROWTH_SCORE = "forecast_growth_score.json"                  # phase2_growth_score_result.json - ⑥ คะแนนการเติบโต
RANK_SCORE = "forecast_rank_score.json"                      # phase2_rank_score_final_mode_result.json - ⑥ (ใช้คัด Top N)

# --- ⑪ ⑫ ⑬ ชั้นอุปทาน ---------------------------------------------------------------------------
HIGHLIGHTS = "supply_highlights.json"                        # phase3_trend_highlights_result.json - ⑪ จุดเด่น + Top N
SUPPLY_MATCH = "supply_matches.json"                         # phase3_scale_validation_nvidia_result.json - ⑫ จับคู่สินค้า
SUPPLY_MATCH_800 = "supply_matches_800.json"                 # phase3_scale_validation_800_result.json - legacy
SUPPLY_MATCH_WATSONS10K = "supply_matches_watsons10k.json"   # phase3_scale_validation_watsons10k_result.json - legacy
L2_MARKET_MAP = "supply_l2_market_map.json.gz"               # phase3_l2_market_map.json.gz - ความคล้าย x ยอดขาย ในหมวด L2
L2_MARKET_MAP_BELOW_LINE = "supply_l2_market_map_below_line.json.gz"     # phase3_l2_market_map_below_line.json.gz - ⑫b
BELOW_LINE_TRENDS = "supply_below_line_trends.json"          # phase3_below_line_trends.json - ⑫b เทรนด์นอกรายงาน
TREND_CATEGORIES_XLSX = "supply_trend_categories.xlsx"       # phase3_trend_categories.xlsx - เทรนด์ x หมวดสินค้า

BRAND_COVERAGE_PREFIX = "supply_brand_"                      # phase3_brand_coverage_ - ⑬ ต่อแบรนด์
BRAND_COVERAGE_GLOB = BRAND_COVERAGE_PREFIX + "*.json"


def brand_coverage(key):
    """⑬ ผลของแบรนด์ (key = ชื่อแบรนด์ที่แปลงเป็นชื่อไฟล์แล้ว)"""
    return f"{BRAND_COVERAGE_PREFIX}{key}.json"


# --- ⑭-⑮ ㉒ ---------------------------------------------------------------------------------------
STEPIC_RAW = "insight_stepic_raw.json"                       # phase4_stepic_raw_analysis.json
STEPIC_FINAL = "insight_stepic_final.json"                   # phase4_stepic_final_insight.json
TREND_ANALYSIS = "insight_trend_analysis.json"               # phase4_trend_analysis.json
MARKET_OVERVIEW = "insight_market_overview.json"             # phase4_market_overview.json
MASTER_REPORT = "insight_master_report.md"                   # phase4_master_trend_report.md
WEB_EVIDENCE = "insight_web_evidence.json"                   # phase4_web_evidence.json - ㉒ ข่าว/เว็บอ้างอิง

# --- ⑯ ⑰ ⑱ รายงาน ---------------------------------------------------------------------------------
REPORT_FILE_PREFIX = "report_"                               # phase6_ - ทุกไฟล์ของรายงาน ⑯ ⑰ ⑱ ขึ้นต้นด้วยค่านี้
REPORT_PDF_GLOB = REPORT_FILE_PREFIX + "*.pdf"
REPORT_CONTEXT = "report_context.json"                       # phase6_report_context.json
REPORT_ENRICHMENT = "report_enrichment.json"                 # phase6_report_enrichment.json
REPORT_ENRICHMENT_TH = "report_enrichment_TH.json"           # phase6_report_enrichment_TH.json
TREND_REPORT_PDF = "report_trends.pdf"                       # phase6_trend_report.pdf - ⑯
TREND_REPORT_PDF_TH = "report_trends_TH.pdf"                 # phase6_trend_report_TH.pdf
CATEGORY_DIVE_CONTEXT = "report_category_dive_context.json"  # phase6_category_dive_context.json
CATEGORY_DIVE_PDF = "report_category_dive.pdf"               # phase6_category_dive.pdf
CATEGORY_DIVE_PDF_TH = "report_category_dive_TH.pdf"         # phase6_category_dive_TH.pdf
GROWTH_METHOD_PDF = "report_growth_method.pdf"               # phase6_growth_method.pdf
GROWTH_METHOD_PDF_TH = "report_growth_method_TH.pdf"         # phase6_growth_method_TH.pdf
DISPLAY_NAMES = "report_display_names.json"                  # phase6_display_names.json
SOURCE_LINKS = "report_source_links.json"                    # phase6_source_links.json

BRAND_CONTEXT_PREFIX = "report_brand_context_"               # phase6_brand_context_
BRAND_CONTEXT_GLOB = BRAND_CONTEXT_PREFIX + "*.json"
BRAND_ENRICHMENT_PREFIX = "report_brand_enrichment_"         # phase6_brand_enrichment_
BRAND_ENRICHMENT_TH_GLOB = BRAND_ENRICHMENT_PREFIX + "*_TH.json"
BRAND_REPORT_PREFIX = "report_brand_"                        # phase6_brand_report_ - ⑰ PDF (ไฟล์ .pdf เท่านั้นที่ขึ้นต้นแบบนี้)
BRAND_CATEGORY_CONTEXT_PREFIX = "report_category_tiers_context_"   # phase6_brand_category_context_
BRAND_CATEGORY_REPORT_PREFIX = "report_category_tiers_"            # phase6_brand_category_report_ - ⑱ PDF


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
MARKET_REPORT_CONTEXT = "market_report_context.json"         # phase7_market_report_context.json
MARKET_REPORT_PDF = "market_report.pdf"                      # phase7_market_report.pdf
MARKET_REPORT_PDF_TH = "market_report_TH.pdf"                # phase7_market_report_TH.pdf
MARKET_FACTS = "market_facts.json"                           # phase7_market_facts.json
MARKET_QUESTIONS = "market_questions.json"                   # phase7_market_questions.json
MARKET_EVIDENCE = "market_evidence.json"                     # phase7_market_evidence.json
MARKET_FINDINGS = "market_findings.json"                     # phase7_market_findings.json

# --- ㉔ โหมดเจาะเรื่อง (รอบ focus_*) - ชื่อไม่เปลี่ยน ---------------------------------------------------
FOCUS_RESULT = "focus_result.json"
FOCUS_XLSX = "focus.xlsx"
FOCUS_REPORT_PDF = "focus_report.pdf"
FOCUS_REPORT_PDF_TH = "focus_report_TH.pdf"
