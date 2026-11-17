from __future__ import annotations

import argparse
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
MIN_WIDTHS = {0: 1.7, 1: 1.15, 2: 0.95}
PAD_X = 0.16
FONT_WEIGHT = {0: "bold", 1: "normal", 2: "normal"}

LEVEL_GAP = 0.95
V_GAP = 0.20
ROOT_GAP = 0.62
LEFT_MARGIN = 0.5
RIGHT_MARGIN = 0.6
TOP_MARGIN = 1.5
BOTTOM_MARGIN = 0.55

BACKGROUND = "#FFFFFF"
TITLE_COLOR = "#111827"
SUBTITLE_COLOR = "#6B7280"
MUTED_COLOR = "#9CA3AF"
DIVIDER_COLOR = "#E5E7EB"

PALETTES = [
    {
        "fill": ["#1F4E79", "#2E75B6", "#D6EAF8"],
        "border": ["#163A5A", "#1F4E79", "#9BC2E6"],
        "edge": "#2E75B6",
    },
    {
        "fill": ["#145A32", "#28B463", "#D5F5E3"],
        "border": ["#0E3D22", "#145A32", "#A9DFBF"],
        "edge": "#28B463",
    },
    {
        "fill": ["#7E5109", "#D68910", "#FDEBD0"],
        "border": ["#5C3A06", "#7E5109", "#F5CBA7"],
        "edge": "#D68910",
    },
    {
        "fill": ["#641E16", "#C0392B", "#FADBD8"],
        "border": ["#4A1610", "#641E16", "#F1948A"],
        "edge": "#C0392B",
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
    subtree_h: float = 0.0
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


def hex_to_rgb(color: str) -> tuple[float, float, float]:
    color = color.lstrip("#")
    r = int(color[0:2], 16) / 255.0
    g = int(color[2:4], 16) / 255.0
    b = int(color[4:6], 16) / 255.0
    return r, g, b


def relative_luminance(color: str) -> float:
    def canal(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (canal(c) for c in hex_to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_color(background: str) -> str:
    return "#FFFFFF" if relative_luminance(background) < 0.30 else "#1F2937"


def text_width_in(text: str, fontsize: float, weight: str) -> float:
    path = TextPath(
        (0.0, 0.0),
        text,
        size=fontsize,
        prop=FontProperties(family="DejaVu Sans", weight=weight),
    )
    return path.get_extents().width / 72.0


def measure_nodes(roots: list[Node]) -> dict[int, float]:
    level_max_w: dict[int, float] = {}
    for root in roots:
        for node in walk(root):
            ancho_texto = text_width_in(
                node.name, FONT_SIZES[node.depth], FONT_WEIGHT[node.depth]
            )
            node.w = max(MIN_WIDTHS[node.depth], ancho_texto + 2 * PAD_X)
            node.h = BOX_HEIGHTS[node.depth]
            level_max_w[node.depth] = max(level_max_w.get(node.depth, 0.0), node.w)
    return level_max_w


def compute_subtree_heights(node: Node) -> float:
    if not node.children:
        node.subtree_h = node.h
        return node.subtree_h
    total = sum(compute_subtree_heights(child) for child in node.children)
    total += V_GAP * (len(node.children) - 1)
    node.subtree_h = max(node.h, total)
    return node.subtree_h


def assign_positions(
    roots: list[Node], level_max_w: dict[int, float]
) -> tuple[list[float], float, float]:
    max_depth = max(level_max_w)
    x_centers: list[float] = []
    cursor_x = LEFT_MARGIN
    for depth in range(max_depth + 1):
        cursor_x += level_max_w[depth] / 2
        x_centers.append(cursor_x)
        cursor_x += level_max_w[depth] / 2 + LEVEL_GAP
    total_width = cursor_x - LEVEL_GAP + RIGHT_MARGIN

    def assign_y(node: Node, top: float) -> None:
        node.x = x_centers[node.depth]
        if not node.children:
            node.y = top + node.subtree_h / 2
            return
        total = sum(child.subtree_h for child in node.children)
        total += V_GAP * (len(node.children) - 1)
        start = top + (node.subtree_h - total) / 2
        cursor_y = start
        for child in node.children:
            assign_y(child, cursor_y)
            cursor_y += child.subtree_h + V_GAP
        node.y = sum(child.y for child in node.children) / len(node.children)

    cursor_y = TOP_MARGIN
    for root in roots:
        compute_subtree_heights(root)
        assign_y(root, cursor_y)
        cursor_y += root.subtree_h + ROOT_GAP
    content_height = cursor_y - ROOT_GAP - TOP_MARGIN if roots else 0.0
    total_height = TOP_MARGIN + content_height + BOTTOM_MARGIN
    return x_centers, total_width, total_height


def draw_edges(ax, node: Node) -> None:
    for child in node.children:
        x1 = node.x + node.w / 2
        y1 = node.y
        x2 = child.x - child.w / 2
        y2 = child.y
        dx = x2 - x1
        verts = [
            (x1, y1),
            (x1 + dx * 0.45, y1),
            (x2 - dx * 0.45, y2),
            (x2, y2),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
        ]
        alpha = 0.62 if child.depth == 1 else 0.5
        lw = 1.3 if child.depth == 1 else 1.05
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
            offset=(1.4, -1.4),
            shadow_rgbFace=(0, 0, 0),
            alpha=0.16,
            rho=0.95,
        )
    ]
    box = FancyBboxPatch(
        (node.x - node.w / 2, node.y - node.h / 2),
        node.w,
        node.h,
        boxstyle="round,pad=0,rounding_size=0.08",
        linewidth=0.9,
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
        color=text_color(fill),
        zorder=3,
    )
    for child in node.children:
        draw_boxes(ax, child)


def draw_header(ax, x_centers, total_width, max_depth, n_materias, n_nodos, titulo):
    ax.text(
        LEFT_MARGIN,
        0.45,
        titulo,
        ha="left",
        va="center",
        fontsize=20,
        fontweight="bold",
        color=TITLE_COLOR,
        zorder=5,
    )
    subtitulo = f"{n_materias} materias · {n_nodos} nodos · {max_depth + 1} capas"
    ax.text(
        LEFT_MARGIN,
        0.78,
        subtitulo,
        ha="left",
        va="center",
        fontsize=10.5,
        color=SUBTITLE_COLOR,
        zorder=5,
    )
    ax.plot(
        [LEFT_MARGIN, total_width - RIGHT_MARGIN],
        [1.12, 1.12],
        color=DIVIDER_COLOR,
        lw=0.9,
        zorder=4,
    )
    for depth in range(max_depth + 1):
        ax.text(
            x_centers[depth],
            1.31,
            f"CAPA {depth + 1}",
            ha="center",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=MUTED_COLOR,
            zorder=5,
        )


def draw_footer(ax, total_width, total_height):
    y = total_height - BOTTOM_MARGIN / 2
    ax.text(
        LEFT_MARGIN,
        y,
        "Fuente: materias.txt · Jerarquía: jerarquia.txt",
        ha="left",
        va="center",
        fontsize=7.5,
        color=MUTED_COLOR,
        zorder=5,
    )
    ax.text(
        total_width - RIGHT_MARGIN,
        y,
        "Generado con generar_grafo.py",
        ha="right",
        va="center",
        fontsize=7.5,
        color=MUTED_COLOR,
        zorder=5,
    )


def render(roots, titulo, n_materias):
    level_max_w = measure_nodes(roots)
    x_centers, total_width, total_height = assign_positions(roots, level_max_w)
    max_depth = max(level_max_w)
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
        x_centers,
        total_width,
        max_depth,
        n_materias,
        n_nodos,
        titulo,
    )
    draw_footer(ax, total_width, total_height)
    return fig, total_width, total_height, max_depth, n_nodos


def exportar(fig, salida: Path, nombre: str, formatos, dpi: int, titulo: str):
    salida.mkdir(parents=True, exist_ok=True)
    generados: list[Path] = []
    metadata = {
        "Title": titulo,
        "Author": "generar_grafo.py",
        "Subject": "Grafo jerárquico de materias de lingüística",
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
        description="Genera y exporta un grafo de tipo árbol a partir de materias.txt."
    )
    parser.add_argument("--materias", default="materias.txt", help="Lista de materias.")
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
        default="Mapa de materias TerLexWeb",
        help="Título del gráfico.",
    )
    args = parser.parse_args(argv)

    base = Path(__file__).resolve().parent
    materias_path = resolver_ruta(args.materias, base)
    jerarquia_path = resolver_ruta(args.jerarquia, base)
    if not materias_path.is_file():
        parser.error(f"No se encontró el archivo de materias: {materias_path}")
    if not jerarquia_path.is_file():
        parser.error(f"No se encontró el archivo de jerarquía: {jerarquia_path}")

    formatos = [f.strip().lower() for f in args.formato.split(",") if f.strip()]
    permitidos = {"png", "svg", "pdf"}
    invalidos = [f for f in formatos if f not in permitidos]
    if invalidos:
        parser.error(f"Formatos no soportados: {', '.join(invalidos)}")
    if not formatos:
        parser.error("Debes indicar al menos un formato.")

    paths = parse_hierarchy(jerarquia_path)
    roots = build_forest(paths)
    materias = read_materias(materias_path)
    faltantes = validate_and_complete(roots, materias)
    assign_palettes(roots)

    if faltantes:
        print("Aviso: materias sin jerarquía, añadidas como capa 1:")
        for nombre in faltantes:
            print(f"  - {nombre}")

    fig, total_width, total_height, max_depth, n_nodos = render(
        roots, args.titulo, len(materias)
    )

    salida = Path(args.salida) if args.salida else base / "salida"
    generados = exportar(fig, salida, args.nombre, formatos, args.dpi, args.titulo)
    plt.close(fig)

    print(
        f"Grafo: {len(materias)} materias · {n_nodos} nodos · {max_depth + 1} capas"
    )
    print(
        f"Dimensiones: {total_width:.2f} x {total_height:.2f} in "
        f"({int(round(total_width * args.dpi))} x {int(round(total_height * args.dpi))} px a {args.dpi} dpi)"
    )
    for ruta in generados:
        print(f"  - {ruta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
