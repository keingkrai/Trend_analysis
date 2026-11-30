# -*- coding: utf-8 -*-
"""ตรวจความแม่นของพจนานุกรม concept ด้วย LLM (แทนคนตรวจ) - ชั้นที่ 1 ของการตรวจอัตโนมัติ

🆕 (2026-11-25) เจ้าของงานไม่อยากตรวจพจนานุกรมเอง -> ให้ LLM ตัดสินตัวอย่างที่ตัวจับคำจับได้ ว่าใช่ concept นั้นจริงไหม

ต่อ concept: สุ่มตัวอย่างที่จับได้ (ชื่อสินค้า Konvy ≤10, ชื่อ อย. ปี 2025 ≤5, โพสต์ Lemon8 feed ความงาม ≤5)
LLM (GLM-5 บน Bedrock, temperature 0) ตอบแค่ใช่ / ไม่ใช่ ต่อแต่ละตัวอย่าง - ไม่เขียนข้อความใดๆ ลงรายงาน
ความแม่น = ตัวอย่างที่ "ใช่" / ตัวอย่างทั้งหมด ; ต่ำกว่า 0.8 = ต้องแก้คำจับหรือตัด concept

เขียน: output/_review/th_concepts_llm_check.xlsx (สรุป + ตัวอย่างที่ผิด) + .json ; cache คำตอบที่ output/_checkpoints/concept_llm_check/
       และเขียนคอลัมน์ llm_precision / llm_n / llm_checked ลง config/th_concepts.csv
รัน (จากโฟลเดอร์ main): python tool/phase11_concepts/llm_check.py [--only id1,id2] [--no-write]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd

TOOL_DIR = Path(__file__).resolve().parents[1]
MAIN_DIR = TOOL_DIR.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase10_ingest", TOOL_DIR / "phase11_concepts", TOOL_DIR / "phase9_search_stream"):
    sys.path.insert(0, str(_p))

from common import th_concepts as tc  # noqa: E402

CACHE = MAIN_DIR / "output" / "_checkpoints" / "concept_llm_check"
OUT_DIR = MAIN_DIR / "output" / "_review"
N_PRODUCT, N_FDA, N_POST = 10, 5, 5
THRESHOLD = 0.8
SEED = 7

TYPE_RULE = {
    "ingredient": "the item contains, features or is about this ingredient / scent",
    "format": "the item IS this kind of product (or the post is about this kind of product)",
    "concern": "the item treats, targets or talks about this skin / hair / body / mouth problem",
    "claim": "the item claims or talks about this effect / property",
    "look": "the item is about this make-up / hair / nail look or style",
    "user": "the item is made for, or talks about, this group of users",
}
SYSTEM = """You check a keyword matcher for a Thai beauty-trend dictionary.
You get one beauty concept and numbered items (Thai / English product names or short social posts) that the matcher linked to it.
For each item answer true if the item really belongs to the concept by the rule given, false if the match is wrong
(the words only look alike, it is another product type, a shade/colour name, food, a brand name, or unrelated).
Judge only from the item text. When unsure, answer false.
Return JSON only: {"verdicts":[{"id":<item number>,"ok":true|false}]} with exactly one verdict per item."""


def samples(concepts: pd.DataFrame) -> dict:
    """{concept_id: [(source, text)]} - ตัวอย่างสุ่มแบบคงที่ (seed) จาก 3 แหล่ง"""
    import coverage as cov
    import ingest
    m = cov.market()
    f = cov.fda_names()
    f = f[f["year"] == 2025].reset_index(drop=True)
    lem = ingest.load_history(ingest.SOURCE_BY_NAME["lemon8_feed"])
    lem = lem[lem["feed"].isin(cov.BEAUTY_FEEDS)].reset_index(drop=True)
    lem_text = (lem["title"].fillna("") + " " + lem["text_preview"].fillna("")).str.slice(0, 220)
    m_names = m["product_name"].map(tc.product_text).str.strip()
    f_names = f["name"].map(tc.product_text).str.strip()
    rules = tuple(r for r in tc.concept_rules() if r.id in set(concepts["concept_id"]))
    hm = tc.match_matrix(m["product_name"], rules, product=True)
    hf = tc.match_matrix(f["name"], rules, product=True)
    hl = tc.match_matrix(lem_text, rules, social=True)
    out = {}
    for c in hm.columns:
        items = []
        for src, names, hits, k in (("konvy", m_names, hm, N_PRODUCT), ("fda", f_names, hf, N_FDA), ("lemon8", lem_text, hl, N_POST)):
            pool = names[hits[c].values].drop_duplicates()
            items += [(src, t) for t in pool.sample(min(k, len(pool)), random_state=SEED)]
        out[c] = items
    return out


def _key(row: pd.Series, items: list) -> str:
    blob = json.dumps([row["name_en"], row["name_th"], row["type"], items], ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:16]


def check_one(client, row: pd.Series, items: list) -> dict:
    """concept เดียว -> {"verdicts": [bool...]} (cache ตามเนื้อหา concept + ตัวอย่าง)"""
    if not items:
        return {"verdicts": []}
    path = CACHE / f"{row['concept_id']}_{_key(row, items)}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    import themes as th
    user = (f"Concept: {row['name_en']} ({row['name_th']}) - type: {row['type']}\n"
            f"Rule: {TYPE_RULE[row['type']]}\n\nItems:\n"
            + "\n".join(f"{i}. {t}" for i, (_, t) in enumerate(items, 1)))

    def parse(d):
        got = {int(v.get("id", -1)): bool(v.get("ok")) for v in d.get("verdicts", []) if isinstance(v, dict)}
        return [got.get(i) for i in range(1, len(items) + 1)]

    res = th._call(client, SYSTEM, user, 1500, parse, lambda v: v is not None and None not in v, row["concept_id"])
    out = {"verdicts": res} if res else {"verdicts": None}
    if res:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out | {"items": items}, ensure_ascii=False), encoding="utf-8")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="concept_id คั่นด้วย , (ค่าเริ่มต้น = ทุกตัวที่ใช้อยู่)")
    ap.add_argument("--no-write", action="store_true", help="ไม่เขียนคอลัมน์ลง th_concepts.csv")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from common.bootstrap import use_bedrock

    concepts = tc.load_concepts()
    if args.only:
        concepts = concepts[concepts["concept_id"].isin(args.only.split(","))]
    print(f"สุ่มตัวอย่าง {len(concepts)} concept ...", flush=True)
    sm = samples(concepts)
    rows, wrong = [], []
    with use_bedrock() as client, ThreadPoolExecutor(6) as ex:
        results = list(ex.map(lambda r: check_one(client, r, sm[r["concept_id"]]), [r for _, r in concepts.iterrows()]))
    for (_, r), res in zip(concepts.iterrows(), results):
        items, v = sm[r["concept_id"]], res["verdicts"]
        if v is None:
            rows.append({"concept_id": r["concept_id"], "n": len(items), "precision": None, "note": "LLM ไม่ตอบ"})
            continue
        by_src = {s: [ok for (src, _), ok in zip(items, v) if src == s] for s in ("konvy", "fda", "lemon8")}
        rows.append({"concept_id": r["concept_id"], "type": r["type"], "name_th": r["name_th"], "n": len(items),
                     "precision": round(sum(v) / len(v), 2) if v else None,
                     **{f"{s}_ok": f"{sum(x)}/{len(x)}" if x else "" for s, x in by_src.items()}})
        wrong += [{"concept_id": r["concept_id"], "source": src, "item": t} for (src, t), ok in zip(items, v) if not ok]
    res_df = pd.DataFrame(rows).sort_values("precision", na_position="first")
    low = res_df[res_df["precision"].fillna(0) < THRESHOLD]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT_DIR / "th_concepts_llm_check.xlsx", engine="openpyxl") as xw:
        res_df.to_excel(xw, sheet_name="ความแม่นต่อ concept", index=False)
        pd.DataFrame(wrong).to_excel(xw, sheet_name="ตัวอย่างที่ LLM ว่าผิด", index=False)
    checked = res_df.dropna(subset=["precision"])
    summary = {"concepts": len(res_df), "checked": len(checked), "items": int(checked["n"].sum()),
               "mean_precision": round(float(checked["precision"].mean()), 3) if len(checked) else None,
               "below_threshold": low["concept_id"].tolist(), "no_sample": res_df[res_df["n"] == 0]["concept_id"].tolist()}
    (OUT_DIR / "th_concepts_llm_check.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))

    if not args.no_write and not args.only:
        full = tc.load_concepts(active_only=False)
        p = res_df.set_index("concept_id")
        full["llm_precision"] = full["concept_id"].map(lambda c: "" if c not in p.index or pd.isna(p.at[c, "precision"]) else str(p.at[c, "precision"]))
        full["llm_n"] = full["concept_id"].map(lambda c: str(int(p.at[c, "n"])) if c in p.index else "")
        full["llm_checked"] = full["concept_id"].map(lambda c: date.today().isoformat() if c in p.index else "")
        full.to_csv(tc.CONCEPTS_CSV, index=False, encoding="utf-8-sig")
        tc.load_concepts.cache_clear()
        print(f"เขียน llm_precision ลง {tc.CONCEPTS_CSV.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
