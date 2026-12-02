# Reporte de datos: Piloto de factibilidad GNN-densidad

## 0. Ficha del entorno

- **Equipo:** MacBook Pro, Apple M4 Max, 128 GB RAM, macOS 27.0.1 (26A434), arm64
- **Versiones** (registradas 2026-10-06T15:37-06:00; fuente: `environment.lock`, `pip_freeze.txt`): Python 3.11.15, PyTorch 2.14.1, PyG 2.8.0.post1, CGAL 6.2.1 (Homebrew; boost 1.92.0, eigen 5.0.1), Blender 5.2.0 LTS (`/Applications/Blender.app/Contents/MacOS/Blender`), trimesh 5.1.1, pymeshlab 2025.7.post1, libigl 2.6.3, potpourri3d 1.4.0, numpy 2.4.6, scipy 1.17.1, pandas 3.0.6, statsmodels 0.15.0, pingouin 0.7.0; compilador Apple clang version 21.0.0 (clang-2100.3.34.2); `remesh_sizing 1.0 CGAL 6.2.1`
- **Dispositivo de cómputo:** MPS disponible. Prueba de humo (fuente: `environment.lock`, clave `mps`): GCNConv, SAGEConv, GATConv (forward+backward) y scatter sum/mean/max corrieron en MPS; ninguna operación cayó a CPU. La Fase 0 no usa GPU (todo en CPU).
- **Commit de git por fase:** Fase 0, código y corridas: `d5ca94a`

- **Commit Fase 1a (anotaciones y lote de 50):** `8536995`. Parámetros de medición congelados en `config/metricas.yaml` (N = 100,000; enmienda E-001 en `documentacion/enmiendas.md`).

- **Commit C0 (sesgo por N, adenda E-001):** `94ab919`

- **Commit C1+C4 (embudo v2, E-003):** `7f4eaee`

- **Commit C2 (componente principal, E-004):** `a918295`

- **Commit C3 (calibración del proxy, E-005):** `6bea326`. Desde C3, Blender se invoca con `--factory-startup` (sin complementos del usuario).

- **Commit E-006 (fuentes con quads conservados):** `9d97c5e`. Paquete añadido: pyarrow (lectura de anotaciones de Objaverse-XL).

- **Commit Fase 1 (conjunto de piezas, densas, particiones):** `f0d1bbd`

- **Commit exploración E-008 (quads con Gmsh):** `9719478`. Paquete añadido: gmsh 4.x (pip).

- **Commit exploración E-008 (QuadriFlow modificado):** `d50e63b`. QuadriFlow commit `810b7a0` + `terceros/quadriflow_piloto.patch`, compilado con Apple clang 21, Eigen 5.0.1, Boost 1.92.0, `BUILD_FREE_LICENSE=ON`.

- **Commit Fase 2:** `a62510d`. Remallador: QuadriFlow `810b7a0` + `terceros/quadriflow_piloto.patch` (E-008 adoptada). La Fase 2 corre en CPU.

- **Commit Fase 3:** `2b484b9`. Dispositivo de entrenamiento: CPU (4 hilos por corrida, 3 corridas en paralelo). Medición previa (`metricas/fase3_velocidad.csv`): MPS es más rápido solo para la MLP; GCN, SAGE y GAT corren 1.5–2.4 veces más rápido en CPU. Ninguna operación falló en MPS. Repositorio remoto privado: (omitido)

<!-- fin:entorno -->

## 1. Bitácora cronológica

### [2026-10-06 15:38-06:00] Fase 0: Preparación del entorno
- **Acción:** `git init`; venv Python 3.11 (`.venv/`); `pip install` de los paquetes del protocolo + pytest, tabulate, networkx, rtree; `brew install cgal`; `scripts/registrar_entorno.py`
- **Unidades/tratamientos:** n/a
- **Equipo y calibración:** Apple M4 Max, CPU; MPS solo para la prueba de humo de PyG
- **Condiciones:** sesión interactiva, sin otros procesos lanzados por el piloto
- **Procedimiento y desviaciones:** ⚠️ Hay dos Blender instalados (5.2.0 LTS y 4.5.10 LTS); se fijó 5.2.0 LTS en `config/entorno.yaml` (decisión aprobada en el plan). ⚠️ Se instalaron paquetes no listados en el protocolo: pytest, tabulate (tablas Markdown), networkx y rtree (dependencias opcionales de trimesh). ⚠️ No se instalaron torch-scatter/torch-sparse (PyG puro).
- **Resultados crudos:** CGAL 6.2.1, boost 1.92.0, eigen 5.0.1 instalados; todas las importaciones correctas; MPS disponible → `environment.lock`, `pip_freeze.txt`
- **Fallos y exclusiones:** ninguno
- **Duración:** ≈ 4 min
- **Operador:** Claude Code (sesión)

### [2026-10-06 15:38-06:00] Fase 0: Compilación de remesh_sizing
- **Acción:** `cmake -S cpp/remesh_sizing -B cpp/remesh_sizing/build -DCMAKE_BUILD_TYPE=Release && cmake --build ...`
- **Unidades/tratamientos:** n/a
- **Equipo y calibración:** Apple clang version 21.0.0 (clang-2100.3.34.2); CGAL 6.2.1
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Campo de tamaño propio (modelo `PMPSizingField`): proyecta el punto sobre la malla de entrada con AABB tree e interpola baricéntricamente h por vértice; umbrales 4/3·h (dividir) y 4/5·h (colapsar) como en `Uniform_sizing_field`; 3 pasos de relajación tangencial. ⚠️ Primer intento de compilación falló (`no member named 'at' in std::reference_wrapper<...>`): CGAL copia el campo de tamaño al pasarlo a la relajación tangencial y la clase no era copiable por contener el AABB tree; se corrigió guardando el árbol en un `std::shared_ptr`. ⚠️ La E/S desde Python usa OBJ ASCII de 17 dígitos (el ejecutable también acepta PLY/OFF).
- **Resultados crudos:** `remesh_sizing 1.0 CGAL 6.2.1` → `cpp/remesh_sizing/build/remesh_sizing`
- **Fallos y exclusiones:** 1 fallo de compilación, corregido (ver arriba)
- **Duración:** ≈ 2 min
- **Operador:** Claude Code (sesión)

### [2026-10-06 15:38-06:00] Fase 0: Pruebas unitarias
- **Acción:** `pytest -q`
- **Unidades/tratamientos:** 15 pruebas (`tests/test_metricas.py`, `tests/test_remallado.py`)
- **Equipo y calibración:** CPU
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** sin desviaciones
- **Resultados crudos:** 15 pasan, 0 fallan (3.6 s)
- **Fallos y exclusiones:** ninguno
- **Duración:** 3.6 s
- **Operador:** Claude Code (sesión)

### [2026-10-06 15:38-06:00] Fase 0: Corrida de instrumentos
- **Acción:** `python scripts/fase0.py todo` con `config/fase0.yaml` (log: `ejecuciones/fase0_log.txt`)
- **Unidades/tratamientos:** 3 mallas procedurales (esfera, toro, blob; 20,480 caras c/u) + sus decimaciones QEM (2,048 caras). Calibración: 5 d × 3 semillas × 3 mallas = 45. Repetibilidad: 4 N × 10 semillas × 3 mallas = 120. Reproducibilidad: 15 pares. Humo de remallado: 3 mallas × 2 campos
- **Equipo y calibración:** CPU (Apple M4 Max); métricas v1.0 (`src/piloto/metricas.py`), libigl 2.6.3, pymeshlab 2025.7.post1
- **Condiciones:** carga media del sistema (1 min) entre 2.8 y 3.6 durante la corrida; temperatura no medida
- **Procedimiento y desviaciones:** ⚠️ El protocolo no especifica las 3 mallas de prueba: se usaron mallas procedurales (aprobado en el plan). ⚠️ La repetibilidad se midió sobre el par malla vs. decimación QEM al 10 % (el protocolo no fija el par). ⚠️ pymeshlab no devuelve p95: se calculó de sus distancias por muestra; su semilla de muestreo no es controlable. La calibración usó N = 100,000 (fijado en YAML antes de correr la repetibilidad).
- **Resultados crudos:** Calibración global: pendiente 0.999544, intercepto -9.52e-08, R² 0.99999966 (`metricas/fase0_calibracion_regresion.json`). Repetibilidad: CV máx. de E95 por N = 10000: 0.907 %, 50000: 0.357 %, 100000: 0.270 %, 500000: 0.171 % (`metricas/fase0_repetibilidad_seleccion.json`). Reproducibilidad: diferencia relativa máx. abs. de E95 0.428 % (`metricas/fase0_reproducibilidad_resumen.json`). Humo: 6/6 remallados válidos (`metricas/fase0_humo_remesh.csv`)
- **Fallos y exclusiones:** ninguno; 0 exclusiones
- **Duración:** 23.9 s (mallas 1.1 s, calibracion 3.1 s, repetibilidad 7.8 s, reproducibilidad 4.5 s, humo 7.4 s; `metricas/fase0_tiempos.json`)
- **Operador:** Claude Code (sesión)

### [2026-10-06 15:54-06:00] Fase 0→1: Enmienda E-001: N de muestras de E95
- **Acción:** Se fijó N = 100,000 por dirección en `config/metricas.yaml`; registro en `documentacion/enmiendas.md`
- **Unidades/tratamientos:** n/a
- **Equipo y calibración:** n/a
- **Condiciones:** antes de descargar datos
- **Procedimiento y desviaciones:** ⚠️ Se aparta del 'N mínimo' del protocolo (10,000); aprobado por Iván en la sesión
- **Resultados crudos:** `config/metricas.yaml`
- **Fallos y exclusiones:** ninguno
- **Duración:** n/a
- **Operador:** Iván (decisión) / Claude Code (registro)

### [2026-10-06 15:54-06:00] Fase 1: Descarga e inspección de anotaciones
- **Acción:** `curl` de `annotated_800k.json` (HF `cindyxl/ObjaversePlusPlus`); `piloto.datos.construir_tabla_objaverse()` (paquete `objaverse` 0.1.7, 160 archivos de metadatos)
- **Unidades/tratamientos:** 789,195 objetos anotados en Objaverse++; 798,759 en Objaverse 1.0
- **Equipo y calibración:** CPU; red doméstica
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Columnas reales de Objaverse++: `UID, style, score (0–3), is_multi_object, is_scene, is_figure, is_transparent, is_single_color, density`. Campos usados de Objaverse 1.0: `uid, name, license, user{uid,username,displayName}, viewerUrl, faceCount, vertexCount, archives.glb{faceCount,size}, animationCount, publishedAt, categories, tags`. ⚠️ No se descargó `annotation_network.pth` (no se usa). ⚠️ La caché de objaverse se redirigió a `originales/objaverse_cache/` en lugar de `~/.objaverse`.
- **Resultados crudos:** `originales/anotaciones/annotated_800k.json` (239 MB, SHA-256 `c166c93556d3b42550c048942a80d686153692196b9ea37261ed2c4c70a86669`); `originales/anotaciones/objaverse_v1_metadatos.csv.gz` (97 MB, SHA-256 `35854fa12e40a4a67159a3238aff05603c3fe286df5bbe3e469092b706befb73`). Licencias en Objaverse 1.0: by 704,846; by-nc-sa 50,723; by-nc 24,326; by-sa 15,399; cc0 3,465
- **Fallos y exclusiones:** ninguno
- **Duración:** ≈ 6 min
- **Operador:** Claude Code (sesión)

### [2026-10-06 15:54-06:00] Fase 1: Embudo previo y lote piloto de 50
- **Acción:** `python scripts/fase1_lote50.py` con `config/fase1.yaml` (log: `ejecuciones/fase1_lote50_log.txt`); Blender sin interfaz con `src/blender/quads_proxy.py`
- **Unidades/tratamientos:** 50 uids muestreados al azar (semilla 1) de 178,219 candidatos
- **Equipo y calibración:** CPU; trimesh 5.1.1; Blender 5.2.0 LTS
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** ⚠️ 'Calidad alta' se operacionalizó como `score >= 2` (alto o superior). ⚠️ Se añadió un prefiltro con el `faceCount` de Sketchfab en [1,000, 60,000] para no descargar mallas fuera de rango; el filtro definitivo de caras se aplica a la malla descargada. ⚠️ Primer intento: `objaverse.load_objects` con 8 procesos escribió los 50 GLB en `~/.objaverse` (los procesos hijos ignoran la ruta redirigida); se movieron a `originales/objaverse_cache/` sin modificarlos, se eliminó el directorio vacío `~/.objaverse` y se sustituyó por un descargador propio por hilos (`piloto.datos.descargar_glbs`), que además deja los GLB en solo lectura. El tiempo de descarga registrado (0.29 s) corresponde a la segunda corrida con archivos ya presentes. ⚠️ La proporción de quads no se puede leer del GLB: se midió un proxy (fusión de vértices + `tris_convert_to_quads` de Blender con umbrales por defecto) solo para informar la decisión; NO se adoptó como filtro.
- **Resultados crudos:** Embudo: 798,759 → 789,195 → 789,195 → 636,827 → 401,420 → 384,330 → 383,397 → 345,421 → 178,219 (`metricas/fase1_embudo_previo.csv`). Lote: 50/50 descargados y leídos (171 MB; mediana 1.26 MB); fracción de caras triangulares al importar = 1.000; 3 GLB contienen además primitivas no triangulares (líneas/puntos); una sola componente: 8/50; cerradas y manifold: 9/50; proxy de quads > 0.8: 18/50; pasan componente + proxy + caras: 2/50 (`metricas/fase1_lote50_resumen.json`, `metricas/fase1_lote50.csv`)
- **Fallos y exclusiones:** 0 fallos de descarga o lectura; ninguna exclusión aplicada todavía
- **Duración:** ≈ 2 min
- **Operador:** Claude Code (sesión)

### [2026-10-06 15:57-06:00] Fase 1: Reubicación de reportes (E-002)
- **Acción:** `git mv` de `analisis/reporte_datos.md` y `analisis/fase0_reporte.md` a `reportes/`
- **Unidades/tratamientos:** n/a
- **Equipo y calibración:** n/a
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** ⚠️ Cambio de estructura respecto al protocolo, por instrucción de Iván (`documentacion/enmiendas.md`, E-002). Las entradas anteriores que citan `analisis/reporte_datos.md` o `analisis/fase0_reporte.md` se refieren a estos mismos archivos, ahora en `reportes/`. En `fase0_reporte.md` solo cambiaron las rutas de las 3 figuras (`../analisis/figuras/`), por lo que su hash difiere del inventariado antes.
- **Resultados crudos:** `reportes/reporte_datos.md`, `reportes/fase0_reporte.md`
- **Fallos y exclusiones:** ninguno
- **Duración:** n/a
- **Operador:** Iván (decisión) / Claude Code

### [2026-10-06 16:02-06:00] Fase 0 (C0): Sesgo de la E95 media por N
- **Acción:** `python scripts/fase0_sesgo_n.py`
- **Unidades/tratamientos:** 3 mallas × 4 N (medias de 10 semillas ya medidas en la Fase 0)
- **Equipo y calibración:** n/a (cálculo sobre `metricas/fase0_repetibilidad_resumen.csv`)
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Sin mediciones nuevas. Referencia dada por Iván: 10k → toro ≈ +1.05 %, esfera ≈ +0.48 %, blob ≈ +0.42 %; 100k < 0.25 %. Valores obtenidos: 10k → toro +1.046 %, esfera +0.481 %, blob +0.424 %; 100k → +0.172 %, +0.090 %, +0.229 %. Adenda fechada a E-001 en `documentacion/enmiendas.md` (el texto original de E-001 no se modificó).
- **Resultados crudos:** `metricas/fase0_sesgo_n.csv`
- **Fallos y exclusiones:** ninguno
- **Duración:** < 1 s
- **Operador:** Claude Code (sesión)

### [2026-10-06 16:03-06:00] Fase 1 (C1, C4): Embudo previo v2
- **Acción:** `python scripts/fase1_embudo_v2.py` con el bloque `filtros_anotacion_v2` de `config/fase1.yaml`
- **Unidades/tratamientos:** 789,195 objetos anotados
- **Equipo y calibración:** n/a
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** ⚠️ Enmienda E-003: se excluye `style == "scanned"` después de `sin is_transparent`. C4: el filtro de calidad sigue en `score >= 2`; la columna `n_si_score_3` es solo informativa. Los archivos v1 (`metricas/fase1_embudo_previo.csv`, `grupos/candidatos_anotacion.csv.gz`) no se modificaron (hashes verificados). Las filas anteriores al filtro de estilo coinciden con el v1.
- **Resultados crudos:** 155,549 candidatos (v1: 178,219); con `score == 3` serían 110,478. Estilos de los candidatos v2: realistic 130,472; anime 13,553; other 8,242; cartoon 1,999; arcade 718; sci-fi 565 → `metricas/fase1_embudo_previo_v2.csv`, `grupos/candidatos_anotacion_v2.csv.gz`
- **Fallos y exclusiones:** ninguno
- **Duración:** ≈ 20 s
- **Operador:** Claude Code (sesión)

### [2026-10-06 16:05-06:00] Fase 1 (C2): Componente principal y sensibilidad del umbral de área
- **Acción:** `python scripts/fase1_sensibilidad_componentes.py` (`config/fase1.yaml`, bloque `componente_principal`; log: `ejecuciones/fase1_sensibilidad_log.txt`); `pytest -q` (21 pruebas pasan)
- **Unidades/tratamientos:** las 50 mallas del lote 1 (43 no scanned + 7 scanned); umbrales de área 0.60, 0.75, 0.90
- **Equipo y calibración:** CPU; pymeshlab 2025.7.post1 (reparación), Blender 5.2.0 LTS (proxy, umbrales por defecto 40°/40°), métricas v1.0 con N = 100,000
- **Condiciones:** sin descargas nuevas
- **Procedimiento y desviaciones:** Flujo por malla: GLB → fusión de vértices (tolerancia 1e-6 × diagonal) → quitar caras degeneradas y duplicadas → componente de mayor área → reparación (aristas no manifold: quitar caras; vértices no manifold: separar sin desplazar, repetido hasta converger; conservar el fragmento mayor) → verificación de forma con E95 ≤ 1e-4. ⚠️ Dos correcciones durante la corrida, antes de registrar resultados: (1) la separación de vértices no manifold de pymeshlab no converge en una pasada, se repite hasta 10 veces; (2) las caras duplicadas inflaban el área de su componente, así que la limpieza de duplicadas/degeneradas se movió antes de medir áreas. La tabla registrada es la de la versión final. ⚠️ El proxy se recalculó sobre la componente principal y difiere del medido en el lote v1 (malla completa). ⚠️ 'Caras entre 1k y 30k' admite dos lecturas con mallas trianguladas: triángulos de la componente principal, o caras poligonales tras tris-to-quads; la tabla reporta ambas (pendiente de decisión). ⚠️ El proxy > 0.8 de la tabla es provisional (E-005 no calibrada).
- **Resultados crudos:** Área relativa de la principal (50): mín 0.012, q25 0.382, mediana 0.617, q75 0.952, máx 1.000; no scanned (43): mediana 0.521. Mallas con alguna reparación: 25/50; reparación aceptada: 44/50; rechazadas por 'la reparación cambia la forma': 6. Reparaciones (suma / mallas afectadas): degeneradas 89/6, duplicadas 9582/16, caras por arista no manifold 1518/13, vértices separados 399/15, fragmentos descartados 108/13 → `metricas/fase1_lote50_v2.csv`, `metricas/fase1_sensibilidad_componentes.csv`
- **Fallos y exclusiones:** 0 errores de lectura. Ninguna exclusión definitiva (umbral sin fijar)
- **Duración:** ≈ 1 min
- **Operador:** Claude Code (sesión)

### [2026-10-06 16:58-06:00] Fase 1 (C3): Calibración del proxy de quads
- **Acción:** Blender: `src/blender/generar_quads_sinteticos.py` (grupo P); `python scripts/fase1_calibracion_proxy.py` con `config/fase1_proxy.yaml` (log: `ejecuciones/fase1_proxy/log.txt`); `pytest -q` (25 pruebas pasan)
- **Unidades/tratamientos:** P: 20 mallas quad sintéticas (semilla 11; bases cubo/cilindro/toro/esfera UV/cono, 0–6 extrusiones, Catmull-Clark 1–3, deformaciones aleatorias), trianguladas por ida y vuelta GLB. N1: 20 objetos `scanned` (7 del lote 1 + 13 nuevos, semilla 3). N2: las 20 formas de P remalladas con `remesh_sizing` (h uniforme, 5 iteraciones) al mismo número de triángulos ±5 %. Factor secundario: 3 configuraciones angulares (40°/40° primaria, 25°/25°, 60°/60°). 60 mallas × 3 configuraciones = 180 mediciones
- **Equipo y calibración:** CPU; Blender 5.2.0 LTS; remesh_sizing 1.0 (CGAL 6.2.1); métricas v1.0 (N = 100,000)
- **Condiciones:** 13 GLB descargados (los únicos nuevos)
- **Procedimiento y desviaciones:** ⚠️ Por instrucción de Iván (2026-10-06) el grupo P se formó solo con mallas sintéticas (P2); `referencias/control_quads/` está vacía y P1 queda para una revisión posterior con otro dataset. ⚠️ La generación de P2 se ejecutó SIN `--factory-startup` y Blender cargó complementos del usuario (daz, mhx, auto-rig), que escribieron errores en `ejecuciones/fase1_proxy/p2_blender.log`; las 20 mallas se generaron (100 % quads en origen, `derivados/fase1/proxy/P2/manifiesto.json`). La medición del proxy sí usó `--factory-startup`. ⚠️ La primera ejecución del script terminó con un error al armar el resumen (columna `error` inexistente porque no hubo errores); las mediciones ya estaban guardadas en el CSV y solo se repitió el análisis (`... analizar`). ⚠️ A N1 no se le aplicó filtro de tamaño: en 6 de 20 la componente principal tiene menos de 1,000 triángulos (mínimo 2) y en 1 la reparación no fue aceptada; se midieron igual. ⚠️ `style == scanned` es una etiqueta predicha por el clasificador de Objaverse++, no verificada.
- **Resultados crudos:** Config. primaria (40°/40°): proxy medio P 0.768, N1 0.601, N2 0.731; AUC P vs N1 0.696, P vs N2 0.593, P vs N1∪N2 0.644; umbral de Youden 0.789 → sensibilidad 0.600, especificidad 0.725. Criterio prefijado (AUC ≥ 0.90 y especificidad ≥ 0.85): NO se cumple en ninguna de las 3 configuraciones. N2: error de caras máx. 4.7 %, E95 vs P máx. 0.0051, 20/20 manifold → `metricas/fase1_calibracion_proxy.csv`, `metricas/fase1_calibracion_proxy_resumen.json`, `analisis/figuras/fase1_proxy_distribuciones.png`, `analisis/figuras/fase1_proxy_roc.png`
- **Fallos y exclusiones:** 0 fallos de descarga, lectura, remallado o medición; 0 exclusiones. Criterio de aceptación del proxy no cumplido → parada (no se propuso otro proxy)
- **Duración:** ≈ 3 min
- **Operador:** Claude Code (sesión)

### [2026-10-08 15:20-06:00] Fase 1 (E-006): Búsqueda de datasets y lote piloto de fuentes con quads conservados
- **Acción:** Búsqueda web (2026-10-06); `python scripts/fase1_fuentes_descarga.py`; `python scripts/fase1_fuentes_analisis.py`; `python scripts/fase1_polyhaven_por_objeto.py` con `config/fase1_fuentes_quads.yaml`; `pytest -q` (27 pruebas pasan)
- **Unidades/tratamientos:** Poly Haven: 521 modelos listados por la API, 509 descargados. Human Base Meshes v1.4.1: 1 `.blend`, 382 objetos de malla. Objaverse-XL/GitHub: 50 archivos muestreados (semilla 4) de 286,180 (`.obj`/`.fbx` con licencia permisiva), 47 descargados
- **Equipo y calibración:** CPU; Blender 5.2.0 LTS con `--factory-startup --disable-autoexec`; pymeshlab; métricas v1.0 (N = 100,000)
- **Condiciones:** descargas: Poly Haven 124 s (primera pasada, la mayoría) + repetición; Objaverse-XL 8 s para 47 archivos
- **Procedimiento y desviaciones:** Las mallas se leen SIN triangular (Blender exporta OBJ poligonal, sin aplicar modificadores) y el filtro de quads se calcula sobre las caras reales de la componente principal. ⚠️ Cambio de fuente respecto al protocolo (enmienda E-006, propuesta). ⚠️ Poly Haven ocupa 1.06 GB, más de lo estimado (< 1 GB en total). ⚠️ 12 modelos de Poly Haven (rocas y árboles) superan el tope de 60 MB y no se descargaron. ⚠️ La primera URL de Human Base Meshes (blender.org/download/demo/…) devolvió una página HTML; se guardó como `ejecuciones/hbm_descarga_fallida.html` y se usó `download.blender.org`. ⚠️ En Objaverse-XL los archivos se bajan de `raw.githubusercontent.com` en el commit anotado (no se clonan repositorios); 3 de 50 dieron HTTP 404; los 47 restantes coinciden con el SHA-256 de las anotaciones. ⚠️ Objaverse-XL/GitHub no tiene las anotaciones de Objaverse++ (calidad, escena, multiobjeto, transparencia) y sus licencias son del repositorio (lote: MIT 41, Apache-2.0 5, BSD-3 2, CC0 2). ⚠️ No se abrieron `.blend` de GitHub. ⚠️ En el lote de Objaverse-XL hay archivos casi idénticos (5 con 167–170 caras y la misma proporción de quads). ⚠️ `umbral_area_principal` = 0.75 sigue tentativo. ⚠️ Muchas mallas de Poly Haven y Human Base Meshes tienen modificadores (p. ej. subdivisión/multirresolución) que no se aplicaron: se mide la malla base.
- **Resultados crudos:** Pasan todos los filtros: Poly Haven 71/509; Human Base Meshes 11/382; Objaverse-XL/GitHub 3/47 (IC95 Wilson 2.2–17.2 %). Variante informativa, Poly Haven por objeto: 211/2640 objetos de 117 activos → `metricas/fase1_fuentes_quads.csv`, `metricas/fase1_fuentes_quads_resumen.json`, `metricas/fase1_polyhaven_por_objeto.csv`, `grupos/fuentes_quads_manifiesto.csv` (hashes, licencias, autores)
- **Fallos y exclusiones:** Descarga: 12 de Poly Haven por tamaño, 3 de Objaverse-XL por 404. Lectura: 1 archivo de Objaverse-XL sin mallas; 18 objetos de Poly Haven con error en la variante por objeto. Ninguna exclusión definitiva todavía
- **Duración:** ≈ 25 min (descarga + análisis)
- **Operador:** Claude Code (sesión)

