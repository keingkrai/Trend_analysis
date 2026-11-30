# -*- coding: utf-8 -*-
"""เอาผลตรวจของคนไทย (ไฟล์ th_concepts_review.xlsx ที่กรอกแล้ว) กลับเข้าพจนานุกรม

🆕 (2026-11-25) Phase 1 ของแผน "เทรนด์ประเทศไทย"

ชีต concepts / drivers:
  'ใช้ไหม (ใช่/ไม่)'  ใช่ -> status ok ; ไม่ -> status drop ; ว่าง -> ไม่เปลี่ยน
  'แก้ชื่อไทย'        แทน name_th
  'แก้หมวด L2'        แทน l2_hint (concepts เท่านั้น)
  'หมายเหตุผู้ตรวจ'    ต่อท้าย note (ขึ้นต้น "review:")
ชีต 'เพิ่ม concept':   แถวใหม่ status v0, match = คำที่คนใช้ (คั่น ;) แบบตรงตัว
สำรองไฟล์เดิมเป็น config/_backup/<ชื่อ>_<เวลา>.csv ก่อนเขียน ; ตรวจพจนานุกรมหลังแก้ (validate) - พัง = ไม่เขียน

รัน (จากโฟลเดอร์ main): python tool/phase11_concepts/apply_review.py output/_review/th_concepts_review.xlsx [--dry-run]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))
from common import th_concepts as tc  # noqa: E402

KEEP, NAME, L2, NOTE = "ใช้ไหม (ใช่/ไม่)", "แก้ชื่อไทย", "แก้หมวด L2", "หมายเหตุผู้ตรวจ"
YES, NO = {"ใช่", "yes", "y", "ok", "✓"}, {"ไม่", "no", "n", "drop", "x", "✗"}


def _s(v) -> str:
    return "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip()


def apply_sheet(base: pd.DataFrame, review: pd.DataFrame, id_col: str, with_l2: bool) -> tuple:
    base = base.copy()
    log = []
    review = review.set_index(id_col)
    for i, row in base.iterrows():
        rid = row[id_col]
        if rid not in review.index:
            continue
        r = review.loc[rid]
        keep = _s(r.get(KEEP)).lower()
        if keep in YES and row["status"] != "ok":
            base.at[i, "status"] = "ok"; log.append(f"{rid}: ok")
        elif keep in NO and row["status"] != "drop":
            base.at[i, "status"] = "drop"; log.append(f"{rid}: drop")
        elif keep and keep not in YES | NO:
            log.append(f"{rid}: ⚠️ ไม่เข้าใจ '{keep}' (ใช้ ใช่/ไม่) - ข้าม")
        if _s(r.get(NAME)):
            base.at[i, "name_th"] = _s(r.get(NAME)); log.append(f"{rid}: ชื่อไทย -> {_s(r.get(NAME))}")
        if with_l2 and _s(r.get(L2)):
            base.at[i, "l2_hint"] = _s(r.get(L2)); log.append(f"{rid}: L2 -> {_s(r.get(L2))}")
        if _s(r.get(NOTE)):
            base.at[i, "note"] = (row["note"] + " | " if row["note"] else "") + "review: " + _s(r.get(NOTE))
    return base, log


def slug(text: str, taken: set) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "concept"
    out, n = s, 2
    while out in taken:
        out, n = f"{s}_{n}", n + 1
    return out


def new_concepts(add: pd.DataFrame, base: pd.DataFrame) -> tuple:
    rows, log = [], []
    taken = set(base["concept_id"])
    for _, r in add.iterrows():
        th, en, words = _s(r.get("ชื่อไทย")), _s(r.get("ชื่ออังกฤษ")), _s(r.get("คำที่คนใช้ (คั่นด้วย ;)"))
        if not (th or en):
            continue
        terms = [w.strip() for w in words.split(";") if w.strip()] or [x for x in (th, en) if x]
        cid = slug(en or th, taken); taken.add(cid)
        typ = _s(r.get("ชนิด")) or "format"
        rows.append(dict.fromkeys(base.columns, "") | {
            "concept_id": cid, "type": typ, "name_th": th, "name_en": en, "l2_hint": _s(r.get("หมวด L2")),
            "match": "|".join(re.escape(t.lower()) for t in terms), "gt_terms": ";".join(terms[:5]),
            "status": "v0", "source": "review", "note": _s(r.get("หมายเหตุ"))})
        log.append(f"เพิ่ม {cid}: {th} / {en}")
    return pd.DataFrame(rows, columns=base.columns), log


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("review_xlsx")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    book = pd.read_excel(args.review_xlsx, sheet_name=None, dtype=str)
    concepts = tc.load_concepts(active_only=False)
    drivers = tc.load_drivers(active_only=False)
    c2, log_c = apply_sheet(concepts, book["concepts"], "concept_id", True)
    d2, log_d = apply_sheet(drivers, book["drivers"], "driver_id", False)
    add, log_a = new_concepts(book.get("เพิ่ม concept", pd.DataFrame()), c2)
    c2 = pd.concat([c2, add], ignore_index=True)
    print("\n".join(log_c + log_d + log_a) or "ไม่มีอะไรเปลี่ยน")
    problems = tc.validate(c2, d2)
    if problems:
        print("\n❌ พจนานุกรมหลังแก้มีปัญหา - ไม่เขียนไฟล์:\n" + "\n".join(problems))
        return 1
    if args.dry_run:
        print("\n(dry-run: ไม่เขียนไฟล์)")
        return 0
    backup = tc.CONFIG_DIR / "_backup"
    backup.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for path, df in ((tc.CONCEPTS_CSV, c2), (tc.DRIVERS_CSV, d2)):
        shutil.copy2(path, backup / f"{path.stem}_{stamp}.csv")
        df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"\n✅ เขียนแล้ว (สำรองเดิมที่ {backup})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
