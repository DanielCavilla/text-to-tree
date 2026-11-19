import { C, edgePath, type Layout, type Tree } from "./tree";

export type Formato = "png" | "svg" | "pdf" | "html";

export const FORMATOS: Formato[] = ["png", "svg", "pdf", "html"];

const COLOR = {
  teal: "#0B4A57",
  tealDark: "#083842",
  paper: "#FBE8A6",
  ink: "#111111",
  white: "#FFFFFF",
};

const n = (v: number) => String(Math.round(v * 1000) / 1000);

function esc(texto: string): string {
  return texto
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function construirSvg(tree: Tree, layout: Layout): string {
  const aristas = tree.nodes
    .filter((node) => node.parent !== null)
    .map((node) => `    <path class="edge" d="${edgePath(tree, layout, node.id)}"/>`)
    .join("\n");

  const nodos = tree.nodes
    .map((node) => {
      const p = layout.pos[node.id];
      const raiz = node.depth === 0;
      return (
        `    <g class="box${raiz ? " root" : ""}"><title>${esc(node.name)}</title>` +
        `<rect x="${n(p.x - node.w / 2)}" y="${n(p.y - C.BOX_H / 2)}" ` +
        `width="${n(node.w)}" height="${n(C.BOX_H)}" ` +
        `stroke="${raiz ? COLOR.teal : COLOR.ink}" stroke-width="${raiz ? 2.6 : 1.6}"/>` +
        `<text x="${n(p.x)}" y="${n(p.y)}">${esc(node.name)}</text></g>`
      );
    })
    .join("\n");

  const w = n(layout.width);
  const h = n(layout.height);

  return `<svg id="grafo" xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  <style>
    .edge { fill: none; stroke: ${COLOR.ink}; stroke-width: 1.6px; stroke-linejoin: miter; }
    .box rect { fill: ${COLOR.white}; }
    .box text { font-family: "Segoe UI", Arial, Helvetica, sans-serif; font-weight: 700; font-size: 15px; fill: ${COLOR.ink}; text-anchor: middle; dominant-baseline: central; }
  </style>
  <rect x="0" y="0" width="${w}" height="${h}" fill="${COLOR.paper}"/>
  <rect x="1.5" y="1.5" width="${n(Math.max(0, layout.width - 3))}" height="${n(Math.max(0, layout.height - 3))}" fill="none" stroke="${COLOR.tealDark}" stroke-width="3"/>
${aristas}
${nodos}
</svg>`;
}

export interface DatosExportacion {
  titulo: string;
  stats: string;
  fecha: string;
  nombre: string;
  autor: string;
}

export function construirHtml(tree: Tree, layout: Layout, datos: DatosExportacion): string {
  const svg = construirSvg(tree, layout);
  const w = n(layout.width);
  const h = n(layout.height);

  return `<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(datos.titulo)}</title>
<style>
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { background: ${COLOR.paper}; color: ${COLOR.ink}; font-family: "Segoe UI", Arial, Helvetica, sans-serif; padding: 20px; }
  .frame { height: 100%; display: flex; flex-direction: column; border: 2px solid ${COLOR.tealDark}; background: ${COLOR.paper}; }
  header { background: ${COLOR.teal}; color: #fff; display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 20px; padding: 14px 26px; }
  header h1 { grid-column: 2; margin: 0; font-size: clamp(18px, 2.2vw, 28px); text-transform: uppercase; letter-spacing: .02em; text-align: center; }
  .meta { grid-column: 3; justify-self: end; text-align: right; font-size: 13px; line-height: 1.45; }
  .bar { display: flex; gap: 8px; align-items: center; padding: 8px 26px; background: #F4DC8B; border-bottom: 1px solid rgba(0,0,0,.35); font-size: 13px; }
  .bar button { font: inherit; font-weight: 700; background: #fff; color: ${COLOR.ink}; border: 1.5px solid ${COLOR.ink}; padding: 3px 12px; min-width: 34px; cursor: pointer; }
  .bar button:hover { background: ${COLOR.teal}; color: #fff; }
  .zoom { min-width: 48px; text-align: center; font-weight: 700; }
  .hint { margin-left: auto; opacity: .7; }
  .viewport { flex: 1; min-height: 0; position: relative; overflow: hidden; cursor: grab; touch-action: none; }
  .viewport.grabbing { cursor: grabbing; }
  .world { position: absolute; left: 0; top: 0; width: 0; height: 0; transform-origin: 0 0; }
  footer { padding: 6px 26px; font-size: 12px; color: #4A4326; border-top: 1px solid rgba(0,0,0,.25); background: #F4DC8B; }
  @media (max-width: 720px) { body { padding: 0; } .frame { border-width: 0; } .hint { display: none; } header { grid-template-columns: 1fr; justify-items: center; } header h1, .meta { grid-column: 1; } .meta { justify-self: center; text-align: center; } }
  @media print { body { padding: 0; } .bar { display: none; } .viewport { overflow: visible; } }
</style>
</head>
<body>
<div class="frame">
  <header>
    <h1>${esc(datos.titulo)}</h1>
    <div class="meta">${esc(datos.stats)}<br>Generado el ${esc(datos.fecha)}</div>
  </header>
  <div class="bar">
    <button id="out" title="Alejar">−</button>
    <span class="zoom" id="zoom">100%</span>
    <button id="in" title="Acercar">+</button>
    <button id="fit">Ajustar al ancho</button>
    <button id="one">100%</button>
    <span class="hint">Arrastra para desplazar · Ctrl + rueda para zoom</span>
  </div>
  <div class="viewport" id="vp"><div class="world" id="world">${svg}</div></div>
  <footer>${esc(datos.titulo)} · ${esc(datos.stats)} · Autor: ${esc(datos.autor)}</footer>
</div>
<script>
(function () {
  var vp = document.getElementById("vp"), world = document.getElementById("world");
  var label = document.getElementById("zoom"), W = ${w}, H = ${h};
  var x = 0, y = 0, s = 1;

  function paint() {
    world.style.transform = "translate(" + x + "px," + y + "px) scale(" + s + ")";
    label.textContent = Math.round(s * 100) + "%";
  }
  function fit() {
    s = Math.min(3, Math.max(0.15, Math.min((vp.clientWidth - 32) / W, (vp.clientHeight - 32) / H, 1.2)));
    x = (vp.clientWidth - W * s) / 2;
    y = 16;
    paint();
  }
  function zoom(factor, cx, cy) {
    var s1 = Math.min(3, Math.max(0.15, s * factor)), k = s1 / s;
    x = cx - (cx - x) * k; y = cy - (cy - y) * k; s = s1;
    paint();
  }
  function centerZoom(factor) { zoom(factor, vp.clientWidth / 2, vp.clientHeight / 2); }
  document.getElementById("in").onclick = function () { centerZoom(1.25); };
  document.getElementById("out").onclick = function () { centerZoom(1 / 1.25); };
  document.getElementById("one").onclick = function () { centerZoom(1 / s); };
  document.getElementById("fit").onclick = fit;
  vp.addEventListener("wheel", function (e) {
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) {
      var r = vp.getBoundingClientRect();
      zoom(Math.exp(-e.deltaY * 0.01), e.clientX - r.left, e.clientY - r.top);
    } else { x -= e.deltaX; y -= e.deltaY; paint(); }
  }, { passive: false });
  var last = null;
  vp.addEventListener("pointerdown", function (e) {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    last = { x: e.clientX, y: e.clientY }; vp.classList.add("grabbing");
  });
  window.addEventListener("pointermove", function (e) {
    if (!last) return;
    x += e.clientX - last.x; y += e.clientY - last.y;
    last = { x: e.clientX, y: e.clientY }; paint();
  });
  window.addEventListener("pointerup", function () { last = null; vp.classList.remove("grabbing"); });
  window.addEventListener("resize", fit);
  fit();
})();
</script>
</body>
</html>`;
}

async function svgACanvas(svg: string, ancho: number, alto: number): Promise<HTMLCanvasElement> {
  const escala = Math.min(2, 16000 / ancho, 16000 / alto);
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const img = new Image();
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve();
      img.onerror = () => reject(new Error("no se pudo renderizar el gráfico"));
      img.src = url;
    });
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(ancho * escala);
    canvas.height = Math.round(alto * escala);
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas no disponible");
    ctx.scale(escala, escala);
    ctx.drawImage(img, 0, 0, ancho, alto);
    return canvas;
  } finally {
    URL.revokeObjectURL(url);
  }
}

