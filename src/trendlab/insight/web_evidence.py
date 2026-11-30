# -*- coding: utf-8 -*-
"""
หลักฐานจากเว็บ/ข่าวของคำค้นที่กำลังขึ้น - ใช้เป็น "การอ้างอิง" ในรายงานเท่านั้น (2026-11-02, Phase 1)

ทำไม: หลักฐานของสาย Search มีแต่คำค้น (คนค้นอะไร) ไม่บอกว่าทำไม ข่าว/บทความของคำค้นนั้นบอกได้
(ทดลอง Phase 0 รอบ 164405: 20 คำค้น -> ได้ข่าวตรงเรื่องครบ 20, quote ผ่านตัวตรวจ 72% - output/scratch/experiments/web_evidence_pilot_20261102)

กฎเหล็ก: ไม่กระทบการทำนาย
- รันหลัง ⑥ ⑪ ⑫ และเขียนไฟล์เดียว (insight_web_evidence.json) - ไม่มีขั้นของ ⑥-⑬ อ่านไฟล์นี้ (เทสต์ test_web_evidence ตรวจว่าไม่มีโค้ดอื่นอ้างถึง
  นอกจากรายการอนุญาตในเทสต์นั้น - ตอนนี้คือ ⑯ report_data.py ที่แสดงเป็นกล่อง "ข่าวและบทความ" อย่างเดียว)
- ไม่ใช้ตัดหรือเลือกเทรนด์ ไม่แก้คีย์เวิร์ด ตัวเลข การจับคู่สินค้า หรือเกรดใดๆ
- ไม่มีข้อความที่ LLM เขียนเองในผลลัพธ์ - มีแค่ quote ที่คัดลอกตรงตัวจากผลค้นหา (หัวข้อ / snippet / เนื้อหาบทความ) พร้อมสำนักข่าว วันที่ ลิงก์
  LLM ทำแค่ "เลือก" quote โค้ดตรวจว่ามีอยู่จริงในผลที่อ้าง (common/evidence_gate.verify_snippets) ไม่ผ่านตัดทิ้ง
- เจอข่าวเกี่ยวกับคำค้น != พิสูจน์ว่าเป็นสาเหตุที่คำค้นขึ้น - ผู้ใช้ผลลัพธ์ต้องไม่เขียนว่า "เพราะ"

ขั้นตอน (ต่อเทรนด์ที่ ⑪ คัด):
1. เรียงคำค้นจริงของเทรนด์ด้วยกฎ: ไม่ใช่คำทั่วไป (best/how to/what is) > เป็นคำที่ ① ใช้ยืนยันว่าโยงความงาม (Source Themes evidence) >
   อยู่ในหมวด Beauty & Fitness / Health ของ Google > มีไทย > Breakout > ค่าการขึ้นสูง (คำที่ซ้อนกันนับเป็นคำเดียว)
2. ค้น Google News ผ่าน SerpAPI (ช่วง 12 เดือนก่อนวันรัน) ทีละคำตามลำดับ: คำที่ข่าวไม่พอ (ผลที่พูดถึงคำค้นจริง < 3 - คำมั่ว/ถูกตัดท้าย/แทบไม่มีข่าว)
   ถูกข้ามแล้วลองคำถัดไป จนได้ 3 คำ (ลองได้อีกไม่เกิน 3 คำ) | cache ใน _checkpoints/web_evidence_search/
3. ดึงหน้าเว็บ (ตามลิงก์ redirect ของ Google ไปยัง URL สำนักข่าวจริง) | cache ใน _checkpoints/web_evidence_pages/
4. LLM เลือก quote ≤15 คำ -> โค้ดตรวจ (ตรงตัว, สั้นพอ, อยู่ในผลที่ตรงหัวข้อ) -> เหลือ ≤4 รายการต่อเทรนด์ เรียงตามลำดับคำค้น (คำเจาะจงก่อน) คละสำนักข่าว

ใช้: python -m trendlab.insight.web_evidence --run <ชื่อรอบ> [--dry-run] [--max-searches N]
main.py เรียกขั้นนี้ให้เองหลัง ⑫ (ไม่บังคับ - พัง/โควตาไม่พอ = รายงาน ⑯ ไม่มีกล่องข่าว ส่วนอื่นเหมือนเดิม) ผู้อ่านผลลัพธ์: ⑯ (report_data.py) เท่านั้น
"""
import argparse
from trendlab.core import artifacts  # noqa: E402
import difflib
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT  # noqa: E402
from urllib.parse import urlsplit


from trendlab.market_report import market_search as ms  # noqa: E402  ค้น/cache/ดึงหน้า/ตัดเว็บขายของ ใช้ร่วมกับ ⑲
from trendlab.streams.search import rising  # noqa: E402
from trendlab.common.evidence_gate import norm, sanitize, trend_searches, verify_snippets  # noqa: E402
from trendlab.common.streams import SEARCH_STREAM, STREAM_FILES, THAI_STREAM  # noqa: E402