### [2026-10-08 20:13-06:00] Fase 1: Conjunto de piezas con quads (E-006 aprobada, E-007)
- **Acción:** `python scripts/fase1_piezas.py` (`config/fase1_fuentes_quads.yaml`, bloque `piezas`; log `ejecuciones/fase1_piezas_log.txt`); `pytest -q` (30 pruebas pasan)
- **Unidades/tratamientos:** 3,750 archivos: Poly Haven 509, Human Base Meshes 382 objetos, Objaverse-XL/GitHub 2,865 descargados de 3,000 intentados. 852,668 componentes conexas
- **Equipo y calibración:** CPU (12 procesos); Blender 5.2.0 LTS para FBX→OBJ (8 procesos); pymeshlab; métricas v1.0
- **Condiciones:** 2.30 GB descargados de Objaverse-XL
- **Procedimiento y desviaciones:** ⚠️ E-007: la unidad pasa a ser la pieza (componente conexa); sustituye a E-004. ⚠️ E-006 aprobada 'para pruebas' por Iván (2026-10-08): licencias permisivas de GitHub y sin anotaciones de Objaverse++. ⚠️ Solo se aceptan piezas ya manifold (sin reparación), más estricto que el protocolo. ⚠️ Los `.obj` de Objaverse-XL se leen directamente; los `.fbx` pasan por Blender. ⚠️ Archivos repetidos byte a byte dentro de la descarga se procesan una sola vez. ⚠️ Poly Haven se procesó desde el OBJ por activo ya importado (todas sus mallas unidas y luego separadas por conectividad); modificadores sin aplicar. ⚠️ La descarga se detuvo tras la primera tanda de 3,000 (meta de 500 piezas superada), por lo que el tope de 25,000 no se alcanzó.
- **Resultados crudos:** 2,434 piezas con caras en rango; 862 aceptadas (Poly Haven 405, HBM 13, Objaverse-XL 444); rechazos: proporción de quads 1397, no manifold 175 → `grupos/piezas.csv`, `metricas/fase1_piezas_archivos.csv`, `grupos/xl_descargas.csv`
- **Fallos y exclusiones:** Descarga de Objaverse-XL: {'ok': 2818, 'fallo: HTTP 404': 130, 'ya presente': 47, 'fallo: supera 50 MB': 5}. Lectura: 6 archivos con error. Piezas fuera de rango de caras: 850,234 (no se listan individualmente)
- **Duración:** 179 s
- **Operador:** Claude Code (sesión)

### [2026-10-08 20:14-06:00] Fase 1: Mallas densas, grupos y particiones
- **Acción:** `python scripts/fase1_densa.py` (prueba con 16 y luego completo; log `ejecuciones/fase1_densa_log.txt`); `python scripts/fase1_grupos_particiones.py` con `config/fase1_densa.yaml`
- **Unidades/tratamientos:** 862 piezas aceptadas → 569 usables → 126 grupos → train/val/test_proxy
- **Equipo y calibración:** Blender 5.2.0 LTS (8 procesos, `--factory-startup`); métricas v1.0, N = 100,000, semilla 0
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Por pieza: normalizar (caja centrada, diagonal 1) → Catmull-Clark ×2 → remallado por vóxeles con ajuste del tamaño de vóxel hasta 100k–200k triángulos (objetivo 150k) → triangular → E95 contra la malla del artista. ⚠️ Umbrales fijados por Claude Code en YAML antes de correr: E95 densa-artista ≤ 0.02 y densa de una sola componente. ⚠️ Antes de calcular grupos se cambiaron en YAML `descriptor_muestras` (20,000 → 1,000,000) y `umbral_casi_duplicado` (0.02 → 0.03) por el ruido de muestreo del histograma D2; ningún resultado se había calculado con los valores anteriores. ⚠️ El agrupamiento por autor encadena a los autores de Poly Haven en un grupo de 229 piezas, asignado a train. ⚠️ La Catmull-Clark redondea aristas vivas: la malla densa es la superficie subdividida, no la malla del artista. ⚠️ El script que anexa estas entradas falló a la mitad en su primera ejecución (error al tabular exclusiones): la entrada de bitácora anterior y la línea de commit ya estaban anexadas; el resto se anexó en una segunda ejecución y `reportes/fase1_reporte.md` se regeneró completo.
- **Resultados crudos:** Usables 569/862; E95 densa-artista de las usables: mediana 0.0011, máx. 0.0157; particiones 397/86/86 piezas en 86/20/20 grupos; no-fuga verificada (0 grupos repartidos) → `grupos/piezas_densas.csv`, `grupos/identidad.csv`, `particiones/*.csv`, `metricas/fase1_particiones_resumen.json`
- **Fallos y exclusiones:** Exclusiones: {'la densa no tiene una sola componente': 259, 'E95 densa-artista sobre el umbral': 31, 'triángulos fuera de rango': 3}. De las 293 excluidas, 257 son piezas abiertas (con aristas de borde)
- **Duración:** 134 s (densas) + ≈ 1 min (grupos)
- **Operador:** Claude Code (sesión)

### [2026-10-08 20:14-06:00] Fase 1 (C6): Repetibilidad de E95 con mallas reales
- **Acción:** `python scripts/fase1_repetibilidad_reales.py`
- **Unidades/tratamientos:** 3 piezas de train (la de mayor fracción de aristas vivas de cada fuente) × N ∈ {10k, 100k, 500k} × 10 semillas = 90 mediciones
- **Equipo y calibración:** CPU; métricas v1.0; pymeshlab (QEM)
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** ⚠️ La selección pedida en C6 ('estilos distintos, partes delgadas o aristas vivas') se operacionalizó como: una pieza por fuente, la de mayor fracción de aristas con diedro > 60° en la malla del artista. ⚠️ C5 (segundo lote de 50 de Objaverse++) no se ejecutó: quedó sin objeto al cambiar de fuente (E-006).
- **Resultados crudos:** CV de E95 con N = 100,000: 0.311 %, 0.309 %, 0.628 % (máx. 0.628 %); con N = 10,000: máx. 1.106 %. Sesgo con 100k respecto a 500k: máx. abs. 0.077 % → `metricas/fase1_repetibilidad_reales_resumen.csv`
- **Fallos y exclusiones:** ninguno; el CV con N = 100,000 no supera 1 % en ninguna malla
- **Duración:** ≈ 30 s
- **Operador:** Claude Code (sesión)

### [2026-10-08 21:45-06:00] Fase 2 (exploración E-008): Remallador en quads guiado por campo de tamaño (Gmsh)
- **Acción:** `src/piloto/remallado_quads.py`; pruebas en `ejecuciones/explora_quads/` (`prueba_esfera.py`, `prueba_reales.py`, `variantes.py`), cada corrida en un proceso con límite de tiempo
- **Unidades/tratamientos:** Esfera de prueba con gradiente de tamaño; 8 piezas de train (3 Poly Haven, 3 Objaverse-XL, 2 HBM; semilla 5) × 2 campos (uniforme y gradiente 1:3) con presupuesto 5,000; entrada: malla densa decimada con QEM a 40,000 triángulos
- **Equipo y calibración:** CPU, 1 hilo; gmsh (pip); Frontal-Delaunay para quads (Mesh.Algorithm 8) + recombinación Blossom full-quad (3); campo de tamaño por vértice como PostView de fondo
- **Condiciones:** exploración; no forma parte del diseño
- **Procedimiento y desviaciones:** ⚠️ Cambio de alcance pedido por Iván (2026-10-08): 'Vámonos directo con los quads'. El protocolo usa `remesh_sizing` (triángulos); esto es una exploración de factibilidad, sin enmienda adoptada todavía. ⚠️ Con `General.NumThreads` > 1 el mallado 1D de Gmsh se queda colgado (dos corridas de 10 min perdidas); se usa 1 hilo. ⚠️ El presupuesto se fijó con h = √(área/presupuesto) sin calibrar (sin bisección). ⚠️ El algoritmo quasi-estructurado de Gmsh (11) no siguió el gradiente en la esfera (aristas 0.046 vs 0.058 para h de 0.04 a 0.20). ⚠️ La prueba de variantes sobre las 4 piezas fallidas se interrumpió a la mitad por tiempo (6 de 16 corridas).
- **Resultados crudos:** Esfera: 1,780 quads, 0 triángulos, mediana de arista 0.054 (zona fina) y 0.196 (zona gruesa), 0.3 s. Piezas reales: 4 de 8 remalladas con ambos campos (8 de 16 corridas): proporción de quads 0.991–1.000; 1 componente, 0 aristas no manifold, 0 de borde en las 8; E95 vs densa 0.0008–0.0103; error de presupuesto -10 % a 86 %; razón de arista zona gruesa/fina con gradiente 1.87–2.00; 0.9–4.4 s → `metricas/explora_quads_gmsh.csv`, `metricas/explora_quads_gmsh_variantes.csv`
- **Fallos y exclusiones:** 4 de 8 piezas fallan con la configuración base: 3 por 'Wrong topology of boundary mesh for parametrization' y 1 por '1D mesh cannot be divided by 2'. En las variantes probadas (ángulo 180°, recombinación 1) dos de ellas producen malla, con 1–2 aristas no manifold, triángulos residuales y 10–22 s
- **Duración:** ≈ 45 min, incluidos ≈ 20 min de corridas colgadas
- **Operador:** Claude Code (sesión)

### [2026-10-08 21:47-06:00] Fase 0–1: Balance de éxitos y problemas
- **Acción:** Redacción de `resultados/exitos_y_problemas.md` a partir de este reporte de datos
- **Unidades/tratamientos:** n/a
- **Equipo y calibración:** n/a
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Pedido por Iván (2026-10-08). ⚠️ Carpeta nueva `resultados/`, no prevista en el protocolo ni en E-002. Documento de síntesis: no contiene mediciones nuevas; cada cifra cita su archivo fuente.
- **Resultados crudos:** `resultados/exitos_y_problemas.md`
- **Fallos y exclusiones:** ninguno
- **Duración:** n/a
- **Operador:** Claude Code (sesión)

### [2026-10-08 21:58-06:00] Fase 2 (exploración E-008): QuadriFlow modificado con escala por vértice
- **Acción:** `git clone` de QuadriFlow en `terceros/quadriflow`; parche `terceros/quadriflow_piloto.patch`; `cmake` (ver `terceros/LEEME.md`); `piloto.remallado_quads.remallar_quads_quadriflow`; pruebas `ejecuciones/explora_quads/qf_esfera.py` y `qf_reales.py`
- **Unidades/tratamientos:** Esfera con 4 modos; las mismas 8 piezas de train de la exploración con Gmsh × 3 modos (original, escala 1, gradiente 0.5–1.5 a lo largo del eje más largo), presupuesto 5,000; entrada: malla densa decimada a 40,000 triángulos
- **Equipo y calibración:** CPU, 1 hilo por corrida; QuadriFlow 810b7a0 modificado; métricas v1.0 (N = 100,000)
- **Condiciones:** exploración; no forma parte del diseño
- **Procedimiento y desviaciones:** Pedido por Iván (2026-10-08): 'Probemos con modificar quadriflow'. Cambios: opción `-scale <archivo>` (multiplicador por vértice); la escala dada se asigna isotrópica a `mS` en `optimize_scale` y se omite la estimación por curvatura; la jerarquía se inicializa con escala; `ComputeIndexMap` se llama con escala; la malla de trabajo se subdivide según la escala mínima; se corrigió la interpolación de la escala al subdividir. ⚠️ Código de terceros modificado (licencia MIT). ⚠️ Dos iteraciones sin efecto antes de la versión final: con la escala solo en el campo de posiciones la razón de aristas en la esfera fue 1.14–1.25; al activarla en `ComputeIndexMap` subió a 1.68–2.0. ⚠️ `terceros/quadriflow/` no se versiona (clon); se versionan el parche y las instrucciones. ⚠️ Presupuesto sin calibrar.
- **Resultados crudos:** Esfera (2,000 caras pedidas): original y escala 1 idénticos (2,118 quads, arista 0.076/0.077); gradiente 0.5–1.5 → 0.059/0.099; gradiente 0.4–2.0 → 0.056/0.112; 99.4–99.7 % de vértices de valencia 4. Piezas reales: 24/24 corridas terminan; 100 % quads; 1 componente y 0 aristas no manifold en las 24; E95 vs densa 0.0001–0.0050; vértices regulares 96.9–99.9 %; original y escala 1 coinciden en las 8 piezas; razón de arista gruesa/fina con gradiente: 2.41, 1.64, 0.69, 2.19, 1.57, 1.96, 1.88, 2.23; error de presupuesto sin mapa -12 a 35 %, con gradiente -37 a 73 %; tiempo 1.3–12.2 s → `metricas/explora_quads_quadriflow.csv`
- **Fallos y exclusiones:** 0 fallos de ejecución. En 1 de 8 piezas (`ph_wine_bottles_01__p0017`) la razón de aristas con gradiente fue 0.69 (0.77 sin mapa)
- **Duración:** ≈ 40 min
- **Operador:** Claude Code (sesión)

### [2026-10-08 22:56-06:00] Fase 2: Mallas del grafo, etiquetas ORÁCULO, mapas UNI/CURV y umbrales del verificador
- **Acción:** `python scripts/fase2_etiquetas.py` con `config/fase2.yaml` (log `ejecuciones/fase2_etiquetas_log.txt`); `pytest -q` (39 pruebas pasan)
- **Unidades/tratamientos:** 569 piezas usables → 561 con grafo válido
- **Equipo y calibración:** CPU (12 procesos); pymeshlab (QEM), potpourri3d 1.4.0 (laplaciano cotangente y áreas), libigl (proyección)
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** ⚠️ E-008 adoptada: el remallado es en quads. ⚠️ La conversión a tamaño cambia respecto al protocolo: en vez de h ∝ 1/√densidad con bisección sobre la escala, se pasa a QuadriFlow un multiplicador s = √(densidad uniforme / densidad) acotado a [0.25, 4] y se ajusta el número de caras pedido. ⚠️ Los umbrales del verificador se derivaron solo de los mapas ORÁCULO de train (percentil 99.5 × 1.25) y quedaron fijos en `config/fase2_verificador.yaml`. ⚠️ En 2 piezas de train el suavizado dejó valores casi nulos (log mínimo ≈ −37): el laplaciano cotangente no garantiza positividad; se recortan a 1e-12 y el verificador las rechaza. Por esos atípicos el umbral de salto entre vecinos quedó en 5.75 (permisivo). ⚠️ Las estadísticas de etiquetas se calcularon también para test_proxy (descriptivas; no se usaron para fijar nada).
- **Resultados crudos:** Umbrales: log_min -5.226, log_max 4.841, salto_max 5.747. Aceptación en train: UNI 390/390, CURV 389/390, ORÁCULO 388/390; en val y test_proxy 100 % → `metricas/fase2_grafos.csv`, `metricas/fase2_verificador.csv`, `metricas/fase2_etiquetas_estadisticas.csv`, `derivados/grafos/*.npz`
- **Fallos y exclusiones:** 8 piezas excluidas por malla del grafo no válida tras QEM ({'train': 7, 'val': 1})
- **Duración:** 84 s
- **Operador:** Claude Code (sesión)

### [2026-10-08 22:56-06:00] Fase 2: Calibración del presupuesto y seguimiento del mapa en val
- **Acción:** `python scripts/fase2_calibracion_val.py` (prueba con 4 piezas y luego completo; log `ejecuciones/fase2_calibracion_val_log.txt`); contrastes y `python scripts/fase2_renders.py`
- **Unidades/tratamientos:** 85 piezas de val (19 grupos) × mapa {UNI, CURV, ORÁCULO} × presupuesto {2,000, 5,000, 10,000} = 765 corridas, orden aleatorizado (semilla 20261008)
- **Equipo y calibración:** CPU, 12 procesos en paralelo; QuadriFlow modificado; métricas v1.0 (N = 100,000, semilla 0)
- **Condiciones:** 12 procesos simultáneos: los tiempos por corrida incluyen esa contención
- **Procedimiento y desviaciones:** Calibración: pedido ← pedido × presupuesto / caras obtenidas, hasta ±5 % o 6 iteraciones; se conserva el intento de menor error. ⚠️ Solo val; test_proxy no se tocó. ⚠️ Estos contrastes de E95 en val no estaban en el protocolo: se añadieron para medir, antes de entrenar, cuánto del mapa se traduce en densidad real y cómo se ordenan los mapas (recomendación aprobada por Iván). ⚠️ `segundos` suma todas las iteraciones de la calibración. ⚠️ El script que anexa estas entradas falló dos veces antes de escribir nada (errores de tipos al tabular); no quedó ninguna entrada parcial.
- **Resultados crudos:** Dentro de tolerancia: UNI 92–95 %, CURV 73–83 %, ORÁCULO 81–85 %. 100 % quads en todas; vértices regulares (mediana) 97.9–99.6 %. Seguimiento del mapa: Spearman mediana 0.79–0.82, pendiente log-log 0.69–0.78. E95 mediana (2k/5k/10k): UNI 0.0031/0.0014/0.0007; CURV 0.0020/0.0009/0.0004; ORÁCULO 0.0032/0.0014/0.0007. Cociente de E95 ORÁCULO/CURV, mediana por grupo: 1.27/1.23/1.45 (p = 0.014/0.049/< 0.001); CURV/UNI: 0.75/0.68/0.73 → `metricas/fase2_calibracion_val_resumen.csv`, `metricas/fase2_val_contrastes_e95.csv`, `analisis/figuras/fase2_mapas_y_quads.png`
- **Fallos y exclusiones:** 2 fallos de 765 (1 de QuadriFlow, código −6 en 'Solve index map'; 1 excepción al medir: 'Probabilities contain NaN'). 46 mallas no válidas de 763: {'más de una componente': 34, 'aristas no manifold': 8, 'caras degeneradas': 28}. En los renders, 2 de las 5 piezas (cáscaras delgadas) muestran bordes rasgados o caras estiradas con ORÁCULO
- **Duración:** 2,645 s (44 min)
- **Operador:** Claude Code (sesión)

### [2026-10-09 02:30-06:00] Fase 3: Medición de velocidad y elección del dispositivo
- **Acción:** `python ejecuciones/fase3_velocidad.py` y medición complementaria en CPU
- **Unidades/tratamientos:** 4 arquitecturas × {MPS, CPU 12 hilos, CPU 4 hilos}, 1–2 épocas, lote 8 y 32
- **Equipo y calibración:** Apple M4 Max; PyTorch 2.14.1, PyG 2.8.0
- **Condiciones:** ⚠️ La primera medición coincidió con un render de Blender de Iván; se repitió a petición suya con el equipo libre (Blender abierto pero inactivo). Carga del sistema durante la segunda medición: 2.3–7.3
- **Procedimiento y desviaciones:** ⚠️ Iván pidió priorizar la GPU 'para hacer esto más rápido'. La medición mostró que la CPU es más rápida para las tres GNN, así que se entrenó en CPU; las 4 arquitecturas usan el mismo dispositivo para que el tiempo sea comparable. Decisión de Claude Code, informada a Iván antes de lanzar.
- **Resultados crudos:** s/época (lote 8): MPS → MLP 1.1, GCN 18.7, SAGE 11.5, GAT 23.4; CPU 12 hilos → MLP 2.6, GCN 7.7, SAGE 6.9, GAT 15.7; CPU 4 hilos → GCN 9.5, SAGE 8.1. Primera medición (con render): GCN 18.6, SAGE 12.3, GAT 25.1 en MPS → `metricas/fase3_velocidad.csv`
- **Fallos y exclusiones:** ninguno
- **Duración:** ≈ 10 min
- **Operador:** Claude Code (sesión)

### [2026-10-09 02:30-06:00] Fase 3: Entrenamiento de la Etapa A
- **Acción:** `python scripts/fase3_dataset.py`; `python scripts/fase3_entrenar.py` con `config/fase3.yaml` (log `ejecuciones/fase3_log.txt`; registro `ejecuciones/fase3/corridas.jsonl`); `python scripts/fase3_analisis.py`
- **Unidades/tratamientos:** Búsqueda: 4 arquitecturas × lr {0.001, 0.003} × ancho {64, 128} = 16 corridas de 40 épocas. Final: 4 arquitecturas × 5 semillas = 20 corridas de 80 épocas, orden de ejecución aleatorizado. Datos: 388 grafos de train, 85 de val
- **Equipo y calibración:** CPU, 4 hilos por corrida, 3 corridas simultáneas; Adam, lote de 8 grafos, 4 capas; GAT con 4 cabezas
- **Condiciones:** 3 corridas en paralelo: los tiempos incluyen esa contención. Carga registrada por corrida en `metricas/fase3_corridas.csv`
- **Procedimiento y desviaciones:** ⚠️ 2 grafos de train excluidos por etiqueta rechazada por el verificador (ph_drawer_cabinet__p0031, xl_a373168bda540eac__p0002). ⚠️ El presupuesto entra como característica (log) y se sortea por grafo en cada lote entre 2k/5k/10k; ρ y MAE se promedian sobre los 3 presupuestos. ⚠️ El punto de control de cada corrida es la época de mayor ρ en val, evaluada cada 5 épocas (igual para todas las arquitecturas). ⚠️ Las 4 arquitecturas eligieron el mismo ajuste (lr 0.003, ancho 128), que está en el borde de la rejilla. ⚠️ Curvatura como características: media con signo y gaussiana, recortadas al percentil 99 y comprimidas con asinh. ⚠️ La unidad del ANOVA es la corrida: la variación entre semillas mide el ruido de entrenamiento, no la variación entre piezas.
- **Resultados crudos:** ρ_val media (5 semillas): GAT 0.5816, SAGE 0.5687, GCN 0.5294, MLP 0.4163; CURV 0.5413. Mapas que pasan el verificador: 100 % en las 20 corridas. Tiempo máximo por corrida: 39.6 min. Congelado: final_GAT_s3 → `metricas/fase3_corridas.csv`, `metricas/fase3_estadistica.json`, `ejecuciones/congelado/`
- **Fallos y exclusiones:** 0 corridas fallidas de 36
- **Duración:** búsqueda ≈ 50 min; finales ≈ 145 min
- **Operador:** Claude Code (sesión)

### [2026-10-09 09:00-06:00] Fase 3 (ilustración): Imágenes de comparación para el reporte
- **Acción:** `python scripts/comparacion_reporte.py` (inferencia con `src/piloto/prediccion.py` y el modelo congelado; renders con `src/blender/render_mapa.py`)
- **Unidades/tratamientos:** 6 piezas de val elegidas al azar (semilla 7) entre las que tienen remallado UNI a 5,000 quads; por pieza: malla densa, QuadriFlow con densidad uniforme, mapa de la GNN y QuadriFlow con el mapa de la GNN
- **Equipo y calibración:** CPU; Blender 5.2.0 LTS (Workbench, malla de alambre con modificador Wireframe); métricas v1.0
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Pedido por Iván (2026-10-09) para el reporte; pidió priorizar las mallas de alambre y la resolución. ⚠️ Son piezas de VAL: test_proxy no se abrió. ⚠️ 'Remallador base' = QuadriFlow sin mapa (equivale al mapa UNI). ⚠️ Material ilustrativo: 6 piezas no son una muestra para inferir; las cifras de la Etapa B saldrán de la Fase 4. ⚠️ Primera versión descartada: la malla densa se veía negra y con picos (modificador Wireframe con desplazamiento uniforme sobre triángulos afilados); se rehízo con alambre más fino y sin desplazamiento uniforme.
- **Resultados crudos:** Paneles de 1,800 × 1,800 px; una figura por pieza de 5,400 × 1,935 px (3 mallas de alambre) y otra de 7,200 × 1,935 px con el mapa; figura conjunta de 3,600 × 7,848 px → `resultados/imagenes/`, `metricas/comparacion_reporte.csv`. La GNN no necesitó respaldo en ninguna de las 6
- **Fallos y exclusiones:** ninguno
- **Duración:** ≈ 5 min
- **Operador:** Claude Code (sesión)

