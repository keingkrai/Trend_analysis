# -*- coding: utf-8 -*-
"""
⑳ สมุด Excel รวมผลลูกค้า x เทรนด์ของรอบ (🆕 2026-11-12) - เรียกจาก export_llm_data.export() · ไม่คำนวณอะไรเอง (เขียนตารางที่ ⑳ สร้างแล้ว)

ชีต (ตามลำดับ):
    README             รอบ/วันที่ข้อมูล/นิยามเกรด/ข้อจำกัดความน่าเชื่อถือ/คำเตือนผลเก่า/ความครบของลูกค้า
    customers          1 แถวต่อลูกค้าที่ประเมินแล้ว (ตารางเดียวกับ customers.csv)
    customer_trends    ลูกค้า x เทรนด์ (ตารางเดียวกับ customer_trends.csv) - ตารางหลัก
    matrix             ลูกค้า (แถว) x เทรนด์ (คอลัมน์) ระบายสีตามเกรด - ไว้ให้คนอ่าน ไม่ใช่ตารางสำหรับเครื่อง
    customer_coverage  ลูกค้าทั้งหมดในไฟล์แมป (customer_brands.xlsx, 325 ราย) + สถานะว่าประเมินแล้วหรือยัง (ข้ามถ้าไม่มีไฟล์แมป)
    trends             1 แถวต่อเทรนด์ (พยากรณ์ปี 1-5, ข้อความ)
    trend_top_products สินค้าตลาดที่ใกล้เทรนด์ที่สุด 5 อันดับต่อเทรนด์
    glossary           คำอธิบายทุกคอลัมน์

ไม่ใช้สูตร Excel เลย (เครื่องนี้ไม่มี LibreOffice ให้คำนวณค่าแคช - สูตรจะเปิดมาเป็นช่องว่างจนกว่าจะเปิดใน Excel) ทุกช่องเป็นค่าจริง
ช่องว่าง = ไม่มีข้อมูล (ไม่ใช่ศูนย์)
"""
import re
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

LEVELS = ("excellent", "good", "average", "below_average")     # ตรงกับ brand_data.FIT_LEVELS (ไม่ import เพื่อให้ไฟล์นี้ไม่พึ่งโมดูลของรายงาน)
LEVEL_FILL = {"excellent": "8FD19E", "good": "D4E9A6", "average": "FFE29A", "below_average": "F4B6B0"}
NO_GRADE_FILL = "E3E3E3"
HEADER_FILL, HEADER_FONT = "1F3A5F", "FFFFFF"
MAX_CELL_CHARS = 32000          # Excel จำกัด 32,767 ตัวอักษรต่อช่อง
MAX_COL_WIDTH = 55

# สถานะความครบของลูกค้าในชีต customer_coverage (ลำดับ = ลำดับที่แสดง)
STATUS_ORDER = ("graded_own_brand", "graded_group_brand", "ready_to_grade", "group_brands_only", "no_konvy_brand")
STATUS_TEXT = {
    "graded_own_brand": "One of the customer's own brands has a result in this run.",
    "graded_group_brand": "No own brand has a result, but another brand of the same group does (the result belongs to that brand, not to the customer's own products).",
    "ready_to_grade": "The customer's own brand is on Konvy (or possibly) but has no result in this run yet: it can be graded by running steps 13 and 17 for the brand.",
    "group_brands_only": "Only other brands of the customer's group are on Konvy and none has a result in this run.",
    "no_konvy_brand": "No brand on Konvy (private labels of retailers, OEM-only clients, raw-material lines ...): the brand-based grade cannot be computed.",
}

COVERAGE_COLUMNS = [
    ("run_id", "text", "Run id (same as in the other sheets)."),
    ("no", "int", "Row number in customer_brands.xlsx (the customer list)."),
    ("customer_name", "text", "Customer name as written in customer.csv (the ERP customer list)."),
    ("customer_type", "text", "Brand owner / retailer / subsidiary / distributor / contract manufacturer / individual / unclear (from customer_brands.xlsx)."),
    ("group_owner", "text", "Group or owner company."),
    ("brands_seen_in_erp", "text", "Brand names found in the customer's ERP product names."),
    ("how_sure", "text", "How sure the customer -> brand link is: High / Medium / Low."),
    ("on_konvy", "text", "From customer_brands.xlsx: Yes / Possible / Group brands only / No."),
    ("konvy_brands_own", "text", "Konvy brands matched to the customer's own brands, with their Konvy product counts."),
    ("konvy_brands_group", "text", "Konvy brands matched to other brands of the group."),
    ("status", "text", "Coverage status in this run: " + " | ".join(STATUS_ORDER) + " (see README for the meaning of each)."),
    ("graded_brand", "text", "The graded customer (brand) of this run that the customer maps to; joins to customers.customer. Empty = not graded."),
    ("overall_level", "text", "That graded brand's overall level (excellent / good / average / below_average)."),
]


