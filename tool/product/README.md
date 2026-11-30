# tool/product/

โค้ดจัดการแคตตาล็อกสินค้า + ไฟล์ข้อมูลที่ต้องมีในเครื่อง

## ไฟล์ข้อมูลที่ **ไม่ได้อยู่ใน repo** (ใหญ่เกิน 100MB ที่ GitHub รับ และเป็นข้อมูล Euromonitor / FDA / ที่ scrape จากร้านค้า) — ต้องวางเอง

### `market/` — ข้อมูลร้านค้าที่ใช้เปรียบเทียบสินค้า (ทั้งโฟลเดอร์ไม่อยู่ใน repo)

| ไฟล์ | ที่มา | ใช้ที่ |
|---|---|---|
| `market/konvy_product.xlsx` | scrape จาก Konvy | `build_konvy_catalog.py` → `market/konvy_product.csv` |
| `market/eveandboy.xlsx` | scrape จาก Eve and Boy | `build_eve_catalog.py` → `market/eveandboy_product.csv` |
| `market/market_product.csv` | `build_market_catalog.py --no-eve --keep-oos-brands "Eucerin,MizuMi,Srichand,Sureeporn"` (ตลาด = Konvy ล้วน 22,392 ชิ้นความงาม ตั้งแต่ 2026-11-24 ที่เจ้าของงานสั่งถอด Boots + Sasa ; เดิม Konvy + Boots 2026-11-05, + Sasa 2026-11-12 ด้วย `--with-boots --with-sasa` ; เก็บสินค้าหมดสต็อกของ 4 แบรนด์ลูกค้าไว้) | ⑫ ⑬ ⑯ ⑰ รายงานทุกฉบับ |
| `market/market_product_pairs.csv`, `market/market_product_summary.json` | ผลพลอยได้จาก `build_market_catalog.py` (คู่สินค้าที่รวมกัน ไว้ตรวจ) | เทสต์ `test_market_catalog.py` |
| `market/shopee_boots.csv`, `market/shopee_boots.xlsx` | ร้าน Boots ทางการบน Shopee (ดึง 2026-11-02..05) | `build_boots_catalog.py` → `market/boots_product.csv` |
| `market/sasa.csv`, `market/sasa.xlsx` | ร้าน Sasa บน Shopee ส่งจากฮ่องกง (ดึง 2026-11-05..10) schema เดียวกับไฟล์ Boots | `build_sasa_catalog.py` → `market/sasa_product.csv` |
| ตลาดทดลอง | `build_market_catalog.py ... --out <ไฟล์อื่น>` (เขียนไฟล์คู่ข้าง `--out`) | ลองกับรอบใดรอบหนึ่งด้วย `TREND_MARKET_CSV=<ไฟล์นั้น>` (ไม่ตั้ง = `market_product.csv`) |

### `tool/product/` — ข้อมูลภาพรวมตลาดและการจัดหมวด

| ไฟล์ | ที่มา | ใช้ที่ |
|---|---|---|
| `euromonitor.xlsx` | Euromonitor (ข้อมูลมีลิขสิทธิ์) | ตัวเลขตลาดใน ⑲ รายงานส่วนแบ่งตลาด (`phase7_market_report/market_data.py`) |
| `FDA.xlsx` | ใบจดแจ้งเครื่องสำอาง อย. ไทย | ⑲ รายงานส่วนแบ่งตลาด (`market_data.py`) ; ไม่ได้ใช้จัดอันดับเทรนด์ (ทดสอบแล้วผลแย่ลง) |
| `euromonitor_category_map.csv`, `euromonitor_llm_labels.jsonl` | ตารางจับคู่หมวด + ผลที่ LLM จัดหมวดสินค้า (`classify_products_llm.py`) | `euromonitor_mapping.py` (ไม่มี = ใช้กฎสำรอง) |

เทสต์ที่ต้องใช้ไฟล์เหล่านี้จะ **ข้ามเอง** ถ้าไม่พบไฟล์ (`pytest.skip`) — clone ใหม่แล้วรัน `python -m pytest tool/tests -q` ได้เลย

## ไฟล์ที่อยู่ใน repo

| ไฟล์ | คืออะไร |
|---|---|
| `product_category.csv` | taxonomy หมวดสินค้า 4 ระดับ (L1-L4) ตาม Euromonitor |
| `euromonitor_mapping.py` | โหลดแคตตาล็อก + หมวด, กฎสำรองจัดหมวด |
| `classify_products_llm.py` | ให้ LLM จัดหมวดสินค้า (2 รอบ + กฎตัดสิน) |
| `build_konvy_catalog.py`, `build_eve_catalog.py`, `build_boots_catalog.py`, `build_market_catalog.py` | สร้างแคตตาล็อกจากไฟล์ที่ scrape มา |
| `size_standardiser.py` | แปลงขนาดสินค้าเป็นหน่วยมาตรฐาน (ml / g / ชิ้น) |
| `watsons_product.csv` | แคตตาล็อก Watsons รุ่นเก่า (แทนด้วย Konvy ตั้งแต่ 2026-10-11) - เหลือไว้ให้สคริปต์ทดสอบ `validate_at_scale*.py` เท่านั้น |
