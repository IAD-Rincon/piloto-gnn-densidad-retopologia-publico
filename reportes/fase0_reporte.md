# Fase 0: instrumentos y calibración

Generado: 2026-10-06T15:38-06:00 · commit del código: `d5ca94a` · configuración: `config/fase0.yaml`
Todas las distancias están normalizadas por la diagonal de la caja envolvente de la malla original.

## 1. Instrumentos implementados (`src/piloto/metricas.py`, versión 1.0)

| Métrica | Definición |
|---|---|
| E95 | máx(p95(d_A→B), p95(d_B→A)) / diagonal; N muestras uniformes por área en cada dirección; distancia punto-superficie con `igl.point_mesh_squared_distance` |
| Chamfer | (media(d_A→B) + media(d_B→A)) / 2 / diagonal |
| Presupuesto | (caras obtenidas − presupuesto) / presupuesto |
| Validez | aristas con > 2 caras, caras degeneradas, componentes conexas, caras autointersecadas (pymeshlab); aristas de borde se informan |
| Forma de cara | cuantiles 5/25/50/75/95 de circunradio/(2·inradio) y del ángulo mínimo (grados) |

Pruebas unitarias: `tests/test_metricas.py`, `tests/test_remallado.py` (15 pruebas, todas pasan).

## 2. Mallas de prueba

Procedurales, en `derivados/fase0/mallas_prueba/`. Las `_qem` son la decimación QEM al 10 % de las caras.

| malla      |   vertices |   caras |   diagonal |   aristas_no_manifold |   caras_degeneradas |   componentes |   autointersecciones | valida   |
|:-----------|-----------:|--------:|-----------:|----------------------:|--------------------:|--------------:|---------------------:|:---------|
| esfera     |      10242 |   20480 |     3.4641 |                     0 |                   0 |             1 |                    0 | True     |
| esfera_qem |       1026 |    2048 |     3.4667 |                     0 |                   0 |             1 |                    0 | True     |
| toro       |      10240 |   20480 |     3.8820 |                     0 |                   0 |             1 |                    0 | True     |
| toro_qem   |       1024 |    2048 |     3.8845 |                     0 |                   0 |             1 |                    0 | True     |
| blob       |      10242 |   20480 |     3.4386 |                     0 |                   0 |             1 |                    0 | True     |
| blob_qem   |       1026 |    2048 |     3.4403 |                     0 |                   0 |             1 |                    0 | True     |

Fuente: `metricas/fase0_mallas_prueba.csv` (incluye SHA-256).

## 3. Calibración

Desplazamiento de cada vértice a lo largo de su normal, d ∈ [0.0, 0.001, 0.002, 0.005, 0.01] × diagonal; N = 100000 muestras por dirección; semillas [0, 1, 2]. 3 mallas × 5 d × 3 semillas = 45 mediciones.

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

Regresión lineal E95 ~ d (mínimos cuadrados ordinarios):

| ajuste            |   n |   pendiente |   ee_pendiente | ic95_pendiente       |   intercepto |   ee_intercepto | ic95_intercepto        |           r2 |   ee_residual |
|:------------------|----:|------------:|---------------:|:---------------------|-------------:|----------------:|:-----------------------|-------------:|--------------:|
| global (3 mallas) |  45 |    0.999544 |       8.88e-05 | [0.999365, 0.999723] |    -9.52e-08 |        4.53e-07 | [-1.01e-06, 8.18e-07]  | 0.9999996608 |      2.15e-06 |
| blob              |  15 |    0.999865 |       9.56e-08 | [0.999864, 0.999865] |    -9.16e-10 |        4.87e-10 | [-1.97e-09, 1.37e-10]  | 1.0000000000 |      1.34e-09 |
| esfera            |  15 |    0.999774 |       1.21e-07 | [0.999774, 0.999774] |    -1.35e-09 |        6.17e-10 | [-2.68e-09, -1.64e-11] | 1.0000000000 |      1.69e-09 |
| toro              |  15 |    0.998992 |       2.58e-05 | [0.998936, 0.999048] |    -2.83e-07 |        1.32e-07 | [-5.68e-07, 1.49e-09]  | 0.9999999913 |      3.61e-07 |

Residuo máximo en valor absoluto (ajuste global): 5.50e-06.

![Calibración](../analisis/figuras/fase0_calibracion.png)

Fuentes: `metricas/fase0_calibracion.csv`, `metricas/fase0_calibracion_regresion.json`.

Nota: las 3 semillas dentro de cada (malla, d) son remuestreos de la misma malla, no réplicas independientes; los errores estándar de la regresión global tratan las 45 mediciones como independientes.

