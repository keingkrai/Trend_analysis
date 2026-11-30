# src/trendlab/

โค้ดของไปป์ไลน์ทั้งหมดเป็นแพ็กเกจ Python ชื่อ `trendlab` — วิธีติดตั้ง การใช้งาน และสถาปัตยกรรมอยู่ใน [README.md](../../README.md) ที่โฟลเดอร์บนสุด

🆕 (2026-11-30) ย้ายจาก `tool/phaseN_*` มาเป็นโฟลเดอร์ตามหน้าที่ (restructure Phase 1 - ดู [docs/restructure_plan.md](../../docs/restructure_plan.md))
ทุกไฟล์ import กันด้วยชื่อเต็ม `from trendlab.<โฟลเดอร์> import <ไฟล์>` ไม่ต้องแก้ `sys.path` และ path ของโฟลเดอร์ทั้งหมดมาจาก `core/paths.py`

ติดตั้งครั้งเดียว: `pip install -e . --no-deps` (จากโฟลเดอร์ main/) · รันไฟล์ใดไฟล์หนึ่ง: `python -m trendlab.<โฟลเดอร์>.<ไฟล์> [ตัวเลือก]`

| โฟลเดอร์ | เดิม | มีอะไร |
|---|---|---|
| `core/` | – | `paths.py` ตำแหน่งโฟลเดอร์ทั้งหมด (PROJECT_ROOT, CONFIG_DIR, DATA_DIR, PRODUCT_DIR, OUTPUT_ROOT, CHECKPOINTS_DIR) · `env.py` โหลด `.env` · `run_context.py` OUTPUTS / CHECKPOINTS / หัวข้อ-จำนวนปี / รอบต้นทางของโหมดอัปเดต · `manifest.py` `_manifest.json` ของรอบ · `trend_selection.py` อันดับ ⑥ + Top N · `llm.py` ตัวสลับ LLM (`use_bedrock` ...) + `safe_json_parse` + `tf` · `artifacts.py` ชื่อไฟล์ผลลัพธ์ในโฟลเดอร์รอบทั้งหมด (`artifacts.HIGHLIGHTS`, `artifacts.brand_report_pdf(...)`) - ห้ามพิมพ์ชื่อไฟล์ผลลัพธ์ตรงๆ ในโค้ด (`tests/test_artifacts.py` ตรวจ) |
| `common/` | `tool/common/` | `bootstrap.py` (ตั้งแต่ Phase 3 เหลือแค่ re-export ชื่อเดิมจาก `core/*` ให้โค้ดเก่า - โค้ดใหม่ import จาก `core/` ตรงๆ), `trend_graph.py` (กราฟจาก triplet), `streams.py` (รายชื่อสาย ①-⑤), `horizons.py`, `serpapi_keys.py`, `evidence_gate.py`, `match_quality.py`, `th_concepts.py` (ตัวจับคำ concept ไทย), `trend_final_subset.py` / `trend_final_v2_subset.py` (ส่วนที่ใช้จริงของต้นฉบับ - คัดลอกตรงตัว) |
| `sources/` | `tool/phase10_ingest/` + `tool/product/` | `ingest.py` ㉓ รับไฟล์ scrape · `catalogs/` สร้างแค็ตตาล็อก Konvy (`build_konvy_catalog.py`, `build_market_catalog.py`), จัดหมวด Euromonitor (`euromonitor_mapping.py`, `classify_products_llm.py`), ขนาดสินค้า (`size_standardiser.py`) — ไฟล์ข้อมูลอยู่ที่ `data/reference/` + `data/catalogs/` (ดู data/README.md) |
| `concepts/` | `tool/phase11_concepts/` | ตรวจ/ทบทวนพจนานุกรม concept ไทย (`coverage.py`, `llm_check.py`, `apply_review.py`) |
| `streams/thailand/` | `tool/phase12_th_stream/` | โหมด 1 สายเทรนด์ไทย: Google Trends ไทย (`th_gt.py`), โมเดลไทย (`th_pool.py` + `th_pool/`), สัญญาณ อย./Konvy (`signals.py`), TikTok/Lemon8 (`th_talk.py`), ข้อความ (`th_text.py`) → `th_stream.py` |
| `streams/search/` | `tool/phase9_search_stream/` | ①-⑤ สาย Search: `rising.py` ดึงคำค้นกำลังขึ้น, `themes.py` จัดหัวข้อ, `search_stream.py` · `export_trend_origin.py` Excel ที่มาของเทรนด์ |
| `forecast/` | `tool/phase2_three_streams/` | ⑦ `fetch_trends_worldwide_serpapi.py`, ⑧-⑨ `run_category_aggregation.py`, ⑥ `rank_trends.py` + `growth_score.py`, โมเดลกลาง `growth_pool.py` (+ `growth_pool/`) |
| `supply/` | `tool/phase3_supply_layer/` | ⑪ `extract_trend_highlights.py`, ⑫ `validate_at_scale_nvidia.py` (+ `match_supply.py`, `trend_category.py`, `l2_market_map.py`), ⑫b `below_line_trends.py`, ⑬ `run_brand_coverage.py` + เกรด (`category_fit.py`, `price_tiers.py`, `unit_price_tiers.py`, `sales_level.py`) |
| `insight/` | `tool/phase5_report/` | ⑭-⑮ `run_stepic_report.py` (+ `stepic_evidence.py`), ㉒ `web_evidence.py` |
| `reports/` | `tool/phase6_pdf_report/` | 🆕 (Phase 6) แยกตามรายงาน: `trend/` ⑯ (`build_pdf_report.py`, `report_data.py`, หน้าคุย/ลิงก์/หน้าไทย, เอกสารวิธีการ `build_method_page.py`) · `category_dive/` เล่มเจาะรายหมวด (`build_category_dive.py`) · `brand/` ⑰ ⑱ (`build_brand_report.py`, `brand_data.py` เกรด, `l2_map.py` กราฟ L2) · `shared/` ใช้ร่วม: แปลงเป็น PDF/PowerPoint (`render.py`, `pptx_export.py`), กราฟ (`charts.py`), ข้อความ/คำแปล (`i18n.py`, `thai_i18n.py`, `plain_text.py`, `enrich.py`) · `checks/` ตรวจภาษารายงาน (`lint_report_language.py`) + ชุดทดสอบผู้อ่าน · `templates/` + `assets/` ใช้ร่วมทุกรายงาน |
| `market_report/` | `tool/market_report/` | ⑲ รายงานส่วนแบ่งตลาด `build_market_report.py` (+ facts / questions / search / synthesis) |
| `focus/` | `tool/phase13_focus/` | โหมด 4 เจาะเรื่อง ㉔ `focus.py` + `build_focus_report.py` |
| `export/` | `tool/phase8_llm_export/` | ⑳ `export_llm_data.py` ส่งออกให้ LLM (brief / CSV / SQLite / Excel) |
| `legacy/` | หลายที่ | ไม่รันในไปป์ไลน์แล้วแต่เก็บไว้ (เจ้าของงานเลือก 2026-11-30): สาย Paper (`paper/`), Social (`social/`), News (`news/`), ⑩ `cross_category_discovery.py`, แค็ตตาล็อก Boots/Sasa/Eve (`catalogs/`), ตัวตรวจ ⑫ รุ่นเก่า |

เทสต์อยู่ที่ `tests/` (โฟลเดอร์บนสุด) — `python -m pytest -q` · งานทดลองรันครั้งเดียวอยู่ที่ `scripts/experiments/`
