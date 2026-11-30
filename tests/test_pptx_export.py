# -*- coding: utf-8 -*-
"""
เทสของ PPTX export (src/trendlab/reports/shared/pptx_export.py + pptx_extract.js)
ส่วนสร้างไฟล์ (build) ไม่เปิด Chromium - ป้อน primitive มือแล้วเปิดไฟล์ที่ได้ด้วย python-pptx;
เทส extract 1 ตัวเปิด Chromium จริงกับหน้า HTML เล็กๆ (ข้ามถ้าเปิดเบราว์เซอร์ไม่ได้)

รัน: pytest main/tests/test_pptx_export.py -v
"""
import base64
import os
import io
import sys
from pathlib import Path


import pytest  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402

from trendlab.core import artifacts  # noqa: E402
from trendlab.reports.shared import pptx_export as X  # noqa: E402


def _png_uri():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (200, 30, 30)).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _run(text, **kw):
    return {"text": text, "size": 12, "bold": False, "italic": False, "color": {"hex": "000000", "a": 1}, **kw}


def _text(runs, **kw):
    return {"t": "text", "x": 10, "y": 20, "w": 200, "h": 30, "align": "left", "wrap": True, "lh": 15, "fs": 12,
            "lines": 1, "indent": 0, "runs": runs, **kw}


def _build(tmp_path, pages, imgs=None, fonts="arial"):
    out = tmp_path / "t.pptx"
    X.build(pages, imgs or {}, out, fonts=fonts, log=lambda *_: None)
    return Presentation(str(out))


def _page(prims, label="P", bg="FFFFFF"):
    return {"index": 0, "label": label, "bg": bg, "prims": prims, "warnings": []}


# ---------------------------------------------------------------- script split
def test_script_segments_split_thai_and_latin():
    segs = X._script_segments("การเติบโต Google Trends ปี 2026")
    assert [s for s, _ in segs] == ["การเติบโต ", "Google Trends ", "ปี ", "2026"]
    assert [t for _, t in segs] == [True, False, True, False]


def test_script_segments_leading_neutral_chars_stay_with_first_letter():
    assert X._script_segments("  Hello, world") == [("  Hello, world", False)]


# ---------------------------------------------------------------- line mode
def test_is_hard_needs_line_markers_when_text_is_multiline():
    runs_plain = [_run("a long wrapped paragraph")]
    runs_lb = [_run("line one"), {"lb": True, "sp": True}, _run("line two")]
    assert X._is_hard(_text(runs_plain, lines=3)) is False          # nothing to break on -> let PowerPoint wrap
    assert X._is_hard(_text(runs_lb, lines=2)) is True
    assert X._is_hard(_text(runs_plain, lines=1)) is True            # single line never wraps
    assert X._is_hard(_text(runs_lb, lines=6)) is False              # long left-aligned body stays reflowable
    assert X._is_hard(_text(runs_lb, lines=6, align="center")) is True


# ---------------------------------------------------------------- build
def test_build_title_placeholder_and_missing_title_removed(tmp_path):
    with_title = _page([_text([_run("Hello title", size=20)], title=True)])
    no_title = _page([_text([_run("body only")])])
    prs = _build(tmp_path, [with_title, no_title])
    assert [s.shapes.title.text_frame.text if s.shapes.title is not None else None for s in prs.slides] == ["Hello title", None]


def test_build_thai_segments_use_thai_face_in_latin_slot(tmp_path):
    prs = _build(tmp_path, [_page([_text([_run("ปี 2026 Trends")])])])
    faces = []
    for r in prs.slides[0].shapes[-1].text_frame.paragraphs[0].runs:
        rpr = r._r.rPr
        faces.append((r.text, rpr.find(qn("a:latin")).get("typeface"), rpr.find(qn("a:cs")).get("typeface")))
    assert faces[0] == ("ปี ", "Tahoma", "Tahoma")
    assert faces[1][1:] == ("Arial", "Tahoma")


