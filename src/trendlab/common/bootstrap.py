# -*- coding: utf-8 -*-
"""
bootstrap - ทางเข้าชื่อเดิมของค่าร่วมทุกขั้น (re-export) ; โค้ดจริงอยู่ในโมดูลด้านล่าง (restructure Phase 3)

    from trendlab.common.bootstrap import OUTPUTS, CHECKPOINTS, tf, use_bedrock     # โค้ดเดิม - ใช้ได้ต่อ
    from trendlab.core.run_context import OUTPUTS                                   # โค้ดใหม่ - import จากโมดูลจริง

ค่าหลัก:
- `OUTPUTS` = โฟลเดอร์ของรอบ output/runs/<TREND_RUN_ID>/ (core.run_context) ; ไม่ตั้ง TREND_RUN_ID (รันสคริปต์เดี่ยว) =
  output/scratch/adhoc_<เวลา>/ ที่ลบตัวเองตอนจบถ้ายังว่าง ; ซ่อมเฉพาะขั้นที่พังของรอบเดิม = ตั้ง TREND_RUN_ID=<รอบนั้น> แล้วรันขั้นนั้น
- `CHECKPOINTS` = output/cache/ - cache ข้ามรอบ (เช่น embedding แค็ตตาล็อกสินค้า) ห้ามเก็บใต้รอบ ไม่งั้น embed ใหม่ทุกรอบ (เสีย API)
- `PROJECT_ROOT` = main/ (core.paths) ; `ENV_FILE` = .env ที่โหลด (TREND_ENV_FILE > main/.env > โฟลเดอร์แม่ - core.env)
- `tf` = common/trend_final_subset.py ส่วนที่ใช้จริงของ trend_final.py คัดลอกตรงตัว (ตรวจด้วย tests/test_trend_final_subset.py)
- `use_bedrock()` ฯลฯ ตัวสลับ LLM (core.llm) · อันดับ ⑥ / Top N (core.trend_selection) · _manifest.json ของรอบ (core.manifest)

ลำดับ import เท่าเดิม: โฟลเดอร์รอบ (อ่าน TREND_RUN_ID ก่อนโหลด .env) -> .env -> tf -> manifest (atexit) -> ที่เหลือ
ประวัติ: CHANGELOG.md ; หัวไฟล์ฉบับเดิมอยู่ที่ docs/history/file_headers_2026-11-30.md
"""

# 🆕 (2026-11-30) restructure Phase 3: โค้ดย้ายไปแยกโมดูลแล้ว - ไฟล์นี้ re-export ชื่อเดิมทั้งหมดให้โค้ดเก่า
# `from trendlab.common.bootstrap import X` ใช้ได้เหมือนเดิม ; โค้ดใหม่ให้ import จากโมดูลจริงตรงๆ:
#   core.env (.env) · core.run_context (OUTPUTS / CHECKPOINTS / prompt_run_config / refresh_source_dir)
#   core.manifest (_manifest.json) · core.trend_selection (อันดับ / Top N) · core.llm (use_bedrock ... / safe_json_parse / tf)
#   common.trend_graph · forecast.longevity · legacy.stream_steps (ขั้นของ 3 สายเดิม)
# ลำดับ import ตรงกับเดิม: โฟลเดอร์รอบ (TREND_RUN_ID อ่านก่อนโหลด .env) -> .env -> tf -> manifest (atexit) -> ที่เหลือ
# ruff: noqa: F401
from trendlab.core.paths import OUTPUT_ROOT, PACKAGE_DIR, PROJECT_ROOT
from trendlab.common.horizons import LONG_YEAR, SHORT_YEAR
from trendlab.core.run_context import (
    CHECKPOINTS, OUTPUTS, REFRESH_ENV, TOOL_DIR, WORKSPACE, _OUTPUT_ROOT, _RUN_ID,
    prompt_run_config, refresh_source_dir,
)
from trendlab.core.env import (
    ENV_FILE, _find_env_file, load_dotenv,
)
from trendlab.core.llm import (
    tf, NEMOTRON_ULTRA, _BedrockChat, _BedrockChoice, _BedrockClientShim, _BedrockCompletions,
    _BedrockMessage, _BedrockResponse, _BedrockUsage, _REASONING_MODEL_PREFIXES, _REASONING_TOKEN_ALLOWANCE, _is_usable_json,
    _original_tf_safe_json_parse, safe_json_parse, strip_gemma_thought, use_bedrock, use_deepseek, use_deepseek_nvidia,
    use_gemini, use_gemma, use_nvidia, use_typhoon,
)
from trendlab.core.manifest import (
    STAGE_IO_MAP, _MODELS_USED_THIS_STAGE, _sha256_file, _write_stage_manifest, record_model_used,
)
from trendlab.core.trend_selection import (
    GROWTH_LINE, RANK_SCORE_FILE, TOP_K_PER_HORIZON, TOP_N_TRENDS_DEFAULT, collect_detail_and_top_k, collect_top_n_with_matchable_data,
    get_top_n_trends, load_ranked_trends, select_top_trends,
)
from trendlab.common.trend_graph import (
    _normalize_entity, build_trend_graph,
)
from trendlab.forecast.longevity import (
    LONGEVITY_BANDS, LONGEVITY_WEIGHTS, _MATURE_ACTIVES, _NOVELTY_NAME_SIGNALS, _NOVEL_ACTIVES, _longevity_band,
    compute_longevity, novelty_headwind, recompute_longevity_score,
)
from trendlab.legacy.stream_steps import (
    MAX_ASSERTED_HALLUCINATIONS, MIN_CLUSTERS, MIN_SCRAPED, MIN_TRIPLETS, SELECTION_CRITERIA_NEWS, SELECTION_CRITERIA_PAPER,
    SELECTION_CRITERIA_SHARED, _COMPARATIVE_TIER_DELTA, _PER_DOC_TRIPLET_PROMPT, _comparative_longevity_pass, _original_generate_trend_report, check_minimum_evidence,
    evidence_in_document, extract_beauty_triplets, extract_strategic_keywords, extract_triplets_per_document, generate_trend_report, generate_trend_report_mapreduce,
    generate_trend_report_with_retry, scrape_article, select_top_news, summarize_article_for_report, summarize_trend_clusters, verify_report_against_source,
)
