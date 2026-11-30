# -*- coding: utf-8 -*-
"""แปลงชื่อไฟล์ในโฟลเดอร์รอบเก่าเป็นชื่อใหม่ (restructure Phase 5, 2026-11-30)

ชื่อไฟล์ผลลัพธ์เปลี่ยนจากเลข phase (phase3_trend_highlights_result.json) เป็นชื่อขึ้นต้นด้วยขั้น (supply_highlights.json)
ชื่อใหม่อยู่ที่ src/trendlab/core/artifacts.py ; ไฟล์นี้เก็บ "ชื่อเดิม" ไว้ที่เดียวสำหรับแปลงรอบเก่า

    python scripts/migrate_runs.py                 # ดูอย่างเดียว (dry-run): จะเปลี่ยนชื่ออะไรบ้าง ทุกรอบใน output/runs/ + รอบทดสอบใน output/scratch/
    python scripts/migrate_runs.py --apply         # เปลี่ยนชื่อจริง (เปลี่ยนชื่อไฟล์ในที่เดิม ไม่คัดลอก) + บันทึก _migrated_names.json ในแต่ละรอบ
    python scripts/migrate_runs.py --undo          # ย้อนกลับจาก _migrated_names.json
    python scripts/migrate_runs.py --run <ชื่อรอบ>  # เฉพาะรอบเดียว (ใช้ร่วมกับ --apply / --undo ได้)

ปลอดภัย: ไม่เขียนทับไฟล์ที่มีอยู่แล้ว (ชื่อใหม่ซ้ำ = ข้ามและรายงาน) ; ไฟล์ phase* ที่ไม่รู้จักจะรายงานไว้ ไม่แตะ
"""
import argparse
import json
from pathlib import Path

from trendlab.core import artifacts
from trendlab.core.paths import RUNS_DIR, SCRATCH_DIR

LOG_FILE = "_migrated_names.json"

