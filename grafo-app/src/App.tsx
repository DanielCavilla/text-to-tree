import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { animate, motion, useMotionValue } from "framer-motion";
import raw from "../../jerarquia.txt?raw";
import { AUTOR, NOMBRE_ARCHIVO, TITULO } from "./config";
import { FORMATOS, descargar, type Formato } from "./exportar";
import { buildTree, C, computeDelays, computeLayout, edgePath, parseHierarchy, type Layout, type Tree } from "./tree";

const EASE = [0.32, 0.72, 0, 1] as const;
const DUR = 0.55;
const MIN_S = 0.15;
const MAX_S = 3;
const REDUCED =
  typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

let treeInicial: Tree;
let parseErrorInicial: string | null = null;
try {
  treeInicial = buildTree(parseHierarchy(raw));
} catch (e) {
  parseErrorInicial = (e as Error).message;
  treeInicial = { nodes: [], roots: [], maxDepth: 0 };
}

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
const BASE_TX = { duration: REDUCED ? 0 : DUR, ease: EASE };

function nodeTransition(delay: number, entering: boolean) {
  if (REDUCED) return { duration: 0 };
  return {
    default: { duration: DUR, ease: EASE, delay },
    opacity: { duration: 0.32, ease: "easeOut" as const, delay: delay + (entering ? 0.1 : 0) },
  };
}

function fitTarget(l: Layout, vw: number, vh: number) {
  const s = clamp(Math.min((vw - 32) / l.width, (vh - 32) / l.height, 1.2), MIN_S, MAX_S);
  return { s, x: (vw - l.width * s) / 2, y: 16 };
}

