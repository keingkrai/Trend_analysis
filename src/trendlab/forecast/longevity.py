# -*- coding: utf-8 -*-
"""คะแนน Longevity (อายุของเทรนด์) + แถบระดับ + novelty headwind - ⑥ rank_trends ใช้ recompute_longevity_score

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""


LONGEVITY_WEIGHTS = {"D1": 12, "D2": 10, "D3": 11, "D4": 6, "D5": 6}
LONGEVITY_BANDS = [
    (90, "durable"),          # 🆕 (2026-09-11, §10.3) 85 -> 90: สายเดียว "durable" ไม่ได้จริง -
    (70, "likely_durable"),   #    single-stream สูงสุด = raw 35 -> 85 = "likely_durable"; "durable"
    (55, "leaning_durable"),  #    สงวนให้เฉพาะที่ cross-source ยืนยัน (D2 0->1 = +10 -> 95)
    (40, "undetermined"),
    (25, "leaning_fad"),
    (0, "likely_fad"),
]


def _longevity_band(score: int) -> str:
    """แถบคะแนนจาก LONGEVITY_BANDS - ใช้ร่วมกันทุกจุดที่คำนวณ/ปรับคะแนน longevity"""
    return next(name for floor, name in LONGEVITY_BANDS if score >= floor)


# 🆕 (2026-09-11, §10.2) Novelty / ingredient-maturity headwind - deterministic ไม่ยิง LLM
# actives ที่พิสูจน์มานาน (decades) = สัญญาณ "โครงสร้างจริง" ไม่ใช่ของใหม่ที่อาจดับ
_MATURE_ACTIVES = frozenset({
    "niacinamide", "retinol", "retinoid", "retinal", "retinaldehyde", "tretinoin", "adapalene",
    "vitamin c", "ascorbic", "ascorbyl", "hyaluronic", "sodium hyaluronate", "ceramide",
    "salicylic", "bha", "glycolic", "lactic", "mandelic", "aha", "pha", "benzoyl peroxide",
    "azelaic", "zinc", "zinc oxide", "titanium dioxide", "panthenol", "peptide", "collagen",
    "spf", "sunscreen", "uv filter", "avobenzone", "octocrylene", "tinosorb", "mexoryl",
    "urea", "glycerin", "squalane", "allantoin", "centella", "cica", "madecassoside", "aloe",
    "kojic", "arbutin", "tranexamic", "shea", "argan", "jojoba", "clay", "charcoal",
    "amino acid", "vitamin e", "vitamin b5", "caffeine", "green tea", "witch hazel",
})
# actives / เทคที่ยังใหม่/หลักฐานบาง (เข้าตลาด ~2021+) = ยังไม่พิสูจน์ว่าอยู่ยาว
_NOVEL_ACTIVES = frozenset({
    "pdrn", "polydeoxyribonucleotide", "polynucleotide", "salmon dna", "exosome",
    "growth factor", "epidermal growth factor", "egf", "postbiotic", "probiotic", "prebiotic",
    "lysate", "ferment filtrate", "spermidine", "nad", "nmn", "ectoin", "ectoine",
    "encapsulat", "n-capsule", "nanocapsule", "microbiome",  # microbiome-as-hero = ยังใหม่
    "copper tripeptide", "bioregulator", "stem cell", "pdt", "blue light",
})
_NOVELTY_NAME_SIGNALS = ("regenerativ", "innovation", "next-gen", "next gen", "breakthrough",
                         "encapsulat", "biotech", "microbiome-first")


def novelty_headwind(trend_name: str, key_ingredients) -> list:
    """คืน ["E"] ถ้าคลัสเตอร์พึ่ง active/เทคที่ยังใหม่เป็นแกนหลัก (มิฉะนั้น []) - ดู
    Longevity Score v2 §10.2. เกณฑ์ (อนุรักษนิยม - ยิงเมื่อชัดเท่านั้น):
      1) ชื่อเทรนด์มีคำ novel เอง (encapsulated / microbiome-first / PDRN ...) หรือคำบอกความใหม่
         (regenerative / innovation / biotech), **และ** ไม่มี mature active เด่นในชื่อ, หรือ
      2) นับ ingredient: novel >= 2 ตัว และ mature ไม่ได้มากกว่า novel เกิน 1 เท่า
    """
    name = (trend_name or "").lower()
    ings = [str(x).lower() for x in (key_ingredients or [])]
    blob = name + " || " + " , ".join(ings)

    novel_hits = sorted({t for t in _NOVEL_ACTIVES if t in blob})
    mature_hits = sorted({t for t in _MATURE_ACTIVES if t in blob})

    name_novel = any(t in name for t in _NOVEL_ACTIVES) or any(s in name for s in _NOVELTY_NAME_SIGNALS)
    name_has_mature_anchor = any(t in name for t in _MATURE_ACTIVES)

    if name_novel and not name_has_mature_anchor:
        return ["E"]
    if len(novel_hits) >= 2 and len(mature_hits) <= len(novel_hits) + 1:
        return ["E"]
    return []


def compute_longevity(payload: dict, cross_source_confirmed: bool = False) -> dict:
    """แปลง verdict ต่อมิติจาก LLM เป็นคะแนน 5-95 แบบ deterministic - ห้ามให้ LLM คิดเลขคะแนนเอง

    ดู Detail/05 งานที่ยังไม่ได้ทำ/Longevity Score v2 — เกณฑ์ตัดสินความยั่งยืนของเทรนด์.md §4 สำหรับ
    เหตุผลเต็ม (สรุปสั้น: v1 ขอเลข 0-100 จากโมเดลตรงๆ แล้วพบว่ากระจุกที่ 82/88 เกือบทุกคลัสเตอร์ -
    อาการ "score clustering" ที่รู้จักกันในงานวิจัย LLM-as-a-Judge - v2 ให้โมเดลตัดสินแค่ verdict
    3 ทาง (+1/0/-1) ต่อมิติ แล้วให้โค้ดคำนวณคะแนนแทน)

    payload: ค่าใน key "longevity" ที่ LLM ส่งกลับมา (dict มี D1-D5 + headwind)
    cross_source_confirmed: ต้องมาจาก code ที่รู้ข้อมูลข้ามสายจริง (เช่น rank_trends.py) ไม่ใช่ LLM
        เดา - ยังไม่มี caller ไหนส่งค่า True เข้ามาจริงในตอนนี้ (2026-09-08) เพราะ
        summarize_trend_clusters() วิเคราะห์ทีละสาย ไม่เห็นข้อมูลข้ามสาย ณ จุดที่เรียกฟังก์ชันนี้
    """
    dims = {k: payload[k] for k in LONGEVITY_WEIGHTS}
    if cross_source_confirmed:
        dims["D2"] = {**dims["D2"], "verdict": 1, "note": "forced by pipeline: cross-source"}

    raw = sum(LONGEVITY_WEIGHTS[k] * int(dims[k]["verdict"]) for k in LONGEVITY_WEIGHTS)
    n_headwind = len(set(payload.get("headwind", {}).get("types", [])))
    penalty = 0 if n_headwind == 0 else (-10 if n_headwind == 1 else -20)
    score = max(5, min(95, 50 + raw + penalty))

    coverage = sum(1 for k in LONGEVITY_WEIGHTS if (dims[k].get("evidence") or "").strip())
    band = _longevity_band(score)

    return {
        "score": score,
        "band": band,
        "evidence_coverage": coverage,
        "insufficient_evidence": coverage <= 2,
        "headwind_types": sorted(set(payload.get("headwind", {}).get("types", []))),
        "breakdown": {k: int(dims[k]["verdict"]) for k in LONGEVITY_WEIGHTS},
    }


def recompute_longevity_score(breakdown: dict, headwind_types: list, cross_source_confirmed: bool = False,
                              comparative_delta: int = 0) -> dict:
    """เหมือน compute_longevity() แต่รับ breakdown ที่คำนวณไว้แล้ว (dict {"D1": 1, "D2": 0, ...})
    แทนที่จะรับ payload ดิบจาก LLM (dict ที่มี evidence/verdict/note ต่อมิติ) - ใช้ตอน**คำนวณคะแนน
    ใหม่หลังรู้ข้อมูลข้ามสายแล้ว** (เช่น หลัง rank_trends.py's build_keyword_stream_index() ยืนยันว่า
    ธีมนี้เจอในสายอื่นจริง) โดยไม่ต้องเรียก LLM ซ้ำเลย เพราะ D1/D3/D4/D5 ไม่เปลี่ยนตามข้อมูลข้ามสาย

    ดู Detail/05 งานที่ยังไม่ได้ทำ/Longevity Score v2 — เกณฑ์ตัดสินความยั่งยืนของเทรนด์.md §2 (D2)
    - "cross_source_confirmed ต้องมาจาก code ที่รู้ข้อมูลข้ามสายจริง ไม่ใช่ LLM เดา"

    breakdown/headwind_types: มาจากคอลัมน์ "Longevity Breakdown"/"Longevity Headwind Types" ที่
    summarize_trend_clusters() บันทึกไว้ตอนคำนวณครั้งแรก (evidence_coverage ไม่เปลี่ยนตามการเรียกนี้
    เพราะ D2 ที่ถูก override ไม่ใช่มิติที่ "ไม่มีหลักฐาน" - โค้ดรู้แน่ชัดจากข้อมูลจริง ไม่ใช่การเดา)

    comparative_delta: 🆕 (2026-09-11, §10.1) ส่วนปรับจาก comparative pass (จัดอันดับสัมพัทธ์ในสาย) -
        มาจากคอลัมน์ "Longevity Comparative Delta" ที่ summarize_trend_clusters() บันทึกไว้ ต้องบวกกลับ
        ทุกครั้งที่ recompute เพราะเป็นส่วนที่ไม่ได้อยู่ใน breakdown/headwind
    """
    dims = dict(breakdown)
    if cross_source_confirmed:
        dims["D2"] = 1

    raw = sum(LONGEVITY_WEIGHTS[k] * int(dims[k]) for k in LONGEVITY_WEIGHTS)
    n_headwind = len(set(headwind_types))
    penalty = 0 if n_headwind == 0 else (-10 if n_headwind == 1 else -20)
    score = max(5, min(95, 50 + raw + penalty + int(comparative_delta or 0)))
    band = _longevity_band(score)

    return {"score": score, "band": band, "breakdown": dims}
