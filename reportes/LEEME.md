# Reportes del piloto GNN-densidad

Carpeta única de reportes del piloto. El 2026-10-20 se le unió `reporte/` (el material reunido para el reporte el 2026-10-09), que duplicaba los documentos de esta carpeta.

**Estado del piloto:** fases 0 a 3 terminadas. Fases 4 (Etapa B, conjunto de prueba) y 5 (reporte interpretativo) sin iniciar. El conjunto de prueba no se ha abierto: todo lo medido con la GNN y con los remalladores es sobre validación.

## Por dónde empezar

1. `../resultados/exitos_y_problemas.md`: balance corto de lo que salió bien y mal, con las enmiendas y las decisiones abiertas.
2. `fase0_reporte.md` a `fase3_reporte.md`: un reporte por fase, con tablas y figuras.
3. `reporte_datos.md`: registro factual completo (bitácora cronológica, datos por fase, inventario con hashes, pendientes). Es la fuente de todas las cifras y el código lo sigue actualizando aquí.

## Reportes en Markdown (raíz de esta carpeta)

| Archivo | Qué es |
|---|---|
| `reporte_datos.md` | Registro factual; solo hechos y números, sin interpretar |
| `fase0_reporte.md` | Instrumentos: calibración, repetibilidad y reproducibilidad de E95 |
| `fase1_reporte.md` | Datos: fuentes, embudo, piezas, mallas densas, grupos y particiones |
| `fase2_reporte.md` | Etiquetas, mapas UNI/CURV/ORÁCULO, verificador, calibración del presupuesto en val |
| `fase3_reporte.md` | Etapa A: 20 corridas, ANOVA, Tukey, modelo congelado |

Documentos relacionados que viven en otras carpetas del proyecto (no se copian aquí para no duplicarlos):

| Archivo | Qué es |
|---|---|
| `../documentacion/protocolo_original.md` | El protocolo con el que empezó el piloto |
| `../documentacion/enmiendas.md` | Las desviaciones del protocolo, con motivo, fecha y quién decidió |
| `../documentacion/diccionario_datos.md` | Significado de cada tabla y columna del conjunto de datos |
| `../resultados/exitos_y_problemas.md` | Balance de éxitos y problemas, con sus actualizaciones |

## `documentos/` (entregables)

| Archivo | Qué es |
|---|---|
| `Reporte_experimento_piloto_GNN_v0.2.docx`, `…_v0.3.docx` | Versiones del reporte en Word |
| `Reporte_piloto_GNN_v0.3_articulo.pdf`, `reporte_latex_v0.3.zip` | Versión 0.3 en formato artículo y su fuente LaTeX |
| `Reporte_piloto_GNN_v0.4_directores.pdf`, `reporte_latex_v0.4_directores.zip` | Versión 0.4 para los directores y su fuente LaTeX |
| `reporte_latex/` | Fuente LaTeX descomprimida (`main.tex`, figuras, fuentes tipográficas) |
| `Bitacora_piloto_GNN_densidad.docx`, `bitacora_latex.zip` | Bitácora del experimento |
| `Piloto_GNN_densidad_presentacion.pptx` | Presentación |
| `Piloto_retopologia_IA_version_divulgativa_v2.docx` | Versión divulgativa |

## `figuras/` (gráficas de análisis, copias de `../analisis/figuras/`)

| Archivo | Fase | Muestra |
|---|---|---|
| `fase0_calibracion.png` | 0 | E95 medido contra desplazamiento conocido, y residuos |
| `fase0_repetibilidad.png` | 0 | CV de E95 y tiempo según el número de muestras |
| `fase0_reproducibilidad.png` | 0 | E95 propio contra pymeshlab |
| `fase1_proxy_distribuciones.png`, `fase1_proxy_roc.png` | 1 | Calibración del sustituto de quads (no adoptado) |
| `fase1_inspeccion_piezas.png` | 1 | 5 piezas aceptadas y 5 excluidas |
| `fase2_mapas_y_quads.png` | 2 | Mapas UNI, CURV y ORÁCULO y sus mallas de quads, 5 piezas de val |
| `fase3_rho_por_arquitectura.png` | 3 | Correlación por arquitectura y curvas de validación |
| `fase3_residuos.png` | 3 | Residuos del ANOVA |

