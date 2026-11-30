# -*- coding: utf-8 -*-
"""
⑯ PPTX export — HTML report -> editable PowerPoint (python-pptx), the sibling of render.html_to_pdf

How it works (Phase 0 spike):
  1. Chromium loads the report HTML (print media, same as the PDF), a font override is injected and window.fitAll() runs,
     so the computed layout already uses the fonts PowerPoint will use.
  2. pptx_extract.js walks every .page and returns primitives (box / text / img / raster) in CSS px (1 px = 9525 EMU).
  3. Anything PowerPoint cannot draw natively (svg charts, gradients, transforms) is screenshot as a transparent PNG.
  4. python-pptx builds one slide per page: real text boxes (editable), rectangles, pictures.

Fonts: latin + complex-script (Thai) typefaces are set per run so Windows and Mac pick fonts that exist on both.
"""
import base64
import io
import time
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

from trendlab.reports.shared import pptx_charts

HERE = Path(__file__).resolve().parent
EXTRACT_JS = (HERE / "pptx_extract.js").read_text(encoding="utf-8")

PX = 9525                                    # EMU per CSS px (960 px = 10 in)
SLIDE_W, SLIDE_H = 960 * PX, 540 * PX
FONT_SETS = {                                # key -> (latin, complex script / Thai)
    "calibri": ("Calibri", "Tahoma"),        # looks closest to Segoe UI but is 8-12% narrower and needs Office on a Mac
    "arial": ("Arial", "Tahoma"),            # same width as Segoe UI (+2%) -> line breaks / box fit stay close to the PDF; on every Windows + Mac
}
DEFAULT_FONTS = "arial"
TEXT_SLACK = 1.03                            # PowerPoint measures text a little differently from Chromium: widen wrapping boxes
PAGE_RIGHT = 954                             # never let a text box run past the page edge (px)
NATIVE_TABLES = True                         # real PowerPoint tables for text tables (bars / swatches / pictures inside cells stay shapes on top)
NATIVE_CHARTS = True                         # build real PowerPoint charts from the data embedded in the SVGs (False = pictures)
LINE_MODE = "auto"                           # "hard": break lines where Chromium did | "soft": let PowerPoint wrap | "auto": see _is_hard
HARD_MAX_LINES = 3


def _emu(v):
    return Emu(int(round(v * PX)))


# ---------------------------------------------------------------- extraction (Chromium)
def font_override_css(fonts):
    latin, cs = FONT_SETS[fonts] if isinstance(fonts, str) else fonts
    stack = f'"{latin}", "{cs}", sans-serif'
    return f"html *, svg text {{ font-family: {stack} !important; }}"


RASTER_CSS = """
html.pptx-raster, html.pptx-raster body, html.pptx-raster .page { background: transparent !important; }
html.pptx-raster * { visibility: hidden !important; }
html.pptx-raster .pptx-target, html.pptx-raster .pptx-target * { visibility: visible !important; }
"""


def extract(html, fonts=DEFAULT_FONTS, labels=None, scale=2, log=print):
    """-> (pages, imgs). raster prims get "png" bytes. Runs Chromium once."""
    from playwright.sync_api import sync_playwright

    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            ctx = browser.new_context(viewport={"width": 960, "height": 540}, device_scale_factor=scale)
            page = ctx.new_page()
            page.set_content(html, wait_until="load")
            page.emulate_media(media="print")
            page.add_style_tag(content=font_override_css(fonts))
            overflow = page.evaluate("window.fitAll()")
            for item in overflow:
                log(f"  ! text still overflows after fitAll with {fonts}: {item}")
            res = page.evaluate(f"({EXTRACT_JS})", {"labels": labels, "nativeCharts": NATIVE_CHARTS, "nativeTables": NATIVE_TABLES})
            t1 = time.time()
            page.add_style_tag(content=RASTER_CSS)
            origins = page.evaluate("[...document.querySelectorAll('.page')].map(p => { const r = p.getBoundingClientRect();"
                                    " return { x: r.left + scrollX, y: r.top + scrollY }; })")
            page.evaluate("document.documentElement.classList.add('pptx-raster')")
            n_raster = 0
            for pg in res["pages"]:
                for pr in pg["prims"]:
                    if pr["t"] not in ("raster", "chart"):
                        continue
                    page.evaluate("(id) => document.querySelector(`[data-pptx-id=\"${id}\"]`).classList.add('pptx-target')", pr["id"])
                    o = origins[pg["index"]]              # clip in document coordinates: page origin + offset inside the page
                    clip = {"x": o["x"] + pr["x"], "y": o["y"] + pr["y"], "width": pr["w"], "height": pr["h"]}
                    pr["png"] = page.screenshot(clip=clip, omit_background=True, full_page=True)
                    page.evaluate("(id) => document.querySelector(`[data-pptx-id=\"${id}\"]`).classList.remove('pptx-target')", pr["id"])
                    n_raster += 1
            log(f"  chromium: extract {t1 - t0:.1f}s, {n_raster} rasters {time.time() - t1:.1f}s")
        finally:
            browser.close()
    return res["pages"], res["imgs"]


