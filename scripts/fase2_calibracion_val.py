"""Fase 2 (paso 4): calibración del presupuesto y seguimiento del mapa por QuadriFlow, SOLO en val.

Para cada pieza de val × mapa (UNI, CURV, ORÁCULO) × presupuesto: calibra, remalla y mide.
Escribe metricas/fase2_calibracion_val.csv y ..._resumen.csv. Las mallas se guardan en salidas/fase2_val/.
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from piloto import mapas as Mp
from piloto import poligonal as P
from piloto import verificacion as Vf
from piloto.evaluacion import evaluar
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml

CFG = cargar_yaml("config/fase2.yaml")
MC = cargar_yaml("config/metricas.yaml")
UM = cargar_yaml("config/fase2_verificador.yaml")


def tarea(arg):
    pid, mapa, B = arg
    fila = {"id": pid, "mapa": mapa, "presupuesto": B}
    try:
        g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
        Vg, Fg, a = g["V"], g["F"].astype(np.int64), g["areas"]
        rho = {"UNI": Mp.mapa_uni(a), "CURV": g["curv"], "ORACULO": g["oraculo"]}[mapa]
        rho, ver = Vf.con_respaldo(rho, g["curv"], a, Vf.aristas_unicas(Fg), UM)
        fila.update({"verificador_aceptado": ver["aceptado"], "respaldo": ver["respaldo"], "motivo_verificador": ver["motivo"]})
        Vd, Fd = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
        r = evaluar(Vg, Fg, a, rho, B, Vd, Fd, CFG["tamano"], MC)
        X, caras = r.pop("_X", None), r.pop("_caras", None)
        fila.update(r)
        if X is not None:
            P.guardar_obj_poligonal(RAIZ / f"salidas/fase2_val/{mapa}/{B}/{pid}.obj", X, caras)
    except Exception as ex:
        fila["fallo"] = "excepción: " + repr(ex)[:160]
    return fila


if __name__ == "__main__":
    t0 = time.perf_counter()
    g = pd.read_csv(RAIZ / "metricas/fase2_grafos.csv")
    ids = sorted(g[(g["particion"] == "val") & g["error"].isna()]["id"])
    if len(sys.argv) > 1:
        ids = ids[: int(sys.argv[1])]
    tareas = [(i, m, B) for i in ids for m in ("UNI", "CURV", "ORACULO") for B in CFG["presupuestos"]]
    rng = np.random.default_rng(CFG["semilla_global"])
    orden = rng.permutation(len(tareas))                     # orden de ejecución aleatorizado
    with ProcessPoolExecutor(CFG["calibracion_val"]["procesos"]) as ex:
        filas = list(ex.map(tarea, [tareas[k] for k in orden], chunksize=1))
    df = pd.DataFrame(filas)
    df["orden_ejecucion"] = np.arange(len(df))
    if "fallo" not in df:
        df["fallo"] = np.nan
    salida = "fase2_calibracion_val" + ("_prueba" if len(sys.argv) > 1 else "")
    df.sort_values(["id", "mapa", "presupuesto"]).to_csv(RAIZ / f"metricas/{salida}.csv", index=False)
    ok = df[df["fallo"].isna()]
    res = ok.groupby(["mapa", "presupuesto"]).agg(
        n=("id", "size"), dentro_tolerancia=("dentro_tolerancia", "mean"), iter_media=("iteraciones", "mean"),
        iter_max=("iteraciones", "max"), err_abs_mediana=("error_presupuesto", lambda x: x.abs().median()),
        err_abs_max=("error_presupuesto", lambda x: x.abs().max()), validas=("valida", "mean"),
        prop_quads=("prop_quads", "mean"), regulares=("vertices_regulares", "median"),
        e95_mediana=("e95", "median"), e95_media=("e95", "mean"), aspecto_q95=("aspecto_q95", "median"),
        spearman=("rho_spearman_pedida_obtenida", "median"), pendiente=("pendiente_loglog", "median"),
        seg_mediana=("segundos", "median")).reset_index()
    res["fallos"] = res.apply(lambda r: int(((df["mapa"] == r["mapa"]) & (df["presupuesto"] == r["presupuesto"]) & df["fallo"].notna()).sum()), axis=1)
    res.to_csv(RAIZ / f"metricas/{salida}_resumen.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"{len(df)} corridas, {int(df['fallo'].notna().sum())} fallos, {time.perf_counter() - t0:.0f} s")
    print(res.round(4).to_string(index=False))
    print(df["fallo"].dropna().astype(str).str[:60].value_counts().to_string())