### [2026-10-09 09:03-06:00] Fase 3 (ilustración): Imágenes de los cuatro remalladores
- **Acción:** `python scripts/comparacion_remalladores.py`
- **Unidades/tratamientos:** las mismas 6 piezas de val × {remesh_sizing (CGAL, triángulos), Gmsh (quads), QuadriFlow base, QuadriFlow + GNN}
- **Equipo y calibración:** CPU; remesh_sizing 1.0 (CGAL 6.2.1), gmsh (pip), QuadriFlow modificado; Blender 5.2.0 LTS; métricas v1.0
- **Condiciones:** Gmsh en un proceso aparte con límite de 240 s por pieza
- **Procedimiento y desviaciones:** Pedido por Iván (2026-10-09). Todos con tamaño uniforme salvo la columna de la GNN. ⚠️ Triángulos: 10,000 por pieza (mismo número de vértices que 5,000 quads), ajustado a ±5 %; no es el mismo número de caras que los quads. ⚠️ Gmsh sin calibrar el presupuesto (h = √(área/5,000)). ⚠️ Piezas de val; ilustrativo.
- **Resultados crudos:** Triángulos: 6/6 válidas, E95 0.0005–0.0036. Gmsh: 3/6 producen malla (E95 0.0022–0.0081, 99.9 % quads); 3/6 fallan (2 'Wrong topology of boundary mesh for parametrization', 1 '1D mesh cannot be divided by 2') → `metricas/comparacion_remalladores.csv`, `resultados/imagenes/remalladores_pieza_1..6.png` (9,000 × 1,950 px), `resultados/imagenes/remalladores_todas.png` (6,000 × 8,100 px)
- **Fallos y exclusiones:** 3 de 6 piezas con Gmsh (se muestran como panel de fallo)
- **Duración:** ≈ 3 min
- **Operador:** Claude Code (sesión)

### [2026-10-09 09:07-06:00] Fase 0–3: Carpeta reporte/ con el material para el reporte
- **Acción:** Copia de documentos, figuras, imágenes y tablas clave a `reporte/`; índice en `reporte/LEEME.md`
- **Unidades/tratamientos:** 9 documentos, 9 figuras, 20 figuras de comparación + 33 paneles, 34 tablas
- **Equipo y calibración:** n/a
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Pedido por Iván (2026-10-09). ⚠️ Son copias del estado en el commit `6ecafb2`; no se actualizan solas. En los documentos copiados solo se cambió la ruta de las figuras (`../analisis/figuras/` → `../figuras/`). La copia de este reporte de datos en `reporte/documentos/` no incluye esta entrada.
- **Resultados crudos:** `reporte/` (292 MB, casi todo imágenes)
- **Fallos y exclusiones:** ninguno
- **Duración:** n/a
- **Operador:** Claude Code (sesión)

### [2026-10-20 10:18-06:00] Fase 0–3: Unión de reporte/ en reportes/
- **Acción:** `git rm` de 9 copias .md duplicadas; `git mv` de `reporte/{figuras,imagenes,tablas,LEEME.md}` a `reportes/`; `mv` de los entregables sin versionar de `reporte/documentos/` a `reportes/documentos/`; `reporte/` eliminada; índice reescrito en `reportes/LEEME.md`
- **Unidades/tratamientos:** n/a
- **Equipo y calibración:** n/a
- **Condiciones:** n/a
- **Procedimiento y desviaciones:** Pedido por Iván (2026-10-20): había dos carpetas de reportes duplicadas. Se conservó `reportes/` porque es donde el código escribe (`src/piloto/reporte.py`) y la que fija la enmienda E-002. ⚠️ Se eliminaron las copias de `reporte/documentos/` de fase0–3_reporte.md, reporte_datos.md (versión anterior, sin las 2 últimas adiciones), enmiendas.md, diccionario_datos.md, protocolo_original.md y exitos_y_problemas.md: las primeras eran idénticas a los originales salvo la ruta de las figuras y las otras siguen en `documentacion/` y `resultados/`. Siguen en el historial de git (commit 52fdff2). ⚠️ Los entregables de Iván (docx, pdf, pptx, LaTeX) se movieron sin modificar y ahora se versionan. ⚠️ `remallado_hibrido/reporte/` es de otro proyecto y no se tocó. ⚠️ Las entradas anteriores que citan `reporte/` se refieren a lo que ahora está en `reportes/`.
- **Resultados crudos:** `reportes/` única: 5 reportes .md, `LEEME.md`, `documentos/`, `figuras/`, `imagenes/`, `tablas/`
- **Fallos y exclusiones:** ninguno
- **Duración:** n/a
- **Operador:** Iván (decisión) / Claude Code

### [2026-11-12 18:57-06:00] Fase 2 (aclaración): Respuesta a preguntas de revisión sobre la calibración en val
- **Acción:** Verificación sobre `metricas/fase2_calibracion_val.csv`, `metricas/fase2_grafos.csv` y `grupos/identidad.csv`; análisis de sensibilidad excluyendo mallas no válidas
- **Unidades/tratamientos:** val: 86 piezas en 20 grupos según la partición; 85 piezas en 19 grupos en Fase 2 y Fase 3
- **Equipo y calibración:** n/a (cálculo sobre resultados existentes)
- **Condiciones:** solo val; test_proxy sigue sin abrirse
- **Procedimiento y desviaciones:** Aclaraciones a la entrada '[Fase 2] Calibración del presupuesto y seguimiento del mapa en val': (1) las 765 corridas son 85 × 3 × 3: la pieza de val `xl_d4442aecf262f890__p0000` se excluyó al construir el grafo (malla del grafo no válida tras QEM; ver `metricas/fase2_grafos.csv`) y era la única de su grupo, por eso los grupos de val pasan de 20 a 19. (2) ⚠️ Las 46 mallas no válidas (más de una componente, aristas no manifold o caras degeneradas) SÍ entraron al cálculo de E95, de las medianas y de los contrastes; la entrada original no lo decía. Se añade un análisis de sensibilidad que las excluye (post hoc, en val). (3) Los contrastes de E95 entre mapas usan Wilcoxon de rangos con signo (bilateral) sobre la mediana del log-cociente de E95 por grupo de identidad; la comparación GNN–CURV de la Fase 3 usa Wilcoxon sobre la diferencia media de ρ por grupo. Los 19 grupos son los mismos en las dos fases. Ninguna de las dos pruebas estaba prescrita por el protocolo (que fija ANOVA + Tukey en la Fase 3 y Friedman + Holm en la Fase 4); se añadieron para respetar el grupo como unidad independiente. (4) Los valores p mostrados como 0.0000 en la tabla original son < 0.0001.
- **Resultados crudos:** Excluyendo las no válidas: E95 mediana CURV 0.00195/0.00087/0.00043, ORÁCULO 0.00291/0.00141/0.00067, UNI 0.00308/0.00130/0.00066 (2k/5k/10k). Cociente ORÁCULO/CURV por grupo 1.33/1.24/1.45 con p = 0.074/0.021/0.0001 (16, 18 y 16 grupos); CURV/UNI 0.78/0.68/0.73, p ≤ 0.008. La dirección de todos los contrastes no cambia; ORÁCULO vs CURV a 2,000 quads deja de ser significativo al 5 % → `metricas/fase2_val_contrastes_e95_sensibilidad.csv`
- **Fallos y exclusiones:** ninguno
- **Duración:** n/a
- **Operador:** Claude Code (a pedido de Iván)

### [2026-11-24 16:49-06:00] Fase 2 (aclaración): Corrección de Holm, tabla descriptiva de E95 y figura de la pieza mediana en val
- **Acción:** `python scripts/fase2_contrastes_holm.py`; `python scripts/fase2_render_mediana.py` (Blender sin interfaz, `src/blender/render_tripanel.py`; log `ejecuciones/fase2_render_mediana/blender.log`); verificación de cifras pedida por Iván
- **Unidades/tratamientos:** val: 85 piezas, 19 grupos, 765 corridas (85 × 3 mapas × 3 presupuestos), 763 terminadas
- **Equipo y calibración:** n/a (cálculo sobre resultados existentes; render Workbench)
- **Condiciones:** solo val; test_proxy sigue sin abrirse. Commit base `e10ddf1`; los archivos nuevos quedan sin commit
- **Procedimiento y desviaciones:** Se reconstruyó el cálculo de los contrastes (no había script guardado) y se comprobó que reproduce `metricas/fase2_val_contrastes_e95.csv` sin redondeo y `metricas/fase2_val_contrastes_e95_sensibilidad.csv` a su redondeo; el script se detiene si no coinciden. Holm se aplica sobre los nueve contrastes de cada conjunto por separado. ⚠️ Corrección post hoc, no prevista por el protocolo. ⚠️ Regla de emparejamiento encontrada al reproducir: los dos CSV usan tríos completos por presupuesto (la pieza entra solo si las tres corridas terminaron y, en 'solo válidas', si las tres mallas son válidas). Por eso a 5,000 caras los tres contrastes tienen 83 piezas (con pares, ORÁCULO/CURV y ORÁCULO/UNI tendrían 84, con el mismo cociente y el mismo p). La entrada del 2026-11-12 dice que en 'solo válidas' 'las piezas se emparejan solo si los dos mapas dieron malla válida' (pares); con pares, ORÁCULO/CURV a 5,000 da 1.25 con p = 0.087 (80 piezas, 19 grupos) en vez de 1.24 con p = 0.021. Esa entrada no se modificó. La pieza de la figura se eligió por regla: de las piezas con las tres mallas válidas a 10,000 caras, la de cociente ORÁCULO/CURV más cercano a la mediana por grupo (1.4488)
- **Resultados crudos:** Holm (todas): CURV/UNI p_Holm = 0.027/0.0068/3.4 × 10⁻⁵; ORÁCULO/CURV 0.070/0.197/6.1 × 10⁻⁵; ORÁCULO/UNI 0.996 en los tres presupuestos (2k/5k/10k). Con Holm, ORÁCULO/CURV solo es significativo al 5 % a 10,000 caras, en los dos conjuntos. Pieza de la figura: `xl_60fa4aa572f1ec49__p0008` (grupo de una sola pieza), cociente 1.4488; E95 UNI 0.000139, CURV 0.000112, ORÁCULO 0.000162 → `metricas/fase2_val_contrastes_e95_holm.csv`, `metricas/fase2_val_e95_descriptiva.csv`, `analisis/figuras/fase2_mediana_oraculo_curv_10k.png`
- **Fallos y exclusiones:** ninguno
- **Duración:** < 1 min (cálculo y render)
- **Operador:** Claude Code (a pedido de Iván)

### [2026-11-25 23:48-06:00] Fase 2: Revisión del experimento de val y repetición corregida (v2)
- **Acción:** Revisión de fallos y sesgos de la calibración de val; repetición con 3 semillas del remallador y calibrador de presupuesto nuevo; análisis con Holm.
- **Unidades/tratamientos:** 85 piezas de val × 3 mapas × 3 presupuestos × 3 semillas = 2,295 corridas
- **Equipo y calibración:** 14 procesos, QuadriFlow modificado (terceros/quadriflow/build/quadriflow, opción -seed)
- **Condiciones:** config/fase2_v2.yaml: tolerancia ±5 %, máx. 8 iteraciones, calibrador v2, semillas 0, 1, 2. Solo val; test_proxy no se abrió.
- **Procedimiento y desviaciones:** scripts/fase2_calibracion_val_v2.py y scripts/fase2_analisis_v2.py. Principal: mallas válidas, media del log E95 entre semillas, tríos, mediana por grupo, Wilcoxon exacto, Holm sobre 9. Sensibilidades a–d fijadas antes de ver resultados; e–g post hoc.
- **Resultados crudos:** 2,290 terminadas, 140 no válidas, 92.1 % dentro de ±5 % (original 84.8 %). Principal: CURV/UNI 0.75, 0.68, 0.64 (p Holm 0.22, 0.0013, 3.4e-5); ORÁCULO/CURV 1.18, 1.29, 1.32 (p Holm 0.039, 0.060, 6.1e-5); ORÁCULO/UNI 1.00, 0.95, 0.96 (sin diferencia). 151 de 2,139 corridas válidas con E95 > 3 × la mejor semilla de su condición. Detalle en reportes/fase2_repeticion_v2.md.
- **Fallos y exclusiones:** 5 corridas con coordenadas no finitas en la salida de QuadriFlow.
- **Duración:** 8,757 s de pared
- **Operador:** Claude Code (sesión)

### [2026-11-27 12:16-06:00] Fase 2: Intervalos de confianza de los contrastes de v2 y sensibilidad a la estructura de grupos
- **Acción:** Cálculo de IC 95 % (bootstrap de grupos de identidad, 10,000 réplicas, semilla 20261127) y estimador de Hodges–Lehmann con IC exacto para los nueve contrastes de v2; tabla de piezas por grupo; ORÁCULO/CURV a 10,000 caras sin el grupo de 32 piezas. Sin remallar.
- **Unidades/tratamientos:** 85 piezas de val, 19 grupos; datos de metricas/fase2_calibracion_val_v2.csv
- **Equipo y calibración:** n/a
- **Condiciones:** Solo val; test_proxy no se abrió. Análisis principal y sensibilidad 'todas las terminadas'.
- **Procedimiento y desviaciones:** scripts/fase2_v2_intervalos.py; comprueba que cociente, grupos, p exacto y p de Holm reproducen metricas/fase2_val_v2_contrastes.csv.
- **Resultados crudos:** Principal: ORÁCULO/CURV 10,000 = 1.32 (IC 1.13 a 1.44; HL 1.31, 1.19 a 1.46); CURV/UNI 10,000 = 0.64 (0.58 a 0.73). Sin el grupo de 32 piezas: ORÁCULO/CURV 10,000 = 1.29 (1.13 a 1.46), p = 1.5e-5, 18 grupos. Grupos: 10 de una pieza, uno de 32 (confirmado).
- **Fallos y exclusiones:** Corrección: el denominador '2,139' de las corridas anómalas contaba 4 corridas fallidas; lo correcto es 151 de 2,135 válidas con al menos otra semilla válida (2,150 válidas en total). El 7.1 % no cambia.
- **Duración:** < 1 min
- **Operador:** Claude Code (sesión)

<!-- fin:bitacora -->

## 2. Datos por fase

### Fase 0: Instrumentos

**Tabla de calibración** (d conocido vs. E95 medido; todas las réplicas en `metricas/fase0_calibracion.csv`, 45 filas):

| malla   |     d |   replicas |    e95_media |    e95_s |   residuo_medio |
|:--------|------:|-----------:|-------------:|---------:|----------------:|
| blob    | 0.000 |          3 | 4.583929e-17 | 0.00e+00 |        9.52e-08 |
| blob    | 0.001 |          3 | 9.998641e-04 | 2.24e-10 |        4.16e-07 |
| blob    | 0.002 |          3 | 1.999728e-03 | 3.96e-10 |        7.36e-07 |
| blob    | 0.005 |          3 | 4.999320e-03 | 1.12e-09 |        1.70e-06 |
| blob    | 0.010 |          3 | 9.998647e-03 | 3.43e-10 |        3.31e-06 |
| esfera  | 0.000 |          3 | 4.532467e-17 | 0.00e+00 |        9.52e-08 |
| esfera  | 0.001 |          3 | 9.997733e-04 | 1.86e-12 |        3.25e-07 |
| esfera  | 0.002 |          3 | 1.999547e-03 | 1.59e-13 |        5.54e-07 |
| esfera  | 0.005 |          3 | 4.998867e-03 | 2.01e-11 |        1.24e-06 |
| esfera  | 0.010 |          3 | 9.997742e-03 | 2.41e-10 |        2.40e-06 |
| toro    | 0.000 |          3 | 5.895872e-17 | 0.00e+00 |        9.52e-08 |
| toro    | 0.001 |          3 | 9.988057e-04 | 2.02e-10 |       -6.43e-07 |
| toro    | 0.002 |          3 | 1.997616e-03 | 3.99e-10 |       -1.38e-06 |
| toro    | 0.005 |          3 | 4.994074e-03 | 7.52e-10 |       -3.55e-06 |
| toro    | 0.010 |          3 | 9.989948e-03 | 1.15e-07 |       -5.39e-06 |

**Regresión E95 ~ d** (`metricas/fase0_calibracion_regresion.json`; figura con residuos: `analisis/figuras/fase0_calibracion.png`):

| ajuste            |   n |   pendiente |   ee_pendiente | ic95_pendiente       |   intercepto |   ee_intercepto | ic95_intercepto        |           r2 |   ee_residual |
|:------------------|----:|------------:|---------------:|:---------------------|-------------:|----------------:|:-----------------------|-------------:|--------------:|
| global (3 mallas) |  45 |    0.999544 |       8.88e-05 | [0.999365, 0.999723] |    -9.52e-08 |        4.53e-07 | [-1.01e-06, 8.18e-07]  | 0.9999996608 |      2.15e-06 |
| blob              |  15 |    0.999865 |       9.56e-08 | [0.999864, 0.999865] |    -9.16e-10 |        4.87e-10 | [-1.97e-09, 1.37e-10]  | 1.0000000000 |      1.34e-09 |
| esfera            |  15 |    0.999774 |       1.21e-07 | [0.999774, 0.999774] |    -1.35e-09 |        6.17e-10 | [-2.68e-09, -1.64e-11] | 1.0000000000 |      1.69e-09 |
| toro              |  15 |    0.998992 |       2.58e-05 | [0.998936, 0.999048] |    -2.83e-07 |        1.32e-07 | [-5.68e-07, 1.49e-09]  | 0.9999999913 |      3.61e-07 |

Residuo máximo absoluto (ajuste global): 5.50e-06.

**Repetibilidad** (N muestras × 10 semillas × modelo; crudo: `metricas/fase0_repetibilidad.csv`, 120 filas; resumen: `metricas/fase0_repetibilidad_resumen.csv`; figura: `analisis/figuras/fase0_repetibilidad.png`):

| malla   |   n_muestras |   n |    e95_media |    e95_s |   e95_cv_pct |   chamfer_cv_pct |   segundos_media |
|:--------|-------------:|----:|-------------:|---------:|-------------:|-----------------:|-----------------:|
| blob    |        10000 |  10 | 5.360136e-04 | 2.79e-06 |        0.521 |            0.437 |           0.0130 |
| blob    |        50000 |  10 | 5.343482e-04 | 9.59e-07 |        0.179 |            0.174 |           0.0260 |
| blob    |       100000 |  10 | 5.349737e-04 | 1.09e-06 |        0.203 |            0.133 |           0.0423 |
| blob    |       500000 |  10 | 5.337488e-04 | 3.47e-07 |        0.065 |            0.024 |           0.1664 |
| esfera  |        10000 |  10 | 5.523969e-04 | 2.82e-06 |        0.510 |            0.582 |           0.0139 |
| esfera  |        50000 |  10 | 5.508835e-04 | 1.52e-06 |        0.276 |            0.189 |           0.0262 |
| esfera  |       100000 |  10 | 5.502483e-04 | 9.30e-07 |        0.169 |            0.152 |           0.0423 |
| esfera  |       500000 |  10 | 5.497547e-04 | 3.23e-07 |        0.059 |            0.066 |           0.1663 |
| toro    |        10000 |  10 | 6.784567e-04 | 6.15e-06 |        0.907 |            0.446 |           0.0130 |
| toro    |        50000 |  10 | 6.713160e-04 | 2.40e-06 |        0.357 |            0.200 |           0.0272 |
| toro    |       100000 |  10 | 6.725880e-04 | 1.82e-06 |        0.270 |            0.102 |           0.0443 |
| toro    |       500000 |  10 | 6.714303e-04 | 1.15e-06 |        0.171 |            0.048 |           0.1750 |

**Reproducibilidad** (E95 propio vs. pymeshlab por par; `metricas/fase0_reproducibilidad.csv`; figura: `analisis/figuras/fase0_reproducibilidad.png`):

| par           |   e95_propio |   e95_pymeshlab |   dif_rel_e95_pct |   chamfer_propio |   chamfer_pymeshlab |   dif_rel_chamfer_pct |   max_propio |   hausdorff_pymeshlab |   dif_rel_max_pct |
|:--------------|-------------:|----------------:|------------------:|-----------------:|--------------------:|----------------------:|-------------:|----------------------:|------------------:|
| esfera_d0.001 | 9.997733e-04 |    9.997733e-04 |           -0.0000 |     9.997585e-04 |        9.997584e-04 |                0.0000 | 9.998506e-04 |          9.998478e-04 |            0.0003 |
| esfera_d0.002 | 1.999547e-03 |    1.999547e-03 |            0.0000 |     1.999517e-03 |        1.999517e-03 |               -0.0000 | 1.999720e-03 |          1.999701e-03 |            0.0009 |
| esfera_d0.005 | 4.998867e-03 |    4.998867e-03 |           -0.0000 |     4.998794e-03 |        4.998794e-03 |               -0.0000 | 4.999654e-03 |          4.999649e-03 |            0.0001 |
| esfera_d0.01  | 9.997742e-03 |    9.997742e-03 |           -0.0000 |     9.997592e-03 |        9.997591e-03 |                0.0000 | 9.999627e-03 |          9.999357e-03 |            0.0027 |
| esfera_qem    | 5.498822e-04 |    5.494423e-04 |            0.0801 |     2.440903e-04 |        2.447903e-04 |               -0.2860 | 9.788014e-04 |          9.845073e-04 |           -0.5796 |
| toro_d0.001   | 9.988055e-04 |    9.988060e-04 |           -0.0000 |     9.987012e-04 |        9.987013e-04 |               -0.0000 | 9.999731e-04 |          9.999896e-04 |           -0.0017 |
| toro_d0.002   | 1.997615e-03 |    1.997616e-03 |           -0.0000 |     1.997407e-03 |        1.997408e-03 |               -0.0001 | 1.999973e-03 |          1.999964e-03 |            0.0004 |
| toro_d0.005   | 4.994074e-03 |    4.994075e-03 |           -0.0000 |     4.993548e-03 |        4.993550e-03 |               -0.0000 | 4.999962e-03 |          4.999987e-03 |           -0.0005 |
| toro_d0.01    | 9.989928e-03 |    9.990039e-03 |           -0.0011 |     9.987192e-03 |        9.987199e-03 |               -0.0001 | 9.999951e-03 |          9.999965e-03 |           -0.0001 |
| toro_qem      | 6.743028e-04 |    6.721455e-04 |            0.3210 |     2.744077e-04 |        2.735165e-04 |                0.3258 | 1.549811e-03 |          1.544880e-03 |            0.3192 |
| blob_d0.001   | 9.998644e-04 |    9.998644e-04 |           -0.0000 |     9.997463e-04 |        9.997462e-04 |                0.0000 | 9.999190e-04 |          9.999288e-04 |           -0.0010 |
| blob_d0.002   | 1.999729e-03 |    1.999727e-03 |            0.0001 |     1.999493e-03 |        1.999492e-03 |                0.0001 | 1.999843e-03 |          1.999886e-03 |           -0.0021 |
| blob_d0.005   | 4.999322e-03 |    4.999321e-03 |            0.0000 |     4.998732e-03 |        4.998731e-03 |                0.0000 | 4.999663e-03 |          4.999772e-03 |           -0.0022 |
| blob_d0.01    | 9.998647e-03 |    9.998650e-03 |           -0.0000 |     9.997468e-03 |        9.997464e-03 |                0.0000 | 9.999529e-03 |          9.999457e-03 |            0.0007 |
| blob_qem      | 5.356061e-04 |    5.333254e-04 |            0.4277 |     2.416193e-04 |        2.410967e-04 |                0.2168 | 1.034794e-03 |          1.053795e-03 |           -1.8031 |

Resumen (`metricas/fase0_reproducibilidad_resumen.json`): diferencia relativa de E95 media 0.0552 %, máx. abs. 0.4277 %; del máximo (Hausdorff) media -0.1377 %, máx. abs. 1.8031 %; Pearson 0.9999999805; n = 15 pares.

**N de muestras y criterio** (`metricas/fase0_repetibilidad_seleccion.json`): criterio "mínimo N con CV(E95) < 1.0 % en los 3 modelos"; N mínimo que lo cumple = 10000.

|   n_muestras |   cv_max_pct |   segundos_media |
|-------------:|-------------:|-----------------:|
|      10000.0 |        0.907 |           0.0133 |
|      50000.0 |        0.357 |           0.0265 |
|     100000.0 |        0.270 |           0.0429 |
|     500000.0 |        0.171 |           0.1692 |

**Prueba de humo de remesh_sizing** (`metricas/fase0_humo_remesh.csv`):

| malla   | campo     |   caras |   arista_mediana |   arista_mediana_z_bajo |   arista_mediana_z_alto |    e95 | valida   |   ang_min_q05 |   ang_min_q50 |   aspecto_q50 |   aspecto_q95 |   segundos |
|:--------|:----------|--------:|-----------------:|------------------------:|------------------------:|-------:|:---------|--------------:|--------------:|--------------:|--------------:|-----------:|
| esfera  | uniforme  |    1234 |           0.0445 |                  0.0448 |                  0.0441 | 0.0013 | True     |       41.4202 |       51.3419 |        1.0295 |        1.1260 |     1.1267 |
| esfera  | gradiente |    2026 |           0.0282 |                  0.0218 |                  0.0642 | 0.0022 | True     |       42.3373 |       51.0323 |        1.0290 |        1.1214 |     1.2278 |
| toro    | uniforme  |    1038 |           0.0452 |                  0.0447 |                  0.0453 | 0.0029 | True     |       42.5492 |       51.7855 |        1.0257 |        1.1193 |     1.0410 |
| toro    | gradiente |    2260 |           0.0239 |                  0.0207 |                  0.0577 | 0.0033 | True     |       40.2424 |       50.1143 |        1.0359 |        1.1602 |     1.1767 |
| blob    | uniforme  |    1202 |           0.0452 |                  0.0464 |                  0.0450 | 0.0014 | True     |       41.4897 |       50.7252 |        1.0321 |        1.1362 |     1.1041 |
| blob    | gradiente |    2054 |           0.0282 |                  0.0222 |                  0.0603 | 0.0021 | True     |       41.4980 |       51.1821 |        1.0295 |        1.1387 |     1.1912 |