# ---------------------------------------------------------------------------
# ความครบของลูกค้า (customer_brands.xlsx -> สถานะต่อลูกค้า)
# ---------------------------------------------------------------------------
def brand_names(cell):
    """'MISTINE (31); NARS (Luxe) (7); Vsense (6) ?' -> ['MISTINE', 'NARS (Luxe)', 'Vsense'] (ตัดจำนวนสินค้า และเครื่องหมาย ? ท้ายชื่อ)"""
    out = []
    for piece in str(cell or "").split(";"):
        name = re.sub(r"\s*\(\d+\)\s*$", "", re.sub(r"\s*\?\s*$", "", piece.strip())).strip()
        if name:
            out.append(name)
    return out


def _header_index(header, prefix):
    for i, h in enumerate(header):
        if h is not None and str(h).strip().lower().startswith(prefix.lower()):
            return i
    raise ValueError(f"customer map has no column starting with '{prefix}' (found: {[h for h in header if h]})")


def read_customer_map(path):
    """customer_brands.xlsx (ชีต Customers) -> [dict] ต่อลูกค้า - คอลัมน์หาจากชื่อขึ้นต้น เพื่อให้ไฟล์แมปเพิ่มคอลัมน์ได้โดยไม่พัง"""
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb["Customers"] if "Customers" in wb.sheetnames else wb.worksheets[0]
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()
    if not rows:
        return []
    header = list(rows[0])
    idx = {"no": _header_index(header, "No"), "customer_name": _header_index(header, "Customer name"),
           "customer_type": _header_index(header, "Customer type"), "group_owner": _header_index(header, "Group"),
           "brands_seen_in_erp": _header_index(header, "Brands seen"), "how_sure": _header_index(header, "How sure"),
           "on_konvy": _header_index(header, "On Konvy"), "konvy_brands_own": _header_index(header, "Konvy brands matched (customer"),
           "konvy_brands_group": _header_index(header, "Konvy brands matched (other")}
    out = []
    for r in rows[1:]:
        if r is None or all(v is None for v in r):
            continue
        d = {k: (r[i] if i < len(r) else None) for k, i in idx.items()}
        if d["customer_name"] is None:
            continue
        try:
            d["no"] = int(d["no"])
        except (TypeError, ValueError):
            d["no"] = None
        out.append(d)
    return out


def coverage_rows(map_rows, customers, run_id):
    """แถวลูกค้าในไฟล์แมป + สถานะเทียบกับลูกค้า(แบรนด์)ที่ประเมินแล้วของรอบนี้ -> (แถวชีต, สรุปจำนวนต่อสถานะ, แบรนด์ที่ประเมินแล้วแต่ไม่อยู่ในไฟล์แมป)
    ผลเป็นของ "แบรนด์" - ลูกค้าที่จับคู่ได้แค่แบรนด์อื่นในกลุ่ม ได้สถานะ graded_group_brand (ไม่ใช่ graded_own_brand)"""
    graded = {str(c["customer"]).casefold(): c for c in customers}
    rows, listed = [], set()          # listed = ชื่อแบรนด์ Konvy ทั้งหมดที่ปรากฏในไฟล์แมป (ไว้หาแบรนด์ที่ประเมินแล้วแต่ไม่อยู่ในไฟล์แมป)
    for m in map_rows:
        own, grp = brand_names(m["konvy_brands_own"]), brand_names(m["konvy_brands_group"])
        listed.update(b.casefold() for b in own + grp)
        hit_own = next((b for b in own if b.casefold() in graded), None)
        hit_grp = next((b for b in grp if b.casefold() in graded), None)
        on = str(m.get("on_konvy") or "").strip().lower()
        if hit_own:
            status, hit = "graded_own_brand", hit_own
        elif hit_grp:
            status, hit = "graded_group_brand", hit_grp
        elif on in ("yes", "possible"):
            status, hit = "ready_to_grade", None
        elif on.startswith("group"):
            status, hit = "group_brands_only", None
        else:
            status, hit = "no_konvy_brand", None
        c = graded.get(hit.casefold()) if hit else None
        rows.append({"run_id": run_id, **{k: m[k] for k in ("no", "customer_name", "customer_type", "group_owner", "brands_seen_in_erp", "how_sure",
                                                           "on_konvy", "konvy_brands_own", "konvy_brands_group")},
                     "status": status, "graded_brand": c["customer"] if c else None, "overall_level": c["overall_level"] if c else None})
    rows.sort(key=lambda r: (STATUS_ORDER.index(r["status"]), r["no"] if r["no"] is not None else 10 ** 9))
    summary = {s: sum(r["status"] == s for r in rows) for s in STATUS_ORDER}
    outside = [c["customer"] for c in customers if str(c["customer"]).casefold() not in listed]
    return rows, summary, outside


