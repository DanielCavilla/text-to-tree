import { C, bandMetrics, edgePath, getNodeTheme, type Layout, type Tree } from "./tree";

export type Formato = "png" | "svg" | "pdf" | "html";

export const FORMATOS: Formato[] = ["png", "svg", "pdf", "html"];

const COLOR = {
  canvas: "#F7F2DF",
  dot: "#D5CBAF",
  bandBg: "rgba(255, 253, 246, 0.74)",
  bandBorder: "#E3DBC5",
  bandText: "#847D6A",
  edge: "#257382",
  ink: "#1E2628",
  teal: "#084552",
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
  const w = n(layout.width);
  const h = n(layout.height);

  // Bandas de capa
  const bandas: string[] = [];
  for (let d = 0; d < layout.visibleLayers; d++) {
    const band = bandMetrics(d, layout.width);
    bandas.push(
      `    <g class="band">` +
      `<rect x="${n(band.x)}" y="${n(band.y)}" width="${n(band.width)}" height="${n(band.height)}" rx="16" />` +
      `<text x="${n(band.x + 16)}" y="${n(band.y + 19)}">CAPA ${d + 1}</text>` +
      `</g>`
    );
  }

  // Aristas
  const aristas = tree.nodes
    .filter((node) => node.parent !== null)
    .map((node) => `    <path class="edge" d="${edgePath(tree, layout, node.id)}"/>`)
    .join("\n");

  // Nodos con estilo y multilínea
  const nodos = tree.nodes
    .map((node) => {
      const p = layout.pos[node.id];
      const theme = getNodeTheme(node);
      const bx = n(p.x - node.w / 2);
      const by = n(p.y - C.BOX_H / 2);
      const bw = n(node.w);
      const bh = n(C.BOX_H);

      const lineCount = node.lines.length;
      const lineHeight = 16.5;
      const startY = p.y - ((lineCount - 1) * lineHeight) / 2;

      const tspans = node.lines
        .map((line, idx) => `<tspan x="${n(p.x)}" y="${n(startY + idx * lineHeight)}">${esc(line)}</tspan>`)
        .join("");

      return (
        `    <g class="box"><title>${esc(node.name)}</title>` +
        `<rect x="${bx}" y="${by}" width="${bw}" height="${bh}" rx="13" ` +
        `fill="${theme.bg}" stroke="${theme.border}" stroke-width="1.5"/>` +
        `<text fill="${theme.text}">${tspans}</text></g>`
      );
    })
    .join("\n");

  return `<svg id="grafo" xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  <defs>
    <pattern id="dotPattern" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.15" fill="${COLOR.dot}" />
    </pattern>
  </defs>
  <style>
    .edge { fill: none; stroke: ${COLOR.edge}; stroke-width: 1.5px; stroke-linejoin: round; }
    .band rect { fill: ${COLOR.bandBg}; stroke: ${COLOR.bandBorder}; stroke-width: 1px; }
    .band text { font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif; font-size: 10.5px; font-weight: 700; fill: ${COLOR.bandText}; letter-spacing: 0.06em; }
    .box text { font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif; font-weight: 600; font-size: 13.5px; text-anchor: middle; dominant-baseline: central; }
  </style>
  <rect x="0" y="0" width="${w}" height="${h}" fill="${COLOR.canvas}"/>
  <rect x="0" y="0" width="${w}" height="${h}" fill="url(#dotPattern)"/>
${bandas.join("\n")}
${aristas}
${nodos}
</svg>`;
}

