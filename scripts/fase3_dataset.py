"""Fase 3: arma el conjunto de grafos (train y val) con características y etiquetas. test_proxy NO se incluye.

Escribe derivados/gnn/dataset_train_val.pt y metricas/fase3_dataset.json (estadísticos de normalización, solo train).
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import torch

from piloto import grafo as G
from piloto import verificacion as Vf
from piloto.io_mallas import RAIZ, cargar_yaml

CFG = cargar_yaml("config/fase3.yaml")
UM = cargar_yaml("config/fase2_verificador.yaml")


def uno(pid):
    g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
    V, F, a = g["V"], g["F"].astype(np.int64), g["areas"]
    ok, motivo, _ = Vf.verificar(g["oraculo"], a, Vf.aristas_unicas(F), UM)
    return {"id": pid, "x": G.caracteristicas(V, F, a, CFG["recorte_curvatura_percentil"]), "ei": G.aristas_dirigidas(F),
            "y": np.log(g["oraculo"]).astype(np.float32), "curv": np.log(g["curv"]).astype(np.float32),
            "areas": a.astype(np.float32), "etiqueta_valida": ok, "motivo": motivo}


if __name__ == "__main__":
    gr = pd.read_csv(RAIZ / "metricas/fase2_grafos.csv")
    gr = gr[gr["error"].isna() & gr["particion"].isin(["train", "val"])]
    with ProcessPoolExecutor(12) as ex:
        datos = list(ex.map(uno, gr["id"], chunksize=4))
    part, grupo = dict(zip(gr["id"], gr["particion"])), dict(zip(gr["id"], gr["grupo"]))
    excl = [d["id"] for d in datos if not d["etiqueta_valida"]]
    datos = [d for d in datos if d["etiqueta_valida"]]
    tr = [d for d in datos if part[d["id"]] == "train"]
    X = np.vstack([d["x"] for d in tr])
    Y = np.concatenate([d["y"] for d in tr])
    logB = np.log(np.array(CFG["presupuestos"], float))
    # y de entrenamiento = log densidad unitaria + log presupuesto (presupuestos equiprobables)
    norm = {"x_media": X.mean(0).tolist(), "x_desv": X.std(0).tolist(),
            "y_media": float(Y.mean() + logB.mean()), "y_desv": float(np.sqrt(Y.var() + logB.var())),
            "logB_media": float(logB.mean()), "logB_desv": float(logB.std())}
    salida = {"norm": norm, "grafos": [{"id": d["id"], "particion": part[d["id"]], "grupo": grupo[d["id"]],
                                        "x": torch.from_numpy(d["x"]), "ei": torch.from_numpy(d["ei"]),
                                        "y": torch.from_numpy(d["y"]), "curv": torch.from_numpy(d["curv"]),
                                        "areas": torch.from_numpy(d["areas"])} for d in datos]}
    (RAIZ / "derivados/gnn").mkdir(parents=True, exist_ok=True)
    torch.save(salida, RAIZ / "derivados/gnn/dataset_train_val.pt")
    info = {"train": len(tr), "val": len(datos) - len(tr), "excluidos_etiqueta_no_valida": excl,
            "vertices_train": int(len(X)), "caracteristicas": CFG["caracteristicas"], "norm": norm}
    (RAIZ / "metricas/fase3_dataset.json").write_text(json.dumps(info, indent=1))
    print({k: v for k, v in info.items() if k != "norm"})
