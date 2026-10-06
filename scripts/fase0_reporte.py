"""Genera reportes/fase0_reporte.md y anexa la Fase 0 a reportes/reporte_datos.md.

Ejecutar UNA sola vez tras scripts/fase0.py (el reporte de datos solo se anexa).
"""
import json

import pandas as pd
import yaml

from piloto import reporte as R
from piloto.io_mallas import RAIZ, sha256

MET = RAIZ / "metricas"
j = lambda n: json.loads((MET / n).read_text())
md = lambda df, **k: df.to_markdown(index=False, **k)

lock = yaml.safe_load((RAIZ / "environment.lock").read_text())
cfg = yaml.safe_load((RAIZ / "config/fase0.yaml").read_text())
mallas = pd.read_csv(MET / "fase0_mallas_prueba.csv")
cal = pd.read_csv(MET / "fase0_calibracion.csv")
reg = j("fase0_calibracion_regresion.json")
rep = pd.read_csv(MET / "fase0_repetibilidad_resumen.csv")
sel = j("fase0_repetibilidad_seleccion.json")
repro = pd.read_csv(MET / "fase0_reproducibilidad.csv")
repro_res = j("fase0_reproducibilidad_resumen.json")
humo = pd.read_csv(MET / "fase0_humo_remesh.csv")
tiempos = j("fase0_tiempos.json")
commit = R.commit_actual()

# ---------------------------------------------------------------- tablas
t_mallas = md(mallas[["malla", "vertices", "caras", "diagonal", "aristas_no_manifold", "caras_degeneradas",
                      "componentes", "autointersecciones", "valida"]], floatfmt=".4f")
t_cal = md(cal.groupby(["malla", "d"]).agg(replicas=("e95", "size"), e95_media=("e95", "mean"),
                                           e95_s=("e95", "std"), residuo_medio=("residuo", "mean")).reset_index(),
           floatfmt=("", ".3f", "", ".6e", ".2e", ".2e"))
filas_reg = [{"ajuste": "global (3 mallas)", **reg["global"]}] + [{"ajuste": k, **v} for k, v in reg["por_malla"].items()]
dreg = pd.DataFrame(filas_reg)
dreg["ic95_pendiente"] = dreg["ic95_pendiente"].apply(lambda x: f"[{x[0]:.6f}, {x[1]:.6f}]")
dreg["ic95_intercepto"] = dreg["ic95_intercepto"].apply(lambda x: f"[{x[0]:.2e}, {x[1]:.2e}]")
t_reg = md(dreg[["ajuste", "n", "pendiente", "ee_pendiente", "ic95_pendiente", "intercepto", "ee_intercepto",
                 "ic95_intercepto", "r2", "ee_residual"]],
           floatfmt=("", "", ".6f", ".2e", "", ".2e", ".2e", "", ".10f", ".2e"))
t_rep = md(rep[["malla", "n_muestras", "n", "e95_media", "e95_s", "e95_cv_pct", "chamfer_cv_pct", "segundos_media"]],
           floatfmt=("", "", "", ".6e", ".2e", ".3f", ".3f", ".4f"))
t_sel = md(pd.DataFrame(sel["cv_max_por_n"]), floatfmt=("", ".3f", ".4f"))
t_repro = md(repro[["par", "e95_propio", "e95_pymeshlab", "dif_rel_e95_pct", "chamfer_propio", "chamfer_pymeshlab",
                    "dif_rel_chamfer_pct", "max_propio", "hausdorff_pymeshlab", "dif_rel_max_pct"]],
             floatfmt=("", ".6e", ".6e", ".4f", ".6e", ".6e", ".4f", ".6e", ".6e", ".4f"))
t_humo = md(humo[["malla", "campo", "caras", "arista_mediana", "arista_mediana_z_bajo", "arista_mediana_z_alto",
                  "e95", "valida", "ang_min_q05", "ang_min_q50", "aspecto_q50", "aspecto_q95", "segundos"]],
            floatfmt=".4f")
g = reg["global"]

