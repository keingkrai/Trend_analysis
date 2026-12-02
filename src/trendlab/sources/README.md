# ㉓ Ingest: ไฟล์ scrape → ตารางประวัติ

Phase 0 ของแผน "เทรนด์ประเทศไทย" (2026-11-25) ใช้เอาไฟล์ที่ scrape มาเข้าตารางประวัติของแต่ละแหล่ง
ขั้นต่อไปของ pipeline อ่านเฉพาะตารางนี้ และไม่ scrape เอง (TikTok ต้องให้คนล็อกอิน)

## ใช้งาน

วางไฟล์ไว้ใน `main/data/inbox/` จะรัน scrape จากเครื่องไหนก็ได้ แล้วรัน (จากโฟลเดอร์ `main`):

```powershell
python -m trendlab.sources.ingest
```

| คำสั่ง | ทำอะไร |
|---|---|
| `ingest.py` | อ่านไฟล์ใน inbox แล้วย้ายไฟล์ที่สำเร็จไป `inbox/_done/<วันที่>/` ส่วนไฟล์ที่ไม่ผ่านย้ายไป `inbox/_rejected/` พร้อมไฟล์ `.reason.txt` |
| `--from-scraper` | อ่านตรงจาก `Desktop/Web_Scraping/data/*/collected_data` (ไม่ย้ายไฟล์ต้นทาง) |
| `--backfill-konvy-catalog` | ครั้งเดียว: ใส่ Konvy 6–9 ต.ค. จาก `data/catalogs/konvy_product.csv` (sold = 0 ถือว่าร้านซ่อนยอด จึงนับเป็น "ไม่รู้") |
| `--status` | สรุปแต่ละแหล่ง และเตือนถ้าข้อมูลเก่าเกินกำหนด |
| `--dry-run` | ดูผลอย่างเดียว ไม่เขียนและไม่ย้ายไฟล์ |

ไฟล์เดิมที่ใส่ซ้ำ (เนื้อหาเหมือนทุกไบต์) จะถูกข้าม ส่วนไฟล์สำเนาที่ไม่มีแถวใหม่ จะลงทะเบียนเป็น `no_new_rows`

## แหล่งที่รองรับ (รู้จากชื่อไฟล์ ห้ามเปลี่ยนชื่อ)

| แหล่ง | ชื่อไฟล์ขึ้นต้น | id | key ของแถว | เตือนเมื่อเก่ากว่า |
|---|---|---|---|---|
| tiktok_hashtags | `tiktok_hashtags_` | hashtag_id | id + วัน + ช่วงวัน + ตัวกรองหมวด | 14 วัน |
| tiktok_videos | `tiktok_videos_` | item_id | id + วัน + ช่วงวัน + การเรียง + ตัวกรองหมวด | 14 วัน |
| lemon8_feed | `lemon8_feed_` | post_id | id + วัน + feed | 14 วัน |
| lemon8_post_detail | `lemon8_post_detail_` | post_id | id + วัน | 14 วัน |
| lemon8_comments | `lemon8_comments_` | comment_id | id + วัน | 14 วัน |
| konvy | `konvy_all_brands_` | product_id | id + วัน | 30 วัน |
| konvy_coverage | `konvy_all_brands_summary_` | brand | แบรนด์ + เวลาในชื่อไฟล์ | 30 วัน |
| watsons | `watsons_all_brands_` | BP_xxxx จาก product_url | id + วัน | 30 วัน |
| watsons_coverage | `watsons_all_brands_summary_` | brand | แบรนด์ + เวลาในชื่อไฟล์ | 30 วัน |

แหล่งใหม่ต้องเพิ่ม 1 บรรทัดใน `SOURCES` ของ `ingest.py` และเพิ่ม test

## เก็บอย่างไร