function guardar(blob: Blob, nombre: string): void {
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombre;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function descargar(
  formato: Formato,
  tree: Tree,
  layout: Layout,
  datos: DatosExportacion
): Promise<void> {
  if (formato === "svg") {
    guardar(
      new Blob([construirSvg(tree, layout)], { type: "image/svg+xml;charset=utf-8" }),
      `${datos.nombre}.svg`
    );
    return;
  }
  if (formato === "html") {
    guardar(
      new Blob([construirHtml(tree, layout, datos)], { type: "text/html;charset=utf-8" }),
      `${datos.nombre}.html`
    );
    return;
  }
  const canvas = await svgACanvas(construirSvg(tree, layout), layout.width, layout.height);
  if (formato === "png") {
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!blob) throw new Error("no se pudo generar el PNG");
    guardar(blob, `${datos.nombre}.png`);
    return;
  }
  const { jsPDF } = await import("jspdf");
  const pdf = new jsPDF({
    orientation: layout.width >= layout.height ? "landscape" : "portrait",
    unit: "px",
    format: [layout.width, layout.height],
    compress: true,
  });
  pdf.addImage(canvas.toDataURL("image/png"), "PNG", 0, 0, layout.width, layout.height);
  pdf.save(`${datos.nombre}.pdf`);
}
