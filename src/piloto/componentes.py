"""Componente principal y reparación manifold (enmienda E-004)."""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

from . import metricas as M

PASOS_REPARACION = ("caras_degeneradas", "caras_duplicadas", "caras_por_arista_no_manifold",
                    "vertices_no_manifold_separados", "fragmentos_descartados")


def cargar_glb_fusionado(ruta, tol_rel: float = 1e-6):
    """Lee un GLB como una sola malla (con las transformaciones de la escena) y fusiona vértices coincidentes."""
    import trimesh

    esc = trimesh.load(ruta, force="scene", process=False)
    m = esc.to_mesh()
    return fusionar_vertices(np.asarray(m.vertices, float), np.asarray(m.faces, np.int64), tol_rel)


def fusionar_vertices(V, F, tol_rel: float = 1e-6):
    """Fusiona vértices a menos de tol_rel · diagonal (rejilla de cuantización)."""
    tol = tol_rel * M.diagonal_caja(V)
    claves = np.round((V - V.min(axis=0)) / tol).astype(np.int64)
    _, primero, inv = np.unique(claves, axis=0, return_index=True, return_inverse=True)
    return V[primero], inv.ravel()[F]


def etiquetas_componentes(V, F):
    n = len(V)
    A = sp.coo_matrix((np.ones(3 * len(F)), (np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]])),
                      shape=(n, n))
    _, et = connected_components(A, directed=False)
    return et[F[:, 0]]  # etiqueta por cara


def _compactar(V, F):
    usados, inv = np.unique(F, return_inverse=True)
    return V[usados], inv.reshape(F.shape)


def componente_principal(V, F):
    """Componente conexa de mayor área. Devuelve (Vp, Fp, info).

    info: area_rel_principal, componentes, componentes_descartadas, caras_descartadas, area_total.
    """
    et = etiquetas_componentes(V, F)
    areas = M.areas_caras(V, F)
    ids, inv = np.unique(et, return_inverse=True)
    area_comp = np.bincount(inv, weights=areas)
    k = int(np.argmax(area_comp))
    mask = inv == k
    Vp, Fp = _compactar(V, F[mask])
    total = float(areas.sum())
    info = {"area_rel_principal": float(area_comp[k] / total) if total > 0 else 0.0,
            "componentes": int(len(ids)), "componentes_descartadas": int(len(ids) - 1),
            "caras_descartadas": int((~mask).sum()), "area_total": total}
    return Vp, Fp, info


def limpiar_caras(V, F):
    """Quita caras degeneradas (índices repetidos o área nula) y duplicadas (mismo trío de vértices).

    Se aplica ANTES de medir áreas por componente, para que las caras dobles no cuenten dos veces.
    """
    rep = (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])
    deg = rep | (M.areas_caras(V, F) <= 1e-14 * M.diagonal_caja(V) ** 2)
    F = F[~deg]
    _, primero = np.unique(np.sort(F, axis=1), axis=0, return_index=True)
    n_dup = len(F) - len(primero)
    return F[np.sort(primero)], {"caras_degeneradas": int(deg.sum()), "caras_duplicadas": int(n_dup)}


def medidas_topologicas(V, F) -> dict:
    import pymeshlab

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=np.asarray(V, float), face_matrix=np.asarray(F, np.int32)))
    t = ms.get_topological_measures()
    return {"aristas_no_manifold": int(t["non_two_manifold_edges"]),
            "vertices_no_manifold": int(t["non_two_manifold_vertices"]),
            "aristas_borde": int(t["boundary_edges"]), "manifold": bool(t["is_mesh_two_manifold"])}


def reparar_manifold(V, F, tol_e95: float, n_muestras: int, semilla: int = 0):
    """Repara la malla en un orden fijo y cuenta cada tipo de reparación.

    1. quita caras degeneradas (índices repetidos o área nula);
    2. quita caras duplicadas (mismo trío de vértices, en cualquier orden);
    3. aristas no manifold: quita caras hasta que cada arista tenga <= 2 (pymeshlab);
    4. vértices no manifold: los separa sin desplazarlos (pymeshlab), repitiendo hasta que no queden;
    5. si la reparación fragmentó la malla, conserva el fragmento de mayor área.

    La forma no debe cambiar: E95(antes, después) <= tol_e95 (normalizada por la diagonal de la entrada).
    Devuelve (V2, F2, info) con los conteos, `manifold`, `e95_reparacion` y `aceptada`.
    """
    import pymeshlab

    V0, F0 = V, F
    diag = M.diagonal_caja(V0)
    info = dict.fromkeys(PASOS_REPARACION, 0)

    F, limpieza = limpiar_caras(V, F)
    info.update(limpieza)

    antes = medidas_topologicas(V, F)
    if not antes["manifold"]:
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(vertex_matrix=np.asarray(V, float), face_matrix=np.asarray(F, np.int32)))
        n0 = ms.current_mesh().face_number()
        if antes["aristas_no_manifold"] > 0:
            ms.meshing_repair_non_manifold_edges(method="Remove Faces")
        info["caras_por_arista_no_manifold"] = int(n0 - ms.current_mesh().face_number())
        # una pasada de pymeshlab puede dejar vértices con varios abanicos: se repite (máx. 10)
        for _ in range(10):
            nv = ms.get_topological_measures()["non_two_manifold_vertices"]
            if nv == 0:
                break
            ms.meshing_repair_non_manifold_vertices(vertdispratio=0.0)
            info["vertices_no_manifold_separados"] += int(nv)
        ms.meshing_remove_unreferenced_vertices()
        V = np.asarray(ms.current_mesh().vertex_matrix(), float)
        F = np.asarray(ms.current_mesh().face_matrix(), np.int64)

    V, F = _compactar(V, F)
    V, F, cp = componente_principal(V, F)
    info["fragmentos_descartados"] = cp["componentes_descartadas"]

    info.update(medidas_topologicas(V, F))
    info["reparaciones_total"] = int(sum(info[k] for k in PASOS_REPARACION))
    if info["reparaciones_total"] == 0:
        info["e95_reparacion"] = 0.0
    else:
        info["e95_reparacion"] = M.e95(V0, F0, V, F, diag, n_muestras, semilla)
    info["aceptada"] = bool(info["manifold"] and info["e95_reparacion"] <= tol_e95)
    if not info["manifold"]:
        info["motivo_rechazo"] = "no manifold tras reparar"
    elif not info["aceptada"]:
        info["motivo_rechazo"] = "la reparación cambia la forma"
    else:
        info["motivo_rechazo"] = ""
    return V, F, info