OUTPUT_FILE = artifacts.WEB_EVIDENCE
HIGHLIGHTS_FILE = artifacts.HIGHLIGHTS
SEARCH_CACHE = ms.CHECKPOINTS / "web_evidence_search"
PAGE_CACHE = ms.CHECKPOINTS / "web_evidence_pages"

QUERIES_PER_TREND = 3
RESULTS_PER_QUERY = 5          # ผลอันดับต้นที่ส่งให้ LLM เลือก quote
EXTRA_TRIES = 3                # คำค้นที่ลองเพิ่มได้ต่อเทรนด์ เมื่อบางคำข่าวไม่พอ
MIN_NEWS_RESULTS = 3           # คำค้นหนึ่งต้องมีผลข่าวที่พูดถึงคำค้นจริงอย่างน้อยเท่านี้ ไม่งั้นข้าม
QUOTES_PER_QUERY = 2
ITEMS_PER_TREND = 4
SAME_QUERY_RATIO = 0.85        # คำค้นที่คล้ายกันเกินนี้ ("... ปี 2026" กับ "... 2026") นับเป็นคำเดียว
QUOTE_MAX_WORDS = 15
QUOTE_MAX_CHARS = 140          # คำไทยไม่เว้นวรรค นับคำไม่ได้ จึงจำกัดตัวอักษรด้วย
TEXT_CHARS_TO_LLM = 2500
PAGE_MAX_CHARS = 8000
QUOTA_RESERVE = 200            # โควตาที่ต้องเหลือให้ ⑦ ของรอบถัดไป
THAI = re.compile(r"[฀-๿]")
NEAR_CATEGORIES = {"Beauty & Fitness", "Health"}   # หมวดของ Google ที่คำค้นเกี่ยวกับความงามมากที่สุด (ผลโยงของสาย Search: Beauty & Fitness 29% / Health 24%)
GENERIC = re.compile(r"^(best|top|how to|what is|what are|what causes|why|where to)\b|\bnear me$")
STOP_TOKENS = {"the", "and", "for", "with", "how", "what", "best", "near", "top"}

SYSTEM = """You pick short quotes from web and news results for a trend report, using ONLY the RESULTS block you are given.
Each result has an id (r1, r2, ...), a publisher, a date, a title, a snippet and sometimes the start of the article text.
The query is something many people searched for on Google. You have no other knowledge for this task.

Rules:
1. Pick 2 to 3 quotes that state what the query is about, or what happened (an event, announcement, outbreak, launch, new rule, study)
   when a result says so. Skip shop pages, price lists and ads. Prefer quotes from different results.
2. Each quote is an exact copy, character for character, from ONE result's title, snippet or text: at most 15 words and at most
   140 characters, on one line, never containing a double quote character. Give that result's id. Short is better: a headline (title)
   or one short clause. Count the words first: a quote over 15 words, or one with any word left out, is thrown away.
3. Never write words of your own in a quote. Never pick a quote about a different subject than the query.
4. If no result talks about the query, return {"quotes": []}.
Return VALID JSON only: {"quotes": [{"id": "r2", "text": "..."}]}"""

# ---------------------------------------------------------------------------
# เลือกคำค้น + พารามิเตอร์ค้น
# ---------------------------------------------------------------------------

_FOLD = str.maketrans({"“": "'", "”": "'", "‘": "'", "’": "'", '"': "'", "–": "-", "—": "-", " ": " ",
                       "​": None, "‌": None, "‍": None, "﻿": None})


def fold(text):
    """เครื่องหมายคำพูดโค้ง/ขีดยาว/ช่องว่างพิเศษ -> แบบตรง (LLM มักคัดลอกแล้วเปลี่ยนเครื่องหมายเหล่านี้ ทั้งที่ถ้อยคำตรงตัว)"""
    return str(text or "").translate(_FOLD)


def run_date_of(run_dir):
    """วันที่รันจากชื่อโฟลเดอร์ (..._YYYYMMDD_HHMMSS) - ไม่เจอ = วันนี้"""
    m = re.search(r"_(\d{4})(\d{2})(\d{2})_\d{6}", Path(run_dir).name)
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else date.today()
    except ValueError:
        return date.today()


def search_window(run_date):
    """ช่วงวันที่ของข่าว = 12 เดือนก่อนวันรัน ถึงวันรัน (ผูกกับรอบ ไม่ขยับตามวันที่ค้น - รันซ้ำใช้ cache เดิมได้)"""
    lo = run_date - timedelta(days=365)
    return f"{lo.month}/{lo.day}/{lo.year}", f"{run_date.month}/{run_date.day}/{run_date.year}"


