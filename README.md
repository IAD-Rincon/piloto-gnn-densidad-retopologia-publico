# Piloto: distribución de polígonos y red neuronal de grafos para retopología en cuadriláteros

Experimento piloto de la tesis «Generación de retopología 3D optimizada mediante inteligencia artificial» (Maestría en Ciencias e Innovación Tecnológica, Universidad Politécnica de Chiapas). Autor: Iván Rincón.

El piloto estudia un sistema híbrido de retopología: una red neuronal de grafos (GNN) estima solo un mapa de densidad poligonal, y módulos deterministas hacen el remallado y la medición. Este repositorio contiene el código, la configuración, las métricas y los reportes.

## Qué responde

1. **Instrumentos (fase 0).** ¿Se puede medir el error geométrico (E95) de forma repetible?
2. **Datos (fase 1).** ¿Hay mallas de artista en cuadriláteros con licencia abierta?
3. **Distribuciones de polígonos (fase 2).** Con el mismo remallador (QuadriFlow modificado) y el mismo número de caras, ¿cambia el error geométrico si los polígonos se reparten de forma uniforme, por curvatura o imitando la malla de un artista?
4. **Red neuronal (fase 3).** ¿Puede una GNN reproducir el mapa de densidad del artista?

Las fases 0 a 3 están terminadas. Las fases 4 (efecto sobre la malla en el conjunto de prueba) y 5 (reporte interpretativo) no se han iniciado. Ningún resultado usa el conjunto de prueba: las comparaciones de la fase 2 y la evaluación de la fase 3 se hicieron sobre la partición de validación, y la GNN se entrenó con la de entrenamiento.

## Por dónde empezar

| Si busca… | Abra… |
|---|---|
| Un balance corto de lo que salió bien y mal | `resultados/exitos_y_problemas.md` |
| Un reporte por fase, con tablas y figuras | `reportes/fase0_reporte.md` a `reportes/fase3_reporte.md` |
| La comparación de las tres distribuciones (repetición corregida de noviembre de 2026) | `reportes/fase2_repeticion_v2.md` |
| El registro completo de hechos y cifras | `reportes/reporte_datos.md` |
| El protocolo original y sus desviaciones | `documentacion/protocolo_original.md` y `documentacion/enmiendas.md` |
| El significado de cada tabla y columna | `documentacion/diccionario_datos.md` |
| El índice de reportes, documentos y figuras | `reportes/LEEME.md` |

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/piloto/` | Biblioteca del piloto: métricas, mapas de densidad, remallado, grafos, modelos y estadística |
| `src/blender/` | Scripts que se ejecutan dentro de Blender (malla densa, importación, renders) |
| `scripts/` | Un script por paso de cada fase (`fase0.py`, `fase1_*.py`, `fase2_*.py`, `fase3_*.py`), más las comparaciones de remalladores y el registro del entorno |
| `config/` | Parámetros de cada fase en YAML; `config/entorno.yaml` tiene las rutas de las herramientas |
| `cpp/remesh_sizing/` | Remallador de triángulos con campo de tamaño (CGAL) |
| `terceros/` | Parche de QuadriFlow e instrucciones para reconstruirlo |
| `grupos/` | Procedencia, licencia y agrupación de cada pieza |
| `particiones/` | Reparto de las piezas en entrenamiento, validación y prueba |
| `referencias/man_proxy/` | Mallas de artista usadas como referencia (material de terceros) |
| `metricas/` | Resultados en CSV y JSON, sin interpretar |
| `analisis/`, `resultados/`, `reportes/` | Figuras, balance y reportes |
| `documentacion/` | Protocolo original, enmiendas y diccionario de datos |
| `ejecuciones/` | Registros de cada corrida, mapas y el modelo congelado |
| `tests/` | Pruebas unitarias (pytest) |

## Cómo reproducirlo

Requisitos: Python 3.11, Blender 5.2 LTS, CGAL 6.2.1 y CMake (para `cpp/remesh_sizing`) y QuadriFlow con el parche del piloto. El piloto se ejecutó en macOS (Apple M4 Max, 128 GB).

`pyproject.toml` no declara dependencias: las versiones exactas están en `pip_freeze.txt` (y las principales en `environment.lock`). La línea `-e` de `pip_freeze.txt` apunta a la carpeta local del autor y hay que omitirla. La exploración con Gmsh (enmienda E-008) y `scripts/comparacion_remalladores.py` necesitan además `gmsh==4.15.2`, que se instaló después y no está en `pip_freeze.txt`.

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r <(grep -v '^-e' pip_freeze.txt)
.venv/bin/pip install -e .
cmake -S cpp/remesh_sizing -B cpp/remesh_sizing/build -DCMAKE_BUILD_TYPE=Release
cmake --build cpp/remesh_sizing/build
.venv/bin/pytest -q
```