# ---------------------------------------------------------------- fase0_reporte.md
(RAIZ / "reportes/fase0_reporte.md").write_text(f"""# Fase 0: instrumentos y calibración

Generado: {R.ahora()} · commit del código: `{commit}` · configuración: `config/fase0.yaml`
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

Procedurales, en `derivados/fase0/mallas_prueba/`. Las `_qem` son la decimación QEM al {int(cfg['repetibilidad']['fraccion_caras_decimada']*100)} % de las caras.

{t_mallas}

Fuente: `metricas/fase0_mallas_prueba.csv` (incluye SHA-256).

## 3. Calibración

Desplazamiento de cada vértice a lo largo de su normal, d ∈ {cfg['calibracion']['d_fracciones']} × diagonal; N = {cfg['calibracion']['n_muestras']} muestras por dirección; semillas {cfg['calibracion']['semillas']}. 3 mallas × 5 d × 3 semillas = {len(cal)} mediciones.

{t_cal}

Regresión lineal E95 ~ d (mínimos cuadrados ordinarios):

{t_reg}

Residuo máximo en valor absoluto (ajuste global): {cal['residuo'].abs().max():.2e}.

![Calibración](../analisis/figuras/fase0_calibracion.png)

Fuentes: `metricas/fase0_calibracion.csv`, `metricas/fase0_calibracion_regresion.json`.

Nota: las 3 semillas dentro de cada (malla, d) son remuestreos de la misma malla, no réplicas independientes; los errores estándar de la regresión global tratan las 45 mediciones como independientes.

## 4. Repetibilidad

Par medido: malla vs. su decimación QEM. N ∈ {cfg['repetibilidad']['n_muestras']} × 10 semillas × 3 modelos = {pd.read_csv(MET / 'fase0_repetibilidad.csv').shape[0]} mediciones.

{t_rep}

CV máximo entre los 3 modelos y tiempo medio por evaluación, por N:

{t_sel}

Criterio prefijado: {sel['criterio']}. **N que cumple el criterio: {sel['n_seleccionado']}.**

![Repetibilidad](../analisis/figuras/fase0_repetibilidad.png)

Fuentes: `metricas/fase0_repetibilidad.csv`, `metricas/fase0_repetibilidad_resumen.csv`, `metricas/fase0_repetibilidad_seleccion.json`.

## 5. Reproducibilidad frente a pymeshlab

{repro_res['n_pares']} pares (12 de desplazamiento con d > 0 y 3 de decimación), N = {cfg['reproducibilidad']['n_muestras']} por dirección. El filtro `get_hausdorff_distance` de pymeshlab devuelve máx, media y RMS, no percentiles; el p95 de pymeshlab se calculó a partir de las distancias por muestra que el filtro guarda (`savesample=True`). El muestreo de pymeshlab es propio (semilla no controlada).

{t_repro}

| Diferencia relativa propio − pymeshlab (%) | media | máx. absoluta |
|---|---|---|
| E95 | {repro_res['dif_rel_e95_pct']['media']:.4f} | {repro_res['dif_rel_e95_pct']['max_abs']:.4f} |
| Chamfer | {repro_res['dif_rel_chamfer_pct']['media']:.4f} | {repro_res['dif_rel_chamfer_pct']['max_abs']:.4f} |
| Máximo (Hausdorff) | {repro_res['dif_rel_max_pct']['media']:.4f} | {repro_res['dif_rel_max_pct']['max_abs']:.4f} |

Correlación de Pearson entre E95 propio y p95 de pymeshlab: {repro_res['pearson_e95']:.10f}.

![Reproducibilidad](../analisis/figuras/fase0_reproducibilidad.png)

Fuentes: `metricas/fase0_reproducibilidad.csv`, `metricas/fase0_reproducibilidad_resumen.json`.

## 6. Prueba de humo de `remesh_sizing` (CGAL {lock['homebrew']['cgal']})

{cfg['humo_remesh']['n_iter']} iteraciones. Campo uniforme h = {cfg['humo_remesh']['h_uniforme']} × diagonal; campo en gradiente lineal en z de {cfg['humo_remesh']['h_gradiente'][0]} a {cfg['humo_remesh']['h_gradiente'][1]} × diagonal. Longitudes de arista en fracción de la diagonal; "z bajo/alto" = aristas en el 20 % inferior/superior de la altura.

{t_humo}

Fuente: `metricas/fase0_humo_remesh.csv`; mallas en `derivados/fase0/humo_remesh/`.

## 7. Entorno

Ver `environment.lock` y `pip_freeze.txt`. PyG en MPS: GCNConv, SAGEConv, GATConv y scatter (sum/mean/max) ejecutaron en MPS sin caer a CPU.

## 8. Desviaciones y decisiones pendientes

Ver las entradas ⚠️ de la bitácora y la sección 4 de `reportes/reporte_datos.md`.
""")

