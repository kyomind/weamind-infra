#!/usr/bin/env python3
"""Convert a built diagram HTML into a draw.io file that people can edit by hand.

Usage:
  python3 to_drawio.py IN.html OUT.drawio

Reads the diagram as headless Chromium lays it out, in both themes, and writes one
uncompressed .drawio file:
  - groups become containers, nested as they sit on the canvas
  - nodes become tiles with the logo embedded and the name and role as their label
  - edges stay attached to their nodes, so moving a node in draw.io drags its arrows along;
    edge labels move with their edge
  - colors are light-dark() pairs, so the diagram follows draw.io's dark mode. draw.io can't
    swap a logo per theme, so where the HTML swaps in a dark-theme logo, the light one gets a
    white backing in dark mode instead
  - fonts (Geist, JetBrains Mono) load from Google Fonts when the file is opened

The file opens at https://app.diagrams.net (drag it in), in draw.io Desktop, and in the
VS Code draw.io extension. Needs Playwright with Chromium, set up as for render_png.py.
"""
import html, pathlib, re, sys
from xml.sax.saxutils import quoteattr

# python -I and PYTHONSAFEPATH leave the script's own folder off sys.path
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from render_png import launch

FONTS = {"Geist": "https://fonts.googleapis.com/css2?family=Geist:wght@400;700",
         "JetBrains Mono": "https://fonts.googleapis.com/css2?family=JetBrains+Mono"}
NEAR_TILE = 12
BELOW_TEXT = 24
# draw.io puts this much space above a top-aligned label (mxText.prototype.baseSpacingTop)
DRAWIO_TOP = 5

EXTRACT = r"""() => {
  const canvas = document.querySelector('.canvas');
  if (!canvas) return null;
  const c = canvas.getBoundingClientRect();
  const box = el => { const r = el.getBoundingClientRect(); return [r.left - c.left, r.top - c.top, r.width, r.height]; };
  const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const paper = getComputedStyle(canvas).backgroundColor;
  const fill = color => { ctx.fillStyle = 'rgba(0,0,0,0)'; ctx.fillStyle = color; ctx.fillRect(0, 0, 1, 1); };
  // draw.io has one opacity per shape, not per theme, so translucent colors are flattened onto the paper
  const hex = color => {
    if (!color || color === 'none') return null;
    ctx.clearRect(0, 0, 1, 1); fill(color);
    if (ctx.getImageData(0, 0, 1, 1).data[3] === 0) return null;
    fill(paper); fill(color);
    return '#' + [...ctx.getImageData(0, 0, 1, 1).data.slice(0, 3)].map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase();
  };
  const border = s => s.borderTopStyle === 'none' || !parseFloat(s.borderTopWidth) ? null : hex(s.borderTopColor);
  const img = el => {
    const i = [...el.querySelectorAll(':scope > img')].find(i => getComputedStyle(i).display !== 'none');
    return i ? {src: i.src, box: box(i), plate: hex(getComputedStyle(i).backgroundColor)} : null;
  };
  const text = el => {
    if (!el) return null;
    const s = getComputedStyle(el);
    return {text: el.textContent.trim(), box: box(el), color: hex(s.color), size: parseFloat(s.fontSize), weight: parseInt(s.fontWeight)};
  };
  const svg = canvas.querySelector('svg.edges');
  return {
    title: document.title.trim(), paper: hex(paper),
    groups: [...canvas.querySelectorAll('.group')].map(g => {
      const s = getComputedStyle(g), l = g.querySelector(':scope > .g-label');
      return {box: box(g), fill: hex(s.backgroundColor), stroke: border(s), width: parseFloat(s.borderTopWidth),
              dashed: s.borderTopStyle === 'dashed', radius: parseFloat(s.borderTopLeftRadius),
              label: l && {...text(l), img: img(l), gap: parseFloat(getComputedStyle(l).columnGap) || 0}};
    }),
    nodes: [...canvas.querySelectorAll('.node')].map(n => {
      const t = n.querySelector('.tile'), s = getComputedStyle(t);
      return {box: box(n), tile: box(t), fill: hex(s.backgroundColor), stroke: border(s), radius: parseFloat(s.borderTopLeftRadius),
              img: img(t), name: text(n.querySelector('.name')), role: text(n.querySelector('.role'))};
    }),
    edges: svg ? [...svg.querySelectorAll('path')].filter(p => !p.closest('defs, marker')).map(p => {
      const s = getComputedStyle(p);
      return {d: p.getAttribute('d'), stroke: hex(s.stroke), width: parseFloat(s.strokeWidth),
              dash: s.strokeDasharray === 'none' ? null : s.strokeDasharray.match(/[\d.]+/g).join(' '),
              start: p.getAttribute('marker-start'), end: p.getAttribute('marker-end')};
    }) : [],
    labels: svg ? [...svg.querySelectorAll('text')].map(t => {
      const b = t.getBBox(), s = getComputedStyle(t);
      return {text: t.textContent.trim(), center: [b.x + b.width / 2, b.y + b.height / 2], color: hex(s.fill), size: parseFloat(s.fontSize)};
    }) : [],
  };
}"""


