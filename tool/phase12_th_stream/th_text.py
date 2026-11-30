# -*- coding: utf-8 -*-
"""ข้อความที่ LLM เขียนให้เทรนด์ไทย (🆕 2026-11-25 เจ้าของงานขอ): ชื่อเทรนด์ + คำอธิบายรูปแบบการค้นหาตลอดปี

1. ชื่อเทรนด์ (เหมือนรอบเดิมที่ LLM ตั้งชื่อ) - LLM ตั้งชื่อสั้นอังกฤษ + ไทย จาก concept, ชนิด, หมวด, คำค้นจริง
   โค้ดตรวจ: ชื่อต้องมีคำหลักของ concept (คำในชื่อ concept หรือคำค้น) อยู่ด้วย, ไม่มีตัวเลข, ไม่ยาวเกิน -> ไม่ผ่าน = ใช้ชื่อ concept
2. รูปแบบของเทรนด์ - LLM อธิบายว่าเทรนด์มักขึ้น/ลงช่วงไหนของปี และน่าจะเพราะอะไร จาก "ข้อเท็จจริงที่โค้ดคำนวณ" เท่านั้น:
   เดือนที่ค้นหาสูง/ต่ำจากข้อมูล Google Trends ไทย 5 ปี (ดัชนีฤดูกาล) + ความสม่ำเสมอ + การโตล่าสุด + ค่าที่คาด +
   ปฏิทินไทยที่กำหนดไว้ (ฤดู เทศกาล วันลดราคา) -> โค้ดตรวจ: เดือนที่เอ่ยต้องเป็นเดือนสูง/ต่ำที่ให้ไป, ตัวเลขหลายหลักต้องอยู่ในข้อเท็จจริง
   เหตุผลต้องมาจากปฏิทินที่ให้ (ที่เดือนตรงกัน) และพูดว่า "น่าจะ" - ไม่ผ่าน 2 ครั้ง = ประโยคจากตัวเลขล้วน (ไม่มีเหตุผล)
cache ตามเนื้อหาที่ส่งให้ LLM: output/_checkpoints/th_text/
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TOOL_DIR = HERE.parent
MAIN_DIR = TOOL_DIR.parent
CACHE = MAIN_DIR / "output" / "_checkpoints" / "th_text"
for _p in (TOOL_DIR, TOOL_DIR / "phase9_search_stream"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTHS_TH = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม",
             "พฤศจิกายน", "ธันวาคม"]
MONTHS_TH_SHORT = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
# ปฏิทินไทยที่ LLM ใช้อธิบายได้ (เดือน 1-12) - ข้อเท็จจริงทั่วไป ไม่ใช่ข้อมูลของเทรนด์
THAI_CALENDAR = [
    {"event": "hot season (ฤดูร้อน)", "months": [3, 4, 5]},
    {"event": "rainy season (ฤดูฝน)", "months": [6, 7, 8, 9, 10]},
    {"event": "cool, dry season (ฤดูหนาว)", "months": [11, 12, 1, 2]},
    {"event": "Songkran water festival (สงกรานต์)", "months": [4]},
    {"event": "New Year and year-end gifting (ปีใหม่)", "months": [12, 1]},
    {"event": "Valentine's Day (วาเลนไทน์)", "months": [2]},
    {"event": "school / university term start (เปิดเทอม)", "months": [5, 6, 11]},
    {"event": "graduation season (รับปริญญา)", "months": [8, 9, 10, 11]},
    {"event": "Halloween (ฮาโลวีน)", "months": [10]},
    {"event": "Loy Krathong (ลอยกระทง)", "months": [11]},
    {"event": "big online sale days 11.11 and 12.12", "months": [11, 12]},
    {"event": "mid-year online sale days 6.6 and 7.7", "months": [6, 7]},
    {"event": "PM2.5 haze season (ฝุ่น PM2.5)", "months": [1, 2, 3]},
    {"event": "Mother's Day (วันแม่)", "months": [8]},
]
NAME_MAX_WORDS = 7
CLEAR_SWING = 20          # เดือนสูงสุด - ต่ำสุด ต้องต่างกันอย่างน้อยเท่านี้ (%) และเดือนสูงสุดซ้ำอย่างน้อยครึ่งหนึ่งของปี ถึงนับว่ามีรูปแบบชัด
PATTERN_MAX_WORDS = 70
NAME_BANNED = re.compile(r"\d|revolution|ultimate|secret|miracle|best|ปฏิวัติ|มหัศจรรย์|ที่สุด", re.I)


def _key(obj) -> str:
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def _cached(kind: str, payload: dict, make):
    path = CACHE / f"{kind}_{_key(payload)}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    out = make()
    if out is not None:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


# ------------------------------------------------------------------ 1. ชื่อเทรนด์
NAME_SYSTEM = """You name beauty trends for a Thai cosmetics manufacturer's trend report.
Each item is a fixed Thai beauty concept (ingredient, product format, concern, claim, look or user group) with its product category
and the real Thai/English words people search for it. Write a short trend name in English (2-6 words) and in Thai (short, natural Thai
that Thai beauty buyers use). The name should read like a market trend (for example "Salmon DNA Repair Skincare", "Oil-Control Matte Base"),
must keep the concept's main word (one of its words or search terms), and must not add ingredients, claims, numbers, brands or hype
words that are not in the input.
Return JSON only: {"names":[{"id":<item id>,"en":"...","th":"..."}]} with one entry per item."""


def _key_words(row) -> set:
    words = set()
    for t in [row["name_en"], row["name_th"], *row["terms"]]:
        for w in re.split(r"[\s/()+,\-]+", str(t).lower()):
            if len(w) >= 3 and w not in {"and", "the", "for", "care", "with", "skin"}:
                words.add(w)
    return words


def name_ok(en: str, th: str, row) -> bool:
    if not en or not th or NAME_BANNED.search(en) or NAME_BANNED.search(th):
        return False
    if len(en.split()) > NAME_MAX_WORDS or len(th) > 40:
        return False
    text = f"{en} {th}".lower()
    return any(w in text for w in _key_words(row))


def trend_names(rows: list, chat) -> dict:
    """rows = [{"id", "name_en", "name_th", "type", "l2", "terms"}] -> {id: {"en", "th", "source"}}; chat(system, user, label) -> dict/None"""
    payload = {"items": [{k: r[k] for k in ("id", "name_en", "name_th", "type", "l2", "terms")} for r in rows]}

    def make():
        res = chat(NAME_SYSTEM, json.dumps(payload, ensure_ascii=False, indent=1), "th trend names")
        return {"names": (res or {}).get("names") or []}

    got = {int(n.get("id", -1)): n for n in (_cached("names", payload, make) or {}).get("names") or [] if isinstance(n, dict)}
    out = {}
    for r in rows:
        n = got.get(int(r["id"])) or {}
        en, th = str(n.get("en") or "").strip(), str(n.get("th") or "").strip()
        out[r["id"]] = ({"en": en, "th": th, "source": "llm"} if name_ok(en, th, r)
                        else {"en": r["name_en"], "th": r["name_th"], "source": "concept (LLM name rejected)"})
    return out


# ------------------------------------------------------------------ 2. รูปแบบตลอดปี
def seasonal_facts(s: pd.Series, years: int = 5) -> dict | None:
    """ดัชนีฤดูกาลรายเดือน (ค่าเฉลี่ยเดือนนั้น ÷ ค่าเฉลี่ยทั้งปี) จาก years ปีล่าสุดที่ครบ + เดือนสูง/ต่ำ + ความสม่ำเสมอ"""
    s = s.dropna()
    if len(s) < 36:
        return None
    end = s.index.max()
    s = s[s.index > end - pd.DateOffset(years=years)]
    yearly_mean = s.groupby(s.index.year).transform("mean").replace(0, np.nan)
    idx = (s / yearly_mean).dropna()
    if idx.empty:
        return None
    by_month = idx.groupby(idx.index.month).mean()
    if len(by_month) < 12:
        return None
    pct = ((by_month - 1) * 100).round(0)
    peaks = list(pct.sort_values(ascending=False).index[:2])
    lows = list(pct.sort_values().index[:2])
    # ความสม่ำเสมอ: ปีที่เดือนสูงสุดของปีนั้นอยู่ใน 3 เดือนรอบเดือนสูงอันดับ 1
    hits = n_years = 0
    for _, g in idx.groupby(idx.index.year):
        if len(g) < 12:
            continue
        n_years += 1
        top = g.idxmax().month
        hits += min(abs(top - peaks[0]), 12 - abs(top - peaks[0])) <= 1
    swing = int(pct.max() - pct.min())
    clear = n_years > 0 and hits / n_years >= 0.5 and swing >= CLEAR_SWING
    return {"pattern_strength": "clear" if clear else "weak",
            "peak_months": [MONTHS_EN[m - 1] for m in peaks], "peak_pct_above_average": [int(pct[m]) for m in peaks],
            "low_months": [MONTHS_EN[m - 1] for m in lows], "low_pct_below_average": [int(-pct[m]) for m in lows],
            "seasonal_swing_pct": swing, "peak_repeated_in_years": f"{hits} of {n_years}",
            "_peak_m": [int(m) for m in peaks], "_low_m": [int(m) for m in lows],
            # 🆕 (2026-11-26 Phase C) % เทียบค่าเฉลี่ยทั้งปี ม.ค.-ธ.ค. - แถบ 12 เดือนในหน้าเทรนด์ (ไม่ส่งให้ LLM)
            "_month_pct": [int(pct[m]) for m in range(1, 13)]}


def pattern_facts(row: dict, s: pd.Series | None) -> dict:
    sf = seasonal_facts(s) if s is not None else None
    facts = {"trend": row["name"], "concept": row["name_en"], "category": row["l2"],
             "thai_search_last_12_months_vs_12_before_pct": row.get("growth12"),
             "expected_thai_search_year_1_vs_last_12_months_pct": row.get("y1"),
             "expected_thai_search_year_2_vs_last_12_months_pct": row.get("y2"),
             "konvy_sales_speed_vs_market_100": row.get("konvy_speed"),
             "thai_fda_notifications_last_12_months_vs_12_before_pct": row.get("fda_growth"),
             # 🆕 (2026-11-25) ข้อเท็จจริงจากตลาด ใช้อธิบายทิศทางของเทรนด์ที่ไม่มีพีกประจำปีชัด
             "worldwide_search_last_12_months_vs_12_before_pct": row.get("world12"),
             "konvy_new_products_share_pct": row.get("new_share_pct"),
             "lemon8_posts_latest_round": row.get("lemon8"), "tiktok_mentions_latest_round": row.get("tiktok")}
    if sf:
        facts["seasonality"] = {k: v for k, v in sf.items() if not k.startswith("_")}
        if sf["pattern_strength"] == "clear":   # เหตุผลจากปฏิทินให้เฉพาะเมื่อรูปแบบชัด และเฉพาะเดือนที่ค้นหาสูง
            facts["thai_calendar_in_peak_months"] = [e for e in THAI_CALENDAR if set(sf["_peak_m"]) & set(e["months"])]
    return {k: v for k, v in facts.items() if v is not None}, sf


PATTERN_SYSTEM = """You explain the yearly search pattern of a Thai beauty trend for a trend report.
Use ONLY the facts given. Write at most 3 short sentences (under 60 words) in English ("en") and the same meaning in natural Thai ("th"):
1) If seasonality.pattern_strength is "clear": say in which months Thai searches are usually highest (and lowest), and give the likely
   reason by naming at most 2 events from "thai_calendar_in_peak_months", saying "likely" / "น่าจะ". Never give any other cause.
   If pattern_strength is "weak" (or there is no seasonality): say in a few words that searches have no clear yearly peak, then
   explain why the trend is moving using at most 2 market facts given (worldwide searches, new products at Konvy, Thai FDA
   notifications, Lemon8/TikTok mentions), saying "likely helped by" / "น่าจะได้แรงหนุนจาก". Never use any other cause.
