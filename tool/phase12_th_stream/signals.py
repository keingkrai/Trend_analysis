# -*- coding: utf-8 -*-
"""สัญญาณต่อ concept จากแหล่งที่ไม่ใช่การค้นหา (สายเทรนด์ไทย v1)

🆕 (2026-11-25)
  konvy   : ตลาดจริง - จำนวนสินค้า/แบรนด์, ยอดขายต่อ 30 วันจาก "ขายแล้ว" ที่เพิ่มระหว่าง 2 ช่วงที่เก็บ, ความเร็วเทียบตลาด (100 = เท่าตลาด),
            สัดส่วนสินค้าใหม่ (เห็นครั้งแรกหลังช่วงแรก), ส่วนแบ่งของแบรนด์อันดับ 1
  fda     : การจด อย. 12 เดือนล่าสุด เทียบ 12 เดือนก่อน (ตามหลังตลาด - ใช้ยืนยัน ไม่ใช้จัดอันดับ: Phase 2 ทดสอบแล้วทายอนาคตไม่ได้)
  social  : TikTok แฮชแท็ก/วิดีโอ + Lemon8 โพสต์ ที่จับ concept ได้ ในรอบล่าสุด ; เทียบรอบก่อนได้เมื่อมี >= 2 รอบ
ทุกแหล่งอ่านจากตารางประวัติ ㉓ (data/history) หรือ cache - ไม่มีข้อมูล = None (รายงานแสดง "ไม่มีข้อมูล")
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TOOL_DIR = HERE.parent
MAIN_DIR = TOOL_DIR.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase10_ingest"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from common import th_concepts as tc  # noqa: E402
import ingest  # noqa: E402

FDA_XLSX = TOOL_DIR / "product" / "FDA.xlsx"
FDA_CACHE_DIR = MAIN_DIR / "output" / "_checkpoints" / "th_fda"
MIN_DAYS = 14          # ช่วงห่างขั้นต่ำระหว่าง 2 ครั้งที่เห็นสินค้า ถึงจะคิดยอดขายต่อ 30 วัน
MIN_SNAPSHOTS = 2      # โซเชียล: ต้องมีอย่างน้อย 2 รอบถึงจะบอกว่าขึ้นหรือลง


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", "").str.extract(r"(\d+(?:\.\d+)?)")[0], errors="coerce")


# ------------------------------------------------------------------ Konvy
def konvy_products(hist: pd.DataFrame | None = None) -> pd.DataFrame:
    """ต่อสินค้า: ชื่อล่าสุด, แบรนด์, เห็นครั้งแรก/ล่าสุด, ยอดขายต่อ 30 วัน (None ถ้าเห็นครั้งเดียว/ห่างไม่พอ/ยอดลด)"""
    h = ingest.load_history(ingest.SOURCE_BY_NAME["konvy"]) if hist is None else hist
    if h.empty:
        return pd.DataFrame()
    h = h.assign(date=pd.to_datetime(h["_obs_date"].str[:10]), sold_n=_num(h["sold"])).sort_values("date")
    g = h.groupby("_id")
    first, last = g.first(), g.last()
    # ยอดขาย: ครั้งแรกและครั้งล่าสุดที่ "มีตัวเลข" (ร้านซ่อนยอด = ไม่รู้)
    known = h[h["sold_n"].notna()].groupby("_id")
    s0, s1 = known.first(), known.last()
    days = (s1["date"] - s0["date"]).dt.days
    units = (s1["sold_n"] - s0["sold_n"]) / days * 30
    units = units.where((days >= MIN_DAYS) & (s1["sold_n"] >= s0["sold_n"]))
    first_window = h["date"].min() + pd.Timedelta(days=MIN_DAYS)
    return pd.DataFrame({"name": last["product_name"], "brand": last["brand"], "first_seen": first["date"],
                         "last_seen": last["date"], "units_30d": units.reindex(last.index),
                         "is_new": first["date"] > first_window}).reset_index(names="product_id")


def konvy_signal(products: pd.DataFrame, rules=None) -> pd.DataFrame:
    if products.empty:
        return pd.DataFrame()
    hit = tc.match_matrix(products["name"], rules, product=True)
    latest = products["last_seen"].max() - pd.Timedelta(days=45)       # สินค้าที่ยังอยู่ในการเก็บรอบล่าสุด
    live = (products["last_seen"] >= latest).values
    known = products["units_30d"].notna().values
    m_rate = products.loc[known, "units_30d"].mean()
    rows = {}
    for c in hit.columns:
        idx = hit[c].values
        if not (idx & live).any():
            continue
        p = products[idx & live]
        u = products[idx & known]
        brand_units = u.groupby("brand")["units_30d"].sum()
        rows[c] = {"konvy_products": len(p), "konvy_brands": int(p["brand"].nunique()),
                   "konvy_units_30d": round(float(u["units_30d"].sum()), 0) if len(u) else None,
                   "konvy_speed": round(float(u["units_30d"].mean() / m_rate * 100), 0) if len(u) >= 5 and m_rate else None,
                   "konvy_new_share": round(float(p["is_new"].mean()), 2),
                   "konvy_top_brand_share": (round(float(brand_units.max() / brand_units.sum()), 2)
                                             if len(u) and brand_units.sum() > 0 else None),
                   "konvy_top_brand": brand_units.idxmax() if len(u) and brand_units.sum() > 0 else None}
    return pd.DataFrame.from_dict(rows, orient="index")


# ------------------------------------------------------------------ FDA
def _fda_cache_path() -> Path:
    key = hashlib.sha1((tc.CONCEPTS_CSV.read_bytes() + tc.MASKS_CSV.read_bytes()
                        + str(FDA_XLSX.stat().st_mtime).encode())).hexdigest()[:12]
    return FDA_CACHE_DIR / f"fda_monthly_{key}.csv"


def fda_monthly(log=print) -> pd.DataFrame:
    """จำนวนจดแจ้ง อย. รายเดือนต่อ concept (cache ตามเนื้อพจนานุกรม + เวลาไฟล์ FDA.xlsx ; ครั้งแรก ~15 นาที)"""
    path = _fda_cache_path()
    if path.exists():
        return pd.read_csv(path, index_col="month", parse_dates=True)
    log("  นับการจด อย. รายเดือนต่อ concept (ครั้งแรกหลังพจนานุกรมเปลี่ยน ~15 นาที)")
    raw = pd.read_excel(FDA_XLSX, dtype=str, usecols=["ชื่อเครื่องสำอาง", "ชื่อเครื่องสำอาง (อังกฤษ)", "วันที่อนุญาต"])
    d = raw["วันที่อนุญาต"].str.extract(r"(\d{1,2})/(\d{1,2})/(\d{4})").astype(float)
    month = pd.to_datetime(dict(year=d[2] - 543, month=d[1], day=1), errors="coerce")
    ok = month.notna().values
    name = (raw["ชื่อเครื่องสำอาง (อังกฤษ)"].fillna("") + " | " + raw["ชื่อเครื่องสำอาง"].fillna(""))[ok]
    hit = tc.match_matrix(name, product=True)
    out = hit.groupby(month[ok].values).sum()
    out["_total"] = month[ok].value_counts().sort_index().values
    out.index.name = "month"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path)
    return out


def fda_signal(monthly: pd.DataFrame) -> pd.DataFrame:
    if monthly.empty:
        return pd.DataFrame()
    m = monthly.sort_index()
    # เดือนสุดท้ายที่ข้อมูลครบ: ตัดเดือนท้ายที่จำนวนรวมต่ำกว่า 30% ของค่ากลาง (ไฟล์ดึงกลางเดือน)
    tot = m["_total"]
    end = tot[tot >= 0.3 * tot.median()].index.max()
    last12 = m.loc[end - pd.DateOffset(months=11):end].drop(columns="_total").sum()
    prev12 = m.loc[end - pd.DateOffset(months=23):end - pd.DateOffset(months=12)].drop(columns="_total").sum()
    t12 = m.loc[end - pd.DateOffset(months=11):end, "_total"].sum()
    return pd.DataFrame({"fda_last12": last12.astype(int), "fda_prev12": prev12.astype(int),
                         "fda_growth_pct": ((last12 + 1) / (prev12 + 1) - 1).mul(100).round(0),
                         "fda_per10k": (last12 / t12 * 1e4).round(1)}).assign(fda_end=end.strftime("%Y-%m"))


# ------------------------------------------------------------------ social
def _social_counts(df: pd.DataFrame, text: pd.Series, key_cols, rules=None) -> pd.DataFrame:
    """ต่อรอบ (วันที่เก็บ) x ชุดรายการ (key_cols เช่น ช่วงวัน/ตัวกรอง/feed) ต่อ concept: จำนวนรายการที่จับได้"""
    hit = tc.match_matrix(text, rules, social=True)
    hit.index = df.index
    key = df.reindex(columns=list(key_cols)).astype(str).agg("|".join, axis=1) if key_cols else pd.Series("", index=df.index)
    hit["_day"], hit["_key"] = df["_obs_date"].str[:10].values, key.values
    return hit.groupby(["_day", "_key"]).sum()


def _summarise(name: str, counts: pd.DataFrame, cols: dict) -> None:
    """รอบล่าสุด = ผลรวมทุกชุดรายการของวันล่าสุด ; % เปลี่ยน = เทียบวันก่อนหน้า เฉพาะชุดรายการที่มีทั้งสองวัน (เทียบของเหมือนกัน)"""
    days = sorted(counts.index.get_level_values("_day").unique())
    last = counts.xs(days[-1], level="_day")
    cols[name] = last.sum()
    cols[f"{name}_rounds"] = pd.Series(len(days), index=counts.columns)
    if len(days) >= MIN_SNAPSHOTS:
        prev = counts.xs(days[-2], level="_day")
        same = last.index.intersection(prev.index)
        if len(same):
            cols[f"{name}_change_pct"] = ((last.loc[same].sum() + 1) / (prev.loc[same].sum() + 1) - 1).mul(100).round(0)


def social_signal(rules=None) -> pd.DataFrame:
    cols = {}
    tag = ingest.load_history(ingest.SOURCE_BY_NAME["tiktok_hashtags"])
    if not tag.empty:
        _summarise("tiktok_tags", _social_counts(tag, tag["hashtag"], ("period_days", "industry_filter"), rules), cols)
    vid = ingest.load_history(ingest.SOURCE_BY_NAME["tiktok_videos"])
    if not vid.empty:
        _summarise("tiktok_videos", _social_counts(vid, vid["title"], ("period_days", "sort", "category_filter"), rules), cols)
    lem = ingest.load_history(ingest.SOURCE_BY_NAME["lemon8_feed"])
    if not lem.empty:
        text = lem["title"].fillna("") + " " + lem["text_preview"].fillna("") + " " + lem["hashtags_in_preview"].fillna("")
        _summarise("lemon8_posts", _social_counts(lem, text, ("feed",), rules), cols)
    return pd.DataFrame(cols)