Reporte de fase: `analisis/fase0_reporte.md`.

**[2026-10-06T16:02-06:00] Entrada nueva (C0): sesgo relativo de la E95 media respecto a N = 500,000** (`metricas/fase0_sesgo_n.csv`). `sesgo_rel_pct = 100·(media(N) − media(500k)) / media(500k)`; medias de 10 semillas. No sustituye a la tabla de repetibilidad anterior.

| malla   |   n_muestras |    e95_media |   e95_media_500k |   sesgo_rel_pct |   e95_cv_pct |
|:--------|-------------:|-------------:|-----------------:|----------------:|-------------:|
| blob    |        10000 | 5.360136e-04 |     5.337488e-04 |           0.424 |        0.521 |
| blob    |        50000 | 5.343482e-04 |     5.337488e-04 |           0.112 |        0.179 |
| blob    |       100000 | 5.349737e-04 |     5.337488e-04 |           0.229 |        0.203 |
| blob    |       500000 | 5.337488e-04 |     5.337488e-04 |           0.000 |        0.065 |
| esfera  |        10000 | 5.523969e-04 |     5.497547e-04 |           0.481 |        0.510 |
| esfera  |        50000 | 5.508835e-04 |     5.497547e-04 |           0.205 |        0.276 |
| esfera  |       100000 | 5.502483e-04 |     5.497547e-04 |           0.090 |        0.169 |
| esfera  |       500000 | 5.497547e-04 |     5.497547e-04 |           0.000 |        0.059 |
| toro    |        10000 | 6.784567e-04 |     6.714303e-04 |           1.046 |        0.907 |
| toro    |        50000 | 6.713160e-04 |     6.714303e-04 |          -0.017 |        0.357 |
| toro    |       100000 | 6.725880e-04 |     6.714303e-04 |           0.172 |        0.270 |
| toro    |       500000 | 6.714303e-04 |     6.714303e-04 |           0.000 |        0.171 |

<!-- fin:fase0 -->

### Fase 1: Datos

**Embudo de filtrado previo a la descarga** (`metricas/fase1_embudo_previo.csv`; candidatos: `grupos/candidatos_anotacion.csv.gz`):

| filtro                                |      n |
|:--------------------------------------|-------:|
| Objaverse 1.0 (anotaciones)           | 798759 |
| Objaverse++ (anotados)                | 789195 |
| en ambas tablas                       | 789195 |
| calidad: score >= 2                   | 636827 |
| sin is_scene                          | 401420 |
| sin is_multi_object                   | 384330 |
| sin is_transparent                    | 383397 |
| licencia en ['by', 'cc0']             | 345421 |
| prefiltro caras_meta en [1000, 60000] | 178219 |

**Lote piloto de 50** (`metricas/fase1_lote50.csv`, con SHA-256 de cada GLB; resumen en `metricas/fase1_lote50_resumen.json`):

| Medida | Valor |
|---|---|
| Descargados / leídos sin error | 50 / 50 |
| Fracción de caras triangulares al importar el GLB | 1.000 |
| GLB con primitivas no triangulares (líneas/puntos) | 3 |
| Una sola componente conexa (tras fusionar vértices) | 8 |
| Cerradas y manifold | 9 |
| Una componente y cerrada | 4 |
| Componentes: mín / q25 / mediana / q75 / máx | 1 / 3 / 13 / 33 / 1226 |
| Caras (triángulos): mín / q25 / mediana / q75 / máx | 1092 / 4540 / 10421 / 24399 / 55019 |
| Proxy de quads (tris-to-quads): mín / q25 / mediana / q75 / máx | 0.105 / 0.456 / 0.649 / 0.831 / 1.000 |
| Proxy de quads > 0.8 | 18 |
| Proxy > 0.8 y caras en [1k, 30k] | 17 |
| Una componente y caras en [1k, 30k] | 6 |
| Una componente + proxy > 0.8 + caras en [1k, 30k] | 2 |
| Licencias | {'by': 50} |
| Estilo (Objaverse++) | {'realistic': 36, 'scanned': 7, 'anime': 4, 'other': 3} |
| `is_figure` | 6 |

**[2026-10-06T16:03-06:00] Entrada nueva (C1, C4): embudo previo v2** (`metricas/fase1_embudo_previo_v2.csv`; candidatos: `grupos/candidatos_anotacion_v2.csv.gz`). Añade el filtro de estilo (E-003). `n_si_score_3` = cuántos quedarían en ese paso si la calidad fuera `score == 3` (informativo; el filtro es `score >= 2`). El embudo v1 anterior se conserva.

| filtro                                |      n |   n_si_score_3 |
|:--------------------------------------|-------:|---------------:|
| Objaverse 1.0 (anotaciones)           | 798759 |            nan |
| Objaverse++ (anotados)                | 789195 |         284634 |
| en ambas tablas                       | 789195 |         284634 |
| calidad: score >= 2                   | 636827 |         284634 |
| sin is_scene                          | 401420 |         237692 |
| sin is_multi_object                   | 384330 |         227994 |
| sin is_transparent                    | 383397 |         227255 |
| estilo no en ['scanned']              | 296657 |         204454 |
| licencia en ['by', 'cc0']             | 275207 |         190247 |
| prefiltro caras_meta en [1000, 60000] | 155549 |         110478 |

**[2026-10-06T16:05-06:00] Entrada nueva (C2): componente principal (E-004) en el lote de 50** (`metricas/fase1_lote50_v2.csv` = lote v1 + área relativa de la principal, reparaciones por tipo, E95 de la reparación, caras y proxy de la principal; el CSV v1 no se modificó).

Sensibilidad del umbral de área (`metricas/fase1_sensibilidad_componentes.csv`). Columnas acumulativas: área ≥ umbral → + manifold o reparable → + caras en [1k, 30k] → + proxy de quads > 0.8 (provisional). "tri" cuenta triángulos de la componente principal; "poli" cuenta caras tras tris-to-quads.

| subconjunto     |   n |   umbral_area |   pasan_area |   +manifold_o_reparable |   +caras_tri_1k_30k |   +caras_tri_y_proxy |   +caras_poli_1k_30k |   +caras_poli_y_proxy |
|:----------------|----:|--------------:|-------------:|------------------------:|--------------------:|---------------------:|---------------------:|----------------------:|
| las 50          |  50 |          0.6  |           26 |                      24 |                  19 |                    7 |                   18 |                     6 |
| las 50          |  50 |          0.75 |           20 |                      19 |                  15 |                    4 |                   14 |                     4 |
| las 50          |  50 |          0.9  |           14 |                      14 |                  12 |                    3 |                   11 |                     3 |
| no scanned (43) |  43 |          0.6  |           20 |                      18 |                  14 |                    6 |                   13 |                     5 |
| no scanned (43) |  43 |          0.75 |           16 |                      15 |                  12 |                    4 |                   11 |                     4 |
| no scanned (43) |  43 |          0.9  |           10 |                      10 |                   9 |                    3 |                    8 |                     3 |

Área relativa de la componente principal, cuantiles (mín / q25 / mediana / q75 / máx): las 50 = 0.012 / 0.382 / 0.617 / 0.952 / 1.000; no scanned (43) = 0.012 / 0.369 / 0.521 / 0.864 / 1.000.

**[2026-10-06T16:58-06:00] Entrada nueva (C3): calibración del proxy de quads (E-005)** (`metricas/fase1_calibracion_proxy.csv`, 180 filas; `metricas/fase1_calibracion_proxy_resumen.json`). n = 20 por grupo. P = sintéticas (P2). Regla: positivo si proxy ≥ umbral. IC al 95 % por bootstrap percentil (2,000 remuestreos por modelo; P y su N2 se remuestrean juntos).

Descriptivos del proxy por grupo y configuración:

| config    | grupo   |   n |   media |     s |   min |   q25 |   mediana |   q75 |   max |
|:----------|:--------|----:|--------:|------:|------:|------:|----------:|------:|------:|
| defecto   | P       |  20 |   0.768 | 0.175 | 0.471 | 0.611 |     0.806 | 0.895 | 1.000 |
| defecto   | N1      |  20 |   0.601 | 0.249 | 0.266 | 0.375 |     0.535 | 0.827 | 1.000 |
| defecto   | N2      |  20 |   0.731 | 0.080 | 0.651 | 0.668 |     0.697 | 0.794 | 0.915 |
| estricta  | P       |  20 |   0.620 | 0.226 | 0.236 | 0.437 |     0.647 | 0.802 | 0.963 |
| estricta  | N1      |  20 |   0.438 | 0.322 | 0.089 | 0.139 |     0.369 | 0.775 | 1.000 |
| estricta  | N2      |  20 |   0.317 | 0.171 | 0.129 | 0.193 |     0.257 | 0.433 | 0.724 |
| permisiva | P       |  20 |   0.891 | 0.094 | 0.661 | 0.870 |     0.905 | 0.946 | 1.000 |
| permisiva | N1      |  20 |   0.713 | 0.177 | 0.444 | 0.586 |     0.675 | 0.900 | 1.000 |
| permisiva | N2      |  20 |   0.812 | 0.054 | 0.744 | 0.776 |     0.789 | 0.847 | 0.942 |

AUC, umbral de Youden, sensibilidad y especificidad:

| config    |   AUC P vs N1 |   AUC P vs N2 |   AUC P vs N1∪N2 | IC95 AUC       |   umbral Youden |   sens. | IC95 sens.     |   espec. | IC95 espec.    |   espec. N1 |   espec. N2 | cumple criterio   |
|:----------|--------------:|--------------:|-----------------:|:---------------|----------------:|--------:|:---------------|---------:|:---------------|------------:|------------:|:------------------|
| defecto   |         0.696 |         0.593 |            0.644 | [0.504, 0.780] |           0.789 |   0.600 | [0.400, 0.800] |    0.725 | [0.575, 0.850] |       0.700 |       0.750 | False             |
| estricta  |         0.690 |         0.853 |            0.771 | [0.670, 0.869] |           0.430 |   0.800 | [0.600, 0.950] |    0.675 | [0.525, 0.825] |       0.600 |       0.750 | False             |
| permisiva |         0.765 |         0.797 |            0.781 | [0.671, 0.882] |           0.854 |   0.800 | [0.600, 0.950] |    0.725 | [0.575, 0.850] |       0.700 |       0.750 | False             |

Wilcoxon de rangos con signo, P vs N2 (pares de la misma forma; `dif` = P − N2):

| config    |   n_pares |   estadistico |         p |   dif_mediana |   dif_min |   dif_max |   pares_con_P_mayor |
|:----------|----------:|--------------:|----------:|--------------:|----------:|----------:|--------------------:|
| defecto   |        20 |            73 | 0.2455    |       0.05859 |   -0.2288 |    0.2195 |                  14 |
| estricta  |        20 |             4 | 1.335e-05 |       0.3394  |   -0.179  |    0.59   |                  18 |
| permisiva |        20 |            23 | 0.001209  |       0.0992  |   -0.1281 |    0.1742 |                  18 |

Criterio prefijado: AUC ≥ 0.9 en P vs (N1 ∪ N2) y especificidad ≥ 0.85 en el umbral de Youden, configuración `defecto`.

Figuras: `analisis/figuras/fase1_proxy_distribuciones.png` (puntos y cajas), `analisis/figuras/fase1_proxy_roc.png`.

**[2026-10-08T15:20-06:00] Entrada nueva (E-006): fuentes con quads conservados** (`metricas/fase1_fuentes_quads.csv`, una fila por malla; resumen `metricas/fase1_fuentes_quads_resumen.json`; manifiesto de originales `grupos/fuentes_quads_manifiesto.csv`). Filtros: área de la componente principal ≥ 0.75 (tentativo); manifold o reparable (E95 ≤ 1e-4); quads/caras de la principal > 0.8; caras poligonales de la principal en [1,000, 30,000]. Las columnas intermedias son conteos independientes (no acumulativos).

| fuente              |   n |   errores de lectura |   área principal ≥ 0.75 |   reparación aceptada |   quads > 0.8 |   caras en [1k, 30k] |   pasan todo | rendimiento   | IC95 Wilson    |   mediana prop. quads |
|:--------------------|----:|---------------------:|------------------------:|----------------------:|--------------:|---------------------:|-------------:|:--------------|:---------------|----------------------:|
| human_base_meshes   | 382 |                    0 |                     377 |                   380 |           382 |                   11 |           11 | 2.9 %         | [1.6, 5.1] %   |                1      |
| objaverse_xl_github |  47 |                    1 |                      29 |                    45 |            13 |                   15 |            3 | 6.4 %         | [2.2, 17.2] %  |                0      |
| polyhaven           | 509 |                    0 |                     167 |                   489 |           340 |                  234 |           71 | 13.9 %        | [11.2, 17.2] % |                0.9229 |

Motivo de rechazo (primer filtro que falla, en el orden anterior):

| fuente              |   número de caras |   área de la componente principal |   no manifold ni reparable sin cambiar la forma |   proporción de quads |   error de lectura |
|:--------------------|------------------:|----------------------------------:|------------------------------------------------:|----------------------:|-------------------:|
| human_base_meshes   |               364 |                                 5 |                                               2 |                     0 |                  0 |
| objaverse_xl_github |                 3 |                                17 |                                               1 |                    22 |                  1 |
| polyhaven           |                20 |                               342 |                                               4 |                    72 |                  0 |

Embudo de Objaverse-XL (`metricas/fase1_xl_embudo.json`): GitHub 5,236,361 → `.obj`/`.fbx` 3,129,802 → con licencia permisiva 286,180 (MIT 225,998; Apache-2.0 31,822; CC0 12,286; Unlicense 8,430; BSD-3 5,048; BSD-2 2,166; CC-BY 430).

Estimación para Objaverse-XL/GitHub a partir del rendimiento del lote (3/47; tamaño medio de archivo 0.73 MB; no incluye las mallas de Poly Haven ni duplicados):

|   mallas finales |   archivos a descargar (estimado) | intervalo (IC95 del rendimiento)   |   disco estimado (GB) |
|-----------------:|----------------------------------:|:-----------------------------------|----------------------:|
|              500 |                              7833 | 2,913 – 22,784                     |                   5.7 |
|             1000 |                             15667 | 5,827 – 45,568                     |                  11.4 |
|             1500 |                             23500 | 8,740 – 68,352                     |                  17.2 |

Variante informativa, Poly Haven por objeto (`metricas/fase1_polyhaven_por_objeto.csv`): 211 de 2640 objetos pasan, repartidos en 117 de 509 activos.

**[2026-10-08T20:14-06:00] Entrada nueva: conjunto final de la Fase 1** (reporte de fase: `reportes/fase1_reporte.md`; diccionario: `documentacion/diccionario_datos.md`).

Unidad: **pieza** (componente conexa; enmienda E-007). Fuentes: Poly Haven, Human Base Meshes y Objaverse-XL/GitHub (enmienda E-006). Las mallas se leen sin triangular.

**Embudo** (`metricas/fase1_piezas_archivos.csv`, `grupos/piezas.csv`, `grupos/piezas_densas.csv`):

| filtro                                                                |      n |
|:----------------------------------------------------------------------|-------:|
| Archivos procesados (Poly Haven 509 + HBM 382 objetos + Objaverse-XL) |   3750 |
| Componentes conexas (piezas candidatas)                               | 852668 |
| con caras en [1,000, 30,000]                                          |   2434 |
| y quads/caras > 0.8                                                   |   1037 |
| y manifold sin reparar (piezas aceptadas)                             |    862 |
| y malla densa en 100k–200k triángulos                                 |    859 |
| y E95 densa-artista ≤ 0.02                                            |    828 |
| y malla densa de una sola componente (piezas usables)                 |    569 |

Por fuente (piezas con caras en rango → aceptadas → usables):

| fuente              |   en_rango |   aceptadas |   archivos_con_aceptadas |   usables |
|:--------------------|-----------:|------------:|-------------------------:|----------:|
| human_base_meshes   |         13 |          13 |                       11 |         8 |
| objaverse_xl_github |       1781 |         444 |                      148 |       279 |
| polyhaven           |        640 |         405 |                      194 |       282 |

Descarga de Objaverse-XL (`grupos/xl_descargas.csv`): 3,000 archivos intentados en orden fijo (semilla 4) de un pool de 286,180; estados: {'ok': 2818, 'fallo: HTTP 404': 130, 'ya presente': 47, 'fallo: supera 50 MB': 5}; 2.30 GB; SHA-256 coincide con la anotación en 2865 de 2865 descargados. Se detuvo tras la primera tanda al superar la meta de 500 piezas aceptadas.

**Resultado al generar la malla densa** (`grupos/piezas_densas.csv`, columna `motivo_exclusion`):

| motivo_exclusion                      |   piezas |
|:--------------------------------------|---------:|
| usable                                |      569 |
| la densa no tiene una sola componente |      259 |
| E95 densa-artista sobre el umbral     |       31 |
| triángulos fuera de rango             |        3 |

**Descriptivos de las 569 piezas usables** (`grupos/identidad.csv`):

|                       |         mean |          std |          min |           5% |          50% |        95% |          max |
|:----------------------|-------------:|-------------:|-------------:|-------------:|-------------:|-----------:|-------------:|
| caras                 | 3140         | 3572         | 1000         | 1053         | 1812         |  1.107e+04 |    2.662e+04 |
| prop_quads            |    0.9781    |    0.03769   |    0.8055    |    0.8994    |    1         |  1         |    1         |
| aristas_borde         |   10.43      |   86.35      |    0         |    0         |    0         | 16         | 1736         |
| tri_densa             |    1.602e+05 |    1.706e+04 |    1.168e+05 |    1.496e+05 |    1.505e+05 |  1.966e+05 |    1.999e+05 |
| e95_densa_artista     |    0.001635  |    0.002063  |    7.606e-11 |    0.0001447 |    0.001124  |  0.005107  |    0.01574   |
| chamfer_densa_artista |    0.00052   |    0.0004812 |    2.228e-07 |    4.326e-05 |    0.0003831 |  0.001439  |    0.002783  |

Cerradas (sin aristas de borde): 532; con borde: 37.

**Licencias** (por pieza):

|                                         |   piezas |
|:----------------------------------------|---------:|
| CC0                                     |      290 |
| MIT License                             |      199 |
| Creative Commons - Attribution          |       34 |
| Apache License 2.0                      |       27 |
| Creative Commons Zero v1.0 Universal    |       15 |
| The Unlicense                           |        2 |
| BSD 3-Clause "New" or "Revised" License |        2 |

**Grupos de identidad** (`metricas/fase1_particiones_resumen.json`): 126 grupos; 159 si solo se agrupa por archivo y autor; 1449 pares casi-duplicados (D2, L1 < 0.03) que involucran 269 piezas y fusionan 33 grupos. Tamaño de grupo: máximo 229, mediana 1, grupos de una pieza 74.

**Particiones por grupo** (`particiones/train.csv`, `val.csv`, `test_proxy.csv`):

| partición   |   piezas |   grupos |   fracción |   polyhaven |   objaverse_xl_github |   human_base_meshes |   mediana de caras |   prop. quads media |   mediana E95 densa-artista |
|:------------|---------:|---------:|-----------:|------------:|----------------------:|--------------------:|-------------------:|--------------------:|----------------------------:|
| train       |      397 |       86 |      0.698 |         205 |                   184 |                   8 |             1855   |               0.979 |                     0.001   |
| val         |       86 |       20 |      0.151 |          38 |                    48 |                   0 |             1710.5 |               0.975 |                     0.00165 |
| test_proxy  |       86 |       20 |      0.151 |          39 |                    47 |                   0 |             1778.5 |               0.979 |                     0.00106 |

Verificación de no-fuga: grupos presentes en más de una partición = 0.

**Conjunto real:** `referencias/reales/metadatos.yaml` creado como plantilla; 0 pares registrados.

**Repetibilidad de E95 con mallas reales (C6)** (`metricas/fase1_repetibilidad_reales_resumen.csv`; crudo: `metricas/fase1_repetibilidad_reales.csv`, 90 mediciones). Par: malla densa vs. su decimación QEM al 10 %; 10 semillas por N; sesgo respecto a N = 500,000:

| id                                | fuente              |   n_muestras |   e95_media |    e95_s |   e95_cv_pct |   sesgo_rel_pct |   segundos_media |
|:----------------------------------|:--------------------|-------------:|------------:|---------:|-------------:|----------------:|-----------------:|
| hbm_GEO_skeletion_skull__p0001    | human_base_meshes   |        10000 |  1.1026e-04 | 7.66e-07 |        0.695 |           0.238 |            0.084 |
| hbm_GEO_skeletion_skull__p0001    | human_base_meshes   |       100000 |  1.1009e-04 | 3.42e-07 |        0.311 |           0.077 |            0.126 |
| hbm_GEO_skeletion_skull__p0001    | human_base_meshes   |       500000 |  1.1000e-04 | 1.54e-07 |        0.140 |           0.000 |            0.300 |
| ph_hanging_industrial_lamp__p0001 | polyhaven           |        10000 |  1.4035e-04 | 1.55e-06 |        1.106 |           0.783 |            0.090 |
| ph_hanging_industrial_lamp__p0001 | polyhaven           |       100000 |  1.3932e-04 | 4.31e-07 |        0.309 |           0.046 |            0.134 |
| ph_hanging_industrial_lamp__p0001 | polyhaven           |       500000 |  1.3926e-04 | 3.23e-07 |        0.232 |           0.000 |            0.325 |
| xl_1a19b22a55ec910e__p0009        | objaverse_xl_github |        10000 |  3.7162e-04 | 3.47e-06 |        0.933 |           0.464 |            0.112 |
| xl_1a19b22a55ec910e__p0009        | objaverse_xl_github |       100000 |  3.6972e-04 | 2.32e-06 |        0.628 |          -0.050 |            0.161 |
| xl_1a19b22a55ec910e__p0009        | objaverse_xl_github |       500000 |  3.6991e-04 | 7.87e-07 |        0.213 |           0.000 |            0.368 |

Render de inspección (5 usables y 5 excluidas, semilla 2): `analisis/figuras/fase1_inspeccion_piezas.png` (lista en `metricas/fase1_inspeccion_piezas.csv`).

<!-- fin:fase1 -->

### Fase 2: Etiquetas y mapas

**[2026-10-08T21:45-06:00] Exploración E-008: remallado en quads con Gmsh** (`metricas/explora_quads_gmsh.csv`). Presupuesto 5,000 caras; `arista_baja`/`arista_alta` = mediana de arista en el cuarto de la pieza con h menor/mayor (en campo uniforme deben coincidir).

| id                                  | campo     |   quads |   tris |   error_presupuesto |   componentes |   no_manifold |   e95_vs_densa |   aspecto_q50 |   aspecto_q95 |   arista_baja |   arista_alta |   segundos | fallo                                               |
|:------------------------------------|:----------|--------:|-------:|--------------------:|--------------:|--------------:|---------------:|--------------:|--------------:|--------------:|--------------:|-----------:|:----------------------------------------------------|
| ph_wine_bottles_01__p0017           | uniforme  |    4505 |      2 |             -0.0986 |             1 |             0 |      0.008781  |         1.651 |         3.229 |      0.01519  |      0.0127   |     0.9244 | nan                                                 |
| ph_wine_bottles_01__p0017           | gradiente |    9318 |      4 |              0.8644 |             1 |             0 |      0.002866  |         1.465 |         2.706 |      0.008799 |      0.01763  |     0.9703 | nan                                                 |
| xl_0f391faa36d823ed__p0025          | uniforme  |    7188 |     20 |              0.4416 |             1 |             0 |      0.006509  |         1.624 |         3.102 |      0.01646  |      0.01606  |     1.184  | nan                                                 |
| xl_0f391faa36d823ed__p0025          | gradiente |    8678 |     28 |              0.7412 |             1 |             0 |      0.01031   |         1.572 |         2.938 |      0.0109   |      0.02034  |     1.463  | nan                                                 |
| xl_00dc494274cf0ae8__p0004          | uniforme  |    7079 |     62 |              0.4282 |             1 |             0 |      0.0008302 |         1.374 |         2.58  |      0.004758 |      0.00474  |     4.403  | nan                                                 |
| xl_00dc494274cf0ae8__p0004          | gradiente |    8921 |     70 |              0.7982 |             1 |             0 |      0.001081  |         1.309 |         2.499 |      0.00311  |      0.006121 |     3.83   | nan                                                 |
| hbm_Skull___Realistic__p0001        | uniforme  |    6275 |     10 |              0.257  |             1 |             0 |      0.003011  |         1.486 |         2.808 |      0.01071  |      0.01019  |     0.9589 | nan                                                 |
| hbm_Skull___Realistic__p0001        | gradiente |    8322 |      8 |              0.666  |             1 |             0 |      0.004431  |         1.456 |         2.863 |      0.006782 |      0.01348  |     0.9793 | nan                                                 |
| ph_security_camera_02__p0016        | uniforme  |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | Wrong topology of boundary mesh for parametrization |
| ph_security_camera_02__p0016        | gradiente |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | Wrong topology of boundary mesh for parametrization |
| ph_book_encyclopedia_set_01__p0022  | uniforme  |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | 1D mesh cannot be divided by 2                      |
| ph_book_encyclopedia_set_01__p0022  | gradiente |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | 1D mesh cannot be divided by 2                      |
| xl_b517c313ab826a8d__p0008          | uniforme  |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | Wrong topology of boundary mesh for parametrization |
| xl_b517c313ab826a8d__p0008          | gradiente |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | Wrong topology of boundary mesh for parametrization |
| hbm_GEO_body_female_stylized__p0000 | uniforme  |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | Wrong topology of boundary mesh for parametrization |
| hbm_GEO_body_female_stylized__p0000 | gradiente |     nan |    nan |            nan      |           nan |           nan |    nan         |       nan     |       nan     |    nan        |    nan        |   nan      | Wrong topology of boundary mesh for parametrization |

