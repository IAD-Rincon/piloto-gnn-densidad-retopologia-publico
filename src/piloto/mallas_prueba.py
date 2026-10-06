"""Mallas procedurales de la Fase 0 y operaciones auxiliares (normales, decimación QEM)."""
from __future__ import annotations

import numpy as np
import trimesh


def esfera(subdivisiones: int = 5, radio: float = 1.0):
    m = trimesh.creation.icosphere(subdivisions=subdivisiones, radius=radio)
    return np.asarray(m.vertices, dtype=np.float64), np.asarray(m.faces, dtype=np.int64)


def toro(radio_mayor=1.0, radio_menor=0.35, secciones_mayor=160, secciones_menor=64):
    u = np.linspace(0, 2 * np.pi, secciones_mayor, endpoint=False)
    v = np.linspace(0, 2 * np.pi, secciones_menor, endpoint=False)
    uu, vv = np.meshgrid(u, v, indexing="ij")
    x = (radio_mayor + radio_menor * np.cos(vv)) * np.cos(uu)
    y = (radio_mayor + radio_menor * np.cos(vv)) * np.sin(uu)
    z = radio_menor * np.sin(vv)
    V = np.stack([x, y, z], axis=-1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(secciones_mayor), np.arange(secciones_menor), indexing="ij")
    i2, j2 = (i + 1) % secciones_mayor, (j + 1) % secciones_menor
    idx = lambda a, b: (a * secciones_menor + b).ravel()
    F = np.vstack([
        np.stack([idx(i, j), idx(i2, j), idx(i2, j2)], axis=1),
        np.stack([idx(i, j), idx(i2, j2), idx(i, j2)], axis=1),
    ])
    return V, F.astype(np.int64)


def blob(subdivisiones=5, amplitud=0.18, n_ondas=6, semilla=7):
    """Esfera con radio modulado por ondas de baja frecuencia (superficie suave, no convexa)."""
    V, F = esfera(subdivisiones)
    rng = np.random.default_rng(semilla)
    dirs = rng.normal(size=(n_ondas, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    frec = rng.uniform(1.5, 3.5, size=n_ondas)
    fase = rng.uniform(0, 2 * np.pi, size=n_ondas)
    r = 1.0 + amplitud / n_ondas * np.sin(V @ (dirs * frec[:, None]).T + fase).sum(axis=1)
    return V * r[:, None], F


def normales_vertice(V, F):
    return np.asarray(trimesh.Trimesh(V, F, process=False).vertex_normals, dtype=np.float64)


def desplazar_normal(V, F, d: float):
    """Desplaza cada vértice una distancia d a lo largo de su normal."""
    return V + d * normales_vertice(V, F)


def decimar_qem(V, F, n_caras: int):
    """Simplificación por métricas de error cuádrico (pymeshlab)."""
    import pymeshlab

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=V.astype(np.float64), face_matrix=F.astype(np.int32)))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(n_caras), preservetopology=True,
                                                 preservenormal=True, qualitythr=0.3)
    m = ms.current_mesh()
    return np.asarray(m.vertex_matrix(), dtype=np.float64), np.asarray(m.face_matrix(), dtype=np.int64)