# ---------------------------------------------------------------- build (python-pptx)
def _rgb(hexstr):
    return RGBColor.from_string(hexstr)


def _strip_style(shape):
    st = shape._element.find(qn("p:style"))
    if st is not None:
        shape._element.remove(st)


def _set_alpha(fill_elm, alpha):
    if alpha is None or alpha >= 0.999:
        return
    clr = fill_elm.find(qn("a:srgbClr"))
    if clr is not None:
        a = etree.SubElement(clr, qn("a:alpha"))
        a.set("val", str(int(round(alpha * 100000))))


def _alpha_line(line, alpha):
    ln = line._get_or_add_ln()
    sf = ln.find(qn("a:solidFill"))
    if sf is not None:
        _set_alpha(sf, alpha)


def _dash(line, style):
    if style == "dashed":
        line.dash_style = MSO_LINE.DASH
    elif style == "dotted":
        line.dash_style = MSO_LINE.ROUND_DOT


def _add_box(slide, pr):
    x, y, w, h = pr["x"], pr["y"], pr["w"], pr["h"]
    op = pr.get("op", 1)
    borders = pr.get("borders") or [None] * 4
    uniform = (all(borders) and all(b["w"] == borders[0]["w"] and b["hex"] == borders[0]["hex"] and b["style"] == borders[0]["style"]
                                    for b in borders))
    fill = pr.get("fill")
    if fill or uniform:
        inset = borders[0]["w"] / 2 if uniform else 0
        rad = pr.get("radius") or 0
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rad > 0.5 else MSO_SHAPE.RECTANGLE,
                                     _emu(x + inset), _emu(y + inset), _emu(max(w - 2 * inset, 0.5)), _emu(max(h - 2 * inset, 0.5)))
        _strip_style(shp)
        if rad > 0.5:
            shp.adjustments[0] = min(0.5, rad / max(min(w, h), 1))
        if fill:
            shp.fill.solid()
            shp.fill.fore_color.rgb = _rgb(fill["hex"])
            _set_alpha(shp.fill._xPr.find(qn("a:solidFill")), fill["a"] * op)
        else:
            shp.fill.background()
        if uniform:
            b = borders[0]
            shp.line.width = Pt(b["w"] * 0.75)
            shp.line.color.rgb = _rgb(b["hex"])
            _alpha_line(shp.line, b["a"] * op)
            _dash(shp.line, b["style"])
        else:
            shp.line.fill.background()
    if not uniform:
        for side, b in zip("trbl", borders):
            if not b:
                continue
            bw = b["w"]
            if side == "t":
                p1, p2 = (x, y + bw / 2), (x + w, y + bw / 2)
            elif side == "b":
                p1, p2 = (x, y + h - bw / 2), (x + w, y + h - bw / 2)
            elif side == "l":
                p1, p2 = (x + bw / 2, y), (x + bw / 2, y + h)
            else:
                p1, p2 = (x + w - bw / 2, y), (x + w - bw / 2, y + h)
            ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, _emu(p1[0]), _emu(p1[1]), _emu(p2[0]), _emu(p2[1]))
            _strip_style(ln)
            ln.line.width = Pt(bw * 0.75)
            ln.line.color.rgb = _rgb(b["hex"])
            _alpha_line(ln.line, b["a"] * op)
            _dash(ln.line, b["style"])


