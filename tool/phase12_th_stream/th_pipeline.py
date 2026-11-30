# -*- coding: utf-8 -*-
"""สายเทรนด์ไทย -> ไฟล์ที่ขั้น ⑪ เป็นต้นไปอ่าน (แทน ①-⑤ + ⑦ + ⑧-⑨ + ⑥ ของสาย worldwide)

🆕 (2026-11-25) part 2 ของสายเทรนด์ไทย v1 - รอบไทยไม่รัน ⑦ (ดึง Google worldwide + z-score) และ ⑥ (โมเดล worldwide)
แต่เขียนไฟล์ชื่อ/รูปแบบเดิมด้วยตัวเลขของโมเดลไทย ขั้นถัดไปจึงทำงานได้โดยแก้น้อยที่สุด:

  phase2_th_stream_result.json                 สาย "Thai": trends / keywords (รูปแบบเดียวกับสาย Search) + concepts ทั้งหมด + meta
  serpapi_forecast_run/step5a_monthly_trends.xlsx   ค่าการค้นหาไทยรายเดือนต่อ concept (Keyword = concept_id)
  serpapi_forecast_run/step5b_df_keyword_processed.xlsx  concept -> ชื่อเทรนด์
  phase2_growth_score_result.json              growth_score.compute_growth_scores() ด้วยโมเดลไทย (th_pool) - % ปีที่ 1-5 + ช่วง 80% + ประวัติ
  phase2_rank_score_final_mode_result.json     อันดับ = เฉลี่ยอันดับ (โมเดลไทยปีที่ 1, ค้นหาทั่วโลก 12 เดือน) ; Growth_Y1-5 = คะแนนของ ⑥
  phase2_paper_social_z_delta_result.json      master_report แบบย่อ (Status ว่าง - 🆕 2026-11-27 เอาระดับออก) - รอบไทยไม่มี z-score
  phase2_category_overall_result.json          ว่าง (⑧-⑨ ไม่ใช้กับรอบไทย)
ชื่อเทรนด์ = ชื่ออังกฤษของ concept (รายงานภาษาอังกฤษ) ; ชื่อไทยอยู่ใน "Trend Name TH" ให้รายงานภาษาไทยใช้
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TOOL_DIR = HERE.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase2_three_streams", HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import growth_score as gs  # noqa: E402
import th_gt  # noqa: E402
import th_pool  # noqa: E402
from common.streams import STREAM_FILES, THAI_STREAM  # noqa: E402

SIGNAL_COLS = ("search_growth_12m_pct", "world_growth_12m_pct", "konvy_products", "konvy_brands", "konvy_units_30d",
               "konvy_speed", "konvy_new_share", "konvy_top_brand", "konvy_top_brand_share", "fda_last12", "fda_prev12",
               "fda_growth_pct", "fda_per10k", "fda_end", "tiktok_tags", "tiktok_tags_rounds", "tiktok_videos",
               "tiktok_videos_rounds", "lemon8_posts", "lemon8_posts_rounds", "tiktok_tags_change_pct",
               "tiktok_videos_change_pct", "lemon8_posts_change_pct")


def trend_names(df: pd.DataFrame) -> pd.Series:
    """ชื่อเทรนด์ (อังกฤษ) ไม่ซ้ำกัน - ตัด / ( ) ที่ยาวเกิน"""
    names = df["name_en"].astype(str).str.strip()
    dup = names.duplicated(keep=False)
    names[dup] = names[dup] + " (" + df.index[dup] + ")"
    return names


def _val(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    return v.item() if hasattr(v, "item") else v


def export(df: pd.DataFrame, run_dir: Path, top_k: int, topic: str = "beauty and personal care (Thailand)", log=print) -> dict:
    from common import th_concepts as tc

    run_dir = Path(run_dir)
    everything = df[df["rank_score"].notna()].copy()
    # 🆕 (2026-11-25 แก้หลังเจ้าของงานทัก) รายงานเหมือนรอบเดิม: เทรนด์ในรายงาน = รายการสั้น top_k (ค่าเริ่มต้น 15 เท่ารอบสาย Search)
    # ไม่ใช่ทุก concept - concept ทั้งหมดยังใช้เป็น "ตลาด" (คะแนน percentile + ค่ากลางตลาด) และอยู่ใน Excel ชีต "ทุก concept"
    ranked = everything.head(top_k).copy()
    concepts = tc.load_concepts().set_index("concept_id")
    everything["trend"] = trend_names(everything)
    terms = {c: [t.strip() for t in str(concepts.at[c, "gt_terms"]).split(";") if t.strip()] for c in everything.index}
    month = df.attrs.get("month") or th_gt.latest_month()

    # 🆕 (2026-11-25 เจ้าของงานขอ) ชื่อเทรนด์ให้ LLM ตั้ง (เหมือนรอบเดิม) + คำอธิบายรูปแบบการค้นหาตลอดปี - ตรวจด้วยโค้ด (th_text.py)
    ranked["trend"], ranked["trend_th"] = everything.loc[ranked.index, "trend"], ranked["name_th"]
    patterns = {}
    try:
        import th_text
        chat, close = th_text.llm_chat()
        try:
            items = [{"id": i, "name_en": r["name_en"], "name_th": r["name_th"], "type": r["type"], "l2": r["l2_hint"],
                      "terms": terms[cid]} for i, (cid, r) in enumerate(ranked.iterrows())]
            names = th_text.trend_names(items, chat)
            used = set()
            for i, cid in enumerate(ranked.index):
                en = names[i]["en"] if names[i]["en"] not in used else f"{names[i]['en']} ({ranked.at[cid, 'name_en']})"
                used.add(en)
                ranked.at[cid, "trend"], ranked.at[cid, "trend_th"] = en, names[i]["th"]
            log(f"  ชื่อเทรนด์จาก LLM: {sum(n['source'] == 'llm' for n in names.values())}/{len(names)} ผ่านการตรวจ")
            series_th = th_gt.load("th", month, set(ranked.index))
            for cid, r in ranked.iterrows():
                patterns[cid] = th_text.trend_pattern(
                    {"name": r["trend"], "name_en": r["name_en"], "l2": r["l2_hint"],
                     # 🆕 (2026-11-26) โตเกิน 1,000% = ฐานเกือบศูนย์ -> ไม่ส่งเป็นตัวเลข (LLM เคยเขียน "เพิ่มขึ้น 5533%")
                     "growth12": (_val(r.get("search_growth_12m_pct")) if (r.get("search_growth_12m_pct") or 0) <= 1000 else "new (from near zero)"),
                     "y1": _val(r.get("y1_pct")), "y2": _val(r.get("y2_pct")),
                     "konvy_speed": _val(r.get("konvy_speed")), "fda_growth": _val(r.get("fda_growth_pct")),
                     "world12": _val(r.get("world_growth_12m_pct")),
                     "new_share_pct": None if pd.isna(r.get("konvy_new_share")) else int(round(100 * r["konvy_new_share"])),
                     "lemon8": _val(r.get("lemon8_posts")),
                     "tiktok": _val((r.get("tiktok_tags") or 0) + (r.get("tiktok_videos") or 0))}, series_th.get(cid), chat)
            log(f"  คำอธิบายรูปแบบ: {sum(p.get('source') == 'llm' for p in patterns.values())}/{len(patterns)} จาก LLM ผ่านการตรวจ")
        finally:
            close()
    except Exception as e:  # noqa: BLE001 - ไม่มีคีย์/LLM ล่ม = ใช้ชื่อ concept, ไม่มีคำอธิบาย
        log(f"  ⚠️ ข้อความจาก LLM ใช้ไม่ได้ ({str(e)[:120]}) - ใช้ชื่อ concept")
    everything.loc[ranked.index, "trend"] = ranked["trend"]

    # 1) สาย Thai (รูปแบบเดียวกับสาย Search ที่ ⑪ ⑯ อ่าน)
    trends, keywords = [], []
    for cid, r in ranked.iterrows():
        tags = [t for t in str(concepts.at[cid, "tags"]).split(";") if t.strip()]  # noqa: E501
        trends.append({
            "Trend Name": r["trend"], "Trend Name TH": r["trend_th"], "concept_id": cid, "Concept Type": r["type"],
            "Concept": r["name_en"], "Concept TH": r["name_th"], "Pattern": patterns.get(cid),
            "Members": ", ".join(dict.fromkeys(terms[cid] + tags)), "Product Categories": [r["l2_hint"]], "Places": ["Thailand"],
            "Key Benefits": r["name_en"], "Key Ingredients": r["name_en"] if r["type"] == "ingredient" else "",
            "Rank": int(r["rank"]),
            "Signals": {c: _val(r.get(c)) for c in SIGNAL_COLS if c in r.index},
        })
        keywords.append({"Trend Name": r["trend"], "Search_Keywords": ", ".join(terms[cid]),
                         "Product_Search_Keywords": ", ".join(dict.fromkeys(terms[cid] + [r["name_en"]]))})
    stream_path = run_dir / STREAM_FILES[THAI_STREAM]
    old = json.loads(stream_path.read_text(encoding="utf-8")) if stream_path.exists() else {}
    stream = {**old, "topic": topic, "stream": THAI_STREAM, "trends": trends, "keywords": keywords, "documents": [],
              "th_meta": {**(old.get("meta") or {}), "top_k": top_k}}
    stream_path.write_text(json.dumps(stream, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

    # 2) ค่าการค้นหาไทยรายเดือน + concept -> ชื่อเทรนด์ (รูปแบบผล ⑦)
    series = th_gt.load("th", month, set(everything.index))
    fdir = run_dir / gs.FORECAST_DIR_NAME
    fdir.mkdir(parents=True, exist_ok=True)
    monthly = pd.concat([pd.DataFrame({"Keyword": cid, "start_date": s.index, "search_avg": s.values})
                         for cid, s in series.items()], ignore_index=True)
    monthly.to_excel(fdir / gs.MONTHLY_FILE, index=False)
    mapping = pd.DataFrame({"Keyword": list(everything.index), "cluster_name": everything["trend"].tolist()})
    mapping.to_excel(fdir / gs.KEYWORD_MAP_FILE, index=False)

    # 3) คะแนนการเติบโตด้วยโมเดลไทย (โค้ดเดียวกับ ⑥ แต่ชุดฝึกไทย)
    growth = gs.compute_growth_scores(fdir, model="pool", pool_dir=th_pool.TH_POOL_DIR)
    growth["method"]["market"] = "Thailand (geo=TH, concept terms)"
    # คะแนน/ค่ากลางตลาดคิดจากทุก concept (keywords เก็บครบ) แต่คลัสเตอร์ = เฉพาะเทรนด์ในรายการสั้น
    keep = set(ranked["trend"])
    growth["clusters"] = [c for c in growth["clusters"] if c["trend"] in keep]
    growth["method"]["market_concepts"] = int(len(everything))
    gs.save_growth_scores(growth, run_dir)
    by_trend = {c["trend"]: c for c in growth["clusters"]}

    # 4) อันดับ (แทนผล ⑥)
    rows = []
    for n, (cid, r) in enumerate(ranked.iterrows(), 1):
        g = by_trend.get(r["trend"], {})
        rows.append({"Overall Rank": n, "Stream": THAI_STREAM, "Trend Name": r["trend"], "Rank Score": round(float(r["rank_score"]), 4),
                     "Mode": "final (thai: model y1 + world search)",
                     **{f"Growth_Y{h}": g.get(f"score_y{h}") for h in gs.HORIZONS},
                     **{f"Grade_Y{h}": g.get(f"grade_y{h}") for h in gs.HORIZONS},
                     "Past_Growth_Pct": g.get("past_growth_pct"), "Recent_Change_Pct": g.get("recent_change_pct"),
                     "Recent_Decline": g.get("recent_decline"), "Stream_Count": 1, "Cluster_Size": 1,
                     "Cluster_Size_Normalized": 1.0, "concept_id": cid})
    (run_dir / "phase2_rank_score_final_mode_result.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    # 5) ไฟล์ของขั้นที่รอบไทยไม่รัน (รูปแบบเดิม ค่าเท่าที่มี)
    master = [[i, r["trend"], "TH pool RandomForest", None, None, None, None, None,
               ", ".join(terms[cid]), "Thailand", "rich", None] for i, (cid, r) in enumerate(ranked.iterrows())]
    (run_dir / "phase2_paper_social_z_delta_result.json").write_text(json.dumps(
        {"_note": "รอบไทย: ไม่มี z-score (⑦ ไม่รัน) - Status ว่าง", "master_report": master,
         "llm_forecast_analysis": None}, ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / "phase2_category_overall_result.json").write_text(json.dumps(
        {"_note": "รอบไทย: ⑧-⑨ ไม่รัน", "category_level": [], "overall": {"Streams_Included": [THAI_STREAM]}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / "phase2_longevity_cross_source_result.json").write_text("{}", encoding="utf-8")   # ไม่มีการยืนยันข้ามสาย
    pd.DataFrame(columns=["cluster_id", "cluster_name", "Model", "Date", "Type", "z_score", "best_model"]).to_excel(
        fdir / "step5c_df_cluster_forecast.xlsx", index=False)   # รอบไทยไม่มีผลพยากรณ์ z-score ของ ⑦
    # 🆕 (2026-11-25) หน้า "คนไทยกำลังพูดถึงอะไร" แยกตามหมวด L2 (th_talk.py - ข้อมูลจริงล้วน)
    import th_talk
    th_talk.build(df.assign(thin=df["thin"].fillna(True)), {cid: (n, r["trend"], r["trend_th"]) for n, (cid, r) in enumerate(ranked.iterrows(), 1)}, run_dir)
    log(f"  เขียนไฟล์ให้ขั้น ⑪ ขึ้นไป: {len(ranked)} เทรนด์ (Top {top_k} = รายการเดือนนี้)")
    return {"n_trends": len(ranked), "as_of": growth["as_of"]}
