"""Mapas de densidad sobre la malla del grafo: operadores, suavizado, normalización, UNI y CURV."""
from __future__ import annotations

import numpy as np
import potpourri3d as pp3d
import scipy.sparse as sp
import scipy.sparse.linalg as spla


def operadores(V, F):
    """(L, a): laplaciano cotangente (semidefinido positivo) y áreas por vértice (masa concentrada)."""
    L = pp3d.cotan_laplacian(V, F, denom_eps=1e-10)
    a = np.asarray(pp3d.vertex_areas(V, F)).ravel()
    return sp.csr_matrix(L), np.maximum(a, 1e-16)


def suavizar(u, L, a, radio: float):
    """Difusión de calor implícita: (M + t·L) x = M·u con t = radio². Conserva la integral de u."""
    if radio <= 0:
        return np.asarray(u, float).copy()
    M = sp.diags(a)
    return spla.spsolve((M + radio**2 * L).tocsc(), M @ np.asarray(u, float))


def normalizar(rho, a, presupuesto: float = 1.0):
    """Escala la densidad para que su integral sobre la superficie sea `presupuesto`."""
    rho = np.asarray(rho, float)
    return rho * (presupuesto / float(np.sum(rho * a)))


def mapa_uni(a):
    return normalizar(np.ones(len(a)), a)


def curvatura_media_abs(V, L, a):
    """|H| por vértice a partir del vector de curvatura media: |L·V| / (2·a)."""
    return np.linalg.norm(L @ V, axis=1) / (2.0 * a)


def mapa_curv(V, L, a, epsilon: float, radio: float, recorte_percentil: float = 99.0):
    """Densidad ∝ (ε + |H|), con |H| recortada a su percentil, suavizada y normalizada como el oráculo."""
    H = curvatura_media_abs(V, L, a)
    H = np.minimum(H, np.percentile(H, recorte_percentil))
    return normalizar(np.maximum(suavizar(epsilon + H, L, a, radio), 1e-12), a), H


def escala_desde_densidad(rho, a, escala_min: float, escala_max: float):
    """Multiplicador de arista por vértice para QuadriFlow: s = √(densidad uniforme / densidad), acotado.

    Con s = 1 en todos los vértices el remallador reparte las caras de forma uniforme; el número total de
    caras se ajusta aparte (calibración del presupuesto).
    """
    rho = normalizar(rho, a)
    uniforme = 1.0 / float(a.sum())
    return np.clip(np.sqrt(uniforme / rho), escala_min, escala_max)
