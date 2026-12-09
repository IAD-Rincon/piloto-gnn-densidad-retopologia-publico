# Licencias y material de terceros

La licencia MIT del archivo `LICENSE` cubre el código, la configuración, las métricas, las figuras y los reportes
escritos para este piloto. **No cubre** las mallas de terceros, la geometría de terceros que aparece en las figuras, ni el
software de terceros: todo eso conserva su licencia original.

## Mallas de artista (`referencias/man_proxy/`)

Son 862 piezas extraídas de modelos publicados por terceros (separadas en componentes y limpiadas; la geometría es obra de sus
autores). Cada pieza conserva la licencia del modelo del que procede.

### Dónde está la procedencia de cada pieza

- `grupos/identidad.csv`: columnas `id`, `fuente`, `licencia`, `autor`, `url_origen`, `sha256_origen`. Cubre las 569 piezas
  con grafo, que son las que usa el experimento.
- Las otras 293 piezas (123 `ph_`, 165 `xl_` y 5 `hbm_`) no están en `identidad.csv`. Su procedencia se obtiene en dos pasos:
  `grupos/piezas.csv` relaciona cada pieza (`id`) con su objeto de origen (`id_origen`), y ese objeto está en
  `grupos/xl_descargas.csv` (las 165 `xl_`) o en `grupos/fuentes_quads_manifiesto.csv` (las 123 `ph_`), con su licencia,
  autor y URL. Las 5 `hbm_` se tratan más abajo.
- El prefijo del nombre de archivo identifica la fuente: `ph_` Poly Haven, `hbm_` Human Base Meshes, `xl_<id>` Objaverse-XL.

### Resumen de las 862 piezas

| Licencia | Fuente | En `identidad.csv` | Otras | Total |
|---|---|---:|---:|---:|
| CC0 | Poly Haven (https://polyhaven.com) | 282 | 123 | 405 |
| CC0 | Human Base Meshes v1.4.1, Blender Studio y comunidad | 8 | 5 | 13 |
| MIT | Objaverse-XL (repositorios de GitHub) | 199 | 122 | 321 |
| Apache 2.0 | Objaverse-XL (repositorios de GitHub) | 27 | 19 | 46 |
| Creative Commons Attribution | Objaverse-XL (repositorios de GitHub) | 34 | 8 | 42 |
| CC0 1.0 Universal | Objaverse-XL (repositorios de GitHub) | 15 | 9 | 24 |
| BSD 3-Clause | Objaverse-XL (repositorios de GitHub) | 2 | 6 | 8 |
| The Unlicense | Objaverse-XL (repositorios de GitHub) | 2 | 1 | 3 |
| **Total** | | **569** | **293** | **862** |

Las 5 piezas `hbm_` que no están en `identidad.csv` (`GEO_body_male_stylized`, `GEO_head_animation_realistic`,
`GEO_head_sculpting_realistic`, `GEO_head_stylized` y `Jaw___Realistic`) no tienen fila propia en el manifiesto: las cubre la
fila `hbm` de `grupos/fuentes_quads_manifiesto.csv`, que corresponde al paquete completo Human Base Meshes v1.4.1 (CC0).

Para las piezas `xl_`, la licencia es la que declara el repositorio de origen según los metadatos de Objaverse-XL; quien
reutilice una pieza debe consultar ese repositorio y cumplir su licencia (atribución y aviso de licencia en MIT, Apache 2.0,
BSD y Creative Commons Attribution).

### Atribución de las piezas con licencia Creative Commons Attribution

- 40 piezas proceden de la biblioteca de órganos de referencia de HuBMAP, versión 1.2 (repositorio
  `hubmapconsortium/ccf-3d-reference-object-library`): 33 de `VH_Female/V1.2/VH_F_Lung.fbx` (prefijo `xl_3a0c57d5b1e3c320`) y
  7 de `VH_Male/V1.2/VH_M_Kidney_R.fbx` (prefijo `xl_056e48c4fb14d290`). Licencia CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/). Cita pedida por sus autores: Browne, K., Schlehlein, H., Herr, B. W., II,
  Quardokus, E., Bueckle, A., y Börner, K. (2022). *HuBMAP CCF 3D Reference Object Library* (versión 1.2).
  https://hubmapconsortium.github.io/ccf/pages/ccf-3d-reference-library.html
