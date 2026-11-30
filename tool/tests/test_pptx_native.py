# -*- coding: utf-8 -*-
"""
เทสของส่วน "กราฟ/ตารางที่แก้ไขได้" ของ PPTX export (pptx_charts.py + ตารางใน pptx_export.py + แอตทริบิวต์ data-pptx-chart)
ส่วนสร้างไฟล์ไม่เปิด Chromium - ป้อน primitive/spec มือแล้วเปิดไฟล์ด้วย python-pptx ; เทส extract 1 ตัวเปิด Chromium จริง (ข้ามถ้าเปิดไม่ได้)

รัน: pytest main/tool/tests/test_pptx_native.py -v
"""
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "phase6_pdf_report"))
sys.path.insert(0, str(HERE / "phase7_market_report"))

import pytest  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402

import pptx_charts  # noqa: E402
import pptx_export as X  # noqa: E402


def _spec_of(svg):
    """data-pptx-chart attribute of an SVG string -> dict (same decoding as pptx_extract.js)"""
    m = re.search(r'data-pptx-chart="([^"]*)"', svg)
    assert m, "no data-pptx-chart attribute"
    return json.loads(html.unescape(m.group(1)))


def _page(prims):
    return {"index": 0, "label": "P", "bg": "FFFFFF", "prims": prims, "warnings": []}


def _deck(tmp_path, prims, fonts="arial"):
    out = tmp_path / "n.pptx"
    X.build([_page(prims)], {}, out, fonts=fonts, log=lambda *_: None)
    return Presentation(str(out))


def _chart_prim(spec, **kw):
    return {"t": "chart", "id": "r0", "spec": spec, "x": 20, "y": 20, "w": 400, "h": 250, **kw}


# ---------------------------------------------------------------- the SVGs carry their data
def test_growth_svg_embeds_its_data():
    import charts

    svg = charts.growth_chart_svg([15, 22.4, 28, 19, 18], [15, 22, 28, None, 14])
    spec = _spec_of(svg)
    assert spec["kind"] == "growth" and spec["cagr"] == [15, 22.4, 28, 19, 18] and spec["yoy"][3] is None
    assert spec["year_label"] == "Year {n}" and spec["hi"] > 28
    assert charts.growth_chart_svg([None, None], []) is None


def test_share_svg_embeds_its_data():
    import market_charts

    svg = market_charts.share_chart_svg({"2019": 1.0, "2020": 1.2, "2021": 1.5}, 2019, 2021)
    spec = _spec_of(svg)
    assert spec["kind"] == "share" and spec["years"] == [2019, 2020, 2021] and spec["values"] == [1.0, 1.2, 1.5] and spec["base"] == 2019


def test_scatter_view_has_raw_chart_data():
    import report_data

    items = [{"rank": i + 1, "name": f"T{i}", "key": i, "detail_rank": i, "recent_decline": False, "above_line": i % 2 == 0,
              "expected_pct": [5 + i, 6 + i, 7 + i, 8 + i, 9 + i], "yoy_pct": [3 + i, 4, 5, 6 + i, 7], "scores": [0.9 if i % 2 == 0 else 0.1] * 5}
             for i in range(4)]
    gb = {"years": [1, 2, 3, 4, 5], "short_year": 3, "long_year": 5, "n_total": 4, "line": 0.5, "all": items,
          "market_pct": [5, 6, 7, 8, 9], "market_yoy": [4, 4, 4, 4, 4]}
    sv = report_data.scatter_view(gb)
    c = sv["short"]["chart"]
    assert c["kind"] == "scatter" and c["year"] == 3 and len(c["points"]) == 4
    assert {p["rank"] for p in c["points"]} == {1, 2, 3, 4} and all(p["pos"] in ("right", "left", "below") for p in c["points"])
    assert c["xmin"] <= min(p["x"] for p in c["points"]) and c["xmax"] >= max(p["x"] for p in c["points"]) and c["mx"] == 7


