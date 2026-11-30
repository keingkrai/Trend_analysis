# -*- coding: utf-8 -*-
"""สายเทรนด์ไทย v1 - ทุก concept ความงามไทย: พยากรณ์ + สัญญาณ + อันดับ -> รายการเทรนด์ไทยประจำเดือน

🆕 (2026-11-25) เจ้าของงานเปลี่ยนทั้งระบบเป็นเทรนด์ประเทศไทย (แทน worldwide) ; ทดลองแล้วใน output/scratch/experiments/th_forecast_20261125

หน่วย = concept จาก config/th_concepts.csv (ชื่อเทรนด์ = คำไทยจริง ไม่ใช่ชื่อที่ LLM ตั้ง) x หมวด L2 (l2_hint)
1. พยากรณ์: Google Trends ไทยของ concept (th_gt) + โมเดลไทย (th_pool: RandomForest ชุดเดิม ฝึกจาก concept ไทย)
   ปีที่ 1-5 = % + ช่วง 80% (🆕 2026-11-25 เจ้าของงานสั่งให้ปีที่ 3-5 เป็นตัวเลขด้วย - ทดสอบแล้วปีที่ 3-5 ดีกว่าการทายว่าแนวโน้มเดิม
   ต่อไปเพียงเล็กน้อย (0.32-0.34 vs 0.25-0.30) และช่วง 80% กว้าง ±40-60% ; คอลัมน์ทิศทางยังคำนวณไว้)
2. อันดับ = ค่าเฉลี่ยของ (อันดับโมเดลไทยปีที่ 1, อันดับการค้นหาทั่วโลก 12 เดือน) - สูตรที่ทายการจด อย. 12 เดือนข้างหน้าได้ดีที่สุด
   (Spearman 0.26, บวกทุก 33 จุดตัด) ; แนวโน้ม อย. เองไม่ใช้จัดอันดับ (ทดสอบแล้วทำให้แย่ลง)
3. สัญญาณยืนยัน (signals.py): Konvy (สินค้า/แบรนด์/ยอดขายต่อ 30 วัน/สินค้าใหม่), อย. 12 เดือน, TikTok + Lemon8
🆕 (2026-11-27 เจ้าของงานสั่ง) เอาระดับ (stage) ออกทั้งหมด - เดิมไม่มีผลต่ออันดับอยู่แล้ว

เขียนลงโฟลเดอร์รอบ: phase2_th_stream_result.json + phase2_th_trends.xlsx
รัน (จากโฟลเดอร์ main):
  python -m trendlab.streams.thailand.th_stream                 รอบใหม่ output/runs/thailand_<เวลา>/ ใช้ข้อมูล Google เดือนล่าสุดใน cache
  python -m trendlab.streams.thailand.th_stream --fetch          ดึง Google Trends เดือนนี้ก่อน (~540 search ถ้ายังไม่มี cache)
  python -m trendlab.streams.thailand.th_stream --run <ชื่อโฟลเดอร์รอบ>
env: TREND_TH_TOP_K (ค่าเริ่มต้น 15 = จำนวนเทรนด์ในรายงาน)
"""
from __future__ import annotations
from trendlab.core import artifacts  # noqa: E402

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT, RUNS_DIR  # noqa: E402

import numpy as np
import pandas as pd

MAIN_DIR = PROJECT_ROOT

from trendlab.forecast import growth_score as gs  # noqa: E402
from trendlab.common import th_concepts as tc  # noqa: E402
from trendlab.streams.thailand import signals as sg  # noqa: E402
from trendlab.streams.thailand import th_gt  # noqa: E402
from trendlab.streams.thailand import th_pool  # noqa: E402

RESULT_FILE = artifacts.TH_STREAM
EXCEL_FILE = artifacts.TH_TRENDS_XLSX
TOP_K = int(os.getenv("TREND_TH_TOP_K") or 15)   # เทรนด์ในรายงาน (รายการสั้น) - เท่ารอบสาย Search (15)
PCT_YEARS = (1, 2, 3, 4, 5)     # แสดงเป็น % (🆕 2026-11-25 เจ้าของงาน: ปีที่ 3-5 เป็นตัวเลขด้วย)
DIRECTION_YEARS = (3, 4, 5)     # คำนวณทิศทางเก็บไว้ด้วย (ไม่ได้แสดงแทนตัวเลขแล้ว)
FLAT_BAND = 0.10                # |คาด| <= 10% = ทรงตัว
# 🆕 (2026-11-30 เจ้าของงานสั่ง) ตัดสัญญาณ Konvy (สินค้า/แบรนด์/ยอดขาย 30 วัน/ความเร็ว/สินค้าใหม่) ออกจากสายไทยก่อน -
# ไม่มีผลต่ออันดับ (ไม่เคยใช้คิดอันดับ) ; ชุดสินค้า Konvy ที่ ⑫ ⑬ ⑰ ใช้จับคู่ไม่เกี่ยว ; เปิดกลับด้วย TREND_TH_KONVY_SIGNAL=1
KONVY_SIGNAL = os.getenv("TREND_TH_KONVY_SIGNAL", "0") == "1"