# ---------------------------------------------------------------- reporte_datos.md
p = lock["paquetes"]
R.agregar("entorno", f"""- **Equipo:** MacBook Pro, {lock['equipo']['chip']}, {lock['equipo']['ram_gb']} GB RAM, {lock['equipo']['so']}, {lock['equipo']['arquitectura']}
- **Versiones** (registradas {lock['registrado']}; fuente: `environment.lock`, `pip_freeze.txt`): Python {lock['python']}, PyTorch {p['torch']}, PyG {p['torch_geometric']}, CGAL {lock['homebrew']['cgal']} (Homebrew; boost {lock['homebrew']['boost']}, eigen {lock['homebrew']['eigen']}), {lock['blender']['version']} (`{lock['blender']['ruta']}`), trimesh {p['trimesh']}, pymeshlab {p['pymeshlab']}, libigl {p['libigl']}, potpourri3d {p['potpourri3d']}, numpy {p['numpy']}, scipy {p['scipy']}, pandas {p['pandas']}, statsmodels {p['statsmodels']}, pingouin {p['pingouin']}; compilador {lock['compilador']}; `{lock['remesh_sizing']}`
- **Dispositivo de cómputo:** MPS disponible. Prueba de humo (fuente: `environment.lock`, clave `mps`): GCNConv, SAGEConv, GATConv (forward+backward) y scatter sum/mean/max corrieron en MPS; ninguna operación cayó a CPU. La Fase 0 no usa GPU (todo en CPU).
- **Commit de git por fase:** Fase 0, código y corridas: `{commit}`""")

R.agregar_bitacora("0", "Preparación del entorno", accion="`git init`; venv Python 3.11 (`.venv/`); `pip install` de los paquetes del protocolo + pytest, tabulate, networkx, rtree; `brew install cgal`; `scripts/registrar_entorno.py`",
    unidades="n/a", equipo=f"{lock['equipo']['chip']}, CPU; MPS solo para la prueba de humo de PyG",
    condiciones="sesión interactiva, sin otros procesos lanzados por el piloto",
    procedimiento="⚠️ Hay dos Blender instalados (5.2.0 LTS y 4.5.10 LTS); se fijó 5.2.0 LTS en `config/entorno.yaml` (decisión aprobada en el plan). ⚠️ Se instalaron paquetes no listados en el protocolo: pytest, tabulate (tablas Markdown), networkx y rtree (dependencias opcionales de trimesh). ⚠️ No se instalaron torch-scatter/torch-sparse (PyG puro).",
    resultados=f"CGAL {lock['homebrew']['cgal']}, boost {lock['homebrew']['boost']}, eigen {lock['homebrew']['eigen']} instalados; todas las importaciones correctas; MPS disponible → `environment.lock`, `pip_freeze.txt`",
    fallos="ninguno", duracion="≈ 4 min")

R.agregar_bitacora("0", "Compilación de remesh_sizing", accion="`cmake -S cpp/remesh_sizing -B cpp/remesh_sizing/build -DCMAKE_BUILD_TYPE=Release && cmake --build ...`",
    unidades="n/a", equipo=lock["compilador"] + f"; CGAL {lock['homebrew']['cgal']}", condiciones="n/a",
    procedimiento="Campo de tamaño propio (modelo `PMPSizingField`): proyecta el punto sobre la malla de entrada con AABB tree e interpola baricéntricamente h por vértice; umbrales 4/3·h (dividir) y 4/5·h (colapsar) como en `Uniform_sizing_field`; 3 pasos de relajación tangencial. ⚠️ Primer intento de compilación falló (`no member named 'at' in std::reference_wrapper<...>`): CGAL copia el campo de tamaño al pasarlo a la relajación tangencial y la clase no era copiable por contener el AABB tree; se corrigió guardando el árbol en un `std::shared_ptr`. ⚠️ La E/S desde Python usa OBJ ASCII de 17 dígitos (el ejecutable también acepta PLY/OFF).",
    resultados=f"`{lock['remesh_sizing']}` → `cpp/remesh_sizing/build/remesh_sizing`",
    fallos="1 fallo de compilación, corregido (ver arriba)", duracion="≈ 2 min")