def ld(light, dark):
    """A draw.io color for both themes."""
    if light == dark:
        return light or "none"
    return f"light-dark({light or 'transparent'},{dark or 'transparent'})"


def style(**kw):
    return "".join(f"{k}={v};" for k, v in kw.items() if v is not None)


def num(v):
    return f"{round(v, 2):g}"


def contains(outer, inner):
    ox, oy, ow, oh = outer
    x, y, w, h = inner
    return ox - 1 <= x and oy - 1 <= y and x + w <= ox + ow + 1 and y + h <= oy + oh + 1


def polylines(d):
    """Points of an SVG path made of straight segments, one list per subpath."""
    out, x, y, cmd = [], 0.0, 0.0, None
    toks = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", d)
    i = 0
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in "Zz" and out:
                out[-1].append(out[-1][0])
            continue
        if cmd not in ("M", "m", "L", "l", "H", "h", "V", "v"):
            sys.exit(f"edge path {d!r}: only M, L, H and V segments can be converted")
        n = 2 if cmd in "MmLl" else 1
        a = [float(t) for t in toks[i:i + n]]; i += n
        if cmd == "M": x, y = a
        elif cmd == "m": x, y = x + a[0], y + a[1]
        elif cmd == "L": x, y = a
        elif cmd == "l": x, y = x + a[0], y + a[1]
        elif cmd == "H": x = a[0]
        elif cmd == "h": x += a[0]
        elif cmd == "V": y = a[0]
        elif cmd == "v": y += a[0]
        if cmd in "Mm":
            out.append([]); cmd = "L" if cmd == "M" else "l"
        if not out[-1] or out[-1][-1] != (x, y):
            out[-1].append((x, y))
    return [p for p in out if len(p) > 1]


def attach(p, nodes):
    """The node an edge end belongs to, and that end as a point relative to the node's tile.
    Ends just outside a tile move onto its border; an end below a node's text stays where it is,
    so the line still never runs through the name."""
    px, py = p
    for n in nodes:
        x, y, w, h = n["tile"]
        if y <= py <= y + h and x - NEAR_TILE <= px <= x + w + NEAR_TILE and not x < px < x + w:
            return n, (0 if px <= x else 1, (py - y) / h)
        if x <= px <= x + w and y - NEAR_TILE <= py <= y:
            return n, ((px - x) / w, 0)
    for n in nodes:
        x, y, w, h = n["tile"]
        bx, by, bw, bh = n["box"]
        if bx <= px <= bx + bw and y + h < py <= by + bh + BELOW_TEXT:
            return n, ((px - x) / w, (py - y) / h)
    return None, None


def seg_dist(p, a, b):
    (ax, ay), (bx, by) = a, b
    ll = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0 if ll == 0 else max(0, min(1, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / ll))
    return ((p[0] - ax - t * (bx - ax)) ** 2 + (p[1] - ay - t * (by - ay)) ** 2) ** 0.5


def midpoint(pts):
    segs = list(zip(pts, pts[1:]))
    lengths = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in segs]
    half, acc = sum(lengths) / 2, 0
    for (a, b), length in zip(segs, lengths):
        if length and acc + length >= half:
            t = (half - acc) / length
            return a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        acc += length
    return pts[-1]


def group_label(light, dark):
    """A group label laid out like .g-label, with a white backing in dark mode behind a logo the HTML swaps."""
    text = html.escape(light["text"])
    icon, icon_dark = light["img"], dark["img"]
    if not icon:
        return text
    _, _, w, h = icon["box"]
    css = f"width:{num(w)}px;height:{num(h)}px"
    if icon_dark is None or icon_dark["src"] != icon["src"] or icon_dark["plate"]:
        css += ";box-sizing:content-box;padding:2px;margin:-2px;border-radius:3px;background:light-dark(transparent,#ffffff)"
    return (f'<div style="display:flex;align-items:center;gap:{num(light["gap"])}px;height:{num(light["box"][3])}px">'
            f'<img src="{icon["src"]}" style="{css}">{text}</div>')


