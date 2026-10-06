# Reporte de datos: Piloto de factibilidad GNN-densidad

## 0. Ficha del entorno

- **Equipo:** MacBook Pro, Apple M4 Max, 128 GB RAM, macOS 27.0.1 (26A434), arm64
- **Versiones** (registradas 2026-10-06T15:37-06:00; fuente: `environment.lock`, `pip_freeze.txt`): Python 3.11.15, PyTorch 2.14.1, PyG 2.8.0.post1, CGAL 6.2.1 (Homebrew; boost 1.92.0, eigen 5.0.1), Blender 5.2.0 LTS (`/Applications/Blender.app/Contents/MacOS/Blender`), trimesh 5.1.1, pymeshlab 2025.7.post1, libigl 2.6.3, potpourri3d 1.4.0, numpy 2.4.6, scipy 1.17.1, pandas 3.0.6, statsmodels 0.15.0, pingouin 0.7.0; compilador Apple clang version 21.0.0 (clang-2100.3.34.2); `remesh_sizing 1.0 CGAL 6.2.1`
- **Dispositivo de cómputo:** MPS disponible. Prueba de humo (fuente: `environment.lock`, clave `mps`): GCNConv, SAGEConv, GATConv (forward+backward) y scatter sum/mean/max corrieron en MPS; ninguna operación cayó a CPU. La Fase 0 no usa GPU (todo en CPU).
- **Commit de git por fase:** Fase 0, código y corridas: `d5ca94a`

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

<!-- fin:fase0 -->

### Fase 1: Datos

<!-- fin:fase1 -->

### Fase 2: Etiquetas y mapas

<!-- fin:fase2 -->

### Fase 3: Etapa A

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
<!-- fin:inventario -->

## 4. Pendientes y preguntas abiertas

- [2026-10-06T15:38-06:00] **N de muestras para E95 en las fases siguientes.** El criterio prefijado (CV < 1 %) lo cumple N = 10000 (CV máx. 0.907 %); con N = 100,000 el CV máx. es 0.270 % y el tiempo medio 0.043 s por evaluación en mallas de 20k caras. Requiere decisión de Iván: qué N fijar antes de la Fase 1.
- [2026-10-06T15:38-06:00] **Filtro de proporción de quads en Objaverse.** Objaverse 1.0 se distribuye en GLB (glTF solo almacena triángulos). Se verificará con el lote de 50 de la Fase 1; si se confirma, requiere decisión de Iván/directores.
- [2026-10-06T15:38-06:00] **Mallas de calibración.** La Fase 0 usó mallas procedurales suaves; no se ha repetido sobre mallas de Objaverse (no descargadas aún).

<!-- fin:pendientes -->
