# Árbol de materias lingüísticas

Script que genera un árbol jerárquico de materias de lingüística y lo exporta como
imagen PNG, SVG y PDF. Las materias primarias se distribuyen horizontalmente y sus
nodos hijos descienden por niveles, con un estilo de árbol sintáctico.

## Requisitos

- Python 3.10 o superior.
- `matplotlib` 3.8 o superior.

```bash
pip install -r requirements.txt
```

## Entrada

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

- Se permiten como máximo tres niveles: `capa 1 -> capa 2 -> capa 3`.
- Una línea con un único nodo representa una materia primaria sin hijos.
- Los nodos hermanos se declaran en líneas distintas.
- Las líneas vacías y las que empiezan por `#` se ignoran.

Las materias primarias son los nodos de la primera capa de `jerarquia.txt`.

## Uso

```bash
python generar_grafo.py
```

Ejemplos con opciones:

```bash
python generar_grafo.py --formato png --dpi 300
python generar_grafo.py --salida salida --nombre arbol_materias
python generar_grafo.py --titulo "Árbol de materias lingüísticas"
```

## Opciones

| Opción | Descripción | Valor por defecto |
| --- | --- | --- |
| `--jerarquia` | Archivo con las ramas de la jerarquía. | `jerarquia.txt` |
| `--salida` | Carpeta donde se guardan los archivos generados. | `salida` |
| `--nombre` | Nombre base de los archivos de salida. | `grafo_materias` |
| `--dpi` | Resolución del PNG. | `300` |
| `--formato` | Formatos separados por comas: `png`, `svg`, `pdf`. | `png,svg,pdf` |
| `--titulo` | Título del gráfico. | `Árbol de materias lingüísticas` |

## Salida

Los archivos se guardan en la carpeta `salida` con el nombre indicado:

- `grafo_materias.png`
- `grafo_materias.svg`
- `grafo_materias.pdf`

El encabezado del gráfico muestra, centrados y con tipografía destacada, el título
(44 pt), el número de materias, nodos y capas (20 pt) y la fecha de generación
(16 pt). El espacio superior del lienzo se reserva automáticamente para este
encabezado, de modo que no se solapa con el árbol. Cada nivel aparece identificado
como `CAPA 1`, `CAPA 2` y `CAPA 3`, y los nodos usan un color distinto por rama
principal, con borde y texto blanco.
