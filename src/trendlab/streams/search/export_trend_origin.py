# -*- coding: utf-8 -*-
"""
Excel ที่มา + รายละเอียดของแต่ละเทรนด์ (🆕 2026-11-17, เจ้าของงานสั่ง) - ไล่เป็นสายต่อเทรนด์ว่าเทรนด์นี้มาจากไหน:
  คำค้นดิบของ Google -> หัวข้อที่ AI จัด -> ความต้องการความงามที่ AI โยง -> ชื่อเทรนด์ + คีย์เวิร์ดที่ AI ตั้ง
  -> ผลพยากรณ์ปี 1-5 -> หลักฐานข่าว -> สินค้าใกล้เทรนด์ที่สุด

อ่านผลที่มีอยู่แล้วของรอบ ไม่เรียก API ไม่คำนวณใหม่ (ตัวเลขเดียวกับรายงาน ⑯):
  phase2_search_stream_result.json     เทรนด์ + หัวข้อต้นทาง + คีย์เวิร์ดที่ AI ตั้ง
  search_stream_work/themes|links/     คำค้นดิบทุกคำของแต่ละหัวข้อ (คำ / พื้นที่ / % ที่ Google รายงาน) + ทางโยง + เหตุผล
  phase2_growth_score_result.json      ผลพยากรณ์ + ดัชนีรายเดือน + ผลรายคีย์เวิร์ด
  phase6_report_context.json           อันดับในรายงาน, % ที่คาด, ข้อความ + สินค้าของเทรนด์ที่มีหน้ารายละเอียด
  phase4_trend_analysis.json / phase3_trend_highlights_result.json / phase4_web_evidence.json   (ไม่บังคับ) ข้อความวิเคราะห์ + ข่าว
  output/_experiments/trend_name_audit_*/trend_name_audit.xlsx   (ไม่บังคับ) ผลตรวจชื่อเทรนด์เทียบคำค้น (ผู้ช่วย AI อ่านเมื่อ 2026-11-12)
เขียน <รอบ>/phase2_trend_origin.xlsx (เฉพาะรอบของสาย Search - รอบเก่า Paper/Social/News ไม่มี search_stream_work)

รัน (จากโฟลเดอร์บนสุดของ repo):
  python -m trendlab.streams.search.export_trend_origin --run <ชื่อรอบ> [--no-audit | --audit <ไฟล์.xlsx>]
"""
import argparse
from trendlab.core import artifacts  # noqa: E402
import json
import math
import os
import re
import sys
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT  # noqa: E402

import pandas as pd

from trendlab.streams.search import themes as th  # noqa: E402  (ใช้ cat_key / PATHS / theme_examples ชุดเดียวกับตอนสร้างเทรนด์ - ไม่เรียก LLM)

STREAM_FILE = artifacts.SEARCH_STREAM
GROWTH_FILE = artifacts.GROWTH_SCORE
CONTEXT_FILE = artifacts.REPORT_CONTEXT
ANALYSIS_FILE = artifacts.TREND_ANALYSIS
HIGHLIGHTS_FILE = artifacts.HIGHLIGHTS
WEB_FILE = artifacts.WEB_EVIDENCE
WORK_DIR = "search_stream_work"
OUTPUT_FILE = artifacts.TREND_ORIGIN_XLSX

SHEET_README, SHEET_SUMMARY, SHEET_THEMES, SHEET_QUERIES = "อ่านก่อน", "สรุปรายเทรนด์", "หัวข้อต้นทาง", "คำค้นดิบ"
SHEET_KEYWORDS, SHEET_FORECAST, SHEET_MONTHLY = "คีย์เวิร์ดที่ใช้พยากรณ์", "พยากรณ์ปี 1-5", "ดัชนีรายเดือน"
SHEET_TEXT, SHEET_NEWS, SHEET_PRODUCTS, SHEET_AUDIT = "คำอธิบายเทรนด์", "หลักฐานข่าว", "สินค้าใกล้เทรนด์", "ตรวจชื่อเทรนด์ (AI)"

PLACE_TH = {"TH": "ไทย", "WW": "ทั่วโลก"}
MAX_CELL_CHARS = 32000
HEADER_FILL, HEADER_FONT, EVIDENCE_FILL = "1F3A5F", "FFFFFF", "FFF2B3"
VERDICT_FILL = {"ok": "D4E9A6", "mid": "FFE29A", "bad": "F4B6B0"}


# ---------------------------------------------------------------------------
# ตัวช่วยเล็กๆ
# ---------------------------------------------------------------------------
def _at(values, i):
    """ค่าที่ตำแหน่ง i ของ list (ปี 1..5 = 0..4) - None ถ้าไม่มี"""
    return values[i] if isinstance(values, list) and len(values) > i else None


def _r(v, n=1):
    return round(v, n) if isinstance(v, (int, float)) and not isinstance(v, bool) else v


def _join(values, sep="; "):
    return sep.join(str(v) for v in (values or []) if v not in (None, ""))


def _norm(s):
    """เทียบข้อความคำค้นโดยไม่สนช่องว่าง/ตัวพิมพ์ (Google แบ่งคำไทยด้วยช่องว่าง, AI ยกหลักฐานมาทั้งแบบมี/ไม่มีช่องว่าง)"""
    return re.sub(r"\s+", "", str(s or "")).lower()


def _read(run_dir, name, required=False):
    p = Path(run_dir) / name
    if not p.exists():
        if required:
            raise SystemExit(f"❌ ไม่พบ {name} ใน {Path(run_dir).name} - ไฟล์นี้ใช้ได้เฉพาะรอบของสาย Search ที่รัน ①-⑦ และสร้างรายงาน ⑯ แล้ว")
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _verdict_kind(text):
    """สีของคำตัดสิน: ตรง (ไม่รวม 'ไม่ตรง'/'ตรงบางส่วน'/'ตรงแต่กว้าง') = ok · ไม่ตรง = bad · อื่นๆ = mid"""
    t = str(text or "").strip()
    if t == "ตรง":
        return "ok"
    if t.startswith("ไม่ตรง"):
        return "bad"
    return "mid" if t else None


