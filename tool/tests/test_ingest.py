# -*- coding: utf-8 -*-
"""
🆕 (2026-11-25) ㉓ ingest (tool/phase10_ingest/ingest.py) - แยกแหล่งจากชื่อไฟล์ · วันที่ วัน/เดือน/ปี · ตัดแถวซ้ำข้ามไฟล์สะสม
· ไฟล์สำเนา · id ที่โดน Excel ตัด · inbox ย้ายไฟล์ · id ของ Watsons จาก URL · ไฟล์ summary

รัน: pytest main/tool/tests/test_ingest.py -v
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR.parent / "phase10_ingest"))

import ingest  # noqa: E402


@pytest.fixture()
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("TREND_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("TREND_SCRAPER_DIR", str(tmp_path / "scraper"))
    (tmp_path / "data" / "inbox").mkdir(parents=True)
    return tmp_path


def konvy_rows(ids, date="17/11/2026", sold=10):
    return pd.DataFrame({"scraped_date": date, "product_name": [f"p{i}" for i in ids], "brand": "B",
                         "product_id": ids, "sold": sold, "collected_at": "2026-11-17 10:00:00"})


def lemon8_rows():
    # สคริปต์ scrape เขียน id ยาวเป็นช่องข้อความ (xlsx เก็บตัวเลขได้แม่นแค่ ~15 หลัก)
    return pd.DataFrame({"feed": "beauty", "post_id": ["7711614505192538632", "7683545259590042129"],
                         "title": ["กันแดดโทนอัพ", "ลิป"], "likes": [5, 6],
                         "created_at_approx": "2026-11-20 10:00", "scraped_date": "24/11/2026",
                         "collected_at": "2026-11-24 23:04:33"})


def test_detect_source():
    d = ingest.detect_source
    assert d("konvy_all_brands_summary_20261124_1758.csv").name == "konvy_coverage"
    assert d("konvy_all_brands_20261124_1758.xlsx").name == "konvy"
    assert d("watsons_all_brands_20261125_0943.csv").name == "watsons"
    assert d("watsons_all_brands_listing_20261117_0943.csv") is None
    assert d("lemon8_post_detail_20261124_2304.xlsx").name == "lemon8_post_detail"
    assert d("tiktok_videos_TH_7-30d_views_20261125_0955.xlsx").name == "tiktok_videos"
    assert d("random.xlsx") is None


def test_cumulative_files_dedup_and_copy(data):
    inbox = data / "data" / "inbox"
    konvy_rows([1, 2]).to_excel(inbox / "konvy_all_brands_20261117_1311.xlsx", index=False)
    first_bytes = (inbox / "konvy_all_brands_20261117_1311.xlsx").read_bytes()
    # ไฟล์ถัดไปของรอบเดียวกัน: แถวเก่าซ้ำ + แถวใหม่ + วันใหม่
    pd.concat([konvy_rows([1, 2]), konvy_rows([3], date="18/11/2026")]).to_excel(
        inbox / "konvy_all_brands_20261118_0754.xlsx", index=False)
    rows = ingest.run(ingest.inbox_files(), "inbox")
    assert [r["status"] for r in rows] == ["ok", "ok"]
    assert [r["rows_new"] for r in rows] == ["2", "1"]
    h = ingest.load_history(ingest.SOURCE_BY_NAME["konvy"])
    assert len(h) == 3 and set(h["_obs_date"]) == {"2026-11-17", "2026-11-18"}
    assert (data / "data" / "inbox" / "_done").exists() and not ingest.inbox_files()

    # สำเนาเนื้อหาเดียวกันแต่คนละไฟล์ -> no_new_rows; ไฟล์เดิมทุกไบต์ -> skipped
    konvy_rows([2, 1]).to_excel(inbox / "konvy_all_brands_20261119_1355.xlsx", index=False)  # แถวเดิม ลำดับต่าง
    (inbox / "konvy_all_brands_20261119_1356.xlsx").write_bytes(first_bytes)  # ไบต์เท่าไฟล์แรก
    rows = ingest.run(ingest.inbox_files(), "inbox")
    assert [r["status"] for r in rows] == ["no_new_rows", "skipped_same_file"]
    assert len(ingest.load_history(ingest.SOURCE_BY_NAME["konvy"])) == 3


def test_same_bytes_skipped(data):
    src = data / "scraper" / "lemon8" / "collected_data"
    src.mkdir(parents=True)
    lemon8_rows().to_excel(src / "lemon8_feed_20261124_2357.xlsx", index=False)
    assert ingest.run(ingest.scraper_files(), "scraper")[0]["status"] == "ok"
    assert ingest.run(ingest.scraper_files(), "scraper")[0]["status"] == "skipped_same_file"
    assert (src / "lemon8_feed_20261124_2357.xlsx").exists()   # ต้นทางไม่ถูกย้าย


def test_long_ids_kept_exact(data):
    lemon8_rows().to_excel(data / "data" / "inbox" / "lemon8_feed_20261124_2357.xlsx", index=False)
    ingest.run(ingest.inbox_files(), "inbox")
    h = ingest.load_history(ingest.SOURCE_BY_NAME["lemon8_feed"])
    assert set(h["_id"]) == {"7711614505192538632", "7683545259590042129"}
    assert set(h["_obs_date"]) == {"2026-11-24"}


def test_excel_damaged_ids_rejected(data):
    df = lemon8_rows()
    df["post_id"] = [7711614505192540000, 7683545259590040000]   # แบบที่ Excel save ทับ (ตัวเลข 15 หลัก + 0000)
    df.to_excel(data / "data" / "inbox" / "lemon8_feed_20261125_0948.xlsx", index=False)
    row = ingest.run(ingest.inbox_files(), "inbox")[0]
    assert row["status"] == "rejected" and "Excel" in row["reason"]
    rej = data / "data" / "inbox" / "_rejected"
    assert (rej / "lemon8_feed_20261125_0948.xlsx.reason.txt").exists()


def test_missing_column_and_unknown_rejected(data):
    inbox = data / "data" / "inbox"
    konvy_rows([1]).drop(columns="sold").to_excel(inbox / "konvy_all_brands_20261120_1328.xlsx", index=False)
    (inbox / "notes.xlsx").write_bytes(b"x")
    rows = {r["file"]: r for r in ingest.run(ingest.inbox_files(), "inbox")}
    assert "sold" in rows["konvy_all_brands_20261120_1328.xlsx"]["reason"]
    assert rows["notes.xlsx"]["status"] == "rejected"


def test_watsons_id_from_url(data):
    df = pd.DataFrame({"scraped_date": "17/11/2026", "product_name": ["a", "b"], "sold": [None, "30"],
                       "product_code": [None, None], "collected_at": "2026-11-17 09:58:24",
                       "product_url": ["https://www.watsons.co.th/th/x/p/BP_325421",
                                       "https://www.watsons.co.th/th/y/p/BP_262313"]})
    df.to_csv(data / "data" / "inbox" / "watsons_all_brands_20261117_1240.csv", index=False)
    ingest.run(ingest.inbox_files(), "inbox")
    h = ingest.load_history(ingest.SOURCE_BY_NAME["watsons"])
    assert set(h["_id"]) == {"BP_325421", "BP_262313"}


def test_summary_uses_file_time(data):
    pd.DataFrame({"brand": ["A", "B"], "status": ["done", "not run yet"]}).to_csv(
        data / "data" / "inbox" / "watsons_all_brands_summary_20261125_0943.csv", index=False)
    ingest.run(ingest.inbox_files(), "inbox")
    h = ingest.load_history(ingest.SOURCE_BY_NAME["watsons_coverage"])
    assert set(h["_obs_date"]) == {"2026-11-25 09:43"}


def test_tiktok_period_is_part_of_key(data):
    df = pd.DataFrame({"country": "TH", "period_days": [7, 30], "rank": [1, 1], "hashtag": "#x",
                       "hashtag_id": [70702267, 70702267], "posts": [1, 2], "views": [3, 4],
                       "industry_filter": None, "collected_at": "2026-11-20 15:26:35"})
    df.to_excel(data / "data" / "inbox" / "tiktok_hashtags_TH_7-30-90d_20261120_1527.xlsx", index=False)
    ingest.run(ingest.inbox_files(), "inbox")
    assert len(ingest.load_history(ingest.SOURCE_BY_NAME["tiktok_hashtags"])) == 2


def test_status_flags_old_data(data):
    konvy_rows([1]).to_excel(data / "data" / "inbox" / "konvy_all_brands_20261117_1311.xlsx", index=False)
    ingest.run(ingest.inbox_files(), "inbox")
    st = ingest.status(today=pd.Timestamp("2027-01-31").date()).set_index("source")
    assert "เก่า" in st.loc["konvy", "note"]
    assert st.loc["lemon8_feed", "note"] == "ยังไม่มีข้อมูล"


def test_konvy_catalog_hidden_sold_is_unknown():
    raw = pd.DataFrame({"sold_count": ["0.0", "12.0", None], "brand_name": "B", "brand": "B"})
    out = ingest.konvy_catalog_frame(raw)
    assert out["sold"].tolist() == [None, "12", None]