Variantes sobre piezas fallidas (`metricas/explora_quads_gmsh_variantes.csv`):

| id                                 |   ángulo de clasificación (°) |   recombinación | resultado                                                        |
|:-----------------------------------|------------------------------:|----------------:|:-----------------------------------------------------------------|
| ph_security_camera_02__p0016       |                           180 |               3 | fallo: 1D mesh cannot be divided by 2                            |
| ph_security_camera_02__p0016       |                           180 |               1 | 6,438 quads + 768 tris; 1 arista no manifold; E95 0.0036; 21.7 s |
| ph_security_camera_02__p0016       |                            20 |               1 | fallo: wrong topology                                            |
| ph_security_camera_02__p0016       |                            40 |               1 | fallo: wrong topology                                            |
| ph_book_encyclopedia_set_01__p0022 |                           180 |               3 | 7,709 quads + 34 tris; 2 aristas no manifold; E95 0.0522; 9.9 s  |
| ph_book_encyclopedia_set_01__p0022 |                           180 |               1 | 6,213 quads + 340 tris; 1 arista no manifold; E95 0.0109; 19.4 s |

**[2026-10-08T21:58-06:00] Exploración E-008: QuadriFlow modificado** (`metricas/explora_quads_quadriflow.csv`). Presupuesto 5,000; `arista_baja`/`arista_alta` = mediana de arista en el cuarto de la pieza con escala menor/mayor.

| id                                  | campo     |   caras |   otras |   error_presupuesto |   componentes |   no_manifold |   e95_vs_densa |   aspecto_q50 |   aspecto_q95 |   arista_baja |   arista_alta |   vertices_regulares |   segundos |
|:------------------------------------|:----------|--------:|--------:|--------------------:|--------------:|--------------:|---------------:|--------------:|--------------:|--------------:|--------------:|---------------------:|-----------:|
| ph_security_camera_02__p0016        | original  |    4763 |       0 |             -0.0474 |             1 |             0 |      0.001738  |         1.056 |         1.411 |      0.01355  |      0.01348  |               0.9853 |      1.766 |
| ph_security_camera_02__p0016        | uniforme  |    4763 |       0 |             -0.0474 |             1 |             0 |      0.001738  |         1.056 |         1.411 |      0.01355  |      0.01348  |               0.9853 |      1.826 |
| ph_security_camera_02__p0016        | gradiente |    8672 |       0 |              0.7344 |             1 |             0 |      0.0009089 |         1.137 |         1.762 |      0.007737 |      0.01865  |               0.9896 |      7.166 |
| ph_book_encyclopedia_set_01__p0022  | original  |    4889 |       0 |             -0.0222 |             1 |             0 |      0.002257  |         1.034 |         1.219 |      0.02008  |      0.01978  |               0.9963 |      1.432 |
| ph_book_encyclopedia_set_01__p0022  | uniforme  |    4889 |       0 |             -0.0222 |             1 |             0 |      0.002257  |         1.034 |         1.219 |      0.02008  |      0.01978  |               0.9963 |      1.439 |
| ph_book_encyclopedia_set_01__p0022  | gradiente |    5875 |       0 |              0.175  |             1 |             0 |      0.002679  |         1.247 |         2.262 |      0.01434  |      0.02349  |               0.9959 |      5.935 |
| ph_wine_bottles_01__p0017           | original  |    6773 |       0 |              0.3546 |             1 |             0 |      0.000706  |         1.173 |         4.065 |      0.01458  |      0.01129  |               0.9988 |      2.083 |
| ph_wine_bottles_01__p0017           | uniforme  |    6773 |       0 |              0.3546 |             1 |             0 |      0.000706  |         1.173 |         4.065 |      0.01458  |      0.01129  |               0.9988 |      2.152 |
| ph_wine_bottles_01__p0017           | gradiente |    3173 |       0 |             -0.3654 |             1 |             0 |      0.001679  |         1.837 |         2.847 |      0.01831  |      0.01266  |               0.9887 |      7.275 |
| xl_0f391faa36d823ed__p0025          | original  |    5086 |       0 |              0.0172 |             1 |             0 |      0.003007  |         1.228 |         2.071 |      0.01935  |      0.01856  |               0.9792 |      1.431 |
| xl_0f391faa36d823ed__p0025          | uniforme  |    5086 |       0 |              0.0172 |             1 |             0 |      0.003007  |         1.228 |         2.071 |      0.01935  |      0.01856  |               0.9792 |      1.423 |
| xl_0f391faa36d823ed__p0025          | gradiente |    6289 |       0 |              0.2578 |             1 |             0 |      0.004981  |         1.19  |         1.704 |      0.01199  |      0.02629  |               0.9816 |      4.983 |
| xl_00dc494274cf0ae8__p0004          | original  |    4422 |       0 |             -0.1156 |             1 |             0 |      0.0002167 |         1.129 |         1.234 |      0.005462 |      0.005489 |               0.9982 |      2.277 |
| xl_00dc494274cf0ae8__p0004          | uniforme  |    4422 |       0 |             -0.1156 |             1 |             0 |      0.0002167 |         1.129 |         1.234 |      0.005462 |      0.005489 |               0.9982 |      2.275 |
| xl_00dc494274cf0ae8__p0004          | gradiente |    8292 |       0 |              0.6584 |             1 |             0 |      0.0001015 |         1.234 |         1.975 |      0.00364  |      0.005709 |               0.9988 |     12.2   |
| xl_b517c313ab826a8d__p0008          | original  |    4892 |       0 |             -0.0216 |             1 |             0 |      0.001031  |         1.031 |         1.15  |      0.008716 |      0.008575 |               0.9955 |      1.295 |
| xl_b517c313ab826a8d__p0008          | uniforme  |    4892 |       0 |             -0.0216 |             1 |             0 |      0.001031  |         1.031 |         1.15  |      0.008716 |      0.008575 |               0.9955 |      1.299 |
| xl_b517c313ab826a8d__p0008          | gradiente |    6079 |       0 |              0.2158 |             1 |             0 |      0.001627  |         1.352 |         2.209 |      0.005708 |      0.01116  |               0.9951 |      4.846 |
| hbm_Skull___Realistic__p0001        | original  |    5318 |       0 |              0.0636 |             1 |             0 |      0.00088   |         1.233 |         1.605 |      0.01205  |      0.01036  |               0.9959 |      1.479 |
| hbm_Skull___Realistic__p0001        | uniforme  |    5318 |       0 |              0.0636 |             1 |             0 |      0.00088   |         1.233 |         1.605 |      0.01205  |      0.01036  |               0.9959 |      1.521 |
| hbm_Skull___Realistic__p0001        | gradiente |    6565 |       0 |              0.313  |             1 |             0 |      0.00121   |         1.302 |         2.466 |      0.008038 |      0.0151   |               0.9918 |      6.033 |
| hbm_GEO_body_female_stylized__p0000 | original  |    4447 |       0 |             -0.1106 |             1 |             0 |      0.001633  |         1.35  |         2.302 |      0.008685 |      0.009733 |               0.969  |      1.528 |
| hbm_GEO_body_female_stylized__p0000 | uniforme  |    4447 |       0 |             -0.1106 |             1 |             0 |      0.001633  |         1.35  |         2.302 |      0.008685 |      0.009733 |               0.969  |      1.485 |
| hbm_GEO_body_female_stylized__p0000 | gradiente |    4480 |       0 |             -0.104  |             1 |             0 |      0.00168   |         1.418 |         2.138 |      0.00556  |      0.01239  |               0.971  |      5.36  |

**[2026-10-08T22:56-06:00] Entrada nueva: Fase 2 completa** (reporte de fase: `reportes/fase2_reporte.md`).

Remallador: QuadriFlow modificado (enmienda E-008). Presupuestos en quads: [2000, 5000, 10000].

**Parámetros finales** (`config/fase2.yaml`): malla del grafo = QEM de la densa a 40,000 triángulos; vecindad de la etiqueta = 1-anillo de la cara del artista más cercana; radio de suavizado = 0.02 × diagonal (difusión de calor implícita, t = radio²); normalización = integral de la densidad sobre la superficie igual al presupuesto; CURV: ε = 1.0 (en 1/diagonal), |H| recortada al percentil 99; multiplicador de arista acotado a [0.25, 4.0].

**Mallas del grafo** (`metricas/fase2_grafos.csv`): 561 de 569 piezas con grafo válido; 8 excluidas por 'malla del grafo no válida' (por partición: {'train': 7, 'val': 1}). Vértices: mediana 20002; E95 grafo-densa máx. 0.0007. Piezas disponibles: train 390, val 85, test_proxy 86.

**Estadísticas de etiquetas por partición** (`metricas/fase2_etiquetas_estadisticas.csv`). Unidad: log de la densidad relativa a la uniforme. `min`/`max` = extremos sobre todas las piezas; `p05`, `mediana`, `p95` = mediana entre piezas del percentil dentro de cada pieza:

| particion   | mapa    |   n |     min |    p05 |   mediana |   p95 |   max |   salto_max_mediana |
|:------------|:--------|----:|--------:|-------:|----------:|------:|------:|--------------------:|
| test_proxy  | curv    |  86 |  -3.137 | -0.837 |     0.116 | 1.033 | 1.983 |               0.534 |
| test_proxy  | oraculo |  86 |  -3.579 | -0.979 |    -0.071 | 1.420 | 3.355 |               0.484 |
| train       | curv    | 390 | -29.424 | -0.670 |     0.109 | 0.917 | 2.567 |               0.701 |
| train       | oraculo | 390 | -36.883 | -0.804 |    -0.046 | 1.005 | 4.264 |               0.569 |
| val         | curv    |  85 |  -2.568 | -0.918 |     0.211 | 1.006 | 2.153 |               0.677 |
| val         | oraculo |  85 |  -3.423 | -0.744 |     0.013 | 0.966 | 3.952 |               0.375 |

**Verificador** (`config/fase2_verificador.yaml`): umbrales = percentil 99.5 (y 0.5 para el mínimo) de los mapas ORÁCULO de train, por holgura 1.25; log_min = -5.226, log_max = 4.841, salto_max = 5.747. Tasa de aceptación por tipo de mapa (`metricas/fase2_verificador.csv`):

| particion   | mapa    |   n |   aceptados |   tasa_aceptacion |   por debajo del límite mínimo |   por encima del límite máximo |   salto entre vecinos |
|:------------|:--------|----:|------------:|------------------:|-------------------------------:|-------------------------------:|----------------------:|
| test_proxy  | uni     |  86 |          86 |            1.0000 |                              0 |                              0 |                     0 |
| test_proxy  | curv    |  86 |          86 |            1.0000 |                              0 |                              0 |                     0 |
| test_proxy  | oraculo |  86 |          86 |            1.0000 |                              0 |                              0 |                     0 |
| train       | uni     | 390 |         390 |            1.0000 |                              0 |                              0 |                     0 |
| train       | curv    | 390 |         389 |            0.9974 |                              1 |                              0 |                     0 |
| train       | oraculo | 390 |         388 |            0.9949 |                              2 |                              0 |                     0 |
| val         | uni     |  85 |          85 |            1.0000 |                              0 |                              0 |                     0 |
| val         | curv    |  85 |          85 |            1.0000 |                              0 |                              0 |                     0 |
| val         | oraculo |  85 |          85 |            1.0000 |                              0 |                              0 |                     0 |

**Calibración del presupuesto y respuestas en val** (`metricas/fase2_calibracion_val.csv`, 765 corridas en orden aleatorizado; resumen en `metricas/fase2_calibracion_val_resumen.csv`). `dentro_tolerancia` = fracción con error de presupuesto ≤ 5 % en ≤ 6 iteraciones; `spearman` y `pendiente` = mediana entre piezas de la correlación de rangos y de la pendiente log-log entre densidad pedida y obtenida (1 / área de cada quad):

| mapa    |   presupuesto |   n |   dentro_tolerancia |   iter_media |   iter_max |   err_abs_mediana |   err_abs_max |   validas |   prop_quads |   regulares |   e95_mediana |   e95_media |   aspecto_q95 |   spearman |   pendiente |   seg_mediana |   fallos |
|:--------|--------------:|----:|--------------------:|-------------:|-----------:|------------------:|--------------:|----------:|-------------:|------------:|--------------:|------------:|--------------:|-----------:|------------:|--------------:|---------:|
| CURV    |          2000 |  85 |              0.7294 |        3.729 |          6 |            0.029  |        0.1705 |    0.9176 |            1 |      0.9791 |     0.001995  |    0.006515 |         2.452 |     0.7921 |      0.712  |        10.44  |        0 |
| CURV    |          5000 |  84 |              0.8333 |        3.155 |          6 |            0.0283 |        0.2558 |    0.9762 |            1 |      0.9898 |     0.00088   |    0.003717 |         2.23  |     0.8084 |      0.7156 |        24.22  |        1 |
| CURV    |         10000 |  85 |              0.7882 |        3.412 |          6 |            0.0337 |        0.2134 |    0.9529 |            1 |      0.9943 |     0.0004462 |    0.002031 |         2.262 |     0.7992 |      0.6851 |        69.24  |        0 |
| ORACULO |          2000 |  85 |              0.8471 |        3.071 |          6 |            0.029  |        0.2205 |    0.8824 |            1 |      0.9786 |     0.003155  |    0.008188 |         2.105 |     0.804  |      0.7548 |         9.834 |        0 |
| ORACULO |          5000 |  85 |              0.8118 |        3.435 |          6 |            0.0328 |        0.5168 |    0.9529 |            1 |      0.9889 |     0.001413  |    0.005333 |         2.027 |     0.8045 |      0.7666 |        34.29  |        0 |
| ORACULO |         10000 |  85 |              0.8118 |        3.2   |          6 |            0.0319 |        0.1898 |    0.9529 |            1 |      0.9934 |     0.0006833 |    0.003497 |         1.966 |     0.8232 |      0.7758 |        69.98  |        0 |
| UNI     |          2000 |  85 |              0.9176 |        2.671 |          6 |            0.0275 |        0.353  |    0.9529 |            1 |      0.983  |     0.00309   |    0.008416 |         1.67  |   nan      |    nan      |         1.807 |        0 |
| UNI     |          5000 |  84 |              0.9524 |        2.155 |          6 |            0.0258 |        0.0704 |    0.9048 |            1 |      0.9914 |     0.001419  |    0.005282 |         1.61  |   nan      |    nan      |         2.563 |        1 |
| UNI     |         10000 |  85 |              0.9412 |        2.318 |          6 |            0.0229 |        0.1202 |    0.9647 |            1 |      0.9956 |     0.0006788 |    0.001539 |         1.521 |   nan      |    nan      |        10.34  |        0 |

Fallos de ejecución: 2 de 765 ([{'id': 'ph_brass_candleholders__p0030', 'mapa': 'UNI', 'presupuesto': 5000, 'fallo': "excepción: ValueError('Probabilities contain NaN')"}, {'id': 'xl_056e48c4fb14d290__p0006', 'mapa': 'CURV', 'presupuesto': 5000, 'fallo': 'quadriflow código -6: Solve index map...'}]). Mallas no válidas entre las 763 terminadas: 46 ({'más de una componente': 34, 'aristas no manifold': 8, 'caras degeneradas': 28}). Uso del respaldo CURV por rechazo del verificador: 0 corridas.

**Contrastes pareados de E95 en val** (`metricas/fase2_val_contrastes_e95.csv`). Cociente = E95 del primer mapa / E95 del segundo, misma pieza y presupuesto. La prueba de Wilcoxon se hace sobre la mediana del log-cociente de cada grupo de identidad:

|   presupuesto | contraste       |   piezas |   grupos |   mediana_cambio_rel_pct |   media_geom_cociente |   frac_piezas_a_menor |   mediana_cociente_por_grupo |   frac_grupos_a_menor |   wilcoxon_p_por_grupo |
|--------------:|:----------------|---------:|---------:|-------------------------:|----------------------:|----------------------:|-----------------------------:|----------------------:|-----------------------:|
|          2000 | ORACULO vs CURV |       85 |       19 |                  32.9    |                1.392  |                0.2941 |                       1.271  |               0.1579  |              0.01407   |
|          2000 | CURV vs UNI     |       85 |       19 |                 -23.24   |                0.7185 |                0.7882 |                       0.7501 |               0.8947  |              0.004578  |
|          2000 | ORACULO vs UNI  |       85 |       19 |                  -6.579  |                1      |                0.5529 |                       0.8906 |               0.6316  |              0.5678    |
|          5000 | ORACULO vs CURV |       83 |       19 |                  42.07   |                1.523  |                0.1928 |                       1.226  |               0.2105  |              0.04937   |
|          5000 | CURV vs UNI     |       83 |       19 |                 -31.93   |                0.6359 |                0.8072 |                       0.6788 |               0.8947  |              0.0009651 |
|          5000 | ORACULO vs UNI  |       83 |       19 |                  -4.131  |                0.9688 |                0.5663 |                       0.952  |               0.6316  |              0.3321    |
|         10000 | ORACULO vs CURV |       85 |       19 |                  44.63   |                1.451  |                0.1529 |                       1.449  |               0.05263 |              7.629e-06 |
|         10000 | CURV vs UNI     |       85 |       19 |                 -28.66   |                0.7969 |                0.7647 |                       0.729  |               1       |              3.815e-06 |
|         10000 | ORACULO vs UNI  |       85 |       19 |                   0.6568 |                1.156  |                0.4706 |                       0.9698 |               0.5263  |              0.3525    |

Renders de 5 piezas de val (semilla 3; `metricas/fase2_renders_ids.csv`): `analisis/figuras/fase2_mapas_y_quads.png`.

**[2026-11-12T18:57-06:00] Entrada nueva (aclaración): sensibilidad de los contrastes de E95 a las mallas no válidas** (`metricas/fase2_val_contrastes_e95_sensibilidad.csv`). "todas" = las 763 corridas terminadas, como en la tabla original; "solo válidas" = excluye las 46 mallas no válidas (las piezas se emparejan solo si los dos mapas dieron malla válida).

| conjunto     |     B | contraste    |   piezas |   grupos |   cociente_mediano_grupo | p_wilcoxon   |
|:-------------|------:|:-------------|---------:|---------:|-------------------------:|:-------------|
| todas        |  2000 | ORACULO/CURV |       85 |       19 |                    1.271 | 0.0141       |
| todas        |  2000 | CURV/UNI     |       85 |       19 |                    0.75  | 0.0046       |
| todas        |  2000 | ORACULO/UNI  |       85 |       19 |                    0.891 | 0.5678       |
| todas        |  5000 | ORACULO/CURV |       83 |       19 |                    1.226 | 0.0494       |
| todas        |  5000 | CURV/UNI     |       83 |       19 |                    0.679 | 0.0010       |
| todas        |  5000 | ORACULO/UNI  |       83 |       19 |                    0.952 | 0.3321       |
| todas        | 10000 | ORACULO/CURV |       85 |       19 |                    1.449 | < 0.0001     |
| todas        | 10000 | CURV/UNI     |       85 |       19 |                    0.729 | < 0.0001     |
| todas        | 10000 | ORACULO/UNI  |       85 |       19 |                    0.97  | 0.3525       |
| solo válidas |  2000 | ORACULO/CURV |       72 |       16 |                    1.325 | 0.0739       |
| solo válidas |  2000 | CURV/UNI     |       72 |       16 |                    0.779 | 0.0076       |
| solo válidas |  2000 | ORACULO/UNI  |       72 |       16 |                    0.909 | 0.7057       |
| solo válidas |  5000 | ORACULO/CURV |       74 |       18 |                    1.24  | 0.0208       |
| solo válidas |  5000 | CURV/UNI     |       74 |       18 |                    0.675 | < 0.0001     |
| solo válidas |  5000 | ORACULO/UNI  |       74 |       18 |                    0.955 | 0.2837       |
| solo válidas | 10000 | ORACULO/CURV |       77 |       16 |                    1.447 | 0.0001       |
| solo válidas | 10000 | CURV/UNI     |       77 |       16 |                    0.732 | 0.0001       |
| solo válidas | 10000 | ORACULO/UNI  |       77 |       16 |                    0.993 | 0.7820       |

**[2026-11-24T16:49-06:00] Entrada nueva (aclaración): contrastes de E95 con corrección de Holm** (`metricas/fase2_val_contrastes_e95_holm.csv`). Mismos cálculos que `metricas/fase2_val_contrastes_e95.csv` ("todas", 763 corridas terminadas) y que la parte "solo válidas" de `metricas/fase2_val_contrastes_e95_sensibilidad.csv`. Cociente = E95 del primer mapa / E95 del segundo, misma pieza y presupuesto; mediana del log-cociente por grupo de identidad; Wilcoxon de rangos con signo, bilateral y exacto, sobre las medianas de grupo; Holm sobre los nueve contrastes de cada conjunto. Emparejamiento por tríos completos (ver la entrada de bitácora de esta fecha). Post hoc, en val.

| Contraste | Caras | Grupos | Cociente E95 (mediana por grupo) | p exacto | p Holm (9) | Grupos, solo válidas | Cociente, solo válidas | p exacto, solo válidas | p Holm (9), solo válidas |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| CURV/UNI | 2,000 | 19 | 0.750 | 0.0046 | 0.0275 | 16 | 0.779 | 0.0076 | 0.0458 |
| CURV/UNI | 5,000 | 19 | 0.679 | 9.7 × 10⁻⁴ | 0.0068 | 18 | 0.675 | 1.5 × 10⁻⁵ | 1.4 × 10⁻⁴ |
| CURV/UNI | 10,000 | 19 | 0.729 | 3.8 × 10⁻⁶ | 3.4 × 10⁻⁵ | 16 | 0.732 | 6.1 × 10⁻⁵ | 4.9 × 10⁻⁴ |
| ORÁCULO/CURV | 2,000 | 19 | 1.271 | 0.0141 | 0.0703 | 16 | 1.325 | 0.0739 | 0.2957 |
| ORÁCULO/CURV | 5,000 | 19 | 1.226 | 0.0494 | 0.1975 | 18 | 1.240 | 0.0208 | 0.1041 |
| ORÁCULO/CURV | 10,000 | 19 | 1.449 | 7.6 × 10⁻⁶ | 6.1 × 10⁻⁵ | 16 | 1.447 | 6.1 × 10⁻⁵ | 4.9 × 10⁻⁴ |
| ORÁCULO/UNI | 2,000 | 19 | 0.891 | 0.5678 | 0.9962 | 16 | 0.909 | 0.7057 | 1.0000 |
| ORÁCULO/UNI | 5,000 | 19 | 0.952 | 0.3321 | 0.9962 | 18 | 0.955 | 0.2837 | 0.8512 |
| ORÁCULO/UNI | 10,000 | 19 | 0.970 | 0.3525 | 0.9962 | 16 | 0.993 | 0.7820 | 1.0000 |

**[2026-11-24T16:49-06:00] Entrada nueva (aclaración): E95 por mapa y presupuesto** (`metricas/fase2_val_e95_descriptiva.csv`). Una E95 por pieza (unidades de la diagonal = 1, mostradas × 10⁻³); mediana y cuartiles entre piezas sobre las corridas terminadas, incluidas las mallas no válidas como en `metricas/fase2_calibracion_val_resumen.csv`. "Dentro de ±5 %" = |error de presupuesto| ≤ 0.05 entre las terminadas (coincide con `dentro_tolerancia`).

| Mapa | Caras | Terminadas / corridas | No válidas | E95 mediana (×10⁻³) | RIC (×10⁻³) | q25–q75 (×10⁻³) | Dentro de ±5 % |
|:--|--:|--:|--:|--:|--:|--:|--:|
| UNI | 2,000 | 85 / 85 | 4 | 3.090 | 5.493 | 2.174–7.667 | 91.8 % |
| UNI | 5,000 | 84 / 85 | 8 | 1.419 | 2.294 | 0.889–3.183 | 95.2 % |
| UNI | 10,000 | 85 / 85 | 3 | 0.679 | 0.630 | 0.438–1.068 | 94.1 % |
| CURV | 2,000 | 85 / 85 | 7 | 1.995 | 5.351 | 1.408–6.759 | 72.9 % |
| CURV | 5,000 | 84 / 85 | 2 | 0.880 | 0.821 | 0.581–1.402 | 83.3 % |
| CURV | 10,000 | 85 / 85 | 4 | 0.446 | 0.440 | 0.310–0.751 | 78.8 % |
| ORÁCULO | 2,000 | 85 / 85 | 10 | 3.155 | 5.775 | 1.939–7.713 | 84.7 % |
| ORÁCULO | 5,000 | 85 / 85 | 4 | 1.413 | 2.151 | 0.753–2.905 | 81.2 % |
| ORÁCULO | 10,000 | 85 / 85 | 4 | 0.683 | 0.805 | 0.375–1.180 | 81.2 % |