Los reportes `fase*_reporte.md` enlazan las figuras originales en `../analisis/figuras/`.

## `imagenes/` (renders con malla de alambre, 6 piezas de val, 5,000 quads; copias de `../resultados/imagenes/`)

| Archivo | Columnas | Tamaño |
|---|---|---|
| `comparacion_pieza_N.png` | malla densa · QuadriFlow base · QuadriFlow + GNN | 5,400 × 1,935 px |
| `comparacion_pieza_N_con_mapa.png` | lo anterior más el mapa de densidad de la GNN | 7,200 × 1,935 px |
| `comparacion_todas.png` | las 6 piezas, 3 columnas | 3,600 × 7,848 px |
| `remalladores_pieza_N.png` | densa · triángulos (CGAL) · quads Gmsh (descartado) · QuadriFlow base · QuadriFlow + GNN | 9,000 × 1,950 px |
| `remalladores_todas.png` | las 6 piezas, 5 columnas | 6,000 × 8,100 px |
| `paneles/` | cada render por separado, 1,800 × 1,800 px | 33 archivos |

Nombres de los paneles: `<pieza>_1_sin_retopologia`, `_2_remallador_base`, `_3_mapa_gnn`, `_4_remallador_gnn`, `_5_triangulos_cgal`, `_6_quads_gmsh` (este último falta en las 3 piezas donde Gmsh falló).

Advertencias: son piezas de validación, elegidas al azar (semilla 7) y solo ilustrativas; los triángulos son 10,000 por pieza (mismo número de vértices que 5,000 quads); las cifras bajo cada panel están en `tablas/comparacion_reporte.csv` y `tablas/comparacion_remalladores.csv`.

## `tablas/` (cifras clave, copias de `../metricas/` y `../config/`)

| Tema | Archivos |
|---|---|
| Fase 0 | `fase0_calibracion.csv`, `fase0_calibracion_regresion.json`, `fase0_repetibilidad_resumen.csv`, `fase0_repetibilidad_seleccion.json`, `fase0_sesgo_n.csv`, `fase0_reproducibilidad.csv`, `fase0_reproducibilidad_resumen.json`, `fase0_humo_remesh.csv` |
| Fase 1 | `fase1_embudo_previo.csv`, `fase1_embudo_previo_v2.csv`, `fase1_lote50_resumen.json`, `fase1_sensibilidad_componentes.csv`, `fase1_calibracion_proxy_resumen.json`, `fase1_fuentes_quads_resumen.json`, `fase1_particiones_resumen.json`, `fase1_repetibilidad_reales_resumen.csv` |
| Remalladores de quads | `explora_quads_gmsh.csv`, `explora_quads_quadriflow.csv` |
| Fase 2 | `fase2_etiquetas_estadisticas.csv`, `fase2_verificador.csv`, `fase2_verificador.yaml`, `fase2_calibracion_val_resumen.csv`, `fase2_val_contrastes_e95.csv` |
| Fase 3 | `fase3_velocidad.csv`, `fase3_busqueda.csv`, `fase3_corridas.csv`, `fase3_resumen_arquitectura.csv`, `fase3_tukey.csv`, `fase3_estadistica.json`, `fase3_linea_base_curv.csv`, `modelo_congelado_config.yaml` |
| Imágenes | `comparacion_reporte.csv`, `comparacion_remalladores.csv` |
| Entorno | `environment.lock` |

Las tablas completas por pieza o por corrida siguen en `../metricas/` y `../grupos/`.

## Lo que todavía no existe

- Resultados de la Etapa B sobre el conjunto de prueba (Fase 4).
- El reporte interpretativo `reporte_piloto.md` con la evaluación formal de los criterios (Fase 5).
- Decisión sobre la métrica principal de la Etapa B (ver "Posibilidad abierta" en `../resultados/exitos_y_problemas.md`).
