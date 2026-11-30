# -*- coding: utf-8 -*-
"""
bootstrap — ตัวหาตำแหน่งโปรเจกต์ให้ทุกสคริปต์ใน src/trendlab/

ทำไมต้องมี: สคริปต์ใน src/trendlab/ อยู่ลึกไม่เท่ากัน (phase2_three_streams/social/ ลึก 3 ชั้น
ส่วน phase0_cleanup/ ลึก 1 ชั้น) การเขียน BASE_DIR = parent.parent แบบตายตัวเหมือนใน analysis/
เดิมจะพังทันทีที่ย้ายไฟล์ - ตัวนี้เดินขึ้นไปหาไฟล์ .env แทน จึงย้ายไฟล์ไปไหนก็ยังหาเจอ

🆕 (2026-09-11) `PROJECT_ROOT` กับ `OUTPUTS` เป็นคนละเรื่องกันตั้งใจ แยกออกจากกันเพราะเคยพังมาแล้ว:
`src/trendlab/` ถูกย้ายมาซ้อนอยู่ใต้โฟลเดอร์ `main/` (สำหรับแพ็กเป็นชุดที่ใช้จริงเฉพาะ v2) แต่ `trend_final.py`
(ห้ามแตะ ห้ามย้าย เด็ดขาด) ยังอยู่ที่ root เดิมเสมอ ไม่ได้ตามมาด้วย - สูตรเดิม `PROJECT_ROOT =
PROJECT_ROOT` ตรงๆ (fixed-depth) เลยคำนวณผิดทันทีที่ `src/trendlab/` ลึกกว่าเดิม 1 ชั้น ต้อง**เดินขึ้นไปหา
`trend_final.py` แบบ dynamic จริง** (เหมือน `data_prep/scrape_watsons.py`/`src/trendlab/notebooks/trend.ipynb`
ที่แก้ไปแล้วก่อนหน้านี้) แทน - ผลคือ **ไม่ต้องมีสำเนา `trend_final.py`/`trend_final_v2.py` ซ้ำอยู่ในหลาย
ที่เลย มีต้นฉบับที่เดียวจริงตลอด ไม่ว่า `src/trendlab/` จะถูกย้ายไปซ้อนลึกแค่ไหนก็ตาม**

ส่วน `OUTPUTS` ต้องอยู่ **ข้างๆ `src/trendlab/` เสมอ** (ไม่ใช่ข้างๆ `trend_final.py`) เพราะผลรันของ v2 ต้องอยู่
ด้วยกันกับโค้ดที่สร้างมันตอนย้ายทั้งชุด - เลยคำนวณจาก `PROJECT_ROOT` ตรงๆ (ไม่ผ่านการเดินขึ้นหา
`trend_final.py`) คนละสูตรกับ `PROJECT_ROOT` โดยเจตนา

🆕 (2026-09-22) สองย่อหน้าบนเป็นประวัติ - ตอนนี้ `PROJECT_ROOT` = `main/` เสมอ (ไม่เดินขึ้นไปหา `trend_final.py`
แล้ว) และ `tf` ชี้ไปที่ `common/trend_final_subset.py` (ส่วนที่ใช้จริงของ `trend_final.py` คัดลอกตรงตัว) - ทุกอย่าง
ที่ไปป์ไลน์ใช้อยู่ใน `main/` แล้ว ต้นฉบับไม่ถูกแก้ (ย้ายไปเก็บที่ `_archive/root_legacy_20260922/`) ดู
`tests/test_trend_final_subset.py`

🆕 (2026-09-12) `OUTPUTS` แยกเป็น**ต่อรอบ** (`output/runs/<run_id>/`) แล้ว ตามที่เจ้าของงานขอ - เดิมทุกรอบรัน
เขียนทับไฟล์ชื่อเดิมใน `output/` แบนๆ เห็นผลลัพธ์ปนกันหมดแยกไม่ออกว่ารอบไหน `<run_id>` มาจาก env
`TREND_RUN_ID` ที่ `main.py` ตั้งให้ครั้งเดียวตอนเริ่ม (หัวข้อ+วันเวลา) แล้วส่งต่อให้ทุก stage
subprocess ใช้ค่าเดียวกัน (เหมือน `TREND_TOPIC`/`TREND_YEARS`) - ถ้าไม่มี (รันสคริปต์เดี่ยวๆ เองโดยไม่
ผ่าน `main.py` และไม่ได้ตั้ง env เอง) fallback เป็น `adhoc_<timestamp>` ใหม่ทุกครั้ง (กันปนกับรอบจริง)
🆕 (2026-09-16) โฟลเดอร์ `adhoc_*` ที่ไม่มีไฟล์เลยจะลบตัวเองตอนจบโปรเซส (atexit + `os.rmdir`) - ดูเหตุผล
ที่ไม่ย้ายไปสร้างตอนเขียนไฟล์จริงแทน ในคอมเมนต์ตรงจุดที่ลงมือ (ใต้ `OUTPUTS.mkdir()`)
ถ้าจะซ่อมเฉพาะขั้นที่พังของรอบเดิม ให้ตั้ง `TREND_RUN_ID=<ชื่อโฟลเดอร์รอบนั้น>` เองก่อนรันสคริปต์นั้นตรงๆ
(main.py พิมพ์คำสั่งที่ต้องใช้ให้เองตอนพัง)

**ข้อยกเว้น:** ไฟล์ที่เป็น cache ข้ามรอบได้จริง (ไม่ขึ้นกับหัวข้อ) เช่น embedding ของแคตตาล็อกสินค้า
10,622 SKU ต้อง**ไม่**อยู่ใต้ `<run_id>` เพราะจะถูก re-embed ใหม่ทุกรอบ (เสีย NVIDIA API เปล่าๆ) - ใช้
`CHECKPOINTS` (แบนๆ อยู่นอก `<run_id>` เสมอ) แทน `OUTPUTS` สำหรับไฟล์ประเภทนี้โดยเฉพาะ

วิธีใช้ (2026-11-30 - แพ็กเกจติดตั้งแล้ว ไม่ต้องแก้ sys.path):

    from trendlab.common.bootstrap import PROJECT_ROOT, OUTPUTS, CHECKPOINTS, tf      # โค้ดเดิม - ยังใช้ได้
    from trendlab.core.run_context import OUTPUTS                                    # โค้ดใหม่ - import จากโมดูลจริง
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