# ---------------------------------------------------------------------------
# หัวข้อต้นทาง + คำค้นดิบของแต่ละเทรนด์ (สร้างใหม่จากไฟล์งานกลางทาง ด้วยกฎเดียวกับตอนสร้างเทรนด์)
# ---------------------------------------------------------------------------
def collect_themes(run_dir, stream_trends):
    """{ชื่อเทรนด์: [หัวข้อ ...]} - หัวข้อ = {category, theme, theme_th, about, path, cats, need, reason, evidence, queries}
    queries = คำค้นทุกคำของหัวข้อ เรียงตามที่ Google รายงานว่าขึ้นมากสุดก่อน (th.theme_examples)"""
    work = Path(run_dir) / WORK_DIR
    cache = {}

    def load(kind, cat):
        key = (kind, cat)
        if key not in cache:
            f = work / kind / f"{th.cat_key(cat)}.json"
            if not f.exists():
                raise SystemExit(f"❌ ไม่พบ {WORK_DIR}/{kind}/{f.name} - ต้องมีโฟลเดอร์งานกลางทางของสาย Search ของรอบนี้")
            cache[key] = json.loads(f.read_text(encoding="utf-8"))
        return cache[key]

    out, warnings = {}, []
    for t in stream_trends:
        rows = []
        for s in t.get("Source Themes") or []:
            grouped = load("themes", s["category"])
            found = [x for x in grouped["themes"] if x.get("name") == s["theme"]]
            if len(found) != 1:
                warnings.append(f"{t['Trend Name']}: หัวข้อ '{s['theme']}' ({s['category']}) พบ {len(found)} หัวข้อในไฟล์งาน")
                continue
            theme = found[0]
            link = next((x for x in load("links", s["category"]) if x.get("theme") == s["theme"]), {})
            rows.append({
                "category": s["category"], "theme": s["theme"], "theme_th": theme.get("name_th", ""), "about": theme.get("about", ""),
                "path": link.get("path"), "cats": link.get("cats") or [], "need": s.get("need") or link.get("need") or "",
                "reason": link.get("reason") or "", "evidence": list(dict.fromkeys((s.get("evidence") or []) + (link.get("evidence") or []))),
                "queries": th.theme_examples(grouped, theme)})
        out[t["Trend Name"]] = rows
        n_found, n_size = sum(len(r["queries"]) for r in rows), t.get("Cluster Size")
        if n_size is not None and n_found != n_size:
            warnings.append(f"{t['Trend Name']}: สร้างคำค้นขึ้นใหม่ได้ {n_found} คำ แต่ผลของรอบบันทึกขนาดกลุ่มไว้ {n_size}")
    return out, warnings


def _is_evidence(q, evidence):
    keys = {_norm(e) for e in evidence}
    return _norm(q.get("query")) in keys or _norm(q.get("query_norm")) in keys


def theme_stats(theme):
    qs = theme["queries"]
    places = [set(str(q.get("geos") or "").split(",")) for q in qs]
    return {"n": len(qs), "th": sum("TH" in p for p in places), "ww": sum("WW" in p for p in places),
            "breakout": sum(q.get("value") == "Breakout" for q in qs),
            "evidence": sum(_is_evidence(q, theme["evidence"]) for q in qs)}


def _place_text(geos):
    return ", ".join(PLACE_TH.get(g, g) for g in str(geos or "").split(",") if g)


# ---------------------------------------------------------------------------
# ผลตรวจชื่อเทรนด์ (ไม่บังคับ)
# ---------------------------------------------------------------------------
def find_audit(output_root, run_id):
    """ไฟล์ตรวจชื่อเทรนด์ของรอบนี้ (ดูจากบรรทัดแรกของชีต 'วิธีอ่าน' ที่ต้องมี run id) - ไม่พบ = None"""
    for f in sorted(Path(output_root).glob("_experiments/trend_name_audit_*/trend_name_audit.xlsx")):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(f, read_only=True)
            first = next(wb["วิธีอ่าน"].iter_rows(values_only=True), (None,))[0]
            wb.close()
        except Exception:
            continue
        if run_id and run_id in str(first or ""):
            return f
    return None