# ---------------------------------------------------------------------------
# เขียนชีต
# ---------------------------------------------------------------------------
def _clean(value):
    if isinstance(value, str):
        return ILLEGAL_CHARACTERS_RE.sub("", value)[:MAX_CELL_CHARS]
    return value


def _number_format(name, kind):
    if kind == "int":
        return "0"
    if kind != "real":
        return None
    if "similarity" in name or name.startswith("growth_score") or name == "gap_to_leader":
        return "0.0000"
    if "price" in name:
        return "#,##0.00"
    return "0.0##"


def _style_header(ws, n_cols, row=1):
    fill, font = PatternFill("solid", fgColor=HEADER_FILL), Font(bold=True, color=HEADER_FONT)
    for c in range(1, n_cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill, cell.font = fill, font
        cell.alignment = Alignment(vertical="center", horizontal="left")


def write_table_sheet(ws, columns, rows, freeze="A2"):
    """ตารางแบบยาว: แถว 1 = ชื่อคอลัมน์ · ฟิลเตอร์ + แช่แถวหัว · ตัวเลขเป็นตัวเลขจริง · ช่องว่าง = ไม่มีข้อมูล"""
    names = [c for c, _t, _d in columns]
    ws.append(names)
    for r in rows:
        ws.append([_clean(r.get(n)) for n in names])
    _style_header(ws, len(names))
    for ci, (name, kind, _d) in enumerate(columns, start=1):
        fmt = _number_format(name, kind)
        if fmt:
            for row in ws.iter_rows(min_row=2, min_col=ci, max_col=ci):
                row[0].number_format = fmt
        longest = max([len(name)] + [len(str(r.get(name))) for r in rows[:300] if r.get(name) is not None])
        ws.column_dimensions[get_column_letter(ci)].width = min(MAX_COL_WIDTH, max(9, longest + 2))
    ws.freeze_panes = freeze
    if rows:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(names))}{len(rows) + 1}"


def write_matrix_sheet(ws, trends, customers, customer_trends, short_year):
    """แถว = ลูกค้า · คอลัมน์ = เทรนด์ที่มีผลลูกค้า (เรียงตามอันดับระยะสั้น) · เซลล์ = เกรด ระบายสี · 2 แถวบนบอกอันดับ/พยากรณ์ของเทรนด์"""
    by_id = {t["trend_id"]: t for t in trends}
    ids = sorted({r["trend_id"] for r in customer_trends}, key=lambda i: (by_id[i].get("rank_short") is None, by_id[i].get("rank_short") or 0))
    cell_of = {(r["customer"], r["trend_id"]): r for r in customer_trends}
    ws.append(["Customer", "Overall level"] + [by_id[i]["display_name"] for i in ids])
    ws.append(["Trend rank (short term, 1 = strongest)", None] + [by_id[i].get("rank_short") for i in ids])
    ws.append([f"Expected search change at year {short_year} (%)", None] + [by_id[i].get(f"expected_pct_y{short_year}") for i in ids])
    _style_header(ws, 2 + len(ids))
    for c in range(1, 3 + len(ids)):
        for r in (2, 3):
            ws.cell(row=r, column=c).font = Font(italic=True, color="555555")
            ws.cell(row=r, column=c).alignment = Alignment(horizontal="center" if c > 2 else "left")
    for ci in range(3, 3 + len(ids)):
        ws.cell(row=1, column=ci).alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[1].height = 48
    for cust in customers:
        row = [cust["customer"], cust["overall_level"]]
        for i in ids:
            ct = cell_of.get((cust["customer"], i))
            if ct is None or not ct["checked"]:
                row.append("no result")           # เทรนด์นี้ไม่ได้เช็กให้ลูกค้ารายนี้
            elif ct["fit_level"]:
                row.append(ct["fit_level"])
            else:
                row.append("not graded")          # เช็กแล้วแต่ไม่มีข้อมูลยอดขายของสินค้าในหมวด
        ws.append(row)
        r = ws.max_row
        for ci in range(2, 3 + len(ids)):
            cell = ws.cell(row=r, column=ci)
            cell.fill = PatternFill("solid", fgColor=LEVEL_FILL.get(cell.value, NO_GRADE_FILL))
            cell.alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=1).font = Font(bold=True)
    ws.append([])
    ws.append(["Legend"] + [None])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    for lv in LEVELS + ("not graded", "no result"):
        ws.append([lv])
        ws.cell(row=ws.max_row, column=1).fill = PatternFill("solid", fgColor=LEVEL_FILL.get(lv, NO_GRADE_FILL))
    ws.append(["'not graded' = checked but no sales data for the customer's products; 'no result' = trend not checked for this customer. "
               "Grades are relative ranks inside the trend's main category (see README)."])
    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 16
    for ci in range(3, 3 + len(ids)):
        ws.column_dimensions[get_column_letter(ci)].width = 19
    ws.freeze_panes = "C4"


