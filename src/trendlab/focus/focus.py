# -*- coding: utf-8 -*-
"""㉔ โหมดเจาะเรื่อง (pilot) - พิมพ์เรื่องอะไรก็ได้ -> คนไทยพูดถึงอะไร + เทรนด์เป็นยังไง + สรุป (ไทยอย่างเดียว)

🆕 (2026-11-30 เจ้าของงานขอ) ขั้นที่ 2 "คนพูดถึงอะไร" ใช้เฉพาะโพสต์ + คอมเมนต์ Lemon8

1. แตกเรื่อง -> คำค้น
   a) LLM: ชื่อไทย/อังกฤษ + คำค้น Google ของเรื่องหลัก
   b) Google Trends ไทย "คำค้นที่เกี่ยวข้อง" (top + rising, 12 เดือน) ของคำหลัก (≤2 search)
   c) LLM เสนอหัวข้อย่อย (≤12) จากคำค้นที่เกี่ยวข้อง + พจนานุกรม concept ไทย -> โค้ดตรวจ (concept_id ต้องมีจริง,
      คำค้นที่อ้างต้องอยู่ในรายการจริง) ; หัวข้อย่อยที่ไม่มีข้อมูล Google ไทยและ Lemon8 ไม่ถึง 2 โพสต์ = ตัดทิ้ง
2. Lemon8: ค้นตามคำของเรื่องด้วย scraper ในโปรเจกต์ (trendlab.sources.scrapers.lemon8: แฮชแท็ก + หน้าค้นหา) + ฟีดในตารางประวัติ
   -> รายละเอียดโพสต์ที่ไลก์สูง -> คอมเมนต์ของโพสต์ที่คอมเมนต์เยอะ (cache ต่อเรื่องต่อเดือน)
   นับจากข้อมูลจริง: โพสต์/ไลก์/วิว ต่อหัวข้อย่อย, แฮชแท็กที่ใช้บ่อย, โพสต์ตัวอย่าง
   LLM จัดกลุ่ม "โพสต์พูดเรื่องอะไร" และ "คอมเมนต์: ปัญหา / อยากได้ / ชม / ถาม" -> ทุกกลุ่มต้องอ้าง id โพสต์/คอมเมนต์จริง
   (โค้ดตรวจ) และมีอย่างน้อย MIN_THEME รายการ ; ตัวอย่างที่แสดง = ข้อความจริง
3. เทรนด์: Google Trends ไทย 5 ปีขึ้นไป (1 search ต่อหัวข้อ) -> โมเดลไทยปีที่ 1-5 + ช่วง 80%, ฤดูกาล (th_text),
   การจด อย. 12 เดือน (ชื่อสินค้าตรงคำ), สินค้า Konvy (นับสินค้า/แบรนด์ ไม่ใช้ยอดขาย) -> ช่องว่างตลาด (กฎในโค้ด)
4. สรุป: LLM เขียนจากข้อเท็จจริงที่โค้ดคำนวณ -> ตรวจตัวเลข/เดือน ; ไม่ผ่าน = ประโยคจากตัวเลขล้วน + ระดับความน่าเชื่อถือ

ผล: output/runs/focus_<เรื่อง>_<เวลา>/focus_result.json + focus.xlsx + focus_report(_TH).pdf/.pptx (build_focus_report.py)
รัน (จากโฟลเดอร์ main):
  python -m trendlab.focus.focus "กันแดด"
  python -m trendlab.focus.focus "PDRN" --rescrape          ดึง Lemon8 ใหม่ (ไม่ใช้ cache เดือนนี้)
  python -m trendlab.focus.focus "ผมร่วง" --no-comments      ข้ามคอมเมนต์ (เร็วขึ้น ~10 นาที)
quota SerpAPI ~2 + จำนวนหัวข้อ + 1 search ต่อเรื่องต่อเดือน (รันซ้ำในเดือนเดียวกัน = ใช้ cache)
"""
from __future__ import annotations
from trendlab.core import artifacts  # noqa: E402

import argparse
import asyncio
import contextlib
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from trendlab.core.paths import CACHE_DIR, FDA_XLSX, KONVY_CSV, PROJECT_ROOT, RUNS_DIR  # noqa: E402

import numpy as np
import pandas as pd

MAIN_DIR = PROJECT_ROOT

from trendlab.common import th_concepts as tc  # noqa: E402
from trendlab.sources import ingest  # noqa: E402
from trendlab.streams.thailand import th_gt  # noqa: E402
from trendlab.streams.thailand import th_pool  # noqa: E402
from trendlab.streams.thailand import th_text  # noqa: E402
from trendlab.streams.thailand.th_stream import FLAT_BAND, direction, forecast_table  # noqa: E402

CACHE_ROOT = CACHE_DIR / "focus"
RESULT_FILE, EXCEL_FILE = artifacts.FOCUS_RESULT, artifacts.FOCUS_XLSX

MAX_SUB = 12              # หัวข้อย่อยสูงสุด
SCAN_KEYWORDS = 8         # คำที่ค้นใน Lemon8 (แฮชแท็ก + หน้าค้นหา)
SCAN_DAYS = 90            # โพสต์ล่าสุดของแฮชแท็กย้อนหลังกี่วัน
DETAIL_POSTS = 60         # โพสต์ที่เปิดดูรายละเอียด (ไลก์สูงสุด)
COMMENT_POSTS = 25        # โพสต์ที่ดึงคอมเมนต์ (คอมเมนต์เยอะสุด)
COMMENTS_PER_POST = 40
MAX_LLM_COMMENTS = 400
MAX_LLM_POSTS = 150
MIN_THEME = 3             # กลุ่มต้องมีอย่างน้อยกี่โพสต์/คอมเมนต์
MIN_SUB_POSTS = 2         # หัวข้อย่อยที่ไม่มีข้อมูล Google ต้องมี Lemon8 อย่างน้อยเท่านี้
GAP_MIN_FDA = 5           # ช่องว่างตลาด: ต้องมีการจด อย. 12 เดือนอย่างน้อยเท่านี้ (เป็นสินค้าจริง)
GAP_MIN_POSTS = 5         # และโพสต์ Lemon8 อย่างน้อยเท่านี้
MAX_PRODUCTS = 20         # หน้าสินค้า: 8 การ์ดมีรูป + 12 แถวตาราง (ขายดีสุดก่อน)
MAX_FDA_RECENT = 10       # หน้าสินค้า: ชื่อเครื่องสำอางที่เพิ่งจด อย. ล่าสุด
MAX_GROWTH_SHOWN = 1000  # % - โตเกินนี้ = ฐานการค้นหาเดิมต่ำมาก ไม่ยกเป็นตัวเลขในสรุป
GENERIC_TAGS = {"#lemon8", "#lemon8ด้วยกัน", "#lemon8club", "#ติดเทรนด์", "#รีวิว", "#ป้ายยา", "#ของดีบอกต่อ"}
SHOP_NAME = re.compile(r"shop|ร้าน|store|official|ช็อป|ช้อป", re.I)
THEME_KINDS = {"pain": ("ปัญหา / ที่บ่น", "Pain points"), "want": ("อยากได้ / ถามหา", "Wants"),
               "praise": ("ชม / ใช้แล้วชอบ", "Praise"), "question": ("คำถาม", "Questions"), "tip": ("แนะนำ / เคล็ดลับ", "Tips"),
               "brand": ("แบรนด์ที่ถูกพูดถึง", "Brands mentioned")}


def log(*a):
    print(*a, flush=True)


FOOD_CREAM = re.compile(r"วิปครีม|ไอศ?ครีม|ไอติม|ครีมชีส|ชีสครีม|ครีมสด|ครีมเทียม|ซาวร์ครีม|sour ?cream|ice ?cream|whipp(?:ed|ing) ?cream|cream ?cheese", re.I)


def is_beauty(text) -> bool:
    """ข้อความมีคำบริบทความงาม (th_concepts.BEAUTY_CONTEXT) หลังตัดคำครีมของอาหารออก"""
    return bool(tc.BEAUTY_CONTEXT.search(FOOD_CREAM.sub(" ", tc.clean_text(text))))


def topic_key(topic: str) -> str:
    t = topic.strip().lower()
    s = re.sub(r"[^\w฀-๿]+", "_", t).strip("_")[:40] or "topic"
    return f"{s}_{hashlib.sha1(t.encode('utf-8')).hexdigest()[:6]}"


def _jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _jsave(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def _save_pq(df: pd.DataFrame, path: Path):
    """เก็บเป็นข้อความทุกคอลัมน์ (ค่าว่างยังเป็นค่าว่าง ไม่กลายเป็น "None")"""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else str(v)).to_parquet(path)


def _num(s) -> pd.Series:
    return pd.to_numeric(pd.Series(s), errors="coerce")


# ------------------------------------------------------------------ คำจับ
def term_rx(words) -> re.Pattern | None:
    parts = []
    for w in words or []:
        w = str(w).strip().lower().lstrip("#")
        if len(w) < 2:
            continue
        e = re.escape(w).replace(r"\ ", r"\s?")
        parts.append(rf"(?<![a-z]){e}(?![a-z])" if w.isascii() else e)
    return re.compile("|".join(sorted(set(parts), key=len, reverse=True)), re.I) if parts else None


