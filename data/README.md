# data/

ข้อมูลนำเข้าของไปป์ไลน์ — ตำแหน่งทุกไฟล์มาจาก [`src/trendlab/core/paths.py`](../src/trendlab/core/paths.py) ที่เดียว

🆕 (2026-11-30, restructure Phase 4) เดิมอยู่รวมกันที่ `tool/product/` (Phase 1 ย้ายมา `data/product/`) — แยกเป็น
`reference/` (ข้อมูลอ้างอิงที่ได้มา ไม่ได้ scrape เอง) และ `catalogs/` (แค็ตตาล็อกสินค้าจากร้าน ที่ scrape แล้วทำความสะอาด)

ไฟล์ส่วนใหญ่ **ไม่ได้อยู่ใน repo** (ใหญ่เกิน 100MB ที่ GitHub รับ และเป็นข้อมูล Euromonitor / FDA / ที่ scrape จากร้านค้า) — ต้องวางเอง
เทสต์ที่ต้องใช้ไฟล์เหล่านี้จะ **ข้ามเอง** ถ้าไม่พบไฟล์ (`pytest.skip`) — clone ใหม่แล้วรัน `python -m pytest -q` ได้เลย

## `reference/` — ข้อมูลอ้างอิง

| ไฟล์ | ชื่อใน `core/paths.py` | ที่มา | ใช้ที่ |
|---|---|---|---|
| `euromonitor.xlsx` | `EUROMONITOR_XLSX` | Euromonitor Thailand Beauty and Personal Care (มีลิขสิทธิ์) | ⑲ รายงานส่วนแบ่งตลาด (`market_report/market_data.py`) |
| `FDA.xlsx` | `FDA_XLSX` | ใบจดแจ้งเครื่องสำอาง อย. ไทย | ⑲, สายเทรนด์ไทย (`streams/thailand/signals.py`), เจาะเรื่อง, ตรวจพจนานุกรม concept |
| `euromonitor_category_map.csv` | `EUROMONITOR_CATEGORY_MAP_CSV` | ตารางจับคู่สินค้า -> หมวด Euromonitor | `sources/catalogs/euromonitor_mapping.py` (ไม่มี = ใช้กฎสำรอง) |
| `euromonitor_llm_labels.jsonl` | `EUROMONITOR_LLM_LABELS` | หมวดที่ LLM จัดให้สินค้า (`classify_products_llm.py`) | `euromonitor_mapping.py` |
| `product_category.csv` **(อยู่ใน repo)** | `TAXONOMY_CSV` | taxonomy หมวดสินค้า 4 ระดับ (L1-L4) ตาม Euromonitor | จัดหมวด + ตัวจับคำ concept |

## `catalogs/` — แค็ตตาล็อกสินค้าจากร้าน (ตลาดที่ใช้เปรียบเทียบ)

| ไฟล์ | ชื่อใน `core/paths.py` | ที่มา | ใช้ที่ |
|---|---|---|---|
| `konvy_product.xlsx` | `KONVY_XLSX` | scrape จาก Konvy (Web_Scraping) | `python -m trendlab.sources.catalogs.build_konvy_catalog` → `konvy_product.csv` |
| `konvy_product.csv` | `KONVY_CSV` | แค็ตตาล็อก Konvy ที่ทำความสะอาดแล้ว | ㉓ ingest, เจาะเรื่อง, `build_market_catalog` |
| `market_product.csv` | `MARKET_CSV` | `python -m trendlab.sources.catalogs.build_market_catalog --no-eve --keep-oos-brands "Eucerin,MizuMi,Srichand,Sureeporn"` (ตลาด = Konvy ล้วน 22,392 ชิ้นความงาม ตั้งแต่ 2026-11-24 ; เก็บสินค้าหมดสต็อกของ 4 แบรนด์ลูกค้าไว้) | ⑫ ⑬ ⑯ ⑰ รายงานทุกฉบับ |
| `market_product_pairs.csv`, `market_product_summary.json` | `MARKET_PAIRS_CSV`, `MARKET_SUMMARY_JSON` | ผลพลอยได้จาก `build_market_catalog` (คู่สินค้าที่รวมกัน ไว้ตรวจ) | `tests/test_market_catalog.py` |
| `watsons_product.csv` **(อยู่ใน repo)** | `WATSONS_CSV` | แค็ตตาล็อก Watsons รุ่นเก่า (แทนด้วย Konvy ตั้งแต่ 2026-10-11) | สคริปต์ตรวจรุ่นเก่า `validate_at_scale*.py` เท่านั้น |
| `eveandboy*.{xlsx,csv}`, `shopee_boots.*`, `boots_product.csv`, `sasa*.{xlsx,csv}` | – (`CATALOG_DIR / ...`) | ร้านที่เคยใช้แล้วถอดออก (Eve and Boy 2026-10-19, Boots + Sasa 2026-11-24) | ตัวสร้างใน `src/trendlab/legacy/catalogs/` |

ตลาดทดลอง: `build_market_catalog ... --out <ไฟล์อื่น>` แล้วรันรอบใดรอบหนึ่งด้วย env `TREND_MARKET_CSV=<ไฟล์นั้น>` (ไม่ตั้ง = `market_product.csv`)

## `inbox/`, `history/` — ㉓ ingest

ไฟล์ scrape ที่รับเข้า + ตารางประวัติ (ดู [`src/trendlab/sources/README.md`](../src/trendlab/sources/README.md)) ; ตั้งตำแหน่งอื่นด้วย env `TREND_DATA_DIR`
