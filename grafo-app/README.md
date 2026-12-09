# ⚛️ Generador de árboles jerárquicos (React + Vite)

App web para visualizar el árbol generado a partir de un archivo de texto (`jerarquia.txt`), desplegada en Vercel: animaciones fluidas, zoom, paneo, nodos plegables y descarga estática en PNG y HTML.

Para una descripción completa del repositorio y uso general, consulta el [README principal](../README.md).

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
    ├── exportar.ts     # generación de PNG y HTML estáticos
    ├── config.ts       # título y nombre de archivos
    └── styles.css      # colores y diseño
```

## Datos

`src/App.tsx` importa directamente el archivo modelo `../jerarquia.txt` situado en la raíz del repositorio como fuente de datos inicial.

## ⬇️ Descargas

El menú **Descargar** de la barra genera, en el navegador y a partir del árbol completo, dos formatos estáticos:

- **PNG**: Imagen de alta resolución del grafo completo.
- **HTML**: Página web autocontenida con zoom, desplazamiento y ajuste al ancho (sin animaciones ni nodos plegables, ideal para compartir).

El nombre base de los archivos descargados se configura con `NOMBRE_ARCHIVO` en `src/config.ts`.

## Personalización

- Título: `TITULO` en `src/config.ts`.
- Colores: variables CSS en `src/styles.css`.
- Animación: `DUR` y `EASE` en `src/App.tsx`; `step` en `computeDelays` (`src/tree.ts`).

## Desarrollo local

Requiere Node.js 18 o superior (recomendado 20/22 LTS).

```bash
npm install
npm run dev       # desarrollo
npm run build     # tsc --noEmit + vite build → dist/
npm run preview   # previsualizar dist/
```

## Vercel

En vercel.com/new, importa el repositorio y configura **Root Directory = `grafo-app`**. `vercel.json` fija el preset de Vite, el comando de build y la carpeta `dist/`.

Mantén activada **Include source files outside of the Root Directory in the Build Step** (por defecto) porque la app importa `../jerarquia.txt`.