# ---------------------------------------------------------------- native charts
def test_native_growth_chart_is_a_column_plus_line_combo(tmp_path):
    spec = {"kind": "growth", "cagr": [15.0, 22.0, 28.0, 19.0, 18.0], "yoy": [15.0, 22.0, 28.0, None, 14.0],
            "year_label": "Year {n}", "na": "n/a", "lo": 0.0, "hi": 34.0}
    prs = _deck(tmp_path, [_chart_prim(spec)])
    gf = [s for s in prs.slides[0].shapes if s.has_chart][0]
    plot_area = gf.chart._chartSpace.chart.plotArea
    assert plot_area.find(qn("c:barChart")) is not None and plot_area.find(qn("c:lineChart")) is not None
    series = [(p.__class__.__name__, [s.name for s in p.series]) for p in gf.chart.plots]
    assert series == [("BarPlot", ["Change vs year before (YoY)"]), ("LinePlot", ["Average growth per year (CAGR)"])]
    assert list(gf.chart.plots[1].series[0].values) == [15.0, 22.0, 28.0, 19.0, 18.0]
    assert list(gf.chart.plots[0].categories)[3].startswith("Year 4")        # the missing YoY shows as n/a under the year
    assert "n/a" in list(gf.chart.plots[0].categories)[3]


def test_native_share_and_scatter_charts(tmp_path):
    share = {"kind": "share", "years": [2019, 2020, 2021], "values": [1.0, 1.2, 1.5], "base": 2019, "last": 2021, "ylabel": "%", "ymax": 2.0}
    scatter = {"kind": "scatter", "side": "short", "year": 3, "title": "Short term · Year 3", "xtitle": "CAGR", "ytitle": "YoY",
               "points": [{"rank": 1, "x": 21.5, "y": 27.9, "up": True, "pos": "right"}, {"rank": 2, "x": 5.0, "y": -3.0, "up": False, "pos": "left"}],
               "xmin": 0, "xmax": 25, "xstep": 5, "ymin": -10, "ymax": 30, "ystep": 10, "mx": 9.6, "my": 8.8}
    prs = _deck(tmp_path, [_chart_prim(share), _chart_prim(scatter, x=440)])
    charts = [s.chart for s in prs.slides[0].shapes if s.has_chart]
    assert len(charts) == 2
    assert list(charts[0].plots[0].categories) == ["2019", "2020", "2021"] and list(charts[0].plots[0].series[0].values) == [1.0, 1.2, 1.5]
    xy = charts[1].plots[0]
    names = [s.name for s in xy.series]
    assert names[:2] == ["Above market line", "Below market line"] and "Market CAGR" in names and "Market YoY" in names and "Zero" in names
    assert charts[1].chart_title.text_frame.text == "Short term · Year 3"


def test_unknown_or_broken_chart_falls_back_to_the_picture(tmp_path):
    import base64
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4), (10, 90, 200)).save(buf, "PNG")
    png = buf.getvalue()
    assert base64.b64decode(base64.b64encode(png)) == png
    for spec in ({"kind": "nope"}, {"kind": "growth"}):                       # unknown kind / spec missing its data
        prs = _deck(tmp_path, [_chart_prim(spec, png=png)])
        names = [s.name for s in prs.slides[0].shapes]
        assert not any(s.has_chart for s in prs.slides[0].shapes), spec
        assert any(n.startswith("Picture") for n in names), spec               # the SVG picture is used, nothing half-built is left behind


def test_native_charts_can_be_switched_off(tmp_path, monkeypatch):
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, "PNG")
    monkeypatch.setattr(X, "NATIVE_CHARTS", False)
    spec = {"kind": "share", "years": [2019, 2020], "values": [1.0, 2.0], "base": 2019, "last": 2020, "ylabel": "%"}
    prs = _deck(tmp_path, [_chart_prim(spec, png=buf.getvalue())])
    assert not any(s.has_chart for s in prs.slides[0].shapes)