def _set_fonts(run, latin, cs):
    run.font.name = latin
    rpr = run._r.get_or_add_rPr()
    lat = rpr.find(qn("a:latin"))
    for tag in ("a:ea", "a:cs"):
        old = rpr.find(qn(tag))
        if old is not None:
            rpr.remove(old)
    ea = etree.Element(qn("a:ea"))
    ea.set("typeface", cs)
    csn = etree.Element(qn("a:cs"))
    csn.set("typeface", cs)
    lat.addnext(ea)
    ea.addnext(csn)


def _script_segments(text):
    """Split into (segment, is_thai). Thai letters take the Thai face; Latin letters/digits the Latin face (as Chromium's font stack did);
    spaces and punctuation stay with the segment before them."""
    segs, cur, cur_thai = [], "", None
    for ch in text:
        if "฀" <= ch <= "๿":
            kind = True
        elif ch.isalnum():
            kind = False
        else:
            kind = cur_thai
        if kind is None:                      # leading neutral characters: wait for the first real letter
            cur += ch
            continue
        if cur_thai is None or kind == cur_thai:
            cur += ch
            cur_thai = kind
        else:
            segs.append((cur, cur_thai))
            cur, cur_thai = ch, kind
    if cur:
        segs.append((cur, bool(cur_thai)))
    return segs


def _is_hard(pr):
    """Break lines exactly where Chromium did (no re-wrap) - safest for short / centred labels; long left-aligned body text stays reflowable."""
    if pr["lines"] > 1 and not any(r.get("lb") or r.get("br") for r in pr["runs"]):
        return False                          # no line markers (could not be mapped): hard breaks are impossible, let PowerPoint wrap
    if LINE_MODE == "hard":
        return True
    if LINE_MODE == "soft":
        return False
    return pr["lines"] <= HARD_MAX_LINES or pr["align"] != "left" or pr["w"] < 160


HLINK_EXT = ('<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:ext uri="{A12FA001-AC4F-418D-AE19-62706E023703}">'
             '<ahyp:hlinkClr xmlns:ahyp="http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor" val="tx"/></a:ext></a:extLst>')


def _fill_para(para, pr, fonts, hard, allow_shape_link=True):
    """Fill one PowerPoint paragraph from a text prim (alignment, exact line spacing, indent, runs with fonts / colour / links).
    Returns the link to put on the whole shape when every run shares one (None otherwise)."""
    latin, cs = fonts
    para.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[pr["align"]]
    lh = pr.get("lh")
    para.line_spacing = Pt((lh if lh else pr["fs"] * 1.2) * 0.75)
    para.space_before = para.space_after = Pt(0)
    if pr.get("indent", 0) > 1:               # first line starts after an inline chip / text-indent
        ppr = para._p.get_or_add_pPr()
        ppr.set("marL", "0")
        ppr.set("indent", str(int(round(pr["indent"] * PX))))
    op = pr.get("op", 1)
    hrefs = {r.get("href") for r in pr["runs"] if "text" in r and r["text"].strip()}
    shape_link = hrefs.pop() if allow_shape_link and len(hrefs) == 1 and None not in hrefs else None
    pending_space = False
    for r in pr["runs"]:
        if r.get("br"):
            para.add_line_break()
            continue
        if r.get("lb"):
            if hard:
                para.add_line_break()
            else:
                pending_space = bool(r.get("sp"))
            continue
        text = r["text"]
        if not text:
            continue
        if pending_space:
            text, pending_space = " " + text.lstrip(), False
        for seg, thai in _script_segments(text):
            run = para.add_run()
            run.text = seg
            f = run.font
            f.size = Pt(round(r["size"] * 0.75, 2))
            f.bold = bool(r["bold"])
            f.italic = bool(r["italic"])
            if r.get("u"):
                f.underline = True
            f.color.rgb = _rgb(r["color"]["hex"])
            # PowerPoint takes Thai glyphs from the *latin* slot, so Thai segments need the Thai face there (cs/ea alone is not enough)
            _set_fonts(run, cs if thai else latin, cs)
            rpr = run._r.get_or_add_rPr()
            if r["color"]["a"] * op < 0.999:
                _set_alpha(rpr.find(qn("a:solidFill")), r["color"]["a"] * op)
            if r.get("strike"):
                rpr.set("strike", "sngStrike")
            if r.get("spc"):
                rpr.set("spc", str(int(round(r["spc"] * 0.75 * 100))))
            if r.get("href") and not shape_link:
                run.hyperlink.address = r["href"]
                hl = rpr.find(qn("a:hlinkClick"))
                if hl is not None:                # "use the text colour" for the link (PowerPoint 365); older versions show the theme link colour
                    hl.append(etree.fromstring(HLINK_EXT))
    return shape_link