class Matcher:
    """คำของหัวข้อ (จาก LLM) หรือ regex ของ concept ในพจนานุกรม ; exclude ของ concept กันจับผิด"""

    def __init__(self, words, concept: dict | None = None):
        rxs = [r for r in (term_rx(words), tc._rx(concept.get("match")) if concept else None) if r is not None]
        self.rx = re.compile("|".join(f"(?:{r.pattern})" for r in rxs), re.I) if rxs else None
        self.ex = tc._rx(concept.get("exclude")) if concept else None

    def __call__(self, text) -> bool:
        t = tc.clean_text(text)
        return bool(self.rx and self.rx.search(t) and not (self.ex and self.ex.search(t)))


# ------------------------------------------------------------------ LLM
@contextlib.contextmanager
def llm():
    from trendlab.streams.search import themes as th
    from trendlab.common.bootstrap import use_bedrock
    with use_bedrock() as client:
        def chat(system, user, label, max_tokens=4000):
            return th._call(client, system, user, max_tokens, lambda d: d, lambda d: isinstance(d, dict), label)
        yield chat


def cached_llm(folder: Path, kind: str, payload, make):
    p = folder / "llm" / f"{kind}_{hashlib.sha1(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]}.json"
    if p.exists():
        return _jload(p)
    out = make()
    if out is not None:
        _jsave(p, out)
    return out


MAIN_SYSTEM = """A user of a Thai cosmetics manufacturer's trend src/trendlab typed a topic they want to study in Thailand.
Return JSON only: {"name_th": "...", "name_en": "...", "gt_terms": [...], "match": [...], "core": [...]}
- name_th / name_en: short natural name of the topic in Thai and English.
- gt_terms: 1-5 Google search terms Thai people really type for this topic (Thai first, then English if Thais also search it).
- match: 2-10 short words or phrases (Thai and English spellings) that show a social post is about this topic.
- core: 1-4 shortest key words that product names would carry (Thai and English, e.g. topic "ครีมโยเกิร์ต" -> ["yogurt", "yoghurt",
  "โยเกิร์ต"]; topic "กันแดด" -> ["กันแดด", "sunscreen", "sunblock", "spf"]). Used to find beauty products and beauty posts.
Keep the topic as the user meant it; do not widen or narrow it. No brand names unless the topic is a brand."""

SUB_SYSTEM = """You split a beauty / personal-care topic into the sub-topics Thai people search for and post about.
You get: the topic, Google Trends Thailand related queries (top + rising, last 12 months) and a dictionary of Thai beauty concepts.
List up to 12 sub-topics INSIDE this topic: ingredients, product formats/textures, skin/hair/body concerns, claims, user groups, uses.
Prefer sub-topics backed by the related queries (copy the exact queries into "evidence_queries") or by a dictionary concept
(give its "concept_id"; otherwise null). No brands, shops, prices or promotions. Sub-topics must not repeat each other or the topic.
Not sub-topics: kinds of posts or questions such as reviews, "which one is best", "where to buy", rankings, price, cheap/expensive.
For each:
- name_th, name_en: short names
- kind: ingredient | format | concern | claim | user | use | other
- gt_terms: 1-5 Google search phrases as Thais type them, usually including the topic word (e.g. "กันแดดผิวแพ้ง่าย")
- match: 1-8 words that mark the sub-topic inside a post that is already about the topic (the distinguishing words only, Thai + English)
Return JSON only: {"subtopics": [{"name_th","name_en","kind","concept_id","evidence_queries","gt_terms","match"}]}"""

POST_SYSTEM = """You group Thai Lemon8 posts about one beauty topic by what they talk about (the angle of the post).
Each post has an id, title and short text. Make 3-10 groups, each with at least 3 posts. A post may sit in one group only.
Name each group in Thai ("label_th", under 40 characters) and English ("label_en", under 8 words), describing the angle
(e.g. "รีวิวเนื้อสัมผัส", "เทียบหลายยี่ห้อ"). Use only what the posts say. No brand names in labels.
Use the given ids exactly. Return JSON only: {"groups": [{"label_th","label_en","ids":[...]}]}"""

KEEP_SYSTEM = """You check Thai Lemon8 posts found for a beauty / personal-care topic. Keep ONLY posts about beauty or personal-care
products or their use on skin, hair, body, nails or scent (skincare, body care, hair care, make-up, fragrance, cosmetics reviews).
Do not keep posts about food, drinks, recipes, cooking, eating, supplements or medicine to swallow, gut health, even if they share
the topic word or mention skin results from eating. Return JSON only: {"beauty_ids": [ids of posts to keep]}"""

COMMENT_SYSTEM = """You group Thai Lemon8 comments on posts about one beauty topic.
Each comment has an id and text. Make groups of comments that say the same thing, each with at least 3 comments, and give each
group a kind: "pain" (a problem or complaint), "want" (something they want / ask to buy / wish existed), "praise" (liked it),
"question" (asking how / which / whether), "tip" (advice), "brand" (comments that name the same brand they use or like).
Skip shop ads, tags of friends and off-topic chat.
Name each group in Thai ("label_th", under 50 characters) and English ("label_en", under 10 words), saying the concrete point
(e.g. "ทาแล้ววอก", "อยากได้ตัวที่ไม่เหนียว"). Use only what the comments say. Only "brand" groups may name a brand: their label is just the brand name as
commonly written (e.g. "Anessa"), one brand per group. Other labels name no brand.
Return JSON only: {"groups": [{"kind","label_th","label_en","ids":[...]}]}"""

SUMMARY_SYSTEM = """You write the summary box of a one-topic Thai beauty trend report from counted facts.
Write "headline" (one sentence, under 30 words) and 3-5 "bullets" (each under 30 words), in English ("en") and natural Thai ("th"):
is the topic rising / flat / falling in Thai searches and what is expected; which sub-topics rise fastest; what Lemon8 posts
and comments talk about (pain points, wants); market gaps ONLY those listed in "market_gaps" (say how many Konvy products they have) - never call anything else a gap, and never
read a Konvy or FDA count of 0 as a gap (it can mean products are named differently). Do NOT write about confidence / how sure
we are (the report shows it in its own box, from a code rule).
Use ONLY the facts. Every number must come from the facts. Keys starting PAST_ are what already happened (say "in the last
12 months" / "12 เดือนที่ผ่านมา"); keys starting EXPECTED_ are forecasts (say "expected" / "คาดว่า"). Never mix the two.
Sub-topics in "subtopics_from_very_low_search_base" grew from almost no searches: never give their % and never lead with them. Name sub-topics and groups exactly as given. Do not add causes,
brands, ingredients or claims that are not in the facts. In Thai, call Thai FDA notifications "การจดแจ้ง อย.".
Return JSON only: {"en": {"headline": "...", "bullets": [...]}, "th": {"headline": "...", "bullets": [...]}}"""


# ------------------------------------------------------------------ 1. แตกเรื่อง
def gt_related(q: str, folder: Path) -> dict:
    f = folder / "gt" / f"related_{hashlib.sha1(q.lower().encode()).hexdigest()[:10]}.json"
    if f.exists():
        return _jload(f)
    from trendlab.common.serpapi_keys import POOL
    res = POOL.search({"engine": "google_trends", "q": q, "geo": "TH", "date": "today 12-m", "tz": "420",
                       "data_type": "RELATED_QUERIES"})
    rq = {} if "error" in res else (res.get("related_queries") or {})
    out = {"q": q, "top": [{"query": r.get("query"), "value": r.get("extracted_value")} for r in rq.get("top") or []],
           "rising": [{"query": r.get("query"), "value": r.get("extracted_value") or r.get("value")} for r in rq.get("rising") or []],
           "_note": str(res.get("error") or "")}
    _jsave(f, out)
    return out


def gt_series(key: str, terms: list, folder: Path, month: str) -> pd.Series | None:
    f = folder / "gt" / f"ts_{key}.json"
    if not f.exists():
        from trendlab.common.serpapi_keys import POOL
        params = {"engine": "google_trends", "q": ",".join(terms[:5]), "geo": "TH", "date": "all", "tz": "420",
                  "data_type": "TIMESERIES"}
        res = POOL.search(params)
        if "error" in res and not re.search(r"hasn't returned any results|no results", str(res["error"]), re.I):
            log(f"    ⚠️ Google Trends {key}: {str(res['error'])[:120]}")
            return None
        data = {} if "error" in res else (res.get("interest_over_time") or {})
        data["queries"] = terms[:5]
        _jsave(f, data)
    return th_gt.parse(f, th_gt.last_full_month_of(month))


def _as_list(xs) -> list:
    if xs is None:
        return []
    if isinstance(xs, str):
        return [x for x in re.split(r"[;,|/\n]", xs) if x.strip()]
    return list(xs) if isinstance(xs, (list, tuple)) else [xs]


def _clean_terms(xs, n):
    out = []
    for x in _as_list(xs):
        x = re.sub(r"\s+", " ", str(x)).strip()
        if x and x.lower() not in {o.lower() for o in out} and len(x) <= 60:
            out.append(x)
    return out[:n]


