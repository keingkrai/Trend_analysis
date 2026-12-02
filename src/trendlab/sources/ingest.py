# -*- coding: utf-8 -*-
"""㉓ Ingest - เอาไฟล์ที่ scrape มา (TikTok / Lemon8 / Konvy / Watsons) เข้าตารางประวัติของแต่ละแหล่ง

🆕 (2026-11-25) Phase 0 ของแผน "เทรนด์ประเทศไทย" - pipeline อ่านเฉพาะตารางประวัติที่นี่ ไม่ scrape เอง

ทำงานอย่างไร
- วางไฟล์ที่ไหนก็ได้ใน main/data/inbox/ (รันจากเครื่องไหนก็ได้) แล้วรันสคริปต์นี้
  หรือ --from-scraper อ่านตรงจาก Web_Scraping/data/*/collected_data (ไม่ย้ายไฟล์ต้นทาง)
- รู้แหล่งจากชื่อไฟล์ (ชื่อที่สคริปต์ scrape ตั้งให้ - อย่าเปลี่ยนชื่อ)
- เก็บเป็น "การเห็นครั้งหนึ่ง" ต่อแถว: id ของสินค้า/โพสต์/แฮชแท็ก + วันที่เห็น (_obs_date)
  ไฟล์ของ Konvy/Watsons เป็นจุดบันทึกสะสมของการเก็บรอบยาวหลายวัน -> แถวซ้ำ (id + วันเดียวกัน) เหลือแถวเดียว (ตัวที่เก็บล่าสุด)
  ไฟล์สำเนา = ไม่มีแถวใหม่ (บอกในทะเบียน)
- ทุกค่าเก็บเป็นข้อความตามไฟล์ดิบ (ไม่แปลงชนิด กัน id 19 หลักเพี้ยน) + คอลัมน์ระบบ _id _obs_date _file _ingested_at
- ตารางประวัติ: main/data/history/<แหล่ง>/<YYYY-MM>.parquet · ทะเบียนไฟล์: main/data/history/_registry.csv
- ไฟล์ใน inbox: สำเร็จ -> inbox/_done/<วันที่>/ · ไม่ผ่าน -> inbox/_rejected/ + <ชื่อไฟล์>.reason.txt

รัน (จากโฟลเดอร์ main):
  python -m trendlab.sources.ingest                    # อ่าน inbox
  python -m trendlab.sources.ingest --from-scraper     # อ่าน Web_Scraping/data/*/collected_data
  python -m trendlab.sources.ingest --backfill-konvy-catalog   # ครั้งเดียว: Konvy 6-9 ต.ค. จาก data/catalogs/konvy_product.csv
  python -m trendlab.sources.ingest --status           # สรุปแต่ละแหล่ง + เตือนข้อมูลเก่า
  เพิ่ม --dry-run เพื่อดูผลโดยไม่เขียนอะไร
env: TREND_DATA_DIR (แทน main/data) · TREND_SCRAPER_DIR (แทน <Web_Scraping>/data) · TREND_WEB_SCRAPING_DIR (ตำแหน่งโฟลเดอร์ Web_Scraping ทั้งโฟลเดอร์ - core.paths)
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from trendlab.core.paths import CACHE_DIR, KONVY_CSV, PROJECT_ROOT, WEB_SCRAPING_DIR  # noqa: E402

import pandas as pd

MAIN_DIR = PROJECT_ROOT
DEFAULT_SCRAPER_DIR = WEB_SCRAPING_DIR / "data"   # core.paths (env TREND_WEB_SCRAPING_DIR)
KONVY_CATALOG = KONVY_CSV

REGISTRY_COLUMNS = ["file", "sha256", "source", "origin", "status", "rows_in", "rows_new",
                    "obs_from", "obs_to", "reason", "ingested_at"]
SYSTEM_COLUMNS = ["_id", "_obs_date", "_file", "_ingested_at"]
FILE_STAMP = re.compile(r"_(\d{8})_(\d{4})(?:\.\w+)?$")
WATSONS_ID = re.compile(r"/p/([A-Za-z]+_\d+)")


@dataclass(frozen=True)
class Source:
    name: str
    prefixes: tuple            # ชื่อไฟล์ขึ้นต้นด้วย
    required: tuple            # คอลัมน์ที่ต้องมี
    id_col: str                # คอลัมน์ id (หรือ "" ถ้าสร้างเอง)
    key_extra: tuple = ()      # คอลัมน์ที่รวมเป็น key ด้วย (เช่น ช่วงวันของ TikTok)
    exclude: tuple = ()        # ชื่อไฟล์ที่มีคำนี้ = ไม่ใช่แหล่งนี้
    stale_days: int = 14       # เก่ากว่านี้ = เตือน
    coverage: bool = False     # ไฟล์ summary ของร้าน (สถานะรายแบรนด์ ไม่มีวันที่ในไฟล์ -> ใช้เวลาในชื่อไฟล์)


SOURCES = (
    Source("tiktok_hashtags", ("tiktok_hashtags_",),
           ("country", "period_days", "rank", "hashtag", "hashtag_id", "posts", "views", "collected_at"),
           "hashtag_id", ("period_days", "industry_filter")),
    Source("tiktok_videos", ("tiktok_videos_",),
           ("country", "period_days", "sort", "rank", "item_id", "title", "video_views", "collected_at"),
           "item_id", ("period_days", "sort", "category_filter")),
    Source("lemon8_feed", ("lemon8_feed_",),
           ("feed", "post_id", "title", "likes", "created_at_approx", "collected_at"), "post_id", ("feed",)),
    Source("lemon8_post_detail", ("lemon8_post_detail_",),
           ("post_id", "title", "views", "likes", "saves", "publish_time", "collected_at"), "post_id"),
    Source("lemon8_comments", ("lemon8_comments_",),
           ("post_id", "comment_id", "comment", "collected_at"), "comment_id"),
    Source("konvy_coverage", ("konvy_all_brands_summary_",), ("brand", "status"), "brand",
           stale_days=30, coverage=True),
    Source("konvy", ("konvy_all_brands_",), ("scraped_date", "product_id", "product_name", "sold", "collected_at"),
           "product_id", exclude=("summary",), stale_days=30),
    Source("watsons_coverage", ("watsons_all_brands_summary_",), ("brand", "status"), "brand",
           stale_days=30, coverage=True),
    Source("watsons", ("watsons_all_brands_",), ("scraped_date", "product_name", "sold", "product_url", "collected_at"),
           "", exclude=("summary", "listing"), stale_days=30),
)
SOURCE_BY_NAME = {s.name: s for s in SOURCES}


class Reject(Exception):
    """ไฟล์ใช้ไม่ได้ - ข้อความ = เหตุผลที่เขียนลง .reason.txt"""


# ---------------------------------------------------------------- paths
def data_dir() -> Path:
    return Path(os.getenv("TREND_DATA_DIR") or MAIN_DIR / "data")


def inbox_dir() -> Path:
    return data_dir() / "inbox"


def history_dir() -> Path:
    return data_dir() / "history"


def registry_path() -> Path:
    return history_dir() / "_registry.csv"


def scraper_dir() -> Path:
    return Path(os.getenv("TREND_SCRAPER_DIR") or DEFAULT_SCRAPER_DIR)


# ---------------------------------------------------------------- detect + read
def detect_source(name: str) -> Source | None:
    """แหล่งจากชื่อไฟล์ - prefix ยาวสุดชนะ (summary ก่อนไฟล์หลัก)"""
    low = name.lower()
    hits = [s for s in SOURCES
            if low.startswith(s.prefixes) and not any(x in low for x in s.exclude)]
    return max(hits, key=lambda s: max(len(p) for p in s.prefixes if low.startswith(p))) if hits else None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _cell_to_text(v) -> str | None:
    """ค่าเดียว -> ข้อความ (จำนวนเต็มที่เก็บเป็น float เช่น 12.0 -> '12'; ว่าง -> None)"""
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT:
        return None
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    if isinstance(v, (pd.Timestamp, datetime)):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    s = str(v).strip()
    return s or None


def id_damaged(ids: pd.Series) -> bool:
    """id ยาว >= 16 หลักที่ Excel ปัดเหลือ 15 หลัก: เป็นรูป 1.23E+18 หรือลงท้าย 0000 เกินครึ่ง"""
    t = ids.dropna().astype(str)
    if t.str.contains(r"^\d+(?:\.\d+)?[eE]\+?\d+$").any():
        return True
    long_ids = t[t.str.fullmatch(r"\d{16,}")]
    return len(long_ids) > 0 and long_ids.str.endswith("0000").mean() > 0.5


def read_raw(path: Path, source: Source) -> pd.DataFrame:
    """อ่านไฟล์ดิบเป็นข้อความทั้งหมด + กัน id ที่โดน Excel ตัด (15 หลัก)"""
    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
            df = df.replace({"": None})
        elif suffix in (".xlsx", ".xls"):
            df = pd.read_excel(path, dtype=object)
        else:
            raise Reject(f"ชนิดไฟล์ {suffix} ไม่รองรับ (ใช้ .csv หรือ .xlsx)")
    except Reject:
        raise
    except Exception as e:  # noqa: BLE001 - ไฟล์เสีย/เปิดไม่ได้ = reject พร้อมเหตุผล
        raise Reject(f"เปิดไฟล์ไม่ได้: {e}") from e
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[:, ~df.columns.duplicated()]   # ชื่อคอลัมน์ซ้ำ = เก็บตัวแรก

    # xlsx เก็บตัวเลขเป็น double (แม่นแค่ ~15 หลัก) - id ยาวที่ถูกต้องต้องเป็นช่องข้อความ (แบบที่สคริปต์ scrape เขียน)
    numeric_long = (source.id_col in df.columns and df[source.id_col].map(
        lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) >= 1e15).any())
    df = df.apply(lambda c: c.map(_cell_to_text)).astype(object)
    if source.id_col and source.id_col in df.columns and (numeric_long or id_damaged(df[source.id_col])):
            raise Reject(f"id ในคอลัมน์ {source.id_col} เพี้ยน (ตัวเลขยาวเกิน 15 หลักถูกปัด - "
                         "น่าจะเปิดแล้ว save ใน Excel) ใช้ไฟล์ที่สคริปต์ scrape สร้างโดยตรง")
    return df


def stamp_from_name(name: str) -> datetime | None:
    m = FILE_STAMP.search(name)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M")
    except ValueError:
        return None


def obs_dates(df: pd.DataFrame, file_name: str) -> pd.Series:
    """วันที่เห็นของแต่ละแถว: scraped_date (วัน/เดือน/ปี) > collected_at > เวลาในชื่อไฟล์"""
    out = pd.Series([None] * len(df), index=df.index, dtype=object)
    if "scraped_date" in df.columns:
        d = pd.to_datetime(df["scraped_date"], format="%d/%m/%Y", errors="coerce")
        iso = pd.to_datetime(df["scraped_date"], format="%Y-%m-%d", errors="coerce")
        d = d.fillna(iso)
        out = d.dt.strftime("%Y-%m-%d").where(d.notna(), None)
    if "collected_at" in df.columns and out.isna().any():
        c = pd.to_datetime(df["collected_at"], errors="coerce")
        out = out.where(out.notna(), c.dt.strftime("%Y-%m-%d").where(c.notna(), None))
    if out.isna().any():
        stamp = stamp_from_name(file_name)
        if stamp:
            out = out.where(out.notna(), stamp.strftime("%Y-%m-%d"))
    return out


def make_ids(df: pd.DataFrame, source: Source) -> pd.Series:
    if source.name == "watsons":
        ids = df["product_url"].fillna("").str.extract(WATSONS_ID, expand=False)
        return ids.where(ids.notna(), None)
    return df[source.id_col]


def normalise(df: pd.DataFrame, source: Source, file_name: str, now: str) -> pd.DataFrame:
    missing = [c for c in source.required if c not in df.columns]
    if missing:
        raise Reject(f"ขาดคอลัมน์ {', '.join(missing)} (แหล่ง {source.name}) - ไฟล์ต้องเป็นแบบที่สคริปต์ scrape สร้าง")
    if df.empty:
        raise Reject("ไฟล์ไม่มีข้อมูล")
    df = df.copy()
    df["_id"] = make_ids(df, source)
    if source.coverage:
        stamp = stamp_from_name(file_name)
        if not stamp:
            raise Reject("ไฟล์ summary ต้องมีเวลาในชื่อไฟล์ (…_YYYYMMDD_HHMM.csv) เพราะในไฟล์ไม่มีวันที่")
        df["_obs_date"] = stamp.strftime("%Y-%m-%d %H:%M")
    else:
        df["_obs_date"] = obs_dates(df, file_name)
    bad_id = df["_id"].isna()
    bad_date = df["_obs_date"].isna()
    if bad_id.all():
        raise Reject(f"ไม่มี id ในทุกแถว (คอลัมน์ {source.id_col or 'product_url'})")
    if bad_date.all():
        raise Reject("อ่านวันที่เก็บไม่ได้ทุกแถว (scraped_date / collected_at)")
    df = df[~bad_id & ~bad_date]
    df["_file"] = file_name
    df["_ingested_at"] = now
    return df


def dedup_key(source: Source, columns) -> list:
    return ["_id", "_obs_date"] + [c for c in source.key_extra if c in columns]


def key_strings(df: pd.DataFrame, key: list) -> pd.Series:
    """key เป็นข้อความเดียว (ค่าว่างทุกแบบ None/NaN/<NA> = "") - ใช้เทียบข้ามไฟล์และข้าม parquet"""
    k = df.reindex(columns=key).astype(object)
    k = k.where(k.notna(), "").astype(str)
    return k.agg("".join, axis=1) if len(k) else pd.Series([], dtype=str)


# ---------------------------------------------------------------- history store
def partition_path(source: Source, month: str) -> Path:
    return history_dir() / source.name / f"{month}.parquet"


def load_history(source: Source) -> pd.DataFrame:
    folder = history_dir() / source.name
    parts = sorted(folder.glob("*.parquet")) if folder.exists() else []
    if not parts:
        return pd.DataFrame()
    return pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)


def merge_into_history(new: pd.DataFrame, source: Source, dry_run: bool) -> None:
    """เพิ่มแถวเข้าแต่ละเดือน (ไฟล์ parquet ต่อเดือนของ _obs_date) - key ซ้ำเก็บแถวที่ ingest ล่าสุด"""
    new = new.assign(_month=new["_obs_date"].str[:7])
    for month, chunk in new.groupby("_month"):
        chunk = chunk.drop(columns="_month")
        path = partition_path(source, month)
        old = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=chunk.columns)
        key = dedup_key(source, set(old.columns) | set(chunk.columns))
        merged = pd.concat([old.astype(object), chunk.astype(object)], ignore_index=True)
        merged = merged.sort_values("_ingested_at", kind="stable")
        merged = merged[~key_strings(merged, key).duplicated(keep="last")]
        merged = merged.astype(object).where(merged.notna(), None)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            merged.astype("string").to_parquet(path, index=False)


def count_new_keys(new: pd.DataFrame, source: Source) -> int:
    """จำนวน key (id + วัน [+ ช่วง]) ในไฟล์ที่ยังไม่มีในประวัติ"""
    hist = load_history(source)
    key = dedup_key(source, set(new.columns) | set(hist.columns))
    new_keys = set(key_strings(new, key))
    if hist.empty:
        return len(new_keys)
    return len(new_keys - set(key_strings(hist, key)))


# ---------------------------------------------------------------- registry
def load_registry() -> pd.DataFrame:
    path = registry_path()
    if path.exists():
        return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return pd.DataFrame(columns=REGISTRY_COLUMNS)


def append_registry(rows: list, dry_run: bool) -> None:
    if dry_run or not rows:
        return
    reg = pd.concat([load_registry(), pd.DataFrame(rows, columns=REGISTRY_COLUMNS)], ignore_index=True)
    registry_path().parent.mkdir(parents=True, exist_ok=True)
    reg.to_csv(registry_path(), index=False, encoding="utf-8-sig")


# ---------------------------------------------------------------- one file
def ingest_file(path: Path, origin: str, known_sha: set, dry_run: bool = False, source: Source | None = None,
                transform=None) -> dict:
    """ไฟล์เดียว -> แถวทะเบียน (status: ok / no_new_rows / skipped_same_file / rejected)"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = dict.fromkeys(REGISTRY_COLUMNS, "")
    row.update(file=path.name, origin=origin, ingested_at=now)
    try:
        digest = sha256(path)
        row["sha256"] = digest
        source = source or detect_source(path.name)
        if source is None:
            raise Reject("ไม่รู้ว่าเป็นแหล่งไหนจากชื่อไฟล์ (รองรับ: "
                         + ", ".join(p for s in SOURCES for p in s.prefixes) + ")")
        row["source"] = source.name
        if digest in known_sha:
            row.update(status="skipped_same_file", reason="ไฟล์นี้ (เนื้อหาเดียวกันทุกไบต์) เข้าไปแล้ว")
            return row
        df = read_raw(path, source)
        if transform:
            df = transform(df)
        df = normalise(df, source, path.name, now)
        row["rows_in"] = str(len(df))
        row["obs_from"], row["obs_to"] = str(df["_obs_date"].min()), str(df["_obs_date"].max())
        n_new = count_new_keys(df, source)
        merge_into_history(df, source, dry_run)
        row["rows_new"] = str(n_new)
        if n_new == 0:
            row.update(status="no_new_rows", reason="ทุกแถวมีอยู่แล้ว (ไฟล์สำเนาของไฟล์ก่อนหน้า?)")
        else:
            row["status"] = "ok"
        known_sha.add(digest)
    except Reject as e:
        row.update(status="rejected", reason=str(e))
    return row


