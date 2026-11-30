# -*- coding: utf-8 -*-
"""พจนานุกรม concept ความงามไทย (ชั้นเทรนด์) + รายการเหตุ (ชั้นเหตุ) + ตัวจับคำ

🆕 (2026-11-25) Phase 1 ของแผน "เทรนด์ประเทศไทย" - ที่เดียวที่ทุกแหล่ง (Google ไทย, TikTok, Lemon8, Konvy, Watsons, อย.)
ใช้แปลงข้อความ -> concept / เหตุ เพื่อให้ทุกแหล่งพูดถึงหน่วยเดียวกัน

ไฟล์ (แก้ได้ใน Excel แล้ว "Save As" > CSV UTF-8):
  config/th_concepts.csv   หนึ่งแถว = หนึ่ง concept (ส่วนผสม / รูปแบบ / ปัญหา / ผลลัพธ์ / ลุค / กลุ่มผู้ใช้)
  config/th_drivers.csv    หนึ่งแถว = หนึ่งเหตุ (อากาศ เทศกาล กีฬา สุขภาพ ...) - ไม่ใช่เทรนด์ ใช้อธิบาย "อะไรผลักดัน"
  config/th_word_masks.csv คำไทยที่มีคำ concept ซ่อนอยู่แต่ไม่ใช่ความงาม (ทิวลิป/คลิป มี "ลิป") - ลบออกก่อนจับคำ

กฎการจับ (ไม่สนตัวพิมพ์เล็กใหญ่):
  match   ต้องเจออย่างน้อยหนึ่ง (regex)
  require ถ้ามี ต้องเจอด้วย (เช่น sun_stick ต้องมีคำกันแดด)
  exclude ถ้าเจอ = ไม่ใช่ concept นี้
  needs_context  yes = ในข้อความโซเชียล (social=True) ต้องมีคำความงามอื่นในข้อความด้วย (BEAUTY_CONTEXT)
                 ใช้กับคำที่เป็นอาหาร/พืช/กลุ่มคน/คำทั่วไป เช่น ข้าว กาแฟ ส้ม เด็ก ผู้ชาย ธรรมชาติ - ชื่อสินค้าไม่ต้องใช้
  status  drop = ไม่ใช้ ; v0 / ok = ใช้
"""
from __future__ import annotations

import warnings

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT, PRODUCT_DIR  # noqa: E402

import pandas as pd

CONFIG_DIR = PROJECT_ROOT / "config"
CONCEPTS_CSV = CONFIG_DIR / "th_concepts.csv"
DRIVERS_CSV = CONFIG_DIR / "th_drivers.csv"
MASKS_CSV = CONFIG_DIR / "th_word_masks.csv"
TAXONOMY_CSV = PRODUCT_DIR / "product_category.csv"

CONCEPT_TYPES = ("ingredient", "format", "concern", "claim", "look", "user")
DRIVER_GROUPS = ("weather", "festival", "commerce", "sport", "health", "aesthetic", "entertainment",
                 "lifestyle", "values", "tech")
ACTIVE = ("v0", "ok")
MAX_GT_TERMS = 5   # Google Trends เทียบได้สูงสุด 5 คำต่อคำขอ
# คำที่บอกว่าข้อความพูดเรื่องความงามจริง (ใช้กับ concept ที่ needs_context=yes เมื่อ social=True)
BEAUTY_CONTEXT = re.compile(
    r"สกินแคร์|skin ?care|ครีม|เซรั่ม|serum|โลชั่น|lotion|มาส์ก|mask|แต่งหน้า|make ?up|เมคอัพ|เมกอัพ|เครื่องสำอาง|cosmetic"
    r"|ลิป|รองพื้น|คุชชั่น|แป้งพัฟ|แป้งฝุ่น|บำรุงผิว|ผิวหน้า|ผิวกาย|ทาผิว|ทาหน้า|ล้างหน้า|สบู่|แชมพู|shampoo|ครีมนวด"
    r"|ทรีทเม้นท์|ทรีทเมนท์|น้ำหอม|perfume|กันแดด|sunscreen|สิว|ฝ้า|ริ้วรอย|รูขุมขน|ผิวแห้ง|ผิวมัน|ผิวแพ้|ผมร่วง|ผมเสีย"
    r"|ยาสีฟัน|โทนเนอร์|toner|beauty|บิวตี้|ป้ายยา|บำรุงผม|ทาตัว|ขัดผิว|สครับ|ออยล์|มอยส์|ผิวขาว|ผิวใส|หน้าใส|ออร่า", re.I)