def expand(topic: str, folder: Path, chat) -> dict:
    def make_main():
        r = chat(MAIN_SYSTEM, json.dumps({"topic": topic}, ensure_ascii=False), "focus main")
        return r if r and r.get("name_th") and _clean_terms(r.get("gt_terms"), 5) else None

    m = cached_llm(folder, "main", {"topic": topic, "v": 2}, make_main) or {}
    main = {"id": "main", "name_th": str(m.get("name_th") or topic).strip(), "name_en": str(m.get("name_en") or topic).strip(),
            "kind": "topic", "concept_id": None, "gt_terms": _clean_terms(m.get("gt_terms"), 5) or [topic],
            "match": _clean_terms(_as_list(m.get("match")) + [topic], 12)}
    main["core"] = _clean_terms(m.get("core"), 6) or main["match"]
    log(f"  เรื่องหลัก: {main['name_th']} / {main['name_en']} | คำค้น: {', '.join(main['gt_terms'])}")

    qs = _clean_terms([topic] + [t for t in main["gt_terms"] if t.lower() != topic.lower()][:1], 2)
    related = [gt_related(q, folder) for q in qs]
    rel_queries = list(dict.fromkeys(r["query"] for g in related for k in ("top", "rising") for r in g[k] if r.get("query")))
    log(f"  คำค้นที่เกี่ยวข้องจาก Google ไทย: {len(rel_queries)} คำ")

    concepts = tc.load_concepts()
    cdict = concepts.set_index("concept_id")
    payload = {"topic": {"th": main["name_th"], "en": main["name_en"]},
               "google_related_queries": [{"from": g["q"], "top": g["top"][:25], "rising": g["rising"][:25]} for g in related],
               "dictionary": [f"{r.concept_id}|{r.type}|{r.name_th}|{r.name_en}" for r in concepts.itertuples()]}

    def make_sub():
        r = chat(SUB_SYSTEM, json.dumps(payload, ensure_ascii=False), "focus subtopics", 6000)
        return r if r and isinstance(r.get("subtopics"), list) and r["subtopics"] else None

    raw = (cached_llm(folder, "sub", {**payload, "v": 2}, make_sub) or {}).get("subtopics") or []
    rel_set = {q.lower() for q in rel_queries}
    subs, seen = [], {main["name_th"].lower(), main["name_en"].lower()}
    for s in raw:
        if not isinstance(s, dict):
            continue
        th_, en_ = str(s.get("name_th") or "").strip(), str(s.get("name_en") or "").strip()
        terms = _clean_terms(s.get("gt_terms"), 5)
        if not th_ or not terms or th_.lower() in seen or en_.lower() in seen:
            continue
        seen |= {th_.lower(), en_.lower()}
        cid = s.get("concept_id") if s.get("concept_id") in cdict.index else None
        subs.append({"id": f"s{len(subs) + 1:02d}", "name_th": th_, "name_en": en_ or th_,
                     "kind": str(s.get("kind") or "other"), "concept_id": cid,
                     "evidence_queries": [q for q in _clean_terms(s.get("evidence_queries"), 10) if q.lower() in rel_set],
                     "gt_terms": terms, "match": _clean_terms(_as_list(s.get("match")) + [th_, en_], 10)})
        if len(subs) >= MAX_SUB:
            break
    log(f"  หัวข้อย่อยที่ LLM เสนอ: {len(subs)} ({sum(1 for s in subs if s['concept_id'])} ตรง concept ในพจนานุกรม)")
    return {"main": main, "subs": subs, "related": related, "concepts": cdict}


# ------------------------------------------------------------------ 2. Lemon8
def _scraper(raw_dir: Path):
    # 🆕 (2026-12-01) scraper อยู่ในโปรเจกต์นี้แล้ว (trendlab.sources.scrapers.lemon8) - ไม่ import โค้ดจาก Web_Scraping
    from trendlab.sources.scrapers import lemon8 as cl
    raw_dir.mkdir(parents=True, exist_ok=True)
    cl.OUTPUT_DIR, cl.TEMP_DIR, cl.LOG_DIR = str(raw_dir), str(raw_dir / "temp"), str(raw_dir / "log")
    for d in (cl.TEMP_DIR, cl.LOG_DIR):
        Path(d).mkdir(parents=True, exist_ok=True)
    return cl


def _post_text(df: pd.DataFrame) -> pd.Series:
    cols = [c for c in ("title", "text_preview", "content", "hashtags", "image_text_ocr", "ai_title", "ai_summary") if c in df.columns]
    return df[cols].fillna("").astype(str).agg(" ".join, axis=1)


def _na_to_none(df: pd.DataFrame) -> pd.DataFrame:
    """🆕 (2026-12-01) คอลัมน์ข้อความชนิด string ของ pandas ใช้ pd.NA แทนช่องว่าง - `x or y` / `if x` บน pd.NA พัง
    (TypeError: boolean value of NA is ambiguous) -> แปลงเป็น object + None ตอนโหลด"""
    if df is None or df.empty:
        return df
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_string_dtype(df[c].dtype) or df[c].dtype == object:
            df[c] = df[c].astype(object).where(df[c].notna(), None)
    return df


def lemon8_collect(main, subs, folder: Path, rescrape: bool, comments: bool, chat=None) -> dict:
    d = folder / "lemon8"
    files = {k: d / f"{k}.parquet" for k in ("scan", "detail", "comments")}
    keywords = list(dict.fromkeys([main["name_th"]] + main["gt_terms"] + [s["name_th"] for s in subs]))[:SCAN_KEYWORDS]
    main_kw = {k.lower() for k in [main["name_th"]] + main["gt_terms"]}
    cl = None
    if rescrape or not files["scan"].exists():
        cl = cl or _scraper(d / "raw")
        log(f"  Lemon8 ค้น {len(keywords)} คำ (แฮชแท็ก + หน้าค้นหา, {SCAN_DAYS} วัน): {', '.join(keywords)}")
        scan = asyncio.run(cl.run_keyword_scan(keywords=keywords, days=SCAN_DAYS, resume=False))
        _save_pq(scan, files["scan"])
    scan = _na_to_none(pd.read_parquet(files["scan"]))

    # ฟีดในตารางประวัติ (เก็บไว้แล้ว) ที่ตรงเรื่อง
    hist = ingest.load_history(ingest.SOURCE_BY_NAME["lemon8_feed"])
    if not hist.empty:
        hist = _na_to_none(hist).drop_duplicates("post_id", keep="last").assign(brand="(ฟีด Lemon8 ที่เก็บไว้)", found_via="feed")
    posts = pd.concat([scan.assign(found_via=scan.get("found_via", "")), hist], ignore_index=True) if not hist.empty else scan
    posts = posts[posts["post_id"].astype(str).str.len() > 0].copy()
    posts["likes_n"] = _num(posts["likes"]).values
    posts = posts.sort_values("likes_n", ascending=False).drop_duplicates("post_id")
    is_main = Matcher(main["match"] + main["core"])
    posts["hit_main"] = _post_text(posts).map(is_main).values
    posts["via_main"] = posts["brand"].astype(str).str.lower().isin(main_kw).values
    sub_m = {s["id"]: Matcher(s["match"], s.get("_concept")) for s in subs}
    txt = _post_text(posts)
    for sid, m in sub_m.items():
        posts[sid] = txt.map(m).values
    name_of = {s["name_th"].lower(): s["id"] for s in subs}
    via_sub = posts["brand"].astype(str).str.lower().map(name_of)
    # 🆕 ต้องมีบริบทความงามด้วย - คำอย่าง "โยเกิร์ต" เจอทั้งเครื่องสำอางและอาหาร (หน้าค้นหา Lemon8 คืนสูตรอาหารมาด้วย)
    posts["beauty"] = txt.map(is_beauty).values
    posts["relevant"] = posts["beauty"] & (posts["hit_main"] | posts["via_main"] | pd.Series(
        [isinstance(v, str) and bool(posts.iloc[i][v]) for i, v in enumerate(via_sub)], index=posts.index))
    rel = posts[posts["relevant"]]
    log(f"  Lemon8 โพสต์ที่พบ {len(posts):,} | ตรงเรื่อง {len(rel):,} (จากการค้น {int((rel['found_via'] != 'feed').sum())}, ฟีดเดิม {int((rel['found_via'] == 'feed').sum())})")
    # LLM คัดโพสต์ที่ไม่ใช่สินค้าความงามออก "ก่อน" เปิดรายละเอียด/ดึงคอมเมนต์ - ไม่เสียโควตาดึงไปกับโพสต์สูตรอาหาร
    off = keep_filter(main, rel, folder, chat)
    if off:
        log(f"   LLM ตัดโพสต์ที่ไม่ใช่สินค้าความงาม {len(off)} โพสต์ก่อนเปิดรายละเอียด")
    rel_ok = rel[~rel["post_id"].isin(off)]

    if rescrape or not files["detail"].exists():
        cl = cl or _scraper(d / "raw")
        top = rel_ok.head(DETAIL_POSTS)
        log(f"  Lemon8 เปิดรายละเอียด {len(top)} โพสต์ (ไลก์สูงสุด)")
        det = asyncio.run(cl.run_post_detail(df_posts=top[["post_id", "post_url"]], resume=False))
        _save_pq(det, files["detail"])
    det = _na_to_none(pd.read_parquet(files["detail"]))
    det = det[det.get("status", pd.Series(dtype=str)).astype(str) == "ok"] if not det.empty else det

    if comments and (rescrape or not files["comments"].exists()) and not det.empty:
        cl = cl or _scraper(d / "raw")
        pick = det[det["post_id"].isin(rel_ok["post_id"])]
        pick = pick.assign(c=_num(det["comments"]).values).query("c > 0").sort_values("c", ascending=False).head(COMMENT_POSTS)
        log(f"  Lemon8 ดึงคอมเมนต์ {len(pick)} โพสต์ (สูงสุด {COMMENTS_PER_POST} ต่อโพสต์ ~{len(pick) * 0.6:.0f}-{len(pick) * 1.2:.0f} นาที)")
        com = asyncio.run(cl.run_post_comments(df_posts=pick[["post_id", "post_url", "comments"]],
                                               max_comments_per_post=COMMENTS_PER_POST, resume=False))
        _save_pq(com, files["comments"])
    com = _na_to_none(pd.read_parquet(files["comments"])) if files["comments"].exists() else pd.DataFrame()
    _jsave(d / "meta.json", {"keywords": keywords, "scan_days": SCAN_DAYS, "built": datetime.now().isoformat(timespec="seconds")})
    return {"posts": posts, "detail": det, "comments": com, "keywords": keywords, "matchers": sub_m, "main_matcher": is_main,
            "off": off}


