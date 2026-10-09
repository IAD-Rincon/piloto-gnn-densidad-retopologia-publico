"""Remalla una pieza con un mapa y un presupuesto, y mide todas las respuestas (una fila de resultados)."""
from __future__ import annotations

import numpy as np
from scipy import stats
from scipy.spatial import cKDTree

from . import mapas as Mp
from . import metricas as M
from .poligonal import _abanico
from .tamano import calibrar_presupuesto


def medir_malla_quads(X, caras):
    """Validez y forma de una malla de quads."""
    lados = np.fromiter((len(c) for c in caras), dtype=np.int64, count=len(caras))
    Ft, _ = _abanico(caras)
    val = M.validez_topologica(X, Ft, autointersecciones=False)
    Q = np.array([c for c in caras if len(c) == 4]).reshape(-1, 4)
    e = np.linalg.norm(X[Q] - X[np.roll(Q, -1, axis=1)], axis=2)
    asp = e.max(1) / np.maximum(e.min(1), 1e-15)
    valencia = np.unique(Q, return_counts=True)[1]
    return Ft, Q, {"caras": int(len(caras)), "prop_quads": float((lados == 4).mean()),
                   "componentes": val["componentes"], "aristas_no_manifold": val["aristas_no_manifold"],
                   "aristas_borde": val["aristas_borde"], "caras_degeneradas": val["caras_degeneradas"],
                   "valida": bool(val["componentes"] == 1 and val["aristas_no_manifold"] == 0 and val["caras_degeneradas"] == 0),
                   "aspecto_q50": float(np.median(asp)), "aspecto_q95": float(np.quantile(asp, 0.95)),
                   "vertices_regulares": float((valencia == 4).mean())}


def densidad_realizada(X, Q, Vg, rho_pedida):
    """Compara la densidad pedida con la obtenida (1 / área de cada quad). Devuelve Spearman y pendiente log-log."""
    cent = X[Q].mean(axis=1)
    area = 0.5 * np.linalg.norm(np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]]), axis=1)
    pedida = rho_pedida[cKDTree(Vg).query(cent)[1]]
    ok = area > 0
    lp, lr = np.log(pedida[ok]), -np.log(area[ok])
    if np.ptp(lp) < 1e-9:
        return {"rho_spearman_pedida_obtenida": np.nan, "pendiente_loglog": np.nan}
    return {"rho_spearman_pedida_obtenida": float(stats.spearmanr(lp, lr)[0]),
            "pendiente_loglog": float(np.polyfit(lp, lr, 1)[0])}


def evaluar(Vg, Fg, areas, rho, presupuesto, Vd, Fd, cfg_tamano, cfg_metricas):
    """rho: densidad por vértice del grafo (cualquier normalización). Devuelve dict de respuestas (o fallo)."""
    s = Mp.escala_desde_densidad(rho, areas, cfg_tamano["escala_min"], cfg_tamano["escala_max"])
    try:
        X, caras, info = calibrar_presupuesto(Vg, Fg, s, presupuesto, cfg_tamano["tolerancia_presupuesto"],
                                              cfg_tamano["max_iter"], cfg_tamano["limite_s"])
    except RuntimeError as e:
        return {"fallo": str(e)[:160]}
    Ft, Q, res = medir_malla_quads(X, caras)
    fid = M.fidelidad(Vd, Fd, X, Ft, 1.0, cfg_metricas["n_muestras_e95"], cfg_metricas["semilla_medicion"])
    res.update({"e95": fid["e95"], "chamfer": fid["chamfer"], "iteraciones": info["iteraciones"],
                "pedido_final": info["pedido_final"], "error_presupuesto": info["error_presupuesto"],
                "dentro_tolerancia": info["dentro_tolerancia"], "segundos": info["segundos_total"],
                "frac_escala_acotada": float(((s <= cfg_tamano["escala_min"]) | (s >= cfg_tamano["escala_max"])).mean()),
                **densidad_realizada(X, Q, Vg, Mp.normalizar(rho, areas, presupuesto))})
    res["_X"], res["_caras"] = X, caras
    return res