R.agregar_bitacora("0", "Pruebas unitarias", accion="`pytest -q`", unidades="15 pruebas (`tests/test_metricas.py`, `tests/test_remallado.py`)",
    equipo="CPU", condiciones="n/a", procedimiento="sin desviaciones",
    resultados="15 pasan, 0 fallan (3.6 s)", fallos="ninguno", duracion="3.6 s")

R.agregar_bitacora("0", "Corrida de instrumentos", accion="`python scripts/fase0.py todo` con `config/fase0.yaml` (log: `ejecuciones/fase0_log.txt`)",
    unidades=f"3 mallas procedurales (esfera, toro, blob; 20,480 caras c/u) + sus decimaciones QEM (2,048 caras). Calibración: 5 d × 3 semillas × 3 mallas = {len(cal)}. Repetibilidad: 4 N × 10 semillas × 3 mallas = 120. Reproducibilidad: {repro_res['n_pares']} pares. Humo de remallado: 3 mallas × 2 campos",
    equipo=f"CPU ({lock['equipo']['chip']}); métricas v1.0 (`src/piloto/metricas.py`), libigl {p['libigl']}, pymeshlab {p['pymeshlab']}",
    condiciones=f"carga media del sistema (1 min) entre 2.8 y {tiempos['carga_1min_final']:.1f} durante la corrida; temperatura no medida",
    procedimiento="⚠️ El protocolo no especifica las 3 mallas de prueba: se usaron mallas procedurales (aprobado en el plan). ⚠️ La repetibilidad se midió sobre el par malla vs. decimación QEM al 10 % (el protocolo no fija el par). ⚠️ pymeshlab no devuelve p95: se calculó de sus distancias por muestra; su semilla de muestreo no es controlable. La calibración usó N = 100,000 (fijado en YAML antes de correr la repetibilidad).",
    resultados=f"Calibración global: pendiente {g['pendiente']:.6f}, intercepto {g['intercepto']:.2e}, R² {g['r2']:.8f} (`metricas/fase0_calibracion_regresion.json`). Repetibilidad: CV máx. de E95 por N = " + ", ".join(f"{int(r['n_muestras'])}: {r['cv_max_pct']:.3f} %" for r in sel["cv_max_por_n"]) + f" (`metricas/fase0_repetibilidad_seleccion.json`). Reproducibilidad: diferencia relativa máx. abs. de E95 {repro_res['dif_rel_e95_pct']['max_abs']:.3f} % (`metricas/fase0_reproducibilidad_resumen.json`). Humo: 6/6 remallados válidos (`metricas/fase0_humo_remesh.csv`)",
    fallos="ninguno; 0 exclusiones",
    duracion=f"{sum(tiempos['segundos_por_paso'].values()):.1f} s (" + ", ".join(f"{k} {v:.1f} s" for k, v in tiempos["segundos_por_paso"].items()) + "; `metricas/fase0_tiempos.json`)")

R.agregar("fase0", f"""**Tabla de calibración** (d conocido vs. E95 medido; todas las réplicas en `metricas/fase0_calibracion.csv`, {len(cal)} filas):

{t_cal}

**Regresión E95 ~ d** (`metricas/fase0_calibracion_regresion.json`; figura con residuos: `analisis/figuras/fase0_calibracion.png`):

{t_reg}

Residuo máximo absoluto (ajuste global): {cal['residuo'].abs().max():.2e}.

**Repetibilidad** (N muestras × 10 semillas × modelo; crudo: `metricas/fase0_repetibilidad.csv`, 120 filas; resumen: `metricas/fase0_repetibilidad_resumen.csv`; figura: `analisis/figuras/fase0_repetibilidad.png`):

{t_rep}

**Reproducibilidad** (E95 propio vs. pymeshlab por par; `metricas/fase0_reproducibilidad.csv`; figura: `analisis/figuras/fase0_reproducibilidad.png`):

{t_repro}

Resumen (`metricas/fase0_reproducibilidad_resumen.json`): diferencia relativa de E95 media {repro_res['dif_rel_e95_pct']['media']:.4f} %, máx. abs. {repro_res['dif_rel_e95_pct']['max_abs']:.4f} %; del máximo (Hausdorff) media {repro_res['dif_rel_max_pct']['media']:.4f} %, máx. abs. {repro_res['dif_rel_max_pct']['max_abs']:.4f} %; Pearson {repro_res['pearson_e95']:.10f}; n = {repro_res['n_pares']} pares.

**N de muestras y criterio** (`metricas/fase0_repetibilidad_seleccion.json`): criterio "{sel['criterio']}"; N mínimo que lo cumple = {sel['n_seleccionado']}.

{t_sel}

**Prueba de humo de remesh_sizing** (`metricas/fase0_humo_remesh.csv`):

{t_humo}

Reporte de fase: `reportes/fase0_reporte.md`.""")