def keep_filter(main, rel: pd.DataFrame, folder: Path, chat) -> set:
    """post_id ของโพสต์ที่ LLM บอกว่าไม่ใช่สินค้าความงาม/ของใช้ส่วนตัว (เช่น สูตรอาหาร) - ใช้ข้อความจากหน้าค้นหา"""
    pl = rel.head(MAX_LLM_POSTS).reset_index(drop=True)
    if len(pl) < 2 * MIN_THEME or not chat:
        return set()
    items = [{"id": i, "title": _clip(r.title, 100), "text": _clip(r.text_preview, 200)} for i, r in enumerate(pl.itertuples())]
    pay = {"topic": main["name_th"], "posts": items}
    res = cached_llm(folder, "post_keep", {**pay, "v": 2},
                     lambda: chat(KEEP_SYSTEM, json.dumps(pay, ensure_ascii=False), "focus post filter", 3000))
    if res is None:
        return set()
    keep = set()
    for i in res.get("beauty_ids") or []:
        try:
            keep.add(int(i))
        except (TypeError, ValueError):
            continue
    return {pl.iloc[i]["post_id"] for i in range(len(pl)) if i not in keep}


def _clip(t, n):
    t = "" if t is None or (not isinstance(t, str) and pd.isna(t)) else t   # ช่องว่างจาก pandas = pd.NA / NaN (bool(pd.NA) error)
    t = re.sub(r"\s+", " ", str(t)).strip()
    return t if len(t) <= n else t[:n - 1] + "…"


def _validate_groups(res, n_items, kinds=None, min_n=MIN_THEME):
    out, used = [], set()
    for g in (res or {}).get("groups") or []:
        if not isinstance(g, dict):
            continue
        ids = []
        for i in g.get("ids") or []:
            try:
                i = int(i)
            except (TypeError, ValueError):
                continue
            if 0 <= i < n_items and i not in used and i not in ids:
                ids.append(i)
        th_, en_ = _clip(g.get("label_th"), 60), _clip(g.get("label_en"), 80)
        kind = g.get("kind")
        if kinds is not None and kind not in kinds:
            continue
        if len(ids) >= min_n and th_ and en_:
            used |= set(ids)
            out.append({"kind": kind, "label_th": th_, "label_en": en_, "ids": ids})
    return out


def talk(main, subs, l8: dict, folder: Path, chat) -> dict:
    posts, det, com = l8["posts"], l8["detail"], l8["comments"]
    rel = posts[posts["relevant"]].copy()
    if not det.empty:   # โพสต์ที่เปิดดูไว้ แต่ไม่ผ่านเกณฑ์ตรงเรื่อง (เช่น cache จากเกณฑ์เดิม) ไม่นับ
        det = det[det["post_id"].isin(rel["post_id"])]
        det = det[_post_text(det).map(is_beauty).values]
    if not com.empty:
        com = com[com["post_id"].isin(set(det["post_id"]) if not det.empty else set())]
    if not det.empty:   # ข้อมูลเต็มของโพสต์ที่เปิดดู (วิว เซฟ แฮชแท็ก ข้อความ) ทับแถวที่ค้นเจอ
        d = det.set_index("post_id")
        for c in ("views", "saves", "comments", "content", "hashtags", "ai_summary", "publish_time"):
            if c in d.columns:
                rel[c] = rel["post_id"].map(d[c]).where(lambda x: x.notna(), rel.get(c))
        t = _post_text(rel)
        for s in subs:
            rel[s["id"]] = t.map(l8["matchers"][s["id"]]).values
    rel["likes_n"] = _num(rel["likes"]).values
    rel["views_n"] = _num(rel.get("views")).values

    # LLM จัดกลุ่มโพสต์ (ตามมุมที่พูด) + บอกโพสต์ที่ไม่ใช่สินค้าความงาม (เช่น สูตรอาหาร) -> ตัดโพสต์นั้นและคอมเมนต์ของมันออกก่อนนับ
    pl = rel.head(MAX_LLM_POSTS).reset_index(drop=True)
    post_items = [{"id": i, "title": _clip(r.title, 100), "text": _clip(r.ai_summary if isinstance(getattr(r, "ai_summary", None), str) and r.ai_summary else r.text_preview, 200)}
                  for i, r in enumerate(pl.itertuples())]
    post_groups = []
    # ขั้น 1 (คัดโพสต์ที่ไม่ใช่สินค้าความงาม) ทำแล้วใน lemon8_collect ก่อนเปิดรายละเอียด - ทำขั้นเดียวกับการจัดกลุ่มแล้ว LLM ยังจัดกลุ่มสูตรอาหารให้
    off = set(l8.get("off") or set())
    if len(post_items) >= 2 * MIN_THEME and chat:
        off_i = {i for i in range(len(pl)) if pl.iloc[i]["post_id"] in off}
        pay = {"topic": main["name_th"], "posts": [p for p in post_items if p["id"] not in off_i]}
        res = cached_llm(folder, "post_groups", {**pay, "v": 3}, lambda: chat(POST_SYSTEM, json.dumps(pay, ensure_ascii=False), "focus post groups", 5000))
        for g in _validate_groups(res, len(post_items)):
            ids = [i for i in g["ids"] if pl.iloc[i]["post_id"] not in off]
            if len(ids) < MIN_THEME:
                continue
            sub = pl.iloc[ids]
            post_groups.append({**g, "ids": ids, "n": len(ids), "likes": int(sub["likes_n"].fillna(0).sum()),
                                "examples": [{"title": _clip(r.title or r.text_preview, 90), "likes": int(r.likes_n or 0), "url": r.post_url}
                                             for r in sub.sort_values("likes_n", ascending=False).head(3).itertuples()],
                                "post_ids": sub["post_id"].tolist()})
        post_groups.sort(key=lambda g: -g["n"])
    off_posts = rel[rel["post_id"].isin(off)]
    if off:
        rel = rel[~rel["post_id"].isin(off)]
        det = det[~det["post_id"].isin(off)] if not det.empty else det
        com = com[~com["post_id"].isin(off)] if not com.empty else com
        log(f"   ตัดโพสต์ที่ไม่ใช่สินค้าความงาม {len(off)} โพสต์ (LLM บอก) - เช่น {', '.join(_clip(t, 40) for t in off_posts['title'].fillna('').head(3))}")

    per_sub = {}
    for s in subs:
        p = rel[rel[s["id"]].astype(bool)]
        per_sub[s["id"]] = {"lemon8_posts": int(len(p)), "lemon8_likes": int(p["likes_n"].fillna(0).sum()),
                            "lemon8_views": int(p["views_n"].fillna(0).sum()),
                            "top_posts": [{"title": _clip(r.title or r.text_preview, 90), "likes": int(r.likes_n or 0), "url": r.post_url}
                                          for r in p.head(3).itertuples()]}

    tags = {}
    for h in rel.get("hashtags", pd.Series(dtype=str)).dropna().astype(str):
        for t in set(re.findall(r"#[^\s#]+", h.lower())):
            if t not in GENERIC_TAGS:
                tags[t] = tags.get(t, 0) + 1
    top_tags = sorted(tags.items(), key=lambda kv: -kv[1])[:20]

    # คอมเมนต์: ตัดของเจ้าของโพสต์ ร้านค้า ข้อความสั้น/ซ้ำ
    comment_groups, cm = [], pd.DataFrame()
    if not com.empty:
        cm = com.copy()
        cm["comment"] = cm["comment"].fillna("").astype(str).str.strip()
        cm = cm[(cm["is_post_author"].astype(str) != "True") & ~cm["commenter_name"].fillna("").str.contains(SHOP_NAME)
                & (cm["comment"].str.len() >= 4)].drop_duplicates("comment")
        cm["likes_n"] = _num(cm["likes"]).values
        cm = cm.sort_values("likes_n", ascending=False).head(MAX_LLM_COMMENTS).reset_index(drop=True)
        items = [{"id": i, "text": _clip(t, 220)} for i, t in enumerate(cm["comment"])]
        if len(items) >= 2 * MIN_THEME and chat:
            pay = {"topic": main["name_th"], "comments": items}
            res = cached_llm(folder, "comment_groups", {**pay, "v": 2},
                             lambda: chat(COMMENT_SYSTEM, json.dumps(pay, ensure_ascii=False), "focus comment groups", 6000))
            for g in _validate_groups(res, len(items), kinds=set(THEME_KINDS)):
                sub = cm.iloc[g["ids"]]
                comment_groups.append({**g, "n": len(g["ids"]), "people": int(sub["commenter_id"].nunique()),
                                       "examples": [_clip(t, 160) for t in sub.sort_values("likes_n", ascending=False)["comment"].head(3)],
                                       "comment_ids": sub["comment_id"].tolist()})
            comment_groups.sort(key=lambda g: -g["n"])
        for s in subs:
            per_sub[s["id"]]["lemon8_comments"] = int(cm["comment"].map(l8["matchers"][s["id"]]).sum())
    return {"posts_relevant": int(len(rel)), "posts_detail": int(len(det)), "comments_used": int(len(cm)),
            "posts_off_topic": [{"title": _clip(r.title or r.text_preview, 90), "url": r.post_url} for r in off_posts.itertuples()],
            "comments_raw": int(len(com)), "per_sub": per_sub, "hashtags": top_tags,
            "post_groups": post_groups, "comment_groups": comment_groups, "_rel": rel, "_comments": cm}


