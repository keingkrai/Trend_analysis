# -*- coding: utf-8 -*-
"""โมเดลพยากรณ์ไทย: ชุดฝึก = อนุกรม Google Trends ไทยของทุก concept + แถบความคลาดเคลื่อน 80% (สายเทรนด์ไทย v1)

🆕 (2026-11-25) ใช้โค้ดโมเดลเดิมทั้งหมด (growth_score: ฟีเจอร์, RandomForest ต่อปี ; growth_pool: บันทึกชุด + แคชโมเดล)
ต่างแค่ "ชุดฝึก" = concept ไทย (geo=TH, คำไทย+อังกฤษ) แทน 517 คำ worldwide - เก็บแยกที่ tool/phase12_th_stream/th_pool/

ผลทดสอบ (Phase 2, output/_experiments/th_forecast_20261125): Spearman ปีที่ 1..5 = 0.50 / 0.33 / 0.28 / 0.29 / 0.28
(ทายว่าแนวโน้มเดิมต่อไป 0.33 / 0.29 / 0.27 / 0.25 / 0.30) -> ปีที่ 1-2 แสดง % ได้, ปีที่ 3-5 แสดงเป็นทิศทาง + ช่วง

คำสั่ง (จากโฟลเดอร์ main):
  python tool/phase12_th_stream/th_pool.py --build       สร้างชุดฝึกจาก cache เดือนล่าสุด + calibrate (~5 นาที)
  python tool/phase12_th_stream/th_pool.py --status
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TOOL_DIR = HERE.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase2_three_streams", HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import growth_pool  # noqa: E402
import growth_score as gs  # noqa: E402
import th_gt  # noqa: E402

TH_POOL_DIR = HERE / "th_pool"
CUTOFFS = pd.date_range("2016-06-01", "2022-06-01", freq="12MS")
FOLDS = 3


def enough_at(s: pd.Series, when=gs.LAST_TRUSTED_MONTH) -> bool:
    if when not in s.index:
        return False
    return gs.has_enough_data(s.to_numpy(float), s.index.get_loc(when))


def build_pool(month: str | None = None) -> dict:
    series = th_gt.load("th", month)
    pool = {k: s for k, s in series.items() if enough_at(s)}
    return growth_pool.save_pool(pool, [f"th_concepts_gt/{month or th_gt.latest_month()} (geo=TH, concept terms)"],
                                 TH_POOL_DIR) | {"_dropped_thin": sorted(set(series) - set(pool))}


def calibrate(log=print) -> dict:
    """walk-forward รายปี 2016-06..2022-06 ; concept แบ่ง 3 กลุ่ม (concept ที่ทดสอบไม่อยู่ในชุดฝึก)
    แถบ 80% = เปอร์เซ็นไทล์ 10/90 ของ (ผลจริง ÷ ที่ทาย - 1) ระดับ concept ; + Spearman โมเดล vs แนวโน้มเดิม"""
    from scipy.stats import spearmanr
    from sklearn.ensemble import RandomForestRegressor

    pool, _ = growth_pool.load_pool(TH_POOL_DIR)
    sm = gs.build_samples(pool)
    keys = sorted(sm["keyword"].unique())
    perm = np.random.default_rng(42).permutation(len(keys))
    fold = {keys[j]: n % FOLDS for n, j in enumerate(perm)}
    sm["fold"] = sm["keyword"].map(fold)
    last = gs._month_index(gs.LAST_TRUSTED_MONTH)
    out = {"forecast_band_80": {}, "level_err_pct": {}, "no_change_err_pct": {}, "spearman_keyword": {},
           "spearman_momentum": {}, "n_points": {}}
    for h, (_, b) in gs.HORIZONS.items():
        feats, tgt = gs.MODEL_FEATURES[h], f"t_y{h}"
        ratios, rho, rho_m, act = [], [], [], []
        for c in CUTOFFS:
            ci = gs._month_index(c)
            if ci + b > last:
                continue
            te_all = sm[(sm["month"] == ci) & sm[tgt].notna()]
            parts = []
            for k in range(FOLDS):
                tr = sm[(sm["month"] + b <= ci) & sm[tgt].notna() & (sm["fold"] != k)]
                te = te_all[te_all["fold"] == k]
                if len(tr) < 200 or te.empty:
                    continue
                m = RandomForestRegressor(**gs.RF_PARAMS).fit(tr[feats], tr[tgt])
                parts.append(te.assign(pred=m.predict(te[feats])))
            if not parts:
                continue
            te = pd.concat(parts)
            ratios += list(np.expm1(te[tgt] - te["pred"]))
            act += list(np.expm1(te[tgt]))
            rho.append(spearmanr(te["pred"], te[tgt])[0])
            rho_m.append(spearmanr(te["growth_past_12m"], te[tgt])[0])
        r, key = pd.Series(ratios), str(h)
        out["forecast_band_80"][key] = [round(float(r.quantile(0.10)), 2), round(float(r.quantile(0.90)), 2)]
        out["level_err_pct"][key] = round(100 * float(r.abs().median()), 1)
        out["no_change_err_pct"][key] = round(100 * float(pd.Series(act).abs().median()), 1)
        out["spearman_keyword"][key] = round(float(np.mean(rho)), 3)
        out["spearman_momentum"][key] = round(float(np.mean(rho_m)), 3)
        out["n_points"][key] = len(r)
        log(f"  ปีที่ {h}: Spearman {out['spearman_keyword'][key]:+.2f} (แนวโน้มเดิม {out['spearman_momentum'][key]:+.2f}) "
            f"แถบ 80% {out['forecast_band_80'][key]} คลาดเคลื่อนกลาง {out['level_err_pct'][key]}%")
    out["method"] = ("walk-forward รายปี 2016-06..2022-06, concept แบ่ง 3 กลุ่ม (concept ที่ทดสอบไม่อยู่ในชุดฝึก), "
                     "ระดับ concept, เฉลยถึง " + gs.LAST_TRUSTED_MONTH.strftime("%Y-%m"))
    growth_pool.save_calibration(out, TH_POOL_DIR)
    return out


def frozen(log=print) -> dict:
    """โมเดลไทยที่ฝึกแล้ว (แคชที่ output/_checkpoints/growth_pool_models/ ตามเนื้อชุดฝึก)"""
    return growth_pool.frozen_model(pool_dir=TH_POOL_DIR, log=log)


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    if a.build:
        m = build_pool()
        print(f"ชุดฝึกไทย: {m['n_keywords']} concept ({m['first_month']}..{m['last_month']}) ; ข้อมูลไม่พอ {len(m['_dropped_thin'])}")
        calibrate()
    manifest = json.loads((TH_POOL_DIR / growth_pool.MANIFEST_FILE).read_text(encoding="utf-8"))
    print(json.dumps({k: manifest.get(k) for k in ("built", "n_keywords", "last_month", "forecast_band_80")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
