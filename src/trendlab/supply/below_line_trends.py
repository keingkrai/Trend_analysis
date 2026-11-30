# -*- coding: utf-8 -*-
"""
Phase 3 — ⑫b เทรนด์ที่ไม่อยู่ในรายงาน (คาดว่าโตต่ำกว่าค่ากลางตลาด / จับคู่สินค้าไม่ได้) สำหรับ Excel ของ ⑬ เท่านั้น (2026-11-18)

เจ้าของงานขอให้ Excel ของ ⑬ (phase3_brand_coverage_<แบรนด์>.xlsx) แสดงทุกเทรนด์ของรอบ ไม่ใช่แค่ชุดที่ ⑪ คัดเข้ารายงาน
(เทรนด์ที่คะแนนปีที่ SHORT_YEAR ถึงค่ากลางตลาด) - รายงาน PDF ⑯ ⑰ และ ⑳ ยังใช้ชุดเดิม ไม่เปลี่ยน
สคริปต์นี้ทำงานของ ⑪ + ⑫ ให้เทรนด์ที่เหลือ แล้วเขียน **ไฟล์แยก** (ไม่แตะไฟล์ที่รายงานอ่าน):
  - phase3_below_line_trends.json       : ทุกเทรนด์ที่ไม่อยู่ในรายงาน (อันดับรวมของ ⑥ + จับคู่ได้ไหม) + profile + ผลจับคู่แบบ ⑫ (ไม่มีเหตุผล LLM ต่อสินค้า)
  - phase3_l2_market_map_below_line.json.gz : แผนที่ตลาดระดับหมวด L2 ของเทรนด์เหล่านั้น (เกรดใน Excel เทียบในหมวดเหมือนเทรนด์ในรายงาน)
⑬ อ่านสองไฟล์นี้ต่อเอง (ไม่มีไฟล์ = Excel มีแค่เทรนด์ในรายงานเหมือนเดิม)

จุดเด่น (⑪) ใช้ของเดิมก่อนเสมอ (LLM ตอบต่างทุกครั้ง): ไฟล์นี้ของรอบเดียวกันที่เคยเขียนไว้ / ผลตัดสินของ ⑪ (extra_profiles, checked_trends) /
รอบต้นทางของโหมดอัปเดต - ไม่มีจึงเรียก LLM เทรนด์ละ 1 ครั้ง; เวกเตอร์เทรนด์ใช้ cache ตามข้อความ (embed_trend_texts) ให้ ⑬ ได้เวกเตอร์เดียวกัน
หมวดหลักใช้ไฟล์ labels ร่วมกับ ⑫/⑬ (trend_category) ⑬ จึงได้หมวดเดียวกันเสมอ

ปิดได้ด้วย env TREND_EXCEL_ALL_TRENDS=0 (main.py รันขั้นนี้ต่อจาก ⑫ แบบไม่บังคับ - พัง = Excel มีแค่เทรนด์ในรายงาน)
    python -m trendlab.supply.below_line_trends          (เลือกรอบด้วย TREND_RUN_ID)
"""
import json
from trendlab.core import artifacts  # noqa: E402
import os
import sys
from pathlib import Path

from trendlab.common.bootstrap import OUTPUTS, GROWTH_LINE, SHORT_YEAR  # noqa: E402

BELOW_LINE_FILE = artifacts.BELOW_LINE_TRENDS
BELOW_LINE_MAP_FILE = artifacts.L2_MARKET_MAP_BELOW_LINE
SWITCH_ENV = "TREND_EXCEL_ALL_TRENDS"   # "0" = ไม่ทำ (Excel ⑬ มีแค่เทรนด์ในรายงาน)
REASON_FAILED = "LLM สกัดจุดเด่นไม่สำเร็จ - รัน below_line_trends.py ใหม่"
REASON_NO_CLUSTER = "ไม่พบเทรนด์นี้ในไฟล์สายของรอบ"


def enabled():
    return os.environ.get(SWITCH_ENV, "1").strip() != "0"


def trend_key(stream, trend):
    """คีย์เทรนด์แบบเดียวกับ ⑫ ⑬ ("สาย::เทรนด์")"""
    return f"{stream}::{trend}"


def report_trend_set(highlights):
    """ผล ⑪ -> {(สาย, เทรนด์)} ของเทรนด์ในรายงาน (selected_trends)"""
    return {(s["stream"], s["trend"]) for s in (highlights or {}).get("selected_trends") or []}


