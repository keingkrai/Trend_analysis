# -*- coding: utf-8 -*-
"""
⑯ PDF Report — หน้า "ผู้คนกำลังพูดถึงอะไรบ้าง" ของรอบสาย Search (2026-11-03, เจ้าของงานสั่ง: ให้หน้าบอกหัวข้อที่คนพูดถึง ไม่ใช่แค่นับคำค้นต่อหมวด)
รวมกลุ่มหัวข้อที่ ① จัดไว้ในแต่ละหมวดของ Google ข้ามหมวดเป็น "หัวข้อใหญ่" (เช่น ฟุตบอลโลก 2026 อยู่ใน 6 หมวดที่ Google ใส่ให้) แสดง 12 หัวข้อที่ใหญ่สุด - ทุกหัวข้อ
ไม่มีป้ายโยงความงาม (เจ้าของงานสั่ง)

หลัก "ใช้เฉพาะสิ่งที่คำค้นยืนยัน" (เหมือน trend_talk.py / dive_text.py):
  - LLM เห็นเฉพาะรายการกลุ่ม (ชื่อ / คำอธิบายสั้น / หมวด / จำนวนคำค้น) แล้วตอบแค่ว่ากลุ่มไหนเป็นเรื่องเดียวกัน + ตั้งชื่อหัวข้อ 2 ภาษา
  - จำนวนคำค้น สัดส่วนไทย/ทั่วโลก และคำค้นตัวอย่าง "นับ/เลือกด้วยโค้ด" จากไฟล์ของรอบ - LLM ไม่เขียนตัวเลข ไม่เขียนคำค้น
  - โค้ดตรวจ: กลุ่มที่อ้างต้องมีอยู่จริง ใช้ซ้ำข้ามหัวข้อไม่ได้, ชื่อหัวข้ออังกฤษห้ามมีอักษรไทย / ไทยต้องมี, ตัวเลขในชื่อต้องอยู่ในชื่อ/คำอธิบายของกลุ่มที่ส่งไป
  - LLM ใช้ไม่ได้ (ไม่มีคีย์ / ตอบไม่ผ่านการตรวจ) = ไม่มีหัวข้อ -> เทมเพลตใช้หน้าเดิม (กราฟนับคำค้นต่อหมวด)
cache ที่ไฟล์ภาษาอังกฤษ (report_enrichment.json) คีย์ "topics" - ไม่ import bootstrap (เทสได้ไม่ยิง API)
ข้อมูลนี้คือคำค้นที่กำลังขึ้นบน Google ไม่ใช่บทสนทนา - หน้าบอกฐานข้อมูลไว้เสมอ
"""
import json
from datetime import datetime

from trendlab.common.evidence_gate import norm, numbers_supported, quotes_supported, sanitize
from trendlab.reports.shared.enrich import _clean, input_hash
from trendlab.reports.shared.plain_text import plain_cleanup
from trendlab.reports.trend.report_data import has_thai
from trendlab.reports.trend.search_talk import is_junk_query, theme_pool

PROMPT_VERSION_TOPICS = 4
MIN_THEME_N = 8          # กลุ่มเล็กกว่านี้ไม่ส่งให้ LLM (ไม่พอเป็นหัวข้อ) - ถ้าไม่ได้จัดเข้าหัวข้อก็ไม่นับในหัวข้อเลย
MAX_TOPICS_ASKED = 16    # จำนวนหัวข้อสูงสุดที่รับจาก LLM
MAX_TOPICS_SHOWN = 12    # หัวข้อที่แสดง (ใหญ่สุดตามจำนวนคำค้นไม่ซ้ำ)
MAX_EXAMPLES = 3

SYSTEM_PROMPT_TOPICS = """You group rising Google search topics into the biggest subjects people are looking up. You get a numbered list of
topic groups taken from Google's own categories. Each line: number | Google category | group name | short description | number of searches.
The same real-world subject is often filed under several Google categories (for example one sports event under Sports, Travel and
Reference) - put those groups together. Use ONLY the list; you have no other knowledge for this task.

Return at most 16 subjects, biggest first. For each subject give:
- "topic_en": at most 8 words of plain English naming the subject (an event, a kind of show, a technology, a health concern, a type of
  guide). Name only what the group names say. Do not say why people search, what they feel or want, or whether it matters.
  Name the subject by what the group names in it are about, NOT by the Google category they are filed under (a group about pageants filed
  under Beauty is about pageants). Do not add numbers, places, brands or names that are not in the group names or descriptions.
  Do not use may, might, could or should.
- "topic_th": the same name in plain Thai (everyday words, no jargon).
- "groups": the numbers of the groups that belong to this subject (each number at most once across all subjects).
A subject must be ONE thing people are looking up (a whole sport, a TV genre, a kind of device, a health concern, a financial market) and it
may be broad as long as every group in it is clearly about it. Do NOT put groups together just because they are all guides, how-tos, lists, "best of" items, calendars, or share a year or a
country. Leave generic or mixed groups (names like guides, various, general, tools, information, multilingual searches) out unless
they clearly belong to a specific subject. Prefer fewer, cleaner subjects over mixed ones: every number you list must clearly fit the
subject name. Skip groups that do not clearly share a subject with others unless one group is big enough to be a subject alone.
Return VALID JSON only: {"topics": [{"topic_en": "...", "topic_th": "...", "groups": [1, 2]}]}"""