def test_build_hard_breaks_vs_soft_space(tmp_path):
    runs = [_run("first line"), {"lb": True, "sp": True}, _run("second line")]
    prs = _build(tmp_path, [_page([_text(runs, lines=2)])])
    para = prs.slides[0].shapes[-1].text_frame.paragraphs[0]
    assert len(para._p.findall(qn("a:br"))) == 1
    old = X.LINE_MODE
    try:
        X.LINE_MODE = "soft"
        prs = _build(tmp_path, [_page([_text(runs, lines=2)])])
    finally:
        X.LINE_MODE = old
    shape = prs.slides[0].shapes[-1]
    assert shape.text_frame.text == "first line second line"
    assert shape.text_frame.word_wrap is True


def test_build_indent_alpha_and_page_edge_clamp(tmp_path):
    t = _text([_run("indented paragraph text", color={"hex": "112233", "a": 0.5})], indent=40, x=860, w=94, lines=2)
    prs = _build(tmp_path, [_page([t])])
    shape = prs.slides[0].shapes[-1]
    ppr = shape.text_frame.paragraphs[0]._p.pPr
    assert ppr.get("indent") == str(40 * X.PX) and ppr.get("marL") == "0"
    assert shape.left + shape.width <= X.PAGE_RIGHT * X.PX                      # soft-wrap slack never passes the page edge
    alpha = shape.text_frame.paragraphs[0].runs[0]._r.rPr.find(qn("a:solidFill")).find(qn("a:srgbClr")).find(qn("a:alpha"))
    assert alpha.get("val") == "50000"


def test_build_box_border_picture_and_raster(tmp_path):
    uri = _png_uri()
    box = {"t": "box", "x": 0, "y": 0, "w": 100, "h": 40, "fill": {"hex": "E8611A", "a": 1}, "radius": 6,
           "borders": [None, None, None, {"w": 3, "hex": "000000", "a": 1, "style": "dashed"}], "op": 0.5}
    img = {"t": "img", "id": "i0", "x": 10, "y": 50, "w": 40, "h": 40, "op": 1, "crop": {"l": 0.1, "t": 0, "r": 0.1, "b": 0}}
    ras = {"t": "raster", "id": "r0", "x": 60, "y": 50, "w": 40, "h": 40, "png": base64.b64decode(uri.split(",")[1])}
    prs = _build(tmp_path, [_page([box, img, ras])], {"i0": uri})
    names = [s.name for s in prs.slides[0].shapes]
    assert sum(n.startswith("Picture") for n in names) == 2
    pic = [s for s in prs.slides[0].shapes if s.name.startswith("Picture")][0]
    assert abs(pic.crop_left - 0.1) < 1e-6
    assert any("Connector" in n for n in names)                # the one-sided dashed border became a line


def test_build_slide_size_is_16_9(tmp_path):
    prs = _build(tmp_path, [_page([])])
    assert (prs.slide_width, prs.slide_height) == (10 * 914400, int(5.625 * 914400))


# ---------------------------------------------------------------- chromium smoke test
SMOKE_HTML = """<html><body style="margin:0"><section class="page" data-label="T"
 style="width:960px;height:540px;position:relative;background:#fff;overflow:hidden;font:12px Arial">
<h2 style="position:absolute;left:20px;top:10px;font-size:20px;margin:0">Title here</h2>
<div style="position:absolute;left:20px;top:60px;width:200px;height:30px;background:#e8611a;box-shadow:inset 3px 0 0 #000"></div>
<p style="position:absolute;left:20px;top:100px;width:100px;line-height:15px;margin:0">alpha beta gamma delta epsilon zeta</p>
<ol style="position:absolute;left:300px;top:60px;padding-left:20px;margin:0"><li>one</li><li>two</li></ol>
</section><script>window.fitAll = async () => [];</script></body></html>"""


