# คู่มือนักพัฒนา

ตั้งค่าเพิ่มเติม, ใช้เป็นไลบรารี, ผลลัพธ์/การกู้คืน และกติกาเวลาแก้โค้ด - ภาพรวมและวิธีใช้อยู่ที่ [README](../README.md)

> ย้ายมาจาก README เดิม (2026-11-30) โดยไม่แก้เนื้อหา - ป้าย "🆕 (วันที่)" คือวันที่ส่วนนั้นถูกเพิ่ม ; ประวัติทั้งหมดอยู่ใน [CHANGELOG.md](../CHANGELOG.md)

## ตัวแปรที่ปรับพฤติกรรม

| ตัวแปร | ค่าเริ่มต้น | ความหมาย |
|---|---|---|
| `TREND_RUN_ID` / `TREND_TOPIC` / `TREND_YEARS` / `TREND_TOP_N` | – | `main.py` ตั้งให้ทุกขั้น (รันสคริปต์เดี่ยวๆ ต้องตั้งเอง ไม่ตั้ง `TREND_RUN_ID` = ผลลง `adhoc_<เวลา>`) |
| `TREND_SEARCH_GEOS` | `TH,WW` | พื้นที่ที่ดึงทุกหมวดระดับ 1-2 (WW = ทั่วโลก) |
| `TREND_SEARCH_GEOS_TOP` | ว่าง | พื้นที่ที่ดึงเฉพาะหมวดใหญ่ 25 หมวด เช่น `US,JP,KR` (+25 search ต่อพื้นที่) |
| `TREND_SEARCH_TOP_K` | `20` | จำนวนเทรนด์สูงสุดที่ส่งให้ ⑦ (หัวข้อที่ส่งให้ AI รวม = 2 เท่า) |
| `TREND_SEARCH_REVIEW` | `1` | `0` = ไม่หยุดที่จุดตรวจ `streams_search_candidates.csv` |
| `TREND_MATCH_BASIS` | `need` | `evidence` = ⑫ ⑬ จับคู่จากข้อความที่ได้จากคำค้นอย่างเดียว (วิธีเดิมก่อน 2026-10-28) |
| `GROWTH_MODEL` | `pool` | `per-run` = ⑥ ฝึกโมเดลจากคีย์เวิร์ดของรอบเอง (วิธีเดิมก่อน 2026-10-29 ใช้สร้างรอบเก่าซ้ำ) แทนโมเดลล็อกจากชุดกลาง |
| `TREND_MATCH_QUOTES` | `1` | `0` = ไม่ต่อท้ายข้อความจับคู่ด้วยคำค้นที่ ⑪ ยืนยันแล้ว |
| `TREND_REUSE_PROFILES` | – | `1` = ⑪ ใช้โปรไฟล์ของรอบนี้ซ้ำ ไม่เรียก LLM ใหม่ (เรียกเฉพาะเทรนด์ที่ยังไม่มีโปรไฟล์จริง) |
| `TREND_REFRESH_FROM` | – | โหมด 2 อัปเดตรอบเดิม (`main.py` ตั้งให้) ชื่อรอบต้นทางที่ ⑪ ⑫ ใช้ผลซ้ำ |
| `TREND_EXCEL_ALL_TRENDS` | `1` | `0` = ไม่ทำ ⑫b และ Excel ของ ⑬ มีแค่เทรนด์ในรายงาน (แบบก่อน 2026-11-18) |
| `TREND_CATEGORY_METHOD` | `similarity` | วิธีเลือกหมวดหลักของเทรนด์ (⑫ ⑫b ⑬): `similarity` = หมวดที่มีสินค้ามากที่สุดใน 1% แรกที่ใกล้เทรนด์ (ไม่นับถังชุด/เซ็ต) / `llm` = ให้ LLM เลือก (วิธีเดิม 2026-10-08 ถึง 2026-11-18) |

## ใช้เป็นไลบรารี