2) One sentence on direction using the given growth or expected percentages.
Do not add any number, month, ingredient, product or brand that is not in the facts.
In Thai, call Thai FDA notifications "การจดแจ้ง อย." (never ประกาศ or แจ้งเตือน).
Return JSON only: {"en":"...","th":"..."}"""
PATTERN_VERSION = 3   # เปลี่ยนเมื่อแก้ prompt/กฎ - cache เดิมไม่ถูกใช้


def _numbers(text):
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*", str(text)) if len(n.replace(",", "")) >= 2}


def pattern_ok(out: dict, facts: dict, sf: dict | None) -> bool:
    if not isinstance(out, dict) or not out.get("en") or not out.get("th"):
        return False
    if len(str(out["en"]).split()) > PATTERN_MAX_WORDS or len(str(out["th"])) > 420:
        return False
    if re.search(r"ประกาศ อย|แจ้งเตือน", str(out["th"])):
        return False
    if sf and sf.get("pattern_strength") == "weak" and re.search(r"likely|because|due to", str(out["en"]), re.I):
        return False
    allowed = _numbers(json.dumps(facts, ensure_ascii=False))
    if not (_numbers(out["en"]) <= allowed and _numbers(out["th"]) <= allowed):
        return False
    ok_m = set(sf["_peak_m"] + sf["_low_m"]) if sf else set()
    for i in range(12):
        m = i + 1
        if m in ok_m:
            continue
        if re.search(rf"\b{MONTHS_EN[i]}\b", out["en"]) or MONTHS_TH[i] in out["th"] or MONTHS_TH_SHORT[i] in out["th"]:
            return False
    return True


def fallback_pattern(facts: dict, sf: dict | None) -> dict:
    """ประโยคจากตัวเลขล้วน (ไม่มีเหตุผล) เมื่อ LLM ไม่ผ่านการตรวจ"""
    if not sf:
        return {"en": "", "th": ""}
    if sf.get("pattern_strength") == "weak":
        return {"en": "Thai searches for this trend have no clear yearly peak.",
                "th": "การค้นหาเรื่องนี้ในไทยไม่มีช่วงพีกที่ชัดเจนในแต่ละปี", "source": "numbers"}
    p, l = sf["_peak_m"][0], sf["_low_m"][0]
    return {"en": f"Thai searches are usually highest in {MONTHS_EN[p - 1]} and lowest in {MONTHS_EN[l - 1]} "
                  f"(the peak repeated in {facts['seasonality']['peak_repeated_in_years']} years).",
            "th": f"คนไทยมักค้นหาเรื่องนี้มากที่สุดในเดือน{MONTHS_TH[p - 1]} และน้อยที่สุดในเดือน{MONTHS_TH[l - 1]} "
                  f"(เดือนสูงสุดซ้ำ {facts['seasonality']['peak_repeated_in_years'].replace(' of ', ' จาก ')} ปี)",
            "source": "numbers"}


def trend_pattern(row: dict, s: pd.Series | None, chat) -> dict:
    facts, sf = pattern_facts(row, s)

    def make():
        for attempt in range(2):
            res = chat(PATTERN_SYSTEM + ("\nYour last answer used a month or number not in the facts - fix it." if attempt else ""),
                       json.dumps(facts, ensure_ascii=False, indent=1), f"pattern {row['name']}")
            if pattern_ok(res, facts, sf):
                return {"en": res["en"].strip(), "th": res["th"].strip(), "source": "llm"}
        return None

    out = _cached("pattern", {**facts, "_v": PATTERN_VERSION}, make)
    return (out or fallback_pattern(facts, sf)) | {"facts": facts}


def llm_chat():
    """(chat, ปิด) - chat(system, user, label) ผ่าน Bedrock GLM-5 (ตัวเดียวกับสาย Search) ; ไม่มีคีย์ = None"""
    import contextlib
    import themes as th
    from common.bootstrap import use_bedrock
    stack = contextlib.ExitStack()
    client = stack.enter_context(use_bedrock())

    def chat(system, user, label):
        return th._call(client, system, user, 2500, lambda d: d, lambda d: isinstance(d, dict), label)
    return chat, stack.close
