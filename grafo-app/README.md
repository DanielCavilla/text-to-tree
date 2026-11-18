# ⚛️ Grafo de materias (React + Vite)

App web del árbol generado por `generar_grafo.py`, desplegada en Vercel. Es la
interfaz principal: animaciones fluidas, zoom, paneo, nodos plegables y
descarga de archivos estáticos.

Para una descripción completa del repositorio, consulta el
[README principal](../README.md).

## Estructura

```text
grafo-app/
├── index.html          # entrada de Vite
├── package.json
├── vite.config.ts      # permite importar ../jerarquia.txt
├── vercel.json         # framework, build y salida en Vercel
└── src/
    ├── main.tsx
    ├── App.tsx         # interacción, zoom/paneo y animaciones
    ├── tree.ts         # parseo, layout y escalonado de animaciones
    ├── exportar.ts     # generación de PNG/SVG/PDF/HTML estáticos
    ├── config.ts       # título y nombre de archivos
    └── styles.css      # colores y diseño
```

## Datos

No hay copia local de la jerarquía: `src/App.tsx` importa directamente
`../jerarquia.txt` (la única fuente de datos del repositorio). Edita ese archivo
en la raíz para cambiar el árbol; el script Python usa el mismo archivo.

## ⬇️ Descargas

El menú **Descargar** de la barra genera, en el navegador y a partir del árbol
completo, estos archivos estáticos:

- `grafo_materias.png`
- `grafo_materias.svg`
- `grafo_materias.pdf`
- `grafo_materias.html` (zoom, desplazamiento y ajuste al ancho; sin animaciones)

El nombre base se configura con `NOMBRE_ARCHIVO` en `src/config.ts`.

## Personalización

- Título: `TITULO` en `src/config.ts`.
- Colores: variables CSS en `src/styles.css`.
- Animación: `DUR` y `EASE` en `src/App.tsx`; `step` en `computeDelays`
  (`src/tree.ts`, `0` desactiva el escalonado); `scale: vis ? 1 : 0.7` en
  `src/App.tsx` para los nodos ocultos.

## Desarrollo local

Requiere Node.js 18 o superior (recomendado 20/22 LTS).

```bash
npm install
npm run dev       # desarrollo
npm run build     # tsc --noEmit + vite build → dist/
npm run preview   # previsualizar dist/
```

## Vercel

En vercel.com/new, importa el repositorio y configura **Root Directory =
`grafo-app`**. `vercel.json` fija el preset de Vite, el comando de build y la
carpeta `dist/`. Vercel no usa `vercel.json` para elegir el Root Directory:
hay que indicarlo en los ajustes del proyecto.

Mantén activada **Include source files outside of the Root Directory in the
Build Step** (es el valor por defecto) porque la app importa `../jerarquia.txt`.

Desde la carpeta de la app también puedes desplegar con la CLI:

```bash
npx vercel          # vista previa
npx vercel --prod   # producción
```