# ------------------------------------------------------------------ 3. ตลาด (อย. + Konvy)
def fda_names() -> pd.DataFrame:
    p = CACHE_ROOT / f"_fda_names_{int(FDA_XLSX.stat().st_mtime)}.parquet"
    if p.exists():
        return pd.read_parquet(p)
    log("  อ่าน FDA.xlsx ครั้งแรก (~3-5 นาที แล้ว cache)")
    raw = pd.read_excel(FDA_XLSX, dtype=str, usecols=["ชื่อเครื่องสำอาง", "ชื่อเครื่องสำอาง (อังกฤษ)", "วันที่อนุญาต"])
    d = raw["วันที่อนุญาต"].str.extract(r"(\d{1,2})/(\d{1,2})/(\d{4})").astype(float)
    month = pd.to_datetime(dict(year=d[2] - 543, month=d[1], day=1), errors="coerce")
    out = pd.DataFrame({"name": (raw["ชื่อเครื่องสำอาง (อังกฤษ)"].fillna("") + " | " + raw["ชื่อเครื่องสำอาง"].fillna("")).map(tc.product_text),
                        "month": month}).dropna(subset=["month"])
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(p)
    return out


def fda_counts(fda: pd.DataFrame, hits: pd.Series) -> dict:
    tot = fda.groupby("month").size().sort_index()
    end = tot[tot >= 0.3 * tot.median()].index.max()
    m = fda.loc[hits.values, "month"]
    last = int(((m > end - pd.DateOffset(months=12)) & (m <= end)).sum())
    prev = int(((m > end - pd.DateOffset(months=24)) & (m <= end - pd.DateOffset(months=12))).sum())
    return {"fda_last12": last, "fda_prev12": prev, "fda_growth_pct": round(((last + 1) / (prev + 1) - 1) * 100),
            "fda_end": end.strftime("%Y-%m")}


def konvy() -> pd.DataFrame:
    k = pd.read_csv(KONVY_CSV, usecols=["product_id", "product_name", "product_name_clean", "brand", "Industry", "sale_price_thb",
                                        "Category", "Sub_category", "sold_count", "reviews", "rating_stars", "main_image", "product_url"],
                    dtype=str, low_memory=False)
    k = k[k["Industry"] == "Beauty and Personal Care"].drop_duplicates("product_id")
    k["text"] = k["product_name_clean"].fillna(k["product_name"]).map(tc.product_text)
    return k


def market(main, subs, matchers, main_matcher) -> dict:
    log("  ตลาด: การจด อย. + สินค้า Konvy")
    fda, kv = fda_names(), konvy()
    f_main, k_main = fda["name"].map(main_matcher), kv["text"].map(main_matcher)
    out = {"main": {**fda_counts(fda, f_main), "konvy_products": int(k_main.sum()),
                    "konvy_brands": int(kv.loc[k_main, "brand"].nunique())}}
    fm, km = fda[f_main].copy(), kv[k_main].copy()   # หัวข้อย่อยนับเฉพาะในแถวที่ตรงเรื่องหลักแล้ว (เร็วกว่าไล่ทั้ง 476,000 แถว)
    for s in subs:
        m = matchers[s["id"]]
        f = f_main.copy()
        f[f_main] = fm["name"].map(m).values
        k = k_main.copy()
        k[k_main] = km["text"].map(m).values
        price = _num(kv.loc[k, "sale_price_thb"]).median()
        out[s["id"]] = {**fda_counts(fda, f), "konvy_products": int(k.sum()), "konvy_brands": int(kv.loc[k, "brand"].nunique()),
                        "konvy_median_price": None if pd.isna(price) else int(round(price)),
                        "konvy_top_brands": kv.loc[k, "brand"].value_counts().head(3).index.tolist()}
        km[s["id"]] = km["text"].map(m).values
    out["_konvy"], out["_fda"] = km, fm
    return out


def products(main, subs, mk, tk) -> dict:
    """หน้าสินค้า: สินค้า Konvy ที่ตรงเรื่อง (ขายดีสุดก่อน) + แบรนด์ที่คนพูดถึงใน Lemon8 + ชื่อที่เพิ่งจด อย."""
    fda = mk.get("_fda")
    recent = []
    if fda is not None and not fda.empty:
        f = fda.sort_values("month", ascending=False).drop_duplicates("name").head(MAX_FDA_RECENT)
        recent = [{"name": _clip(r.name, 90), "month": r.month.strftime("%Y-%m")} for r in f.itertuples()]
    km = mk.get("_konvy")
    if km is None or km.empty:
        return {"n": 0, "brands": 0, "shown": 0, "items": [], "price": None, "has_sales": False,
                "by_category": [], "top_brands": [], "fda_recent": recent}
    km = km.copy()
    km["sold_n"], km["rev_n"] = _num(km["sold_count"]).fillna(0).values, _num(km["reviews"]).fillna(0).values
    km["price_n"] = _num(km["sale_price_thb"]).values
    # แบรนด์ที่ปรากฏในโพสต์/คอมเมนต์ Lemon8 ที่ตรงเรื่อง (ข้อความจริง ไม่ใช่ LLM เดา) - นับจำนวนโพสต์+คอมเมนต์ที่เอ่ยชื่อ ไม่ใช่จำนวนครั้ง
    texts = [str(x).lower() for x in (_post_text(tk["_rel"]).tolist() if len(tk.get("_rel", [])) else [])]
    if len(tk.get("_comments", [])):
        texts += [str(x).lower() for x in tk["_comments"]["comment"]]
    brands = km["brand"].dropna().astype(str).unique()

    def n_talk(b):   # "Smooto Japan" -> นับ "smooto" ด้วย (คนเขียนแค่คำแรก) ถ้าคำแรกยาวพอและไม่ใช่คำทั่วไป
        alts = [b.lower()]
        first = b.split()[0].lower() if b.split() else ""
        if len(first) >= 5 and first not in {"beauty", "skin", "natural", "dr.", "the"}:
            alts.append(first)
        rx = re.compile("|".join(r"(?<![a-z0-9])" + re.escape(a) + r"(?![a-z0-9])" for a in alts))
        return sum(1 for t in texts if rx.search(t))
    talked = {b: n_talk(b) for b in brands if len(b) >= 3}
    km["lemon8"] = km["brand"].map(talked).fillna(0).astype(int)
    km = km.sort_values(["sold_n", "rev_n", "lemon8"], ascending=False)
    name_of = {s["id"]: s["name_th"] for s in subs}
    # หน้า/ตาราง: สินค้าเดียวกันหลายขนาด/แพ็ก แสดงครั้งเดียว (ตัวขายดีสุด) ; ตัวเลขรวมยังนับทุกชิ้น
    shown = km.assign(_k=km["product_name_clean"].fillna(km["product_name"]).astype(str).str.lower().str.replace(r"\s+", " ", regex=True).str.strip())
    shown = shown.drop_duplicates("_k")
    items = []
    for r in shown.head(MAX_PRODUCTS).itertuples():
        items.append({"name": _clip(r.product_name_clean if isinstance(r.product_name_clean, str) and r.product_name_clean else r.product_name, 80),
                      "brand": r.brand, "category": r.Category, "sub_category": r.Sub_category,
                      "price": None if pd.isna(r.price_n) else int(round(r.price_n)),
                      "sold": int(r.sold_n), "reviews": int(r.rev_n),
                      "rating": None if pd.isna(pd.to_numeric(r.rating_stars, errors="coerce")) else round(float(r.rating_stars), 1),
                      "image": r.main_image if isinstance(r.main_image, str) else "", "url": r.product_url,
                      "subtopics": [name_of[s] for s in name_of if bool(getattr(r, s, False))],
                      "lemon8_mentions": int(r.lemon8)})
    cat = (km.groupby("Category").agg(n=("product_id", "size"), brands=("brand", "nunique"), price=("price_n", "median"))
           .sort_values("n", ascending=False).reset_index())
    by_cat = [{"category": c.Category, "n": int(c.n), "brands": int(c.brands), "median_price": None if pd.isna(c.price) else int(round(c.price))}
              for c in cat.head(6).itertuples()]
    br = km.groupby("brand").agg(n=("product_id", "size"), lemon8=("lemon8", "max")).sort_values(["n", "lemon8"], ascending=False)
    top_brands = [{"brand": b, "n": int(x.n), "lemon8_mentions": int(x.lemon8)} for b, x in br.head(8).iterrows()]
    p =km["price_n"].dropna()
    full = pd.DataFrame({"สินค้า": km["product_name"], "แบรนด์": km["brand"], "หมวด": km["Category"], "หมวดย่อย": km["Sub_category"],
                         "ราคา (บาท)": km["price_n"], "ขายแล้ว (Konvy)": km["sold_n"], "รีวิว": km["rev_n"], "ดาว": km["rating_stars"],
                         "หัวข้อย่อยที่ตรง": [", ".join(name_of[s] for s in name_of if bool(r[s])) for _, r in km.iterrows()],
                         "แบรนด์ถูกพูดถึงใน Lemon8 (ครั้ง)": km["lemon8"], "ลิงก์": km["product_url"]})
    return {"_all": full,"n": int(len(km)), "brands": int(km["brand"].nunique()), "shown": len(items), "items": items,
            "price": {"p25": int(p.quantile(.25)), "median": int(p.median()), "p75": int(p.quantile(.75))} if len(p) else None,
            "has_sales": bool((km["sold_n"] > 0).any()),
            "by_category": by_cat, "top_brands": top_brands, "fda_recent": recent}


