from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

import matplotlib

matplotlib.use("Agg")

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["svg.fonttype"] = "path"

SEPARADOR = re.compile(r"\s*(?:->|-->|→|=>|›)\s*")

FONT_SIZES = {0: 11.0, 1: 10.0, 2: 9.5}
BOX_HEIGHTS = {0: 0.56, 1: 0.48, 2: 0.44}
MIN_WIDTHS = {0: 1.65, 1: 1.15, 2: 0.95}
PAD_X = 0.18
FONT_WEIGHT = {0: "bold", 1: "normal", 2: "normal"}

LEVEL_GAP = 0.9
H_GAP = 0.34
ROOT_GAP = 0.8
LEFT_MARGIN = 1.15
RIGHT_MARGIN = 0.55
TOP_MARGIN = 1.8
BOTTOM_MARGIN = 0.55

BACKGROUND = "#FFFFFF"
TITLE_COLOR = "#0F2A44"
SUBTITLE_COLOR = "#4B5563"
DATE_COLOR = "#6B7280"
MUTED_COLOR = "#9CA3AF"
DIVIDER_COLOR = "#DCE3EA"
ACCENT_COLOR = "#1F5A8C"

PALETTES = [
    {
        "fill": ["#12395C", "#1F5A8C", "#2F7CB8"],
        "border": ["#0A2439", "#12395C", "#1F5A8C"],
        "edge": "#2F7CB8",
    },
    {
        "fill": ["#0F3F45", "#176A73", "#1F8A94"],
        "border": ["#08282C", "#0F3F45", "#176A73"],
        "edge": "#1F8A94",
    },
    {
        "fill": ["#123F2E", "#1D6448", "#2E8B65"],
        "border": ["#0A281D", "#123F2E", "#1D6448"],
        "edge": "#2E8B65",
    },
    {
        "fill": ["#5A3B08", "#8A5A0A", "#A56712"],
        "border": ["#3A2605", "#5A3B08", "#8A5A0A"],
        "edge": "#A56712",
    },
    {
        "fill": ["#4A1610", "#7B241B", "#A93226"],
        "border": ["#2E0D09", "#4A1610", "#7B241B"],
        "edge": "#A93226",
    },
    {
        "fill": ["#3B1F52", "#5B2E7E", "#7D4BA8"],
        "border": ["#251335", "#3B1F52", "#5B2E7E"],
        "edge": "#7D4BA8",
    },
]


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
    palette: dict = field(default_factory=dict)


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
        if len(parts) > 3:
            raise ValueError(
                f"Línea {numero} supera los 3 niveles permitidos: {raw!r}"
            )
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


def read_materias(path: Path) -> list[str]:
    materias: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line not in materias:
            materias.append(line)
    return materias


def validate_and_complete(roots: list[Node], materias: list[str]) -> list[str]:
    presentes = {node.name for root in roots for node in walk(root)}
    faltantes = [m for m in materias if m not in presentes]
    for name in faltantes:
        roots.append(Node(name=name, depth=0))
    return faltantes


def assign_palettes(roots: list[Node]) -> None:
    for index, root in enumerate(roots):
        palette = PALETTES[index % len(PALETTES)]
        for node in walk(root):
            node.palette = palette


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
            ancho_texto = text_width_in(
                node.name, FONT_SIZES[node.depth], FONT_WEIGHT[node.depth]
            )
            node.w = max(MIN_WIDTHS[node.depth], ancho_texto + 2 * PAD_X)
            node.h = BOX_HEIGHTS[node.depth]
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


def draw_edges(ax, node: Node) -> None:
    for child in node.children:
        x1 = node.x
        y1 = node.y + node.h / 2
        x2 = child.x
        y2 = child.y - child.h / 2
        dy = y2 - y1
        verts = [
            (x1, y1),
            (x1, y1 + dy * 0.45),
            (x2, y2 - dy * 0.45),
            (x2, y2),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
        ]
        alpha = 0.72 if child.depth == 1 else 0.58
        lw = 1.7 if child.depth == 1 else 1.25
        patch = PathPatch(
            MplPath(verts, codes),
            fill=False,
            edgecolor=node.palette["edge"],
            lw=lw,
            alpha=alpha,
            zorder=1,
            capstyle="round",
        )
        ax.add_patch(patch)
        draw_edges(ax, child)


def draw_boxes(ax, node: Node) -> None:
    fill = node.palette["fill"][node.depth]
    border = node.palette["border"][node.depth]
    shadow = [
        pe.withSimplePatchShadow(
            offset=(1.6, -1.6),
            shadow_rgbFace=(0, 0, 0),
            alpha=0.18,
            rho=0.95,
        )
    ]
    box = FancyBboxPatch(
        (node.x - node.w / 2, node.y - node.h / 2),
        node.w,
        node.h,
        boxstyle="round,pad=0,rounding_size=0.08",
        linewidth=1.4,
        edgecolor=border,
        facecolor=fill,
        zorder=2,
        path_effects=shadow,
    )
    ax.add_patch(box)
    ax.text(
        node.x,
        node.y,
        node.name,
        ha="center",
        va="center",
        fontsize=FONT_SIZES[node.depth],
        fontweight=FONT_WEIGHT[node.depth],
        color="#FFFFFF",
        zorder=3,
    )
    for child in node.children:
        draw_boxes(ax, child)


