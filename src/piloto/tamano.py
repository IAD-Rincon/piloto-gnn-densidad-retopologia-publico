"""Calibración del presupuesto: ajusta el número de caras pedido a QuadriFlow hasta quedar dentro de la tolerancia."""
from __future__ import annotations

import numpy as np

from .remallado_quads import remallar_quads_quadriflow


def calibrar_presupuesto(V, F, escala, presupuesto: int, tolerancia: float, max_iter: int, limite_s: float,
                         remallar=remallar_quads_quadriflow):
    """Iteración de punto fijo sobre la escala global: pedido ← pedido · presupuesto / caras obtenidas.

    Devuelve (X, caras, info) del intento con menor error. info: iteraciones, pedido_final, error_presupuesto,
    dentro_tolerancia, segundos_total, historial [(pedido, obtenidas)].
    Lanza RuntimeError si ningún intento produce malla.
    """
    pedido, mejor, hist, seg, ultimo_error = float(presupuesto), None, [], 0.0, None
    for it in range(1, max_iter + 1):
        try:
            X, caras, info = remallar(V, F, int(round(pedido)), escala, limite_s=limite_s)
        except RuntimeError as e:
            ultimo_error = str(e)
            break
        seg += info["segundos"]
        n = len(caras)
        hist.append((int(round(pedido)), n))
        err = (n - presupuesto) / presupuesto
        if mejor is None or abs(err) < abs(mejor[2]):
            mejor = (X, caras, err, int(round(pedido)))
        if abs(err) <= tolerancia or n == 0:
            break
        pedido = float(np.clip(pedido * presupuesto / n, 0.1 * presupuesto, 10 * presupuesto))
    if mejor is None:
        raise RuntimeError(ultimo_error or "sin resultado")
    X, caras, err, ped = mejor
    return X, caras, {"iteraciones": len(hist), "pedido_final": ped, "error_presupuesto": float(err),
                      "dentro_tolerancia": bool(abs(err) <= tolerancia), "segundos_total": seg, "historial": hist,
                      "fallo_tras_mejor": ultimo_error}
