# -*- coding: utf-8 -*-
"""อันดับเทรนด์จาก ⑥ (load_ranked_trends) + คัด Top N + เทรนด์ระยะสั้น/ระยะยาวที่เกินเส้นตลาด

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""
import json
import os
from pathlib import Path

from trendlab.core import artifacts
from trendlab.core.run_context import OUTPUTS

# ---------------------------------------------------------------------------
# 🆕 (2026-09-16) Top N เทรนด์ที่ใช้ต่อหลังพยากรณ์ - เจ้าของงานเลือกทาง B: ①-⑦ และ ⑥ ยังทำครบทุกเทรนด์
# (สายละ 5 = 15) เพราะต้องพยากรณ์ก่อนถึงจะรู้ว่าเทรนด์ไหนมาแรง แล้วตั้งแต่ ⑪ เป็นต้นไป (⑪ ⑫ ⑬ รายงาน
# และ bump chart ใน trend.ipynb) ใช้เฉพาะ N อันดับแรกตาม Rank Score ของ ⑥ (🆕 2026-09-30: คะแนนการเติบโตปีที่ 1
# แทน Z_Delta + โบนัสยืนยันข้ามสาย - ดู GROWTH_LINE ด้านล่าง)
# ชุดเดียวกันทั้งหมด - เดิมรายงานใช้ทั้ง 15 ส่วน notebook คัด 10 ตัวด้วยอันดับ z-score ปีสุดท้าย ตรงกันแค่
# 6/10 (ตรวจกับรอบ 2026-09-16) เลยต้องมีเกณฑ์คัดเดียวที่ทุกขั้นเรียกใช้ร่วมกัน
# ---------------------------------------------------------------------------
TOP_N_TRENDS_DEFAULT = 10
RANK_SCORE_FILE = artifacts.RANK_SCORE
# 🆕 (2026-09-30) เกณฑ์หลักเปลี่ยนจาก Z_Delta เป็นคะแนนการเติบโต (rank_trends.py / growth_score.py) และเจ้าของงานตกลง:
# หน้ารายละเอียดทำเฉพาะเทรนด์ที่คะแนนปีที่ 1 ถึงค่ากลางตลาด (GROWTH_LINE) และจับคู่สินค้าได้ ไม่เกิน N ตัว ส่วนหน้า
# Top 5 ระยะสั้น/ระยะยาวเลือกจากทุกเทรนด์ที่จับคู่สินค้าได้ (ไม่ใช่แค่ชุดที่มีหน้ารายละเอียด)
GROWTH_LINE = 0.5            # ต้องตรงกับ growth_score.GROWTH_LINE
TOP_K_PER_HORIZON = 5        # หน้า Top 5 ระยะสั้น/ระยะยาวของรายงาน
# 🆕 (2026-10-02) เจ้าของงานกำหนด ระยะสั้น = 2 ปี, ระยะยาว = 5 ปี: เส้นแบ่ง/หน้ารายละเอียด/Top 5 ระยะสั้นใช้คะแนนปีที่ 2,
# Top 5 ระยะยาวใช้ปีที่ 5 · 🆕 (2026-10-19) ระยะสั้นเปลี่ยนเป็น 3 ปี - ค่าอยู่ที่ common/horizons.py ที่เดียว
# (rank_trends.RANK_YEAR, report_data.SHORT_YEAR / LONG_YEAR, market_overview, brand_data อ่านจากที่เดียวกัน)
from trendlab.common.horizons import LONG_YEAR, SHORT_YEAR  # noqa: E402,F401


def get_top_n_trends():
    """จำนวนเทรนด์ที่ใช้ต่อหลังพยากรณ์ - อ่านจาก env TREND_TOP_N (main.py ถามแล้วตั้งให้ทุกขั้น) ไม่มีหรือ
    ไม่ใช่จำนวนเต็มบวก = TOP_N_TRENDS_DEFAULT (รันสคริปต์เดี่ยวๆ ก็ได้ค่าเดียวกับค่าเริ่มต้นของ main.py)"""
    raw = (os.getenv("TREND_TOP_N") or "").strip()
    if not raw:
        return TOP_N_TRENDS_DEFAULT
    try:
        n = int(raw)
    except ValueError:
        n = 0
    if n < 1:
        print(f"  ⚠️ TREND_TOP_N='{raw}' ไม่ใช่จำนวนเต็มบวก - ใช้ค่าเริ่มต้น {TOP_N_TRENDS_DEFAULT}")
        return TOP_N_TRENDS_DEFAULT
    return n


def load_ranked_trends(rank_path=None):
    """ทุกเทรนด์จากผล ⑥ (rank_trends.py) เรียงตาม Overall Rank - คืน list:
    [{"overall_rank", "stream", "trend", "rank_score", "mode", "growth_short", "growth_long"}, ...]

    ไม่มีไฟล์ของ ⑥ = หยุดพร้อมบอกให้รัน ⑥ ก่อน (ไม่แอบกลับไปใช้ทุกเทรนด์เงียบๆ เพราะผลจะไม่ตรงกับที่
    ผู้ใช้ตั้ง N ไว้)"""
    path = Path(rank_path) if rank_path else OUTPUTS / RANK_SCORE_FILE
    if not path.exists():
        raise SystemExit(f"❌ ไม่มี {path.name} - ต้องรัน ⑥ rank_trends.py ก่อน (ใช้คัด Top N เทรนด์)")
    with open(path, encoding="utf-8") as f:
        rows = sorted(json.load(f), key=lambda r: r["Overall Rank"])
    if not rows:
        raise SystemExit(f"❌ {path.name} ไม่มีเทรนด์เลย - ตรวจผล ⑥ ก่อน")
    return [{"overall_rank": int(r["Overall Rank"]), "stream": r["Stream"], "trend": r["Trend Name"],
             "rank_score": r.get("Rank Score"), "mode": r.get("Mode"),
             # 🆕 (2026-09-30) คะแนนการเติบโตระยะสั้น/ระยะยาวแทน Z_Delta (ไม่มีในผล ⑥ รอบก่อนเปลี่ยนเกณฑ์ -> None)
             # 🆕 (2026-10-02) ปีที่ SHORT_YEAR / LONG_YEAR (เดิมปีที่ 1 / 3)
             "growth_short": r.get(f"Growth_Y{SHORT_YEAR}"), "growth_long": r.get(f"Growth_Y{LONG_YEAR}")}
            for r in rows]


def select_top_trends(n=None, rank_path=None):
    """เทรนด์ N อันดับแรกตาม Rank Score ของ ⑥ (ยังไม่ได้ดูว่ามีข้อมูลให้จับคู่สินค้าไหม - ⑪ ใช้
    collect_top_n_with_matchable_data() แทนเพื่อข้ามตัวที่ข้อมูลไม่พอ) - ถ้า N มากกว่าจำนวนเทรนด์ที่มีจะคืน
    ทั้งหมดพร้อมบอก, ถ้าอันดับยังเป็นโหมด preliminary (ไม่มีคะแนนการเติบโตจริง) จะเตือนให้เห็น"""
    n = n or get_top_n_trends()
    ranked = load_ranked_trends(rank_path)
    if n > len(ranked):
        print(f"  ℹ️ ขอ Top {n} แต่มีเทรนด์ทั้งหมด {len(ranked)} ตัว - ใช้ทั้งหมด")
    picked = ranked[:n]
    preliminary = [r["trend"] for r in picked if not str(r.get("mode") or "").startswith("final")]
    if preliminary:
        print(f"  ⚠️ {len(preliminary)} เทรนด์ใน Top {n} ยังจัดอันดับแบบ preliminary (ไม่มีคะแนนการเติบโต ใช้ขนาด"
              f"คลัสเตอร์แทน): {preliminary}")
    return picked


def collect_top_n_with_matchable_data(ranked, make_profile, exclusion_reason, n):
    """🆕 (2026-09-16) เดินตามอันดับ (ranked จาก load_ranked_trends) สร้างจุดเด่นทีละเทรนด์ด้วย
    make_profile(item) แล้วเก็บเฉพาะตัวที่ exclusion_reason(profile) คืน None จนได้ครบ n ก็หยุด (ไม่เรียก
    LLM เกินจำเป็น) - exclusion_reason คืนข้อความเหตุผลถ้าไม่ควรนับเข้า Top N - เจ้าของงานเลือก: เทรนด์ที่
    จับคู่สินค้าไม่ได้ (⑪ ระบุว่าเป็นประเภทช่องทาง/พฤติกรรมการซื้อ หรือข้อมูลไม่พอทุกช่องที่ใช้จับคู่) ไม่นับเข้า
    Top N แล้วเลื่อนอันดับถัดไปขึ้นมาแทน ให้รายงาน/กราฟได้ N ตัวที่จับคู่สินค้าได้ครบทุกตัว

    ตัดสินจากผลของ ⑪ ไม่ใช่จากช่องส่วนผสม/ประโยชน์ของข้อมูลต้นทางที่ว่าง - ตรวจกับรอบ 2026-09-16 แล้ว
    ถ้าใช้ช่องต้นทางจะตัดอันดับ 1 (Pregnancy-Safe Dermocosmetics) ทิ้งผิดๆ ทั้งที่ ⑪ สกัดจุดเด่นจากช่อง
    กลุ่มเป้าหมายได้และจับคู่สินค้าได้จริง

    make_profile ที่ raise = ล้มเหลวทางเทคนิค เก็บลง failed แยกจาก excluded (ไม่ใช่ "ข้อมูลไม่พอ") -
    ผู้เรียกควรหยุดให้รันใหม่ เพราะถ้าปล่อยผ่าน ชุด Top N จะเปลี่ยนเพราะ error ชั่วคราวไม่ใช่เพราะข้อมูล

    คืน (selected, profiles, excluded, failed) - selected/excluded/failed เป็น item จาก ranked"""
    selected, profiles, excluded, failed = [], [], [], []
    for item in ranked:
        if len(selected) >= n:
            break
        try:
            profile = make_profile(item)
        except Exception as e:
            failed.append({**item, "error": str(e)[:300]})
            continue
        reason = exclusion_reason(profile)
        if reason:
            excluded.append({**item, "reason": reason})
            continue
        # top_rank = อันดับภายในชุด Top N (1..N) ใช้แสดงผลทุกที่ - overall_rank ยังเก็บอันดับเดิมจาก ⑥ ที่จัดกับ
        # ทุกเทรนด์ไว้ตรวจย้อน (เมื่อมีตัวถูกข้าม เลข overall_rank จะกระโดด เช่น 1,2,3,5,...,11 จึงไม่ควรเอาไปแสดง)
        selected.append({**item, "top_rank": len(selected) + 1})
        profiles.append(profile)
    return selected, profiles, excluded, failed


def collect_detail_and_top_k(ranked, make_profile, exclusion_reason, n, k=TOP_K_PER_HORIZON, line=GROWTH_LINE):
    """🆕 (2026-09-30) ชุดเทรนด์ที่ ⑪ ต้องตัดสินว่าจับคู่สินค้าได้ไหม ตามเกณฑ์ใหม่ของรายงาน (ดู GROWTH_LINE):
    1. หน้ารายละเอียด (selected): เดินตามอันดับของ ⑥ เฉพาะเทรนด์ที่คะแนนระยะสั้น (ปีที่ SHORT_YEAR) ถึง line จนได้ n ตัว
       ที่จับคู่ได้
       - ผล ⑥ รอบก่อนเปลี่ยนเกณฑ์ (ไม่มีคะแนนการเติบโตเลย) ใช้ทุกเทรนด์ เหมือน collect_top_n_with_matchable_data
    2. Top k ระยะสั้น/ระยะยาว: เดินตามคะแนนปีที่ SHORT_YEAR และ LONG_YEAR ของทุกเทรนด์ จนเจอ k ตัวที่จับคู่ได้ในแต่ละลำดับ
       - เทรนด์ที่ได้จากขั้นนี้แต่อยู่ใต้เส้นไม่มีหน้ารายละเอียด แค่รู้ว่าจับคู่ได้ (รายงานใช้ในหน้า Top 5)
    แต่ละเทรนด์ถูกตัดสินครั้งเดียว (make_profile เรียก LLM) - ข้อ 2 ส่วนใหญ่ใช้ผลที่ตัดสินไว้แล้วในข้อ 1

    make_profile / exclusion_reason ใช้แบบเดียวกับ collect_top_n_with_matchable_data (raise = ล้มเหลวทางเทคนิค)
    คืน dict: selected (มี top_rank 1..), profiles (ของ selected ตามลำดับ), extra_profiles (จับคู่ได้แต่ไม่มีหน้า
    รายละเอียด), excluded, failed, checked (ทุกเทรนด์ที่ตัดสินสำเร็จ: overall_rank, stream, trend, matchable, reason)"""
    results = {}  # (stream, trend) -> ("ok", profile) | ("excluded", เหตุผล) | ("failed", ข้อความ error)

    def check(item):
        key = (item["stream"], item["trend"])
        if key not in results:
            try:
                profile = make_profile(item)
            except Exception as e:
                results[key] = ("failed", str(e)[:300])
            else:
                reason = exclusion_reason(profile)
                results[key] = ("excluded", reason) if reason else ("ok", profile)
        return results[key]

    has_growth = any(r.get("growth_short") is not None for r in ranked)
    pool = ([r for r in ranked if r.get("growth_short") is not None and r["growth_short"] >= line]
            if has_growth else ranked)
    selected, profiles = [], []
    for item in pool:
        if len(selected) >= n:
            break
        status, value = check(item)
        if status == "ok":
            selected.append({**item, "top_rank": len(selected) + 1})
            profiles.append(value)

    if has_growth:
        for field in ("growth_short", "growth_long"):
            order = sorted((r for r in ranked if r.get(field) is not None),
                           key=lambda r: (-r[field], r["overall_rank"]))
            found = 0
            for item in order:
                if found >= k:
                    break
                found += check(item)[0] == "ok"

    by_key = {(r["stream"], r["trend"]): r for r in ranked}
    selected_keys = {(s["stream"], s["trend"]) for s in selected}
    done = sorted(results.items(), key=lambda kv: by_key[kv[0]]["overall_rank"])
    return {
        "selected": selected,
        "profiles": profiles,
        "extra_profiles": [v for key, (s, v) in done if s == "ok" and key not in selected_keys],
        "excluded": [{**by_key[key], "reason": v} for key, (s, v) in done if s == "excluded"],
        "failed": [{**by_key[key], "error": v} for key, (s, v) in done if s == "failed"],
        "checked": [{"overall_rank": by_key[key]["overall_rank"], "stream": key[0], "trend": key[1],
                     "matchable": s == "ok", "reason": v if s == "excluded" else None}
                    for key, (s, v) in done if s != "failed"],
    }