inv = [("environment.lock", "YAML", 0, "versiones del entorno y prueba MPS"),
       ("pip_freeze.txt", "texto", 0, "pip freeze del venv"),
       ("documentacion/protocolo_original.md", "Markdown", 0, "protocolo recibido (copia)"),
       ("config/entorno.yaml", "YAML", 0, "rutas de herramientas"),
       ("config/fase0.yaml", "YAML", 0, "parámetros y semillas de la Fase 0"),
       ("cpp/remesh_sizing/main.cpp", "C++", 0, "remallador con campo de tamaño"),
       ("src/piloto/metricas.py", "Python", 0, "métricas v1.0"),
       ("scripts/fase0.py", "Python", 0, "corridas de la Fase 0"),
       ("ejecuciones/fase0_log.txt", "log", 0, "salida de la corrida"),
       ("metricas/fase0_mallas_prueba.csv", "CSV", 0, "mallas de prueba, validez y hashes"),
       ("metricas/fase0_calibracion.csv", "CSV", 0, "calibración, 45 mediciones"),
       ("metricas/fase0_calibracion_regresion.json", "JSON", 0, "regresión global y por malla"),
       ("metricas/fase0_repetibilidad.csv", "CSV", 0, "repetibilidad, 120 mediciones"),
       ("metricas/fase0_repetibilidad_resumen.csv", "CSV", 0, "media, s, CV y tiempo por malla × N"),
       ("metricas/fase0_repetibilidad_seleccion.json", "JSON", 0, "criterio y N seleccionado"),
       ("metricas/fase0_reproducibilidad.csv", "CSV", 0, "propio vs. pymeshlab, 15 pares"),
       ("metricas/fase0_reproducibilidad_resumen.json", "JSON", 0, "resumen de diferencias"),
       ("metricas/fase0_humo_remesh.csv", "CSV", 0, "prueba de humo del remallador"),
       ("metricas/fase0_tiempos.json", "JSON", 0, "tiempos por paso"),
       ("analisis/figuras/fase0_calibracion.png", "figura", 0, "ajuste y residuos"),
       ("analisis/figuras/fase0_repetibilidad.png", "figura", 0, "CV y tiempo vs. N"),
       ("analisis/figuras/fase0_reproducibilidad.png", "figura", 0, "propio vs. pymeshlab"),
       ("reportes/fase0_reporte.md", "Markdown", 0, "reporte de la fase")]
R.agregar_inventario([(r, t, f, d, sha256(RAIZ / r)) for r, t, f, d in inv])

R.agregar("pendientes", f"""- [{R.ahora()}] **N de muestras para E95 en las fases siguientes.** El criterio prefijado (CV < 1 %) lo cumple N = {sel['n_seleccionado']} (CV máx. {sel['cv_max_por_n'][0]['cv_max_pct']:.3f} %); con N = 100,000 el CV máx. es {sel['cv_max_por_n'][2]['cv_max_pct']:.3f} % y el tiempo medio {sel['cv_max_por_n'][2]['segundos_media']:.3f} s por evaluación en mallas de 20k caras. Requiere decisión de Iván: qué N fijar antes de la Fase 1.
- [{R.ahora()}] **Filtro de proporción de quads en Objaverse.** Objaverse 1.0 se distribuye en GLB (glTF solo almacena triángulos). Se verificará con el lote de 50 de la Fase 1; si se confirma, requiere decisión de Iván/directores.
- [{R.ahora()}] **Mallas de calibración.** La Fase 0 usó mallas procedurales suaves; no se ha repetido sobre mallas de Objaverse (no descargadas aún).""")
print("ok")