def read_audit(path):
    """{ชื่อเทรนด์: {verdict, reason, proposal}} + วันที่/หมายเหตุจากชีต 'วิธีอ่าน'"""
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True)
    rows = list(wb.worksheets[0].iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    col = {h: head.index(h) for h in ("เทรนด์", "คำตัดสิน", "เหตุผล", "ข้อเสนอ")}
    data = {r[col["เทรนด์"]]: {"verdict": r[col["คำตัดสิน"]], "reason": r[col["เหตุผล"]], "proposal": r[col["ข้อเสนอ"]]}
            for r in rows[1:] if r[col["เทรนด์"]]}
    first = next(wb["วิธีอ่าน"].iter_rows(values_only=True), (None,))[0]
    wb.close()
    return data, str(first or "")


# ---------------------------------------------------------------------------
# ตาราง
# ---------------------------------------------------------------------------
def summary_rows(order, ctx_by, g_by, themes, audit):
    rows = []
    for t in order:
        name = t["Trend Name"]
        g, c = g_by.get(name) or {}, ctx_by.get(name) or {}
        ths = themes[name]
        stats = [theme_stats(x) for x in ths]
        paths = [th.PATHS[i][0] for i in t.get("Link Path Ids") or [] if i in th.PATHS]
        kw = (t.get("_keywords") or [{}])[0]
        row = {
            "อันดับในรายงาน (ปี 3)": g.get("rank"), "อันดับระยะยาว (ปี 5)": g.get("long_rank"), "รหัสต้นน้ำ": t.get("Cluster ID"),
            "เทรนด์": name,
            "เหนือเส้นตลาดปี 3": "ใช่" if g.get("above_line") else "ไม่",
            "มีหน้ารายละเอียดในรายงาน ⑯": "ใช่" if g.get("detail_rank") else "ไม่",
            "ทางโยงสู่ความงาม": _join(paths, " / "),
            "หมวดสินค้าที่ AI โยง": _join(t.get("Product Categories")),
            "หมวดของ Google ต้นทาง": _join(dict.fromkeys(x["category"] for x in ths)),
            "หัวข้อต้นทาง (หัวข้อ)": len(ths),
            "คำค้นต้นทาง (คำ)": sum(s["n"] for s in stats),
            "ในนั้นขึ้นที่ไทย (คำ)": sum(s["th"] for s in stats), "ในนั้นขึ้นทั่วโลก (คำ)": sum(s["ww"] for s in stats),
            "ในนั้นเป็น Breakout (คำ)": sum(s["breakout"] for s in stats),
            "คำค้นที่ AI ยกเป็นหลักฐาน (คำ)": sum(s["evidence"] for s in stats),
            "ความต้องการความงามที่ AI ตั้ง": _join(dict.fromkeys(x["need"] for x in ths if x["need"]), " / "),
            "คีย์เวิร์ดที่ใช้พยากรณ์": kw.get("Search_Keywords", ""), "คำสินค้าที่ AI ตั้ง": kw.get("Product_Search_Keywords", ""),
            "โต 12 เดือนที่ผ่านมา (%)": g.get("past_growth_pct"),
            "คาดโตสะสมปี 1 (%)": _at(g.get("expected_pct"), 0), "คาดโตสะสมปี 3 (%)": _at(g.get("expected_pct"), 2),
            "คาดโตสะสมปี 5 (%)": _at(g.get("expected_pct"), 4),
            "คะแนนปี 3 (0-1)": _at(g.get("scores"), 2), "คะแนนปี 5 (0-1)": _at(g.get("scores"), 4),
            "หมวดสินค้าหลักที่เทียบ (L2)": (c.get("l2") or {}).get("category") or (c.get("category_agreement") or {}).get("category"),
            "สินค้าที่ใกล้พอ": ("ไม่มีสินค้าที่ใกล้พอ" if c.get("no_close_product") else "มี") if c else "",
        }
        if audit is not None:
            row["คำตัดสินชื่อเทรนด์ (AI ตรวจ)"] = (audit.get(name) or {}).get("verdict")
        rows.append(row)
    return rows


def theme_rows(order, g_by, themes):
    rows = []
    for t in order:
        name = t["Trend Name"]
        rank = (g_by.get(name) or {}).get("rank")
        for x in themes[name]:
            s = theme_stats(x)
            rows.append({
                "อันดับในรายงาน (ปี 3)": rank, "รหัสต้นน้ำ": t.get("Cluster ID"), "เทรนด์": name,
                "หมวดของ Google": x["category"], "หัวข้อ (EN)": x["theme"], "หัวข้อ (TH)": x["theme_th"], "หัวข้อนี้คืออะไร": x["about"],
                "ทางโยงสู่ความงาม": th.PATHS[x["path"]][0] if x["path"] in th.PATHS else "", "หมวดสินค้าที่ AI โยง": _join(x["cats"]),
                "ความต้องการที่ AI ตั้ง": x["need"], "เหตุผลที่ AI โยง": x["reason"],
                "คำค้นในหัวข้อ (คำ)": s["n"], "ขึ้นที่ไทย (คำ)": s["th"], "ขึ้นทั่วโลก (คำ)": s["ww"], "Breakout (คำ)": s["breakout"],
                "คำค้นที่ AI ยกเป็นหลักฐาน": " | ".join(x["evidence"])})
    return rows


def query_rows(order, g_by, themes):
    rows = []
    for t in order:
        name = t["Trend Name"]
        rank = (g_by.get(name) or {}).get("rank")
        for x in themes[name]:
            for q in x["queries"]:
                breakout = q.get("value") == "Breakout"
                rows.append({
                    "อันดับในรายงาน (ปี 3)": rank, "รหัสต้นน้ำ": t.get("Cluster ID"), "เทรนด์": name,
                    "หมวดของ Google": x["category"], "หัวข้อ": x["theme"], "คำค้น": q.get("query_norm") or q.get("query"),
                    "พื้นที่": _place_text(q.get("geos")), "Google รายงานว่าขึ้น": q.get("value"),
                    "% ที่เพิ่ม (ตัวเลข)": None if breakout else q.get("max_value"),
                    "AI ยกเป็นหลักฐาน": "ใช่" if _is_evidence(q, x["evidence"]) else ""})
    return rows


def keyword_rows(order, g_by, growth_kw, stream_kw):
    rows = []
    for t in order:
        name = t["Trend Name"]
        asked = [k.strip() for k in str((stream_kw.get(name) or {}).get("Search_Keywords", "")).split(",") if k.strip()]
        scored = {k["keyword"]: k for k in growth_kw if k.get("cluster_name") == name}
        for kw in list(dict.fromkeys(asked + list(scored))):
            k = scored.get(kw) or {}
            rows.append({
                "อันดับในรายงาน (ปี 3)": (g_by.get(name) or {}).get("rank"), "รหัสต้นน้ำ": t.get("Cluster ID"), "เทรนด์": name, "คีย์เวิร์ด": kw,
                "ใช้ให้คะแนน": "ใช่" if k and not k.get("thin") else "ไม่", "ข้อมูลน้อยเกินไป": ("ใช่" if k.get("thin") else "ไม่") if k else "",
                "ดัชนีเฉลี่ย 12 เดือนล่าสุด": _r(k.get("last12_mean"), 1), "ดัชนีเฉลี่ย 12 เดือนก่อนหน้านั้น": _r(k.get("prev12_mean"), 1),
                "ดัชนีเฉลี่ย 6 เดือนล่าสุด": _r(k.get("recent_mean"), 1), "ดัชนีเฉลี่ย 6 เดือนช่วงเดียวกันปีก่อน": _r(k.get("year_ago_mean"), 1),
                **{f"คาดปี {y} (%)": _r(100 * math.expm1(k[f"pred_y{y}"])) if isinstance(k.get(f"pred_y{y}"), (int, float)) else None for y in range(1, 6)},
                "คะแนนปี 3 (0-1)": _r(k.get("score_y3"), 4), "คะแนนปี 5 (0-1)": _r(k.get("score_y5"), 4)})
    return rows


def forecast_rows(order, g_by, cl_by):
    rows = []
    for t in order:
        name = t["Trend Name"]
        g, cl = g_by.get(name) or {}, cl_by.get(name) or {}
        f = cl.get("forecast") or {}
        base, months = f.get("base"), (f.get("monthly") or {}).get("months") or []
        for y in range(1, 6):
            lo, hi = _at(f.get("low"), y - 1), _at(f.get("high"), y - 1)
            rows.append({
                "อันดับในรายงาน (ปี 3)": g.get("rank"), "รหัสต้นน้ำ": t.get("Cluster ID"), "เทรนด์": name, "ปีที่": y,
                "ช่วงเดือนที่พยากรณ์": f"{_at(months, (y - 1) * 12)} ถึง {_at(months, y * 12 - 1)}" if len(months) >= y * 12 else "",
                "คาดโตสะสมเทียบ 12 เดือนล่าสุด (%)": _at(g.get("expected_pct"), y - 1) if g.get("expected_pct") else _at(f.get("change_pct"), y - 1),
                "ช่วง 80% ต่ำสุด (%)": _r(100 * ((lo + 1) / (base + 1) - 1)) if base is not None and lo is not None else None,
                "ช่วง 80% สูงสุด (%)": _r(100 * ((hi + 1) / (base + 1) - 1)) if base is not None and hi is not None else None,
                "คาดโตเฉลี่ยต่อปี (%)": _r(_at(g.get("cagr_pct"), y - 1)),
                "ดัชนีเฉลี่ยที่คาด": _at(f.get("levels"), y - 1),
                "คะแนน (0-1)": cl.get(f"score_y{y}"), "ระดับ (1-4)": cl.get(f"grade_y{y}")})
    return rows


def monthly_frame(order, g_by, cl_by):
    """แถว = เดือน (ย้อนหลังจริง แล้วตามด้วยที่พยากรณ์), คอลัมน์ = เทรนด์ - ไว้ทำกราฟ"""
    cols, data, kind = {}, {}, {}
    for t in order:
        name = t["Trend Name"]
        cl = cl_by.get(name) or {}
        label = f"{(g_by.get(name) or {}).get('rank', '')}. {name}"
        cols[name] = label
        for part, src in (("จริง", cl.get("history") or {}), ("พยากรณ์", (cl.get("forecast") or {}).get("monthly") or {})):
            for m, v in zip(src.get("months") or [], src.get("values") or []):
                data.setdefault(m, {})[label] = v
                kind.setdefault(m, part)
    months = sorted(data)
    frame = pd.DataFrame([{"เดือน": m, "ช่วง": kind[m], **{c: data[m].get(c) for c in cols.values()}} for m in months])
    return frame


def text_rows(order, g_by, ctx_by, analysis_by, profile_by):
    rows = []
    for t in order:
        name = t["Trend Name"]
        c, a, p = ctx_by.get(name) or {}, analysis_by.get(name) or {}, profile_by.get(name) or {}
        text_th = c.get("text_th") or {}
        rows.append({
            "อันดับในรายงาน (ปี 3)": (g_by.get(name) or {}).get("rank"), "รหัสต้นน้ำ": t.get("Cluster ID"), "เทรนด์": name,
            "กลุ่มเป้าหมาย (AI สรุปจากคำค้น)": t.get("Target"), "ประโยชน์หลักที่ AI สรุป": t.get("Key Benefits"),
            "ส่วนผสมที่คำค้นระบุ": t.get("Key Ingredients"),
            "สรุปจากคำค้น (EN)": t.get("Outlook"), "สรุปจากคำค้น (TH)": t.get("Analysis (Thai)"),
            "ขั้นของเทรนด์": a.get("trend_stage"), "ตัวขับเคลื่อน": a.get("primary_driver"),
            "สัญญาณเจตนาของผู้บริโภค": a.get("consumer_intent_signal"), "คำค้นที่ใช้ยืนยันสัญญาณ": _join(a.get("intent_evidence"), " | "),
            "หัวข้อในรายงาน (TH)": text_th.get("headline"), "คำอธิบายในรายงาน (TH)": text_th.get("trend"),
            "ข้อสังเกตในรายงาน (TH)": text_th.get("insight"),
            "สิ่งที่คนมองหา (attribute)": p.get("attribute"), "ผลเชิงการใช้งาน": p.get("functional_consequence"),
            "งานที่คนต้องการให้สินค้าทำ": p.get("job_to_be_done"), "จุดต่างที่คนมองหา": p.get("point_of_difference")})
    return rows


def news_rows(order, g_by, web):
    rows = []
    for t in order:
        name = t["Trend Name"]
        for it in ((web or {}).get("trends", {}).get(name) or {}).get("items") or []:
            rows.append({
                "อันดับในรายงาน (ปี 3)": (g_by.get(name) or {}).get("rank"), "เทรนด์": name, "ค้นด้วยคำว่า": it.get("query"),
                "ประโยคที่คัดจากข่าว": it.get("quote"), "แหล่ง": it.get("source"), "ชื่อบทความ": it.get("title"),
                "วันที่": it.get("date"), "ลิงก์": it.get("url")})
    return rows


def product_rows(order, g_by, ctx_by):
    rows = []
    for t in order:
        name = t["Trend Name"]
        for i, p in enumerate((ctx_by.get(name) or {}).get("products") or [], start=1):
            rows.append({
                "อันดับในรายงาน (ปี 3)": (g_by.get(name) or {}).get("rank"), "เทรนด์": name, "ลำดับสินค้า": i,
                "สินค้า": p.get("name_full") or p.get("name"), "แบรนด์": p.get("brand"), "ร้าน": p.get("store"), "หมวด (L2)": p.get("category"),
                "คะแนนความใกล้เคียง": p.get("similarity"), "ราคา (฿)": p.get("price_thb"), "ขนาด": p.get("size"),
                "฿ ต่อหน่วย": _r(p.get("unit_price"), 2), "หน่วย": p.get("unit_label"), "เหตุผลที่ใกล้เทรนด์": p.get("reason"),
                "ลิงก์สินค้า": p.get("product_url")})
    return rows


def audit_rows(order, g_by, audit):
    rows = []
    for t in order:
        a = audit.get(t["Trend Name"]) or {}
        rows.append({"อันดับในรายงาน (ปี 3)": (g_by.get(t["Trend Name"]) or {}).get("rank"), "รหัสต้นน้ำ": t.get("Cluster ID"),
                     "เทรนด์": t["Trend Name"], "คำตัดสิน": a.get("verdict"), "เหตุผล": a.get("reason"), "ข้อเสนอ (ผู้ช่วย AI)": a.get("proposal")})
    return rows


def notes_rows(meta, search_meta, growth_method, ctx_meta, n_detail, audit_note, sheets):
    floors = (growth_method or {}).get("grade_floors") or [0.8, 0.5, 0.2]
    places = ", ".join(f"{g} = {PLACE_TH.get(g, g)}" for g in (search_meta or {}).get("places") or [])
    rows = [
        ("ไฟล์นี้คืออะไร", "ไล่ที่มาของแต่ละเทรนด์ในรายงานรอบนี้ตั้งแต่คำค้นดิบของ Google จนถึงผลพยากรณ์ อ่านจากผลที่มีอยู่แล้วของรอบ ไม่คำนวณใหม่และไม่เรียก AI เพิ่ม"),
        ("รอบ", ctx_meta.get("run_id")), ("หัวข้อ", ctx_meta.get("topic")), ("ข้อมูลการค้นหาถึง", ctx_meta.get("data_as_of")),
        ("พื้นที่ที่ดึงคำค้น", places),
        ("ขนาดของสาย Search", f"คำค้นที่กำลังขึ้น {search_meta.get('n_queries', 0):,} คำ ใน {search_meta.get('n_categories')} หมวดของ Google "
                              f"({search_meta.get('n_lists')} รายการหมวด x พื้นที่, 12 เดือนล่าสุด) -> {search_meta.get('n_themes')} หัวข้อ "
                              f"-> โยงสู่ความงามได้ {search_meta.get('n_linked')} หัวข้อ -> {search_meta.get('n_trends')} เทรนด์"),
        ("เทรนด์ในไฟล์", f"ทั้ง {search_meta.get('n_trends')} เทรนด์ที่ระบบสร้างได้ (รายงาน ⑯ มีหน้ารายละเอียดเฉพาะ {n_detail} เทรนด์ที่เหนือเส้นตลาดและมีสินค้าที่ใกล้พอ "
                           "ชีตข้อความ ข่าว และสินค้าจึงมีข้อมูลเฉพาะเทรนด์เหล่านั้น)"),
        ("สายของข้อมูล (ซ้ายไปขวา)", "ขั้น 1 คำค้นดิบ -> ขั้น 2 หัวข้อ -> ขั้น 3 ความต้องการความงาม -> ขั้น 4 ชื่อเทรนด์ + คีย์เวิร์ด -> ขั้น 5 พยากรณ์ -> ขั้น 6 ข่าวและสินค้า"),
        ("ขั้น 1 คำค้นดิบ", f"คำค้นที่ Google Trends ระบุว่ากำลังขึ้นเร็วในแต่ละหมวดของ Google ทั้งไทยและทั่วโลก -> ชีต '{SHEET_QUERIES}' "
                            "(แถวที่ AI ยกเป็นหลักฐานไฮไลต์สีเหลือง) · 'Google รายงานว่าขึ้น' คือเปอร์เซ็นต์ที่ Google ให้มา, Breakout = มากกว่า +5,000%"),
        ("ขั้น 2 หัวข้อ", f"AI (GLM-5) รวมคำค้นของแต่ละหมวดเป็นหัวข้อ -> ชีต '{SHEET_THEMES}' (หัวข้อที่โยงสู่ความงามได้เท่านั้นที่มาถึงเทรนด์)"),
        ("ขั้น 3 ความต้องการความงาม", "AI เลือกทางโยง 1 ใน 7 ทาง + หมวดสินค้า + เหตุผล + คำค้นตัวอย่าง 1-3 คำที่ 'แสดงว่าโยงได้' (หลักฐาน) · "
                                      "ทางโยง 'ความงามตรงๆ' = คำค้นพูดถึงความงามโดยตรง · ทางอื่น (สภาพแวดล้อม, ร่างกายและสุขภาพ, โอกาสและเทศกาล, กิจกรรมและไลฟ์สไตล์ ...) = AI อนุมานจากเรื่องอื่น"),
        ("ขั้น 4 ชื่อเทรนด์ + คีย์เวิร์ด", f"AI รวมหัวข้อที่เป็นความต้องการเดียวกัน ตั้งชื่อเทรนด์ และตั้งคีย์เวิร์ดฝั่งความงาม 3-6 คำ -> ชีต '{SHEET_KEYWORDS}' และ '{SHEET_TEXT}'"),
        ("ขั้น 5 พยากรณ์", f"ดึงดัชนี Google Trends ย้อนหลังของ 'คีย์เวิร์ดที่ AI ตั้ง' แล้วให้โมเดลพยากรณ์ 5 ปี -> ชีต '{SHEET_FORECAST}' และ '{SHEET_MONTHLY}'"),
        ("ขั้น 6 ข่าวและสินค้า", f"หลักฐานข่าวไว้อ้างอิงอย่างเดียว (ไม่ได้ใช้ในการพยากรณ์ จัดอันดับ หรือจับคู่สินค้า) -> ชีต '{SHEET_NEWS}' · "
                                 f"สินค้าตลาดที่ใกล้เทรนด์ที่สุด -> ชีต '{SHEET_PRODUCTS}' (ภาพเต็มของสินค้าและหมวด L2 ดู {artifacts.TREND_CATEGORIES_XLSX})"),
        ("ข้อควรระวัง 1: พยากรณ์วัดจากอะไร", "ผลพยากรณ์วัดจากคีย์เวิร์ดที่ AI ตั้งในขั้น 4 ไม่ได้วัดจากคำค้นดิบในขั้น 1 โดยตรง "
                                               "ถ้าคำค้นดิบไม่ได้พูดเรื่องความงาม (เช่น ฟุตบอล มาราธอน ตารางเที่ยวบิน) ความต้องการความงามที่ได้มาจากการอนุมานของ AI"),
        ("ข้อควรระวัง 2: ขนาดของหลักฐาน", "บางเทรนด์มีหลักฐานแค่ 1-3 คำค้นจากหัวข้อเดียว ดูคอลัมน์ 'คำค้นที่ AI ยกเป็นหลักฐาน' และ 'หัวข้อต้นทาง' ในชีตสรุป"),
        ("ข้อควรระวัง 3: ความแม่นยำ", "ตัวเลขการเติบโตเป็นผลทำนายจากโมเดล ยังไม่เคยตรวจกับยอดขายจริง ควรอ่านเป็นทิศทางและอันดับ ปีไกลๆ ไม่แน่นอนกว่าปี 1-3"),
        ("อันดับในรายงาน (ปี 3)", "เรียงตามคะแนนการเติบโตปี 3 (ระยะสั้น) ตรงกับรายงาน ⑯ · 'อันดับระยะยาว' เรียงตามปี 5"),
        ("รหัสต้นน้ำ", f"S1-S15 = ลำดับที่ AI สร้างเทรนด์ ตรงกับคอลัมน์ rank ของ {artifacts.SEARCH_CANDIDATES}"),
        ("คะแนน (0-1)", "percentile ของการเติบโตที่คาดของเทรนด์ เทียบการเติบโตที่โมเดลทายของคีย์เวิร์ดทั้งหมดในรอบนี้ - 0.5 = ค่ากลางของตลาด (เส้นตลาด)"),
        ("ระดับ (1-4)", f"จากคะแนน: 4 = เร็วกว่าตลาดมาก (ตั้งแต่ {floors[0]}) · 3 = เร็วกว่าตลาด ({floors[1]}-{floors[0]}) · "
                        f"2 = ช้ากว่าตลาด ({floors[2]}-{floors[1]}) · 1 = ช้ากว่าตลาดมาก (ต่ำกว่า {floors[2]})"),
        ("คาดปี n (%) ของคีย์เวิร์ด", "การเติบโตที่โมเดลทายของคีย์เวิร์ดนั้นในปีที่ n เทียบค่าเฉลี่ย 12 เดือนล่าสุด (แปลงจากค่า log ที่โมเดลให้) · "
                                     "ตัวเลขของเทรนด์คำนวณจากระดับดัชนีเฉลี่ยของคีย์เวิร์ดที่ข้อมูลพอ จึงไม่เท่ากับค่าเฉลี่ยของ % รายคำ · 'ใช้ให้คะแนน = ไม่' คือคำที่ข้อมูลน้อยเกินไป"),
        ("ขึ้นที่ไทย / ขึ้นทั่วโลก", "คำค้นที่ขึ้นทั้งสองที่ถูกนับทั้งสองคอลัมน์ ผลรวมสองคอลัมน์จึงอาจมากกว่าจำนวนคำค้นทั้งหมด"),
        ("คาดโตสะสม", "การเติบโตที่คาดของดัชนีการค้นหาเฉลี่ยในปีนั้น เทียบกับเฉลี่ย 12 เดือนล่าสุด (สะสม)"),
        ("ช่วง 80%", "ช่วงความไม่แน่นอนระดับ 80% ที่ปรับเทียบจากการทดสอบย้อนหลัง คำนวณเป็น % เทียบกับเฉลี่ย 12 เดือนล่าสุดเช่นเดียวกัน"),
        ("ดัชนีรายเดือน", "ค่าเฉลี่ยของดัชนี Google Trends (0-100) ของคีย์เวิร์ดในเทรนด์ · ช่วง 'จริง' = ข้อมูลย้อนหลัง, 'พยากรณ์' = ที่โมเดลคาด"),
    ]
    if audit_note:
        rows.append((f"ชีต '{SHEET_AUDIT}'", f"{audit_note} - เป็นการอ่านของผู้ช่วย AI เทียบคำค้นกับชื่อเทรนด์ ไม่ได้ผ่านคนตรวจ ใช้ประกอบการพิจารณา ไม่ใช่ผลของไปป์ไลน์ "
                                              "(สร้างไฟล์นี้โดยใส่ --no-audit เพื่อตัดชีตและคอลัมน์นี้ออก)"))
    rows.append(("ชีตในไฟล์", " · ".join(sheets)))
    return rows


# ---------------------------------------------------------------------------
# เขียน Excel
# ---------------------------------------------------------------------------
def _clean(frame):
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

    def fix(v):
        return ILLEGAL_CHARACTERS_RE.sub("", v)[:MAX_CELL_CHARS] if isinstance(v, str) else v
    return frame.apply(lambda col: col.map(fix) if col.dtype == object else col)


WRAP = {"หัวข้อนี้คืออะไร", "เหตุผลที่ AI โยง", "คำค้นที่ AI ยกเป็นหลักฐาน", "ความต้องการความงามที่ AI ตั้ง", "คีย์เวิร์ดที่ใช้พยากรณ์",
        "คำสินค้าที่ AI ตั้ง", "หมวดสินค้าที่ AI โยง", "หมวดของ Google ต้นทาง", "ทางโยงสู่ความงาม", "ค่า", "เหตุผล", "ข้อเสนอ (ผู้ช่วย AI)",
        "ประโยคที่คัดจากข่าว", "ชื่อบทความ", "เหตุผลที่ใกล้เทรนด์", "สินค้า", "เทรนด์"}
WIDTH = {"อันดับในรายงาน (ปี 3)": 12, "อันดับระยะยาว (ปี 5)": 12, "รหัสต้นน้ำ": 9, "หัวข้อนี้คืออะไร": 45, "เหตุผลที่ AI โยง": 50, "คำค้นที่ AI ยกเป็นหลักฐาน": 50, "ความต้องการความงามที่ AI ตั้ง": 40,
         "คีย์เวิร์ดที่ใช้พยากรณ์": 36, "คำสินค้าที่ AI ตั้ง": 36, "ค่า": 110, "เหตุผล": 70, "ข้อเสนอ (ผู้ช่วย AI)": 30,
         "ประโยคที่คัดจากข่าว": 60, "ชื่อบทความ": 40, "เหตุผลที่ใกล้เทรนด์": 55, "สินค้า": 45, "เทรนด์": 34, "หัวข้อ": 32, "คำค้น": 36,
         "กลุ่มเป้าหมาย (AI สรุปจากคำค้น)": 38, "ประโยชน์หลักที่ AI สรุป": 36, "สรุปจากคำค้น (EN)": 55, "สรุปจากคำค้น (TH)": 50,
         "สัญญาณเจตนาของผู้บริโภค": 50, "คำค้นที่ใช้ยืนยันสัญญาณ": 45, "หัวข้อในรายงาน (TH)": 45, "คำอธิบายในรายงาน (TH)": 60,
         "ข้อสังเกตในรายงาน (TH)": 60, "สิ่งที่คนมองหา (attribute)": 40, "ผลเชิงการใช้งาน": 40, "งานที่คนต้องการให้สินค้าทำ": 50,
         "จุดต่างที่คนมองหา": 35, "หัวข้อ (EN)": 30, "หัวข้อ (TH)": 30, "ส่วนผสมที่คำค้นระบุ": 25}
NARROW = 11


def write_excel(path, sheets):
    """sheets: [(ชื่อชีต, DataFrame)] - หัวตารางสีเข้มตรึง, ตัวกรองทุกคอลัมน์, ข้อความยาวตัดบรรทัด, ลิงก์กดเปิดได้,
    แถวหลักฐานในชีตคำค้นดิบไฮไลต์เหลือง, คำตัดสินชื่อเทรนด์ระบายสี"""
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    head_fill = PatternFill("solid", fgColor=HEADER_FILL)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, frame in sheets:
            frame = _clean(frame)
            frame.to_excel(writer, sheet_name=name, index=False)
            ws = writer.sheets[name]
            ws.freeze_panes = "D2" if name in (SHEET_QUERIES, SHEET_THEMES, SHEET_KEYWORDS, SHEET_FORECAST) else "E2" if name == SHEET_SUMMARY else "A2"
            if name == SHEET_MONTHLY:
                ws.freeze_panes = "C2"
            if name != SHEET_README:
                ws.auto_filter.ref = ws.dimensions
            for cell in ws[1]:
                cell.font, cell.fill = Font(bold=True, color=HEADER_FONT), head_fill
                cell.alignment = Alignment(wrap_text=True, vertical="center")
            for i, col in enumerate(frame.columns, start=1):
                letter = get_column_letter(i)
                longest = max([len(str(col))] + [min(len(str(v)), 60) for v in frame[col].tolist() if v is not None] or [0])
                width = WIDTH.get(col) or min(max(NARROW, longest + 2), 30)
                ws.column_dimensions[letter].width = width if name != SHEET_MONTHLY or i <= 2 else 20
                for cell in ws[letter][1:]:
                    cell.alignment = Alignment(wrap_text=col in WRAP, vertical="top")
                    if col.startswith("ลิงก์") and isinstance(cell.value, str) and cell.value.startswith("http"):
                        cell.hyperlink = cell.value
                        cell.font = Font(color="0563C1", underline="single")
            if name == SHEET_QUERIES and "AI ยกเป็นหลักฐาน" in frame.columns:
                col_idx = list(frame.columns).index("AI ยกเป็นหลักฐาน")
                fill = PatternFill("solid", fgColor=EVIDENCE_FILL)
                for row in ws.iter_rows(min_row=2):
                    if row[col_idx].value == "ใช่":
                        for cell in row:
                            cell.fill = fill
            for verdict_col in ("คำตัดสินชื่อเทรนด์ (AI ตรวจ)", "คำตัดสิน"):
                if verdict_col in frame.columns:
                    idx = list(frame.columns).index(verdict_col)
                    for row in ws.iter_rows(min_row=2):
                        kind = _verdict_kind(row[idx].value)
                        if kind:
                            row[idx].fill = PatternFill("solid", fgColor=VERDICT_FILL[kind])
    return path


# ---------------------------------------------------------------------------
# ประกอบ
# ---------------------------------------------------------------------------
def _pick_run(output_root, name):
    if name:
        return output_root / name
    env = os.environ.get("TREND_RUN_ID")
    if env:
        return output_root / env
    runs = sorted((p for p in output_root.iterdir() if (p / STREAM_FILE).exists() and (p / WORK_DIR).exists()), key=lambda p: p.stat().st_mtime)
    if not runs:
        raise SystemExit(f"❌ ไม่พบรอบของสาย Search ใน {output_root} (ต้องมี {STREAM_FILE} และโฟลเดอร์ {WORK_DIR})")
    return runs[-1]


def build(run_dir, audit_path=None, use_audit=True):
    run_dir = Path(run_dir)
    stream = _read(run_dir, STREAM_FILE, required=True)
    growth = _read(run_dir, GROWTH_FILE, required=True)
    ctx = _read(run_dir, CONTEXT_FILE, required=True)
    if not (run_dir / WORK_DIR).exists():
        raise SystemExit(f"❌ ไม่พบโฟลเดอร์ {WORK_DIR} ใน {run_dir.name} - ไฟล์นี้ใช้ได้เฉพาะรอบของสาย Search")
    analysis = {a.get("cluster_name"): a for a in (_read(run_dir, ANALYSIS_FILE) or {}).get("cluster_analysis", [])}
    profiles = {p.get("trend"): p for p in (_read(run_dir, HIGHLIGHTS_FILE) or {}).get("profiles", [])}
    web = _read(run_dir, WEB_FILE)

    stream_trends = stream["trends"]
    stream_kw = {k.get("Trend Name"): k for k in stream.get("keywords", [])}
    for t in stream_trends:
        t["_keywords"] = [stream_kw[t["Trend Name"]]] if t["Trend Name"] in stream_kw else []
    g_by = {g["name"]: g for g in ctx["growth"]["all"]}
    cl_by = {c["trend"]: c for c in growth["clusters"]}
    ctx_by = {t["name"]: t for t in ctx["trends"]}
    order = sorted(stream_trends, key=lambda t: ((g_by.get(t["Trend Name"]) or {}).get("rank") or 999, t.get("Rank") or 999))

    themes, warnings = collect_themes(run_dir, stream_trends)

    audit, audit_note = None, ""
    if use_audit:
        path = Path(audit_path) if audit_path else find_audit(run_dir.parent, ctx["meta"].get("run_id"))
        if path and Path(path).exists():
            audit, first = read_audit(path)
            date = first.split(" เมื่อ ")[-1] if " เมื่อ " in first else ""
            audit_note = f"ผลตรวจชื่อเทรนด์ (ตรวจเมื่อ {date})" if date else "ผลตรวจชื่อเทรนด์"

    n_detail = sum(1 for g in ctx["growth"]["all"] if g.get("detail_rank"))
    frames = [
        (SHEET_SUMMARY, pd.DataFrame(summary_rows(order, ctx_by, g_by, themes, audit))),
        (SHEET_THEMES, pd.DataFrame(theme_rows(order, g_by, themes))),
        (SHEET_QUERIES, pd.DataFrame(query_rows(order, g_by, themes))),
        (SHEET_KEYWORDS, pd.DataFrame(keyword_rows(order, g_by, growth.get("keywords", []), stream_kw))),
        (SHEET_FORECAST, pd.DataFrame(forecast_rows(order, g_by, cl_by))),
        (SHEET_MONTHLY, monthly_frame(order, g_by, cl_by)),
        (SHEET_TEXT, pd.DataFrame(text_rows(order, g_by, ctx_by, analysis, profiles))),
    ]
    news = news_rows(order, g_by, web)
    if news:
        frames.append((SHEET_NEWS, pd.DataFrame(news)))
    products = product_rows(order, g_by, ctx_by)
    if products:
        frames.append((SHEET_PRODUCTS, pd.DataFrame(products)))
    if audit is not None:
        frames.append((SHEET_AUDIT, pd.DataFrame(audit_rows(order, g_by, audit))))
    readme = pd.DataFrame(notes_rows(ctx["meta"], stream.get("search_meta") or {}, growth.get("method"), ctx["meta"], n_detail, audit_note,
                                     [SHEET_README] + [n for n, _ in frames]), columns=["หัวข้อ", "ค่า"])
    sheets = [(SHEET_README, readme)] + frames
    out = write_excel(run_dir / OUTPUT_FILE, sheets)
    return out, {n: len(f) for n, f in sheets}, warnings


def main():
    ap = argparse.ArgumentParser(description="Excel ที่มา + รายละเอียดของแต่ละเทรนด์ (สาย Search)")
    ap.add_argument("--run", default=None, help="ชื่อโฟลเดอร์รอบใน main/output (ไม่ใส่ = TREND_RUN_ID หรือรอบ Search ล่าสุด)")
    ap.add_argument("--audit", default=None, help="ไฟล์ผลตรวจชื่อเทรนด์ (ไม่ใส่ = หาใน output/_experiments ที่ตรงรอบ)")
    ap.add_argument("--no-audit", action="store_true", help="ไม่ใส่ผลตรวจชื่อเทรนด์ (ชีตและคอลัมน์คำตัดสิน)")
    a = ap.parse_args()
    root = PROJECT_ROOT / "output"
    path, sizes, warnings = build(_pick_run(root, a.run), audit_path=a.audit, use_audit=not a.no_audit)
    print(f"✅ บันทึก {path}")
    print("   " + " · ".join(f"{n} {k} แถว" for n, k in sizes.items()))
    for w in warnings:
        print(f"   ⚠️ {w}")


if __name__ == "__main__":
    main()
