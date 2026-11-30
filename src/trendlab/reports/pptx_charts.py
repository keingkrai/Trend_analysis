# -*- coding: utf-8 -*-
"""
⑯ PPTX export — native (editable) PowerPoint charts

The report charts are matplotlib / template SVGs that carry their raw data in a `data-pptx-chart` attribute (charts.py, market_charts.py,
report_data.scatter_view + report.html.j2). pptx_extract.js hands that spec to Python and this module builds a real chart object
(right-click -> Edit Data works, colours / labels can be changed):

  growth   per-trend page: grey YoY columns + blue CAGR line with value labels  (column chart + line chart sharing the axes)
  share    ⑲ brand page: market share by year, labels on the base and last year
  scatter  all-trends page: CAGR (x) vs YoY (y) dots labelled with the trend number, dashed market lines

Only the look of the SVG is approximated (PowerPoint lays charts out itself); the numbers are exactly the same. add() returns False when a
chart cannot be built so the caller falls back to the picture of the SVG.
"""
import math

from lxml import etree
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_AXIS_CROSSES, XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_LINE
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

PX = 9525
NS = {"c": "http://schemas.openxmlformats.org/drawingml/2006/chart", "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
NSDECL = " ".join(f'xmlns:{k}="{v}"' for k, v in NS.items())

BLUE, BLUE_INK, GREY_BAR = "2A78D6", "1C5CAB", "D3D1C7"
GRID, INK, INK2 = "E1E0D9", "0B0B0B", "52514E"
DOT_UP, DOT_DN, MARKET = "4A8FE0", "A9A7A0", "5F5E5A"
SIDE_INK = {"short": "B24A10", "long": "0B6E4F"}


def _x(xml):
    """XML snippet (c: / a: prefixes) -> detached element"""
    root = etree.fromstring(f"<root {NSDECL}>{xml}</root>")
    el = root[0]
    root.remove(el)
    return el


def _rgb(h):
    return RGBColor.from_string(h)


def _is_thai(text):
    return any("฀" <= ch <= "๿" for ch in text or "")


def _font(font, size, color=INK2, bold=False, fonts=("Arial", "Tahoma"), text=""):
    font.size = Pt(size)
    font.bold = bold
    font.color.rgb = _rgb(color)
    font.name = fonts[1] if _is_thai(text) else fonts[0]       # PowerPoint takes Thai glyphs from the latin slot


def _line(fmt_line, color, width_pt, dash=None):
    fmt_line.color.rgb = _rgb(color)
    fmt_line.width = Pt(width_pt)
    if dash:
        fmt_line.dash_style = dash


def _no_line(fmt):
    fmt.line.fill.background()


def _transparent(chart):
    """chart area + plot area without fill / border (the slide shows through, like the SVG)"""
    cs = chart._chartSpace
    for old in cs.findall(qn("c:spPr")):
        cs.remove(old)
    cs.chart.addnext(_x('<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'))
    pa = cs.chart.plotArea
    for old in pa.findall(qn("c:spPr")):
        pa.remove(old)
    pa.append(_x('<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'))


def _plot_layout(chart, x, y, w, h):
    pa = chart._chartSpace.chart.plotArea
    for old in pa.findall(qn("c:layout")):
        pa.remove(old)
    pa.insert(0, _x(f'<c:layout><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
                    f'<c:x val="{x:.4f}"/><c:y val="{y:.4f}"/><c:w val="{w:.4f}"/><c:h val="{h:.4f}"/></c:manualLayout></c:layout>'))


def _style_value_axis(ax, fonts, lo=None, hi=None, step=None, fmt='0"%"', size=8):
    if lo is not None:
        ax.minimum_scale = lo
    if hi is not None:
        ax.maximum_scale = hi
    if step:
        ax.major_unit = step
    ax.has_major_gridlines = True
    _line(ax.major_gridlines.format.line, GRID, 0.75)
    ax.format.line.fill.background()
    ax.major_tick_mark = XL_TICK_MARK.NONE
    ax.minor_tick_mark = XL_TICK_MARK.NONE
    ax.tick_labels.number_format = fmt
    ax.tick_labels.number_format_is_linked = False
    _font(ax.tick_labels.font, size, INK2, fonts=fonts)


def _axis_title(ax, text, fonts, size=7.5):
    if not text:
        return
    ax.has_title = True
    tf = ax.axis_title.text_frame
    tf.text = text
    for r in tf.paragraphs[0].runs:
        _font(r.font, size, INK2, fonts=fonts, text=text)


def _frame(slide, pr, chart_type, data):
    gf = slide.shapes.add_chart(chart_type, Emu(int(pr["x"] * PX)), Emu(int(pr["y"] * PX)), Emu(int(pr["w"] * PX)), Emu(int(pr["h"] * PX)), data)
    chart = gf.chart
    chart.has_legend = False
    chart.has_title = False
    chart.font.size = Pt(8)
    _transparent(chart)
    return gf, chart


# ------------------------------------------------------------------ growth: YoY columns + CAGR line
def growth(slide, pr, spec, fonts):
    cagr, yoy = spec["cagr"], (spec["yoy"] + [None] * len(spec["cagr"]))[:len(spec["cagr"])]
    n = len(cagr)
    cats = [spec["year_label"].format(n=i + 1) + "\n" + (f"{v:+.0f}%" if v is not None else spec["na"]) for i, v in enumerate(yoy)]
    cd = CategoryChartData(number_format='0.0')
    cd.categories = cats
    cd.add_series("Change vs year before (YoY)", yoy)
    cd.add_series("Average growth per year (CAGR)", cagr)
    gf, chart = _frame(slide, pr, XL_CHART_TYPE.COLUMN_CLUSTERED, cd)
    plot = chart.plots[0]
    plot.gap_width = 117                                       # SVG bar width = 0.46 of the category slot
    plot.vary_by_categories = False
    bar = plot.series[0]
    bar.format.fill.solid()
    bar.format.fill.fore_color.rgb = _rgb(GREY_BAR)
    bar.invert_if_negative = False
    _no_line(bar.format)

    # series 2 -> a line chart on the same axes (the workbook keeps both columns, so Edit Data still works)
    pa = chart._chartSpace.chart.plotArea
    bar_chart = pa.find(qn("c:barChart"))
    ser = bar_chart.findall(qn("c:ser"))[1]
    bar_chart.remove(ser)
    for tag in ("c:invertIfNegative", "c:spPr"):
        for el in ser.findall(qn(tag)):
            ser.remove(el)
    sp = _x(f'<c:spPr><a:ln w="25400" cap="rnd"><a:solidFill><a:srgbClr val="{BLUE}"/></a:solidFill><a:round/></a:ln></c:spPr>')
    marker = _x(f'<c:marker><c:symbol val="circle"/><c:size val="7"/><c:spPr><a:solidFill><a:srgbClr val="{BLUE}"/></a:solidFill>'
                f'<a:ln w="19050"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln></c:spPr></c:marker>')
    lat = fonts[0]
    dlbls = _x(f'<c:dLbls><c:numFmt formatCode="+0&quot;%&quot;;-0&quot;%&quot;;0&quot;%&quot;" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
               f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="900" b="1"><a:solidFill><a:srgbClr val="{BLUE_INK}"/></a:solidFill>'
               f'<a:latin typeface="{lat}"/></a:defRPr></a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr><c:dLblPos val="t"/>'
               f'<c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/>'
               f'<c:showBubbleSize val="0"/></c:dLbls>')
    tx = ser.find(qn("c:tx"))
    tx.addnext(sp)
    sp.addnext(marker)
    marker.addnext(dlbls)
    for old in ser.findall(qn("c:dLbls"))[:-1]:
        ser.remove(old)
    ser.append(_x('<c:smooth val="0"/>'))
    ax_ids = [el.get("val") for el in bar_chart.findall(qn("c:axId"))]
    line_chart = _x('<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/></c:lineChart>')
    line_chart.append(ser)
    line_chart.append(_x('<c:marker val="1"/>'))
    for v in ax_ids:
        line_chart.append(_x(f'<c:axId val="{v}"/>'))
    bar_chart.addnext(line_chart)

    va, ca = chart.value_axis, chart.category_axis
    span = spec["hi"] - spec["lo"]                             # round the ends to whole steps: -12.4..33 would otherwise label -12, -7, -2, 3 ...
    step = next((st for st in (1, 2, 5, 10, 20, 25, 50, 100) if span / st <= 7), 200)
    _style_value_axis(va, fonts, lo=math.floor(spec["lo"] / step) * step, hi=math.ceil(spec["hi"] / step) * step, step=step)
    ca.format.line.fill.background()
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    _font(ca.tick_labels.font, 8.5, INK2, True, fonts)
    if spec["lo"] < 0:                                         # the SVG draws a zero line when the values go below it
        ca.format.line.color.rgb = _rgb("B4B2A9")
        ca.format.line.width = Pt(0.75)
    _plot_layout(chart, 0.075, 0.04, 0.915, 0.71)
    return gf


# ------------------------------------------------------------------ share: market share by year (⑲ brand pages)
def share(slide, pr, spec, fonts):
    years, values = spec["years"], spec["values"]
    cd = CategoryChartData(number_format='0.0')
    cd.categories = [str(y) for y in years]
    cd.add_series("Share %", values)
    gf, chart = _frame(slide, pr, XL_CHART_TYPE.LINE_MARKERS, cd)
    s = chart.plots[0].series[0]
    s.smooth = False
    _line(s.format.line, BLUE, 2)
    s.marker.style = XL_MARKER_STYLE.CIRCLE
    s.marker.size = 5
    s.marker.format.fill.solid()
    s.marker.format.fill.fore_color.rgb = _rgb(BLUE)
    _line(s.marker.format.line, "FFFFFF", 1.5)
    for key in ("base", "last"):                               # labels only on the base year and the last year, like the SVG
        if spec[key] in years:
            i = years.index(spec[key])
            dl = s.points[i].data_label
            dl.position = XL_LABEL_POSITION.ABOVE
            _font(dl.font, 8, BLUE, True, fonts)
            d = dl._get_or_add_dLbl()
            nf = _x('<c:numFmt formatCode="0.0&quot;%&quot;" sourceLinked="0"/>')
            d.find(qn("c:idx")).addnext(nf)
    small = pr["h"] < 150
    _style_value_axis(chart.value_axis, fonts, lo=0, hi=spec.get("ymax"), fmt='General"%"', size=7 if small else 8)
    ca = chart.category_axis
    ca.format.line.fill.background()
    ca.major_tick_mark = XL_TICK_MARK.NONE
    _font(ca.tick_labels.font, 7 if small else 8, INK2, fonts=fonts)
    ca._element.txPr.find(qn("a:bodyPr")).set("rot", "0")      # horizontal year labels; PowerPoint skips the ones that do not fit
    ca._element.txPr.find(qn("a:bodyPr")).set("vert", "horz")
    return gf


# ------------------------------------------------------------------ scatter: CAGR x YoY dots
_POS = {"right": XL_LABEL_POSITION.RIGHT, "left": XL_LABEL_POSITION.LEFT, "above": XL_LABEL_POSITION.ABOVE, "below": XL_LABEL_POSITION.BELOW}


def scatter(slide, pr, spec, fonts):
    pts = spec["points"]
    xmin, xmax, ymin, ymax = spec["xmin"], spec["xmax"], spec["ymin"], spec["ymax"]
    up = [p for p in pts if p["up"]]
    dn = [p for p in pts if not p["up"]]
    cd = XyChartData()
    groups = []
    for name, items in (("Above market line", up), ("Below market line", dn)):
        s = cd.add_series(name)
        for p in items:
            s.add_data_point(p["x"], p["y"])
        groups.append(items)
    lines = []
    if spec.get("mx") is not None:
        s = cd.add_series("Market CAGR"); s.add_data_point(spec["mx"], ymin); s.add_data_point(spec["mx"], ymax); lines.append(("mk", len(lines)))
    if spec.get("my") is not None:
        s = cd.add_series("Market YoY"); s.add_data_point(xmin, spec["my"]); s.add_data_point(xmax, spec["my"]); lines.append(("mk", len(lines)))
    if ymin < 0:
        s = cd.add_series("Zero"); s.add_data_point(xmin, 0); s.add_data_point(xmax, 0); lines.append(("zr", len(lines)))
    gf, chart = _frame(slide, pr, XL_CHART_TYPE.XY_SCATTER, cd)
    plot = chart.plots[0]
    for si, (items, col) in enumerate(zip(groups, (DOT_UP, DOT_DN))):
        s = plot.series[si]
        _no_line(s.format)
        s.marker.style = XL_MARKER_STYLE.CIRCLE
        s.marker.size = 7
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = _rgb(col)
        _line(s.marker.format.line, "FFFFFF", 0.75)
        for i, p in enumerate(items):
            dl = s.points[i].data_label
            dl.has_text_frame = True
            dl.text_frame.text = str(p["rank"])
            dl.position = _POS.get(p.get("pos"), XL_LABEL_POSITION.RIGHT)
            for r in dl.text_frame.paragraphs[0].runs:
                _font(r.font, 8, INK, True, fonts)
    for kind, k in lines:
        s = plot.series[2 + k]
        s.marker.style = XL_MARKER_STYLE.NONE
        if kind == "mk":
            _line(s.format.line, MARKET, 0.75, MSO_LINE.DASH)
        else:
            _line(s.format.line, "B4B2A9", 0.75)
    va, ca = chart.value_axis, chart.category_axis
    _style_value_axis(va, fonts, ymin, ymax, spec["ystep"], size=7.5)
    _style_value_axis(ca, fonts, xmin, xmax, spec["xstep"], size=7.5)
    ca.has_major_gridlines = False
    ca.crosses = XL_AXIS_CROSSES.MINIMUM                       # y axis at the left edge, x axis at the bottom (not through 0)
    va.crosses = XL_AXIS_CROSSES.MINIMUM
    ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    va.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    _axis_title(ca, spec.get("xtitle"), fonts)
    _axis_title(va, spec.get("ytitle"), fonts)
    title = spec.get("title")
    if title:
        chart.has_title = True
        tf = chart.chart_title.text_frame
        tf.text = title
        for r in tf.paragraphs[0].runs:
            _font(r.font, 8.5, SIDE_INK.get(spec.get("side"), INK), True, fonts, title)
        t = chart._chartSpace.chart.find(qn("c:title"))
        for old in t.findall(qn("c:layout")):
            t.remove(old)
        t.find(qn("c:tx")).addnext(_x('<c:layout><c:manualLayout><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0.02"/><c:y val="0.0"/></c:manualLayout></c:layout>'))
        ov = t.find(qn("c:overlay"))
        if ov is None:
            t.find(qn("c:layout")).addnext(_x('<c:overlay val="0"/>'))
    _plot_layout(chart, 0.118, 0.11, 0.852, 0.71)
    return gf


KINDS = {"growth": growth, "share": share, "scatter": scatter}


def add(slide, pr, fonts, log=print):
    """Build the native chart for prim `pr` (pr["spec"]); True on success. On any failure the half-built chart is removed and False returned."""
    spec = pr.get("spec") or {}
    fn = KINDS.get(spec.get("kind"))
    if fn is None:
        return False
    before = len(slide.shapes)
    try:
        fn(slide, pr, spec, fonts)
        return True
    except Exception as e:  # noqa: BLE001 - the caller falls back to the picture
        log(f"  ! native {spec.get('kind')} chart failed ({type(e).__name__}: {str(e)[:120]}) - using the picture")
        while len(slide.shapes) > before:
            slide.shapes._spTree.remove(slide.shapes[-1]._element)
        return False
