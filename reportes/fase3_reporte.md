# Fase 3 (Etapa A): factibilidad de la GNN aislada

Generado: 2026-10-09T02:30-06:00 · commit: `2b484b9` · configuración: `config/fase3.yaml`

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

![ρ por arquitectura](../analisis/figuras/fase3_rho_por_arquitectura.png)

![Residuos](../analisis/figuras/fase3_residuos.png)
