# 🌳 Árbol de materias lingüísticas

Script que genera un árbol jerárquico de materias de lingüística y lo exporta como
PNG, SVG, PDF y HTML interactivo. Las materias primarias se distribuyen
horizontalmente y sus nodos hijos descienden por niveles, con un estilo de árbol
sintáctico y un diseño común en todos los formatos.

## 📋 Requisitos

- Python 3.10 o superior.
- `matplotlib` 3.8 o superior.

```bash
pip install -r requirements.txt
```

## 📥 Entrada

El archivo `jerarquia.txt` define las ramas del árbol. Cada línea es una rama y los
nodos se separan con `->` (también se aceptan `-->`, `→`, `=>` y `›`).

```text
Sociolingüística -> Variación léxica -> Variación diatópica
Lingüística computacional -> Procesamiento del habla
Teorías lingüísticas -> Generativismo
Teorías lingüísticas -> Estructuralismo
Semántica
```

Reglas del formato:

- Puedes usar tantos niveles como necesites: `capa 1 -> capa 2 -> capa 3 -> ...`.
- Una línea con un único nodo representa una materia primaria sin hijos.
- Los nodos hermanos se declaran en líneas distintas.
- Las líneas vacías y las que empiezan por `#` se ignoran.

Las materias primarias son los nodos de la primera capa de `jerarquia.txt`.

## 🚀 Uso

```bash
python generar_grafo.py
```

Ejemplos con opciones:

```bash
python generar_grafo.py --formato png --dpi 300
python generar_grafo.py --formato html
python generar_grafo.py --salida salida --nombre arbol_materias
python generar_grafo.py --titulo "Árbol de materias lingüísticas"
```

## ⚙️ Opciones

| Opción | Descripción | Valor por defecto |
| --- | --- | --- |
| `--jerarquia` | Archivo con las ramas de la jerarquía. | `jerarquia.txt` |
| `--salida` | Carpeta donde se guardan los archivos generados. | `salida` |
| `--nombre` | Nombre base de los archivos de salida. | `grafo_materias` |
| `--dpi` | Resolución del PNG. | `300` |
| `--formato` | Formatos separados por comas: `png`, `svg`, `pdf`, `html`. | `png,svg,pdf,html` |
| `--titulo` | Título del gráfico. | `Árbol de materias lingüísticas` |

## 📤 Salida

Los archivos se guardan en la carpeta `salida` con el nombre indicado:

- `grafo_materias.png`
- `grafo_materias.svg`
- `grafo_materias.pdf`
- `grafo_materias.html` (zoom, desplazamiento y ajuste al ancho desde el navegador)