# ------------------------------------------------------------------ 4. ประกอบ + สรุป
def _i(v):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else int(v)


def assemble(main, subs, series, fc, tk, mk, month) -> tuple[dict, list, list]:
    rows, dropped = [], []
    for s in [main] + subs:
        sid = s["id"]
        has_gt = sid in fc.index and series.get(sid) is not None and series[sid].iloc[-12:].sum() > 0
        lp = tk["posts_relevant"] if sid == "main" else tk["per_sub"].get(sid, {}).get("lemon8_posts", 0)
        if sid != "main" and not has_gt and lp < MIN_SUB_POSTS:
            dropped.append({"name_th": s["name_th"], "name_en": s["name_en"], "reason": f"ไม่มีข้อมูล Google ไทย และ Lemon8 {lp} โพสต์"})
            continue
        r = {"id": sid, "name_th": s["name_th"], "name_en": s["name_en"], "kind": s["kind"], "concept_id": s.get("concept_id"),
             "gt_terms": "; ".join(s["gt_terms"]), "evidence_queries": "; ".join(s.get("evidence_queries") or []),
             "has_google": bool(has_gt), "thin": True}
        if has_gt:
            f = fc.loc[sid]
            r.update({"thin": bool(f["thin"]), "search_growth_12m_pct": _i(f["search_growth_12m_pct"])})
            for h in range(1, 6):
                r.update({f"y{h}_pct": _i(f[f"y{h}_pct"]), f"y{h}_low_pct": _i(f[f"y{h}_low_pct"]), f"y{h}_high_pct": _i(f[f"y{h}_high_pct"])})
            r["direction"] = direction(f["y1_pct"] / 100) if pd.notna(f["y1_pct"]) else None
            sf = th_text.seasonal_facts(series[sid])
            if sf:
                r.update({"season": sf["pattern_strength"], "peak_months": sf["_peak_m"], "low_months": sf["_low_m"],
                          "month_pct": sf["_month_pct"], "peak_repeated": sf["peak_repeated_in_years"]})
        r["lemon8_posts"] = lp
        if sid != "main":
            r.update({k: v for k, v in tk["per_sub"][sid].items()})
        r.update(mk.get(sid, {}))
        rows.append(r)

    # ช่องว่างตลาด: การค้นหาโต (ปีที่ 1 หรือ 12 เดือนที่ผ่านมา) อยู่ครึ่งบนของหัวข้อย่อย และสินค้า Konvy อยู่ 1/4 ล่าง (หรือ < 10)
    sub_rows = [r for r in rows if r["id"] != "main" and r.get("has_google")]
    sig = {r["id"]: r.get("y1_pct") if r.get("y1_pct") is not None else r.get("search_growth_12m_pct") for r in sub_rows}
    sig = {k: v for k, v in sig.items() if v is not None}
    if len(sig) >= 3:
        med = float(np.median(list(sig.values())))
        kp = np.percentile([r["konvy_products"] for r in sub_rows if r["id"] in sig], 25)
        for r in sub_rows:
            v = sig.get(r["id"])
            # ต้องมีหลักฐานว่าเป็นสินค้าจริง (จด อย. ≥ GAP_MIN_FDA) และคนพูดถึง (Lemon8 ≥ GAP_MIN_POSTS) - ไม่งั้น Konvy 0 = จับคำไม่ได้ ไม่ใช่ช่องว่าง
            r["gap"] = bool(v is not None and v >= med and v > FLAT_BAND * 100 and (r["konvy_products"] <= kp or r["konvy_products"] < 10)
                            and r.get("fda_last12", 0) >= GAP_MIN_FDA and r.get("lemon8_posts", 0) >= GAP_MIN_POSTS)
    return rows[0], rows[1:], dropped


def confidence(main_row, tk, n_subs) -> dict:
    pts, why = 0, []
    if main_row.get("has_google") and not main_row.get("thin"):
        pts += 1
        why.append("มีข้อมูลการค้นหา Google ไทยพอสำหรับโมเดล")
    else:
        why.append("ข้อมูลการค้นหา Google ไทยน้อย คาดการณ์ไม่ได้/ไม่นิ่ง")
    pts += tk["posts_relevant"] >= 30
    why.append(f"Lemon8 ตรงเรื่อง {tk['posts_relevant']} โพสต์" + ("" if tk["posts_relevant"] >= 30 else " (น้อย)"))
    pts += tk["comments_used"] >= 100
    why.append(f"คอมเมนต์ที่ใช้ได้ {tk['comments_used']} รายการ" + ("" if tk["comments_used"] >= 100 else " (น้อย)"))
    pts += n_subs >= 5
    why.append(f"หัวข้อย่อยที่มีข้อมูล {n_subs} หัวข้อ")
    level = "high" if pts >= 4 else "medium" if pts >= 2 else "low"
    return {"level": level, "level_th": {"high": "สูง", "medium": "กลาง", "low": "ต่ำ"}[level], "points": int(pts), "why": why}


def summary_facts(main_row, sub_rows, tk, conf) -> dict:
    def sub_fact(r):
        keys = {"name_en": "name_en", "name_th": "name_th", "search_growth_12m_pct": "PAST_thai_search_last_12_months_pct",
                "y1_pct": "EXPECTED_thai_search_year_1_pct", "lemon8_posts": "lemon8_posts", "konvy_products": "konvy_products"}
        return {v: r.get(k) for k, v in keys.items() if r.get(k) is not None}
    ranked = sorted([r for r in sub_rows if r.get("y1_pct") is not None], key=lambda r: -r["y1_pct"])
    f = {"topic_en": main_row["name_en"], "topic_th": main_row["name_th"],
         "PAST_thai_search_last_12_months_vs_12_before_pct": main_row.get("search_growth_12m_pct"),
         "EXPECTED_thai_search_year_1_pct": main_row.get("y1_pct"), "EXPECTED_year_3_pct": main_row.get("y3_pct"),
         "EXPECTED_year_5_pct": main_row.get("y5_pct"), "direction_year_1": main_row.get("direction"),
         "seasonality": main_row.get("season"),
         "peak_months": [th_text.MONTHS_EN[m - 1] for m in main_row.get("peak_months") or []] if main_row.get("season") == "clear" else None,
         "thai_fda_notifications_last_12_months": main_row.get("fda_last12"),
         "thai_fda_notifications_vs_year_before_pct": main_row.get("fda_growth_pct"),
         "konvy_products": main_row.get("konvy_products"), "lemon8_posts_about_topic": tk["posts_relevant"],
         "lemon8_comments_read": tk["comments_used"],
         "subtopics_expected_to_rise_most_year_1": [sub_fact(r) for r in ranked[:3]],
         "subtopics_that_rose_most_past_12_months": [sub_fact(r) for r in sorted(
             [r for r in sub_rows if r.get("search_growth_12m_pct") is not None and r["search_growth_12m_pct"] <= MAX_GROWTH_SHOWN],
             key=lambda r: -r["search_growth_12m_pct"])[:3]],
         "subtopics_from_very_low_search_base": [r["name_en"] + " / " + r["name_th"] for r in sub_rows
                                                 if (r.get("search_growth_12m_pct") or 0) > MAX_GROWTH_SHOWN],
         "falling_subtopics": [sub_fact(r) for r in ranked if r["y1_pct"] < -FLAT_BAND * 100][-2:],
         "what_posts_talk_about": [{"en": g["label_en"], "th": g["label_th"], "posts": g["n"]} for g in tk["post_groups"][:4]],
         "comment_groups": [{"kind": g["kind"], "en": g["label_en"], "th": g["label_th"], "comments": g["n"]} for g in tk["comment_groups"] if g["kind"] != "brand"][:6],
         "market_gaps": [{"name_en": r["name_en"], "name_th": r["name_th"], "konvy_products": r["konvy_products"], "fda_last12": r["fda_last12"]} for r in sub_rows if r.get("gap")]}
    # ความน่าเชื่อถือไม่ส่งให้ LLM - หน้าสรุปมีกล่องของมันเอง (กฎในโค้ด) ; เคยเขียนเหตุผลผิด ("สูงเพราะมีฤดูกาลชัด")
    return {k: v for k, v in f.items() if v not in (None, [], "")}