# ชื่อเดิม (ก่อน Phase 5) ของค่าใน artifacts - key = ชื่อค่าใน artifacts.py
OLD_NAMES = {
    "SEARCH_STREAM": "phase2_search_stream_result.json",
    "SEARCH_CANDIDATES": "phase2_search_candidates.csv",
    "TREND_ORIGIN_XLSX": "phase2_trend_origin.xlsx",
    "TH_STREAM": "phase2_th_stream_result.json",
    "TH_TALK": "phase2_th_talk.json",
    "TH_TRENDS_XLSX": "phase2_th_trends.xlsx",
    "PAPER_STREAM": "phase1_paper_stream_result.json",
    "SOCIAL_STREAM": "phase2_social_stream_result.json",
    "NEWS_STREAM": "phase2_news_stream_result.json",
    "NEWS_INTL_STREAM": "phase2_news_intl_stream_result.json",
    "NEWS_TH_STREAM": "phase2_news_th_stream_result.json",
    "ALL_STREAMS_COMPARISON": "phase2_all_streams_comparison.json",
    "ALL_STREAMS_COMPARISON_MOCKUP": "phase2_all_streams_comparison_MOCKUP.json",
    "PAPER_VS_BASELINE": "phase1_vs_baseline_comparison.json",
    "SOCIAL_VS_OTHERS": "phase2_social_vs_others_comparison.json",
    "LLM_ANALYSIS_DEEPSEEK": "phase2_paper_social_llm_analysis_deepseek.json",
    "CROSS_CATEGORY_DISCOVERY": "phase2_cross_category_discovery_result.json",
    "FORECAST_DIR": "serpapi_forecast_run",
    "FORECAST": "phase2_paper_social_z_delta_result.json",
    "LONGEVITY": "phase2_longevity_cross_source_result.json",
    "CATEGORY_OVERALL": "phase2_category_overall_result.json",
    "GROWTH_SCORE": "phase2_growth_score_result.json",
    "RANK_SCORE": "phase2_rank_score_final_mode_result.json",
    "HIGHLIGHTS": "phase3_trend_highlights_result.json",
    "SUPPLY_MATCH": "phase3_scale_validation_nvidia_result.json",
    "SUPPLY_MATCH_800": "phase3_scale_validation_800_result.json",
    "SUPPLY_MATCH_WATSONS10K": "phase3_scale_validation_watsons10k_result.json",
    "L2_MARKET_MAP": "phase3_l2_market_map.json.gz",
    "L2_MARKET_MAP_BELOW_LINE": "phase3_l2_market_map_below_line.json.gz",
    "BELOW_LINE_TRENDS": "phase3_below_line_trends.json",
    "TREND_CATEGORIES_XLSX": "phase3_trend_categories.xlsx",
    "STEPIC_RAW": "phase4_stepic_raw_analysis.json",
    "STEPIC_FINAL": "phase4_stepic_final_insight.json",
    "TREND_ANALYSIS": "phase4_trend_analysis.json",
    "MARKET_OVERVIEW": "phase4_market_overview.json",
    "MASTER_REPORT": "phase4_master_trend_report.md",
    "WEB_EVIDENCE": "phase4_web_evidence.json",
    "REPORT_CONTEXT": "phase6_report_context.json",
    "REPORT_ENRICHMENT": "phase6_report_enrichment.json",
    "REPORT_ENRICHMENT_TH": "phase6_report_enrichment_TH.json",
    "TREND_REPORT_PDF": "phase6_trend_report.pdf",
    "TREND_REPORT_PDF_TH": "phase6_trend_report_TH.pdf",
    "CATEGORY_DIVE_CONTEXT": "phase6_category_dive_context.json",
    "CATEGORY_DIVE_PDF": "phase6_category_dive.pdf",
    "CATEGORY_DIVE_PDF_TH": "phase6_category_dive_TH.pdf",
    "GROWTH_METHOD_PDF": "phase6_growth_method.pdf",
    "GROWTH_METHOD_PDF_TH": "phase6_growth_method_TH.pdf",
    "DISPLAY_NAMES": "phase6_display_names.json",
    "SOURCE_LINKS": "phase6_source_links.json",
    "MARKET_REPORT_CONTEXT": "phase7_market_report_context.json",
    "MARKET_REPORT_PDF": "phase7_market_report.pdf",
    "MARKET_REPORT_PDF_TH": "phase7_market_report_TH.pdf",
    "MARKET_FACTS": "phase7_market_facts.json",
    "MARKET_QUESTIONS": "phase7_market_questions.json",
    "MARKET_EVIDENCE": "phase7_market_evidence.json",
    "MARKET_FINDINGS": "phase7_market_findings.json",
}
# ชื่อต่อแบรนด์: prefix เดิม -> ค่าใน artifacts (ยาวก่อน กัน phase6_brand_ จับผิดตัว)
OLD_PREFIXES = {
    "BRAND_CATEGORY_CONTEXT_PREFIX": "phase6_brand_category_context_",
    "BRAND_CATEGORY_REPORT_PREFIX": "phase6_brand_category_report_",
    "BRAND_COVERAGE_PREFIX": "phase3_brand_coverage_",
    "BRAND_CONTEXT_PREFIX": "phase6_brand_context_",
    "BRAND_ENRICHMENT_PREFIX": "phase6_brand_enrichment_",
    "BRAND_REPORT_PREFIX": "phase6_brand_report_",
}
TEST_RUN_PREFIXES = ("adhoc_", "dryrun_", "thailand_e2e_", "thailand_test_")


def _stem(name):
    """ชื่อไม่รวมนามสกุลทั้งหมด (x.json.gz -> x)"""
    return name.split(".", 1)[0]


def rename_table():
    """[(ชื่อเดิม, ชื่อใหม่)] ของชื่อเต็ม + [(stem เดิม, stem ใหม่)] สำหรับไฟล์คู่ (.pptx / .html ข้าง PDF)"""
    exact = {old: getattr(artifacts, key) for key, old in OLD_NAMES.items()}
    stems = {_stem(old): _stem(new) for old, new in exact.items() if "." in old}
    return exact, stems


