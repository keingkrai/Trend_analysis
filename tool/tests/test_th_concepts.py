# -*- coding: utf-8 -*-
"""
🆕 (2026-11-25) พจนานุกรม concept ไทย (tool/common/th_concepts.py + config/th_concepts.csv / th_drivers.csv / th_word_masks.csv)
พจนานุกรมจริงผ่าน validate · คำไทยที่ซ่อนคำ concept ไม่ทำให้จับผิด · require/exclude · กฎบริบทโซเชียล · ตัดชื่อเฉดสี
· เหตุ (ชั้นเหตุ) แยกจาก concept · apply_review

รัน: pytest main/tool/tests/test_th_concepts.py -v
"""
import sys
from pathlib import Path

import pandas as pd

TESTS_DIR = Path(__file__).resolve().parent
TOOL_DIR = TESTS_DIR.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase11_concepts"):
    sys.path.insert(0, str(_p))

from common import th_concepts as tc  # noqa: E402
import apply_review  # noqa: E402


def hits(text, social=False, product=False):
    row = tc.match_matrix([text], social=social, product=product).iloc[0]
    return set(row[row].index)


def test_real_dictionary_is_valid():
    assert tc.validate() == []
    assert len(tc.load_concepts()) >= 250 and len(tc.load_drivers()) >= 40


def test_basic_matches():
    assert {"sunscreen", "tone_up"} <= hits("กันแดดโทนอัพ SPF50+")
    assert "sun_stick" in hits("Sun Stick SPF50")
    assert "sun_stick" not in hits("Lip stick")                     # require: ต้องมีคำกันแดด
    assert "hair_serum" in hits("เซรั่มบำรุงผม argan oil")
    assert "serum" not in hits("เซรั่มบำรุงผม")                      # exclude: เซรั่มหน้าไม่ใช่เซรั่มผม
    assert "pdrn" in hits("PDRN Salmon Ampoule")


def test_thai_false_friends_masked():
    assert not hits("ทิวลิปสวยมาก ดูคลิปนี้")                       # ลิป ใน ทิวลิป / คลิป
    assert "milk" not in hits("ขนมปังนมสด", social=True)              # นม ใน ขนม
    assert not {"hair_serum", "hair_treatment"} & hits("ผมใช้เซรั่มตัวนี้")   # ผม = คำแทนตัว
    assert "melasma" not in hits("ผ้าฝ้ายเนื้อดี")


def test_social_context_rule():
    assert "caffeine" not in hits("กาแฟเย็นแก้วนี้อร่อย", social=True)
    assert "caffeine" in hits("สครับกาแฟ ขัดผิว", social=True)
    assert "caffeine" in hits("Coffee Body Scrub")                   # ชื่อสินค้าไม่ต้องมีบริบท
    assert "kids" not in hits("พาเด็กไปเที่ยวทะเล", social=True)


def test_shade_names_ignored_for_products():
    name = "KMA Make Me Matte Cushion 12g #05 Organic Beige"
    assert "natural_organic" in hits(name) and "natural_organic" not in hits(name, product=True)
    assert not {"honey", "citrus", "argan"} & hits("Misslens Largan Honey Orange One Day [1 Pair] #-1.25", product=True)
    assert "contact_lens" in hits("Misslens Largan Honey Orange One Day [1 Pair] #-1.25", product=True)


def test_drivers_separate_from_concepts():
    text = "ไปวิ่งมาราธอนต้องทากันแดดแบบแท่ง"
    assert "running" in tc.match_drivers(text)
    assert "sun_stick" in tc.match_text(text, social=True)
    assert "running" not in tc.match_text(text)
    assert tc.match_drivers("ปากกาลดน้ำหนัก wegovy") == ["weight_loss"]
    assert "pm25" not in tc.match_drivers("แป้งฝุ่นคุมมัน")             # ฝุ่น ใน แป้งฝุ่น ไม่ใช่ PM2.5


def test_validate_catches_errors():
    c = tc.load_concepts(active_only=False).copy()
    c.loc[0, "match"] = "(broken"
    c.loc[1, "type"] = "brand"
    c.loc[2, "gt_terms"] = "a;b;c;d;e;f"
    errs = tc.validate(c, tc.load_drivers(active_only=False))
    assert any("regex" in e for e in errs) and any("type" in e for e in errs) and any("gt_terms" in e for e in errs)


def test_apply_review_sheet_and_new_concept():
    base = tc.load_concepts(active_only=False).head(3).copy()
    ids = base["concept_id"].tolist()
    review = pd.DataFrame({"concept_id": ids, apply_review.KEEP: ["ใช่", "ไม่", ""],
                           apply_review.NAME: ["", "ชื่อใหม่", ""], apply_review.L2: ["", "", "Hair Care"],
                           apply_review.NOTE: ["", "", "ดูดี"]})
    out, log = apply_review.apply_sheet(base, review, "concept_id", True)
    assert out["status"].tolist()[:2] == ["ok", "drop"]
    assert out.loc[1, "name_th"] == "ชื่อใหม่" and out.loc[2, "l2_hint"] == "Hair Care"
    assert "review: ดูดี" in out.loc[2, "note"]
    add = pd.DataFrame({"ชื่อไทย": ["น้ำมันทาผิวม่วง"], "ชื่ออังกฤษ": ["Purple Body Oil"],
                        "คำที่คนใช้ (คั่นด้วย ;)": ["ออยล์ม่วง; purple oil"], "หมวด L2": ["Skin Care"],
                        "ชนิด": ["format"], "หมายเหตุ": [""]})
    new, _ = apply_review.new_concepts(add, base)
    assert new.loc[0, "concept_id"] == "purple_body_oil"
    full = tc.load_concepts(active_only=False)
    assert tc.validate(pd.concat([full, new], ignore_index=True), tc.load_drivers(active_only=False)) == []


def test_llm_check_parses_verdicts_and_caches(tmp_path, monkeypatch):
    """ชั้นที่ 1 (LLM ตรวจ): คำตอบ ใช่/ไม่ใช่ ต่อตัวอย่าง -> verdicts ตามลำดับ + cache ตามเนื้อหา (ไม่เรียกซ้ำ)"""
    import json
    from types import SimpleNamespace
    sys.path.insert(0, str(TOOL_DIR / "phase9_search_stream"))
    import llm_check

    calls = []

    def create(**kw):
        calls.append(kw)
        content = json.dumps({"verdicts": [{"id": 1, "ok": True}, {"id": 2, "ok": False}]})
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(llm_check, "CACHE", tmp_path)
    row = pd.Series({"concept_id": "sun_stick", "name_en": "Sun stick", "name_th": "กันแดดแบบแท่ง", "type": "format"})
    items = [("konvy", "Sun Stick SPF50"), ("konvy", "Lip Stick SPF15")]
    assert llm_check.check_one(client, row, items)["verdicts"] == [True, False]
    assert llm_check.check_one(client, row, items)["verdicts"] == [True, False]
    assert len(calls) == 1                                    # รอบสองอ่าน cache
    assert "Sun Stick SPF50" in calls[0]["messages"][1]["content"]
    assert llm_check.check_one(client, row, [])["verdicts"] == []