def _add_text(slide, pr, fonts, shp=None):
    hard = _is_hard(pr)
    wrap = bool(pr["wrap"]) and not hard
    x, w0 = pr["x"], pr["w"]
    if wrap:                                  # reflowable: a little room so PowerPoint's slightly wider measuring does not add a line
        w = w0 * TEXT_SLACK
        if pr["align"] == "center":
            x -= (w - w0) / 2
        elif pr["align"] == "right":
            x -= (w - w0)
        elif x + w > PAGE_RIGHT:
            w = max(w0, PAGE_RIGHT - x)
    else:                                     # never wraps: extra room on the side the text grows into
        extra = max(8, w0 * 0.08)
        w = w0 + extra
        if pr["align"] == "center":
            x -= extra / 2
        elif pr["align"] == "right":
            x -= extra
        elif x + w > PAGE_RIGHT + 6:
            w = max(w0, PAGE_RIGHT + 6 - x)
    if shp is None:
        shp = slide.shapes.add_textbox(_emu(x), _emu(pr["y"]), _emu(w), _emu(pr["h"]))
    else:                                     # the slide's title placeholder
        shp.left, shp.top, shp.width, shp.height = _emu(x), _emu(pr["y"]), _emu(w), _emu(pr["h"])
    tf = shp.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = wrap
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    shape_link = _fill_para(tf.paragraphs[0], pr, fonts, hard)
    if shape_link:
        shp.click_action.hyperlink.address = shape_link


NO_STYLE_TABLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"      # "No Style, No Grid"


def _cell_border(side, b, op=1):
    """a:lnL / lnR / lnT / lnB of a table cell (these must come before the fill element inside a:tcPr)"""
    tag = {"t": "a:lnT", "r": "a:lnR", "b": "a:lnB", "l": "a:lnL"}[side]
    ln = etree.Element(qn(tag))
    if b:
        ln.set("w", str(max(1, int(round(b["w"] * 0.75 * 12700)))))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", b["hex"])
        if b["a"] * op < 0.999:
            etree.SubElement(clr, qn("a:alpha")).set("val", str(int(round(b["a"] * op * 100000))))
        etree.SubElement(ln, qn("a:prstDash")).set("val", {"dashed": "dash", "dotted": "sysDot"}.get(b["style"], "solid"))
    else:
        ln.set("w", "0")
        etree.SubElement(ln, qn("a:noFill"))
    return ln


def _split_table(pr):
    """Sort what the extractor found inside a <table>: prims with a cellKey fill that cell, cellKey -1 (row / group backgrounds) go under the
    table, the rest (bars, swatches, text in child blocks) are drawn on top as ordinary shapes."""
    by_key = {c["key"]: c for c in pr["cells"]}
    content = {k: {"box": None, "texts": []} for k in by_key}
    under, over = [], []
    for sub in pr["prims"]:
        k = sub.get("cellKey")
        if k is None:
            over.append(sub)
        elif k == -1:
            under.append(sub)
        elif k in content:
            if sub["t"] == "box":
                content[k]["box"] = sub
            elif sub["t"] == "text":
                content[k]["texts"].append(sub)
            else:
                over.append(sub)
        else:
            raise ValueError("prim for an unknown table cell")
    return under, over, content, by_key