def rising_stats(month):
    """{query_norm: {"geos": {TH, WW}, "breakout": bool, "value": สูงสุด}} จาก cache คำค้นกำลังขึ้นของเดือนนั้น (อ่านอย่างเดียว ไม่เสียโควตา)"""
    folder = ms.CHECKPOINTS / "search_rising" / str(month)
    stats = {}
    for f in sorted(folder.glob("*.json")) if folder.exists() else []:
        geo = f.stem.split("_")[0]
        for it in json.loads(f.read_text(encoding="utf-8")).get("rising", []):
            if not it.get("query"):
                continue
            s = stats.setdefault(rising.norm(it["query"]), {"geos": set(), "breakout": False, "value": 0})
            s["geos"].add(geo)
            s["breakout"] = s["breakout"] or str(it.get("value")) == "Breakout"
            s["value"] = max(s["value"], it.get("extracted_value") or 0)
    return stats


def pick_queries(row, stats, k=None):
    """คำค้นจริงของเทรนด์ (ไม่ใช้ชื่อเทรนด์ที่ LLM ตั้ง) เรียงตามความน่าเอาไปค้นข่าว: ไม่ใช่คำทั่วไป > เป็นคำที่ ① ใช้ยืนยันว่าโยงความงาม (evidence ของ
    Source Themes - ข้อมูลเดิมของสาย ไม่ใช่การตัดสินใหม่) > Google จัดอยู่ในหมวด Beauty & Fitness / Health (เกมแต่งหน้า/ซีรีส์ที่ถูกโยงมาไว้ท้ายๆ)
    > มีไทย > Breakout > ค่าการขึ้นสูง | คำที่ซ้อนกัน (คำหนึ่งอยู่ในอีกคำ) หรือเกือบเหมือนกัน (คล้าย >= SAME_QUERY_RATIO) นับเป็นคำเดียว
    k = เอาแค่ k คำแรก (ไม่ใส่ = ทั้งหมด) | คำที่ข่าวไม่พอจะถูกข้ามตอนค้นจริง (covers_query) แล้วลองคำถัดไปในรายการนี้"""
    category_of = {q: th.get("category") for th in row.get("Source Themes") or [] for q in th.get("evidence") or []}
    cands = []
    for q in trend_searches(row, 0):
        n = rising.norm(q)
        s = stats.get(n) or {}
        geos = sorted(s.get("geos") or [])
        cands.append({"query": q, "norm": n, "geos": geos, "generic": bool(GENERIC.search(n)), "evidence": q in category_of,
                      "near": category_of.get(q) in NEAR_CATEGORIES, "th": bool(THAI.search(q)) or "TH" in geos, "breakout": bool(s.get("breakout")), "value": s.get("value") or 0})
    cands.sort(key=lambda c: (c["generic"], not c["evidence"], not c["near"], not c["th"], not c["breakout"], -c["value"]))
    picked = []
    for c in cands:
        flat = c["norm"].replace(" ", "")
        if any(flat in pf or pf in flat or difflib.SequenceMatcher(None, flat, pf).ratio() >= SAME_QUERY_RATIO
               for pf in (p["norm"].replace(" ", "") for p in picked)):
            continue
        picked.append(c)
        if k is not None and len(picked) >= k:
            break
    return picked


def lang_of(query, geos):
    """(hl, gl): คำไทย -> th/th | คำอังกฤษที่ขึ้นในไทย -> en/th | อื่นๆ -> en/us"""
    if THAI.search(query):
        return "th", "th"
    return ("en", "th") if "TH" in (geos or ()) else ("en", "us")


def search_params(q, mode, win):
    hl, gl = lang_of(q["query"], q["geos"])
    params = {"engine": "google", "q": q["query"], "hl": hl, "gl": gl, "num": 10,
              "google_domain": "google.co.th" if gl == "th" else "google.com", "tbs": f"cdr:1,cd_min:{win[0]},cd_max:{win[1]}"}
    if mode == "news":
        params["tbm"] = "nws"
    return params


# ---------------------------------------------------------------------------
# วันที่ + ดึงบทความ
# ---------------------------------------------------------------------------

_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_TH_MONTHS = {"ม.ค.": 1, "ก.พ.": 2, "มี.ค.": 3, "เม.ย.": 4, "พ.ค.": 5, "มิ.ย.": 6, "ก.ค.": 7, "ส.ค.": 8, "ก.ย.": 9, "ต.ค.": 10, "พ.ย.": 11, "ธ.ค.": 12}
_REL = re.compile(r"(\d+)\s*(minute|hour|day|week|month|year|นาที|ชั่วโมง|วัน|สัปดาห์|เดือน|ปี)", re.I)
_UNIT_DAYS = {"minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30, "year": 365,
              "นาที": 0, "ชั่วโมง": 0, "วัน": 1, "สัปดาห์": 7, "เดือน": 30, "ปี": 365}


