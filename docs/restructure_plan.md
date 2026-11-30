# แผนปรับโครงสร้าง repo (เริ่ม 2026-11-30)

branch `restructure` · จุดย้อนกลับ = tag `pre-restructure`
กติกา: ทุก Phase ต้องผ่านเทสต์ครบ (ฐาน = 966 passed, 1 skipped ; `python -m pytest -q`) ก่อนไปต่อ, 1 Phase = 1+ commit

## การตัดสินใจของเจ้าของงาน (2026-11-30)

1. โค้ดสายเดิม (Paper / Social / News / ⑩ / แค็ตตาล็อก Boots-Sasa-Eve) → **เก็บไว้** ใน `src/trendlab/legacy/` ไม่ลบ
2. ไฟล์ผลลัพธ์ของรอบเก่าใน `output/` → **แปลงเป็นชื่อใหม่** ด้วยสคริปต์ migrate (Phase 5)
3. ชื่อแพ็กเกจ → `trendlab`

## โครงสร้างเป้าหมาย

```
main/
├─ pyproject.toml          (แทน requirements.txt + pytest/ruff + คำสั่ง `trend`)
├─ main.py                 ตัวเรียกบางๆ -> trendlab.cli (เมนู 1-4 เดิม)
├─ src/trendlab/
│  ├─ cli.py   modes/ (thai, refresh, brand, focus)
│  ├─ core/    paths, run_context, settings, llm, serpapi_keys, embeddings, artifacts (ชื่อไฟล์ผลลัพธ์ทั้งหมด)
│  ├─ sources/ ingest, google_trends, lemon8, tiktok, fda, catalogs/
│  ├─ streams/ thailand/, search/
│  ├─ concepts/  forecast/  supply/  insight/  export/
│  ├─ reports/ (Phase 1 ยังแบน - แตกเป็น common/ trend/ brand/ ใน Phase 6) + market_report/ + focus/
│  └─ legacy/  สาย paper / social / news, ⑩, แค็ตตาล็อกที่เลิกใช้ (อยู่ในแพ็กเกจให้ import ได้)
├─ config/
├─ data/      reference/ catalogs/ inbox/ history/
├─ output/    runs/<run_id>/  cache/  scratch/
├─ tests/     unit/ integration/ fixtures/
├─ scripts/   งานรันครั้งเดียว (backtest, lead_lag, validate_*)
└─ notebooks/ docs/
```

กฎตั้งชื่อ: โค้ดภาษาอังกฤษ snake_case (คอมเมนต์/README ไทยได้) · โฟลเดอร์ตามหน้าที่ ไม่ใช้เลข phase ·
เลขขั้น ①-㉔ เป็นป้ายใน registry ของขั้น · ผลในรอบเป็นไฟล์แบนขึ้นต้นด้วยขั้น เช่น `runs/<id>/supply_highlights.json` (Phase 5 - เจ้าของงานเลือกแทนโฟลเดอร์ย่อย) ·
ชื่อรอบ `<mode>_<zone>_<YYYYMMDD_HHMMSS>` (เตรียมเทรนด์รายโซน)

## Phase

