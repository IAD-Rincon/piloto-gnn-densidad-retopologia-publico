# Fase 2: etiquetas y mapas deterministas

Generado: 2026-10-08T22:56-06:00 · commit: `a62510d` · configuración: `config/fase2.yaml`, `config/fase2_verificador.yaml` · enmienda E-008 (`documentacion/enmiendas.md`)

Todo lo medido con remallado en esta fase es sobre **val**; `test_proxy` no se remalló.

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

![Mapas y quads](../analisis/figuras/fase2_mapas_y_quads.png)
