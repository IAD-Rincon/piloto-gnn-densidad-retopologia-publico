"""Etiqueta de densidad (ORÁCULO): densidad local de caras de la malla del artista, llevada a la malla del grafo."""
from __future__ import annotations

import igl
import numpy as np
import scipy.sparse as sp

from . import metricas as M
from .mapas import normalizar, suavizar
from .poligonal import _abanico


def densidad_artista(Va, caras):
    """Por cara poligonal del artista: 1 / área media de las caras de su 1-anillo (las que comparten vértice).

    Devuelve (densidad por cara, F triangulada en abanico, cara de cada triángulo).
    """
    F, dueno = _abanico(caras)
    area = np.bincount(dueno, weights=M.areas_caras(Va, F), minlength=len(caras))
    filas = np.repeat(np.arange(len(caras)), [len(c) for c in caras])
    B = sp.csr_matrix((np.ones(len(filas)), (filas, np.concatenate(caras))), shape=(len(caras), len(Va)))
    Nb = (B @ B.T).astype(bool).astype(float)          # caras vecinas (incluida ella misma)
    media = (Nb @ area) / np.asarray(Nb.sum(axis=1)).ravel()
    return 1.0 / np.maximum(media, 1e-300), F, dueno


def oraculo(Vg, L, a, Va, caras, radio: float):
    """Densidad ORÁCULO por vértice del grafo, suavizada y normalizada a integral 1.

    Cada vértice del grafo se proyecta al punto más cercano de la malla del artista y toma la densidad de esa cara.
    """
    dens, Fa, dueno = densidad_artista(Va, caras)
    _, tri, _ = igl.point_mesh_squared_distance(np.ascontiguousarray(Vg), np.ascontiguousarray(Va),
                                                np.ascontiguousarray(Fa))
    cruda = dens[dueno[np.asarray(tri).ravel()]]
    return normalizar(np.maximum(suavizar(cruda, L, a, radio), 1e-12), a), cruda
