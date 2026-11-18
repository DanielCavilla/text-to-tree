from __future__ import annotations

import argparse
import datetime as dt
import html as html_lib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from matplotlib.textpath import TextPath

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["svg.fonttype"] = "path"

SEPARADOR = re.compile(r"\s*(?:->|-->|→|=>|›)\s*")

FONT_SIZE = 11.0
BOX_HEIGHT = 0.56
MIN_WIDTH = 1.65
PAD_X = 0.18
FONT_WEIGHT = "bold"

LEVEL_GAP = 0.9
H_GAP = 0.34
ROOT_GAP = 0.8
LEFT_MARGIN = 1.15
RIGHT_MARGIN = 0.55
TOP_MARGIN = 2.9
BOTTOM_MARGIN = 0.55

PAGE_COLOR = "#E9E4D2"
PAPER_COLOR = "#FBE8A6"
TEAL = "#0B4A57"
TEAL_DARK = "#083842"
TOOLBAR_COLOR = "#F4DC8B"
INK = "#111111"
FOOTER_INK = "#4A4326"
NODE_FILL = "#FFFFFF"

PAGE_MARGIN = 0.32
FRAME_BORDER = 0.03
FRAME_PAD_X = 0.22
HEADER_H = 0.78
TOOLBAR_H = 0.42
FOOTER_H = 0.32
VIEW_PAD = 0.12

TITLE_SIZE = 18.0
META_SIZE = 8.5
TOOLBAR_SIZE = 7.5
FOOTER_SIZE = 7.5
EDGE_LW = 1.2
BOX_LW = 1.2
ROOT_BOX_LW = 1.95


@dataclass
class Node:
    name: str
    depth: int
    parent: Optional["Node"] = None
    children: list["Node"] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    subtree_w: float = 0.0


def walk(node: Node) -> Iterable[Node]:
    yield node
    for child in node.children:
        yield from walk(child)


def parse_hierarchy(path: Path) -> list[list[str]]:
    paths: list[list[str]] = []
    for numero, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in SEPARADOR.split(line)]
        if any(not p for p in parts):
            raise ValueError(f"Línea {numero} con nodo vacío: {raw!r}")
        paths.append(parts)
    if not paths:
        raise ValueError(f"La jerarquía {path} no contiene ninguna rama válida.")
    return paths


def build_forest(paths: list[list[str]]) -> list[Node]:
    roots: list[Node] = []
    for ruta in paths:
        siblings = roots
        parent: Optional[Node] = None
        for depth, name in enumerate(ruta):
            node = next((n for n in siblings if n.name == name), None)
            if node is None:
                node = Node(name=name, depth=depth, parent=parent)
                siblings.append(node)
            parent = node
            siblings = node.children
    return roots


def text_width_in(text: str, fontsize: float, weight: str) -> float:
    path = TextPath(
        (0.0, 0.0),
        text,
        size=fontsize,
        prop=FontProperties(family="DejaVu Sans", weight=weight),
    )
    return path.get_extents().width / 72.0


def measure_nodes(roots: list[Node]) -> tuple[dict[int, float], dict[int, float]]:
    level_max_w: dict[int, float] = {}
    level_max_h: dict[int, float] = {}
    for root in roots:
        for node in walk(root):
            ancho_texto = text_width_in(node.name, FONT_SIZE, FONT_WEIGHT)
            node.w = max(MIN_WIDTH, ancho_texto + 2 * PAD_X)
            node.h = BOX_HEIGHT
            level_max_w[node.depth] = max(level_max_w.get(node.depth, 0.0), node.w)
            level_max_h[node.depth] = max(level_max_h.get(node.depth, 0.0), node.h)
    return level_max_w, level_max_h


def compute_subtree_widths(node: Node) -> float:
    if not node.children:
        node.subtree_w = node.w
        return node.subtree_w
    total = sum(compute_subtree_widths(child) for child in node.children)
    total += H_GAP * (len(node.children) - 1)
    node.subtree_w = max(node.w, total)
    return node.subtree_w