def pending_trends(ranked, highlights):
    """ทุกเทรนด์ของ ⑥ (load_ranked_trends) ที่ไม่อยู่ในรายงาน (ไม่อยู่ใน selected_trends ของ ⑪) เรียงตามอันดับรวมของ ⑥"""
    selected = report_trend_set(highlights)
    return sorted((r for r in ranked if (r["stream"], r["trend"]) not in selected), key=lambda r: r["overall_rank"])


def load_below_line(run_dir=None):
    """ไฟล์ของขั้นนี้ในโฟลเดอร์รอบ -> dict หรือ None (ไม่มี/อ่านไม่ได้)"""
    path = Path(run_dir or OUTPUTS) / BELOW_LINE_FILE
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def is_current(below, highlights):
    """ไฟล์ของขั้นนี้เขียนจากชุดเทรนด์ในรายงานชุดเดียวกับผล ⑪ ปัจจุบันไหม (⑪ รันใหม่แล้วชุดเปลี่ยน = ไฟล์เก่า ต้องรันขั้นนี้ใหม่)"""
    if not below:
        return False
    return {tuple(x) for x in below.get("report_trends") or []} == report_trend_set(highlights)


def reusable_below_line(below):
    """ไฟล์ของขั้นนี้ (รอบเดียวกันหรือรอบต้นทาง) -> {(สาย, เทรนด์): profile ที่ใช้ซ้ำได้} - ตัวที่จับคู่ไม่ได้ใช้ profile แทนที่ (เหตุผลเดิม)
    ตัวที่ LLM ล้มเหลว/ไม่พบคลัสเตอร์ไม่ใช้ซ้ำ (ลองใหม่)"""
    from trendlab.supply.extract_trend_highlights import NO_INFO, PROFILE_FIELDS, REASON_CHANNEL, REASON_NO_TEXT, TREND_TYPE_CHANNEL, TREND_TYPE_PRODUCT

    out = {(p.get("stream"), p["trend"]): p for p in (below or {}).get("profiles") or []}
    stub_type = {REASON_CHANNEL: TREND_TYPE_CHANNEL, REASON_NO_TEXT: TREND_TYPE_PRODUCT}
    for t in (below or {}).get("trends") or []:
        key = (t.get("stream"), t.get("trend"))
        if key not in out and not t.get("matchable") and t.get("reason") in stub_type:
            out[key] = {"trend": t["trend"], "stream": t["stream"], "trend_type": stub_type[t["reason"]],
                        **{field: NO_INFO for field in PROFILE_FIELDS}}
    return out


def reusable_profiles(run_dir, source_dir=None):
    """profile ที่ใช้ซ้ำได้ (ไม่เรียก LLM) เรียงความสำคัญ: ไฟล์ขั้นนี้ของรอบนี้ > ผล ⑪ ของรอบนี้ (profiles + extra_profiles + ผลตัดสินจับคู่ไม่ได้)
    > ไฟล์ขั้นนี้ของรอบต้นทาง > ผล ⑪ ของรอบต้นทาง (โหมดอัปเดต)"""
    from trendlab.supply.extract_trend_highlights import load_reusable_profiles

    out = {}
    for d in [x for x in (source_dir, run_dir) if x]:   # ตัวหลังทับตัวแรก = รอบนี้ชนะรอบต้นทาง
        out.update(load_reusable_profiles(Path(d)))
        out.update(reusable_below_line(load_below_line(d)))
    return out