def new_name_for(name, exact, stems):
    if name in exact:
        return exact[name]
    for key, old_prefix in sorted(OLD_PREFIXES.items(), key=lambda kv: -len(kv[1])):
        if name.startswith(old_prefix):
            return getattr(artifacts, key) + name[len(old_prefix):]
    stem, dot, rest = name.partition(".")
    if dot and stem in stems:                    # phase6_trend_report.pptx / .html -> report_trends.pptx
        return f"{stems[stem]}.{rest}"
    return None


def plan_run(run_dir):
    exact, stems = rename_table()
    renames, unknown, clashes = [], [], []
    for p in sorted(run_dir.iterdir()):
        new = new_name_for(p.name, exact, stems)
        if new is None:
            if p.name.startswith("phase"):
                unknown.append(p.name)
            continue
        if new == p.name:
            continue
        if (run_dir / new).exists():
            clashes.append((p.name, new))
            continue
        renames.append((p.name, new))
    return renames, unknown, clashes


def run_dirs(only=None):
    dirs = [d for d in sorted(RUNS_DIR.iterdir()) if d.is_dir() and not d.name.startswith("_")] if RUNS_DIR.exists() else []
    if SCRATCH_DIR.exists():
        dirs += [d for d in sorted(SCRATCH_DIR.iterdir()) if d.is_dir() and d.name.startswith(TEST_RUN_PREFIXES)]
    if only:
        dirs = [d for d in dirs if d.name == only]
        if not dirs:
            raise SystemExit(f"❌ ไม่พบรอบ {only} ใน {RUNS_DIR} หรือรอบทดสอบใน {SCRATCH_DIR}")
    return dirs


def apply(run_dir, renames):
    done = []
    for old, new in renames:
        (run_dir / old).rename(run_dir / new)
        done.append([old, new])
    log_path = run_dir / LOG_FILE
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    log.extend(done)
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(done)


def undo(run_dir):
    log_path = run_dir / LOG_FILE
    if not log_path.exists():
        return 0
    n = 0
    for old, new in reversed(json.loads(log_path.read_text(encoding="utf-8"))):
        if (run_dir / new).exists() and not (run_dir / old).exists():
            (run_dir / new).rename(run_dir / old)
            n += 1
    log_path.unlink()
    return n


def main():
    ap = argparse.ArgumentParser(description="แปลงชื่อไฟล์ในโฟลเดอร์รอบเก่าเป็นชื่อใหม่ (restructure Phase 5)")
    ap.add_argument("--apply", action="store_true", help="เปลี่ยนชื่อจริง (ไม่ใส่ = ดูอย่างเดียว)")
    ap.add_argument("--undo", action="store_true", help="ย้อนกลับจาก _migrated_names.json ของแต่ละรอบ")
    ap.add_argument("--run", default=None, help="เฉพาะรอบนี้")
    args = ap.parse_args()

    total = 0
    for d in run_dirs(args.run):
        if args.undo:
            n = undo(d)
            print(f"{d.name:60s} ย้อนกลับ {n} ไฟล์")
            total += n
            continue
        renames, unknown, clashes = plan_run(d)
        print(f"{d.name:60s} เปลี่ยนชื่อ {len(renames):3d}" + (f" | ไม่รู้จัก {len(unknown)}" if unknown else "")
              + (f" | ชื่อใหม่ซ้ำ {len(clashes)}" if clashes else ""))
        for name in unknown:
            print(f"      ? {name}  (ไม่แตะ)")
        for old, new in clashes:
            print(f"      ! {old} -> {new} มีอยู่แล้ว (ข้าม)")
        if args.apply and renames:
            total += apply(d, renames)
        else:
            total += len(renames)
    verb = "ย้อนกลับ" if args.undo else ("เปลี่ยนชื่อแล้ว" if args.apply else "จะเปลี่ยนชื่อ (dry-run - ใส่ --apply เพื่อทำจริง)")
    print(f"\nรวม {verb} {total} ไฟล์")


if __name__ == "__main__":
    main()
