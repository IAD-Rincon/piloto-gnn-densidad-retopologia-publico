"""Fase 3 (Etapa A): búsqueda de hiperparámetros y 20 corridas finales (4 arquitecturas × 5 semillas).

Reanudable: cada corrida terminada se añade a ejecuciones/fase3/corridas.jsonl y no se repite.
Escribe metricas/fase3_busqueda.csv, metricas/fase3_corridas.csv, metricas/fase3_por_pieza.csv y los pesos de
las corridas finales en ejecuciones/fase3/pesos/.
"""
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from piloto.io_mallas import RAIZ, cargar_yaml

CFG = cargar_yaml("config/fase3.yaml")
UM = cargar_yaml("config/fase2_verificador.yaml")
DIR = RAIZ / "ejecuciones/fase3"
REG = DIR / "corridas.jsonl"
_D = None


def corrida(t):
    global _D
    import torch

    from piloto import entrenamiento as E

    torch.set_num_threads(CFG["hilos_por_corrida"])
    if _D is None:
        _D = E.Datos(E.elegir_dispositivo(CFG["dispositivo"]))
    r = E.entrenar(_D, t["arquitectura"], t["lr"], t["ancho"], t["epocas"], t["semilla"], CFG, UM,
                   guardar_estado=t["etapa"] == "final")
    estado = r.pop("estado")
    if estado is not None:
        (DIR / "pesos").mkdir(parents=True, exist_ok=True)
        torch.save(estado, DIR / "pesos" / f"{t['clave']}.pt")
    r.update({"etapa": t["etapa"], "clave": t["clave"], "orden_ejecucion": t["orden"], "hilos": CFG["hilos_por_corrida"],
              "carga_1min": os.getloadavg()[0], "terminada": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return r


def ejecutar(tareas, semilla_orden):
    hechas = set()
    if REG.exists():
        hechas = {json.loads(l)["clave"] for l in open(REG)}
    rng = np.random.default_rng(semilla_orden)
    orden = rng.permutation(len(tareas))                      # orden de ejecución aleatorizado
    pend = []
    for pos, k in enumerate(orden):
        tareas[k]["orden"] = int(pos)
        if tareas[k]["clave"] not in hechas:
            pend.append(tareas[k])
    with ProcessPoolExecutor(CFG["corridas_en_paralelo"]) as ex:
        for r in ex.map(corrida, pend):
            with open(REG, "a") as f:
                f.write(json.dumps(r) + "\n")
            print(f"{r['clave']}: rho {r['rho_val']:.4f} mae {r['mae_val']:.4f} época {r['mejor_epoca']} "
                  f"{r['segundos_total']:.0f} s", flush=True)
    return [json.loads(l) for l in open(REG)]


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    b = CFG["busqueda"]
    tareas = [{"etapa": "busqueda", "arquitectura": a, "lr": lr, "ancho": w, "epocas": b["epocas"], "semilla": b["semilla"],
               "clave": f"busqueda_{a}_lr{lr}_w{w}"} for a in CFG["arquitecturas"] for lr in b["lr"] for w in b["ancho"]]
    todas = ejecutar(tareas, 1)
    bus = pd.DataFrame([{k: v for k, v in r.items() if k not in ("historial", "por_pieza")} for r in todas if r["etapa"] == "busqueda"])
    bus["elegido"] = bus.groupby("arquitectura")["rho_val"].transform("max") == bus["rho_val"]
    bus.sort_values(["arquitectura", "lr", "ancho"]).to_csv(RAIZ / "metricas/fase3_busqueda.csv", index=False)
    eleg = bus[bus["elegido"]].drop_duplicates("arquitectura").set_index("arquitectura")
    print(eleg[["lr", "ancho", "rho_val", "mae_val"]].to_string(), flush=True)

    f = CFG["final"]
    tareas = [{"etapa": "final", "arquitectura": a, "lr": float(eleg.loc[a, "lr"]), "ancho": int(eleg.loc[a, "ancho"]),
               "epocas": f["epocas"], "semilla": s, "clave": f"final_{a}_s{s}"} for a in CFG["arquitecturas"] for s in f["semillas"]]
    todas = ejecutar(tareas, 2)
    fin = [r for r in todas if r["etapa"] == "final"]
    pd.DataFrame([{k: v for k, v in r.items() if k not in ("historial", "por_pieza")} for r in fin]) \
        .sort_values(["arquitectura", "semilla"]).to_csv(RAIZ / "metricas/fase3_corridas.csv", index=False)
    pd.DataFrame([{"clave": r["clave"], "arquitectura": r["arquitectura"], "semilla": r["semilla"], **p}
                  for r in fin for p in r["por_pieza"]]).to_csv(RAIZ / "metricas/fase3_por_pieza.csv", index=False)
    pd.DataFrame([{"clave": r["clave"], "etapa": r["etapa"], **h} for r in todas for h in r["historial"]]) \
        .to_csv(RAIZ / "metricas/fase3_historial.csv", index=False)
    print("TERMINADO", flush=True)