def test_extract_smoke_title_box_shadow_lines_and_list_markers():
    try:
        pages, _ = X.extract(SMOKE_HTML, fonts="arial", log=lambda *_: None)
    except Exception as e:  # noqa: BLE001 - no browser installed on this machine
        pytest.skip(f"chromium not available: {type(e).__name__}")
    prims = pages[0]["prims"]
    texts = [p for p in prims if p["t"] == "text"]
    assert any(p.get("title") and p["runs"][0]["text"] == "Title here" for p in texts)
    boxes = [p for p in prims if p["t"] == "box"]
    assert any(b["fill"] and b["fill"]["hex"] == "E8611A" for b in boxes)
    assert any(b["fill"] and b["fill"]["hex"] == "000000" and b["w"] == 3 for b in boxes)       # inset shadow -> 3 px strip
    para = next(p for p in texts if p["runs"][0]["text"].startswith("alpha"))
    assert para["lines"] >= 2 and any(r.get("lb") for r in para["runs"])
    assert [p["runs"][0]["text"] for p in texts if p["runs"][0]["text"] in ("1.", "2.")] == ["1.", "2."]


# ---------------------------------------------------------------- wiring (render.export_pptx + --pptx flags)
import subprocess  # noqa: E402

from trendlab.reports.shared import render  # noqa: E402

from trendlab.core.paths import PROJECT_ROOT  # noqa: E402


def test_pptx_wanted_flag_or_env(monkeypatch):
    monkeypatch.delenv("TREND_PPTX", raising=False)
    assert render.pptx_wanted(False) is False
    assert render.pptx_wanted(True) is True
    monkeypatch.setenv("TREND_PPTX", "1")
    assert render.pptx_wanted(False) is True
    monkeypatch.setenv("TREND_PPTX", "0")
    assert render.pptx_wanted(False) is False


def test_export_pptx_never_raises_and_reports(monkeypatch, tmp_path, capsys):
    pdf = tmp_path / artifacts.TREND_REPORT_PDF
    ok = {"slides": 3, "warnings": {}, "overflow": ["Trend 1 / trend text"]}
    monkeypatch.setattr(X, "html_to_pptx", lambda html, path, log=None, **kw: ok)
    assert render.export_pptx("<html></html>", pdf, "en") == tmp_path / artifacts.TREND_REPORT_PDF.replace(".pdf", ".pptx")
    out = capsys.readouterr().out
    assert "3 สไลด์" in out and "Trend 1 / trend text" in out

    def boom(*a, **k):
        raise RuntimeError("chromium crashed")

    monkeypatch.setattr(X, "html_to_pptx", boom)
    assert render.export_pptx("<html></html>", pdf, "th") is None                 # PDF step must not fail because of the PPTX
    assert "ทำ PPTX ไม่สำเร็จ" in capsys.readouterr().out

    def locked(*a, **k):
        raise PermissionError("open in PowerPoint")

    monkeypatch.setattr(X, "html_to_pptx", locked)
    assert render.export_pptx("<html></html>", pdf) is None
    assert "ปิดไฟล์แล้วรันใหม่" in capsys.readouterr().out


@pytest.mark.parametrize("entry", [["-m", "trendlab.reports.trend.build_pdf_report"], ["-m", "trendlab.reports.brand.build_brand_report"],
                                   ["-m", "trendlab.reports.brand.build_brand_category_report"], ["-m", "trendlab.reports.category_dive.build_category_dive"],
                                   ["-m", "trendlab.market_report.build_market_report"], ["main.py"]])
def test_every_report_entry_point_accepts_pptx_flag(entry):
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")}
    r = subprocess.run([sys.executable, "-X", "utf8", *entry, "--help"], capture_output=True, text=True,
                       encoding="utf-8", timeout=120, cwd=PROJECT_ROOT, env=env)
    assert r.returncode == 0, r.stderr[-400:]
    assert "--pptx" in r.stdout
