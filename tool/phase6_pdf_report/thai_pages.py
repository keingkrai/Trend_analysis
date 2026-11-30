"""🆕 (2026-11-26 Phase C/D) ข้อมูลของหน้าที่มีเฉพาะรอบเทรนด์ไทย (ไม่ใช้ LLM - ตัวเลขจากผลสายไทยล้วน)

- season_profile(history)    แถบ 12 เดือน: % เทียบค่าเฉลี่ยทั้งปีของแต่ละเดือน (เฉลี่ย 5 ปี) - ตัวเดียวกับข้อความรูปแบบการค้นหา
- attach_thai_overview(...)  เติม th_signals / th_season ให้ทุกเทรนด์ใน ctx["growth"]["all"] (15 เทรนด์ ไม่ใช่แค่ที่มีหน้ารายละเอียด)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def season_profile(history):
    """% เทียบค่าเฉลี่ยทั้งปีของแต่ละเดือน ม.ค.-ธ.ค. (เฉลี่ย 5 ปี) + เดือนสูง/ต่ำ - ใช้ฟังก์ชันเดียวกับข้อความอธิบายรูปแบบ
    (phase12_th_stream/th_text.seasonal_facts) เดือนสูง/ต่ำจึงตรงกับข้อความ ; ข้อมูลไม่พอ = None
    คีย์ห้ามชื่อ clear / items / keys ฯลฯ: Jinja อ่าน se.clear เป็นเมธอด dict.clear (ค่าจริงเสมอ)"""
    if not history or not history.get("months"):
        return None
    import pandas as pd
    p = str(Path(__file__).resolve().parent.parent / "phase12_th_stream")
    if p not in sys.path:
        sys.path.insert(0, p)
    from th_text import seasonal_facts
    s = pd.Series(list(history["values"]), index=pd.to_datetime([f"{m}-01" for m in history["months"]]), dtype=float)
    sf = seasonal_facts(s)
    if not sf:
        return None
    hits, n = (int(x) for x in sf["peak_repeated_in_years"].split(" of "))
    return {"is_clear": sf["pattern_strength"] == "clear", "pct": sf["_month_pct"], "peaks": sf["_peak_m"], "lows": sf["_low_m"],
            "hits": hits, "n_years": n}


def attach_thai_overview(ctx, run_dir, history):
    """เติมข้อมูลหน้ารอบไทยให้ทุกเทรนด์ของหน้าภาพรวม (ctx["growth"]["all"]) ; รอบอื่นไม่ทำอะไร"""
    gp = ctx.get("growth") or {}
    if not ctx.get("meta", {}).get("thai_stream") or not gp.get("all"):
        return
    from common.streams import STREAM_FILES, THAI_STREAM
    rows = json.loads((Path(run_dir) / STREAM_FILES[THAI_STREAM]).read_text(encoding="utf-8")).get("trends") or []
    sig = {r["Trend Name"]: r.get("Signals") or {} for r in rows}
    l2 = {r["Trend Name"]: (r.get("Product Categories") or [None])[0] for r in rows}
    for x in gp["all"]:
        x["th_signals"] = sig.get(x["name"]) or {}
        x["th_l2"] = l2.get(x["name"])   # หมวดของ concept (เทรนด์ที่ไม่มีหน้ารายละเอียดไม่มี categories จาก ⑫)
        x["th_season"] = season_profile((history or {}).get(x["name"]))

# 🆕 (2026-11-26 Phase E) ชื่อหมวด Euromonitor ระดับ 2 เป็นภาษาไทย (เฉพาะรายงานภาษาไทยของรอบไทย)
L2_TH = {
    "Beauty and Personal Care": "ความงามและของใช้ส่วนตัว", "Skin Care": "ดูแลผิว", "Colour Cosmetics": "เครื่องสำอางแต่งหน้า",
    "Hair Care": "ดูแลเส้นผม", "Fragrances": "น้ำหอม", "Bath and Shower": "อาบน้ำ", "Sun Care": "กันแดด", "Deodorants": "ระงับกลิ่นกาย",
    "Baby and Child-specific Products": "ผลิตภัณฑ์สำหรับเด็ก", "Oral Care": "ดูแลช่องปาก", "Eye Care": "ดูแลดวงตา",
    "Beauty Supplements": "อาหารเสริมความงาม", "Makeup Tools & Equipment": "อุปกรณ์แต่งหน้า", "Depilatories": "กำจัดขน",
    "Men's Grooming": "ผลิตภัณฑ์สำหรับผู้ชาย", "Personal Care Appliances": "เครื่องใช้ไฟฟ้าดูแลตัวเอง",
}
TH_TOPIC = "ความงามและของใช้ส่วนตัวในประเทศไทย"
_THAI_CHAR = re.compile(r"[\u0E00-\u0E7F]")
_SKIP = {"products", "charts", "web", "documents", "sources"}


def _l2_walk(obj):
    """แทนค่าที่เป็นชื่อหมวดพอดี (ทั้งค่า ไม่ใช่คำในประโยค) - ชื่อสินค้า/ข้อความยาวไม่ถูกแตะ"""
    if isinstance(obj, str):
        return L2_TH.get(obj, obj)
    if isinstance(obj, list):
        return [_l2_walk(v) for v in obj]
    if isinstance(obj, dict):
        return {k: (v if k in _SKIP else _l2_walk(v)) for k, v in obj.items()}
    return obj


def thai_fixups(ctx, lang):
    """รายงานภาษาไทยของรอบไทย (หลัง localize): ชื่อหมวดไทย, หัวข้อเรื่องเป็นภาษาไทย, ไม่แสดงหัวข้อสรุปที่เป็นภาษาอังกฤษล้วน"""
    if lang != "th" or not ctx.get("meta", {}).get("thai_stream"):
        return ctx
    out = {k: (v if k in ("meta",) else _l2_walk(v)) for k, v in ctx.items()}
    out["meta"] = {**ctx["meta"], "title": TH_TOPIC}
    tk = dict(out.get("takeaway") or {})
    if tk.get("mega_trend_name") and not _THAI_CHAR.search(tk["mega_trend_name"]):
        tk["mega_trend_name"] = ""
    out["takeaway"] = tk
    return out
