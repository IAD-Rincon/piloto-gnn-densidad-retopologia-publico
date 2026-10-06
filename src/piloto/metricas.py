"""Métricas del piloto (Fase 0).

Convenciones:
- V: (n, 3) float64; F: (m, 3) int, mallas triangulares.
- Toda distancia se normaliza por la diagonal de la caja envolvente del ORIGINAL
  (se pasa explícitamente como `diagonal`).
- El muestreo es uniforme por área con semilla explícita.
"""
from __future__ import annotations

import igl
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

VERSION_METRICAS = "1.0"

CUANTILES_FORMA = (0.05, 0.25, 0.50, 0.75, 0.95)


# ---------------------------------------------------------------- geometría base
def diagonal_caja(V: np.ndarray) -> float:
    return float(np.linalg.norm(V.max(axis=0) - V.min(axis=0)))


def areas_caras(V: np.ndarray, F: np.ndarray) -> np.ndarray:
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)


def muestrear_superficie(V: np.ndarray, F: np.ndarray, n: int, semilla: int) -> np.ndarray:
    """n puntos uniformes por área sobre la superficie."""
    rng = np.random.default_rng(semilla)
    areas = areas_caras(V, F)
    caras = rng.choice(len(F), size=n, p=areas / areas.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    u, v, w = 1.0 - s, s * (1.0 - r2), s * r2
    return u[:, None] * V[F[caras, 0]] + v[:, None] * V[F[caras, 1]] + w[:, None] * V[F[caras, 2]]


def distancia_punto_superficie(P: np.ndarray, V: np.ndarray, F: np.ndarray) -> np.ndarray:
    """Distancia euclidiana de cada punto de P a la superficie (V, F)."""
    sqd = igl.point_mesh_squared_distance(
        np.ascontiguousarray(P, dtype=np.float64),
        np.ascontiguousarray(V, dtype=np.float64),
        np.ascontiguousarray(F, dtype=np.int64),
    )[0]
    return np.sqrt(np.maximum(sqd, 0.0))


# ---------------------------------------------------------------- fidelidad
def distancias_bidireccionales(VA, FA, VB, FB, n_muestras: int, semilla: int):
    """(d_AB, d_BA): muestras de A hacia la superficie de B y de B hacia la de A.

    Las dos direcciones usan flujos aleatorios distintos derivados de la semilla.
    """
    sa, sb = np.random.SeedSequence(semilla).generate_state(2)
    d_ab = distancia_punto_superficie(muestrear_superficie(VA, FA, n_muestras, int(sa)), VB, FB)
    d_ba = distancia_punto_superficie(muestrear_superficie(VB, FB, n_muestras, int(sb)), VA, FA)
    return d_ab, d_ba


def fidelidad(VA, FA, VB, FB, diagonal: float, n_muestras: int, semilla: int) -> dict:
    """E95 y Chamfer simétrica, normalizadas por `diagonal` (la del original).

    E95     = max(p95(d_AB), p95(d_BA)) / diagonal
    Chamfer = (media(d_AB) + media(d_BA)) / 2 / diagonal
    """
    d_ab, d_ba = distancias_bidireccionales(VA, FA, VB, FB, n_muestras, semilla)
    p95_ab, p95_ba = np.percentile(d_ab, 95), np.percentile(d_ba, 95)
    return {
        "e95": float(max(p95_ab, p95_ba) / diagonal),
        "p95_ab": float(p95_ab / diagonal),
        "p95_ba": float(p95_ba / diagonal),
        "chamfer": float(0.5 * (d_ab.mean() + d_ba.mean()) / diagonal),
        "media_ab": float(d_ab.mean() / diagonal),
        "media_ba": float(d_ba.mean() / diagonal),
        "max_ab": float(d_ab.max() / diagonal),
        "max_ba": float(d_ba.max() / diagonal),
    }


def e95(VA, FA, VB, FB, diagonal: float, n_muestras: int, semilla: int) -> float:
    return fidelidad(VA, FA, VB, FB, diagonal, n_muestras, semilla)["e95"]


def chamfer(VA, FA, VB, FB, diagonal: float, n_muestras: int, semilla: int) -> float:
    return fidelidad(VA, FA, VB, FB, diagonal, n_muestras, semilla)["chamfer"]


# ---------------------------------------------------------------- presupuesto
def error_presupuesto(n_caras: int, presupuesto: int) -> float:
    """Error relativo con signo del número de caras: (obtenidas - objetivo) / objetivo."""
    return (n_caras - presupuesto) / presupuesto


# ---------------------------------------------------------------- validez
def _aristas(F: np.ndarray):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    return np.unique(e, axis=0, return_counts=True)


def n_autointersecciones(V: np.ndarray, F: np.ndarray) -> int:
    """Número de caras implicadas en autointersecciones (filtro de pymeshlab)."""
    import pymeshlab

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=V.astype(np.float64), face_matrix=F.astype(np.int32)))
    ms.compute_selection_by_self_intersections_per_face()
    return int(ms.current_mesh().selected_face_number())


