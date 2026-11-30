// ⑯ PPTX export — DOM -> primitives. Runs inside Chromium AFTER window.fitAll() (computed layout is final).
//
// Evaluated as an expression: returns a function (opts) => { pages, imgs }.
//   pages[i] = { label, bg, prims: [...], warnings: [...] }
//   prims    = { t: "box" | "text" | "img" | "raster", x, y, w, h, ... }   (CSS px, relative to the .page box; 1 px = 9525 EMU)
// Anything PowerPoint cannot draw natively (svg, canvas, svg <img>, CSS transform, gradients, [data-pptx=raster])
// is emitted as { t: "raster", id } and screenshot by Python (element tagged data-pptx-id).
(opts) => {
  const SKIP = new Set(["SCRIPT", "STYLE", "LINK", "META", "HEAD", "TITLE", "NOSCRIPT"]);
  const IMG_TAGS = new Set(["IMG", "SVG", "CANVAS"]);
  const imgs = {};            // id -> src (data URI), deduplicated
  const imgIds = new Map();   // src -> id
  let rasterSeq = 0, cellSeq = 0;

  const pf = (v) => parseFloat(v) || 0;

  const cvs = document.createElement("canvas");
  cvs.width = cvs.height = 1;
  const cctx = cvs.getContext("2d", { willReadFrequently: true });

  function color(c) {
    if (!c || c === "transparent") return null;
    let p;
    const m = /^rgba?\(([^)]+)\)$/.exec(c);
    if (m) {
      p = m[1].split(/[,/\s]+/).filter(Boolean).map(parseFloat);
      if (p.length < 4) p.push(1);
    } else {                       // color(srgb ...) from color-mix(), lab(), oklch() ...: let the canvas convert it
      cctx.clearRect(0, 0, 1, 1);
      cctx.fillStyle = "#000";
      cctx.fillStyle = c;
      cctx.fillRect(0, 0, 1, 1);
      const d = cctx.getImageData(0, 0, 1, 1).data;
      p = [d[0], d[1], d[2], d[3] / 255];
    }
    const a = p[3];
    if (!(a > 0)) return null;
    const h = (n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, "0");
    return { hex: (h(p[0]) + h(p[1]) + h(p[2])).toUpperCase(), a };
  }

  // box-shadow with no blur and `inset` = a coloured strip / ring inside the box (the templates use it for accent bars)
  function shadowBoxes(cs, r, warn) {
    const bs = cs.boxShadow;
    if (!bs || bs === "none") return [];
    const out = [];
    for (const part of bs.split(/,(?![^(]*\))/)) {
      const col = color((/(rgba?\([^)]*\)|color\([^)]*\)|#[0-9a-fA-F]{3,8})/.exec(part) || [])[1]);
      const nums = [...part.matchAll(/(-?\d*\.?\d+)px/g)].map((m) => parseFloat(m[1]));
      const [ox = 0, oy = 0, blur = 0, spread = 0] = nums;
      if (!/\binset\b/.test(part) || blur > 0 || !col) { warn("box-shadow"); continue; }
      if (ox === 0 && oy === 0 && spread > 0) {
        const b = { w: spread, ...col, style: "solid" };
        out.push({ t: "box", x: r.x, y: r.y, w: r.w, h: r.h, fill: null, radius: 0, borders: [b, b, b, b] });
      } else if (ox > 0) out.push({ t: "box", x: r.x, y: r.y, w: ox, h: r.h, fill: col, radius: 0, borders: [null, null, null, null] });
      else if (ox < 0) out.push({ t: "box", x: r.x + r.w + ox, y: r.y, w: -ox, h: r.h, fill: col, radius: 0, borders: [null, null, null, null] });
      else if (oy > 0) out.push({ t: "box", x: r.x, y: r.y, w: r.w, h: oy, fill: col, radius: 0, borders: [null, null, null, null] });
      else if (oy < 0) out.push({ t: "box", x: r.x, y: r.y + r.h + oy, w: r.w, h: -oy, fill: col, radius: 0, borders: [null, null, null, null] });
    }
    return out;
  }

  const inter = (a, b) => {
    if (!b) return a;
    const x = Math.max(a.x, b.x), y = Math.max(a.y, b.y);
    const r = Math.min(a.x + a.w, b.x + b.w), btm = Math.min(a.y + a.h, b.y + b.h);
    return r > x && btm > y ? { x, y, w: r - x, h: btm - y } : null;
  };

  function relRect(r, pr) { return { x: r.left - pr.left, y: r.top - pr.top, w: r.width, h: r.height }; }

  function isPureInline(n) {
    for (const d of n.querySelectorAll("*")) {
      if (IMG_TAGS.has(d.tagName.toUpperCase())) return false;
      const dd = getComputedStyle(d).display;
      if (dd !== "inline" && d.tagName !== "BR") return false;
    }
    return true;
  }

  // raw chart data embedded by charts.py / market_charts.py / report.html.j2 (data-pptx-chart); null when the element has none
  function chartSpec(el, tag, svgImg) {
    try {
      if (tag === "SVG") return JSON.parse(el.getAttribute("data-pptx-chart") || "null");
      if (svgImg) {
        const src = el.currentSrc || el.src, m = /^data:image\/svg\+xml;base64,(.*)$/.exec(src);
        if (!m) return null;
        const xml = new TextDecoder().decode(Uint8Array.from(atob(m[1]), (c) => c.charCodeAt(0)));
        const a = /data-pptx-chart="([^"]*)"/.exec(xml.slice(0, 20000));
        return a ? JSON.parse(a[1].replace(/&quot;/g, '"').replace(/&amp;/g, "&")) : null;
      }
    } catch (e) { /* no spec: stays a picture */ }
    return null;
  }

  function imgId(src) {
    if (!imgIds.has(src)) { const id = "i" + imgIds.size; imgIds.set(src, id); imgs[id] = src; }
    return imgIds.get(src);
  }

  // ---------- text ----------
  function collapse(text, ws) {
    if (ws === "pre" || ws === "pre-wrap" || ws === "break-spaces") return text;
    if (ws === "pre-line") return text.replace(/[ \t\r\f]+/g, " ");
    return text.replace(/[ \t\r\n\f]+/g, " ");
  }

  function transformText(t, tt) {
    if (tt === "uppercase") return t.toUpperCase();
    if (tt === "lowercase") return t.toLowerCase();
    if (tt === "capitalize") return t.replace(/(^|\s)(\S)/g, (_, a, b) => a + b.toUpperCase());
    return t;
  }

  function runStyle(el) {
    const cs = getComputedStyle(el);
    const w = parseInt(cs.fontWeight, 10) || 400;
    const deco = cs.textDecorationLine || "";
    let a = el.closest("a[href]");
    return {
      size: pf(cs.fontSize), bold: w >= 600, italic: cs.fontStyle === "italic" || cs.fontStyle === "oblique",
      color: color(cs.color) || { hex: "000000", a: 1 },
      u: deco.includes("underline"), strike: deco.includes("line-through"),
      spc: cs.letterSpacing === "normal" ? 0 : pf(cs.letterSpacing),
      href: a ? a.href : null, tt: cs.textTransform, ws: cs.whiteSpace,
    };
  }

  // nearest ancestor (or self) that clips, and whether its content is actually cut
  function clipInfo(el, pr) {
    for (let c = el; c && c.tagName !== "BODY"; c = c.parentElement) {
      const cs = getComputedStyle(c);
      if (cs.overflowX !== "visible" || cs.overflowY !== "visible") {
        if (c.classList.contains("page")) return null;
        const cut = c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1;
        if (!cut) return null;
        const r = c.getBoundingClientRect();
        return { left: r.left + pf(cs.borderLeftWidth), right: r.right - pf(cs.borderRightWidth),
                 top: r.top + pf(cs.borderTopWidth), bottom: r.bottom - pf(cs.borderBottomWidth),
                 ellipsis: cs.textOverflow === "ellipsis" || cs.webkitLineClamp !== "none" && cs.webkitLineClamp !== "" };
      }
    }
    return null;
  }

  function charVisible(rect, clip) {
    if (!rect || (rect.width === 0 && rect.height === 0)) return true;    // collapsed whitespace: keep, collapse later
    const cx = rect.left + rect.width / 2;
    return cx >= clip.left - 1 && rect.right <= clip.right + 1.5 && rect.top < clip.bottom - 0.4 * rect.height;
  }

  function markLines(runs, clip) {
    const out = [];
    const rg = document.createRange();
    let line = 0, lastTop = null, cur = null;               // cur = line index of the last piece emitted (null = start of a line)
    const trimEnd = () => {
      for (let i = out.length - 1; i >= 0; i--) {
        if (out[i].br || out[i].lb) return false;
        const t = out[i].text.replace(/\s+$/, "");
        const cut = t.length !== out[i].text.length;
        out[i].text = t;
        if (t.length) return cut;
        if (!cut) return false;
      }
      return false;
    };
    for (const r of runs) {
      if (r.br) { out.push(r); cur = null; lastTop = null; continue; }
      const raw = r.node.nodeValue, lineOf = [];
      for (let i = 0; i < raw.length; i++) {
        if (/\s/.test(raw[i])) continue;
        rg.setStart(r.node, i); rg.setEnd(r.node, i + 1);
        const rc = rg.getClientRects()[0];
        if (clip && rc && !charVisible(rc, clip)) continue;          // cut off by the clipping box: not in r.text either
        if (rc && rc.height > 0) {
          const t = rc.top + rc.height / 2;
          if (lastTop === null) lastTop = t;
          else if (t > lastTop + rc.height * 0.6) { line++; lastTop = t; }
        }
        lineOf.push(line);
      }
      const chars = r.text.split("");
      if (chars.filter((c) => !/\s/.test(c)).length !== lineOf.length) { out.push(r); continue; }   // text was transformed: skip
      let k = 0, buf = "", bufLine = null;
      const pieces = [];
      for (const ch of chars) {
        if (/\s/.test(ch)) { buf += ch; continue; }
        const l = lineOf[k++];
        if (bufLine === null) bufLine = l;
        if (l !== bufLine) { pieces.push({ text: buf, line: bufLine }); buf = ""; bufLine = l; }
        buf += ch;
      }
      pieces.push({ text: buf, line: bufLine });
      for (const p of pieces) {
        let text = p.text;
        if (p.line !== null && cur !== null && p.line !== cur) {
          let sp = trimEnd();
          if (/^\s/.test(text)) { text = text.replace(/^\s+/, ""); sp = true; }
          out.push({ lb: true, sp });
        }
        if (p.line !== null) cur = p.line;
        out.push({ ...r, text });
      }
    }
    return out;
  }

  // paragraph = list of nodes (text nodes + pure-inline elements) sharing one block parent
  function buildParagraph(nodes, blockEl, pr, warnings) {
    const runs = [];
    const lineRects = [];
    const clip = clipInfo(blockEl, pr);
    let truncated = false;

    const addText = (tn) => {
      const st = runStyle(tn.parentElement);
      let raw = tn.nodeValue;
      if (!raw) return;
      if (clip) {                                    // per-character visibility (only for clipped boxes)
        const rg = document.createRange();
        let out = "";
        for (let i = 0; i < raw.length; i++) {
          rg.setStart(tn, i); rg.setEnd(tn, i + 1);
          const rc = rg.getClientRects()[0];
          if (/\s/.test(raw[i]) || charVisible(rc, clip)) out += raw[i]; else truncated = true;
        }
        raw = out;
      }
      const rg2 = document.createRange(); rg2.selectNodeContents(tn);
      for (const rc of rg2.getClientRects()) {
        if (rc.width <= 0 || rc.height <= 0) continue;
        if (clip && rc.top >= clip.bottom - 0.4 * rc.height) continue;       // line fully cut off by the clipping box
        lineRects.push(rc);
      }
      runs.push({ ...st, text: transformText(collapse(raw, st.ws), st.tt), node: tn });
    };

    const visit = (n) => {
      if (n.nodeType === 3) { addText(n); return; }
      if (n.nodeType !== 1) return;
      if (n.tagName === "BR") { runs.push({ br: true }); return; }
      const cs = getComputedStyle(n);
      if (cs.display === "none" || cs.visibility === "hidden") return;
      // inline element with its own background / border -> boxes for each line fragment
      const bg = color(cs.backgroundColor);
      if (bg) for (const rc of n.getClientRects()) {
        const r = relRect(rc, pr);
        if (r.w > 0 && r.h > 0) para_boxes.push({ t: "box", ...r, fill: bg, radius: pf(cs.borderTopLeftRadius), borders: [null, null, null, null] });
      }
      for (const c of n.childNodes) visit(c);
    };
    const para_boxes = [];
    for (const n of nodes) visit(n);
    if (!runs.length) return null;

    // whitespace collapsing across runs + paragraph edges
    let prevSpace = true;
    for (const r of runs) {
      if (r.br) { prevSpace = true; continue; }
      if (r.ws === "pre" || r.ws === "pre-wrap") { prevSpace = false; continue; }
      let t = r.text;
      if (prevSpace) t = t.replace(/^ /, "");
      r.text = t;
      if (t.length) prevSpace = t.endsWith(" ");
    }
    for (let i = runs.length - 1; i >= 0; i--) {
      const r = runs[i];
      if (r.br) continue;
      r.text = r.text.replace(/ $/, "");
      if (r.text.length) break;
    }
    if (truncated) {                                  // clipped box: show an ellipsis where the text was cut
      for (let i = runs.length - 1; i >= 0; i--) {
        if (runs[i].br || !runs[i].text.length) continue;
        runs[i].text = runs[i].text.replace(/\s+$/, "");
        if (clip && clip.ellipsis) runs[i].text = runs[i].text.replace(/.$/, "") + "…";
        break;
      }
    }
    let keep = runs.filter((r) => r.br || r.text.length);
    if (!keep.some((r) => !r.br && /\S/.test(r.text))) return null;
    if (!lineRects.length) return null;
    const tops0 = new Set(lineRects.map((rc) => Math.round(rc.top / 2)));
    // where Chromium broke the lines -> { lb: true, sp } markers (Python decides: hard line break, or let PowerPoint wrap)
    if (tops0.size > 1 || keep.some((r) => r.br)) keep = markLines(keep, clip);
    keep = keep.map((r) => { const { node, ...rest } = r; return rest; });

    const bcs = getComputedStyle(blockEl);
    let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
    for (const rc of lineRects) {
      bx0 = Math.min(bx0, rc.left); by0 = Math.min(by0, rc.top);
      bx1 = Math.max(bx1, clip ? Math.min(rc.right, clip.right) : rc.right);
      by1 = Math.max(by1, clip ? Math.min(rc.bottom, clip.bottom) : rc.bottom);
    }
    const tops = new Set(lineRects.map((rc) => Math.round(rc.top / 2)));
    const multiline = tops.size > 1 || keep.some((r) => r.br);
    const fs = pf(bcs.fontSize);
    const lh = bcs.lineHeight === "normal" ? null : pf(bcs.lineHeight);
    const align = ["center", "right", "end"].includes(bcs.textAlign) ? (bcs.textAlign === "end" ? "right" : bcs.textAlign) : "left";
    const nowrap = bcs.whiteSpace === "nowrap" || bcs.whiteSpace === "pre";
    const firstH = lineRects[0].height;
    const lineH = lh || firstH;
    const topAdj = (lineH - firstH) / 2;                       // half-leading above the first line

    let x = bx0 - pr.left, w = bx1 - bx0;
    const disp = bcs.display;
    const blockLevel = ["block", "table-cell", "list-item", "flow-root"].includes(disp);
    if (multiline && blockLevel && !nowrap) {                  // wrapping width = containing block content width
      const br = blockEl.getBoundingClientRect();
      const cx0 = br.left + pf(bcs.borderLeftWidth) + pf(bcs.paddingLeft);
      const cx1 = br.right - pf(bcs.borderRightWidth) - pf(bcs.paddingRight);
      x = cx0 - pr.left; w = cx1 - cx0;
    }
    let indent = 0;
    if (multiline && blockLevel && !nowrap && align === "left") {
      const minTop = Math.min(...lineRects.map((rc) => rc.top));
      const firstLeft = Math.min(...lineRects.filter((rc) => Math.abs(rc.top - minTop) < 3).map((rc) => rc.left));
      indent = Math.max(0, (firstLeft - pr.left) - x);
    }
    return {
      boxes: para_boxes,
      text: { t: "text", x, y: by0 - pr.top - topAdj, w, h: (by1 - by0) + 2 * topAdj,
              align, wrap: multiline && !nowrap, lh: lh || null, fs, runs: keep, lines: tops.size, indent },
    };
  }

  // ---------- native tables ----------
  function tableEligible(el, cs) {
    if (el.querySelector("img, svg, canvas, table table, video")) return false;      // rich cells (pictures, nested tables) stay shapes
    if (cs.borderCollapse !== "collapse" && (pf(cs.borderSpacing) || 0) > 0.5) return false;
    const n = el.querySelectorAll("td, th").length;
    return n > 0 && n <= 800 && !!el.rows && el.rows.length > 0;
  }

  function snap(vals) {                      // merge edges closer than 0.6 px -> sorted unique grid lines
    const v = [...vals].sort((a, b) => a - b), out = [];
    for (const x of v) if (!out.length || x - out[out.length - 1] > 0.6) out.push(x);
    return out;
  }

  function tableGrid(el, pr) {
    const items = [];
    for (const row of el.rows) for (const c of row.cells) {
      const rc = relRect(c.getBoundingClientRect(), pr);
      if (rc.w < 0.5 || rc.h < 0.5) return null;
      items.push({ c, rc });
    }
    const xs = snap(items.flatMap((i) => [i.rc.x, i.rc.x + i.rc.w])), ys = snap(items.flatMap((i) => [i.rc.y, i.rc.y + i.rc.h]));
    const near = (arr, v) => arr.reduce((b, x, i) => (Math.abs(x - v) < Math.abs(arr[b] - v) ? i : b), 0);
    const cells = items.map(({ c, rc }) => {
      const cs = getComputedStyle(c);
      const c0 = near(xs, rc.x), c1 = near(xs, rc.x + rc.w), r0 = near(ys, rc.y), r1 = near(ys, rc.y + rc.h);
      if (c1 <= c0 || r1 <= r0) return null;
      return { key: c.__pk || (c.__pk = ++cellSeq), r: r0, c: c0, rs: r1 - r0, cs: c1 - c0, valign: cs.verticalAlign === "top" ? "top" : cs.verticalAlign === "bottom" ? "bottom" : "middle",
               pad: [pf(cs.paddingTop), pf(cs.paddingRight), pf(cs.paddingBottom), pf(cs.paddingLeft)] };
    });
    if (cells.some((x) => !x)) return null;
    return { cols: xs.slice(1).map((x, i) => x - xs[i]), rows: ys.slice(1).map((y, i) => y - ys[i]), ox: xs[0], oy: ys[0], cells };
  }

  // ---------- walk ----------
  function emitImg(el, cs, r, clipRect, prims, pr, op) {
    const nw = el.naturalWidth, nh = el.naturalHeight;
    if (!nw || !nh) return;
    const bl = pf(cs.borderLeftWidth), bt = pf(cs.borderTopWidth);
    const cb = { x: r.x + bl + pf(cs.paddingLeft), y: r.y + bt + pf(cs.paddingTop),
                 w: r.w - bl - pf(cs.borderRightWidth) - pf(cs.paddingLeft) - pf(cs.paddingRight),
                 h: r.h - bt - pf(cs.borderBottomWidth) - pf(cs.paddingTop) - pf(cs.paddingBottom) };
    if (cb.w <= 0 || cb.h <= 0) return;
    const fit = cs.objectFit;
    let sc;
    if (fit === "contain") sc = Math.min(cb.w / nw, cb.h / nh);
    else if (fit === "cover") sc = Math.max(cb.w / nw, cb.h / nh);
    else if (fit === "none") sc = 1;
    else if (fit === "scale-down") sc = Math.min(1, Math.min(cb.w / nw, cb.h / nh));
    else sc = null;
    const dw = sc ? nw * sc : cb.w, dh = sc ? nh * sc : cb.h;
    const D = { x: cb.x + (cb.w - dw) / 2, y: cb.y + (cb.h - dh) / 2, w: dw, h: dh };
    let V = inter(D, cb);
    if (V && clipRect) V = inter(V, clipRect);
    if (!V) return;
    prims.push({ t: "img", id: imgId(el.currentSrc || el.src), x: V.x, y: V.y, w: V.w, h: V.h, op,
      crop: { l: (V.x - D.x) / D.w, t: (V.y - D.y) / D.h, r: (D.x + D.w - V.x - V.w) / D.w, b: (D.y + D.h - V.y - V.h) / D.h } });
  }

  function walk(el, st) {
    if (SKIP.has(el.tagName.toUpperCase())) return;
    const cs = getComputedStyle(el);
    if (cs.display === "none") return;
    const op = st.op * (parseFloat(cs.opacity) || 0);
    if (op <= 0.01) return;
    const pr = st.pr;
    const tag = el.tagName.toUpperCase();
    const contents = cs.display === "contents";
    const r = contents ? null : relRect(el.getBoundingClientRect(), pr);
    const visible = cs.visibility !== "hidden";
    const warn = (m) => { if (!st.warnings.includes(m)) st.warnings.push(m); };
    // inside a native table: cell elements get a key (their own box + paragraphs fill the PowerPoint cell), row / group backgrounds are
    // "structure" (-1: drawn under the table), everything nested in a cell (bars, swatches, text in child blocks) stays an overlay shape
    const disp = cs.display;
    const ck = !st.inTable ? undefined : disp === "table-cell" ? (el.__pk || (el.__pk = ++cellSeq)) : (disp.startsWith("table-") && disp !== "table-caption") ? -1 : undefined;
    const tagc = (o) => (ck === undefined ? o : { ...o, cellKey: ck });

    if (!contents && r && visible) {
      const svgImg = tag === "IMG" && /^data:image\/svg/.test(el.currentSrc || el.src || "");
      const gradient = /gradient/.test(cs.backgroundImage) && !el.textContent.trim() && !el.children.length;
      if (tag === "SVG" || tag === "CANVAS" || svgImg || cs.transform !== "none" || el.dataset.pptx === "raster" || gradient) {
        const rr = inter(r, st.clip);
        if (rr && rr.w > 0.5 && rr.h > 0.5) {
          const id = "r" + (rasterSeq++);
          el.setAttribute("data-pptx-id", id);
          const spec = !opts || opts.nativeCharts !== false ? chartSpec(el, tag, svgImg) : null;
          // a chart keeps its picture too (fallback when the native chart cannot be built / is switched off)
          st.prims.push(spec ? { t: "chart", id, spec, x: rr.x, y: rr.y, w: rr.w, h: rr.h } : { t: "raster", id, x: rr.x, y: rr.y, w: rr.w, h: rr.h });
        }
        return;
      }
      if (cs.zIndex !== "auto" && cs.position !== "static") warn("z-index");
      if (/gradient/.test(cs.backgroundImage)) warn("gradient-with-content");

      // own box (background / border)
      const bg = color(cs.backgroundColor);
      const bw = [cs.borderTopWidth, cs.borderRightWidth, cs.borderBottomWidth, cs.borderLeftWidth].map(pf);
      const bcol = [cs.borderTopColor, cs.borderRightColor, cs.borderBottomColor, cs.borderLeftColor].map(color);
      const bsty = [cs.borderTopStyle, cs.borderRightStyle, cs.borderBottomStyle, cs.borderLeftStyle];
      const borders = bw.map((w, i) => (w > 0 && bsty[i] !== "none" && bsty[i] !== "hidden" && bcol[i]) ? { w, ...bcol[i], style: bsty[i] } : null);
      if ((bg || borders.some(Boolean)) && r.w > 0 && r.h > 0 && !(el.classList.contains("page"))) {
        const rr = inter(r, st.clip);
        if (rr) {
          let rad = cs.borderTopLeftRadius;
          rad = rad.endsWith("%") ? pf(rad) / 100 * Math.min(r.w, r.h) : pf(rad);
          st.prims.push(tagc({ t: "box", x: rr.x, y: rr.y, w: rr.w, h: rr.h, fill: bg, radius: rad, borders, op, clipped: rr.w !== r.w || rr.h !== r.h }));
        }
      }
      for (const sb of shadowBoxes(cs, r, warn)) { const rr = inter(sb, st.clip); if (rr) st.prims.push({ ...sb, ...rr, op }); }
      if (tag === "IMG") { emitImg(el, cs, r, st.clip, st.prims, pr, op); return; }
      if (cs.display === "list-item" && cs.listStyleType !== "none") {          // outside list marker (1. / bullet)
        const lt = cs.listStyleType;
        const n = 1 + [...el.parentElement.children].filter((c) => getComputedStyle(c).display === "list-item").indexOf(el);
        const txt = lt === "decimal" ? n + "." : lt === "disc" ? "•" : lt === "circle" ? "◦" : lt === "square" ? "▪" : null;
        if (txt) {
          const stl = runStyle(el), lhm = pf(cs.lineHeight) || stl.size * 1.2, wm = 30;
          st.prims.push({ t: "text", x: r.x - wm - 3, y: r.y + pf(cs.borderTopWidth) + pf(cs.paddingTop), w: wm, h: lhm, align: "right", wrap: false,
                          lh: lhm, op, fs: stl.size, lines: 1, indent: 0, runs: [{ ...stl, text: txt }] });
        }
      }
      // ::before / ::after text (the page number is the only one the templates use)
      if (el.classList.contains("page-no")) {
        const stl = runStyle(el);
        st.prims.push({ t: "text", x: r.x, y: r.y, w: Math.max(r.w, 20), h: Math.max(r.h, 12), align: "left", wrap: false, lh: null, op,
                        fs: stl.size, lines: 1, runs: [{ ...stl, text: String(st.index + 1) }] });
      }
    }

    if (tag === "TABLE" && !contents && r && visible && (!opts || opts.nativeTables !== false) && !st.inTable && tableEligible(el, cs)) {
      const sub = { ...st, op, prims: [], inTable: true };
      const grid = tableGrid(el, pr);
      if (grid) {
        for (const c of el.children) walk(c, sub);
        st.prims.push({ t: "table", x: r.x, y: r.y, w: r.w, h: r.h, op, ...grid, prims: sub.prims });
        return;
      }
    }

    // children: group text / pure-inline nodes into paragraphs, recurse into blocks
    let childClip = st.clip;
    if (!contents && r && (cs.overflowX !== "visible" || cs.overflowY !== "visible")) {
      const bl = pf(cs.borderLeftWidth), bt = pf(cs.borderTopWidth);
      const cr = { x: r.x + bl, y: r.y + bt, w: r.w - bl - pf(cs.borderRightWidth), h: r.h - bt - pf(cs.borderBottomWidth) };
      childClip = inter(cr, st.clip) || { x: 0, y: 0, w: 0, h: 0 };
    }
    const sub = { ...st, op, clip: childClip };
    let para = [];
    const flush = () => {
      if (para.length) {
        const out = buildParagraph(para, el, pr, st.warnings);
        if (out) {
          out.text.op = op;
          if (ck > 0) out.text.cellKey = ck;
          if ((tag === "H1" || tag === "H2") && !st.flags.titled) { out.text.title = true; st.flags.titled = true; }
          st.prims.push(...out.boxes.map((b) => ({ ...b, op })), out.text);
        }
      }
      para = [];
    };
    if (!visible) { for (const c of el.children) walk(c, sub); return; }
    for (const n of el.childNodes) {
      if (n.nodeType === 3) { para.push(n); continue; }
      if (n.nodeType !== 1) continue;
      const ncs = getComputedStyle(n);
      const nt = n.tagName.toUpperCase();
      if (nt === "BR") { para.push(n); continue; }
      if (!IMG_TAGS.has(nt) && ncs.display === "inline" && ncs.position !== "absolute" && ncs.transform === "none" && isPureInline(n)) { para.push(n); continue; }
      flush();
      walk(n, sub);
    }
    flush();
  }

  const pages = [];
  const pageEls = [...document.querySelectorAll(".page")];
  const only = opts && opts.labels ? new Set(opts.labels) : null;
  pageEls.forEach((pg, index) => {
    if (only && !only.has(pg.dataset.label)) return;
    const pr = pg.getBoundingClientRect();
    const st = { pr, clip: { x: 0, y: 0, w: pr.width, h: pr.height }, op: 1, prims: [], warnings: [], index, flags: {} };
    const pcs = getComputedStyle(pg);
    walk(pg, st);
    pages.push({ index, label: pg.dataset.label || "", bg: (color(pcs.backgroundColor) || { hex: "FFFFFF" }).hex, prims: st.prims, warnings: st.warnings });
  });
  return { pages, imgs };
}