def write_readme(ws, meta, counts, coverage):
    """ชีตอธิบาย: label (คอลัมน์ A) + ข้อความ (คอลัมน์ B) · coverage = None หรือ {"summary", "outside", "n", "path"} หรือ {"missing": path}"""
    run, grading = meta["run"], meta["grading"]
    rows = [("title", f"Customer x trend results - {run.get('title') or run.get('run_id')}", None),
            ("Run id", run.get("run_id"), None), ("Topic", run.get("topic"), None), ("Data as of", run.get("data_as_of"), None),
            ("Forecast window", f"{run.get('forecast_start')} to {run.get('forecast_end')}", None),
            ("Built at", meta.get("generated_at"), None), ("Schema version", meta.get("schema_version"), None),
            ("Market catalogue", run.get("catalogue"), None),
            ("Trends in the run", f"{run.get('n_trends_total')} (of which {run.get('n_trends_with_product_analysis')} have product analysis and customer grades)", None),
            ("Customers graded", ", ".join(meta.get("customers") or []) or "none yet", None),
            ("section", "Warnings", None)]
    warnings = meta.get("warnings") or []
    rows += [("WARNING", w, "warn") for w in warnings] or []
    if not warnings:
        rows.append(("", "None: the brand results are newer than the trend report and the brand coverage files they were built from.", None))
    rows += [("section", "Sheets", None),
             ("customers", f"{counts.get('customers', 0)} rows. One row per graded customer (brand): overall level, level counts, portfolio, strongest / opportunity trends.", None),
             ("customer_trends", f"{counts.get('customer_trends', 0)} rows. Main table: one row per customer x trend with the grade, the grade box axes (closeness, sales), the best product and the market leader.", None),
             ("matrix", "Customers x trends, coloured by grade, for reading. Not a table for machines: use customer_trends for that.", None),
             ("customer_coverage", "Every customer of the customer list with the status below: which customers have a result in this run and which do not." if coverage and "summary" in coverage
              else "Not built: the customer list file (customer_brands.xlsx) was not found.", None),
             ("trends", f"{counts.get('trends', 0)} rows. One row per trend: forecast years 1-5, growth scores, text. Shared by all customers.", None),
             ("trend_top_products", f"{counts.get('trend_top_products', 0)} rows. The 5 market products closest to each trend.", None),
             ("glossary", "Every column of every sheet: type and meaning.", None),
             ("section", "How the grade works", None),
             ("Product / trend grade", grading.get("product_level"), None), ("Trend level", grading.get("trend_level"), None),
             ("Overall level", grading.get("overall_level"), None), ("Action groups", (grading.get("action_groups") or {}).get("meaning"), None),
             ("section", "How far to trust the numbers", None)]
    rows += [("", n, None) for n in meta.get("reliability_notes") or []]
    rows += [("", "Grades are ordinal ranks, not equal steps: use grade_ord for sorting and own_top_pct_in_category for a continuous measure. "
                  "Empty cells mean 'no data', never zero. A 'not graded' trend is not a low grade.", None)]
    if coverage and "summary" in coverage:
        rows += [("section", "Customer coverage", None),
                 ("Customers in the list", f"{coverage['n']} (from {coverage['path']})", None)]
        rows += [(s, f"{coverage['summary'][s]} customers. {STATUS_TEXT[s]}", None) for s in STATUS_ORDER]
        if coverage["outside"]:
            rows.append(("Graded, not in the list", ", ".join(coverage["outside"]) + " - graded in this run but not a brand of any customer in the list.", None))
    elif coverage and "missing" in coverage:
        rows += [("section", "Customer coverage", None), ("Not built", f"Customer list file not found: {coverage['missing']}", None)]
    rows += [("section", "Usage notes", None)] + [("", n, None) for n in meta.get("usage_notes") or []]

    for label, text, kind in rows:
        if label == "title":
            ws.append([_clean(text)])
            ws.cell(row=ws.max_row, column=1).font = Font(bold=True, size=14)
            continue
        if label == "section":
            ws.append([None])
            ws.append([_clean(text)])
            r = ws.max_row
            ws.cell(row=r, column=1).font = Font(bold=True, color=HEADER_FONT)
            for c in (1, 2):
                ws.cell(row=r, column=c).fill = PatternFill("solid", fgColor=HEADER_FILL)
            continue
        ws.append([_clean(label), _clean(text)])
        r = ws.max_row
        ws.cell(row=r, column=1).font = Font(bold=True, color="9C2B2B" if kind == "warn" else "000000")
        ws.cell(row=r, column=1).alignment = Alignment(vertical="top")
        ws.cell(row=r, column=2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 120


def write_workbook(path, tables, meta, customer_map=None):
    """tables = {"trends"|"trend_top_products"|"customers"|"customer_trends": (คอลัมน์, แถว)} · meta = meta.json ของ ⑳ · customer_map = path customer_brands.xlsx
    -> เขียนสมุด Excel ที่ path (เขียนทับ) · คืน {"sheets": [...], "coverage": สรุป หรือ None}"""
    path = Path(path)
    run_id = meta["run"]["run_id"]
    cust_cols, cust_rows = tables["customers"]
    coverage, coverage_sheet = None, None
    if customer_map is not None:
        customer_map = Path(customer_map)
        if customer_map.exists():
            map_rows = read_customer_map(customer_map)
            cov_rows, summary, outside = coverage_rows(map_rows, cust_rows, run_id)
            coverage = {"summary": summary, "outside": outside, "n": len(map_rows), "path": customer_map.name}
            coverage_sheet = (COVERAGE_COLUMNS, cov_rows)
        else:
            coverage = {"missing": str(customer_map)}
    counts = {name: len(rows) for name, (_c, rows) in tables.items()}

    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    write_readme(ws, meta, counts, coverage)
    write_table_sheet(wb.create_sheet("customers"), cust_cols, cust_rows)
    ct_cols, ct_rows = tables["customer_trends"]
    write_table_sheet(wb.create_sheet("customer_trends"), ct_cols, ct_rows, freeze="C2")
    write_matrix_sheet(wb.create_sheet("matrix"), tables["trends"][1], cust_rows, ct_rows, meta["horizons"]["short_year"])
    if coverage_sheet:
        write_table_sheet(wb.create_sheet("customer_coverage"), *coverage_sheet, freeze="D2")
    write_table_sheet(wb.create_sheet("trends"), *tables["trends"], freeze="C2")
    write_table_sheet(wb.create_sheet("trend_top_products"), *tables["trend_top_products"])
    glossary = [{"table_name": n, "column_name": c, "type": t, "description": d} for n, (cols, _r) in tables.items() for c, t, d in cols]
    if coverage_sheet:
        glossary += [{"table_name": "customer_coverage", "column_name": c, "type": t, "description": d} for c, t, d in COVERAGE_COLUMNS]
    write_table_sheet(wb.create_sheet("glossary"), [("table_name", "text", ""), ("column_name", "text", ""), ("type", "text", ""), ("description", "text", "")],
                      glossary, freeze="C2")
    wb.properties.title = f"Customer x trend results - {run_id}"
    wb.properties.created = datetime.now()
    wb.save(path)
    return {"sheets": wb.sheetnames, "coverage": coverage}
