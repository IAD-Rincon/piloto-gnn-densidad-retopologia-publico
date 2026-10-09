"""Inferencia con el modelo congelado: mapa de densidad GNN para una malla del grafo."""
from __future__ import annotations

import numpy as np
import torch
import yaml

from . import grafo as G
from .io_mallas import RAIZ, cargar_yaml
from .modelos import Red

_CACHE = {}


def cargar_congelado():
    if "m" not in _CACHE:
        conf = yaml.safe_load((RAIZ / "ejecuciones/congelado/config.yaml").read_text())
        m = Red(conf["arquitectura"], len(conf["caracteristicas"]), conf["ancho"], conf["capas"], conf["gat_cabezas"])
        m.load_state_dict(torch.load(RAIZ / "ejecuciones/congelado/pesos.pt", weights_only=True))
        m.eval()
        _CACHE["m"], _CACHE["conf"] = m, conf
    return _CACHE["m"], _CACHE["conf"]


@torch.no_grad()
def predecir_densidad(V, F, areas, presupuesto: float):
    """Densidad por vértice predicha por la GNN (sin verificar ni renormalizar; eso lo hace el verificador)."""
    m, conf = cargar_congelado()
    n = conf["normalizacion"]
    recorte = cargar_yaml("config/fase3.yaml")["recorte_curvatura_percentil"]
    x = (G.caracteristicas(V, F, areas, recorte) - np.array(n["x_media"], np.float32)) / np.array(n["x_desv"], np.float32)
    lb = (np.log(presupuesto) - n["logB_media"]) / n["logB_desv"]
    x = torch.from_numpy(np.column_stack([x, np.full(len(V), lb, np.float32)]).astype(np.float32))
    ei = torch.from_numpy(G.aristas_dirigidas(F))
    return np.exp(m(x, ei).numpy().astype(np.float64) * n["y_desv"] + n["y_media"])
