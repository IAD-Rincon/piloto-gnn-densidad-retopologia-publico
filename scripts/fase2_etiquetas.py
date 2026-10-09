"""Fase 2 (pasos 1–3 y 5): malla del grafo, etiqueta ORÁCULO, mapas UNI y CURV, umbrales del verificador.

Escribe derivados/grafos/<id>.npz (V, F, areas, densidad ORÁCULO y CURV normalizadas a integral 1, |H|),
metricas/fase2_grafos.csv, config/fase2_verificador.yaml (umbrales, solo con train),
metricas/fase2_etiquetas_estadisticas.csv y metricas/fase2_verificador.csv.
"""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import yaml

from piloto import etiquetas as E
from piloto import mapas as Mp
from piloto import metricas as M
from piloto import poligonal as P
from piloto import verificacion as Vf
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml, rel
from piloto.mallas_prueba import decimar_qem

CFG = cargar_yaml("config/fase2.yaml")
MC = cargar_yaml("config/metricas.yaml")
DIR = RAIZ / "derivados/grafos"


def procesar(pid):
    fila = {"id": pid}
    try:
        V, F = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
        Vg, Fg = decimar_qem(V, F, CFG["grafo"]["tri_objetivo"])
        val = M.validez_topologica(Vg, Fg, autointersecciones=False)
        fila.update({"vertices_grafo": len(Vg), "tri_grafo": len(Fg), "grafo_componentes": val["componentes"],
                     "grafo_no_manifold": val["aristas_no_manifold"], "grafo_borde": val["aristas_borde"],
                     "e95_grafo_densa": M.e95(V, F, Vg, Fg, 1.0, MC["n_muestras_e95"], MC["semilla_medicion"])})
        if val["componentes"] != 1 or val["aristas_no_manifold"] or val["aristas_borde"] or val["caras_degeneradas"]:
            fila["error"] = "malla del grafo no válida"
            return fila
        L, a = Mp.operadores(Vg, Fg)
        Va, caras = P.leer_obj_poligonal(RAIZ / f"referencias/man_proxy/{pid}.obj")
        rho_o, cruda = E.oraculo(Vg, L, a, Va, caras, CFG["etiqueta"]["radio_suavizado"])
        rho_c, H = Mp.mapa_curv(Vg, L, a, CFG["curv"]["epsilon"], CFG["etiqueta"]["radio_suavizado"],
                                CFG["curv"]["recorte_percentil"])
        DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(DIR / f"{pid}.npz", V=Vg, F=Fg.astype(np.int32), areas=a, oraculo=rho_o, curv=rho_c,
                            oraculo_crudo=cruda, H_abs=H)
        ar = Vf.aristas_unicas(Fg)
        area = a.sum()
        for nombre, rho in (("oraculo", rho_o), ("curv", rho_c), ("uni", Mp.mapa_uni(a))):
            e = Vf.estadisticos(rho, a, ar)
            r = np.log(rho * area)
            fila.update({f"{nombre}_log_min": e["log_min"], f"{nombre}_log_max": e["log_max"],
                         f"{nombre}_salto_max": e["salto_max"], f"{nombre}_log_p05": float(np.percentile(r, 5)),
                         f"{nombre}_log_p50": float(np.median(r)), f"{nombre}_log_p95": float(np.percentile(r, 95))})
        s = Mp.escala_desde_densidad(rho_o, a, CFG["tamano"]["escala_min"], CFG["tamano"]["escala_max"])
        fila.update({"area": float(area), "escala_oraculo_min": float(s.min()), "escala_oraculo_max": float(s.max()),
                     "frac_escala_acotada": float(((s <= CFG["tamano"]["escala_min"]) | (s >= CFG["tamano"]["escala_max"])).mean()),
                     "ruta_grafo": rel(DIR / f"{pid}.npz")})
    except Exception as ex:
        fila["error"] = repr(ex)[:300]
    return fila


if __name__ == "__main__":
    t0 = time.perf_counter()
    ident = pd.read_csv(RAIZ / "grupos/identidad.csv")
    with ProcessPoolExecutor(12) as ex:
        filas = list(ex.map(procesar, ident["id"], chunksize=4))
    g = pd.DataFrame(filas).merge(ident[["id", "particion", "grupo", "fuente"]], on="id")
    if "error" not in g:
        g["error"] = np.nan
    g.to_csv(RAIZ / "metricas/fase2_grafos.csv", index=False)
    ok = g[g["error"].isna()]

    # ---- umbrales del verificador: SOLO con los mapas ORÁCULO de train
    v = CFG["verificador"]
    tr = ok[ok["particion"] == "train"]
    q, h = v["percentil_umbral"], v["holgura"]
    um = {"log_min": float(np.percentile(tr["oraculo_log_min"], 100 - q) * h),
          "log_max": float(np.percentile(tr["oraculo_log_max"], q) * h),
          "salto_max": float(np.percentile(tr["oraculo_salto_max"], q) * h)}
    (RAIZ / "config/fase2_verificador.yaml").write_text(yaml.safe_dump(
        {"origen": f"percentil {q} (y {100 - q} para el mínimo) de los mapas ORÁCULO de train, por holgura {h}",
         "n_mapas_train": int(len(tr)), "unidades": "log de la densidad relativa a la uniforme", **um}, allow_unicode=True, sort_keys=False))

    filas_v, filas_e = [], []
    for part, sub in ok.groupby("particion"):
        for nombre in ("uni", "curv", "oraculo"):
            mot = np.select([sub[f"{nombre}_log_min"] < um["log_min"], sub[f"{nombre}_log_max"] > um["log_max"],
                             sub[f"{nombre}_salto_max"] > um["salto_max"]],
                            ["por debajo del límite mínimo", "por encima del límite máximo", "salto entre vecinos"], "")
            filas_v.append({"particion": part, "mapa": nombre, "n": len(sub), "aceptados": int((mot == "").sum()),
                            "tasa_aceptacion": float((mot == "").mean()),
                            **{m: int((mot == m).sum()) for m in ("por debajo del límite mínimo", "por encima del límite máximo", "salto entre vecinos")}})
            if nombre != "uni":
                filas_e.append({"particion": part, "mapa": nombre, "n": len(sub),
                                "min": sub[f"{nombre}_log_min"].min(), "p05": sub[f"{nombre}_log_p05"].median(),
                                "mediana": sub[f"{nombre}_log_p50"].median(), "p95": sub[f"{nombre}_log_p95"].median(),
                                "max": sub[f"{nombre}_log_max"].max(), "salto_max_mediana": sub[f"{nombre}_salto_max"].median()})
    pd.DataFrame(filas_v).to_csv(RAIZ / "metricas/fase2_verificador.csv", index=False)
    pd.DataFrame(filas_e).to_csv(RAIZ / "metricas/fase2_etiquetas_estadisticas.csv", index=False)
    print(f"{len(g)} piezas, {len(ok)} con grafo válido, {time.perf_counter() - t0:.0f} s")
    print(g["error"].fillna("ok").value_counts().to_string())
    print(um)
    print(pd.DataFrame(filas_v).to_string(index=False))
    print(pd.DataFrame(filas_e).round(3).to_string(index=False))
    print(ok[["vertices_grafo", "e95_grafo_densa", "escala_oraculo_min", "escala_oraculo_max", "frac_escala_acotada"]].describe().round(4).to_string())