def parse_date(raw, today=None):
    """วันที่ของผลค้นหา -> (YYYY-MM-DD หรือ None, ประมาณไหม) | รองรับ "Jun 17, 2026", "Jun 17, 2569 BE" (พ.ศ.), "23 มี.ค. 2569",
    และแบบสัมพัทธ์ ("2 weeks ago", "1 สัปดาห์ที่ผ่านมา" = ประมาณ นับจากวันที่ค้น)"""
    today = today or date.today()
    s = " ".join(str(raw or "").split())

    def ce(y):
        return y - 543 if y > 2400 else y
    try:
        m = re.match(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}), (\d{4})", s)
        if m and m.group(1).lower() in _MONTHS:
            return date(ce(int(m.group(3))), _MONTHS[m.group(1).lower()], int(m.group(2))).isoformat(), False
        parts = s.split()
        if len(parts) >= 3 and parts[0].isdigit() and parts[1] in _TH_MONTHS and parts[2][:4].isdigit():
            return date(ce(int(parts[2][:4])), _TH_MONTHS[parts[1]], int(parts[0])).isoformat(), False
    except ValueError:
        return None, False
    m = _REL.search(s)
    if m:
        return (today - timedelta(days=int(m.group(1)) * _UNIT_DAYS[m.group(2).lower()])).isoformat(), True
    return None, False


def fetch_article(url, get=None, timeout=20):
    """{"status": ok | skipped | error, "final_url", "text", "date", "error"} - ตามลิงก์ redirect ไปยัง URL ปลายทาง
    (Google News ให้ลิงก์ google.com/goto?url=... ไม่ใช่ URL สำนักข่าว) | get ส่งของปลอมได้ตอนเทส"""
    if get is None:
        import requests
        get = requests.get
    try:
        resp = get(url, headers=ms.UA, timeout=timeout, allow_redirects=True)
    except Exception as e:  # noqa: BLE001 - หน้าเดียวพังไม่ควรล้มทั้งขั้น
        return {"status": "error", "final_url": None, "text": "", "date": None, "error": f"{type(e).__name__}: {str(e)[:150]}", "transient": True}
    final = str(getattr(resp, "url", None) or url)
    base = {"final_url": final, "text": "", "date": None, "error": None}
    if ms.is_skipped(final):
        return {**base, "status": "skipped", "error": "shop/social site"}
    if resp.status_code >= 400:
        return {**base, "status": "error", "error": f"HTTP {resp.status_code}"}
    try:
        ctype = (resp.headers.get("content-type") or "").lower()
        if "pdf" in ctype or final.lower().split("?")[0].endswith(".pdf"):
            text, pdate = ms.pdf_text(resp.content, PAGE_MAX_CHARS), None
        elif "html" in ctype or not ctype:
            text, pdate = ms.html_text(resp.content, PAGE_MAX_CHARS)
        else:
            return {**base, "status": "skipped", "error": f"content-type {ctype}"}
    except Exception as e:  # noqa: BLE001
        return {**base, "status": "error", "error": f"{type(e).__name__}: {str(e)[:150]}"}
    if len(text) < 200:
        return {**base, "status": "error", "text": text, "date": pdate, "error": "too little text (blocked or script-only page)"}
    return {**base, "status": "ok", "text": text, "date": pdate}


def cached_article(url, cache_dir=PAGE_CACHE, fetch=fetch_article):
    """ผลดึงหน้าแบบมี cache (คีย์ = URL) - ที่ล้มเพราะเน็ต/timeout ไม่ cache ให้ลองใหม่รอบหน้า"""
    path = Path(cache_dir) / f"{hashlib.sha1(url.encode('utf-8')).hexdigest()}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    page = {"url": url, "fetched_at": datetime.now().isoformat(timespec="seconds"), **fetch(url)}
    if not page.pop("transient", False):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
    return page


# ---------------------------------------------------------------------------
# ชุดหลักฐาน + ตรวจ quote
# ---------------------------------------------------------------------------

def usable_results(rows, n=RESULTS_PER_QUERY):
    """ผลค้นหา n อันดับแรกที่ไม่ใช่เว็บขายของ/โซเชียล และหัวข้อไม่ซ้ำ (ข่าวเดียวกันหลายสำนัก) ตามลำดับเดิม"""
    out, seen = [], set()
    for r in rows or []:
        title = norm(fold(r.get("title")))
        if not r.get("link") or ms.is_skipped(r["link"]) or title in seen:
            continue
        seen.add(title)
        out.append(r)
        if len(out) >= n:
            break
    return out


def build_pack(results, pages):
    """(ข้อความให้ LLM, {rid: {"norm": {title, snippet, text}, "result", "page"}}) - rid = r1, r2, ...
    norm = ข้อความของผลนั้นหลัง fold/sanitize/norm (ใช้ตรวจ quote) | text ตรวจกับเนื้อเต็มของหน้า แต่ LLM เห็นแค่ต้นบทความ"""
    lines, info = ["RESULTS"], {}
    for n, r in enumerate(results, 1):
        rid = f"r{n}"
        page = pages.get(r["link"]) or {}
        text = page.get("text") or ""
        info[rid] = {"result": r, "page": page,
                     "norm": {k: norm(fold(sanitize(v))) for k, v in (("title", r.get("title")), ("snippet", r.get("snippet")), ("text", text))}}
        lines += ["", f"[{rid}] publisher: {r.get('source') or ms.domain_of(r['link'])} | date: {r.get('date')}",
                  f"title: {sanitize(fold(r.get('title')))}", f"snippet: {sanitize(fold(r.get('snippet')))}"]
        if text:
            lines.append(f"text: {sanitize(fold(text[:TEXT_CHARS_TO_LLM]))}")
    return "\n".join(lines), info