## 4. Repetibilidad

Par medido: malla vs. su decimación QEM. N ∈ [10000, 50000, 100000, 500000] × 10 semillas × 3 modelos = 120 mediciones.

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

CV máximo entre los 3 modelos y tiempo medio por evaluación, por N:

|   n_muestras |   cv_max_pct |   segundos_media |
|-------------:|-------------:|-----------------:|
|      10000.0 |        0.907 |           0.0133 |
|      50000.0 |        0.357 |           0.0265 |
|     100000.0 |        0.270 |           0.0429 |
|     500000.0 |        0.171 |           0.1692 |

Criterio prefijado: mínimo N con CV(E95) < 1.0 % en los 3 modelos. **N que cumple el criterio: 10000.**

![Repetibilidad](../analisis/figuras/fase0_repetibilidad.png)

Fuentes: `metricas/fase0_repetibilidad.csv`, `metricas/fase0_repetibilidad_resumen.csv`, `metricas/fase0_repetibilidad_seleccion.json`.

## 5. Reproducibilidad frente a pymeshlab

15 pares (12 de desplazamiento con d > 0 y 3 de decimación), N = 100000 por dirección. El filtro `get_hausdorff_distance` de pymeshlab devuelve máx, media y RMS, no percentiles; el p95 de pymeshlab se calculó a partir de las distancias por muestra que el filtro guarda (`savesample=True`). El muestreo de pymeshlab es propio (semilla no controlada).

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

| Diferencia relativa propio − pymeshlab (%) | media | máx. absoluta |
|---|---|---|
| E95 | 0.0552 | 0.4277 |
| Chamfer | 0.0171 | 0.3258 |
| Máximo (Hausdorff) | -0.1377 | 1.8031 |

Correlación de Pearson entre E95 propio y p95 de pymeshlab: 0.9999999805.

![Reproducibilidad](../analisis/figuras/fase0_reproducibilidad.png)

Fuentes: `metricas/fase0_reproducibilidad.csv`, `metricas/fase0_reproducibilidad_resumen.json`.

## 6. Prueba de humo de `remesh_sizing` (CGAL 6.2.1)

5 iteraciones. Campo uniforme h = 0.05 × diagonal; campo en gradiente lineal en z de 0.02 a 0.08 × diagonal. Longitudes de arista en fracción de la diagonal; "z bajo/alto" = aristas en el 20 % inferior/superior de la altura.

| malla   | campo     |   caras |   arista_mediana |   arista_mediana_z_bajo |   arista_mediana_z_alto |    e95 | valida   |   ang_min_q05 |   ang_min_q50 |   aspecto_q50 |   aspecto_q95 |   segundos |
|:--------|:----------|--------:|-----------------:|------------------------:|------------------------:|-------:|:---------|--------------:|--------------:|--------------:|--------------:|-----------:|
| esfera  | uniforme  |    1234 |           0.0445 |                  0.0448 |                  0.0441 | 0.0013 | True     |       41.4202 |       51.3419 |        1.0295 |        1.1260 |     1.1267 |
| esfera  | gradiente |    2026 |           0.0282 |                  0.0218 |                  0.0642 | 0.0022 | True     |       42.3373 |       51.0323 |        1.0290 |        1.1214 |     1.2278 |
| toro    | uniforme  |    1038 |           0.0452 |                  0.0447 |                  0.0453 | 0.0029 | True     |       42.5492 |       51.7855 |        1.0257 |        1.1193 |     1.0410 |
| toro    | gradiente |    2260 |           0.0239 |                  0.0207 |                  0.0577 | 0.0033 | True     |       40.2424 |       50.1143 |        1.0359 |        1.1602 |     1.1767 |
| blob    | uniforme  |    1202 |           0.0452 |                  0.0464 |                  0.0450 | 0.0014 | True     |       41.4897 |       50.7252 |        1.0321 |        1.1362 |     1.1041 |
| blob    | gradiente |    2054 |           0.0282 |                  0.0222 |                  0.0603 | 0.0021 | True     |       41.4980 |       51.1821 |        1.0295 |        1.1387 |     1.1912 |

Fuente: `metricas/fase0_humo_remesh.csv`; mallas en `derivados/fase0/humo_remesh/`.

## 7. Entorno

Ver `environment.lock` y `pip_freeze.txt`. PyG en MPS: GCNConv, SAGEConv, GATConv y scatter (sum/mean/max) ejecutaron en MPS sin caer a CPU.

## 8. Desviaciones y decisiones pendientes

Ver las entradas ⚠️ de la bitácora y la sección 4 de `analisis/reporte_datos.md`.
