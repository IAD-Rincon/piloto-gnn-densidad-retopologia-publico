"""Características por vértice y construcción de los grafos para la GNN."""
from __future__ import annotations

import igl
import numpy as np

from . import mapas as Mp
from .verificacion import aristas_unicas


def caracteristicas(V, F, areas, recorte_percentil: float = 99.0):
    """(n, 9): posición (3), normal (3), curvatura media con signo, curvatura gaussiana, log del área local.

    H y K se recortan a su percentil por malla y se comprimen con asinh. El log del presupuesto se añade aparte.
    """
    L, _ = Mp.operadores(V, F)
    N = igl.per_vertex_normals(V, F)
    N = np.nan_to_num(N)
    H = np.einsum("ij,ij->i", L @ V, N) / (2.0 * areas)
    K = igl.gaussian_curvature(V, F) / areas
    for x in (H, K):
        lim = np.percentile(np.abs(x), recorte_percentil)
        np.clip(x, -lim, lim, out=x)
    return np.column_stack([V, N, np.arcsinh(H), np.arcsinh(K), np.log(areas)]).astype(np.float32)


def aristas_dirigidas(F):
    e = aristas_unicas(F)
    return np.vstack([np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]]).astype(np.int64)