@dataclass(frozen=True)
class Rule:
    id: str
    match: re.Pattern
    require: re.Pattern | None
    exclude: re.Pattern | None
    needs_context: bool = False

    def hit(self, text: str, social: bool = False) -> bool:
        return bool(self.match.search(text)
                    and (self.require is None or self.require.search(text))
                    and (self.exclude is None or not self.exclude.search(text))
                    and not (social and self.needs_context and not BEAUTY_CONTEXT.search(text)))


def _rx(p: str) -> re.Pattern | None:
    return re.compile(p, re.I) if p else None


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


@lru_cache(maxsize=4)
def load_concepts(path: str = str(CONCEPTS_CSV), active_only: bool = True) -> pd.DataFrame:
    df = _read(Path(path))
    return df[df["status"].isin(ACTIVE)].reset_index(drop=True) if active_only else df


@lru_cache(maxsize=4)
def load_drivers(path: str = str(DRIVERS_CSV), active_only: bool = True) -> pd.DataFrame:
    df = _read(Path(path))
    return df[df["status"].isin(ACTIVE)].reset_index(drop=True) if active_only else df


@lru_cache(maxsize=2)
def _mask_rx(path: str = str(MASKS_CSV)) -> re.Pattern | None:
    p = Path(path)
    if not p.exists():
        return None
    pats = [x for x in _read(p)["pattern"] if x]
    return re.compile("|".join(f"(?:{x})" for x in pats), re.I) if pats else None


def clean_text(text) -> str:
    """ตัวเล็ก + ลบคำที่ทำให้จับผิด (แทนด้วยช่องว่างเท่าความยาวเดิม)"""
    s = "" if text is None or (isinstance(text, float) and pd.isna(text)) else str(text)
    s = s.lower()
    rx = _mask_rx()
    return rx.sub(lambda m: " " * len(m.group(0)), s) if rx else s


SHADE_TAIL = re.compile(r"\s#.*$|\[[^\]]*\]|\(\s*สินค้าหมดอายุ[^)]*\)?", re.I)


def product_text(name) -> str:
    """ชื่อสินค้า -> ตัดชื่อเฉดสี/ตัวเลือกหลัง # , [1 Pair] , (สินค้าหมดอายุ ...) ออกก่อนจับคำ
    (เฉดอย่าง '#Tan Apricot' '#Honey Orange' ทำให้จับ concept ผิด)"""
    s = "" if name is None or (isinstance(name, float) and pd.isna(name)) else str(name)
    return SHADE_TAIL.sub(" ", s)


def _rules(df: pd.DataFrame, id_col: str) -> list:
    return [Rule(r[id_col], _rx(r["match"]), _rx(r.get("require", "")), _rx(r.get("exclude", "")),
                 str(r.get("needs_context", "")).strip().lower() == "yes")
            for _, r in df.iterrows()]


@lru_cache(maxsize=4)
def concept_rules(path: str = str(CONCEPTS_CSV)) -> tuple:
    return tuple(_rules(load_concepts(path), "concept_id"))


@lru_cache(maxsize=4)
def driver_rules(path: str = str(DRIVERS_CSV)) -> tuple:
    return tuple(_rules(load_drivers(path), "driver_id"))


def match_text(text, rules=None, social: bool = False) -> list:
    """ข้อความเดียว -> รายการ concept_id ที่เจอ (เรียงตามพจนานุกรม)
    social=True สำหรับโพสต์/แฮชแท็ก/คำค้น (ใช้กฎ needs_context) ; ชื่อสินค้าใช้ค่าเริ่มต้น False"""
    rules = concept_rules() if rules is None else rules
    s = clean_text(text)
    return [r.id for r in rules if r.hit(s, social)]


def match_drivers(text) -> list:
    return match_text(text, driver_rules())


