# -*- coding: utf-8 -*-
"""trendlab.core.artifacts - ชื่อไฟล์ผลลัพธ์ของรอบอยู่ที่เดียว (restructure Phase 2, 2026-11-30)

1. ชื่อทุกตัวไม่ซ้ำกัน และตัวสร้างชื่อต่อแบรนด์ให้ชื่อเดียวกับที่รอบเก่ามีอยู่ (รอบเก่ายังอ่านได้)
2. ไม่มีโค้ดใน src/trendlab/ หรือ main.py พิมพ์ชื่อไฟล์ผลลัพธ์ตรงๆ อีก (ต้องอ้างผ่าน artifacts) -
   ยกเว้น trend_final*_subset.py ที่ต้องตรงต้นฉบับทุกตัวอักษร (ดู test_trend_final_subset.py)
"""
import ast
import re
from pathlib import Path

from trendlab.core import artifacts
from trendlab.core.paths import PACKAGE_DIR, PROJECT_ROOT

NAMES = {k: v for k, v in vars(artifacts).items() if k.isupper() and isinstance(v, str)}
VERBATIM = {"trend_final_subset.py", "trend_final_v2_subset.py"}


def test_names_are_unique():
    values = list(NAMES.values())
    assert len(values) == len(set(values))


def test_builders_give_stage_prefixed_names():
    assert artifacts.brand_coverage("Eucerin_Pro") == "supply_brand_Eucerin_Pro.json"
    assert artifacts.brand_context("Acme") == "report_brand_context_Acme.json"
    assert artifacts.brand_enrichment_th("Acme") == "report_brand_enrichment_Acme_TH.json"
    assert artifacts.brand_report_pdf("Mizumi") == "report_brand_Mizumi.pdf"
    assert artifacts.brand_report_pdf("Mizumi", "_TH") == "report_brand_Mizumi_TH.pdf"
    assert artifacts.brand_category_report_pdf("Srichand") == "report_category_tiers_Srichand.pdf"
    assert artifacts.forecast_clusters_top(10) == "step5c_df_cluster_forecast_top10.xlsx"   # ชื่อใน FORECAST_DIR ไม่เปลี่ยน (โค้ดต้นฉบับเขียน)
    assert artifacts.FORECAST_CLUSTERS_PATH == "forecast_google_trends/step5c_df_cluster_forecast.xlsx"


def test_no_name_keeps_a_phase_number():
    assert not [v for v in NAMES.values() if v.startswith("phase")]


def test_stage_globs_do_not_catch_each_other():
    """ไฟล์ต่อแบรนด์แต่ละแบบต้องไม่ถูก glob ของอีกแบบจับ (เช่น รายงาน ⑱ ไม่ใช่รายงานแบรนด์ ⑰)"""
    from fnmatch import fnmatch
    brand_pdf, tiers_pdf = artifacts.brand_report_pdf("X"), artifacts.brand_category_report_pdf("X")
    assert fnmatch(artifacts.brand_coverage("X"), artifacts.BRAND_COVERAGE_GLOB)
    assert not fnmatch(artifacts.brand_context("X"), artifacts.BRAND_COVERAGE_GLOB)
    assert fnmatch(artifacts.brand_context("X"), artifacts.BRAND_CONTEXT_GLOB) and not fnmatch(brand_pdf, artifacts.BRAND_CONTEXT_GLOB)
    assert not tiers_pdf.startswith(artifacts.BRAND_REPORT_PREFIX)


def test_migration_table_covers_every_renamed_name():
    """scripts/migrate_runs.py รู้จักชื่อเดิมของทุกค่าที่เปลี่ยน -> รอบเก่าแปลงได้ครบ"""
    import sys
    sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
    import migrate_runs as m
    assert set(m.OLD_NAMES) <= set(NAMES)
    unchanged = {"MANIFEST", "FOCUS_RESULT", "FOCUS_XLSX", "FOCUS_REPORT_PDF", "FOCUS_REPORT_PDF_TH", "FORECAST_MONTHLY",
                 "FORECAST_KEYWORDS", "FORECAST_CLUSTERS", "FORECAST_CLUSTERS_TOP_GLOB", "FORECAST_MONTHLY_PATH",
                 "FORECAST_KEYWORDS_PATH", "FORECAST_CLUSTERS_PATH", "REPORT_FILE_PREFIX", "REPORT_PDF_GLOB"}
    prefixes = {k for k in NAMES if k.endswith(("_PREFIX", "_GLOB"))}
    assert set(NAMES) - set(m.OLD_NAMES) - unchanged - prefixes == set()
    exact, stems = m.rename_table()
    cases = {"phase3_trend_highlights_result.json": "supply_highlights.json",
             "phase6_trend_report_TH.pptx": "report_trends_TH.pptx",
             "phase3_brand_coverage_Beautii_Be.xlsx": "supply_brand_Beautii_Be.xlsx",
             "phase6_brand_category_report_Srichand_TH.pdf": "report_category_tiers_Srichand_TH.pdf",
             "phase6_brand_report_Mizumi_TH.pdf": "report_brand_Mizumi_TH.pdf",
             "serpapi_forecast_run": "forecast_google_trends",
             "focus_result.json": None, "phase6_trend_reportaa.pdf": None,
             "supply_highlights.json": None}   # ชื่อใหม่แล้ว = ไม่แตะ (รันซ้ำได้)
    for old, new in cases.items():
        assert m.new_name_for(old, exact, stems) == new, old


def _file_names():
    """ชื่อไฟล์จริง (มีนามสกุล) - ไม่รวม prefix / glob / ชื่อโฟลเดอร์"""
    return {v for v in NAMES.values() if "." in v and "*" not in v and "/" not in v}


def _code_strings(tree):
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docs.add(id(first.value))
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            yield n.lineno, n.value


def test_no_hard_coded_run_file_names_in_code():
    names = _file_names()
    files = [p for p in PACKAGE_DIR.rglob("*.py") if p.name != "artifacts.py" and p.name not in VERBATIM]
    files.append(PROJECT_ROOT / "main.py")
    offenders = []
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno, s in _code_strings(tree):
            hit = next((n for n in names if re.search(rf"(?<![\w.]){re.escape(n)}", s)), None)
            if hit:
                offenders.append(f"{path.relative_to(PROJECT_ROOT).as_posix()}:{lineno} {hit}")
    assert offenders == [], "ใช้ trendlab.core.artifacts แทนการพิมพ์ชื่อไฟล์:\n" + "\n".join(offenders)