def assign_positions(
    roots: list[Node], level_max_h: dict[int, float]
) -> tuple[float, float, int, dict[int, float]]:
    for root in roots:
        compute_subtree_widths(root)

    def assign_x(node: Node, left: float) -> None:
        if not node.children:
            node.x = left + node.subtree_w / 2
            return
        children_total = sum(child.subtree_w for child in node.children)
        children_total += H_GAP * (len(node.children) - 1)
        cursor_x = left + (node.subtree_w - children_total) / 2
        for child in node.children:
            assign_x(child, cursor_x)
            cursor_x += child.subtree_w + H_GAP
        node.x = (node.children[0].x + node.children[-1].x) / 2

    cursor_x = LEFT_MARGIN
    for root in roots:
        assign_x(root, cursor_x)
        cursor_x += root.subtree_w + ROOT_GAP
    if roots:
        total_width = cursor_x - ROOT_GAP + RIGHT_MARGIN
    else:
        total_width = LEFT_MARGIN + RIGHT_MARGIN

    max_depth = max(level_max_h)
    level_y: dict[int, float] = {}
    cursor_y = TOP_MARGIN
    for depth in range(max_depth + 1):
        altura = level_max_h[depth]
        cursor_y += altura / 2
        level_y[depth] = cursor_y
        cursor_y += altura / 2 + LEVEL_GAP
    total_height = cursor_y - LEVEL_GAP + BOTTOM_MARGIN

    for root in roots:
        for node in walk(root):
            node.y = level_y[node.depth]

    return total_width, total_height, max_depth, level_y


def tree_bounds(roots: list[Node]) -> tuple[float, float, float, float]:
    nodos = [n for root in roots for n in walk(root)]
    pad = 0.5
    min_x = min(n.x - n.w / 2 for n in nodos)
    max_x = max(n.x + n.w / 2 for n in nodos)
    min_y = min(n.y - n.h / 2 for n in nodos)
    max_y = max(n.y + n.h / 2 for n in nodos)
    return min_x - pad, min_y - pad, max_x - min_x + 2 * pad, max_y - min_y + 2 * pad


def fit_fontsize(text: str, max_width: float, size: float, minimum: float) -> float:
    unit_width = text_width_in(text, 1.0, FONT_WEIGHT)
    if unit_width <= 0:
        return size
    return max(minimum, min(size, max_width / unit_width))


def draw_edges(ax, node: Node, offset_x: float, offset_y: float) -> None:
    if not node.children:
        return
    parent_x = node.x - offset_x
    parent_bottom = node.y + node.h / 2 - offset_y
    first_child_top = node.children[0].y - node.children[0].h / 2 - offset_y
    bus_y = (parent_bottom + first_child_top) / 2
    estilo = dict(color=INK, lw=EDGE_LW, solid_capstyle="butt", zorder=1)
    ax.plot([parent_x, parent_x], [parent_bottom, bus_y], **estilo)
    xs = [child.x - offset_x for child in node.children]
    lo, hi = min(xs + [parent_x]), max(xs + [parent_x])
    if hi > lo:
        ax.plot([lo, hi], [bus_y, bus_y], **estilo)
    for child in node.children:
        child_x = child.x - offset_x
        child_top = child.y - child.h / 2 - offset_y
        ax.plot([child_x, child_x], [bus_y, child_top], **estilo)
        draw_edges(ax, child, offset_x, offset_y)


def draw_boxes(ax, node: Node, offset_x: float, offset_y: float) -> None:
    x = node.x - offset_x - node.w / 2
    y = node.y - offset_y - node.h / 2
    es_raiz = node.depth == 0
    box = Rectangle(
        (x, y),
        node.w,
        node.h,
        facecolor=NODE_FILL,
        edgecolor=TEAL if es_raiz else INK,
        linewidth=ROOT_BOX_LW if es_raiz else BOX_LW,
        zorder=2,
    )
    ax.add_patch(box)
    ax.text(
        node.x - offset_x,
        node.y - offset_y,
        node.name,
        ha="center",
        va="center",
        fontsize=FONT_SIZE,
        fontweight=FONT_WEIGHT,
        color=INK,
        zorder=3,
    )
    for child in node.children:
        draw_boxes(ax, child, offset_x, offset_y)


