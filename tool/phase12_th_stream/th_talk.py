# -*- coding: utf-8 -*-
"""หน้า "คนไทยกำลังพูดถึงอะไร" ของรอบเทรนด์ไทย (🆕 2026-11-25 เจ้าของงานขอให้กลับมา โดยอิงข้อมูล input ของเรา)

แยกตามหมวดสินค้า L2 (หมวดเดียวกับทั้งเล่มและสินค้า Konvy) - ต่อหมวด นับจากข้อมูลจริงล้วน (ไม่ใช้ LLM):
  การค้นหาไทยที่โตเร็วที่สุด 12 เดือน (concept + %), โพสต์ Lemon8 / แท็ก + วิดีโอ TikTok ที่จับ concept ในหมวดได้ (รอบล่าสุด),
  concept ที่ถูกพูดถึงมากที่สุด, ตัวอย่างหัวข้อโพสต์ Lemon8 จริง (ยอดไลก์สูงสุด), เทรนด์ในรายงานที่อยู่ในหมวดนี้
เขียน phase2_th_talk.json ในโฟลเดอร์รอบ -> ⑯ (report_data) แสดงเป็นการ์ดต่อหมวด
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TOOL_DIR = HERE.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase10_ingest"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from common import th_concepts as tc  # noqa: E402
import ingest  # noqa: E402

TALK_FILE = "phase2_th_talk.json"
PER_PAGE = 6               # 🆕 (2026-11-25) การ์ดต่อหน้า (2 คอลัมน์ x 3 แถว) - สูงสุด 2 หน้า
SUMMARY_SYSTEM = """You summarise what Thai people are searching for and posting about in each beauty product category.
For each category you get counted facts from our own data: the concepts whose Thai Google searches grew fastest (with % over the last
12 months vs the 12 before), the concepts most mentioned in Lemon8 posts and TikTok hashtags/videos (latest round, with counts), and
real Lemon8 post titles. Write 2 short sentences per category in English ("en", under 40 words) and natural Thai ("th"):
what is rising in searches and what people are posting about. Use only the facts; name concepts as given ("concept" in English,
"concept_th" in Thai); quote no post.
Do not add causes, numbers, brands, ingredients or claims that are not in the facts.
Return JSON only: {"categories":[{"l2":"<category>","en":"...","th":"..."}]} with one entry per category."""
MAX_CATEGORIES = 12
TOP = 3
MAX_GROWTH_SHOWN = 1000   # %


def _posts() -> pd.DataFrame:
    """โพสต์ Lemon8 รอบล่าสุด (ทุก feed) + concept ที่จับได้ (กฎโซเชียล)"""
    lem = ingest.load_history(ingest.SOURCE_BY_NAME["lemon8_feed"])
    if lem.empty:
        return pd.DataFrame()
    day = lem["_obs_date"].str[:10]
    lem = lem[day == day.max()].reset_index(drop=True)
    text = lem["title"].fillna("") + " " + lem["text_preview"].fillna("") + " " + lem["hashtags_in_preview"].fillna("")
    hit = tc.match_matrix(text, social=True)
    lem["concepts"] = [list(hit.columns[row]) for row in hit.values]
    lem["likes_n"] = pd.to_numeric(lem["likes"], errors="coerce").fillna(0)
    return lem


def _facts(c: dict) -> dict:
    return {"l2": c["l2"], "fastest_rising_searches": [{"concept": r["en"], "concept_th": r["th"], "growth_pct": r["pct"]} for r in c["rising"]],
            "most_posted": [{"concept": r["en"], "concept_th": r["th"], "mentions": r["n"]} for r in c["talked"]],
            "lemon8_mentions": c["n_lemon8"], "tiktok_mentions": c["n_tiktok"], "post_titles": c["examples"]}


def summary_ok(s: dict, facts: dict) -> bool:
    import re
    if not isinstance(s, dict) or not s.get("en") or not s.get("th"):
        return False
    if len(str(s["en"]).split()) > 55 or len(str(s["th"])) > 320:
        return False
    allowed = {n for n in re.findall(r"\d+", json.dumps(facts, ensure_ascii=False))}
    return all(n in allowed for n in re.findall(r"\d+", str(s["en"]) + " " + str(s["th"])) if len(n) >= 2)


def summarise(cats: list) -> dict:
    """{หมวด: {"en", "th"}} - LLM สรุป 2 ประโยคต่อหมวดจากตัวเลขที่นับได้ ; ตัวเลขต้องอยู่ในข้อมูล ; ไม่ผ่าน/ไม่มี LLM = ไม่มีสรุป"""
    facts = [_facts(c) for c in cats]
    try:
        import th_text
        chat, close = th_text.llm_chat()
    except Exception:  # noqa: BLE001
        return {}
    try:
        res = th_text._cached("talk", {"facts": facts}, lambda: chat(SUMMARY_SYSTEM, json.dumps({"categories": facts}, ensure_ascii=False, indent=1), "talk summary"))
    finally:
        close()
    by = {str(x.get("l2")): x for x in (res or {}).get("categories") or [] if isinstance(x, dict)}
    return {f["l2"]: {"en": by[f["l2"]]["en"].strip(), "th": by[f["l2"]]["th"].strip()}
            for f in facts if f["l2"] in by and summary_ok(by[f["l2"]], f)}


def build(df: pd.DataFrame, shortlist: dict, run_dir: Path) -> dict:
    """df = ตารางทุก concept จาก th_stream.build ; shortlist = {concept_id: (อันดับในรายงาน, ชื่อเทรนด์ EN, ชื่อ TH)}"""
    posts = _posts()
    cats = []
    for l2, g in df.groupby("l2_hint"):
        g = g.copy()
        social = g[["lemon8_posts", "tiktok_tags", "tiktok_videos"]].fillna(0) if "lemon8_posts" in g else pd.DataFrame()
        n_lemon8 = int(social["lemon8_posts"].sum()) if len(social) else 0
        n_tiktok = int(social[["tiktok_tags", "tiktok_videos"]].sum().sum()) if len(social) else 0
        # % มหาศาลจากฐานเกือบศูนย์ (เช่น +5,000%) ไม่ใช่การโตที่อ่านได้ -> ไม่แสดงในรายการ "ค้นหาโตเร็วสุด"
        ok = g["search_growth_12m_pct"].notna() & ~g["thin"] & (g["search_growth_12m_pct"] <= MAX_GROWTH_SHOWN)
        rising = g[ok].sort_values("search_growth_12m_pct", ascending=False).head(TOP)
        talked = (g.assign(_s=social.sum(axis=1)) if len(social) else g.assign(_s=0)).sort_values("_s", ascending=False)
        talked = talked[talked["_s"] > 0].head(TOP)
        ex = []
        if len(posts):
            ids = set(g.index)
            p = posts[posts["concepts"].map(lambda cs: bool(ids & set(cs)))].sort_values("likes_n", ascending=False)
            ex = [str(t).strip()[:90] for t in p["title"].dropna().head(2) if str(t).strip()]
        in_report = sorted([(shortlist[c][0], shortlist[c][1], shortlist[c][2]) for c in g.index if c in shortlist])
        cats.append({
            "l2": l2, "n_concepts": int(len(g)), "n_lemon8": n_lemon8, "n_tiktok": n_tiktok,
            "rising": [{"en": r["name_en"], "th": r["name_th"], "pct": int(r["search_growth_12m_pct"])} for _, r in rising.iterrows()],
            "talked": [{"en": r["name_en"], "th": r["name_th"], "n": int(r["_s"])} for _, r in talked.iterrows()],
            "examples": ex, "in_report": [{"rank": a, "en": b, "th": c} for a, b, c in in_report],
            "_score": n_lemon8 + n_tiktok + 10 * len(in_report)})
    cats = sorted(cats, key=lambda c: (-c["_score"], -c["n_concepts"]))[:MAX_CATEGORIES]
    for i, c in enumerate(cats, 1):
        c["rank"] = i
        c.pop("_score")
    summaries = summarise(cats)
    for c in cats:
        c["summary"] = summaries.get(c["l2"])
    social_days = {}
    for src in ("lemon8_feed", "tiktok_hashtags", "tiktok_videos"):
        h = ingest.load_history(ingest.SOURCE_BY_NAME[src])
        social_days[src] = sorted(h["_obs_date"].str[:10].unique().tolist()) if not h.empty else []
    out = {"categories": cats, "pages": [cats[i:i + PER_PAGE] for i in range(0, len(cats), PER_PAGE)][:2],
           "n_posts": int(len(posts)), "n_concepts": int(len(df)),
           "social_days": social_days, "data_month": df.attrs.get("month")}
    (Path(run_dir) / TALK_FILE).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