def test_thai_chart_text_uses_the_thai_face(tmp_path):
    spec = {"kind": "scatter", "side": "long", "year": 5, "title": "ระยะยาว · ปีที่ 5", "xtitle": "CAGR", "ytitle": "การเปลี่ยนแปลง",
            "points": [{"rank": 1, "x": 1.0, "y": 2.0, "up": True, "pos": "right"}], "xmin": 0, "xmax": 5, "xstep": 1, "ymin": 0, "ymax": 5, "ystep": 1,
            "mx": None, "my": None}
    prs = _deck(tmp_path, [_chart_prim(spec)])
    chart = [s for s in prs.slides[0].shapes if s.has_chart][0].chart
    run = chart.chart_title.text_frame.paragraphs[0].runs[0]
    assert run.font.name == "Tahoma"


# ---------------------------------------------------------------- native tables
def _cell(key, r, c, rs=1, cs=1):
    return {"key": key, "r": r, "c": c, "rs": rs, "cs": cs, "valign": "middle", "pad": [2, 4, 2, 4]}


def _text(text, key, **kw):
    return {"t": "text", "x": 0, "y": 0, "w": 50, "h": 12, "align": "left", "wrap": False, "lh": 12, "fs": 10, "lines": 1, "indent": 0, "cellKey": key,
            "runs": [{"text": text, "size": 10, "bold": False, "italic": False, "color": {"hex": "000000", "a": 1}}], **kw}


def test_native_table_cells_merge_borders_and_overlays(tmp_path):
    line = {"w": 1, "hex": "000000", "a": 1, "style": "solid"}
    prims = [
        {"t": "box", "cellKey": -1, "x": 10, "y": 10, "w": 200, "h": 20, "fill": {"hex": "EEEEEE", "a": 1}, "radius": 0, "borders": [None] * 4},    # row background
        {"t": "box", "cellKey": 1, "x": 10, "y": 10, "w": 200, "h": 20, "fill": None, "radius": 0, "borders": [None, None, line, None]},          # merged header: bottom line
        _text("Header", 1),
        _text("A", 2),
        {"t": "box", "cellKey": 3, "x": 110, "y": 30, "w": 100, "h": 20, "fill": {"hex": "E8611A", "a": 1}, "radius": 0, "borders": [None] * 4},
        _text("B", 3),
        {"t": "box", "x": 112, "y": 36, "w": 40, "h": 8, "fill": {"hex": "2A78D6", "a": 1}, "radius": 0, "borders": [None] * 4},                  # bar on top
    ]
    tbl = {"t": "table", "x": 10, "y": 10, "w": 200, "h": 40, "ox": 10, "oy": 10, "cols": [100, 100], "rows": [20, 20],
           "cells": [_cell(1, 0, 0, cs=2), _cell(2, 1, 0), _cell(3, 1, 1)], "prims": prims}
    prs = _deck(tmp_path, [tbl])
    shapes = list(prs.slides[0].shapes)
    gf = [s for s in shapes if s.has_table][0]
    t = gf.table
    assert (len(t.rows), len(t.columns)) == (2, 2)
    assert t.cell(0, 0).is_merge_origin and t.cell(0, 0).text_frame.text == "Header"
    assert t.cell(1, 0).text_frame.text == "A" and t.cell(1, 1).text_frame.text == "B"
    assert t.rows[0].height == X._emu(20) and t.columns[1].width == X._emu(100)
    assert t.cell(1, 1).fill.fore_color.rgb == X._rgb("E8611A")
    order = [s.name for s in shapes]
    assert order.index(gf.name) < len(order) - 1                               # the bar and the merged cell's line are drawn after the table
    assert any("Connector" in n for n in order[order.index(gf.name):])
    tblpr = gf._element.xpath(".//a:tblPr")[0]
    assert tblpr.get("bandRow") == "0" and tblpr.find(qn("a:tableStyleId")).text == X.NO_STYLE_TABLE


def test_empty_table_cells_do_not_force_tall_rows(tmp_path):
    tbl = {"t": "table", "x": 0, "y": 0, "w": 100, "h": 14, "ox": 0, "oy": 0, "cols": [100], "rows": [14], "cells": [_cell(1, 0, 0)], "prims": []}
    prs = _deck(tmp_path, [tbl])
    gf = [s for s in prs.slides[0].shapes if s.has_table][0]
    p = gf.table.cell(0, 0).text_frame.paragraphs[0]._p
    assert p.find(qn("a:endParaRPr")).get("sz") == "100"