def draw_frame(
    ax, total_width, total_height, titulo, n_materias, n_nodos, n_capas, fecha
):
    frame_x = PAGE_MARGIN
    frame_y = PAGE_MARGIN
    frame_w = total_width - 2 * PAGE_MARGIN
    frame_h = total_height - 2 * PAGE_MARGIN
    ax.add_patch(
        Rectangle(
            (frame_x, frame_y),
            frame_w,
            frame_h,
            facecolor=PAPER_COLOR,
            edgecolor=TEAL_DARK,
            linewidth=1.5,
            zorder=0,
        )
    )

    inner_x = frame_x + FRAME_BORDER
    inner_w = frame_w - 2 * FRAME_BORDER
    header_y = frame_y + FRAME_BORDER
    toolbar_y = header_y + HEADER_H
    footer_y = frame_y + frame_h - FRAME_BORDER - FOOTER_H

    ax.add_patch(
        Rectangle(
            (inner_x, header_y),
            inner_w,
            HEADER_H,
            facecolor=TEAL,
            edgecolor="none",
            zorder=0,
        )
    )
    ax.add_patch(
        Rectangle(
            (inner_x, toolbar_y),
            inner_w,
            TOOLBAR_H,
            facecolor=TOOLBAR_COLOR,
            edgecolor="none",
            zorder=0,
        )
    )
    ax.add_patch(
        Rectangle(
            (inner_x, footer_y),
            inner_w,
            FOOTER_H,
            facecolor=TOOLBAR_COLOR,
            edgecolor="none",
            zorder=0,
        )
    )
    ax.plot(
        [inner_x, inner_x + inner_w],
        [toolbar_y + TOOLBAR_H, toolbar_y + TOOLBAR_H],
        color=INK,
        alpha=0.35,
        lw=0.8,
        zorder=4,
    )
    ax.plot(
        [inner_x, inner_x + inner_w],
        [footer_y, footer_y],
        color=INK,
        alpha=0.35,
        lw=0.8,
        zorder=4,
    )

    stats = f"{n_materias} materias · {n_nodos} nodos · {n_capas} capas"
    meta_width = max(
        text_width_in(stats, META_SIZE, FONT_WEIGHT),
        text_width_in(f"Generado el {fecha}", META_SIZE, "normal"),
    )
    title = titulo.upper()
    side_width = inner_w - 2 * FRAME_PAD_X - meta_width - 0.35
    apilado = side_width < min(text_width_in(title, TITLE_SIZE, FONT_WEIGHT), 1.2)
    if apilado:
        title_size = fit_fontsize(
            title, inner_w - 2 * FRAME_PAD_X, TITLE_SIZE, 8.0
        )
        ax.text(
            inner_x + FRAME_PAD_X,
            header_y + 0.25,
            title,
            ha="left",
            va="center",
            fontsize=title_size,
            fontweight=FONT_WEIGHT,
            color=NODE_FILL,
            zorder=5,
        )
        meta_line = f"{stats} · Generado el {fecha}"
        meta_size = fit_fontsize(
            meta_line, inner_w - 2 * FRAME_PAD_X, 7.5, 5.5
        )
        ax.text(
            inner_x + FRAME_PAD_X,
            header_y + 0.60,
            meta_line,
            ha="left",
            va="center",
            fontsize=meta_size,
            color=NODE_FILL,
            zorder=5,
        )
    else:
        title_size = fit_fontsize(title, side_width, TITLE_SIZE, 9.0)
        ax.text(
            inner_x + FRAME_PAD_X,
            header_y + HEADER_H / 2 + 0.04,
            title,
            ha="left",
            va="center",
            fontsize=title_size,
            fontweight=FONT_WEIGHT,
            color=NODE_FILL,
            zorder=5,
        )
        ax.text(
            inner_x + inner_w - FRAME_PAD_X,
            header_y + HEADER_H / 2,
            f"{stats}\nGenerado el {fecha}",
            ha="right",
            va="center",
            fontsize=META_SIZE,
            color=NODE_FILL,
            linespacing=1.6,
            zorder=5,
        )

    toolbar_cy = toolbar_y + TOOLBAR_H / 2
    cursor = inner_x + FRAME_PAD_X

    def boton(etiqueta: str, ancho: float) -> None:
        nonlocal cursor
        alto = 0.24
        ax.add_patch(
            Rectangle(
                (cursor, toolbar_cy - alto / 2),
                ancho,
                alto,
                facecolor=NODE_FILL,
                edgecolor=INK,
                linewidth=1.0,
                zorder=4,
            )
        )
        ax.text(
            cursor + ancho / 2,
            toolbar_cy,
            etiqueta,
            ha="center",
            va="center",
            fontsize=TOOLBAR_SIZE,
            fontweight=FONT_WEIGHT,
            color=INK,
            zorder=5,
        )
        cursor += ancho + 0.08

    compacto = inner_w < 3.6
    boton("−", 0.22 if compacto else 0.24)
    zoom_width = 0.36 if compacto else 0.40
    ax.text(
        cursor + zoom_width / 2,
        toolbar_cy,
        "100%",
        ha="center",
        va="center",
        fontsize=TOOLBAR_SIZE,
        fontweight=FONT_WEIGHT,
        color=INK,
        zorder=5,
    )
    cursor += zoom_width + 0.08
    boton("+", 0.22 if compacto else 0.24)
    if compacto:
        boton("Ajustar", 0.72)
        boton("100%", 0.45)
    else:
        boton("Ajustar al ancho", 1.30)
        boton("100%", 0.52)

    hint = "Arrastra para desplazar · Ctrl + rueda para zoom"
    hint_width = text_width_in(hint, TOOLBAR_SIZE, "normal")
    if cursor + hint_width + 0.25 < inner_x + inner_w - FRAME_PAD_X:
        ax.text(
            inner_x + inner_w - FRAME_PAD_X,
            toolbar_cy,
            hint,
            ha="right",
            va="center",
            fontsize=TOOLBAR_SIZE,
            color=INK,
            alpha=0.7,
            zorder=5,
        )

    footer_text = f"{titulo} · {stats}"
    footer_size = fit_fontsize(
        footer_text, inner_w - 2 * FRAME_PAD_X, FOOTER_SIZE, 6.0
    )
    ax.text(
        inner_x + FRAME_PAD_X,
        footer_y + FOOTER_H / 2,
        footer_text,
        ha="left",
        va="center",
        fontsize=footer_size,
        color=FOOTER_INK,
        zorder=5,
    )