def decide_trends(pending, clusters, reusable, build_profile, exclusion_reason_of, log=print):
    """เทรนด์ที่ไม่อยู่ในรายงาน -> (trends, profiles, n_llm): trends = [{overall_rank, stream, trend, growth_short, growth_long, matchable, reason}]
    ตามลำดับเดิม, profiles = profile ของตัวที่จับคู่ได้ - LLM ล้มเหลว = จับคู่ไม่ได้พร้อมเหตุผล REASON_FAILED (ไม่หยุดทั้งขั้น)"""
    trends, profiles, n_llm = [], [], 0
    for item in pending:
        key = (item["stream"], item["trend"])
        row = {k: item.get(k) for k in ("overall_rank", "stream", "trend", "growth_short", "growth_long")}
        cluster = clusters.get(key)
        if cluster is None:
            trends.append({**row, "matchable": False, "reason": REASON_NO_CLUSTER})
            log(f"  ⚠️ #{item['overall_rank']} {item['trend']}: {REASON_NO_CLUSTER}")
            continue
        reused = reusable.get(key)
        try:
            profile = build_profile(item, cluster, reused)
        except Exception as e:   # noqa: BLE001 - LLM/parse ล้มเหลวของเทรนด์เดียว ไม่ทำให้เทรนด์อื่นหาย
            trends.append({**row, "matchable": False, "reason": REASON_FAILED})
            log(f"  ❌ #{item['overall_rank']} {item['trend']}: {str(e)[:200]}")
            continue
        n_llm += not reused
        reason = exclusion_reason_of(profile)
        trends.append({**row, "matchable": reason is None, "reason": reason})
        if reason is None:
            profiles.append(profile)
        log(f"  {'↺' if reused else '✎'} #{item['overall_rank']} {item['trend']}: "
            + ("จับคู่สินค้าได้" if reason is None else f"จับคู่สินค้าไม่ได้ - {reason}"))
    return trends, profiles, n_llm


def match_profiles(profiles, df=None):
    """profile ของเทรนด์ที่จับคู่ได้ -> (results, n_market): จับคู่กับสินค้าทั้งตลาดแบบ ⑫ (similarity + หมวดหลัก + by_category) และเขียนแผนที่ L2
    แยกไฟล์ (BELOW_LINE_MAP_FILE) - ไม่เรียก LLM เขียนเหตุผลต่อสินค้า (Excel ไม่ใช้ match_reason ของตลาด); เวกเตอร์สินค้าจาก checkpoint ของ ⑫"""
    from trendlab.sources.catalogs.euromonitor_mapping import load_catalog
    from trendlab.supply.match_supply import build_trend_matchable_text
    from trendlab.supply.trend_category import main_categories
    from trendlab.supply.unit_price_tiers import market_tiers
    from trendlab.supply.validate_at_scale_nvidia import (MAIN_CATEGORY_LABELS, TOP_K, apply_main_category, embed_all_products, embed_trend_texts,
                                          product_groups, score_products, subgroup_sizes, write_l2_map)

    df = load_catalog() if df is None else df
    product_embeddings = embed_all_products(df)
    groups = product_groups(df)
    group_sizes, sub_sizes = groups.value_counts().to_dict(), subgroup_sizes(df)
    tier_recs, tier_key, _ = market_tiers(df)
    texts = {trend_key(p.get("stream", "?"), p["trend"]): build_trend_matchable_text(p) for p in profiles}
    vectors = embed_trend_texts(list(texts.values()))
    by_key = {trend_key(p.get("stream", "?"), p["trend"]): p for p in profiles}
    results, entries = {}, {}
    for key, profile in by_key.items():
        scored = score_products(vectors[texts[key]], df, product_embeddings, groups, tier_recs)
        entries[key] = (profile, scored)
        results[key] = {"trend_name": profile["trend"], "stream": profile.get("stream", "?"), "top_matches": scored[:TOP_K],
                        "n_products_compared": len(scored),
                        "similarity_stats": {"max": round(max(s["similarity"] for s in scored), 4),
                                             "min": round(min(s["similarity"] for s in scored), 4),
                                             "mean": round(sum(s["similarity"] for s in scored) / len(scored), 4)}}
    decisions = main_categories(entries, MAIN_CATEGORY_LABELS)
    for key, (profile, scored) in entries.items():
        apply_main_category(results[key], decisions[key], scored, group_sizes, sub_sizes, tier_key)
        print(f"  ✓ {profile['trend']}: หมวดหลัก {decisions[key]['category']} ({decisions[key]['source']})")
    write_l2_map(df, groups, tier_recs, entries, decisions, path=OUTPUTS / BELOW_LINE_MAP_FILE)
    for r in results.values():
        for m in r["top_matches"]:
            m.pop("_idx", None)
            m["match_reason"] = None   # ไม่ได้ถาม LLM (schema เดียวกับ ⑫)
    return results, len(df)