def _numbers(text):
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*", str(text)) if len(n.replace(",", "")) >= 2}


def summary_ok(out, facts) -> bool:
    try:
        parts = [out[l]["headline"] for l in ("en", "th")] + [b for l in ("en", "th") for b in out[l]["bullets"]]
    except (KeyError, TypeError):
        return False
    if not parts or not all(isinstance(p, str) and p.strip() for p in parts) or len(out["en"]["bullets"]) > 6:
        return False
    allowed = _numbers(json.dumps(facts, ensure_ascii=False))
    if not all(_numbers(p) <= allowed for p in parts):
        return False
    ok_m = {th_text.MONTHS_EN.index(m) for m in facts.get("peak_months") or []}
    for i in range(12):
        if i in ok_m:
            continue
        if any(re.search(rf"\b{th_text.MONTHS_EN[i]}\b", p) or th_text.MONTHS_TH[i] in p for p in parts):
            return False
    return not any(re.search(r"ประกาศ อย|แจ้งเตือน", p) for p in parts)


def fallback_summary(main_row, sub_rows, tk, conf) -> dict:
    d = {"ขึ้น": ("rising", "กำลังขึ้น"), "ลง": ("falling", "กำลังลง"), "ทรงตัว": ("flat", "ทรงตัว")}.get(main_row.get("direction"), ("unclear", "ยังบอกไม่ได้"))
    y1 = main_row.get("y1_pct")
    en = [f"Thai searches for {main_row['name_en']} look {d[0]}" + (f" (expected {y1:+d}% in year 1)." if y1 is not None else ".")]
    th = [f"การค้นหาเรื่อง{main_row['name_th']}ในไทย{d[1]}" + (f" (คาดปีที่ 1 {y1:+d}%)" if y1 is not None else "")]
    ranked = sorted([r for r in sub_rows if r.get("y1_pct") is not None], key=lambda r: -r["y1_pct"])[:3]
    if ranked:
        en.append("Fastest rising sub-topics: " + ", ".join(f"{r['name_en']} ({r['y1_pct']:+d}%)" for r in ranked) + ".")
        th.append("หัวข้อย่อยที่โตเร็วสุด: " + ", ".join(f"{r['name_th']} ({r['y1_pct']:+d}%)" for r in ranked))
    pains = [g for g in tk["comment_groups"] if g["kind"] in ("pain", "want")][:3]
    if pains:
        en.append("Comments mostly raise: " + "; ".join(f"{g['label_en']} ({g['n']})" for g in pains) + ".")
        th.append("คอมเมนต์พูดถึง: " + "; ".join(f"{g['label_th']} ({g['n']})" for g in pains))
    gaps = [r for r in sub_rows if r.get("gap")]
    if gaps:
        en.append("Possible gaps (searches rising, few Konvy products): " + ", ".join(r["name_en"] for r in gaps) + ".")
        th.append("ช่องว่างที่น่าดู (คนค้นมากขึ้น แต่สินค้าใน Konvy ยังน้อย): " + ", ".join(r["name_th"] for r in gaps))
    return {"en": {"headline": en[0], "bullets": en[1:]}, "th": {"headline": th[0], "bullets": th[1:]}, "source": "numbers"}


def write_summary(main_row, sub_rows, tk, conf, folder, chat) -> dict:
    facts = summary_facts(main_row, sub_rows, tk, conf)
    if chat:
        def make():
            for attempt in range(2):
                res = chat(SUMMARY_SYSTEM + ("\nYour last answer used a number or month not in the facts - fix it." if attempt else ""),
                           json.dumps(facts, ensure_ascii=False, indent=1), "focus summary", 3000)
                if summary_ok(res, facts):
                    return {"en": res["en"], "th": res["th"], "source": "llm"}
            return None
        out = cached_llm(folder, "summary", {**facts, "v": 4}, make)
        if out:
            return out | {"facts": facts}
    return fallback_summary(main_row, sub_rows, tk, conf) | {"facts": facts}


# ------------------------------------------------------------------ Excel
SUB_COLS = {"name_th": "หัวข้อ", "name_en": "ชื่ออังกฤษ", "kind": "ชนิด", "direction": "ทิศทางปีที่ 1",
            "search_growth_12m_pct": "ค้นหาไทย 12 เดือนที่ผ่านมา (%)", "y1_pct": "คาดปีที่ 1 (%)", "y1_low_pct": "ปีที่ 1 ต่ำ",
            "y1_high_pct": "ปีที่ 1 สูง", "y2_pct": "คาดปีที่ 2 (%)", "y3_pct": "คาดปีที่ 3 (%)", "y4_pct": "คาดปีที่ 4 (%)",
            "y5_pct": "คาดปีที่ 5 (%)", "season": "ฤดูกาล", "peak": "เดือนที่ค้นมาก", "lemon8_posts": "Lemon8 โพสต์",
            "lemon8_likes": "Lemon8 ไลก์", "lemon8_views": "Lemon8 วิว", "lemon8_comments": "คอมเมนต์ที่พูดถึง",
            "fda_last12": "อย. 12 เดือน", "fda_growth_pct": "อย. เทียบปีก่อน (%)", "konvy_products": "Konvy สินค้า",
            "konvy_brands": "Konvy แบรนด์", "konvy_median_price": "ราคากลาง Konvy (บาท)", "gap": "ช่องว่างตลาด",
            "thin": "ข้อมูล Google น้อย", "gt_terms": "คำค้น Google", "evidence_queries": "คำค้นที่เกี่ยวข้องที่รองรับ",
            "concept_id": "concept ในพจนานุกรม"}