def test_broken_table_falls_back_to_plain_shapes(tmp_path):
    tbl = {"t": "table", "x": 0, "y": 0, "w": 100, "h": 14, "ox": 0, "oy": 0, "cols": [100], "rows": [14], "cells": [_cell(1, 0, 0)],
           "prims": [_text("orphan", 99)]}                                      # prim for a cell that does not exist -> native build fails
    prs = _deck(tmp_path, [tbl])
    assert not any(s.has_table for s in prs.slides[0].shapes)
    assert any(s.has_text_frame and "orphan" in s.text_frame.text for s in prs.slides[0].shapes)


# ---------------------------------------------------------------- chromium: extractor finds tables and charts
SMOKE = """<html><body style="margin:0"><section class="page" data-label="T" style="width:960px;height:540px;position:relative;background:#fff;overflow:hidden;font:12px Arial">
<table style="position:absolute;left:20px;top:20px;border-collapse:collapse;width:300px">
 <tr style="background:#eee"><th colspan="2" style="border-bottom:1px solid #000;text-align:left">Head</th></tr>
 <tr><td style="padding:4px">One</td><td style="padding:4px;background:#e8611a">Two <div style="width:10px;height:5px;background:#00f"></div></td></tr>
</table>
<table style="position:absolute;left:20px;top:200px"><tr><td>pic</td><td><img alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="></td></tr></table>
<svg data-pptx-chart='{"kind":"share","years":[2019,2020],"values":[1,2],"base":2019,"last":2020,"ylabel":"%"}' width="100" height="50" style="position:absolute;left:400px;top:20px"><rect width="100" height="50" fill="red"/></svg>
</section><script>window.fitAll = async () => [];</script></body></html>"""


def test_extract_finds_native_tables_and_charts():
    try:
        pages, _ = X.extract(SMOKE, fonts="arial", log=lambda *_: None)
    except Exception as e:  # noqa: BLE001 - no browser on this machine
        pytest.skip(f"chromium not available: {type(e).__name__}")
    prims = pages[0]["prims"]
    tables = [p for p in prims if p["t"] == "table"]
    assert len(tables) == 1                                                     # the table holding a picture stays plain shapes
    t = tables[0]
    assert len(t["cols"]) == 2 and len(t["rows"]) == 2 and len(t["cells"]) == 3
    head = next(c for c in t["cells"] if c["cs"] == 2)
    assert head["r"] == 0 and head["c"] == 0
    keyed = [p for p in t["prims"] if p.get("cellKey") is not None]
    assert any(p["t"] == "text" and p["runs"][0]["text"] == "Head" and p["cellKey"] == head["key"] for p in keyed)
    assert any(p["t"] == "box" and p["cellKey"] == -1 for p in keyed)           # <tr> background = structure, drawn under the table
    assert any(p["t"] == "box" and p.get("cellKey") is None and p["fill"]["hex"] == "0000FF" for p in t["prims"])   # the bar inside a cell is an overlay
    assert any(p["t"] == "text" and p["runs"][0]["text"] == "pic" for p in prims)
    chart = [p for p in prims if p["t"] == "chart"]
    assert len(chart) == 1 and chart[0]["spec"]["kind"] == "share" and chart[0]["id"].startswith("r")
    assert chart[0].get("png")                                                  # the picture fallback is kept


def test_growth_axis_ends_are_whole_steps(tmp_path):
    spec = {"kind": "growth", "cagr": [-10.0, 7.0, 8.0, 6.0, 8.0], "yoy": [-10.0, 27.0, 10.0, 1.0, 15.0], "year_label": "Year {n}", "na": "n/a",
            "lo": -12.4, "hi": 33.1}
    prs = _deck(tmp_path, [_chart_prim(spec)])
    va = [s for s in prs.slides[0].shapes if s.has_chart][0].chart.value_axis
    assert va.major_unit == 10 and va.minimum_scale == -20 and va.maximum_scale == 40          # not -12.4 / 33.1 with ticks at -12, -7, ...
