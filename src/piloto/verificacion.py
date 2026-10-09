"""Verificador de mapas de densidad: rechaza mapas no válidos y aplica CURV como respaldo."""
from __future__ import annotations

import numpy as np

from .mapas import normalizar


def aristas_unicas(F):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    return np.unique(e, axis=0)


def estadisticos(rho, a, aristas):
    """Estadísticos que el verificador compara con sus umbrales (sobre la densidad normalizada a integral 1)."""
    r = np.log(normalizar(rho, a) * a.sum())           # log de la densidad relativa a la uniforme
    return {"log_min": float(r.min()), "log_max": float(r.max()),
            "salto_max": float(np.abs(r[aristas[:, 0]] - r[aristas[:, 1]]).max())}


def verificar(rho, a, aristas, umbrales: dict):
    """Devuelve (aceptado, motivo, densidad renormalizada o None).

    Rechaza: valores no finitos, valores <= 0, densidad relativa fuera de [log_min, log_max] y saltos entre
    vecinos mayores que salto_max (todo en log de la densidad relativa a la uniforme).
    """
    rho = np.asarray(rho, float)
    if not np.all(np.isfinite(rho)):
        return False, "valores no finitos", None
    if np.any(rho <= 0):
        return False, "valores no positivos", None
    e = estadisticos(rho, a, aristas)
    if e["log_min"] < umbrales["log_min"]:
        return False, "por debajo del límite mínimo", None
    if e["log_max"] > umbrales["log_max"]:
        return False, "por encima del límite máximo", None
    if e["salto_max"] > umbrales["salto_max"]:
        return False, "salto entre vecinos", None
    return True, "", normalizar(rho, a)


def con_respaldo(rho, rho_curv, a, aristas, umbrales: dict):
    """Mapa a usar: el propuesto si pasa el verificador; si no, CURV. Devuelve (densidad, info)."""
    ok, motivo, r = verificar(rho, a, aristas, umbrales)
    if ok:
        return r, {"aceptado": True, "motivo": "", "respaldo": False}
    return normalizar(rho_curv, a), {"aceptado": False, "motivo": motivo, "respaldo": True}
