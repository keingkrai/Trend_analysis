# -*- coding: utf-8 -*-
"""
⑯ PDF Report — รายงานเทรนด์ฉบับ PDF 2 ภาษา (อังกฤษ + ไทย, สไลด์ 16:9 ตามแบบรายงาน Trend Hunter) จากผลรัน 1 รอบ

อ่านผลที่มีอยู่แล้วในโฟลเดอร์รอบ (⑥ ⑦ ⑧-⑨ ⑪ ⑫ ⑭-⑮) มาจัดหน้าอย่างเดียว - ไม่เกี่ยวกับ ⑬ (การเทียบแบรนด์) เลย - ตัวเลขทุกตัวมาจากไฟล์ผลรัน
ส่วนที่เรียก LLM มีแค่งานภาษา (enrich.py) ซึ่ง cache ไว้แล้วไม่เรียกซ้ำ:
    อังกฤษ - เรียบเรียงจุดเด่นเทรนด์ (⑪ ที่เป็นภาษาไทย) เป็นภาษาอังกฤษ
    ไทย    - เขียนข้อความต่อเทรนด์เป็นภาษาไทย + แปลบทวิเคราะห์ภาษาอังกฤษ (Takeaway/STEPIC/Personas/...) และเหตุผลจับคู่สินค้า
ข้อความตายตัวของทั้ง 2 ภาษาอยู่ใน i18n.py (เทมเพลตเดียวกัน)

ผลลัพธ์ในโฟลเดอร์รอบ:
    report_trends.pdf              รายงานภาษาอังกฤษ
    report_trends_TH.pdf           รายงานภาษาไทย
    report_context.json           ข้อมูลทั้งหมดที่ใช้สร้างรายงาน ทั้ง 2 ภาษา (ไว้ตรวจย้อนหลัง/ดีบัก)
    report_enrichment.json        cache ข้อความภาษาอังกฤษจาก LLM
    report_enrichment_TH.json     cache ข้อความ/คำแปลภาษาไทยจาก LLM

Usage:
    python -m trendlab.reports.trend.build_pdf_report                  # ถามว่าจะใช้รอบไหน (Enter = ล่าสุด)
    python -m trendlab.reports.trend.build_pdf_report --run <ชื่อรอบ>
    python -m trendlab.reports.trend.build_pdf_report --run <ชื่อรอบ> --lang th   # เฉพาะฉบับภาษาไทย
    python -m trendlab.reports.trend.build_pdf_report --run <ชื่อรอบ> --no-llm    # ไม่เรียก LLM เลย
main.py เรียกขั้นนี้ให้เองท้ายไปป์ไลน์ โดยส่ง TREND_RUN_ID มาทาง env (ได้ทั้ง 2 ภาษา)
"""
import argparse
from trendlab.core import artifacts  # noqa: E402
import json
import os
from datetime import datetime
from pathlib import Path
from trendlab.core.paths import CACHE_DIR, MARKET_CSV, PROJECT_ROOT, RUNS_DIR  # noqa: E402

OUTPUT_ROOT = RUNS_DIR
BRANDING_FILE = PROJECT_ROOT / "config" / "report_branding.json"
PRODUCT_CSV = Path(os.environ.get("TREND_MARKET_CSV") or MARKET_CSV)   # ตลาด Konvy + Boots ตั้งแต่ 2026-11-05, + Sasa ตั้งแต่ 2026-11-12, กลับเป็น Konvy ล้วน 2026-11-24 (เจ้าของงานสั่งถอด Boots + Sasa; Konvy ล้วนก่อน 11-05 ด้วย; Eve and Boy ถอดออก 2026-10-19; ไฟล์เดิมชื่อ market_product.csv) - ต้องตรงกับ euromonitor_mapping.CSV_PATH
IMAGE_CACHE = CACHE_DIR / "product_images"

PDF_FILES = {"en": artifacts.TREND_REPORT_PDF, "th": artifacts.TREND_REPORT_PDF_TH}
CONTEXT_FILE = artifacts.REPORT_CONTEXT
ENRICH_FILES = {"en": artifacts.REPORT_ENRICHMENT, "th": artifacts.REPORT_ENRICHMENT_TH}
LANG_LABELS = {"en": "ภาษาอังกฤษ", "th": "ภาษาไทย"}