def direction(p: float) -> str:
    return "ขึ้น" if p > FLAT_BAND else "ลง" if p < -FLAT_BAND else "ทรงตัว"


def forecast_table(series: dict, models: dict, band: dict) -> pd.DataFrame:
    kw = gs.predict_keywords(series, models).set_index("keyword")
    out = pd.DataFrame(index=kw.index)
    out["thin"] = kw["thin"].astype(bool)
    out["search_growth_12m_pct"] = (np.expm1(kw["momentum"]) * 100).round(0)
    for h in gs.HORIZONS:
        p = np.expm1(kw[f"pred_y{h}"])
        lo, hi = band[h]
        out[f"y{h}_pct"] = (p * 100).round(0)
        out[f"y{h}_low_pct"] = (((1 + p) * (1 + lo) - 1) * 100).round(0)
        out[f"y{h}_high_pct"] = (((1 + p) * (1 + hi) - 1) * 100).round(0)
        if h in DIRECTION_YEARS:
            out[f"y{h}_direction"] = p.map(lambda v: direction(v) if pd.notna(v) else None)
    return out


def world_growth(ww: dict, ids) -> pd.Series:
    out = {}
    for k in ids:
        s = ww.get(k)
        if s is None or len(s) < 24 or s.iloc[-12:].sum() == 0:
            continue
        v = s.to_numpy(float)
        out[k] = gs.features_at(v, len(v) - 1)["growth_past_12m"]
    return (np.expm1(pd.Series(out, dtype=float)) * 100).round(0)


def build(month: str | None = None, fda: bool = True, log=print) -> pd.DataFrame:
    concepts = tc.load_concepts().set_index("concept_id")
    month = month or th_gt.latest_month()
    th = th_gt.load("th", month, set(concepts.index))
    ww = th_gt.load("ww", month, set(concepts.index))
    frozen = th_pool.frozen(log=log)
    fc = forecast_table(th, frozen["models"], frozen["band"])
    df = concepts[["type", "name_th", "name_en", "l2_hint", "llm_precision"]].join(fc, how="inner")
    df["world_growth_12m_pct"] = world_growth(ww, df.index)
    ok = ~df["thin"]
    r_th = df.loc[ok, "y1_pct"].rank(pct=True)
    r_ww = df.loc[ok, "world_growth_12m_pct"].rank(pct=True)
    df.loc[ok, "rank_score"] = pd.concat([r_th, r_ww], axis=1).mean(axis=1, skipna=True).round(3)
    if KONVY_SIGNAL:
        log("  สัญญาณ Konvy ...")
        df = df.join(sg.konvy_signal(sg.konvy_products()))
    if fda:
        log("  สัญญาณ อย. ...")
        df = df.join(sg.fda_signal(sg.fda_monthly(log=log)))
    log("  สัญญาณ TikTok / Lemon8 ...")
    df = df.join(sg.social_signal())
    df = df.sort_values("rank_score", ascending=False, na_position="last")
    df["rank"] = range(1, len(df) + 1)
    df.loc[df["rank_score"].isna(), "rank"] = None
    df.attrs.update(month=month, model=frozen["info"], band=frozen["band"])
    return df


def write(df: pd.DataFrame, run_dir: Path, top_k: int = TOP_K) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    eligible = df[df["rank_score"].notna()]
    top = eligible.head(top_k)
    clean = df.reset_index(names="concept_id").astype(object).where(df.reset_index().notna(), None)
    meta = {"stream": "Thai", "data_month": df.attrs.get("month"), "built": datetime.now().isoformat(timespec="seconds"),
            "n_concepts": int(len(df)), "n_ranked": int(len(eligible)), "top_k": top_k,
            "rank_method": "mean(rank(TH model year 1), rank(world search 12 m))",
            "pct_years": list(PCT_YEARS), "direction_years": list(DIRECTION_YEARS),
            "forecast_band_80": {str(k): list(v) for k, v in df.attrs.get("band", {}).items()},
            "model": df.attrs.get("model")}
    result = {"_note": "สายเทรนด์ไทย v1 (src/trendlab/streams/thailand/th_stream.py)", "meta": meta,
              "top": top.index.tolist(), "concepts": clean.to_dict(orient="records")}
    (run_dir / RESULT_FILE).write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    _excel(df, top, meta, run_dir / EXCEL_FILE)
    return meta


