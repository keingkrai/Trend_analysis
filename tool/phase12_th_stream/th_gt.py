# -*- coding: utf-8 -*-
"""Google Trends รายเดือนต่อ concept ไทย - ดึง + cache + อ่าน (สายเทรนด์ไทย v1)

🆕 (2026-11-25) ย้ายจากการทดลอง output/_experiments/th_forecast_20261125/fetch.py

  th : geo=TH, คำค้นทั้งหมดของ concept (ไทย + อังกฤษ ไม่เกิน 5) ในคำขอเดียว -> สเกลเดียวกัน แล้วรวมเป็นเส้นเดียว
  ww : ทั่วโลก, คำอังกฤษของ concept (ไม่มีคำอังกฤษ = ใช้ name_en)
1 SerpAPI search ต่อ concept ต่อพื้นที่ ; cache ต่อเดือนที่ดึง: output/_checkpoints/th_concepts_gt/<YYYY-MM>/<th|ww>/<concept_id>.json
เดือนล่าสุดของข้อมูล = เดือนที่จบแล้ว (เดือนที่กำลังดำเนินอยู่ถูกตัดทิ้ง เพราะค่ายังไม่ครบเดือน)
"""
from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

TOOL_DIR = Path(__file__).resolve().parents[1]
MAIN_DIR = TOOL_DIR.parent
CACHE_ROOT = MAIN_DIR / "output" / "_checkpoints" / "th_concepts_gt"
GEOS = ("th", "ww")


def month_key(d: date | None = None) -> str:
    return (d or date.today()).strftime("%Y-%m")


def cache_dir(geo: str, month: str | None = None) -> Path:
    return CACHE_ROOT / (month or month_key()) / geo


def terms(row, geo: str) -> list:
    gt = [t.strip() for t in str(row["gt_terms"]).split(";") if t.strip()]
    if geo == "th":
        return gt[:5]
    en = [t for t in gt if t.isascii()]
    return (en or [str(row["name_en"]).split("/")[0].split("(")[0].strip().lower()])[:5]


def fetch(concepts: pd.DataFrame, geo: str, month: str | None = None, log=print) -> dict:
    """ดึงเฉพาะ concept ที่ยังไม่มีใน cache ของเดือนนี้ คืน {"ok", "empty", "fail", "searches"}"""
    import sys
    sys.path.insert(0, str(TOOL_DIR))
    from common.serpapi_keys import POOL

    out = cache_dir(geo, month)
    out.mkdir(parents=True, exist_ok=True)
    todo = [r for _, r in concepts.iterrows() if not (out / f"{r['concept_id']}.json").exists()]
    stats = {"ok": 0, "empty": 0, "fail": 0, "searches": len(todo)}
    if not todo:
        return stats
    log(f"  ดึง Google Trends {geo.upper()} {len(todo)} concept (1 search ต่อ concept)")
    for n, r in enumerate(todo, 1):
        qs = terms(r, geo)
        params = {"engine": "google_trends", "q": ",".join(qs), "date": "all", "tz": "420", "data_type": "TIMESERIES"}
        if geo == "th":
            params["geo"] = "TH"
        res = POOL.search(params)
        f = out / f"{r['concept_id']}.json"
        if "error" in res:
            err = str(res["error"])
            if "hasn't returned any results" in err or "no results" in err.lower():
                f.write_text(json.dumps({"timeline_data": [], "queries": qs, "_note": err}, ensure_ascii=False), encoding="utf-8")
                stats["empty"] += 1
            else:
                stats["fail"] += 1
                log(f"    ⚠️ {r['concept_id']}: {err[:120]}")
            continue
        data = res.get("interest_over_time", {}) or {}
        data["queries"] = qs
        f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        stats["ok" if data.get("timeline_data") else "empty"] += 1
        if n % 50 == 0:
            log(f"    {n}/{len(todo)}")
    return stats


def parse(path: Path, last_full_month: pd.Timestamp | None = None) -> pd.Series | None:
    """ไฟล์ cache -> อนุกรมรายเดือน (ผลรวมของทุกคำในคำขอ) ; ไม่มีข้อมูล = None"""
    d = json.loads(path.read_text(encoding="utf-8"))
    rows = d.get("timeline_data") or []
    if not rows:
        return None
    idx = pd.to_datetime([r["date"] for r in rows], format="%b %Y", errors="coerce")
    vals = [sum(float(v.get("extracted_value") or 0) for v in r["values"]) for r in rows]
    s = pd.Series(vals, index=idx)
    s = s[s.index.notna()]
    if last_full_month is not None:
        s = s[s.index <= last_full_month]
    return s.astype(float)


def last_full_month_of(month: str) -> pd.Timestamp:
    """เดือนที่ดึง 2026-11 -> ข้อมูลครบถึง 2026-10"""
    return pd.Timestamp(f"{month}-01") - pd.DateOffset(months=1)


def load(geo: str, month: str | None = None, ids=None) -> dict:
    """{concept_id: อนุกรม} จาก cache ของเดือนนั้น (เฉพาะที่มีข้อมูล)"""
    month = month or latest_month()
    folder = cache_dir(geo, month)
    end = last_full_month_of(month)
    out = {}
    for f in sorted(folder.glob("*.json")):
        if ids is not None and f.stem not in ids:
            continue
        s = parse(f, end)
        if s is not None and len(s):
            out[f.stem] = s
    return out


def latest_month() -> str | None:
    months = sorted(p.name for p in CACHE_ROOT.glob("????-??") if any((p / g).glob("*.json") for g in GEOS))
    return months[-1] if months else None


def seed_from_experiment(folder: Path, month: str) -> int:
    """ครั้งเดียว: คัดลอกไฟล์ที่ดึงในการทดลอง Phase 2 (raw_th / raw_ww) มาเป็น cache ของเดือนนั้น (ไม่ทับไฟล์ที่มีอยู่)"""
    n = 0
    for geo in GEOS:
        src, dst = Path(folder) / f"raw_{geo}", cache_dir(geo, month)
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.glob("*.json"):
            if not (dst / f.name).exists():
                shutil.copy2(f, dst / f.name)
                n += 1
    return n