Figura (`analisis/figuras/fase2_mediana_oraculo_curv_10k.png`, 5,400 × 2,025 px, 300 ppp): pieza `xl_60fa4aa572f1ec49__p0008`, cociente E95 ORÁCULO/CURV a 10,000 caras = 1.4488 (mediana por grupo 1.4488); sus tres mallas de quads con la misma cámara y luz, alambre sobre sólido.

### Repetición corregida de la calibración de val (v2, 2026-11-25)

Tres semillas del remallador por condición (2,295 corridas) y calibrador de presupuesto nuevo. La corrida original no se modificó. Detalle, sensibilidades y rutas en `reportes/fase2_repeticion_v2.md`.

Contrastes de E95, solo mallas válidas (original: una semilla; v2: media de tres semillas):

| Contraste | Caras | Original: cociente | grupos | p | p Holm | v2: cociente | grupos | p | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 0.78 | 16 | 0.0076 | 0.0458 | 0.75 | 18 | 0.0539 | 0.2154 |
| CURV/UNI | 5,000 | 0.67 | 18 | 1.5e-05 | 1.4e-04 | 0.68 | 18 | 1.9e-04 | 0.0013 |
| CURV/UNI | 10,000 | 0.73 | 16 | 6.1e-05 | 4.9e-04 | 0.64 | 19 | 3.8e-06 | 3.4e-05 |
| ORÁCULO/CURV | 2,000 | 1.33 | 16 | 0.0739 | 0.2957 | 1.18 | 18 | 0.0066 | 0.0395 |
| ORÁCULO/CURV | 5,000 | 1.24 | 18 | 0.0208 | 0.1041 | 1.29 | 18 | 0.0120 | 0.0602 |
| ORÁCULO/CURV | 10,000 | 1.45 | 16 | 6.1e-05 | 4.9e-04 | 1.32 | 19 | 7.6e-06 | 6.1e-05 |
| ORÁCULO/UNI | 2,000 | 0.91 | 16 | 0.7057 | 1.0000 | 1.00 | 18 | 0.8986 | 0.8986 |
| ORÁCULO/UNI | 5,000 | 0.96 | 18 | 0.2837 | 0.8512 | 0.95 | 18 | 0.3038 | 0.6076 |
| ORÁCULO/UNI | 10,000 | 0.99 | 16 | 0.7820 | 1.0000 | 0.96 | 19 | 0.1819 | 0.5456 |

Descriptiva de v2 por mapa y presupuesto:

| Mapa | Caras | Corridas | Terminadas | No válidas | Anómalas | Dentro de ±5 % (original → v2) | Iteraciones medias | E95 mediana por pieza | Q25 | Q75 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UNI | 2,000 | 255 | 254 | 18 | 11 | 91.8 % → 93.7 % | 2.95 | 0.003268 | 0.002295 | 0.006585 |
| UNI | 5,000 | 255 | 255 | 18 | 16 | 95.2 % → 98.8 % | 2.20 | 0.001282 | 0.000894 | 0.002863 |
| UNI | 10,000 | 255 | 254 | 11 | 14 | 94.1 % → 96.9 % | 2.54 | 0.000723 | 0.000443 | 0.001459 |
| CURV | 2,000 | 255 | 254 | 20 | 25 | 72.9 % → 90.9 % | 3.84 | 0.001933 | 0.001342 | 0.004954 |
| CURV | 5,000 | 255 | 255 | 11 | 21 | 83.3 % → 91.4 % | 3.49 | 0.000905 | 0.000620 | 0.001557 |
| CURV | 10,000 | 255 | 254 | 11 | 14 | 78.8 % → 87.0 % | 3.73 | 0.000410 | 0.000297 | 0.000786 |
| ORÁCULO | 2,000 | 255 | 255 | 27 | 16 | 84.7 % → 91.0 % | 3.68 | 0.003714 | 0.001734 | 0.006998 |
| ORÁCULO | 5,000 | 255 | 254 | 12 | 17 | 81.2 % → 88.2 % | 3.75 | 0.001487 | 0.000735 | 0.002872 |
| ORÁCULO | 10,000 | 255 | 255 | 12 | 17 | 81.2 % → 91.0 % | 3.33 | 0.000738 | 0.000376 | 0.001190 |

Entre semillas, 151 de 2,139 corridas válidas tienen E95 mayor a 3 veces la mejor semilla de su condición; son mallas cerradas que dejan zonas del original sin cubrir y pasan el verificador.

Figura de v2 (2026-11-26): `analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png`, pieza `ph_fire_hydrant__p0044`, semilla 2, 10,000 caras, misma cámara e iluminación, alambre sobre sólido, 300 ppp. E95: UNI 0.000920, CURV 0.000576, ORÁCULO 0.000762; ORÁCULO/CURV 1.32 en esa semilla, 1.30 en la media de tres semillas (mediana por grupo 1.32). Elegida entre 48 piezas con las tres semillas válidas y no anómalas en los tres mapas (`scripts/fase2_render_mediana_v2.py`). Sustituye a la figura de la corrida original para ilustrar el cociente.

### Intervalos de confianza de los contrastes de v2 (2026-11-27)

IC 95 % de la mediana por grupo por bootstrap de grupos de identidad (percentil, 10,000 réplicas, semilla 20261127); Hodges–Lehmann del log-cociente convertido a cociente, con IC exacto de Wilcoxon (cobertura real 95.1 a 95.2 %). Datos en `metricas/fase2_val_v2_contrastes_ic.csv`.

Análisis principal (válidas, media de tres semillas):

| Contraste | Caras | Grupos | Cociente (mediana por grupo) | IC 95 % bootstrap | Hodges–Lehmann | IC 95 % exacto | p exacto | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 18 | 0.75 | 0.66 a 0.89 | 0.76 | 0.62 a 1.01 | 0.0539 | 0.2154 |
| CURV/UNI | 5,000 | 18 | 0.68 | 0.60 a 0.83 | 0.68 | 0.54 a 0.78 | 1.9e-04 | 0.0013 |
| CURV/UNI | 10,000 | 19 | 0.64 | 0.58 a 0.73 | 0.63 | 0.47 a 0.71 | 3.8e-06 | 3.4e-05 |
| ORÁCULO/CURV | 2,000 | 18 | 1.18 | 1.09 a 1.37 | 1.21 | 1.07 a 1.37 | 0.0066 | 0.0395 |
| ORÁCULO/CURV | 5,000 | 18 | 1.29 | 1.14 a 1.66 | 1.34 | 1.11 a 1.66 | 0.0120 | 0.0602 |
| ORÁCULO/CURV | 10,000 | 19 | 1.32 | 1.13 a 1.44 | 1.31 | 1.19 a 1.46 | 7.6e-06 | 6.1e-05 |
| ORÁCULO/UNI | 2,000 | 18 | 1.00 | 0.87 a 1.21 | 0.97 | 0.77 a 1.21 | 0.8986 | 0.8986 |
| ORÁCULO/UNI | 5,000 | 18 | 0.95 | 0.70 a 1.13 | 0.91 | 0.65 a 1.09 | 0.3038 | 0.6076 |
| ORÁCULO/UNI | 10,000 | 19 | 0.96 | 0.65 a 1.07 | 0.86 | 0.58 a 1.04 | 0.1819 | 0.5456 |

Todas las terminadas:

| Contraste | Caras | Grupos | Cociente (mediana por grupo) | IC 95 % bootstrap | Hodges–Lehmann | IC 95 % exacto | p exacto | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 19 | 0.74 | 0.65 a 0.88 | 0.75 | 0.62 a 0.90 | 0.0095 | 0.0473 |
| CURV/UNI | 5,000 | 19 | 0.72 | 0.60 a 0.83 | 0.68 | 0.44 a 0.80 | 1.3e-04 | 8.8e-04 |
| CURV/UNI | 10,000 | 19 | 0.64 | 0.58 a 0.73 | 0.63 | 0.45 a 0.72 | 3.8e-06 | 3.4e-05 |
| ORÁCULO/CURV | 2,000 | 19 | 1.19 | 1.08 a 1.46 | 1.22 | 1.06 a 1.40 | 0.0124 | 0.0494 |
| ORÁCULO/CURV | 5,000 | 19 | 1.30 | 1.19 a 1.66 | 1.35 | 1.15 a 1.63 | 0.0062 | 0.0371 |
| ORÁCULO/CURV | 10,000 | 19 | 1.33 | 1.13 a 1.45 | 1.32 | 1.19 a 1.47 | 3.8e-05 | 3.1e-04 |
| ORÁCULO/UNI | 2,000 | 19 | 1.03 | 0.88 a 1.16 | 0.98 | 0.71 a 1.20 | 0.9217 | 0.9217 |
| ORÁCULO/UNI | 5,000 | 19 | 0.97 | 0.61 a 1.15 | 0.91 | 0.64 a 1.11 | 0.3525 | 0.7049 |
| ORÁCULO/UNI | 10,000 | 19 | 0.93 | 0.64 a 1.07 | 0.87 | 0.56 a 1.07 | 0.2253 | 0.6760 |

ORÁCULO/CURV a 10,000 caras sin el grupo `xl_056e48c4fb14d290__p0002` (32 piezas): principal 1.29 (IC 1.13 a 1.46), 18 grupos, 52 piezas, p = 1.5e-5; todas las terminadas 1.33 (1.13 a 1.47), p = 7.6e-5 (`metricas/fase2_val_v2_sensibilidad_grupo_grande.csv`). Piezas por grupo en `metricas/fase2_val_v2_grupos.csv`.

Corrección de una cifra anexada el 2026-11-25: las corridas anómalas son 151 de 2,135 válidas con al menos otra semilla válida (no de 2,139; ese conteo incluía 4 corridas fallidas sin E95).

<!-- fin:fase2 -->

### Fase 3: Etapa A

**[2026-10-09T02:30-06:00] Entrada nueva: Fase 3 completa** (reporte de fase: `reportes/fase3_reporte.md`).

Diseño completamente aleatorizado: factor arquitectura ∈ {MLP, GCN, GraphSAGE, GAT}, 5 semillas por nivel = 20 corridas; la unidad experimental es la corrida. Datos: 388 grafos de train y 85 de val (≈ 20,000 vértices cada uno); `test_proxy` no se usó. Características: x, y, z, nx, ny, nz, H, K, log_area, log_presupuesto. Salida: log de la densidad; pérdida MSE; la predicción se renormaliza al presupuesto antes de comparar.

**Tabla completa de corridas** (`metricas/fase3_corridas.csv`; ρ y MAE por pieza en `metricas/fase3_por_pieza.csv`; curvas en `metricas/fase3_historial.csv`):

| arquitectura   |   semilla |   rho_val |   rho_val_por_grupo |   mae_val |   pct_mapas_validos |   mejor_epoca |   epocas |   segundos_total | dispositivo   |   hilos |   orden_ejecucion |
|:---------------|----------:|----------:|--------------------:|----------:|--------------------:|--------------:|---------:|-----------------:|:--------------|--------:|------------------:|
| GAT            |         0 |    0.5788 |              0.5767 |    0.4286 |            100.0000 |            65 |       80 |        2162.1819 | cpu           |       4 |                13 |
| GAT            |         1 |    0.5795 |              0.5770 |    0.4264 |            100.0000 |            25 |       80 |        2327.4411 | cpu           |       4 |                 9 |
| GAT            |         2 |    0.5823 |              0.5845 |    0.4237 |            100.0000 |            55 |       80 |        2295.9412 | cpu           |       4 |                 7 |
| GAT            |         3 |    0.5843 |              0.5868 |    0.4112 |            100.0000 |            75 |       80 |        2377.8881 | cpu           |       4 |                 1 |
| GAT            |         4 |    0.5830 |              0.5715 |    0.4175 |            100.0000 |            65 |       80 |        2322.4730 | cpu           |       4 |                 8 |
| GCN            |         0 |    0.5335 |              0.5202 |    0.4601 |            100.0000 |            20 |       80 |        1280.3680 | cpu           |       4 |                12 |
| GCN            |         1 |    0.5221 |              0.5075 |    0.4668 |            100.0000 |            25 |       80 |        1426.5280 | cpu           |       4 |                 0 |
| GCN            |         2 |    0.5315 |              0.5140 |    0.4611 |            100.0000 |            60 |       80 |        1426.8266 | cpu           |       4 |                 2 |
| GCN            |         3 |    0.5316 |              0.5251 |    0.4584 |            100.0000 |            45 |       80 |        1033.9206 | cpu           |       4 |                18 |
| GCN            |         4 |    0.5283 |              0.5093 |    0.4606 |            100.0000 |            65 |       80 |        1295.5569 | cpu           |       4 |                10 |
| MLP            |         0 |    0.4163 |              0.3997 |    0.5389 |            100.0000 |            15 |       80 |         384.4491 | cpu           |       4 |                 6 |
| MLP            |         1 |    0.4173 |              0.3995 |    0.5305 |            100.0000 |            25 |       80 |         358.2855 | cpu           |       4 |                19 |
| MLP            |         2 |    0.4171 |              0.4057 |    0.5265 |            100.0000 |            55 |       80 |         380.5771 | cpu           |       4 |                 4 |
| MLP            |         3 |    0.4139 |              0.4096 |    0.5188 |            100.0000 |            75 |       80 |         373.7535 | cpu           |       4 |                16 |
| MLP            |         4 |    0.4171 |              0.4044 |    0.5525 |            100.0000 |            40 |       80 |         376.0727 | cpu           |       4 |                17 |
| SAGE           |         0 |    0.5668 |              0.5391 |    0.4363 |            100.0000 |            80 |       80 |        1121.4874 | cpu           |       4 |                 3 |
| SAGE           |         1 |    0.5661 |              0.5377 |    0.4236 |            100.0000 |            60 |       80 |        1122.6325 | cpu           |       4 |                 5 |
| SAGE           |         2 |    0.5629 |              0.5317 |    0.4315 |            100.0000 |            70 |       80 |        1132.6251 | cpu           |       4 |                11 |
| SAGE           |         3 |    0.5735 |              0.5561 |    0.4280 |            100.0000 |            75 |       80 |        1099.6101 | cpu           |       4 |                14 |
| SAGE           |         4 |    0.5741 |              0.5490 |    0.4370 |            100.0000 |            70 |       80 |        1096.2966 | cpu           |       4 |                15 |

**Hiperparámetros probados y elegidos** (`metricas/fase3_busqueda.csv`; misma rejilla lr × ancho, 40 épocas, semilla 100, selección por ρ en val):

| arquitectura   |     lr |   ancho |   rho_val |   mae_val |   mejor_epoca |   segundos_total | elegido   |
|:---------------|-------:|--------:|----------:|----------:|--------------:|-----------------:|:----------|
| GAT            | 0.0010 |      64 |    0.5499 |    0.4475 |            35 |         779.0878 | False     |
| GAT            | 0.0010 |     128 |    0.5526 |    0.4485 |            40 |        1058.8010 | False     |
| GAT            | 0.0030 |      64 |    0.5587 |    0.4331 |            40 |         779.2119 | False     |
| GAT            | 0.0030 |     128 |    0.5757 |    0.4239 |            40 |         827.4212 | True      |
| GCN            | 0.0010 |      64 |    0.5149 |    0.4677 |            35 |         402.1924 | False     |
| GCN            | 0.0010 |     128 |    0.5221 |    0.4591 |            35 |         610.2936 | False     |
| GCN            | 0.0030 |      64 |    0.5213 |    0.4604 |            35 |         411.4463 | False     |
| GCN            | 0.0030 |     128 |    0.5232 |    0.4637 |            35 |         618.2090 | True      |
| MLP            | 0.0010 |      64 |    0.4102 |    0.5314 |            40 |         109.9227 | False     |
| MLP            | 0.0010 |     128 |    0.4104 |    0.5200 |            35 |         182.8352 | False     |
| MLP            | 0.0030 |      64 |    0.4124 |    0.5356 |            40 |         111.3222 | False     |
| MLP            | 0.0030 |     128 |    0.4126 |    0.5162 |            35 |         183.7258 | True      |
| SAGE           | 0.0010 |      64 |    0.5524 |    0.4490 |            40 |         325.1525 | False     |
| SAGE           | 0.0010 |     128 |    0.5489 |    0.4423 |            40 |         542.4607 | False     |
| SAGE           | 0.0030 |      64 |    0.5581 |    0.4391 |            40 |         335.5084 | False     |
| SAGE           | 0.0030 |     128 |    0.5601 |    0.4436 |            40 |         550.0943 | True      |

**Línea base** (`metricas/fase3_linea_base_curv.csv`): ρ de CURV contra la etiqueta en val = 0.5413 (media por pieza, n = 85); 0.5538 (media por grupo, n = 19).

**Resumen por arquitectura** (`metricas/fase3_resumen_arquitectura.csv`; IC al 95 % con t de Student sobre 5 semillas; `dif_vs_curv` = ρ media − ρ de CURV):

| arquitectura   |   n |   rho_media |   rho_s |   rho_ic95_inf |   rho_ic95_sup |   rho_por_grupo_media |   mae_media |   mae_s |   pct_mapas_validos |   minutos_media |   minutos_max |   dif_vs_curv |   dif_vs_curv_ic95_inf |   dif_vs_curv_ic95_sup |   parametros |
|:---------------|----:|------------:|--------:|---------------:|---------------:|----------------------:|------------:|--------:|--------------------:|----------------:|--------------:|--------------:|-----------------------:|-----------------------:|-------------:|
| GAT            |   5 |      0.5816 |  0.0023 |         0.5786 |         0.5845 |                0.5793 |      0.4215 |  0.0071 |            100.0000 |         38.2864 |       39.6315 |        0.0402 |                 0.0373 |                 0.0431 |        52097 |
| SAGE           |   5 |      0.5687 |  0.0049 |         0.5626 |         0.5747 |                0.5427 |      0.4313 |  0.0057 |            100.0000 |         18.5755 |       18.8771 |        0.0273 |                 0.0213 |                 0.0334 |       101505 |
| GCN            |   5 |      0.5294 |  0.0045 |         0.5238 |         0.5350 |                0.5152 |      0.4614 |  0.0032 |            100.0000 |         21.5440 |       23.7804 |       -0.0119 |                -0.0175 |                -0.0063 |        51073 |
| MLP            |   5 |      0.4163 |  0.0014 |         0.4146 |         0.4181 |                0.4038 |      0.5334 |  0.0129 |            100.0000 |          6.2438 |        6.4075 |       -0.1250 |                -0.1267 |                -0.1232 |        51073 |

**Salidas estadísticas sin interpretar** (`metricas/fase3_estadistica.json`, `metricas/fase3_tukey.csv`):

ANOVA de un factor sobre ρ:

| Source       |          SS |   DF |         MS |       F |         p_unc |        np2 |
|:-------------|------------:|-----:|-----------:|--------:|--------------:|-----------:|
| arquitectura | 0.0846297   |    3 | 0.0282099  | 2184.62 |   4.12661e-21 |   0.997565 |
| Within       | 0.000206607 |   16 | 1.2913e-05 |  nan    | nan           | nan        |

η² = 0.9976; ω² = 0.9970. Normalidad de residuos (Shapiro-Wilk): W = 0.9688, p = 0.7303. Homogeneidad de varianzas (Levene, centrado en la mediana): W = 1.0468, p = 0.3989. Kruskal-Wallis: H = 17.857, p = 0.00047. ANOVA de Welch: F = 6126.3, p = 0.

Tukey HSD (α = 0.05; `meandiff` = grupo2 − grupo1; d de Cohen con la desviación residual del ANOVA):

| group1   | group2   |   meandiff |   p-adj |   lower |   upper | reject   |   d_cohen |
|:---------|:---------|-----------:|--------:|--------:|--------:|:---------|----------:|
| GAT      | GCN      |    -0.0521 |  0.0000 | -0.0586 | -0.0456 | True     |  -14.4986 |
| GAT      | MLP      |    -0.1652 |  0.0000 | -0.1717 | -0.1587 | True     |  -45.9724 |
| GAT      | SAGE     |    -0.0129 |  0.0002 | -0.0194 | -0.0064 | True     |   -3.5899 |
| GCN      | MLP      |    -0.1131 |  0.0000 | -0.1196 | -0.1066 | True     |  -31.4738 |
| GCN      | SAGE     |     0.0393 |  0.0000 |  0.0328 |  0.0458 | True     |   10.9365 |
| MLP      | SAGE     |     0.1523 |  0.0000 |  0.1458 |  0.1588 | True     |   42.3825 |

Modelo congelado contra CURV, pieza a pieza en val: diferencia media de ρ = 0.0429; fracción de piezas con ρ_GNN > ρ_CURV = 0.494; por grupo: diferencia media = 0.0330, fracción de grupos con GNN mayor = 0.474, Wilcoxon p = 0.5678 (n = 19 grupos).

**Modelo congelado** (`ejecuciones/congelado/`): arquitectura GAT, corrida `final_GAT_s3`, época 75, ρ_val = 0.5843, MAE_val = 0.4112; pesos `ejecuciones/congelado/pesos.pt` (SHA-256 `f8b74f79e9f480d617f6d9d24c1f9e061913d257da7b3bca2480666bd1f14d56`); configuración y normalización en `ejecuciones/congelado/config.yaml`.

Figuras: `analisis/figuras/fase3_rho_por_arquitectura.png`, `analisis/figuras/fase3_residuos.png`.

**[2026-10-09T09:00-06:00] Entrada nueva: piezas de la comparación visual** (val, 5,000 quads; `metricas/comparacion_reporte.csv`; imágenes en `resultados/imagenes/`). Ilustrativo, no inferencial.

| id                                 |   tri_densa |   quads_base |   e95_base |   quads_gnn |   e95_gnn | respaldo_gnn   |
|:-----------------------------------|------------:|-------------:|-----------:|------------:|----------:|:---------------|
| xl_3a0c57d5b1e3c320__p0213         |      150812 |    4900.0000 |     0.0188 |        4963 |    0.0029 | False          |
| xl_056e48c4fb14d290__p0010         |      150376 |    4845.0000 |     0.0007 |        5001 |    0.0006 | False          |
| xl_3a0c57d5b1e3c320__p0148         |      151112 |    5113.0000 |     0.0362 |        4756 |    0.0012 | False          |
| ph_fire_hydrant__p0049             |      149988 |    4924.0000 |     0.0014 |        5025 |    0.0010 | False          |
| ph_modular_pipes_plastic_01__p0001 |      195828 |    5093.0000 |     0.0020 |        4786 |    0.0021 | False          |
| xl_3a0c57d5b1e3c320__p0153         |      150208 |    5005.0000 |     0.0006 |        5247 |    0.0004 | False          |

**[2026-10-09T09:03-06:00] Entrada nueva: comparación visual de remalladores** (val, 6 piezas; `metricas/comparacion_remalladores.csv`). Ilustrativo.

| id                                 | remallador      |      caras |   prop_quads |      e95 |   valida | fallo                                               |
|:-----------------------------------|:----------------|-----------:|-------------:|---------:|---------:|:----------------------------------------------------|
| xl_3a0c57d5b1e3c320__p0213         | triangulos_cgal |  9914.0000 |       0.0000 |   0.0036 |   1.0000 | nan                                                 |
| xl_056e48c4fb14d290__p0010         | triangulos_cgal |  9984.0000 |       0.0000 |   0.0006 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0148         | triangulos_cgal |  9844.0000 |       0.0000 |   0.0034 |   1.0000 | nan                                                 |
| ph_fire_hydrant__p0049             | triangulos_cgal |  9922.0000 |       0.0000 |   0.0018 |   1.0000 | nan                                                 |
| ph_modular_pipes_plastic_01__p0001 | triangulos_cgal | 10002.0000 |       0.0000 |   0.0032 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0153         | triangulos_cgal |  9994.0000 |       0.0000 |   0.0005 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0213         | quads_gmsh      |   nan      |     nan      | nan      | nan      | Wrong topology of boundary mesh for parametrization |
| xl_056e48c4fb14d290__p0010         | quads_gmsh      |  5266.0000 |       0.9992 |   0.0028 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0148         | quads_gmsh      |   nan      |     nan      | nan      | nan      | Wrong topology of boundary mesh for parametrization |
| ph_fire_hydrant__p0049             | quads_gmsh      |   nan      |     nan      | nan      | nan      | 1D mesh cannot be divided by 2                      |
| ph_modular_pipes_plastic_01__p0001 | quads_gmsh      |  5603.0000 |       0.9996 |   0.0081 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0153         | quads_gmsh      |  5807.0000 |       0.9990 |   0.0022 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0213         | quadriflow_base |  4900.0000 |       1.0000 |   0.0188 |   1.0000 | nan                                                 |
| xl_056e48c4fb14d290__p0010         | quadriflow_base |  4845.0000 |       1.0000 |   0.0007 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0148         | quadriflow_base |  5113.0000 |       1.0000 |   0.0362 |   1.0000 | nan                                                 |
| ph_fire_hydrant__p0049             | quadriflow_base |  4924.0000 |       1.0000 |   0.0014 |   1.0000 | nan                                                 |
| ph_modular_pipes_plastic_01__p0001 | quadriflow_base |  5093.0000 |       1.0000 |   0.0020 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0153         | quadriflow_base |  5005.0000 |       1.0000 |   0.0006 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0213         | quadriflow_gnn  |  4963.0000 |       1.0000 |   0.0029 |   1.0000 | nan                                                 |
| xl_056e48c4fb14d290__p0010         | quadriflow_gnn  |  5001.0000 |       1.0000 |   0.0006 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0148         | quadriflow_gnn  |  4756.0000 |       1.0000 |   0.0012 |   1.0000 | nan                                                 |
| ph_fire_hydrant__p0049             | quadriflow_gnn  |  5025.0000 |       1.0000 |   0.0010 |   1.0000 | nan                                                 |
| ph_modular_pipes_plastic_01__p0001 | quadriflow_gnn  |  4786.0000 |       1.0000 |   0.0021 |   1.0000 | nan                                                 |
| xl_3a0c57d5b1e3c320__p0153         | quadriflow_gnn  |  5247.0000 |       1.0000 |   0.0004 |   1.0000 | nan                                                 |