ทุกสคริปต์โหลดค่าร่วมจาก `trendlab.common.bootstrap` — ติดตั้งแพ็กเกจครั้งเดียว (`pip install -e . --no-deps`) แล้ว import ได้จากทุกที่
ถ้าจะทำงานกับรอบที่มีอยู่ ให้ตั้ง `TREND_RUN_ID` **ก่อน** import

```python
import os
os.environ["TREND_RUN_ID"] = "beauty_and_personal_care_20260916_082438"

from trendlab.common.bootstrap import OUTPUTS, load_ranked_trends
ranked = load_ranked_trends()   # ทุกเทรนด์ตามอันดับ ⑥
# [{'overall_rank': 1, 'stream': 'News', 'trend': 'Pregnancy-Safe Dermocosmetics', 'rank_score': 1.08, ...}, ...]
```

`load_ranked_trends()` / `select_top_trends(n)` ให้อันดับจาก Rank Score อย่างเดียว ชุด Top N ที่ใช้จริงหลัง ⑪ คัดประเภทแล้ว
อยู่ใน `supply_highlights.json` คีย์ `selected_trends` (`overall_rank` = อันดับจาก ⑥, `top_rank` = 1..N)

### เรียก LLM

```python
from trendlab.common.bootstrap import tf, use_bedrock

with use_bedrock():                                   # GLM-5 + สำรองอัตโนมัติ
    resp = tf.client.chat.completions.create(
        model=tf.MODEL_NAME_META,
        messages=[{"role": "user", "content": "Reply with exactly: OK"}],
        max_tokens=20,
    )
print(resp.choices[0].message.content)
```

`use_bedrock(model_id="amazon.nova-lite-v1:0")` เปลี่ยนโมเดลเฉพาะจุด ส่วนฟังก์ชันของ v2 (`tf2`) มี client แยก ต้องส่ง
`module=tf2`

### พยากรณ์ด้วยข้อมูลรายเดือนของตัวเอง

ไม่ยิง SerpAPI — ส่ง DataFrame คอลัมน์ `Keyword`, `start_date`, `search_avg` เข้า `monthly_df_override`

```python
from trendlab.common import trend_final_v2_subset as tf2
from trendlab.common.bootstrap import use_bedrock

with use_bedrock(module=tf2):
    keywords, df_forecast, master_report, llm_analysis = tf2.forecast_trend(
        "my_forecast_dir", {"Barrier Repair": ["ceramide", "barrier cream"]}, "Global Beauty",
        monthly_df_override=monthly_df, horizon=36,
    )
```

### Embedding สินค้า

```python
import pandas as pd
from trendlab.supply.validate_at_scale_nvidia import embed_all_products, load_checkpoint, get_embedding
from trendlab.sources.catalogs.euromonitor_mapping import load_catalog
df = load_catalog()                       # สินค้าความงาม (L1 = Beauty and Personal Care) + คอลัมน์หมวด EM_L1..EM_L4 / EM_Group
vectors = embed_all_products(df)          # embed เฉพาะแถวที่ยังไม่มีใน cache (ยิงขนาน 6 ตัว) แล้วคืน {แถว: เวกเตอร์ 2,048 มิติ}
# หรือจากบรรทัดคำสั่ง (embed อย่างเดียว ไม่แตะผล ⑫ ของรอบไหน):
#   py -X utf8 -m trendlab.supply.validate_at_scale_nvidia --embed-only [--workers 8]
cached = load_checkpoint(df)              # อ่าน cache อย่างเดียว ไม่เรียก API (แถวที่ยังไม่มีได้ None)
vec = get_embedding("ครีมกันแดดไม่มีน้ำหอม", "query")   # สินค้าใช้ "passage" เทรนด์ใช้ "query"
```

## ผลลัพธ์และการกู้คืน

### โฟลเดอร์รอบ

แต่ละรอบ (`trend thai` / `trend refresh` / `trend focus` ...) ผลลงที่ `output/runs/<รอบ>/` ไม่เขียนทับรอบก่อน (ดูรายชื่อด้วย `trend runs`) และมี `_manifest.json`
บันทึก hash ของไฟล์ input/output, โมเดลที่ใช้จริง และเวลาของแต่ละขั้น — ตอบได้ว่ารายงานฉบับหนึ่งมาจากข้อมูลชุดไหน

