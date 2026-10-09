# Diccionario de datos (Fase 1)

Unidad de observación: **pieza** = componente conexa de una malla de artista (enmienda E-007). Unidad independiente: **grupo de identidad**.

## Carpetas

| Ruta | Contenido |
|---|---|
| `originales/polyhaven/*.blend` | Modelos de Poly Haven (CC0), solo lectura |
| `originales/human_base_meshes/` | Blender Human Base Meshes v1.4.1 (CC0) |
| `originales/objaverse_xl_github/<sha256>.{obj,fbx}` | Archivos de Objaverse-XL (GitHub), solo lectura; el nombre es su SHA-256 |
| `originales/objaverse_xl/`, `originales/anotaciones/`, `originales/objaverse_cache/` | Anotaciones de Objaverse-XL, Objaverse++ y Objaverse 1.0 (estas dos últimas ya no se usan como fuente; se conservan) |
| `derivados/fase1/piezas/<id>.obj` | Pieza aceptada, poligonal, en las unidades del original |
| `referencias/man_proxy/<id>.obj` | Malla del artista ("MAN proxy"): la pieza normalizada (caja centrada en el origen, diagonal = 1), poligonal |
| `derivados/densas/<id>.ply` | Malla densa: Catmull-Clark ×2 + remallado por vóxeles (100k–200k triángulos), mismo marco que el MAN proxy |
| `referencias/reales/` | Pares propios de Iván (`test_real`); plantilla `metadatos.yaml` |
| `grupos/`, `particiones/` | Tablas descritas abajo |

Identificador de pieza: `<id_origen>__p<k>`; `id_origen` = `ph_<activo>` (Poly Haven), `hbm_<objeto>` (Human Base Meshes) o `xl_<16 primeros hex del SHA-256>` (Objaverse-XL); `k` = índice de la componente dentro del archivo.

## `grupos/identidad.csv` y `particiones/{train,val,test_proxy}.csv` (mismas columnas)

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | texto | identificador de la pieza |
| `grupo` | texto | grupo de identidad (id de la pieza representante). Une piezas del mismo archivo, del mismo autor o casi-duplicadas |
| `particion` | texto | `train`, `val` o `test_proxy`; un grupo nunca aparece en dos |
| `fuente` | texto | `polyhaven`, `human_base_meshes`, `objaverse_xl_github` |
| `licencia`, `autor`, `url_origen` | texto | licencia del original, autor (usuario de GitHub o autores de Poly Haven) y URL |
| `sha256_origen` | hex | SHA-256 del archivo original |
| `id_origen` | texto | archivo del que procede la pieza |
| `caras`, `quads`, `tris`, `ngons` | entero | caras poligonales de la pieza por número de lados |
| `prop_quads` | 0–1 | `quads / caras` |
| `vertices` | entero | vértices de la pieza |
| `aristas_borde` | entero | aristas con una sola cara (0 = cerrada) |
| `diagonal_original` | real | diagonal de la caja de la pieza antes de normalizar (unidades del original) |
| `ruta_artista`, `sha256_artista` | texto, hex | MAN proxy normalizado |
| `ruta_densa`, `sha256_densa` | texto, hex | malla densa |
| `tri_densa` | entero | triángulos de la malla densa |
| `voxel`, `iteraciones_voxel` | real, entero | tamaño de vóxel final (unidades normalizadas) e iteraciones de ajuste |
| `e95_densa_artista`, `chamfer_densa_artista` | real | fidelidad densa vs. artista, normalizada por la diagonal (= 1), N = 100,000 |

## Otras tablas

| Archivo | Una fila por | Contenido |
|---|---|---|
| `grupos/fuentes_quads_manifiesto.csv` | archivo de Poly Haven / HBM / lote inicial de XL | ruta, SHA-256, bytes, licencia, autor, URL, estado de descarga |
| `grupos/xl_descargas.csv` | archivo de Objaverse-XL intentado | licencia, autor, repositorio, URL, tipo, SHA-256 anotado y obtenido, `hash_coincide`, estado |
| `grupos/piezas.csv` | pieza con caras en [1k, 30k] | conteos por lados, `prop_quads`, reparaciones que necesitaría, `manifold`, `motivo_rechazo`, `pasa` |
| `metricas/fase1_piezas_archivos.csv` | archivo procesado | nº de piezas y cuántas caen en cada motivo |
| `grupos/piezas_densas.csv` | pieza aceptada | resultado de la malla densa, E95, `motivo_exclusion`, `usable` |
| `metricas/fase1_particiones_resumen.json` | — | conteos por partición, grupos, casi-duplicados, licencias |
| `metricas/fase1_repetibilidad_reales*.csv` | medición / malla × N | repetibilidad de E95 con mallas reales (C6) |

Archivos de etapas descartadas (Objaverse 1.0/++, proxy de quads, componente principal) siguen en `metricas/` y `grupos/` con prefijo `fase1_lote50`, `fase1_embudo`, `fase1_calibracion_proxy`, `fase1_sensibilidad`, `candidatos_anotacion`; no alimentan las particiones.