def draw_header(
    ax, total_width, max_depth, n_materias, n_nodos, titulo, fecha
):
    center = total_width / 2
    ax.text(
        center,
        0.55,
        titulo,
        ha="center",
        va="center",
        fontsize=22,
        fontweight="bold",
        color=TITLE_COLOR,
        zorder=5,
    )
    ax.plot(
        [center - 0.9, center + 0.9],
        [0.82, 0.82],
        color=ACCENT_COLOR,
        lw=2.6,
        solid_capstyle="round",
        zorder=5,
    )
    subtitulo = f"{n_materias} materias · {n_nodos} nodos · {max_depth + 1} capas"
    ax.text(
        center,
        1.04,
        subtitulo,
        ha="center",
        va="center",
        fontsize=11,
        color=SUBTITLE_COLOR,
        zorder=5,
    )
    ax.text(
        center,
        1.28,
        f"Generado el {fecha}",
        ha="center",
        va="center",
        fontsize=9.5,
        color=DATE_COLOR,
        zorder=5,
    )
    ax.plot(
        [LEFT_MARGIN, total_width - RIGHT_MARGIN],
        [1.5, 1.5],
        color=DIVIDER_COLOR,
        lw=1.0,
        zorder=4,
    )


def draw_layer_labels(ax, level_y: dict[int, float], max_depth: int) -> None:
    for depth in range(max_depth + 1):
        ax.text(
            0.2,
            level_y[depth],
            f"CAPA {depth + 1}",
            ha="left",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=MUTED_COLOR,
            zorder=5,
        )


def render(roots, titulo, n_materias, fecha):
    _, level_max_h = measure_nodes(roots)
    total_width, total_height, max_depth, level_y = assign_positions(
        roots, level_max_h
    )
    n_nodos = sum(1 for root in roots for _ in walk(root))

    fig = plt.figure(figsize=(total_width, total_height), dpi=100)
    fig.patch.set_facecolor(BACKGROUND)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BACKGROUND)
    ax.set_xlim(0, total_width)
    ax.set_ylim(total_height, 0)
    ax.set_aspect("equal")
    ax.axis("off")

    for root in roots:
        draw_edges(ax, root)
    for root in roots:
        draw_boxes(ax, root)

    draw_header(
        ax,
        total_width,
        max_depth,
        n_materias,
        n_nodos,
        titulo,
        fecha,
    )
    draw_layer_labels(ax, level_y, max_depth)
    return fig, total_width, total_height, max_depth, n_nodos


def exportar(fig, salida: Path, nombre: str, formatos, dpi: int, titulo: str):
    salida.mkdir(parents=True, exist_ok=True)
    generados: list[Path] = []
    metadata = {
        "Title": titulo,
        "Subject": "Árbol jerárquico de materias de lingüística",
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
        description="Genera y exporta un árbol de materias de lingüística."
    )
    parser.add_argument(
        "--materias",
        default=None,
        help="Lista opcional de materias primarias. Si se omite, se usa materias.txt cuando exista.",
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
        default="png,svg,pdf",
        help="Formatos separados por comas: png,svg,pdf.",
    )
    parser.add_argument(
        "--titulo",
        default="Árbol de materias lingüísticas",
        help="Título del gráfico.",
    )
    args = parser.parse_args(argv)

    base = Path(__file__).resolve().parent
    jerarquia_path = resolver_ruta(args.jerarquia, base)
    if not jerarquia_path.is_file():
        parser.error(f"No se encontró el archivo de jerarquía: {jerarquia_path}")

    materias_path: Optional[Path] = None
    if args.materias:
        materias_path = resolver_ruta(args.materias, base)
        if not materias_path.is_file():
            parser.error(f"No se encontró el archivo de materias: {materias_path}")
    else:
        candidata = base / "materias.txt"
        if candidata.is_file():
            materias_path = candidata

    formatos = [f.strip().lower() for f in args.formato.split(",") if f.strip()]
    permitidos = {"png", "svg", "pdf"}
    invalidos = [f for f in formatos if f not in permitidos]
    if invalidos:
        parser.error(f"Formatos no soportados: {', '.join(invalidos)}")
    if not formatos:
        parser.error("Debes indicar al menos un formato.")

    paths = parse_hierarchy(jerarquia_path)
    roots = build_forest(paths)
    materias = read_materias(materias_path) if materias_path else []
    faltantes = validate_and_complete(roots, materias)
    assign_palettes(roots)

    if faltantes:
        print("Aviso: materias sin jerarquía, añadidas como capa 1:")
        for nombre in faltantes:
            print(f"  - {nombre}")

    n_materias = len(materias) if materias else len(roots)
    fecha = dt.date.today().strftime("%d/%m/%Y")

    fig, total_width, total_height, max_depth, n_nodos = render(
        roots, args.titulo, n_materias, fecha
    )

    salida = Path(args.salida) if args.salida else base / "salida"
    generados = exportar(fig, salida, args.nombre, formatos, args.dpi, args.titulo)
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