### รันต่อจากขั้นที่พัง

ทุกขั้นเป็นโมดูลแยก เมื่อขั้นไหนพัง `trend` จะพิมพ์คำสั่งซ่อมให้ ตั้งค่ารอบเดิมแล้วรันเฉพาะขั้นนั้นจากโฟลเดอร์บนสุดของ repo

```powershell
$env:TREND_RUN_ID="beauty_and_personal_care_20260916_082438"; $env:TREND_TOPIC="beauty and personal care"; $env:TREND_YEARS="3"; $env:TREND_TOP_N="10"; python -m trendlab.supply.extract_trend_highlights
```

ถ้ารันสคริปต์ตรงๆ โดยไม่ตั้ง `TREND_RUN_ID` ผลจะลงโฟลเดอร์ `output/scratch/adhoc_<เวลา>` (โฟลเดอร์ที่ว่างจะลบตัวเองตอนจบ)

### Cache ที่ใช้ข้ามรอบ

| ไฟล์ | เก็บอะไร | ถ้าลบ |
|---|---|---|
| `output/cache/phase3_product_embeddings_checkpoint_nemotron3.pkl` | เวกเตอร์สินค้า (Nemotron-3-Embed-1B; ใช้ต่อกับ 3.5-Embed-1B) อ้างอิงด้วย hash ของข้อความสินค้า — ไฟล์ `..._checkpoint_nvidia.pkl` คือของโมเดลเก่า ไม่ถูกอ่านแล้ว | ⑫ embed ใหม่ทั้งหมด (~12 นาที) และ ⑬ ใช้ไม่ได้จนกว่า ⑫ จะรันจบ |
| `output/cache/trend_query_vectors_nemotron3.pkl` | เวกเตอร์ข้อความเทรนด์ อ้างอิงด้วย hash ของข้อความ (⑫ ⑫b ⑬ — ⑫/⑬ อ่าน cache นี้ด้วยตั้งแต่ 2026-11-24) | embed ข้อความเทรนด์ใหม่ (ไม่กี่วินาที) |
| `memory/scraped_cache.json` (ในโฟลเดอร์ที่สั่งรัน ปกติคือ `memory/` ที่โฟลเดอร์บนสุด) | บทความที่ดึงมาแล้ว | ดึงเว็บใหม่ ช้าลง |
| `output/cache/product_images/` | รูปสินค้าที่ย่อแล้วสำหรับรายงาน PDF ⑯ | โหลดรูปใหม่ตอนสร้าง PDF ครั้งถัดไป |

## การพัฒนาต่อ

- **path และชื่อไฟล์มาจากที่เดียว** — โฟลเดอร์และไฟล์ข้อมูลจาก `trendlab.core.paths` (`PROJECT_ROOT`, `MARKET_CSV`, `RUNS_DIR`, `CACHE_DIR` ...),
  ชื่อไฟล์ผลลัพธ์ในรอบจาก `trendlab.core.artifacts` (`artifacts.HIGHLIGHTS`, `artifacts.brand_report_pdf(...)`) — ห้ามเขียน path หรือชื่อไฟล์ผลลัพธ์ตายตัว
  (`tests/test_artifacts.py` ฟ้อง) ; import กันด้วยชื่อเต็ม `from trendlab.<โฟลเดอร์> import <ไฟล์>` ไม่แก้ `sys.path`
- **ผลเฉพาะรอบเขียนลง `OUTPUTS`** (`trendlab.core.run_context`) ส่วน cache ที่ไม่ขึ้นกับหัวข้อเขียนลง `CHECKPOINTS` (= `output/cache/` ; ถ้าใช้ `OUTPUTS` จะถูกสร้างใหม่ทุกรอบ)
- **ใช้ `safe_json_parse` จาก `trendlab.core.llm`** เมื่อ parse คำตอบของ LLM
- **เพิ่มขั้นใหม่** — ใส่ใน `STAGES` / `THAI_STAGES` ของ `src/trendlab/cli.py` (ชื่อโมดูลสำหรับ `python -m`) และลงไฟล์ input/output ใน `STAGE_IO_MAP` ของ `core/manifest.py` เพื่อให้ manifest ครบ ;
  ชื่อไฟล์ผลลัพธ์ใหม่ขึ้นต้นด้วยขั้น (`streams_` `forecast_` `supply_` `insight_` `report_` `market_`) และเพิ่มใน `core/artifacts.py`