def validez_topologica(V: np.ndarray, F: np.ndarray, autointersecciones: bool = True,
                       tol_area_rel: float = 1e-14) -> dict:
    """Conteos de defectos. `valida` exige cero en todos y una sola componente.

    - aristas_no_manifold: aristas con más de 2 caras incidentes.
    - aristas_borde: aristas con 1 cara (se informa; no invalida por sí sola).
    - caras_degeneradas: índices repetidos o área <= tol_area_rel * diagonal².
    - componentes: componentes conexas por vértices compartidos.
    """
    F = np.asarray(F)
    _, cuentas = _aristas(F)
    rep = (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])
    deg = rep | (areas_caras(V, F) <= tol_area_rel * diagonal_caja(V) ** 2)
    usados = np.unique(F)
    n = len(V)
    A = sp.coo_matrix(
        (np.ones(3 * len(F)), (np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]])),
        shape=(n, n),
    )
    _, etiquetas = connected_components(A, directed=False)
    res = {
        "aristas_no_manifold": int((cuentas > 2).sum()),
        "aristas_borde": int((cuentas == 1).sum()),
        "caras_degeneradas": int(deg.sum()),
        "componentes": int(len(np.unique(etiquetas[usados]))),
        "autointersecciones": n_autointersecciones(V, F) if autointersecciones else -1,
    }
    res["valida"] = bool(
        res["aristas_no_manifold"] == 0
        and res["caras_degeneradas"] == 0
        and res["componentes"] == 1
        and res["autointersecciones"] <= 0
    )
    return res


# ---------------------------------------------------------------- forma de cara
def forma_caras(V: np.ndarray, F: np.ndarray, cuantiles=CUANTILES_FORMA) -> dict:
    """Cuantiles de la relación de aspecto y del ángulo mínimo (grados).

    Relación de aspecto = circunradio / (2 · inradio): 1 para el equilátero, crece al degenerar.
    """
    p0, p1, p2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    a = np.linalg.norm(p1 - p2, axis=1)
    b = np.linalg.norm(p0 - p2, axis=1)
    c = np.linalg.norm(p0 - p1, axis=1)
    area = areas_caras(V, F)
    s = 0.5 * (a + b + c)
    with np.errstate(divide="ignore", invalid="ignore"):
        aspecto = (a * b * c) * s / (8.0 * area**2)  # R/(2r) = abc·s / (8·A²)
        cos = np.stack([
            (b**2 + c**2 - a**2) / (2 * b * c),
            (a**2 + c**2 - b**2) / (2 * a * c),
            (a**2 + b**2 - c**2) / (2 * a * b),
        ], axis=1)
    ang = np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))
    ang_min = np.nanmin(ang, axis=1)
    aspecto = np.where(np.isfinite(aspecto), aspecto, np.inf)
    res = {}
    for q in cuantiles:
        res[f"aspecto_q{int(q * 100):02d}"] = float(np.quantile(aspecto, q))
        res[f"ang_min_q{int(q * 100):02d}"] = float(np.nanquantile(ang_min, q))
    return res