def excel(result, tk, path: Path):
    def view(rows):
        df = pd.DataFrame(rows)
        if df.empty:
            return df
        df["peak"] = df.get("peak_months", pd.Series([None] * len(df))).map(
            lambda ms: ", ".join(th_text.MONTHS_TH_SHORT[m - 1] for m in ms) if isinstance(ms, list) else "")
        return df[[c for c in SUB_COLS if c in df.columns]].rename(columns=SUB_COLS)

    s = result["summary"]
    summ = pd.DataFrame({"สรุป": [s["th"]["headline"]] + s["th"]["bullets"] + [""] + [s["en"]["headline"]] + s["en"]["bullets"]
                         + ["", f"ความน่าเชื่อถือ: {result['confidence']['level_th']}"] + result["confidence"]["why"]
                         + ["", f"ข้อความสรุปจาก: {s.get('source')}"]})
    pg = pd.DataFrame([{"มุมที่โพสต์พูด": g["label_th"], "angle": g["label_en"], "โพสต์": g["n"], "ไลก์รวม": g["likes"],
                        "ตัวอย่าง": " | ".join(f"{e['title']} ({e['likes']:,})" for e in g["examples"]),
                        "ลิงก์": " ".join(e["url"] for e in g["examples"])} for g in result["talk"]["post_groups"]])
    cg = pd.DataFrame([{"ประเภท": THEME_KINDS[g["kind"]][0], "เรื่อง": g["label_th"], "point": g["label_en"], "คอมเมนต์": g["n"],
                        "คน": g["people"], "ตัวอย่างจริง": " | ".join(g["examples"])} for g in result["talk"]["comment_groups"]])
    tags = pd.DataFrame(result["talk"]["hashtags"], columns=["แฮชแท็ก", "โพสต์"])
    rel = tk["_rel"]
    posts = rel[[c for c in ("title", "text_preview", "likes", "views", "saves", "comments", "publish_time", "created_at_approx",
                             "hashtags", "brand", "found_via", "post_url") if c in rel.columns]].rename(columns={"brand": "ค้นจากคำ"})
    cm = tk["_comments"]
    coms = cm[[c for c in ("post_title", "comment", "likes", "comment_time", "post_url") if c in cm.columns]] if not cm.empty else pd.DataFrame()
    rq = pd.DataFrame([{"จากคำ": g["q"], "ชนิด": k, "คำค้น": r["query"], "ค่า": r["value"]}
                       for g in result["google_related"] for k in ("top", "rising") for r in g[k]])
    how = pd.DataFrame({"วิธีคิด": [
        f"ข้อมูล Google Trends ไทยถึงเดือน {result['meta']['data_end']} ; ปีที่ 1-5 = % เทียบ 12 เดือนล่าสุด จากโมเดลไทยตัวเดียวกับโหมด 4 (ช่วง 80%)",
        "หัวข้อย่อย: LLM เสนอจากคำค้นที่เกี่ยวข้องของ Google ไทย + พจนานุกรม concept ; ไม่มีข้อมูล Google และ Lemon8 < 2 โพสต์ = ตัดทิ้ง",
        f"Lemon8: ค้น {len(result['meta']['lemon8_keywords'])} คำ (แฮชแท็ก {SCAN_DAYS} วัน + หน้าค้นหาของ Lemon8) + ฟีดที่เก็บไว้ ; "
        "หน้าค้นหาเรียงตามความเกี่ยวข้อง ไม่ใช่เวลา จึงมีโพสต์เก่าปน",
        "กลุ่มโพสต์/คอมเมนต์: LLM จัดกลุ่ม แต่ทุกกลุ่มต้องอ้างโพสต์/คอมเมนต์จริง ≥3 รายการ (โค้ดตรวจ) ; ตัวอย่าง = ข้อความจริง ; ตัดคอมเมนต์ของเจ้าของโพสต์และร้านค้า",
        "อย. = ชื่อสินค้าที่จดแจ้งมีคำของเรื่อง (และหัวข้อย่อย) ; Konvy = จำนวนสินค้าที่ชื่อมีคำ (ไม่ใช้ยอดขาย)",
        "ช่องว่างตลาด = การค้นหาโตอยู่ครึ่งบนของหัวข้อย่อย (และ > 10%) แต่สินค้า Konvy อยู่ 1/4 ล่าง หรือ < 10 ชิ้น",
    ]})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        summ.to_excel(xw, sheet_name="สรุป", index=False)
        view([result["main"]] + result["subtopics"]).to_excel(xw, sheet_name="เทรนด์ + หัวข้อย่อย", index=False)
        pg.to_excel(xw, sheet_name="โพสต์พูดเรื่องอะไร", index=False)
        cg.to_excel(xw, sheet_name="คอมเมนต์ (ปัญหา-อยากได้)", index=False)
        tags.to_excel(xw, sheet_name="แฮชแท็ก", index=False)
        tk.get("_products", pd.DataFrame()).to_excel(xw, sheet_name="สินค้าที่เกี่ยวข้อง (Konvy)", index=False)
        pd.DataFrame((result.get("products") or {}).get("fda_recent") or []).to_excel(xw, sheet_name="ชื่อที่เพิ่งจด อย.", index=False)
        posts.to_excel(xw, sheet_name="โพสต์ Lemon8", index=False)
        coms.to_excel(xw, sheet_name="คอมเมนต์ Lemon8", index=False)
        rq.to_excel(xw, sheet_name="คำค้นที่เกี่ยวข้อง Google", index=False)
        pd.DataFrame(result["dropped"]).to_excel(xw, sheet_name="หัวข้อที่ตัดออก", index=False)
        pd.DataFrame(result["talk"].get("posts_off_topic") or []).to_excel(xw, sheet_name="โพสต์นอกเรื่อง (ตัดออก)", index=False)
        how.to_excel(xw, sheet_name="วิธีคิด", index=False)


# ------------------------------------------------------------------ main
def run(topic: str, run_dir: Path | None = None, rescrape=False, comments=True, use_llm=True, report=True, pptx=True) -> Path:
    month = th_gt.month_key()
    folder = CACHE_ROOT / topic_key(topic) / month
    run_dir = run_dir or RUNS_DIR / f"focus_{topic_key(topic)}_{datetime.now():%Y%m%d_%H%M%S}"
    log("=" * 70)
    log(f"㉔ เจาะเรื่อง (ไทย): {topic} | cache: {folder}")
    log("=" * 70)
    with (llm() if use_llm else contextlib.nullcontext(None)) as chat:
        log("1) แตกเรื่องเป็นคำค้น")
        ex = expand(topic, folder, chat)
        main, subs = ex["main"], ex["subs"]
        for s in subs:
            if s["concept_id"]:
                s["_concept"] = ex["concepts"].loc[s["concept_id"]].to_dict()

        log("2) Lemon8: โพสต์ + คอมเมนต์")
        l8 = lemon8_collect(main, subs, folder, rescrape, comments, chat)
        tk = talk(main, subs, l8, folder, chat)
        log(f"   ตรงเรื่อง {tk['posts_relevant']} โพสต์ | คอมเมนต์ใช้ได้ {tk['comments_used']} | กลุ่มโพสต์ {len(tk['post_groups'])} | กลุ่มคอมเมนต์ {len(tk['comment_groups'])}")

        log("3) เทรนด์: Google Trends ไทย + โมเดลไทย")
        series = {}
        for s in [main] + subs:
            v = gt_series(hashlib.sha1("|".join(s["gt_terms"]).lower().encode()).hexdigest()[:10],
                          s["gt_terms"], folder, month)
            if v is not None and len(v):
                series[s["id"]] = v
        frozen = th_pool.frozen(log=log)
        fc = forecast_table(series, frozen["models"], frozen["band"]) if series else pd.DataFrame()
        mk = market(main, subs, l8["matchers"], l8["main_matcher"])
        prods = products(main, subs, mk, tk)
        tk["_products"] = prods.pop("_all", pd.DataFrame())   # รายการเต็ม -> Excel เท่านั้น
        log(f"  สินค้าที่เกี่ยวข้อง: Konvy {prods['n']} ชิ้น | แสดง {prods.get('shown', 0)} | ชื่อที่เพิ่งจด อย. {len(prods['fda_recent'])}")
        main_row, sub_rows, dropped = assemble(main, subs, series, fc, tk, mk, month)
        sub_rows.sort(key=lambda r: (r.get("y1_pct") is None, -(r.get("y1_pct") or 0)))
        conf = confidence(main_row, tk, len(sub_rows))

        log("4) สรุปผล")
        summary = write_summary(main_row, sub_rows, tk, conf, folder, chat)

    end = max((s.index.max() for s in series.values()), default=None)
    result = {"_note": "㉔ โหมดเจาะเรื่อง pilot (src/trendlab/focus/focus.py)",
              "meta": {"topic": topic, "built": datetime.now().isoformat(timespec="seconds"), "gt_month": month,
                       "data_end": end.strftime("%Y-%m") if end is not None else None, "lemon8_keywords": l8["keywords"],
                       "model": frozen["info"], "band": {str(k): list(v) for k, v in frozen["band"].items()}},
              "summary": summary, "confidence": conf, "main": main_row, "subtopics": sub_rows, "dropped": dropped,
              "talk": {k: v for k, v in tk.items() if not k.startswith("_")}, "products": prods,
              "google_related": ex["related"],
              "series": {k: {d.strftime("%Y-%m"): float(x) for d, x in v.items()} for k, v in series.items()}}
    run_dir.mkdir(parents=True, exist_ok=True)
    _jsave(run_dir / RESULT_FILE, result)
    excel(result, tk, run_dir / EXCEL_FILE)
    log(f"\n✅ {run_dir}")
    log(f"สรุป ({summary.get('source')}): {summary['th']['headline']}")
    for b in summary["th"]["bullets"]:
        log(f"  - {b}")
    if report:
        log("5) รายงาน PDF" + (" + PowerPoint" if pptx else ""))
        from trendlab.focus import build_focus_report
        build_focus_report.build(run_dir, pptx=pptx)
    return run_dir


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="㉔ เจาะเรื่อง (ไทย) - pilot")
    ap.add_argument("topic")
    ap.add_argument("--run", default=os.getenv("TREND_RUN_ID") or "")
    ap.add_argument("--rescrape", action="store_true", help="ดึง Lemon8 ใหม่ ไม่ใช้ cache เดือนนี้")
    ap.add_argument("--no-comments", action="store_true", help="ไม่ดึงคอมเมนต์")
    ap.add_argument("--no-llm", action="store_true", help="ไม่ใช้ LLM (ทดสอบ) - ไม่มีหัวข้อย่อย/กลุ่ม")
    ap.add_argument("--no-report", action="store_true", help="ไม่ทำรายงาน PDF / PowerPoint")
    ap.add_argument("--no-pptx", action="store_true", help="ทำแค่ PDF")
    a = ap.parse_args(argv)
    run(a.topic, RUNS_DIR / a.run if a.run else None, a.rescrape, not a.no_comments, not a.no_llm,
        not a.no_report, not a.no_pptx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
