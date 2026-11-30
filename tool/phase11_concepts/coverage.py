# -*- coding: utf-8 -*-
"""วัดว่าพจนานุกรม concept จับข้อมูลจริงได้แค่ไหน + สร้างไฟล์ให้คนไทยตรวจ

🆕 (2026-11-25) Phase 1 ของแผน "เทรนด์ประเทศไทย"

อ่าน: ตลาด Konvy (tool/product/market/market_product.csv), อย. (FDA.xlsx ผ่าน cache parquet),
      Lemon8 + TikTok จากตารางประวัติ (data/history - ㉓ ingest)
เขียน: output/_review/th_concepts_review.xlsx (ชีตให้ตรวจ + ตัวอย่าง) และ coverage.json (ตัวเลขสรุป)

รัน (จากโฟลเดอร์ main): python tool/phase11_concepts/coverage.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

TOOL_DIR = Path(__file__).resolve().parents[1]
MAIN_DIR = TOOL_DIR.parent
sys.path.insert(0, str(TOOL_DIR))
sys.path.insert(0, str(TOOL_DIR / "phase10_ingest"))

from common import th_concepts as tc  # noqa: E402
import ingest  # noqa: E402

MARKET_CSV = TOOL_DIR / "product" / "market" / "market_product.csv"
FDA_XLSX = TOOL_DIR / "product" / "FDA.xlsx"
FDA_CACHE = MAIN_DIR / "output" / "_checkpoints" / "fda_names.parquet"
OUT_DIR = MAIN_DIR / "output" / "_review"
BEAUTY_L2 = {"Skin Care", "Colour Cosmetics", "Hair Care", "Sun Care", "Fragrances", "Bath and Shower", "Oral Care",
             "Deodorants", "Men's Grooming", "Depilatories", "Beauty Supplements", "Eye Care",
             "Baby and Child-specific Products", "Makeup Tools & Equipment"}
BEAUTY_FEEDS = {"beauty", "skincare"}
FDA_YEARS = (2021, 2025)
REVIEW_COLS = ["ใช้ไหม (ใช่/ไม่)", "แก้ชื่อไทย", "แก้หมวด L2", "หมายเหตุผู้ตรวจ"]


def fda_names() -> pd.DataFrame:
    """ชื่อสินค้า อย. + ปีที่อนุญาต (cache ไว้ เพราะอ่าน FDA.xlsx ~2.5 นาที)"""
    if FDA_CACHE.exists():
        return pd.read_parquet(FDA_CACHE)
    raw = pd.read_excel(FDA_XLSX, dtype=str,
                        usecols=["ชื่อเครื่องสำอาง", "ชื่อเครื่องสำอาง (อังกฤษ)", "วันที่อนุญาต", "Category2"])
    year = pd.to_numeric(raw["วันที่อนุญาต"].str.extract(r"(\d{4})\s*$")[0], errors="coerce") - 543
    out = pd.DataFrame({"name": raw["ชื่อเครื่องสำอาง (อังกฤษ)"].fillna("") + " | " + raw["ชื่อเครื่องสำอาง"].fillna(""),
                        "year": year, "l2": raw["Category2"]})
    FDA_CACHE.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(FDA_CACHE, index=False)
    return out


def market() -> pd.DataFrame:
    m = pd.read_csv(MARKET_CSV, usecols=["product_name", "brand_name", "Category"], low_memory=False)
    return m[m["Category"].isin(BEAUTY_L2)].reset_index(drop=True)


def examples(texts: pd.Series, hits: pd.DataFrame, k: int = 3) -> dict:
    texts = pd.Series(list(texts), dtype=object)
    return {c: " ‖ ".join(texts[hits[c].values].astype(str).str.slice(0, 70).head(k)) for c in hits.columns}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    problems = tc.validate()
    if problems:
        print("\n".join(problems))
        return 1
    concepts = tc.load_concepts()
    drivers = tc.load_drivers()
    summary = {}

    # ---- ตลาด Konvy (ตัวบอกหมวด L2 จากข้อมูล)
    m = market()
    hm = tc.match_matrix(m["product_name"], product=True)
    summary["konvy_products"] = len(m)
    summary["konvy_matched_share"] = round(float(hm.any(axis=1).mean()), 3)
    per = pd.DataFrame({"konvy_products": hm.sum(), "konvy_brands": [m.loc[hm[c].values, "brand_name"].nunique() for c in hm]})
    l2 = []
    for c in hm.columns:
        vc = m.loc[hm[c].values, "Category"].value_counts()
        l2.append((vc.index[0], round(vc.iloc[0] / vc.sum(), 2)) if len(vc) else ("", None))
    per["l2_data"], per["l2_share"] = zip(*l2)
    per["konvy_examples"] = pd.Series(examples(m["product_name"], hm))
    unmatched = m.loc[~hm.any(axis=1).values]
    print(f"Konvy: {len(m):,} สินค้าความงาม · จับได้ {summary['konvy_matched_share']:.0%}")

    # ---- อย. 2021 vs 2025
    f = fda_names()
    f = f[f["year"].isin(FDA_YEARS)].reset_index(drop=True)
    hf = tc.match_matrix(f["name"], product=True)
    summary["fda_matched_share"] = round(float(hf.any(axis=1).mean()), 3)
    tot = f["year"].value_counts()
    for y in FDA_YEARS:
        per[f"fda_{y}_per10k"] = (hf[f["year"].values == y].sum() / tot[y] * 1e4).round(1)
    per["fda_ratio"] = ((per[f"fda_{FDA_YEARS[1]}_per10k"] + 1) / (per[f"fda_{FDA_YEARS[0]}_per10k"] + 1)).round(2)
    print(f"อย. {FDA_YEARS}: {len(f):,} รายการ · จับได้ {summary['fda_matched_share']:.0%}")

    # ---- Lemon8 feed (ความงาม vs feed อื่น = ตัววัดการจับผิด)
    lem = ingest.load_history(ingest.SOURCE_BY_NAME["lemon8_feed"])
    lem_text = (lem["title"].fillna("") + " " + lem["text_preview"].fillna("") + " " + lem["hashtags_in_preview"].fillna(""))
    hl = tc.match_matrix(lem_text, social=True)
    beauty = lem["feed"].isin(BEAUTY_FEEDS).values
    summary["lemon8_beauty_posts"] = int(beauty.sum())
    summary["lemon8_beauty_matched_share"] = round(float(hl[beauty].any(axis=1).mean()), 3)
    summary["lemon8_other_feeds_matched_share"] = round(float(hl[~beauty].any(axis=1).mean()), 3)
    summary["lemon8_other_by_feed"] = {f: round(float(hl[(lem["feed"] == f).values].any(axis=1).mean()), 3)
                                       for f in sorted(set(lem["feed"]) - BEAUTY_FEEDS)}
    per["lemon8_beauty_posts"] = hl[beauty].sum()
    per["lemon8_other_posts"] = hl[~beauty].sum()
    other_hits = []
    for c in hl.columns:
        idx = (~beauty) & hl[c].values
        for t, fd in zip(lem_text[idx].head(3), lem["feed_name"][idx].head(3)):
            other_hits.append({"concept_id": c, "feed": fd, "ข้อความ": str(t)[:160]})
    print(f"Lemon8: ความงาม {summary['lemon8_beauty_matched_share']:.0%} ของโพสต์ · feed อื่น {summary['lemon8_other_feeds_matched_share']:.0%}")

    # ---- TikTok (แท็ก + ชื่อวิดีโอ)
    tag = ingest.load_history(ingest.SOURCE_BY_NAME["tiktok_hashtags"]).drop_duplicates("_id")
    vid = ingest.load_history(ingest.SOURCE_BY_NAME["tiktok_videos"]).drop_duplicates("_id")
    per["tiktok_tags"] = tc.match_matrix(tag["hashtag"], social=True).sum()
    per["tiktok_videos"] = tc.match_matrix(vid["title"], social=True).sum()

    # ---- ชั้นเหตุ
    rd = tc.driver_rules()
    dl = tc.match_matrix(lem_text, rd)
    dt = tc.match_matrix(tag["hashtag"], rd)
    dv = tc.match_matrix(vid["title"], rd)
    dper = pd.DataFrame({"lemon8_posts": dl.sum(), "tiktok_tags": dt.sum(), "tiktok_videos": dv.sum()})
    dper["lemon8_examples"] = pd.Series(examples(lem_text, dl))
    dper["tiktok_tag_examples"] = pd.Series(examples(tag["hashtag"], dt, 5))

    # ---- คำที่ยังไม่ครอบคลุม (ชื่อสินค้า Konvy ที่ไม่เจอ concept)
    summary["konvy_unmatched_examples"] = unmatched["product_name"].sample(min(40, len(unmatched)), random_state=1).tolist()
    by_l2 = (pd.DataFrame({"L2": m["Category"], "hit": hm.any(axis=1).values}).groupby("L2")["hit"]
             .agg(["size", "mean"]).rename(columns={"size": "products", "mean": "matched_share"}).round(3)
             .sort_values("products", ascending=False))
    summary["konvy_matched_by_l2"] = by_l2["matched_share"].to_dict()

    # ---- ไฟล์ตรวจ
    cview = concepts.set_index("concept_id").join(per)
    cview["l2_check"] = [
        "" if not r.l2_data or r.l2_data == r.l2_hint or (r.konvy_products or 0) < 20
        else f"ข้อมูลบอก {r.l2_data} ({r.l2_share:.0%})" for r in cview.itertuples()]
    flags = []
    for r in cview.itertuples():
        f_ = []
        if (r.konvy_products or 0) == 0 and (r.fda_2025_per10k or 0) == 0 and (r.lemon8_beauty_posts or 0) == 0:
            f_.append("ไม่เจอในข้อมูลไหนเลย")
        if (r.lemon8_other_posts or 0) > max(5, 2 * (r.lemon8_beauty_posts or 0)):
            f_.append("เจอใน feed อื่นมากกว่า feed ความงาม - อาจจับผิด")
        if r.konvy_products and r.konvy_products > 3000:
            f_.append("กว้างมาก (>3,000 สินค้า)")
        flags.append(" ; ".join(f_))
    cview["ข้อสังเกต"] = flags
    for col in REVIEW_COLS:
        cview[col] = ""
    cview = cview.reset_index()
    front = ["concept_id", "type", "name_th", "name_en", "l2_hint", "l2_check", "ข้อสังเกต", *REVIEW_COLS,
             "konvy_products", "konvy_brands", "fda_2021_per10k", "fda_2025_per10k", "fda_ratio",
             "lemon8_beauty_posts", "lemon8_other_posts", "tiktok_tags", "tiktok_videos", "konvy_examples",
             "gt_terms", "tags", "match", "require", "exclude", "source", "note"]
    cview = cview[front + [c for c in cview.columns if c not in front]]
    dview = drivers.set_index("driver_id").join(dper).reset_index()
    for col in REVIEW_COLS[:2] + REVIEW_COLS[3:]:
        dview[col] = ""
    howto = pd.DataFrame({"วิธีตรวจ": [
        "ชีต concepts: หนึ่งแถว = หนึ่ง concept ความงาม (ชั้นเทรนด์) ; ชีต drivers: หนึ่งแถว = หนึ่งเหตุ (ชั้นเหตุ ไม่ใช่เทรนด์)",
        "กรอกเฉพาะคอลัมน์สีเหลือง: 'ใช้ไหม' = ใช่ / ไม่ ; 'แก้ชื่อไทย' = คำที่คนไทยใช้จริง ; 'แก้หมวด L2' ; 'หมายเหตุผู้ตรวจ'",
        "ดูคอลัมน์ 'ข้อสังเกต' และ 'l2_check' ก่อน - เป็นแถวที่น่าจะต้องแก้",
        "konvy_examples = ตัวอย่างชื่อสินค้าที่จับได้ ถ้าตัวอย่างผิด ให้เขียนในหมายเหตุ",
        "fda_*_per10k = จำนวนจดแจ้ง อย. ต่อ 10,000 รายการในปีนั้น ; fda_ratio > 1 = มีสัดส่วนมากขึ้น",
        "lemon8_other_posts = โพสต์ใน feed ที่ไม่ใช่ความงามที่จับได้ - ถ้าเยอะ อาจจับผิด (ดูชีต 'จับใน feed อื่น')",
        "concept ที่ขาด: เพิ่มในชีต 'เพิ่ม concept' (ชื่อไทย, ชื่ออังกฤษ, คำที่คนใช้, หมวด)",
        "ตรวจเสร็จ: ส่งไฟล์กลับ แล้วรัน python tool/phase11_concepts/apply_review.py <ไฟล์>",
    ]})
    add_sheet = pd.DataFrame(columns=["ชื่อไทย", "ชื่ออังกฤษ", "คำที่คนใช้ (คั่นด้วย ;)", "หมวด L2", "ชนิด", "หมายเหตุ"])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "th_concepts_review.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        howto.to_excel(xw, sheet_name="วิธีตรวจ", index=False)
        cview.to_excel(xw, sheet_name="concepts", index=False)
        dview.to_excel(xw, sheet_name="drivers", index=False)
        pd.DataFrame(other_hits).to_excel(xw, sheet_name="จับใน feed อื่น", index=False)
        by_l2.reset_index().to_excel(xw, sheet_name="ครอบคลุมรายหมวด", index=False)
        pd.DataFrame({"ชื่อสินค้า Konvy ที่ยังไม่เจอ concept (สุ่ม)": summary["konvy_unmatched_examples"]}).to_excel(
            xw, "ยังไม่ครอบคลุม", index=False)
        add_sheet.to_excel(xw, sheet_name="เพิ่ม concept", index=False)
        _style(xw)
    (OUT_DIR / "th_concepts_coverage.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ไฟล์ตรวจ: {out}")
    print(json.dumps({k: v for k, v in summary.items() if k != "konvy_unmatched_examples"}, ensure_ascii=False, indent=1))
    return 0


def _style(xw) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill
    yellow = PatternFill("solid", fgColor="FFF2CC")
    for ws in xw.book.worksheets:
        ws.freeze_panes = "B2"
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.value in REVIEW_COLS:
                cell.fill = yellow
                for row in ws.iter_rows(min_row=2, min_col=cell.column, max_col=cell.column):
                    row[0].fill = yellow
        for col in ws.columns:
            width = max(len(str(c.value or "")) for c in list(col)[:50])
            ws.column_dimensions[col[0].column_letter].width = min(max(10, width * 0.9), 60)


if __name__ == "__main__":
    sys.exit(main())
