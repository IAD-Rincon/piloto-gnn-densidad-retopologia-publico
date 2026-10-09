"""Fase 1, paso 4: normaliza cada pieza aceptada y genera su malla densa.

  referencias/man_proxy/<id>.obj   malla del artista ("MAN proxy"), poligonal, normalizada (diagonal 1, centrada)
  derivados/densas/<id>.ply        Catmull-Clark x2 + remallado por vóxeles (100k–200k triángulos)
  grupos/piezas_densas.csv         E95 densa vs artista, validez, tamaño de vóxel, exclusiones

Uso: python scripts/fase1_densa.py [n]   (n = solo las primeras n piezas, para prueba)
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
import pandas as pd

from piloto import metricas as M
from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml, entorno, rel, sha256

CFG = cargar_yaml("config/fase1_densa.yaml")
MC = cargar_yaml("config/metricas.yaml")
PIEZAS, MAN, DENSAS = RAIZ / "derivados/fase1/piezas", RAIZ / "referencias/man_proxy", RAIZ / "derivados/densas"


def normalizar(pid):
    V, caras = P.leer_obj_poligonal(PIEZAS / f"{pid}.obj")
    lo, hi = V.min(axis=0), V.max(axis=0)
    diag = float(np.linalg.norm(hi - lo))
    Vn = (V - 0.5 * (lo + hi)) / diag
    P.guardar_obj_poligonal(MAN / f"{pid}.obj", Vn, caras)
    return pid, diag


def blender_tanda(arg):
    k, ids = arg
    d = RAIZ / f"ejecuciones/fase1_densa/tanda_{k:03d}"
    d.mkdir(parents=True, exist_ok=True)
    ent = {"cfg": CFG, "mallas": {i: {"entrada": str(MAN / f"{i}.obj"), "salida": str(DENSAS / f"{i}.ply")} for i in ids}}
    (d / "entrada.json").write_text(json.dumps(ent))
    p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--python",
                        str(RAIZ / "src/blender/malla_densa.py"), "--", str(d / "entrada.json"), str(d / "salida.json")],
                       capture_output=True, text=True)
    (d / "blender.log").write_text(p.stdout + p.stderr)
    return json.loads((d / "salida.json").read_text()) if (d / "salida.json").exists() else {}


def medir(arg):
    pid, b = arg
    fila = {"id": pid, **{k: v for k, v in b.items() if k != "historial"}}
    if "error" in b or not (DENSAS / f"{pid}.ply").exists():
        fila.setdefault("error", "sin salida de Blender")
        return fila
    try:
        Va, caras = P.leer_obj_poligonal(MAN / f"{pid}.obj")
        Fa, _ = P._abanico(caras)
        Vd, Fd = cargar_malla(DENSAS / f"{pid}.ply")
        r = M.fidelidad(Va, Fa, Vd, Fd, 1.0, MC["n_muestras_e95"], MC["semilla_medicion"])   # diagonal del artista = 1
        v = M.validez_topologica(Vd, Fd, autointersecciones=False)
        fila.update({"e95_densa_artista": r["e95"], "p95_artista_a_densa": r["p95_ab"], "p95_densa_a_artista": r["p95_ba"],
                     "chamfer_densa_artista": r["chamfer"], "densa_componentes": v["componentes"],
                     "densa_aristas_no_manifold": v["aristas_no_manifold"], "densa_aristas_borde": v["aristas_borde"],
                     "densa_caras_degeneradas": v["caras_degeneradas"], "ruta_densa": rel(DENSAS / f"{pid}.ply"),
                     "sha256_densa": sha256(DENSAS / f"{pid}.ply"), "ruta_artista": rel(MAN / f"{pid}.obj"),
                     "sha256_artista": sha256(MAN / f"{pid}.obj")})
    except Exception as e:
        fila["error"] = repr(e)[:300]
    return fila


if __name__ == "__main__":
    t0 = time.perf_counter()
    piezas = pd.read_csv(RAIZ / "grupos/piezas.csv")
    ids = sorted(piezas[piezas["pasa"]]["id"])
    prueba = len(sys.argv) > 1
    if prueba:
        ids = ids[:: max(1, len(ids) // int(sys.argv[1]))][: int(sys.argv[1])]
    with ProcessPoolExecutor(12) as ex:
        diag = dict(ex.map(normalizar, ids, chunksize=8))
    tandas = [(k, ids[i:i + 12]) for k, i in enumerate(range(0, len(ids), 12))]
    res = {}
    with ThreadPoolExecutor(CFG["procesos_blender"]) as ex:
        for r in ex.map(blender_tanda, tandas):
            res.update(r)
    t_blender = time.perf_counter() - t0
    with ProcessPoolExecutor(10) as ex:
        filas = list(ex.map(medir, [(i, res.get(i, {"error": "Blender no devolvió resultado"})) for i in ids], chunksize=4))
    df = pd.DataFrame(filas)
    df["diagonal_original"] = df["id"].map(diag)
    if "error" not in df:
        df["error"] = np.nan
    df["motivo_exclusion"] = np.select(
        [df["error"].notna(), ~df["en_rango"].fillna(False).astype(bool),
         df["e95_densa_artista"] > CFG["e95_densa_artista_max"], df["densa_componentes"] != 1],
        ["error al generar la densa", "triángulos fuera de rango", "E95 densa-artista sobre el umbral",
         "la densa no tiene una sola componente"], default="")
    df["usable"] = df["motivo_exclusion"] == ""
    salida = "grupos/piezas_densas_prueba.csv" if prueba else "grupos/piezas_densas.csv"
    df.to_csv(RAIZ / salida, index=False)
    print(f"{len(df)} piezas; Blender {t_blender:.0f} s; total {time.perf_counter() - t0:.0f} s")
    print(df["motivo_exclusion"].replace("", "usable").value_counts().to_string())
    print(df[["tri_densa", "iteraciones_voxel", "e95_densa_artista", "p95_artista_a_densa", "p95_densa_a_artista",
              "densa_componentes", "densa_aristas_borde"]].describe().round(4).to_string())
