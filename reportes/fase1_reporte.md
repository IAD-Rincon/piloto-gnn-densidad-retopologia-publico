# Fase 1: datos

Generado: 2026-10-08T20:14-06:00 · commit del código y los datos: `f0d1bbd` · configuración: `config/fase1_fuentes_quads.yaml`, `config/fase1_densa.yaml` · enmiendas: E-003 a E-007 (`documentacion/enmiendas.md`) · diccionario: `documentacion/diccionario_datos.md`

Este reporte describe el conjunto final. El recorrido previo (Objaverse 1.0/++, lote de 50, proxy de quads, componente principal) está en `reportes/reporte_datos.md`.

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

![Inspección de piezas](../analisis/figuras/fase1_inspeccion_piezas.png)