- **โค้ดเก่าอยู่ใน `src/trendlab/legacy/`** — ไม่รันในไปป์ไลน์และไม่ผ่าน ruff ; ไลบรารีของมันอยู่ใน `requirements-legacy.txt`
- **`common/trend_final_subset.py` / `trend_final_v2_subset.py`** เป็นสำเนาตรงตัวของต้นฉบับ ทุกบล็อกมีป้ายบรรทัดต้นฉบับ
  ถ้าจะแก้บล็อกไหน ให้ใส่ `⚠️ แก้จากต้นฉบับ: <เหตุผล>` ในป้าย ไม่อย่างนั้นเทสต์จะฟ้อง (ต้นฉบับไม่อยู่ใน repo —
  เทสต์ที่ต้องเทียบกับต้นฉบับจะข้ามเองถ้าไม่พบไฟล์)
- **ตรวจโค้ดและรันเทสต์ก่อน commit** — ติดตั้งครั้งเดียว `pip install -r requirements-dev.txt` แล้ว `pre-commit install`
  จากนั้นทุก `git commit` จะรัน ruff (ชื่อไม่มีนิยาม / import ไม่ได้ใช้ / key ซ้ำ - กฎอยู่ใน `pyproject.toml`) และกันไฟล์ใหญ่เกิน 5MB ให้เอง
- **ไฟล์ข้อความเป็น LF** (`.gitattributes`) — ตั้งค่าบรรณาธิการให้บันทึกเป็น LF

```powershell
python -m ruff check .                                             # ตรวจโค้ดเอง (pre-commit ก็รันตัวนี้)
python -m pytest -q                                                # ~2-3 นาที (977 ข้อ ข้าม 1) ไม่เรียก API
$env:TREND_SUBSET_FULL="1"; python -m pytest tests/test_trend_final_subset.py   # + เทียบพยากรณ์เต็ม ~15 นาที
python scripts/migrate_runs.py                                     # รอบที่ copy มาจากเครื่องอื่นยังใช้ชื่อไฟล์เก่า? ดู/แปลงชื่อ (--apply)
```

### โครงสร้างโฟลเดอร์

