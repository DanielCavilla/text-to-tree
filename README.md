# 🌳 Árbol de materias

Árbol jerárquico generado a partir de un **único** archivo de texto,
`jerarquia.txt`. Se visualiza en la **app web desplegada en Vercel**, con
animaciones fluidas, zoom, desplazamiento, nodos plegables y descarga de
archivos estáticos (PNG, SVG, PDF y HTML).

## 📁 Estructura del repositorio

```text
text-to-tree/
├── jerarquia.txt             # única fuente de datos
├── grafo-app/                # app web (Vercel)
│   ├── index.html            # entrada de Vite
│   ├── package.json
│   ├── vite.config.ts
│   ├── vercel.json           # framework, build y salida en Vercel
│   └── src/
│       ├── main.tsx
│       ├── App.tsx           # interacción y animaciones
│       ├── tree.ts           # parseo, layout y escalonado
│       ├── exportar.ts       # descargas estáticas
│       ├── config.ts         # título y nombre de archivos
│       └── styles.css
├── .gitignore
├── LICENCE
└── README.md
```

## 📥 Entrada (única fuente de datos)

Edita `jerarquia.txt` en la raíz. Cada línea es una rama y los nodos se separan
con `->` (también se aceptan `-->`, `→`, `=>` y `›`).

```text
Lingüística -> Lingüística computacional -> Procesamiento del habla
Informática -> Desarrollo web -> Backend
Informática -> Ciberseguridad
Biología -> Zoología
Matemáticas
```

Reglas del formato:

- Puedes usar tantos niveles como necesites: `capa 1 -> capa 2 -> capa 3 -> ...`.
- Una línea con un único nodo representa una materia primaria sin hijos.
- Los nodos hermanos se declaran en líneas distintas.
- Las líneas vacías y las que empiezan por `#` se ignoran.

El contenido no está ligado a ningún campo: sustituye el archivo por tus propias
ramas (materias, temas, categorías, fases, conceptos...). La app importa este
mismo archivo, así que un cambio se refleja directamente en la web.

## ⚛️ App web

React + Vite + Framer Motion. Incluye paneo con ratón/dedo, zoom con rueda o
pellizco, ajustar/100 %, expandir y contraer todo, marcadores con el número de
descendientes ocultos, acceso por teclado y respeto a `prefers-reduced-motion`.

### Requisitos y uso local

Requiere Node.js 18 o superior (recomendado 20/22 LTS).

```bash
cd grafo-app
npm install
npm run dev       # servidor de desarrollo
npm run build     # tsc --noEmit + vite build → dist/
npm run preview   # previsualizar dist/
```

### ⬇️ Descargas

El botón **Descargar** de la barra de herramientas ofrece cuatro archivos
estáticos, generados en el navegador a partir del árbol completo (los nodos que
estén plegados en pantalla no afectan al archivo):

- `grafo_text-to-tree.png`
- `grafo_text-to-tree.svg`
- `grafo_text-to-tree.pdf`
- `grafo_text-to-tree.html` (zoom con rueda, paneo con arrastre y ajuste al
  ancho desde el navegador; sin animaciones ni nodos plegables)

Se pueden abrir, imprimir o compartir sin necesidad de la app. El nombre base
se cambia en `grafo-app/src/config.ts` (`NOMBRE_ARCHIVO`).

### Personalización

- **Datos**: edita `jerarquia.txt` en la raíz.
- **Título y nombre de archivos**: `src/config.ts`.
- **Colores y diseño**: variables CSS en `src/styles.css`.
- **Animación**: `DUR` y `EASE` en `src/App.tsx`; `step` en `computeDelays`
  (`src/tree.ts`, `0` desactiva el escalonado);
  `scale: vis ? 1 : 0.7` en `src/App.tsx` para los nodos ocultos.

### Despliegue en Vercel

En vercel.com/new, importa el repositorio y configura **Root Directory =
`grafo-app`**. `vercel.json` fija el preset de Vite, `npm run build` y la salida
`dist/`. Mantén activada la opción **Include source files outside of the Root
Directory in the Build Step** (viene activada por defecto): la app lee
`../jerarquia.txt`, que está fuera de `grafo-app/`.

Desde la carpeta de la app también puedes desplegar con la CLI:

```bash
cd grafo-app
npx vercel          # vista previa
npx vercel --prod   # producción
```

Tras cada `git push` a la rama principal, Vercel regenera la app.

## 📄 Licencia

MIT. Consulta el archivo [`LICENCE`](LICENCE).