- 2 piezas proceden del repositorio `furuhashilab/Hackathon_VF` (prefijo `xl_11ffcf6807015233`).

Las piezas se modificaron respecto del original: se separaron en componentes y se limpiaron. La URL exacta de cada archivo de
origen, fijada a un commit, está en la columna `url` de `grupos/xl_descargas.csv`.

Si usted es autor de alguna pieza y quiere que se retire o se corrija su atribución, abra una incidencia en el repositorio.

## Geometría de terceros en figuras y archivos derivados

### Archivos `.ply` en `ejecuciones/`

El repositorio incluye 21 archivos `.ply` de 40,000 triángulos con el mapa de densidad como color por vértice: 6 en
`ejecuciones/comparacion_reporte/` y 15 en `ejecuciones/fase2_renders/`. Son geometría derivada de piezas de
`referencias/man_proxy/` y conservan la licencia de la pieza de origen, que se identifica por el nombre del archivo:

| Licencia de la pieza de origen | Origen | Archivos |
|---|---|---:|
| CC0 | Poly Haven | 8 |
| CC BY 4.0 | HuBMAP (`hubmapconsortium/ccf-3d-reference-object-library`) | 10 |
| MIT | `ryabovamrg/3DGameEngineScene_Witch-sLair` | 3 |

### Figuras e imágenes

Los renders de `resultados/imagenes/`, `reportes/imagenes/`, `ejecuciones/fase1_inspeccion/` y `ejecuciones/fase2_renders/`,
y las figuras de los documentos de `reportes/documentos/`, muestran piezas de terceros. El nombre de cada archivo, o
`reportes/tablas/comparacion_reporte.csv` y `comparacion_remalladores.csv` para las composiciones, identifica la pieza. Al
reutilizar una figura que muestre una pieza `xl_3a0c57d5b1e3c320` o `xl_056e48c4fb14d290` hay que atribuir también a HuBMAP
como se indica arriba (CC BY 4.0).

### Lo que no se distribuye

Las mallas densas de 100,000 a 200,000 triángulos, los archivos originales descargados y las mallas remalladas no se
distribuyen aquí; solo sus hashes SHA-256.

## Metadatos de terceros

- `grupos/xl_descargas.csv` y `grupos/fuentes_quads_manifiesto.csv`: metadatos de Objaverse-XL (licencia del conjunto:
  ODC-By 1.0), de Poly Haven y de Human Base Meshes (nombre, autor, licencia y URL de cada objeto).
- `grupos/candidatos_anotacion.csv.gz` y `grupos/candidatos_anotacion_v2.csv.gz`: anotaciones de calidad de Objaverse++ unidas
  a los metadatos públicos de Sketchfab que distribuye Objaverse 1.0 (licencia del conjunto: ODC-By 1.0), incluidos nombre y
  usuario de cada autor. Se omitieron los correos electrónicos que aparecían en esos metadatos. Estos candidatos ya no se usan
  como fuente de mallas.
- `originales/polyhaven/assets_api.json`: respuesta de la API pública de Poly Haven con los metadatos de sus activos,
  guardada para registrar qué se descargó. Los modelos de Poly Haven son CC0; el uso de la API se rige por sus términos
  (https://github.com/Poly-Haven/Public-API/blob/master/ToS.md).

## Otros archivos de terceros

- `ejecuciones/hbm_descarga_fallida.html`: página de blender.org guardada como registro de una descarga fallida.
- `reportes/documentos/reporte_latex/fuentes/` y los archivos `.zip` de fuente LaTeX: cinco tipografías OpenType,
  TeX Gyre Termes (cuatro variantes) y Latin Modern Mono, distribuidas por GUST con la GUST Font License.

## Software de terceros

- **QuadriFlow** (https://github.com/hjwdzh/QuadriFlow, commit `810b7a0967c35b0dc85b4464e3835e26a756c967`), licencia MIT.
  Este repositorio solo incluye el parche `terceros/quadriflow_piloto.patch`; véase `terceros/LEEME.md`.
- **CGAL** 6.2.1 (https://www.cgal.org). `cpp/remesh_sizing` enlaza con el paquete Polygon Mesh Processing, con licencia
  GPL v3 o posterior. El código fuente de `cpp/remesh_sizing` se publica bajo MIT, pero un binario compilado contra CGAL
  queda sujeto a la GPL.
- **Blender** (GPL), usado solo como herramienta externa para la malla densa, los renders y la conversión.