def build_topic_input(pool):
    """กลุ่มที่ใหญ่พอ (>= MIN_THEME_N) -> [{"i": ลำดับ 1.., "id", "category", "name", "about", "n"}] เรียงจากใหญ่ไปเล็ก (ชุดเดียวกับที่ LLM เห็น)"""
    rows = [t for t in pool["themes"] if t["n"] >= MIN_THEME_N]
    return [{"i": i, "id": t["id"], "category": t["category"], "name": t["name"], "about": (t.get("about") or "")[:110], "n": t["n"]}
            for i, t in enumerate(rows, 1)]


def evidence_text(rows):
    """ข้อความที่ LLM เห็น (ไม่มีเครื่องหมายคำพูดคู่)"""
    lines = [f'{r["i"]} | {r["category"]} | {r["name"]} | {r["about"]} | {r["n"]}' for r in rows]
    return sanitize("TOPIC GROUPS\n" + "\n".join(lines))


def validate_topics(parsed, rows):
    """คำตอบดิบของ LLM -> [{"topic", "topic_th", "ids": [รหัสกลุ่ม]}] ที่ผ่านการตรวจ หรือ [] (ไม่มีหัวข้อที่ใช้ได้)"""
    if not isinstance(parsed, dict) or not isinstance(parsed.get("topics"), list) or not rows:
        return []
    by_i = {r["i"]: r for r in rows}
    ev_norm = norm(evidence_text(rows))
    used, out = set(), []
    for p in parsed["topics"]:
        if not isinstance(p, dict):
            continue
        en = plain_cleanup(_clean(p.get("topic_en")), "en")
        th = plain_cleanup(_clean(p.get("topic_th")), "th")
        if not en or not th or has_thai(en) or not has_thai(th) or len(en.split()) > 12:
            continue
        if not all(numbers_supported(t, ev_norm) and quotes_supported(t, ev_norm) for t in (en, th)):
            continue
        ids = []
        for g in p.get("groups") if isinstance(p.get("groups"), list) else []:
            if isinstance(g, int) and not isinstance(g, bool) and g in by_i and g not in used:
                used.add(g)
                ids.append(by_i[g]["id"])
        if ids:
            out.append({"topic": en, "topic_th": th, "ids": ids})
    return out[:MAX_TOPICS_ASKED]


def _as_raw(stored, rows):
    """ผลที่เก็บใน cache (topic / topic_th / ids ของกลุ่ม) -> รูปเดียวกับคำตอบดิบของ LLM เพื่อตรวจซ้ำด้วย validate_topics (รายการกลุ่มเปลี่ยน = ไม่ตรง = ใช้ไม่ได้)"""
    number = {r["id"]: r["i"] for r in rows}
    topics = (stored or {}).get("topics") if isinstance(stored, dict) else None
    return {"topics": [{"topic_en": p.get("topic"), "topic_th": p.get("topic_th"), "groups": [number[i] for i in p.get("ids") or [] if i in number]}
                       for p in topics or [] if isinstance(p, dict)]}


def _tokens(query):
    return sorted({w for w in str(query or "").lower().split() if len(w) >= 2})


