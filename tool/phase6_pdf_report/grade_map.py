# -*- coding: utf-8 -*-
"""
⑰ หน้าที่ 3 ของเทรนด์ — กราฟ 2x2 "ความคล้ายเทรนด์ x ยอดขาย" (🆕 2026-10-29 เจ้าของงานสั่ง: ช่องที่สินค้าตกอยู่ = เกรด)

แกน x = ความคล้ายเทรนด์ของสินค้าเทียบสินค้าทั้งหมวด L2 (ขวา = คล้าย = อยู่ใน top similar_top_pct% ของหมวด)
แกน y = ยอดขายของสินค้าเทียบสินค้าทั้งหมวดเดียวกัน (บน = ขายดี = top sales_top_pct% ของหมวด)
   บนขวา Excellent / บนซ้าย Good / ล่างขวา Average / ล่างซ้าย Below average (config/brand_report.json > fit_sales)
สินค้าของแบรนด์ทุกชิ้นที่มีข้อมูลยอดขายเป็นจุด (สินค้าที่ไม่มีข้อมูลยอดขายไม่ถูกวาด - นับแยกในข้อความใต้กราฟ)

โมดูลนี้เป็นฟังก์ชันล้วน (ไม่แตะไฟล์/เครือข่าย): grade_map_data() สร้างข้อมูลจุด + ช่อง -> render_svg() วาดเป็น SVG
(เทมเพลตเรียกผ่านตัวแปรโกลบอล grademap_svg ของ render.make_env) ข้อความในกราฟมาจากชุดข้อความ gm_* ของ brand_i18n (ส่ง L เข้ามา)
ตำแหน่งจุดภายในช่องเป็นค่าประมาณ (จุดที่ทับกันถูกเขี่ยออกจากกันเล็กน้อย) - เส้นแบ่งช่องเท่านั้นที่เป็นเส้นตัดจริง
"""
import math
from html import escape

LEVEL_QUADRANT = {"excellent": (1, 0), "good": (0, 0), "average": (1, 1), "below_average": (0, 1)}   # (คอลัมน์ 0=ซ้าย, แถว 0=บน)
LEVEL_ORDER = ("excellent", "good", "average", "below_average")
FIT_COLOR = {"excellent": "#1c5cab", "good": "#3987e5", "average": "#86b6ef", "below_average": "#b4b2a9"}
FIT_TINT = {"excellent": "rgba(28,92,171,.24)", "good": "rgba(57,135,229,.17)", "average": "rgba(134,182,239,.24)",
            "below_average": "#f1f0ed"}
LETTERS = "ABCD"


def _cut(n, pct):
    return max(1, int(n * pct / 100))


def grade_map_data(products, n_total, rule):
    """สินค้าของแบรนด์ในหมวดหลักของเทรนด์ (แต่ละชิ้นมี level, rank_in_tier, sales {state, pct, ...} จาก brand_data.grade_product) ->
    {"n_total", "similar_cut" (อันดับสุดท้ายที่นับว่าคล้าย), "rule", "dots": [{"level", "rank", "sales_pct", "name", "letter"}],
     "cells": {ระดับ: {"n", "best": สินค้าที่อันดับความคล้ายดีที่สุดในช่อง หรือ None, "letter"}}, "n_unknown"}
    ไม่มีสินค้าที่มีข้อมูลยอดขายเลย = None (ไม่มีกราฟ)"""
    graded = [p for p in products if p.get("level") and (p.get("sales") or {}).get("pct") is not None]
    if not graded or not n_total:
        return None
    cells = {lv: {"n": 0, "best": None, "letter": None} for lv in LEVEL_ORDER}
    for p in graded:
        c = cells[p["level"]]
        c["n"] += 1
        if c["best"] is None or p["rank_in_tier"] < c["best"]["rank_in_tier"]:
            c["best"] = p
    letter = iter(LETTERS)
    for lv in LEVEL_ORDER:
        if cells[lv]["best"] is not None:
            cells[lv]["letter"] = next(letter)
    best_ids = {id(c["best"]): c["letter"] for c in cells.values() if c["best"] is not None}
    dots = [{"level": p["level"], "rank": p["rank_in_tier"], "sales_pct": p["sales"]["pct"], "name": p.get("name"),
             "letter": best_ids.get(id(p))} for p in graded]
    return {"n_total": n_total, "similar_cut": _cut(n_total, rule["similar_top_pct"]), "rule": dict(rule), "dots": dots, "cells": cells,
            "n_unknown": len(products) - len(graded)}