def _build_table(slide, pr, fonts, content, by_key):
    cols, rows = pr["cols"], pr["rows"]
    gf = slide.shapes.add_table(len(rows), len(cols), _emu(pr["ox"]), _emu(pr["oy"]), _emu(sum(cols)), _emu(sum(rows)))
    tbl = gf.table
    tblpr = tbl._tbl.tblPr
    for a in ("firstRow", "firstCol", "lastRow", "lastCol", "bandRow", "bandCol"):
        tblpr.set(a, "0")
    sid = tblpr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblpr, qn("a:tableStyleId"))
    sid.text = NO_STYLE_TABLE
    for i, w in enumerate(cols):
        tbl.columns[i].width = _emu(w)
    for i, h in enumerate(rows):
        tbl.rows[i].height = _emu(h)
    late = []
    for key, meta in by_key.items():
        cell = tbl.cell(meta["r"], meta["c"])
        if meta["rs"] > 1 or meta["cs"] > 1:
            cell.merge(tbl.cell(meta["r"] + meta["rs"] - 1, meta["c"] + meta["cs"] - 1))
        t, r_, b_, l_ = meta["pad"]
        cell.margin_top, cell.margin_right, cell.margin_bottom, cell.margin_left = (_emu(v) for v in (t, r_, b_, l_))
        cell.vertical_anchor = {"top": MSO_ANCHOR.TOP, "bottom": MSO_ANCHOR.BOTTOM}.get(meta["valign"], MSO_ANCHOR.MIDDLE)
        box = content[key]["box"] or {}
        tcpr = cell._tc.get_or_add_tcPr()
        borders = box.get("borders") or [None] * 4
        merged = meta["rs"] > 1 or meta["cs"] > 1
        if merged and any(borders):
            # PowerPoint only draws a merged cell's border along its first column / row: draw it as lines on top of the table instead
            late.append({"x": pr["ox"] + sum(cols[:meta["c"]]), "y": pr["oy"] + sum(rows[:meta["r"]]), "w": sum(cols[meta["c"]:meta["c"] + meta["cs"]]),
                         "h": sum(rows[meta["r"]:meta["r"] + meta["rs"]]), "fill": None, "radius": 0, "borders": borders, "op": box.get("op", 1)})
        for i, side in enumerate("lrtb"):                       # borders first: they precede the fill in a:tcPr (order lnL lnR lnT lnB)
            tcpr.append(_cell_border(side, None if merged else borders["trbl".index(side)], box.get("op", 1)))
        fill = box.get("fill")
        if fill:
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(fill["hex"])
            _set_alpha(tcpr.find(qn("a:solidFill")), fill["a"] * box.get("op", 1))
        else:
            cell.fill.background()
        tf = cell.text_frame
        tf.word_wrap = True
        texts = content[key]["texts"]
        for j, tp in enumerate(texts):
            para = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            _fill_para(para, tp, fonts, hard=True, allow_shape_link=False)
        if not texts:                 # an empty cell is still as tall as one 18 pt line in PowerPoint: shrink the end-of-paragraph mark
            para = tf.paragraphs[0]
            para.line_spacing = Pt(1)
            end = para._p.find(qn("a:endParaRPr"))
            if end is None:
                end = etree.SubElement(para._p, qn("a:endParaRPr"))
            end.set("sz", "100")
    for b in late:
        _add_box(slide, b)
    return gf


def _data_bytes(src):
    if src.startswith("data:"):
        head, _, b64 = src.partition(",")
        return base64.b64decode(b64) if ";base64" in head else b64.encode()
    return None


def _add_picture(slide, data, pr):
    pic = slide.shapes.add_picture(io.BytesIO(data), _emu(pr["x"]), _emu(pr["y"]), _emu(pr["w"]), _emu(pr["h"]))
    crop = pr.get("crop")
    if crop:
        pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = (max(0.0, crop[k]) for k in "ltrb")
    op = pr.get("op", 1)
    if op < 0.999:
        blip = pic._element.xpath(".//a:blip")[0]
        amt = etree.SubElement(blip, qn("a:alphaModFix"))
        amt.set("amt", str(int(round(op * 100000))))
    return pic