Sin `cpp/remesh_sizing` compilado, las pruebas de remallado se omiten. Si Blender no está en `/Applications/Blender.app`, cambie su ruta en `config/entorno.yaml`.

QuadriFlow se reconstruye con las instrucciones de `terceros/LEEME.md` (commit `810b7a0` más `terceros/quadriflow_piloto.patch`).

El análisis de la comparación de distribuciones se rehace a partir de las métricas incluidas, sin remallar:

```bash
.venv/bin/python scripts/fase2_analisis_v2.py
.venv/bin/python scripts/fase2_v2_intervalos.py
```

Los dos scripts reescriben sus tablas en `metricas/`; si la reproducción es exacta, `git status metricas/` no muestra cambios.

Para repetir el remallado hacen falta los archivos originales y las mallas densas, que no se distribuyen aquí (véase la sección siguiente). `scripts/fase1_fuentes_descarga.py` descarga los de Poly Haven, Human Base Meshes y un lote de Objaverse-XL; `scripts/fase1_piezas.py` descarga el resto de Objaverse-XL por tandas, y `scripts/fase1_densa.py` genera las mallas densas con Blender. Los hashes SHA-256 de los originales están en `grupos/`: si una fuente cambió desde la descarga, el hash no coincidirá.

## Qué no se distribuye

- Los archivos originales descargados (`originales/`, salvo `originales/polyhaven/assets_api.json`), las mallas densas (`derivados/`) y las mallas remalladas (`salidas/`). Se conservan sus hashes SHA-256.
- El código fuente de QuadriFlow; solo el parche.

La lista del conjunto de prueba (`particiones/test_proxy.csv`) y sus mallas sí están incluidas, aunque ningún resultado las usa.

## Licencia

El código, la configuración, las métricas, las figuras y los reportes se publican con licencia MIT (`LICENSE`). Las mallas de terceros, la geometría de terceros que muestran las figuras y el software de terceros conservan su licencia original; el detalle está en `LICENCIAS_TERCEROS.md`.

## Cómo citar

Rincón, I. (2026). *Piloto de factibilidad: GNN de densidad para retopología híbrida en quads* [Software y datos]. GitHub. https://github.com/IAD-Rincon/piloto-gnn-densidad-retopologia-publico

Versión citada en el artículo: etiqueta `articulo-v1` (commit `aaa1a3a84811c50e0bd70167f1b7501a58899dea`), https://github.com/IAD-Rincon/piloto-gnn-densidad-retopologia-publico/tree/articulo-v1

## Nota sobre el historial

Este repositorio es la versión pública del piloto. Su historial se reescribió el 9 de diciembre de 2026 para retirar datos personales: rutas locales en los registros de ejecución y en algunos reportes, y un dato de contacto en dos documentos. También se omitieron correos de terceros en las tablas de candidatos de `grupos/`, y se retiró el PDF de la bitácora (su contenido sigue en el `.docx` y en la fuente LaTeX). El código, la configuración y las métricas no cambiaron. Por eso los identificadores de commit son nuevos: el commit `b0456a2` citado antes corresponde a `fdc451a`.