def on_topic_text(query, text):
    """ข้อความนี้พูดถึงคำค้นจริงไหม: คำของคำค้น (ยาว >= 3 ตัวอักษร ไม่นับคำฟุ่มเฟือย) อยู่ในข้อความอย่างน้อย 1 ใน 3 ของจำนวนคำ แต่ไม่ต่ำกว่า 1 คำ
    (เทียบแบบไม่สนช่องว่าง - คำไทยแบ่งต่างกัน) | ใช้ 1 ใน 3 ไม่ใช่ครึ่ง: ข่าวมักไม่มีครบทุกคำของคำค้นยาว ("ozempic weight loss coworker discussions" ผ่านครึ่งแค่ 2 จาก 5 ผลทั้งที่ตรงเรื่อง)"""
    tokens = [t for t in fold(query).lower().split() if len(t) >= 3 and t not in STOP_TOKENS]
    if not tokens:
        return True
    flat = norm(fold(text)).replace(" ", "")
    return sum(t.replace(" ", "") in flat for t in tokens) >= max(1, len(tokens) // 3)


def on_topic(query, info_entry):
    """ผล (จาก build_pack) นี้พูดถึงคำค้นจริงไหม - ดูทั้งหัวข้อ / snippet / เนื้อหาบทความ"""
    return on_topic_text(query, " ".join(info_entry["norm"].values()))


def covers_query(query, rows):
    """ข่าวของคำค้นนี้ใช้ได้ไหม: ผลที่ใช้ได้ (usable_results) อย่างน้อย MIN_NEWS_RESULTS ผลพูดถึงคำค้นจริงในหัวข้อ/snippet
    คำมั่ว ("how jiwqeetowliz ...") ไม่มีผลเลย / คำที่ถูกตัดท้าย ("eyebrows permanent b") มีผลน้อย = ข้ามไปลองคำถัดไป"""
    return sum(on_topic_text(query, f"{r.get('title') or ''} {r.get('snippet') or ''}") for r in rows or []) >= MIN_NEWS_RESULTS


def too_long(text):
    q = " ".join(fold(sanitize(text)).split())
    return len(q) > QUOTE_MAX_CHARS or len(q.split()) > QUOTE_MAX_WORDS


def locate_quote(text, rid_hint, info):
    """quote จาก LLM -> (rid, quote ที่ตรวจแล้ว, basis) หรือ None
    ผ่านเมื่อ: สั้นพอ + ตรงตัว (ไม่สนตัวพิมพ์/ช่องว่างซ้ำ/เครื่องหมายคำพูดโค้ง) กับ title / snippet / เนื้อหาของผลใดผลหนึ่ง
    LLM อ้าง id ผิด = หา quote ในผลอื่นแล้วผูกกับผลที่มีข้อความนั้นจริง | basis = article (ในเนื้อหา) > snippet > title"""
    q = " ".join(fold(sanitize(text)).split())
    if len(q) < 3 or too_long(q):
        return None
    for rid in [rid_hint] + [r for r in info if r != rid_hint]:
        entry = info.get(rid)
        for basis, field in (("article", "text"), ("snippet", "snippet"), ("title", "title")):
            ok = entry and verify_snippets(q, entry["norm"][field])
            if ok:
                return rid, ok[0], basis
    return None


def select_items(chat_json, q, results, pages, today):
    """1 คำค้น -> (รายการ quote ที่ตรวจแล้ว, สถิติ) | ไม่มี URL สำนักข่าวจริง (ลิงก์ Google ที่ตามไม่ถึง) = ไม่นับ"""
    results = [r for r in results if (pages.get(r["link"]) or {}).get("status") != "skipped"]   # ลิงก์ Google ที่ไปจบที่เว็บขายของ/โซเชียล
    pack, info = build_pack(results, pages)
    stats = {"given": 0, "verified": 0, "llm_failed": False, "dropped": {}}
    parsed = chat_json(SYSTEM, f"Query: {sanitize(q['query'])}\n\n{pack}", f"web evidence {q['query'][:30]}")
    if not isinstance(parsed, dict) or not isinstance(parsed.get("quotes"), list):
        stats["llm_failed"] = True
        return [], stats
    items, used = [], set()

    def drop(reason):
        stats["dropped"][reason] = stats["dropped"].get(reason, 0) + 1

    for g in parsed["quotes"]:
        stats["given"] += 1
        if isinstance(g, dict) and too_long(g.get("text")):
            drop("too_long")
            continue
        hit = locate_quote(g.get("text"), g.get("id"), info) if isinstance(g, dict) else None
        if not hit:
            drop("not_in_results")
            continue
        if hit[1] in used:
            drop("duplicate")
            continue
        rid, quote, basis = hit
        entry = info[rid]
        url = (entry["page"] or {}).get("final_url") or entry["result"]["link"]
        if "google." in urlsplit(url).netloc:
            drop("no_publisher_url")
            continue
        if not on_topic(q["query"], entry):
            drop("off_topic")
            continue
        used.add(quote)
        stats["verified"] += 1
        iso, approx = parse_date(entry["result"].get("date"), today)
        items.append({"query": q["query"], "quote": quote, "basis": basis,
                      "source": entry["result"].get("source") or ms.domain_of(url), "title": entry["result"].get("title"),
                      "url": url, "domain": ms.domain_of(url), "date": iso or (entry["page"] or {}).get("date"),
                      "date_approx": approx, "date_raw": entry["result"].get("date"), "_rid": rid})
        if len(items) >= QUOTES_PER_QUERY:
            break
    return items, stats


def combine(items_by_query, cap=ITEMS_PER_TREND):
    """quote ของทุกคำค้นของเทรนด์ (เรียงตามลำดับคำค้น - คำเจาะจงก่อน) -> ≤cap รายการ: เอาตามลำดับ คละสำนักข่าวก่อน แล้วค่อยเติมให้เต็ม
    (บทความเดียวกันไม่เกิน 2 quote) - คำค้นแรกจึงได้ที่ก่อน คำท้ายๆ ได้ที่เมื่อคำแรกไม่ให้พอ"""
    ordered, seen = [], set()
    for items in items_by_query:
        for it in items:
            if norm(it["quote"]) not in seen:   # คำค้นต่างกันแต่คล้ายกันได้ข่าว/quote เดียวกัน
                seen.add(norm(it["quote"]))
                ordered.append(it)
    out, per_url = [], {}
    for diverse_only in (True, False):
        for it in ordered:
            if len(out) >= cap:
                break
            if any(it is o for o in out) or per_url.get(it["url"], 0) >= 2:
                continue
            if diverse_only and any(o["source"] == it["source"] for o in out):
                continue
            out.append(it)
            per_url[it["url"]] = per_url.get(it["url"], 0) + 1
    return [{k: v for k, v in it.items() if not k.startswith("_")} for it in out]


# ---------------------------------------------------------------------------
# รวม
# ---------------------------------------------------------------------------

def load_inputs(run_dir):
    """(แถวเทรนด์ที่ ⑪ คัด, เดือนของ cache คำค้นกำลังขึ้น) จากผล ①-⑤ ของสาย Search + ผล ⑪"""
    run_dir = Path(run_dir)
    # 🆕 (2026-11-25) รอบเทรนด์ไทย: คำค้น = คำของ concept จากพจนานุกรม (Members) - ไม่มี cache คำค้นกำลังขึ้น (month = None)
    path = stream_path(run_dir)
    stream = json.loads(path.read_text(encoding="utf-8"))
    rows = {t["Trend Name"]: (thai_news_terms(t) if t.get("concept_id") else t) for t in stream.get("trends") or []}
    hf = run_dir / HIGHLIGHTS_FILE
    names = [t["trend"] for t in json.loads(hf.read_text(encoding="utf-8")).get("selected_trends") or []] if hf.exists() else list(rows)
    return [rows[n] for n in names if n in rows], (stream.get("search_meta") or {}).get("month")


# 🆕 (2026-11-25) รอบไทย: คำของ concept ภาษาอังกฤษบางคำกว้างเกินไปสำหรับค้นข่าว ("oil control" ได้ข่าวน้ำมันเวเนซุเอลา)
# -> คำอังกฤษที่ไม่มีคำด้านความงามอยู่แล้ว เติมคำของหมวดสินค้าต่อท้าย (ค้นข่าวอย่างเดียว ไม่แตะคำที่ใช้พยากรณ์)
BEAUTY_WORD = re.compile(r"skin|makeup|make-up|hair|beauty|cosmetic|sunscreen|serum|cream|lip|nail|perfume|fragrance|shampoo|"
                         r"mask|toner|cleanser|foundation|deodorant|tooth|body|eye|face|scalp", re.I)
L2_WORD = {"Skin Care": "skincare", "Colour Cosmetics": "makeup", "Hair Care": "hair", "Sun Care": "sunscreen",
           "Fragrances": "perfume", "Bath and Shower": "body care", "Oral Care": "toothpaste", "Deodorants": "deodorant",
           "Beauty Supplements": "beauty supplement", "Eye Care": "eye"}


def thai_news_terms(row):
    word = L2_WORD.get((row.get("Product Categories") or ["Skin Care"])[0], "beauty")
    terms = [t.strip() for t in str(row.get("Members") or "").split(",") if t.strip()]
    fixed = [f"{t} {word}" if t.isascii() and not t.startswith("#") and not BEAUTY_WORD.search(t) else t for t in terms]
    return {**row, "Members": ", ".join(dict.fromkeys(fixed))}


def stream_path(run_dir):
    """ไฟล์สายที่ใช้: Search ก่อน ไม่มีแล้วค่อยสายไทย - None ถ้าไม่มีทั้งคู่"""
    for name in (SEARCH_STREAM, THAI_STREAM):
        p = Path(run_dir) / STREAM_FILES[name]
        if p.exists():
            return p
    return None


def plan(run_dir, per_trend=QUERIES_PER_TREND):
    """[(เทรนด์, [คำค้นที่ลองได้ตามลำดับ])] + ช่วงวันที่ - ต่อเทรนด์ per_trend คำแรก + คำสำรอง EXTRA_TRIES คำ (ใช้เมื่อคำก่อนหน้าข่าวไม่พอ)
    ไม่เรียกอะไรที่เสียโควตา"""
    rows, month = load_inputs(run_dir)
    stats = rising_stats(month)
    win = search_window(run_date_of(run_dir))
    return [(row, pick_queries(row, stats, per_trend + EXTRA_TRIES)) for row in rows], win


def uncached_count(planned, win, per_trend=QUERIES_PER_TREND):
    """(ต่ำสุด, สูงสุด) ของจำนวน search ที่ต้องจ่ายจริง: ต่ำสุด = ทุกคำแรกผ่าน / สูงสุด = ใช้คำสำรองหมด - ที่มีใน cache แล้วไม่นับ"""
    def paid(qs):
        return sum(not ms._is_cached(search_params(q, "news", win), SEARCH_CACHE) for q in qs)
    return sum(paid(qs[:per_trend]) for _, qs in planned), sum(paid(qs) for _, qs in planned)


def run(run_dir, search, fetch, chat_json, per_trend=QUERIES_PER_TREND, today=None, workers=8, log=print):
    """ค้น -> ดึงหน้า -> เลือก/ตรวจ quote -> dict ผลลัพธ์ (ยังไม่เขียนไฟล์)
    search(params) -> (ผล, เสีย search จริงไหม) | fetch(url) -> หน้า | chat_json(system, user, label) -> dict หรือ None"""
    today = today or date.today()
    planned, win = plan(run_dir, per_trend)
    stats = {"searches_paid": 0, "searches_cached": 0, "queries_rejected": 0, "search_errors": 0}

    def do_search(params):
        res, paid = search(params)
        stats["searches_paid" if paid else "searches_cached"] += 1
        stats["search_errors"] += bool(res.get("error"))
        return res

    per_query = []   # (เทรนด์, คำค้น, ผลค้นหาที่ใช้ได้) เฉพาะคำที่ผ่าน - เรียงตามลำดับคำค้นของเทรนด์
    rejected = {}    # {เทรนด์: [{"query", "results"}]} คำที่ข่าวไม่พอ (ไม่ใช้ แต่เก็บไว้ให้ตรวจย้อนหลัง)
    for row, qs in planned:
        accepted = 0
        for q in qs:
            if accepted >= per_trend:
                break
            rows = usable_results(do_search(search_params(q, "news", win)).get("organic_results"))
            if covers_query(q["query"], rows):
                accepted += 1
                per_query.append((row["Trend Name"], q, rows))
            else:
                stats["queries_rejected"] += 1
                rejected.setdefault(row["Trend Name"], []).append({"query": q["query"], "results": len(rows), "rejected": "too few results about the query"})

    urls = sorted({r["link"] for _, _, rows in per_query for r in rows})
    with ThreadPoolExecutor(workers) as ex:
        pages = dict(zip(urls, ex.map(fetch, urls)))
    stats["pages_ok"] = sum(p.get("status") == "ok" for p in pages.values())
    stats["pages_failed"] = len(pages) - stats["pages_ok"]

    def pick(item):
        name, q, rows = item
        if not rows:
            return name, q, [], {"given": 0, "verified": 0, "llm_failed": False, "dropped": {}}, 0
        found, st = select_items(chat_json, q, rows, pages, today)
        return name, q, found, st, len(rows)

    with ThreadPoolExecutor(4) as ex:
        picked = list(ex.map(pick, per_query))

    trends, given, verified, failed = {}, 0, 0, []
    for row, _ in planned:
        mine = [p for p in picked if p[0] == row["Trend Name"]]
        trends[row["Trend Name"]] = {
            "queries": [{"query": q["query"], "results": n, "quotes_given": st["given"], "quotes_verified": st["verified"],
                         "quotes_dropped": st["dropped"], "llm_failed": st["llm_failed"]} for _, q, _, st, n in mine]
                       + rejected.get(row["Trend Name"], []),
            "items": combine([found for _, _, found, _, _ in mine])}
        given += sum(p[3]["given"] for p in mine)
        verified += sum(p[3]["verified"] for p in mine)
        failed += [q["query"] for _, q, _, st, _ in mine if st["llm_failed"]]
        log(f"  {row['Trend Name'][:42]:42} คำค้นที่ใช้ {len(mine)} | ข้าม {len(rejected.get(row['Trend Name'], []))} | quote ที่ใช้ {len(trends[row['Trend Name']]['items'])}")
    dropped = {}
    for p in picked:
        for reason, n in p[3]["dropped"].items():
            dropped[reason] = dropped.get(reason, 0) + n
    meta = {"generated_at": datetime.now().isoformat(timespec="seconds"), "window": list(win), "queries_per_trend": per_trend,
            **stats, "quotes_given": given, "quotes_verified": verified, "quotes_dropped": dropped, "llm_failed_queries": failed,
            "note": "Citation only: quotes copied from news/web results and checked by code. Not used by the forecast, ranking, matching or grades."}
    return {"meta": meta, "trends": trends}


def main():
    parser = argparse.ArgumentParser(description="หลักฐานจากเว็บ/ข่าวของคำค้นกำลังขึ้น (อ้างอิงอย่างเดียว ไม่กระทบการทำนาย)")
    parser.add_argument("--run", default=os.environ.get("TREND_RUN_ID"), help="ชื่อโฟลเดอร์รอบใน main/output (ไม่ใส่ = TREND_RUN_ID ที่ main.py ตั้งให้)")
    parser.add_argument("--dry-run", action="store_true", help="แค่บอกคำค้นที่เลือก + จำนวน search ที่ต้องจ่ายจริง + โควตาที่เหลือ")
    parser.add_argument("--max-searches", type=int, default=None, help="จำนวน search จริงสูงสุดที่ยอมให้ (นับกรณีใช้คำสำรองหมด - เกิน = หยุดก่อนค้น)")
    parser.add_argument("--queries-per-trend", type=int, default=QUERIES_PER_TREND)
    args = parser.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    if not args.run:
        sys.exit("❌ ไม่รู้ว่าจะทำรอบไหน - ใส่ --run <ชื่อรอบ> (หรือรันผ่าน main.py ที่ตั้ง TREND_RUN_ID ให้)")
    run_dir = ms.OUTPUT_ROOT / args.run
    if stream_path(run_dir) is None:
        print(f"⏭️  ข้าม: ไม่มีผลสาย Search หรือสายไทยใน {run_dir.name} - ขั้นนี้ใช้กับ 2 สายนี้เท่านั้น")
        return
    os.environ.setdefault("TREND_RUN_ID", args.run)    # bootstrap ไม่สร้างโฟลเดอร์ adhoc_ ใหม่
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)
    from trendlab.common.serpapi_keys import POOL
    planned, win = plan(run_dir, args.queries_per_trend)
    low, need = uncached_count(planned, win, args.queries_per_trend)
    left, _ = POOL.refresh_quota()
    print(f"รอบ {run_dir.name}: {len(planned)} เทรนด์ ช่วงข่าว {win[0]} - {win[1]} | ต้องค้นข่าวจริง {low}-{need} ครั้ง (นอกนั้นมีใน cache) | โควตาเหลือ {left}")
    for row, qs in planned:
        print(f"  {row['Trend Name']}: " + " | ".join(("" if i < args.queries_per_trend else "(สำรอง) ") + q["query"] for i, q in enumerate(qs)))
    if args.dry_run:
        return
    if args.max_searches is not None and need > args.max_searches:
        sys.exit(f"❌ อาจต้องค้นถึง {need} ครั้ง เกิน --max-searches {args.max_searches} - หยุดก่อนค้น")
    if left - need < QUOTA_RESERVE:
        sys.exit(f"❌ โควตาเหลือ {left} ค้นเต็มที่แล้วจะเหลือ {left - need} ต่ำกว่าที่ต้องเผื่อให้ ⑦ ({QUOTA_RESERVE}) - หยุดก่อนค้น")

    from trendlab.common.bootstrap import use_bedrock
    from trendlab.streams.search import themes as th
    with use_bedrock() as client:
        result = run(run_dir, lambda params: ms.cached_search(params, POOL, SEARCH_CACHE), cached_article,
                     lambda system, user, label: th._call(client, system, user, 1500, lambda d: d,
                                                          lambda d: isinstance(d, dict) and isinstance(d.get("quotes"), list), label),
                     args.queries_per_trend)
    out = run_dir / OUTPUT_FILE
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    m = result["meta"]
    print(f"\nsearch: จ่ายจริง {m['searches_paid']} | จาก cache {m['searches_cached']} | คำค้นที่ข้าม (ข่าวไม่พอ) {m['queries_rejected']} | error {m['search_errors']}")
    print(f"หน้าเว็บ: ดึงได้ {m['pages_ok']} | ไม่ได้ {m['pages_failed']} | quote ที่ LLM เสนอ {m['quotes_given']} ผ่านตัวตรวจ {m['quotes_verified']} | ตัดทิ้ง {m['quotes_dropped']}")
    if m["llm_failed_queries"]:
        print(f"⚠️ LLM ตอบใช้ไม่ได้ {len(m['llm_failed_queries'])} คำค้น (ไม่มี quote ของคำค้นเหล่านี้): {m['llm_failed_queries']}")
    print(f"✅ {out}")


if __name__ == "__main__":
    main()