from trendlab.reports.trend.report_data import HIGHLIGHTS_FILE, build_context, read_json  # noqa: E402

DEFAULT_BRANDING = {"company_name": "S & J International Enterprises Public Company Limited", "logo_path": "src/trendlab/reports/assets/logo.png", "logo_for_dark_bg": True,
                    "prepared_by": "", "accent_color": "#E8611A"}


def list_runs():
    """รอบที่ทำรายงานได้ = มีผล ⑪ (ชุด Top N) - ข้ามโฟลเดอร์ขึ้นต้นด้วย "_" ตามกติกาใน output/README.md"""
    runs = [d for d in OUTPUT_ROOT.iterdir()
            if d.is_dir() and not d.name.startswith("_") and (d / HIGHLIGHTS_FILE).exists()] if OUTPUT_ROOT.exists() else []
    return sorted(runs, key=lambda d: (d / HIGHLIGHTS_FILE).stat().st_mtime, reverse=True)


def choose_run(run_name):
    """--run > TREND_RUN_ID (ตั้งโดย main.py) > ถามเลือก (Enter/ไม่มีคนตอบ = รอบล่าสุด)"""
    run_name = run_name or os.environ.get("TREND_RUN_ID")
    if run_name:
        # "_legacy_flat" = ชุดข้อมูลเก่าที่วางแบนๆ ที่ output/ ตรงๆ (sentinel เดียวกับ bootstrap.py / main.py โหมด 2)
        run_dir = OUTPUT_ROOT if run_name == "_legacy_flat" else OUTPUT_ROOT / run_name
        if not (run_dir / HIGHLIGHTS_FILE).exists():
            raise SystemExit(f"❌ รอบ '{run_name}' ไม่มี {HIGHLIGHTS_FILE} - ต้องรันไปป์ไลน์ถึง ⑪ ก่อน")
        return run_dir
    runs = list_runs()
    if not runs:
        raise SystemExit(f"❌ ไม่พบรอบที่มี {HIGHLIGHTS_FILE} ใน {OUTPUT_ROOT}")
    print("\nเลือกรอบรันที่จะทำรายงาน PDF:")
    for i, run in enumerate(runs, 1):
        print(f"  {i}. {run.name}{'  ← ล่าสุด' if i == 1 else ''}")
    try:
        raw = input(f"เลือกหมายเลข [1-{len(runs)}] (Enter = 1): ").strip()
    except (EOFError, OSError):
        raw = ""
    return runs[int(raw) - 1] if raw.isdigit() and 1 <= int(raw) <= len(runs) else runs[0]


def load_branding():
    brand = {**DEFAULT_BRANDING, **{k: v for k, v in (read_json(BRANDING_FILE) or {}).items() if not k.startswith("_")}}
    from trendlab.reports.shared.assets import file_data_uri
    logo_path = brand.get("logo_path")
    brand["logo"] = file_data_uri(PROJECT_ROOT / logo_path) if logo_path else None
    if logo_path and not brand["logo"]:
        print(f"  ⚠️ ไม่พบไฟล์โลโก้ {PROJECT_ROOT / logo_path} - ใช้ชื่อบริษัทแทน")
    return brand


def import_bootstrap():
    """import bootstrap หลังตั้ง TREND_RUN_ID แล้ว (OUTPUTS + manifest ผูกกับรอบที่เลือก) - พังก็ไปต่อได้
    แค่ไม่มี LLM และไม่บันทึก manifest (เช่น เครื่องที่ไม่มีคีย์ API ใน .env)"""
    try:
        from trendlab.common import bootstrap
        return bootstrap
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠️ import common.bootstrap ไม่ได้ ({type(e).__name__}: {str(e)[:150]}) - ข้ามส่วนที่ใช้ LLM")
        return None


def _fmt_counts(counts):
    return ", ".join(f"{n} {src}" for src, n in counts.items())