def convert(light, dark):
    cells, ids = [], iter(range(2, 10 ** 9))
    mono = "JetBrains Mono"

    def cell(attrs, geometry):
        cells.append(f"<mxCell {attrs}>{geometry}</mxCell>")

    groups = sorted(zip(light["groups"], dark["groups"]), key=lambda g: -g[0]["box"][2] * g[0]["box"][3])
    placed = []

    def parent_of(rect):
        inside = [g for g in placed if contains(g["box"], rect)]
        return min(inside, key=lambda g: g["box"][2] * g["box"][3], default=None)

    def geometry(rect, parent):
        x, y, w, h = rect
        px, py = (parent["box"][0], parent["box"][1]) if parent else (0, 0)
        return f'<mxGeometry x="{num(x - px)}" y="{num(y - py)}" width="{num(w)}" height="{num(h)}" as="geometry"/>'

    for g, gd in groups:
        parent = parent_of(g["box"])
        g["id"] = f"g{next(ids)}"
        lab, labd = g["label"], gd["label"]
        value, s = "", dict(container=1, collapsible=0, recursiveResize=0, html=1, whiteSpace="nowrap")
        if g["radius"]:
            s.update(rounded=1, absoluteArcSize=1, arcSize=num(g["radius"] * 2))
        else:
            s.update(rounded=0)
        s.update(fillColor=ld(g["fill"], gd["fill"]), strokeColor=ld(g["stroke"], gd["stroke"]), strokeWidth=num(g["width"]))
        if g["dashed"]:
            s.update(dashed=1, fixDash=1, dashPattern="6 4")
        if lab:
            value = group_label(lab, labd)
            s.update(align="left", verticalAlign="top", spacing=0,
                     spacingLeft=num(lab["box"][0] - g["box"][0]), spacingTop=num(lab["box"][1] - g["box"][1] - DRAWIO_TOP),
                     fontFamily="Geist", fontSize=num(lab["size"]), fontStyle=1 if lab["weight"] >= 600 else 0,
                     fontColor=ld(lab["color"], labd["color"]))
        cell(f'id="{g["id"]}" value={quoteattr(value)} style={quoteattr(style(**s))} vertex="1" parent="{parent["id"] if parent else 1}"',
             geometry(g["box"], parent))
        placed.append(g)

    nodes = []
    for n, nd in zip(light["nodes"], dark["nodes"]):
        parent = parent_of(n["tile"])
        n["id"] = f"n{next(ids)}"
        x, y, w, h = n["tile"]
        fill, stroke = ld(n["fill"], nd["fill"]), ld(n["stroke"], nd["stroke"])
        s = dict(shape="label", html=1, whiteSpace="wrap")
        if n["img"]:
            _, _, iw, ih = n["img"]["box"]
            s.update(image=n["img"]["src"].replace(";base64,", ",", 1), imageWidth=num(iw), imageHeight=num(ih),
                     imageAlign="center", imageVerticalAlign="middle")
            if nd["img"] and nd["img"]["src"] != n["img"]["src"] and not nd["fill"]:
                fill = ld(n["fill"], "#FFFFFF")
        s.update(rounded=1 if n["radius"] else 0, absoluteArcSize=1, arcSize=num(n["radius"] * 2),
                 fillColor=fill, strokeColor=stroke, verticalLabelPosition="bottom", verticalAlign="top",
                 labelPosition="center", align="center", spacing=0, labelWidth=num(n["box"][2]))
        value = ""
        if n["name"]:
            value = html.escape(n["name"]["text"])
            s.update(spacingTop=num(n["name"]["box"][1] - (y + h) - DRAWIO_TOP), fontFamily="Geist", fontSize=num(n["name"]["size"]),
                     fontStyle=1 if n["name"]["weight"] >= 600 else 0, fontColor=ld(n["name"]["color"], nd["name"]["color"]))
        if n["role"]:
            value += (f'<br><span style="font-family:{mono};font-size:{num(n["role"]["size"])}px;font-weight:normal;'
                      f'letter-spacing:0.04em;color:{ld(n["role"]["color"], nd["role"]["color"])}">{html.escape(n["role"]["text"])}</span>')
        cell(f'id="{n["id"]}" value={quoteattr(value)} style={quoteattr(style(**s))} vertex="1" parent="{parent["id"] if parent else 1}"',
             geometry(n["tile"], parent))
        nodes.append(n)

    edges, loose = [], []
    for i, (e, ed) in enumerate(zip(light["edges"], dark["edges"]), 1):
        for pts in polylines(e["d"]):
            s = dict(edgeStyle="orthogonalEdgeStyle", rounded=0, html=1,
                     strokeColor=ld(e["stroke"], ed["stroke"]), strokeWidth=num(e["width"]))
            if e["dash"]:
                s.update(dashed=1, fixDash=1, dashPattern=e["dash"])
            for end, marker in (("start", e["start"]), ("end", e["end"])):
                head = None if not marker else "open" if "open" in marker else "block"
                s[f"{end}Arrow"] = head or "none"
                if head:
                    s.update({f"{end}Fill": int(head == "block"), f"{end}Size": 8})
            attrs, ends, route = "", "", list(pts)
            for key, term, at in (("exit", "source", 0), ("entry", "target", -1)):
                p = pts[at]
                node, rel = attach(p, nodes)
                if node:
                    attrs += f' {term}="{node["id"]}"'
                    side = "west" if rel[0] == 0 else "east" if rel[0] == 1 else "north" if rel[1] == 0 else "south"
                    s.update({f"{key}X": num(rel[0]), f"{key}Y": num(rel[1]), f"{key}Perimeter": 0, f"{term}PortConstraint": side})
                    x, y, w, h = node["tile"]
                    route[at] = (x + rel[0] * w, y + rel[1] * h)
                else:
                    ends += f'<mxPoint x="{num(p[0])}" y="{num(p[1])}" as="{term}Point"/>'
                    loose.append(f"edge {i} ({e['d'][:40]}): {term} is not at a node; it stays a fixed point")
            if len(pts) > 2:
                ends += '<Array as="points">' + "".join(f'<mxPoint x="{num(x)}" y="{num(y)}"/>' for x, y in pts[1:-1]) + "</Array>"
            eid = f"e{next(ids)}"
            cell(f'id="{eid}" style={quoteattr(style(**s))} edge="1" parent="1"{attrs}',
                 f'<mxGeometry relative="1" as="geometry">{ends}</mxGeometry>')
            edges.append((eid, route))

    for lab, labd in zip(light["labels"], dark["labels"]):
        if not edges:
            break
        eid, route = min(edges, key=lambda e: min(seg_dist(lab["center"], a, b) for a, b in zip(e[1], e[1][1:])))
        mx, my = midpoint(route)
        s = dict(html=1, align="center", verticalAlign="middle", resizable=0, fontFamily=mono,
                 fontSize=num(lab["size"]), fontColor=ld(lab["color"], labd["color"]),
                 labelBackgroundColor=ld(light["paper"], dark["paper"]))
        cell(f'id="l{next(ids)}" value={quoteattr(lab["text"])} style={quoteattr("edgeLabel;" + style(**s))} vertex="1" connectable="0" parent="{eid}"',
             f'<mxGeometry relative="1" as="geometry"><mxPoint x="{num(lab["center"][0] - mx)}" y="{num(lab["center"][1] - my)}" as="offset"/></mxGeometry>')

    fonts = "|".join(f"{name}^{url}" for name, url in FONTS.items())
    xml = (f'<mxfile host="stack-diagram">\n<diagram name={quoteattr(light["title"] or "diagram")} id="stack-diagram">\n'
           f'<mxGraphModel grid="1" gridSize="10" guides="1" page="0" background="{ld(light["paper"], dark["paper"])}" '
           f'adaptiveColors="simple" extFonts={quoteattr(fonts)}>\n<root>\n<mxCell id="0"/>\n<mxCell id="1" parent="0"/>\n'
           + "\n".join(cells) + "\n</root>\n</mxGraphModel>\n</diagram>\n</mxfile>\n")
    return xml, len(placed), len(nodes), len(edges), loose


def main():
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(1)
    src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("playwright not installed: see setup notes in render_png.py")
    with sync_playwright() as p:
        b = launch(p)
        page = b.new_page()
        page.goto(src.as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        page.evaluate("document.documentElement.removeAttribute('data-theme')")
        light = page.evaluate(EXTRACT)
        page.evaluate("document.documentElement.setAttribute('data-theme','dark')")
        dark = page.evaluate(EXTRACT)
        b.close()
    if not light:
        sys.exit(f"no .canvas in {src.name}: pass the built diagram HTML")
    xml, groups, nodes, edges, loose = convert(light, dark)
    out.write_text(xml, encoding="utf-8")
    print(f"wrote {out} ({groups} groups, {nodes} nodes, {edges} edges)")
    for line in loose:
        print(f"NOTE {line}")


if __name__ == "__main__":
    main()