- ตารางประวัติอยู่ที่ `main/data/history/<แหล่ง>/<YYYY-MM>.parquet` (แยกไฟล์ตามเดือนของวันที่เห็น) ส่วนทะเบียนไฟล์อยู่ที่ `main/data/history/_registry.csv`
- หนึ่งแถว = เห็น id นี้ในวันนี้ วันที่มาจาก `scraped_date` (วัน/เดือน/ปี) ถ้าไม่มีใช้ `collected_at` ถ้าไม่มีอีกใช้เวลาในชื่อไฟล์
- ไฟล์ Konvy/Watsons เป็นจุดบันทึกสะสมของการเก็บรอบยาวหลายวัน แถวที่ key ซ้ำจะเหลือแถวเดียว คือแถวที่ ingest ล่าสุด
- ทุกค่าเก็บเป็นข้อความตามไฟล์ดิบ (ไม่แปลงชนิดข้อมูล) และมีคอลัมน์ระบบ `_id` `_obs_date` `_file` `_ingested_at`
- ไฟล์ที่ id ยาวเกิน 15 หลักโดนปัด (เปิดแล้วกด save ใน Excel) จะถูกปฏิเสธ เพราะเอาไปจับคู่ข้ามสัปดาห์ไม่ได้

## รอบเก็บข้อมูล (Lemon8 รันในโปรเจกต์นี้ ; ที่เหลือยังรันใน `Desktop/Web_Scraping`)

| แหล่ง | ความถี่ | คำสั่ง | หมายเหตุ |
|---|---|---|---|
| TikTok แฮชแท็ก ความงาม | ทุกสัปดาห์ | `python scrapers/cloak_tiktok_hashtags.py --country TH --industries "Beauty & Personal Care" --periods all` | ใช้เป็นชั้นเทรนด์ ต้องให้คนล็อกอิน |
| TikTok แฮชแท็ก ทุกหมวด | ทุกสัปดาห์ | `python scrapers/cloak_tiktok_hashtags.py --country TH --periods all` | ใช้เป็นชั้นเหตุ |
| TikTok วิดีโอ ความงาม | ทุกสัปดาห์ | `python scrapers/cloak_tiktok_videos.py --country TH --categories "Beauty & Care" --periods all` | สิ่งที่แบรนด์ดัน (ฝั่งผู้ขาย) |
| Lemon8 ทุก feed | ทุกสัปดาห์ | `python -m trendlab.sources.scrapers.lemon8 --feeds ALL` (รันในโปรเจกต์นี้ ผลลง `output/cache/lemon8/`) | feed สกินแคร์รอบ 24 พ.ย. ได้แค่ 2 โพสต์ ให้ตรวจดู |
| Konvy | ทุก 2 สัปดาห์ | `run_all_brands(...)` ใน `scrapers/cloak_konvy.py` (แบบที่ใช้อยู่) | รอบใหม่ต้องไม่ต่อ checkpoint ของรอบก่อน ; ช่วงโปร 12.12 ยอดพอง |
| Watsons | ทุก 2 สัปดาห์ | `run_all_brands(...)` ใน `scrapers/cloak_watsons.py` (แบบที่ใช้อยู่) | รอบ 17–25 พ.ย. ยังเหลือ 183 แบรนด์ที่ยังไม่ได้รัน |

แล้วรัน `ingest.py --from-scraper` หรือคัดลอกไฟล์ไปไว้ใน inbox แล้วรัน `ingest.py`

## Scraper ในโปรเจกต์ (`scrapers/`)

- `scrapers/lemon8.py` - Lemon8 (feed / รายละเอียดโพสต์ / คอมเมนต์ / ค้นตามคำ) คัดลอกมาจาก `Web_Scraping/scrapers/cloak_lemon8.py` (commit 426ffab) เมื่อ 2026-12-01 ; ㉔ เจาะเรื่องใช้ตัวนี้ ไม่ import โค้ดจาก Web_Scraping อีก ; แก้ที่นี่ได้เลย
