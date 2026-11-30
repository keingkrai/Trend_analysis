# inbox

วางไฟล์ที่ scrape มาไว้ที่นี่ (ชื่อไฟล์ตามที่สคริปต์ scrape ตั้งให้ ห้ามเปิดแล้ว save ใน Excel)
แล้วรัน `python tool/phase10_ingest/ingest.py` จากโฟลเดอร์ `main`

- สำเร็จ → ย้ายไป `_done/<วันที่>/`
- ไม่ผ่าน → ย้ายไป `_rejected/` พร้อม `<ชื่อไฟล์>.reason.txt`

รายละเอียด: `tool/phase10_ingest/README.md`