TH_COLS = {
    "rank": "อันดับ", "name_th": "เทรนด์", "name_en": "ชื่ออังกฤษ", "type": "ชนิด", "l2_hint": "หมวด",
    "y1_pct": "คาดปีที่ 1 (%)", "y1_low_pct": "ปีที่ 1 ต่ำ", "y1_high_pct": "ปีที่ 1 สูง",
    "y2_pct": "คาดปีที่ 2 (%)", "y2_low_pct": "ปีที่ 2 ต่ำ", "y2_high_pct": "ปีที่ 2 สูง",
    "y3_pct": "คาดปีที่ 3 (%)", "y3_low_pct": "ปีที่ 3 ต่ำ", "y3_high_pct": "ปีที่ 3 สูง",
    "y4_pct": "คาดปีที่ 4 (%)", "y4_low_pct": "ปีที่ 4 ต่ำ", "y4_high_pct": "ปีที่ 4 สูง",
    "y5_pct": "คาดปีที่ 5 (%)", "y5_low_pct": "ปีที่ 5 ต่ำ", "y5_high_pct": "ปีที่ 5 สูง",
    "search_growth_12m_pct": "ค้นหาไทย 12 เดือนที่ผ่านมา (%)", "world_growth_12m_pct": "ค้นหาทั่วโลก 12 เดือน (%)",
    "konvy_products": "Konvy สินค้า", "konvy_brands": "Konvy แบรนด์", "konvy_units_30d": "Konvy ขาย/30 วัน",
    "konvy_speed": "Konvy ความเร็ว (ตลาด=100)", "konvy_new_share": "Konvy สินค้าใหม่", "konvy_top_brand": "แบรนด์ขายมากสุด",
    "konvy_top_brand_share": "ส่วนแบ่งแบรนด์อันดับ 1", "fda_last12": "อย. 12 เดือน", "fda_growth_pct": "อย. เทียบปีก่อน (%)",
    "fda_per10k": "อย. ต่อ 10,000", "tiktok_tags": "TikTok แท็ก", "tiktok_videos": "TikTok วิดีโอ",
    "lemon8_posts": "Lemon8 โพสต์", "rank_score": "คะแนนอันดับ", "llm_precision": "ความแม่นของคำจับ",
}


def _excel(df, top, meta, path):
    def view(x):
        x = x.reset_index(names="concept_id")
        cols = ["concept_id"] + [c for c in TH_COLS if c in x.columns]
        return x[cols].rename(columns=TH_COLS)
    how = pd.DataFrame({"วิธีคิด": [line for line in [
        f"ข้อมูล Google Trends ถึงเดือน {meta['data_month']} (เดือนที่ดึง) ; หน่วย = concept ความงามไทยจากพจนานุกรม",
        "อันดับ = เฉลี่ยของอันดับ (โมเดลไทยปีที่ 1) กับ (การค้นหาทั่วโลก 12 เดือน) - สูตรที่ทายการจด อย. ได้ดีที่สุดในการทดสอบ",
        "คาดปีที่ 1-5 = % เทียบ 12 เดือนล่าสุด พร้อมช่วงที่ผลจริงตก ~80% ; ปีที่ 3-5 ช่วงกว้าง (±40-60%) ใช้ดูทิศทางมากกว่าตัวเลขตรงๆ",
        "Konvy ขาย/30 วัน มาจาก 'ขายแล้ว' ที่เพิ่มระหว่าง ต.ค. กับ พ.ย. 2026 (รวมช่วง 11.11 จึงสูงกว่าปกติ) ; ร้านซ่อนยอด = ไม่นับ"
        if "konvy_products" in df.columns else None,
        "อย. ตามหลังตลาด ใช้ยืนยันเท่านั้น ; TikTok / Lemon8 ยังมีข้อมูลรอบเดียว จึงยังบอกขึ้น/ลงไม่ได้",
    ] if line]})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        view(top).to_excel(xw, sheet_name="เทรนด์ไทย", index=False)
        view(df).to_excel(xw, sheet_name="ทุก concept", index=False)
        how.to_excel(xw, sheet_name="วิธีคิด", index=False)


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=os.getenv("TREND_RUN_ID") or "")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--no-fda", action="store_true")
    ap.add_argument("--top", type=int, default=TOP_K)
    a = ap.parse_args(argv)
    run = a.run or f"thailand_{datetime.now():%Y%m%d_%H%M%S}"
    run_dir = RUNS_DIR / run
    print(f"สายเทรนด์ไทย v1 -> {run_dir}")
    if a.fetch:
        c = tc.load_concepts()
        for geo in th_gt.GEOS:
            print(f"  {geo}: {th_gt.fetch(c, geo)}")
    df = build(fda=not a.no_fda)
    meta = write(df, run_dir, a.top)
    from trendlab.streams.thailand import th_pipeline   # 🆕 part 2: ไฟล์ที่ขั้น ⑪ ขึ้นไปอ่าน (แทน ①-⑤ ⑦ ⑧-⑨ ⑥ ของสาย worldwide)
    th_pipeline.export(df, run_dir, a.top)
    print(json.dumps({k: meta[k] for k in ("data_month", "n_concepts", "n_ranked")}, ensure_ascii=False))
    cols = ["name_th", "l2_hint", "y1_pct", "y2_pct", "y3_pct", "y5_pct", "world_growth_12m_pct", "konvy_speed", "fda_growth_pct", "rank_score"]
    print(df.head(a.top)[[c for c in cols if c in df.columns]].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
