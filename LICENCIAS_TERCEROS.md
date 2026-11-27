# Licencias y material de terceros

La licencia MIT del archivo `LICENSE` cubre el código, la configuración, las métricas, las figuras y los reportes
escritos para este piloto. **No cubre** las mallas de terceros ni el software de terceros, que conservan su licencia original.

## Mallas de artista (`referencias/man_proxy/`)

Son piezas extraídas de modelos publicados por terceros (separadas en componentes y limpiadas; la geometría es obra de sus
autores). Cada pieza conserva la licencia del modelo del que procede. Autor, licencia y URL de origen de cada una están en:

- `grupos/identidad.csv`: columnas `id`, `fuente`, `licencia`, `autor`, `url_origen`, `sha256_origen` (569 piezas con grafo).
- `grupos/xl_descargas.csv`: licencia, autor, repositorio y URL de cada objeto de Objaverse-XL descargado. El prefijo del
  nombre de archivo (`xl_<id>`) identifica el objeto de origen.
- `grupos/piezas.csv`: relación entre cada pieza (`id`) y su objeto de origen (`id_origen`).

Resumen de las 569 piezas de `grupos/identidad.csv`:

| Licencia | Fuente | Piezas |
|---|---|---:|
| CC0 | Poly Haven (https://polyhaven.com) | 282 |
| CC0 | Human Base Meshes, Blender Studio y comunidad | 8 |
| MIT | Objaverse-XL (repositorios de GitHub) | 199 |
| Creative Commons Attribution | Objaverse-XL (repositorios de GitHub) | 34 |
| Apache 2.0 | Objaverse-XL (repositorios de GitHub) | 27 |
| CC0 1.0 Universal | Objaverse-XL (repositorios de GitHub) | 15 |
| BSD 3-Clause | Objaverse-XL (repositorios de GitHub) | 2 |
| The Unlicense | Objaverse-XL (repositorios de GitHub) | 2 |

Las piezas con prefijo `ph_` proceden de Poly Haven (CC0) y las de prefijo `hbm_` de Human Base Meshes (CC0). Para las
de prefijo `xl_`, la licencia es la que declara el repositorio de origen según los metadatos de Objaverse-XL; quien
reutilice una pieza debe consultar ese repositorio y cumplir su licencia (atribución y aviso de licencia en MIT, Apache 2.0,
BSD y Creative Commons Attribution).

Si usted es autor de alguna pieza y quiere que se retire o se corrija su atribución, abra una incidencia en el repositorio.

Las mallas densas, los archivos originales descargados y las mallas remalladas no se distribuyen aquí; solo sus hashes SHA-256.

## Software de terceros

- **QuadriFlow** (https://github.com/hjwdzh/QuadriFlow, commit `810b7a0967c35b0dc85b4464e3835e26a756c967`), licencia MIT.
  Este repositorio solo incluye el parche `terceros/quadriflow_piloto.patch`; véase `terceros/LEEME.md`.
- **CGAL** 6.2.1 (https://www.cgal.org). `cpp/remesh_sizing` enlaza con el paquete Polygon Mesh Processing, con licencia
  GPL v3 o posterior. El código fuente de `cpp/remesh_sizing` se publica bajo MIT, pero un binario compilado contra CGAL
  queda sujeto a la GPL.
- **Blender** (GPL), usado solo como herramienta externa para renders y conversión.
