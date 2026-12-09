# 🌳 Generador de árboles jerárquicos (Text-to-Tree)

Generador web interactivo que convierte listas de texto plano en diagramas de árboles jerárquicos limpios, elegantes y navegables. Funciona cargando un archivo `.txt` de jerarquías o editando el modelo de ejemplo incluido.

[![Desplegado en Vercel](https://img.shields.io/badge/Desplegado%20en-Vercel-black?style=flat&logo=vercel)](https://vercel.com)
[![Licencia MIT](https://img.shields.io/badge/Licencia-MIT-blue.svg)](LICENCE)

---

## ✨ Características principales

- **Estructura por líneas**: Define cualquier taxonomía, organigrama, mapa conceptual o árbol temático escribiendo ramas línea a línea.
- **Interactividad fluida**: Desplazamiento libre (paneo), zoom con rueda o gestos táctiles, expansión y contracción de ramas con un clic, y contadores de nodos ocultos.
- **Diseño profesional**: Estética de editor de grafos con lienzo cuadriculado, bandas numeradas por capas, colores adaptativos según profundidad y fuentes tipográficas elegantes (*Lora* y *Plus Jakarta Sans*).
- **Carga de archivos locales**: Selecciona cualquier archivo de texto (`.txt`) desde la barra de herramientas superior para visualizar tu propio árbol al instante.
- **Exportación estática**: Descarga el grafo completo en formato **PNG** (alta resolución) o como una página web interactiva **HTML** autocontenida que puedes compartir o abrir sin depender del servidor.

---

## 📥 Formato del archivo de jerarquía

El repositorio incluye un archivo modelo (`jerarquia.txt`) en la raíz como ejemplo. Cada línea representa una rama completa desde la raíz hasta las hojas, separando los niveles con el símbolo `->` (también se admiten `-->`, `→`, `=>` y `›`):

```text
Filología -> Filología Clásica
Filología -> Literatura -> Narrativa
Filología -> Literatura -> Poesía
Lingüística de corpus
Fonética y fonología
```

### Reglas básicas:
1. **Ramas completas**: Escribe una ruta por línea. Los nodos con idéntico nombre en el mismo nivel se unen automáticamente formando el árbol.
2. **Nodos individuales**: Una línea con un único texto crea un elemento raíz sin hijos.
3. **Comentarios y espacios**: Las líneas vacías y las que comienzan por `#` son ignoradas.

---

## 🚀 Uso rápido y desarrollo local

La aplicación está construida con **React**, **Vite** y **Framer Motion**.

### Requisitos previos
- Node.js (versión 18 o superior recomendada).

### Pasos para iniciar en local:

```bash
# 1. Entrar en la carpeta de la aplicación
cd grafo-app

# 2. Instalar dependencias
npm install

# 3. Iniciar el servidor de desarrollo
npm run dev
```

### Comandos de compilación:
```bash
npm run build     # Compila y comprueba tipos (genera dist/)
npm run preview   # Previsualiza la versión de producción
```

---

## 🌐 Despliegue en Vercel

Dado que la app está preparada para Vercel:
1. Importa el repositorio en [Vercel](https://vercel.com/new).
2. Configura el **Root Directory** como `grafo-app`.
3. Asegúrate de que la opción **"Include source files outside of the Root Directory in the Build Step"** esté habilitada (por defecto), de modo que pueda leer el archivo `jerarquia.txt` situado en la raíz.

---

## 📄 Licencia

Distribuido bajo la licencia MIT. Consulta el archivo [`LICENCE`](LICENCE) para más detalles.