def match_matrix(texts, rules=None, social: bool = False, product: bool = False) -> pd.DataFrame:
    """หลายข้อความ -> ตาราง True/False (แถว = ข้อความ, คอลัมน์ = concept_id) - ใช้ str.contains ทีละ concept จึงเร็วพอสำหรับแสนแถว
    social=True: โพสต์/แฮชแท็ก/คำค้น (กฎ needs_context) ; product=True: ชื่อสินค้า (ตัดชื่อเฉดสีหลัง # ออกก่อน)"""
    rules = concept_rules() if rules is None else rules
    s = pd.Series(list(texts), dtype=object)
    if product:
        s = s.map(product_text)
    s = s.map(clean_text)
    ctx = s.str.contains(BEAUTY_CONTEXT, na=False) if social else None
    out = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)   # regex มีวงเล็บจับกลุ่ม - str.contains เตือนแต่ผลถูก
        for r in rules:
            hit = s.str.contains(r.match, na=False)
            if r.require is not None:
                hit &= s.str.contains(r.require, na=False)
            if r.exclude is not None:
                hit &= ~s.str.contains(r.exclude, na=False)
            if social and r.needs_context:
                hit &= ctx
            out[r.id] = hit.values
    return pd.DataFrame(out, index=pd.RangeIndex(len(s)))


def validate(concepts: pd.DataFrame | None = None, drivers: pd.DataFrame | None = None) -> list:
    """ปัญหาในพจนานุกรม (ว่าง = ผ่าน): id ซ้ำ, regex เสีย, ชนิดผิด, L2 ไม่อยู่ใน taxonomy, คำค้น GT เกิน 5, เหตุอ้าง concept ที่ไม่มี"""
    concepts = load_concepts(active_only=False) if concepts is None else concepts
    drivers = load_drivers(active_only=False) if drivers is None else drivers
    errs = []
    l2 = set(pd.read_csv(TAXONOMY_CSV)["Level 2 (Category)"].dropna()) if TAXONOMY_CSV.exists() else set()
    for name, df, idc in (("concept", concepts, "concept_id"), ("driver", drivers, "driver_id")):
        dup = df[idc][df[idc].duplicated()].tolist()
        if dup:
            errs.append(f"{name} id ซ้ำ: {dup}")
        for _, r in df.iterrows():
            if not re.fullmatch(r"[a-z0-9_]+", r[idc]):
                errs.append(f"{name} {r[idc]!r}: id ใช้ได้แค่ a-z 0-9 _")
            if not r["match"]:
                errs.append(f"{name} {r[idc]}: ไม่มี match")
            for col in ("match", "require", "exclude"):
                if r.get(col):
                    try:
                        re.compile(r[col], re.I)
                    except re.error as e:
                        errs.append(f"{name} {r[idc]}: {col} regex เสีย ({e})")
            if len([t for t in r["gt_terms"].split(";") if t.strip()]) > MAX_GT_TERMS:
                errs.append(f"{name} {r[idc]}: gt_terms เกิน {MAX_GT_TERMS} คำ")
            if str(r.get("needs_context", "")).strip().lower() not in ("", "yes"):
                errs.append(f"{name} {r[idc]}: needs_context ต้องว่างหรือ yes")
            if r["status"] not in ACTIVE + ("drop",):
                errs.append(f"{name} {r[idc]}: status ต้องเป็น v0 / ok / drop")
    for _, r in concepts.iterrows():
        if r["type"] not in CONCEPT_TYPES:
            errs.append(f"concept {r['concept_id']}: type {r['type']!r} ไม่อยู่ใน {CONCEPT_TYPES}")
        if l2 and r["l2_hint"] not in l2:
            errs.append(f"concept {r['concept_id']}: l2_hint {r['l2_hint']!r} ไม่อยู่ใน product_category.csv")
    known = set(concepts["concept_id"])
    for _, r in drivers.iterrows():
        if r["group"] not in DRIVER_GROUPS:
            errs.append(f"driver {r['driver_id']}: group {r['group']!r} ไม่อยู่ใน {DRIVER_GROUPS}")
        bad = [c for c in r["candidate_concepts"].split(";") if c and c not in known]
        if bad:
            errs.append(f"driver {r['driver_id']}: candidate_concepts ไม่มีในพจนานุกรม {bad}")
    return errs


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    problems = validate()
    print("\n".join(problems) if problems else
          f"ผ่าน: concept {len(load_concepts())} · เหตุ {len(load_drivers())}")
    for t in sys.argv[1:]:
        print(t, "->", match_text(t, social=True), "| เหตุ:", match_drivers(t))
    sys.exit(1 if problems else 0)
