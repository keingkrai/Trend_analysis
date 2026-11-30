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


def test_builders_keep_the_names_old_runs_have():
    assert artifacts.brand_coverage("Eucerin_Pro") == "phase3_brand_coverage_Eucerin_Pro.json"
    assert artifacts.brand_context("Acme") == "phase6_brand_context_Acme.json"
    assert artifacts.brand_enrichment_th("Acme") == "phase6_brand_enrichment_Acme_TH.json"
    assert artifacts.brand_report_pdf("Mizumi") == "phase6_brand_report_Mizumi.pdf"
    assert artifacts.brand_report_pdf("Mizumi", "_TH") == "phase6_brand_report_Mizumi_TH.pdf"
    assert artifacts.brand_category_report_pdf("Srichand") == "phase6_brand_category_report_Srichand.pdf"
    assert artifacts.forecast_clusters_top(10) == "step5c_df_cluster_forecast_top10.xlsx"
    assert artifacts.FORECAST_CLUSTERS_PATH == "serpapi_forecast_run/step5c_df_cluster_forecast.xlsx"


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