def make_llm_call(bs):
    """ฟังก์ชันเรียก LLM (โมเดลของ tf ปัจจุบัน - ใช้ภายใน `with bs.use_bedrock():`) ตอบเป็น JSON - ใช้ร่วมกับ ⑰"""
    def llm_call(system, user, max_tokens=900):
        response = bs.tf.client.chat.completions.create(
            model=bs.tf.MODEL_NAME_META,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0, max_tokens=max_tokens, response_format={"type": "json_object"},
        )
        return response.choices[0].message.content
    return llm_call


def enrich(ctx, run_dir, bs, langs, use_llm, refresh):
    """ข้อความจาก LLM ของทุกภาษาที่เลือก (ใช้ cache ก่อน) - เข้า Bedrock ครั้งเดียวทั้งหมด
    คืน {ภาษา: ข้อความสรุปแหล่งที่มา} ไว้พิมพ์ในหน้า Notes ของรายงานภาษานั้น"""
    from trendlab.reports.shared.enrich import (condense_means_end, condense_report_texts, enrich_trends, plain_report_texts_en,
                        translate_report_texts)
    from trendlab.reports.trend.trend_links import link_trends
    from trendlab.reports.category_dive.dive_text import describe_dive
    from trendlab.reports.trend.talk_topics import describe_topics
    from trendlab.reports.trend.trend_talk import describe_trends

    # cache ภาษาอังกฤษโหลดเสมอ - ผลย่อหน้า STEPIC/Signals (ภาษาอังกฤษ) เก็บในไฟล์นี้ และฉบับไทยแปลจากฉบับย่อนั้น
    # (Means-End 3 บรรทัดและ heatmap แรงขับ/persona ก็เก็บที่ไฟล์นี้ - ได้ผลทั้ง 2 ภาษาจากการเรียกครั้งเดียว)
    caches = {lang: read_json(run_dir / ENRICH_FILES[lang]) or {} for lang in dict.fromkeys(["en", *langs])}
    sources = {}

    def run(llm_call, parse):
        condensed = condense_report_texts(ctx, caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
        print(f"  ย่อข้อความหน้า STEPIC / Signals: {_fmt_counts(condensed) or '-'}")
        # 🆕 (2026-10-12) takeaway / market summary / personas ฉบับอังกฤษเป็นภาษาง่าย - ก่อนแปลไทยและก่อน heatmap แรงขับ/persona
        plain = plain_report_texts_en(ctx, caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
        print(f"  ข้อความระดับรายงาน (อังกฤษ) ภาษาง่าย: {_fmt_counts(plain) or '-'}")
        ladder = condense_means_end(ctx["trends"], caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
        print(f"  Means-End 3 บรรทัด: {_fmt_counts(ladder) or '-'}")
        # หลังย่อ STEPIC แล้ว - จับคู่กับหัวข้อ/สรุปฉบับเดียวกับที่แสดงในรายงาน
        links = link_trends(ctx, caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
        print(f"  heatmap แรงขับ{' / persona' if ctx.get('personas') else ''}: {_fmt_counts(links) or '-'}")
        # 🆕 (2026-10-28) กล่อง "คนกำลังค้นหาอะไร" ของหน้าเทรนด์ (รอบสาย Search) - คำค้นจริง + หัวข้อ 2 ภาษาที่โค้ดตรวจแล้ว
        talk = describe_trends(ctx, caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
        if talk or any(t.get("talk_searches") for t in ctx["trends"]):
            print(f"  คนกำลังค้นหาอะไร (ต่อเทรนด์): {_fmt_counts(talk) or '-'}")
        # 🆕 (2026-10-28) ส่วนที่ 2 เจาะรายหมวดของ Google (รอบสาย Search): ประโยคอธิบายหัวข้อ 2 ภาษา - คำค้นจริงล้วน โค้ดตรวจทุกประโยค (dive_text.py)
        if ctx.get("dive"):
            dive_counts = describe_dive(ctx["dive"], caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
            print(f"  เจาะรายหมวด (ประโยคอธิบายหัวข้อ): {_fmt_counts(dive_counts) or '-'}")
        # 🆕 (2026-11-03) หน้า "ผู้คนกำลังพูดถึงอะไรบ้าง": รวมกลุ่มหัวข้อข้ามหมวดของ Google เป็นหัวข้อใหญ่ - LLM จัดกลุ่ม/ตั้งชื่อ 2 ภาษา ตัวเลขนับด้วยโค้ด (talk_topics.py)
        if ctx.get("talk"):
            topic_counts = describe_topics(ctx["talk"], run_dir, caches["en"], llm_call=llm_call, parse=parse, refresh=refresh)
            print(f"  ผู้คนกำลังพูดถึงอะไรบ้าง (หัวข้อใหญ่ข้ามหมวด): {_fmt_counts(topic_counts) or '-'}")
        for lang in langs:
            _, counts = enrich_trends(ctx["trends"], caches[lang], llm_call=llm_call, parse=parse,
                                      refresh=refresh, lang=lang)
            sources[lang] = _fmt_counts(counts)
            if lang == "th":
                ctx["th"], _, report_counts = translate_report_texts(ctx, caches["th"], llm_call=llm_call,
                                                                     parse=parse, refresh=refresh)
                sources[lang] = f"เทรนด์: {sources[lang]} · ข้อความระดับรายงาน: {_fmt_counts(report_counts) or '-'}"

    if not use_llm or bs is None:
        run(None, json.loads)
    else:
        try:
            with bs.use_bedrock():
                run(make_llm_call(bs), bs.safe_json_parse)
        except RuntimeError as e:  # ไม่มีคีย์ Bedrock - use_bedrock() โยนตอนเข้า context
            print(f"  ⚠️ ใช้ LLM ไม่ได้ ({str(e)[:150]}) - ใช้ cache/ข้อความสำรองแทน")
            run(None, json.loads)
    for lang, cache in caches.items():
        if any(cache.get(k) for k in ("items", "report", "condensed", "ladder", "links", "talk", "dive", "topics")):
            with open(run_dir / ENRICH_FILES[lang], "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False, indent=2)
    return sources


CHART_STYLE = "level"   # 🆕 (2026-12-02) หน้ารายเทรนด์: "level" = แท่งระดับการค้นหา + เส้น % ; "growth" = แบบเดิม (แท่ง % + เส้น CAGR)
TH_CHART_H = 206   # 🆕 (2026-11-26 Phase C) ความสูงกราฟหน้าเทรนด์รอบไทย (px) - ตรงกับ .th-page .t-chart img ใน style.css


from trendlab.reports.trend.thai_pages import TH_TOPIC, attach_thai_overview, season_profile, thai_fixups   # noqa: E402  🆕 (2026-11-26 Phase C/D) หน้ารอบไทย


def main():
    parser = argparse.ArgumentParser(description="⑯ รายงานเทรนด์ PDF (อังกฤษ + ไทย) ของรอบรันที่เลือก")
    parser.add_argument("--run", default=None, help="ชื่อโฟลเดอร์รอบใน main/output (ไม่ใส่ = TREND_RUN_ID หรือถามเลือก)")
    parser.add_argument("--lang", choices=["both", "en", "th"], default="both", help="ภาษาที่จะสร้าง (ค่าเริ่มต้น: ทั้ง 2 ภาษา)")
    parser.add_argument("--title", default=None, help="ชื่อรายงานภาษาอังกฤษบนปก (ค่าเริ่มต้น: '<หัวข้อ> Trend Forecast')")
    parser.add_argument("--title-th", default=None, help="ชื่อรายงานภาษาไทยบนปก (ค่าเริ่มต้น: 'พยากรณ์เทรนด์ <หัวข้อ>')")
    parser.add_argument("--no-llm", action="store_true", help="ไม่เรียก LLM - ใช้ cache เดิมหรือข้อความสำรอง")
    parser.add_argument("--refresh-llm", action="store_true", help="เรียก LLM ใหม่ทุกเทรนด์ ไม่ใช้ cache")
    parser.add_argument("--keep-html", action="store_true", help="เก็บไฟล์ HTML ไว้ข้างๆ PDF (ดีบักหน้าตา)")
    parser.add_argument("--pptx", action="store_true", help="สร้าง PowerPoint (.pptx) แก้ไขได้ข้างไฟล์ PDF ด้วย (หรือตั้ง env TREND_PPTX=1) - ไม่บังคับ พังแล้ว PDF ยังออกตามปกติ")
    args = parser.parse_args()
    langs = ["en", "th"] if args.lang == "both" else [args.lang]

    run_dir = choose_run(args.run)
    from trendlab.common.horizons import ensure_run_horizon
    ensure_run_horizon(run_dir, "trendlab.reports.trend.build_pdf_report")   # รอบไทย = ระยะสั้นปีที่ 1
    # ต้องตั้งก่อน import bootstrap (OUTPUTS + manifest ผูกกับค่านี้)
    os.environ["TREND_RUN_ID"] = "_legacy_flat" if run_dir == OUTPUT_ROOT else run_dir.name
    print("=" * 70)
    print(f"⑯ PDF Report — รอบ {run_dir.name}")
    print("=" * 70)

    bs = import_bootstrap()
    ctx, _history = build_context(run_dir, catalog_path=PRODUCT_CSV)   # _history (ประวัติการค้นหา) ไม่ใช้แล้วตั้งแต่ 2026-10-19 - หน้ารายเทรนด์ใช้กราฟ CAGR + YoY
    attach_thai_overview(ctx, run_dir, _history)   # 🆕 (2026-11-26 Phase D) รอบไทย: ตาราง 15 เทรนด์ / ปฏิทินการค้นหา (แผนที่โอกาสลบแล้ว 2026-11-26)
    print(f"  โหลดข้อมูล {len(ctx['trends'])} เทรนด์"
          + (f" | ไม่มีข้อมูล: {', '.join(ctx['missing'])}" if ctx["missing"] else ""))

    sources = enrich(ctx, run_dir, bs, langs, use_llm=not args.no_llm, refresh=args.refresh_llm)
    for lang in langs:
        print(f"  ข้อความ{LANG_LABELS[lang]}: {sources[lang]}")
    # 🆕 (2026-10-08) ชื่อที่แสดงในรายงาน (build_display_names.py) - หลังเติมข้อความ LLM เพื่อแทนชื่อเดิมในเนื้อความด้วย
    from trendlab.reports.shared.display_names import DISPLAY_FILE, apply_display_names, load_display_names
    n_display = apply_display_names(ctx, load_display_names(run_dir))
    from trendlab.reports.category_dive.category_dive import retag_dive
    retag_dive(ctx.get("dive"), ctx["trends"])   # ป้าย "ในรายงานหลัก: #n ชื่อ" ใช้ชื่อที่แสดงของเทรนด์
    if n_display:
        print(f"  ชื่อที่แสดง: {n_display} เทรนด์ ({DISPLAY_FILE})")

    with open(run_dir / CONTEXT_FILE, "w", encoding="utf-8") as f:
        json.dump(ctx, f, ensure_ascii=False, indent=2)

    from trendlab.reports.shared.assets import attach_product_images, svg_data_uri
    from trendlab.reports.shared.charts import actual_yoy, growth_chart_svg, level_chart_svg
    from trendlab.reports.shared.i18n import localize
    from trendlab.reports.trend.report_data import yoy_series
    from trendlab.reports.shared.render import export_pptx, html_to_pdf, pptx_wanted, render_html

    n_ok, n_all = attach_product_images(ctx["trends"], IMAGE_CACHE)
    print(f"  รูปสินค้า {n_ok}/{n_all}")

    brand = load_branding()
    titles = {"en": args.title or f"{ctx['meta']['title']} Trend Forecast",
              "th": args.title_th or (f"พยากรณ์เทรนด์{TH_TOPIC}" if ctx["meta"].get("thai_stream")
                                       else f"พยากรณ์เทรนด์ {ctx['meta']['title']}")}
    run_date = datetime.fromisoformat(ctx["meta"]["run_date"])
    saved = []
    for lang in langs:
        # กราฟวาดแยกต่อภาษา (ป้ายแกน/คำอธิบายในกราฟเป็นภาษานั้น) - 🆕 (2026-10-19) หน้ารายเทรนด์ใช้กราฟ CAGR (เส้น) + YoY (แท่ง) ปี 1-5
        # แทนกราฟประวัติการค้นหา + แถบ 80% (เดิม 2026-09-30 ดัชนีการค้นหาจริง) · หน้าแผนที่กลยุทธ์ 2x2 และ Trend Map (Z_Delta) ถูกลบ
        charts, level_names = {}, set()
        for t in ctx["trends"]:
            g = t.get("growth") or {}
            # 🆕 (2026-11-25 เจ้าของงานขอ) รอบไทย: แท่งข้อมูลจริงก่อนหน้า (% เทียบปีก่อน) ต่อหน้าปีที่ 1-5 - 🆕 (2026-11-30) 5 ปี (charts.ACTUAL_YEARS)
            thai = ctx["meta"].get("thai_stream")
            act = actual_yoy(_history.get(t["name"])) if thai else None
            # 🆕 (2026-11-26 Phase C) รอบไทย: กราฟเตี้ยลง (เผื่อแถวตัวเลขตลาดใต้กราฟ) + แถบ 12 เดือน
            hist = _history.get(t["name"]) or {}
            svg = None
            if CHART_STYLE == "level" and hist.get("months") and g.get("forecast_pct"):
                # 🆕 (2026-12-02 เจ้าของงานสั่ง) แท่งระดับการค้นหา (เฉลี่ย 12 เดือน) + เส้น % เปลี่ยนจากปีก่อน - แบบเดียวกับรายงานเจาะเรื่อง
                fp = (list(g["forecast_pct"]) + [None] * 5)[:5]
                svg = level_chart_svg(hist["months"], hist["values"], fp, [None] * 5, [None] * 5, width_px=536,
                                      height_px=TH_CHART_H if thai else 268, lang=lang)
            if svg is None:   # ไม่มีประวัติ -> กราฟเดิม (แท่ง % + เส้น CAGR)
                svg = growth_chart_svg(g.get("forecast_cagr"), yoy_series(g.get("forecast_pct") or []), lang=lang,
                                       actual=act, **({"height_px": TH_CHART_H} if thai else {}))
            else:
                level_names.add(t["name"])
            t["chart_level"] = t["name"] in level_names   # เทมเพลตเลือก legend / หัวกราฟตามนี้
            charts[t["name"]] = svg_data_uri(svg)
            if thai:
                t["th_season"] = season_profile(_history.get(t["name"]))

        ctx_lang = ctx
        if lang == "th" and ctx["meta"].get("thai_stream"):
            # 🆕 (2026-11-25) รอบเทรนด์ไทย: รายงานภาษาไทยใช้ชื่อไทยของ concept จากพจนานุกรม (ภาษาอังกฤษใช้ชื่ออังกฤษ)
            import copy
            from trendlab.common.streams import STREAM_FILES, THAI_STREAM
            rows = (json.loads((run_dir / STREAM_FILES[THAI_STREAM]).read_text(encoding="utf-8")).get("trends") or [])
            ctx_lang = copy.deepcopy(ctx)
            apply_display_names(ctx_lang, {f"{THAI_STREAM}::{r['Trend Name']}": r["Trend Name TH"] for r in rows if r.get("Trend Name TH")})
        html = render_html(thai_fixups(localize(ctx_lang, lang), lang), brand, charts, titles[lang], run_date, sources[lang], lang=lang)
        pdf_path = run_dir / PDF_FILES[lang]
        if args.keep_html:
            pdf_path.with_suffix(".html").write_text(html, encoding="utf-8")
        overflow = html_to_pdf(html, pdf_path)
        for item in overflow:
            print(f"  ⚠️ [{lang}] ข้อความล้นกล่อง (ย่อฟอนต์ถึงขั้นต่ำแล้ว): {item}")
        saved.append(pdf_path)
        if pptx_wanted(args.pptx):
            export_pptx(html, pdf_path, lang)
    print()
    for pdf_path in saved:
        print(f"✅ บันทึกรายงานแล้ว: {pdf_path}")


if __name__ == "__main__":
    main()
