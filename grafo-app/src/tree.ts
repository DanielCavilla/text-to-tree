export const C = {
  BOX_H: 54,
  MIN_W: 158,
  PAD_X: 17,
  LEVEL_GAP: 86,
  H_GAP: 33,
  ROOT_GAP: 77,
  MARGIN: 56,
};

export const FONT = '700 15px "Segoe UI", Arial, Helvetica, sans-serif';
const SEPARADOR = /\s*(?:->|-->|→|=>|›)\s*/;

export interface TNode {
  id: number;
  name: string;
  depth: number;
  parent: number | null;
  children: number[];
  w: number;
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
        const w = Math.max(C.MIN_W, Math.ceil(ctx.measureText(name).width) + 2 * C.PAD_X);
        nodes.push({ id, name, depth, parent, children: [], w });
        siblings.push(id);
      }
      parent = id;
      siblings = nodes[id].children;
    });
  }
  return { nodes, roots, maxDepth: Math.max(...nodes.map((n) => n.depth)) };
}

export const levelY = (depth: number) =>
  C.MARGIN + depth * (C.BOX_H + C.LEVEL_GAP) + C.BOX_H / 2;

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