def render(roots, titulo, n_materias, fecha):
    _, level_max_h = measure_nodes(roots)
    _, _, max_depth, _ = assign_positions(roots, level_max_h)
    n_nodos = sum(1 for root in roots for _ in walk(root))
    ox, oy, view_w, view_h = tree_bounds(roots)

    edge = PAGE_MARGIN + FRAME_BORDER + VIEW_PAD
    total_width = view_w + 2 * edge
    total_height = (
        view_h
        + 2 * edge
        + HEADER_H
        + TOOLBAR_H
        + FOOTER_H
    )
    offset_x = ox - edge
    offset_y = oy - (edge + HEADER_H + TOOLBAR_H)

    fig = plt.figure(figsize=(total_width, total_height), dpi=100)
    fig.patch.set_facecolor(PAGE_COLOR)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(PAGE_COLOR)
    ax.set_xlim(0, total_width)
    ax.set_ylim(total_height, 0)
    ax.set_aspect("equal")
    ax.axis("off")

    draw_frame(
        ax,
        total_width,
        total_height,
        titulo,
        n_materias,
        n_nodos,
        max_depth + 1,
        fecha,
    )
    for root in roots:
        draw_edges(ax, root, offset_x, offset_y)
    for root in roots:
        draw_boxes(ax, root, offset_x, offset_y)
    return fig, total_width, total_height, max_depth, n_nodos