export default function App() {
  const [tree, setTree] = useState<Tree>(treeInicial);
  const [error, setError] = useState<string | null>(parseErrorInicial);
  const [archivo, setArchivo] = useState<File | null>(null);
  const [collapsed, setCollapsed] = useState<Set<number>>(() => new Set());
  const [delays, setDelays] = useState<number[]>(() => tree.nodes.map(() => 0));
  const [dragging, setDragging] = useState(false);
  const [menuAbierto, setMenuAbierto] = useState(false);
  const [ayudaAbierta, setAyudaAbierta] = useState(false);
  const [descargando, setDescargando] = useState<Formato | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [actualizando, setActualizando] = useState(false);
  const layout = useMemo(() => computeLayout(tree, collapsed), [tree, collapsed]);

  const vpRef = useRef<HTMLDivElement>(null);
  const zoomRef = useRef<HTMLSpanElement>(null);
  const px = useMotionValue(0);
  const py = useMotionValue(0);
  const ps = useMotionValue(1);
  const running = useRef<{ stop: () => void }[]>([]);
  const moved = useRef(false);

  const stopAnims = () => {
    running.current.forEach((c) => c.stop());
    running.current = [];
  };

  const goTo = useCallback(
    (x: number, y: number, s: number, tx: object = BASE_TX) => {
      stopAnims();
      running.current = [animate(px, x, tx), animate(py, y, tx), animate(ps, s, tx)];
    },
    [px, py, ps]
  );

  const fit = useCallback(
    (l: Layout, animated: boolean) => {
      const el = vpRef.current;
      if (!el) return;
      const t = fitTarget(l, el.clientWidth, el.clientHeight);
      if (animated) goTo(t.x, t.y, t.s);
      else {
        px.set(t.x);
        py.set(t.y);
        ps.set(t.s);
      }
    },
    [goTo, px, py, ps]
  );

  useLayoutEffect(() => {
    fit(layout, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const paint = (v: number) => {
      if (zoomRef.current) zoomRef.current.textContent = `${Math.round(v * 100)}%`;
    };
    paint(ps.get());
    return ps.on("change", paint);
  }, [ps]);

  const zoomAt = (factor: number, cx: number, cy: number) => {
    const s0 = ps.get();
    const s1 = clamp(s0 * factor, MIN_S, MAX_S);
    const k = s1 / s0;
    px.set(cx - (cx - px.get()) * k);
    py.set(cy - (cy - py.get()) * k);
    ps.set(s1);
  };

  const zoomButton = (factor: number) => {
    const el = vpRef.current!;
    const cx = el.clientWidth / 2;
    const cy = el.clientHeight / 2;
    const s0 = ps.get();
    const s1 = clamp(s0 * factor, MIN_S, MAX_S);
    const k = s1 / s0;
    goTo(cx - (cx - px.get()) * k, cy - (cy - py.get()) * k, s1, { duration: REDUCED ? 0 : 0.3, ease: EASE });
  };

  const reset100 = () => {
    const el = vpRef.current!;
    const cx = el.clientWidth / 2;
    const cy = el.clientHeight / 2;
    const k = 1 / ps.get();
    goTo(cx - (cx - px.get()) * k, cy - (cy - py.get()) * k, 1, { duration: REDUCED ? 0 : 0.3, ease: EASE });
  };

  const applyCollapsed = (next: Set<number>, anchorId: number | null) => {
    const nl = computeLayout(tree, next);
    const anchorDepth = anchorId === null ? -1 : tree.nodes[anchorId].depth;
    setDelays(computeDelays(tree, layout.visible, nl.visible, anchorDepth));
    setCollapsed(next);
    if (anchorId === null) {
      fit(nl, true);
    } else {
      // El nodo pulsado se queda quieto en pantalla mientras el resto se reorganiza.
      const dx = (layout.pos[anchorId].x - nl.pos[anchorId].x) * ps.get();
      goTo(px.get() + dx, py.get(), ps.get());
    }
  };

  const toggle = (id: number) => {
    if (!tree.nodes[id].children.length || moved.current) return;
    const next = new Set(collapsed);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    applyCollapsed(next, id);
  };

  const expandAll = () => applyCollapsed(new Set(), null);
  const collapseAll = () =>
    applyCollapsed(new Set(tree.roots.filter((r) => tree.nodes[r].children.length)), null);

  // Rueda: Ctrl/⌘ (o pellizco del trackpad) = zoom; rueda normal = desplazar.
  useEffect(() => {
    const el = vpRef.current!;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      stopAnims();
      if (e.ctrlKey || e.metaKey) {
        const r = el.getBoundingClientRect();
        const k = Math.abs(e.deltaY) > 50 ? 0.0012 : 0.01;
        zoomAt(Math.exp(-e.deltaY * k), e.clientX - r.left, e.clientY - r.top);
      } else {
        px.set(px.get() - e.deltaX);
        py.set(py.get() - e.deltaY);
      }
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Arrastre con ratón/dedo y pellizco con dos dedos.
  const pts = useRef(new Map<number, { x: number; y: number }>());
  const start = useRef({ x: 0, y: 0 });
  const onPointerDown = (e: React.PointerEvent) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    stopAnims();
    if (pts.current.size === 0) {
      moved.current = false;
      start.current = { x: e.clientX, y: e.clientY };
    } else moved.current = true;
    pts.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
  };
  useEffect(() => {
    const el = vpRef.current!;
    const onMove = (e: PointerEvent) => {
      const prev = pts.current.get(e.pointerId);
      if (!prev) return;
      const cur = { x: e.clientX, y: e.clientY };
      const others = [...pts.current.entries()].filter(([id]) => id !== e.pointerId).map(([, p]) => p);
      if (others.length === 0) {
        if (!moved.current && Math.hypot(cur.x - start.current.x, cur.y - start.current.y) > 5) {
          moved.current = true;
          setDragging(true);
        }
        if (moved.current) {
          px.set(px.get() + cur.x - prev.x);
          py.set(py.get() + cur.y - prev.y);
        }
      } else {
        const o = others[0];
        const d0 = Math.hypot(prev.x - o.x, prev.y - o.y) || 1;
        const d1 = Math.hypot(cur.x - o.x, cur.y - o.y) || 1;
        const r = el.getBoundingClientRect();
        const c0 = { x: (prev.x + o.x) / 2 - r.left, y: (prev.y + o.y) / 2 - r.top };
        const c1 = { x: (cur.x + o.x) / 2 - r.left, y: (cur.y + o.y) / 2 - r.top };
        px.set(px.get() + c1.x - c0.x);
        py.set(py.get() + c1.y - c0.y);
        zoomAt(d1 / d0, c1.x, c1.y);
      }
      pts.current.set(e.pointerId, cur);
    };
    const onUp = (e: PointerEvent) => {
      pts.current.delete(e.pointerId);
      if (pts.current.size === 0) setDragging(false);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
    return () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fecha = useMemo(() => new Date().toLocaleDateString("es-ES"), []);
  const stats = `${tree.roots.length} materias · ${tree.nodes.length} nodos · ${tree.maxDepth + 1} capas`;

  const alDescargar = async (formato: Formato) => {
    setMenuAbierto(false);
    setAviso(null);
    setDescargando(formato);
    try {
      await descargar(formato, tree, computeLayout(tree, new Set()), {
        titulo: TITULO,
        stats,
        fecha,
        nombre: NOMBRE_ARCHIVO,
        autor: AUTOR,
      });
    } catch (e) {
      setAviso(`No se pudo generar el ${formato.toUpperCase()}: ${(e as Error).message}`);
    } finally {
      setDescargando(null);
    }
  };

  const cargarArchivo = async () => {
    if (!archivo) return;
    setAviso(null);
    setActualizando(true);
    try {
      const texto = await archivo.text();
      const nuevo = buildTree(parseHierarchy(texto));
      const nl = computeLayout(nuevo, new Set());
      setTree(nuevo);
      setError(null);
      setCollapsed(new Set());
      setDelays(nuevo.nodes.map(() => 0));
      fit(nl, true);
    } catch (e) {
      setAviso(`No se pudo actualizar el grafo: ${(e as Error).message}`);
    } finally {
      setActualizando(false);
    }
  };

  const hiddenCount = (id: number): number => {
    let n = 0;
    const walk = (i: number) =>
      tree.nodes[i].children.forEach((c) => {
        n++;
        walk(c);
      });
    walk(id);
    return n;
  };

  return (
    <div className="frame">
      <header>
        <h1>{TITULO}</h1>
        <div className="meta">
          <strong>{tree.roots.length} materias</strong> · {tree.nodes.length} nodos · {tree.maxDepth + 1} capas
          <br />
          Generado el {fecha}
        </div>
      </header>
      <div className="toolbar">
        <button onClick={() => zoomButton(1 / 1.25)} title="Alejar">−</button>
        <span className="zoom" ref={zoomRef}>100%</span>
        <button onClick={() => zoomButton(1.25)} title="Acercar">+</button>
        <button onClick={() => fit(layout, true)}>Ajustar</button>
        <button onClick={reset100}>100%</button>
        <span className="sep" />
        <button onClick={expandAll}>Expandir todo</button>
        <button onClick={collapseAll}>Contraer todo</button>
        <span className="sep" />
        <input
          className="archivo"
          type="file"
          accept=".txt,text/plain"
          aria-label="Archivo TXT de jerarquía"
          onChange={(e) => setArchivo(e.target.files?.[0] ?? null)}
        />
        <button
          onClick={cargarArchivo}
          disabled={!archivo || actualizando}
          title="Reemplazar el grafo con el TXT seleccionado"
        >
          {actualizando ? "Actualizando…" : "Actualizar grafo"}
        </button>
        <button
          onClick={() => setAyudaAbierta((abierta) => !abierta)}
          aria-expanded={ayudaAbierta}
          title="Ver instrucciones para preparar el TXT"
        >
          {ayudaAbierta ? "Ayuda ▴" : "Ayuda ▾"}
        </button>
        <span className="sep" />
        <div className="download">
          <button
            onClick={() => setMenuAbierto((abierto) => !abierto)}
            aria-expanded={menuAbierto}
            title="Descargar el grafo en un archivo estático"
          >
            Descargar ▾
          </button>
          {menuAbierto && (
            <div className="download-menu">
              {FORMATOS.map((formato) => (
                <button
                  key={formato}
                  disabled={descargando !== null}
                  onClick={() => alDescargar(formato)}
                >
                  {descargando === formato ? "Generando…" : formato.toUpperCase()}
                </button>
              ))}
            </div>
          )}
        </div>
        {aviso && <span className="aviso" role="alert">{aviso}</span>}
        <span className="hint">Clic en un nodo para plegarlo · Arrastra · Ctrl + rueda o pellizco para zoom</span>
      </div>

      {ayudaAbierta && (
        <section className="ayuda" aria-label="Instrucciones para cargar un TXT">
          <h2>Cómo preparar el TXT</h2>
          <ol>
            <li>Escribe <strong>una rama por línea</strong>, desde la raíz hasta las hojas.</li>
            <li>
              Separa los niveles con <code>-&gt;</code> (también valen <code>--&gt;</code>, <code>→</code>,{" "}
              <code>=&gt;</code> y <code>›</code>).
            </li>
            <li>Las líneas vacías y las que empiezan por <code>#</code> se ignoran.</li>
            <li>
              Selecciona el archivo <code>.txt</code> en la barra y pulsa <strong>Actualizar grafo</strong>.
            </li>
          </ol>
          <p>Ejemplo:</p>
          <pre>{`Lenguaje -> Fonética
Lenguaje -> Morfología -> Flexión
Literatura -> Siglo XX -> Novela`}</pre>
          <p>Los nodos con el mismo nombre en un mismo nivel se unen automáticamente.</p>
        </section>
      )}

      <div
        className={"viewport" + (dragging ? " dragging" : "")}
        ref={vpRef}
        onPointerDown={onPointerDown}
      >
        {error ? (
          <p className="error">{error}</p>
        ) : (
          <motion.div className="world" style={{ x: px, y: py, scale: ps, originX: 0, originY: 0 }}>
            <svg className="edges" width="1" height="1">
              {tree.nodes
                .filter((n) => n.parent !== null)
                .map((n) => (
                  <motion.path
                    key={n.id}
                    className="edge"
                    initial={false}
                    animate={{ d: edgePath(tree, layout, n.id), opacity: layout.visible[n.id] ? 1 : 0 }}
                    transition={nodeTransition(delays[n.id], layout.visible[n.id])}
                  />
                ))}
            </svg>
            {tree.nodes.map((n) => {
              const vis = layout.visible[n.id];
              const has = n.children.length > 0;
              const isCollapsed = collapsed.has(n.id);
              const p = layout.pos[n.id];
              return (
                <motion.div
                  key={n.id}
                  className={"box" + (n.depth === 0 ? " root" : "") + (has ? " has-children" : "")}
                  role={has ? "button" : undefined}
                  tabIndex={vis && has ? 0 : -1}
                  aria-hidden={!vis}
                  aria-expanded={has ? !isCollapsed : undefined}
                  title={has ? `${n.name} (clic para plegar/desplegar)` : n.name}
                  initial={false}
                  animate={{
                    x: p.x - n.w / 2,
                    y: p.y - C.BOX_H / 2,
                    opacity: vis ? 1 : 0,
                    scale: vis ? 1 : 0.7,
                  }}
                  transition={nodeTransition(delays[n.id], vis)}
                  style={{
                    width: n.w,
                    height: C.BOX_H,
                    zIndex: 100 - n.depth,
                    pointerEvents: vis ? "auto" : "none",
                  }}
                  onClick={() => toggle(n.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      moved.current = false;
                      toggle(n.id);
                    }
                  }}
                >
                  <span className="label">{n.name}</span>
                  {has && (
                    <span className={"mark" + (isCollapsed ? " closed" : "")}>
                      {isCollapsed ? "+" : "−"}
                      {isCollapsed && <em>{hiddenCount(n.id)}</em>}
                    </span>
                  )}
                </motion.div>
              );
            })}
          </motion.div>
        )}
      </div>
      <footer>{TITULO} · {stats} · Autor: {AUTOR}</footer>
    </div>
  );
}