class Geo:
    """ขนาดกราฟ: w กว้างรวม, gl ช่องว่างซ้ายสำหรับชื่อแถว, hdr ความสูงหัวคอลัมน์, row_h ความสูงแต่ละแถว, cap_h ที่เว้นท้ายสำหรับชื่อแกน x"""

    def __init__(self, w, gl, hdr, row_h, cap_h, dot, hl):
        self.w, self.gl, self.hdr, self.row_h, self.dot, self.hl = w, gl, hdr, row_h, dot, hl
        self.pw = w - gl - 2
        self.cw = self.pw / 2
        self.plot_bottom = hdr + 2 * row_h
        self.h = self.plot_bottom + cap_h


BIG = Geo(560, 94, 34, 108, 24, 4.8, 8.4)


def _xy(d, m, geo):
    """จุด -> พิกัดในกราฟ (ภายในช่องของตัวเอง: คล้ายขึ้น/ขายดีขึ้น = ใกล้ขอบขวา/ขอบบนของกราฟ)"""
    n, cut, rule = m["n_total"], m["similar_cut"], m["rule"]
    col, row = LEVEL_QUADRANT[d["level"]]
    if col == 1:   # คล้าย: อันดับ 1 = ขวาสุด
        t = 1 - (d["rank"] - 1) / cut
    else:          # ไม่คล้าย: อันดับถัดจากเส้นตัด = ชิดกลาง, อันดับท้ายสุด = ซ้ายสุด
        t = 1 - (d["rank"] - cut) / max(n - cut, 1)
    fx = t if col == 1 else 1 - t              # fx = 0 ซ้ายสุดของช่อง .. 1 ขวาสุดของช่อง
    lo = 1 - rule["sales_top_pct"] / 100
    s = (d["sales_pct"] - lo) / max(1 - lo, 1e-9) if row == 0 else d["sales_pct"] / max(lo, 1e-9)   # 0..1 ในแถวของตัวเอง (1 = ขายดีสุดของแถว)
    fy = s
    x0 = geo.gl + col * geo.cw
    y0 = geo.hdr + row * geo.row_h
    pad = 6
    return {**d, "x": x0 + pad + min(max(fx, 0), 1) * (geo.cw - 2 * pad),
            "y": y0 + geo.row_h - pad - min(max(fy, 0), 1) * (geo.row_h - 2 * pad),
            "r": geo.hl if d["letter"] else geo.dot, "box": (x0 + 2, x0 + geo.cw - 2, y0 + 2, y0 + geo.row_h - 2)}


def _spread(dots):
    """เขี่ยจุดที่ทับกันออกเล็กน้อย จุดไม่หลุดออกนอกช่องของตัวเอง"""
    for _ in range(80):
        moved = False
        for i, a in enumerate(dots):
            for b in dots[i + 1:]:
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                dist = math.hypot(dx, dy) or 0.01
                need = a["r"] + b["r"] + 0.6
                if dist >= need:
                    continue
                push = (need - dist) / 2
                ux, uy = (dx / dist, dy / dist) if dist >= 0.02 else (1.0, 0.0)
                a["x"] -= ux * push
                a["y"] -= uy * push
                b["x"] += ux * push
                b["y"] += uy * push
                moved = True
        for a in dots:
            x0, x1, y0, y1 = a["box"]
            a["x"] = min(max(a["x"], x0 + a["r"]), x1 - a["r"])
            a["y"] = min(max(a["y"], y0 + a["r"]), y1 - a["r"])
        if not moved:
            break


