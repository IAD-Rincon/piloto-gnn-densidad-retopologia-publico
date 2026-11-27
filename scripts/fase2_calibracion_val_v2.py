"""Fase 2, repetición corregida: calibración del presupuesto y E95 en val con varias semillas del remallador.

Cambios respecto a scripts/fase2_calibracion_val.py (config/fase2_v2.yaml):
  - cada pieza × mapa × presupuesto se remalla con varias semillas de QuadriFlow (antes solo la 0);
  - calibración del presupuesto v2 (interpolación log-log, hasta 8 intentos, un intento fallido no la corta);
  - se guardan el historial de la calibración y las dos direcciones de E95.
SOLO val. Escribe metricas/fase2_calibracion_val_v2.csv; mallas en salidas/fase2_val_v2/. Reanudable (jsonl).
Uso: python scripts/fase2_calibracion_val_v2.py [n_piezas_de_prueba]
"""
import functools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from piloto import mapas as Mp
from piloto import metricas as M
from piloto import poligonal as P
from piloto import verificacion as Vf
from piloto.evaluacion import densidad_realizada, medir_malla_quads
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml
from piloto.remallado_quads import remallar_quads_quadriflow
from piloto.tamano import calibrar_presupuesto_v2

CFG = cargar_yaml("config/fase2.yaml")
V2 = cargar_yaml("config/fase2_v2.yaml")
MC = cargar_yaml("config/metricas.yaml")
UM = cargar_yaml("config/fase2_verificador.yaml")


def tarea(arg):
    pid, mapa, B, sem = arg
    fila = {"id": pid, "mapa": mapa, "presupuesto": B, "semilla": sem}
    try:
        g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
        Vg, Fg, a = g["V"], g["F"].astype(np.int64), g["areas"]
        rho = {"UNI": Mp.mapa_uni(a), "CURV": g["curv"], "ORACULO": g["oraculo"]}[mapa]
        rho, ver = Vf.con_respaldo(rho, g["curv"], a, Vf.aristas_unicas(Fg), UM)
        fila.update({"verificador_aceptado": ver["aceptado"], "respaldo": ver["respaldo"]})
        t, tv = CFG["tamano"], V2["tamano"]
        s = Mp.escala_desde_densidad(rho, a, t["escala_min"], t["escala_max"])
        rem = functools.partial(remallar_quads_quadriflow, opciones=("-seed", str(sem)))
        X, caras, info = calibrar_presupuesto_v2(Vg, Fg, s, B, tv["tolerancia_presupuesto"], tv["max_iter"], t["limite_s"], remallar=rem)
        Ft, Q, res = medir_malla_quads(X, caras)
        fila.update(res)
        fila.update({"iteraciones": info["iteraciones"], "pedido_final": info["pedido_final"],
                     "error_presupuesto": info["error_presupuesto"], "dentro_tolerancia": info["dentro_tolerancia"],
                     "segundos": info["segundos_total"], "historial": json.dumps(info["historial"]),
                     "intentos_fallidos": len(info["intentos_fallidos"])})
        if not np.isfinite(X).all():
            raise ValueError("la malla de salida tiene coordenadas no finitas")
        Vd, Fd = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
        fid = M.fidelidad(Vd, Fd, X, Ft, 1.0, MC["n_muestras_e95"], MC["semilla_medicion"])
        fila.update({k: fid[k] for k in ("e95", "p95_ab", "p95_ba", "chamfer")})
        fila.update(densidad_realizada(X, Q, Vg, Mp.normalizar(rho, a, B)))
        P.guardar_obj_poligonal(RAIZ / f"salidas/fase2_val_v2/{mapa}/{B}/s{sem}/{pid}.obj", X, caras)
    except Exception as ex:
        fila["fallo"] = "excepción: " + repr(ex)[:200]
    return fila


if __name__ == "__main__":
    t0 = time.perf_counter()
    g = pd.read_csv(RAIZ / "metricas/fase2_grafos.csv")
    ids = sorted(g[(g["particion"] == "val") & g["error"].isna()]["id"])
    prueba = len(sys.argv) > 1
    if prueba:
        ids = ids[: int(sys.argv[1])]
    nombre = "fase2_calibracion_val_v2" + ("_prueba" if prueba else "")
    jl = RAIZ / f"ejecuciones/{nombre}.jsonl"
    hechas = [json.loads(l) for l in jl.read_text().splitlines()] if jl.exists() else []
    ya = {(f["id"], f["mapa"], f["presupuesto"], f["semilla"]) for f in hechas}
    tareas = [(i, m, B, s) for i in ids for m in ("UNI", "CURV", "ORACULO") for B in CFG["presupuestos"]
              for s in V2["semillas_remallador"]]
    rng = np.random.default_rng(CFG["semilla_global"] + 2)
    tareas = [tareas[k] for k in rng.permutation(len(tareas)) if tareas[k] not in ya]   # orden aleatorizado
    print(f"{len(ya)} hechas, {len(tareas)} por correr", flush=True)
    with ProcessPoolExecutor(V2["calibracion_val"]["procesos"]) as ex, open(jl, "a") as f:
        for k, fila in enumerate(ex.map(tarea, tareas, chunksize=1)):
            f.write(json.dumps(fila, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
            f.flush()
            if k % 100 == 0:
                print(f"{k}/{len(tareas)} · {time.perf_counter() - t0:.0f} s", flush=True)
    df = pd.DataFrame([json.loads(l) for l in jl.read_text().splitlines()])
    if "fallo" not in df:
        df["fallo"] = np.nan
    df.sort_values(["id", "mapa", "presupuesto", "semilla"]).to_csv(RAIZ / f"metricas/{nombre}.csv", index=False)
    print(f"{len(df)} corridas, {int(df['fallo'].notna().sum())} fallos, {time.perf_counter() - t0:.0f} s")
    print(df["fallo"].dropna().astype(str).str[:80].value_counts().to_string())
