# แผนปรับโครงสร้าง repo (เริ่ม 2026-11-30)

branch `restructure` · จุดย้อนกลับ = tag `pre-restructure`
กติกา: ทุก Phase ต้องผ่านเทสต์ครบ (ฐาน = 943 passed, 1 skipped + `test_main_modes.py` 20 ตัว) ก่อนไปต่อ, 1 Phase = 1+ commit

## การตัดสินใจของเจ้าของงาน (2026-11-30)

1. โค้ดสายเดิม (Paper / Social / News / ⑩ / แค็ตตาล็อก Boots-Sasa-Eve) → **เก็บไว้** ใน `legacy/` ไม่ลบ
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
│  └─ reports/ common/, trend/, brand/, market/, focus/, templates/, assets/
├─ legacy/                 สาย paper / social / news, ⑩, แค็ตตาล็อกที่เลิกใช้
├─ config/
├─ data/      reference/ catalogs/ inbox/ history/
├─ output/    runs/<run_id>/  cache/  scratch/
├─ tests/     unit/ integration/ fixtures/
├─ scripts/   งานรันครั้งเดียว (backtest, lead_lag, validate_*)
└─ notebooks/ docs/
```

กฎตั้งชื่อ: โค้ดภาษาอังกฤษ snake_case (คอมเมนต์/README ไทยได้) · โฟลเดอร์ตามหน้าที่ ไม่ใช้เลข phase ·
เลขขั้น ①-㉔ เป็นป้ายใน registry ของขั้น · ผลในรอบแยกโฟลเดอร์ตามขั้น เช่น `runs/<id>/supply/highlights.json` ·
ชื่อรอบ `<mode>_<zone>_<YYYYMMDD_HHMMSS>` (เตรียมเทรนด์รายโซน)

## Phase

| Phase | งาน | สถานะ |
|---|---|---|
| 0 | commit งานค้าง + tag + เทสต์ฐาน + smoke test เมนู/โหมด | ✅ 2026-11-30 |
| 1 | `pyproject.toml` + ย้าย `tool/*` -> `src/trendlab/` (git mv ทีละโดเมน) + เลิก `sys.path.insert` (~150 จุด) | |
| 2 | `core/artifacts.py` - ชื่อไฟล์ผลลัพธ์ 54 ชื่อที่เดียว (ชื่อยังเดิม) | |
| 3 | แตก `common/bootstrap.py` (2,848 บรรทัด) -> `core/*` (bootstrap เหลือ re-export ชั่วคราว) | |
| 4 | ย้ายข้อมูลออกจาก `tool/product` -> `data/` ; `output/` -> runs / cache / scratch (แคช embedding ต้องตามไปถูกที่) | |
| 5 | ชื่อไฟล์ผลลัพธ์ใหม่ + `scripts/migrate_runs.py` แปลงรอบเก่า 31 รอบ | |
| 6 | ย้ายโค้ดสายเดิมเข้า `legacy/` + งานรันครั้งเดียวเข้า `scripts/` + ตัด dependency ไม่ใช้ | |
| 7 | CLI `trend thai / refresh / brand / focus / report ...` (`python main.py` ยังเป็นเมนูเดิม) | |
| 8 | ruff + pre-commit + `.gitattributes` (line ending ปน LF/CRLF) + ย้ายคอมเมนต์ประวัติ "🆕 (วันที่)" ไป CHANGELOG + README ใหม่ | |

## ผลกระทบนอก repo

- GI_CH มีสำเนา pipeline ของตัวเอง ไม่เรียก main.py นี้ - ไม่กระทบ
- Web_Scraping: path ที่ ingest อ่าน -> ย้ายไป config/.env (Phase 4)
- คำสั่งในเอกสาร `python tool/phase6_pdf_report/...` -> เปลี่ยนตาม Phase 7
- ไฟล์ Excel ที่ `Trend/` ระดับบน (lemon8 / tiktok) -> `data/inbox/` (Phase 4)