def render_svg(m, L, geo=BIG):
    """ข้อมูลกราฟ (grade_map_data) + ข้อความของภาษานั้น (L) -> สตริง SVG"""
    rule = m["rule"]
    dots = [_xy(d, m, geo) for d in m["dots"]]
    _spread(dots)
    svg = [f'<svg class="gm-svg" viewBox="0 0 {geo.w} {geo.h}" width="{geo.w}" height="{geo.h}" xmlns="http://www.w3.org/2000/svg">']
    cols = ((L["gm_x_lo"], L["gm_x_lo_sub"].format(p=rule["similar_top_pct"])), (L["gm_x_hi"], L["gm_x_hi_sub"].format(p=rule["similar_top_pct"])))
    for ci, (title, sub) in enumerate(cols):   # หัวคอลัมน์
        x0 = geo.gl + ci * geo.cw
        svg.append(f'<text x="{x0 + 4}" y="13" class="ch">{escape(title)}</text>')
        svg.append(f'<text x="{x0 + 4}" y="25" class="cs">{escape(sub)}</text>')
    rows = ((L["gm_y_hi"], L["gm_y_hi_sub"].format(s=rule["sales_top_pct"])), (L["gm_y_lo"], L["gm_y_lo_sub"].format(s=rule["sales_top_pct"])))
    for lv, (col, row) in LEVEL_QUADRANT.items():   # พื้นแต่ละช่อง = สีของเกรด + ชื่อเกรดจางๆ มุมช่อง
        x0, y0 = geo.gl + col * geo.cw, geo.hdr + row * geo.row_h
        svg.append(f'<rect x="{x0 + 1}" y="{y0 + 1}" width="{geo.cw - 2}" height="{geo.row_h - 2}" fill="{FIT_TINT[lv]}"/>')
        svg.append(f'<rect x="{x0 + 1}" y="{y0 + 1}" width="3" height="{geo.row_h - 2}" fill="{FIT_COLOR[lv]}"/>')
        n = m["cells"][lv]["n"]
        label = L[lv] + (f" · {n}" if n else "")
        svg.append(f'<text x="{x0 + geo.cw - 6}" y="{y0 + 13}" class="cn" text-anchor="end">{escape(label)}</text>')
    for ri, (title, sub) in enumerate(rows):   # ชื่อแถว
        ym = geo.hdr + ri * geo.row_h + geo.row_h / 2
        svg.append(f'<text x="{geo.gl - 5}" y="{ym - 1}" class="rl" text-anchor="end">{escape(title)}</text>')
        svg.append(f'<text x="{geo.gl - 5}" y="{ym + 10.5}" class="rs" text-anchor="end">{escape(sub)}</text>')
    svg.append(f'<text x="{geo.gl + geo.pw / 2}" y="{geo.h - 8}" class="ax" text-anchor="middle">{escape(L["gm_axis_x"])}</text>')
    for i, part in enumerate((L["gm_axis_y"].split("|") + [""])[:2]):   # ชื่อแกน y 2 บรรทัดที่มุมซ้ายบน (ไม่หมุน - ภาษาไทยหมุนแล้วอ่านยาก)
        svg.append(f'<text x="2" y="{13 + 12 * i}" class="ax">{escape(part)}</text>')
    for d in sorted(dots, key=lambda q: q["letter"] is not None):   # จุดทั่วไปก่อน แล้วจุดไฮไลต์ (A-D) ไว้บนสุด
        cx, cy, r = f'{d["x"]:.1f}', f'{d["y"]:.1f}', d["r"]
        if d["letter"]:
            svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" class="dm" stroke="#ffffff" stroke-width="1.4"/>')
            svg.append(f'<text x="{cx}" y="{d["y"] + 3.6:.1f}" class="dl" text-anchor="middle">{d["letter"]}</text>')
        else:
            svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" class="dm" fill-opacity=".82" stroke="#ffffff" stroke-width=".8"/>')
    svg.append("</svg>")
    return "\n".join(svg)