def exportar(fig, salida: Path, nombre: str, formatos, dpi: int, titulo: str):
    salida.mkdir(parents=True, exist_ok=True)
    generados: list[Path] = []
    metadata = {
        "Title": titulo,
        "Subject": "Árbol jerárquico de materias",
        "Creator": "Matplotlib",
    }
    for formato in formatos:
        ruta = salida / f"{nombre}.{formato}"
        if formato == "png":
            fig.savefig(
                ruta,
                format="png",
                dpi=dpi,
                facecolor=fig.get_facecolor(),
                metadata=metadata,
            )
        elif formato == "svg":
            fig.savefig(ruta, format="svg", facecolor=fig.get_facecolor())
        elif formato == "pdf":
            fig.savefig(
                ruta,
                format="pdf",
                facecolor=fig.get_facecolor(),
                metadata=metadata,
            )
        generados.append(ruta)
    return generados


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root {
    --teal: __TEAL__;
    --teal-dark: __TEAL_DARK__;
    --paper: __PAPER__;
    --ink: __INK__;
    --page: __PAGE__;
    --toolbar: __TOOLBAR__;
    --white: __WHITE__;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body {
    background: var(--page);
    font-family: "Segoe UI", Arial, Helvetica, sans-serif;
    color: var(--ink);
    display: flex;
    flex-direction: column;
    padding: 20px;
  }
  .frame {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    max-width: 1800px;
    width: 100%;
    margin: 0 auto;
    border: 2px solid var(--teal-dark);
    background: var(--paper);
    box-shadow: 0 6px 24px rgba(0, 0, 0, .18);
  }
  header {
    background: var(--teal);
    color: var(--white);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
    padding: 14px 26px;
    flex-wrap: wrap;
  }
  header h1 {
    margin: 0;
    font-size: clamp(18px, 2.2vw, 28px);
    font-weight: 700;
    letter-spacing: .02em;
    text-transform: uppercase;
  }
  .meta { text-align: right; font-size: 13px; line-height: 1.45; opacity: .92; }
  .meta strong { font-size: 15px; }
  .toolbar {
    display: flex;
    gap: 8px;
    align-items: center;
    padding: 8px 26px;
    background: var(--toolbar);
    border-bottom: 1px solid rgba(0, 0, 0, .35);
    font-size: 13px;
  }
  .toolbar button {
    font: inherit;
    font-weight: 700;
    background: var(--white);
    color: var(--ink);
    border: 1.5px solid var(--ink);
    padding: 3px 12px;
    min-width: 34px;
    cursor: pointer;
  }
  .toolbar button:hover { background: var(--teal); color: var(--white); }
  .toolbar .zoom { min-width: 48px; text-align: center; font-weight: 700; }
  .toolbar .hint { margin-left: auto; opacity: .7; }
  .viewport {
    flex: 1;
    min-height: 0;
    overflow: auto;
    cursor: grab;
    padding: 10px;
  }
  .viewport.dragging { cursor: grabbing; user-select: none; }
  svg { display: block; margin: 0 auto; }
  .edge { fill: none; stroke: var(--ink); stroke-width: 1.6px; vector-effect: non-scaling-stroke; stroke-linejoin: miter; pointer-events: none; }
  .box rect { fill: var(--white); stroke: var(--ink); stroke-width: 1.6px; vector-effect: non-scaling-stroke; }
  .box.root rect { stroke: var(--teal); stroke-width: 2.6px; }
  .box text {
    font-family: "Segoe UI", Arial, Helvetica, sans-serif;
    font-weight: 700;
    font-size: 0.158px;
    fill: var(--ink);
    text-anchor: middle;
    dominant-baseline: central;
  }
  footer {
    padding: 6px 26px;
    font-size: 12px;
    color: __FOOTER_INK__;
    border-top: 1px solid rgba(0, 0, 0, .25);
    background: var(--toolbar);
  }
  @media print {
    body { padding: 0; background: var(--white); }
    .toolbar, footer { display: none; }
    .frame { box-shadow: none; max-width: none; }
    .viewport { overflow: visible; }
  }
</style>
</head>
<body>
<div class="frame">
  <header>
    <h1>__TITLE__</h1>
    <div class="meta"><strong>__MATERIAS__ materias</strong> · __NODOS__ nodos · __CAPAS__ capas<br>Generado el __FECHA__</div>
  </header>
  <div class="toolbar">
    <button id="out" title="Alejar">−</button>
    <span class="zoom" id="zoom">100%</span>
    <button id="in" title="Acercar">+</button>
    <button id="fit">Ajustar al ancho</button>
    <button id="one">100%</button>
    <span class="hint">Arrastra para desplazar · Ctrl + rueda para zoom</span>
  </div>
  <div class="viewport" id="vp">
    <svg id="svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 __VW__ __VH__" role="img" aria-label="__TITLE__">
__EDGES__
__BOXES__
    </svg>
  </div>
  <footer>__TITLE__ · __MATERIAS__ materias · __NODOS__ nodos · __CAPAS__ capas</footer>
</div>
<script>
(function () {
  var vp = document.getElementById("vp"), svg = document.getElementById("svg");
  var label = document.getElementById("zoom");
  var ancho = svg.viewBox.baseVal.width * 96, scale = 1;

  function setSize() { svg.style.width = ancho * scale + "px"; }
  function apply(s, keepCenter) {
    var frac = (vp.scrollLeft + vp.clientWidth / 2) / (ancho * scale);
    scale = Math.min(3, Math.max(0.1, s));
    setSize();
    label.textContent = Math.round(scale * 100) + "%";
    if (keepCenter) vp.scrollLeft = frac * ancho * scale - vp.clientWidth / 2;
  }
  document.getElementById("in").onclick = function () { apply(scale * 1.2, true); };
  document.getElementById("out").onclick = function () { apply(scale / 1.2, true); };
  document.getElementById("one").onclick = function () { apply(1, true); };
  document.getElementById("fit").onclick = function () {
    apply((vp.clientWidth - 24) / ancho, false);
    vp.scrollLeft = 0;
  };
  vp.addEventListener("wheel", function (e) {
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) apply(scale * (e.deltaY < 0 ? 1.1 : 1 / 1.1), true);
    else { vp.scrollLeft += e.deltaX; vp.scrollTop += e.deltaY; }
  }, { passive: false });
  var down = false, sx, sy, sl, st;
  vp.addEventListener("mousedown", function (e) {
    if (e.button !== 0) return;
    down = true;
    sx = e.clientX; sy = e.clientY; sl = vp.scrollLeft; st = vp.scrollTop;
    vp.classList.add("dragging");
  });
  window.addEventListener("mouseup", function () { down = false; vp.classList.remove("dragging"); });
  window.addEventListener("mousemove", function (e) {
    if (!down) return;
    vp.scrollLeft = sl - (e.clientX - sx);
    vp.scrollTop = st - (e.clientY - sy);
  });
  apply(1, false);
})();
</script>
</body>
</html>
"""


def generar_html(roots, titulo, n_materias, n_nodos, n_capas, fecha, ruta: Path) -> Path:
    nodos = [n for r in roots for n in walk(r)]
    ox, oy, vw, vh = tree_bounds(roots)

    def f(v: float) -> str:
        return f"{v:.3f}"

    edges: list[str] = []

    def collect_edges(node: Node) -> None:
        if not node.children:
            return
        px = node.x - ox
        y_bottom = node.y + node.h / 2 - oy
        y_top_child = node.children[0].y - node.children[0].h / 2 - oy
        y_bus = (y_bottom + y_top_child) / 2
        d = f"M{f(px)} {f(y_bottom)}V{f(y_bus)}"
        xs = [c.x - ox for c in node.children]
        lo, hi = min(xs + [px]), max(xs + [px])
        if hi > lo:
            d += f"M{f(lo)} {f(y_bus)}H{f(hi)}"
        for c in node.children:
            d += f"M{f(c.x - ox)} {f(y_bus)}V{f(y_top_child)}"
        edges.append(f'      <path class="edge" d="{d}"/>')
        for c in node.children:
            collect_edges(c)

    for r in roots:
        collect_edges(r)

    boxes: list[str] = []
    for n in nodos:
        name = html_lib.escape(n.name)
        cls = "box root" if n.depth == 0 else "box"
        boxes.append(
            f'      <g class="{cls}">'
            f'<title>{name}</title>'
            f'<rect x="{f(n.x - n.w / 2 - ox)}" y="{f(n.y - n.h / 2 - oy)}" '
            f'width="{f(n.w)}" height="{f(n.h)}"/>'
            f'<text x="{f(n.x - ox)}" y="{f(n.y - oy)}">{name}</text></g>'
        )

    contenido = (
        HTML_TEMPLATE.replace("__EDGES__", "\n".join(edges))
        .replace("__BOXES__", "\n".join(boxes))
        .replace("__TITLE__", html_lib.escape(titulo))
        .replace("__MATERIAS__", str(n_materias))
        .replace("__NODOS__", str(n_nodos))
        .replace("__CAPAS__", str(n_capas))
        .replace("__FECHA__", fecha)
        .replace("__VW__", f(vw))
        .replace("__VH__", f(vh))
        .replace("__TEAL__", TEAL)
        .replace("__TEAL_DARK__", TEAL_DARK)
        .replace("__PAPER__", PAPER_COLOR)
        .replace("__INK__", INK)
        .replace("__PAGE__", PAGE_COLOR)
        .replace("__TOOLBAR__", TOOLBAR_COLOR)
        .replace("__FOOTER_INK__", FOOTER_INK)
        .replace("__WHITE__", NODE_FILL)
    )
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def resolver_ruta(valor: str, base: Path) -> Path:
    ruta = Path(valor)
    if ruta.is_file():
        return ruta
    alternativa = base / ruta
    if alternativa.is_file():
        return alternativa
    return ruta


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera y exporta un árbol jerárquico de materias."
    )
    parser.add_argument(
        "--jerarquia",
        default="jerarquia.txt",
        help="Ramas de la jerarquía separadas por '->'.",
    )
    parser.add_argument("--salida", default=None, help="Carpeta de salida.")
    parser.add_argument("--nombre", default="grafo_materias", help="Nombre de archivo base.")
    parser.add_argument("--dpi", type=int, default=300, help="Resolución del PNG.")
    parser.add_argument(
        "--formato",
        default="png,svg,pdf,html",
        help="Formatos separados por comas: png,svg,pdf,html.",
    )
    parser.add_argument(
        "--titulo",
        default="Árbol de materias",
        help="Título del gráfico.",
    )
    args = parser.parse_args(argv)

    base = Path(__file__).resolve().parent
    jerarquia_path = resolver_ruta(args.jerarquia, base)
    if not jerarquia_path.is_file():
        parser.error(f"No se encontró el archivo de jerarquía: {jerarquia_path}")

    formatos = [f.strip().lower() for f in args.formato.split(",") if f.strip()]
    permitidos = {"png", "svg", "pdf", "html"}
    invalidos = [f for f in formatos if f not in permitidos]
    if invalidos:
        parser.error(f"Formatos no soportados: {', '.join(invalidos)}")
    if not formatos:
        parser.error("Debes indicar al menos un formato.")

    paths = parse_hierarchy(jerarquia_path)
    roots = build_forest(paths)

    n_materias = len(roots)
    fecha = dt.date.today().strftime("%d/%m/%Y")

    fig, total_width, total_height, max_depth, n_nodos = render(
        roots, args.titulo, n_materias, fecha
    )

    salida = Path(args.salida) if args.salida else base / "salida"
    generados = exportar(
        fig, salida, args.nombre, [f for f in formatos if f != "html"], args.dpi, args.titulo
    )
    if "html" in formatos:
        generados.append(
            generar_html(
                roots, args.titulo, n_materias, n_nodos, max_depth + 1, fecha,
                salida / f"{args.nombre}.html",
            )
        )
    plt.close(fig)

    print(
        f"Árbol: {n_materias} materias · {n_nodos} nodos · {max_depth + 1} capas"
    )
    print(f"Fecha: {fecha}")
    print(
        f"Dimensiones: {total_width:.2f} x {total_height:.2f} in "
        f"({int(round(total_width * args.dpi))} x {int(round(total_height * args.dpi))} px a {args.dpi} dpi)"
    )
    for ruta in generados:
        print(f"  - {ruta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())