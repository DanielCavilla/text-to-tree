export const C = {
  BOX_H: 62,
  MIN_W: 154,
  PAD_X: 16,
  MAX_TEXT_W: 126,
  LEVEL_GAP: 64,
  H_GAP: 22,
  ROOT_GAP: 22,
  MARGIN: 52,
  BAND_PAD_X: 26,
  BAND_PAD_TOP: 28,
  BAND_PAD_BOTTOM: 18,
};

export const FONT = '600 13.5px "Plus Jakarta Sans", "Segoe UI", Arial, Helvetica, sans-serif';
const SEPARADOR = /\s*(?:->|--!?>|→|=>|›)\s*/;

export interface NodeTheme {
  bg: string;
  border: string;
  text: string;
}

export const PASTEL_PALETTE: NodeTheme[] = [
  { bg: "#D5E5F8", border: "#9EBCE0", text: "#1B4673" }, // Azul suave
  { bg: "#F6DDD3", border: "#DFAF9C", text: "#7A3B24" }, // Melocotón
  { bg: "#D7EED9", border: "#9ECF9F", text: "#22592E" }, // Menta
  { bg: "#E8D7EF", border: "#C5A3D4", text: "#592C6D" }, // Lavanda
  { bg: "#F9E7AC", border: "#DEC06C", text: "#694F10" }, // Ámbar suave
  { bg: "#F7D3DD", border: "#DDA0B1", text: "#782A40" }, // Rosa suave
  { bg: "#D9DCFA", border: "#A8AEE5", text: "#313880" }, // Índigo pastel
  { bg: "#E8F0C5", border: "#BFCF84", text: "#495A19" }, // Lima suave
];

export const NODE_THEMES = {
  rootParent: { bg: "#084552", border: "#063640", text: "#FFFFFF" },
  subParent: { bg: "#156978", border: "#105562", text: "#FFFFFF" },
  leaf: { bg: "#FFFFFF", border: "#8EBBC5", text: "#123640" },
};

export interface TNode {
  id: number;
  name: string;
  lines: string[];
  depth: number;
  parent: number | null;
  children: number[];
  w: number;
  colorIdx: number;
}
export interface Tree {
  nodes: TNode[];
  roots: number[];
  maxDepth: number;
}
export interface Pos {
  x: number;
  y: number;
}
export interface Layout {
  pos: Pos[];
  visible: boolean[];
  width: number;
  height: number;
  visibleLayers: number;
}

export function getNodeTheme(node: TNode): NodeTheme {
  if (node.children.length > 0) {
    return node.depth === 0 ? NODE_THEMES.rootParent : NODE_THEMES.subParent;
  }
  if (node.depth === 0) {
    return PASTEL_PALETTE[node.colorIdx % PASTEL_PALETTE.length];
  }
  return NODE_THEMES.leaf;
}