def build(pages, imgs, out_path, fonts=DEFAULT_FONTS, log=print):
    fonts = FONT_SETS[fonts] if isinstance(fonts, str) else fonts
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(SLIDE_W), Emu(SLIDE_H)
    layout = prs.slide_layouts[5]             # "Title Only": gives every slide a real title (outline / navigation / accessibility)
    stats = {"box": 0, "text": 0, "img": 0, "raster": 0, "skipped_img": 0}
    for pg in pages:
        slide = prs.slides.add_slide(layout)
        title_shape = slide.shapes.title
        state = {"title": False}
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = _rgb(pg["bg"])

        def emit(pr):
            t = pr["t"]
            if t == "box":
                _add_box(slide, pr)
            elif t == "text":
                if pr.get("title") and not state["title"]:
                    _add_text(slide, pr, fonts, shp=title_shape)
                    slide.shapes._spTree.append(title_shape._element)      # on top of the header bar drawn before it
                    state["title"] = True
                else:
                    _add_text(slide, pr, fonts)
            elif t == "img":
                data = _data_bytes(imgs[pr["id"]])
                if data is None:
                    stats["skipped_img"] += 1
                    return
                _add_picture(slide, data, pr)
            elif t in ("raster", "chart"):
                if t == "chart" and NATIVE_CHARTS and pptx_charts.add(slide, pr, fonts, log=log):
                    stats["native_chart"] = stats.get("native_chart", 0) + 1
                elif pr.get("png"):
                    _add_picture(slide, pr["png"], pr)
            elif t == "table":
                native = False
                if NATIVE_TABLES:
                    before = len(slide.shapes)
                    try:
                        under, over, content, by_key = _split_table(pr)
                        for sub in under:
                            emit(sub)
                        _build_table(slide, pr, fonts, content, by_key)
                        for sub in over:
                            emit(sub)
                        native = True
                        stats["native_table"] = stats.get("native_table", 0) + 1
                    except Exception as e:  # noqa: BLE001 - fall back to plain shapes below
                        log(f"  ! native table failed ({type(e).__name__}: {str(e)[:120]}) - using shapes")
                        while len(slide.shapes) > before:
                            slide.shapes._spTree.remove(slide.shapes[-1]._element)
                if not native:
                    for sub in pr["prims"]:
                        emit(sub)
            stats[t] = stats.get(t, 0) + 1

        for pr in pg["prims"]:
            emit(pr)
        if not state["title"]:
            title_shape._element.getparent().remove(title_shape._element)
    prs.save(str(out_path))
    log(f"  pptx: {len(pages)} slides, {stats}")
    return stats


def html_to_pptx(html, pptx_path, fonts=DEFAULT_FONTS, labels=None, log=print):
    """Sibling of render.html_to_pdf. Returns {"slides": n, "warnings": {label: [unsupported CSS seen]}, "overflow": [boxes that still overflow]}."""
    notes = []

    def collect(msg):
        notes.append(msg)
        log(msg)

    pages, imgs = extract(html, fonts=fonts, labels=labels, log=collect)
    build(pages, imgs, pptx_path, fonts=fonts, log=log)
    return {"slides": len(pages), "warnings": {pg["label"]: pg["warnings"] for pg in pages if pg["warnings"]},
            "overflow": [m.split(": ", 1)[-1] for m in notes if "still overflows" in m]}


def main():
    global LINE_MODE, NATIVE_CHARTS, NATIVE_TABLES
    import argparse

    parser = argparse.ArgumentParser(description="Convert a report HTML file (--keep-html) to an editable .pptx")
    parser.add_argument("html", help="report HTML file (pages are <section class=\"page\"> 960x540)")
    parser.add_argument("out", help="output .pptx path")
    parser.add_argument("--fonts", choices=sorted(FONT_SETS), default=DEFAULT_FONTS, help=f"latin font set (default {DEFAULT_FONTS}; Thai always Tahoma)")
    parser.add_argument("--lines", choices=["auto", "hard", "soft"], default=LINE_MODE,
                        help="auto: break short text where Chromium did, let long paragraphs reflow | hard: always break where Chromium did | soft: always reflow")
    parser.add_argument("--no-native-charts", action="store_true", help="keep the report charts as pictures instead of editable PowerPoint charts")
    parser.add_argument("--no-native-tables", action="store_true", help="keep text tables as separate shapes instead of PowerPoint tables")
    args = parser.parse_args()
    LINE_MODE = args.lines
    if args.no_native_charts:
        NATIVE_CHARTS = False
    if args.no_native_tables:
        NATIVE_TABLES = False
    res = html_to_pptx(Path(args.html).read_text(encoding="utf-8"), args.out, fonts=args.fonts)
    for label, warns in res["warnings"].items():
        print(f"  note: slide '{label}' uses CSS that is only approximated: {', '.join(warns)}")


if __name__ == "__main__":
    main()