def main():
    print("=" * 70)
    print("Phase 3 ⑫b — เทรนด์ที่ไม่อยู่ในรายงาน (สำหรับ Excel ของ ⑬ เท่านั้น)")
    print("=" * 70)
    if not enabled():
        print(f"⏭️ {SWITCH_ENV}=0 - ข้าม (Excel ⑬ มีแค่เทรนด์ในรายงาน)")
        return 0
    from trendlab.common.bootstrap import load_ranked_trends, refresh_source_dir
    from trendlab.supply.extract_trend_highlights import HIGHLIGHTS_FILE, build_profile, exclusion_reason_of, load_all_clusters
    from trendlab.sources.catalogs.euromonitor_mapping import load_catalog
    from trendlab.supply.validate_at_scale_nvidia import RESULT_PATH

    hl_path = OUTPUTS / HIGHLIGHTS_FILE
    if not hl_path.exists():
        raise SystemExit(f"❌ ไม่มี {hl_path.name} - รัน ⑪ ก่อน")
    highlights = json.loads(hl_path.read_text(encoding="utf-8"))
    pending = pending_trends(load_ranked_trends(), highlights)
    print(f"เทรนด์ในรายงาน {len(report_trend_set(highlights))} - ไม่อยู่ในรายงาน {len(pending)} เทรนด์ (เส้นค่ากลางตลาด {GROWTH_LINE} ปีที่ {SHORT_YEAR})")

    df = load_catalog()
    n_report_market = None
    if RESULT_PATH.exists():
        n_report_market = json.loads(RESULT_PATH.read_text(encoding="utf-8")).get("n_products_total")
    if n_report_market and n_report_market != len(df):
        # ตลาดเปลี่ยนหลัง ⑫ ของรอบนี้ - อันดับ/เกรดของเทรนด์ใต้เส้นจะเทียบคนละตลาดกับเทรนด์ในรายงาน
        raise SystemExit(f"❌ ตลาดตอนนี้ {len(df):,} SKU แต่ ⑫ ของรอบนี้เทียบ {n_report_market:,} SKU - ไม่บันทึก (รัน ⑫ ใหม่ก่อน)")

    clusters = {(c["stream"], c.get("Trend Name")): c for c in load_all_clusters()}
    trends, profiles, n_llm = decide_trends(pending, clusters, reusable_profiles(OUTPUTS, refresh_source_dir()),
                                            build_profile, exclusion_reason_of)
    print(f"จุดเด่น: ใช้ของเดิม {len(trends) - n_llm - sum(t['reason'] in (REASON_FAILED, REASON_NO_CLUSTER) for t in trends)} / "
          f"เรียก LLM {n_llm} - จับคู่ได้ {len(profiles)}/{len(trends)} เทรนด์")
    out = {
        "_note": "⑫b เทรนด์ที่ไม่อยู่ในรายงาน (ใต้ค่ากลางตลาด / จับคู่สินค้าไม่ได้) - ใช้ใน Excel ของ ⑬ เท่านั้น ไม่ใช่รายงาน PDF; "
                 "results = ผลจับคู่แบบ ⑫ (ไม่มีเหตุผล LLM ต่อสินค้า)",
        "growth_line": GROWTH_LINE, "short_year": SHORT_YEAR, "n_products_total": len(df),
        "report_trends": sorted([list(k) for k in report_trend_set(highlights)]),
        "trends": trends, "profiles": profiles, "results": {}, "matched": False,
        "n_llm_profiles": n_llm,
    }
    path = OUTPUTS / BELOW_LINE_FILE
    # บันทึกจุดเด่นก่อนจับคู่ - embedding พัง (เช่น API ปิดโมเดล) รันซ้ำแล้วใช้จุดเด่นชุดนี้ ไม่เรียก LLM ใหม่; matched=False = ⑬ ยังไม่ใช้
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    if profiles:
        out["results"], _ = match_profiles(profiles, df)
    else:   # ไม่มีเทรนด์ให้จับคู่ - ลบแผนที่เก่า (ถ้ามี) กัน ⑬ อ่านของรอบก่อน
        (OUTPUTS / BELOW_LINE_MAP_FILE).unlink(missing_ok=True)
    out["matched"] = True
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ Saved -> {path}")
    failed = [t["trend"] for t in trends if t["reason"] in (REASON_FAILED, REASON_NO_CLUSTER)]
    if failed:
        print(f"⚠️ ทำไม่สำเร็จ {len(failed)} เทรนด์ (Excel แสดงเป็นจับคู่ไม่ได้): {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