<!-- fin:fase3 -->

### Fase 4: Etapa B

<!-- fin:fase4 -->

## 3. Inventario de archivos

| ruta | tipo | fase | descripción | hash SHA-256 |
|---|---|---|---|---|
| `environment.lock` | YAML | 0 | versiones del entorno y prueba MPS | `d634b799fd5fdb3cd1c70d495b4c9657aa36fe8c4f08c72624b37a665b8a66be` |
| `pip_freeze.txt` | texto | 0 | pip freeze del venv | `59e7165eadbf50b7ccaf9525e18ee17d49488369bf0ae014f05659f11160b883` |
| `documentacion/protocolo_original.md` | Markdown | 0 | protocolo recibido (copia) | `e725bee873b341550a215d454d59609d24e971ba58c40b806be6c2a007011c83` |
| `config/entorno.yaml` | YAML | 0 | rutas de herramientas | `3ff91fef18c1ed9c152d9e3e71e522c100bb59c20873e15325e07a54b8ad7e6d` |
| `config/fase0.yaml` | YAML | 0 | parámetros y semillas de la Fase 0 | `21510e2fbd9205b7079e2f7fd2634cad20bd2ca5953ec0c76de7a32b34d800cf` |
| `cpp/remesh_sizing/main.cpp` | C++ | 0 | remallador con campo de tamaño | `255e3b86e792b781e1fecd2184c9f95fe0e8af2b666067f7ec88e8fe03540386` |
| `src/piloto/metricas.py` | Python | 0 | métricas v1.0 | `a2ad2b67738e70ed4dcb40ffbb5c81e90c1a7a84e9c39d9f565b84bfa7e72c37` |
| `scripts/fase0.py` | Python | 0 | corridas de la Fase 0 | `2b08b742503f04e22f4ec09c2acc1c9263e797f7db0050b61b333c849a197e3d` |
| `ejecuciones/fase0_log.txt` | log | 0 | salida de la corrida | `0b6dacbf5b23814bce29993d10d4078f069ce436c3f1f5a291971d4ead78035a` |
| `metricas/fase0_mallas_prueba.csv` | CSV | 0 | mallas de prueba, validez y hashes | `2083af19e71277f0efe905750ea5c2a9fedb950ec77a5935f3219bbea505176a` |
| `metricas/fase0_calibracion.csv` | CSV | 0 | calibración, 45 mediciones | `c0262b27c240322769ba96fcdd4ff3ed643e6b057a6264a92fb90142b017b68f` |
| `metricas/fase0_calibracion_regresion.json` | JSON | 0 | regresión global y por malla | `00179c32219525aa32c5a567c2ac870c7ed5f7c42d0fc3f9926771e845e284f6` |
| `metricas/fase0_repetibilidad.csv` | CSV | 0 | repetibilidad, 120 mediciones | `b9343651045f19e81fe6160e31e23329b0fbc167baa58c571c124d99ec95f2f2` |
| `metricas/fase0_repetibilidad_resumen.csv` | CSV | 0 | media, s, CV y tiempo por malla × N | `731ac96ef89d225f5f2539daaad166fe6ea9148927252b7bc7dfd474455eda15` |
| `metricas/fase0_repetibilidad_seleccion.json` | JSON | 0 | criterio y N seleccionado | `6fd2cf5b3c3f9f5cbc1d4a3815e71be7b1127c55d20d290c99a07ae215b7c15f` |
| `metricas/fase0_reproducibilidad.csv` | CSV | 0 | propio vs. pymeshlab, 15 pares | `68542c0fe98da8221ad0b55c6923725e21d8f00f5cf63ceb6611e36301cb2586` |
| `metricas/fase0_reproducibilidad_resumen.json` | JSON | 0 | resumen de diferencias | `dd0186db249f2939a18e660b38ec349edac3e78f5f2bd87a571bb4974b073269` |
| `metricas/fase0_humo_remesh.csv` | CSV | 0 | prueba de humo del remallador | `ce8c38a756ed431cc387f2f579605da358a0353c37a9574576a2449c7924b98c` |
| `metricas/fase0_tiempos.json` | JSON | 0 | tiempos por paso | `abe61c76f44d737d5d7d318f5acc4304e51402e2740c3ee78165ab1d52f58e85` |
| `analisis/figuras/fase0_calibracion.png` | figura | 0 | ajuste y residuos | `4b6a11e8d66fe749a654be220df108cd7f86c970e79b4197097866975dc96f81` |
| `analisis/figuras/fase0_repetibilidad.png` | figura | 0 | CV y tiempo vs. N | `841826232f019fc991aeadd5c7af87b46cae7ae09f3f16b600f1546eaa2e12a8` |
| `analisis/figuras/fase0_reproducibilidad.png` | figura | 0 | propio vs. pymeshlab | `6c4d49d9744471c0f419a2502f80f0d3bf0d790911eb1707adbcd61d0566ad02` |
| `analisis/fase0_reporte.md` | Markdown | 0 | reporte de la fase | `d27650bb02b784f049811c0315bb8b663b17855fb897951d72461b8b9c306392` |
| `config/metricas.yaml` | YAML | 0→1 | N de muestras congelado | `fd0e9faa3a802f48ad17b8aca627e1e2e98e5ab91c945e372c0d81e6710e23ec` |
| `documentacion/enmiendas.md` | Markdown | 0→1 | enmiendas al protocolo | `19426bd52923f314f2d60442a107a55ccbd4dff34745ae11fd95064be2be1095` |
| `config/fase1.yaml` | YAML | 1 | filtros y semillas de la Fase 1 | `5b28d5d591a55bcaf2f261e139f7954a0584923661601d4bd8ff072305c22d81` |
| `grupos/candidatos_anotacion.csv.gz` | CSV | 1 | 178,219 candidatos tras filtros de anotación | `a7a1b7dae32134c1763658f71fe1d0e31e471c6cb386d638559adfd6c791aeb8` |
| `metricas/fase1_embudo_previo.csv` | CSV | 1 | conteo por filtro | `3caf3e80e3c73d9e3c2128dbb40ecc54eae3e540410b5fb97a7970ec7db715be` |
| `metricas/fase1_lote50.csv` | CSV | 1 | lote piloto, con hashes de GLB | `59a001e97f9fa367f2c2b56bbda3c31de0b36f602003080c566df1d86280a40a` |
| `metricas/fase1_lote50_resumen.json` | JSON | 1 | resumen del lote | `ed249db67e22c5ee0ef5a83e706b0e7838fc77de7d91c0de7f08fc45ebdc8360` |
| `scripts/fase1_lote50.py` | Python | 1 | embudo y lote | `952b3111309b6a0186109fe96d3fbce108560b2c63741d9e36b42a319155cab0` |
| `src/blender/quads_proxy.py` | Python (Blender) | 1 | proxy de quads | `1dca2cbac21bfc5ad41a41fb203805c00816622c4d348c905e6f44753a4b1630` |
| `ejecuciones/fase1_lote50_log.txt` | log | 1 | salida de la corrida | `a3f67dd00bdd8b3ae71686a53c14e9cf6ae1110eb04d1f598712b3e6220b7376` |
| `reportes/fase0_reporte.md` | Markdown | 0 | reporte de la fase (reubicado; sustituye a `analisis/fase0_reporte.md`) | `1b03565a39f71828ddcc14484f4c0c7457139616b837837e6b9d68f3a9454300` |
| `metricas/fase0_sesgo_n.csv` | CSV | 0 (C0) | sesgo de E95 por N | `461f32a6af5a9b61ca68cc7a18761f64d4c1b18fdcb4b6658e87766f43154dad` |
| `scripts/fase0_sesgo_n.py` | Python | 0 (C0) | cálculo del sesgo | `c8001b39e57660b608750ce0b322cea6c78787739e823f710c293e52c77ab60e` |
| `metricas/fase1_embudo_previo_v2.csv` | CSV | 1 (C1) | embudo v2 con columna score==3 | `8616c2a50a43652105a478dd5bc3db6c5f34d854c3f3a3c229023d8b45005c76` |
| `grupos/candidatos_anotacion_v2.csv.gz` | CSV | 1 (C1) | 155,549 candidatos v2 | `51768cbcf8cc9ab8c44c598db33e06ae619ba03cd0cf2027afb47d3cc9055dc6` |
| `scripts/fase1_embudo_v2.py` | Python | 1 (C1) | embudo v2 | `a7d9f9b7f86e6a1089bdff4b101701e79361d9c22cbd0c0425dcf39297439b12` |
| `metricas/fase1_lote50_v2.csv` | CSV | 1 (C2) | lote 1 con componente principal, reparaciones y proxy | `163838c336dbdf1d2591cbd243f5e7dcb0a89a433d9f6f3f51e173eac8461736` |
| `metricas/fase1_sensibilidad_componentes.csv` | CSV | 1 (C2) | sensibilidad del umbral de área | `c142ee734aa742b908eb79afab6bb9e763ac6b53d3f12f9523a908f26cd6e5ff` |
| `src/piloto/componentes.py` | Python | 1 (C2) | componente principal y reparación | `cd14248f7ec0d15f4c43a19865770aa39577ec5cfbc764e62483603421119f6b` |
| `src/blender/quads_proxy_malla.py` | Python (Blender) | 1 (C2) | proxy sobre mallas limpias | `94c9e9073e85c88f03db67d3d2491bf008a027908d5657abb0bd7e7ad754f37f` |
| `scripts/fase1_sensibilidad_componentes.py` | Python | 1 (C2) | corrida C2 | `8121ed6948b3de3cc8544cd8b630c64774d3b01ad3c5139d00f598858167837f` |
| `referencias/control_quads/metadatos.yaml` | YAML | 1 (C2) | plantilla del control positivo P1 | `4393f93a6b9bdc521280a1acaff209a9d41e91738a5280535e7065a3e808251d` |
| `config/fase1_proxy.yaml` | YAML | 1 (C3) | parámetros de la calibración | `d67b7ceb9f0ed8c9bfbe3eaa217a657f40e27f8e9f07a60aaab777e698abaa9a` |
| `metricas/fase1_calibracion_proxy.csv` | CSV | 1 (C3) | proxy por malla × configuración | `fed4fd8d724da62969ace922079921288d8e264a59486e98472080474bcc0010` |
| `metricas/fase1_calibracion_proxy_resumen.json` | JSON | 1 (C3) | AUC, Youden, IC, Wilcoxon | `45e66730b0fa8266ccb4e4693666d3f5a089e71f155caaac00cc237468fb171e` |
| `analisis/figuras/fase1_proxy_distribuciones.png` | figura | 1 (C3) | distribuciones por grupo | `f0126fb7dd3e1c1356863c1a615a54ead2f7745fd506129b740c20cec8cb4dad` |
| `analisis/figuras/fase1_proxy_roc.png` | figura | 1 (C3) | curvas ROC | `2f75bab6eb69261dca1fc4d14f89cb1be6daeb2ef866360ea1fe201f540c2f1e` |
| `scripts/fase1_calibracion_proxy.py` | Python | 1 (C3) | corrida C3 | `57038de55a4030e45f6d60c802dbbab41a8355412fc71e78e33f88d809b66190` |
| `src/blender/generar_quads_sinteticos.py` | Python (Blender) | 1 (C3) | generador del grupo P2 | `db686dff53d01d68245a9a0108c4966c6c5833aced4d3410c726d6de7e016653` |
| `src/piloto/estadistica.py` | Python | 1 (C3) | AUC, Youden, bootstrap, Wilson | `0aab118c5fef953ed0c6169459bf258139a5deacb916212479159dab3871b8c2` |
| `derivados/fase1/proxy/P2/manifiesto.json` | JSON | 1 (C3) | recetas y conteos de las 20 sintéticas (no versionado) | `be3255559edd5b8b94fcb4c6af98afb24cf81774686f02771e46abc7d5333428` |
| `config/fase1_fuentes_quads.yaml` | YAML | 1 (E-006) | fuentes y filtros (E-006) | `e6fbd05b55b1ff727e44f4912f91756096a38b105ffa418fb841069d1f9d4321` |
| `grupos/fuentes_quads_manifiesto.csv` | CSV | 1 (E-006) | originales descargados: hash, licencia, autor, URL | `d33f42a3303862f8074138a478860f5efa21f1eb090102a2ec8e7d15e3c7f3ab` |
| `metricas/fase1_fuentes_quads.csv` | CSV | 1 (E-006) | filtros por malla, 3 fuentes | `31918bc21840d05340f88df41309062bf4277db7ba7ad92bb2aa028f6493ae9a` |
| `metricas/fase1_fuentes_quads_resumen.json` | JSON | 1 (E-006) | rendimiento por fuente | `aecce1c3dd17e33560b650769744a5201005862157e9704083c041e4520fc410` |
| `metricas/fase1_polyhaven_por_objeto.csv` | CSV | 1 (E-006) | variante por objeto | `97a9dde3ca430d5d622e5da789322c5372215a706bc219a99aa6605b4d56398d` |
| `metricas/fase1_polyhaven_por_objeto_resumen.json` | JSON | 1 (E-006) | resumen de la variante | `462c50ad7da7f85d370870c93e1b87334586693c9b7c30d9a4ec13daa5809865` |
| `metricas/fase1_xl_embudo.json` | JSON | 1 (E-006) | embudo de Objaverse-XL | `0ffcd532e3b1b9b578518960cbe1920f5a50bc91fbba6a97fc86bca7d7a3b40d` |
| `src/piloto/poligonal.py` | Python | 1 (E-006) | flujo para mallas poligonales | `8cdf6e20b61b4363d88ffa10d701d3c16b7961fce0577ec611b609a06958d1a6` |
| `src/blender/importar_poligonal.py` | Python (Blender) | 1 (E-006) | importación sin triangular | `31f957d21ae3e26fa915dae9c2b28c5dce954498ab1aa6f42e8a5d03c19eba72` |
| `scripts/fase1_fuentes_descarga.py` | Python | 1 (E-006) | descarga | `a35ac2c7a85dc50f151544c327a3383002c9fea80496de6118a4f42f34273bb2` |
| `scripts/fase1_fuentes_analisis.py` | Python | 1 (E-006) | análisis | `73c33697df2a6c4563a5d7b3ee25601b0a391ed28c4cac8dfdab16bc0423c45d` |
| `originales/polyhaven/assets_api.json` | JSON | 1 (E-006) | respuesta de la API de Poly Haven | `3ef364312ad76ac3b61fd5f4c2ae87015f013a226ec5770e5b1f27ca791e7d0d` |
| `grupos/identidad.csv` | CSV | 1 | piezas usables: grupo, partición, procedencia, hashes | `4d33fc46bdd1f1692b60f3993b6f89339dba60a9f91616c032b02557303085ae` |
| `particiones/train.csv` | CSV | 1 | partición train | `635f3644a50690c827f2cecce25486a936aabc61ab07e148332ba86eb5d6067c` |
| `particiones/val.csv` | CSV | 1 | partición val | `ab0d48590419eedb6b53526ea05a5714bf48a66f633dd1b9ad922aa25a2e5a7f` |
| `particiones/test_proxy.csv` | CSV | 1 | partición test_proxy | `94a0df11d9ef4d8112731405b2afca95255dfdd88d9b660fb0362fd3f8d62936` |
| `grupos/piezas.csv` | CSV | 1 | piezas evaluadas | `c21a3b30f132d10ad6e8a4d02fe519538899e553950d28ff8a99d852e1a2f21c` |
| `grupos/piezas_densas.csv` | CSV | 1 | mallas densas y exclusiones | `2b4cfde275c8592c9e5bcb02686a5c85bf33a629e772a81532e1703b5ec44412` |
| `grupos/xl_descargas.csv` | CSV | 1 | descargas de Objaverse-XL | `582e27425a37ded74cc36b8fd8cce02d8436b9e7adb8de7712835b27df205d35` |
| `metricas/fase1_piezas_archivos.csv` | CSV | 1 | conteo de piezas por archivo | `4869bd43b36caa35e5d63511e18c2397cae072218bac4ce5dc90938749c98c91` |
| `metricas/fase1_particiones_resumen.json` | JSON | 1 | resumen de grupos y particiones | `6d9eb945c03573528cad6c61693afff0416b919f67051a918498bfd56cf91607` |
| `metricas/fase1_repetibilidad_reales.csv` | CSV | 1 | repetibilidad con mallas reales | `e6d3af2b4786765a648c690a0e9be4a3833532bd0a749eac9dfd58d7c2cd7955` |
| `metricas/fase1_repetibilidad_reales_resumen.csv` | CSV | 1 | CV y sesgo por malla × N | `d75fd873cd3162b0077815ba0b46e8a5a26596a6fb581cdd6c742a865580ac87` |
| `config/fase1_densa.yaml` | YAML | 1 | malla densa, grupos y particiones | `f17691d0d94b6d361b2f30678f66602e21af3758eb062307af1eb9eb57ec05f3` |
| `documentacion/diccionario_datos.md` | Markdown | 1 | diccionario de datos | `8fa31a402fb5e9f2da0f28548d51ee6c355da2de11d4e023ff518b58fc8fd5ba` |
| `referencias/reales/metadatos.yaml` | YAML | 1 | plantilla del conjunto real | `dd70cdc1a295ccd7a80438ac0655abee5b35cc6b72c4e7e9711ab770e338f9b6` |
| `analisis/figuras/fase1_inspeccion_piezas.png` | figura | 1 | renders de 5 usables y 5 excluidas | `46e9d3941b1b2e8c04eda653c75362f183fe3efa31c399220a08ac14382c65a4` |
| `src/piloto/grupos.py` | Python | 1 | grupos y particiones | `8bf62b4d226386f9d04202c04d28580d6eead74e4c7c967d36e256c2a1950eb3` |
| `src/blender/malla_densa.py` | Python (Blender) | 1 | Catmull-Clark + vóxeles | `7a5ffa777eb121787be59cf305b82e404c702d185b9b6c6fff92fde0cf82d327` |
| `reportes/fase1_reporte.md` | Markdown | 1 | reporte de la fase | `499b49e3f48a6cd366eaf00e028762e6903b1e9ad94a25bb89948916055761fd` |
| `src/piloto/remallado_quads.py` | Python | 2 (E-008) | remallado en quads con Gmsh | `4057d5196d27fa33722da720dac98cf66a33958ed61ed98bd14883cac13b8234` |
| `metricas/explora_quads_gmsh.csv` | CSV | 2 (E-008) | exploración en 8 piezas | `4d07c71baed494679b6f1fa123f598085a29b74e3c8d5e33682f0cf5783f6ec2` |
| `metricas/explora_quads_gmsh_variantes.csv` | CSV | 2 (E-008) | variantes en piezas fallidas | `203f4ebbefee88ff511c4c01617bde9069e50b00c00553c13887ff72ac8a0b90` |
| `resultados/exitos_y_problemas.md` | Markdown | 0–1 | balance de éxitos, problemas, enmiendas y decisiones abiertas | `c33ba5a4de9d3f7e4dc16c2599d408d6dd289ca031a15ec8a0e3789fc4e691a9` |
| `terceros/quadriflow_piloto.patch` | parche | 2 (E-008) | cambios a QuadriFlow | `cff17149d4780335ee2a79eaa262bde23270eb05393119201244f64b4ffaa11c` |
| `terceros/LEEME.md` | Markdown | 2 (E-008) | origen, parche y reconstrucción | `6c0894f23d4e8e7e0062a06cea34ed574217b2587ee12ba8295eda85c4b39a23` |
| `metricas/explora_quads_quadriflow.csv` | CSV | 2 (E-008) | exploración en 8 piezas × 3 modos | `c524ce29d5ed98742215c7d585fc7391219671dae2389c410ed1f4a766011bbf` |
| `resultados/exitos_y_problemas.md` | Markdown | 2 (E-008) | balance, con la actualización de QuadriFlow (hash nuevo) | `6ca631ef85403dc47531f384711d0b95b9be37399e6fed467a4929df2b78d71e` |
| `config/fase2.yaml` | YAML | 2 | parámetros de la Fase 2 | `5d1bb5f548b8bad3434f970af655f9f4d4f9661023903fa97e465e4bc50719d5` |
| `config/fase2_verificador.yaml` | YAML | 2 | umbrales del verificador (train) | `ac192099c0c428636f0577fb17019e3e42e1d7a9413c526d70caf09606fa74b2` |
| `metricas/fase2_grafos.csv` | CSV | 2 | mallas del grafo y estadísticos de mapas | `825715f779a2f814faeb7143b26811c6e78d9f490aadb4f402eb624ddb12b078` |
| `metricas/fase2_etiquetas_estadisticas.csv` | CSV | 2 | estadísticas de etiquetas | `e1c990922778b3eaeaa493450470b4f6c8882b2fa6f3039aa26392b512b1818a` |
| `metricas/fase2_verificador.csv` | CSV | 2 | aceptación por mapa y partición | `ecbe61ff97bf938ed4e16c23659ffc31fcf375c6d5c5cd8c7ed18cb656d275be` |
| `metricas/fase2_calibracion_val.csv` | CSV | 2 | 765 corridas en val | `f51ee6f1ec172d31f37421cad895491706a4e194b60180f6d1a287e67a3d8a50` |
| `metricas/fase2_calibracion_val_resumen.csv` | CSV | 2 | resumen por mapa × presupuesto | `7a1b461f75b9bd207a9f76917a6d6d9d91d0965172e1b34ed3f9ce2d8e046724` |
| `metricas/fase2_val_contrastes_e95.csv` | CSV | 2 | contrastes pareados de E95 | `32212cf5875972139a75db9461583da6b92e52884efd8b4d79f0b15365899cbf` |
| `analisis/figuras/fase2_mapas_y_quads.png` | figura | 2 | mapas y quads de 5 piezas | `c09f3175611f8d1b18fce9817054c90068ccee9c50b19a21865f6ff210fabf73` |
| `src/piloto/mapas.py` | Python | 2 | mapas y operadores | `b4d3039588ec1314c35b50da6c8db69c3f703f4ad03dd66607bc8d2f945177c9` |
| `src/piloto/etiquetas.py` | Python | 2 | etiqueta ORÁCULO | `dbf58952f0ba0abc2ee3b5404265f5607542b5957a41e7c2fd0eb338c871b7b0` |
| `src/piloto/verificacion.py` | Python | 2 | verificador | `44e4e8de06740b451a444d7c112b15061ea4ff4e35eb77a8f80fc0dc4bbaeab2` |
| `src/piloto/tamano.py` | Python | 2 | calibración del presupuesto | `28debe593ec6e043efa3cca71f98440c4d7e08d62c1088f5ca5c75a0593cf2a2` |
| `src/piloto/evaluacion.py` | Python | 2 | remallado + respuestas | `923965bd289121e098fcddd82523317f9167fc14e623d4a00a0193ab4f007e44` |
| `reportes/fase2_reporte.md` | Markdown | 2 | reporte de la fase | `39fdf471f71023098b8cb7d8d76017ec9db0092d354a75d38a0354a15b137d69` |
| `config/fase3.yaml` | YAML | 3 | diseño y parámetros | `96010b767a408b67e668dc1a12c620ed0d8b034b6dda196f47518f466fba532d` |
| `metricas/fase3_velocidad.csv` | CSV | 3 | velocidad por dispositivo | `3881741c0cdf789bdaffc7db86796492937672bc095d4d587eb096f5484691dd` |
| `metricas/fase3_dataset.json` | JSON | 3 | conjunto y normalización | `f0c2d48c6dcd1320dd8cf4aa40cf3d1104a795376d02a9ca7f27213a72d2a97e` |
| `metricas/fase3_busqueda.csv` | CSV | 3 | búsqueda de hiperparámetros | `d59d3a4e5c2ca4cc72b4fd975a3d55da61bb77bdf15913f223749e1cf094f748` |
| `metricas/fase3_corridas.csv` | CSV | 3 | 20 corridas finales | `e0a707244f8784468517b56a489b8c3cacb54cb12ace8038d6e58fb3b9dd330a` |
| `metricas/fase3_por_pieza.csv` | CSV | 3 | ρ y MAE por pieza y corrida | `ce747927e17cb23713276f8995a2f6b4bca7bac3f3a94fd850da73fd309fe1a7` |
| `metricas/fase3_historial.csv` | CSV | 3 | curvas de validación | `3a7b23f823e99cf3275c9dcdf31ac6c50884e4e2192397762bbe94d2e51522e2` |
| `metricas/fase3_linea_base_curv.csv` | CSV | 3 | ρ de CURV por pieza | `4d84b6ca855f4025c080e58e1e2ce10103859d71261af6ef8d9b6d4b62469c1c` |
| `metricas/fase3_resumen_arquitectura.csv` | CSV | 3 | resumen por arquitectura | `73d092eedfc0fbecbf15f6ed891143e5afc9fd3fbd0269e8b356bfcef1dce52f` |
| `metricas/fase3_tukey.csv` | CSV | 3 | Tukey HSD | `9b881c6748bb514ac3f016f8bf2918973aa49ca1f2ea7004dff3679d446caed8` |
| `metricas/fase3_estadistica.json` | JSON | 3 | ANOVA, supuestos, efectos | `1c4c2641caa573ddcbc91ef4bcdf7f838debcf302cce77d4d632c6498b24c7d2` |
| `ejecuciones/congelado/pesos.pt` | pesos | 3 | modelo congelado | `f8b74f79e9f480d617f6d9d24c1f9e061913d257da7b3bca2480666bd1f14d56` |
| `ejecuciones/congelado/config.yaml` | YAML | 3 | configuración del congelado | `f12fdc2c17f1ad1f15396197ad80db60fa8b70b4e7cefcf736151c04e8251402` |
| `analisis/figuras/fase3_rho_por_arquitectura.png` | figura | 3 | ρ por arquitectura y curvas | `4d2ec41c77f2207b5cfada93191e727d5cee3e3721f2c55a196b10d004d2fad2` |
| `analisis/figuras/fase3_residuos.png` | figura | 3 | residuos del ANOVA | `cbc91cee4c48748fea0af9c18c07a03680278256213c365c7a621d9c5b2a4115` |
| `src/piloto/entrenamiento.py` | Python | 3 | entrenamiento y evaluación | `daa12dd3e9f359919a060b254b3e8783ca2520f7c157cfb49493d944ba41a99c` |
| `src/piloto/modelos.py` | Python | 3 | arquitecturas | `70b6a1e852df23b6e4a464186bfb4e76d8c6798a5c4b93cb7f3c92a420a01603` |
| `reportes/fase3_reporte.md` | Markdown | 3 | reporte de la fase | `ff39fb3485934ad492a35b3b082469338abca846487522cd34bee0fabb34662c` |
| `resultados/imagenes/comparacion_todas.png` | figura | 3 | comparación de 6 piezas (alambre) | `3d6d7bb9230983a1be324faa2fa2cac5bea36f42c54f23414522bae29380b62c` |
| `metricas/comparacion_reporte.csv` | CSV | 3 | remallado con GNN de las 6 piezas | `8f16b5109c5562f5bfabe27f6b5a0fec41437117dd118742f9dbcbaae6da86ac` |
| `scripts/comparacion_reporte.py` | Python | 3 | genera las imágenes | `c91efcae12719db662b71f5dac97ba2c974cf220d0bcee8691b0691920e5c710` |
| `src/piloto/prediccion.py` | Python | 3 | inferencia con el modelo congelado | `b90ac80647fb92c0a89988661914ff2a7008d8c68f036030c5d5b17efb80ab2d` |
| `resultados/imagenes/remalladores_todas.png` | figura | 3 | 4 remalladores × 6 piezas | `bb9522ac253629e8a5e67c8172354088c6c5bb1977a0de1145ce4ecc4e7e9b64` |
| `metricas/comparacion_remalladores.csv` | CSV | 3 | métricas de la comparación | `2e217bd6e10fff6024224ae87bcd416ad51468a504b9d6e744b441b5523fc9b3` |
| `scripts/comparacion_remalladores.py` | Python | 3 | genera las imágenes | `21cb2cf28057ec3e2996843195c952a2e3416ae2eda532fe6dc815e032ddab9c` |
| `reporte/LEEME.md` | Markdown | 0–3 | índice del material para el reporte | `708491f3efbe291370414f0fd1415d97b456bed064c4cf8c6ee7045a03b67a25` |
| `reportes/LEEME.md` | Markdown | 0–3 | índice de la carpeta de reportes unificada (sustituye a `reporte/LEEME.md`) | `dae280847a9a46a6231b0ee7a083596aa03faf623e2c9d9c77434fd8a4da948b` |
| `metricas/fase2_val_contrastes_e95_sensibilidad.csv` | CSV | 2 (aclaración) | contrastes de E95 con y sin mallas no válidas | `bed7cb4772523680c59856397a8bbd76c3fcdfb7c92a81b9cc054d8dbb395a37` |
| `scripts/fase2_contrastes_holm.py` | Python | 2 (aclaración) | contrastes de E95 con Holm y tabla descriptiva | `43c733b9e03a89d292d588fbe50eeda45b0926652aaa1b7343d8f697e0ac5c4e` |
| `metricas/fase2_val_contrastes_e95_holm.csv` | CSV | 2 (aclaración) | nueve contrastes de E95 × {todas, solo válidas}: p exacto y p de Holm | `35c2deca2797e94a982e5f4cc46a826c7981315364927f6bc13cfad827606b2b` |
| `metricas/fase2_val_e95_descriptiva.csv` | CSV | 2 (aclaración) | E95 por mapa y presupuesto: mediana, cuartiles, corridas, no válidas, ±5 % | `7ee7c26f52b36a5636fec7a08703eb9796e8b95f0d91e1544fab216ed94099f7` |
| `src/blender/render_tripanel.py` | Python | 2 (aclaración) | render de varias mallas con una sola cámara, alambre sobre sólido | `994efcb9a7de5bbbd09e450d23703cb0fa4c5a1709efd6dc8041f076e87525a2` |
| `scripts/fase2_render_mediana.py` | Python | 2 (aclaración) | elige la pieza mediana ORÁCULO/CURV a 10k y arma la figura | `ac54b258c03f27cda793ca16b53dc22f38a87c6db864b99f3adb2a0411640e14` |
| `analisis/figuras/fase2_mediana_oraculo_curv_10k.png` | figura | 2 (aclaración) | pieza xl_60fa4aa572f1ec49__p0008: UNI, CURV y ORÁCULO a 10,000 caras, 300 ppp | `53137107889bbf79dd9c1f6b81929768d85ad3e56652244f3bc499cbf61ae73b` |
| `metricas/fase2_calibracion_val_v2.csv` | métricas | 2 | Corridas de la repetición v2 de val (2,295; 3 semillas) | `a3cd788498ae4e2685621381bfbb53f788a98d470c78d29bd893b4427938c9f6` |
| `metricas/fase2_val_v2_contrastes.csv` | métricas | 2 | Contrastes de E95 de v2: 9 contrastes × 8 análisis, con Holm | `42820834c161ac3e6d55620fba200e1abd718f87006c622c66818d731a594877` |
| `metricas/fase2_val_v2_descriptiva.csv` | métricas | 2 | Descriptiva de v2 por mapa × presupuesto | `08d17000b1b13b17b5499d69e219edb2ddc7526c31e95bd9cbc7ed4f800860d3` |
| `metricas/fase2_val_v2_ruido_semilla.csv` | métricas | 2 | Ruido del log E95 entre semillas | `f8cba91dc6241c908f7291b2d995a13ccdf36ace402333ba0252e70c68f685fd` |
| `metricas/fase2_val_v2_ruido_cociente.csv` | métricas | 2 | Ruido del cociente por pieza con una semilla | `fa19f3ab028522f665b71108214f9889b185093138d240df758db7e7d631d76c` |
| `config/fase2_v2.yaml` | configuración | 2 | Parámetros de la repetición v2 | `1d119f76b498ab42cef8ce60824a5f579a39971b460dbb00c9df5ac714087ad7` |
| `scripts/fase2_calibracion_val_v2.py` | código | 2 | Lanza la repetición v2 | `4dac72b19613b0947a350dbbc3c3e81ce64ec027962463ab3fd5ec1fb9c6240f` |
| `scripts/fase2_analisis_v2.py` | código | 2 | Análisis de la repetición v2 | `29394b5273cebf8e51fe8e61be38a201284d3a2fda4192c4b9588de1a4ccc9b3` |
| `reportes/fase2_repeticion_v2.md` | reporte | 2 | Revisión, cambios y resultados de v2 | `13af8c37d8a0152e345601e13debbb28f77beb1410120094984ae695c76f5b10` |
| `salidas/fase2_val_v2/` | mallas | 2 | Mallas remalladas de v2 por mapa/presupuesto/semilla (949 MB) | `n/a` |
| `analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png` | figura | 2 | Tres paneles UNI/CURV/ORÁCULO de ph_fire_hydrant__p0044 (v2, semilla 2, 10,000 caras) | `54db5ce6693ce67cd793202e81e63d9a55342a749e02b48ea4215850c7043715` |
| `scripts/fase2_render_mediana_v2.py` | código | 2 | Elige pieza y semilla con v2 y genera la figura | `ec914a92b9e90c57a117b0c6c05a99bb040051c51f7645e034515bb7ac85d9d6` |
| `metricas/fase2_val_v2_contrastes_ic.csv` | métricas | 2 | IC 95 % bootstrap y Hodges–Lehmann de los 9 contrastes de v2 (principal y todas las terminadas) | `7e48af1bddc6dfcb21927de3387dc8090a2ef17428b8a6881a9a48b8b23d6288` |
| `metricas/fase2_val_v2_grupos.csv` | métricas | 2 | Piezas por grupo de identidad en val | `ce65656cbec7977a9b657755fe683d0bfecb53632ecfca0483a60f71e5fbe81f` |
| `metricas/fase2_val_v2_sensibilidad_grupo_grande.csv` | métricas | 2 | ORÁCULO/CURV a 10,000 caras con y sin el grupo de 32 piezas | `06c39b0d7332b2044e2f8a34d1a0d20122ec4b3e711d361cfb10c019d9869124` |
| `scripts/fase2_v2_intervalos.py` | código | 2 | Genera los tres CSV anteriores | `6b387584355ce1050e1d19376929335ff577e1bef47d475650709a01d2d99f7f` |
<!-- fin:inventario -->