| Phase | งาน | สถานะ |
|---|---|---|
| 0 | commit งานค้าง + tag + เทสต์ฐาน + smoke test เมนู/โหมด | ✅ 2026-11-30 |
| 1 | `pyproject.toml` + ย้าย `tool/*` -> `src/trendlab/` (git mv) + เลิก `sys.path.insert` (~170 จุด) + `core/paths.py` + ข้อมูล `tool/product` -> `data/product` + legacy เข้า `trendlab/legacy/` เลย (ไม่ย้าย 2 รอบ) | ✅ 2026-11-30 |
| 2 | `core/artifacts.py` - ชื่อไฟล์ผลลัพธ์ของรอบทั้งหมด (~75 ชื่อ + ตัวสร้างชื่อต่อแบรนด์) ที่เดียว ชื่อยังเดิม ; แทน 260+ จุดในโค้ด ; `tests/test_artifacts.py` กันพิมพ์ชื่อตรงๆ (เทสต์อื่นยังใช้ชื่อตรงๆ = ตัวยืนยันว่าชื่อไม่เปลี่ยน -> ย้ายไปใช้ artifacts ใน Phase 5) | ✅ 2026-11-30 |
| 3 | แตก `common/bootstrap.py` (2,848 -> 87 บรรทัด re-export) -> `core/env` `core/run_context` `core/manifest` `core/trend_selection` `core/llm` + `common/trend_graph` + `forecast/longevity` + `legacy/stream_steps` (ย้ายโค้ดตรงตัว ลำดับ import เดิม) ; โค้ดที่ import จาก bootstrap ยังไม่แก้ (ทยอยเปลี่ยนเป็น import จากโมดูลจริงทีหลัง) | ✅ 2026-11-30 |
| 4 | `data/product` -> `data/reference/` + `data/catalogs/` ; `output/` -> `runs/` (13 รอบจริง) + `cache/` (เดิม `_checkpoints`, แคช embedding อ่านได้ครบ 22,392 ไม่ต้อง embed ใหม่) + `scratch/` (adhoc, รอบทดสอบ, ทดลอง, สำรอง, review) ; ชื่อไฟล์ข้อมูล + โฟลเดอร์ทั้งหมดใน `core/paths.py` ; path ของ Web_Scraping -> `core/paths.WEB_SCRAPING_DIR` (env `TREND_WEB_SCRAPING_DIR`) ; แก้ `notebooks/backtest.ipynb` ให้ใช้แพ็กเกจ | ✅ 2026-11-30 |
| 5 | ชื่อไฟล์ผลลัพธ์ใหม่แบบแบน ขึ้นต้นด้วยขั้น (`streams_` `forecast_` `supply_` `insight_` `report_` `market_`) - เจ้าของงานเลือกแบบแบนแทนโฟลเดอร์ย่อย (กันสคริปต์ที่เขียนไฟล์โดยไม่สร้างโฟลเดอร์พัง) ; `serpapi_forecast_run/` -> `forecast_google_trends/` (ไฟล์ข้างในชื่อเดิม เพราะโค้ดต้นฉบับเขียน) ; `scripts/migrate_runs.py` แปลง 603 ไฟล์ใน 22 รอบ (runs/ + รอบทดสอบใน scratch/) บันทึก `_migrated_names.json` ย้อนได้ด้วย `--undo` ; เทสต์ใช้ชื่อจาก artifacts ทั้งหมด | ✅ 2026-11-30 |
| 6 | ~~ย้ายโค้ดสายเดิมเข้า legacy + งานทดลองเข้า scripts~~ (ทำแล้วใน Phase 1) ; requirements แยก 3 ไฟล์ตาม import จริง (ตัด langchain x2 / tavily / tqdm ; เพิ่ม scipy / lxml / markupsafe ; ของ legacy แยก -legacy.txt ; pytest + ruff ใน -dev.txt) ; แตก `reports/` (37 ไฟล์) เป็น `shared/ trend/ category_dive/ brand/ checks/` (templates + assets อยู่ที่ reports/ ใช้ร่วม) - หมายเหตุ: shared ยัง import ตารางคำแปลของ brand/category_dive (render เลือกตารางตามรายงาน) แยกชั้นจริงต้องรื้อ render ไม่อยู่ในขอบเขต | ✅ 2026-11-30 |
| 7 | โค้ดของ main.py ย้ายไป `src/trendlab/cli.py` (main.py เหลือตัวเรียก) ; คำสั่ง `trend` (pyproject `[project.scripts]`) + `python -m trendlab` : `thai` / `refresh <รอบ>` / `brand` / `focus <เรื่อง>` / `menu` / `runs` (รายชื่อรอบ + รายงานที่มี) / `report <trend\|brand\|tiers\|dive\|method\|market\|focus\|lint\|export> [ตัวเลือก]` ; ตัวเลือกแบบเดิม (--thai / --refresh / --focus) ยังใช้ได้ ; หมายเหตุ: trend.exe อยู่ในโฟลเดอร์ Scripts ของ Python ที่ไม่อยู่ใน PATH - ใช้ `python -m trendlab` ได้เลย | ✅ 2026-11-30 |
| 8 | `.gitattributes` (LF ทุกไฟล์ข้อความ - หายคำเตือน CRLF) ; ruff (E9 + F) ใน pyproject + แก้ทุกจุด (import ไม่ได้ใช้ 150, ฯลฯ ; key ซ้ำใน thai_i18n ลบตัวที่ไม่ถูกใช้ ข้อความในรายงานไม่เปลี่ยน) ; `.pre-commit-config.yaml` (ruff + ไฟล์ใหญ่ 5MB) ; หัวไฟล์ cli.py + bootstrap.py เขียนใหม่เป็นคำอธิบายปัจจุบัน (เจ้าของงานเลือกเฉพาะ 2 ไฟล์นี้ ; คอมเมนต์ในโค้ดคงไว้) ฉบับเดิมเก็บตรงตัวที่ docs/history/ ; README ส่วนพัฒนาต่อ | ✅ 2026-11-30 |

## ผลกระทบนอก repo

- GI_CH มีสำเนา pipeline ของตัวเอง ไม่เรียก main.py นี้ - ไม่กระทบ
- Web_Scraping: ✅ Phase 4 - `core/paths.WEB_SCRAPING_DIR` ตั้งทับด้วย env `TREND_WEB_SCRAPING_DIR`
- คำสั่งในเอกสาร `python tool/...py` -> เปลี่ยนเป็น `python -m trendlab...` แล้วใน Phase 1 ; คำสั่งสั้น `trend ...` มาใน Phase 7
- ไฟล์ Excel ที่ `Trend/` ระดับบน (lemon8 / tiktok) - อยู่นอก repo ไม่ได้ย้าย (ถ้าย้ายเข้า `data/inbox/` ㉓ ingest จะรับเข้าเป็นข้อมูลใหม่ - ให้เจ้าของงานตัดสินใจ)