def compute_topics(pool, validated, limit=MAX_TOPICS_SHOWN):
    """หัวข้อที่ตรวจแล้ว + ข้อมูลของรอบ -> ตัวเลขที่โค้ดนับเอง: ([{"rank", "topic", "topic_th", "n" (คำค้นไม่ซ้ำ), "th", "ww", "both", "n_groups", "n_categories",
    "examples"}] เรียงตาม n มาก -> น้อย (ตัดเหลือ limit), สรุป {"n_in_topics", "pct_in_topics", "n_other", "pct_other"})
    ตัวอย่างคำค้น = คำค้นที่ค่าการเติบโตสูงสุดของแต่ละกลุ่มย่อย วนไปทีละกลุ่ม (ใหญ่ -> เล็ก) ให้หลากหลาย ไม่เอาที่อยู่เว็บ"""
    themes = {t["id"]: t for t in pool["themes"]}
    queries = pool["queries"]
    topics = []
    for v in validated:
        members = sorted((themes[i] for i in v["ids"] if i in themes), key=lambda t: (-t["n"], t["id"]))
        if not members:
            continue
        qids = set()
        for t in members:
            qids.update(t["qids"])
        place = {"TH": 0, "WW": 0, "TH,WW": 0}
        for q in qids:
            place[queries[q]["geos"] if queries[q]["geos"] in place else "TH,WW"] += 1
        topics.append({"topic": v["topic"], "topic_th": v["topic_th"], "n": len(qids), "th": place["TH"], "ww": place["WW"], "both": place["TH,WW"],
                       "n_groups": len(members), "n_categories": len({t["category"] for t in members}), "examples": [],
                       "_qids": qids, "_members": members})
    topics.sort(key=lambda t: (-t["n"], t["topic"]))
    topics = topics[:limit]
    taken = set()   # คำค้นเดียวกันอยู่ได้หลายกลุ่ม/หัวข้อ - ตัวอย่างไม่ซ้ำข้ามหัวข้อ
    for t in topics:
        pool_q = [q for q in t["_qids"] if not is_junk_query(queries[q]["query"])]
        df = {}
        for q in pool_q:
            for w in _tokens(queries[q]["query"]):
                df[w] = df.get(w, 0) + 1
        # ตัวอย่าง = คำค้นที่ "ตรงกลาง" ของหัวข้อ (ใช้คำร่วมกับคำค้นอื่นในหัวข้อมากที่สุด) - กลุ่มที่ AI จัดไว้มีคำค้นหลุดอยู่บ้าง คำค้นที่โตสูงสุดมักเป็นตัวหลุด
        score = {q: sum(min(df[w], 25) - 1 for w in _tokens(queries[q]["query"])) / max(len(_tokens(queries[q]["query"])), 1) ** 0.5 for q in pool_q}
        ex = []
        for q in sorted(pool_q, key=lambda q: (-score[q], -queries[q]["value"], q)):
            toks = set(_tokens(queries[q]["query"]))
            # ไม่เอาคำค้นที่เกือบเหมือนตัวอย่างที่เลือกแล้ว (คำร่วม >= 60% - เช่น "... schedule" / "... standings") ให้ตัวอย่างหลากหลาย
            if q in taken or any(len(toks & set(_tokens(queries[e]["query"]))) >= 0.6 * max(len(toks | set(_tokens(queries[e]["query"]))), 1) for e in ex):
                continue
            ex.append(q)
            if len(ex) == MAX_EXAMPLES:
                break
        taken.update(ex)
        t["examples"] = [queries[q]["query"] for q in ex]
    covered = set().union(*(t["_qids"] for t in topics)) if topics else set()
    for rank, t in enumerate(topics, 1):
        t["rank"] = rank
        del t["_qids"], t["_members"]
    total = pool["n_searches"] or 1
    return topics, {"n_in_topics": len(covered), "pct_in_topics": round(len(covered) / total * 100, 1),
                    "n_other": pool["n_other"], "pct_other": round(pool["n_other"] / total * 100, 1)}


def describe_topics(talk, run_dir, cache, llm_call=None, parse=json.loads, refresh=False, log=print):
    """เติม talk["topics"] (และ talk["topics_meta"]) ให้หน้า "ผู้คนกำลังพูดถึงอะไรบ้าง" - ไม่มีหัวข้อที่ผ่านการตรวจ = ไม่ใส่ (เทมเพลตใช้หน้าเดิม)
    cache: cache ภาษาอังกฤษ คีย์ "topics" - คืนสรุปจำนวนต่อแหล่ง"""
    counts = {}
    pool = theme_pool(run_dir) if talk else None
    if not pool:
        return counts
    rows = build_topic_input(pool)
    h = input_hash({"rows": [(r["id"], r["n"], r["about"]) for r in rows], "max": MAX_TOPICS_ASKED}, PROMPT_VERSION_TOPICS)
    store = cache.setdefault("topics", {})
    cached = store if store.get("input_hash") == h else None
    validated = validate_topics(_as_raw(cached.get("output"), rows), rows) if cached else []
    if validated and not refresh:
        counts["llm (cached)"] = 1
    else:
        validated = []
        if llm_call is not None:
            log(f"  รวมหัวข้อข้ามหมวดของหน้า 'ผู้คนกำลังพูดถึงอะไรบ้าง' ด้วย LLM ({len(rows)} กลุ่ม)...")
            err = None
            for _ in range(2):   # ถามซ้ำ 1 ครั้งถ้าคำตอบไม่ผ่านการตรวจ
                try:
                    validated = validate_topics(parse(llm_call(SYSTEM_PROMPT_TOPICS, evidence_text(rows), max_tokens=3000)), rows)
                    if validated:
                        break
                except Exception as e:  # noqa: BLE001 - ขั้นนี้พังต้องไม่ทำให้ทั้งรายงานพัง
                    err = e
            if validated:
                store.clear()
                store.update({"input_hash": h, "output": {"topics": validated}, "created_at": datetime.now().isoformat(timespec="seconds")})
                counts["llm"] = 1
            else:
                why = f"{type(err).__name__}: {str(err)[:120]}" if err else "คำตอบไม่ผ่านการตรวจ"
                log(f"  ⚠️ หน้า 'ผู้คนกำลังพูดถึงอะไรบ้าง': ใช้หน้าเดิม (กราฟนับคำค้น) - {why}")
    if validated:
        talk["topics"], talk["topics_meta"] = compute_topics(pool, validated)
    return counts