```
Trend_analysis/
├── main.py                  ตัวเรียก `trendlab.cli` (= คำสั่ง `trend`) — เมนู 1-4 / คำสั่งย่อย
├── pyproject.toml           แพ็กเกจ trendlab (`pip install -e . --no-deps`) + คำสั่ง `trend` + ตั้งค่า pytest / ruff
├── .pre-commit-config.yaml  ตรวจโค้ดก่อน commit (ruff + ไฟล์ใหญ่)
├── .gitattributes           ไฟล์ข้อความเป็น LF
├── requirements*.txt        เวอร์ชันไลบรารีที่ทดสอบแล้ว: ไปป์ไลน์ / -dev (pytest, ruff) / -legacy (โค้ดเก่า)
├── README.md / CHANGELOG.md
├── .env.example             แบบไฟล์คีย์ API — คัดลอกเป็น .env (ตัวจริงไม่ถูก commit)
├── config/                  ตั้งค่าที่ปรับได้โดยไม่แก้โค้ด (market_tiers, brand_report, brand_aliases, report_branding, th_concepts ...)
├── data/
│   ├── reference/           Euromonitor, FDA, ตารางหมวดสินค้า (ไฟล์ใหญ่ไม่ถูก commit - ดู data/README.md)
│   ├── catalogs/            แค็ตตาล็อกสินค้าจากร้าน (Konvy ...)
│   ├── inbox/  history/     ไฟล์ scrape ที่รับเข้า (㉓) + ตารางประวัติ
├── docs/                    ผังการทำงาน + แผนปรับโครงสร้าง (restructure_plan.md) + history/ (หัวไฟล์ฉบับเดิม)
├── notebooks/               backtest.ipynb — วัดความแม่นของโมเดลพยากรณ์
├── output/                  runs/ ผลแต่ละรอบ · cache/ cache ข้ามรอบ · scratch/ ทดลอง/ทดสอบ (ไม่ถูก commit ยกเว้น README - ดู output/README.md)
├── scripts/experiments/     งานทดลองรันครั้งเดียว (backtest, lead-lag) - ไม่อยู่ในไปป์ไลน์
├── tests/                   เทสต์ทั้งหมด (pytest, ไม่เรียก API) ; เทสที่ต้องใช้ไฟล์ข้อมูลจะข้ามเองถ้าไม่มีไฟล์
└── src/trendlab/            โค้ดของไปป์ไลน์ (รายละเอียดใน src/trendlab/README.md)
    ├── core/paths.py        ตำแหน่งโฟลเดอร์ทั้งหมด (PROJECT_ROOT / CONFIG_DIR / PRODUCT_DIR / OUTPUT_ROOT ...) ที่เดียว
    ├── common/              bootstrap (.env, OUTPUTS, LLM, ฟังก์ชันร่วม), streams, horizons, serpapi_keys, evidence_gate ...
    ├── sources/             ㉓ ingest + catalogs/ (สร้างแค็ตตาล็อก Konvy, จัดหมวด Euromonitor, ขนาดสินค้า)
    ├── concepts/            พจนานุกรม concept ไทย (ตรวจ/ทบทวน)
    ├── streams/
    │   ├── thailand/        โหมด 1: สายเทรนด์ไทย (Google Trends ไทย + โมเดลไทย + อย. / TikTok / Lemon8)
    │   └── search/          ①-⑤ สาย Search (rising, themes, search_stream) + Excel ที่มาของเทรนด์
    ├── forecast/            ⑦ พยากรณ์, ⑧-⑨, ⑥ Rank Score, growth_pool (โมเดลกลาง)
    ├── supply/              ⑪ จุดเด่น, ⑫ จับคู่สินค้า, ⑫b, ⑬ จับคู่แบรนด์ + เกรด
    ├── insight/             ⑭-⑮ STEPIC, ㉒ ข่าว/เว็บอ้างอิง
    ├── reports/             trend/ ⑯ · category_dive/ เล่มเจาะรายหมวด · brand/ ⑰ ⑱ · shared/ PDF/PowerPoint/กราฟ/คำแปล · checks/ ตรวจภาษา (+ templates/, assets/)
    ├── market_report/       ⑲ รายงานส่วนแบ่งตลาด
    ├── focus/               โหมด 4: เจาะเรื่อง ㉔
    ├── export/              ⑳ ส่งออกให้ LLM (brief / CSV / SQLite / Excel)
    └── legacy/              โค้ดที่ไม่รันแล้วแต่เก็บไว้: สาย Paper / Social / News, ⑩ รอบค้นพบเพิ่ม, แค็ตตาล็อก Boots/Sasa/Eve
```

> [!TIP]
> 🆕 (2026-11-30) โฟลเดอร์ตั้งชื่อตามหน้าที่ (ไม่ใช้เลข phase แล้ว) — รันขั้นใดขั้นหนึ่งเองด้วย `python -m trendlab.<โฟลเดอร์>.<ไฟล์>`
> จากโฟลเดอร์ main/ เช่น `python -m trendlab.reports.trend.build_pdf_report --run <ชื่อรอบ>` · ถ้ายังไม่ได้ติดตั้งแพ็กเกจ ให้รัน
> `pip install -e . --no-deps` ครั้งเดียว (หรือตั้ง `PYTHONPATH=src`) · หาโมดูลของแต่ละขั้นจากตาราง [ลำดับที่รันจริง](pipeline.md#ลำดับที่รันจริง)