export interface DatosExportacion {
  titulo: string;
  stats: string;
  fecha: string;
  nombre: string;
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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  :root {
    --teal: #084552;
    --gold: #F4C84A;
    --cream-bar: #FAF6EA;
    --cream-canvas: #F7F2DF;
    --cream-dot: #D5CBAF;
    --border: #D8D1BE;
    --border-soft: #E4DEC9;
    --ink: #1E2628;
    --muted: #6E6857;
    --white: #FFFFFF;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { background: var(--cream-canvas); color: var(--ink); font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif; overflow: hidden; }
  .frame { height: 100%; display: flex; flex-direction: column; background: var(--cream-canvas); }
  header { background: var(--teal); color: var(--white); display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 12px 28px; }
  .brand { display: flex; align-items: center; gap: 12px; }
  .brand-icon { width: 34px; height: 34px; border-radius: 9px; background: var(--gold); display: flex; align-items: center; justify-content: center; box-shadow: 0 2px 6px rgba(0,0,0,.18); }
  header h1 { margin: 0; font-family: "Lora", Georgia, serif; font-size: 22px; font-weight: 700; color: #fff; }
  .meta { display: flex; align-items: center; gap: 10px; font-size: 13px; }
  .stat-pill { display: inline-flex; align-items: baseline; gap: 5px; padding: 5px 14px; border-radius: 999px; background: rgba(255,255,255,.11); border: 1px solid rgba(255,255,255,.13); }
  .stat-pill strong { font-family: "Lora", Georgia, serif; font-weight: 700; color: #fff; }
  .fecha { margin-left: 6px; opacity: .9; }
  .bar { display: flex; gap: 10px; align-items: center; padding: 9px 28px; background: var(--cream-bar); border-bottom: 1px solid var(--border-soft); font-size: 13px; }
  .zoom-group { display: inline-flex; align-items: center; height: 36px; background: #fff; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
  .zoom-group button { font: inherit; font-weight: 600; background: transparent; border: 0; height: 100%; padding: 0 11px; cursor: pointer; }
  .zoom-group button:hover { background: #F3EFE2; }
  .zoom-group .zoom { min-width: 44px; text-align: center; font-weight: 600; }
  .zoom-div { width: 1px; height: 20px; background: var(--border-soft); }
  .zoom-fit { padding: 0 14px !important; }
  .hint { margin-left: auto; text-align: right; font-size: 11.5px; color: var(--muted); }
  .viewport { flex: 1; min-height: 0; position: relative; overflow: hidden; cursor: grab; touch-action: none; background-color: var(--cream-canvas); background-image: radial-gradient(var(--cream-dot) 1.15px, transparent 1.15px); background-size: 20px 20px; }
  .viewport.grabbing { cursor: grabbing; }
  .world { position: absolute; left: 0; top: 0; width: 0; height: 0; transform-origin: 0 0; }
  footer { padding: 8px 28px; font-size: 12px; color: var(--muted); border-top: 1px solid var(--border-soft); background: var(--cream-bar); }
  @media (max-width: 720px) { .hint { display: none; } header { flex-direction: column; align-items: flex-start; } }
  @media print { .bar { display: none; } .viewport { overflow: visible; } }
</style>
</head>
<body>
<div class="frame">
  <header>
    <div class="brand">
      <div class="brand-icon">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#084552" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="9" y="3" width="6" height="5" rx="1.5" />
          <rect x="3" y="16" width="6" height="5" rx="1.5" />
          <rect x="15" y="16" width="6" height="5" rx="1.5" />
          <path d="M12 8v4" />
          <path d="M6 16v-2a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v2" />
        </svg>
      </div>
      <h1>${esc(datos.titulo)}</h1>
    </div>
    <div class="meta">
      <span class="stat-pill"><strong>${tree.roots.length}</strong> materias</span>
      <span class="stat-pill"><strong>${tree.nodes.length}</strong> nodos</span>
      <span class="stat-pill"><strong>${tree.maxDepth + 1}</strong> capas</span>
      <span class="fecha">Generado el ${esc(datos.fecha)}</span>
    </div>
  </header>
  <div class="bar">
    <div class="zoom-group">
      <button id="out" title="Alejar">−</button>
      <span class="zoom" id="zoom">100%</span>
      <button id="in" title="Acercar">+</button>
      <span class="zoom-div"></span>
      <button class="zoom-fit" id="fit">Ajustar</button>
    </div>
    <span class="hint">Arrastra para moverte · Rueda o pellizco para zoom</span>
  </div>
  <div class="viewport" id="vp"><div class="world" id="world">${svg}</div></div>
  <footer>${esc(datos.titulo)} · ${esc(datos.stats)}</footer>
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
    s = Math.min(3, Math.max(0.15, Math.min((vp.clientWidth - 48) / W, (vp.clientHeight - 48) / H, 1.25)));
    x = (vp.clientWidth - W * s) / 2;
    y = Math.max(16, (vp.clientHeight - H * s) / 2);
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
  document.getElementById("fit").onclick = fit;
  vp.addEventListener("wheel", function (e) {
    e.preventDefault();
    var r = vp.getBoundingClientRect();
    var delta = e.deltaY || e.deltaX;
    var k = Math.abs(delta) > 50 ? 0.0012 : 0.01;
    zoom(Math.exp(-delta * k), e.clientX - r.left, e.clientY - r.top);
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