## 4. Pendientes y preguntas abiertas

- [2026-10-06T15:38-06:00] **N de muestras para E95 en las fases siguientes.** El criterio prefijado (CV < 1 %) lo cumple N = 10000 (CV máx. 0.907 %); con N = 100,000 el CV máx. es 0.270 % y el tiempo medio 0.043 s por evaluación en mallas de 20k caras. Requiere decisión de Iván: qué N fijar antes de la Fase 1.
- [2026-10-06T15:38-06:00] **Filtro de proporción de quads en Objaverse.** Objaverse 1.0 se distribuye en GLB (glTF solo almacena triángulos). Se verificará con el lote de 50 de la Fase 1; si se confirma, requiere decisión de Iván/directores.
- [2026-10-06T15:38-06:00] **Mallas de calibración.** La Fase 0 usó mallas procedurales suaves; no se ha repetido sobre mallas de Objaverse (no descargadas aún).

- [2026-10-06T15:54-06:00] **Resuelto (E-001):** N de muestras de E95 = 100,000, aprobado por Iván.
- [2026-10-06T15:54-06:00] **Filtro de quads: confirmado que no es aplicable tal cual.** En el lote de 50, el 100 % de las caras importadas de los GLB son triángulos. Requiere decisión de Iván/directores sobre cómo sustituirlo (proxy tris-to-quads, fuentes originales de Sketchfab, o eliminarlo).
- [2026-10-06T15:54-06:00] **Filtro de una sola componente:** lo cumplen 8/50 mallas del lote; junto con el proxy de quads y el rango de caras, 2/50. Requiere decisión: mantenerlo estricto (y descargar del orden de decenas de miles de GLB para llegar a 500–1,500) o redefinirlo.
- [2026-10-06T15:54-06:00] **Definición de 'calidad alta':** se usó `score >= 2`; alternativa `score == 3`. Pendiente de confirmar.

- [2026-10-06T16:05-06:00] **Resuelto (E-003):** se excluye `style == "scanned"`. **Resuelto (C4):** calidad se mantiene en `score >= 2`.
- [2026-10-06T16:05-06:00] **Parcialmente resuelto (E-004):** "una sola componente" → "componente principal". Falta que Iván fije `umbral_area_principal` (tentativo 0.75) con `metricas/fase1_sensibilidad_componentes.csv`.
- [2026-10-06T16:05-06:00] **Nuevo: cómo contar "caras entre 1k y 30k"** con mallas trianguladas: triángulos de la componente principal o caras poligonales tras tris-to-quads. Requiere decisión de Iván.
- [2026-10-06T16:05-06:00] **Nuevo: control positivo P1** — Iván debe colocar de 20 a 30 mallas quad en `referencias/control_quads/` antes de C3; si hay menos de 20 se completará con sintéticas (P2).
- [2026-10-06T16:05-06:00] **Sigue abierto (E-005):** calibración del proxy de quads (C3).

- [2026-10-06T16:58-06:00] **E-005 no adoptada:** el proxy de quads no cumplió el criterio prefijado con positivas sintéticas (AUC 0.644 < 0.90). El filtro de quads del protocolo queda sin sustituto. Requiere decisión de Iván/directores. C5 y C6 en espera.
- [2026-10-06T16:58-06:00] **Pendiente: repetir la calibración con mallas quad reales** (P1 en `referencias/control_quads/`, u otro dataset que conserve quads), anunciado por Iván.
- [2026-10-06T16:58-06:00] **Sigue abierto:** `umbral_area_principal` (tentativo 0.75) y cómo contar "caras entre 1k y 30k".
- [2026-10-06T16:58-06:00] **Nota de Iván (2026-10-06):** el objetivo de la retopología es un resultado final en quads. El remallador del piloto (`remesh_sizing`) produce triángulos; cómo y dónde entra la etapa de quads en el piloto está sin decidir.

- [2026-10-08T15:20-06:00] **E-006 pendiente de aprobación:** sustituir Objaverse 1.0/++ por Poly Haven + Human Base Meshes + Objaverse-XL/GitHub. Decisiones concretas: (a) admitir licencias permisivas de GitHub (MIT, Apache-2.0, BSD, Unlicense) además de CC0/CC-BY; (b) aceptar que no hay filtro de calidad/escena/transparencia de Objaverse++ en esa fuente; (c) tamaño de la descarga masiva; (d) si Poly Haven se toma por activo (71) o por objeto (211).
- [2026-10-08T15:20-06:00] **Resuelto por E-006 (si se aprueba):** el conteo de "caras entre 1k y 30k" se hace sobre caras poligonales reales; el proxy de quads (E-005) deja de ser necesario.
- [2026-10-08T15:20-06:00] **Sigue abierto:** `umbral_area_principal` (tentativo 0.75). C5 y C6 se rehacen sobre las fuentes nuevas.
- [2026-10-08T15:20-06:00] **Nuevo:** decidir si los modificadores de subdivisión de Poly Haven / Human Base Meshes se aplican antes de medir (hoy se mide la malla base).

- [2026-10-08T20:14-06:00] **Resuelto (E-006 aprobada para pruebas, E-007):** fuentes con quads y unidad = pieza. Quedan sin efecto: `umbral_area_principal`, proxy de quads (E-005), C5.
- [2026-10-08T20:14-06:00] **Resuelto (C6):** con N = 100,000 el CV de E95 es < 1 % en las 3 mallas reales; E-001 se mantiene.
- [2026-10-08T20:14-06:00] **A confirmar por Iván/directores:** licencias permisivas de GitHub (MIT, Apache-2.0, BSD, Unlicense) para la tesis; hoy 230 de 569 piezas dependen de ellas.
- [2026-10-08T20:14-06:00] **Nuevo:** 259 piezas se excluyen porque el remallado por vóxeles las fragmenta (casi todas abiertas). Decidir si se recuperan (p. ej. conservando la componente mayor) o si el piloto se limita a piezas cerradas.
- [2026-10-08T20:14-06:00] **Nuevo:** `test_proxy` y `val` tienen 86 piezas en 20 grupos cada uno; la unidad independiente para el análisis es el grupo. Decidir si se amplía la descarga de Objaverse-XL (solo se usó 1 tanda de 3,000) antes de la Fase 2.
- [2026-10-08T20:14-06:00] **Nuevo:** el umbral de casi-duplicados (D2, L1 < 0.03) marca 269 de 569 piezas; es conservador contra fugas pero puede estar uniendo formas simples distintas.
- [2026-10-08T20:14-06:00] **Sigue abierto:** `test_real` sin pares (0 de 10–12); etapa de quads del resultado final (el remallador produce triángulos); aplicar o no los modificadores de subdivisión de los originales.

- [2026-10-08T21:45-06:00] **Nuevo (E-008, sin adoptar):** remallador en quads. Gmsh sigue el campo de tamaño y da ≥ 99 % de quads, pero falla en 4 de 8 piezas reales. Requiere decisión de Iván: aceptar esa tasa de fallo como 'medición no disponible', invertir en robustez, o probar otro remallador (p. ej. QuadriFlow modificado).
- [2026-10-08T21:45-06:00] **Nuevo:** los quads de Gmsh son no estructurados (sin flujo de aristas de artista); falta definir la métrica de calidad de quads para la Etapa B.

- [2026-10-08T21:58-06:00] **E-008, candidato principal:** QuadriFlow modificado terminó 24/24 corridas en las piezas donde Gmsh falló en la mitad. Requiere decisión de Iván: adoptarlo como remallador de la Etapa B en lugar de `remesh_sizing`.
- [2026-10-08T21:58-06:00] **Nuevo:** QuadriFlow sigue el mapa solo en parte (razón de aristas 1.6–2.4 para ≈ 2.2 pedida; 1 pieza de 8 no lo sigue). Antes de la Etapa B conviene medir cuánto del mapa ORÁCULO se traduce en densidad real.
- [2026-10-08T21:58-06:00] **Nuevo:** falta la calibración del presupuesto por bisección para QuadriFlow con mapa.

- [2026-10-08T22:56-06:00] **Resuelto (E-008 adoptada):** remallador = QuadriFlow modificado; presupuesto calibrado por iteración.
- [2026-10-08T22:56-06:00] **Nuevo, afecta a los criterios prefijados:** en val, el ORÁCULO da MAYOR E95 que CURV (cociente por grupo 1.23–1.45) y no se distingue de UNI. El criterio 'mejora del ORÁCULO sobre CURV en E95 ≥ 10 %' y el indicador 'fracción del techo' (denominador E95_CURV − E95_ORÁCULO) quedan comprometidos si test se comporta igual. Requiere decisión de Iván/directores ANTES de la Fase 3; no se cambió ningún criterio.
- [2026-10-08T22:56-06:00] **Nuevo:** QuadriFlow traduce el mapa solo en parte (pendiente log-log 0.69–0.78).
- [2026-10-08T22:56-06:00] **Nuevo:** 15–27 % de las corridas con mapa no alcanzan ±5 % de presupuesto en 6 iteraciones; 46 de 763 mallas no son válidas; las cáscaras delgadas dan artefactos visibles.
- [2026-10-08T22:56-06:00] **Nuevo:** el umbral de salto del verificador (5.75) es muy permisivo por 2 atípicos de train.

- [2026-10-09T02:30-06:00] **Resultado frente a criterios (sin modificar ninguno):** ρ_GNN − ρ_CURV = 0.040 con el umbral en 0.10; GNN contra MLP: todas las comparaciones de Tukey significativas; mapas rechazados 0 %; tiempo máximo por corrida 40 min con el umbral en 2 h. La evaluación formal corresponde a la Fase 5.
- [2026-10-09T02:30-06:00] **Nuevo:** a nivel de grupo de identidad, la GNN congelada supera a CURV en 47 % de los grupos de val (Wilcoxon p = 0.57).
- [2026-10-09T02:30-06:00] **Nuevo:** el mejor ajuste quedó en el borde de la rejilla (lr 0.003, ancho 128) para las 4 arquitecturas; no se amplió la búsqueda.
- [2026-10-09T02:30-06:00] **Sigue abierto:** posible cambio de la métrica principal de la Etapa B (ver `resultados/exitos_y_problemas.md`); debe decidirse antes de abrir test_proxy.

- [2026-11-24T16:49-06:00] **Nuevo:** la entrada de bitácora del 2026-11-12 describe el conjunto 'solo válidas' con emparejamiento por pares, pero `metricas/fase2_val_contrastes_e95_sensibilidad.csv` usa tríos completos. Con pares, ORÁCULO/CURV a 5,000 caras da 1.25, p = 0.087 (no 1.24, p = 0.021). Iván debe decidir qué regla se reporta.
- [2026-11-24T16:49-06:00] **Nuevo:** con Holm sobre los nueve contrastes, ORÁCULO/CURV deja de ser significativo al 5 % a 2,000 (p_Holm = 0.070) y 5,000 caras (0.197); sigue siéndolo a 10,000 (6.1 × 10⁻⁵). CURV/UNI sigue significativo en los tres presupuestos (en 'solo válidas' a 2,000 queda en 0.046).

- (2026-11-25) Fase 2 v2: el verificador `valida` no detecta mallas cerradas que dejan zonas del original sin cubrir (151 de 2,139 corridas válidas con E95 > 3 × la mejor semilla). Falta un criterio de cobertura y revisar visualmente algunos casos.
- (2026-11-25) Fase 2 v2: la figura `analisis/figuras/fase2_mediana_oraculo_curv_10k.png` se eligió con el cociente 1.45 de la corrida original; con v2 el cociente a 10,000 caras es 1.32.
- (2026-11-25) Fase 2 v2: ORÁCULO/CURV a 2,000 y 5,000 caras queda en el límite tras Holm (0.039 y 0.060 en el principal); no reportarlo como significativo sin advertencia.

- (2026-11-26) Resuelto el pendiente de la figura de Fase 2: existe `analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png` elegida con v2 (cociente 1.32).

<!-- fin:pendientes -->

### [2026-12-01 23:37-06:00] Fase 2: Intervalos de confianza de los contrastes de v2 en los ocho análisis (principal y siete de sensibilidad)
- **Acción:** Se añadió `scripts/fase2_v2_intervalos_sensibilidad.py` y se generó `metricas/fase2_val_v2_contrastes_ic_sensibilidad.csv`. El script extiende `scripts/fase2_v2_intervalos.py` (que solo cubre el análisis principal y 'a: todas las terminadas') a los ocho análisis definidos en `scripts/fase2_analisis_v2.py`: principal, a, b, c, d y los post hoc e, f, g. Sin remallar.
- **Unidades/tratamientos:** Piezas de val agrupadas por identidad (16 a 19 grupos según análisis y presupuesto); tres contrastes (CURV/UNI, ORÁCULO/CURV, ORÁCULO/UNI) × tres presupuestos (2,000, 5,000 y 10,000 caras) × ocho análisis = 72 filas.
- **Equipo y calibración:** n/a
- **Condiciones:** Solo val (el script lo comprueba con una aserción sobre `grupos/identidad.csv`); test_proxy no se abrió. Entradas: `metricas/fase2_calibracion_val_v2.csv`, `metricas/fase2_val_v2_contrastes.csv`, `metricas/fase2_val_v2_contrastes_ic.csv`, `grupos/identidad.csv`, `config/fase2_v2.yaml` (beta_caras). Entorno: `.venv` del repositorio, numpy 2.4.6, pandas 3.0.6, scipy 1.17.1.
- **Procedimiento y desviaciones:** `.venv/bin/python scripts/fase2_v2_intervalos_sensibilidad.py . metricas/fase2_val_v2_contrastes_ic_sensibilidad.csv`. Por fila: mediana por grupo del cociente, IC 95 % por bootstrap de grupos de identidad (percentil, 10,000 réplicas, semilla 20261127, mismo generador y orden de extracción que `fase2_v2_intervalos.py`), p exacto de Wilcoxon y p de Holm sobre los nueve contrastes de cada análisis. No incluye Hodges–Lehmann. Columnas del CSV: analisis, presupuesto, contraste, piezas, grupos, mediana_cociente_grupo, ic95_boot_inf, ic95_boot_sup, p_wilcoxon_exacto, p_holm_9, bootstrap_replicas, bootstrap_semilla. Desviación: `python` no está en el PATH del equipo; se usó el intérprete de `.venv`.
- **Resultados crudos:** Terminó sin errores de aserción: las 72 filas reproducen cociente, piezas, grupos, p exacto y p de Holm de `metricas/fase2_val_v2_contrastes.csv` (rtol 1e-10) y los 18 intervalos de principal y 'a' reproducen `metricas/fase2_val_v2_contrastes_ic.csv`. ORÁCULO/CURV a 10,000 caras: cociente entre 1.32 y 1.36 en los ocho análisis, con el límite inferior del IC entre 1.12 y 1.22. Comparado con el CSV entregado junto al script (carpeta 'Artículo científico'): mismas 72 filas y columnas; 8 celdas difieren en el último dígito de coma flotante (diferencia relativa máxima 3.3e-16), por lo que los archivos no son idénticos byte a byte.
- **Fallos y exclusiones:** Ninguno.
- **Duración:** < 1 min
- **Operador:** Claude Code (sesión)
- **Archivos (SHA-256):** `scripts/fase2_v2_intervalos_sensibilidad.py` `e0e1f7822a4a1cba94b9adcb851e954185e45b198c1f33e45fc25f0927f3f8ae`; `metricas/fase2_val_v2_contrastes_ic_sensibilidad.csv` `c35de82730d2296e87cbaefcb570da10d867aadb20f86eb7c91b8ecbef11fb52`