def _move(path: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / path.name
    i = 1
    while target.exists():
        target = dest_dir / f"{path.stem}_{i}{path.suffix}"
        i += 1
    shutil.move(str(path), str(target))
    return target


# ---------------------------------------------------------------- runs
def inbox_files() -> list:
    root = inbox_dir()
    if not root.exists():
        return []
    skip = {"_done", "_rejected"}
    return sorted(p for p in root.rglob("*")
                  if p.is_file() and not (set(p.relative_to(root).parts[:-1]) & skip)
                  and not p.name.startswith(("~$", ".")) and p.name.lower() != "readme.md")


def scraper_files() -> list:
    root = scraper_dir()
    found = list(root.glob("*/collected_data/*")) if root.exists() else []
    # 🆕 (2026-12-01) Lemon8 scraper อยู่ในโปรเจกต์แล้ว (trendlab.sources.scrapers.lemon8) - ผลลง output/cache/lemon8/collected_data
    found += list((CACHE_DIR / "lemon8" / "collected_data").glob("*"))
    return sorted(p for p in found
                  if p.is_file() and detect_source(p.name) is not None and not p.name.startswith("~$"))


def _file_order(p: Path):
    stamp = stamp_from_name(p.name)
    return (stamp or datetime.fromtimestamp(p.stat().st_mtime), p.name)


def run(files: list, origin: str, dry_run: bool = False, move_inbox: bool = True) -> list:
    reg = load_registry()
    known = set(reg.loc[reg["status"].isin(["ok", "no_new_rows"]), "sha256"]) if len(reg) else set()
    rows = []
    for path in sorted(files, key=_file_order):   # เก่าก่อน -> แถวซ้ำเก็บตัวที่ใหม่กว่า
        row = ingest_file(path, origin, known, dry_run)
        rows.append(row)
        print(f"  {row['status']:<18} {row['source'] or '?':<18} {path.name}"
              + (f"  แถวใหม่ {row['rows_new']}/{row['rows_in']}" if row["rows_in"] else "")
              + (f"  - {row['reason']}" if row["status"] == "rejected" else ""))
        if origin == "inbox" and move_inbox and not dry_run:
            if row["status"] == "rejected":
                moved = _move(path, inbox_dir() / "_rejected")
                moved.with_name(moved.name + ".reason.txt").write_text(row["reason"] + "\n", encoding="utf-8")
            else:
                _move(path, inbox_dir() / "_done" / date.today().isoformat())
    append_registry(rows, dry_run)
    return rows


def konvy_catalog_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Konvy ใน catalog เดิม (6-9 ต.ค.) -> คอลัมน์แบบไฟล์ scrape; sold_count 0 = ร้านซ่อนยอด -> ไม่รู้"""
    ren = {a: b for a, b in {"sold_count": "sold", "brand_name": "brand"}.items() if b not in df.columns}
    out = df.rename(columns=ren)
    if "sold" not in ren.values():          # มีคอลัมน์ sold อยู่แล้ว - ใช้ sold_count แทน (ตัวที่ catalog ใช้)
        out["sold"] = out["sold_count"]
    num = pd.to_numeric(out["sold"], errors="coerce")
    out["sold"] = num.map(lambda v: None if pd.isna(v) or v == 0 else str(int(v)) if float(v).is_integer() else str(v))
    out["_origin"] = "konvy_product.csv (catalog 2026-10)"
    return out


def backfill_konvy_catalog(dry_run: bool = False) -> dict:
    reg = load_registry()
    known = set(reg.loc[reg["status"].isin(["ok", "no_new_rows"]), "sha256"]) if len(reg) else set()
    row = ingest_file(KONVY_CATALOG, "backfill", known, dry_run, source=SOURCE_BY_NAME["konvy"],
                      transform=konvy_catalog_frame)
    print(f"  {row['status']:<18} konvy (catalog)    {KONVY_CATALOG.name}"
          + (f"  แถวใหม่ {row['rows_new']}/{row['rows_in']}" if row["rows_in"] else "")
          + (f"  - {row['reason']}" if row["reason"] else ""))
    append_registry([row], dry_run)
    return row


def status(today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    out = []
    for s in SOURCES:
        h = load_history(s)
        if h.empty:
            out.append({"source": s.name, "rows": 0, "items": 0, "first": "", "last": "", "days": "",
                        "note": "ยังไม่มีข้อมูล"})
            continue
        last = pd.to_datetime(h["_obs_date"].str[:10]).max().date()
        age = (today - last).days
        out.append({"source": s.name, "rows": len(h), "items": h["_id"].nunique(),
                    "first": h["_obs_date"].min()[:10], "last": last.isoformat(),
                    "days": h["_obs_date"].str[:10].nunique(),
                    "note": f"⚠️ เก่า {age} วัน (เกิน {s.stale_days})" if age > s.stale_days else ""})
    return pd.DataFrame(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="㉓ ingest: ไฟล์ scrape -> ตารางประวัติต่อแหล่ง")
    ap.add_argument("--from-scraper", action="store_true", help="อ่านจาก Web_Scraping/data/*/collected_data (ไม่ย้ายไฟล์)")
    ap.add_argument("--backfill-konvy-catalog", action="store_true", help="เพิ่ม Konvy 6-9 ต.ค. จาก catalog เดิม")
    ap.add_argument("--status", action="store_true", help="สรุปแต่ละแหล่ง")
    ap.add_argument("--dry-run", action="store_true", help="ไม่เขียน/ไม่ย้ายอะไร")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if not args.status:
        inbox_dir().mkdir(parents=True, exist_ok=True)
        if args.backfill_konvy_catalog:
            print(f"▶ backfill Konvy catalog: {KONVY_CATALOG}")
            backfill_konvy_catalog(args.dry_run)
        if args.from_scraper:
            files = scraper_files()
            print(f"▶ จาก scraper: {scraper_dir()} ({len(files)} ไฟล์)")
            run(files, "scraper", args.dry_run)
        files = inbox_files()
        print(f"▶ inbox: {inbox_dir()} ({len(files)} ไฟล์)")
        run(files, "inbox", args.dry_run)
    print("\n" + status().to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