function wrapLines(name: string, ctx: CanvasRenderingContext2D, maxW: number): { lines: string[]; maxLineW: number } {
  const singleW = ctx.measureText(name).width;
  if (singleW <= maxW) {
    return { lines: [name], maxLineW: singleW };
  }
  const words = name.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let current = "";
  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (!current || ctx.measureText(candidate).width <= maxW) {
      current = candidate;
    } else {
      lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  const maxLineW = lines.reduce((m, l) => Math.max(m, ctx.measureText(l).width), 0);
  return { lines, maxLineW };
}

function measureLabel(name: string, ctx: CanvasRenderingContext2D): { lines: string[]; w: number } {
  let wrapped = wrapLines(name, ctx, C.MAX_TEXT_W);
  if (wrapped.lines.length > 2) {
    const wider = wrapLines(name, ctx, 158);
    if (wider.lines.length < wrapped.lines.length) wrapped = wider;
  }
  const w = Math.max(C.MIN_W, Math.ceil(wrapped.maxLineW) + 2 * C.PAD_X);
  return { lines: wrapped.lines, w };
}

export function parseHierarchy(text: string): string[][] {
  const paths: string[][] = [];
  text.split(/\r?\n/).forEach((raw, i) => {
    const line = raw.trim();
    if (!line || line.startsWith("#")) return;
    const parts = line.split(SEPARADOR).map((p) => p.trim());
    if (parts.some((p) => !p)) throw new Error(`Línea ${i + 1} con nodo vacío: ${raw}`);
    paths.push(parts);
  });
  if (!paths.length) throw new Error("La jerarquía no contiene ninguna rama válida.");
  return paths;
}

export function buildTree(paths: string[][]): Tree {
  const ctx = document.createElement("canvas").getContext("2d")!;
  ctx.font = FONT;
  const nodes: TNode[] = [];
  const roots: number[] = [];
  for (const ruta of paths) {
    let siblings = roots;
    let parent: number | null = null;
    ruta.forEach((name, depth) => {
      let id = siblings.find((s) => nodes[s].name === name);
      if (id === undefined) {
        id = nodes.length;
        const { lines, w } = measureLabel(name, ctx);
        nodes.push({ id, name, lines, depth, parent, children: [], w, colorIdx: 0 });
        siblings.push(id);
      }
      parent = id;
      siblings = nodes[id].children;
    });
  }
  let standaloneIdx = 0;
  for (const r of roots) {
    if (nodes[r].children.length === 0) {
      nodes[r].colorIdx = standaloneIdx++;
    }
  }
  return { nodes, roots, maxDepth: Math.max(...nodes.map((n) => n.depth)) };
}

export const levelY = (depth: number) =>
  C.MARGIN + depth * (C.BOX_H + C.LEVEL_GAP) + C.BOX_H / 2;

export const bandMetrics = (depth: number, layoutWidth: number) => {
  const cy = levelY(depth);
  return {
    x: C.MARGIN - C.BAND_PAD_X,
    y: cy - C.BOX_H / 2 - C.BAND_PAD_TOP,
    width: Math.max(0, layoutWidth - 2 * (C.MARGIN - C.BAND_PAD_X)),
    height: C.BOX_H + C.BAND_PAD_TOP + C.BAND_PAD_BOTTOM,
  };
};

/** Posiciones objetivo. Los nodos ocultos quedan "aparcados" en su ancestro visible. */
export function computeLayout(tree: Tree, collapsed: Set<number>): Layout {
  const { nodes, roots } = tree;
  const kids = (id: number) => (collapsed.has(id) ? [] : nodes[id].children);
  const sw: number[] = new Array(nodes.length).fill(0);

  const measure = (id: number): number => {
    const ch = kids(id);
    sw[id] = nodes[id].w;
    if (ch.length) {
      const total = ch.reduce((s, c) => s + measure(c), 0) + C.H_GAP * (ch.length - 1);
      sw[id] = Math.max(nodes[id].w, total);
    }
    return sw[id];
  };

  const pos: Pos[] = nodes.map(() => ({ x: 0, y: 0 }));
  const visible: boolean[] = nodes.map(() => false);
  let maxX = 0;
  let maxDepth = 0;

  const place = (id: number, left: number) => {
    const ch = kids(id);
    visible[id] = true;
    maxDepth = Math.max(maxDepth, nodes[id].depth);
    if (!ch.length) {
      pos[id] = { x: left + sw[id] / 2, y: levelY(nodes[id].depth) };
    } else {
      const total = ch.reduce((s, c) => s + sw[c], 0) + C.H_GAP * (ch.length - 1);
      let cursor = left + (sw[id] - total) / 2;
      ch.forEach((c) => {
        place(c, cursor);
        cursor += sw[c] + C.H_GAP;
      });
      pos[id] = { x: (pos[ch[0]].x + pos[ch[ch.length - 1]].x) / 2, y: levelY(nodes[id].depth) };
    }
    maxX = Math.max(maxX, pos[id].x + nodes[id].w / 2);
  };

  let cursor = C.MARGIN;
  roots.forEach((r) => {
    measure(r);
    place(r, cursor);
    cursor += sw[r] + C.ROOT_GAP;
  });

  const park = (id: number, anchor: Pos) => {
    nodes[id].children.forEach((c) => {
      if (!visible[c]) pos[c] = anchor;
      park(c, visible[c] ? pos[c] : anchor);
    });
  };
  roots.forEach((r) => park(r, pos[r]));

  return {
    pos,
    visible,
    width: maxX + C.MARGIN,
    height: levelY(maxDepth) + C.BOX_H / 2 + C.MARGIN,
    visibleLayers: maxDepth + 1,
  };
}

/** Codo padre→hijo con la misma estructura de comandos siempre (se puede interpolar). */
export function edgePath(tree: Tree, layout: Layout, id: number): string {
  const n = tree.nodes[id];
  const c = layout.pos[id];
  if (!layout.visible[id]) {
    const y = c.y + C.BOX_H / 2;
    return `M${c.x} ${y} V${y} H${c.x} V${y}`;
  }
  const p = layout.pos[n.parent as number];
  const pb = p.y + C.BOX_H / 2;
  const ct = c.y - C.BOX_H / 2;
  const yb = (pb + ct) / 2;
  return `M${p.x} ${pb} V${yb} H${c.x} V${ct}`;
}

/** Retardos por nivel: al desplegar entran primero los cercanos; al plegar salen primero los profundos. */
export function computeDelays(
  tree: Tree,
  before: boolean[],
  after: boolean[],
  anchorDepth: number,
  step = 0.055
): number[] {
  let maxRel = 0;
  tree.nodes.forEach((n) => {
    if (before[n.id] && !after[n.id]) maxRel = Math.max(maxRel, n.depth - anchorDepth);
  });
  return tree.nodes.map((n) => {
    const rel = n.depth - anchorDepth;
    if (!before[n.id] && after[n.id]) return Math.min(0.3, step * Math.max(0, rel - 1));
    if (before[n.id] && !after[n.id]) return Math.min(0.3, step * Math.max(0, maxRel - rel));
    return 0;
  });
}
